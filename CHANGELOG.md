# Changelog

## Unreleased

Nothing here has run on the real booth yet: the program was tested without a camera, lamp, printer or Raspberry Pi.

### Added

- The whole enclosure: the original Fusion model, a model with mounts for the printer, supplies and cables, print files, a
  drilling plan and instructions ([enclosure/](enclosure/README.md)).
- Guides for building a booth [from scratch](docs/build-from-scratch.md) and for its [electronics](docs/electronics.md).
- A reference program and a simple circuit for the lamp controller ([firmware/lamp-controller](firmware/lamp-controller/README.md)).
- A script that installs the driver for the Canon SELPHY CP1500, which the packages of Raspberry Pi OS do not know.
- `camera.mirror_still`: photos can be saved unmirrored while the preview stays a mirror.
- `print.busy_timeout_sec`, and [example settings](config/local.example.yaml) for a booth with this hardware.
- Tests that need no hardware, run with `pytest`.

### Fixed: photos and camera

- A missing camera no longer brings up a fake test picture. The start screen asks to check the cable, and the booth carries on by
  itself once the camera is back.
- A photo that fails is taken once more. After a second failure the session ends, and Print cannot repeat the photos of the
  guests before.
- The timer after a print no longer interrupts the next session.
- Photos are taken even when the lamp is unplugged. The lamp works again after replugging, and it goes off by itself if a photo
  hangs.

### Fixed: printing and templates

- The next sheet waits until the printer has finished the one before. A SELPHY can freeze on a job that arrives while it prints.
- An edited template no longer prints with its old design.
- `<rect>` markers in SVG templates work like `<path>` ones.
- One unreadable template no longer stops the program, and an unknown layout falls back to a working one.
- The default layout exists now. A fresh copy used to point at a template that is not in the repository, so it could not take a
  single photo.

### Fixed: upload

- An upload without a network no longer stops the whole program. Every file is queued on the card first, and sent every 5 minutes
  until the server has it.
- A second session no longer overwrites the photos of the first on shares that allow editing.
- Event names with Polish letters no longer break the upload.

### Fixed: settings and system

- `settings_pin` was ignored. Settings and the layout picker now ask for it.
- A `local.yaml` damaged by a power cut no longer stops the booth. The file is set aside and the defaults are used.
- Closing the program no longer overwrites changes made to `local.yaml` by hand.
- Wi-Fi networks with a colon in their name can be joined, and so can any network when the system language is not English.
- The on-screen keyboard has all ASCII signs and the Polish letters.
- An error in one button no longer closes the whole program. Uploads, printing and composing no longer freeze the screen.

### Fixed: installer

- It finishes on current Raspberry Pi OS. It used to stop before it set the permissions.
- The service gets the real user and folder, can join Wi-Fi networks, and stops properly with `systemctl stop`.
- Templates that you changed are kept when it runs again.
