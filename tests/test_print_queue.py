"""The queue against a made-up printer, with a clock that the test moves."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from photobooth import print_queue
from photobooth.backends.printer import PrinterBackend, PrinterError, PrinterState
from photobooth.print_queue import PrintQueue

SHEET_S = 50


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class Printer(PrinterBackend):
    """Behaves like CUPS with a SELPHY: it stops when something is missing."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.trouble = ""  # what is wrong with the real printer
        self.refuses = False  # the driver rejects every sheet
        self.stopped = ""  # the problem that CUPS stopped the queue for
        self.jobs: list[tuple[str, str]] = []
        self.began = 0.0
        self.out: list[str] = []
        self.cancelled: list[str] = []
        self.resumed: list[float] = []
        self.count = 0

    def submit(self, sheet, media) -> str:
        if self.refuses:
            raise PrinterError("lp: no such file")
        self.count += 1
        self.jobs.append((f"job-{self.count}", sheet.name))
        self.began = self.clock()
        return f"job-{self.count}"

    def state(self) -> PrinterState:
        ids = tuple(job for job, _ in self.jobs)
        if self.trouble in ("off", "missing"):
            return PrinterState(ids, problem=self.trouble)
        if self.jobs and not self.stopped and self.trouble and self.clock() - self.began > 4:
            self.stopped = self.trouble  # it notices only when it pulls the paper in
        if self.stopped:
            return PrinterState(ids, problem=self.stopped)
        if self.jobs and self.clock() - self.began >= SHEET_S:
            self.out.append(self.jobs.pop(0)[1])
            return PrinterState()
        return PrinterState(ids, printing=bool(ids), on_paper=self.clock() - self.began > 10)

    def resume(self) -> None:
        self.resumed.append(self.clock())
        self.stopped, self.began = "", self.clock()

    def cancel(self, job: str = "") -> None:
        self.cancelled.append(job)
        self.jobs = [entry for entry in self.jobs if job and entry[0] != job]


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(print_queue, "time", SimpleNamespace(monotonic=clock, time=clock))
    return clock


@pytest.fixture
def printer(clock):
    return Printer(clock)


@pytest.fixture
def make_queue(printer, tmp_path):
    return lambda: PrintQueue(printer, tmp_path / "queue.json", seconds_per_sheet=SHEET_S)


@pytest.fixture
def queue(make_queue):
    return make_queue()


@pytest.fixture
def sheet(tmp_path):
    def make(name: str):
        path = tmp_path / name
        path.write_bytes(b"jpeg")
        return path

    return make


def run(queue, clock, seconds: float) -> None:
    """Let the queue work, like its thread does."""
    end = clock.now + seconds
    while clock.now < end:
        clock.now += max(0.05, min(queue.step(), 1.0))


def test_one_sheet_after_the_other(queue, printer, clock, sheet):
    first, second = queue.add(sheet("a"), "Postcard"), queue.add(sheet("b"), "Postcard", copies=2)
    run(queue, clock, 5)
    assert len(printer.jobs) == 1
    assert queue.status.jobs == (*first, *second)
    assert 40 < queue.seconds_left(first[0]) < 50
    assert 140 < queue.seconds_left(second[1]) < 150
    run(queue, clock, 170)
    assert printer.out == ["a", "b", "b"]
    assert queue.status.jobs == () and queue.status.printed == 3
    assert queue.seconds_left(first[0]) is None


def test_goes_on_by_itself_after_a_refill(queue, printer, clock, sheet):
    printer.trouble = "paper"
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 60)
    assert queue.status.problem == "paper" and len(queue.status.jobs) == 1
    assert len(printer.resumed) >= 3  # it keeps trying
    printer.trouble = ""
    run(queue, clock, 20)
    assert queue.status.problem == ""
    run(queue, clock, 60)
    assert printer.out == ["a"] and queue.status.printed == 1


def test_message_stays_until_the_printer_is_known_to_print(queue, printer, clock, sheet):
    printer.trouble = "paper"
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 10)
    for _ in range(60):  # every attempt looks like printing for a few seconds
        run(queue, clock, 1)
        assert queue.status.problem == "paper"


def test_try_again_does_not_wait(queue, printer, clock, sheet):
    printer.trouble = "ink"
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 8)
    before = len(printer.resumed)
    printer.trouble = ""
    queue.retry()
    queue.step()
    assert len(printer.resumed) == before + 1


def test_printer_switched_off_during_a_sheet(queue, printer, clock, sheet):
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 20)
    printer.trouble = "off"
    run(queue, clock, 300)
    assert queue.status.problem == "off" and not printer.jobs
    printer.trouble = ""
    run(queue, clock, 70)
    assert printer.out == ["a"] and queue.status.problem == ""


def test_rejected_sheet_waits_for_somebody_in_the_end(queue, printer, clock, sheet):
    printer.refuses = True
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 1000)
    assert queue.status.problem == "other" and len(queue.status.jobs) == 1
    printer.refuses = False
    run(queue, clock, 100)
    assert not printer.out
    queue.retry()
    run(queue, clock, 70)
    assert printer.out == ["a"]


def test_missing_file_does_not_block_the_others(queue, printer, clock, sheet, tmp_path):
    queue.add(tmp_path / "gone", "Postcard")
    queue.add(sheet("b"), "Postcard")
    run(queue, clock, 70)
    assert printer.out == ["b"]


def test_waiting_sheets_survive_a_restart(queue, make_queue, printer, clock, sheet):
    printer.trouble = "off"
    queue.add(sheet("a"), "Postcard")
    queue.add(sheet("b"), "Postcard")
    queue.step()
    printer.trouble = ""
    again = make_queue()
    run(again, clock, 120)
    assert printer.out == ["a", "b"]


def test_sheet_in_the_printer_is_not_sent_twice(queue, make_queue, printer, clock, sheet):
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 10)
    again = make_queue()  # the booth starts again while the printer works
    run(again, clock, 120)
    assert printer.out == ["a"] and printer.count == 1 and again.status.printed == 1


def test_old_sheets_are_forgotten_after_a_restart(queue, make_queue, printer, clock, sheet):
    printer.trouble = "off"
    queue.add(sheet("a"), "Postcard")
    queue.step()
    clock.now += 3600
    assert make_queue().status.jobs == ()


def test_damaged_list_does_not_stop_the_booth(make_queue, tmp_path):
    (tmp_path / "queue.json").write_text('{"jobs": [{"id"')
    assert make_queue().status.jobs == ()


def test_clear(queue, printer, clock, sheet):
    queue.add(sheet("a"), "Postcard", copies=3)
    run(queue, clock, 10)
    queue.clear()
    assert queue.status.jobs == ()
    run(queue, clock, 100)
    assert printer.out == []


def test_changes_are_reported(printer, clock, sheet, tmp_path):
    seen = []
    queue = PrintQueue(printer, tmp_path / "q.json", seconds_per_sheet=SHEET_S, on_change=seen.append)
    printer.trouble = "paper"
    queue.add(sheet("a"), "Postcard")
    run(queue, clock, 30)
    assert [status.problem for status in seen].count("paper") == 1
