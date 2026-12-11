"""Cam height vs process angle, in the v2.4 frame datum (z=0 at frame bottom)."""
from __future__ import annotations

import math

from params import ALPHA, KNOTS, TRACK_OFFSET, DECK_TOP_Z


def _interp(deg: float, knots=KNOTS) -> float:
    d = deg % 360.0
    for (a0, z0), (a1, z1) in zip(knots, knots[1:]):
        if a0 <= d <= a1:
            if a1 == a0:
                return z0
            t = (d - a0) / (a1 - a0)
            return z0 + t * (z1 - z0)
    return knots[0][1]


def z_puck_top_v23(proc_deg: float) -> float:
    return _interp(proc_deg)


def z_puck_top(proc_deg: float) -> float:
    return z_puck_top_v23(proc_deg) + DECK_TOP_Z


def z_lead_track(proc_deg: float) -> float:
    return z_puck_top(proc_deg - ALPHA) - TRACK_OFFSET


def z_trail_track(proc_deg: float) -> float:
    return z_puck_top(proc_deg + ALPHA) - TRACK_OFFSET


def z_lane(name: str, proc_deg: float) -> float:
    if name in ("IL", "OL"):
        return z_lead_track(proc_deg)
    return z_trail_track(proc_deg)


def sample_arc(proc0: float, proc1: float, step: float = 1.0) -> list[float]:
    """Inclusive samples from proc0 to proc1, going CCW (increasing process).
    proc0 and proc1 may wrap (e.g. 337.5 -> 22.5)."""
    a0 = proc0 % 360.0
    a1 = proc1 % 360.0
    span = (a1 - a0) % 360.0
    if span == 0:
        span = 360.0
    n = max(2, int(math.ceil(span / step)))
    return [(a0 + span * i / n) % 360.0 for i in range(n + 1)]
