from __future__ import annotations

import atexit
import os
import sys
import time

import pytest

from photobooth.backends.flash import create_flash
from photobooth.backends.serial_flash import SerialFlash

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="needs pseudo terminals")


@pytest.fixture
def lamp():
    """A pseudo terminal in place of the USB lamp controller: (read end, port path)."""
    import tty

    master, slave = os.openpty()
    tty.setraw(slave)
    os.set_blocking(master, False)
    yield master, os.ttyname(slave)
    os.close(master)
    os.close(slave)


@pytest.fixture
def serial_flash():
    """SerialFlash factory; forgets the lamps again, so none is switched off at exit."""
    lamps = []

    def make(**settings) -> SerialFlash:
        lamps.append(SerialFlash(settings))
        return lamps[-1]

    yield make
    for flash in lamps:
        atexit.unregister(flash.off)


def received(master: int, expected: bytes, timeout: float = 3.0) -> bytes:
    data, deadline = b"", time.monotonic() + timeout
    while len(data) < len(expected) and time.monotonic() < deadline:
        try:
            data += os.read(master, 100)
        except BlockingIOError:
            time.sleep(0.01)
    return data


def test_serial_lamp_commands(lamp, serial_flash):
    master, port = lamp
    flash = serial_flash(serial_port=port, power=80)
    assert received(master, b"D 0\n") == b"D 0\n"  # off at start, whatever happened before
    flash.on()
    flash.set_power(30)  # with the slider in the settings
    flash.on()
    flash.off()
    assert received(master, b"D 80\nD 30\nD 0\n") == b"D 80\nD 30\nD 0\n"


def test_lamp_goes_off_by_itself(lamp, serial_flash):
    master, port = lamp
    flash = serial_flash(serial_port=port)
    received(master, b"D 0\n")
    flash.on(safety_ms=100)
    assert received(master, b"D 100\nD 0\n") == b"D 100\nD 0\n"


def test_lamp_may_be_plugged_in_later(lamp, serial_flash, tmp_path):
    master, port = lamp
    link = tmp_path / "ttyLamp"
    flash = serial_flash(serial_port=str(link))
    with pytest.raises(OSError):
        flash.on()
    flash.off()  # never raises: it also runs from timers and at exit
    link.symlink_to(port)
    flash.on()
    flash.off()
    assert received(master, b"D 100\nD 0\n") == b"D 100\nD 0\n"


@pytest.mark.parametrize("active_high", [True, False])
def test_gpio_lamp(active_high):
    gpiozero = pytest.importorskip("gpiozero")
    from gpiozero.pins.mock import MockFactory

    gpiozero.Device.pin_factory = factory = MockFactory()
    try:
        flash = create_flash(
            {"flash": {"backend": "gpio", "gpio_pin": 17, "active_high": active_high}}
        )
        pin = factory.pin(17)
        assert pin.state == (not active_high)
        flash.on()
        assert pin.state == active_high
        flash.off()
        assert pin.state == (not active_high)
    finally:
        factory.reset()
        gpiozero.Device.pin_factory = None


def test_broken_lamp_settings_do_not_stop_the_booth():
    assert not create_flash({"flash": {"backend": "serial", "serial_port": ""}}).live
