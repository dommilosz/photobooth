from __future__ import annotations

import logging
import threading

from photobooth.backends.flash import FlashBackend

log = logging.getLogger(__name__)


class MockFlash(FlashBackend):
    live = False

    def on(self, safety_ms: int | None = None) -> None:
        log.info("FLASH ON (safety=%s)", safety_ms)

    def test_pulse(self, ms: int) -> None:
        log.info("FLASH TEST %dms", ms)
        threading.Timer(ms / 1000.0, self.off).start()

    def off(self) -> None:
        log.info("FLASH OFF")
