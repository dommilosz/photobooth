"""Printer for trying the booth without one: it copies the sheets to a folder."""

from __future__ import annotations

import logging
import shutil
import time
from datetime import datetime
from pathlib import Path

from photobooth.backends.printer import PrinterBackend, PrinterError, PrinterState
from photobooth.paths import data_dir

log = logging.getLogger(__name__)


class FilePrinter(PrinterBackend):
    def __init__(self, cfg: dict) -> None:
        self._folder = data_dir(cfg, "prints_dir") / "printed"
        # Takes as long as a real sheet, so that the screens can be tried too.
        self._seconds = float(cfg.get("print", {}).get("seconds_per_sheet", 50))
        self._busy_until = 0.0
        self._job = ""

    def submit(self, sheet: Path, media: str) -> str:
        name = f"{datetime.now():%Y%m%d_%H%M%S_%f}_{sheet.name}"
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sheet, self._folder / name)
        except OSError as exc:
            raise PrinterError(str(exc)) from exc
        log.info("Printed to %s", self._folder / name)
        self._job, self._busy_until = name, time.monotonic() + self._seconds
        return name

    def state(self) -> PrinterState:
        busy = time.monotonic() < self._busy_until
        return PrinterState(jobs=(self._job,) if busy else (), printing=busy, on_paper=busy)

    def cancel(self, job: str = "") -> None:
        self._busy_until = 0.0
