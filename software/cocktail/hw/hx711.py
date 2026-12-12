"""HX711 24-bit load-cell ADC, bit-banged with lgpio (works on Pi 4 and Pi 5).

The HX711 powers down if SCK stays high > 60 us.  Linux can occasionally
preempt us mid-read, so reads are validated, retried and median-filtered; a
corrupted sample is simply discarded.  Glass detection and post-pour
verification only need ~+/-2 g, which this easily achieves.
"""
from __future__ import annotations

import statistics
import threading
import time

try:
    import lgpio  # type: ignore  (Raspberry Pi only; installed from apt)
except ImportError:  # Windows / PC test: this module is only imported for real Pi hardware
    lgpio = None  # type: ignore

from .base import ScaleBase


def _open_chip() -> int:
    """Open the gpiochip that drives the 40-pin header (label 'pinctrl-*').
    Pi 3/4: gpiochip0 (pinctrl-bcm2835/2711). Pi 5: gpiochip0 on kernels >= 6.6.45,
    gpiochip4 on older ones (pinctrl-rp1).  lgpio may return the label as bytes,
    so decode it; fall back to the first chip with >= 54 lines (the SoC bank)."""
    seen = []
    fallback = None
    for chip in range(0, 16):
        try:
            h = lgpio.gpiochip_open(chip)
        except Exception as e:  # missing chip or permission denied
            seen.append(f"gpiochip{chip}: {e}")
            continue
        info = lgpio.gpio_get_chip_info(h)
        # lgpio returns (status, lines, name, label)
        lines, name, label = info[1], info[2], info[3]
        if isinstance(label, bytes):
            label = label.decode(errors="ignore")
        if isinstance(name, bytes):
            name = name.decode(errors="ignore")
        label = str(label).strip("\x00 ")
        seen.append(f"gpiochip{chip}: {name} '{label}' {lines} lines")
        if "pinctrl" in label:
            if fallback is not None:
                lgpio.gpiochip_close(fallback)
            return h
        if fallback is None and lines >= 54:
            fallback = h
        else:
            lgpio.gpiochip_close(h)
    if fallback is not None:
        return fallback
    raise RuntimeError("no pinctrl gpiochip found (" + "; ".join(seen) + ")")


class HX711Scale(ScaleBase):
    def __init__(self, dout: int, sck: int, scale_factor: float = 420.0, offset: float = 0.0):
        self.dout, self.sck = dout, sck
        self.scale_factor, self.offset = scale_factor, offset
        self._io = threading.Lock()            # one bit-bang read at a time (Admin display vs the bar loop)
        self.h = _open_chip()
        lgpio.gpio_claim_input(self.h, dout)
        lgpio.gpio_claim_output(self.h, sck, 0)
        time.sleep(0.1)
        if self._read_once(timeout=1.0) is None:
            raise RuntimeError(f"HX711 not responding on DOUT=GPIO{dout} SCK=GPIO{sck}")

    def _read_once(self, timeout: float = 0.3) -> int | None:
        t0 = time.monotonic()
        while lgpio.gpio_read(self.h, self.dout) == 1:  # wait for data ready (DOUT low)
            if time.monotonic() - t0 > timeout:
                return None
            time.sleep(0.001)
        w, r = lgpio.gpio_write, lgpio.gpio_read
        val = 0
        t_start = time.perf_counter()
        for _ in range(24):
            w(self.h, self.sck, 1)
            w(self.h, self.sck, 0)
            val = (val << 1) | r(self.h, self.dout)
        w(self.h, self.sck, 1)  # 25th pulse -> channel A, gain 128
        w(self.h, self.sck, 0)
        if time.perf_counter() - t_start > 0.004:  # got preempted: sample unreliable
            return None
        if val & 0x800000:
            val -= 1 << 24
        if val in (-(1 << 23), (1 << 23) - 1):  # saturated / glitch
            return None
        return val

    def read_raw(self, samples: int = 5) -> float | None:
        vals = []
        with self._io:
            for _ in range(samples * 3):
                v = self._read_once()
                if v is not None:
                    vals.append(v)
                if len(vals) >= samples:
                    break
        return float(statistics.median(vals)) if vals else None

    def close(self) -> None:
        try:
            lgpio.gpiochip_close(self.h)
        except Exception:
            pass
