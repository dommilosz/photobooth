"""Fonts that come with the booth, so that it looks the same on every system.

Raspberry Pi OS Lite has hardly any fonts of its own. All of these have Polish letters.
"""

from __future__ import annotations

import logging

from photobooth.paths import app_root

log = logging.getLogger(__name__)

UI_FAMILY = "Rubik"

_loaded = False


def load_fonts() -> None:
    """Register ``assets/fonts``. Needs a running QApplication; later calls do nothing."""
    global _loaded
    if _loaded:
        return
    from PyQt5.QtGui import QFontDatabase

    _loaded = True
    for path in sorted((app_root() / "assets" / "fonts").glob("*.ttf")):
        if QFontDatabase.addApplicationFont(str(path)) < 0:
            log.warning("Font %s cannot be used", path.name)
