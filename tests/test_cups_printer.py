"""What CUPS says, recorded with a test printer, and what the booth makes of it."""

from __future__ import annotations

import os
import sys

import pytest

from photobooth.backends import cups_printer
from photobooth.backends.cups_printer import CupsPrinter
from photobooth.backends.printer import PrinterError, PrinterState

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="CUPS only")

SINCE = "since Sat Jan  2 15:07:15 2027"
JOB = f"Selphy-7           pi             33792   {SINCE[6:]}\n"


@pytest.fixture
def cups(tmp_path, monkeypatch):
    """Commands that say what the test wants and note how they were called."""
    folder = tmp_path / "bin"
    folder.mkdir()
    files = {name: tmp_path / name for name in ("calls", "printer", "jobs", "device")}
    files["calls"].touch()
    files["device"].write_text("device for Selphy: gutenprint53+usb://canon-cp1500/1234\n")
    files["jobs"].touch()
    scripts = {
        "lp": 'echo "request id is Selphy-7 (1 file(s))"',
        "lpstat": f'case "$1" in -p) cat {files["printer"]};; -o) cat {files["jobs"]};; '
        f'-v) cat {files["device"]};; esac',
        "cupsenable": "true",
        "cancel": "true",
    }
    for name, body in scripts.items():
        script = folder / name
        script.write_text(f'#!/bin/sh\necho "{name} $*" >> {files["calls"]}\n{body}\n')
        script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(cups_printer, "usb_printer_connected", lambda: True)
    return files


@pytest.fixture
def printer(cfg):
    cfg["print"]["cups_queue"] = "Selphy"
    return CupsPrinter(cfg)


@pytest.mark.parametrize(
    "first, message, printing, on_paper, problem",
    [
        (f"printer Selphy is idle.  enabled {SINCE}", "", False, False, ""),
        # A finished job leaves its last message behind.
        (f"printer Selphy is idle.  enabled {SINCE}", "Print complete", False, False, ""),
        (
            f"printer Selphy now printing Selphy-7.  enabled {SINCE}",
            "Waiting for printer idle", True, False, "",
        ),
        (
            f"printer Selphy now printing Selphy-7.  enabled {SINCE}",
            "Printer state: Printing YELLOW", True, True, "",
        ),
        (
            f"printer Selphy disabled {SINCE} -",
            "Printer error: Paper Feed (No Paper?) (02)", False, False, "paper",
        ),
        (
            f"printer Selphy disabled {SINCE} -",
            "Printer error: Ink Cassette Empty (06)", False, False, "ink",
        ),
        (
            f"printer Selphy disabled {SINCE} -",
            "Printer error: No Paper Tray (03)", False, False, "tray",
        ),
        (f"printer Selphy disabled {SINCE} -", "Printer error: Paper jam (0b)", False, False, "jam"),
        (f"printer Selphy disabled {SINCE} -", "Paused", False, False, "other"),
        # This one cancels the job, and CUPS goes on.
        (
            f"printer Selphy is idle.  enabled {SINCE}",
            "Printer error: Incorrect paper tray and ink for job (0a)", False, False, "mismatch",
        ),
        (
            f"printer Selphy is idle.  enabled {SINCE}",
            "Failure to send data to printer", False, False, "other",
        ),
    ],
)
def test_state(cups, printer, first, message, printing, on_paper, problem):
    cups["printer"].write_text(f"{first}\n\t{message}\n")
    cups["jobs"].write_text(JOB)
    assert printer.state() == PrinterState(("Selphy-7",), printing, on_paper, problem, message)


def test_printer_that_is_not_there(cups, printer, monkeypatch):
    cups["printer"].write_text(f"printer Selphy is idle.  enabled {SINCE}\n")
    monkeypatch.setattr(cups_printer, "usb_printer_connected", lambda: False)
    assert printer.state().problem == "off"


def test_network_printer_is_not_looked_for_on_usb(cups, printer, monkeypatch):
    cups["printer"].write_text(f"printer Selphy is idle.  enabled {SINCE}\n")
    cups["device"].write_text("device for Selphy: ipp://192.168.1.5/ipp/print\n")
    monkeypatch.setattr(cups_printer, "usb_printer_connected", lambda: False)
    assert printer.state().problem == ""


def test_usb_printers_are_found_by_their_class(tmp_path, monkeypatch):
    monkeypatch.setattr(cups_printer, "_USB_DEVICES", tmp_path)
    camera, selphy = tmp_path / "1-1:1.0", tmp_path / "1-2:1.0"
    for folder, kind in ((camera, "0e"), (selphy, "07")):
        folder.mkdir()
        (folder / "bInterfaceClass").write_text(f"{kind}\n")
    assert cups_printer.usb_printer_connected() is True
    (selphy / "bInterfaceClass").unlink()
    assert cups_printer.usb_printer_connected() is False


def test_commands(cups, printer, photo, cfg):
    sheet = photo("sheet.jpg")
    assert printer.submit(sheet, "Postcard") == "Selphy-7"
    printer.resume()
    printer.cancel("Selphy-7")
    printer.cancel()
    assert cups["calls"].read_text().splitlines() == [
        f"lp -d Selphy -n 1 -o media=Postcard -o fit-to-page {sheet}",
        "cupsenable Selphy",
        "cancel Selphy-7",
        "cancel -a Selphy",
    ]
    cfg["print"]["options"] = ["StpBorderless=True"]
    CupsPrinter(cfg).submit(sheet, "Postcard")
    assert f"-o StpBorderless=True {sheet}" in cups["calls"].read_text()


def test_missing_cups_is_reported(tmp_path, monkeypatch, printer, photo):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert printer.state().problem == "missing"
    with pytest.raises(PrinterError):
        printer.submit(photo(), "Postcard")
    printer.resume()  # only logged
