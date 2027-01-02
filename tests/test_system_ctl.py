from __future__ import annotations

import subprocess

import pytest

from photobooth import system_ctl


@pytest.fixture
def nmcli(monkeypatch):
    """Answers nmcli calls from a list of outputs and records the commands."""
    calls: list[list[str]] = []
    outputs: list[str] = []

    def run(cmd, timeout=20):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, outputs.pop(0) if outputs else "", "")

    monkeypatch.setattr(system_ctl, "_has_nmcli", lambda: True)
    monkeypatch.setattr(system_ctl, "_run", run)
    return calls, outputs


def test_network_names_with_colons_and_backslashes(nmcli):
    nmcli[1].append("yes:Dom\\: parter:70:WPA2\nno:a\\\\b:55:\nno::90:WPA2\n")
    networks = system_ctl.scan_wifi()
    assert [(n.ssid, n.signal, n.security, n.active) for n in networks] == [
        ("Dom: parter", 70, "WPA2", True),
        ("a\\b", 55, "—", False),
    ]


def test_connected_network(nmcli):
    nmcli[1].append("eth0:ethernet:unavailable:--\nwlan0:wifi:connected:Dom\\: parter\n")
    assert system_ctl.wifi_status() == ("Dom: parter", "wlan0")


def test_connect_passes_the_password(nmcli):
    system_ctl.connect_wifi(" Dom: parter ", "sekret")
    assert nmcli[0] == [
        ["nmcli", "device", "wifi", "connect", "Dom: parter", "password", "sekret"]
    ]


def test_output_is_read_in_english(monkeypatch):
    seen = {}
    monkeypatch.setenv("LC_ALL", "pl_PL.UTF-8")
    monkeypatch.setattr(system_ctl.subprocess, "run", lambda cmd, **kw: seen.update(kw))
    system_ctl._run(["nmcli"])
    assert seen["env"]["LC_ALL"] == "C.UTF-8"


@pytest.mark.parametrize(
    "answer, power, hot",
    [
        ("throttled=0x0", "fine", False),
        ("throttled=0x50005", "low", True),  # too little voltage and too hot, right now
        ("throttled=0x50000", "was_low", False),
        ("throttled=0xe0008", "fine", True),
        ("error=1", "unknown", False),
    ],
)
def test_health(tmp_path, monkeypatch, answer, power, hot):
    (tmp_path / "temp").write_text("71250\n")
    monkeypatch.setattr(system_ctl, "_THERMAL", tmp_path / "temp")
    monkeypatch.setattr(
        system_ctl, "_run", lambda cmd, timeout: subprocess.CompletedProcess(cmd, 0, answer, "")
    )
    health = system_ctl.health(tmp_path)
    assert (health.power, health.hot, health.temperature) == (power, hot, 71.25)
    assert 0 < health.free_gb <= health.total_gb


def test_health_of_another_computer(tmp_path, monkeypatch):
    monkeypatch.setattr(system_ctl, "_THERMAL", tmp_path / "missing")
    monkeypatch.setenv("PATH", str(tmp_path))  # no vcgencmd
    health = system_ctl.health(tmp_path)
    assert (health.power, health.hot, health.temperature) == ("unknown", False, None)
