# Printer setup (Canon SELPHY / dye-sub)

`scripts/install.sh` installs CUPS and Gutenprint, which has a driver for the CP1300 and other
SELPHY models. Connect the printer by USB and switch it on.

1. Find its address. It starts with `gutenprint53+usb://`:

   ```bash
   sudo lpinfo -v
   ```

2. Add it under the name the booth uses, borderless and with the Postcard size as default:

   ```bash
   sudo lpadmin -p Canon_SELPHY_CP1300 -E \
     -v 'gutenprint53+usb://...' \
     -m gutenprint.5.3://canon-cp1300/expert \
     -o StpBorderless=True -o PageSize=Postcard
   ```

   For another model, look it up with `sudo lpinfo -m | grep -i selphy`.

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
- Leave free space behind the printer: the paper slides out at the back between the colours.
