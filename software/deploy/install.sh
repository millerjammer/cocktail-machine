#!/usr/bin/env bash
# Install the cocktail machine on Raspberry Pi OS Bookworm (Pi 4 or Pi 5).
#   sudo ./deploy/install.sh            # service (guest :8000, admin :8001, kiosk :8002)
#   sudo ./deploy/install.sh --kiosk    # optional: Chromium kiosk on a screen attached to the Pi
# v25: the kiosk is normally an iPad on the kiosk port (see software/README.md "iPad kiosk").
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
SRC="$(cd "$(dirname "$0")/../.." && pwd)"          # repo root (contains software/)
RUN_USER="${SUDO_USER:-pi}"
echo ">> installing from $SRC for user $RUN_USER"

apt-get update
apt-get install -y python3-venv python3-pip python3-lgpio python3-gpiozero python3-smbus2 i2c-tools sqlite3 avahi-daemon
# v25: MCP23017 (pumps) + PCA9685 (servo) on I2C-1 (GPIO2/3); Octopus + Maestro on USB serial
raspi-config nonint do_i2c 0 || true

mkdir -p /opt/cocktail
rsync -a --delete --exclude data --exclude '__pycache__' "$SRC/software" /opt/cocktail/
# --system-site-packages so the venv sees apt's lgpio/gpiozero (built for the Pi kernel)
python3 -m venv --system-site-packages /opt/cocktail/venv
/opt/cocktail/venv/bin/pip install --upgrade pip
/opt/cocktail/venv/bin/pip install -r /opt/cocktail/software/requirements.txt -r /opt/cocktail/software/requirements-pi.txt
chown -R "$RUN_USER":"$RUN_USER" /opt/cocktail
usermod -aG gpio,i2c,dialout "$RUN_USER"

sed "s/__USER__/$RUN_USER/" "$SRC/software/deploy/cocktail.service" > /etc/systemd/system/cocktail.service
systemctl daemon-reload
systemctl enable --now cocktail.service
sleep 3
systemctl --no-pager status cocktail.service | head -n 12 || true

if [[ "${1:-}" == "--kiosk" ]]; then
  sudo -u "$RUN_USER" bash "$SRC/software/deploy/kiosk-setup.sh"
fi

IP=$(hostname -I | awk '{print $1}')
echo
echo "=================================================================="
echo " Guest UI : http://$IP:8000/   (the QR code points here)"
echo " Admin    : http://$IP:8001/   (PIN in /opt/cocktail/software/config/config.yaml)"
echo " Kiosk    : http://$IP:8002/   (iPad: Safari > Share > Add to Home Screen)"
echo " Logs     : journalctl -u cocktail -f"
echo "=================================================================="
