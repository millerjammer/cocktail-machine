"""Weigh-station parameters for the v2.4 2020 frame.

Load cell (Jim's real bar, t100u photos and his stated numbers, 5 Dec
2026): ShangHJ 4-pack ASIN B09VYTQK9G, 1 kg option, model S18X4, an
aluminium parallelogram bar:

    ~75 x 12.7 x 12.7 mm   (photo: ~75 mm long, ~12.5 mm tall; the old
                            80 mm YZC-133 assumption is dropped)
    2 holes at each end, M4 THREADED through-holes (all four are M4)
    10 mm between the two holes at an end, 44 mm between the two
    inner-most holes, so 64 mm outer to outer; with a 75 mm bar the
    hole centres sit 5.5 mm from each end (5.5, 15.5 | 59.5, 69.5),
    i.e. +-22 and +-32 mm from the centre.
    wires: 4-core cable leaves one end (the fixed / cable end here)
    wiring: red E+, black E-, green A+, white A-
    HX711 included, one per cell

Which end is "loaded" (F arrow) and which is "fixed" is not stated by
the pattern, which is symmetric; the model keeps the cable at the fixed
end, as before.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

# parent cad folder on the path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P


# --- cell (measured pattern, 75 mm bar) ------------------------------------
CELL_L = 75.0
CELL_W = 12.7
CELL_H = 12.7
HOLE_END = 5.5          # first hole centre from its end
HOLE_PITCH = 10.0       # two holes at the same end
HOLE_INNER_GAP = 44.0   # between the two inner-most holes
CELL_HOLE_TAP = 3.3     # M4 tapped hole in the aluminium (minor diameter)
# along-bar positions, loaded tip at s=0, fixed / cable tip at s=75
LOAD_S = (HOLE_END, HOLE_END + HOLE_PITCH)                       # 5.5, 15.5
FIX_S = (CELL_L - HOLE_END - HOLE_PITCH, CELL_L - HOLE_END)      # 59.5, 69.5
assert abs((FIX_S[0] - LOAD_S[1]) - HOLE_INNER_GAP) < 1e-9
LOAD_CENTRE = 0.5 * (LOAD_S[0] + LOAD_S[1])      # 10.5 from the loaded tip
FIX_CENTRE = 0.5 * (FIX_S[0] + FIX_S[1])         # 64.5
# t is the signed distance along +tangent from the station (the centroid
# of the loaded-end hole pair, which carries the weigh frame and sets the
# pad position, so it must not move): loaded tip at t = -10.5.
T_LOAD = (LOAD_S[0] - LOAD_CENTRE, LOAD_S[1] - LOAD_CENTRE)   # -5, +5
T_FIX = (FIX_S[0] - LOAD_CENTRE, FIX_S[1] - LOAD_CENTRE)      # 49, 59
T_LOADED_TIP = -LOAD_CENTRE                                    # -10.5
T_FIXED_TIP = CELL_L - LOAD_CENTRE                             # 64.5
# The base's ear lands on the 2020 where the OLD fixed-end hole pair
# (centroid t = 55) put it. The mount must not move, so that landing
# point is frozen here; the new fixed pair (centroid t = 54) is
# machined about it.
T_FIXED_LAND = 55.0
TANG_SIGN = 1.0   # locked: +tangent is the cable / fixed end

# --- Z stack (frame datum, z=0 is the bottom of the 2020) -----------------
Z_SHELF_BOT = 6.0
SHELF_T = 5.0
Z_SHELF_TOP = Z_SHELF_BOT + SHELF_T          # 11
SPACER_H = 4.0
Z_CELL_BOT = Z_SHELF_TOP + SPACER_H          # 15
Z_CELL_TOP = Z_CELL_BOT + CELL_H             # 27.7
Z_BRIDGE_BOT = Z_CELL_TOP + SPACER_H         # 31.7
BRIDGE_T = 5.0
Z_BRIDGE_TOP = Z_BRIDGE_BOT + BRIDGE_T       # 36.7
STOP_GAP = 0.50                              # unloaded overload-stop gap
EAR_T = 8.0                                  # thickness of the 2020 pad
EAR_W = 28.0
EAR_Z0 = 6.0
EAR_Z1 = 18.0
ARM_W = 26.0
SPINE_W = 18.0
ANVIL_D = 10.0
# anvil top sits STOP_GAP below the underside of the bridge
Z_ANVIL_TOP = Z_BRIDGE_BOT - STOP_GAP        # 31.2
Z_ANVIL_BOT = Z_SHELF_TOP                    # grows up from the shelf

# counterbore for button heads, from the underside of the shelf / bridge
CB_D = 8.4          # M4 button head Ø7.6; two holes only 10 mm apart,
                    # so a Ø10 pocket would merge (Ø8.4 leaves a 1.6 mm web)
CB_H = 3.0
M5_CLR = P.SCREWS["M5"]["clr"]               # 5.4 (base-to-2020 ear only)
M4_CLR = 4.5                                 # all cell screws: M4 clearance
M3_CLR = P.SCREWS["M3"]["clr"]

# pad — fills the printed track's beam window (70.4 mm, plus a short
# per-lane extension on OT) minus a 1.0 mm isolation gap at each rail end.
PAD_L = P.PAD_ARC          # original 20 mm body; long pads use window_s_range()
PAD_W = P.PAD_W            # 7 mm radial, full rail width
PAD_GAP = P.WEIGH_GAP      # 1.2, used in the printed window cutters
PAD_TIP_GAP = 1.0          # along-travel isolation at each rail end (min 0.8)
PAD_CHAMFER = 0.3          # top-edge chamfer at each pad end, mm
PAD_THICK = 7.0            # cap thickness under the cam top
RIB_W = 3.0                # stem rib width (radial), keeps the frame light
BEAM_TANG = P.WB + P.PAD_ARC + 2 * P.WEIGH_GAP + 4.0   # 70.4
BEAM_RAD = 54.0
PAD_WIN_TANG = P.PAD_ARC + 2 * P.WEIGH_GAP + 1.0       # 23.4
PAD_WIN_RAD = P.RAIL_W + 2 * P.WEIGH_GAP + 1.0         # 10.4
PETG_DENSITY = 1.27        # g/cm^3, for a mass check against the 1 kg cell

# printed spacer (one bar, two holes)
SPACER_L = 24.0           # same part at both ends (both pairs are 10 mm pitch M4)
SPACER_W = CELL_W
# HX711 breakout (typical 33 x 20 mm board, 3 mm thick); clip is loose
HX_L, HX_W, HX_T = 34.0, 21.0, 3.2


def rail_z(station_proc: float) -> float:
    """Coplanar rail-top / pad-top height at a station (frame z)."""
    from profile import z_lead_track
    return z_lead_track(station_proc + P.ALPHA)


def stem_h(station_proc: float) -> float:
    return rail_z(station_proc) - Z_BRIDGE_TOP


def pad_centers(station_proc: float):
    """(lane, r, proc, machine_deg, x, y, z_top) for the four pads."""
    from params import LANES
    out = []
    for lane, r in LANES.items():
        lead = lane in ("IL", "OL")
        proc = (station_proc + (P.ALPHA if lead else -P.ALPHA)) % 360.0
        mach = P.proc_to_machine(proc)
        th = math.radians(mach)
        out.append((lane, r, proc, mach,
                    r * math.cos(th), r * math.sin(th),
                    rail_z(station_proc)))
    return out


def _dth(proc, proc_c):
    return math.radians((proc - proc_c + 180.0) % 360.0 - 180.0)


def _in_beam(r, proc, sp) -> bool:
    dth = _dth(proc, sp)
    lx = r * math.cos(dth) - P.RG
    ly = r * math.sin(dth)
    return (abs(lx) < BEAM_RAD / 2.0 - 1e-6
            and abs(ly) < BEAM_TANG / 2.0 - 1e-6)


def _in_pad_win(r, proc, sp, lead) -> bool:
    proc_pad = (sp + (P.ALPHA if lead else -P.ALPHA)) % 360.0
    dth = _dth(proc, proc_pad)
    lx = r * math.cos(dth) - r
    ly = r * math.sin(dth)
    return (abs(lx) < PAD_WIN_RAD / 2.0 - 1e-6
            and abs(ly) < PAD_WIN_TANG / 2.0 - 1e-6)


def window_s_range(lane: str, r: float, sp: float, step: float = 0.05):
    """Along-travel s (mm, station at 0) of the printed rail gap on this lane.

    The printed cut is the 70.4 x 54 mm beam plus a 23.4 mm per-lane pad
    window at the lead or trail position. On most lanes the beam already
    covers the pad window; on OT the pad window sticks out ~1.2 mm.
    """
    lead = lane in ("IL", "OL")

    def inside(s):
        proc = (sp + math.degrees(s / r)) % 360.0
        return _in_beam(r, proc, sp) or _in_pad_win(r, proc, sp, lead)

    ss = [i * step for i in range(int(-48 / step), int(48 / step) + 1)]
    flags = [inside(s) for s in ss]
    best = None
    i = 0
    while i < len(flags):
        if not flags[i]:
            i += 1
            continue
        j = i
        while j < len(flags) and flags[j]:
            j += 1
        run = (ss[i], ss[j - 1])
        if best is None or (run[1] - run[0]) > (best[1] - best[0]):
            best = run
        i = j
    if best is None:
        raise RuntimeError(f"no window for {lane} at proc {sp}")
    return best


def pad_s_range(lane: str, r: float, sp: float):
    """Pad extents: window minus PAD_TIP_GAP at each rail end."""
    s0, s1 = window_s_range(lane, r, sp)
    return s0 + PAD_TIP_GAP, s1 - PAD_TIP_GAP


def polar_xy(x, y, r, machine_deg):
    """Local (radial x, tangent y mm from the station ray) -> world XY."""
    th = math.radians(machine_deg) + y / r
    rr = r + x
    return (rr * math.cos(th), rr * math.sin(th))


def station_by_name(name: str) -> dict:
    for s in P.STATIONS:
        if s["name"] == name:
            return s
    raise KeyError(name)


def is_corner(name: str) -> bool:
    return name in ("ice", "stir", "pickD", "pickB")


# 4 side stations share weigh_base_side; 4 corners share weigh_base_corner
SIDE_STATIONS = ("load", "pour", "pickC", "pickA")
CORNER_STATIONS = ("ice", "stir", "pickD", "pickB")
