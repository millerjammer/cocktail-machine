#!/usr/bin/env bash
set -euo pipefail
sudo systemctl disable --now cocktail.service || true
sudo rm -f /etc/systemd/system/cocktail.service
sudo systemctl daemon-reload
echo "Service removed. Data kept in /var/lib/cocktail, code in /opt/cocktail (delete manually if wanted)."
