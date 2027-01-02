# Build a booth from scratch

The order that saves the most trouble: check what is missing, make the electronics work on the table, and only then close them
in the box.

![The booth, model](../enclosure/images/front.jpg)

## What this repository has, and what it does not

| Part of the booth | In the repository | Missing |
| --- | --- | --- |
| Program on the Raspberry Pi | all of it, with installer, tests and [14 print designs](templates.md) | the design `strip_3_hb` of the author's booth; any of the others does its job |
| Settings | defaults and an [example](../config/local.example.yaml) | the settings of the author's booth: link to the cloud, PIN, lamp port |
| Printer driver | [installer](printer-setup.md) for the SELPHY CP1500 | |
| Lamp controller | a [replacement circuit](electronics.md#a-simple-replacement) and a [reference program](../firmware/lamp-controller/README.md) | schematic, board files, values and program of the original |
| Front board | the [Fusion model](../enclosure/fusion/README.md), its six parts as STEP and STL | the original screws and print settings; the listed ones are worked out from the model |
| Rest of the enclosure | [model, print files, plan and instructions](../enclosure/README.md) | |
| Screen, webcam, lamp | what each has to fit | exact models, voltage of the lamp |

Not everything was tried for real. The program passes its tests without hardware, the new driver printed to a file, and the
enclosure with the printer mounts exists only as a model.

## 1. Buy and print

1. Go through the [shopping list](../enclosure/shopping-list.md).
2. Print [plate 1](../enclosure/print/README.md) and try its frame on the printer.
3. Print the other three plates and the [six parts for the front board](../enclosure/fusion/README.md).

## 2. Set up the Raspberry Pi

1. Write **Raspberry Pi OS Lite (64-bit)** to the card with
   [Raspberry Pi Imager](https://www.raspberrypi.com/documentation/computers/imager.html). In its customisation step set a user
   name, a password, your Wi-Fi and SSH. The scripts were written for Debian 12 (bookworm) and 13 (trixie).
2. Press the cooler onto the Raspberry Pi 5 and plug it into the fan socket. Connect the screen, the webcam, the lamp controller
   and the printer as in [electronics.md](electronics.md#connections), all of it loose on the table.
3. Sign in over SSH and install the booth:

   ```bash
   sudo apt update && sudo apt install -y git
   sudo git clone https://github.com/dommilosz/photobooth /opt/photobooth
   cd /opt/photobooth
   ./scripts/install.sh
   ./scripts/install-gutenprint.sh      # only for a SELPHY CP1500
   ```

   Until this branch is merged into `master`, clone it by its name:
   `sudo git clone -b claude/full-photobooth-project https://github.com/dommilosz/photobooth /opt/photobooth`

4. Add the printer as in [printer-setup.md](printer-setup.md).
5. Put [the program on the Pico](../firmware/lamp-controller/README.md) if yours has none.
6. Make your settings:

   ```bash
   cp config/local.example.yaml config/local.yaml
   nano config/local.yaml               # lamp port, PIN; the rest is easier on the screen
   ```

7. Restart the Pi once (`sudo reboot`), then start the booth:

   ```bash
   sudo systemctl enable --now photobooth
   journalctl -u photobooth -f
   ```

8. Tap the cog on its start screen. Set the name of the event, the language and your PIN, test the lamp and print the
   [test page](printer-setup.md#where-the-picture-sits-on-the-paper).

## 3. Build the box

1. Cut, drill and cover the boards with the [plan](../enclosure/drilling-foil-and-cable-plan.pdf).
2. Put the electronics on the front board:
   [fusion/README.md](../enclosure/fusion/README.md#putting-them-on-the-front-board).
3. Follow [assembly.md](../enclosure/assembly.md), 24 steps.

## 4. Before the first guests

1. Read [using-the-booth.md](using-the-booth.md): what guests see, the settings, and what to do when the printer stops.
2. Set up the upload if you want it: [nextcloud-setup.md](nextcloud-setup.md).
3. Make a design of your own if you like: [templates.md](templates.md).
4. Have someone who knows electrical work look at the finished booth. The [safety section](../enclosure/README.md#safety) says what
   to look at.
5. Go through the [checklist](hardware-checklist.md).
