"""Keypad that keeps party guests out of the settings."""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from photobooth.ui.theme import BG_PAGE, FONT_FAMILY, PAGE_TITLE, TEXT, secondary_btn


class PinPad(QWidget):
    accepted = pyqtSignal()
    cancelled = pyqtSignal()
    touched = pyqtSignal()  # any key, so the owner of the page can restart its timeout

    def __init__(self, pin: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pin = pin
        self._entered = ""
        # A plain QWidget subclass ignores its stylesheet background without this.
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"background: {BG_PAGE};")

        self._title = QLabel()
        self._title.setAlignment(Qt.AlignCenter)
        self._title.setStyleSheet(PAGE_TITLE)
        self._dots = QLabel()
        self._dots.setAlignment(Qt.AlignCenter)
        self._dots.setFixedHeight(44)
        self._dots.setStyleSheet(f"color: {TEXT}; font-family: {FONT_FAMILY}; font-size: 28px;")

        keys = QGridLayout()
        keys.setSpacing(10)
        for i, digit in enumerate("123456789"):
            keys.addWidget(self._key(digit, lambda _=False, d=digit: self._type(d)), i // 3, i % 3)
        keys.addWidget(self._key("Cancel", self.cancelled.emit), 3, 0)
        keys.addWidget(self._key("0", lambda: self._type("0")), 3, 1)
        keys.addWidget(self._key("⌫", self._erase), 3, 2)

        root = QVBoxLayout(self)
        root.addStretch(1)
        root.addWidget(self._title)
        root.addWidget(self._dots)
        root.addLayout(keys)
        root.addStretch(1)
        root.setAlignment(keys, Qt.AlignHCenter)
        self.reset()

    def _key(self, label: str, slot) -> QPushButton:
        btn = QPushButton(label)
        btn.setFixedSize(120, 72)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(secondary_btn(size=24 if len(label) == 1 else 18, pad="0"))
        btn.clicked.connect(lambda _=False: slot())
        return btn

    def reset(self, title: str = "Enter PIN") -> None:
        self._entered = ""
        self._title.setText(title)
        self._show_dots()

    def _show_dots(self) -> None:
        missing = len(self._pin) - len(self._entered)
        self._dots.setText(" ".join("●" * len(self._entered) + "○" * missing))

    def _type(self, digit: str) -> None:
        self.touched.emit()
        self._entered += digit
        self._show_dots()
        if len(self._entered) < len(self._pin):
            return
        if self._entered == self._pin:
            self.reset()
            self.accepted.emit()
        else:
            self.reset("Wrong PIN, try again")

    def _erase(self) -> None:
        self.touched.emit()
        self._entered = self._entered[:-1]
        self._show_dots()
