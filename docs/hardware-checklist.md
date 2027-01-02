# Checklist before an event

Do this at home, on the day before.

## Program and electronics

- [ ] Name, date and language are right: take one session and read the print
- [ ] The settings ask for your own PIN, not 1234
- [ ] Settings → Designs offers only what suits the event
- [ ] Settings → System says "Fine" for the power supply, and the temperature stays below 80 °C after ten sessions
- [ ] There is enough free space: 1 GB is good for about 120 sessions
- [ ] The lamp lights up for every photo and goes off afterwards
- [ ] The photos are sharp and neither too dark nor too bright at the place where the booth will stand
- [ ] Text on shirts is the right way round, if you want it so (`camera.mirror_still: false`)
- [ ] Every corner of the touch screen reacts

Try what happens when something fails, while you have time:

- [ ] Webcam out: the start screen says "The camera is not connected". Back in: the picture returns within a few seconds.
- [ ] Printer off: a print waits, and the start screen shows a red banner. Printer on: the print comes out.
- [ ] Settings → System → Restart: the booth is back on its start screen without a keyboard

## Printer

- [ ] The print has no white edges, and nothing important is cut off ([test page](printer-setup.md#where-the-picture-sits-on-the-paper))
- [ ] Enough paper and ink for the event, and the number of printed sheets is set back to 0
- [ ] Somebody at the event knows how to load paper, and that the printer stays switched on meanwhile
- [ ] Auto power-off is switched off in the printer's own settings
- [ ] Scissors or a small paper cutter lie next to the booth, for the strips

## Upload, if you use it

- [ ] Settings → Network → Test says that the file has arrived
- [ ] A session arrives as a folder with its photos and `print.jpg`
- [ ] With Wi-Fi off a session still ends with a print, and its photos arrive once Wi-Fi is back
- [ ] The QR code opens the photos on a phone that is not in your own Wi-Fi

## Enclosure

- [ ] The rope is tied to the table and has at most 1 cm of slack; pulled at the top, the booth does not lift its feet
- [ ] The power cord does not move in its clamp when you pull it, and it is taped to the floor
- [ ] Plugs of the lamp and the printer are labelled and sit where they belong
- [ ] The tray slides in and out without touching the frame, and nobody walks into it
- [ ] A sheet runs out into the tunnel on the left and comes back without touching anything
- [ ] The space behind the printer, in the tunnel and 10 cm outside it, is empty
- [ ] The fan blows outwards, and both windows are free for air to get in
- [ ] After an hour of printing it is below 45 °C inside, and no supply is too hot to touch
- [ ] The back board is on, all four knobs are tight, and no drinks stand on top

## When the camera is not found

- `lsusb` has to show the webcam, and `groups` the group `video` for the user of the booth.
- `v4l2-ctl --list-devices` shows its device, and `v4l2-ctl -d /dev/video0 --list-formats-ext` whether it sends MJPEG in the size
  that `camera.still_size` asks for.
- `journalctl -u photobooth | grep -i camera` says what the booth tried.
