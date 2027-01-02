"""The webcam code against a stand-in for OpenCV's V4L2 driver."""

from __future__ import annotations

import threading
import time

import cv2
import numpy as np
import pytest

from photobooth.backends import v4l2_camera
from photobooth.backends.camera import CameraError
from photobooth.backends.v4l2_camera import V4l2Camera

WIDTH, HEIGHT = 1920, 1080


def half_bright(width: int = WIDTH, height: int = HEIGHT) -> np.ndarray:
    frame = np.zeros((height, width, 3), np.uint8)
    frame[:, : width // 2] = 255  # bright on the left
    return frame


class FakeWebcam:
    """A USB webcam. ``Capture`` takes the place of ``cv2.VideoCapture``."""

    def __init__(self) -> None:
        self.plugged = {"/dev/video0"}  # where it can be found right now
        self.compressed = True
        self.silent = False  # the driver waits and then gives up
        self.cut = 0  # the next frames arrive without their end
        self.opened = 0
        self.open_handles = 0
        self.jpeg = cv2.imencode(".jpg", half_bright())[1].reshape(-1)
        webcam = self

        class Capture:
            def __init__(self, device, _api) -> None:
                self._device = device
                self._values: dict[int, float] = {cv2.CAP_PROP_CONVERT_RGB: 1}
                self._open = device in webcam.plugged
                if self._open:
                    webcam.opened += 1
                    webcam.open_handles += 1
                    assert webcam.open_handles == 1, "a webcam can be opened only once"

            def isOpened(self) -> bool:
                return self._open

            def set(self, name, value) -> bool:
                if name == cv2.CAP_PROP_FOURCC and not webcam.compressed:
                    return False
                self._values[name] = value
                return True

            def get(self, name) -> float:
                return self._values.get(name, 0)

            def read(self):
                time.sleep(0.005)
                if webcam.silent:
                    time.sleep(0.15)
                    return False, None
                if self._device not in webcam.plugged:
                    return False, None
                if not webcam.compressed or self._values[cv2.CAP_PROP_CONVERT_RGB]:
                    return True, half_bright()
                data = webcam.jpeg.copy()
                if webcam.cut:
                    webcam.cut -= 1
                    data = data[: data.size // 2]
                return True, data.reshape(1, -1)

            def release(self) -> None:
                if self._open:
                    self._open = False
                    webcam.open_handles -= 1

        self.Capture = Capture


@pytest.fixture
def webcam(monkeypatch):
    webcam = FakeWebcam()
    monkeypatch.setattr(v4l2_camera.cv2, "VideoCapture", webcam.Capture)
    monkeypatch.setattr(v4l2_camera, "list_video_devices", lambda: sorted(webcam.plugged))
    monkeypatch.setattr(v4l2_camera, "_REOPEN_DELAY_S", 0.02)
    monkeypatch.setattr(v4l2_camera, "_READY_WINDOW_S", 0.3)
    monkeypatch.setattr(v4l2_camera, "_PHOTO_TIMEOUT_S", 0.5)
    return webcam


@pytest.fixture
def make_camera(cfg, webcam):
    cameras = []

    def make(**settings) -> V4l2Camera:
        cfg["camera"].update(settings)
        camera = V4l2Camera(cfg)
        cameras.append(camera)
        camera.start()
        return camera

    yield make
    for camera in cameras:
        camera.stop()
    assert webcam.open_handles == 0


def until(condition, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.005)


def bright_side(picture: np.ndarray) -> str:
    half = picture.shape[1] // 2
    return "left" if picture[:, : half - 50].mean() > picture[:, half + 50 :].mean() else "right"


def test_photo_is_the_picture_that_the_camera_sent(make_camera, webcam, tmp_path):
    camera = make_camera(mirror=False)
    until(camera.is_ready)
    photo = camera.take_photo(tmp_path / "session" / "a.jpg")
    assert photo.shape == (HEIGHT, WIDTH, 3) and bright_side(photo) == "left"
    assert (tmp_path / "session" / "a.jpg").read_bytes() == webcam.jpeg.tobytes()
    assert [path.name for path in (tmp_path / "session").iterdir()] == ["a.jpg"]


@pytest.mark.parametrize(
    "settings, on_screen, on_paper",
    [
        ({"mirror": True}, "right", "right"),
        ({"mirror": False}, "left", "left"),
        ({"mirror": True, "mirror_still": False}, "right", "left"),
    ],
)
def test_mirror(make_camera, tmp_path, settings, on_screen, on_paper):
    camera = make_camera(**settings)
    frames = []
    camera.set_frame_callback(frames.append)
    until(lambda: frames)
    assert bright_side(frames[0]) == on_screen
    assert bright_side(camera.take_photo(tmp_path / "a.jpg")) == on_paper
    assert bright_side(cv2.imread(str(tmp_path / "a.jpg"))) == on_paper


def test_preview_is_small_and_stops_when_nobody_looks(make_camera):
    camera = make_camera()
    frames = []
    camera.set_frame_callback(frames.append)
    until(lambda: frames)
    assert frames[0].shape == (540, 960, 3)
    camera.set_frame_callback(None)
    time.sleep(0.05)
    count = len(frames)
    time.sleep(0.1)
    assert len(frames) == count and camera.is_ready()


def test_camera_without_compression(make_camera, webcam, tmp_path):
    webcam.compressed = False
    camera = make_camera(mirror=False)
    until(camera.is_ready)
    assert bright_side(camera.take_photo(tmp_path / "a.jpg")) == "left"
    assert cv2.imread(str(tmp_path / "a.jpg")).shape == (HEIGHT, WIDTH, 3)


def test_half_a_frame_is_never_a_photo(make_camera, webcam, tmp_path):
    camera = make_camera(mirror=False)
    until(camera.is_ready)
    webcam.cut = 3
    camera.take_photo(tmp_path / "a.jpg")
    assert (tmp_path / "a.jpg").read_bytes() == webcam.jpeg.tobytes()
    assert webcam.opened == 1


def test_plugged_in_later_and_under_another_number(make_camera, webcam, tmp_path):
    webcam.plugged = set()
    camera = make_camera()
    time.sleep(0.05)
    assert not camera.is_ready()
    with pytest.raises(CameraError):
        camera.take_photo(tmp_path / "a.jpg")
    assert not (tmp_path / "a.jpg").exists()
    webcam.plugged = {"/dev/video0"}
    until(camera.is_ready)
    webcam.plugged = set()
    until(lambda: not camera.is_ready())
    webcam.plugged = {"/dev/video2"}
    until(camera.is_ready)


def test_silent_driver_is_opened_again(make_camera, webcam):
    camera = make_camera()
    until(camera.is_ready)
    webcam.silent = True
    until(lambda: not camera.is_ready())
    webcam.silent = False
    until(camera.is_ready)
    assert webcam.opened >= 2


def test_chosen_camera_comes_first_but_any_camera_will_do(make_camera, webcam):
    webcam.plugged = {"/dev/video0", "/dev/video4"}
    camera = make_camera(device="/dev/video4")
    until(camera.is_ready)
    assert camera._worked[0] == "/dev/video4"
    webcam.plugged = {"/dev/video0"}
    until(lambda: camera.is_ready() and camera._worked[0] == "/dev/video0")


def test_waits_for_the_light_to_settle(make_camera):
    camera = make_camera()
    until(camera.is_ready)
    start = time.monotonic()
    camera.wait_until_steady(0.05, 2.0)
    assert 0.05 <= time.monotonic() - start < 1.0
    camera.stop()
    time.sleep(0.35)
    start = time.monotonic()
    camera.wait_until_steady(0.05, 2.0)  # no camera: no reason to wait
    assert time.monotonic() - start < 0.2


def test_stop_ends_the_thread(make_camera):
    camera = make_camera()
    until(camera.is_ready)
    camera.stop()
    assert "camera" not in [thread.name for thread in threading.enumerate()]
    camera.start()
    until(camera.is_ready)


def test_only_real_cameras_are_listed(tmp_path, monkeypatch):
    """A Raspberry Pi 5 has more than 20 video nodes, and a webcam has two."""
    dev, sysfs = tmp_path / "dev", tmp_path / "sys"
    drivers = tmp_path / "drivers"
    dev.mkdir()
    nodes = {
        "video19": ("rpi-hevc-dec", "0", "rpi-hevc-dec"),
        "video20": ("pispbe-input", "0", "pispbe"),
        "video0": ("Full HD webcam", "0", "uvcvideo"),
        "video1": ("Full HD webcam", "1", "uvcvideo"),
        "video2": ("HDMI grabber", "0", "other"),
    }
    for node, (name, index, driver) in nodes.items():
        (dev / node).touch()
        device = sysfs / node / "device"
        device.mkdir(parents=True)
        (drivers / driver).mkdir(parents=True, exist_ok=True)
        (device / "driver").symlink_to(drivers / driver)
        (sysfs / node / "name").write_text(f"{name}\n")
        (sysfs / node / "index").write_text(f"{index}\n")
    monkeypatch.setattr(v4l2_camera, "_SYSFS", sysfs)
    real_path = v4l2_camera.Path
    monkeypatch.setattr(v4l2_camera, "Path", lambda p: dev if p == "/dev" else real_path(p))
    found = [real_path(path).name for path in v4l2_camera.list_video_devices()]
    assert found == ["video0", "video1", "video2"]
