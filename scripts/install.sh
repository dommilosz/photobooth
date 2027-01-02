#!/bin/bash
# Installs the packages, permissions and systemd unit the photobooth needs.
# Run it as the user that will run the kiosk; it is safe to run again after an update.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIOSK_USER="${PHOTOBOOTH_USER:-${SUDO_USER:-$(id -un)}}"
if [[ "$KIOSK_USER" == root ]]; then
  echo "Run this as the user that will run the photobooth, not as root," >&2
  echo "or name that user: PHOTOBOOTH_USER=pi $0" >&2
  exit 1
fi

packages=(
  python3 python3-opencv python3-pyqt5 python3-pyqt5.qtsvg python3-pil
  python3-yaml python3-requests python3-gpiozero python3-lgpio python3-numpy python3-serial
  cups v4l-utils network-manager
)
# The package would overwrite the newer driver from install-gutenprint.sh (CP1500).
if [[ ! -e /usr/local/lib/libgutenprint.so.9 ]]; then
  packages+=(printer-driver-gutenprint)
fi
sudo apt-get update
sudo apt-get install -y "${packages[@]}"

# Photos, settings and queued uploads are written next to the code, so a clone
# made with sudo has to be handed over to the kiosk user.
if ! sudo -u "$KIOSK_USER" test -w "$ROOT"; then
  sudo chown -R "$KIOSK_USER:" "$ROOT"
fi

# Webcam, screen and touch, lamp (USB serial or GPIO), Wi-Fi, printer queue
for group in video render input dialout gpio netdev lpadmin; do
  if getent group "$group" >/dev/null; then
    sudo usermod -aG "$group" "$KIOSK_USER"
  fi
done

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Restart and shut down buttons in Settings
echo "$KIOSK_USER ALL=(root) NOPASSWD: /bin/systemctl reboot, /bin/systemctl poweroff," \
  "/usr/bin/systemctl reboot, /usr/bin/systemctl poweroff," \
  "/sbin/reboot, /sbin/poweroff, /usr/sbin/reboot, /usr/sbin/poweroff" >"$TMP/sudoers"
sudo visudo -cqf "$TMP/sudoers"
sudo install -m 440 "$TMP/sudoers" /etc/sudoers.d/photobooth-power

# Joining a Wi-Fi network from Settings. NetworkManager lets the netdev group do
# that only from a login session, and a systemd service does not have one.
if [[ -d /etc/polkit-1/rules.d ]]; then
  cat >"$TMP/polkit" <<RULES
polkit.addRule(function(action, subject) {
  var allowed = [
    "org.freedesktop.NetworkManager.network-control",
    "org.freedesktop.NetworkManager.settings.modify.system",
    "org.freedesktop.NetworkManager.wifi.scan"
  ];
  if (subject.user == "$KIOSK_USER" && allowed.indexOf(action.id) >= 0) {
    return polkit.Result.YES;
  }
});
RULES
  sudo install -m 644 "$TMP/polkit" /etc/polkit-1/rules.d/50-photobooth-wifi.rules
fi

# The Gutenprint driver of a SELPHY calls a sheet printed when it has only just begun.
# With this it waits for the end, and the booth can print a sheet again that got stuck.
CUPS_FILES=/etc/cups/cups-files.conf
if [[ -e "$CUPS_FILES" ]] && ! sudo grep -q '^SetEnv FAST_RETURN' "$CUPS_FILES"; then
  printf '\n# photobooth\nSetEnv FAST_RETURN 0\n' | sudo tee -a "$CUPS_FILES" >/dev/null
  sudo systemctl restart cups
fi

sed -e "s|/opt/photobooth|$ROOT|g" -e "s|^User=.*|User=$KIOSK_USER|" \
  "$ROOT/systemd/photobooth.service" >"$TMP/unit"
UNIT=/etc/systemd/system/photobooth.service
if ! cmp -s "$TMP/unit" "$UNIT"; then
  sudo install -b -S .bak -m 644 "$TMP/unit" "$UNIT"
  sudo systemctl daemon-reload
fi

cat <<NEXT

Installed for user $KIOSK_USER in $ROOT. What is left:
  1. Add the printer: docs/printer-setup.md (a SELPHY CP1500 needs scripts/install-gutenprint.sh)
  2. Restart the Pi once, so the new group memberships apply.
  3. Start the kiosk now and at every boot: sudo systemctl enable --now photobooth
     Its log: journalctl -u photobooth -f
NEXT
