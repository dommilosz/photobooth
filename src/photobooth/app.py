from __future__ import annotations

import gc
import logging
import signal
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication

from photobooth import kiosk
from photobooth.backends.camera import create_camera
from photobooth.backends.flash import create_flash
from photobooth.backends.printer import create_printer
from photobooth.backends.upload import create_upload
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.fonts import load_fonts
from photobooth.paths import ensure_data_dirs
from photobooth.ui.window import BoothWindow

log = logging.getLogger(__name__)

_TIDY_MS = 5000


def _log_unhandled(exc_type, exc, tb) -> None:
    log.critical("Unhandled error", exc_info=(exc_type, exc, tb))


def _tidy_up_here() -> QTimer:
    """Let only this thread take apart what nobody uses any more.

    Python does that on whichever thread happens to run, also with objects of Qt, which only
    the thread of the screen may touch. What the imports left behind stays anyway and is put
    aside: looking through the rest takes a millisecond or two, too short to be seen in the
    live picture.
    """
    gc.disable()
    gc.collect()
    gc.freeze()
    timer = QTimer()
    timer.timeout.connect(lambda: gc.collect())
    timer.start(_TIDY_MS)
    return timer


def run_app(
    cfg: dict, mock: bool = False, dev: bool = False, config_path: Path | None = None
) -> int:
    # Without a hook PyQt ends the whole process on any exception in a slot.
    sys.excepthook = _log_unhandled
    kiosk.choose_screen()
    if sys.platform == "win32":
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    else:
        QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_CompressHighFrequencyEvents, True)
    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    load_fonts()
    ensure_data_dirs(cfg)
    tidying = _tidy_up_here()
    window = BoothWindow(
        cfg,
        create_camera(cfg, mock=mock),
        create_flash(cfg),
        create_printer(cfg, dev=dev),
        create_upload(cfg, dev=dev),
        TemplateRegistry(cfg),
        config_path,
    )
    window.apply_display_mode()
    # systemctl stop and Ctrl+C: close properly, so that the lamp goes off.
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: QTimer.singleShot(0, app.closeAllWindows))
    # Runs in the event loop: when the screen hangs, systemd starts the booth again. It
    # also gives Python a chance to notice the signals above.
    heartbeat = QTimer()
    heartbeat.timeout.connect(kiosk.still_alive)
    heartbeat.start(1000)
    kiosk.ready()
    code = app.exec_()
    tidying.stop()
    gc.enable()
    return kiosk.EXIT_BY_HOST if window.closed_by_host else code
