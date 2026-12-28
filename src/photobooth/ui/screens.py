from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Callable

from PyQt5.QtCore import QTimer, Qt, pyqtSignal, QEvent
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from photobooth.backends.camera import CameraBackend
from photobooth.backends.flash import FlashBackend
from photobooth.backends.printer import PrinterBackend
from photobooth.backends.upload import UploadBackend
from photobooth.compose.template_composer import compose_sheet
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.config import save_config, settings_pin
from photobooth.paths import app_root
from photobooth.session import CaptureSession, SessionWorker, make_session_id
from photobooth.ui.layout_picker import LayoutPickerWidget
from photobooth.ui.pin_pad import PinPad
from photobooth.ui.preview import PreviewViewport, PreviewWidget, ScaledImageLabel
from photobooth.ui.soft_keyboard import SoftKeyboard
from photobooth.ui.system_panel import SystemPanel
from photobooth.ui.theme import (
    BG_DARK,
    BG_PAGE,
    CHECKBOX,
    FIELD_LABEL,
    FONT_FAMILY,
    LAYOUT_PILL,
    LINE_EDIT,
    LINK_BTN,
    PAGE_TITLE,
    SCROLL_AREA,
    SECTION_TITLE,
    SPINBOX,
    TEXT,
    TEXT_DIM,
    TEXT_MUTED,
    card_style,
    dock_bar,
    nav_bar,
    primary_btn,
    secondary_btn,
)
from photobooth.ui.widgets import ActionButton, CountdownOverlay, enable_touch_scroll

log = logging.getLogger(__name__)


_AFTER_PRINT_MS = 30_000  # back to the start screen after a print or an error
_PIN_TIMEOUT_MS = 30_000
_REPRINT_DELAY_MS = 4_000  # a double tap must not cost a second sheet


