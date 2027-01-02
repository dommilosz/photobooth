# Building the enclosure

From six MDF boards and a set of prints to a booth that is ready to plug in. Left and right always mean the sides as seen
from the front of the booth. All screws are M3 with a socket head, and the names of the prints are the ones from
[print/README.md](print/README.md).

1. [Before you cut](#1-before-you-cut)
2. [The boards](#2-the-boards)
3. [The foil](#3-the-foil)
4. [The front board](#4-the-front-board)
5. [Putting it together](#5-putting-it-together), 24 steps
6. [Cables](#6-cables)
7. [Paper, ink and moving the booth](#7-paper-ink-and-moving-the-booth)

Take the [drilling, foil and cable plan](drilling-foil-and-cable-plan.pdf) to the workshop. It has the same drawings on
eight A4 pages.

**Read the [safety section](README.md#safety) first.** There is 230 V in this box, and it falls over easily until it is
tied down.

## 1. Before you cut

**Print the frame and the jig first.** Plate 1 holds the right frame, the corner jig, the drill guide and the depth stop.
Print the rest once the frame fits the printer.

**Try the frame on the printer.** Put the printer on something 16 mm high, open its front cover and push the tray in. Stand
the frame in front of it on the table. The tray, with a photo on it, must pass through the opening without touching
anything. Also measure the gaps between the tray and the sides of the printer: about 22 mm on the side of the ink door and
about 42 mm on the other. If yours differ by more than 2 mm, move the window by that much, or change `win_y` in the
[model](model/README.md).

**Measure the power supplies and cables.** There is room for

- a printer supply up to 122 × 60 × 31 mm,
- a power strip up to 190 × 55 mm with a cord 6.5 to 8.5 mm thick,
- HDMI up to 7 mm and USB up to 4.5 mm thick,
- a USB-C plug at the printer that is at most 10 mm thick.

If something is bigger, change it in the model before you print the part that holds it.

**Set the depth stop.** Melt an insert into the side of the stop and drive an M3 × 8 screw into it. Push a 4 mm bit to the
bottom of the setting hole in the jig, lower the stop onto the jig and tighten the screw. The bit then goes 7 mm into the
board, tip included. Try it on an offcut: of 9 mm of board, 2 mm are left.

| The jig on the corner of a board | Section through a blind hole |
| --- | --- |
| ![Jig](images/plan-jig.png) | ![Blind hole](images/plan-section.png) |

## 2. The boards

| Board | Size, mm | Holes | Cut-outs |
| --- | --- | --- | --- |
| Front | 260 × 380 | 6 blind, plus those for the electronics | screen and camera, see [section 4](#4-the-front-board) |
| Back | 260 × 380 | 6 through | Ø60, Ø35, notch 12 × 30 |
| Left side | 200 × 380 | 10 blind | window 148 × 46 |
| Right side | 200 × 380 | 11 blind | window 148 × 46 |
| Top | 260 × 220 | 6 blind | |
| Bottom | 260 × 220 | 8 through, 2 through Ø6 | |

Holes without a diameter are 4 mm. Blind holes are drilled from the inside with the depth stop, and nothing may come through
on the outside. Every drawing shows the board from the inside of the box.

- Mark the inside of every board in pencil: which board it is, where its top and its front are.
- Corner holes go through the jig. Put its longer wall along the shorter edge of the board and use the letter given below.
  The other holes go through the drill guide, with its notches on the pencil lines.
- Cut a window like this: a 10 mm hole in every corner, then the jigsaw with a laminate blade. Only a narrow strip is left
  at the back edge, so support it. The edge does not have to be neat, because a frame covers it. Try the frame in it
  straight away.
- Put an offcut under a board that you drill right through.
- Wear safety glasses and an FFP2 mask. MDF dust irritates the lungs.

### Front

<img src="images/plan-front.png" alt="Front board" width="460">

- Corners: jig, letter A, with the depth stop.
- Two holes in the middle: 27 mm from the side edge, 220 mm from the bottom.
- The grey holes and the openings belong to the electronics. If they are already in your board, leave them as they are and
  take the electronics off before you drill.

### Back

<img src="images/plan-back.png" alt="Back board" width="460">

- Corners: jig, letter A, right through, without the depth stop.
- Fan: a circle Ø60 in the middle of the width, centre 325 mm from the bottom, and two holes 39 mm to the left and right of its
  centre.
- Finger hole for the switch of the printer: a circle Ø35, centre 178 mm from the left and 108 mm from the bottom.
- Cord: a notch 12 mm wide and 30 mm high in the bottom edge, centre 44 mm from the left. Smooth its edge, so that it does not
  chafe the cord.

### Left side

<img src="images/plan-left-side.png" alt="Left board" width="440">

- Corners: jig, letter B.
- Window 148 × 46: 41.5 mm from the front edge, 10.5 mm from the back edge, 28.5 mm from the bottom.
- Corner block: 18 mm from the front, 220 mm from the bottom.
- Straps: 64 mm from the front and from the back, 190 and 250 mm from the bottom.
- Cable clip: 19 mm from the front, 110 mm from the bottom.

### Right side

<img src="images/plan-right-side.png" alt="Right board" width="440">

- Corners: jig, letter B.
- Window: same as in the left side.
- Corner block: 18 mm from the front, 220 mm from the bottom.
- Tray pocket: 90 and 140 mm from the front, 83 mm from the bottom.
- Cable reels: 55 mm from the front and from the back, 150 mm from the bottom.
- Cable comb: 59 and 125 mm from the front, 210 mm from the bottom.

### Bottom

<img src="images/plan-bottom.png" alt="Bottom board" width="500">

- Everything right through. Corners: jig, letter C.
- Printer rails: 62 mm from the left and 83 mm from the right edge, 34 mm from the front and 25.5 mm from the back.
- Rope: two holes Ø6, 110 mm from the left and from the right, 60 mm from the back. Smooth their edges with sandpaper.

### Top

<img src="images/plan-top.png" alt="Top board" width="500">

- Corners: jig, letter C, with the depth stop.
- Cable clips: 90 mm from the left and from the right edge, 75 mm from the back.

## 3. The foil

![Cutting the foil](images/plan-foil.png)

| Boards | Pieces | Size, mm |
| --- | --- | --- |
| Front, back | 2 | 300 × 420 |
| Sides | 2 | 240 × 420 |
| Top, bottom | 2 | 300 × 260 |

Drill and cut everything first, then cover. Every piece has 2 cm to spare on each side, to fold inwards. The grain runs
along the roll and stands upright on the front, the sides and the back.

1. Break the edges of the boards with 180 grit paper, vacuum them and prime the MDF, above all at the edges.
2. Peel the backing paper off 10 cm at a time. Smooth the foil with a soft cloth from the middle to the sides. Prick a bubble
   with a pin.
3. Cut the corners of the overlap at 45 degrees and fold the edges to the inside.
4. In the windows, cut the foil crosswise and fold it inwards. Open all covered holes with a knife, on the inside as well.
5. Colour the edges of the circles and of the notch in the back board with a black marker.

The underside of the bottom board does not show, so its edges are enough.

## 4. The front board

If your front board already carries the electronics, it only needs the six new holes from section 2. Otherwise cut and drill it
first:

<img src="images/plan-front-from-a-plain-sheet.png" alt="Front board from a plain sheet" width="560">

| No. | What it holds | From the left | From the bottom | Ø4 mm |
| --- | --- | --- | --- | --- |
| 1, 2 | screen | 31 and 229 | 60.8 | through |
| 3, 4 | screen | 31 and 229 | 151.8 | through |
| 5, 6 | screen | 77 and 183 | 172.8 | through |
| 7 | camera and lamp holder | 130 | 243.7 | through |
| 8, 9 | camera and lamp holder | 85 and 175 | 288.7 | through |
| 10 | camera and lamp holder | 130 | 333.7 | through |
| 11 | Raspberry Pi mount | 52.5 | 288.7 | blind, insert |
| 12 | lamp controller holder | 237.3 | 288.7 | blind, insert |

Cut closely at the bottom edge of the screen opening: the bezel covers it by only 3 mm there. In the Fusion file all of this
sits 10 mm higher. Both fit, but keep to one of them for the openings and all twelve holes.

How the screen, the camera, the lamp, the Raspberry Pi and the lamp controller go onto the board is in
[fusion/README.md](fusion/README.md#putting-them-on-the-front-board). **Set the software up and take a test photo while
everything still lies on the table**, because the cables are easy to reach now.

## 5. Putting it together

Tighten screws in prints only until they stop. PLA gives way before you feel it.

### Step 1. Check that nothing is missing

From plates 2 to 4, and the right frame from plate 1: 10 corner blocks, 2 rails, tray pocket, tunnel, 2 frames, 4 strap
blocks, 3 clips, comb, 2 reels, cord clamp, grille and 4 knobs. The jig, the guide and the depth stop are no longer needed.
Screws and inserts are in the [shopping list](shopping-list.md#screws-and-inserts).

### Step 2. Glue the inserts into the boards

*33 inserts, epoxy, mallet*

Lay the board on a towel, foil side down. Put a drop of epoxy into the hole and press the insert in cold, flush with the
board. Do not use the soldering iron here, because it scorches MDF. Front 6, left side 10, right side 11, top 6, and two more
in the front if it is new. Keep the glue out of the thread and let it harden before you drive a screw.

<img src="images/step-02.jpg" alt="Inserts in the boards" width="860">

### Step 3. Melt inserts into six corner blocks

*8 inserts, soldering iron at about 220 °C*

Light pressure, no hurry, window open. The insert ends up flush with the surface.

- The two bottom front blocks: one insert, in the bottom.
- The two bottom rear blocks: two inserts, in the bottom and in the back.
- The two top rear blocks: one insert, in the back.
- The other four blocks get none.

<img src="images/step-03.jpg" alt="Inserts in the corner blocks" width="660">

### Step 4. Melt inserts into the other prints

*20 inserts*

- Rails: two in the bottom of each, and two more in the side of the post of the rear one.
- Frames: four in each, from inside.
- Grille: two in the ears and four in the posts for the fan.

<img src="images/step-04.jpg" alt="Inserts in the other prints" width="660">

### Step 5. Melt the screws into the knobs

*4 knobs, 4 × M3 × 20*

Heat the head of the screw and press it straight to the bottom of the knob. Let it cool. The picture above shows one.

### Step 6. Screw the blocks to the left side

*5 corner blocks, 5 × M3 × 16*

Each screw goes through a block into the insert in the board. Keep the blocks flush with the edges of the board. Turn them so
that their own inserts face the bottom of the box and the back.

<img src="images/step-06.jpg" alt="Corner blocks on the left side" width="660">

### Step 7. Screw the blocks to the right side

*5 corner blocks, 5 × M3 × 16*

The same again, as a mirror image.

### Step 8. Fit the frame and the tunnel on the left

*Left frame, paper tunnel, 4 × M3 × 8*

Put the frame with the KEEP CLEAR label into the window from outside, and pass the tunnel through it from inside. The four
screws from inside clamp the board between them.

<img src="images/step-08.jpg" alt="Left frame and tunnel" width="660">

### Step 9. Fit the strap blocks and the clip

*4 strap blocks, 1 cable clip, 5 × M3 × 8, the hook-and-loop straps*

Each block sits on one screw, its tunnel level. Leave the clip loose for now. Thread the straps through the blocks now,
because you cannot reach them later.

<img src="images/step-09.jpg" alt="Strap blocks and clip" width="660">

### Step 10. Fit the frame and the pocket on the right

*Right frame, tray pocket, 6 × M3 × 8*

The frame goes in from outside, the pocket from inside with its hooks at the top. Four screws go into the frame and two above
the window into the board.

<img src="images/step-10.jpg" alt="Right frame and tray pocket" width="660">

### Step 11. Fit the comb and the reels

*Cable comb, 2 reels, 2 × M3 × 8, 2 × M3 × 16*

The comb sits on two M3 × 8 screws, its slots towards the middle of the box. Each reel sits on one M3 × 16 screw.

<img src="images/step-11.jpg" alt="Comb and reels" width="660">

### Step 12. Screw the rails to the bottom board

*Front and rear rail, 4 × M3 × 16, 4 washers*

Drive the screws from below. The posts of the rails end up nearer the left side, and the taller one is at the back.

<img src="images/step-12.jpg" alt="Rails on the bottom board" width="660">

### Step 13. Clamp the cord of the power strip to the rail

*Cord clamp, 2 × M3 × 20, cable tie*

**Do it now, on the table, because the hex key does not fit once the box is closed.** The cord runs up from the floor along
the post. Leave 20 cm between the clamp and the strip. Tighten the two screws in turns until the cord no longer slides, but do
not crush its insulation. Put a cable tie on the cord just above the clamp, because PLA relaxes over time. Pull hard to check.

<img src="images/step-13.jpg" alt="Cord clamp" width="660">

### Step 14. Join the sides to the front

*6 × M3 × 16*

Put the electronics back on the front board. Lay it on two books, so that the screen does not touch the table, and stand both
sides on it. Drive six screws from inside, through the blocks.

<img src="images/step-14.jpg" alt="Sides on the front board" width="660">

### Step 15. Fit the bottom together with the feet

*4 rubber feet, 4 × M3 × 20*

The front is still lying on the books. Lower the bottom board onto the bottom edges of the sides until the rails are inside the
box. Drive the screws through the feet into the bottom blocks. Leave the cord loose on the left, at the back.

<img src="images/step-15.jpg" alt="Bottom board and feet" width="660">

### Step 16. Screw on the top from inside

*4 × M3 × 16*

Drive the screws through the top blocks. The board sticks out by 1 mm at the front and at the back, because the MDF is 9 mm and
not 10. Now go round and tighten all the screws, with care.

<img src="images/step-16.jpg" alt="Top board" width="660">

### Step 17. Strap in the power strip and the supplies

Stand the box on its feet. The printer supply goes nearer the front and the power strip nearer the back, sockets towards the
middle. Leave a gap between the supplies, because they get warm, and never wrap anything round them. Keep the plug of the
strip out of the wall socket for now.

<img src="images/step-17.jpg" alt="Power strip and supplies" width="660">

### Step 18. Run the cables

*2 cable clips, 2 × M3 × 8*

Black is 230 V, red is power, yellow the lamp, blue HDMI, green USB. Power runs on the left, HDMI and USB on the right. Only the
power of the Raspberry Pi and the USB cable of the lamp controller run in the clips under the top. [Section 6](#6-cables)
lists every cable.

- Label the 24 V plug of the printer and the plug of the lamp with tape. Mixing them up can burn the lamp controller.
- Press HDMI and USB into the comb and wind the spare length onto the reels.
- Keep the space behind the printer, bottom left, empty for the paper.

<img src="images/step-18.jpg" alt="Cables" width="860">

### Step 19. Connect the printer and slide it in

Open the front cover of the printer. Plug in power and USB first, because you cannot reach the sockets later. Put the printer on
the rails from the back of the box, its front facing right, and slide it under the hooks until it meets the front rail. If it
can move forwards, stick 3 mm felt on the end of the roof of the pocket.

<img src="images/step-19.jpg" alt="Printer on its rails" width="660">

### Step 20. Fit the grille and the fan

*Fan grille, fan, 2 × M3 × 16, 2 washers, 4 × M3 × 20*

The grille goes on the inside of the back board, its posts inwards. The fan goes on the posts with its arrow towards the board,
because it blows outwards. Check the voltage before you connect it: [docs/electronics.md](../docs/electronics.md#fan).

<img src="images/step-20.jpg" alt="Grille and fan" width="660">

### Step 21. Put the back on, finger-tight

*Back board, 4 knobs*

Turn on the switch of the power strip before you close the back. The cord enters the notch from below, so nothing has to be
unplugged. The printer is switched on with a finger through the round hole.

**From now on pull the plug out of the wall before you take the back off.** Do not tilt the booth without its back, because the
printer slides out.

<img src="images/step-21.jpg" alt="Back board" width="660">

### Step 22. Load paper into the tray

Open the outer cover of the tray, then the inner one. If there is an adapter for the small L size inside, take it out. Put in
[at most 18 sheets, glossy side up](https://cam.start.canon/en/P001/manual/html/UG-01_Preparations_0030.html), and close the
inner cover until it clicks. The outer cover stays open.

<img src="images/step-22.jpg" alt="Paper in the tray" width="660">

### Step 23. Push the tray in and print a test

Push the tray through the window on the right as far as it goes, about 2 cm into the printer. While it prints, the sheet slides
out on the left a few times and goes back in. Do not touch it. The finished photo comes out onto the tray.

Keep about 25 cm free on the right, and 10 cm on the left and at the back. Turn off auto power-off in the settings of the
printer.

<img src="images/step-23.jpg" alt="Tray in the printer" width="660">

### Step 24. Tie the booth to the table

Place it so that the tray does not stick out beyond the table. Pass the rope through the two holes in the bottom and tie it to
a table leg or a crossbar, with no more than 1 cm of slack. Tape the power cord to the floor. Never put drinks on the booth.

<img src="images/step-24.jpg" alt="Rope through the bottom" width="660">

Then go through the [checklist before an event](../docs/hardware-checklist.md).

## 6. Cables

![Cable plan](images/plan-cables.png)

| Cable | Route in the box | Best length | Where the spare goes |
| --- | --- | --- | --- |
| 230 V of the strip | notch in the back, clamp on the rail, power strip | as it is | outside; leave 20 cm inside, after the clamp |
| 24 V printer | clip on the left side | as it is | coiled and strapped next to the strip, never behind the printer |
| 5 V Raspberry Pi | clips under the top | as it is | the same |
| HDMI | comb, rear reel, screen | 0.5 to 1 m | on the reel: 2 turns under the hooks take 0.4 m, 4 turns at most |
| Webcam USB | comb, front reel, camera | as it is | on the reel: 0.8 m under the hooks, about 2.7 m at most |
| Screen USB | comb | 0.5 m | |
| Lamp controller USB | comb, then the clips under the top | 0.5 m | |
| Printer USB | comb, along the right side to the printer | 0.5 m | flat angled USB-C plug: there are only 11 mm beside it |
| Lamp supply | straight to the lamp controller | as it is | |

What each cable connects is in [docs/electronics.md](../docs/electronics.md).

## 7. Paper, ink and moving the booth

![How the paper runs](images/plan-paper.png)

**Paper.** Pull the tray out with the printer still on, add sheets and push it back in. Take finished photos away as you go: the
tray holds 18 at most.

**Ink.** One cassette lasts for about 54 photos. It is changed from behind: pull the plug out of the wall, undo the four knobs,
take the back board off and open the door on the side of the printer. Start a bigger party with a fresh cassette.

**Moving.** Pull the plug, untie the rope, take the tray out and carry the booth from below. Do not leave it in a hot car,
because PLA goes soft at about 55 °C.
