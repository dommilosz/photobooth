"""The whole booth: real pages and taps on them, with a made-up camera, printer and cloud."""

from __future__ import annotations

import gc
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from conftest import plain
from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QWidget

from photobooth.backends.camera import CameraBackend, CameraError, save_photo
from photobooth.backends.mock_flash import MockFlash
from photobooth.backends.printer import PrinterBackend, PrinterError, PrinterState
from photobooth.backends.upload import UploadBackend
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.config import load_config, save_config
from photobooth.i18n import tr
from photobooth.paths import ensure_data_dirs
from photobooth.ui import window as booth_window
from photobooth.ui.window import BoothWindow
from photobooth.ui.widgets import Button

COLOURS = [(200, 60, 60), (60, 180, 60), (60, 60, 200), (200, 180, 40), (180, 60, 180)]


class FakeCamera(CameraBackend):
    def __init__(self) -> None:
        self.ready = True
        self.failures = 0  # how many of the next photos fail
        self.shots = 0
        self.callback = None

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def set_frame_callback(self, callback) -> None:
        self.callback = callback

    def set_mirror(self, enabled) -> None: ...

    def is_ready(self) -> bool:
        return self.ready

    def take_photo(self, path: Path) -> np.ndarray:
        if not self.ready:
            raise CameraError("unplugged")
        if self.failures > 0:
            self.failures -= 1
            raise CameraError("blurred")
        picture = plain(COLOURS[self.shots % len(COLOURS)])
        self.shots += 1
        save_photo(path, cv2.cvtColor(picture, cv2.COLOR_RGB2BGR))
        return picture


class FakePrinter(PrinterBackend):
    """Prints at once, unless it has a problem."""

    def __init__(self) -> None:
        self.sheets: list[Path] = []
        self.problem = ""
        self.slow = False  # the sheet stays in the printer

    def submit(self, sheet, media) -> str:
        if self.problem:
            raise PrinterError(self.problem)
        self.sheets.append(sheet)
        return str(len(self.sheets))

    def state(self) -> PrinterState:
        busy = self.slow and bool(self.sheets)
        jobs = (str(len(self.sheets)),) if busy else ()
        return PrinterState(jobs, busy, busy, self.problem)


