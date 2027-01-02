from __future__ import annotations

import numpy as np
from PyQt5.QtCore import QRect, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QAbstractButton,
    QGridLayout,
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from photobooth.compose.template_registry import TemplateSpec
from photobooth.i18n import tr
from photobooth.looks import LOOKS
from photobooth.ui import theme
from photobooth.ui.pages.page import Page
from photobooth.ui.pictures import rounded_pixmap, to_pixmap
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button, Panel, Stepper

LOOK_PICTURE = (119, 78)  # in dots of the 1024 x 600 screen
_PRINT_WIDTH, _PRINT_HEIGHT = 440, 524
_HINT_HEIGHT = 36
_STRIP_GAP = 14


def preview_size(spec: TemplateSpec) -> tuple[int, int]:
    """Size of one page on this screen, in real dots."""
    pages = 2 if spec.meta.category == "strip" else 1
    width, height = spec.page_size_px(100)
    room = (px(_PRINT_WIDTH) - px(_STRIP_GAP) * (pages - 1)) / pages
    scale = min(px(_PRINT_HEIGHT) / height, room / width)
    return round(width * scale), round(height * scale)


class _PrintView(QWidget):
    """The print as it will come out. A tap on a photo takes it again."""

    photo_tapped = pyqtSignal(int)

    def __init__(self) -> None:
        super().__init__()
        self._spec: TemplateSpec | None = None
        self._picture: QPixmap | None = None
        self._size = (1, 1)

    def open(self, spec: TemplateSpec) -> None:
        self._spec, self._picture, self._size = spec, None, preview_size(spec)
        self.update()

    def set_picture(self, rgb: np.ndarray) -> None:
        self._picture = to_pixmap(rgb)
        self.update()

    def _pages(self) -> list[QRect]:
        width, height = self._size
        strip = self._spec is not None and self._spec.meta.category == "strip"
        gap, count = px(_STRIP_GAP), 2 if strip else 1
        left = (self.width() - width * count - gap * (count - 1)) // 2
        top = (self.height() - height - px(_HINT_HEIGHT)) // 2
        return [QRect(left + n * (width + gap), top, width, height) for n in range(count)]

    def _photos(self) -> dict[int, QRect]:
        """Where every photo is on the first page."""
        if self._spec is None:
            return {}
        page = self._pages()[0]
        sx, sy = page.width() / self._spec.size[0], page.height() / self._spec.size[1]
        places: dict[int, QRect] = {}
        for slot, photo in zip(self._spec.slots, self._spec.meta.slot_mapping):
            box = QRect(
                round(page.x() + slot.x * sx),
                round(page.y() + slot.y * sy),
                round(slot.w * sx),
                round(slot.h * sy),
            )
            places.setdefault(photo, box)
        return places

    def paintEvent(self, _event) -> None:
        if self._spec is None:
            return
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        for page in self._pages():
            if self._picture is None:
                painter.fillRect(page, QColor(theme.PANEL))
            else:
                painter.drawPixmap(page, self._picture)
        if self._picture is None:
            return
        hint = QRect(0, self._pages()[0].bottom() + 1, self.width(), px(_HINT_HEIGHT))
        painter.setPen(QColor(theme.DIM))
        painter.setFont(theme.font(19))
        painter.drawText(hint, Qt.AlignCenter, tr("tap_photo"))
        size = px(42)
        image = theme.icon("camera", 23, theme.CREAM)
        painter.setPen(Qt.NoPen)
        for box in self._photos().values():
            badge = QRect(box.right() - size - px(5), box.y() + px(6), size, size)
            painter.setBrush(theme.with_alpha(theme.INK, 175))
            painter.drawEllipse(badge)
            painter.drawPixmap(
                badge.center() - image.rect().center(), image
            )

    def mouseReleaseEvent(self, event) -> None:
        if self._picture is None:
            return
        pages = self._pages()
        position = event.pos()
        for page in pages:
            if page.contains(position):
                position = position - page.topLeft() + pages[0].topLeft()
                break
        for photo, box in self._photos().items():
            if box.contains(position):
                self.photo_tapped.emit(photo)
                return


class _LookTile(QAbstractButton):
    def __init__(self, look: str) -> None:
        super().__init__()
        self.setText(tr(f"look_{look}"))
        self.setCheckable(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFont(theme.font(20, theme.BOLD))
        self.setFixedHeight(px(LOOK_PICTURE[1] + 32))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._picture: QPixmap | None = None

    def set_picture(self, rgb: np.ndarray | None) -> None:
        self._picture = None if rgb is None else rounded_pixmap(rgb, 12)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        chosen = self.isChecked()
        box = QRect(0, 0, self.width(), px(LOOK_PICTURE[1]))
        if self._picture is None:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(theme.PANEL))
            painter.drawRoundedRect(box, px(12), px(12))
        else:
            painter.drawPixmap(box, self._picture)
        if chosen or self.isDown():
            painter.setPen(QPen(QColor(theme.SUN), px(5)))
            painter.setBrush(Qt.NoBrush)
            edge = px(5) / 2
            painter.drawRoundedRect(
                QRectF(box).adjusted(edge, edge, -edge, -edge), px(11), px(11)
            )
        painter.setPen(QColor(theme.SUN if chosen else theme.DIM))
        painter.setFont(self.font())
        text = QRect(0, box.height(), self.width(), self.height() - box.height())
        painter.drawText(text, Qt.AlignCenter, self.text())


