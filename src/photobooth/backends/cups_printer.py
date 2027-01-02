"""Printer behind a CUPS queue, for example a Canon SELPHY with the Gutenprint driver."""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
from pathlib import Path

from photobooth.backends.printer import PrinterBackend, PrinterError, PrinterState

log = logging.getLogger(__name__)

_CMD_TIMEOUT_S = 15
_USB_DEVICES = Path("/sys/bus/usb/devices")
_USB_PRINTER_CLASS = "07"

# What the drivers say (Gutenprint: backend_canonselphy*.c), and what it means for the
# person in front of the printer. The first match wins.
_PROBLEMS = (
    (r"no paper and ink", "paper"),
    (r"incorrect paper|incorrect ink|unknown paper|unknown ink|ink illegal", "mismatch"),
    (r"no paper tray", "tray"),
    (r"ink jam|paper jam", "jam"),
    (r"no ink|ink cassette empty|ink out|ribbon|marker-supply-empty", "ink"),
    (r"no paper|paper feed|paper out|media-empty", "paper"),
    (r"open failure|no matching printers|unable to (open|connect|locate)", "off"),
)
# The last message of a job that CUPS ended without printing it.
_FAILED = re.compile(r"printer error|failure|unable to|unsupported|no matching printers", re.I)
_ON_PAPER = re.compile(r"printing (yellow|magenta|cyan|laminate|overcoat)", re.I)


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    # The answers are parsed, and CUPS translates them to the system language.
    return subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=_CMD_TIMEOUT_S,
        stdin=subprocess.DEVNULL,  # never wait for a password
        env={**os.environ, "LC_ALL": "C.UTF-8"},
    )


def classify(message: str) -> str:
    for pattern, problem in _PROBLEMS:
        if re.search(pattern, message, re.I):
            return problem
    return "other"


def usb_printer_connected() -> bool | None:
    """Is a printer switched on and plugged in? None when this system cannot tell."""
    if not _USB_DEVICES.is_dir():
        return None
    for path in _USB_DEVICES.glob("*/bInterfaceClass"):
        try:
            if path.read_text().strip() == _USB_PRINTER_CLASS:
                return True
        except OSError:
            continue
    return False


class CupsPrinter(PrinterBackend):
    def __init__(self, cfg: dict) -> None:
        if sys.platform != "linux":
            raise RuntimeError("CUPS only on Linux")
        settings = cfg.get("print", {}) or {}
        self._queue = str(settings.get("cups_queue") or "")
        # Without this a sheet that is a little bigger than the paper takes two.
        self._fit_to_page = bool(settings.get("fit_to_page", True))
        self._options = [str(option) for option in settings.get("options") or []]
        self._is_usb: bool | None = None
        log.info("Printer: CUPS queue %r", self._queue)

    def submit(self, sheet: Path, media: str) -> str:
        if not self._queue:
            raise PrinterError("print.cups_queue is empty")
        cmd = ["lp", "-d", self._queue, "-n", "1"]
        if media:
            cmd += ["-o", f"media={media}"]
        cmd += ["-o", "fit-to-page" if self._fit_to_page else "fit-to-page=false"]
        for option in self._options:
            cmd += ["-o", option]
        try:
            result = _run([*cmd, str(sheet)])
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise PrinterError(f"lp: {exc}") from exc
        found = re.search(r"request id is (\S+)", result.stdout)
        if result.returncode != 0 or not found:
            raise PrinterError((result.stderr or result.stdout).strip() or "lp failed")
        log.info("Printing %s as %s", sheet.name, found.group(1))
        return found.group(1)

    def state(self) -> PrinterState:
        if not self._queue:
            return PrinterState(problem="missing", detail="print.cups_queue is empty")
        try:
            printer = _run(["lpstat", "-p", self._queue])
            jobs = _run(["lpstat", "-o", self._queue])
        except (OSError, subprocess.TimeoutExpired) as exc:
            return PrinterState(problem="missing", detail=str(exc))
        if printer.returncode != 0:
            return PrinterState(problem="missing", detail=printer.stderr.strip())
        first, _, rest = printer.stdout.partition("\n")
        message = " ".join(rest.split())
        ids = tuple(line.split()[0] for line in jobs.stdout.splitlines() if line.strip())
        problem = ""
        if self._is_on_usb() and usb_printer_connected() is False:
            problem = "off"
        elif " disabled " in first:
            problem = classify(message)
        elif " is idle" in first and _FAILED.search(message):
            # CUPS gave the sheet up, or put it aside for a few minutes.
            problem = classify(message)
        printing = " now printing " in first
        return PrinterState(
            ids, printing, printing and bool(_ON_PAPER.search(message)), problem, message
        )

    def _is_on_usb(self) -> bool:
        if self._is_usb is None:
            try:
                self._is_usb = "usb" in _run(["lpstat", "-v", self._queue]).stdout.lower()
            except (OSError, subprocess.TimeoutExpired):
                return False
        return self._is_usb

    def resume(self) -> None:
        self._command(["cupsenable", self._queue])

    def cancel(self, job: str = "") -> None:
        self._command(["cancel", job] if job else ["cancel", "-a", self._queue])

    def _command(self, cmd: list[str]) -> None:
        try:
            result = _run(cmd)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.error("%s: %s", cmd[0], exc)
            return
        if result.returncode != 0:
            # For cupsenable the kiosk user has to be in the group lpadmin.
            log.warning("%s: %s", " ".join(cmd), result.stderr.strip())
