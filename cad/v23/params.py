"""v2.3 printed-base parameters. All linear units mm, angles degrees.

Datum: turntable centre is the origin. +X right, +Y back, +Z up.
z = 0 is the top face of the rotating deck.
"""
from __future__ import annotations

import math

# --- printer --------------------------------------------------------------
BED_MAX = 290.0          # K1 Max 300 with margin
PRINT_CLR = 0.30         # general PETG clearance

# --- frame / planform (from v2.2 / concept) --------------------------------
FRAME_W = 500.0
FRAME_D = 490.0
DECK_T = 10.0
DECK_RO = 196.0          # Ø 392
DECK_RI = 78.0           # bolts onto the hub flange
RG = 134.0
SLEEVE_ID = 93.5
SLEEVE_SKIRT = 12.0
SLEEVE_CHAMFER = 3.0
N_STATIONS = 8

# --- cam / carriage (LEVEL_PUCK.md) ----------------------------------------
ALPHA = math.degrees(44.0 / RG) / 2.0   # 9.405...
THETA_WB = 2.0 * ALPHA                  # 18.81
WB = 44.0
TRACK_OFFSET = 40.0                     # z_track = z_puck_top - 40
RAIL_W = 7.0
RAIL_GAP = 3.0                          # between adjacent lane centres: 10 mm
LANES = {                               # name -> radius
    "IL": 114.0,  # inner leading
    "IT": 124.0,
    "OL": 144.0,
    "OT": 154.0,
}
GUIDE_R = 106.0                         # inner guide wall, running face
GUIDE_T = 3.0
TRACK_R_IN = 100.0                      # sector inner edge
TRACK_R_OUT = 168.0                     # sector outer edge (flange)
RAIL_H_MIN = 8.0                        # rail top above sector floor at lowest cam
FLOOR_T = 5.0                           # track-sector floor thickness
WEIGH_GAP = 1.2
PAD_ARC = 20.0                          # pad length along the arc, mm
PAD_W = 7.0

# cam knots: process-angle deg, z_puck_top mm
KNOTS = (
    (0, -6), (6, -6),
    (39, 12), (51, 12),
    (84, 22), (96, 22),
    (129, 14), (141, 14),
    (174, 24), (276, 24),
    (309, 10), (321, 10),
    (354, -6), (360, -6),
)

# z of lowest / highest rail top
Z_RAIL_LO = -6 - TRACK_OFFSET    # -46
Z_RAIL_HI = 24 - TRACK_OFFSET    # -16
# sector floor top sits RAIL_H_MIN below the lowest rail
Z_FLOOR_TOP = Z_RAIL_LO - RAIL_H_MIN     # -54
Z_FLOOR_BOT = Z_FLOOR_TOP - FLOOR_T      # -59
Z_BASE_TOP = Z_FLOOR_BOT                 # sectors sit on the base
BASE_T = 10.0
Z_BASE_BOT = Z_BASE_TOP - BASE_T         # -69

# --- hub / bearing / drive (v2.2 lazy-susan + GT2, new stack) --------------
LS_SIZE = 152.0
LS_H = 8.0
LS_HOLE_TOP = 105.0      # rotating-side hole square (MEASURE YOURS)
LS_HOLE_BOT = 128.0      # fixed-side hole square (MEASURE YOURS)
LS_HOLE_D = 5.4          # M5 clearance through the printed parts
HUB_T = 10.0
HUB_RO = 90.0
HUB_RI = 28.0            # cable / access hole
# hub sits under the deck: top of hub at z = -DECK_T = -10, bottom at -20
Z_HUB_TOP = -DECK_T
Z_HUB_BOT = Z_HUB_TOP - HUB_T
Z_LS_TOP = Z_HUB_BOT
Z_LS_BOT = Z_LS_TOP - LS_H
RISER_H = Z_LS_BOT - Z_BASE_TOP          # 31 mm
Z_RISER_TOP = Z_LS_BOT
Z_RISER_BOT = Z_BASE_TOP
GT2_TEETH = 270
GT2_PITCH = 2.0
GT2_RING_RP = GT2_TEETH * GT2_PITCH / (2 * math.pi)  # 85.94
MOTOR_ANG = -120.0
MOTOR_CD = 130.8
NEMA_BOLT = 31.0
NEMA_BORE = 22.5
NEMA_BODY = 42.3

# --- load cell TAL220 ------------------------------------------------------
LC_LEN, LC_W, LC_H = 80.0, 12.7, 12.7
LC_HOLE_INSET = 5.0
LC_HOLE_SP = 15.0
LC_SCREW_D = 4.4         # M4 — the cell is tapped M4; do not substitute #8

# --- puck -----------------------------------------------------------------
PUCK_D = 90.0
WELL_TOP_D = 76.0
WELL_BOT_D = 52.0
WELL_H = 22.0
BODY_H = 28.0
CHASSIS_H = 8.0
WHEEL_OD, WHEEL_ID, WHEEL_T = 16.0, 5.0, 5.0   # 625ZZ
ROLLER_OD, ROLLER_ID, ROLLER_T = 10.0, 3.0, 4.0  # 623ZZ
FORK_T = 3.0
FORK_GAP = WHEEL_T + 0.4
AXLE_D = 5.0

# --- fasteners (imperial machine screws for printed joints) ---------------
# clearance, tap, nut AF, nut thickness, recommended trap depth
SCREWS = {
    "6-32": dict(clr=3.6, tap=2.85, af=7.94, nut_t=2.4, trap_h=3.2, head=6.9),
    "8-32": dict(clr=4.3, tap=3.45, af=8.73, nut_t=3.2, trap_h=3.8, head=8.2),
    "10-24": dict(clr=5.0, tap=3.80, af=9.53, nut_t=3.2, trap_h=3.8, head=9.7),
    "M3":   dict(clr=3.4, tap=2.50, af=5.50, nut_t=2.4, trap_h=3.0, head=5.7),
    "M4":   dict(clr=4.4, tap=3.30, af=7.00, nut_t=3.2, trap_h=3.6, head=7.2),
    "M5":   dict(clr=5.4, tap=4.20, af=8.00, nut_t=4.0, trap_h=4.4, head=9.0),
}

# --- stations, process -> machine ----------------------------------------
# process 0 = load = machine +90° (+X). machine 0 = front = -Y.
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


def proc_to_machine(proc: float) -> float:
    return (proc + 90.0) % 360.0


def machine_to_proc(machine: float) -> float:
    return (machine - 90.0) % 360.0


def station_machine(i: int) -> float:
    return proc_to_machine(STATIONS[i]["proc"])


# Joints sit mid-ramp / mid-plateau-gap: 22.5 + 45 k, in PROCESS degrees.
# Each track/deck sector is centred on a station and runs process
# (station-22.5) .. (station+22.5).
def sector_proc_range(i: int) -> tuple[float, float]:
    c = STATIONS[i]["proc"]
    return (c - 22.5) % 360.0, (c + 22.5) % 360.0