class FakeUpload(UploadBackend):
    live = True

    def __init__(self) -> None:
        self.sessions: dict[str, list[str]] = {}
        self.error: Exception | None = None

    def upload_session(self, session_id, files) -> bool:
        assert all(path.is_file() for path in files.values())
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
    def __init__(self, cfg, wait_for, tmp_path) -> None:
        cfg["print"]["seconds_per_sheet"] = 0.2
        ensure_data_dirs(cfg)
        self.cfg = cfg
        self.camera, self.printer, self.upload = FakeCamera(), FakePrinter(), FakeUpload()
        self.wait_for = wait_for
        self.own_settings = tmp_path / "local.yaml"
        self.prints = tmp_path / "data/prints"
        self.photos = tmp_path / "data/sessions"
        self.window = BoothWindow(
            cfg, self.camera, MockFlash(), self.printer, self.upload,
            TemplateRegistry(cfg), self.own_settings,
        )
        self.window.apply_display_mode()
        self.run_for(0.02)

    def run_for(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        self.wait_for(lambda: time.monotonic() > end)

    def button(self, text: str) -> Button | None:
        """The visible button with this text, the one on top if there are several."""
        found = [b for b in self.window.findChildren(Button) if b.text() == text and b.isVisible()]
        return found[-1] if found else None

    def touch(self, widget: QWidget, at: QPoint | None = None) -> None:
        """Like a finger: through the window, so that what lies on top gets it."""
        place = widget.mapTo(self.window, at or widget.rect().center())
        QTest.mouseClick(self.window.windowHandle(), Qt.LeftButton, Qt.NoModifier, place)

    def tap(self, *keys: str) -> None:
        """Tap buttons, named by the key of their text."""
        for key in keys:
            self.tap_text(tr(key))

    def tap_text(self, text: str) -> None:
        button = self.button(text)
        assert button is not None, f"no {text!r} on the {self.page} page"
        self.touch(button)
        self.run_for(0.01)

    @property
    def page(self) -> str:
        return type(self.window._page).__name__.removesuffix("Page").lower()

    @property
    def words(self) -> str:
        """Everything that is written on the open page and on a dialog above it."""
        from PyQt5.QtWidgets import QLabel

        labels = self.window.findChildren(QLabel) + self.window.findChildren(Button)
        return "\n".join(label.text() for label in labels if label.isVisible())

    def choose(self, mode_id: str) -> None:
        self.tap("start")
        assert self.page == "designs"
        card = self.window._designs.cards[mode_id]
        self.window._designs._scroll.ensureWidgetVisible(card)
        self.run_for(0.02)
        self.touch(card)

    def shoot(self, mode_id: str = "strip_film") -> None:
        """Everything up to the page with the filters."""
        self.choose(mode_id)
        self.wait_for(lambda: self.page == "result")
        self.wait_for(lambda: self.window._session.preview is not None)

    def picture_of_print(self, number: int = 0) -> np.ndarray:
        return cv2.imread(str(self.printer.sheets[number]))[:, :, ::-1]


@pytest.fixture
def booth(cfg, wait_for, tmp_path, monkeypatch):
    monkeypatch.setattr(booth_window, "_GUARD_S", 0.0)
    booth = Booth(cfg, wait_for, tmp_path)
    yield booth
    booth.window.close()
    # PyQt crashes when Python takes a window apart that another thread has just told
    # something. So that has to arrive first.
    booth.run_for(0.01)
    gc.collect()


# --- guests ------------------------------------------------------------------------------


def test_session_from_start_to_print(booth):
    booth.shoot("strip_film")
    count = booth.window._session.spec.capture_count
    assert booth.camera.shots == count
    booth.tap("print")
    assert booth.page == "printing"
    booth.wait_for(lambda: booth.printer.sheets and booth.upload.sessions)
    assert booth.picture_of_print().shape == (1872, 1248, 3)
    ((session_id, files),) = booth.upload.sessions.items()
    assert session_id.startswith("Photobooth_")
    assert files == [f"photo_{n:02d}.jpg" for n in range(1, count + 1)] + ["print.jpg"]
    booth.wait_for(lambda: tr("print_out") in booth.words)
    booth.tap("finish")
    assert booth.page == "start"


def test_filter_and_copies_reach_the_paper(booth):
    booth.shoot("full_cover")
    booth.touch(booth.window._result._tiles["mono"])
    booth.touch(booth.window._result._stepper._more)
    booth.tap("print")
    booth.wait_for(lambda: len(booth.printer.sheets) == 2)
    centre = booth.picture_of_print()[800:1000, 500:700].astype(int)
    assert np.ptp(centre, axis=2).max() < 8  # grey
    booth.run_for(0.1)
    assert len(booth.printer.sheets) == 2


def test_one_design_needs_no_choice(booth):
    booth.window.change("layout", "offer", ["full_comic"])
    booth.window._show_start()
    booth.tap("start")
    assert booth.page == "capture"
    booth.wait_for(lambda: booth.page == "result")
    assert booth.window._session.spec.mode_id == "full_comic"


def test_configured_design_comes_first(booth):
    booth.window.change("layout", "mode", "strip_disco")
    booth.window._show_start()
    booth.tap("start")
    assert next(iter(booth.window._designs.cards)) == "strip_disco"


def test_second_tap_of_a_double_tap_is_ignored(booth, monkeypatch):
    monkeypatch.setattr(booth_window, "_GUARD_S", 0.2)
    start = booth.button("START")
    booth.run_for(0.25)
    booth.touch(start)
    booth.touch(start)  # there is a design at this place now
    booth.run_for(0.1)
    assert booth.page == "designs"


def test_print_is_sent_once(booth):
    booth.shoot()
    for _ in range(3):
        booth.window._result._on_print()
    booth.wait_for(lambda: booth.printer.sheets)
    booth.run_for(0.2)
    assert len(booth.printer.sheets) == 1 and len(booth.upload.sessions) == 1


def test_one_more_print_up_to_the_limit(booth, monkeypatch):
    monkeypatch.setattr(booth_window, "_MORE_PAUSE_MS", 20)
    booth.cfg["print"]["max_copies"] = 2
    booth.shoot("strip_film")
    booth.tap("print")
    booth.wait_for(lambda: len(booth.printer.sheets) == 1)
    booth.tap("more_strips")
    booth.wait_for(lambda: len(booth.printer.sheets) == 2)
    assert booth.button(tr("more_strips")) is None


def test_failed_photo_is_repeated(booth):
    booth.camera.failures = 2
    booth.shoot("full_grid_4")
    assert booth.camera.shots == 4


def test_camera_unplugged_during_a_session(booth):
    booth.cfg["capture"]["countdown_seconds"] = 1
    booth.choose("strip_film")
    booth.wait_for(lambda: booth.camera.shots == 1)
    booth.camera.ready = False
    booth.wait_for(lambda: booth.page == "start")
    assert tr("photo_failed") in booth.words
    booth.tap("close")
    booth.wait_for(lambda: tr("no_camera") in booth.words)
    assert booth.button("START") is None
    booth.camera.ready = True
    booth.wait_for(lambda: booth.button("START"))
    booth.shoot()
    assert len(booth.upload.sessions) == 0


def test_retake_replaces_one_photo(booth):
    booth.shoot("full_grid_4")
    first, second = booth.window._session.photos[:2]
    place = booth.window._result._print._photos()[1].center()
    booth.touch(booth.window._result._print, place)
    assert tr("retake_sure") in booth.words
    booth.tap("yes")
    booth.wait_for(lambda: booth.page == "result" and booth.camera.shots == 5)
    photos = booth.window._session.photos
    assert photos[0] is first and (photos[1] != second).any()
    booth.tap("print")
    booth.wait_for(lambda: booth.upload.sessions)
    saved = cv2.imread(str(next(booth.photos.glob("*/photo_02.jpg"))))[:, :, ::-1]
    assert abs(saved.astype(int) - photos[1]).max() < 4


def test_cancelled_retake_keeps_the_photo(booth):
    booth.shoot("full_grid_4")
    before = list(booth.window._session.photos)
    booth.cfg["capture"]["first_countdown_seconds"] = 3
    booth.window._shoot([2])
    booth.run_for(0.05)
    booth.tap("cancel")
    assert booth.page == "result"
    assert all(a is b for a, b in zip(before, booth.window._session.photos))


def test_cancel_goes_back_to_the_start(booth):
    booth.cfg["capture"]["countdown_seconds"] = 3
    booth.choose("strip_film")
    booth.wait_for(lambda: booth.camera.shots == 1)
    booth.tap("cancel")
    assert booth.page == "start" and booth.window._session is None
    # The next guests do not have to wait, and get none of these photos.
    booth.cfg["capture"]["countdown_seconds"] = 0
    booth.shoot("full_cover")
    booth.tap("print")
    booth.wait_for(lambda: booth.upload.sessions)
    assert len(booth.upload.sessions) == 1


def test_start_over_asks_first(booth):
    booth.shoot()
    booth.tap("start_over", "no")
    assert booth.page == "result"
    booth.tap("start_over", "yes")
    assert booth.page == "designs"
    booth.run_for(0.1)
    assert not booth.printer.sheets and not booth.upload.sessions


def test_without_a_print(booth):
    booth.shoot()
    booth.tap("no_print")
    assert tr("photos_saved") in booth.words
    booth.wait_for(lambda: booth.upload.sessions)
    booth.run_for(0.1)
    assert not booth.printer.sheets


def test_photos_of_guests_who_left_are_kept(booth, monkeypatch):
    monkeypatch.setattr(booth_window, "_GRACE_S", 1)
    booth.cfg["ui"]["idle_timeout_sec"] = 0.1
    booth.shoot()
    booth.wait_for(lambda: tr("still_there") in booth.words)
    booth.tap("go_on")
    assert booth.page == "result"
    booth.wait_for(lambda: tr("still_there") in booth.words)
    booth.wait_for(lambda: booth.page == "start")
    booth.wait_for(lambda: booth.upload.sessions)
    assert not booth.printer.sheets


def test_without_filters_and_printer(booth):
    booth.window.change("filters", "enabled", False)
    booth.window.change("print", "enabled", False)
    booth.window._show_start()
    booth.shoot()
    assert booth.button(tr("print")) is None
    booth.tap("finish")
    booth.wait_for(lambda: booth.upload.sessions)
    assert not booth.printer.sheets


def test_remote_control(booth):
    """A Bluetooth shutter button or a space bar does what the main button does."""
    booth.window.change("layout", "guest_choice", False)
    booth.window._show_start()
    QTest.keyClick(booth.window, Qt.Key_Space)
    booth.wait_for(lambda: booth.page == "result")
    QTest.keyClick(booth.window, Qt.Key_VolumeUp)
    booth.wait_for(lambda: booth.printer.sheets)


# --- things that go wrong ------------------------------------------------------------------


def test_no_start_without_a_camera(booth):
    booth.camera.ready = False
    booth.wait_for(lambda: tr("no_camera") in booth.words)
    assert booth.button("START") is None
    QTest.keyClick(booth.window, Qt.Key_Space)
    assert booth.page == "start"
    booth.camera.ready = True
    booth.wait_for(lambda: booth.button("START"))


def test_printer_that_is_switched_off(booth):
    booth.printer.problem = "off"
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: tr("printer_off") in booth.words)  # guests know at once
    booth.tap("finish")
    booth.wait_for(lambda: booth.button(tr("printer_off")))
    booth.tap("printer_off")
    assert tr("printer_off_fix") in booth.words
    booth.printer.problem = ""
    booth.tap("try_again")
    booth.wait_for(lambda: booth.printer.sheets)
    booth.wait_for(lambda: booth.button(tr("printer_off")) is None)


