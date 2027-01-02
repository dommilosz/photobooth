"""Typing with a finger: one line of text, and keys below it. Works without a desktop."""

from __future__ import annotations

from typing import Callable

from PyQt5.QtCore import QEvent, Qt
from PyQt5.QtGui import QKeyEvent, QPainter
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from photobooth.i18n import tr
from photobooth.ui import theme
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button

_SYMBOLS, _LOWER, _UPPER, _MORE_SYMBOLS, _POLISH = range(5)

# Both symbol pages together hold every ASCII sign, so any Wi-Fi password can be typed.
_ROWS = {
    _SYMBOLS: ("1234567890", "@#$%&*-+()", ".,_!?/:;'\""),
    _LOWER: ("qwertyuiop", "asdfghjkl", "zxcvbnm"),
    _UPPER: ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"),
    _MORE_SYMBOLS: ("1234567890", "[]{}<>^~|\\", "=`"),
    _POLISH: ("ąćęłńóśźż", "ĄĆĘŁŃÓŚŹŻ", ""),
}
# The key at the left of the last row of letters: what it shows, and the page it leads to.
_SHIFT = {
    _SYMBOLS: ("#+=", _MORE_SYMBOLS),
    _LOWER: ("", _UPPER),
    _UPPER: ("", _LOWER),
    _MORE_SYMBOLS: ("123", _SYMBOLS),
    _POLISH: ("abc", _LOWER),
}
_KEY_HEIGHT = 74


class SoftKeyboard(QWidget):
    """Sends its keys to ``target`` like a real keyboard would."""

    def __init__(self, target: QLineEdit, on_done: Callable[[], None]) -> None:
        super().__init__()
        self._target = target
        self._on_done = on_done
        self._page = _LOWER
        self._rows = QVBoxLayout(self)
        self._rows.setContentsMargins(0, 0, 0, 0)
        self._rows.setSpacing(px(8))
        self.show_page(_LOWER)

    def show_page(self, page: int) -> None:
        self._page = page
        while self._rows.count():
            row = self._rows.takeAt(0).widget()
            row.hide()
            row.deleteLater()  # one of its keys may still be handling the tap
        letters = _ROWS[page]
        for n, keys in enumerate(letters):
            row = self._row()
            if n == 2:
                text, leads_to = _SHIFT[page]
                row.addWidget(
                    self._special(
                        text, lambda p=leads_to: self.show_page(p), "" if text else "arrow-big-up",
                        kind="primary" if page == _UPPER else "secondary",
                    ),
                    3,
                )
            elif len(keys) < 10:
                row.addStretch(1)
            for key in keys:
                row.addWidget(self._letter(key), 2)
            if n == 2:
                delete = self._special("", self._backspace, "delete")
                delete.setAutoRepeat(True)  # held down it deletes on and on
                row.addWidget(delete, 3)
            elif len(keys) < 10:
                row.addStretch(1)
        row = self._row()
        on_symbols = page in (_SYMBOLS, _MORE_SYMBOLS)
        other = _LOWER if on_symbols else _SYMBOLS
        row.addWidget(
            self._special("abc" if on_symbols else "123", lambda: self.show_page(other)), 3
        )
        row.addWidget(self._special("ąęł", lambda: self.show_page(_POLISH)), 3)
        row.addWidget(self._special(tr("key_space"), lambda: self._send(Qt.Key_Space, " ")), 10)
        row.addWidget(self._special(tr("key_done"), self._on_done, kind="primary"), 4)

    def _row(self) -> QHBoxLayout:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(px(8))
        self._rows.addWidget(holder)
        return row

    def _letter(self, text: str) -> Button:
        return Button(text, lambda: self.type_letter(text), size=30, height=_KEY_HEIGHT)

    def _special(
        self, text: str, on_click: Callable[[], None], icon: str = "", kind: str = "secondary"
    ) -> Button:
        return Button(text, on_click, icon=icon, kind=kind, size=24, height=_KEY_HEIGHT)

    def type_letter(self, text: str) -> None:
        self._send(ord(text.upper()) if text.isalpha() else Qt.Key_unknown, text)
        if self._page in (_UPPER, _POLISH):
            self.show_page(_LOWER)

    def _backspace(self) -> None:
        self._send(Qt.Key_Backspace, "")

    def _send(self, key: int, text: str) -> None:
        for kind in (QEvent.KeyPress, QEvent.KeyRelease):
            QApplication.sendEvent(self._target, QKeyEvent(kind, key, Qt.NoModifier, text))


class TextEntry(QWidget):
    """Covers the window while somebody types."""

    def __init__(self, parent: QWidget, keyboard: bool) -> None:
        super().__init__(parent)
        self._then: Callable[[str], None] | None = None
        column = QVBoxLayout(self)
        column.setContentsMargins(px(20), px(18), px(20), px(20))
        column.setSpacing(px(16))
        head = QHBoxLayout()
        head.setSpacing(px(16))
        head.addWidget(Button("", self.cancel, icon="x", height=60, width=60))
        self._title = theme.label("", 28, theme.BOLD)
        head.addWidget(self._title, 1)
        if not keyboard:
            head.addWidget(Button(tr("key_done"), self._done, kind="primary", height=60, width=160))
        column.addLayout(head)
        self.edit = QLineEdit()
        self.edit.setFont(theme.font(34))
        self.edit.setFixedHeight(px(78))
        self.edit.setContextMenuPolicy(Qt.NoContextMenu)
        self.edit.returnPressed.connect(self._done)
        column.addWidget(self.edit)
        column.addStretch(1)
        self.keyboard: SoftKeyboard | None = None
        if keyboard:
            self.keyboard = SoftKeyboard(self.edit, self._done)
            column.addWidget(self.keyboard)
        parent.installEventFilter(self)
        self.hide()

    def ask(
        self, title: str, text: str, then: Callable[[str], None], *, hint: str = "",
        longest: int = 80, digits: bool = False,
    ) -> None:
        self._then = then
        self._title.setText(title)
        self.edit.setMaxLength(longest)
        self.edit.setPlaceholderText(hint)
        self.edit.setText(text)
        self.edit.end(False)
        if self.keyboard is not None:
            self.keyboard.show_page(_SYMBOLS if digits else _LOWER)
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.edit.setFocus()

    def cancel(self) -> None:
        self._then = None
        self.hide()
        self.parentWidget().setFocus()

    def _done(self) -> None:
        then, self._then = self._then, None
        self.hide()
        self.parentWidget().setFocus()
        if then is not None:
            then(self.edit.text().strip())

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Resize:
            self.setGeometry(self.parentWidget().rect())
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:
        event.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.cancel()

    def paintEvent(self, _event) -> None:
        QPainter(self).fillRect(self.rect(), theme.with_alpha(theme.INK, 255))
