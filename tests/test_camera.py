from __future__ import annotations

import time

import cv2
import numpy as np
import pytest

from photobooth.backends import v4l2_camera
from photobooth.backends.v4l2_camera import V4l2Camera


class FakeDevice:
    """Stands in for the V4L2 devices behind ``cv2.VideoCapture``."""

    def __init__(self) -> None:
        self.working = {0}  # device numbers that send frames
        self.open_handles = 0
        device = self

        class Capture:
            def __init__(self, number, _api) -> None:
                self._number = number
                self._size = [0, 0]
                self._open = True
                device.open_handles += 1
                assert device.open_handles == 1, "a USB camera can be opened only once"

            def isOpened(self) -> bool:
                return self._open

            def set(self, prop, value) -> bool:
                if prop == cv2.CAP_PROP_FRAME_WIDTH:
                    self._size[0] = int(value)
                if prop == cv2.CAP_PROP_FRAME_HEIGHT:
                    self._size[1] = int(value)
                return True

            def get(self, prop) -> float:
                return self._size[0 if prop == cv2.CAP_PROP_FRAME_WIDTH else 1]

            def read(self):
                if self._number not in device.working:
                    return False, None
                frame = np.zeros((self._size[1], self._size[0], 3), np.uint8)
                frame[:, : self._size[0] // 2] = 255  # bright on the left
                return True, frame

            def release(self) -> None:
                if self._open:
                    self._open = False
                    device.open_handles -= 1

        self.Capture = Capture


@pytest.fixture
def device(monkeypatch):
    fake = FakeDevice()
    monkeypatch.setattr(v4l2_camera.cv2, "VideoCapture", fake.Capture)
    monkeypatch.setattr(v4l2_camera, "list_video_devices", lambda: [0, 1])
    monkeypatch.setattr(v4l2_camera, "_REOPEN_DELAY_S", 0.02)
    monkeypatch.setattr(v4l2_camera, "_READY_WINDOW_S", 0.3)
    return fake


@pytest.fixture
def camera(cfg, device):
    cfg["camera"]["preview_fps"] = 60
    cam = V4l2Camera(cfg)
    yield cam
    cam.stop()
    assert device.open_handles == 0


def until(condition, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def test_photo_has_the_still_size_and_preview_resumes(camera, tmp_path):
    camera.start_preview()
    until(camera.is_ready)
    camera.prepare_still()
    assert camera.capture_still(str(tmp_path / "a.jpg"))
    assert cv2.imread(str(tmp_path / "a.jpg")).shape == (1080, 1920, 3)
    camera.resume_preview()
    seen = []
    camera.set_frame_callback(seen.append)
    until(lambda: seen)
    assert seen[0].shape == (360, 480, 3)


def test_camera_plugged_in_later_and_replugged(camera, device):
    device.working = set()
    camera.start_preview()
    time.sleep(0.1)
    assert not camera.is_ready()
    device.working = {0}
    until(camera.is_ready)
    device.working = set()
    until(lambda: not camera.is_ready())
    device.working = {1}  # came back under another number
    until(camera.is_ready)


def test_no_photo_without_a_camera(camera, device, tmp_path):
    device.working = set()
    with pytest.raises(RuntimeError, match="Cannot open camera"):
        camera.capture_still(str(tmp_path / "a.jpg"))
    assert not (tmp_path / "a.jpg").exists()


@pytest.mark.parametrize(
    "settings, bright_side",
    [
        ({"mirror": True}, "right"),
        ({"mirror": False}, "left"),
        ({"mirror": True, "mirror_still": False}, "left"),
    ],
)
def test_mirroring_of_photos(cfg, device, tmp_path, settings, bright_side):
    cfg["camera"].update(settings)
    camera = V4l2Camera(cfg)
    assert camera.capture_still(str(tmp_path / "a.jpg"))
    camera.stop()
    image = cv2.imread(str(tmp_path / "a.jpg"))
    left, right = image[:, :900].mean(), image[:, 1020:].mean()
    assert ("left" if left > right else "right") == bright_side
