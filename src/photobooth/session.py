from __future__ import annotations

import logging
import threading
import time
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import QObject, QThread, pyqtSignal

from photobooth.backends.camera import CameraBackend
from photobooth.backends.flash import FlashBackend

log = logging.getLogger(__name__)

_ATTEMPTS = 2  # one failed grab must not cost the guests the whole session


class _Cancelled(Exception):
    pass


class CaptureSession(QObject):
    countdown_tick = pyqtSignal(int)
    flash_fired = pyqtSignal()
    photo_taken = pyqtSignal(int, str)
    session_complete = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(
        self,
        camera: CameraBackend,
        flash: FlashBackend,
        session_dir: Path,
        photo_count: int,
        countdown_seconds: int,
        inter_photo_pause_ms: int,
        flash_warmup_ms: int,
        flash_duration_ms: int,
    ) -> None:
        super().__init__()
        self._camera = camera
        self._flash = flash
        self._session_dir = session_dir
        self._photo_count = photo_count
        self._countdown = countdown_seconds
        self._pause_ms = inter_photo_pause_ms
        self._warmup = flash_warmup_ms
        self._duration = flash_duration_ms
        self._paths: list[str] = []
        self._cancel = threading.Event()

    def cancel(self) -> None:
        """Stop at the next pause; no further signals are emitted."""
        self._cancel.set()

    def run(self) -> None:
        self._paths = []
        try:
            self._session_dir.mkdir(parents=True, exist_ok=True)
            for i in range(self._photo_count):
                path = self._take_photo(i + 1)
                self._paths.append(path)
                self.photo_taken.emit(i + 1, path)
                if i < self._photo_count - 1:
                    self._sleep(self._pause_ms / 1000.0)
            self.session_complete.emit(self._paths)
        except _Cancelled:
            log.info("Capture session cancelled")
        except Exception as e:
            log.exception("Capture session failed")
            self.error.emit(str(e))

    def _sleep(self, seconds: float) -> None:
        if self._cancel.wait(max(0.0, seconds)):
            raise _Cancelled

    def _take_photo(self, number: int) -> str:
        path = str(self._session_dir / f"photo_{number:02d}.jpg")
        for attempt in range(1, _ATTEMPTS + 1):
            last_try = attempt == _ATTEMPTS
            try:
                self._count_down(number)
                if self._shoot(number, path):
                    return path
                log.warning("Photo %d: no frame from the camera (attempt %d)", number, attempt)
            except _Cancelled:
                raise
            except Exception:
                if last_try:
                    raise
                log.exception("Photo %d failed, trying again", number)
            finally:
                self._flash.off()
                self._camera.resume_preview()
        raise RuntimeError(f"Failed to capture photo {number}")

    def _count_down(self, number: int) -> None:
        # Do slow camera arming during the last "1",
        # so tick 0 = flash + shutter (not prepare).
        for t in range(self._countdown, 0, -1):
            self.countdown_tick.emit(t)
            t0 = time.monotonic()
            if t == 1:
                self._camera.prepare_still()
                log.info(
                    "Photo %d prepare_still during countdown-1: %.0fms",
                    number,
                    (time.monotonic() - t0) * 1000.0,
                )
            self._sleep(1.0 - (time.monotonic() - t0))

    def _shoot(self, number: int, path: str) -> bool:
        self.countdown_tick.emit(0)
        try:
            self._flash.fire(self._warmup, self._duration)
            self.flash_fired.emit()
        except Exception:
            # A dark photo beats no photo.
            log.exception("Flash failed, taking photo %d without it", number)
        t0 = time.monotonic()
        ok = self._camera.capture_still(path)
        log.info(
            "Photo %d shutter at countdown-0: %.0fms ok=%s",
            number,
            (time.monotonic() - t0) * 1000.0,
            ok,
        )
        return ok


class SessionWorker(QThread):
    def __init__(self, session: CaptureSession) -> None:
        super().__init__()
        self._session = session

    def cancel(self) -> None:
        self._session.cancel()

    def run(self) -> None:
        self._session.run()


def make_session_id(event_name: str, sessions_dir: Path | None = None) -> str:
    """``{event}_{timestamp}``, unique within ``sessions_dir``.

    A Pi has no clock of its own: after an offline reboot the time can repeat, and the
    same id would overwrite the photos of an earlier session.
    """
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in event_name)
    base = f"{safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id, n = base, 2
    while sessions_dir is not None and (sessions_dir / session_id).exists():
        session_id, n = f"{base}_{n}", n + 1
    return session_id
