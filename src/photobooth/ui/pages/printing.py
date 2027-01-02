from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PyQt5.QtCore import QRect, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPixmap
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from photobooth.i18n import tr
from photobooth.ui import theme
from photobooth.ui.pages.page import Page
from photobooth.ui.pictures import to_pixmap
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button

_STRIP_GAP = 14
_QR_SIZE = 150


@dataclass(frozen=True)
class Progress:
    """How far the prints of this session are."""

    waiting: int = 0  # sheets of others that come first
    seconds: float = 0.0  # until the last sheet is out
    sheet: float = 0.0  # 0..1, how far the sheet in the printer is
    problem: str = ""
    done: bool = False


class _SheetView(QWidget):
    """Shows the print as the printer makes it: first yellow, then magenta, then cyan.

    The finished picture is there before and after that.
    """

    def __init__(self) -> None:
        super().__init__()
        self._passes: list[QPixmap] = []
        self._pages = 1
        self._progress = 1.0

    def open(self, page: np.ndarray | None, pages: int) -> None:
        self._pages, self._progress = pages, 1.0
        self._passes = []
        if page is not None:
            yellow, magenta = page.copy(), page.copy()
            yellow[:, :, :2] = 255
            magenta[:, :, 0] = 255
            white = np.full_like(page, 255)
            self._passes = [to_pixmap(p) for p in (white, yellow, magenta, page, page)]
        self.update()

    def set_progress(self, progress: float) -> None:
        progress = min(1.0, progress or 1.0)
        if progress != self._progress:
            self._progress = progress
            self.update()

    def paintEvent(self, _event) -> None:
        if not self._passes:
            return
        painter = QPainter(self)
        step = min(3, int(self._progress * 4))
        part = min(1.0, self._progress * 4 - step)
        before, after = self._passes[step], self._passes[step + 1]
        width, height = before.width(), before.height()
        gap = px(_STRIP_GAP)
        left = (self.width() - width * self._pages - gap * (self._pages - 1)) // 2
        top = (self.height() - height) // 2
        line = round(height * part)
        for page in range(self._pages):
            x = left + page * (width + gap)
            painter.drawPixmap(x, top, before)
            painter.drawPixmap(QRect(x, top, width, line), after, QRect(0, 0, width, line))
        if 0 < self._progress < 1 and step < 3:
            total = width * self._pages + gap * (self._pages - 1)
            painter.fillRect(left, top + line - px(2), total, px(4), QColor(theme.SUN))


