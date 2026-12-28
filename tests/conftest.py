from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from photobooth.config import load_config  # noqa: E402


@pytest.fixture
def cfg(tmp_path):
    """The shipped config, with everything the app writes redirected to a temp folder."""
    config = load_config(ROOT / "config" / "default.yaml")
    config["display"]["fullscreen"] = False
    config["capture"].update(countdown_seconds=0, inter_photo_pause_ms=0)
    config["flash"]["warmup_ms"] = 0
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


@pytest.fixture(scope="session")
def qapp():
    from PyQt5.QtWidgets import QApplication

    return QApplication.instance() or QApplication(["test"])


@pytest.fixture
def wait_for(qapp):
    """Runs the event loop until ``condition()`` holds."""

    def wait(condition, timeout: float = 10.0) -> None:
        deadline = time.monotonic() + timeout
        while not condition():
            assert time.monotonic() < deadline, "timed out"
            qapp.processEvents()
            time.sleep(0.005)

    return wait
