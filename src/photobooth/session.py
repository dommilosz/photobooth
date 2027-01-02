"""One group of guests: what they chose, and the thread that takes their photos."""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal

from photobooth.backends.camera import CameraBackend
from photobooth.backends.flash import FlashBackend
from photobooth.compose.template_registry import TemplateSpec
from photobooth.looks import ORIGINAL

log = logging.getLogger(__name__)

_ATTEMPTS = 3  # one failed photo must not cost the guests the whole session


@dataclass
class Session:
    id: str
    folder: Path  # with the photos
    spec: TemplateSpec
    texts: dict[str, str]  # on the print
    photos: list[np.ndarray | None] = field(default_factory=list)  # RGB
    look: str = ORIGINAL
    preview: np.ndarray | None = None  # the print as the screen shows it
    sheet: Path | None = None  # the file for the printer
    picture: Path | None = None  # the same for people: one strip, or the page upright
    kept: bool = False  # made into a print and sent to the cloud
    sheets: int = 0  # how many the guests asked for
    jobs: list[int] = field(default_factory=list)  # their ids in the print queue

    def __post_init__(self) -> None:
        self.photos = self.photos or [None] * self.spec.capture_count
        self.look = self.spec.meta.look or self.look

    @property
    def complete(self) -> bool:
        return all(photo is not None for photo in self.photos)

    def files(self) -> dict[str, Path]:
        """What is worth keeping, by the names it gets in the cloud."""
        files = {}
        for number, photo in enumerate(self.photos):
            path = photo_path(self.folder, number)
            if photo is not None:
                files[path.name] = path
        if self.picture is not None:
            files["print.jpg"] = self.picture
        return files


@dataclass(frozen=True)
class Timing:
    first_countdown: int = 5  # seconds before the first photo
    countdown: int = 3  # and before the others
    show_photo: float = 1.5  # seconds
    lamp_min: float = 0.3  # the lamp is on for this long before the photo
    lamp_max: float = 1.5

    @classmethod
    def from_config(cls, cfg: dict) -> Timing:
        capture, flash = cfg.get("capture", {}), cfg.get("flash", {})
        return cls(
            first_countdown=max(0, int(capture.get("first_countdown_seconds", 5))),
            countdown=max(0, int(capture.get("countdown_seconds", 3))),
            show_photo=max(0, capture.get("show_photo_ms", 1500)) / 1000,
            lamp_min=max(0, flash.get("warmup_ms", 300)) / 1000,
            lamp_max=max(0, flash.get("settle_max_ms", 1500)) / 1000,
        )


class _Cancelled(Exception):
    pass


class CaptureThread(QThread):
    """Shoots the photos ``numbers`` (from 0) into ``folder``."""

    counting = pyqtSignal(int, int)  # photo, seconds left
    shutter = pyqtSignal(int)  # photo
    photo_taken = pyqtSignal(int, object)  # photo, RGB picture
    completed = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(
        self,
        camera: CameraBackend,
        flash: FlashBackend,
        folder: Path,
        numbers: list[int],
        timing: Timing,
        after: CaptureThread | None = None,
    ) -> None:
        super().__init__()
        self._after = after  # a cancelled one that may still hold camera and lamp
        self._camera = camera
        self._flash = flash
        self._folder = folder
        self._numbers = numbers
        self._timing = timing
        self._cancel = threading.Event()

    def cancel(self) -> None:
        """Stop at the next pause. No more signals come after that."""
        self._cancel.set()

    def run(self) -> None:
        if self._after is not None:
            self._after.wait()
            self._after = None
        try:
            for i, number in enumerate(self._numbers):
                seconds = self._timing.countdown if i else self._timing.first_countdown
                photo = self._take(number, seconds)
                self._check()
                self.photo_taken.emit(number, photo)
                self._sleep(self._timing.show_photo)
            self.completed.emit()
        except _Cancelled:
            log.info("Session cancelled")
        except Exception as exc:
            log.exception("The photos could not be taken")
            self.failed.emit(str(exc))

    def _check(self) -> None:
        if self._cancel.is_set():
            raise _Cancelled

    def _sleep(self, seconds: float) -> None:
        if self._cancel.wait(max(0.0, seconds)):
            raise _Cancelled

    def _take(self, number: int, seconds: int):
        for attempt in range(1, _ATTEMPTS + 1):
            try:
                self._count_down(number, seconds)
                self._check()
                self.shutter.emit(number)
                return self._camera.take_photo(photo_path(self._folder, number))
            except _Cancelled:
                raise
            except Exception:
                if attempt == _ATTEMPTS or not self._camera.is_ready():
                    raise
                log.exception("Photo %d failed, trying again", number + 1)
                seconds = min(seconds, 3)
            finally:
                self._flash.off()

    def _count_down(self, number: int, seconds: int) -> None:
        for left in range(seconds, 1, -1):
            self.counting.emit(number, left)
            self._sleep(1.0)
        started = time.monotonic()
        if seconds:
            self.counting.emit(number, 1)
        try:
            self._flash.on()
        except Exception:
            # A dark photo beats no photo.
            log.exception("The lamp does not work, taking photo %d without it", number + 1)
        else:
            self._camera.wait_until_steady(self._timing.lamp_min, self._timing.lamp_max)
        if seconds:
            self._sleep(1.0 - (time.monotonic() - started))


def photo_path(folder: Path, number: int) -> Path:
    return folder / f"photo_{number + 1:02d}.jpg"


def make_session_id(event_name: str, sessions_dir: Path | None = None) -> str:
    """``{event}_{timestamp}``, unique within ``sessions_dir``.

    A Pi may come up with a wrong time when it is offline, so the time can repeat, and the
    same id would overwrite the photos of an earlier session.
    """
    safe = re.sub(r"[^\w-]+", "_", event_name).strip("_")[:60] or "photobooth"
    base = f"{safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_id, n = base, 2
    while sessions_dir is not None and (sessions_dir / session_id).exists():
        session_id, n = f"{base}_{n}", n + 1
    return session_id
