"""Whole booth: real windows and buttons, fake camera, printer and upload."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from PIL import Image
from PyQt5.QtWidgets import QPushButton

from photobooth.backends.camera import CameraBackend
from photobooth.backends.mock_flash import MockFlash
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.config import load_config, save_config
from photobooth.session import make_session_id
from photobooth.ui import screens


class FakeCamera(CameraBackend):
    def __init__(self) -> None:
        self.ready = True
        self.failures = 0  # how many of the next shots fail
        self.shots = 0

    def start_preview(self) -> None: ...

    def stop(self) -> None: ...

    def set_mirror(self, enabled) -> None: ...

    def set_frame_callback(self, callback) -> None: ...

    def is_ready(self) -> bool:
        return self.ready

    def capture_still(self, path: str) -> bool:
        if self.failures > 0:
            self.failures -= 1
            return False
        self.shots += 1
        Image.new("RGB", (640, 480), (self.shots * 40 % 255, 90, 90)).save(path)
        return True


class FakePrinter:
    def __init__(self) -> None:
        self.jobs: list[Path] = []
        self.ok = True

    def print_image(self, path, media=None) -> bool:
        self.jobs.append(path)
        return self.ok

    def status_message(self) -> str:
        return "fake"


class FakeUpload:
    live = True

    def __init__(self) -> None:
        self.sessions: dict[str, list[str]] = {}
        self.error: Exception | None = None

    def upload_session(self, session_id, files) -> bool:
        self.sessions[session_id] = sorted(files)
        if self.error:
            raise self.error
        return True

    def test_connection(self) -> bool:
        if self.error:
            raise self.error
        return True

    def retry_pending(self) -> int:
        return 0


class Booth:
    def __init__(self, cfg, wait_for, config_path) -> None:
        self.cfg = cfg
        self.camera, self.printer, self.upload = FakeCamera(), FakePrinter(), FakeUpload()
        self.wait_for = wait_for
        self.window = screens.PhotoboothApp(
            cfg,
            self.camera,
            MockFlash(),
            self.printer,
            self.upload,
            TemplateRegistry(cfg),
            config_path,
        )
        self.window.apply_display_mode()

    def button(self, text: str) -> QPushButton | None:
        for button in self.window.findChildren(QPushButton):
            if button.text() == text and button.isVisible():
                return button
        return None

    def click(self, *texts: str) -> None:
        for text in texts:
            button = self.button(text)
            assert button is not None, f"no {text!r} button on the screen"
            button.click()

    def shoot(self) -> None:
        self.click("START")
        self.wait_for(lambda: self.button("Print"))

    def run_for(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        self.wait_for(lambda: time.monotonic() > end)

    @property
    def page(self) -> str:
        names = ["start", "review", "settings", "pin"]
        return names[self.window._main_stack.currentIndex()]


@pytest.fixture
def booth(cfg, wait_for, tmp_path):
    cfg["layout"]["mode"] = "strip_3_large"
    booth = Booth(cfg, wait_for, tmp_path / "local.yaml")
    yield booth
    booth.window.close()


def test_session_from_start_to_print(booth):
    booth.shoot()
    assert booth.camera.shots == 3
    booth.click("Print")
    booth.wait_for(lambda: booth.printer.jobs)
    with Image.open(booth.printer.jobs[0]) as sheet:
        assert sheet.size == (1181, 1772)
    booth.wait_for(lambda: booth.upload.sessions)
    (session_id, files), *others = booth.upload.sessions.items()
    assert not others and session_id.startswith("photobooth_")
    assert files == ["photo_01.jpg", "photo_02.jpg", "photo_03.jpg", "sheet.jpg"]


def test_double_tap_prints_one_sheet(booth):
    booth.shoot()
    button = booth.button("Print")
    button.click()
    button.click()
    booth.run_for(0.2)
    assert len(booth.printer.jobs) == 1


def test_failed_print_can_be_repeated(booth):
    booth.printer.ok = False
    booth.shoot()
    booth.click("Print")
    booth.wait_for(lambda: booth.button("Print").isEnabled())
    booth.printer.ok = True
    booth.click("Print")
    booth.wait_for(lambda: len(booth.printer.jobs) == 2)


def test_one_failed_shot_is_repeated(booth):
    booth.camera.failures = 1
    booth.shoot()
    assert booth.camera.shots == 3


def test_failed_session_does_not_offer_the_previous_guests_photos(booth, monkeypatch):
    monkeypatch.setattr(screens, "_AFTER_PRINT_MS", 300)
    booth.shoot()
    booth.camera.failures = 100
    booth.click("Retake", "START")
    booth.wait_for(lambda: "Error" in booth.window._print_status.text())
    assert booth.page == "review" and booth.button("Print") is None
    assert booth.window._review_source is None
    booth.wait_for(lambda: booth.page == "start")  # and frees itself for the next guests


def test_timer_after_a_print_leaves_the_next_session_alone(booth, monkeypatch):
    monkeypatch.setattr(screens, "_AFTER_PRINT_MS", 200)
    booth.shoot()
    booth.click("Print")
    booth.wait_for(lambda: booth.window._idle_timer.isActive())
    booth.cfg["capture"]["countdown_seconds"] = 1
    booth.click("Retake", "START")
    booth.run_for(0.5)
    assert booth.window._worker is not None and booth.button("START") is None
    booth.wait_for(lambda: booth.button("Print"))


def test_upload_error_does_not_end_the_session(booth):
    booth.upload.error = OSError("network is down")
    booth.shoot()
    booth.wait_for(lambda: "queued" in booth.window._upload_status.text())
    assert booth.button("Print").isEnabled()


def test_no_start_without_a_camera(booth):
    booth.camera.ready = False
    booth.wait_for(lambda: not booth.button("START").isEnabled())
    assert "camera" in booth.window._notice.text()
    booth.camera.ready = True
    booth.wait_for(lambda: booth.button("START").isEnabled())


def test_settings_need_the_pin(booth):
    booth.click("Settings", *"9999")
    assert booth.page == "pin"
    booth.click(*"1234")
    assert booth.page == "settings"
    booth.click("Cancel")
    assert booth.page == "start"


def test_settings_stay_out_of_reach_during_a_session(booth):
    booth.cfg["capture"]["countdown_seconds"] = 1
    booth.click("START")
    assert booth.button("Settings") is None
    booth.wait_for(lambda: booth.button("Print"))


def test_saved_settings_reach_the_file(booth, tmp_path):
    booth.click("Settings", *"1234")
    booth.window._event_edit.setText("Łucja's birthday")
    booth.click("Save")
    assert load_config(tmp_path / "local.yaml")["event_name"] == "Łucja's birthday"
    assert booth.window._event_label.text() == "Łucja's birthday"


def test_closing_keeps_edits_made_by_hand(booth, tmp_path):
    booth.run_for(0.1)
    save_config({"event_name": "edited in a terminal"}, tmp_path / "local.yaml")
    booth.window.close()
    assert load_config(tmp_path / "local.yaml")["event_name"] == "edited in a terminal"


def test_failing_upload_test_is_shown(booth):
    booth.upload.error = OSError("network is down")
    booth.click("Settings", *"1234", "Test Nextcloud upload")
    booth.wait_for(lambda: "failed" in booth.window._diag_status.text())


def test_session_id_is_unique(tmp_path):
    ids = set()
    for _ in range(3):
        session_id = make_session_id("Łódź / Ola & Jan", tmp_path)
        (tmp_path / session_id).mkdir()
        ids.add(session_id)
    assert len(ids) == 3
    assert all("/" not in i and "&" not in i for i in ids)
