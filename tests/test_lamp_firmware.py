"""The reference program of the lamp controller, run with the bytes that the booth really sends."""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

from photobooth.backends import serial_flash

FIRMWARE = Path(__file__).parents[1] / "firmware/lamp-controller/main.py"


class FakePwm:
    def __init__(self, *_args):
        self.duties = []

    def freq(self, _hz):
        pass

    def duty_u16(self, duty):
        self.duties.append(duty)


@pytest.fixture
def firmware(monkeypatch):
    monkeypatch.setitem(sys.modules, "machine", types.SimpleNamespace(PWM=FakePwm, Pin=object))
    spec = importlib.util.spec_from_file_location("lamp_controller", FIRMWARE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("line, power", [
    ("D 100", 100), ("D 0", 0), ("D 40\r", 40), ("d 7", 7), ("D 250", 100), ("D -3", 0),
    ("", None), ("D", None), ("D x", None), ("E 5", None), ("D 1 2", None),
])
def test_commands(firmware, line, power):
    assert firmware.parse(line) == power


def test_lamp_goes_off_when_the_computer_stops_answering(firmware):
    lamp = firmware.Lamp(FakePwm())
    lamp.set(100)
    lamp.passed(firmware.MAX_ON_MS - 1)
    assert lamp.power == 100
    lamp.passed(1)
    assert lamp.power == 0 and lamp.pwm.duties[-1] == 0


def test_every_command_starts_the_time_again(firmware):
    lamp = firmware.Lamp(FakePwm())
    lamp.set(100)
    lamp.passed(firmware.MAX_ON_MS - 1)
    lamp.set(50)
    lamp.passed(1000)
    assert lamp.power == 50 and lamp.pwm.duties[-1] == 32767


def test_understands_the_booth(firmware, monkeypatch):
    sent = []
    port = types.SimpleNamespace(write=sent.append, flush=lambda: None, close=lambda: None)
    monkeypatch.setitem(sys.modules, "serial", types.SimpleNamespace(Serial=lambda **_: port))
    monkeypatch.setattr(serial_flash.time, "sleep", lambda _s: None)
    booth = serial_flash.SerialFlash({"serial_port": "/dev/ttyACM0", "power": 80})
    booth.on()
    booth.off()
    lines = b"".join(sent).decode().splitlines()
    assert [firmware.parse(line) for line in lines] == [0, 80, 0]
    assert firmware.MAX_ON_MS > 5000  # longer than flash.safety_ms, so the booth decides first
