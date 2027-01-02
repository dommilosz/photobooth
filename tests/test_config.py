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
