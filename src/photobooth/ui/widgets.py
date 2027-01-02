"""Buttons and controls for fingers. They draw themselves, so they look the same everywhere."""

from __future__ import annotations

from typing import Callable

from PyQt5.QtCore import QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QScroller,
    QScrollerProperties,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from photobooth.ui import theme
from photobooth.ui.theme import CORAL, CREAM, DIM, FAINT, INK, LINE, RAISED, SUN, px

# kind: (background, background while pressed, text)
_KINDS = {
    "primary": (SUN, theme.SUN_PRESSED, INK),
    "secondary": (RAISED, "#453C36", CREAM),
    "ghost": ("#00000000", "#22FFF6E8", DIM),
    "glass": ("#B014110F", "#E02F2925", CREAM),  # over the camera picture
    "danger": ("#3D211C", "#5A2D26", CORAL),
}


class Button(QAbstractButton):
    def __init__(
        self,
        text: str = "",
        on_click: Callable[[], None] | None = None,
        *,
        icon: str = "",
        kind: str = "secondary",
        size: float = 24,
        height: float = 72,
        width: float = 0,
        align_left: bool = False,
    ) -> None:
        super().__init__()
        self.setText(text)
        self._icon = icon
        self._kind = kind
        self._size = size
        self._align_left = align_left
        self.setFont(theme.font(size, theme.HEAVY if kind == "primary" else theme.BOLD))
        self.setFixedHeight(px(height))
        if width:
            self.setFixedWidth(px(width))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFocusPolicy(Qt.NoFocus)
        self.setAttribute(Qt.WA_AcceptTouchEvents, False)
        if on_click is not None:
            self.clicked.connect(lambda _checked=False: on_click())

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.update()

    def sizeHint(self) -> QSize:
        width = QFontMetrics(self.font()).horizontalAdvance(self.text())
        if self._icon:
            width += px(self._size * 1.25) + (px(12) if self.text() else 0)
        return QSize(max(self.height(), width + px(self._size * 1.9)), self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(self.height(), self.height())

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        normal, pressed, text_color = _KINDS[self._kind]
        down = self.isDown() or self.isChecked()
        background, foreground = QColor(pressed if down else normal), text_color
        if not self.isEnabled():
            background, foreground = QColor(RAISED), FAINT
            if self._kind == "ghost":
                background = QColor(Qt.transparent)
        rect = QRectF(self.rect())
        if self.isDown():
            rect.adjust(px(2), px(2), -px(2), -px(2))  # gives way to the finger
        radius = min(px(20), rect.height() / 2)
        painter.setPen(Qt.NoPen)
        painter.setBrush(background)
        painter.drawRoundedRect(rect, radius, radius)
        self._paint_content(painter, rect.toRect(), foreground)

    def _paint_content(self, painter: QPainter, rect: QRect, color: str) -> None:
        painter.setFont(self.font())
        painter.setPen(QColor(color))
        metrics = QFontMetrics(self.font())
        image = theme.icon(self._icon, self._size * 1.25, color) if self._icon else None
        if image is not None and not self.text():
            painter.drawPixmap(
                rect.center().x() - image.width() // 2 + 1,
                rect.center().y() - image.height() // 2 + 1,
                image,
            )
            return
        if image is None:
            text = metrics.elidedText(self.text(), Qt.ElideRight, rect.width() - px(16))
            painter.drawText(rect, Qt.AlignCenter, text)
            return
        gap = px(12)
        room = rect.width() - image.width() - gap - px(24)
        text = metrics.elidedText(self.text(), Qt.ElideRight, room)
        left = rect.x() + px(20)
        if not self._align_left:
            left = rect.center().x() - (image.width() + gap + metrics.horizontalAdvance(text)) // 2
        painter.drawPixmap(left, rect.center().y() - image.height() // 2 + 1, image)
        box = QRect(left + image.width() + gap, rect.y(), room, rect.height())
        painter.drawText(box, Qt.AlignLeft | Qt.AlignVCenter, text)


class Toggle(QAbstractButton):
    def __init__(self, on: bool = False, on_change: Callable[[bool], None] | None = None) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setFixedSize(px(92), px(52))
        self.setFocusPolicy(Qt.NoFocus)
        if on_change is not None:
            self.clicked.connect(on_change)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(SUN if self.isChecked() else LINE))
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        knob = rect.height() - px(10)
        x = rect.width() - knob - px(5) if self.isChecked() else px(5)
        painter.setBrush(QColor(INK if self.isChecked() else DIM))
        painter.drawEllipse(QRectF(x, px(5), knob, knob))


class Stepper(QWidget):
    """− value + for numbers, because a finger cannot hit the arrows of a spin box."""

    changed = pyqtSignal(float)

    def __init__(
        self,
        value: float,
        low: float,
        high: float,
        on_change: Callable[[float], None] | None = None,
        *,
        step: float = 1,
        show: Callable[[float], str] = lambda value: f"{value:g}",
        size: float = 26,
        height: float = 60,
        value_width: float = 110,
    ) -> None:
        super().__init__()
        self._low, self._high, self._step, self._show = low, high, step, show
        self._value = value
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(px(8))
        self._less = Button("", lambda: self._move(-1), icon="minus", height=height, width=height)
        self._more = Button("", lambda: self._move(1), icon="plus", height=height, width=height)
        self._text = theme.label("", size, theme.BOLD, align=Qt.AlignCenter)
        self._text.setFixedWidth(px(value_width))
        row.addWidget(self._less)
        row.addWidget(self._text)
        row.addWidget(self._more)
        if on_change is not None:
            self.changed.connect(on_change)
        self._refresh()

    @property
    def value(self) -> float:
        return self._value

    def set_value(self, value: float) -> None:
        self._value = min(self._high, max(self._low, value))
        self._refresh()

    def _move(self, direction: int) -> None:
        value = round(self._value + direction * self._step, 4)
        if self._low <= value <= self._high:
            self._value = value
            self._refresh()
            self.changed.emit(value)

    def _refresh(self) -> None:
        self._text.setText(self._show(self._value))
        self._less.setEnabled(self._value - self._step >= self._low - 1e-6)
        self._more.setEnabled(self._value + self._step <= self._high + 1e-6)


class Segments(QWidget):
    """A few words side by side, one of them chosen."""

    def __init__(
        self,
        options: list[tuple[str, str]],  # (value, text)
        value: str,
        on_change: Callable[[str], None],
        width: float = 130,
    ) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(px(8))
        self._buttons = {}
        for option, text in options:
            button = Button(text, lambda o=option: self._choose(o), size=21, height=56, width=width)
            self._buttons[option] = button
            row.addWidget(button)
        self._on_change = on_change
        self.set_value(value)

    def set_value(self, value: str) -> None:
        for option, button in self._buttons.items():
            button.set_kind("primary" if option == value else "secondary")

    def _choose(self, value: str) -> None:
        self.set_value(value)
        self._on_change(value)


class Panel(QFrame):
    """Rounded area that groups what belongs together."""

    def __init__(self, color: str = theme.PANEL, radius: float = 22, border: str = "") -> None:
        super().__init__()
        self._color, self._radius, self._border = color, radius, border

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        inset = px(2) / 2 if self._border else 0
        painter.setPen(QPen(QColor(self._border), px(2)) if self._border else Qt.NoPen)
        painter.setBrush(QColor(self._color))
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        painter.drawRoundedRect(rect, px(self._radius), px(self._radius))


def rounded(rect: QRectF, radius: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def touch_scroll(scroll: QScrollArea, horizontal: bool = False) -> None:
    """Scroll by pushing the page with a finger."""
    viewport = scroll.viewport()
    # The touch screen arrives as a mouse.
    QScroller.grabGesture(viewport, QScroller.LeftMouseButtonGesture)
    scroller = QScroller.scroller(viewport)
    properties = scroller.scrollerProperties()
    off = QScrollerProperties.OvershootAlwaysOff
    for metric, value in (
        (QScrollerProperties.DecelerationFactor, 0.35),
        (QScrollerProperties.MaximumVelocity, 0.35),
        (QScrollerProperties.DragStartDistance, 0.004),
        (QScrollerProperties.HorizontalOvershootPolicy, off),
        (QScrollerProperties.VerticalOvershootPolicy, off),
        (QScrollerProperties.AxisLockThreshold, 1.0),
    ):
        properties.setScrollMetric(metric, value)
    scroller.setScrollerProperties(properties)
    never, needed = Qt.ScrollBarAlwaysOff, Qt.ScrollBarAsNeeded
    scroll.setHorizontalScrollBarPolicy(never)
    scroll.setVerticalScrollBarPolicy(never if horizontal else needed)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidgetResizable(True)


class ElidedLabel(QWidget):
    """One line of text that ends in … when there is no room for it."""

    def __init__(
        self,
        text: str = "",
        size: float = 22,
        weight: int = theme.MEDIUM,
        color: str = CREAM,
        align: Qt.AlignmentFlag = Qt.AlignLeft | Qt.AlignVCenter,
        shadow: bool = False,
    ) -> None:
        super().__init__()
        self._text, self._color, self._align, self._shadow = text, color, align, shadow
        self.setFont(theme.font(size, weight))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(round(QFontMetrics(self.font()).height() * 1.1))

    def set_text(self, text: str, color: str = "") -> None:
        self._text, self._color = text, color or self._color
        self.update()

    def text(self) -> str:
        return self._text

    def sizeHint(self) -> QSize:
        metrics = QFontMetrics(self.font())
        return QSize(metrics.horizontalAdvance(self._text) + px(4), self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(px(40), self.height())

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setFont(self.font())
        text = QFontMetrics(self.font()).elidedText(self._text, Qt.ElideRight, self.width())
        if self._shadow:
            painter.setPen(theme.with_alpha(INK, 170))
            painter.drawText(self.rect().translated(px(2), px(2)), self._align, text)
        painter.setPen(QColor(self._color))
        painter.drawText(self.rect(), self._align, text)


class Notice(QWidget):
    """A symbol with a headline and a few words: what is wrong, and what helps."""

    def __init__(
        self, icon: str, title: str, text: str = "", color: str = SUN, size: float = 34
    ) -> None:
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(px(12))
        self._image = QLabel()
        self._image.setAlignment(Qt.AlignCenter)
        self._title = theme.label("", size, theme.HEAVY, align=Qt.AlignCenter, wrap=True)
        self._words = theme.label("", 22, color=DIM, align=Qt.AlignCenter, wrap=True)
        for widget in (self._image, self._title, self._words):
            column.addWidget(widget)
        self.show_notice(icon, title, text, color)

    def show_notice(self, icon: str, title: str, text: str = "", color: str = SUN) -> None:
        self._image.setPixmap(theme.icon(icon, 76, color))
        self._title.setText(title)
        self._words.setText(text)
        self._words.setVisible(bool(text))
