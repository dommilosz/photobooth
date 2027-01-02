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
| USB-C supply, 5 V 3 A | Raspberry Pi 4B, USB-C | fixed to the supply | The Pi 4 needs [at least 3 A](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008344-DS-2-raspberry-pi-4-product-brief.pdf) |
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

## USB power

All four USB ports are in use, and a Raspberry Pi 4 gives them
[1.2 A in total](https://techsparx.com/linux-sbc/raspberry-pi/pi4-usb-power-limit.html). A 7-inch screen alone takes
[about 0.5 A](https://www.waveshare.com/wiki/7inch_HDMI_LCD_(C)), the webcam and the Pico take some more, and the
printer has its own supply. That leaves nothing for another USB device, unless you add a hub with its own supply.

`vcgencmd get_throttled` answers `throttled=0x0` when the power was good since the start. Any other number means that
the voltage dropped or the Pi got too hot: change the supply or its cable first.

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

For a screen with another resolution, also change `display.width` and `display.height` in `config/local.yaml`.

## Webcam

Any USB webcam that Linux knows without a driver and that sends MJPEG, best with 1920 × 1080. The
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
- With another voltage, take a fan of that voltage, or a 5 V fan on the 5 V pins of the Raspberry Pi (physical pins 4
  for plus and 6 for minus).

## 230 V

- Everything at 230 V is a finished product: the power strip with its cord, and the plug-in supplies. Nothing is cut
  open, and no mains wire is joined.
- Take a power strip with a switch and overcurrent protection.
- Pull the plug out of the wall before you take off the back board, and after every event.
