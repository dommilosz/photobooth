"""The booth: which page is shown when, and what goes on behind it."""

from __future__ import annotations

import logging
import shutil
import time
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from PyQt5.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QStackedWidget, QVBoxLayout, QWidget

from photobooth import system_ctl
from photobooth.backends.camera import CameraBackend
from photobooth.backends.flash import FlashBackend
from photobooth.backends.printer import PrinterBackend
from photobooth.backends.upload import UploadBackend
from photobooth.compose.template_composer import compose_page, compose_sheet, save_jpeg
from photobooth.compose.template_registry import (
    DEFAULT_MEDIA,
    DEFAULT_SHEET_MM,
    TemplateRegistry,
    TemplateSpec,
)
from photobooth.compose.test_page import make_test_sheet
from photobooth.compose.utils import fit_photo
from photobooth.config import save_config, settings_pin
from photobooth.i18n import format_date, format_number, language, set_language, tr
from photobooth.looks import LOOKS, apply_look, look_by_id
from photobooth.paths import data_dir
from photobooth.print_queue import PrintQueue, PrintStatus
from photobooth.session import CaptureThread, Session, Timing, make_session_id
from photobooth.ui import theme
from photobooth.ui.background import Background, Latest, quietly
from photobooth.ui.dialog import Dialog
from photobooth.ui.pages.capture import CapturePage
from photobooth.ui.pages.designs import DesignsPage
from photobooth.ui.pages.page import Page
from photobooth.ui.pages.pin import PinPage
from photobooth.ui.pages.printing import PrintingPage, Progress
from photobooth.ui.pages.result import LOOK_PICTURE, ResultPage, preview_size
from photobooth.ui.pages.settings import SettingsPage
from photobooth.ui.pages.start import StartPage
from photobooth.ui.pictures import LiveView
from photobooth.ui.previews import DesignPreviews
from photobooth.ui.soft_keyboard import TextEntry

log = logging.getLogger(__name__)

# Seconds without a touch until the booth goes back to the start.
_AFTER_PRINT_S = 30
_AFTER_DONE_S = 12
_PIN_S = 30
_SETTINGS_S = 300
_HELP_S = 45
_GRACE_S = 15  # "Still there?"
# The second tap of a double tap would hit a button of the next page.
_GUARD_S = 0.35
_MORE_PAUSE_MS = 2500
_LOW_STORAGE = 400_000_000  # bytes, enough for some 50 more sessions
_MAIN_KEYS = (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_VolumeUp, Qt.Key_Camera)
_TAPS = (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick, QEvent.TouchBegin)


