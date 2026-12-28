from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

_CMD_TIMEOUT_S = 15


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    # The answers are parsed, and CUPS translates them to the system language.
    return subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        timeout=_CMD_TIMEOUT_S,
        env={**os.environ, "LC_ALL": "C.UTF-8"},
    )


class CupsPrinter:
    def __init__(self, cfg: dict) -> None:
        print_cfg = cfg.get("print", {}) or {}
        self._queue = print_cfg.get("cups_queue", "") or ""
        # Default fit-to-page avoids spilling one sheet onto 2 pages when media ≠ pixels.
        self._fit_to_page = bool(print_cfg.get("fit_to_page", True))
        self._busy_timeout_s = float(print_cfg.get("busy_timeout_sec", 120))
        self._submit_lock = threading.Lock()
        if sys.platform != "linux":
            raise RuntimeError("CUPS only on Linux")
        log.info(
            "Printer backend: CUPS queue=%r fit_to_page=%s",
            self._queue or "(empty)",
            self._fit_to_page,
        )

    def print_image(self, path: Path, media: str | None = None) -> bool:
        """Queue one sheet. Blocks while an earlier job is still printing."""
        if not self._queue:
            log.error("CUPS print skipped — print.cups_queue is empty in config")
            return False
        if not path.is_file():
            log.error("CUPS print skipped — file missing: %s", path)
            return False
        cmd = ["lp", "-d", self._queue, "-n", "1"]
        if media:
            cmd.extend(["-o", f"media={media}"])
        if self._fit_to_page:
            cmd.extend(["-o", "fit-to-page"])
        else:
            cmd.extend(["-o", "fit-to-page=false"])
        cmd.append(str(path))
        with self._submit_lock:
            if not self._wait_until_idle():
                log.error("CUPS print skipped — %s still has unfinished jobs", self._queue)
                return False
            return self._submit(cmd)

    def _submit(self, cmd: list[str]) -> bool:
        log.info("CUPS print: %s", " ".join(cmd))
        try:
            r = _run(cmd)
        except FileNotFoundError:
            log.error("CUPS print failed — `lp` not found (install cups)")
            return False
        except (OSError, subprocess.TimeoutExpired) as e:
            log.error("CUPS print failed: %s", e)
            return False
        if r.returncode != 0:
            err = (r.stderr or r.stdout or f"exit {r.returncode}").strip()
            log.error("CUPS print failed: %s", err)
            return False
        out = (r.stdout or "").strip()
        log.info("CUPS print OK%s", f": {out}" if out else "")
        return True

    def _wait_until_idle(self) -> bool:
        """A Selphy can freeze when it gets a job while printing, so send one at a time."""
        deadline = time.monotonic() + self._busy_timeout_s
        while self.is_busy():
            if time.monotonic() >= deadline:
                return False
            time.sleep(1.0)
        return True

    def is_busy(self) -> bool:
        """True while the queue holds unfinished jobs."""
        try:
            r = _run(["lpstat", "-o", self._queue])
        except (OSError, subprocess.TimeoutExpired):
            return False
        return r.returncode == 0 and bool((r.stdout or "").strip())

    def is_ready(self) -> bool:
        if not self._queue:
            return False
        try:
            r = _run(["lpstat", "-p", self._queue])
        except (OSError, subprocess.TimeoutExpired):
            return False
        return r.returncode == 0 and "disabled" not in (r.stdout or "").lower()

    def status_message(self) -> str:
        if not self._queue:
            return "No printer queue configured"
        if not self.is_ready():
            state = "not ready / missing"
        elif self.is_busy():
            state = "busy"
        else:
            state = "ready"
        return f"CUPS queue: {self._queue} ({state})"

    def test_print(self, path: Path) -> bool:
        return self.print_image(path)
