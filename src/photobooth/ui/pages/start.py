from __future__ import annotations

from PyQt5.QtCore import QPointF, Qt, pyqtSignal
from PyQt5.QtGui import QLinearGradient, QPainter, QPixmap
from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout

from photobooth.i18n import tr
from photobooth.ui import theme
from photobooth.ui.pages.page import Page
from photobooth.ui.pictures import LiveView
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button, ElidedLabel, Notice


class _ShadedView(LiveView):
    """The live picture, darker behind the words at the top and the bottom."""

    _TOP, _BOTTOM = 130, 330

    def __init__(self) -> None:
        super().__init__()
        self._shades: tuple[QPixmap, QPixmap] | None = None

    def resizeEvent(self, event) -> None:
        self._shades = None
        super().resizeEvent(event)

    def paint_over(self, painter: QPainter) -> None:
        if self._shades is None:
            self._shades = (
                self._shade(px(self._TOP), 190, 0),
                self._shade(px(self._BOTTOM), 0, 225),
            )
        painter.drawPixmap(0, 0, self._shades[0])
        painter.drawPixmap(0, self.height() - self._shades[1].height(), self._shades[1])

    def _shade(self, height: int, top: int, bottom: int) -> QPixmap:
        shade = QPixmap(self.width(), height)
        shade.fill(Qt.transparent)
        gradient = QLinearGradient(QPointF(0, 0), QPointF(0, height))
        gradient.setColorAt(0, theme.with_alpha(theme.INK, top))
        gradient.setColorAt(1, theme.with_alpha(theme.INK, bottom))
        painter = QPainter(shade)
        painter.fillRect(shade.rect(), gradient)
        painter.end()
        return shade


class StartPage(Page):
    start_tapped = pyqtSignal()
    settings_tapped = pyqtSignal()
    trouble_tapped = pyqtSignal()

    def __init__(self, event_name: str, hint: str) -> None:
        super().__init__()
        self.view = _ShadedView()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.view)

        column = QVBoxLayout(self.view)
        column.setContentsMargins(px(30), px(20), px(20), px(24))
        column.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(px(14))
        top.addWidget(ElidedLabel(event_name, 36, theme.HEAVY, shadow=True), 1)
        self._printing = Button("", icon="printer", kind="glass", size=21, height=56)
        self._printing.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._gear = Button(
            "", self.settings_tapped.emit, icon="settings", kind="glass", height=56, width=56
        )
        top.addWidget(self._printing)
        top.addWidget(self._gear)
        column.addLayout(top)
        column.addSpacing(px(12))
        self._trouble = Button(
            "", self.trouble_tapped.emit, icon="triangle-alert", kind="danger", size=23, height=64
        )
        column.addWidget(self._trouble, 0, Qt.AlignLeft)
        column.addStretch(1)
        self._notice = Notice("camera", "", "")
        column.addWidget(self._notice)
        column.addStretch(1)
        self._start = Button(
            tr("start"), self.start_tapped.emit, icon="camera", kind="primary", size=52, height=124,
            width=480,
        )
        self._hint = ElidedLabel(hint, 25, align=Qt.AlignCenter, shadow=True)
        column.addWidget(self._start, 0, Qt.AlignHCenter)
        column.addSpacing(px(14))
        column.addWidget(self._hint)
        self.set_printing("")
        self.set_trouble("")
        self.set_ready("", "", "")

    def main_action(self) -> None:
        if self._start.isVisible():
            self.start_tapped.emit()

    def set_printing(self, text: str) -> None:
        self._show(self._printing, text)

    def set_trouble(self, text: str) -> None:
        self._show(self._trouble, text)

    def set_ready(self, icon: str, title: str, text: str) -> None:
        """Without a title the booth is ready; otherwise it says what is missing."""
        self._notice.setVisible(bool(title))
        if title:
            self._notice.show_notice(icon, title, text, theme.CORAL)
            self.view.clear()
        self._start.setVisible(not title)
        self._hint.setVisible(not title)

    @staticmethod
    def _show(button: Button, text: str) -> None:
        if button.text() != text:
            button.setText(text)
            button.setFixedWidth(button.sizeHint().width())
        button.setVisible(bool(text))
