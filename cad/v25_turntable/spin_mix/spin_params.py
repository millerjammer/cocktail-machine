"""Spin-mix station parameters (t199).  mm, machine coords (z = 0 counter top, +y = back, front/guest = -y).
Station B (150 deg) = software 'stir' station (config.py stations: load 0, ice 2, pour 3, stir 4 -> 4 x 60 deg CCW from S)."""
import math
import sys
sys.path.insert(0, "/workspace/cocktail-machine/cad/v25_turntable/detail")
import dparams_v25 as D

STATION = "B"
A_ST = D.STATIONS[STATION]                      # 150 deg

def vec(a, r=1.0):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

def add(p, q, k=1.0):
    return (p[0] + k * q[0], p[1] + k * q[1])

# ---- deck rollers: Jim's owned GT2 20T toothless idlers (5 mm bore, flanged), on M5 screws self-tapped into the 4 mm deck
IDLER_FL_D = 18.0          # flange OD (MEASURE: drill positions depend on it)
IDLER_BELT_D = 12.0
IDLER_W = 8.5              # flange to flange
IDLER_FL_T = 1.0
WASHER_T = 1.0             # M5 washer under the idler (inner race clamps on it; flanges clear the deck)
ROLLER_HALF = 30.0         # rollers at +-30 deg from the pocket's inward direction (60 deg apart)
ROLLER_INTO = 0.8          # roller contact circle sits 0.8 mm inside the existing Ø91.2 pocket wall
R_CONTACT = D.HOLE_D / 2 - ROLLER_INTO          # 44.8 from the pocket centre
R_AXIS = R_CONTACT + IDLER_FL_D / 2             # 53.8
DRILL_D = 4.9              # M5 self-tap (Jim's rule); #10 drill = 4.91 mm
PUCK_R = 45.0
# puck pushed onto the two rollers moves OUT by this much from the pocket centre
PUCK_SHIFT = (PUCK_R - R_CONTACT) / math.cos(math.radians(ROLLER_HALF))   # 0.23

def roller_xy(a_station, side):
    cx, cy = vec(a_station, D.R_ST)
    ax, ay = vec(a_station + 180.0 + side * ROLLER_HALF, R_AXIS)
    return cx + ax, cy + ay

Z_ROLL0 = D.Z_UD1 + WASHER_T                     # 144.2 idler bottom
Z_ROLL1 = Z_ROLL0 + IDLER_W                      # 152.7

# ---- drive wheel (printed) with 2 x O-ring tyre (44 ID x 3.5 CS NBR; inch equivalent AS568-224 = 44.04 x 3.53)
ORING_ID, ORING_CS = 44.0, 3.5
GROOVE_ROOT_D = 45.5        # 3.4 % stretch
WHEEL_FL_D = 50.0
TIRE_OD = GROOVE_ROOT_D + 2 * 3.45               # ~52.4 (CS thins a little when stretched)
TIRE_R = TIRE_OD / 2
WHEEL_H = 13.5
COLLAR_D, COLLAR_H = 18.0, 6.0
SHAFT_D, SHAFT_FLAT = 5.15, 4.65                 # 5 mm D shaft (0.5 mm flat), printed slightly loose
# ---- pancake NEMA17 (42 x 42 x ~23, 5 mm D shaft >= 20 mm, M3 on 31 mm square, Ø22 pilot)
PAN_SIDE, PAN_H = 42.3, 23.0
PAN_HOLES = 31.0
PAN_PILOT_D, PAN_PILOT_H = 22.0, 2.0
PAN_SHAFT_L = 20.0

# ---- swing arm / base heights
Z_FOOT0, Z_FOOT1 = D.Z_RAIL1, D.Z_RAIL1 + 6.0    # foot plate on the -x rail top: 100-106
Z_COL1 = 134.0                                   # pivot column shoulder (the arm rests on it)
SLEEVE_D, SLEEVE_PROUD = 9.0, 0.3                # printed pivot sleeve on the column, through the arm, 0.3 proud: the screw clamps the sleeve, not the arm
Z_ARM0, Z_ARM1 = 134.0, 139.0                    # arm plate, turns on the column sleeve
Z_MOTOR_FACE = Z_ARM0                            # motor hangs under the arm, face up
Z_WHEEL0 = Z_ARM1 + 1.0                          # collar 140-146, wheel 146-158
Z_SPRING = (Z_ARM0 + Z_ARM1) / 2                 # 136.5

# ---- plan geometry
U = vec(A_ST)                    # outward radial at the station
TB = vec(A_ST - 90.0)            # tangential (toward the back / +y for station B)
C_PUCK = vec(A_ST, D.R_ST + PUCK_SHIFT)
W_E = add(C_PUCK, U, PUCK_R + TIRE_R)            # wheel axis, engaged
ARM_L = 40.0
P = add(W_E, TB, ARM_L)                          # pivot (wheel moves radially at contact)
TAB_ANG = 110.0                                  # tab direction from the pivot (engaged)
TAB_L = 24.0
PIN_D, PIN_Z1 = 10.0, 149.0
HOOK_OFF = 9.0                                   # spring hook hole, sideways from the pin (perp. to the tab)
SPRING_LEN = 26.0                                # hook hole -> anchor post centre, engaged
PARK_DEG = -15.0                                 # arm swing to park (CW from above)
# servo (MG996R-class standard servo) on the foot, shaft at H
HORN_L = 26.0                                    # contact radius on the horn
H = add(P, vec(TAB_ANG), TAB_L + HORN_L)
SERVO_YAW = 90.0                                 # body runs from the shaft toward +y
SV_L, SV_W, SV_H = 40.7, 19.7, 37.0
SV_SHAFT_FROM_END = 10.0
SV_FL_L, SV_FL_T, SV_FL_Z = 54.0, 2.5, 26.5      # flange length, thickness, height of its underside above the body bottom
SV_HOLE_SP_L, SV_HOLE_SP_W = 48.0, 10.0
Z_SV0 = Z_FOOT0 + 1.0                            # servo body sits in a pocket, 1 mm floor
Z_HORN0, Z_HORN1 = Z_SV0 + 41.0, Z_SV0 + 44.5

M5_TNUT_Y = (124.0, 222.0)                       # foot -> rail top T-slot (x = -160)
RAIL_XC = -(D.Y_RAIL_X[0] + D.Y_RAIL_X[1]) / 2   # -160
