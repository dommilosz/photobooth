from __future__ import annotations

import os
import sys

import pytest

from photobooth.backends.cups_printer import CupsPrinter

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="CUPS only")


@pytest.fixture
def cups(tmp_path, monkeypatch):
    """Fake ``lp`` and ``lpstat``. ``jobs`` holds how many more polls see a running job."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log, jobs = tmp_path / "lp.log", tmp_path / "jobs"
    log.touch()
    jobs.write_text("0")
    scripts = {
        "lp": f'echo "$*" >> {log}; echo "request id is Selphy-7"',
        "lpstat": (
            f'if [ "$1" = -o ]; then n=$(cat {jobs}); '
            f'if [ "$n" -gt 0 ]; then echo $((n-1)) > {jobs}; echo "Selphy-6 pi 1024"; fi; '
            'else echo "printer Selphy is idle. enabled since today"; fi'
        ),
    }
    for name, body in scripts.items():
        script = bin_dir / name
        script.write_text(f"#!/bin/sh\n{body}\n")
        script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr("photobooth.backends.cups_printer.time.sleep", lambda _s: None)
    return log, jobs


@pytest.fixture
def printer(cfg):
    cfg["print"]["cups_queue"] = "Selphy"
    return CupsPrinter(cfg)


def test_print_command(cups, printer, photo):
    sheet = photo("sheet.jpg")
    assert printer.is_ready()
    assert printer.print_image(sheet, "Postcard")
    assert cups[0].read_text() == f"-d Selphy -n 1 -o media=Postcard -o fit-to-page {sheet}\n"


def test_next_job_waits_for_the_running_one(cups, printer, photo):
    log, jobs = cups
    jobs.write_text("3")
    assert printer.print_image(photo())
    assert jobs.read_text().strip() == "0"
    assert len(log.read_text().splitlines()) == 1


def test_stuck_queue_gets_no_second_job(cups, cfg, photo):
    log, jobs = cups
    jobs.write_text("1000000")
    cfg["print"].update(cups_queue="Selphy", busy_timeout_sec=0)
    assert not CupsPrinter(cfg).print_image(photo())
    assert log.read_text() == ""


def test_missing_cups_is_reported_not_raised(tmp_path, monkeypatch, printer, photo):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert not printer.is_ready()
    assert not printer.print_image(photo())
