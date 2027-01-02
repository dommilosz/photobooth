# Flash lamp

How the program talks to the lamp. The circuits and cables are in [electronics.md](electronics.md).

Put your settings in `config/local.yaml`, so that `git pull` does not touch them.

## GPIO (default)

- Use a **3.3 V relay module** or **logic-level MOSFET** — never connect 12 V to the Pi.
- Default GPIO: **BCM 17** (physical pin 11).
- Pi GPIO → module IN, Pi GND → module GND.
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
  warmup_ms: 100     # lamp on before the shutter
  duration_ms: 3000
  safety_ms: 5000
```

The lamp goes off right after the photo. If a photo hangs, it goes off after the longer of
`duration_ms` and `safety_ms`.

Test it from Settings: **Test flash (1s)**.