class ResultPage(Page):
    print_tapped = pyqtSignal(int)  # sheets of paper
    finish_tapped = pyqtSignal()
    start_over_tapped = pyqtSignal()
    retake_tapped = pyqtSignal(int)
    look_chosen = pyqtSignal(str)

    def __init__(self, filters: bool, printing: bool, max_sheets: int) -> None:
        super().__init__()
        self.filters = filters
        self._printing = printing
        self._max_sheets = max_sheets
        self._per_sheet = 1  # what guests get out of one sheet: two strips, or one print
        self._sheets = 1
        row = QHBoxLayout(self)
        row.setContentsMargins(px(20), px(18), px(24), px(18))
        row.setSpacing(px(22))

        self._print = _PrintView()
        self._print.setFixedWidth(px(_PRINT_WIDTH))
        self._print.photo_tapped.connect(self.retake_tapped)
        row.addWidget(self._print)

        right = QVBoxLayout()
        right.setSpacing(0)
        row.addLayout(right, 1)
        self._tiles: dict[str, _LookTile] = {}
        title = tr("choose_look" if filters else "nice_photos")
        right.addWidget(theme.label(title, 32 if filters else 44, theme.HEAVY))
        if filters:
            right.addSpacing(px(10))
            right.addLayout(self._build_looks())
            right.addStretch(1)
        else:
            right.addStretch(2)
        if printing:
            self._copies = self._build_copies()
            right.addWidget(self._copies)
            right.addSpacing(px(12))
            main = Button(
                tr("print"), self._on_print, icon="printer", kind="primary", size=42, height=98
            )
        else:
            main = Button(
                tr("finish"), self.finish_tapped.emit, icon="check", kind="primary", size=38,
                height=98,
            )
        right.addWidget(main)
        right.addSpacing(px(12))
        last = QHBoxLayout()
        last.setSpacing(px(12))
        over = self.start_over_tapped.emit
        last.addWidget(Button(tr("start_over"), over, icon="rotate-ccw", size=21, height=58))
        if printing:
            last.addWidget(
                Button(tr("no_print"), self.finish_tapped.emit, icon="check", size=21, height=58)
            )
        right.addLayout(last)

    def _build_looks(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(px(12))
        grid.setVerticalSpacing(px(6))
        for number, look in enumerate(LOOKS):
            tile = _LookTile(look.id)
            tile.clicked.connect(lambda _checked=False, name=look.id: self._on_look(name))
            self._tiles[look.id] = tile
            grid.addWidget(tile, number // 4, number % 4)
        return grid

    def _build_copies(self) -> Panel:
        panel = Panel(theme.PANEL, 20)
        row = QHBoxLayout(panel)
        row.setContentsMargins(px(20), px(7), px(8), px(7))
        self._question = theme.label("", 25, theme.BOLD)
        row.addWidget(self._question, 1)
        self._stepper = Stepper(
            1, 1, self._max_sheets, self._on_sheets, show=self._count, size=32, height=60,
            value_width=76,
        )
        row.addWidget(self._stepper)
        return panel

    def open(self, spec: TemplateSpec, look: str) -> None:
        self._print.open(spec)
        for tile in self._tiles.values():
            tile.set_picture(None)  # of the guests before
        self._mark(look)
        if not self._printing:
            return
        strips = spec.meta.category == "strip"
        self._per_sheet = 2 if strips else 1
        self._question.setText(tr("how_many_strips" if strips else "how_many_prints"))
        self._stepper.set_value(1)
        self._sheets = 1
        self._copies.setVisible(self._max_sheets > 1)

    def set_picture(self, rgb: np.ndarray) -> None:
        self._print.set_picture(rgb)

    def set_look_pictures(self, pictures: dict[str, np.ndarray]) -> None:
        for look, rgb in pictures.items():
            if look in self._tiles:
                self._tiles[look].set_picture(rgb)

    def main_action(self) -> None:
        if self._printing:
            self._on_print()
        else:
            self.finish_tapped.emit()

    def _count(self, sheets: float) -> str:
        return str(int(sheets) * self._per_sheet)

    def _on_sheets(self, sheets: float) -> None:
        self._sheets = int(sheets)

    def _on_print(self) -> None:
        self.print_tapped.emit(self._sheets)

    def _on_look(self, look: str) -> None:
        self._mark(look)
        self.look_chosen.emit(look)

    def _mark(self, look: str) -> None:
        for name, tile in self._tiles.items():
            tile.setChecked(name == look)
            tile.update()
