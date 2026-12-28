# Hardware test checklist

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
