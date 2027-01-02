from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)


class PrinterError(RuntimeError):
    """A sheet could not be handed to the printer."""


@dataclass(frozen=True)
class PrinterState:
    jobs: tuple[str, ...] = ()  # sheets the printer system still has, by their ids
    printing: bool = False  # it works on one of them right now
    on_paper: bool = False  # and is known to be past the point where paper can be missing
    # Why nothing comes out: "", or a key of print_queue.PROBLEMS.
    problem: str = ""
    detail: str = ""  # what the printer says itself, in English


class PrinterBackend(ABC):
    @abstractmethod
    def submit(self, sheet: Path, media: str) -> str:
        """Hand over one sheet. Returns the id of the job or raises PrinterError."""

    @abstractmethod
    def state(self) -> PrinterState: ...

    def resume(self) -> None:
        """Go on after somebody has looked after the printer."""

    def cancel(self, job: str = "") -> None:
        """Forget one job, or all of them."""


def create_printer(cfg: dict, dev: bool = False) -> PrinterBackend:
    from photobooth.backends.file_printer import FilePrinter

    if dev:
        return FilePrinter(cfg)
    try:
        from photobooth.backends.cups_printer import CupsPrinter

        return CupsPrinter(cfg)
    except Exception as exc:
        log.warning("No CUPS printer (%s), prints are saved as files", exc)
        return FilePrinter(cfg)
