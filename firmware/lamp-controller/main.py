"""Lamp controller for a Raspberry Pi Pico: commands come in over USB, the lamp is driven by PWM.

This is a reference version, written from the commands that the photobooth sends. It is not the
program that runs on the author's controller. Set LAMP_PIN to the pin of your own board first.

    D 100    lamp on at full power
    D 40     lamp on at 40 %
    D 0      lamp off
"""
import select
import sys
import time

from machine import PWM, Pin

LAMP_PIN = 15        # GPIO number of the pin that drives the transistor, not the pin of the header
ACTIVE_HIGH = True   # False if the lamp lights up while the pin is low
PWM_HZ = 1000        # used below 100 %; at 100 % the light does not flicker at all
MAX_ON_MS = 15000    # the lamp goes off after this time, even if the computer has crashed


def parse(line):
    """Power from 0 to 100 in a line such as "D 40", or None for anything else."""
    words = line.split()
    if len(words) != 2 or words[0] not in ("D", "d"):
        return None
    try:
        return max(0, min(100, int(words[1])))
    except ValueError:
        return None


class Lamp:
    def __init__(self, pwm):
        self.pwm = pwm
        self.power = 0
        self.left_ms = 0
        self.set(0)

    def set(self, power):
        duty = power * 65535 // 100
        self.pwm.duty_u16(duty if ACTIVE_HIGH else 65535 - duty)
        self.power = power
        self.left_ms = MAX_ON_MS

    def passed(self, ms):
        """Call this often, with the time since the last call."""
        if self.power:
            self.left_ms -= ms
            if self.left_ms <= 0:
                self.set(0)


def run():
    # The pin is set to "off" before PWM takes it over, so the lamp does not flash at power-up.
    pwm = PWM(Pin(LAMP_PIN, Pin.OUT, value=0 if ACTIVE_HIGH else 1))
    pwm.freq(PWM_HZ)
    lamp = Lamp(pwm)
    keyboard = select.poll()
    keyboard.register(sys.stdin, select.POLLIN)
    line = ""
    before = time.ticks_ms()
    try:
        while True:
            # Nothing is ever sent back: the photobooth does not read, and a full buffer would block.
            if keyboard.poll(20):
                sign = sys.stdin.read(1)
                if sign in ("\n", "\r"):
                    power = parse(line)
                    if power is not None:
                        lamp.set(power)
                    line = ""
                elif len(line) < 32:
                    line += sign
            now = time.ticks_ms()
            lamp.passed(time.ticks_diff(now, before))
            before = now
    finally:
        lamp.set(0)


if __name__ == "__main__":
    run()
