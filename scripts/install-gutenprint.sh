#!/bin/bash
# Builds Gutenprint 5.3.5, the first release with a driver for the Canon SELPHY CP1500.
# Raspberry Pi OS (bookworm and trixie) packages 5.3.4, which stops at the CP1300.
# Older SELPHY models do not need this. It is safe to run again.
set -euo pipefail

VERSION=5.3.5
SHA256=f5a9f47de28530b1ae2069cfbc647a9a641baeeabe809bb0ef2b3ec5b9668d70
URL="https://sourceforge.net/projects/gimp-print/files/gutenprint-5.3/$VERSION/gutenprint-$VERSION.tar.xz/download"
DRIVER=/usr/lib/cups/driver/gutenprint.5.3

has_driver() { [[ -x "$DRIVER" ]] && [[ "$("$DRIVER" list 2>/dev/null)" == *canon-cp1500* ]]; }

# ipp-usb comes with CUPS and would take the printer's USB port for itself.
QUIRK="$(mktemp)"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD" "$QUIRK"' EXIT
printf '[Canon SELPHY CP1500]\n  blacklist = true\n' >"$QUIRK"
sudo install -D -m 644 "$QUIRK" /etc/ipp-usb/quirks/selphy-cp1500.conf

if has_driver; then
  echo "The CP1500 driver is already installed."
else
  sudo apt-get update
  sudo apt-get install -y build-essential pkg-config libcups2-dev libusb-1.0-0-dev cups curl xz-utils

  curl -fL --retry 3 -o "$BUILD/gutenprint.tar.xz" "$URL"
  echo "$SHA256  $BUILD/gutenprint.tar.xz" | sha256sum -c -
  tar -xf "$BUILD/gutenprint.tar.xz" -C "$BUILD"
  cd "$BUILD/gutenprint-$VERSION"
  ./configure --prefix=/usr/local --disable-static --disable-nls --without-gimp2 --without-doc \
    --disable-samples --disable-escputil --disable-test --disable-testpattern \
    --disable-libgutenprintui2
  make -j"$(nproc)"

  # The packaged driver has the same file names, so it goes first.
  mapfile -t old < <(dpkg-query -W -f '${db:Status-Abbrev}|${Package}\n' \
    'libgutenprint*' printer-driver-gutenprint 2>/dev/null | sed -n 's/^ii *|//p')
  if ((${#old[@]})); then
    sudo apt-get remove -y "${old[@]}"
  fi
  sudo make install
  sudo ldconfig
  has_driver || { echo "The build finished, but the CP1500 driver is missing." >&2; exit 1; }
fi

for service in ipp-usb cups; do
  if systemctl is-active -q "$service" 2>/dev/null; then
    sudo systemctl restart "$service"
  fi
done

echo "Ready. Connect the printer, switch it on and carry on with docs/printer-setup.md"
