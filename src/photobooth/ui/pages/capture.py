from __future__ import annotations

import random

import numpy as np
from PyQt5.QtCore import QRect, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QVBoxLayout, QWidget

from photobooth.compose.utils import fit_photo
from photobooth.i18n import choices, tr
from photobooth.ui import theme
from photobooth.ui.pages.page import Page
from photobooth.ui.pictures import CaptureView, rounded_pixmap
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button

_SIDE = 204
_MARGIN = 20


class _ShotList(QWidget):
    """One frame for every photo of the session, filled as they are taken."""

    def __init__(self) -> None:
        super().__init__()
        self._aspects: list[float] = []
        self._pictures: list[QPixmap | None] = []
        self._current = -1

    def begin(self, aspects: list[float], photos: list[np.ndarray | None]) -> None:
        self._aspects = aspects
        self._pictures = [None] * len(aspects)
        for number, photo in enumerate(photos):
            if photo is not None:
                self.fill(number, photo)
        self.update()

    def set_current(self, number: int) -> None:
        self._current = number
        self.update()

    def fill(self, number: int, photo: np.ndarray) -> None:
        box = self._boxes()[number]
        small = fit_photo(photo, max(2, box.width()), max(2, box.height()))
        self._pictures[number] = rounded_pixmap(small, 10)
        self.update()

    def _boxes(self) -> list[QRect]:
        count, gap = len(self._aspects), px(12)
        room = (self.height() - gap * (count - 1)) / max(1, count)
        boxes, top = [], 0.0
        for aspect in self._aspects:
            width = min(self.width(), min(room, px(150)) * aspect)
            height = width / aspect
            left = (self.width() - width) / 2
            boxes.append(QRect(round(left), round(top), round(width), round(height)))
            top += height + gap
        return boxes

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        for number, box in enumerate(self._boxes()):
            current = number == self._current
            picture = self._pictures[number]
            inner = QRectF(box).adjusted(1.5, 1.5, -1.5, -1.5)
            painter.setPen(Qt.NoPen)
            if picture is not None:
                painter.drawPixmap(box, picture)
            else:
                painter.setBrush(QColor(theme.PANEL))
                painter.drawRoundedRect(inner, px(10), px(10))
                painter.setPen(QColor(theme.SUN if current else theme.FAINT))
                painter.setFont(theme.font(34, theme.BOLD))
                painter.drawText(box, Qt.AlignCenter, str(number + 1))
            if current:
                painter.setPen(QPen(QColor(theme.SUN), px(4)))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(inner, px(10), px(10))


class CapturePage(Page):
    cancel_tapped = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.view = CaptureView()
        self.view.setParent(self)
        self._aspects: list[float] = [4 / 3]
        self._side = QWidget(self)
        column = QVBoxLayout(self._side)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(px(14))
        self._title = theme.label("", 24, theme.BOLD, align=Qt.AlignCenter)
        self._shots = _ShotList()
        column.addWidget(self._title)
        column.addWidget(self._shots, 1)
        column.addWidget(
            Button(tr("cancel"), self.cancel_tapped.emit, icon="x", size=21, height=64)
        )

    def begin(self, aspects: list[float], photos: list[np.ndarray | None], first: int) -> None:
        self._aspects = aspects
        self._place(first)
        self._side.layout().activate()
        self._shots.begin(aspects, photos)
        self.view.clear()
        self.view.count(0, "", look_up=False)
        self._show_progress(first)

    def count(self, number: int, seconds: int) -> None:
        self._place(number)
        self._show_progress(number)
        self.view.go_live()
        if seconds <= 2:
            self.view.count(seconds, tr("look_up"), look_up=True)
        else:
            self.view.count(seconds, tr("find_place" if number == 0 else "next_pose"), look_up=False)

    def shutter(self) -> None:
        self.view.flash()

    def show_photo(self, number: int, photo: np.ndarray) -> None:
        self.view.show_photo(photo)
        self.view.praise(random.choice(choices("praise")))
        self._shots.fill(number, photo)

    def _show_progress(self, number: int) -> None:
        self._title.setText(tr("photo_of", n=number + 1, total=len(self._aspects)))
        self._shots.set_current(number)

    def _place(self, number: int) -> None:
        """The picture gets the shape that the photo will have on the print."""
        aspect = self._aspects[min(number, len(self._aspects) - 1)]
        margin = px(_MARGIN)
        room_w = self.width() - px(_SIDE) - 3 * margin
        room_h = self.height() - 2 * margin
        width = min(room_w, round(room_h * aspect))
        height = min(room_h, round(width / aspect))
        self.view.setGeometry(
            margin + (room_w - width) // 2, margin + (room_h - height) // 2, width, height
        )

    def resizeEvent(self, event) -> None:
        margin, side = px(_MARGIN), px(_SIDE)
        self._side.setGeometry(
            self.width() - side - margin, margin, side, self.height() - 2 * margin
        )
        self._place(0)
        super().resizeEvent(event)
