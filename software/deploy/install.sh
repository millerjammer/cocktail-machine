#!/usr/bin/env bash
# Install the cocktail machine on Raspberry Pi OS Bookworm (Pi 4 or Pi 5).
#   sudo ./deploy/install.sh            # service only
#   sudo ./deploy/install.sh --kiosk    # + full-screen kiosk on an attached touchscreen
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
SRC="$(cd "$(dirname "$0")/../.." && pwd)"          # repo root (contains software/)
RUN_USER="${SUDO_USER:-pi}"
echo ">> installing from $SRC for user $RUN_USER"

apt-get update
apt-get install -y python3-venv python3-pip python3-lgpio python3-gpiozero python3-smbus2 i2c-tools sqlite3 avahi-daemon
# v2: MCP23017 expander on I2C-1 (GPIO2/3)
raspi-config nonint do_i2c 0 || true

mkdir -p /opt/cocktail
rsync -a --delete --exclude data --exclude '__pycache__' "$SRC/software" /opt/cocktail/
# --system-site-packages so the venv sees apt's lgpio/gpiozero (built for the Pi kernel)
python3 -m venv --system-site-packages /opt/cocktail/venv
/opt/cocktail/venv/bin/pip install --upgrade pip
/opt/cocktail/venv/bin/pip install -r /opt/cocktail/software/requirements.txt
chown -R "$RUN_USER":"$RUN_USER" /opt/cocktail
usermod -aG gpio "$RUN_USER"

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
echo " Guest UI : http://$IP/        (also http://$(hostname).local/)"
echo " Admin    : http://$IP/admin   (PIN in /opt/cocktail/software/config/config.yaml)"
echo " Kiosk    : http://$IP/kiosk   QR card: http://$IP/qr-card"
echo " Logs     : journalctl -u cocktail -f"
echo "=================================================================="
