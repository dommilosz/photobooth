"""Pictures of the designs with drawn guests in them, for choosing one."""

from __future__ import annotations

import logging

from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtGui import QPixmap

from photobooth.compose.template_composer import compose_page
from photobooth.compose.template_registry import TemplateSpec
from photobooth.looks import look_by_id
from photobooth.sample_photo import sample_photos
from photobooth.ui.background import Background
from photobooth.ui.pages.designs import picture_size
from photobooth.ui.pictures import to_pixmap

log = logging.getLogger(__name__)


class DesignPreviews(QObject):
    """Made in the background and kept until the texts on them change."""

    ready = pyqtSignal(str)

    def __init__(self, background: Background) -> None:
        super().__init__()
        self._background = background
        self._pictures: dict[str, QPixmap] = {}
        self._round = 0  # pictures of an earlier round are out of date

    def picture(self, mode_id: str) -> QPixmap | None:
        return self._pictures.get(mode_id)

    def prepare(self, specs: list[TemplateSpec], texts: dict[str, str]) -> None:
        self._round += 1
        number = self._round
        self._pictures = {
            spec.mode_id: self._pictures[spec.mode_id]
            for spec in specs
            if spec.mode_id in self._pictures
        }
        sizes = [(spec, picture_size(spec)) for spec in specs if spec.valid]

        def make(index: int) -> None:
            if index >= len(sizes) or number != self._round:
                return
            spec, size = sizes[index]

            def work():
                look = look_by_id(spec.meta.look) if spec.meta.look else None
                return compose_page(spec, sample_photos(), size, texts, look)

            def done(rgb) -> None:
                if number == self._round:
                    self._pictures[spec.mode_id] = to_pixmap(rgb)
                    self.ready.emit(spec.mode_id)
                    make(index + 1)

            # One after the other, so that the live picture keeps moving.
            self._background.run(work, done, lambda _error: make(index + 1))

        make(0)
