# Lamp controller program

[main.py](main.py) turns a Raspberry Pi Pico into the lamp switch that the booth talks to over USB. The
circuit around it is in [docs/electronics.md](../../docs/electronics.md#a-simple-replacement).

**This is a reference version.** The program on the author's own controller is not in this repository. This one
was written from the commands that the booth sends, so it replaces that program but may differ from it in
details.

## Save the original first

If your Pico already runs a lamp program, copy it before you overwrite it. Its name in `/dev/serial/by-id/` tells
what it is. If the name contains `MicroPython`, the program is a readable file:

```bash
pip install --user mpremote
mpremote ls                              # the files on the Pico
mpremote cp :main.py original_main.py
```

Otherwise it is a compiled program. Hold the BOOTSEL button while you plug the Pico in, and save its whole memory
with [picotool](https://manpages.debian.org/testing/picotool/picotool-save.1.en.html):

```bash
sudo apt install picotool                # packaged from Debian 13 (trixie) on
sudo picotool save --all original.uf2
```

The `.uf2` file can be copied back onto a Pico of the same kind. Either file would be the right thing to add to this
folder.

## Put this program on a Pico

1. Download the [MicroPython file for the Pico](https://micropython.org/download/RPI_PICO/). A Pico W or Pico 2
   needs its own file from the same site.
2. Hold BOOTSEL while you plug the Pico in. It appears as a drive called `RPI-RP2`. Copy the `.uf2` file onto it
   and the Pico restarts ([Raspberry Pi's guide](https://www.raspberrypi.com/documentation/microcontrollers/micropython.html)).
3. Open `main.py` and set the constants at the top for your board:

   | Constant | Meaning |
   | --- | --- |
   | `LAMP_PIN` | Number of the GPIO that drives the transistor. GP15, for example, is `15`. |
   | `ACTIVE_HIGH` | `True` when a high pin lights the lamp, `False` when a low one does |
   | `PWM_HZ` | Dimming frequency below 100 % |
   | `MAX_ON_MS` | The lamp switches itself off after this time. Keep it longer than `flash.safety_ms` of the booth. |

   On a board that you did not build yourself, find the pin on the board first. A wrong guess can leave the lamp
   on all the time.
4. Copy the program and restart the Pico:

   ```bash
   mpremote cp main.py :
   mpremote reset
   ```

## Try it

On the Raspberry Pi of the booth, with the booth program stopped (`sudo systemctl stop photobooth`):

```bash
ls -l /dev/serial/by-id/                      # usb-MicroPython_Board_in_FS_mode_...-if00
LAMP=/dev/serial/by-id/usb-MicroPython_Board_in_FS_mode_XXXXXXXXXXXXXXXX-if00
echo 'D 30' > "$LAMP"                         # lamp on at 30 %
echo 'D 0' > "$LAMP"                          # lamp off
```

Then put that name into `flash.serial_port`, as in
[config/local.example.yaml](../../config/local.example.yaml), and tap **Settings → Photos → Switch on for 2 s**.

## Commands

One command per line, ending with `\n`. The program never answers.

| Line | Effect |
| --- | --- |
| `D 100` | on at full power, without PWM flicker |
| `D 40` | on at 40 % |
| `D 0` | off |

Anything else is ignored, and values outside 0 to 100 are cut to that range. The booth sends `D 0` when it starts,
`D <flash.power>` before each photo and `D 0` right after it.

## What was checked

- [tests/test_lamp_firmware.py](../../tests/test_lamp_firmware.py) runs the program with the bytes that the booth
  really sends.
- It also ran in MicroPython 1.22 on a computer, with a simulated pin: on, off, dimmed, rubbish on the line and the
  automatic switch-off.
- It has not run on a Pico with a real lamp.
