from __future__ import annotations

import atexit
import logging
import sys
import threading
from abc import ABC, abstractmethod

log = logging.getLogger(__name__)


class FlashBackend(ABC):
    live: bool = True  # False for a lamp that is switched off or not there
    dimmable: bool = False

    def set_power(self, percent: int) -> None:
        """Brightness from now on, for lamps that can be dimmed."""

    @abstractmethod
    def on(self, safety_ms: int | None = None) -> None:
        """Turn the lamp on. It goes off by itself after a while."""

    @abstractmethod
    def test_pulse(self, ms: int) -> None:
        ...

    @abstractmethod
    def off(self) -> None:
        ...


class TimedFlash(FlashBackend):
    """Lamp with a hard auto-off, so it never sticks on if a capture hangs."""

    def __init__(self, safety_ms: int) -> None:
        self._safety_ms = safety_ms
        self._timer: threading.Timer | None = None
        self._timer_lock = threading.Lock()
        atexit.register(self.off)

    @abstractmethod
    def _switch(self, on: bool) -> None:
        """Drive the hardware. May raise when the lamp is unreachable."""

    def _cancel_timer(self) -> None:
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def on(self, safety_ms: int | None = None) -> None:
        limit = self._safety_ms if safety_ms is None else max(100, int(safety_ms))
        with self._timer_lock:
            self._cancel_timer()
            # Armed first: even if switching on fails half-way, "off" still follows.
            self._timer = threading.Timer(limit / 1000.0, self.off)
            self._timer.daemon = True
            self._timer.start()
            self._switch(True)

    def test_pulse(self, ms: int) -> None:
        self.on(safety_ms=ms)

    def off(self) -> None:
        with self._timer_lock:
            self._cancel_timer()
            try:
                self._switch(False)
            except Exception as exc:
                log.error("Could not switch the flash off: %s", exc)


def create_flash(cfg: dict) -> FlashBackend:
    flash_cfg = cfg.get("flash", {})
    if not flash_cfg.get("enabled", True):
        from photobooth.backends.mock_flash import MockFlash

        return MockFlash()

    backend = str(flash_cfg.get("backend", "gpio")).strip().lower()
    if backend in ("serial", "usb", "usb_serial"):
        try:
            from photobooth.backends.serial_flash import SerialFlash

            return SerialFlash(flash_cfg)
        except Exception:
            log.exception("Serial flash init failed — using mock")
            from photobooth.backends.mock_flash import MockFlash

            return MockFlash()

    if backend == "mock" or (backend == "gpio" and sys.platform != "linux"):
        from photobooth.backends.mock_flash import MockFlash

        return MockFlash()

    try:
        from photobooth.backends.gpio_flash import GpioFlash

        return GpioFlash(flash_cfg)
    except Exception:
        log.exception("GPIO flash init failed — using mock")
        from photobooth.backends.mock_flash import MockFlash

        return MockFlash()
