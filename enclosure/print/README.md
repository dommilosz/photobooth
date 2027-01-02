# Printed parts

35 pieces join the boards and hold the printer, the power supplies and the cables. They fit on four plates of a Bambu Lab
A1 (256 × 256 mm) and take about 770 g of PLA. Any printer with a bed of that size works.

![All printed parts](../images/printed-parts.jpg)

The six parts for the screen, the camera and the Raspberry Pi are separate, in [fusion/stl](../fusion/README.md).

## Plates

| File | Colour | PLA | Time | Contents |
| --- | --- | --- | --- | --- |
| [1-fit-check.3mf](3mf/1-fit-check.3mf) | black | 78 g | 3 h | right frame, corner jig, drill guide, depth stop |
| [2-corner-blocks-and-rails.3mf](3mf/2-corner-blocks-and-rails.3mf) | any | 326 g | 11.5 h | 10 corner blocks, front and rear rail |
| [3-tray-pocket-and-cables.3mf](3mf/3-tray-pocket-and-cables.3mf) | any | 219 g | 8.5 h | tray pocket, 4 strap blocks, 3 cable clips, comb, 2 reels, cord clamp |
| [4-black-parts.3mf](3mf/4-black-parts.3mf) | black | 145 g | 6 h | left frame, paper tunnel, fan grille, 4 knobs |

PrusaSlicer worked out the weights and times, so another slicer and printer will show other times.

**Print plate 1 first and try the frame on your printer and its tray before you cut a window.** The width of the tray was
measured on photos. It should pass through the frame with about 3 mm to spare on each side.

## Settings

PLA, 0.4 mm nozzle, 0.2 mm layers, no supports. The walls and the infill differ from part to part, because the strength
depends on them. The 3MF files carry them as a height range for each part. In Bambu Studio look for it under
**Process > Objects**, below the part, and check it before you print. From the STL files, set them by hand:

| STL | Pieces | Walls | Infill |
| --- | --- | --- | --- |
| 01-right-frame-x1 | 1 | 4 | 40 % |
| 02-corner-drill-jig | 1 | 4 | 25 % |
| 03-drill-guide | 1 | 4 | 25 % |
| 04-depth-stop | 1 | 5 | 60 % |
| 05-corner-block-x10 | 10 | 6 | 60 % |
| 06-front-rail | 1 | 3 | 20 % |
| 07-rear-rail | 1 | 6 | 100 % |
| 08-tray-pocket | 1 | 6 | 40 % |
| 09-strap-block-x4 | 4 | 4 | 40 % |
| 10-cable-clip-x3 | 3 | 4 | 60 % |
| 11-cable-comb | 1 | 4 | 60 % |
| 12-cable-reel-x2 | 2 | 3 | 20 % |
| 13-cord-clamp | 1 | 5 | 60 % |
| 14-paper-tunnel | 1 | 3 | 25 % |
| 15-left-frame | 1 | 4 | 40 % |
| 16-fan-grille | 1 | 3 | 30 % |
| 17-knob-x4 | 4 | 5 | 60 % |

**Keep every part in the position of the file.** The corner blocks, the rails and the pocket are only strong with the
layers running the way they do there.

## Labels

The frames say PHOTOS on the right and KEEP CLEAR on the left. The same two frames with Polish labels are in
[stl/polish-labels](stl/polish-labels).

## Inserts

The holes for the M3 × 5.7 mm inserts are 4.0 mm wide and 6.2 mm deep. Melt them in at about 220 °C, flush with the
surface. If your inserts need another hole, change `insert_d` and `insert_l` in the [model](../model/README.md).

PLA goes soft at about 55 °C. Keep the finished booth out of the sun and out of a hot car, or print the parts in PETG with
the same settings. The strength was only worked out for PLA.
