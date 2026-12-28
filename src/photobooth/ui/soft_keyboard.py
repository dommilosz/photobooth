"""Touch-friendly on-screen keyboard for eglfs / kiosk (no Qt Virtual Keyboard)."""

from __future__ import annotations

from PyQt5.QtCore import QEvent, Qt, pyqtSignal
from PyQt5.QtGui import QKeyEvent
from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from photobooth.ui.theme import (
    ACCENT,
    ACCENT_DIM,
    BG_ELEVATED,
    BG_NAV,
    BORDER,
    FONT_FAMILY,
    TEXT,
)

_SYMBOLS, _LOWER, _UPPER, _MORE_SYMBOLS, _POLISH = range(5)

# Both symbol pages together hold every ASCII sign, so any Wi-Fi password can be typed.
_ROWS = {
    _SYMBOLS: ("1234567890", "@#$%&*-+()", ".,_!?/:;'\""),
    _LOWER: ("qwertyuiop", "asdfghjkl", "zxcvbnm"),
    _UPPER: ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"),
    _MORE_SYMBOLS: ("1234567890", "[]{}<>^~|\\", "=`"),
    _POLISH: ("ąćęłńóśźż", "ĄĆĘŁŃÓŚŹŻ", ""),
}
# What the key left of the bottom letter row shows, and the page it leads to.
_SHIFT = {
    _SYMBOLS: ("#+=", _MORE_SYMBOLS),
    _LOWER: ("⇧", _UPPER),
    _UPPER: ("⇧✓", _LOWER),
    _MORE_SYMBOLS: ("123", _SYMBOLS),
    _POLISH: ("abc", _LOWER),
}

_KEY_STYLE = (
    f"QPushButton {{ background: {BG_ELEVATED}; color: {TEXT}; font-family: {FONT_FAMILY};"
    f"font-size: 18px; font-weight: 600; border: 1px solid {BORDER}; border-radius: 8px; }}"
    f"QPushButton:pressed {{ background: {ACCENT}; color: #0a0a0b; border-color: {ACCENT_DIM}; }}"
)
_ACTION_STYLE = (
    f"QPushButton {{ background: #323238; color: {TEXT}; font-family: {FONT_FAMILY};"
    f"font-size: 15px; font-weight: 700; border: 1px solid {BORDER}; border-radius: 8px; }}"
    f"QPushButton:pressed {{ background: {ACCENT}; color: #0a0a0b; border-color: {ACCENT_DIM}; }}"
)
_DONE_STYLE = (
    f"QPushButton {{ background: {ACCENT}; color: #0a0a0b; font-family: {FONT_FAMILY};"
    f"font-size: 15px; font-weight: 700; border: none; border-radius: 8px; }}"
    f"QPushButton:pressed {{ background: {ACCENT_DIM}; }}"
)


class SoftKeyboard(QFrame):
    """QWERTY panel that types into a target QLineEdit via QKeyEvent."""

    dismissed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mode = _LOWER
        self._target: QLineEdit | None = None
        self.setObjectName("softKeyboard")
        self.setStyleSheet(
            f"QFrame#softKeyboard {{ background: {BG_NAV}; border-top: 1px solid {BORDER}; }}"
        )
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(8, 8, 8, 10)
        self._root.setSpacing(6)
        self._grid = QGridLayout()
        self._grid.setSpacing(6)
        self._root.addLayout(self._grid)
        self._rebuild_keys()
        self.hide()

    def _btn(self, label: str, style: str, slot) -> QPushButton:
        btn = QPushButton(label.replace("&", "&&"))  # a single & marks a shortcut
        btn.setFocusPolicy(Qt.NoFocus)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(48)
        btn.setStyleSheet(style)
        btn.clicked.connect(slot)
        return btn

    def _rebuild_keys(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        rows = _ROWS[self._mode]
        for r, keys in enumerate(rows):
            col0 = 1 if r == 2 else 0  # shift is on the left there
            for c, ch in enumerate(keys):
                self._grid.addWidget(
                    self._btn(ch, _KEY_STYLE, lambda _=False, t=ch: self._type_char(t)),
                    r,
                    col0 + c,
                )

        shift_label, shift_page = _SHIFT[self._mode]
        shift = self._btn(shift_label, _ACTION_STYLE, lambda: self._show_page(shift_page))
        self._grid.addWidget(shift, 2, 0)

        back = self._btn("⌫", _ACTION_STYLE, lambda: self._send_key(Qt.Key_Backspace, ""))
        self._grid.addWidget(back, 2, 11)

        bottom = QWidget()
        bottom.setFocusPolicy(Qt.NoFocus)
        row = QHBoxLayout(bottom)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        on_symbols = self._mode in (_SYMBOLS, _MORE_SYMBOLS)
        mode = self._btn(
            "abc" if on_symbols else "123",
            _ACTION_STYLE,
            lambda: self._show_page(_LOWER if on_symbols else _SYMBOLS),
        )
        mode.setFixedWidth(72)
        polish = self._btn("ąęł", _ACTION_STYLE, lambda: self._show_page(_POLISH))
        polish.setFixedWidth(72)
        space = self._btn("space", _KEY_STYLE, lambda: self._send_key(Qt.Key_Space, " "))
        space.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        done = self._btn("Done", _DONE_STYLE, self.hide_keyboard)
        done.setFixedWidth(100)
        row.addWidget(mode)
        row.addWidget(polish)
        row.addWidget(space, stretch=1)
        row.addWidget(done)
        self._grid.addWidget(bottom, 3, 0, 1, 12)

    def _show_page(self, page: int) -> None:
        self._mode = page
        self._rebuild_keys()

    def _type_char(self, text: str) -> None:
        key = ord(text.upper()) if text.isalpha() else Qt.Key_unknown
        self._send_key(key, text)
        if self._mode in (_UPPER, _POLISH):
            self._show_page(_LOWER)

    def _send_key(self, key: int, text: str) -> None:
        target = self._target
        if target is None:
            return
        target.setFocus(Qt.OtherFocusReason)
        QApplication.sendEvent(target, QKeyEvent(QEvent.KeyPress, key, Qt.NoModifier, text))
        QApplication.sendEvent(target, QKeyEvent(QEvent.KeyRelease, key, Qt.NoModifier, text))

    def attach(self, line_edit: QLineEdit) -> None:
        line_edit.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:
        if isinstance(obj, QLineEdit) and event.type() == QEvent.FocusIn:
            self.show_for(obj)
        return super().eventFilter(obj, event)

    def show_for(self, line_edit: QLineEdit) -> None:
        self._target = line_edit
        self._show_page(_LOWER)
        self.show()
        self.raise_()

    def hide_keyboard(self) -> None:
        was_visible = self.isVisible()
        self.hide()
        self._target = None
        if was_visible:
            self.dismissed.emit()