class BoothWindow(QWidget):
    _print_changed = pyqtSignal(object)

    def __init__(
        self,
        cfg: dict,
        camera: CameraBackend,
        flash: FlashBackend,
        printer: PrinterBackend,
        upload: UploadBackend,
        registry: TemplateRegistry,
        config_path: Path | None = None,
    ) -> None:
        super().__init__()
        self.cfg = cfg
        self.camera = camera
        self.flash = flash
        self.upload = upload
        self.registry = registry
        self.storage = data_dir(cfg, "data_dir")
        self.background = Background()
        self.previews = DesignPreviews(self.background)
        self.queue = PrintQueue(
            printer,
            self.storage / "print_queue.json",
            seconds_per_sheet=float(cfg["print"]["seconds_per_sheet"]),
            on_change=self._print_changed.emit,
        )
        self.closed_by_host = False  # with the button in the settings
        self._config_path = config_path
        self._session: Session | None = None
        self._capture: CaptureThread | None = None
        self._threads: set[CaptureThread] = set()
        self._live: LiveView | None = None  # the picture that gets the camera frames
        self._offered: list[TemplateSpec] = []
        self._outdated = False  # the pages do not show the settings of now
        self._page_since = 0.0
        self._print_out = False
        self._uploading = False
        self._seconds_left = 0
        self._last_health: tuple[str, bool] = ("", False)
        self._size_built = (0, 0)
        self._preview_worker = Latest()
        self._print_changed.connect(lambda _status: self._tick())
        self.previews.ready.connect(self._on_design_picture)

        set_language(str(cfg["ui"]["language"]))
        self.setFocusPolicy(Qt.StrongFocus)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self._stack = QStackedWidget()
        outer.addWidget(self._stack)
        self._idle = self._timer(self._on_idle, once=True)
        self._grace = self._timer(self._on_grace)
        self._save_soon = self._timer(self._save_config, once=True)
        self._resized = self._timer(self._on_resized, once=True)
        self._animation = self._timer(self._show_progress)
        self._ticker = self._timer(self._tick)
        self._retry = self._timer(self._retry_uploads)
        self._health = self._timer(self._watch_health)
        self.resize(int(cfg["display"]["width"]), int(cfg["display"]["height"]))
        self._build_pages()
        self._show_start()
        self._make_previews()

        camera.start()
        self.queue.start()
        self._ticker.start(500)
        self._retry.start(max(30, int(cfg["upload"]["retry_interval_sec"])) * 1000)
        self._retry_uploads()
        self._health.start(60_000)

    def _timer(self, slot: Callable[[], None], once: bool = False) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(once)
        timer.timeout.connect(slot)
        return timer

    # --- pages -------------------------------------------------------------------------

    def _build_pages(self) -> None:
        """Make all pages anew, in the size, the language and with the settings of now."""
        self._live = None
        self._outdated = False
        self._size_built = (self.width(), self.height())
        theme.set_screen_size(*self._size_built)
        self.setStyleSheet(theme.app_stylesheet())
        while self._stack.count():
            page = self._stack.widget(0)
            self._stack.removeWidget(page)
            page.deleteLater()
        self._offered = self.offered_designs()
        printing, choice = self.cfg["print"], len(self._offered) > 1

        self._start = StartPage(
            str(self.cfg["event_name"]), tr("start_hint" if choice else "start_hint_short")
        )
        self._start.start_tapped.connect(self._on_start)
        self._start.settings_tapped.connect(self._on_gear)
        self._start.trouble_tapped.connect(self._on_trouble)
        self._designs = DesignsPage(self._offered)
        self._designs.chosen.connect(self._begin)
        self._designs.back.connect(self._show_start)
        self._capturing = CapturePage()
        self._capturing.cancel_tapped.connect(self._on_cancel)
        self._result = ResultPage(
            filters=bool(self.cfg["filters"]["enabled"]),
            printing=bool(printing["enabled"]),
            max_sheets=max(1, int(printing["max_copies"])),
        )
        self._result.look_chosen.connect(self._on_look)
        self._result.print_tapped.connect(self._on_print)
        self._result.finish_tapped.connect(self._on_finish)
        self._result.retake_tapped.connect(self._on_retake)
        self._result.start_over_tapped.connect(
            lambda: self.confirm(tr("start_over_sure"), self._on_start)
        )
        self._printing = PrintingPage()
        self._printing.more_tapped.connect(self._on_more)
        self._printing.done_tapped.connect(self._show_start)
        self._pin = PinPage(settings_pin(self.cfg))
        self._pin.back.connect(self._show_start)
        self._pin.accepted.connect(self._show_settings)
        self._settings = SettingsPage(self)
        self._settings.back.connect(self._show_start)
        for page in (
            self._start,
            self._designs,
            self._capturing,
            self._result,
            self._printing,
            self._pin,
            self._settings,
        ):
            self._stack.addWidget(page)
        for old in self.findChildren((Dialog, TextEntry), options=Qt.FindDirectChildrenOnly):
            old.hide()
            old.deleteLater()
        self._dialog = Dialog(self)
        self._entry = TextEntry(self, bool(self.cfg["ui"]["virtual_keyboard"]))
        for card in self._designs.cards.values():
            picture = self.previews.picture(card.spec.mode_id)
            if picture is not None:
                card.set_picture(picture)

    def _show(self, page: Page) -> None:
        self._dialog.dismiss()
        self._grace.stop()
        self._stack.setCurrentWidget(page)
        self._page_since = time.monotonic()
        views = {self._start: self._start.view, self._capturing: self._capturing.view}
        self._live = views.get(page)
        self.camera.set_frame_callback(self._on_frame if self._live else None)
        if page is self._printing:
            self._animation.start(150)
        else:
            self._animation.stop()
        self.setFocus()
        self._watch_idle()

    @property
    def _page(self) -> Page:
        return self._stack.currentWidget()

    def _show_start(self) -> None:
        """Forget the last guests and wait for the next ones."""
        self._cancel_capture()
        self._preview_worker.drop()
        self._session = None
        self._entry.cancel()
        if self._outdated:
            self._build_pages()
        self._start.view.clear()
        self._show(self._start)
        self._tick()

    def _tick(self) -> None:
        """Keep the start page true: camera, printer, memory card."""
        if self._page is not self._start:
            return
        if not self._offered:
            self._start.set_ready("images", tr("no_design"), tr("no_design_hint"))
        elif not self.camera.is_ready():
            self._start.set_ready("camera", tr("no_camera"), tr("no_camera_hint"))
        else:
            self._start.set_ready("", "", "")
        status = self.queue.status
        trouble = self._trouble(status)
        self._start.set_trouble(tr(trouble) if trouble else "")
        left = self.queue.seconds_left(status.jobs[-1]) if status.jobs else None
        if left is None or status.problem:
            self._start.set_printing("")
        else:
            self._start.set_printing(tr("printing_pill", seconds=_rough(left)))

    def _trouble(self, status: PrintStatus) -> str:
        """Name of the text that says what the host has to look after, or ''."""
        if status.problem and (self.cfg["print"]["enabled"] or status.jobs):
            return f"printer_{status.problem}"
        try:
            if shutil.disk_usage(self.storage).free < _LOW_STORAGE:
                return "storage_low"
        except OSError as exc:
            log.debug("The free space is not known: %s", exc)
        return ""

    def _on_trouble(self) -> None:
        trouble = self._trouble(self.queue.status)
        if not trouble:
            return
        text, actions = tr(f"{trouble}_fix"), [(tr("close"), "secondary", self._watch_idle)]
        if trouble.startswith("printer_"):
            text = f"{text}\n\n{tr('printer_keeps')}"
            actions.append((tr("try_again"), "primary", self.queue.retry))
        self._dialog.ask("triangle-alert", tr(trouble), text, actions, color=theme.CORAL)
        self._watch_idle()

    # --- designs --------------------------------------------------------------------------

    def offered_designs(self) -> list[TemplateSpec]:
        """What guests may choose from, the configured design first."""
        layout = self.cfg["layout"]
        usable = {spec.mode_id: spec for spec in self.registry.list_modes() if spec.valid}
        if not usable:
            return []
        first = str(layout["mode"])
        if first not in usable:
            first = self.registry.usable_mode(first)
        if not layout["guest_choice"]:
            return [usable[first]]
        names = [name for name in layout["offer"] if name in usable] or list(usable)
        names.sort(key=lambda name: (name != first, usable[name].meta.category != "strip", name))
        return [usable[name] for name in names]

    def designs_changed(self) -> None:
        self._outdated = True
        self._offered = self.offered_designs()
        self._make_previews()

    def _make_previews(self) -> None:
        self.previews.prepare(self.registry.list_modes(), self._texts())

    def _on_design_picture(self, mode_id: str) -> None:
        picture = self.previews.picture(mode_id)
        for page in (self._designs, self._settings):
            card = page.cards.get(mode_id)
            if card is not None and picture is not None:
                card.set_picture(picture)

    def _texts(self) -> dict[str, str]:
        return {
            "event": str(self.cfg["event_name"]),
            "date": str(self.cfg["event_date"]) or format_date(date.today()),
            "lang": language(),
        }

    # --- a session ------------------------------------------------------------------------

    def _on_start(self) -> None:
        if len(self._offered) > 1:
            self._designs.rewind()
            self._show(self._designs)
        elif self._offered:
            self._begin(self._offered[0].mode_id)

    def _begin(self, mode_id: str) -> None:
        folder = data_dir(self.cfg, "sessions_dir")
        session_id = make_session_id(str(self.cfg["event_name"]), folder)
        spec = self.registry.load(mode_id)
        self._session = Session(session_id, folder / session_id, spec, self._texts())
        log.info("Session %s: %s", session_id, mode_id)
        self._shoot(list(range(spec.capture_count)))

    def _shoot(self, numbers: list[int]) -> None:
        session = self._session
        if session is None:
            return
        aspects = [session.spec.photo_aspect(number) for number in range(len(session.photos))]
        self._show(self._capturing)
        photos = [None if n in numbers else photo for n, photo in enumerate(session.photos)]
        self._capturing.begin(aspects, photos, numbers[0])
        running = next((thread for thread in self._threads), None)
        thread = CaptureThread(
            self.camera, self.flash, session.folder, numbers, Timing.from_config(self.cfg), running
        )

        def current(slot: Callable) -> Callable:
            # What a cancelled thread still had to say does not matter any more.
            return lambda *args: slot(*args) if self._capture is thread else None

        thread.counting.connect(current(self._capturing.count))
        thread.shutter.connect(current(lambda _number: self._capturing.shutter()))
        thread.photo_taken.connect(current(self._on_photo))
        thread.completed.connect(current(self._show_result))
        thread.failed.connect(current(self._on_capture_failed))
        thread.finished.connect(lambda: self._threads.discard(thread))
        self._threads.add(thread)
        self._capture = thread
        thread.start()

    def _on_photo(self, number: int, photo) -> None:
        if self._session is not None:
            self._session.photos[number] = photo
        self._capturing.show_photo(number, photo)

    def _on_capture_failed(self, _reason: str) -> None:
        self._after_capture()
        self.tell(tr("photo_failed"), tr("photo_failed_hint"))

    def _on_cancel(self) -> None:
        self._cancel_capture()
        self._after_capture()

    def _after_capture(self) -> None:
        """Back to the photos that are there, or to the start."""
        if self._session is not None and self._session.complete:
            self._show_result()
        else:
            self._show_start()

    def _cancel_capture(self) -> None:
        capture, self._capture = self._capture, None
        if capture is not None:
            capture.cancel()

    def _show_result(self) -> None:
        self._capture = None
        session = self._session
        if session is None or not session.complete:
            self._show_start()
            return
        session.preview = None
        self._result.open(session.spec, session.look)
        self._show(self._result)
        self._update_preview()
        if self._result.filters:
            first, size = session.photos[0], [theme.px(side) for side in LOOK_PICTURE]

            def work():
                small = fit_photo(first, *size)
                return {look.id: apply_look(small, look) for look in LOOKS}

            self.background.run(work, self._result.set_look_pictures)

    def _update_preview(self) -> None:
        session = self._session
        if session is None:
            return
        spec, photos, texts = session.spec, list(session.photos), session.texts
        look, size = look_by_id(session.look), preview_size(session.spec)

        def done(picture) -> None:
            session.preview = picture
            self._result.set_picture(picture)
            if self._page is self._printing:
                self._printing.set_picture(picture)

        self._preview_worker.request(lambda: compose_page(spec, photos, size, texts, look), done)

    def _on_look(self, look: str) -> None:
        if self._session is not None:
            self._session.look = look
            self._update_preview()

    def _on_retake(self, number: int) -> None:
        self.confirm(tr("retake_sure"), lambda: self._shoot([number]), icon="camera")

    def _on_idle(self) -> None:
        if self._page is self._result:
            self._seconds_left = _GRACE_S
            self._dialog.ask(
                "hourglass", tr("still_there"), self._grace_text(),
                [(tr("go_on"), "primary", self._watch_idle)],
            )
            self._grace.start(1000)
        elif self._page is self._start:
            self._dialog.dismiss()
        else:
            self._show_start()

    def _on_grace(self) -> None:
        self._seconds_left -= 1
        if self._seconds_left <= 0:
            session = self._session
            self._show_start()
            if session is not None:
                self._keep(session)
        else:
            self._dialog.set_text("hourglass", tr("still_there"), self._grace_text())

    def _grace_text(self) -> str:
        return tr("still_there_hint", seconds=self._seconds_left)

    # --- printing and keeping --------------------------------------------------------------

    def _on_print(self, sheets: int) -> None:
        session = self._session
        if session is None or session.kept:
            return
        session.sheets = sheets
        self._open_printing(session)
        self._printing.show_waiting()
        self._keep(session)

    def _on_finish(self) -> None:
        session = self._session
        if session is None:
            return
        self._open_printing(session)
        self._printing.show_saved()
        self._keep(session)

    def _open_printing(self, session: Session) -> None:
        strips = session.spec.meta.category == "strip"
        link = str(self.cfg["upload"]["guest_url"]).replace("{session}", quote(session.id))
        self._print_out = False
        self._printing.open(session.preview, strips, link)
        self._printing.set_more(self._may_print_more(session))
        self._printing.allow_more(True)
        self._show(self._printing)

    def _may_print_more(self, session: Session) -> bool:
        return 0 < session.sheets < int(self.cfg["print"]["max_copies"])

    def _keep(self, session: Session) -> None:
        """Make the sheet, hand it to the printer if the guests want it, and upload all."""
        if session.kept:
            return
        session.kept = True
        settings = self.cfg["print"]
        target = data_dir(self.cfg, "prints_dir") / f"{session.id}_sheet.jpg"
        look = look_by_id(session.look)

        def work():
            return compose_sheet(
                session.photos,
                session.spec,
                target,
                session.texts,
                look,
                printer_px=tuple(settings["page_px"]),
                shift_mm=tuple(settings["shift_mm"]),
            )

        def done(paths: tuple[Path, Path]) -> None:
            session.sheet, session.picture = paths
            self._queue_sheets(session)
            self._upload(session)

        def failed(_error: Exception) -> None:
            if session.sheets and session is self._session:
                session.sheets = 0
                self._printing.set_more(False)
                self._printing.show_failed()
            self._upload(session)

        self.background.run(work, done, failed)

    def _queue_sheets(self, session: Session) -> None:
        missing = session.sheets - len(session.jobs)
        if session.sheet is not None and missing > 0:
            media = session.spec.meta.cups_media
            session.jobs += self.queue.add(session.sheet, media, missing)
            log.info("Session %s: %d sheets to print", session.id, missing)

    def _upload(self, session: Session) -> None:
        if self.upload.live:
            files = session.files()
            self.background.run(lambda: self.upload.upload_session(session.id, files))

    def _on_more(self) -> None:
        session = self._session
        if session is None or not self._may_print_more(session):
            return
        session.sheets += 1
        self._print_out = False
        self._queue_sheets(session)
        self._printing.set_more(self._may_print_more(session))
        self._printing.allow_more(False)
        printing = self._printing
        QTimer.singleShot(_MORE_PAUSE_MS, lambda: quietly(printing.allow_more, True))

    def _show_progress(self) -> None:
        """Called several times a second while the page about printing is open."""
        session = self._session
        if session is None or not session.jobs:
            return
        progress = self._progress(session)
        self._printing.show_progress(progress)
        if progress.done:
            if not self._print_out:
                self._print_out = True
                self._idle.start(_AFTER_DONE_S * 1000)
        elif not progress.problem and progress.seconds <= self.queue.seconds_per_sheet:
            # Nobody else has to wait for long, so the guests may watch their print.
            self._idle.start(_AFTER_PRINT_S * 1000)

    def _progress(self, session: Session) -> Progress:
        status = self.queue.status
        mine = [job for job in session.jobs if job in status.jobs]
        if not mine:
            return Progress(done=True)
        waiting, sheet = status.jobs.index(mine[0]), 0.0
        if not waiting and status.started:
            sheet = (time.monotonic() - status.started) / self.queue.seconds_per_sheet
        return Progress(
            waiting=waiting,
            seconds=self.queue.seconds_left(mine[-1]) or 1.0,
            sheet=min(0.99, sheet),
            problem=status.problem,
        )

    def _retry_uploads(self) -> None:
        if self._uploading or not self.upload.live:
            return
        self._uploading = True

        def finished(_result: object) -> None:
            self._uploading = False

        self.background.run(self.upload.retry_pending, finished, finished)

    def _watch_health(self) -> None:
        """Leave a trace in the log of what makes a Raspberry Pi slow or unstable."""

        def arrived(health: system_ctl.Health) -> None:
            state = (health.power, health.hot)
            if state != self._last_health and (health.power in ("low", "was_low") or health.hot):
                log.warning("Raspberry Pi: power %s, hot %s, %s °C", *state, health.temperature)
            self._last_health = state

        self.background.run(lambda: system_ctl.health(self.storage), arrived)

    # --- settings --------------------------------------------------------------------------

    def _on_gear(self) -> None:
        if settings_pin(self.cfg):
            self._pin.reset()
            self._show(self._pin)
        else:
            self._show_settings()

    def _show_settings(self) -> None:
        self._show(self._settings)

    def change(self, section: str, name: str, value: object) -> None:
        """Called by the settings page for every change."""
        target = self.cfg.setdefault(section, {}) if section else self.cfg
        if target.get(name) == value:
            return
        target[name] = value
        self._outdated = True
        self._save_soon.start(700)
        if section == "camera":
            self.camera.set_mirror(bool(value))
        elif section == "flash":
            self.flash.set_power(int(value))  # type: ignore[call-overload]
        elif section == "display":
            self.apply_display_mode()
        elif name == "language":
            set_language(str(value))
            self._build_pages()
            self._show(self._settings)
        if section in ("", "ui"):
            self._make_previews()
        if section in ("", "layout"):
            self._settings.rebuild()

    def _save_config(self) -> None:
        self._save_soon.stop()
        try:
            save_config(self.cfg, self._config_path)
        except OSError as exc:
            log.exception("The settings could not be saved")
            self.tell(tr("not_saved"), str(exc))

    def type_text(self, title: str, text: str, then: Callable[[str], None], **more) -> None:
        self._entry.ask(title, text, then, **more)

    def tell(self, title: str, text: str = "") -> None:
        self._dialog.ask(
            "triangle-alert", title, text, [(tr("close"), "primary", self._watch_idle)],
            color=theme.CORAL,
        )
        self._watch_idle()

    def confirm(
        self, question: str, action: Callable[[], None], icon: str = "triangle-alert"
    ) -> None:
        self._dialog.ask(
            icon, question, "",
            [(tr("no"), "secondary", self._watch_idle), (tr("yes"), "primary", action)],
        )

    def print_test_page(self) -> None:
        settings = self.cfg["print"]
        shift = tuple(settings["shift_mm"])
        target = data_dir(self.cfg, "prints_dir") / "test_page.jpg"
        lines = [
            tr("test_read"),
            tr("test_right"),
            tr("test_down"),
            tr("test_now", right=format_number(shift[0], "g"), down=format_number(shift[1], "g")),
        ]

        def work() -> None:
            sheet = make_test_sheet(DEFAULT_SHEET_MM, tuple(settings["page_px"]), shift, lines)
            target.parent.mkdir(parents=True, exist_ok=True)
            save_jpeg(sheet, target)

        self.background.run(
            work,
            lambda _result: self.queue.add(target, DEFAULT_MEDIA),
            lambda error: self.tell(tr("did_not_work"), str(error)),
        )

    def last_prints(self, count: int) -> list[tuple[Path, Path]]:
        """The newest sheets, each with its picture for people."""
        folder = data_dir(self.cfg, "prints_dir")
        sheets = sorted(folder.glob("*_sheet.jpg"), key=_age, reverse=True)
        pairs = ((sheet, sheet.with_name(f"{sheet.stem}_page.jpg")) for sheet in sheets)
        return [pair for pair in pairs if pair[1].is_file()][:count]

    def print_again(self, sheet: Path) -> None:
        self.queue.add(sheet, DEFAULT_MEDIA)

    def close_by_host(self) -> None:
        self.closed_by_host = True
        self.close()

    # --- window ----------------------------------------------------------------------------

    def _on_frame(self, frame) -> None:
        """On the thread of the camera."""
        live = self._live
        if live is not None:
            quietly(live.push, frame)

    def _watch_idle(self) -> None:
        """Start to count again the time without a touch."""
        self._grace.stop()
        seconds = {
            self._designs: float(self.cfg["ui"]["idle_timeout_sec"]),
            self._result: float(self.cfg["ui"]["idle_timeout_sec"]),
            self._printing: _AFTER_PRINT_S,
            self._pin: _PIN_S,
            self._settings: _SETTINGS_S,
        }.get(self._page, _HELP_S if self._dialog.isVisible() else 0)
        if seconds:
            self._idle.start(int(seconds * 1000))
        else:
            self._idle.stop()

    def eventFilter(self, watched, event) -> bool:
        """Sees every touch before the buttons do."""
        if event.type() in _TAPS:
            if time.monotonic() - self._page_since < _GUARD_S:
                return True
            if not self._grace.isActive():
                self._watch_idle()
        elif event.type() == QEvent.KeyPress and not self._grace.isActive():
            self._watch_idle()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:
        if event.isAutoRepeat() or time.monotonic() - self._page_since < _GUARD_S:
            return
        if event.key() in _MAIN_KEYS:
            if self._dialog.isVisible():
                self._dialog.main_action()
            elif self._page is not None:
                self._page.main_action()
        elif self._page is self._pin:
            self._pin.keyPressEvent(event)
        else:
            super().keyPressEvent(event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        window = self.windowHandle()
        if window is not None:
            window.installEventFilter(self)  # again and again does no harm

    def apply_display_mode(self) -> None:
        if self.cfg["display"]["fullscreen"]:
            self.showFullScreen()
        else:
            self.showNormal()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if (self.width(), self.height()) != self._size_built:
            self._resized.start(150)

    def _on_resized(self) -> None:
        if (self.width(), self.height()) == self._size_built:
            return
        self._outdated = True
        if not self.isFullScreen():
            self.cfg["display"].update(width=self.width(), height=self.height())
            self._save_soon.start(2000)
        self._make_previews()
        if self._page is self._start:
            self._show_start()

    def paintEvent(self, _event) -> None:
        QPainter(self).fillRect(self.rect(), theme.with_alpha(theme.INK, 255))

    def closeEvent(self, event) -> None:
        unsaved = self._save_soon.isActive()
        for timer in self.findChildren(QTimer):
            timer.stop()
        if unsaved:
            self._save_config()
        self._cancel_capture()
        for thread in list(self._threads):
            thread.wait(6000)
        self.camera.set_frame_callback(None)
        self.camera.stop()
        self.flash.off()
        self.queue.stop()
        self._preview_worker.drop()
        self.background.close(3.0)
        super().closeEvent(event)


def _rough(seconds: float) -> int:
    return max(5, 5 * round(seconds / 5))


def _age(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0