class PhotoboothApp(QWidget):
    _call_in_ui = pyqtSignal(object)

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
        self.printer = printer
        self.upload = upload
        self.registry = registry
        self._config_path = config_path
        self._saved_display = dict(cfg.get("display") or {})
        self._pin = settings_pin(cfg)
        self._mode_id = ""  # template of the next or running session
        self._photo_total = 0
        self._session_id = ""  # session on the screen, empty on the start screen
        self._sheet_path: Path | None = None
        self._worker: SessionWorker | None = None
        self._retrying = False
        self._suppress_preview = False
        self._soft_keyboard = None
        self._latest_frame = None
        self._frame_lock = threading.Lock()
        self._call_in_ui.connect(lambda func: func())
        self._idle_timer = self._single_shot(self._show_idle)
        self._reprint_timer = self._single_shot(lambda: self._print_btn.setEnabled(True))
        self._progress = QLabel()
        self._progress.setAlignment(Qt.AlignCenter)

        self._preview_host = QWidget()
        self._preview_host.setStyleSheet(f"background: {BG_DARK};")

        self._top_bar = self._build_top_bar()
        self._top_bar.setFixedHeight(64)

        self._preview_viewport = PreviewViewport()
        self._preview = PreviewWidget(self._preview_viewport)
        self._countdown = CountdownOverlay(self._preview_viewport)
        self._notice = QLabel("", self._preview_viewport)
        self._notice.setAlignment(Qt.AlignCenter)
        self._notice.setStyleSheet(
            f"color: {TEXT_DIM}; font-family: {FONT_FAMILY}; font-size: 24px; font-weight: 600;"
        )
        self._notice.hide()
        self._preview_viewport.installEventFilter(self)

        self._bottom_idle = self._build_bottom_idle()
        self._bottom_idle.setFixedHeight(132)
        self._bottom_capture = self._build_bottom_capture()
        self._bottom_capture.setFixedHeight(72)
        self._bottom_stack = QStackedWidget()
        self._bottom_stack.addWidget(self._bottom_idle)
        self._bottom_stack.addWidget(self._bottom_capture)

        host_layout = QVBoxLayout(self._preview_host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        host_layout.setSpacing(0)
        host_layout.addWidget(self._top_bar)
        host_layout.addWidget(self._preview_viewport, stretch=1)
        host_layout.addWidget(self._bottom_stack)

        self._review_image = ScaledImageLabel()
        self._review_source: QPixmap | None = None
        self._print_status = QLabel("")
        self._upload_status = QLabel("")

        self._build_ui()
        self._show_idle()
        self.camera.set_frame_callback(self._store_frame)
        self.camera.start_preview()

        preview_fps = max(1, int(cfg.get("camera", {}).get("preview_fps", 12)))
        self._preview_timer = QTimer(self)
        self._preview_timer.timeout.connect(self._paint_latest_frame)
        self._preview_timer.start(max(16, int(1000 / preview_fps)))

        self._mock_timer = QTimer(self)
        self._mock_timer.timeout.connect(self._pump_mock)
        if hasattr(self.camera, "pump_frame"):
            self._mock_timer.start(max(50, int(1000 / preview_fps)))
        self._retry_timer = QTimer(self)
        self._retry_timer.timeout.connect(self._retry_uploads)
        self._retry_timer.start(int(cfg.get("upload", {}).get("retry_interval_sec", 300)) * 1000)
        self._retry_uploads()

    def _single_shot(self, slot: Callable[[], None]) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(slot)
        return timer

    def _in_background(
        self,
        func: Callable[[], object],
        on_done: Callable[[object, Exception | None], None],
    ) -> None:
        """Run a blocking ``func`` off the UI thread, then ``on_done(result, error)`` on it."""

        def work() -> None:
            result, error = None, None
            try:
                result = func()
            except Exception as exc:
                log.exception("Background task failed")
                error = exc
            try:
                self._call_in_ui.emit(lambda: on_done(result, error))
            except RuntimeError:
                log.debug("Window closed before a background task finished")

        # Daemon: a hanging server or printer must not keep a closed app alive.
        threading.Thread(target=work, daemon=True).start()

    def _data_dir(self, key: str) -> Path:
        name = key[: -len("_dir")]
        return app_root() / self.cfg.get("paths", {}).get(key, f"data/{name}")

    def _sync_preview_chrome(self) -> None:
        w, h = self._preview_viewport.width(), self._preview_viewport.height()
        if w < 1 or h < 1:
            return
        self._preview.setGeometry(0, 0, w, h)
        self._notice.setGeometry(0, 0, w, h)
        self._countdown.setGeometry(0, 0, w, h)
        self._countdown.raise_()

    def eventFilter(self, obj, event) -> bool:
        if obj is self._preview_viewport and event.type() == QEvent.Resize:
            self._sync_preview_chrome()
        return super().eventFilter(obj, event)

    def _pump_mock(self) -> None:
        if hasattr(self.camera, "pump_frame"):
            self.camera.pump_frame()

    def _store_frame(self, frame) -> None:
        # Camera thread: keep only the newest frame (drop backlog).
        with self._frame_lock:
            self._latest_frame = frame

    def _paint_latest_frame(self) -> None:
        with self._frame_lock:
            frame, self._latest_frame = self._latest_frame, None
        if self._main_stack.currentIndex() != 0:
            return
        if self._worker is None:
            self._refresh_ready()
        if frame is not None and not self._suppress_preview:
            self._preview.show_frame(frame)

    def _refresh_ready(self) -> None:
        """START is there only while a session can really be shot."""
        if not self.camera.is_ready():
            notice = "Waiting for the camera…\nCheck its USB cable"
        elif not self.registry.load(self._mode_id).valid:
            notice = "No usable print layout\nCheck the templates folder"
        else:
            notice = ""
        if notice == self._notice.text():
            return
        self._notice.setText(notice)
        self._notice.setVisible(bool(notice))
        self._start_btn.setEnabled(not notice)
        if notice:
            self._preview.clear()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self._main_stack = QStackedWidget()
        root.addWidget(self._main_stack)

        camera_page = QWidget()
        cam_layout = QVBoxLayout(camera_page)
        cam_layout.setContentsMargins(0, 0, 0, 0)
        cam_layout.addWidget(self._preview_host, stretch=1)
        self._main_stack.addWidget(camera_page)
        self._main_stack.addWidget(self._build_review_page())
        self._main_stack.addWidget(self._build_settings())
        self._pin_pad = PinPad(self._pin)
        self._pin_pad.accepted.connect(self._open_settings)
        self._pin_pad.cancelled.connect(self._show_idle)
        self._pin_pad.touched.connect(lambda: self._idle_timer.start(_PIN_TIMEOUT_MS))
        self._main_stack.addWidget(self._pin_pad)

    def _make_page_nav(self, title_text: str) -> QFrame:
        nav = QFrame()
        nav.setFixedHeight(72)
        nav.setStyleSheet(nav_bar())
        row = QHBoxLayout(nav)
        row.setContentsMargins(20, 8, 20, 8)
        title = QLabel(title_text)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(PAGE_TITLE)
        row.addWidget(title)
        return nav

    def _make_bottom_dock(self) -> QFrame:
        dock = QFrame()
        dock.setFixedHeight(100)
        dock.setStyleSheet(dock_bar())
        return dock

    def _build_review_page(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet(f"background: {BG_PAGE};")
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._make_page_nav("Review & Print"))

        body = QWidget()
        body_row = QHBoxLayout(body)
        body_row.setContentsMargins(16, 12, 16, 16)
        body_row.setSpacing(16)

        # Large print preview — takes most of the horizontal space.
        frame = QFrame()
        frame.setStyleSheet(card_style())
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(8, 8, 8, 8)
        frame_layout.setSpacing(0)
        self._review_image.setMinimumSize(0, 0)
        self._review_image.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        frame_layout.addWidget(self._review_image)
        body_row.addWidget(frame, stretch=1)

        # Actions on the side so the strip can use full height.
        side = QFrame()
        side.setFixedWidth(220)
        side.setStyleSheet("background: transparent;")
        side_col = QVBoxLayout(side)
        side_col.setContentsMargins(0, 4, 0, 4)
        side_col.setSpacing(12)

        self._print_btn = ActionButton("Print", primary=True, height=88)
        self._print_btn.clicked.connect(self._do_print)
        retake = ActionButton("Retake", height=72)
        retake.clicked.connect(self._show_idle)

        for label, color, size in (
            (self._print_status, TEXT, 15),
            (self._upload_status, TEXT_DIM, 13),
        ):
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet(
                f"color: {color}; font-family: {FONT_FAMILY}; font-size: {size}px;"
                "background: transparent; padding: 8px 4px;"
            )

        side_col.addWidget(self._print_btn)
        side_col.addWidget(retake)
        side_col.addWidget(self._print_status)
        side_col.addStretch(1)
        side_col.addWidget(self._upload_status)
        body_row.addWidget(side, stretch=0)

        root.addWidget(body, stretch=1)
        return page

    def _update_layout_badge(self) -> None:
        self._mode_id = self.registry.usable_mode(
            self.cfg.get("layout", {}).get("mode", "strip_4_classic")
        )
        spec = self.registry.load(self._mode_id)
        self._layout_badge.setText(spec.meta.name)
        self._layout_detail.setText(
            f"{spec.capture_count} photos · "
            f"{spec.meta.sheet_mm[0]}×{spec.meta.sheet_mm[1]} mm"
        )

    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setStyleSheet(nav_bar())
        row = QHBoxLayout(bar)
        row.setContentsMargins(20, 12, 20, 12)
        self._event_label = QLabel(self.cfg.get("event_name", "photobooth"))
        self._event_label.setStyleSheet(
            f"color: {TEXT}; font-family: {FONT_FAMILY}; font-size: 17px;"
            "font-weight: 600; background: transparent; letter-spacing: 0.3px;"
        )
        self._settings_btn = QPushButton("Settings")
        self._settings_btn.setFixedHeight(40)
        self._settings_btn.setCursor(Qt.PointingHandCursor)
        self._settings_btn.setStyleSheet(secondary_btn(size=14, radius=10, pad="0 16px"))
        self._settings_btn.clicked.connect(self._show_settings)
        row.addWidget(self._event_label)
        row.addStretch()
        row.addWidget(self._settings_btn)
        return bar

    def _build_bottom_idle(self) -> QFrame:
        dock = QFrame()
        dock.setStyleSheet(dock_bar())
        row = QHBoxLayout(dock)
        row.setContentsMargins(20, 16, 20, 20)
        row.setSpacing(16)

        layout_btn = QFrame()
        layout_btn.setCursor(Qt.PointingHandCursor)
        layout_btn.setStyleSheet(LAYOUT_PILL)
        layout_inner = QVBoxLayout(layout_btn)
        layout_inner.setContentsMargins(16, 12, 16, 12)
        layout_inner.setSpacing(3)
        self._layout_badge = QLabel()
        self._layout_badge.setStyleSheet(
            f"color: {TEXT}; font-family: {FONT_FAMILY}; font-size: 15px;"
            "font-weight: 600; background: transparent;"
        )
        self._layout_detail = QLabel()
        self._layout_detail.setStyleSheet(
            f"color: {TEXT_MUTED}; font-family: {FONT_FAMILY}; font-size: 12px;"
            "background: transparent;"
        )
        layout_inner.addWidget(self._layout_badge)
        layout_inner.addWidget(self._layout_detail)
        layout_btn.mousePressEvent = lambda _e: self._show_settings()  # type: ignore

        self._start_btn = QPushButton("START")
        self._start_btn.setCursor(Qt.PointingHandCursor)
        self._start_btn.setMinimumHeight(72)
        self._start_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._start_btn.setStyleSheet(primary_btn())
        self._start_btn.clicked.connect(self._start_capture)

        row.addWidget(layout_btn, stretch=2)
        row.addWidget(self._start_btn, stretch=3)
        self._update_layout_badge()
        return dock

    def _build_bottom_capture(self) -> QFrame:
        bar = QFrame()
        bar.setStyleSheet(
            "QFrame { background: rgba(10, 10, 11, 0.92); border-top: 1px solid #2a2a2e; }"
        )
        layout = QVBoxLayout(bar)
        layout.setContentsMargins(24, 12, 24, 14)
        layout.setSpacing(4)
        self._progress.setStyleSheet(
            f"font-family: {FONT_FAMILY}; font-size: 20px; color: {TEXT};"
            "background: transparent; font-weight: 600;"
        )
        self._capture_hint = QLabel("Smile when the countdown ends")
        self._capture_hint.setAlignment(Qt.AlignCenter)
        self._capture_hint.setStyleSheet(
            f"color: {TEXT_MUTED}; font-family: {FONT_FAMILY}; font-size: 13px;"
            "background: transparent;"
        )
        layout.addWidget(self._progress)
        layout.addWidget(self._capture_hint)
        return bar

    def _build_settings(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet(f"background: {BG_PAGE};")
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._settings_stack = QStackedWidget()
        self._settings_stack.addWidget(self._build_booth_settings())
        self._system_panel = SystemPanel()
        self._system_panel.back_requested.connect(self._show_booth_settings)
        self._system_panel.exit_requested.connect(self.close)
        self._settings_stack.addWidget(self._system_panel)
        root.addWidget(self._settings_stack, stretch=1)

        self._soft_keyboard: SoftKeyboard | None = None
        if self.cfg.get("ui", {}).get("virtual_keyboard", True):
            self._soft_keyboard = SoftKeyboard(page)
            self._soft_keyboard.attach(self._event_edit)
            self._system_panel.attach_keyboard(self._soft_keyboard)
            root.addWidget(self._soft_keyboard)

        return page

    def _build_booth_settings(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet(f"background: {BG_PAGE};")
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        nav = QFrame()
        nav.setFixedHeight(72)
        nav.setStyleSheet(nav_bar())
        nav_row = QHBoxLayout(nav)
        nav_row.setContentsMargins(16, 8, 16, 8)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedSize(100, 48)
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setStyleSheet(secondary_btn(size=15, radius=10, pad="0 16px"))
        cancel_btn.clicked.connect(self._cancel_settings)
        title = QLabel("Settings")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(PAGE_TITLE)
        save_btn = QPushButton("Save")
        save_btn.setFixedSize(100, 48)
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setStyleSheet(primary_btn(size=15, radius=10, pad="0 20px"))
        save_btn.clicked.connect(self._save_and_exit_settings)
        nav_row.addWidget(cancel_btn)
        nav_row.addWidget(title, stretch=1)
        nav_row.addWidget(save_btn)
        root.addWidget(nav)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLL_AREA)
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 32)
        layout.setSpacing(16)

        layout.addWidget(self._settings_section_title("Print layout"))
        layout_card = self._settings_card()
        layout_card_layout = QVBoxLayout(layout_card)
        layout_card_layout.setContentsMargins(16, 16, 16, 16)
        layout_card_layout.setSpacing(12)
        picker = LayoutPickerWidget(
            self.registry, self.cfg.get("layout", {}).get("mode", "strip_4_classic")
        )
        self._picker = picker
        layout_card_layout.addWidget(picker)
        reload_btn = QPushButton("Reload templates from disk")
        reload_btn.setCursor(Qt.PointingHandCursor)
        reload_btn.setStyleSheet(LINK_BTN)
        reload_btn.clicked.connect(self._reload_templates)
        layout_card_layout.addWidget(reload_btn)
        layout.addWidget(layout_card)

        layout.addWidget(self._settings_section_title("Capture"))
        capture_card = self._settings_card()
        capture_layout = QVBoxLayout(capture_card)
        capture_layout.setContentsMargins(16, 14, 16, 14)
        capture_layout.setSpacing(10)
        countdown_label = QLabel("Countdown (seconds)")
        countdown_label.setStyleSheet(FIELD_LABEL)
        self._countdown_spin = QSpinBox()
        self._countdown_spin.setRange(1, 15)
        self._countdown_spin.setValue(int(self.cfg.get("capture", {}).get("countdown_seconds", 3)))
        self._countdown_spin.setStyleSheet(SPINBOX)
        capture_layout.addWidget(countdown_label)
        capture_layout.addWidget(self._countdown_spin)
        layout.addWidget(capture_card)

        layout.addWidget(self._settings_section_title("Event"))
        event_card = self._settings_card()
        event_layout = QVBoxLayout(event_card)
        event_layout.setContentsMargins(16, 14, 16, 14)
        event_label = QLabel("Event name")
        event_label.setStyleSheet(FIELD_LABEL)
        self._event_edit = QLineEdit(self.cfg.get("event_name", "photobooth"))
        self._event_edit.setStyleSheet(LINE_EDIT)
        event_layout.addWidget(event_label)
        event_layout.addWidget(self._event_edit)
        layout.addWidget(event_card)

        layout.addWidget(self._settings_section_title("Display"))
        display_card = self._settings_card()
        display_layout = QVBoxLayout(display_card)
        display_layout.setContentsMargins(16, 14, 16, 14)
        self._fullscreen_check = QCheckBox("Fullscreen")
        self._fullscreen_check.setStyleSheet(CHECKBOX)
        self._fullscreen_check.setCursor(Qt.PointingHandCursor)
        display_layout.addWidget(self._fullscreen_check)
        layout.addWidget(display_card)

        layout.addWidget(self._settings_section_title("Diagnostics"))
        diag_card = self._settings_card()
        diag_layout = QVBoxLayout(diag_card)
        diag_layout.setContentsMargins(12, 12, 12, 12)
        diag_layout.setSpacing(8)
        test_flash = ActionButton("Test flash (1s)", height=56)
        test_flash.clicked.connect(self._test_flash)
        test_upload = ActionButton("Test Nextcloud upload", height=56)
        test_upload.clicked.connect(self._test_upload)
        self._diag_status = QLabel("")
        self._diag_status.setWordWrap(True)
        self._diag_status.setStyleSheet(FIELD_LABEL)
        diag_layout.addWidget(test_flash)
        diag_layout.addWidget(test_upload)
        diag_layout.addWidget(self._diag_status)
        layout.addWidget(diag_card)

        layout.addWidget(self._settings_section_title("System"))
        system_card = self._settings_card()
        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(12, 12, 12, 12)
        system_btn = ActionButton("Wi-Fi, IP && power...", height=56)
        system_btn.clicked.connect(self._show_system_settings)
        system_layout.addWidget(system_btn)
        layout.addWidget(system_card)

        layout.addStretch()
        scroll.setWidget(content)
        enable_touch_scroll(scroll)
        root.addWidget(scroll, stretch=1)
        return page

    def _settings_section_title(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setStyleSheet(SECTION_TITLE)
        return label

    def _settings_card(self) -> QFrame:
        card = QFrame()
        card.setStyleSheet(card_style())
        return card

    def _hide_soft_keyboard(self) -> None:
        if self._soft_keyboard is not None:
            self._soft_keyboard.hide_keyboard()

    def _show_booth_settings(self) -> None:
        self._hide_soft_keyboard()
        self._settings_stack.setCurrentIndex(0)

    def _show_system_settings(self) -> None:
        self._hide_soft_keyboard()
        self._system_panel.refresh_status()
        self._settings_stack.setCurrentIndex(1)

    def _cancel_settings(self) -> None:
        self._hide_soft_keyboard()
        self._show_booth_settings()
        self._show_idle()

    def _save_and_exit_settings(self) -> None:
        self._hide_soft_keyboard()
        self._save_settings()
        self._show_booth_settings()
        self._show_idle()

    def _load_settings_form(self) -> None:
        self._countdown_spin.setValue(int(self.cfg.get("capture", {}).get("countdown_seconds", 3)))
        self._event_edit.setText(self.cfg.get("event_name", "photobooth"))
        self._picker.set_mode(self.cfg.get("layout", {}).get("mode", "strip_4_classic"))
        self._fullscreen_check.setChecked(self.cfg.get("display", {}).get("fullscreen", False))

    def _save_settings(self) -> None:
        self.cfg.setdefault("capture", {})["countdown_seconds"] = self._countdown_spin.value()
        self.cfg["event_name"] = self._event_edit.text().strip() or "photobooth"
        self.cfg.setdefault("layout", {})["mode"] = self._picker.current_mode()
        self.cfg.setdefault("display", {})["fullscreen"] = self._fullscreen_check.isChecked()
        self._save_config()
        self._update_layout_badge()
        self._event_label.setText(self.cfg["event_name"])
        self.apply_display_mode()

    def _save_config(self) -> None:
        try:
            save_config(self.cfg, self._config_path)
        except OSError:
            log.exception("Settings could not be saved")
            return
        self._saved_display = dict(self.cfg.get("display") or {})

    def _reload_templates(self) -> None:
        self._picker.reload()

    def _test_flash(self) -> None:
        if not self.flash.live:
            self._diag_status.setText("No flash: it is switched off in the config or did not start")
            return
        self._diag_status.setText("Switching the flash on…")
        self._in_background(lambda: self.flash.test_pulse(1000), self._on_flash_tested)

    def _on_flash_tested(self, _result: object, error: Exception | None) -> None:
        self._diag_status.setText(f"Flash failed: {error}" if error else "Flash command sent")

    def _test_upload(self) -> None:
        if not self.upload.live:
            self._diag_status.setText("Upload is not configured")
            return
        self._diag_status.setText("Sending a test file…")
        self._in_background(self.upload.test_connection, self._on_upload_tested)

    def _on_upload_tested(self, ok: object, _error: Exception | None) -> None:
        self._diag_status.setText(
            "Upload works" if ok else "Upload failed — check Wi-Fi, share_url and password"
        )

    def _retry_uploads(self) -> None:
        if self._retrying:
            return
        self._retrying = True
        self._in_background(self.upload.retry_pending, self._on_retry_done)

    def _on_retry_done(self, _sent: object, _error: Exception | None) -> None:
        self._retrying = False

    def _show_idle(self) -> None:
        self._idle_timer.stop()
        self._session_id = ""
        self._main_stack.setCurrentIndex(0)
        self._bottom_stack.setCurrentIndex(0)
        self._bottom_stack.show()
        self._top_bar.show()
        self._settings_btn.show()
        self._suppress_preview = False
        self._countdown.hide_overlay()
        self._countdown.reset_style()
        self._update_layout_badge()
        self._refresh_ready()
        self._event_label.setText(self.cfg.get("event_name", "photobooth"))
        self._sync_preview_chrome()

    def _show_settings(self) -> None:
        if not self._pin:
            self._open_settings()
            return
        self._pin_pad.reset()
        self._main_stack.setCurrentIndex(3)
        self._idle_timer.start(_PIN_TIMEOUT_MS)

    def _open_settings(self) -> None:
        self._idle_timer.stop()
        self._diag_status.clear()
        self._show_booth_settings()
        self._load_settings_form()
        self._main_stack.setCurrentIndex(2)

    def _start_capture(self) -> None:
        if self._worker is not None:
            return
        self._idle_timer.stop()
        self._clear_review()
        self._photo_total = self.registry.photo_count(self._mode_id)
        self._progress.setText(f"Photo 0 of {self._photo_total}")
        self._settings_btn.hide()
        self._main_stack.setCurrentIndex(0)
        self._bottom_stack.setCurrentIndex(1)
        self._bottom_stack.show()
        self._sync_preview_chrome()
        sessions = self._data_dir("sessions_dir")
        self._session_id = make_session_id(self.cfg.get("event_name", "photobooth"), sessions)
        flash_cfg = self.cfg.get("flash", {})
        cap = self.cfg.get("capture", {})
        session = CaptureSession(
            self.camera,
            self.flash,
            sessions / self._session_id,
            self._photo_total,
            int(cap.get("countdown_seconds", 3)),
            int(cap.get("inter_photo_pause_ms", 500)),
            int(flash_cfg.get("warmup_ms", 80)),
            int(flash_cfg.get("duration_ms", 200)),
        )
        session.countdown_tick.connect(self._on_countdown)
        session.photo_taken.connect(self._on_photo_taken)
        session.session_complete.connect(self._on_session_complete)
        session.error.connect(self._show_error)
        self._worker = SessionWorker(session)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_worker_finished(self) -> None:
        self._worker.wait()
        self._worker = None

    def _on_countdown(self, n: int) -> None:
        self._suppress_preview = n <= 3
        if self._suppress_preview:
            self._preview.clear()
            self._top_bar.hide()
            self._bottom_stack.hide()
        else:
            self._top_bar.show()
            if self._main_stack.currentIndex() == 0:
                self._bottom_stack.show()
        self._countdown.show_count(n)
        self._countdown.raise_()
        if n == 0:
            self._countdown.flash_white()
            QTimer.singleShot(150, self._countdown.reset_style)

    def _on_photo_taken(self, num: int, path: str) -> None:
        self._suppress_preview = False
        self._top_bar.show()
        self._bottom_stack.show()
        self._progress.setText(f"Photo {num} of {self._photo_total}")

    def _clear_review(self) -> None:
        """Forget the last sheet, so that nobody sees or prints someone else's photos."""
        self._reprint_timer.stop()
        self._sheet_path = None
        self._review_source = None
        self._update_review_image()
        self._print_btn.hide()
        self._print_status.clear()
        self._upload_status.clear()

    def _on_session_complete(self, paths: list) -> None:
        session_id, mode = self._session_id, self._mode_id
        photos = [Path(p) for p in paths]
        sheet = self._data_dir("prints_dir") / f"{session_id}_sheet.jpg"
        self._suppress_preview = False
        self._countdown.hide_overlay()
        self._print_status.setText("Creating print...")
        self._main_stack.setCurrentIndex(1)
        self._in_background(
            lambda: compose_sheet(photos, self.registry, mode, sheet),
            lambda result, error: self._on_compose_done(session_id, photos, result, error),
        )

    def _on_compose_done(
        self,
        session_id: str,
        photos: list[Path],
        result: tuple[Path, Path] | None,
        error: Exception | None,
    ) -> None:
        files = {p.name: p for p in photos}
        if result is not None:
            files["sheet.jpg"] = result[0]
        # Even without a sheet, or when the guests already left this page, the photos are kept.
        self._in_background(
            lambda: self.upload.upload_session(session_id, files),
            lambda ok, _error: self._on_upload_done(session_id, bool(ok)),
        )
        if session_id != self._session_id:
            return
        if result is None:
            self._show_error(f"Print layout failed: {error}")
            return
        self._sheet_path, preview = result
        self._review_source = QPixmap(str(preview))
        self._update_review_image()
        self._print_btn.setEnabled(True)
        self._print_btn.show()
        self._print_status.clear()
        self._upload_status.setText("Uploading...")

    def _on_upload_done(self, session_id: str, ok: bool) -> None:
        if session_id != self._session_id:
            return
        if not self.upload.live:
            self._upload_status.setText("☁  Saved locally (upload not configured)")
            return
        icon = "☁" if ok else "⚠"
        msg = "Uploaded to cloud" if ok else "Upload failed — queued for retry"
        self._upload_status.setText(f"{icon}  {msg}")

    def _do_print(self) -> None:
        if self._sheet_path is None:
            return
        session_id, sheet = self._session_id, self._sheet_path
        media = self.registry.load(self._mode_id).meta.cups_media or None
        log.info("Print requested path=%s media=%s", sheet, media)
        self._print_btn.setEnabled(False)
        self._print_status.setText("Sending to the printer…")

        def work() -> tuple[bool, str]:
            return self.printer.print_image(sheet, media), self.printer.status_message()

        self._in_background(
            work, lambda result, _error: self._on_print_done(session_id, result or (False, ""))
        )

    def _on_print_done(self, session_id: str, result: tuple[bool, str]) -> None:
        if session_id != self._session_id:
            return
        ok, status = result
        if not ok:
            self._print_status.setText("Print failed — check CUPS / cups_queue (see journalctl)")
            self._print_btn.setEnabled(True)
            return
        self._print_status.setText(f"Printing… ({status})")
        self._reprint_timer.start(_REPRINT_DELAY_MS)
        self._idle_timer.start(_AFTER_PRINT_MS)

    def _show_error(self, msg: str) -> None:
        log.error(msg)
        self._suppress_preview = False
        self._countdown.hide_overlay()
        self._clear_review()
        self._print_status.setText(f"Error: {msg}")
        self._main_stack.setCurrentIndex(1)
        self._idle_timer.start(_AFTER_PRINT_MS)

    def _update_review_image(self) -> None:
        if self._review_source:
            self._review_image.set_source_pixmap(self._review_source)
        else:
            self._review_image.set_source_pixmap(None)

    def apply_display_mode(self) -> None:
        display = self.cfg.setdefault("display", {})
        if display.get("fullscreen", False):
            if not self.isFullScreen():
                self.showFullScreen()
        else:
            if self.isFullScreen():
                self.showNormal()
            w = int(display.get("width", 1024))
            h = int(display.get("height", 600))
            self.setMinimumSize(640, 400)
            self.resize(w, h)
            if not self.isVisible():
                self.show()
        self._sync_preview_chrome()

    def _persist_window_size(self) -> None:
        if self.isFullScreen():
            return
        display = self.cfg.setdefault("display", {})
        display["width"] = self.width()
        display["height"] = self.height()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._persist_window_size()
        self._sync_preview_chrome()
        self._update_review_image()

    def closeEvent(self, event) -> None:
        for timer in (self._preview_timer, self._mock_timer, self._retry_timer, self._idle_timer):
            timer.stop()
        if self._worker is not None:
            self._worker.cancel()
        self.flash.off()
        if self._worker is not None:
            self._worker.wait()
        self.camera.stop()
        self._persist_window_size()
        # Only a resized window is news here: a full save on every stop would undo
        # edits made to local.yaml by hand while the booth was running.
        if self.cfg.get("display") != self._saved_display:
            self._save_config()
        super().closeEvent(event)
