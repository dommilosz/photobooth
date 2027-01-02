# Checklist before an event

## Electronics and program

- [ ] `lsusb` shows the webcam
- [ ] `ls -l /dev/video*` exists; user is in group `video` (`groups`)
- [ ] `v4l2-ctl --list-devices` and `v4l2-ctl -d /dev/video0 --list-formats-ext` (try video1 if video0 has no formats)
- [ ] App log shows `Camera ready device=...` (config `camera.device: auto` probes all nodes)
- [ ] Preview ≥ 10 FPS at configured `preview_size`
- [ ] Unplugging the camera shows "Waiting for the camera…"; plugging it back in brings the preview back
- [ ] Still capture sharp at 1080p (or camera max)
- [ ] Flash fires on each capture; turns off after it and when the booth stops
- [ ] Templates: slot count matches sidecar
- [ ] Composed sheet.jpg looks correct on review screen; text on it is not mirrored, or you want it so (`camera.mirror_still`)
- [ ] CUPS print borderless on correct paper size
- [ ] Nextcloud upload: a folder per session with N photos + sheet.jpg
- [ ] With Wi-Fi off a session still ends with a print, and its photos arrive once Wi-Fi is back
- [ ] Settings ask for your own PIN, not 1234
- [ ] Touch works on all screens
- [ ] Powered USB hub: camera + printer stable (especially Pi Zero)
- [ ] Enough paper and ink for the event; the paper path behind the printer is free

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
