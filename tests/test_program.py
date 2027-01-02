"""The program as systemd runs it, in a process of its own."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys

import pytest
from conftest import ROOT

from photobooth.config import save_config


@pytest.mark.skipif(sys.platform != "linux", reason="systemd")
def test_start_and_stop(cfg, tmp_path):
    own = tmp_path / "own.yaml"
    save_config(cfg, own)
    address = f"photobooth test {os.getpid()}"
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as systemd:
        systemd.bind(f"\0{address}")
        systemd.settimeout(20)
        booth = subprocess.Popen(
            [sys.executable, "-m", "photobooth.main", "--mock", "--dev", "--config", str(own)],
            env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "NOTIFY_SOCKET": f"@{address}"},
        )
        try:
            assert [systemd.recv(100) for _ in range(2)] == [b"READY=1", b"WATCHDOG=1"]
            booth.send_signal(signal.SIGTERM)
            assert booth.wait(timeout=20) == 0
        finally:
            booth.kill()
    assert (tmp_path / "data/sessions").is_dir()
