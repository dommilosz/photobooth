"""Colours, sizes and fonts of the screens.

The screens are drawn for the 7-inch display with 1024 x 600 dots. ``px`` translates those
measures to other displays.
"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont, QPixmap
from PyQt5.QtWidgets import QLabel

from photobooth.fonts import UI_FAMILY

INK = "#14110F"  # background
PANEL = "#211C19"
RAISED = "#2F2925"  # buttons and cards
LINE = "#453C36"
CREAM = "#FFF6E8"  # text
DIM = "#CDBFAE"  # less important text
FAINT = "#94877A"
SUN = "#FFC53D"  # the one thing to do next
SUN_PRESSED = "#E0A520"
CORAL = "#FF7A66"  # errors, and everything that cannot be undone
MINT = "#7BD389"  # works

MEDIUM, BOLD, HEAVY = QFont.Medium, QFont.Bold, QFont.ExtraBold

_DESIGN_SIZE = (1024, 600)
_scale = 1.0


def set_screen_size(width: int, height: int) -> None:
    global _scale
    _scale = min(width / _DESIGN_SIZE[0], height / _DESIGN_SIZE[1])


def px(length: float) -> int:
    return round(length * _scale)


def font(size: float, weight: int = MEDIUM) -> QFont:
    # Style sheets in Qt 5 pick the wrong weights, so fonts are always set like this.
    result = QFont(UI_FAMILY)
    result.setPixelSize(max(8, px(size)))
    result.setWeight(weight)
    return result


def label(
    text: str = "",
    size: float = 22,
    weight: int = MEDIUM,
    color: str = CREAM,
    align: Qt.AlignmentFlag = Qt.AlignLeft | Qt.AlignVCenter,
    wrap: bool = False,
) -> QLabel:
    result = QLabel(text)
    result.setTextFormat(Qt.PlainText)  # event names may contain < and &
    result.setFont(font(size, weight))
    result.setAlignment(align)
    result.setWordWrap(wrap)
    set_color(result, color)
    return result


def set_color(widget: QLabel, color: str) -> None:
    widget.setStyleSheet(f"color: {color}; background: transparent;")


def icon(name: str, size: float, color: str = CREAM) -> QPixmap:
    """A line icon from ``assets/icons`` in any size and colour."""
    return _icon(name, px(size), color)


def _render(name: str, pixels: int, color: str) -> QPixmap:
    from PyQt5.QtCore import QByteArray, QRectF
    from PyQt5.QtGui import QPainter
    from PyQt5.QtSvg import QSvgRenderer

    from photobooth.paths import app_root

    svg = (app_root() / "assets" / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    renderer = QSvgRenderer(QByteArray(svg.replace("currentColor", color).encode()))
    pixmap = QPixmap(pixels, pixels)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, pixels, pixels))
    painter.end()
    return pixmap


_icons: dict[tuple[str, int, str], QPixmap] = {}


def _icon(name: str, pixels: int, color: str) -> QPixmap:
    key = (name, pixels, color)
    if key not in _icons:
        _icons[key] = _render(*key)
    return _icons[key]


def with_alpha(color: str, alpha: int) -> QColor:
    result = QColor(color)
    result.setAlpha(alpha)
    return result


def app_stylesheet() -> str:
    """For the few standard widgets; everything else draws itself."""
    return f"""
    QWidget {{ color: {CREAM}; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ background: transparent; width: {px(8)}px; margin: 0; }}
    QScrollBar::handle:vertical {{
        background: {LINE}; border-radius: {px(4)}px; min-height: {px(40)}px; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
        background: transparent; height: 0; width: 0; }}
    QLineEdit {{
        background: {INK}; border: {px(2)}px solid {LINE}; border-radius: {px(12)}px;
        padding: {px(10)}px {px(14)}px; selection-background-color: {SUN};
        selection-color: {INK}; }}
    QLineEdit:focus {{ border-color: {SUN}; }}
    """
