# Printer setup (Canon SELPHY, USB)

## Install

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

3. If the queue has another name, put it in `config/local.yaml`:

   ```yaml
   print:
     cups_queue: My_Printer
   ```

4. Start the booth and print its test page: **Settings → Printer → Print a test page**.

Paper goes into the cassette with the glossy side up, [18 sheets at most](https://cam.start.canon/en/P001/manual/html/UG-01_Preparations_0030.html).
Turn off auto power-off in the printer's own settings. Leave free space behind the printer, because the paper slides out at the
back between the colours. Canon asks for 10 cm. In the [wooden enclosure](../enclosure/README.md) the back of the printer faces
left.

The CUPS web page works too, but only on the Pi itself. From another computer, open a tunnel with
`ssh -L 6310:localhost:631 pi@<pi-ip>` and go to <http://localhost:6310>.

## Where the picture sits on the paper

A SELPHY prints borderless by drawing a little more than the paper holds. How much it cuts off on each side differs from printer
to printer. The test page measures it:

![The test page with a ruler at each edge](images/test-page.png)

1. Read the number at each edge of the paper. It says how many millimetres of the design were cut off there. A negative number
   means that nothing was lost, and that the paper shows this much of the filling around the design.
2. Move the print with **Move the print right** and **Move the print down**, by the amounts from the two formulas on the page.
3. Print the test page again. The numbers at opposite edges should now be about the same.

White stripes at the edges mean that the queue does not print borderless: see `StpBorderless=True` above.

The booth sends 1248 × 1872 dots, the page of the driver for this paper. Should your model use another size, CUPS scales the
picture, and you can change `print.page_px` in `config/local.yaml`.

## Out of paper, out of ink, switched off

CUPS stops the queue whenever a SELPHY reports a problem, and it stays stopped until somebody starts it again. The booth does
that. It shows what is wrong, keeps every print in `data/print_queue.json`, and tries again every 12 seconds until the sheet
comes out. What guests and hosts see is in [using-the-booth.md](using-the-booth.md#when-the-printer-stops).

Two things make this work, and `scripts/install.sh` sets up both:

- The user of the booth is in the group `lpadmin`, which may start a queue without a password.
- `/etc/cups/cups-files.conf` has the line `SetEnv FAST_RETURN 0`. Without it the driver calls a sheet printed when it has only
  just begun.

The booth sends one sheet at a time, because a SELPHY can freeze when it gets a job while printing. A sheet that the printer
refuses five times is not sent again until somebody taps **Try again**, so that no paper is wasted.

When nothing helps, `lpstat -t` shows what CUPS says, and `journalctl -u photobooth` what the booth did. To print the test page
without the booth:

```bash
cd /opt/photobooth
lp -d Canon_SELPHY_CP1300 -o media=Postcard data/prints/test_page.jpg
```

## What was checked

The driver was built with the script on Ubuntu 24.04, not on a Raspberry Pi, and sheets went through a CP1500 queue with the
booth's own print code. The output went to a file. The booth also printed on a real CUPS with a stand-in for the printer that ran
out of paper, had the wrong paper and was switched off, and every sheet arrived afterwards.

**No real printer was connected.** So check the first real print: colours, edges, and a second sheet that waits for the first.
Then take the paper out during a print, and see whether the sheet comes out after you put it back.
