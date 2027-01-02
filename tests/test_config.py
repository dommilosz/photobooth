from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from photobooth import config
from photobooth.compose.template_registry import TemplateRegistry


@pytest.fixture
def files(tmp_path, monkeypatch):
    default, local = tmp_path / "default.yaml", tmp_path / "local.yaml"
    default.write_text("event_name: photobooth\nflash:\n  power: 100\n  gpio_pin: 17\n")
    monkeypatch.setattr(config, "config_path", lambda: default)
    monkeypatch.setattr(config, "local_config_path", lambda: local)
    return default, local


def test_local_settings_win_over_defaults(files):
    files[1].write_text("flash:\n  power: 60\n")
    cfg = config.load_config()
    assert cfg["flash"] == {"power": 60, "gpio_pin": 17}
    assert cfg["event_name"] == "photobooth"


def test_saving_keeps_polish_letters_and_leaves_defaults_alone(files):
    default, local = files
    before = default.read_text()
    cfg = config.load_config()
    cfg["event_name"] = "Wedding of Zoś and Łukasz"
    config.save_config(cfg)
    assert config.load_config()["event_name"] == "Wedding of Zoś and Łukasz"
    assert default.read_text() == before
    assert not local.with_name("local.yaml.tmp").exists()


@pytest.mark.parametrize("content", [b"flash: [1, 2\nevent", b"event_name: \xff\xfe\x00"])
def test_damaged_local_file_does_not_stop_the_booth(files, content):
    files[1].write_bytes(content)
    assert config.load_config()["event_name"] == "photobooth"
    # Kept for a look later, and out of the way of the next save.
    assert files[1].with_name("local.yaml.broken").read_bytes() == content


@pytest.mark.parametrize(
    "value, pin", [("1234", "1234"), (4321, "4321"), ("", ""), (None, ""), ("12a4", "")]
)
def test_settings_pin(value, pin):
    assert config.settings_pin({"settings_pin": value}) == pin


def test_shipped_default_layout_exists(cfg):
    assert TemplateRegistry(cfg).load(cfg["layout"]["mode"]).valid


def test_only_differences_are_saved(files):
    cfg = config.load_config()
    cfg["flash"]["power"] = 60
    config.save_config(cfg)
    assert yaml.safe_load(files[1].read_text()) == {"flash": {"power": 60}}
    # A later version can bring a better default for everything else.
    files[0].write_text("event_name: better\nflash:\n  power: 90\n  gpio_pin: 17\n")
    assert config.load_config() == {"event_name": "better", "flash": {"power": 60, "gpio_pin": 17}}


def test_file_of_an_older_version(tmp_path):
    """It held every value, also those that nobody had chosen."""
    own = tmp_path / "local.yaml"
    own.write_text(
        "event_name: photobooth\n"
        "camera: {device: 0, preview_size: [480, 360], preview_fps: 12, still_size: [1280, 720]}\n"
        "capture: {countdown_seconds: 1, inter_photo_pause_ms: 900}\n"
        "layout: {mode: my_design}\n"
        "flash: {backend: serial, power: 80, warmup_ms: 100, duration_ms: 3000, safety_ms: 5000}\n"
        "print: {dpi: 300, gap_mm: 2, cups_queue: My_printer, busy_timeout_sec: 120}\n"
    )
    cfg, expected = config.load_config(own), config.load_config(tmp_path / "none")
    expected["camera"]["still_size"] = [1280, 720]
    expected["capture"]["inter_photo_pause_ms"] = 900
    expected["layout"]["mode"] = "my_design"
    expected["flash"].update(backend="serial", power=80)
    expected["print"]["cups_queue"] = "My_printer"
    assert cfg == expected


def test_hand_written_value_is_kept(tmp_path):
    own = tmp_path / "local.yaml"
    own.write_text("camera: {device: 0}\ncapture: {countdown_seconds: 1}\n")
    cfg = config.load_config(own)
    assert cfg["camera"]["device"] == "0" and cfg["capture"]["countdown_seconds"] == 1


@pytest.mark.parametrize(
    "text",
    [
        "capture: {countdown_seconds: soon}",
        "capture: 5",
        "print: {shift_mm: 3}",
        "print: {page_px: [1, 2, 3]}",
        "camera: {mirror: maybe}",
        "flash:",
        "- a list",
    ],
)
def test_nonsense_falls_back_to_the_defaults(tmp_path, text):
    own = tmp_path / "local.yaml"
    own.write_text(text)
    assert config.load_config(own) == config.load_config(tmp_path / "none")


def test_example_settings_only_use_known_names():
    def names(values, before=""):
        for name, value in values.items():
            yield before + name
            if isinstance(value, dict):
                yield from names(value, f"{before}{name}.")

    folder = Path(__file__).parents[1] / "config"
    defaults = yaml.safe_load((folder / "default.yaml").read_text(encoding="utf-8"))
    example = yaml.safe_load((folder / "local.example.yaml").read_text(encoding="utf-8"))
    assert set(names(example)) <= set(names(defaults))
