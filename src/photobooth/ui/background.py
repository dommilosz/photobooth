"""Slow work away from the screen, and its results back on it."""

from __future__ import annotations

import logging
import threading
import time
from functools import partial
from typing import Any, Callable

from PyQt5.QtCore import QObject, pyqtSignal

log = logging.getLogger(__name__)

_NAME = "background"  # of every thread that is started here


def quietly(call: Callable[..., Any], *args: Any) -> None:
    """Call something that may have been replaced in the meantime, such as a closed page."""
    try:
        call(*args)
    except RuntimeError as exc:
        if "has been deleted" not in str(exc):  # what PyQt says about such an object
            raise
        log.debug("Too late: %s", exc)


def _start_thread(target: Callable[[], None]) -> None:
    # Daemon threads: a server that does not answer must not keep the booth from closing.
    threading.Thread(target=target, name=_NAME, daemon=True).start()


class Background(QObject):
    """``then`` and ``failed`` are called on the thread that made this object."""

    _ready = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self._closed = False
        self._ready.connect(quietly)

    def run(
        self,
        work: Callable[[], Any],
        then: Callable[[Any], None] | None = None,
        failed: Callable[[Exception], None] | None = None,
    ) -> None:
        if self._closed:
            return

        def target() -> None:
            try:
                result = work()
            except Exception as exc:
                log.exception("Work in the background failed")
                if failed is not None:
                    quietly(self._ready.emit, partial(failed, exc))
                return
            if then is not None:
                quietly(self._ready.emit, partial(then, result))

        _start_thread(target)

    def close(self, seconds: float) -> None:
        """Start nothing new and wait for what is going on, also for ``Latest``.

        A thread that draws while Qt is taken apart would crash the program at its end.
        """
        self._closed = True
        until = time.monotonic() + seconds
        for thread in threading.enumerate():
            if thread.name == _NAME:
                thread.join(max(0.0, until - time.monotonic()))


class Latest(QObject):
    """Does one thing at a time and skips requests that a newer one has overtaken.

    For previews: somebody who taps through all filters waits for the last one only.
    """

    _ready = pyqtSignal(int, object, object)

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._next: tuple[int, Callable[[], Any], Callable[[Any], None]] | None = None
        self._number = 0
        self._running = False
        self._ready.connect(self._deliver)

    def request(self, work: Callable[[], Any], then: Callable[[Any], None]) -> None:
        with self._lock:
            self._number += 1
            self._next = (self._number, work, then)
            if self._running:
                return
            self._running = True
        _start_thread(self._run)

    def drop(self) -> None:
        """Forget what was asked for. Its result will not arrive any more."""
        with self._lock:
            self._number += 1
            self._next = None

    def _run(self) -> None:
        while True:
            with self._lock:
                if self._next is None:
                    self._running = False
                    return
                (number, work, then), self._next = self._next, None
            try:
                result = work()
            except Exception:
                log.exception("A preview failed")
                continue
            quietly(self._ready.emit, number, then, result)

    def _deliver(self, number: int, then: Callable[[Any], None], result: Any) -> None:
        if number == self._number:
            quietly(then, result)
