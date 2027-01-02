from __future__ import annotations

from pathlib import Path


def app_root() -> Path:
    """Project root (parent of src/photobooth when running from source)."""
    return Path(__file__).resolve().parents[2]


def config_path() -> Path:
    """Shipped defaults (tracked in git)."""
    return app_root() / "config" / "default.yaml"


def local_config_path() -> Path:
    """Machine-specific overrides (gitignored)."""
    return app_root() / "config" / "local.yaml"


def data_dir(cfg: dict, key: str) -> Path:
    """Folder from the ``paths`` section: data_dir, prints_dir, sessions_dir, ..."""
    return app_root() / (cfg.get("paths", {}).get(key) or f"data/{key[: -len('_dir')]}")


def ensure_data_dirs(cfg: dict) -> None:
    for key in ("data_dir", "prints_dir", "sessions_dir", "upload_queue_dir"):
        data_dir(cfg, key).mkdir(parents=True, exist_ok=True)
