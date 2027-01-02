"""Drawn guests that stand in for photos, for example in the pictures of the designs."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from photobooth.compose.template_composer import load_photo
from photobooth.paths import app_root


@lru_cache(maxsize=1)
def sample_photos() -> list[np.ndarray]:
    folder = app_root() / "assets" / "samples"
    photos = [load_photo(path) for path in sorted(folder.glob("*.jpg"))]
    return photos or [np.full((720, 1280, 3), (244, 162, 89), np.uint8)]
