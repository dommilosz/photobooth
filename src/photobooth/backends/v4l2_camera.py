"""USB webcam.

The camera sends one stream in the size of the photos all the time. A compressed frame
(MJPEG) costs next to nothing to receive, and a small picture for the screen can be
decoded from it several times faster than the full one. A photo is simply the next frame
of that stream, so the shutter does not have to wait for the camera to change its mode.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
import time
from collections import deque
from pathlib import Path

# A camera that went silent must not block the thread for the default 10 s.
os.environ.setdefault("OPENCV_VIDEOIO_V4L_SELECT_TIMEOUT", "2")

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from photobooth.backends.camera import (  # noqa: E402
    CameraBackend,
    CameraError,
    FrameCallback,
    save_photo,
)

log = logging.getLogger(__name__)

_READY_WINDOW_S = 3.0  # no frame for this long means "camera not available"
_REOPEN_DELAY_S = 2.0
_PHOTO_TIMEOUT_S = 4.0
_MAX_BAD_READS = 5
_PREVIEW_WIDTH = 900  # the preview is decoded at the smallest size that is this wide
_SYSFS = Path("/sys/class/video4linux")
# Video nodes of a Raspberry Pi that are not cameras, or not ready to use with OpenCV.
_NOT_CAMERAS = ("pispbe", "rpi-hevc", "bcm2835-codec", "bcm2835-isp", "rp1-cfe", "unicam")
_MJPG = cv2.VideoWriter_fourcc(*"MJPG")


def list_video_devices() -> list[str | int]:
    """Possible cameras, USB webcams first."""
    found = []
    for path in Path("/dev").glob("video*"):
        node = _SYSFS / path.name
        name = _read(node / "name")
        if name.startswith(_NOT_CAMERAS):
            continue
        usb = (node / "device" / "driver").resolve().name == "uvcvideo"
        # A webcam also has a node for metadata, with index 1. It never sends pictures.
        index = _read(node / "index") or "0"
        found.append((not usb, index != "0", len(path.name), str(path)))
    if found:
        return [entry[-1] for entry in sorted(found)]
    return list(range(4)) if sys.platform == "win32" else []


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


class _PhotoRequest:
    def __init__(self) -> None:
        self.asked_at = time.monotonic()
        self.done = threading.Event()
        self.data: np.ndarray | None = None  # compressed bytes or a picture


class V4l2Camera(CameraBackend):
    def __init__(self, cfg: dict) -> None:
        cam = cfg.get("camera", {})
        self._device = cam.get("device", "auto")
        self._fourcc = str(cam.get("fourcc") or "MJPG").strip().upper()
        self._size = tuple(cam.get("still_size", [1920, 1080]))
        self._mirror = bool(cam.get("mirror", True))
        # None: the photos are like the picture on the screen.
        self._mirror_still: bool | None = cam.get("mirror_still")
        self._interval = 1.0 / max(1, int(cam.get("preview_fps", 30)))
        self._worked: tuple[str | int, int] | None = None  # device and format to try first
        self._callback: FrameCallback | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._last_frame_at = float("-inf")
        self._request: _PhotoRequest | None = None
        self._request_lock = threading.Lock()
        self._brightness: deque[float] = deque(maxlen=5)
        self._measuring = False
        self._new_preview = threading.Condition()

    # --- what the booth uses ---------------------------------------------------

    def start(self) -> None:
        """Start the camera thread. It keeps trying until a camera shows up."""
        if self._thread is None:
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="camera", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        thread, self._thread = self._thread, None
        if thread is not None:
            self._stop.set()
            thread.join(timeout=5)
            if thread.is_alive():
                log.warning("The camera driver does not answer")

    def set_frame_callback(self, callback: FrameCallback | None) -> None:
        self._callback = callback

    def set_mirror(self, enabled: bool) -> None:
        self._mirror = enabled

    def is_ready(self) -> bool:
        return time.monotonic() - self._last_frame_at < _READY_WINDOW_S

    def wait_until_steady(self, at_least: float, at_most: float) -> None:
        start = time.monotonic()
        with self._new_preview:
            self._brightness.clear()
            self._measuring = True
            while (passed := time.monotonic() - start) < at_most and self.is_ready():
                if passed >= at_least and self._is_steady():
                    break
                self._new_preview.wait(0.1)
            self._measuring = False
        log.debug("Brightness steady after %.0f ms", (time.monotonic() - start) * 1000)

    def _is_steady(self) -> bool:
        values = self._brightness
        return len(values) == values.maxlen and max(values) - min(values) < 2.5

    def take_photo(self, path: Path) -> np.ndarray:
        request = _PhotoRequest()
        with self._request_lock:
            self._request = request
            arrived = request.done.wait(_PHOTO_TIMEOUT_S)
            self._request = None
        if not arrived or request.data is None:
            raise CameraError("The camera did not send a picture")
        if request.data.ndim == 3:
            frame, jpeg = request.data, None
        else:
            frame = cv2.imdecode(request.data, cv2.IMREAD_COLOR)
            jpeg = _as_file(request.data)
        if frame is None:
            raise CameraError("The camera sent a damaged picture")
        if self._mirror if self._mirror_still is None else self._mirror_still:
            frame, jpeg = cv2.flip(frame, 1), None
        save_photo(path, frame, jpeg)
        log.info("Photo %s: %.0f ms", path.name, (time.monotonic() - request.asked_at) * 1000)
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # --- camera thread ----------------------------------------------------------

    def _run(self) -> None:
        cap: cv2.VideoCapture | None = None
        failed = 0
        try:
            while not self._stop.is_set():
                if cap is None:
                    cap = self._open()
                    if cap is not None:
                        failed = 0
                        continue
                    # Say it once, then only now and then: the booth may wait for hours.
                    if failed % 60 == 0:
                        log.error("No camera found, still looking. See lsusb and ls /dev/video*")
                    failed += 1
                    self._stop.wait(_REOPEN_DELAY_S)
                    continue
                self._stream(cap)
                cap.release()
                cap = None
        finally:
            if cap is not None:
                cap.release()

    def _stream(self, cap: cv2.VideoCapture) -> None:
        """Read frames until the camera fails or the booth closes."""
        bad, good_at = 0, time.monotonic()
        next_preview = 0.0
        while not self._stop.is_set():
            started = time.monotonic()
            data = _grab(cap)
            if data is None or (data.ndim != 3 and not _is_complete_jpeg(data)):
                bad += 1
                if bad >= _MAX_BAD_READS or time.monotonic() - good_at > _READY_WINDOW_S:
                    log.warning("The camera stopped sending pictures, opening it again")
                    return
                continue
            bad = 0
            now = good_at = self._last_frame_at = time.monotonic()
            request = self._request
            if request is not None and started >= request.asked_at and request.data is None:
                request.data = data
                request.done.set()
            if now >= next_preview:
                # Keeps the average rate, without a burst after a pause.
                next_preview = max(next_preview + self._interval, now - self._interval)
                self._show(data)

    def _show(self, data: np.ndarray) -> None:
        if self._callback is None and not self._measuring:
            return  # nobody is looking, so there is no need to decode it
        frame = data if data.ndim == 3 else cv2.imdecode(data, _reduced_mode(self._size[0]))
        if frame is None:
            return
        with self._new_preview:
            self._brightness.append(float(frame[::16, ::16].mean()))
            self._new_preview.notify_all()
        callback = self._callback
        if callback is not None:
            try:
                callback(cv2.flip(frame, 1) if self._mirror else frame)
            except Exception:
                log.exception("A preview frame could not be shown")

    def _open(self) -> cv2.VideoCapture | None:
        wanted = cv2.VideoWriter_fourcc(*self._fourcc[:4].ljust(4))
        formats = list(dict.fromkeys([wanted, _MJPG, 0]))
        attempts = [(device, code) for device in self._candidates() for code in formats]
        if self._worked in attempts:
            attempts.remove(self._worked)
            attempts.insert(0, self._worked)
        for device, code in attempts:
            if self._stop.is_set():
                break
            try:
                cap = self._try(device, code)
            except Exception as exc:
                log.debug("Camera %s: %s", device, exc)
                continue
            if cap is not None:
                self._worked = (device, code)
                return cap
        return None

    def _candidates(self) -> list[str | int]:
        devices = list_video_devices()
        chosen = self._device
        if chosen in (None, "", "auto"):
            return devices
        if str(chosen).isdigit():
            chosen = int(chosen)
        # A camera that moved to another number is better than no camera.
        return [chosen, *(d for d in devices if d not in (chosen, f"/dev/video{chosen}"))]

    def _try(self, device: str | int, code: int) -> cv2.VideoCapture | None:
        cap = cv2.VideoCapture(device, cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_V4L2)
        if not cap.isOpened():
            cap.release()
            return None
        if code:
            cap.set(cv2.CAP_PROP_FOURCC, code)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._size[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._size[1])
        cap.set(cv2.CAP_PROP_FPS, 30)
        compressed = int(cap.get(cv2.CAP_PROP_FOURCC)) == _MJPG
        if compressed:
            cap.set(cv2.CAP_PROP_CONVERT_RGB, 0)
        data = _grab(cap)
        if data is None:
            data = _grab(cap)  # some cameras need a moment to start
        if data is None:
            cap.release()
            return None
        if data.ndim != 3 and not _is_jpeg(data):
            # Raw frames in a format that only OpenCV knows how to read.
            cap.set(cv2.CAP_PROP_CONVERT_RGB, 1)
        log.info(
            "Camera %s: %dx%d, %.0f frames/s, %s",
            device,
            cap.get(cv2.CAP_PROP_FRAME_WIDTH),
            cap.get(cv2.CAP_PROP_FRAME_HEIGHT),
            cap.get(cv2.CAP_PROP_FPS),
            "MJPEG" if compressed else "uncompressed",
        )
        return cap


def _grab(cap: cv2.VideoCapture) -> np.ndarray | None:
    try:
        ok, data = cap.read()
    except cv2.error as exc:
        log.warning("Camera: %s", exc)
        return None
    if not ok or data is None or data.size == 0:
        return None
    return data if data.ndim == 3 and data.shape[2] == 3 else data.reshape(-1)


def _is_jpeg(data: np.ndarray) -> bool:
    return data.size > 1000 and data[0] == 0xFF and data[1] == 0xD8


def _is_complete_jpeg(data: np.ndarray) -> bool:
    """A frame cut short on a busy USB bus has no end marker, and half of it is grey."""
    return _is_jpeg(data) and b"\xff\xd9" in data[-4096:].tobytes()


def _as_file(data: np.ndarray) -> bytes | None:
    """The frame as it can be saved. Some cameras leave out a table that files need."""
    raw = data.tobytes()
    return raw[: raw.rindex(b"\xff\xd9") + 2] if b"\xff\xc4" in raw[:4096] else None


def _reduced_mode(width: int) -> int:
    for factor, mode in (
        (8, cv2.IMREAD_REDUCED_COLOR_8),
        (4, cv2.IMREAD_REDUCED_COLOR_4),
        (2, cv2.IMREAD_REDUCED_COLOR_2),
    ):
        if width / factor >= _PREVIEW_WIDTH:
            return mode
    return cv2.IMREAD_COLOR
