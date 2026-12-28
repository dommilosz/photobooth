from __future__ import annotations

import logging
import signal
import sys
from pathlib import Path

from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtWidgets import QApplication

from photobooth.backends.camera import create_camera
from photobooth.backends.flash import create_flash
from photobooth.backends.printer import create_printer
from photobooth.backends.upload import create_upload
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.paths import ensure_data_dirs
from photobooth.ui.screens import PhotoboothApp
from photobooth.ui.theme import app_stylesheet


log = logging.getLogger(__name__)


def _log_unhandled(exc_type, exc, tb) -> None:
    log.critical("Unhandled error", exc_info=(exc_type, exc, tb))


def run_app(
    cfg: dict, mock: bool = False, dev: bool = False, config_path: Path | None = None
) -> int:
    # Without a hook PyQt aborts the whole process on any exception in a slot.
    sys.excepthook = _log_unhandled
    # High-DPI helps Windows laptops; disable on Linux kiosk (Pi Zero cost).
    if sys.platform == "win32":
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    else:
        QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
    if hasattr(Qt, "AA_CompressHighFrequencyEvents"):
        QApplication.setAttribute(Qt.AA_CompressHighFrequencyEvents, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(app_stylesheet())
    ensure_data_dirs(cfg)
    registry = TemplateRegistry(cfg)
    camera = create_camera(cfg, mock=mock)
    flash = create_flash(cfg)
    printer = create_printer(cfg, dev=dev)
    upload = create_upload(cfg, dev=dev)
    log.info("Printer: %s", printer.status_message())
    window = PhotoboothApp(cfg, camera, flash, printer, upload, registry, config_path)
    window.apply_display_mode()
    # systemctl stop / Ctrl+C: close properly, so the lamp goes off and settings are saved.
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: QTimer.singleShot(0, app.closeAllWindows))
    return app.exec_()
