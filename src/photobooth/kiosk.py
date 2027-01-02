"""What a booth without a desktop needs from the system: the right screen, and systemd."""

from __future__ import annotations

import json
import logging
import os
import socket
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)

# The unit file tells systemd not to start the booth again after this exit code.
EXIT_BY_HOST = 10

_DRM = Path("/sys/class/drm")


def choose_screen(drm: Path = _DRM) -> None:
    """Tell Qt which graphics card the screen is plugged into.

    A Raspberry Pi 5 has one card that draws and another one with the connectors, and their
    numbers can change from start to start. Qt simply takes the first.
    """
    if os.environ.get("QT_QPA_PLATFORM", "").split(":")[0] != "eglfs":
        return
    if "QT_QPA_EGLFS_KMS_CONFIG" in os.environ:
        return
    card = card_with_screen(drm)
    if card is None:
        if Path("/dev/fb0").exists():
            log.warning("No graphics card with a connector found, drawing without one")
            os.environ["QT_QPA_PLATFORM"] = "linuxfb:fb=/dev/fb0"
        return
    config = {"device": f"/dev/dri/{card}", "hwcursor": False}
    with tempfile.NamedTemporaryFile("w", suffix=".json", prefix="photobooth-", delete=False) as f:
        json.dump(config, f)
    os.environ["QT_QPA_EGLFS_KMS_CONFIG"] = f.name
    os.environ.setdefault("QT_QPA_EGLFS_INTEGRATION", "eglfs_kms")
    log.info("Screen: %s", card)


def card_with_screen(drm: Path = _DRM) -> str | None:
    """Name of the card with a screen, or at least with a connector for one."""
    connectors = []
    for status in sorted(drm.glob("card*-*/status")):
        try:
            connected = status.read_text().strip() == "connected"
        except OSError:
            continue
        card = status.parent.name.split("-")[0]
        # "Writeback" is a connector without a plug.
        if "-Writeback-" not in status.parent.name:
            connectors.append((not connected, card))
    return min(connectors)[1] if connectors else None


def ready() -> None:
    _notify("READY=1")


def still_alive() -> None:
    _notify("WATCHDOG=1")


def _notify(message: str) -> None:
    """The protocol of sd_notify(3). Does nothing when systemd did not start the booth."""
    address = os.environ.get("NOTIFY_SOCKET", "")
    if not address:
        return
    if address.startswith("@"):
        address = "\0" + address[1:]
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_CLOEXEC) as sock:
            sock.sendto(message.encode(), address)
    except OSError as exc:
        log.debug("systemd cannot be told: %s", exc)
