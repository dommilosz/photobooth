# Printer setup (Canon SELPHY, USB)

`scripts/install.sh` installs CUPS and the Gutenprint driver from Raspberry Pi OS. That driver knows the
SELPHY models up to the CP1300. **A CP1500 needs a newer one**, which this script builds:

```bash
cd /opt/photobooth
./scripts/install-gutenprint.sh
```

It downloads Gutenprint 5.3.5, checks it, compiles it and puts it in the place of the package. It also
tells `ipp-usb` to leave the printer alone, because otherwise that service keeps the USB port to itself.
You can run both install scripts again later, in any order. If your CP1500 already prints with another driver, keep what
you have.

Then connect the printer by USB and switch it on.

1. Find its address. It starts with `gutenprint53+usb://`:

   ```bash
   sudo lpinfo -v
   ```

2. Add it under the name the booth uses, borderless and with the Postcard size as default. For a CP1500:

   ```bash
   sudo lpadmin -p Canon_SELPHY_CP1300 -E \
     -v 'gutenprint53+usb://...' \
     -m gutenprint.5.3://canon-cp1500/expert \
     -o StpBorderless=True -o PageSize=Postcard
   ```

   The name of the queue is only a name: the booth's default setting still says CP1300. For another model,
   change the line with `-m`. `sudo lpinfo -m | grep -i selphy` lists them all.

3. Print a test page (this uses one sheet):

   ```bash
   lp -d Canon_SELPHY_CP1300 -o media=Postcard -o fit-to-page assets/random-person.jpeg
   ```

4. If the queue has another name, put it in `config/local.yaml`:

   ```yaml
   print:
     cups_queue: My_Printer
   ```

The CUPS web page works too, but only on the Pi itself. From another computer, open a tunnel with
`ssh -L 6310:localhost:631 pi@<pi-ip>` and go to <http://localhost:6310>.

## Good to know

- The booth sends one sheet at a time, because a SELPHY can freeze when it gets a job while printing.
- "Print failed": see `lpstat -t` and `journalctl -u photobooth`. After a paper or ink problem CUPS
  may leave the queue disabled; `sudo cupsenable Canon_SELPHY_CP1300` turns it on again.
- If one sheet prints as **2 pages**, the template's `cups_media` is wrong. It has to be `Postcard`,
  not `w192h288`.
- Leave free space behind the printer: the paper slides out at the back between the colours. Canon asks
  for 10 cm. In the [wooden enclosure](../enclosure/README.md) the back of the printer faces left.
- Paper goes into the tray, glossy side up, 18 sheets at most. Turn off auto power-off in the printer's
  own settings.

## What was checked

The driver was built with the script on Ubuntu 24.04, not on a Raspberry Pi, and two sheets went through a
CP1500 queue with the booth's own print code. The output went to a file, not to a printer. So check the
first real print: the colours, the borders, and that a second print waits for the first one.
