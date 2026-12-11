"""v2.4 rotating deck, lazy-susan bearing, GT2 drive, and motor mount.

Works with the printed v2.4 track (unchanged), the approved weigh
stations, the 400 x 400 x 100 mm 2020 frame, and the MR105 / 90 mm
cylinder carriages. The deck is supported only on a centre lazy-susan.
The TamBee 6-inch ring (Ø140, r=70) sits 30 mm inside the track inner
edge at r=100, so the bearing can live down inside the track ring.
The deck underside is at z=103, 3 mm above the 2020 top, and never
sits on the rails.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
# Load carriage cparams by path so `import parts` in this folder is us.
import importlib.util
_spec = importlib.util.spec_from_file_location("cparams", _ROOT / "carriage" / "cparams.py")
C = importlib.util.module_from_spec(_spec)
sys.modules["cparams"] = C
_spec.loader.exec_module(C)

import params as P


# --- deck plate ------------------------------------------------------------
# The earlier Ø392 size is kept. r=196 sits 16 mm over the inner 20 mm of
# each top rail (inner face at 180, outer at 200) and 4 mm shy of the
# frame's outer face. It does not reach the corner posts (r=268).
# Underside is at z=103, 3 mm above the 2020 top (z=100) and 4 mm
# above the guide (z=99). The TamBee Ø140 ring (r=70) is well inside
# the track (r=100), so the 8 mm raise required by the old 154 mm
# square bearing is no longer needed. Collar top stays at 155, so
# high-plateau engagement remains 25 mm; load engagement rises to
# 32.5 mm.
DECK_OD = 392.0
DECK_T = 8.0
DECK_Z0 = 103.0                 # underside, 3 mm above the 2020 top
DECK_Z1 = DECK_Z0 + DECK_T      # 111
COLLAR_Z0 = DECK_Z0             # 103
COLLAR_Z1 = 155.0               # kept, so high-plateau engagement stays 25 mm
COLLAR_ID = C.DECK_HOLE_D       # 91.2
COLLAR_WALL = 5.0
COLLAR_OD = COLLAR_ID + 2.0 * COLLAR_WALL  # 101.2
HOLE_R = C.RG                   # 134, eight holes at 45°

# Split (t58u): four identical 90° quadrants, each including its share
# of the inner disk. A two-piece deck (196 x 392 mm halves) does not
# fit the 290 mm usable bed, even on the diagonal (~416 mm projected).
# Seams sit at the track seams (machine 22.5°) so they miss the holes.
# The web at the hole radius is only 5.7 mm, too tight for a joint, so
# the quadrants join with full-height lugs at the inner annulus
# (r=68 and 80) and at the outer rim (r=190), 3 x M3 per seam,
# horizontal, round holes. All four parts are the same: thread-forming
# 2.9 mm holes on the clockwise ray, 3.4 mm clearance on the
# counterclockwise ray, so a 90° copy mates them. Lugs stand on the
# bed (no mid-air shelves).
DISK_R = 87.0                   # historical; quadrants now run to the bore
SECTOR_R_IN = 70.0              # historical
SECTOR_SEAM_GAP = 0.4           # half-gap along the mid-seam (no lap)
SECTOR_LIP_T = 4.0              # historical
N_SECTOR_SCREWS = 4             # unused (replaced by seam laps)
SECTOR_PCD = 78.0               # unused
QUAD_R_BORE = 32.0              # deck overlaps the 89 mm bore; M3 at r=38
# t89u: no teardrops, no nuts, every screw reachable. Each seam is a
# pair of upright blocks standing on the plate. On the clockwise ray (a0)
# the block is SEAM_THREAD_T thick and carries blind thread-forming
# holes (2.9 mm). On the counterclockwise ray (a1) the block is a
# SEAM_WALL_T wall with 3.4 mm clearance holes; the screw head sits on
# the outer face of that wall, in open air above the plate, so a hex key
# reaches it from above. M3x20 everywhere: 6 mm wall + 0.3 mm gap +
# ~13.7 mm into the thread block.
SEAM_THREAD_T = 16.0
SEAM_WALL_T = 6.0
SEAM_BLOCK_H = 17.0             # block top above the quadrant underside
SEAM_AXIS_Z = 12.0              # screw axis height (head clears the 8 mm plate)
SEAM_BLOCK_RADIAL = 12.0
QUAD_LAP_SCREWS_INNER = (67.0, 79.0)
QUAD_LAP_SCREWS_OUTER = (190.0,)
SEAM_GAP = 0.15                 # block face to seam ray
SEAM_SCREW = "M3"
SEAM_SCREW_LEN = 20

# --- TamBee 6" lazy susan, ASIN B0GTQ7HGHY (fetched 29 Nov 2026) ---------
# Jim's short link https://a.co/d/098ItlA2 redirected to
# https://www.amazon.com/dp/B0GTQ7HGHY
# Title: TamBee 6 Inch Lazy Susan Bearing Base - Aluminum Heavy Duty
# Lazy Susan Turntable Mechanism Kit ... (Base Only, Black).
# Fetched 29 Nov 2026 (America/Los_Angeles): $14.99, in stock.
#
# Published (feature bullets + the "6-Inch Heavy Duty" row of the
# manufacturer table, cross-checked against the dimensioned listing
# photo):
#   Load 40 kg / 88 lb.
#   Outer ring 5-1/2" (140.0 mm). Photo labels 139.7 mm.
#   Inner opening 3-1/2" (89.0 mm). Photo labels 88.9 mm. This is
#   the through-bore, not an inner-race OD.
#   Thickness 3/8" (10.0 mm) in the table (column A) and the bullets.
#   Balls 5 mm.
#   4 through-holes on the outer ring, 4 on the inner ring, offset
#   so screws on one ring miss the other. Hole "aperture" 3/16"
#   (5.1 mm) on the dimensioned photo (3/16" is 4.76 mm; we use 5.1).
#   Recommended fastener: M4 countersunk, screws not included.
#   4 rubber pads per ring occupy the same holes; remove them and
#   use screws. "6 inch" in the title is the size class, not the OD.
#
# Conflicts / assumed (caliper the real part):
#   Title, product-details "Item Diameter", and A+ copy also say
#   "6-inch diameter" (152.4 mm). Designed to the table and the
#   dimensioned photo: 140.0 mm OD.
#   One marketing image says thickness 5/16" (8.1 mm). Designed to
#   the official 10.0 mm. If the part is 8.1 mm, print a 2 mm shim
#   ring to fill the gap under the deck.
#   t92 (Jim's calipers + photos, 4 Dec 2026): Ø140 OD, Ø89 bore and 10 mm
#   height confirmed. Outer ring: 4 holes on a 127 mm PCD. Inner ring: 4
#   holes on a 100 mm PCD. All Ø5.1. The inner holes sit radially IN LINE
#   with the outer holes (offset 0°, parameter BEARING_INNER_OFFSET_DEG).
#   The outer holes are counterbored (approx Ø9-10) on the TOP face, the
#   inner holes on the BOTTOM face, so the outer screws go in from above
#   into the stool and the inner screws go in from below into the deck.
#   ASSUMPTIONS: (a) the face Jim photographed (outer counterbores) is the
#   top, i.e. the face the deck sits on; (b) the "counterbores" are the
#   countersinks for the listing's recommended M4 countersunk screws, so
#   the heads sit flush and the screw protrudes exactly 10 mm of its 20 mm
#   length; (c) the race (gap between the rings) is midway between the two
#   PCDs, r ~ 56.75 mm. Printed M4 holes are fixed, round, thread-forming.
#
# The Ø140 ring (r=70) is 30 mm inside the track inner edge at r=100,
# so the bearing sits down inside the track ring at z=93-103, not
# above the guide. The pucks ride on the track, not on this bearing;
# 88 lb is plenty for a few kilograms of PETG.
BEARING_NAME = "TamBee 6-inch lazy Susan bearing base, aluminum, black, base only"
BEARING_ASIN = "B0GTQ7HGHY"
BEARING_URL = "https://www.amazon.com/dp/B0GTQ7HGHY"
BEARING_SHORT_URL = "https://a.co/d/098ItlA2"
BEARING_PRICE = "$14.99"        # observed 29 Nov 2026, America/Los_Angeles
BEARING_OD = 140.0
BEARING_BORE = 89.0
BEARING_H = 10.0
BEARING_HOLE_D = 5.1
BEARING_OUTER_PCD = 127.0       # measured by Jim (calipers), 4 holes
BEARING_INNER_PCD = 100.0       # measured by Jim (calipers), 4 holes
BEARING_OUTER_HOLE0 = 45.0      # between stool legs, off the 22.5° seams
BEARING_INNER_OFFSET_DEG = 0.0  # measured: inner holes radially in line with the outer ones
BEARING_RACE_R = 56.75          # ASSUMED: midway between the PCDs (50 and 63.5)
BEARING_LOAD_KG = 40.0
BEARING_LOAD_LB = 88.0
BEARING_BALL_D = 5.0
# t89u: fixed round thread-forming M4 holes (3.9 mm) in solid bosses,
# 10.5 mm deep, M4x20 countersunk screws (10 mm through the bearing; inner
# ring: 1.2 mm spacer then 8.8 mm into the deck boss, outer ring: 10 mm
# into the stool). The radial slots and nylocs are gone.
BEARING_SCREW = "M4"
BEARING_SCREW_LEN = 20
BEARING_THREAD_DEPTH = 10.5
BEARING_BOSS_D = 11.0
# t92: the V-groove is gone. The bearing moves down by BEARING_SPACER_T and a
# flat printed ring (bearing_spacer) sits on the rotating INNER ring only, so
# the deck underside (z=103) clears the stationary outer ring by 1.2 mm with
# no recess in the deck at all (and no overhang). The old optional
# bearing_shim is obsolete: the 10 mm height is confirmed.
BEARING_SPACER_T = 1.2
BEARING_SPACER_OD = 2.0 * (BEARING_RACE_R - 0.75)   # r 56.0, inside the race
BEARING_SPACER_ID = BEARING_BORE
BEARING_HEAD_POCKET_D = 8.0     # M4 cap head Ø7 pocket in the deck underside
BEARING_HEAD_POCKET_H = 4.6     # head 4.0; the deck sits on the bearing top
DECK_BOSS_H = 4.5               # boss above the 8 mm deck plate (top at 12.5)
STOOL_BOSS_H = 5.0              # boss under the 8 mm flange (down to z=80)
BEARING_Z0 = DECK_Z0 - BEARING_SPACER_T - BEARING_H   # 91.8, inside the track ring
BEARING_Z1 = BEARING_Z0 + BEARING_H                  # 101.8, top of both rings
BEARING_SPACER_Z0 = BEARING_Z1                       # spacer 101.8-103, deck above


def bearing_outer_angles():
    return [BEARING_OUTER_HOLE0 + i * 90.0 for i in range(4)]


def bearing_inner_angles():
    return [a + BEARING_INNER_OFFSET_DEG for a in bearing_outer_angles()]

# --- GT2 drive -------------------------------------------------------------
# 120-tooth printed ring (external GT2) + 20-tooth 5 mm-bore aluminium
# pulley on the 17HS4401 = 6:1. A 160-tooth ring would need a 400 mm
# belt and a ~100 mm centre distance, which would put the NEMA17 body
# into the track. 120T + a 280 mm belt keeps the motor in the centre
# well (r < 100) with the shaft pointing down.
GT2_PITCH = 2.0
GT2_W = 6.0
GT2_TOOTH_H = 0.75
RING_TEETH = 120
PINION_TEETH = 20
RATIO = RING_TEETH / PINION_TEETH               # 6.0
RING_PD = RING_TEETH * GT2_PITCH / math.pi      # 76.394
PINION_PD = PINION_TEETH * GT2_PITCH / math.pi  # 12.732
# Gates-style GT2 pulley OD is PD - 0.508
RING_OD = RING_PD - 0.508                       # 75.886 at the tooth tip
PINION_OD = 16.0                                # published 20T pulley OD
BELT_LEN = 280.0                                # 280-2GT-6, 140 teeth
BELT_NAME = "Bemonoc GT2 280-2GT-6 closed loop, 6 mm, 140 teeth, 10-pack"
BELT_ASIN = "B014SLWP68"
BELT_URL = "https://www.amazon.com/dp/B014SLWP68"
BELT_PRICE = "$9.99"            # observed 28 Nov 2026, in stock
PULLEY_NAME = "WINSINN GT2 20T, 5 mm bore, 6 mm belt, 5-pack"
PULLEY_ASIN = "B077GNZK3J"
PULLEY_URL = "https://www.amazon.com/dp/B077GNZK3J"
PULLEY_PRICE = "$6.99"

def belt_center_distance(length: float = BELT_LEN) -> float:
    """Two-pulley centre distance for a closed GT2 belt of `length` mm."""
    d1, d2 = RING_PD, PINION_PD
    # 2C + pi(D1+D2)/2 + (D1-D2)^2/(4C) = L
    # C^2 - ((L - pi(D1+D2)/2)/2)*2 C + (D1-D2)^2/4 = 0
    k = math.pi * (d1 + d2) / 2.0
    a = 2.0
    b = k - length
    c = (d1 - d2) ** 2 / 4.0
    # 2C^2 + (k-L)*? wait: 2C + k + c/C = L  =>  2 C^2 - (L-k) C + c = 0
    disc = (length - k) ** 2 - 8.0 * c
    if disc < 0:
        raise ValueError("belt too short for these pulleys")
    return ((length - k) + math.sqrt(disc)) / 4.0 * 1.0 if False else (
        (length - k) + math.sqrt((length - k) ** 2 - 8.0 * c)
    ) / 4.0

# Correct quadratic: 2 C^2 - (L-k) C + c = 0
# C = [ (L-k) ± sqrt((L-k)^2 - 8c) ] / 4
# Recalculate cleanly in a short helper used at import:

def _center_distance(length, d1, d2):
    k = math.pi * (d1 + d2) / 2.0
    c = (d1 - d2) ** 2 / 4.0
    disc = (length - k) ** 2 - 8.0 * c
    if disc < 0:
        raise ValueError("belt too short")
    return ((length - k) + math.sqrt(disc)) / 4.0

MOTOR_C = _center_distance(BELT_LEN, RING_PD, PINION_PD)  # ~61.8 mm
# Tension slot allows +6 / -2 mm.
MOTOR_C_SLOT = 8.0

BELT_Z = 11.0                   # belt pitch-line mid-height (t89u: low, so the motor
                                # sits under the stool flange and clears the hub lip)
RING_W = 8.0                    # 6 mm belt + 1 mm flanges
RING_Z0 = BELT_Z - RING_W / 2.0
RING_Z1 = BELT_Z + RING_W / 2.0
RING_FLANGE_OD = RING_OD + 4.0
RING_ID = 52.0
RING_BOLT_PCD = 62.0
RING_BOLTS = 6

# Motor sits along machine 0° (pickA / +X). Corner weigh frames reach
# inward to r≈63; a 22.5° placement put a NEMA corner into the pickB
# frame. On a cardinal axis the side-station frames only come in to
# r=100.7, leaving ~17 mm to the motor body. Shaft points down, face
# at the pulley top. A flat of the NEMA square faces radially out so
# the body stays inside the track inner r=100.
MOTOR_ANGLE = 0.0               # machine degrees, along +X
NEMA_SIDE = 42.3
NEMA_HOLES = 31.0
NEMA_BODY = 40.0
NEMA_SHAFT_D = 5.0
NEMA_SHAFT_L = 22.0
NEMA_PILOT_D = 22.0
NEMA_PILOT_H = 2.0
PULLEY_H = 16.0
# Shaft down. t89u stack: pulley z 6-22 (belt at 7-15), 1 mm gap, mount
# plate z 23-29 under the motor, motor face z=29, body z 29-69, shaft end
# z=7 (inside the pulley bore). The old stack had the mount plate and
# pulley inside the motor body.
PULLEY_Z0 = 6.0
MOTOR_PLATE_T = 6.0
MOTOR_FACE_Z = PULLEY_Z0 + PULLEY_H + 1.0 + MOTOR_PLATE_T   # 29
MOTOR_BODY_Z0 = MOTOR_FACE_Z
MOTOR_BODY_Z1 = MOTOR_FACE_Z + NEMA_BODY  # 69
MOTOR_SCREW = "M3"              # NEMA face screws: M3x6 from below
MOTOR_SCREW_LEN = 6
MOTOR_LEG_W = 8.0
MOUNT_HUB_RELIEF_R = 41.0       # mount plate stays outside this radius
MOTOR_LEG1_DX = -17.0           # leg 1 at c0-17 (clears the Ø22 pilot slot)
# Leg 2 stands at STOOL_FOOT_R[1], so it shares a hole position with the
# stool feet and the two identical yokes carry one hole pattern.
MOTOR_SLOT_MIN = -1.0           # motor centre travel from MOTOR_C
MOTOR_SLOT_MAX = 4.0            # (belt tension: slide out, tighten)

# --- pedestal / spider (no added extrusion) --------------------------------
# A printed floor ring sits on the table inside the bottom rails. Four
# spider arms bolt to that ring and to the inner T-slots of the
# existing bottom rails. The arm bars sneak under the weigh bases
# (bases start at z=6) at z=0-5; each rail pad then rises to z=6-18
# so its M5 hits the T-slot at z=10, and is jogged along the rail
# past the side-station base (which is offset toward the 22.5° seam
# and ends ~69 mm from the station axis). A three-leg stool stands on
# the ring; the open bay faces the motor at 0°. A 2020 cross along X
# or Y would hit the weigh cells. Cut-list addition: none.
ARM_ANGLES = (22.5, 112.5, 202.5, 292.5)
ARM_Z0 = 0.0                    # on the table, under the weigh bases
ARM_Z1 = 5.0                    # 1 mm below the bases / ears at z=6
ARM_W = 24.0
ARM_T = ARM_Z1 - ARM_Z0
ARM_PAD_Z0 = 6.0
ARM_PAD_Z1 = 18.0               # covers the inner T-slot centre at z=10
ARM_PAD_TANG = 88.0             # pad centre along the +X rail (y), past
                                # the pickA base (y<=69)
ARM_PAD_INSET = 0.3             # leave the rail solid, clamp with the T-nut
ARM_PAD_W = 28.0
ARM_PAD_T = 8.0
RAIL_INNER = P.FRAME_INNER      # 180
ARM_R_END = RAIL_INNER / math.cos(math.radians(22.5))

# t89u: the separate floor ring is gone. It sat in the same z 0-5 plane as
# the yoke arcs (29,475 mm³ of overlap each), so the pair could not be
# assembled. Each yoke now carries a 180° floor arc (r 36-86) that does
# the ring's job: the stool legs, the motor-mount legs and the two rail
# arms all stand on / bolt into the two yokes. The yokes are identical
# (one rotated 180° is the other). Yoke 0 owns machine -55° .. 125°,
# yoke 1 owns 125° .. 305°. Floor screws are M3x20 from underneath
# through counterbored clearance holes into the thread-forming feet.
YOKE_ARC_R_IN = 36.0
YOKE_ARC_R_OUT = 90.0
YOKE_ARC_A0 = -55.0             # = 305°
YOKE_ARC_A1 = 125.0
YOKE_ARM_R0 = 62.0              # arm bars start here (inside the arc)
YOKE_SEAM_GAP = 0.4             # half-gap between the two yokes
FLOOR_SCREW = "M3"
FLOOR_SCREW_LEN = 20
FLOOR_CB_D = 6.4                # socket head Ø5.5 + clearance
FLOOR_CB_DEPTH = 3.2            # head 3.0 + 0.2; leaves 1.8 of the 5 mm
RING_FLOOR_Z1 = ARM_Z1          # stool and mount legs stand on the yoke top (z=5)

STOOL_Z0 = RING_FLOOR_Z1        # 5, sits on the yoke arcs
STOOL_Z1 = BEARING_Z0           # 93
STOOL_ID = 36.0
STOOL_OD = 70.0
STOOL_FLANGE_OD = 160.0
STOOL_FLANGE_ID = 115.0         # r=57.5, just outside the inner ring (r 56.25) so the
                                # flange carries only the outer ring (r 57.25-70)
STOOL_FLANGE_T = 8.0
# Three legs; the open bay faces the motor at 0°.
STOOL_LEG_ANGLES = (90.0, 180.0, 270.0)  # cardinals; open bay at 0° (motor)
STOOL_LEG_W = 16.0
STOOL_LEG_R_IN = 63.5           # = flange ID. The old 61 mm end put the leg top
                                # (z=93) under the rotating inner ring and the
                                # r=62 foot hole broke out of the leg end.
STOOL_LEG_R_OUT = 86.0          # leg end stands 6 mm beyond the flange edge
STOOL_FOOT_R = (68.0, 82.0)     # 2 x M3x20 per leg, 18 mm deep thread-forming

# Hub: tube through the 89 mm bore. A 16 mm lip inside the bore
# (r=43, shy of the 44.5 mm bore) is screwed to the deck with 8 x M3x20
# at r=38, down through the deck into 2.9 mm thread-forming holes in the
# lip. The bearing inner ring is screwed up into bosses on the deck top
# and the outer ring down into bosses under the stool flange, 4 x M4x20
# each, all thread-forming (no nuts).
HUB_OD = 86.0           # lip envelope (actual tube is narrower)
HUB_ID = 50.0           # through-bore of the hub
HUB_TUBE_OD = 74.0      # clears the motor inner face at r=40.7
HUB_TUBE_ID = 50.0
HUB_LIP_R = 43.0        # 1.5 mm shy of the 44.5 mm bore
HUB_LIP_T = 16.0                # M3x20: 4.8 mm through the deck + ~15 mm thread
HUB_FLANGE_Z1 = DECK_Z0         # lip against the deck underside, in the bore
HUB_DECK_PCD = 38.0             # M3 inside the bore; 3.3 mm wall to the lip
HUB_DECK_BOLTS = 8              # M3 through the quadrants into the hub
HUB_DECK_BOLT0 = 0.0            # first bolt at 0°; then every 45°
                                # (45° and 90° fall inside each quadrant,
                                # none sit on a 22.5° seam)

# --- home sensor -----------------------------------------------------------
# Unipolar hall (A3144 / AH3144, TO-92) on a bracket off a stool leg,
# reading a 6 x 3 mm neodymium in the hub. The sensor sits in a full-
# height fin on the 90° stool leg (no separate bracket). Home when the
# magnet is at machine 90° (load). Any equivalent unipolar hall works.
HALL_NAME = "A3144 / AH3144 unipolar hall, TO-92 (10-pack typical)"
HALL_ASIN = "B01N47P67U"        # common generic 10-pack; confirm before order
HALL_URL = "https://www.amazon.com/dp/B01N47P67U"
MAGNET_D = 6.0
MAGNET_T = 3.0
HALL_AIR_GAP = 3.8              # fin face to tube: r=40.8 clears the hub's belt flange (r=39.95)
                                # so the hub can be lowered past the fin; a 6x3 magnet still reads at 3.8 mm
HOME_MACHINE = 90.0             # load

# --- print -----------------------------------------------------------------
BED = P.BED_MAX


def machine_of_puck(k: int) -> float:
    """Machine angle of puck / hole k (0 = load at +Y = 90°)."""
    return (90.0 + 45.0 * k) % 360.0


def engagement(proc: float) -> float:
    """Cylinder-in-collar overlap at process angle `proc`, mm."""
    zi = C.z_interface(proc)
    zt = C.z_cyl_top(proc)
    return min(zt, COLLAR_Z1) - max(zi, COLLAR_Z0)
