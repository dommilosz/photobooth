"""Prints one sheet after another, and keeps every sheet until it is on paper.

CUPS stops a queue when the paper or the ink runs out, and then waits for somebody with a
keyboard. This queue waits for somebody with paper: it starts the printer again by itself
every few seconds. Sheets that are still waiting survive a restart of the booth.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from photobooth.backends.printer import PrinterBackend, PrinterError, PrinterState
from photobooth.fsutil import write_text_atomic

log = logging.getLogger(__name__)

# What can be wrong, in the words of the screens (i18n: "printer_<problem>").
PROBLEMS = ("paper", "ink", "tray", "jam", "mismatch", "off", "missing", "other")

_NOT_THERE = ("off", "missing")
_BUSY_POLL_S = 1.0
_IDLE_POLL_S = 20.0
_RESUME_EVERY_S = 12.0  # how often a stopped printer is started again
_TRUST_AFTER_S = 25.0  # a printer that runs this long has got over its problem
_STALLED_S = 6.0  # CUPS put the sheet aside and would try it again in minutes
_RETRY_S = 15.0  # wait before a rejected sheet is sent again
_MAX_TRIES = 5  # then somebody has to ask for it, so that no paper is wasted
_FORGET_AFTER_S = 30 * 60  # after a restart nobody waits for older sheets any more


@dataclass
class _Job:
    id: int
    sheet: str
    media: str
    added: float
    printer_job: str = ""  # its id at the printer, once it has been handed over
    tries: int = 0


@dataclass(frozen=True)
class PrintStatus:
    jobs: tuple[int, ...] = ()  # sheets that are not out yet, the next one first
    started: float = 0.0  # time.monotonic() when the first of them began, or 0
    problem: str = ""  # "" or one of PROBLEMS
    detail: str = ""
    printed: int = 0  # sheets since the counter was reset


class PrintQueue:
    def __init__(
        self,
        printer: PrinterBackend,
        state_file: Path,
        *,
        seconds_per_sheet: float = 50.0,
        on_change: Callable[[PrintStatus], None] = lambda status: None,
    ) -> None:
        self.seconds_per_sheet = seconds_per_sheet
        self._printer = printer
        self._file = state_file
        self._on_change = on_change
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._closing = False
        self._thread: threading.Thread | None = None
        self._jobs: list[_Job] = []
        self._printed = 0
        self._status = PrintStatus()
        self._last_id = 0
        self._unsaved = False
        self._asked = False  # somebody tapped "try again"
        self._started = 0.0  # when the first sheet began
        self._next_resume = 0.0
        self._next_try = 0.0
        self._stalled_since: float | None = None
        self._running_since = 0.0
        # The driver may call a sheet done while the printer is still moving it.
        self._leaving: tuple[int, float] | None = None
        self._load()

    # --- what the booth uses -----------------------------------------------------

    @property
    def status(self) -> PrintStatus:
        with self._lock:
            return self._status

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="printing", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._closing = True
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None
        self._write()

    def add(self, sheet: Path, media: str, copies: int = 1) -> list[int]:
        """Queue ``copies`` of a sheet. Returns their ids, as they appear in the status."""
        with self._lock:
            new = []
            for _ in range(copies):
                self._last_id += 1
                new.append(_Job(self._last_id, str(sheet), media, time.time()))
            self._jobs += new
            self._save()
        self._publish()
        self._wake.set()
        return [job.id for job in new]

    def retry(self) -> None:
        """Somebody has looked after the printer."""
        self._asked = True
        self._wake.set()

    def clear(self) -> None:
        with self._lock:
            self._jobs.clear()
            self._leaving = None
            self._save()
        self._publish("")
        threading.Thread(target=self._printer.cancel, daemon=True).start()

    def reset_counter(self) -> None:
        with self._lock:
            self._printed = 0
            self._save()
        self._publish()

    def seconds_left(self, job_id: int) -> float | None:
        """Estimate until the sheet is out. None when it is."""
        status = self.status
        if job_id not in status.jobs:
            return None
        gone = time.monotonic() - status.started if status.started else 0.0
        sheets = status.jobs.index(job_id) + 1
        return max(1.0, sheets * self.seconds_per_sheet - min(gone, self.seconds_per_sheet))

    # --- worker --------------------------------------------------------------------

    def _run(self) -> None:
        while not self._closing:
            self._wake.clear()
            try:
                pause = self.step()
            except Exception:
                log.exception("Printing failed, trying again")
                pause = 5.0
            self._wake.wait(pause)

    def step(self) -> float:
        """Do what can be done now. Returns the seconds until there may be more to do."""
        self._write()
        try:
            return self._step()
        finally:
            self._write()

    def _step(self) -> float:
        state = self._printer.state()
        now = time.monotonic()
        with self._lock:
            job = self._jobs[0] if self._jobs else None
            if self._leaving and now >= self._leaving[1]:
                self._leaving = None
        asked, self._asked = self._asked, False
        if job is None:
            if state.problem and state.problem not in _NOT_THERE and asked:
                self._printer.resume()
            self._publish(state.problem if state.problem in _NOT_THERE else "", state.detail)
            return _BUSY_POLL_S if self._leaving else _IDLE_POLL_S
        if job.printer_job:
            return self._watch(job, state, now, asked)
        return self._hand_over(job, state, now, asked)

    def _hand_over(self, job: _Job, state: PrinterState, now: float, asked: bool) -> float:
        if state.problem in _NOT_THERE:
            self._publish(state.problem, state.detail)
            return _BUSY_POLL_S * 2
        if state.jobs:
            # Left from before a restart, or from another program. One sheet at a time: a
            # SELPHY that gets a job while it prints can freeze.
            self._keep_going(state, now, asked)
            return _BUSY_POLL_S
        if asked:
            job.tries = 0
        elif now < self._next_try or job.tries >= _MAX_TRIES:
            return _BUSY_POLL_S
        if not Path(job.sheet).is_file():
            log.error("The sheet %s is gone, not printing it", job.sheet)
            self._remove(job)
            return 0.0
        if state.problem:
            self._printer.resume()
        try:
            printer_job = self._printer.submit(Path(job.sheet), job.media)
        except PrinterError as exc:
            log.error("The sheet was not accepted: %s", exc)
            self._rejected(job, now, "other", str(exc))
            return _BUSY_POLL_S
        with self._lock:
            job.printer_job = printer_job
            self._started = time.monotonic()
            self._save()
        self._stalled_since = None
        self._next_resume = now + _RESUME_EVERY_S
        self._running_since = now
        self._publish()
        return _BUSY_POLL_S

    def _watch(self, job: _Job, state: PrinterState, now: float, asked: bool) -> float:
        if job.printer_job in state.jobs:
            if state.problem in _NOT_THERE:
                # CUPS would wait for minutes. Take the sheet back and send it once the
                # printer is there again.
                self._take_back(job)
                self._publish(state.problem, state.detail)
            else:
                self._keep_going(state, now, asked)
            return _BUSY_POLL_S
        if state.problem and state.problem not in _NOT_THERE:
            self._rejected(job, now, state.problem, state.detail)
            return _BUSY_POLL_S
        expected = self._started + self.seconds_per_sheet
        with self._lock:
            self._printed += 1
            if self._started and now - self._started < self.seconds_per_sheet * 0.6:
                self._leaving = (job.id, expected)
        log.info("Sheet done: %s", Path(job.sheet).name)
        self._remove(job)
        return 0.0

    def _keep_going(self, state: PrinterState, now: float, asked: bool) -> None:
        """The sheet is at the printer. Start the printer again whenever it has stopped."""
        if state.problem:
            self._started = 0.0
            if asked or now >= self._next_resume:
                self._printer.resume()
                self._next_resume = now + _RESUME_EVERY_S
                self._running_since = now
            self._publish(state.problem, state.detail)
            return
        if state.printing:
            self._stalled_since = None
            # It also runs for a few seconds when there is still no paper.
            sure = state.on_paper or now - self._running_since > _TRUST_AFTER_S
            if sure or not self._status.problem:
                with self._lock:
                    self._started = self._started or now
                self._publish("")
            return
        if self._stalled_since is None:
            self._stalled_since = now
        elif now - self._stalled_since > _STALLED_S:
            self._stalled_since = None
            log.warning("CUPS has put the sheet aside (%s), sending it again", state.detail)
            with self._lock:
                job = self._jobs[0] if self._jobs else None
            if job is not None and job.printer_job:
                self._take_back(job)
                self._rejected(job, now, "other", state.detail)
                job.tries = 0  # it never got as far as the paper
            else:
                self._printer.cancel()

    def _take_back(self, job: _Job) -> None:
        self._printer.cancel(job.printer_job)
        with self._lock:
            job.printer_job = ""
            self._started = 0.0
            self._save()

    def _rejected(self, job: _Job, now: float, problem: str, detail: str) -> None:
        log.warning("Sheet rejected (%s): %s", problem, detail)
        self._next_try = now + _RETRY_S
        with self._lock:
            job.printer_job = ""
            job.tries += 1
            self._started = 0.0
            self._save()
        self._publish(problem, detail)

    def _remove(self, job: _Job) -> None:
        with self._lock:
            if job in self._jobs:
                self._jobs.remove(job)
            self._started = 0.0
            self._next_try = 0.0
            self._save()
        self._publish("")

    def _publish(self, problem: str | None = None, detail: str = "") -> None:
        """Tell the screens, if anything changed. ``None`` leaves the problem as it was."""
        with self._lock:
            old = self._status
            ids = tuple(job.id for job in self._jobs)
            started = self._started
            if self._leaving:
                ids = (self._leaving[0], *ids)
                started = self._leaving[1] - self.seconds_per_sheet
            new = PrintStatus(
                jobs=ids,
                started=started if ids else 0.0,
                problem=old.problem if problem is None else problem,
                detail=old.detail if problem is None else detail if problem else "",
                printed=self._printed,
            )
            self._status = new
        if new != old:
            if new.problem and new.problem != old.problem:
                log.warning("Printer: %s (%s)", new.problem, new.detail)
            elif old.problem and not new.problem:
                log.info("Printer: works again")
            self._on_change(new)

    # --- state file ------------------------------------------------------------------

    def _load(self) -> None:
        try:
            data = json.loads(self._file.read_text(encoding="utf-8"))
            jobs = [_Job(**entry) for entry in data["jobs"]]
            self._printed = int(data["printed"])
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError) as exc:
            log.warning("The list of waiting prints cannot be read: %s", exc)
            return
        now = time.time()
        # Without a clock the time may have jumped back, so only the distance counts.
        self._jobs = [job for job in jobs if abs(now - job.added) < _FORGET_AFTER_S]
        self._last_id = max((job.id for job in self._jobs), default=0)
        if self._jobs:
            log.info("%d sheets from before the restart are still to print", len(self._jobs))
        self._publish("")

    def _save(self) -> None:
        """Called with the lock held. The thread of the queue does the writing."""
        self._unsaved = True

    def _write(self) -> None:
        with self._lock:
            if not self._unsaved:
                return
            self._unsaved = False
            data = {"printed": self._printed, "jobs": [asdict(job) for job in self._jobs]}
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            write_text_atomic(self._file, json.dumps(data))
        except OSError as exc:
            log.error("The list of waiting prints was not saved: %s", exc)
