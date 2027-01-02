from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QWidget


class Page(QWidget):
    """One screen. It tells the booth through signals what somebody wants."""

    def main_action(self) -> None:
        """What the space bar or a Bluetooth remote does on this page."""


class BackPage(Page):
    back = pyqtSignal()
