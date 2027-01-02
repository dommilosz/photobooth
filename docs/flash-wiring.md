# Flash lamp

How the program talks to the lamp. The circuits and cables are in [electronics.md](electronics.md).

Put your settings in `config/local.yaml`, so that `git pull` does not touch them.

## GPIO (default)

- Use a **3.3 V relay module** or **logic-level MOSFET** — never connect 12 V to the Pi.
- Default GPIO: **BCM 17** (physical pin 11).
- Pi GPIO → module IN, Pi GND → module GND.
- On a Raspberry Pi 5 this needs the package `python3-lgpio`, which `scripts/install.sh` installs.
- 12 V PSU → lamp → switched output → 12 V GND.

```yaml
flash:
  enabled: true
  backend: gpio
  gpio_pin: 17
  active_high: true
```

## USB serial controller

The lamp hangs on a USB serial device, such as a Raspberry Pi Pico with the
[program from this repository](../firmware/lamp-controller/README.md). The booth sends ASCII lines:

- On: `D <power>\n` (e.g. `D 100\n`)
- Off: `D 0\n`

```yaml
flash:
  enabled: true
  backend: serial
  serial_port: /dev/serial/by-id/usb-...   # COM3 on Windows
  serial_baud: 115200
  power: 100                               # value sent while the lamp is on
  off_power: 0
```

Find the port:

```bash
ls -l /dev/serial/by-id/
```

These names belong to the device, so they stay the same when it is plugged into another socket.
`/dev/ttyUSB0` and `/dev/ttyACM0` work too, but their numbers can change.

The controller may be plugged in late or replugged during an event. The booth opens the port again
for the next photo.

## Timing

```yaml
flash:
  warmup_ms: 300       # shortest and
  settle_max_ms: 1500  # longest time between the lamp and the photo
  safety_ms: 5000
```

The lamp comes on in the last second of the countdown. The webcam needs a moment to get used to the light, so the booth watches
the picture and takes the photo as soon as the brightness no longer changes. The lamp goes off right after the photo. If a photo
hangs, it goes off after `safety_ms`.

**Settings → Photos → Switch on for 2 s** tests the lamp. A lamp on a serial controller also has a setting for its brightness
there, the same as `power` in the file.
