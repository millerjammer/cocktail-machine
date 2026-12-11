#!/usr/bin/env python3
"""Generate the printable order QR code PNG (and optional Wi-Fi QR).

  python3 scripts/make_qr.py --url http://192.168.1.50:8000/ -o order-qr.png   (default: the guest port URL)
  python3 scripts/make_qr.py --wifi-ssid PartyNet --wifi-pass secret -o wifi-qr.png
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from cocktail.config import load_config, public_url  # noqa: E402
from cocktail.qr import qr_png, wifi_payload  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--url", help="URL to encode (default: config public_url / auto-detected IP)")
ap.add_argument("--wifi-ssid")
ap.add_argument("--wifi-pass", default="")
ap.add_argument("-o", "--out", default="order-qr.png")
ap.add_argument("--size", type=int, default=16)
a = ap.parse_args()
data = wifi_payload(a.wifi_ssid, a.wifi_pass) if a.wifi_ssid else (a.url or public_url(load_config()) + "/")
pathlib.Path(a.out).write_bytes(qr_png(data, box_size=a.size))
print(f"wrote {a.out} -> {data if not a.wifi_ssid else 'WIFI:' + a.wifi_ssid}")