def test_next_guests_while_the_printer_works(booth):
    booth.printer.slow = True
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: booth.printer.sheets)
    booth.tap("finish")
    booth.wait_for(lambda: "Printing" in booth.words)
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: tr("print_waits", n=1) in booth.words)
    assert len(booth.printer.sheets) == 1  # never two at once
    booth.printer.slow = False
    booth.wait_for(lambda: len(booth.printer.sheets) == 2)


def test_upload_error_is_no_problem_for_guests(booth):
    booth.upload.error = OSError("network is down")
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: booth.printer.sheets and booth.upload.sessions)
    booth.wait_for(lambda: tr("print_out") in booth.words)


def test_full_memory_card(booth, monkeypatch):
    monkeypatch.setattr(booth_window, "_LOW_STORAGE", 10**18)
    booth.wait_for(lambda: booth.button(tr("storage_low")))
    booth.tap("storage_low")
    assert tr("storage_low_fix") in booth.words


def test_sheet_that_cannot_be_made(booth, monkeypatch):
    def broken(*_args, **_more):
        raise OSError("no space left on device")

    monkeypatch.setattr(booth_window, "compose_sheet", broken)
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: tr("did_not_work") in booth.words)
    booth.wait_for(lambda: booth.upload.sessions)  # the photos are still worth keeping
    booth.tap("finish")
    assert booth.page == "start"


