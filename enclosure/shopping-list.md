# Shopping list

Everything for one booth, from the Raspberry Pi to the last screw. Lines marked **front** are only for the parts on the
front board. Skip them if your front board is already finished.

The exact models of the screen, the webcam, the lamp and its supply are not recorded. The tables say what each of them has
to fit.

## Electronics

| Pieces | Part | What matters |
| --- | --- | --- |
| 1 | Raspberry Pi 5 | Any memory size. The program needs less than 400 MB. |
| 1 | [Raspberry Pi Active Cooler](https://www.raspberrypi.com/products/active-cooler/) | Or another cooler up to 15 mm high with a fan, see [docs/electronics.md](../docs/electronics.md#power-and-heat) |
| 1 | microSD card, 16 GB or more | The booth keeps every photo and print on it |
| 1 | [Raspberry Pi 27 W USB-C supply](https://www.raspberrypi.com/products/27w-power-supply/), 5.1 V 5 A | A 3 A supply is too weak for the screen and the webcam. It is at most [53 × 53 × 37 mm](https://datasheets.raspberrypi.com/power-supply/27w-usb-c-power-supply-product-brief.pdf) without its plug and fits on an outer socket of the power strip. |
| 1 | [RTC battery](https://www.raspberrypi.com/products/rtc-battery/) for the Raspberry Pi 5 | Optional. Keeps the date right at places without Wi-Fi. |
| 1 | 7-inch HDMI screen, 1024 × 600, USB touch | Screw holes 157 × 114 mm apart, outline below 180 × 128 mm |
| 1 | USB webcam, MJPEG, 1920 × 1080 | At most 41.5 mm wide where it goes into its holder |
| 1 | LED lamp, a disc up to Ø93 mm or pieces of LED strip, with its DC supply | At most 24 V. Needs room for the camera in the middle. |
| 1 | Raspberry Pi Pico with a transistor switch | See [docs/electronics.md](../docs/electronics.md#lamp-controller) |
| 1 | Canon SELPHY CP1500 | With its postcard tray and its own supply, CA-CP300 B |
| 1 | Canon RP-108 | 108 sheets, 100 × 148 mm, and [two ink cassettes](https://www.adorama.com/icarp108.html), about 54 prints each |
| 1 | Power strip, 3 sockets, with a switch and overcurrent protection | At most 190 × 55 mm, cord 6.5 to 8.5 mm thick |
| 1 | Fan 60 × 60 × 15 mm | 12 V if the lamp supply is 12 V, see [docs/electronics.md](../docs/electronics.md#fan) |

## Cables

| Pieces | Cable | What matters |
| --- | --- | --- |
| 1 | micro-HDMI to HDMI, 0.5 to 1 m | At most 7 mm thick |
| 1 | USB-A to the USB socket of the screen, 0.5 m | At most 4.5 mm thick, like all USB cables here |
| 1 | USB-A to micro-USB, 0.5 m | For the Pico |
| 1 | USB-A to USB-C, angled plug, up to 1 m | For the printer. The plug must be no thicker than 10 mm. |
| 1 | DC splitter | Only if the fan runs on the lamp supply |

## Boards and finish

| Pieces | Part | What matters |
| --- | --- | --- |
| 2 | MDF 9 mm, 260 × 380 mm | front and back |
| 2 | MDF 9 mm, 200 × 380 mm | sides |
| 2 | MDF 9 mm, 260 × 220 mm | top and bottom |
| 1 | Self-adhesive foil, 2 m × 67.5 cm | The booth has Vénilia 56180 Peartree Medium. 1.1 m of the roll is used. |
| 1 | Acrylic primer or varnish for MDF | Without it the foil peels off |
| 1 | Two-part epoxy glue | For the inserts in the boards |
| 1 | Black marker | For cut edges that stay visible |

All six boards fit on a sheet of 800 × 800 mm. Lay them in two rows, each 720 mm wide plus the saw cuts and 380 mm high: front, back and one
side in the first row, the other side, the top and the bottom in the second.

## Filament

| PLA | Amount | For |
| --- | --- | --- |
| Black | 230 g | frames, tunnel, grille, knobs, drilling aids |
| Any colour | 550 g | everything inside |
| **front**, black | 200 g | screen bezel and back plate, mounts of the Raspberry Pi and the lamp controller |
| **front**, white | 40 g | camera and lamp holder, lamp plate |

## Screws and inserts

All screws are M3 socket head cap screws, unless stated otherwise.

| Pieces | Part | For |
| --- | --- | --- |
| 64 | Brass inserts M3 × 5.7 mm, for a 4.0 mm hole | 35 in the boards, 29 in the prints. 62 are enough if your front board already has its two. |
| 20 | M3 × 8 | frames, strap blocks, clips, comb, depth stop |
| 28 | M3 × 16 | corner blocks, rails, reels, grille |
| 14 | M3 × 20 | feet, cord clamp, knobs, fan |
| 6 | Washers M3, Ø9 | rails, grille |
| 4 | Rubber feet Ø20 × 10 mm with a hole for the screw | |
| 14, **front** | Brass inserts M3, 3 mm long, for a 4 mm hole | bezel 9, camera holder 5 |
| 4, **front** | Brass inserts M2.5, at most 5.5 mm long, for a 4 mm hole | Raspberry Pi |
| 4, **front** | M2.5 × 6 | Raspberry Pi |
| 4, **front** | M3 × 5 | screen |
| 2, **front** | M3 × 6 | Raspberry Pi mount, camera |
| 1, **front** | M3 × 8 | lamp controller holder |
| 2, **front** | M3 × 12 | camera holder |
| 6, **front** | M3 × 14 | screen back plate 5, Raspberry Pi mount 1 |
| 1, **front** | M3 × 16 | lamp controller holder |

Buy a few spare inserts. One that goes in crooked cannot be saved.

## Small things

| Pieces | Part | For |
| --- | --- | --- |
| 2 + 2 | Hook-and-loop strap 20 mm wide, 260 and 270 mm long | 260 mm: power strip, 270 mm: printer supply |
| a few | Hook-and-loop cable straps, 10 mm | spare length of the power leads |
| 1 | Cable tie, 3.6 mm | on the power strip cord, above the clamp |
| 1 | Self-adhesive felt, 3 mm | play between the printer and its pocket |
| 2 m | Polyester rope, 4 to 5 mm | ties the booth to the table |

## Tools

- Bambu Lab A1, or another printer with a bed of 256 × 256 mm
- Soldering iron with a tip for M3 inserts
- Long 2.5 mm ball-end hex key
- Drill with 4, 6 and 10 mm bits
- Jigsaw with a fine blade
- 60 and 35 mm hole saws, or just the jigsaw
- Two clamps, ruler, pencil
- Craft knife and a soft cloth
- 180 grit sandpaper
- Safety glasses and an FFP2 dust mask, because MDF dust irritates the lungs
