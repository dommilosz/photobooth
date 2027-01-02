"""Settings of the host. Every change counts at once and is saved by the booth."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtGui import QPainter, QPixmap
from PyQt5.QtWidgets import QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from photobooth import system_ctl
from photobooth.compose.template_composer import load_photo
from photobooth.compose.utils import fit_photo
from photobooth.i18n import LANGUAGES, format_date, format_number, tr
from photobooth.ui import theme
from photobooth.ui.pages.designs import DesignCard
from photobooth.ui.pages.page import BackPage
from photobooth.ui.pictures import to_pixmap
from photobooth.ui.theme import px
from photobooth.ui.widgets import (
    Button,
    Panel,
    Segments,
    Stepper,
    Toggle,
    touch_scroll,
)

if TYPE_CHECKING:
    from photobooth.ui.window import BoothWindow

_TABS = (
    ("event", "calendar"),
    ("designs", "images"),
    ("photos", "camera"),
    ("printer", "printer"),
    ("network", "wifi"),
    ("system", "hard-drive"),
)
_PRINTS_SHOWN = 8
_DEFAULT_PIN = "1234"  # known to everybody who reads config/default.yaml


class SettingsPage(BackPage):
    def __init__(self, booth: BoothWindow) -> None:
        super().__init__()
        self._booth = booth
        self._tab = "event"
        self.cards: dict[str, DesignCard] = {}
        self._refresh: Callable[[], None] = lambda: None
        row = QHBoxLayout(self)
        row.setContentsMargins(px(16), px(14), px(8), px(0))
        row.setSpacing(px(14))

        side = QVBoxLayout()
        side.setSpacing(px(10))
        side.setContentsMargins(0, 0, 0, px(14))
        side.addWidget(
            Button(tr("settings"), self.back.emit, icon="arrow-left", kind="ghost", height=64, size=23)
        )
        self._tabs = {}
        for name, icon in _TABS:
            button = Button(
                tr(f"tab_{name}"), lambda n=name: self.open_tab(n), icon=icon, height=70, size=22,
                align_left=True,
            )
            self._tabs[name] = button
            side.addWidget(button)
        side.addStretch(1)
        holder = QWidget()
        holder.setLayout(side)
        holder.setFixedWidth(px(216))
        row.addWidget(holder)

        self._scroll = QScrollArea()
        touch_scroll(self._scroll)
        row.addWidget(self._scroll, 1)
        self._timer = QTimer(self)
        self._timer.timeout.connect(lambda: self._refresh())

    def showEvent(self, event) -> None:
        self.open_tab(self._tab)
        self._timer.start(1000)
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def open_tab(self, name: str) -> None:
        self._show_tab(name, top=True)

    def rebuild(self) -> None:
        """Show what has changed, without jumping to the top."""
        self._show_tab(self._tab, top=False)

    def _show_tab(self, name: str, top: bool) -> None:
        self._tab = name
        for tab, button in self._tabs.items():
            button.set_kind("primary" if tab == name else "ghost")
        self._refresh = lambda: None
        self.cards.clear()
        position = 0 if top else self._scroll.verticalScrollBar().value()
        page = QWidget()
        self._column = QVBoxLayout(page)
        self._column.setContentsMargins(0, 0, px(14), px(20))
        self._column.setSpacing(px(12))
        getattr(self, f"_build_{name}")()
        self._column.addStretch(1)
        self._scroll.setWidget(page)  # deletes the one before
        self._refresh()
        if position:
            QTimer.singleShot(0, lambda: self._scroll.verticalScrollBar().setValue(position))

    # --- building blocks -------------------------------------------------------------

    def _row(self, title: str, *controls: QWidget, hint: str = "", color: str = theme.DIM) -> _Row:
        row = _Row(title, hint, color, controls)
        self._column.addWidget(row)
        return row

    def _field(self, text: str, on_click: Callable[[], None], width: float = 330) -> Button:
        """Shows a text; a tap opens the keyboard."""
        return Button(text, on_click, height=60, width=width, size=22)

    def _small(self, text: str, on_click: Callable[[], None], icon: str = "", **more) -> Button:
        button = Button(text, on_click, icon=icon, height=60, size=21, **more)
        button.setFixedWidth(button.sizeHint().width())
        return button

    def _set(self, section: str, name: str, value: object) -> None:
        self._booth.change(section, name, value)

    def _toggle(self, section: str, name: str) -> Toggle:
        value = bool(self._booth.cfg.get(section, {}).get(name, True))
        return Toggle(value, lambda on: self._set(section, name, bool(on)))

    def _number(
        self, section: str, name: str, low: float, high: float, **more
    ) -> Stepper:
        value = self._booth.cfg.get(section, {}).get(name, low)
        return Stepper(value, low, high, lambda v: self._set(section, name, int(v)), **more)

    # --- Event -------------------------------------------------------------------------

    def _build_event(self) -> None:
        cfg = self._booth.cfg
        name = str(cfg.get("event_name") or "")
        day = str(cfg.get("event_date") or "")
        self._row(
            tr("event_name"),
            self._field(name, lambda: self._booth.type_text(
                tr("event_name"), name, lambda text: self._set("", "event_name", text or "Photobooth")
            )),
            hint=tr("event_name_hint"),
        )
        today = format_date(date.today())
        self._row(
            tr("event_date"),
            self._field(day or today, lambda: self._booth.type_text(
                tr("event_date"), day, lambda text: self._set("", "event_date", text), hint=today
            )),
            hint=tr("event_date_hint"),
        )
        self._row(
            tr("language"),
            Segments(
                list(LANGUAGES),
                str(cfg.get("ui", {}).get("language", "en")),
                lambda value: self._set("ui", "language", value),
                width=161,
            ),
            hint=tr("language_hint"),
        )
        pin = str(cfg.get("settings_pin") or "")
        known = pin == _DEFAULT_PIN
        self._row(
            tr("pin"),
            self._field(pin or tr("pin_none"), lambda: self._booth.type_text(
                tr("pin"), pin, self._set_pin, longest=8, digits=True
            )),
            hint=tr("pin_known" if known else "pin_hint"),
            color=theme.CORAL if known else theme.DIM,
        )

    def _set_pin(self, text: str) -> None:
        if text and not (text.isascii() and text.isdigit()):
            self._booth.tell(tr("pin_digits"))
            return
        self._set("", "settings_pin", text)

    # --- Designs -------------------------------------------------------------------------

    def _build_designs(self) -> None:
        booth = self._booth
        layout = booth.cfg.get("layout", {})
        guests_choose = bool(layout.get("guest_choice", True))
        self._row(
            tr("guests_choose"),
            Toggle(guests_choose, lambda on: self._set("layout", "guest_choice", bool(on))),
            hint=tr("guests_choose_on" if guests_choose else "guests_choose_off"),
        )
        specs = booth.registry.list_modes()
        offered = {spec.mode_id for spec in booth.offered_designs()}
        grid = QGridLayout()
        grid.setSpacing(px(12))
        self.cards.clear()
        for number, spec in enumerate(specs):
            card = DesignCard(spec, scale=0.5, width=236)
            picture = booth.previews.picture(spec.mode_id)
            if picture is not None:
                card.set_picture(picture)
            card.set_marked(spec.mode_id in offered)
            card.setEnabled(spec.valid)
            card.clicked.connect(lambda _checked=False, m=spec.mode_id: self._tap_design(m))
            self.cards[spec.mode_id] = card
            grid.addWidget(card, number // 3, number % 3)
        self._column.addLayout(grid)
        self._column.addWidget(
            self._small(tr("reload_designs"), self._reload_designs, icon="refresh-cw"),
            0,
            Qt.AlignLeft,
        )

    def _tap_design(self, mode_id: str) -> None:
        booth = self._booth
        if not booth.cfg.get("layout", {}).get("guest_choice", True):
            self._set("layout", "mode", mode_id)
            return
        valid = [spec.mode_id for spec in booth.registry.list_modes() if spec.valid]
        offered = [spec.mode_id for spec in booth.offered_designs()]
        if mode_id in offered:
            if len(offered) == 1:
                return  # something has to be left
            offered.remove(mode_id)
        else:
            offered.append(mode_id)
        everything = set(offered) == set(valid)
        self._set("layout", "offer", [] if everything else [m for m in valid if m in offered])

    def _reload_designs(self) -> None:
        self._booth.registry.rescan()
        self._booth.designs_changed()
        self.rebuild()

    # --- Photos -------------------------------------------------------------------------

    def _build_photos(self) -> None:
        def seconds(value: float) -> str:
            return tr("seconds", n=int(value))

        self._row(
            tr("first_countdown"),
            self._number("capture", "first_countdown_seconds", 2, 15, show=seconds),
        )
        self._row(
            tr("next_countdown"), self._number("capture", "countdown_seconds", 2, 15, show=seconds)
        )
        self._row(tr("filters"), self._toggle("filters", "enabled"))
        self._row(tr("mirror"), self._toggle("camera", "mirror"), hint=tr("mirror_hint"))
        flash = self._booth.flash
        self._lamp = self._row(
            tr("lamp"),
            self._small(tr("lamp_test"), self._test_lamp, icon="lightbulb"),
            hint="" if flash.live else tr("lamp_none"),
        )
        if flash.live and flash.dimmable:
            self._row(
                tr("lamp_power"),
                self._number("flash", "power", 10, 100, step=10, show=lambda v: f"{v:g}%"),
            )

    def _test_lamp(self) -> None:
        if not self._booth.flash.live:
            return
        row = self._lamp
        row.set_hint(tr("testing"))
        self._booth.background.run(
            lambda: self._booth.flash.test_pulse(2000),
            lambda _result: row.set_hint(tr("lamp_sent")),
            lambda _error: row.set_hint(tr("lamp_failed"), theme.CORAL),
        )

    # --- Printer -----------------------------------------------------------------------

    def _build_printer(self) -> None:
        queue = self._booth.queue
        state = self._row(
            "", self._small(tr("try_again"), queue.retry, icon="refresh-cw"), hint=" "
        )
        counter = self._row(
            tr("sheets_printed"), self._small(tr("reset"), queue.reset_counter, icon="rotate-ccw")
        )

        def refresh() -> None:
            status = queue.status
            if status.problem:
                state.set_title(tr(f"printer_{status.problem}"), theme.CORAL)
                state.set_hint(tr(f"printer_{status.problem}_fix"))
            else:
                state.set_title(tr("printer_ready"), theme.MINT)
                jobs = len(status.jobs)
                state.set_hint(tr("printer_busy", n=jobs) if jobs else "")
            state.show_controls(bool(status.problem))
            counter.set_hint(str(status.printed))

        self._refresh = refresh
        self._row(
            tr("printing_on"), self._toggle("print", "enabled"), hint=tr("printing_on_hint")
        )
        self._row(tr("max_copies"), self._number("print", "max_copies", 1, 10))
        test = self._row(
            tr("test_print"),
            self._small(tr("print"), lambda: self._print_test(test), icon="printer"),
            hint=tr("shift_hint"),
        )
        shift = list(self._booth.cfg.get("print", {}).get("shift_mm") or [0.0, 0.0])

        def move(axis: int, value: float) -> None:
            shift[axis] = value
            self._set("print", "shift_mm", list(shift))

        def millimetres(value: float) -> str:
            return f"{format_number(value, '+.1f')} mm" if value else "0 mm"

        for axis, name in enumerate(("shift_x", "shift_y")):
            self._row(
                tr(name),
                Stepper(
                    shift[axis], -5, 5, lambda v, a=axis: move(a, v), step=0.5, show=millimetres,
                    value_width=140,
                ),
            )
        self._row(
            tr("clear_queue"),
            self._small(
                tr("cancel"),
                lambda: self._booth.confirm(tr("clear_sure"), queue.clear),
                icon="trash-2",
                kind="danger",
            ),
        )
        self._build_last_prints()

    def _print_test(self, row: _Row) -> None:
        row.set_hint(tr("test_sent"), theme.MINT)
        self._booth.print_test_page()

    def _build_last_prints(self) -> None:
        prints = self._booth.last_prints(_PRINTS_SHOWN)
        self._column.addWidget(theme.label(tr("last_prints"), 24, theme.BOLD))
        if not prints:
            self._column.addWidget(theme.label(tr("last_prints_none"), 20, color=theme.DIM))
            return
        grid = QGridLayout()
        grid.setSpacing(px(12))
        size = px(170), px(150)
        for number, (sheet, picture) in enumerate(prints):
            tile = _PrintTile(QSize(*size))
            tile.clicked.connect(
                lambda _checked=False, s=sheet: self._booth.confirm(
                    tr("last_prints_sure"), lambda: self._booth.print_again(s)
                )
            )
            grid.addWidget(tile, number // 4, number % 4)
            self._booth.background.run(lambda p=picture: _thumbnail(p, size), tile.set_picture)
        grid.setColumnStretch(4, 1)
        self._column.addLayout(grid)

    # --- Network -------------------------------------------------------------------------

    def _build_network(self) -> None:
        booth = self._booth
        address = self._row(tr("address"), hint=tr("testing"))
        wifi = self._row(
            tr("wifi"), self._small(tr("wifi_scan"), self._scan, icon="wifi"), hint=tr("testing")
        )
        wifi.show_controls(False)
        self._networks = QVBoxLayout()
        self._networks.setSpacing(px(8))
        self._column.addLayout(self._networks)
        self._wifi = wifi

        def arrived(status: system_ctl.NetworkStatus) -> None:
            where = ", ".join(status.ipv4)
            address.set_hint(f"{status.hostname} · {where}" if where else tr("no_address"))
            wifi.show_controls(status.wifi_available)
            if not status.wifi_available:
                wifi.set_hint(tr("wifi_missing"))
            elif status.wifi_ssid:
                wifi.set_hint(tr("wifi_connected", name=status.wifi_ssid), theme.MINT)
            else:
                wifi.set_hint(tr("no_address"))

        booth.background.run(system_ctl.network_status, arrived)
        upload = self._row(
            tr("upload"), self._small(tr("upload_test"), self._test_upload, icon="cloud-upload")
        )
        upload.show_controls(booth.upload.live)
        if booth.upload.live:
            waiting = booth.upload.pending()
            upload.set_hint(
                tr("upload_waiting", n=waiting) if waiting else tr("upload_all_sent"),
                theme.SUN if waiting else theme.MINT,
            )
        else:
            upload.set_hint(tr("upload_off"))
        self._upload = upload

    def _test_upload(self) -> None:
        row = self._upload
        row.set_hint(tr("testing"))

        def done(works: bool) -> None:
            text, color = ("upload_works", theme.MINT) if works else ("upload_fails", theme.CORAL)
            row.set_hint(tr(text), color)

        self._booth.background.run(self._booth.upload.test_connection, done, lambda _e: done(False))

    def _scan(self) -> None:
        row, layout = self._wifi, self._networks
        row.set_hint(tr("wifi_scanning"))

        def found(networks: list[system_ctl.WifiNetwork]) -> None:
            while layout.count():
                layout.takeAt(0).widget().deleteLater()
            row.set_hint("" if networks else tr("wifi_found_none"))
            for network in networks[:12]:
                text = f"{network.ssid}   {network.signal}%"
                button = Button(
                    text, lambda n=network: self._join(n), icon="check" if network.active else "wifi",
                    height=62, size=21, align_left=True,
                )
                layout.addWidget(button)

        self._booth.background.run(
            system_ctl.scan_wifi,
            found,
            lambda error: row.set_hint(tr("wifi_failed", error=_short(error)), theme.CORAL),
        )

    def _join(self, network: system_ctl.WifiNetwork) -> None:
        row = self._wifi

        def connect(password: str) -> None:
            row.set_hint(tr("wifi_connecting", name=network.ssid))
            self._booth.background.run(
                lambda: system_ctl.connect_wifi(network.ssid, password),
                lambda _result: self.rebuild(),
                lambda error: row.set_hint(tr("wifi_failed", error=_short(error)), theme.CORAL),
            )

        if network.security in ("", "—", "--"):
            connect("")
        else:
            self._booth.type_text(tr("wifi_password", name=network.ssid), "", connect, longest=63)

    # --- System --------------------------------------------------------------------------

    def _build_system(self) -> None:
        booth = self._booth
        storage = self._row(tr("storage"), hint=tr("testing"))
        heat = self._row(tr("temperature"), hint=tr("testing"))
        power = self._row(tr("power_supply"), hint=tr("testing"))

        def arrived(health: system_ctl.Health) -> None:
            text = tr("storage_value", free=format_number(health.free_gb), total=f"{health.total_gb:.0f}")
            storage.set_hint(text, theme.CORAL if health.free_gb < 1 else theme.DIM)
            if health.temperature is None:
                heat.set_hint(tr("unknown"))
            else:
                text = f"{health.temperature:.0f} °C"
                if health.hot:
                    text = f"{text}. {tr('too_hot')}"
                heat.set_hint(text, theme.CORAL if health.hot else theme.DIM)
            colors = {"fine": theme.MINT, "low": theme.CORAL, "was_low": theme.SUN}
            words = tr("unknown") if health.power == "unknown" else tr(f"power_{health.power}")
            power.set_hint(words, colors.get(health.power, theme.DIM))

        folder = booth.storage
        self._seconds = 0

        def refresh() -> None:
            if self._seconds % 5 == 0:
                booth.background.run(lambda: system_ctl.health(folder), arrived)
            self._seconds += 1

        self._refresh = refresh
        self._row(tr("fullscreen"), self._toggle("display", "fullscreen"))
        for text, question, icon, action in (
            ("exit_app", "exit_sure", "log-out", booth.close_by_host),
            ("restart", "restart_sure", "rotate-ccw", lambda: self._power(system_ctl.reboot)),
            ("shut_down", "shut_down_sure", "power", lambda: self._power(system_ctl.shutdown)),
        ):
            self._column.addWidget(
                Button(
                    tr(text),
                    lambda q=question, a=action: booth.confirm(tr(q), a),
                    icon=icon, height=66, size=22, align_left=True,
                    kind="danger" if text == "shut_down" else "secondary",
                )
            )

    def _power(self, action: Callable[[], None]) -> None:
        self._booth.background.run(
            action, None, lambda error: self._booth.tell(tr("did_not_work"), _short(error))
        )


class _Row(Panel):
    """Name and explanation on the left, what can be changed on the right."""

    def __init__(self, title: str, hint: str, color: str, controls: tuple[QWidget, ...]) -> None:
        super().__init__(theme.PANEL, 20)
        self.setMinimumHeight(px(84))
        row = QHBoxLayout(self)
        row.setContentsMargins(px(20), px(10), px(14), px(10))
        row.setSpacing(px(12))
        words = QVBoxLayout()
        words.setSpacing(px(2))
        self._title = theme.label(title, 23, theme.BOLD, wrap=True)
        self._hint = theme.label(hint, 19, wrap=True)
        words.addStretch(1)
        words.addWidget(self._title)
        words.addWidget(self._hint)
        words.addStretch(1)
        row.addLayout(words, 1)
        self._controls = controls
        for control in controls:
            row.addWidget(control)
        self.set_hint(hint, color)

    def set_title(self, text: str, color: str = theme.CREAM) -> None:
        self._title.setText(text)
        theme.set_color(self._title, color)

    def set_hint(self, text: str, color: str = theme.DIM) -> None:
        self._hint.setText(text)
        self._hint.setVisible(bool(text))
        theme.set_color(self._hint, color)

    def show_controls(self, visible: bool) -> None:
        for control in self._controls:
            control.setVisible(visible)


class _PrintTile(Button):
    def __init__(self, size: QSize) -> None:
        super().__init__("", icon="printer", height=10)
        self.setFixedSize(size)
        self._picture: QPixmap | None = None

    def set_picture(self, rgb) -> None:
        self._picture = to_pixmap(rgb)
        self.update()

    def _paint_content(self, painter: QPainter, rect, color: str) -> None:
        if self._picture is None:
            super()._paint_content(painter, rect, color)
            return
        place = self._picture.rect()
        place.moveCenter(rect.center())
        painter.drawPixmap(place, self._picture)


def _thumbnail(path: Path, room: tuple[int, int]):
    picture = load_photo(path)
    height, width = picture.shape[:2]
    scale = min((room[0] - px(20)) / width, (room[1] - px(20)) / height)
    return fit_photo(picture, max(1, round(width * scale)), max(1, round(height * scale)))


def _short(error: Exception) -> str:
    return " ".join(str(error).split())[:160]