# --- settings --------------------------------------------------------------------------------


def open_settings(booth, tab: str = "event") -> None:
    booth.window._start.settings_tapped.emit()
    for digit in "1234":
        booth.tap_text(digit)
    assert booth.page == "settings"
    booth.tap(f"tab_{tab}")


def test_settings_need_the_pin(booth):
    gear = booth.window._start._gear
    booth.touch(gear)
    for digit in "9999":
        booth.tap_text(digit)
    assert booth.page == "pin" and tr("wrong_pin") in booth.words
    for digit in "1234":
        booth.tap_text(digit)
    assert booth.page == "settings"
    booth.tap("settings")
    assert booth.page == "start"


def test_typed_event_name_is_saved_and_shown(booth):
    open_settings(booth)
    booth.tap_text("Photobooth")
    booth.window._entry.edit.clear()
    for key in ("o", "l", "a", "123", "&", "abc", "ąęł", "ż"):
        booth.tap_text(key)
    booth.tap("key_done")
    booth.wait_for(booth.own_settings.is_file)
    assert load_config(booth.own_settings)["event_name"] == "ola&ż"
    booth.tap("settings")
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: booth.upload.sessions)
    assert next(iter(booth.upload.sessions)).startswith("ola_ż_")


def test_only_changes_are_written(booth):
    booth.window.change("print", "max_copies", 5)
    booth.wait_for(booth.own_settings.is_file)
    assert "max_copies: 5" in booth.own_settings.read_text()
    assert "event_name" not in booth.own_settings.read_text()


