"""Settings: ``config/default.yaml``, and on top of it what this booth does differently."""

from __future__ import annotations

import logging
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from photobooth.fsutil import write_text_atomic
from photobooth.paths import app_root, config_path, local_config_path

log = logging.getLogger(__name__)

# The Settings screen of the first version wrote every value to local.yaml, also those that
# nobody had chosen. What is still a default of that time gives way to the new one.
_OLD_DEFAULTS: dict[str, Any] = {
    "event_name": "photobooth",
    "camera": {"device": 0, "preview_size": [480, 360], "preview_fps": 12},
    "capture": {"countdown_seconds": 1, "inter_photo_pause_ms": 500},
    "flash": {"warmup_ms": 100, "duration_ms": 3000},
    "print": {"dpi": 300, "gap_mm": 2, "busy_timeout_sec": 120},
}


def load_config(path: Path | None = None) -> dict[str, Any]:
    """The defaults with ``config/local.yaml``, or ``path``, on top."""
    defaults = _read_yaml(config_path())
    own = _drop_old_defaults(_read_own(path or local_config_path()))
    return _merge(defaults, own)


def save_config(cfg: dict[str, Any], path: Path | None = None) -> None:
    """Write what differs from the defaults to ``config/local.yaml``, or to ``path``.

    ``default.yaml`` is never changed, and a later version can bring better defaults.
    """
    path = path or local_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    own = _difference(_read_yaml(config_path()), cfg)
    write_text_atomic(
        path, yaml.safe_dump(own, default_flow_style=False, sort_keys=False, allow_unicode=True)
    )


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def _read_own(path: Path) -> dict[str, Any]:
    """Read the own settings; a damaged file must not stop the kiosk from starting."""
    try:
        return _read_yaml(path)
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        broken = path.with_name(path.name + ".broken")
        log.error("%s is damaged, starting with defaults (moved to %s): %s", path, broken.name, exc)
        try:
            path.replace(broken)
        except OSError:
            log.exception("Could not move the damaged config away")
        return {}


def _drop_old_defaults(own: dict[str, Any]) -> dict[str, Any]:
    camera = own.get("camera")
    if not isinstance(camera, dict) or "preview_size" not in camera:
        return own  # written by hand, or by this version
    own = _difference(_OLD_DEFAULTS, own)
    own.get("camera", {}).pop("preview_size", None)
    return own


def _merge(defaults: dict[str, Any], own: dict[str, Any], where: str = "") -> dict[str, Any]:
    result = deepcopy(defaults)
    for name, value in own.items():
        if name not in defaults:
            result[name] = deepcopy(value)
        elif isinstance(defaults[name], dict):
            if isinstance(value, dict):
                result[name] = _merge(defaults[name], value, f"{where}{name}.")
            elif value is not None:
                log.error("Setting %s%s ignored, it should be a list of names", where, name)
        else:
            try:
                result[name] = _as_type_of(defaults[name], value)
            except (TypeError, ValueError):
                log.error("Setting %s%s: %r makes no sense, ignored", where, name, value)
    return result


def _as_type_of(default: Any, value: Any) -> Any:
    """``value`` as the same kind of thing as ``default``, or an error."""
    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise TypeError
        return value
    if isinstance(default, (int, float)):
        if isinstance(value, bool) or value is None:
            raise TypeError
        number = float(value)
        return int(number) if isinstance(default, int) or number.is_integer() else number
    if isinstance(default, str):
        if isinstance(value, (dict, list)):
            raise TypeError
        return "" if value is None else str(value)
    if isinstance(default, list):
        if not isinstance(value, list) or (default and len(value) != len(default)):
            raise TypeError
        return [_as_type_of(default[0], item) for item in value] if default else deepcopy(value)
    return deepcopy(value)


def _difference(defaults: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for name, value in cfg.items():
        default = defaults.get(name)
        if isinstance(value, dict) and isinstance(default, dict):
            value = _difference(default, value)
            if not value:
                continue
        elif name in defaults and value == default:
            continue
        result[name] = value
    return result


def settings_pin(cfg: dict[str, Any]) -> str:
    """PIN that opens the settings; empty when they are open to everyone."""
    pin = str(cfg.get("settings_pin") or "").strip()
    if pin and not (pin.isascii() and pin.isdigit()):
        # The keypad has digits only, so such a PIN would lock the owner out.
        log.warning("settings_pin may contain digits only, settings are not protected")
        return ""
    return pin


def resolve_templates_dir(cfg: dict[str, Any]) -> Path:
    return app_root() / (cfg.get("layout", {}).get("templates_dir") or "templates")
