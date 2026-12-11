#!/usr/bin/env bash
# OPTIONAL (v25): the main kiosk is an iPad on the kiosk port - see software/README.md "iPad kiosk".
# Use this only if you also hang a screen off the Pi itself.
# Configure Chromium to open the kiosk page full-screen at login (Pi OS Bookworm desktop).
# Works with both labwc (default since late 2024) and wayfire. Run as the desktop user.
set -euo pipefail
URL="${1:-http://localhost:8002/}"
CMD="chromium-browser --kiosk --noerrdialogs --disable-infobars --incognito --check-for-update-interval=31536000 --overscroll-history-navigation=0 $URL"
command -v chromium-browser >/dev/null || CMD="${CMD/chromium-browser/chromium}"

# labwc
mkdir -p ~/.config/labwc
touch ~/.config/labwc/autostart
grep -q -- "--kiosk" ~/.config/labwc/autostart || echo "sleep 5 && $CMD &" >> ~/.config/labwc/autostart

# wayfire
if [[ -f ~/.config/wayfire.ini ]]; then
  grep -q "^\[autostart\]" ~/.config/wayfire.ini || printf "\n[autostart]\n" >> ~/.config/wayfire.ini
  grep -q "cocktail_kiosk" ~/.config/wayfire.ini || sed -i "/^\[autostart\]/a cocktail_kiosk = $CMD" ~/.config/wayfire.ini
fi

# hide the mouse cursor on the touchscreen & keep the screen awake
sudo apt-get install -y wtype >/dev/null 2>&1 || true
sudo raspi-config nonint do_blanking 1 || true   # 1 = disable screen blanking
echo "Kiosk configured -> $URL (reboot to start)."
