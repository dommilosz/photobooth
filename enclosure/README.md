# Enclosure

A tabletop box for the whole booth: six boards of 9 mm MDF, covered with wood-look foil and joined from inside by printed
blocks. The screen, the webcam and the lamp look out of the front. The printer stands sideways at the bottom, so that paper
goes in and photos come out on the right. All power supplies and cables are inside, and one 230 V cord leaves the box.

| From the front | Inside, seen from behind |
| --- | --- |
| ![The booth from the front](images/front.jpg) | ![The booth without its back board](images/inside.jpg) |

These are pictures of the model. Nobody has built the version with the printer mounts yet, so **read
[Safety](#safety) and [what was measured](#measured-and-assumed) before you start.**

## Build it

| | |
| --- | --- |
| 1. [Shopping list](shopping-list.md) | electronics, boards, filament, screws, tools |
| 2. [Printed parts](print/README.md) | four plates for a Bambu Lab A1, with settings |
| 3. [Drilling, foil and cable plan](drilling-foil-and-cable-plan.pdf) | 8 pages A4 for the workshop |
| 4. [Assembly](assembly.md) | from the boards to the first print, step by step with pictures |
| 5. [Electronics](../docs/electronics.md) | connections, power, lamp controller |

## Change it

| | |
| --- | --- |
| [fusion/](fusion/README.md) | the original Fusion model, and its six parts as STEP and STL |
| [model/](model/README.md) | source of the model with the printer mounts, all dimensions as named values |
| [photobooth-with-mounts.step](photobooth-with-mounts.step) | the whole booth as solids, for any CAD program |
| [photobooth-with-mounts.glb](photobooth-with-mounts.glb) | the same with colours and cables, for a 3D viewer |
| [boards/](boards) | the six boards with all holes, as STL |
| [tools/](tools/README.md) | scripts that made the plan, the pictures and the converted files |

## How it is arranged

![All parts pulled apart](images/exploded.jpg)

- **The printer faces right.** Its paper tray goes in through a window in the right side, so paper is refilled without opening
  the box. The tray sticks out by about 12 cm.
- **The tunnel on the left is for the paper.** A SELPHY pushes the sheet out at its back between the colours and pulls it in
  again. The tunnel keeps hands away from it. Canon asks for
  [10 cm of free space](https://cam.start.canon/en/P001/manual/html/UG-00_Before_0080.html) there.
- **The printer stands on two rails,** 34 mm above the bottom, and slides in from the back under the hooks of the tray pocket.
  The door for the ink faces the back board, which comes off with four knobs.
- **Power on the left, signals on the right.** The power strip and the supply of the printer are strapped to the left side.
  HDMI and USB run through a comb on the right side, and two reels take up their spare length.
- **The fan at the top of the back board blows out,** and air comes in through the two windows.
- **No screw shows on the front, the sides and the top.** Those holes are blind and carry glued-in M3 inserts.

## Main sizes

| | mm |
| --- | --- |
| Outside, without tray and tunnel | 260 wide, 220 deep, 408 high with the feet |
| Inside | 242 × 200 × 380 |
| Front and back board | 260 × 380 |
| Side boards | 200 × 380 |
| Top and bottom board | 260 × 220 |
| Windows in the sides | 148 × 46, the frame leaves 126 × 39 |
| Canon SELPHY CP1500 | [182.2 × 57.6 × 133.0](https://cam.start.canon/en/P001/manual/html/UG-07_Reference_0070.html) |
| Weight with everything in it | about 7 kg |

## Safety

**Have someone who knows electrical work and furniture or machine building look at the design before you use it with guests.**
The checks below were made on the model. They can miss things, and they do not replace that look.

What can still go wrong:

- **It can tip over.** The booth is tall and narrow. A pull of about 1.5 kg forwards at the top is enough. Tie it to the table
  with the rope through the bottom, every time.
- **There is 230 V in a wooden box.** Use only finished supplies and a finished power strip, clamp the cord, and pull the plug
  out of the wall before you take the back off. Do not leave the booth switched on unattended.
- **It gets warm.** By estimate 5 to 10 °C above the room with the fan, and 16 to 30 °C without. PLA goes soft at about 55 °C.
  Measure the temperature in the box after an hour of printing. If it is above 45 °C, do not go on without more air.
- **The tray sticks out** and can catch someone walking past. Put the right side towards a wall or a corner.

The strength of three parts was calculated for PLA at 45 °C. None of it was tested on a real part:

| Part | Load | Safety factor, 3 was the target |
| --- | --- | --- |
| Corner block | a jerk of 150 N on the rope | 4.6 |
| Tray pocket | lifting the tray with 20 N | 3.5 |
| Rear rail | pressing on the tray with 40 N | 3.8 |

## Measured and assumed

| What | Where the number comes from |
| --- | --- |
| Boards, openings and holes of the front | the Fusion model and photos of the finished front |
| Printer, its supply voltage, free space behind it | Canon's data |
| Width of the tray, 119.5 mm, and the places of the sockets | measured on photos. Try the printed frame before you cut. |
| Supply of the printer, up to 122 × 60 × 31 mm | assumed |
| Power strip, up to 190 × 55 mm | assumed |
| Voltage of the lamp supply | unknown. Read its label. |
| Weight, tipping, temperature, strength | calculated from the model |
