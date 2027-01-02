from __future__ import annotations

import http.server
import threading
from urllib.parse import unquote

import pytest

from photobooth.backends.nextcloud_upload import NextcloudUpload, extract_share_token
from photobooth.backends.upload import create_upload

BASE = "/public.php/dav/files/token/"


class FakeNextcloud:
    """The few WebDAV answers of a public share that the app depends on."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.folders: set[str] = set()
        self.nicknames: set[str] = set()
        self.upload_only = False  # such shares sort files by nickname and refuse PROPFIND
        self.broken = False
        fake = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def _reply(self, status: int) -> None:
                self.send_response(503 if fake.broken else status)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_PROPFIND(self) -> None:
                self._reply(405 if fake.upload_only else 207)

            def do_MKCOL(self) -> None:
                new = self.path not in fake.folders
                fake.folders.add(self.path)
                self._reply(201 if new else 405)

            def do_PUT(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                nickname = unquote(self.headers["X-NC-Nickname"])
                if not fake.broken:
                    fake.nicknames.add(nickname)
                    path = unquote(self.path)[len(BASE) :]
                    fake.files[f"{nickname}/{path}" if fake.upload_only else path] = body
                self._reply(201)

            def log_message(self, *args) -> None:
                pass

        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/s/token"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


@pytest.fixture
def server():
    fake = FakeNextcloud()
    yield fake
    fake.close()


@pytest.fixture
def upload(cfg, server):
    cfg["upload"]["share_url"] = server.url
    return NextcloudUpload(cfg)


def queued(cfg):
    from pathlib import Path

    return sorted(p.name for p in Path(cfg["paths"]["upload_queue_dir"]).iterdir())


@pytest.mark.parametrize("upload_only", [False, True])
def test_each_session_gets_its_own_folder(cfg, server, upload, photo, upload_only):
    server.upload_only = upload_only
    first, second = photo("a.jpg", (255, 0, 0)), photo("b.jpg", (0, 0, 255))
    assert upload.upload_session("party_1", {"photo_01.jpg": first})
    assert upload.upload_session("party_2", {"photo_01.jpg": second})
    assert server.files == {
        "party_1/photo_01.jpg": first.read_bytes(),
        "party_2/photo_01.jpg": second.read_bytes(),
    }
    assert queued(cfg) == []


def test_event_name_with_polish_letters(server, upload, photo):
    assert upload.upload_session("Łukasz_wedding", {"print.jpg": photo()})
    assert list(server.files) == ["Łukasz_wedding/print.jpg"]
    assert server.nicknames == {"Łukasz_wedding"}


def test_photos_wait_on_disk_until_the_network_is_back(cfg, server, photo):
    cfg["upload"]["share_url"] = "http://127.0.0.1:9/s/token"  # nobody listens there
    offline = NextcloudUpload(cfg)
    assert not offline.test_connection()
    shot = photo()
    assert not offline.upload_session("party", {"photo_01.jpg": shot, "print.jpg": shot})
    assert len(queued(cfg)) == 4  # both files and what is needed to send them later
    assert offline.pending() == 2
    assert offline.retry_pending() == 0

    # A restart in between: the queue is all that is left.
    cfg["upload"]["share_url"] = server.url
    assert NextcloudUpload(cfg).retry_pending() == 2
    assert sorted(server.files) == ["party/photo_01.jpg", "party/print.jpg"]
    assert queued(cfg) == []


def test_refused_files_stay_queued(cfg, server, upload, photo):
    server.broken = True
    assert not upload.upload_session("party", {"photo_01.jpg": photo()})
    server.broken = False
    assert upload.retry_pending() == 1
    assert list(server.files) == ["party/photo_01.jpg"]


def test_damaged_queue_entry_does_not_block_the_others(cfg, server, upload, photo):
    from pathlib import Path

    server.broken = True
    upload.upload_session("party", {"photo_01.jpg": photo()})
    server.broken = False
    (Path(cfg["paths"]["upload_queue_dir"]) / "a_first.json").write_text("{half a fi")
    assert upload.retry_pending() == 1


@pytest.mark.parametrize(
    "url, base",
    [
        ("https://cloud.example.com/s/AbC-12", "https://cloud.example.com"),
        ("https://example.com/nextcloud/index.php/s/AbC-12", "https://example.com/nextcloud"),
    ],
)
def test_share_link_forms(cfg, url, base):
    cfg["upload"]["share_url"] = url
    assert extract_share_token(url) == "AbC-12"
    assert NextcloudUpload(cfg)._base == f"{base}/public.php/dav/files/AbC-12/"


def test_wrong_share_link_only_turns_uploads_off(cfg):
    cfg["upload"]["share_url"] = "https://cloud.example.com/apps/files"
    assert not create_upload(cfg).live
