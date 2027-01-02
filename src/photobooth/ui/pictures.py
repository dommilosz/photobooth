"""Pictures on the screen: numpy arrays to Qt, and the live picture of the camera."""

from __future__ import annotations

import math
import threading
import time

import cv2
import numpy as np
from PyQt5.QtCore import QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QImage, QPainter, QPixmap
from PyQt5.QtWidgets import QWidget

from photobooth.compose.utils import fit_photo
from photobooth.ui import theme
from photobooth.ui.theme import px
from photobooth.ui.widgets import rounded


def to_qimage(bgra: np.ndarray) -> QImage:
    """Wraps the array without copying it, so keep the array as long as the image."""
    h, w = bgra.shape[:2]
    return QImage(bgra.data, w, h, w * 4, QImage.Format_RGB32)


def to_pixmap(rgb: np.ndarray) -> QPixmap:
    bgra = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGRA)
    # Without the copy the pixmap would go on using the memory of the array.
    return QPixmap.fromImage(to_qimage(bgra).copy())


def rounded_pixmap(rgb: np.ndarray, radius: float) -> QPixmap:
    source = to_pixmap(rgb)
    result = QPixmap(source.size())
    result.fill(Qt.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(source))
    painter.drawRoundedRect(QRectF(result.rect()), px(radius), px(radius))
    painter.end()
    return result


class LiveView(QWidget):
    """What the camera sees, cut to the shape of this widget.

    ``push`` runs on the thread of the camera and does the work there: cutting, scaling
    and turning the colours round. Drawing is then only a copy.
    """

    _arrived = pyqtSignal()

    def __init__(self, radius: float = 0) -> None:
        super().__init__()
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self._radius = radius
        self._corners: QPixmap | None = None
        self._lock = threading.Lock()
        self._picture: np.ndarray | None = None
        self._announced = False
        self._target = (0, 0)
        self._still = False
        self._arrived.connect(self._on_arrived)

    def push(self, frame: np.ndarray) -> None:
        """Show a camera frame (BGR). Called on the thread of the camera."""
        width, height = self._target
        if self._still or width < 2 or height < 2:
            return
        picture = cv2.cvtColor(fit_photo(frame, width, height, fast=True), cv2.COLOR_BGR2BGRA)
        with self._lock:
            if self._still:
                return
            self._picture = picture
            announced, self._announced = self._announced, True
        if not announced:  # one call at a time, also when the screen is slow
            self._arrived.emit()

    def show_photo(self, rgb: np.ndarray) -> None:
        """Hold a photo on the screen until ``go_live``."""
        picture = cv2.cvtColor(fit_photo(rgb, *self._target), cv2.COLOR_RGB2BGRA)
        with self._lock:
            self._still, self._picture = True, picture
        self.update()

    def go_live(self) -> None:
        self._still = False

    def clear(self) -> None:
        with self._lock:
            self._still, self._picture = False, None
        self.update()

    def _on_arrived(self) -> None:
        self._announced = False
        self.update()

    def resizeEvent(self, event) -> None:
        self._target = (self.width(), self.height())
        self._corners = None
        super().resizeEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        with self._lock:
            picture = self._picture
        if picture is None:
            painter.fillRect(self.rect(), QColor(theme.PANEL))
        elif picture.shape[:2] == (self.height(), self.width()):
            painter.drawImage(0, 0, to_qimage(picture))
        else:
            painter.drawImage(self.rect(), to_qimage(picture))
        self.paint_over(painter)
        if self._radius:
            painter.drawPixmap(0, 0, self._corner_mask())

    def paint_over(self, painter: QPainter) -> None:
        """For what lies on the picture."""

    def _corner_mask(self) -> QPixmap:
        """The background around the round corners. Cheaper than cutting every frame."""
        if self._corners is None:
            self._corners = QPixmap(self.size())
            self._corners.fill(Qt.transparent)  # or it would have no transparency at all
            painter = QPainter(self._corners)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.fillRect(self.rect(), QColor(theme.INK))
            painter.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            painter.fillPath(rounded(QRectF(self.rect()), px(self._radius)), Qt.black)
            painter.end()
        return self._corners


class CaptureView(LiveView):
    """The live picture with everything guests need while they pose."""

    _FLASH_S = 0.45

    def __init__(self) -> None:
        super().__init__(radius=26)
        self._flash_timer = QTimer(self)
        self._flash_timer.timeout.connect(self._fade_flash)
        self._seconds = 0
        self._message = ""
        self._look_up = False
        self._flash_at = float("-inf")
        self._arrow_since = 0.0

    def count(self, seconds: int, message: str, look_up: bool) -> None:
        if look_up and not self._look_up:
            self._arrow_since = time.monotonic()
        self._seconds, self._message, self._look_up = seconds, message, look_up
        self.update()

    def flash(self) -> None:
        self._seconds, self._message, self._look_up = 0, "", False
        self._flash_at = time.monotonic()
        self._flash_timer.start(33)
        self.update()

    def _flash_left(self) -> float:
        return 1 - (time.monotonic() - self._flash_at) / self._FLASH_S

    def _fade_flash(self) -> None:
        if self._flash_left() <= 0:
            self._flash_timer.stop()
        self.update()

    def praise(self, message: str) -> None:
        self._seconds, self._message, self._look_up = 0, message, False
        self.update()

    def paint_over(self, painter: QPainter) -> None:
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        if self._look_up:
            if self._seconds <= 1:  # now the guests should no longer look at themselves
                painter.fillRect(self.rect(), theme.with_alpha(theme.INK, 150))
            self._paint_arrow(painter)
        elif self._message:
            self._paint_message(painter)
        if self._seconds:
            self._paint_number(painter)
        flash = self._flash_left()
        if flash > 0:
            painter.fillRect(self.rect(), QColor(255, 255, 255, round(255 * min(1, flash * 1.4))))

    def _paint_number(self, painter: QPainter) -> None:
        size = px(168)
        box = QRectF((self.width() - size) / 2, self.height() - size - px(18), size, size)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.SUN))
        painter.drawEllipse(box)
        painter.setPen(QColor(theme.INK))
        painter.setFont(theme.font(118, theme.HEAVY))
        painter.drawText(box, Qt.AlignCenter, str(self._seconds))

    def _paint_arrow(self, painter: QPainter) -> None:
        """Points at the lens above the screen."""
        image = theme.icon("arrow-big-up", 150, theme.SUN)
        bounce = abs(math.sin((time.monotonic() - self._arrow_since) * 5)) * px(16)
        left = (self.width() - image.width()) // 2
        painter.drawPixmap(left, round(px(4) + bounce), image)
        self._paint_pill(painter, px(176))

    def _paint_message(self, painter: QPainter) -> None:
        self._paint_pill(painter, px(22))

    def _paint_pill(self, painter: QPainter, top: int) -> None:
        painter.setFont(theme.font(34, theme.BOLD))
        width = painter.fontMetrics().horizontalAdvance(self._message) + px(56)
        box = QRectF((self.width() - width) / 2, top, width, px(62))
        painter.setPen(Qt.NoPen)
        painter.setBrush(theme.with_alpha(theme.INK, 190))
        painter.drawRoundedRect(box, px(31), px(31))
        painter.setPen(QColor(theme.CREAM))
        painter.drawText(box, Qt.AlignCenter, self._message)
