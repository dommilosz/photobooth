from __future__ import annotations

from photobooth.backends.flash import TimedFlash


class GpioFlash(TimedFlash):
    def __init__(self, cfg: dict) -> None:
        from gpiozero import OutputDevice

        pin = int(cfg.get("gpio_pin", 17))
        active_high = bool(cfg.get("active_high", True))
        self._device = OutputDevice(pin, active_high=active_high, initial_value=False)
        super().__init__(int(cfg.get("safety_ms", 5000)))

    def _switch(self, on: bool) -> None:
        if on:
            self._device.on()
        else:
            self._device.off()
