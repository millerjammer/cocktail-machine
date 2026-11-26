"""QR code helpers (order URL + optional Wi-Fi join code)."""
from __future__ import annotations

import io

import qrcode
from qrcode.constants import ERROR_CORRECT_M


def qr_png(data: str, box_size: int = 12, border: int = 2, fg: str = "black", bg: str = "white") -> bytes:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=box_size, border=border)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color=fg, back_color=bg)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _esc(s: str) -> str:
    for ch in "\\;,:\"":
        s = s.replace(ch, "\\" + ch)
    return s


def wifi_payload(ssid: str, password: str = "", security: str = "WPA") -> str:
    if not password:
        return f"WIFI:T:nopass;S:{_esc(ssid)};;"
    return f"WIFI:T:{security};S:{_esc(ssid)};P:{_esc(password)};;"
