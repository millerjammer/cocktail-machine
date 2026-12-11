"""v2.4 2020-frame track parameters. Linear units mm, angles degrees.

Datum: turntable centre is the origin. +X right, +Y back, +Z up.
z = 0 is the BOTTOM face of the 400 x 400 x 100 mm 2020 frame.
The v2.3 deck-top datum is this frame z minus DECK_TOP_Z (105 mm):
z_v23 = z_frame - DECK_TOP_Z. A future deck should sit on or just
above the frame top (z = 100) so it does not collide with the top rails.
"""
from __future__ import annotations

import math

# --- printer --------------------------------------------------------------
BED_MAX = 290.0
PRINT_CLR = 0.30
SEAM_GAP = 0.20          # designed butt gap at the rail ends (mm, along the arc)

# --- 2020 European-standard frame -----------------------------------------
# B-type, 6 mm slot opening, ~1.8 mm lip, M5 T-nuts.
EXT = 20.0
SLOT_OPEN = 6.0
SLOT_LIP = 1.8
SLOT_DEPTH = 6.1
SLOT_CAVITY = 11.0       # inner T-cavity width
TONGUE_W = 5.8           # neck width (fits the 6 mm opening)
TONGUE_NECK = 2.0        # through the lip (a little more than 1.8)
TONGUE_HAMMER_W = 10.0
TONGUE_HAMMER_D = 3.0    # sits in the cavity, leaves room for the T-nut
FRAME_OUTER = 400.0
FRAME_H = 100.0
FRAME_HALF = FRAME_OUTER / 2.0          # 200
FRAME_INNER = FRAME_HALF - EXT          # 180, inner face of a rail/post
INNER_SPAN = 2.0 * FRAME_INNER          # 360

# Cut list (bracket construction, see README):
#   4 x 100 mm verticals at the corners
#   8 x 360 mm horizontals (4 bottom, 4 top) between the verticals
VERT_LEN = FRAME_H                      # 100
HORIZ_LEN = FRAME_OUTER - 2.0 * EXT     # 360

# --- cam / carriage (unchanged from LEVEL_PUCK.md) ------------------------
RG = 134.0
ALPHA = math.degrees(44.0 / RG) / 2.0   # 9.4068
THETA_WB = 2.0 * ALPHA                  # 18.81
WB = 44.0
TRACK_OFFSET = 40.0
RAIL_W = 7.0
LANES = {
    "IL": 114.0,
    "IT": 124.0,
    "OL": 144.0,
    "OT": 154.0,
}
GUIDE_R = 106.0
GUIDE_T = 3.0
TRACK_R_IN = 100.0
TRACK_R_OUT = 168.0
RAIL_H_MIN = 8.0
FLOOR_T = 6.0
WEIGH_GAP = 1.2          # isolation, measured perpendicular to travel
PAD_ARC = 20.0           # pad body length along the lane, mm (not degrees)
PAD_W = 7.0              # pad / rail width

# Comb ends at each weigh pad. The old beam window (70 mm through the
# rails) left a 40–50 mm void; these fingers keep a 16 mm wheel supported
# while the 1.2 mm isolation stays open sideways.
COMB_FINGER = 8.0        # tooth length along the lane
COMB_TIP_GAP = 1.0       # along-travel gap at a tooth tip
COMB_SIDE_GAP = 1.2      # sideways isolation (same as WEIGH_GAP)
COMB_RAIL_TOOTH = 1.6    # two rail teeth, one at each edge of the 7 mm rail
COMB_PAD_TOOTH = 1.4     # one pad tooth down the middle
# 1.6 + 1.2 + 1.4 + 1.2 + 1.6 = 7.0


def comb_pad_points():
    """Pad body + centre fingers. Local X is radial, Y is tangent."""
    ph, flen, ptw = PAD_ARC / 2.0, COMB_FINGER, COMB_PAD_TOOTH / 2.0
    hw = PAD_W / 2.0
    return [
        (-hw,  ph), (-ptw,  ph), (-ptw,  ph + flen), ( ptw,  ph + flen),
        ( ptw,  ph), ( hw,  ph), ( hw, -ph), ( ptw, -ph),
        ( ptw, -ph - flen), (-ptw, -ph - flen), (-ptw, -ph), (-hw, -ph),
    ]


def comb_cut_points():
    """Hole cut from a rail (pad + isolation, leaves the two rail teeth)."""
    xs = COMB_PAD_TOOTH / 2.0 + COMB_SIDE_GAP          # 1.9
    xr = PAD_W / 2.0                                   # 3.5
    xw = PAD_W / 2.0 + COMB_SIDE_GAP                   # 4.7
    yb = PAD_ARC / 2.0                                 # 10
    yt = PAD_ARC / 2.0 + COMB_TIP_GAP                  # 11
    ye = PAD_ARC / 2.0 + COMB_FINGER + COMB_TIP_GAP    # 19
    return [
        (-xs,  ye), (-xs,  yt), (-xr,  yt), (-xr,  yb), (-xw,  yb),
        (-xw, -yb), (-xr, -yb), (-xr, -yt), (-xs, -yt), (-xs, -ye),
        ( xs, -ye), ( xs, -yt), ( xr, -yt), ( xr, -yb), ( xw, -yb),
        ( xw,  yb), ( xr,  yb), ( xr,  yt), ( xs,  yt), ( xs,  ye),
    ]


