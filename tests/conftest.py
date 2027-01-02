from __future__ import annotations

import gc
import os
import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from photobooth import i18n  # noqa: E402
from photobooth.config import load_config  # noqa: E402


@pytest.fixture
def cfg(tmp_path):
    """The shipped settings, with everything the booth writes in a temporary folder."""
    config = load_config(tmp_path / "no own settings")
    # No bigger than the screen that Qt makes up for tests, or some taps miss it.
    config["display"].update(fullscreen=False, width=800, height=480)
    config["capture"].update(first_countdown_seconds=0, countdown_seconds=0, show_photo_ms=0)
    config["flash"].update(warmup_ms=0, settle_max_ms=0)
    config["paths"] = {
        "data_dir": str(tmp_path / "data"),
        "prints_dir": str(tmp_path / "data/prints"),
        "sessions_dir": str(tmp_path / "data/sessions"),
        "upload_queue_dir": str(tmp_path / "data/upload_queue"),
    }
    return config


@pytest.fixture
def photo(tmp_path):
    """Makes small JPEG files that stand in for photos."""

    def make(name: str = "photo.jpg", color=(200, 40, 40)) -> Path:
        path = tmp_path / name
        Image.new("RGB", (640, 480), color).save(path)
        return path

    return make


def plain(color, size=(640, 480)) -> np.ndarray:
    """A photo of one colour."""
    return np.full((size[1], size[0], 3), color, np.uint8)


@pytest.fixture(scope="session")
def qapp():
    from PyQt5.QtWidgets import QApplication

    from photobooth.fonts import load_fonts

    app = QApplication.instance() or QApplication(["test"])
    app.setStyle("Fusion")
    load_fonts()
    gc.disable()  # as in the program: not on any thread, see the fixture ``booth``
    return app


@pytest.fixture
def wait_for(qapp):
    """Runs the event loop until ``condition()`` holds."""

    def wait(condition, timeout: float = 10.0) -> None:
        deadline = time.monotonic() + timeout
        while not condition():
            assert time.monotonic() < deadline, "timed out"
            qapp.processEvents()
            time.sleep(0.002)

    return wait


@pytest.fixture(autouse=True)
def english():
    yield
    i18n.set_language("en")
