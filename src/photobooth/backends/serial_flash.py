from __future__ import annotations

import logging
import threading
import time

from photobooth.backends.flash import TimedFlash

log = logging.getLogger(__name__)


class SerialFlash(TimedFlash):
    """USB serial lamp controller.

    Sends ASCII commands ``D <power>\\n`` (on) and ``D 0\\n`` (off).

    The port is opened on demand and reopened after an error, so the controller may
    be plugged in late or replugged during an event.
    """

    dimmable = True

    def __init__(self, cfg: dict) -> None:
        import serial

        self._serial = serial
        self._port = str(cfg.get("serial_port") or cfg.get("port") or "").strip()
        if not self._port:
            raise ValueError("flash.serial_port is required for backend=serial")
        self._baud = int(cfg.get("serial_baud", cfg.get("baudrate", 115200)))
        self._power = max(0, int(cfg.get("power", 100)))
        self._off_power = max(0, int(cfg.get("off_power", 0)))
        self._ser = None
        self._ser_lock = threading.Lock()
        super().__init__(int(cfg.get("safety_ms", 5000)))
        self.off()

    def set_power(self, percent: int) -> None:
        self._power = max(0, int(percent))

    def _open(self) -> None:
        self._ser = self._serial.Serial(
            port=self._port,
            baudrate=self._baud,
            timeout=1.0,
            write_timeout=1.0,
        )
        # Give USB-CDC adapters a moment after open.
        time.sleep(0.15)
        log.info("SerialFlash ready port=%s baud=%s power=%s", self._port, self._baud, self._power)

    def _close(self) -> None:
        ser, self._ser = self._ser, None
        if ser is not None:
            try:
                ser.close()
            except Exception:
                log.debug("Closing the serial port failed", exc_info=True)

    def _write(self, line: bytes) -> None:
        if self._ser is None:
            self._open()
        self._ser.write(line)
        self._ser.flush()

    def _switch(self, on: bool) -> None:
        line = f"D {self._power if on else self._off_power}\n".encode("ascii")
        with self._ser_lock:
            was_open = self._ser is not None
            try:
                self._write(line)
            except Exception:
                self._close()
                if not was_open:
                    raise
                # A stale handle after replugging: one more try on a fresh port.
                try:
                    self._write(line)
                except Exception:
                    self._close()
                    raise
        log.debug("SerialFlash → %r", line)