def test_closing_keeps_changes_made_by_hand(booth):
    save_config({**booth.cfg, "event_name": "typed in a terminal"}, booth.own_settings)
    booth.window.close()
    assert load_config(booth.own_settings)["event_name"] == "typed in a terminal"


def test_language_changes_at_once(booth):
    open_settings(booth)
    booth.tap_text("Polski")
    assert booth.page == "settings" and "Ustawienia" in booth.words
    booth.tap("settings")
    assert "Wybierz szablon, zapozuj" in booth.window._start._hint.text()


def test_host_chooses_the_designs(booth):
    open_settings(booth, "designs")
    names = sorted(booth.window._settings.cards)
    for name in names[:-2]:
        booth.window._settings._tap_design(name)
    assert booth.cfg["layout"]["offer"] == names[-2:]
    booth.tap("settings", "start")
    assert sorted(booth.window._designs.cards) == names[-2:]


def test_every_tab_opens(booth):
    open_settings(booth)
    for tab in ("designs", "photos", "printer", "network", "system", "event"):
        booth.tap(f"tab_{tab}")
        booth.run_for(0.05)
    booth.tap("settings")
    booth.run_for(0.3)  # answers for closed tabs arrive


def test_test_page_and_print_again(booth):
    booth.shoot()
    booth.tap("print")
    booth.wait_for(lambda: booth.printer.sheets)
    booth.tap("finish")
    booth.window.print_test_page()
    booth.wait_for(lambda: len(booth.printer.sheets) == 2)
    assert booth.printer.sheets[1].name == "test_page.jpg"
    ((sheet, _picture),) = booth.window.last_prints(8)
    booth.window.print_again(sheet)
    booth.wait_for(lambda: len(booth.printer.sheets) == 3)
    assert booth.printer.sheets[2] == booth.printer.sheets[0]


def test_host_closes_the_booth(booth):
    open_settings(booth, "system")
    button = booth.button(tr("exit_app"))
    booth.window._settings._scroll.ensureWidgetVisible(button)
    booth.run_for(0.02)
    booth.touch(button)
    booth.tap("yes")
    assert booth.window.closed_by_host and not booth.window.isVisible()


def test_closing_in_the_middle_of_a_countdown(booth):
    booth.cfg["capture"]["first_countdown_seconds"] = 5
    booth.choose("strip_film")
    booth.run_for(0.05)
    before = time.monotonic()
    booth.window.close()
    assert time.monotonic() - before < 2
    assert not [t for t in threading.enumerate() if t.name == "printing"]


def test_closing_while_the_designs_are_drawn(booth):
    """A thread that still draws would crash the program, and systemd would start it again."""

    def drawing() -> list[str]:
        return [t.name for t in threading.enumerate() if t.name == "background"]

    booth.wait_for(drawing)
    booth.window.close()
    booth.run_for(0.1)  # what the thread has sent before arrives now
    assert not drawing()
