# Photobooth

Touch-screen photobooth for a Raspberry Pi: USB webcam, flash lamp, printed photo strips on a
Canon SELPHY and upload to Nextcloud. It runs full screen without a desktop.

Used on a Raspberry Pi 4B with a 7" 1024×600 HDMI touch screen, a USB webcam, a USB lamp
controller and a Canon SELPHY CP1300. The small preview and MJPEG capture were chosen for a
Pi Zero 2W, which needs a powered USB hub.

## Install on a Raspberry Pi

```bash
sudo git clone https://github.com/dommilosz/photobooth /opt/photobooth
cd /opt/photobooth
./scripts/install.sh       # as the user that will run the booth, not as root
```

The script installs the packages, gives that user access to the camera, lamp, printer and Wi-Fi,
and prepares the systemd service. Then:

1. Add the printer: [docs/printer-setup.md](docs/printer-setup.md).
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

- [Print templates](docs/templates.md) — four are included, your own are a PNG or SVG file each
- [Printer](docs/printer-setup.md)
- [Flash lamp](docs/flash-wiring.md)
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
