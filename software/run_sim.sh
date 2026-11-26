#!/usr/bin/env bash
# Run the full stack on any laptop (no GPIO): http://localhost:8000  /admin (PIN 2468)  /kiosk
set -euo pipefail
cd "$(dirname "$0")"
[[ -d .venv ]] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt; }
exec .venv/bin/python -m cocktail --sim --speed "${SPEED:-1}" --port "${PORT:-8000}"
