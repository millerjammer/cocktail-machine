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

# Cut list (t92 / COC-20, "H-ring" frame, see README):
#   Bottom ring, one plane z = 0-20, inner faces at +-180 on all four sides:
#     2 x 400 mm UNCUT   along X at y = +-190  (run the full 400 mm, so they
#                        also fill the four corner squares)
#     2 x 360 mm (cut)   along Y at x = +-190, butted between them
#   4 corner posts, 20 x 20, z = POST_Z0 .. POST_Z1 (80 mm), standing on the
#   ends of the two 400 mm rails. Printed PETG by default (no saw cut);
#   an aluminium 80 mm post is a drop-in swap (POST_MODE = "alu").
#   Optional top ring (TOP_RING = True): the same H again on top of
#   60 mm posts. Off by default: nothing in the track, weigh or deck uses it.
VERT_LEN = 80.0                         # corner post length (z 20 .. 100)
RAIL_LONG = FRAME_OUTER                 # 400, uncut stick
RAIL_SHORT = FRAME_OUTER - 2.0 * EXT    # 360, the only cut
HORIZ_LEN = RAIL_SHORT                  # kept for old importers
POST_MODE = "printed"                   # "printed" | "alu"
TOP_RING = False
POST_Z0 = EXT                           # posts stand on the bottom rails
POST_Z1 = FRAME_H                       # open top, tongues drop in from above
PRINT_SLOT_OPEN = 6.2                   # printed post: +0.2 on the 6.0 slot
PRINT_CAV_W = 11.0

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
WEIGH_GAP = 1.2
PAD_ARC = 20.0
PAD_W = 7.0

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
# Plastic-to-plastic joints use a machine screw through a clearance
# hole, thread-forming into an undersized hole. No nut. Thread depth
# at least 1.5× the screw diameter, wall around the hole 2–3 mm.
# The K1 Max does not need teardrops for small holes; keep them round.
# Joints into metal (2020 T-nuts, the motor face, the lazy-Susan
# rings) stay as they are. `tap` matches `thread` (self-thread in
# PETG). `af` / `nut_t` / `trap_h` remain for the already-printed track.
SCREWS = {
    "M3": dict(clr=3.4, thread=2.9, tap=2.9, af=5.50, nut_t=2.4, trap_h=3.0, head=5.7),
    "M4": dict(clr=4.5, thread=3.9, tap=3.9, af=7.00, nut_t=3.2, trap_h=3.6, head=7.0),
    "M5": dict(clr=5.5, thread=4.9, tap=4.9, af=8.00, nut_t=4.0, trap_h=4.4, head=9.0),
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
