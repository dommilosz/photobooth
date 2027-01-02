from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

FrameCallback = Callable[[np.ndarray], None]

_JPEG_QUALITY = 95


class CameraError(RuntimeError):
    """No photo could be taken."""


class CameraBackend(ABC):
    """A camera that runs all the time: small frames for the screen, photos on request."""

    @abstractmethod
    def start(self) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...

    @abstractmethod
    def set_frame_callback(self, callback: FrameCallback | None) -> None:
        """``callback`` gets every preview frame (BGR) on the thread of the camera."""

    @abstractmethod
    def set_mirror(self, enabled: bool) -> None: ...

    @abstractmethod
    def is_ready(self) -> bool:
        """True while the camera delivers frames."""

    def wait_until_steady(self, at_least: float, at_most: float) -> None:
        """Give the automatic exposure time to get used to the lamp. In seconds."""

    @abstractmethod
    def take_photo(self, path: Path) -> np.ndarray:
        """Save the next frame in full size and return it (RGB). Raises CameraError."""


def create_camera(cfg: dict, mock: bool = False) -> CameraBackend:
    if mock:
        from photobooth.backends.mock_camera import MockCamera

        return MockCamera(cfg)
    from photobooth.backends.v4l2_camera import V4l2Camera

    return V4l2Camera(cfg)


def save_photo(path: Path, frame: np.ndarray | None = None, jpeg: bytes | None = None) -> None:
    """Write a photo completely or not at all, also when the power goes off.

    ``jpeg`` is the picture as the camera sent it, which saves compressing it twice.
    """
    if jpeg is None:
        ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, _JPEG_QUALITY])
        if not ok:
            raise CameraError("The photo could not be compressed")
        jpeg = encoded.tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("wb") as file:
            file.write(jpeg)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
