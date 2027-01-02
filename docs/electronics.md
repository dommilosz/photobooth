# Electronics

What is connected to what, how much power it needs, and how to build a lamp controller when you do not have the
original one.

![Wiring diagram of the booth](images/wiring.svg)

Where each cable runs inside the box is on page 6 of the
[drilling, foil and cable plan](../enclosure/drilling-foil-and-cable-plan.pdf).

## Connections

| From | To | Cable | Notes |
| --- | --- | --- | --- |
| Wall socket | power strip | its own 230 V cord | The only cable that leaves the box |
| [27 W USB-C supply](https://www.raspberrypi.com/products/27w-power-supply/), 5.1 V 5 A | Raspberry Pi 5, USB-C | fixed to the supply | A weaker one leaves too little for the screen and the webcam, see [Power and heat](#power-and-heat) |
| Raspberry Pi, the micro-HDMI port next to USB-C | screen | micro-HDMI to HDMI, 0.5 to 1 m | |
| Raspberry Pi, USB | screen | USB, 0.5 m | Power and touch in one cable |
| Raspberry Pi, USB | webcam | its own | |
| Raspberry Pi, USB | Pico of the lamp controller, micro USB | 0.5 m | Carries commands, not the power of the lamp |
| Raspberry Pi, USB | printer, USB-C | 0.5 m, flat angled plug | There are only 11 mm beside the printer for the plug |
| Lamp supply | lamp controller | fixed to the supply | Read the voltage on its label |
| Lamp controller | LED lamp | two wires | |
| Canon CA-CP300 B | printer | its own | [24 V, 1.8 A](https://cam.start.canon/en/P001/manual/html/UG-07_Reference_0070.html) |
| Lamp supply, through a splitter | fan in the back board | DC splitter | Only when the voltages match, see [Fan](#fan) |

Label the 24 V plug of the printer and the plug of the lamp supply. If they get swapped, the lamp controller can burn.

## Power and heat

All four USB ports are in use. A Raspberry Pi 5 gives them
[600 mA in total](https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009856-WP-1-USB%20Power%20delivery%20on%20Raspberry%20Pi%205.pdf),
and 1.6 A once its supply has agreed to give 5 A, as the 27 W supply does. A 7-inch screen alone takes
[about 0.5 A](https://www.waveshare.com/wiki/7inch_HDMI_LCD_(C)), the webcam and the Pico take some more, and the printer has its
own supply. So with a common 3 A supply the screen can flicker or the webcam can drop out. Another USB device needs a hub with its
own supply.

The Pi 5 needs cooling in the closed box. Without any it runs at
[about 65 °C when idle and above 85 °C under load](https://www.raspberrypi.com/news/heating-and-cooling-raspberry-pi-5/), and
from 80 °C on it slows down. The box itself stays as it is, because for the same work a Pi 5
[uses less power than a Pi 4](https://www.raspberrypi.com/news/introducing-raspberry-pi-5/). Put the [Active Cooler](https://www.raspberrypi.com/products/active-cooler/) on it. It is pressed
into two holes of the board and plugs into the fan socket next to the USB ports. By the numbers it fits into the
[printed mount](../enclosure/fusion/README.md): the cooler is 13.7 mm high, and the mount leaves 18.4 mm above the board. Nobody
has tried it yet.

**Settings → System** in the booth shows the temperature, and whether the supply is strong enough. Over SSH,
`vcgencmd get_throttled` answers `throttled=0x0` when both were good since the start.

A Pi 5 keeps the time without a network when its [battery](https://www.raspberrypi.com/products/rtc-battery/) is plugged in. It is
only worth it at places without Wi-Fi, where the date on the prints would be wrong otherwise. You can also type the date into
**Settings → Event**.

## Screen

A 7-inch HDMI screen with 1024 × 600 pixels and USB touch. Its exact model is not recorded here. To fit the
[printed bezel](../enclosure/fusion/README.md) it needs

- four screw holes 157 × 114 mm apart,
- an outline below 180 × 128 mm, the opening in the front board,
- a visible picture of at most 166 × 101 mm, the window of the bezel.

Common 7-inch screens come close: [this one](https://assets.jaycar.com.au/XC9026_manualMain_81485.pdf) is
164.9 × 124.27 mm with its ears. Measure the holes of yours before you print the bezel.

If the picture does not fill the screen, name the mode at the end of the single line in
`/boot/firmware/cmdline.txt`, then restart. This follows
[Raspberry Pi's guide](https://pip-assets.raspberrypi.com/categories/1259-audio-camera-and-display/documents/RP-004341-WP/Troubleshooting-KMS-HDMI-output)
and has not been tried on this screen:

```
video=HDMI-A-1:1024x600M@60D
```

The booth finds the HDMI output by itself and fits its screens to other resolutions.

## Webcam

Any USB webcam that Linux knows without a driver and that sends MJPEG, best with 1920 × 1080 at 30 pictures per second. The
[printed holder](../enclosure/fusion/README.md) has a box 41.5 mm wide, 40 mm high and 33 mm deep, open at the back and
at the bottom, and a 21 mm hole for the lens. A longer camera sticks out at the back, which is fine.

## Lamp controller

### The original board

The author's controller is a small green board with a Raspberry Pi Pico on it. The photos show:

- a DC barrel socket for the lamp supply and a white 2-pin connector for the lamp,
- one large transistor in a TO-220 case (Q1) and a small one in a TO-92 case (Q2),
- resistors marked R_PU, R_B and R_ZEN, and a Zener diode ZD2,
- empty places for a second channel (Q3, Q4) and for surface-mount versions of the resistors.

This looks like a switch in the positive wire: R_PU keeps Q1 off, the Pico turns it on through R_B and Q2, and ZD2
with R_ZEN limits the gate voltage. That is a reading of photos, not a measurement.

**Its schematic, board files, component values, GPIO pin and program are not in this repository.** How to copy the
program off the Pico is in [firmware/lamp-controller](../firmware/lamp-controller/README.md#save-the-original-first).

### A simple replacement

One transistor in the negative wire of the lamp does the same job:

![A Pico switches the lamp through one MOSFET](images/lamp-switch.svg)

| Part | Value |
| --- | --- |
| Raspberry Pi Pico | with [the program from this repository](../firmware/lamp-controller/README.md), `LAMP_PIN = 15` |
| N-channel MOSFET | One that is specified for a gate voltage of 2.5 V, because the Pico gives 3.3 V. For example the [AO3400A](https://www.aosmd.com/products/mosfets/low-voltage-mosfets-12v-30v/ao3400a): 30 V, at most 48 mΩ at 2.5 V. |
| Resistor 220 Ω | between GP15 and the gate |
| Resistor 10 kΩ | from the gate to ground, so the lamp stays off while the Pico starts |
| DC socket, 2-pin connector | to match your supply and lamp |

- The lamp supply must have the voltage printed on the lamp, at most 24 V with this transistor.
- The lamp must be one that works straight from that voltage, like an LED disc or strip with its resistors on it. A
  bare LED would burn.
- Join the ground of the Pico and the minus of the lamp supply. Never connect the plus of the lamp supply to the Pico
  or the Raspberry Pi.
- For a lamp above about 1 A, use a ready-made MOSFET module that is specified for a 3.3 V input instead of a bare
  SOT-23 transistor.
- The [printed holder](../enclosure/fusion/README.md) takes a board up to 42.5 mm wide and 2 mm thick.

This circuit is a proposal. It has not been built or tested. Try it on the table, with the lamp on for several minutes
while you feel whether the transistor gets hot, before it goes into the box.

A lamp on a relay or on a GPIO pin of the Raspberry Pi works as well: [docs/flash-wiring.md](flash-wiring.md).

## Fan

The [enclosure](../enclosure/README.md) has a place for a 60 × 60 × 15 mm fan at the top of the back board. It blows
outwards.

- With a 12 V lamp supply, take a 12 V fan and a DC splitter. The supply has to be strong enough for both.
- With another voltage, take a fan of that voltage, or a small 5 V fan on the 5 V pins of the Raspberry Pi (physical pins 4
  for plus and 6 for minus). The fan socket of the Pi 5 belongs to the cooler.

## 230 V

- Everything at 230 V is a finished product: the power strip with its cord, and the plug-in supplies. Nothing is cut
  open, and no mains wire is joined.
- Take a power strip with a switch and overcurrent protection.
- Pull the plug out of the wall before you take off the back board, and after every event.
