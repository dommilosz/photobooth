# Photobooth

A photobooth that you can build yourself: guests tap the screen, a webcam with a lamp takes the photos, and a Canon SELPHY
prints them as a strip. Photos also go to Nextcloud. Everything sits in a wooden box on the table.

![The photobooth, picture of the 3D model](enclosure/images/front.jpg)

The booth has a Raspberry Pi 4B, a 7" 1024×600 HDMI touch screen, a USB webcam, an LED lamp behind a Raspberry Pi Pico and a
Canon SELPHY CP1500. The program runs full screen without a desktop. It also runs with a CP1300 and other SELPHY printers, and
with a lamp on a GPIO pin.

## What is in this repository

| Folder | What you find there |
| --- | --- |
| [docs/build-from-scratch.md](docs/build-from-scratch.md) | **Start here to build a booth.** The order of work, and what is missing |
| [src/](src), [config/](config), [templates/](templates), [scripts/](scripts), [systemd/](systemd), [tests/](tests) | The program on the Raspberry Pi, with its installer and tests |
| [enclosure/](enclosure/README.md) | The box: Fusion model, model with printer mounts, print files, drilling plan, instructions with pictures |
| [firmware/lamp-controller/](firmware/lamp-controller/README.md) | A program for the Pico that switches the lamp |
| [docs/](docs) | Guides for electronics, printer, lamp, upload and templates |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

The program passes its tests without hardware. The enclosure with the printer mounts has not been built yet: read its
[safety section](enclosure/README.md#safety) first.

## Install on a Raspberry Pi

```bash
sudo git clone https://github.com/dommilosz/photobooth /opt/photobooth
cd /opt/photobooth
./scripts/install.sh       # as the user that will run the booth, not as root
```

Until this branch is merged into `master`, clone it with `-b claude/full-photobooth-project`.

The script installs the packages, gives that user access to the camera, lamp, printer and Wi-Fi,
and prepares the systemd service. Then:

1. Add the printer: [docs/printer-setup.md](docs/printer-setup.md). A SELPHY CP1500 needs
   `./scripts/install-gutenprint.sh` first.
2. Restart the Pi once, so the new permissions apply.
3. Start the booth now and at every boot: `sudo systemctl enable --now photobooth`.

Its log: `journalctl -u photobooth -f`. To try it by hand first: `./scripts/photobooth-launch.sh`.

### Update

```bash
cd /opt/photobooth
git pull
./scripts/install.sh
sudo systemctl restart photobooth
```

If `git pull` complains about local changes in `scripts/`, those are only the permissions from an
older `chmod +x`. `git checkout -- scripts` clears them.

## Configuration

- `config/default.yaml` — shipped defaults, with a comment on each less obvious setting
- `config/local.example.yaml` — example for a booth with the hardware above, to copy to `config/local.yaml`
- `config/local.yaml` — **your machine's settings**. Ignored by git, wins over the defaults, and is
  written by **Save** in Settings. It may hold just the values that differ:

```yaml
event_name: Birthday
flash:
  backend: serial
  serial_port: /dev/serial/by-id/usb-...
upload:
  share_url: https://cloud.example.com/s/...
settings_pin: '2580'
```

`./scripts/photobooth-launch.sh --config /path/to/config.yaml` uses that one file instead.

**Settings and the layout picker ask for `settings_pin`** (1234 until you change it). Set it to
`''` to leave them open.

## What the booth does when something fails

| Problem | Behaviour |
| --- | --- |
| Camera missing or unplugged | START is off and the screen asks to check the cable. It carries on by itself once the camera is back. |
| A photo fails | It is taken again. After a second failure the session ends, and nothing old can be printed. |
| Lamp unplugged | Photos are taken without it. It works again after replugging. |
| No network | Photos wait in `data/upload_queue/` and are sent every 5 minutes, also after a restart. |
| Printer still busy | The next sheet waits up to 2 minutes, because a SELPHY can freeze on a second job. |
| Template missing or broken | The first working one is used. |
| `config/local.yaml` damaged | The booth starts with the defaults. The file is kept as `local.yaml.broken`. |

Every photo and sheet also stays on the card, in `data/sessions/` and `data/prints/`.

## More

- [Build a booth from scratch](docs/build-from-scratch.md)
- [Electronics](docs/electronics.md) — what is connected to what, lamp controller
- [Print templates](docs/templates.md) — four are included, your own are a PNG or SVG file each
- [Printer](docs/printer-setup.md)
- [Flash lamp](docs/flash-wiring.md) — settings and timing
- [Nextcloud](docs/nextcloud-setup.md)
- [Checklist before an event](docs/hardware-checklist.md)

## Development

```bash
python -m venv .venv
. .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt -e .
python -m photobooth.main --mock --dev
pytest
```

- `--mock` — test picture instead of a camera
- `--dev` — prints are saved to `data/prints/`, nothing is uploaded
- `-v` — debug log

The tests need no hardware, printer or network.
