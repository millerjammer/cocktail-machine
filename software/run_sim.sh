#!/usr/bin/env bash
# v25 simulator on any laptop (no I2C / no Octopus: a simulated Marlin, 6 pucks, scales at S + N, spin-mix at B).
#   guest  http://localhost:8000/      (what the QR code opens)
#   admin  http://localhost:8001/      (PIN in the banner) - simulator at http://localhost:8001/sim
#   kiosk  http://localhost:8002/      (the iPad page)
# SPEED=10 ./run_sim.sh  to run the machine 10x faster.  PORTS: GUEST_PORT / ADMIN_PORT / KIOSK_PORT.
set -euo pipefail
cd "$(dirname "$0")"
[[ -d .venv ]] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt; }
exec .venv/bin/python -m cocktail --sim --speed "${SPEED:-1}" \
  --guest-port "${GUEST_PORT:-8000}" --admin-port "${ADMIN_PORT:-8001}" --kiosk-port "${KIOSK_PORT:-8002}" "$@"
