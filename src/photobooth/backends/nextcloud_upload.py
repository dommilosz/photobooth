from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlparse

import requests

from photobooth.backends.upload import UploadBackend
from photobooth.fsutil import write_text_atomic
from photobooth.paths import app_root

log = logging.getLogger(__name__)

# (connect, read) seconds. Connecting is short so an offline booth notices quickly.
_TIMEOUT = (5, 60)


def extract_share_token(share_url: str) -> str:
    m = re.search(r"/s/([A-Za-z0-9-]+)", share_url)
    if not m:
        raise ValueError(f"Cannot parse share token from URL: {share_url}")
    return m.group(1)


def _server_root(share_url: str) -> str:
    """Nextcloud base URL; keeps a sub-path such as https://host/nextcloud."""
    parsed = urlparse(share_url)
    prefix = parsed.path.split("/s/", 1)[0]
    if prefix.endswith("/index.php"):
        prefix = prefix[: -len("/index.php")]
    return f"{parsed.scheme}://{parsed.netloc}{prefix}"


class NextcloudUpload(UploadBackend):
    """Uploads through a disk queue.

    Every file is queued before it is sent and leaves the queue once the server has
    it, so nothing is lost when the network, the server or the power goes away.
    """

    live = True

    def __init__(self, cfg: dict) -> None:
        u = cfg.get("upload", {})
        self._share_url = u.get("share_url", "")
        self._password = u.get("password", "") or ""
        self._token = extract_share_token(self._share_url)
        self._base = f"{_server_root(self._share_url)}/public.php/dav/files/{self._token}/"
        self._auth = (self._token, self._password)
        self._headers = {
            "X-Requested-With": "XMLHttpRequest",
        }
        rel = cfg.get("paths", {}).get("upload_queue_dir", "data/upload_queue")
        self._queue_dir = app_root() / rel
        self._queue_dir.mkdir(parents=True, exist_ok=True)
        # The session upload and the periodic retry run on different threads.
        self._in_flight: set[Path] = set()
        self._lock = threading.Lock()
        self._sorts_by_nickname: bool | None = None
        self._folders: set[str] = set()

    def upload_session(self, session_id: str, files: dict[str, Path]) -> bool:
        entries = [
            self._enqueue(session_id, name, path)
            for name, path in files.items()
            if path.is_file()
        ]
        return self._send(entries) == len(entries)

    def retry_pending(self) -> int:
        return self._send(sorted(self._queue_dir.glob("*.json")))

    def pending(self) -> int:
        return sum(1 for _ in self._queue_dir.glob("*.json"))

    def test_connection(self) -> bool:
        now = datetime.now()
        name = f"photobooth_test_{now.strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            return self._put(name, b"photobooth test", f"test_{now.strftime('%H%M%S')}")
        except requests.RequestException as exc:
            log.warning("Upload test failed: %s", exc)
            return False

    # --- queue ---------------------------------------------------------------

    def _enqueue(self, session_id: str, name: str, path: Path) -> Path:
        dest = self._queue_dir / f"{session_id}_{name}"
        dest.unlink(missing_ok=True)
        try:
            os.link(path, dest)  # same disk: no second copy written to the SD card
        except OSError:
            shutil.copy2(path, dest)
        meta = self._queue_dir / f"{dest.name}.json"
        write_text_atomic(meta, json.dumps({"session_id": session_id, "name": name}))
        return meta

    def _send(self, entries: list[Path]) -> int:
        """Send queue entries; returns how many the server accepted."""
        sent = 0
        for meta in entries:
            with self._lock:
                if meta in self._in_flight:
                    continue
                self._in_flight.add(meta)
            try:
                sent += self._send_entry(meta)
            except requests.RequestException as exc:
                log.warning("Upload postponed, server not reachable: %s", exc)
                break
            finally:
                with self._lock:
                    self._in_flight.discard(meta)
        return sent

    def _send_entry(self, meta: Path) -> bool:
        try:
            info = json.loads(meta.read_text(encoding="utf-8"))
            session_id, name = str(info["session_id"]), str(info["name"])
        except FileNotFoundError:
            return False  # sent by the other thread in the meantime
        except (OSError, ValueError, KeyError, TypeError) as exc:
            log.warning("Skipping unreadable queue entry %s: %s", meta.name, exc)
            return False
        data_path = self._queue_dir / f"{session_id}_{name}"
        if not data_path.is_file():
            log.warning("Dropping queue entry without a file: %s", meta.name)
            meta.unlink(missing_ok=True)
            return False
        if not self._put(name, data_path.read_bytes(), session_id):
            return False
        meta.unlink(missing_ok=True)
        data_path.unlink(missing_ok=True)
        return True

    # --- WebDAV --------------------------------------------------------------

    def _request(self, method: str, url: str, **kwargs) -> requests.Response:
        headers = {**self._headers, **kwargs.pop("headers", {})}
        return requests.request(
            method, url, auth=self._auth, headers=headers, timeout=_TIMEOUT, **kwargs
        )

    def _put(self, remote_name: str, data: bytes, session_id: str) -> bool:
        folder = self._session_folder(session_id)
        if folder is None:
            return False
        r = self._request(
            "PUT",
            f"{folder}{quote(remote_name)}",
            data=data,
            headers={"X-NC-Nickname": quote(session_id)},
        )
        if r.status_code not in (200, 201, 204):
            log.error("Upload %s failed: %d %s", remote_name, r.status_code, r.text[:200])
            return False
        return True

    def _session_folder(self, session_id: str) -> str | None:
        """URL to upload into, so that sessions never overwrite each other.

        Upload-only shares and file requests sort files into a folder named after
        X-NC-Nickname. Shares that can also be read ignore that header, and a second
        ``photo_01.jpg`` would replace the first, so the folder is created here.
        """
        if self._sorts_by_nickname is None:
            r = self._request("PROPFIND", self._base, headers={"Depth": "0"})
            if r.status_code not in (207, 405):
                log.error("Share check failed: %d %s", r.status_code, r.text[:200])
                return None
            self._sorts_by_nickname = r.status_code == 405
        if self._sorts_by_nickname:
            return self._base
        url = f"{self._base}{quote(session_id)}/"
        if session_id not in self._folders:
            r = self._request("MKCOL", url)
            if r.status_code not in (201, 405):  # 405: already there
                log.error("Creating folder failed: %d %s", r.status_code, r.text[:200])
                return None
            self._folders.add(session_id)
        return url
