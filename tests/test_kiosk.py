from __future__ import annotations

import json
import os
import socket

import pytest

from photobooth import kiosk


@pytest.fixture
def drm(tmp_path, monkeypatch):
    """The graphics cards of a Raspberry Pi 5: one that draws, one with the plugs."""
    folder = tmp_path / "drm"
    for name, status in {
        "card0": None,  # v3d draws and has no plugs
        "card1": None,
        "card1-HDMI-A-1": "disconnected",
        "card1-HDMI-A-2": "connected",
        "card1-Writeback-1": "unknown",
        "renderD128": None,
    }.items():
        (folder / name).mkdir(parents=True)
        if status:
            (folder / name / "status").write_text(f"{status}\n")
    for name in ("QT_QPA_EGLFS_KMS_CONFIG", "QT_QPA_EGLFS_INTEGRATION"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("QT_QPA_PLATFORM", "eglfs")
    monkeypatch.setattr(kiosk.tempfile, "tempdir", str(tmp_path))
    return folder


def test_card_with_the_plugs_is_chosen(drm):
    kiosk.choose_screen(drm)
    with open(os.environ["QT_QPA_EGLFS_KMS_CONFIG"], encoding="utf-8") as file:
        assert json.load(file)["device"] == "/dev/dri/card1"
    assert os.environ["QT_QPA_EGLFS_INTEGRATION"] == "eglfs_kms"


def test_screen_that_is_still_off(drm):
    (drm / "card1-HDMI-A-2" / "status").write_text("disconnected\n")
    assert kiosk.card_with_screen(drm) == "card1"


def test_second_card_with_a_screen_wins(drm):
    (drm / "card1-HDMI-A-2" / "status").write_text("disconnected\n")
    (drm / "card2-DSI-1").mkdir()
    (drm / "card2-DSI-1" / "status").write_text("connected\n")
    assert kiosk.card_with_screen(drm) == "card2"


def test_own_settings_and_a_desktop_are_left_alone(drm, monkeypatch):
    monkeypatch.setenv("QT_QPA_EGLFS_KMS_CONFIG", "/etc/own.json")
    kiosk.choose_screen(drm)
    assert os.environ["QT_QPA_EGLFS_KMS_CONFIG"] == "/etc/own.json"
    monkeypatch.delenv("QT_QPA_EGLFS_KMS_CONFIG")
    monkeypatch.setenv("QT_QPA_PLATFORM", "xcb")
    kiosk.choose_screen(drm)
    assert "QT_QPA_EGLFS_KMS_CONFIG" not in os.environ


def test_systemd_is_told(tmp_path, monkeypatch):
    address = str(tmp_path / "notify")
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as systemd:
        systemd.bind(address)
        systemd.settimeout(2)
        monkeypatch.setenv("NOTIFY_SOCKET", address)
        kiosk.ready()
        kiosk.still_alive()
        assert [systemd.recv(100) for _ in range(2)] == [b"READY=1", b"WATCHDOG=1"]
    kiosk.still_alive()  # nobody listens any more: no reason to stop
    monkeypatch.delenv("NOTIFY_SOCKET")
    kiosk.still_alive()
