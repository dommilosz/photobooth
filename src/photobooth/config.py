from __future__ import annotations

import logging
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from photobooth.fsutil import write_text_atomic
from photobooth.paths import app_root, config_path, local_config_path

log = logging.getLogger(__name__)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def _read_local_yaml(path: Path) -> dict[str, Any]:
    """Read the local overrides; a damaged file must not stop the kiosk from starting."""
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


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load config.

    - Explicit ``path`` / ``--config``: that file only.
    - Default: ``config/default.yaml`` merged with ``config/local.yaml``
      (local wins). Machine-specific settings belong in local.yaml.
    """
    if path is not None:
        cfg = _read_yaml(path)
        cfg.setdefault("paths", {})
        return cfg

    defaults = _read_yaml(config_path())
    local = _read_local_yaml(local_config_path())
    cfg = _deep_merge(defaults, local) if local else defaults
    cfg.setdefault("paths", {})
    return cfg


def save_config(cfg: dict[str, Any], path: Path | None = None) -> None:
    """Persist config.

    Without an explicit path, writes ``config/local.yaml`` so git-tracked
    ``default.yaml`` is never overwritten by the UI.
    """
    p = path or local_config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(
        p, yaml.safe_dump(cfg, default_flow_style=False, sort_keys=False, allow_unicode=True)
    )


def settings_pin(cfg: dict[str, Any]) -> str:
    """PIN that opens the settings; empty when they are open to everyone."""
    pin = str(cfg.get("settings_pin") or "").strip()
    if pin and not (pin.isascii() and pin.isdigit()):
        # The keypad has digits only, so such a PIN would lock the owner out.
        log.warning("settings_pin may contain digits only, settings are not protected")
        return ""
    return pin


def resolve_templates_dir(cfg: dict[str, Any]) -> Path:
    rel = cfg.get("layout", {}).get("templates_dir", "templates")
    p = Path(rel)
    if not p.is_absolute():
        p = app_root() / p
    return p


def update_config(mutator) -> dict[str, Any]:
    cfg = load_config()
    mutator(cfg)
    save_config(cfg)
    return cfg
