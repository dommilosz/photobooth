# Changelog

## Unreleased

Nothing here has run on the real booth yet: the program was tested on a computer, without its camera, lamp, printer or Raspberry Pi.

### New: screens for guests

- Everything guests see is new, from START to the print: large buttons, few words, one thing at a time, in English or Polish. See
  [Using the booth](docs/using-the-booth.md).
- An arrow points up to the camera before every photo, and the first countdown leaves time to find a place.
- A single photo can be taken again.
- Seven looks: glow, vivid, golden, vintage, sepia, black and white, pop.
- Guests say how many strips or prints they want, up to a limit, and can have more while the printer still works.
- The screen shows how far the printer is. When it stops, guests read what happened.
- "Still there?" brings the booth back to the start when everybody has left. The photos are kept.
- A QR code for the photos in the cloud, with `upload.guest_url`.

### New: designs

- [Fourteen designs](docs/templates.md) with the name and date of the event. The four old ones are among them in a new form, under
  the same file names.
- SVG designs can have tilted and round photos, drawings on top of photos, names that fit by themselves, words in two languages and
  a suggested look. PNG designs and `*.meta.yaml` files still work.
- Guests no longer need a PIN to choose a design. The host decides which ones they see.

### New: settings

- Six pages behind the PIN. Every change counts at once, and `config/local.yaml` holds only what differs from the defaults.
- A test page with rulers, and a setting that moves the print by half a millimetre.
- One of the last eight sheets can be printed again. A counter shows how many sheets were printed.
- Temperature, power supply and free space of the Raspberry Pi.
- A `local.yaml` of the old version is read as before. Values that nobody had changed give way to the new defaults.

### New: printing that goes on by itself

- The booth keeps every sheet until the printer has really finished it. After paper or ink ran out, or the printer was switched
  off, the prints come out by themselves. Before, somebody had to run `cupsenable`.
- Sheets that wait survive a restart.
- `scripts/install.sh` sets `FAST_RETURN 0` for the driver, which otherwise calls a sheet printed when it has only just begun. Run it
  again when you update.
- Prints fill the page of the driver, so that no white edges are left.

### New: Raspberry Pi 5

- The booth finds the right HDMI output by itself, and a lamp on a GPIO pin works on a Pi 5.
- systemd starts the booth again when its screen hangs for 30 seconds.
- The webcam runs in the size of the photos all the time. A photo is taken at once, without a pause while the camera switches.
- Guides for [power and cooling](docs/electronics.md#power-and-heat), and for the Pi 5 in the
  [printed mount](enclosure/fusion/README.md#raspberry-pi-5).

### Added

- The whole enclosure: the original Fusion model, a model with mounts for the printer, supplies and cables, print files, a
  drilling plan and instructions ([enclosure/](enclosure/README.md)).
- Guides for building a booth [from scratch](docs/build-from-scratch.md) and for its [electronics](docs/electronics.md).
- A reference program and a simple circuit for the lamp controller ([firmware/lamp-controller](firmware/lamp-controller/README.md)).
- A script that installs the driver for the Canon SELPHY CP1500, which the packages of Raspberry Pi OS do not know.
- `camera.mirror_still`: photos can be saved unmirrored while the screen stays a mirror.
- [Example settings](config/local.example.yaml) for a booth with this hardware.
- Tests that need no hardware, run with `pytest`.

### Fixed: photos and camera

- A missing camera no longer brings up a fake test picture. The start screen asks for help, and the booth carries on by itself
  once the camera is back. The same goes for a camera that hangs.
- A photo that fails is tried again, and the photos of the guests before can never be printed by mistake.
- The timer after a print no longer interrupts the next session.
- Photos are taken even when the lamp is unplugged. The lamp works again after replugging, and it goes off by itself if a photo
  hangs.
- The photo waits until the camera has got used to the light of the lamp.

### Fixed: printing and designs

- Only one sheet at a time goes to the printer. A SELPHY can freeze on a job that arrives while it prints.
- An edited design no longer prints in its old form.
- One unreadable design no longer stops the program, and an unknown one in the settings falls back to a working one.

### Fixed: upload

- An upload without a network no longer stops the whole program. Every file is queued on the card first, and sent every 5 minutes
  until the server has it.
- A second session no longer overwrites the photos of the first on shares that allow editing.
- Event names with Polish letters no longer break the upload.

### Fixed: settings and system

- `settings_pin` was ignored. The settings now ask for it.
- A `local.yaml` damaged by a power cut no longer stops the booth. The file is set aside and the defaults are used.
- Closing the program no longer overwrites changes made to `local.yaml` by hand.
- Wi-Fi networks with a colon in their name can be joined, and so can any network when the system language is not English.
- The on-screen keyboard has all ASCII signs and the Polish letters.
- An error in one button no longer closes the whole program. Uploads, printing and composing no longer freeze the screen.

### Fixed: installer

- It finishes on current Raspberry Pi OS. It used to stop before it set the permissions.
- The service gets the real user and folder, can join Wi-Fi networks, and stops properly with `systemctl stop`.
