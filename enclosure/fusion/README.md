# Fusion model and its six printed parts

[PhotoBooth2.f3z](PhotoBooth2.f3z) is the original Fusion archive of the booth: six boards, the printed parts that hold
the electronics on the front board, and a block in place of the printer. Open it in Fusion with **File > Open**.

For everyone without Fusion the same parts are here as plain files:

| File | What it holds |
| --- | --- |
| [step/](step) | the six printed parts as solids, in their places in the booth |
| [stl/](stl) | the same six parts, laid down for printing |
| `photobooth-fusion.step`, `photobooth-fusion.glb` | the whole model: six parts, six boards, the printer block |

They were made with [f3z_to_step.py](../tools/fusion/f3z_to_step.py), which copies the finished solids but not the
sketches and the history. To change a dimension, use the archive in Fusion or edit the STEP file in another CAD program.

![The six printed parts](../images/fusion-parts.jpg)

## Differences from the real boards

- The model draws the boards 10 mm thick. The real ones are 9 mm, so the top and the bottom stick out by 1 mm at the
  front and at the back.
- In the model, the openings and holes of the front board sit 10 mm higher than on the finished booth. Both fit the
  mounts. The [plan](../drilling-foil-and-cable-plan.pdf) has them where they are on the booth.
- The archive also holds an older camera holder. The one here is the version that is placed in the assembly.
- The printer and its mounts are not in this model. They are in [photobooth-with-mounts.step](../photobooth-with-mounts.step).

## The parts

Print them in PLA, in the position of the STL files. How the originals were printed is not recorded; 3 walls, 20 % infill
and 0.2 mm layers give the weights below, about 240 g in total. None needs supports, but the lid of the box on the
screen back plate is a long bridge. Switch supports on for that part if your printer lets bridges sag.

| Part | Size, mm | PLA | What it does |
| --- | --- | --- | --- |
| screen-bezel | 206 × 141 × 8 | 50 g | Outside. Frames the screen, which is screwed to its back. The raised rim goes into the opening. |
| screen-back-plate | 210 × 151 × 18 | 81 g | Inside. Covers the screen, with a box for its sockets. |
| camera-and-lamp-holder | Ø100 × 36 | 31 g | Outside. Print it in white: its front is only 1 mm thick and spreads the light of the lamp. |
| lamp-plate | Ø93 × 3.5 | 6 g | Carries the LEDs, inside the holder |
| lamp-controller-holder | 78 × 75 × 10 | 15 g | Inside. The controller board slides in from below. |
| raspberry-pi-mount | 50 × 87 × 68 | 56 g | Inside. Holds the Raspberry Pi upright, USB ports down, with a place for a 30 mm fan. Made for a Pi 4; a [Pi 5 with its Active Cooler](#raspberry-pi-5) fits by the numbers. |

## Putting them on the front board

![How the parts go onto the front board](../images/front-assembly.jpg)

The openings and holes of the board are on page 8 of the [plan](../drilling-foil-and-cable-plan.pdf). The hole numbers
below are the ones from that page.

**The screws are worked out from the geometry of the parts and 9 mm boards.** The original ones are not recorded, so try
each screw by hand first: it must not reach the bottom of the hole. The prints need short inserts, 3 mm long, for a 4 mm
hole. The 5.7 mm inserts of the rest of the enclosure are too long for them.

| Joint | Holes in the board | Inserts | Screws |
| --- | --- | --- | --- |
| Screen to the bezel, 157 × 114 mm apart | none | 4 short M3 in the bezel | 4 × M3 × 5 |
| Back plate, board, bezel | five of 1 to 6 | 5 short M3 in the bezel | 5 × M3 × 14, from inside |
| Camera and lamp holder, board | 7 and 10 | 2 short M3 in the holder | 2 × M3 × 12, from inside |
| Lamp controller holder, board, camera holder | 9 | 1 short M3 in the camera holder | 1 × M3 × 16, from inside |
| Raspberry Pi mount, board, camera holder | 8 | 1 short M3 in the camera holder | 1 × M3 × 14, from inside |
| Lamp controller holder, second ear | 12, blind | M3 × 5.7, glued into the board | 1 × M3 × 8 |
| Raspberry Pi mount, second hole | 11, blind | M3 × 5.7, glued into the board | 1 × M3 × 6 |
| Raspberry Pi to its mount, 58 × 49 mm apart | none | 4 × M2.5 for a 4 mm hole, at most 5.5 mm long | 4 × M2.5 × 6 |

1. Melt the inserts into the prints. Glue the two for holes 11 and 12 into the board, on a drop of epoxy.
2. Screw the screen to the back of the bezel. Turn it so that its sockets end up behind the box of the back plate, on the
   side of the Raspberry Pi.
3. Put the bezel into the opening from outside and the back plate on from inside. Drive the five screws. The plate has no
   hole in the corner next to its box, so one hole of the board stays empty.
4. Fix the LEDs to the front of the lamp plate and lead their wires back through its two 4 mm holes. Lay the plate into
   the round recess of the camera holder. It needs no screws, because the board closes it in.
5. Put the camera into its box, with the lens in the 21 mm hole. The hole in the side wall is for an insert and a screw
   that keeps the camera in place.
6. Put the holder into the camera opening from outside. Drive the screws in holes 7 and 10, then those in holes 9 and 8
   with the lamp controller holder and the Raspberry Pi mount under them. The last two go into holes 12 and 11.
7. Screw the Raspberry Pi into its mount, USB ports down. The holes in the opposite wall are there for the screwdriver.
   Slide the lamp controller into its rails from below.

## Raspberry Pi 5

The mount was drawn for a Raspberry Pi 4. A [Pi 5](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-product-brief.pdf) has the
same size and the same four holes, and only its USB and Ethernet sockets changed places. Measured in `stl/raspberry-pi-mount.stl`:

- The screw pads are 58 × 49 mm apart, as on the Pi 5.
- There are 18.4 mm between the board and the wall over its parts. The
  [Active Cooler](https://datasheets.raspberrypi.com/cooling/raspberry-pi-active-cooler-mechanical-drawing.pdf) is 13.7 mm high, which
  leaves about 4.7 mm for its air. The round opening in that wall is over the processor. Leave it free.
- The opening at the side is 49 mm long and covers USB-C and both micro-HDMI sockets. The end with the USB sockets is open.

Put the cooler on before the board goes into the mount, and plug its cable into the socket next to the USB ports. Nobody has tried
this with real parts yet.
