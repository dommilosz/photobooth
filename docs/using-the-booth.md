# Using the booth

What guests see, what you set before an event, and what to do when something stops.

![The screens for guests: start, designs, photo, looks, printing, take your print](images/screens.jpg)

## For guests

1. **START**, then a design. A strip is printed twice on one sheet, so that two people can share it. The other designs fill the
   whole 10 × 15 cm.
2. The booth counts down from 5 before the first photo and from 3 before the others. In the last two seconds an arrow points up
   to the camera, because everybody looks at the screen.
3. After the last photo guests can tap a photo to take it again, choose a look and say how many they want.
4. The screen shows how far the printer is. While it still works, the next guests can already begin.

Nobody has to tidy up. After a minute without a touch the booth asks "Still there?", and 15 seconds later it goes back to the
start. The photos are kept.

![The looks: original, glow, vivid, golden, vintage, sepia, black and white, pop](images/filters.jpg)

## Before an event

Tap the cog at the top right of the start screen and enter the PIN. It is 1234 until you change it, and everybody can read that
here, so choose your own. There is no Save button: every change counts at once.

![The settings](images/settings.jpg)

| Page | What you set there |
| --- | --- |
| **Event** | Name and date for the start screen and the prints, language (English or Polish), PIN. Without a date, prints get the date of the day. |
| **Designs** | Whether guests choose, and from which [designs](templates.md). Three or four that suit the event are easier to choose from than all 14. |
| **Photos** | Seconds of the countdown, looks on or off, mirror image, a test of the lamp |
| **Printer** | State of the printer, number of printed sheets, most sheets per session, a [test page](printer-setup.md#where-the-picture-sits-on-the-paper), cancel all prints, print one of the last eight sheets again |
| **Network** | Address of the booth, Wi-Fi, a test of the [upload](nextcloud-setup.md) |
| **System** | Free space, temperature, power supply, close the booth, restart, shut down |

Press **Reset** next to the number of printed sheets when you change the ink. An ink cassette of Canon's RP-108 set lasts for
[about 54 sheets](https://www.adorama.com/icarp108.html), so you can see when the next change is due.

Switch the booth off with **Shut down** before you pull the plug.

Then go through the [checklist](hardware-checklist.md).

## When the printer stops

The booth tells guests what happened and keeps their print. On the start screen a red banner stays until the printer works again.
Tap it to see what to do.

![Out of paper: what guests see, and what the host sees](images/out-of-paper.jpg)

| The banner says | What to do |
| --- | --- |
| The printer is out of paper | Pull out the cassette, load at most 18 sheets with the glossy side up, push it back in |
| The printer is out of ink | Open the small door on the side of the printer, change the ink cassette |
| The paper cassette is missing | Push it in as far as it goes |
| The paper is stuck | Pull the sheet out gently. If it holds on, switch the printer off and on again |
| The printer is switched off | Switch it on, check its USB cable |
| Paper and ink do not match | Both have to be for postcard size |

Leave the printer switched on while you change paper or ink. It goes on by itself within about 15 seconds, and **Try again** in the
banner makes it try at once. Prints that wait also survive a restart of the booth, for half an hour.

A sheet may come out twice after such a stop. Whether that happens was not tried on a real printer.

## Other things that can happen

| What you see | What to do |
| --- | --- |
| "The camera is not connected" | Check the USB cable of the webcam. The booth goes on by itself. |
| "The memory card is almost full" | Copy the folder `data/sessions` to another computer and delete old photos |
| "Too weak, use the 27 W supply" in Settings → System | The Raspberry Pi does not get enough power: [electronics.md](electronics.md#power-and-heat) |
| "Too hot, the Pi slows down" in Settings → System | Check the fans and the openings of the box |
| The lamp stays dark | Settings → Photos → **Switch on for 2 s**, then the USB cable and the supply of the lamp |
| The program is gone after **Close the booth** | Restart the Raspberry Pi, or `sudo systemctl start photobooth` |
| The screen froze | Wait half a minute. The booth notices and starts again. |

Every photo is also on the memory card: single photos in `data/sessions/`, finished prints in `data/prints/`.
