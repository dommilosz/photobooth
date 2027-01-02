# Photobooth

A photobooth that you can build yourself: guests tap the screen, a webcam with a lamp takes the photos, and a Canon SELPHY
prints them as a strip or as a whole picture. Photos can also go to Nextcloud. Everything sits in a wooden box on the table.

![The photobooth, picture of the 3D model](enclosure/images/front.jpg)

The booth has a Raspberry Pi 5, a 7" 1024×600 HDMI touch screen, a USB webcam, an LED lamp behind a Raspberry Pi Pico and a
Canon SELPHY CP1500. The program runs full screen without a desktop. A Raspberry Pi 4, a CP1300 or another SELPHY, and a lamp on
a GPIO pin should work as well.

![What guests see](docs/images/screens.jpg)

- **Easy for guests.** Large buttons, one thing at a time, an arrow to the camera before every photo. A bad photo can be taken
  again, and the booth goes back to the start when everybody has left.
- **[14 print designs](docs/templates.md)** with the name and date of the event, from a film strip to a wanted poster. Your own
  is one SVG or PNG file.
- **Looks for the photos:** glow, vivid, golden, vintage, sepia, black and white, pop.
- **Nothing gets lost.** When the printer runs out of paper, the booth says so, keeps the prints and goes on by itself after the
  refill. Photos for the cloud wait until there is a network.
- **Set up on the screen,** behind a PIN: name, date, English or Polish, designs, printer, Wi-Fi.

## What is in this repository

| Folder | What you find there |
| --- | --- |
| [docs/build-from-scratch.md](docs/build-from-scratch.md) | **Start here to build a booth.** The order of work, and what is missing |
| [src/](src), [config/](config), [templates/](templates), [scripts/](scripts), [systemd/](systemd), [tests/](tests) | The program on the Raspberry Pi, with its installer and tests |
| [enclosure/](enclosure/README.md) | The box: Fusion model, model with printer mounts, print files, drilling plan, instructions with pictures |
| [firmware/lamp-controller/](firmware/lamp-controller/README.md) | A program for the Pico that switches the lamp |
| [docs/](docs) | Guides for using the booth, designs, electronics, printer, lamp and upload |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

**Not yet tried on a real booth:** the program was tested on a computer, with stand-ins for the camera, the lamp and the printer.
The enclosure with the printer mounts has not been built yet either: read its [safety section](enclosure/README.md#safety) first.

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

If `git pull` complains about local changes, put them aside with `git stash` and pull again. In `scripts/` and `templates/` they
come from the first version of the installer. Your settings, photos and designs with names of their own are not touched.

To move a booth to this branch before it is merged: `git fetch`, then `git switch claude/full-photobooth-project` instead of
`git pull`.

## Configuration

Most things are set on the screen: tap the cog and enter the PIN, 1234 until you change it. Every change counts at once and is
kept in `config/local.yaml`. [Using the booth](docs/using-the-booth.md) explains all of it. The lamp, the name of the printer
queue and the link to the cloud are set in the file:

```yaml
flash:
  backend: serial
  serial_port: /dev/serial/by-id/usb-...
print:
  cups_queue: Canon_SELPHY_CP1300
upload:
  share_url: https://cloud.example.com/s/...
```

- `config/local.yaml` holds only what differs from the defaults. Git ignores it. Restart the booth after you edited it:
  `sudo systemctl restart photobooth`
- `config/default.yaml` has every setting with a comment.
- `config/local.example.yaml` is an example for the hardware above, to copy to `config/local.yaml`.

`./scripts/photobooth-launch.sh --config /path/to/config.yaml` uses that one file instead.

## What the booth does when something fails

| Problem | Behaviour |
| --- | --- |
| Printer out of paper or ink, switched off, paper stuck | Guests see what happened, and the start screen shows a red banner with help for the host. Prints wait and come out by themselves afterwards, also after a restart. |
| Printer still busy | One sheet at a time goes to the printer, because a SELPHY can freeze on a second job. The others wait. |
| Camera missing, unplugged or hanging | START is off and the screen asks for help. The booth connects again by itself. |
| A photo fails | It is tried three times. Then the session ends with a friendly message. |
| Lamp unplugged | Photos are taken without it. It works again after replugging. |
| No network | Photos wait in `data/upload_queue/` and are sent every 5 minutes, also after a restart. |
| Guests leave in the middle | After a minute the booth asks "Still there?", then it goes back to the start. Their photos are kept. |
| The program crashes or the screen hangs | systemd starts it again, after a hang within half a minute. |
| Memory card almost full | The start screen tells the host. |
| Weak supply, too hot | Shown in Settings → System. |
| Design missing or broken | It is left out, and the first working one is used. |
| `config/local.yaml` damaged | The booth starts with the defaults. The file is kept as `local.yaml.broken`. |

Every photo and print also stays on the card, in `data/sessions/` and `data/prints/`.

## More

- [Using the booth](docs/using-the-booth.md): for guests and hosts, the settings, what to do when the printer stops
- [Build a booth from scratch](docs/build-from-scratch.md)
- [Print designs](docs/templates.md): the fourteen that are included, and how to make your own
- [Electronics](docs/electronics.md): what is connected to what, power and cooling, lamp controller
- [Printer](docs/printer-setup.md)
- [Flash lamp](docs/flash-wiring.md): settings and timing
- [Nextcloud](docs/nextcloud-setup.md), with a QR code for the guests
- [Checklist before an event](docs/hardware-checklist.md)

## Development

```bash
python -m venv .venv
. .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt -e .
python -m photobooth.main --mock --dev
pytest
```

- `--mock`: drawn guests instead of a camera
- `--dev`: prints are saved to `data/prints/printed/`, and nothing is uploaded
- `-v`: debug log

The tests need no hardware, printer or network. On a computer without a screen, run them with `QT_QPA_PLATFORM=offscreen`.

| Folder in `src/photobooth/` | What is in it |
| --- | --- |
| `ui/window.py`, `ui/pages/` | The window that leads guests from page to page, and the pages |
| `session.py`, `print_queue.py` | One set of guests and their photos; the sheets that wait for the printer |
| `backends/` | Camera, lamp, printer, upload. Each one also has a stand-in for trying without hardware. |
| `compose/`, `looks.py` | Designs and prints; the looks |
| `i18n.py` | Every word on the screens, in English and Polish |
