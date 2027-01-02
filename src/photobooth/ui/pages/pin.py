from __future__ import annotations

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from photobooth.i18n import tr
from photobooth.ui import theme
from photobooth.ui.pages.page import BackPage
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button


class _Dots(QWidget):
    def __init__(self, count: int) -> None:
        super().__init__()
        self._count, self._filled, self._wrong = count, 0, False
        self.setFixedHeight(px(44))

    def show_state(self, filled: int, wrong: bool = False) -> None:
        self._filled, self._wrong = filled, wrong
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        size, gap = px(22), px(20)
        left = (self.width() - self._count * size - (self._count - 1) * gap) // 2
        for n in range(self._count):
            color = theme.SUN if n < self._filled else theme.LINE
            painter.setBrush(QColor(theme.CORAL if self._wrong else color))
            painter.drawEllipse(left + n * (size + gap), (self.height() - size) // 2, size, size)


class PinPage(BackPage):
    accepted = pyqtSignal()

    def __init__(self, pin: str) -> None:
        super().__init__()
        self._pin = pin
        self._typed = ""
        outer = QHBoxLayout(self)
        outer.setContentsMargins(px(20), px(16), px(20), px(16))
        back = Button("", self.back.emit, icon="arrow-left", height=64, width=64, size=28)
        outer.addWidget(back, 0, Qt.AlignTop)
        outer.addStretch(1)
        column = QVBoxLayout()
        column.setSpacing(px(10))
        outer.addLayout(column)
        outer.addStretch(1)
        outer.addSpacing(px(64))
        self._title = theme.label("", 30, theme.HEAVY, align=Qt.AlignCenter)
        self._dots = _Dots(len(pin))
        column.addWidget(self._title)
        column.addWidget(self._dots)
        grid = QGridLayout()
        grid.setSpacing(px(10))
        column.addLayout(grid)
        for n, digit in enumerate("123456789"):
            grid.addWidget(self._key(digit), n // 3, n % 3)
        grid.addWidget(self._key("0"), 3, 1)
        delete = Button("", self._delete, icon="delete", kind="ghost", height=96, width=130, size=30)
        grid.addWidget(delete, 3, 2)
        self.reset()

    def _key(self, digit: str) -> Button:
        return Button(digit, lambda: self.type_digit(digit), size=38, height=96, width=130)

    def reset(self) -> None:
        self._typed = ""
        self._title.setText(tr("enter_pin"))
        self._dots.show_state(0)

    def type_digit(self, digit: str) -> None:
        if not self._typed:
            self._title.setText(tr("enter_pin"))
        self._typed += digit
        self._dots.show_state(len(self._typed))
        if len(self._typed) < len(self._pin):
            return
        if self._typed == self._pin:
            self.reset()
            self.accepted.emit()
            return
        self._typed = ""
        self._title.setText(tr("wrong_pin"))
        self._dots.show_state(len(self._pin), wrong=True)
        QTimer.singleShot(700, self._clear_wrong)

    def _clear_wrong(self) -> None:
        if not self._typed:
            self._dots.show_state(0)

    def _delete(self) -> None:
        self._typed = self._typed[:-1]
        self._dots.show_state(len(self._typed))

    def keyPressEvent(self, event) -> None:
        if event.text() and event.text() in "0123456789":
            self.type_digit(event.text())
        elif event.key() == Qt.Key_Backspace:
            self._delete()
        else:
            super().keyPressEvent(event)
