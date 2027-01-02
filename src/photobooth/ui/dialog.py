"""Questions and messages on top of a page.

They are part of the window: without a desktop there is nobody who could place a second
window, and a finger needs bigger buttons than those of a message box.
"""

from __future__ import annotations

from typing import Callable

from PyQt5.QtCore import QEvent, Qt
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from photobooth.ui import theme
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button, Notice, Panel

Action = tuple[str, str, Callable[[], None]]  # text, kind of button, what it does


class Dialog(QWidget):
    """Covers its parent while it is open. Each button closes it first."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._panel: Panel | None = None
        self._notice: Notice | None = None
        self._main: Callable[[], None] | None = None
        self._layout = QVBoxLayout(self)
        self._layout.setAlignment(Qt.AlignCenter)
        parent.installEventFilter(self)
        self.hide()

    def ask(
        self,
        icon: str,
        title: str,
        text: str,
        actions: list[Action],
        *,
        color: str = theme.SUN,
        width: float = 660,
    ) -> None:
        self._clear()
        self._panel = Panel(theme.PANEL, 28, border=theme.LINE)
        self._panel.setFixedWidth(px(width))
        column = QVBoxLayout(self._panel)
        column.setContentsMargins(px(36), px(30), px(36), px(30))
        column.setSpacing(px(26))
        self._notice = Notice(icon, title, text, color)
        column.addWidget(self._notice)
        row = QHBoxLayout()
        row.setSpacing(px(16))
        for caption, kind, action in actions:
            row.addWidget(Button(caption, self._closing(action), kind=kind, height=80))
            if kind == "primary":
                self._main = self._closing(action)
        column.addLayout(row)
        self._layout.addWidget(self._panel)
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()

    def set_text(self, icon: str, title: str, text: str, color: str = theme.SUN) -> None:
        if self._notice is not None:
            self._notice.show_notice(icon, title, text, color)

    def main_action(self) -> None:
        if self._main is not None:
            self._main()

    def dismiss(self) -> None:
        if self.isVisible():
            self.hide()
            self._clear()

    def _closing(self, action: Callable[[], None]) -> Callable[[], None]:
        def run() -> None:
            self.dismiss()
            action()

        return run

    def _clear(self) -> None:
        self._main = self._notice = None
        if self._panel is not None:
            self._layout.removeWidget(self._panel)
            self._panel.hide()
            self._panel.deleteLater()  # its button may still be handling the tap
            self._panel = None

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Resize:
            self.setGeometry(self.parentWidget().rect())
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:
        event.accept()  # nothing below reacts while a question is open

    def paintEvent(self, _event) -> None:
        QPainter(self).fillRect(self.rect(), theme.with_alpha(theme.INK, 200))
