from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

from photobooth.backends.camera import CameraBackend

log = logging.getLogger(__name__)

_READY_WINDOW_S = 3.0  # no frame for this long means "camera not available"
_REOPEN_DELAY_S = 2.0
_STOP_TIMEOUT_S = 12.0  # OpenCV gives up on a silent V4L2 device after 10 s


def list_video_devices() -> list[str | int]:
    """Return candidate V4L2 device paths (preferred) or indices."""
    paths = sorted(Path("/dev").glob("video*"), key=lambda p: (len(p.name), p.name))
    if paths:
        return [str(p) for p in paths]
    return list(range(0, 6))


def _fourcc_code(name: str) -> int:
    name = (name or "MJPG")[:4].ljust(4)
    return cv2.VideoWriter_fourcc(*name)


class V4l2Camera(CameraBackend):
    def __init__(self, cfg: dict) -> None:
        cam = cfg.get("camera", {})
        self._device_cfg = cam.get("device", "auto")
        self._fourcc = str(cam.get("fourcc", "MJPG") or "").strip()
        self._preview_size = tuple(cam.get("preview_size", [640, 480]))
        self._still_size = tuple(cam.get("still_size", [1920, 1080]))
        self._mirror = bool(cam.get("mirror", True))
        self._mirror_still = bool(cam.get("mirror_still", self._mirror))
        self._preview_fps = max(1, int(cam.get("preview_fps", 12)))
        self._still_warmup_frames = max(1, int(cam.get("still_warmup_frames", 3)))
        self._opened_device: str | int | None = None
        self._opened_fourcc: str = self._fourcc or "MJPG"
        self._still_cap: Optional[cv2.VideoCapture] = None
        self._callback: Optional[Callable[[np.ndarray], None]] = None
        # Guards the preview thread and the still handle; the device has one user at a time.
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._preview_wanted = False
        self._last_frame_at = float("-inf")

    def _device_candidates(self) -> list[str | int]:
        raw = self._device_cfg
        if raw in (None, "", "auto"):
            return list_video_devices()
        if isinstance(raw, str) and raw.startswith("/dev/"):
            rest = [d for d in list_video_devices() if d != raw]
            return [raw, *rest]
        try:
            idx = int(raw)
        except (TypeError, ValueError):
            log.warning("Invalid camera.device=%r, probing auto", raw)
            return list_video_devices()
        rest = [d for d in list_video_devices() if d != idx and d != f"/dev/video{idx}"]
        return [idx, *rest]

    def _fourcc_candidates(self) -> list[str]:
        preferred = self._fourcc.upper() if self._fourcc else "MJPG"
        out: list[str] = []
        for code in (preferred, "MJPG", "YUYV", "YUY2", ""):
            if code not in out:
                out.append(code)
        return out

    def _try_open(
        self,
        device: str | int,
        fourcc: str,
        size: tuple[int, int],
        *,
        verify_frame: bool = True,
    ) -> Optional[cv2.VideoCapture]:
        api = cv2.CAP_DSHOW if _is_windows() else cv2.CAP_V4L2
        cap = cv2.VideoCapture(device, api)
        if not cap.isOpened():
            cap.release()
            return None
        if fourcc:
            cap.set(cv2.CAP_PROP_FOURCC, _fourcc_code(fourcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        if verify_frame:
            ok, frame = cap.read()
            if not ok or frame is None or getattr(frame, "size", 0) == 0:
                # Many Pi USB cams expose /dev/video0 as metadata-only.
                cap.release()
                return None
        return cap

    def _open(self, size: tuple[int, int] | None = None) -> cv2.VideoCapture:
        size = size or self._preview_size
        devices = self._device_candidates()
        fourccs = self._fourcc_candidates()
        log.debug("Camera probe devices=%s fourccs=%s size=%s", devices, fourccs, size)

        # Prefer previously working combo when reopening for stills/preview restart.
        ordered_devices = list(devices)
        if self._opened_device is not None and self._opened_device in ordered_devices:
            ordered_devices.remove(self._opened_device)
            ordered_devices.insert(0, self._opened_device)

        last_err = "no candidates"
        for device in ordered_devices:
            for fourcc in fourccs:
                try:
                    cap = self._try_open(device, fourcc, size, verify_frame=True)
                except Exception as exc:
                    last_err = f"{device}/{fourcc or 'default'}: {exc}"
                    log.debug("Camera open failed %s", last_err)
                    continue
                if cap is None:
                    last_err = f"{device}/{fourcc or 'default'}: opened but no frames"
                    continue
                self._opened_device = device
                self._opened_fourcc = fourcc or "default"
                actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                log.info(
                    "Camera ready device=%s fourcc=%s requested=%sx%s actual=%sx%s",
                    device,
                    self._opened_fourcc,
                    size[0],
                    size[1],
                    actual_w,
                    actual_h,
                )
                return cap

        hint = (
            "Check: lsusb; ls -l /dev/video*; v4l2-ctl --list-devices; "
            "user in 'video' group; powered USB hub on Pi Zero."
        )
        raise RuntimeError(f"Cannot open camera ({last_err}). {hint}")

    def _open_fast(self, size: tuple[int, int]) -> cv2.VideoCapture:
        """Prefer the last working device/fourcc — much faster than a full probe."""
        if self._opened_device is not None:
            fourcc = "" if self._opened_fourcc in ("", "default") else self._opened_fourcc
            try:
                cap = self._try_open(self._opened_device, fourcc, size, verify_frame=True)
            except Exception:
                cap = None
            if cap is not None:
                actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                log.info(
                    "Camera fast-open device=%s fourcc=%s requested=%sx%s actual=%sx%s",
                    self._opened_device,
                    self._opened_fourcc,
                    size[0],
                    size[1],
                    actual_w,
                    actual_h,
                )
                return cap
        return self._open(size)

    def is_ready(self) -> bool:
        return time.monotonic() - self._last_frame_at < _READY_WINDOW_S

    def start_preview(self) -> None:
        """Start the preview thread. It keeps trying until a camera shows up."""
        with self._lock:
            self._preview_wanted = True
            self._start_preview_locked()

    def _start_preview_locked(self) -> None:
        if self._thread is not None or not self._preview_wanted:
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, args=(self._stop,), daemon=True)
        self._thread.start()

    def _stop_preview_locked(self, timeout: float = _STOP_TIMEOUT_S) -> None:
        thread, self._thread = self._thread, None
        if thread is None:
            return
        self._stop.set()
        thread.join(timeout=timeout)
        if thread.is_alive():
            # Stuck inside the driver; it lets go of the device once the read returns.
            log.warning("Preview thread did not stop within %.0fs", timeout)

    def _loop(self, stop: threading.Event) -> None:
        """Owns the preview handle: opens, reads, reopens and releases it."""
        interval = 1.0 / float(self._preview_fps)
        cap: Optional[cv2.VideoCapture] = None
        failed_opens = 0
        failed_reads = 0
        try:
            while not stop.is_set():
                if cap is None:
                    try:
                        cap = self._open_fast(self._preview_size)
                        failed_opens = 0
                    except Exception as exc:
                        # Say it once, then only now and then: the booth may wait for hours.
                        if failed_opens % 60 == 0:
                            log.error("Camera not available, still trying: %s", exc)
                        failed_opens += 1
                        stop.wait(_REOPEN_DELAY_S)
                    continue
                started = time.monotonic()
                frame = _read_frame(cap)
                if frame is None:
                    failed_reads += 1
                    if failed_reads >= 8:
                        log.warning("Camera stopped sending frames, reopening it")
                        cap.release()
                        cap = None
                        failed_reads = 0
                    else:
                        stop.wait(0.05)
                    continue
                failed_reads = 0
                self._last_frame_at = time.monotonic()
                if self._mirror:
                    frame = cv2.flip(frame, 1)
                cb = self._callback
                if cb:
                    cb(frame)
                stop.wait(max(0.0, interval - (time.monotonic() - started)))
        finally:
            if cap is not None:
                cap.release()

    def set_mirror(self, enabled: bool) -> None:
        self._mirror = enabled

    def set_frame_callback(self, callback: Callable[[np.ndarray], None]) -> None:
        self._callback = callback

    def _release_still_locked(self) -> None:
        if self._still_cap is not None:
            self._still_cap.release()
            self._still_cap = None

    def _prepare_still_locked(self) -> None:
        t0 = time.monotonic()
        self._stop_preview_locked()
        self._release_still_locked()
        cap = self._open_fast(self._still_size)
        for _ in range(self._still_warmup_frames):
            _read_frame(cap)
        self._still_cap = cap
        log.info("Still prepared in %.0fms", (time.monotonic() - t0) * 1000.0)

    def prepare_still(self) -> None:
        """Stop preview, open still resolution, warm up frames — before flash."""
        with self._lock:
            self._prepare_still_locked()

    def resume_preview(self) -> None:
        with self._lock:
            self._release_still_locked()
            self._start_preview_locked()

    def capture_still(self, path: str) -> bool:
        with self._lock:
            if self._still_cap is None:
                self._prepare_still_locked()
            t0 = time.monotonic()
            # One flush + grab keeps latency low while avoiding a stale buffer frame.
            _read_frame(self._still_cap)
            frame = _read_frame(self._still_cap)
            log.info("Still grab took %.0fms", (time.monotonic() - t0) * 1000.0)
        if frame is None:
            return False
        if self._mirror_still:
            frame = cv2.flip(frame, 1)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        return cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

    def stop(self) -> None:
        with self._lock:
            self._preview_wanted = False
            self._stop_preview_locked(timeout=2)
            self._release_still_locked()


def _read_frame(cap: cv2.VideoCapture) -> Optional[np.ndarray]:
    try:
        ok, frame = cap.read()
    except cv2.error as exc:
        log.warning("Camera read error: %s", exc)
        return None
    if not ok or frame is None or getattr(frame, "size", 0) == 0:
        return None
    return frame


def _is_windows() -> bool:
    import sys

    return sys.platform == "win32"
