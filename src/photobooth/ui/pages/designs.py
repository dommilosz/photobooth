from __future__ import annotations

from PyQt5.QtCore import QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFontMetrics, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QAbstractButton, QHBoxLayout, QScrollArea, QScroller, QVBoxLayout, QWidget

from photobooth.compose.template_registry import TemplateSpec
from photobooth.i18n import language, tr
from photobooth.ui import theme
from photobooth.ui.pages.page import BackPage
from photobooth.ui.theme import px
from photobooth.ui.widgets import Button, touch_scroll

# Room for a picture of the design, in dots of the 1024 x 600 screen.
PICTURE_HEIGHT = 366
PICTURE_WIDTH = 390
_STRIP_GAP = 10


def picture_size(spec: TemplateSpec) -> tuple[int, int]:
    """Size of one page in the picture, in real dots."""
    width, height = spec.page_size_px(100)
    scale = min(px(PICTURE_HEIGHT) / height, px(PICTURE_WIDTH) / width)
    return round(width * scale), round(height * scale)


class DesignCard(QAbstractButton):
    def __init__(self, spec: TemplateSpec, scale: float = 1.0, width: float = 0) -> None:
        super().__init__()
        self.spec = spec
        self._scale = scale
        self._picture: QPixmap | None = None
        self._pages = 2 if spec.meta.category == "strip" else 1
        self._page_size = tuple(round(side * scale) for side in picture_size(spec))
        small = max(0.8, scale)
        self._title_font = theme.font(26 * small, theme.BOLD)
        self._info_font = theme.font(20 * small)
        self._marked = False
        self.setFocusPolicy(Qt.NoFocus)
        size = self._size()
        self.setFixedSize(QSize(px(width), size.height()) if width else size)

    def _size(self) -> QSize:
        pages = self._page_size[0] * self._pages + px(_STRIP_GAP) * (self._pages - 1)
        words = max(
            QFontMetrics(self._title_font).horizontalAdvance(self.spec.name(language())),
            QFontMetrics(self._info_font).horizontalAdvance(self._info()),
        )
        width = max(pages, words) + px(36)
        return QSize(width, px(PICTURE_HEIGHT * self._scale) + px(20) + self._words_height())

    def _words_height(self) -> int:
        return (
            QFontMetrics(self._title_font).height() + QFontMetrics(self._info_font).height() + px(22)
        )

    def _info(self) -> str:
        kind = tr("two_strips" if self._pages == 2 else "full_print")
        return f"{tr('photos', n=self.spec.capture_count)} · {kind}"

    def set_picture(self, picture: QPixmap) -> None:
        self._picture = picture
        self.update()

    def set_marked(self, marked: bool) -> None:
        self._marked = marked
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        border = theme.SUN if self._marked or self.isDown() else theme.PANEL
        painter.setPen(QPen(QColor(border), px(3)))
        painter.setBrush(QColor(theme.RAISED if self.isDown() else theme.PANEL))
        painter.drawRoundedRect(rect, px(22), px(22))

        width, height = self._page_size
        gap = px(_STRIP_GAP)
        left = (self.width() - width * self._pages - gap * (self._pages - 1)) // 2
        top = px(16) + (px(PICTURE_HEIGHT * self._scale) - height) // 2
        for page in range(self._pages):
            box = QRect(left + page * (width + gap), top, width, height)
            if self._picture is None:
                painter.fillRect(box, QColor(theme.RAISED))
            else:
                painter.drawPixmap(box, self._picture)

        painter.setPen(QColor(theme.CREAM))
        painter.setFont(self._title_font)
        words = QRect(0, self.height() - self._words_height(), self.width(), self._words_height())
        title_height = painter.fontMetrics().height()
        words.setHeight(title_height)
        name = painter.fontMetrics().elidedText(
            self.spec.name(language()), Qt.ElideRight, self.width() - px(20)
        )
        painter.drawText(words, Qt.AlignCenter, name)
        painter.setPen(QColor(theme.DIM))
        painter.setFont(self._info_font)
        words.translate(0, title_height)
        painter.drawText(words, Qt.AlignHCenter | Qt.AlignTop, self._info())
        if self._marked:
            painter.drawPixmap(
                self.width() - px(46), px(12), theme.icon("circle-check", 34, theme.SUN)
            )


class DesignsPage(BackPage):
    chosen = pyqtSignal(str)

    def __init__(self, specs: list[TemplateSpec]) -> None:
        super().__init__()
        self.cards = {spec.mode_id: DesignCard(spec) for spec in specs}
        column = QVBoxLayout(self)
        column.setContentsMargins(0, px(16), 0, px(20))
        column.setSpacing(px(14))

        head = QHBoxLayout()
        head.setContentsMargins(px(20), 0, px(20), 0)
        head.addWidget(Button("", self.back.emit, icon="arrow-left", height=64, width=64, size=28))
        title = theme.label(tr("choose_design"), 38, theme.HEAVY, align=Qt.AlignCenter)
        head.addWidget(title, 1)
        self._left = Button("", lambda: self._turn(-1), icon="chevron-left", height=64, width=64)
        self._right = Button("", lambda: self._turn(1), icon="chevron-right", height=64, width=64)
        head.addWidget(self._left)
        head.addSpacing(px(10))
        head.addWidget(self._right)
        column.addLayout(head)

        self._scroll = QScrollArea()
        touch_scroll(self._scroll, horizontal=True)
        inside = QWidget()
        row = QHBoxLayout(inside)
        row.setContentsMargins(px(24), 0, px(24), 0)
        row.setSpacing(px(18))
        row.addStretch(1)
        for mode_id, card in self.cards.items():
            card.clicked.connect(lambda _checked=False, m=mode_id: self.chosen.emit(m))
            row.addWidget(card)
        row.addStretch(1)
        self._scroll.setWidget(inside)
        column.addWidget(self._scroll, 1)
        bar = self._scroll.horizontalScrollBar()
        bar.valueChanged.connect(self._refresh_arrows)
        bar.rangeChanged.connect(self._refresh_arrows)

    def rewind(self) -> None:
        """Every guest starts at the first design."""
        QScroller.scroller(self._scroll.viewport()).stop()
        self._scroll.horizontalScrollBar().setValue(0)
        self._refresh_arrows()

    def _turn(self, direction: int) -> None:
        bar = self._scroll.horizontalScrollBar()
        step = round(self._scroll.viewport().width() * 0.8)
        target = min(bar.maximum(), max(0, bar.value() + direction * step))
        QScroller.scroller(self._scroll.viewport()).scrollTo(QPointF(target, 0), 350)

    def _refresh_arrows(self, *_args) -> None:
        bar = self._scroll.horizontalScrollBar()
        scrolls = bar.maximum() > 0
        self._left.setVisible(scrolls)
        self._right.setVisible(scrolls)
        self._left.setEnabled(bar.value() > 0)
        self._right.setEnabled(bar.value() < bar.maximum())
