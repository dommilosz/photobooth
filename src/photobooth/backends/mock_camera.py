"""Camera for trying the booth without one: drawn guests who sway a little."""

from __future__ import annotations

import math
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from photobooth.backends.camera import CameraBackend, FrameCallback, save_photo
from photobooth.sample_photo import sample_photos

_SECONDS_PER_PICTURE = 6


class MockCamera(CameraBackend):
    def __init__(self, cfg: dict) -> None:
        cam = cfg.get("camera", {})
        self._interval = 1.0 / max(1, int(cam.get("preview_fps", 30)))
        self._callback: FrameCallback | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._started_at = time.monotonic()
        self._pictures = [cv2.cvtColor(p, cv2.COLOR_RGB2BGR) for p in sample_photos()]

    def start(self) -> None:
        if self._thread is None:
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="mock camera", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        thread, self._thread = self._thread, None
        if thread is not None:
            self._stop.set()
            thread.join(timeout=5)

    def set_frame_callback(self, callback: FrameCallback | None) -> None:
        self._callback = callback

    def set_mirror(self, enabled: bool) -> None:
        """The drawings look the same either way."""

    def is_ready(self) -> bool:
        return self._thread is not None

    def take_photo(self, path: Path) -> np.ndarray:
        frame = cv2.resize(self._frame(), (1920, 1080))
        save_photo(path, frame)
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            callback = self._callback
            if callback is not None:
                callback(self._frame())

    def _frame(self) -> np.ndarray:
        t = time.monotonic() - self._started_at
        picture = self._pictures[int(t / _SECONDS_PER_PICTURE) % len(self._pictures)]
        h, w = picture.shape[:2]
        x = w * (0.04 + 0.03 * math.sin(t * 1.1))
        y = h * (0.04 + 0.03 * math.sin(t * 1.7))
        part = picture[round(y) : round(y + h * 0.92), round(x) : round(x + w * 0.92)]
        return cv2.resize(part, (960, 540), interpolation=cv2.INTER_LINEAR)
