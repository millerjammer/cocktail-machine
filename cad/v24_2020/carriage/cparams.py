"""v2.4 carriage / cup-puck parameters.

The printed four-lane track is locked. Rail tops do not move. These numbers
size a four-wheel level-ride puck that uses an MR105 (5 x 10 x 4 mm) + TPU
tire, a trail rocker, a conformal well for Jim's Norme 9 oz cup, and a
90 mm outer cylinder that the rotating deck's circular cutout drives.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P

# --- bearing: Jim's 5 x 10 x 4 mm (MR105 / 105ZZ), t53u -------------------
BEARING_NAME = "MR105 / 105ZZ"
BEARING_ID = 5.0
BEARING_OD = 10.0
BEARING_W = 4.0
BEARING_SOURCE = (
    "Jim, t53u: 'The bearing i have are 5mm ID, 10MM OD and 4mm thick.' "
    "That is an MR105 (also sold as 105ZZ / MR105ZZ), 5 x 10 x 4 mm, "
    "on a plain 5 mm stainless shaft."
)

# --- TPU tire --------------------------------------------------------------
# Stretch-on hoop, 2.0 mm radial wall. ID is 0.5 mm tight on the 10 mm race.
# Bed-side 0.3 mm lip; fork cheeks hem both faces. No top lip (overhang).
TIRE_WALL = 2.0
TIRE_OD = BEARING_OD + 2.0 * TIRE_WALL          # 14.0
TIRE_ID = BEARING_OD - 0.5                      # 9.5
TIRE_W = BEARING_W + 0.4                        # 4.4
TIRE_LIP = 0.3
TIRE_CHAMFER = 0.3
WHEEL_R = TIRE_OD / 2.0                         # 7.0  (was 10.0 with the 625ZZ tire)

# --- layout (locked to the printed track) ----------------------------------
RG = P.RG                                       # 134
LANES = dict(P.LANES)                           # IL 114, IT 124, OL 144, OT 154
WB = P.WB                                       # 44
ALPHA = P.ALPHA                                 # 9.4068°
TRACK_OFFSET = P.TRACK_OFFSET                   # 40, locked with the rails

# Axle height: z_axle = z_lane + WHEEL_R.
# With a 7 mm tired radius the axles sit 3 mm lower than the previous
# 20 mm-tired 625ZZ pack. The rails do not move.
#
# INTERFACE_Z is the top of the chassis / underside of the cylinder, set
# so that at load (rail 59, axle 66) the interface is at the deck
# underside (z = 100). The 90 mm cylinder therefore enters the deck hole
# at load and stays in a deck collar through the 30 mm of cam travel.
INTERFACE_Z = 34.0          # axle -> chassis top / cylinder floor
# 66 + 34 = 100 at load; 96 + 34 = 130 at the high plateau.

def z_axle(proc_deg: float) -> float:
    """Both axles, by construction, share this height at process `proc_deg`."""
    from profile import z_lane
    return z_lane("IL", proc_deg + ALPHA) + WHEEL_R


def z_interface(proc_deg: float) -> float:
    return z_axle(proc_deg) + INTERFACE_Z


def z_cyl_top(proc_deg: float) -> float:
    return z_interface(proc_deg) + CYL_H


# --- forks / axles ---------------------------------------------------------
# Plain Ø5 mm stub shaft per wheel, cut from Jim's 304 stainless rod
# (5 × 300 / 5 × 150 mm, already owned). One end of each shaft sits in
# a blind socket in a printed block; the other end is captured by an
# M3×6 socket screw threaded sideways (tangentially, +n) into a printed
# block, its tip clamping the shaft. Nothing sticks out along the axle,
# because both axle ends face a keepout: the guide wall inboard of
# IL/IT and the neighbouring rail (up to +4.08 mm above the axle on a
# ramp) outboard of IL/OL and inboard of IT/OT.
# IL has no block thick enough for a screw (3.5 mm cheek, the guide
# 2.3 mm away and the IT rail 0.3 mm past the cheek), so its shaft is
# a light press fit in a Ø4.9 hole. Raised Ø6.4 rings on both cheek
# faces bear on the MR105 inner race only.
FORK_CHEEK_T = 3.5
FORK_INSIDE = TIRE_W + 1.0                      # 5.4
FORK_OUTSIDE = FORK_INSIDE + 2.0 * FORK_CHEEK_T # 12.4
FORK_BELOW = 4.0                                # 3 mm clearance over the rail
FORK_H = 12.0                                   # z = -4 .. +8, merges into the riser
FORK_ABOVE = FORK_H - FORK_BELOW                # 8
FORK_WIDE = 10.0
CAP_WALL = 3.0                                  # inboard cap, solid face toward the guide (2.30 mm)
AXLE_BOSS_L = 3.0                               # extra block on a screw-grip side
GRIP_BLOCK_L = FORK_CHEEK_T + AXLE_BOSS_L       # 6.5 mm cheek + boss that holds the set screw
SHAFT_D = 5.0
SHAFT_HOLE_D = 5.2                              # printed clearance on the Ø5 rod
SHAFT_PRESS_D = 4.9                             # IL outboard cheek: light press fit
SHAFT_RECESS = 0.2                              # open shaft end below the block face
# Per wheel: inboard block (s<0) and outboard block (s>0) thickness,
# which side the blind socket is on and how deep, and how the open end
# is held. 'screw' = M3×6 tangential set screw in that block.
AXLE_LAYOUT = {
    "IL": dict(in_l=CAP_WALL,      out_l=FORK_CHEEK_T, blind="in",  depth=2.0, grip="press", open_recess=0.4),
    "IT": dict(in_l=CAP_WALL,      out_l=GRIP_BLOCK_L, blind="out", depth=5.5, grip="screw_out", open_recess=SHAFT_RECESS),
    "OT": dict(in_l=FORK_CHEEK_T,  out_l=GRIP_BLOCK_L, blind="in",  depth=2.0, grip="screw_out", open_recess=SHAFT_RECESS),
    "OL": dict(in_l=GRIP_BLOCK_L,  out_l=FORK_CHEEK_T, blind="out", depth=2.0, grip="screw_in",  open_recess=SHAFT_RECESS),
}


def shaft_span(lane: str) -> tuple[float, float]:
    """(s0, s1) of the shaft along the axle, s=0 at the wheel centre."""
    L = AXLE_LAYOUT[lane]
    h = FORK_INSIDE / 2.0
    if L["blind"] == "in":
        return (-h - L["depth"], h + L["out_l"] - L["open_recess"])
    return (-h - L["in_l"] + L["open_recess"], h + L["depth"])


def shaft_len(lane: str) -> float:
    s0, s1 = shaft_span(lane)
    return round(s1 - s0, 2)


RACE_RING_D = 6.4                               # MR105 inner-race land (shields start ~Ø7)
RACE_RING_H = 0.4                               # each side; window between rings 4.6
RETAIN_SIZE = "M3"
RETAIN_SCREW_L = 6.0                            # M3×6 socket cap, used as a set screw
RETAIN_HEAD_D = 5.5
RETAIN_HEAD_H = 3.0
GRIP_PAD_N = 8.3                                # screw seat face, +n from the axle
GRIP_PAD_W = 4.9                                # pad width along the axle
SPACER_OD = 6.8                                 # legacy optional spacer (not used)
SPACER_ID = 5.2
SPACER_L = 3.0

# --- rocker (trail axle) ---------------------------------------------------
ROCKER_TRAVEL = 1.5
ROCKER_PIVOT_D = 3.0
ROCKER_BOSS_T = 5.0
ROCKER_BEAM_T = 6.0
ROCKER_BEAM_W = 10.0
# Pivot: the rocker beam itself is the boss (10 mm along the pivot
# axis, 10 mm along the beam, z 0..8). Chassis ears sit beside it along
# the pivot axis with 0.5 mm side gaps; rotation about that axis never
# changes the gap. A tie block over the boss (z 9.5 up into the plate)
# carries the ears; the two TPU pads on the boss top stop the swing at
# about ±1.5 mm at the wheels.
ROCKER_BOSS_L = 10.0                            # along the beam
PIVOT_Z = 5.8                                   # hole z 4.1..7.5, above the OL-rail keepout (z<4)
PIVOT_SIZE = "M3"
PIVOT_SCREW_L = 20.0                            # M3×20: 5 mm into the threaded ear
EAR_GAP = ROCKER_BEAM_W + 1.0                   # 11
EAR_T_CLR = 4.0
EAR_T_THD = 5.5
EAR_W = 10.0                                    # along the beam
EAR_H = 14.0
EAR_Z0 = 2.5                                    # ear bottom; the OL rail reaches z≈0.9 under the +n ear at 337.5°
TIE_Z0 = 9.5                                    # tie underside; pads (1 mm) leave 0.5 mm
PAD_L = 4.0                                     # along the beam
PAD_W = 8.0                                     # along the pivot axis
PAD_T = 1.0
PAD_S = 3.0                                     # pad centres at ±3 mm along the beam

# --- cup: Norme 9 oz red-rimmed, ASIN B0C24GJXLX --------------------------
# Amazon listing (fetched 2026-11-28 / 29): "approximately 3.54 inches
# across the top, 2 inches across the base, and 2.76 inches high."
# The same bullet is restated as "3.54 inches/ 9 cm ... 2 inches/ 5 cm
# ... 2.76 inches/ 7 cm." The Product-information row is 3.54"W x 2.76"H.
# Inch figures are used below (the centimetre values are rounded).
# No drawing of the bottom is published. Assumed: a straight sidewall
# taper and a nearly flat, slightly concave "stable base." The well
# locates on the taper; the floor is relieved 0.5 mm so a base dimple
# does not rock. Jim should caliper a real cup before a full print run.
CUP_NAME = "Norme 9 oz red-rimmed plastic cup, 50-pack"
CUP_ASIN = "B0C24GJXLX"
CUP_URL = "https://www.amazon.com/dp/B0C24GJXLX"
CUP_RIM_OD = 3.54 * 25.4                        # 89.92 mm
CUP_BASE_OD = 2.00 * 25.4                        # 50.80 mm
CUP_H = 2.76 * 25.4                             # 70.10 mm
CUP_CLEAR = 0.40                                # radial clearance on the taper
WELL_DEPTH = 32.0                               # sidewall grab; rim stands proud
WELL_FLOOR_T = 3.5
WELL_RELIEF = 0.5                               # under the base
WELL_DRAIN = 6.0

def cup_od_at(h: float) -> float:
    """Cup outside diameter at height h above the base, linear taper."""
    t = max(0.0, min(1.0, h / CUP_H))
    return CUP_BASE_OD + (CUP_RIM_OD - CUP_BASE_OD) * t


# --- outer cylinder = the deck "keel" -------------------------------------
# 90 mm OD: 1 mm of clearance to the 2020 inner face (r=180) at r_max=179,
# 12.6 mm between neighbouring pucks, 11.4 mm of deck web between holes.
# The cup rim (89.9 mm) sits just above the cylinder and is essentially
# flush with it, so guests can grab the rim.
CYL_OD = 90.0
CYL_H = WELL_FLOOR_T + WELL_DEPTH               # 35.5
DECK_HOLE_CLEAR_R = 0.60                        # radial, 0.5–1.0 mm range
DECK_HOLE_D = CYL_OD + 2.0 * DECK_HOLE_CLEAR_R  # 91.2
DECK_Z_UNDERSIDE = 100.0                        # sits on the 2020 top
DECK_Z_TOP = 108.0                              # 8 mm deck plate (proposed)
DECK_COLLAR_Z0 = 100.0
DECK_COLLAR_Z1 = 155.0                          # keeps ~25 mm of engagement at high
# Cup holder (cylinder) attaches from below: M5 socket cap up through a
# 5.5 mm clearance hole in the 5 mm chassis plate, threading 11 mm into a
# 4.9 mm hole in a solid boss in the cylinder floor. Heads sit on the plate
# underside inside the riser bore and are reached with a 4 mm key from
# below. Angles are picked where a straight key path clears the yoke
# roofs, pivot ears and rocker.
CYL_SCREWS = 4
CYL_PCD = 68.0
CYL_SCREW_ANGLES = (30.0, 110.0, 250.0, 340.0)        # clear key paths; none over the guide (inboard, ~180°)
CYL_SCREW_SIZE = "M5"
CYL_SCREW_L = 16.0                              # M5×16 socket cap
CYL_THREAD_DEPTH = 13.0                         # hole depth into the cylinder (11 mm engaged)
CYL_BOSS_D = 11.0                               # solid boss in the trench, wall 3.05 mm
CYL_BOSS_TOP = 16.5                              # hole 13 + 45° cone tip 2.45 + 1 mm
CHASSIS_PLATE_T = 5.0
M5_HEAD_D = 8.5
M5_HEAD_H = 5.0

# Inboard scallop: at load the chassis riser is below the guide top
# (z=99). A solid Ø90 at r=134 would occupy r=89 and cut the guide
# (r=103–106). The riser (not the cylinder — the cylinder starts at the
# deck underside) is cut at this radius, ~2 mm from the guide wall.
GUIDE_CLEAR_R = 108.0

# --- count -----------------------------------------------------------------
# Eight pucks, one at each station, NOT linked like a train. The deck
# spaces them at 45°. Linking would fight the 30 mm of height difference
# between neighbouring pucks on a ramp.
N_PUCKS = 8
PUCK_PITCH = 2.0 * RG * math.sin(math.radians(360.0 / N_PUCKS / 2.0))  # 102.60

# --- print -----------------------------------------------------------------
BED = 290.0
TPU_NAME = "TPU 95A (not 85A — too soft to stay on the race)"