def comb_window_size():
    """Bounding box of the comb hole, tangent x radial, mm."""
    tang = PAD_ARC + 2 * COMB_FINGER + 2 * COMB_TIP_GAP  # 38
    rad = PAD_W + 2 * COMB_SIDE_GAP                      # 9.4
    return tang, rad


def polar_xy(x, y, r, machine_deg):
    """Map local (radial x, tangent y) mm onto the lane circle of radius r."""
    import math
    th = math.radians(machine_deg) + y / r
    rr = r + x
    return (rr * math.cos(th), rr * math.sin(th))


def polar_polygon(points, r, machine_deg):
    return [polar_xy(x, y, r, machine_deg) for x, y in points]

# cam knots: process-angle deg, z_puck_top in the *v2.3* (deck-top) datum
KNOTS = (
    (0, -6), (6, -6),
    (39, 12), (51, 12),
    (84, 22), (96, 22),
    (129, 14), (141, 14),
    (174, 24), (276, 24),
    (309, 10), (321, 10),
    (354, -6), (360, -6),
)

# Frame-z of the future deck top. Chosen so the load puck sits under the
# top 2020s and the high-plateau puck rises through the top opening.
DECK_TOP_Z = 105.0
Z_RAIL_LO_V23 = -6 - TRACK_OFFSET       # -46
Z_RAIL_HI_V23 = 24 - TRACK_OFFSET       # -16
Z_FLOOR_TOP = DECK_TOP_Z + Z_RAIL_LO_V23 - RAIL_H_MIN  # 105-46-8 = 51
Z_FLOOR_BOT = Z_FLOOR_TOP - FLOOR_T                    # 45
Z_RAIL_LO = Z_FLOOR_TOP + RAIL_H_MIN                   # 59
Z_RAIL_HI = DECK_TOP_Z + Z_RAIL_HI_V23                 # 89
Z_GUIDE_TOP = Z_RAIL_HI + 8.0 + 2.0                    # 99, above highest axle

# --- fasteners (metric only for this drop) --------------------------------
SCREWS = {
    "M3": dict(clr=3.4, tap=2.50, af=5.50, nut_t=2.4, trap_h=3.0, head=5.7),
    "M5": dict(clr=5.4, tap=4.20, af=8.00, nut_t=4.0, trap_h=4.4, head=9.0),
}

# M3 joint bosses
BOSS_H = 12.0            # from floor bottom, upward
M3_LEN = 16.0            # M3x16 socket cap recommended
JOINT_RADII = (104.0, 134.0, 162.0)

# --- stations -------------------------------------------------------------
# process 0 = load. machine = proc+90, used as the standard math angle
# (0° = +X, 90° = +Y). In this convention load sits at +Y (back).
STATIONS = [
    dict(name="load",  proc=0,   z=-6,  kind="load"),
    dict(name="ice",   proc=45,  z=12,  kind="make"),
    dict(name="pour",  proc=90,  z=22,  kind="make"),
    dict(name="stir",  proc=135, z=14,  kind="make"),
    dict(name="pickC", proc=180, z=24,  kind="pickup"),
    dict(name="pickD", proc=225, z=24,  kind="pickup"),
    dict(name="pickA", proc=270, z=24,  kind="pickup"),
    dict(name="pickB", proc=315, z=10,  kind="pickup"),
]

# Seams sit 22.5° past each station (mid-ramp, or mid-plateau on C–D).
# That keeps every weigh-pad and every 12° work flat off the joint.
# NE/NW/SE/SW names follow +X right, +Y back, with the 22.5° rotation.
QUADS = {
    "NE": dict(m0=22.5,  m1=112.5, sx=1,  sy=1,  stations=("pickB", "load")),
    "NW": dict(m0=112.5, m1=202.5, sx=-1, sy=1,  stations=("ice", "pour")),
    "SW": dict(m0=202.5, m1=292.5, sx=-1, sy=-1, stations=("stir", "pickC")),
    "SE": dict(m0=292.5, m1=22.5,  sx=1,  sy=-1, stations=("pickD", "pickA")),
}


def proc_to_machine(proc: float) -> float:
    return (proc + 90.0) % 360.0


def machine_to_proc(machine: float) -> float:
    return (machine - 90.0) % 360.0


def z_v23_to_frame(z_v23: float) -> float:
    return z_v23 + DECK_TOP_Z
