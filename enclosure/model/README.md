# Source of the model with the mounts

These text files are the whole model: every board, print, bought part and screw, how they fit together, the building steps and
the strength tests. They are written in the format of **3D Builds**, an artifact type in [Claude](https://claude.ai). To work
on the model there, give Claude this folder and ask for a 3D Build made from these files.

Without Claude, use [photobooth-with-mounts.step](../photobooth-with-mounts.step) in any CAD program, or the finished
[STL and 3MF files](../print/README.md).

## Where to find what

| Files | What they hold |
| --- | --- |
| `base.part.txt` | the bottom board and **all shared dimensions**: boards, printer, windows, hole sizes |
| `board_*.part.txt` | the other five boards |
| `block`, `rail_a`, `rail_b`, `pocket`, `tunnel`, `trim`, `trim_left` | corner block, front and rear rail, tray pocket, paper tunnel, right and left frame |
| `strap_block`, `clip`, `comb`, `reel`, `cable_clamp`, `vent`, `knob` | everything for cables and supplies, the fan grille, the knob |
| `jig`, `guide`, `stop` | the drilling aids |
| `printer`, `paper_tray`, `screen`, `camera`, `pi_box`, `lamp_board`, `strip`, `fan` and others | stand-ins for bought parts |
| `main.asm.txt`, `corner*.asm.txt`, `edge.asm.txt` | how everything is put together |
| `build_it.tab.txt` | building steps and shopping list |
| `try_it.tab.txt` | the moving model: paper, ink, tipping over |
| `*.test.txt`, `*.stress.txt` | the three strength tests and their results |

## Dimensions you may want to change

| Value | In | Now |
| --- | --- | --- |
| `mdf` | `base.part.txt` | 9 mm boards |
| `mdf_d`, `blind` | `base.part.txt` | holes in the boards: 4 mm wide, 6 mm deep without the tip |
| `insert_d`, `insert_l` | `base.part.txt` | holes for inserts in the prints: 4 mm wide, 6.2 mm deep |
| `printer_w`, `printer_d`, `printer_h` | `base.part.txt` | Canon SELPHY CP1500 |
| `win_y` | `base.part.txt` | centre of both windows, 10 mm from the centre of the printer |
| `win_w`, `win_h` | `base.part.txt` | windows in the side boards, 148 × 46 mm |
| `drop` | `board_front.part.txt` | how much lower the electronics sit than in the Fusion model, 10 mm |

After a change, export the boards again and run the [plan scripts](../tools/README.md), because the drilling plan is drawn from
the board files.