class _Bar(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._value = 0.0
        self.setFixedHeight(px(12))

    def set_value(self, value: float) -> None:
        self._value = value
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        rect, radius = QRectF(self.rect()), self.height() / 2
        painter.setBrush(QColor(theme.RAISED))
        painter.drawRoundedRect(rect, radius, radius)
        rect.setWidth(max(self.height(), rect.width() * self._value))
        painter.setBrush(QColor(theme.SUN))
        painter.drawRoundedRect(rect, radius, radius)


def qr_code(text: str, size: int) -> QPixmap | None:
    """Black on white with the margin that scanners need."""
    try:
        code = cv2.QRCodeEncoder_create().encode(text)
    except (AttributeError, cv2.error):
        return None
    code = cv2.copyMakeBorder(code, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=255)
    large = cv2.resize(code, (size, size), interpolation=cv2.INTER_NEAREST)
    return to_pixmap(cv2.cvtColor(large, cv2.COLOR_GRAY2RGB))


class PrintingPage(Page):
    more_tapped = pyqtSignal()
    done_tapped = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._strips = False
        self._longest = 1.0  # seconds, so that the bar knows how long the whole way is
        row = QHBoxLayout(self)
        row.setContentsMargins(px(20), px(20), px(36), px(24))
        row.setSpacing(px(34))
        self._sheet = _SheetView()
        self._sheet.setFixedWidth(px(440))
        row.addWidget(self._sheet)

        column = QVBoxLayout()
        column.setSpacing(0)
        row.addLayout(column, 1)
        column.addStretch(1)
        self._icon = QLabel()
        self._title = theme.label("", 42, theme.HEAVY, wrap=True)
        self._status = theme.label("", 28, theme.BOLD, theme.SUN, wrap=True)
        self._bar = _Bar()
        self._words = theme.label("", 23, color=theme.DIM, wrap=True)
        column.addWidget(self._icon)
        column.addSpacing(px(8))
        column.addWidget(self._title)
        column.addSpacing(px(12))
        column.addWidget(self._status)
        column.addSpacing(px(14))
        column.addWidget(self._bar)
        column.addSpacing(px(16))
        column.addWidget(self._words)
        column.addStretch(1)
        code = QHBoxLayout()
        code.setSpacing(px(18))
        self._code = QLabel()
        self._code_words = theme.label(tr("scan_code"), 23, theme.BOLD, wrap=True)
        code.addWidget(self._code)
        code.addWidget(self._code_words, 1)
        column.addLayout(code)
        column.addStretch(1)
        buttons = QHBoxLayout()
        buttons.setSpacing(px(14))
        self._more = Button("", self.more_tapped.emit, icon="plus", size=22, height=84)
        buttons.addWidget(self._more)
        buttons.addWidget(
            Button(tr("finish"), self.done_tapped.emit, kind="primary", size=30, height=84)
        )
        column.addLayout(buttons)

    def set_picture(self, page: np.ndarray) -> None:
        self._sheet.open(page, 2 if self._strips else 1)

    def open(self, page: np.ndarray | None, strips: bool, link: str) -> None:
        self._strips, self._longest = strips, 1.0
        self._more.setText(tr("more_strips" if strips else "more_prints"))
        self._sheet.open(page, 2 if strips else 1)
        picture = qr_code(link, px(_QR_SIZE)) if link else None
        if picture is not None:
            self._code.setPixmap(picture)
        self._code.setVisible(picture is not None)
        self._code_words.setVisible(picture is not None)

    def main_action(self) -> None:
        self.done_tapped.emit()

    def set_more(self, allowed: bool) -> None:
        self._more.setVisible(allowed)

    def allow_more(self, enabled: bool) -> None:
        self._more.setEnabled(enabled)

    def show_saved(self) -> None:
        """The end of a session without a print."""
        self._show("circle-check", theme.MINT, tr("thank_you"), "", tr("photos_saved"))
        self._sheet.set_progress(1.0)

    def show_waiting(self) -> None:
        self._show("printer", theme.SUN, tr("printing"), tr("testing"), tr("print_passes"))

    def show_failed(self) -> None:
        self._show(
            "triangle-alert", theme.CORAL, tr("did_not_work"), "",
            f"{tr('tell_host')} {tr('photos_saved')}",
        )

    def show_progress(self, progress: Progress) -> None:
        self._longest = max(self._longest, progress.seconds)
        self._sheet.set_progress(1.0 if progress.done else progress.sheet)
        if progress.done:
            words = tr("print_cut") if self._strips else tr("thank_you")
            self._show("hand", theme.MINT, tr("print_out"), "", words)
        elif progress.problem:
            words = f"{tr('tell_host')} {tr('printer_keeps')}"
            title = tr(f"printer_{progress.problem}")
            self._show("triangle-alert", theme.CORAL, title, "", words)
        else:
            if progress.waiting:
                status = tr("print_waits", n=progress.waiting)
            else:
                # Only every fifth second, or people watch the numbers and not the printer.
                rough = max(5, 5 * round(progress.seconds / 5))
                status = tr("print_ready_in", seconds=rough)
            self._show("printer", theme.SUN, tr("printing"), status, tr("print_passes"))
            self._bar.show()
            self._bar.set_value(1 - progress.seconds / self._longest)

    def _show(self, icon: str, color: str, title: str, status: str, words: str) -> None:
        self._icon.setPixmap(theme.icon(icon, 62, color))
        for label, text in ((self._title, title), (self._status, status), (self._words, words)):
            if label.text() != text:
                label.setText(text)
            label.setVisible(bool(text))
        self._bar.setVisible(False)
