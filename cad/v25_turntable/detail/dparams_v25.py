"""v2.5 turntable detail design (B2v3 -> buildable).  All dimensions in mm, z=0 = counter top."""
import math

# ---- frame (owned H-ring + 80 mm risers as legs) ---------------------------
Z_LEG1 = 80.0                  # legs z 0-80
Z_RAIL0, Z_RAIL1 = 80.0, 100.0 # H-ring rails
STICK_Y = 81.0                 # 2 cross sticks (uncut 300) BETWEEN the Y rails, coplanar at z 80-100 (t166 as-built)
Z_ST0, Z_ST1 = 80.0, 100.0     # was 100-120: Jim butted the 300s between the 400s, all in one plane
MAST_Y1 = 270.0

# ---- stations / pucks -------------------------------------------------------
N_CUPS, R_ST, OD = 6, 119.0, 280.0
STATIONS = {"N": 90.0, "S": 270.0, "A": 30.0, "B": 150.0, "C": 210.0, "D": 330.0}
WEIGHED = ("N", "S")
HOLE_ANGLES = [90.0 + 60.0 * k for k in range(N_CUPS)]
N_S_CELL_YAW = 14.0
CELL_OFFSET = 7.0             # loaded pair 0..10 mm past the station centre: fixed-end heads clear the pad cone            # N/S cells rotated so the fixed pair dodges the edge holes

# ---- lower disc (fixed), 8 mm ----------------------------------------------
Z_LD0, LD_T = 120.0, 8.0       # t166: disc STAYS at z 120 (already printed). 20 mm spacers sit on the now-coplanar sticks
Z_LD1 = Z_LD0 + LD_T           # 128 disc top = pad top = puck floor
FL_D, RELIEF_D, RELIEF = 70.0, 96.0, 0.5
CB_D, STEM_D, THRU_D = 72.0, 64.0, 66.0
STOP_GAP = 0.5
Z_RELIEF = Z_LD1 - RELIEF      # 127.5
Z_FL_UNDER = Z_LD1 - 3.0       # 125 cap underside (cap 3 mm)
Z_LEDGE = Z_FL_UNDER - STOP_GAP  # 124.5 overload ledge
LD_HOLE = 115.0                # centre hole (hub tube + belt flange pass)
BR_OUT_PCD, BR_IN_PCD = 127.0, 100.0
LD_STICK_SCREWS = [(sx * 45.0, sy * STICK_Y) for sx in (-1, 1) for sy in (-1, 1)]

# ---- bearing / spacer / upper disc -----------------------------------------
Z_BR0, Z_BR1 = Z_LD1, Z_LD1 + 10.0          # 128-138
SPACER_T = 1.2
Z_UD0 = Z_BR1 + SPACER_T                    # 139.2
UD_T = 4.0                                  # t111: 6 -> 4 with 6 mm top ribs
Z_UD1 = Z_UD0 + UD_T                        # 145.2
BOSS_OD, BOSS_ID, BOSS_T = 112.0, 56.0, 7.0  # t111: boss carries the hub M3s too # annular boss on top for the M4 inner-ring taps
HOLE_D = 91.2

# ---- 12 future-expansion holes (M4 countersunk, PCD 260 = 10 mm from the Ø280 edge)
EXP_PCD = OD - 20.0
EXP_SPLIT = 4.0
EXP_ANGLES = sorted([(a0 + s * EXP_SPLIT) % 360 for a0 in (0, 60, 120, 180, 240, 300) for s in (-1, 1)])  # EXP_SPLIT below

# ---- GT2 drive --------------------------------------------------------------
RING_T, PINION_T = 120, 20
RATIO = RING_T / PINION_T
BELT_LEN = 280.0
RING_PD = RING_T * 2 / math.pi       # 76.39
PIN_PD = PINION_T * 2 / math.pi      # 12.73
def _center(L, d1, d2):
    b = L - math.pi * (d1 + d2) / 2
    return (b + math.sqrt(b * b - 2 * (d2 - d1) ** 2)) / 4
MOTOR_C = _center(BELT_LEN, PIN_PD, RING_PD)   # ~61.8
TENSION = 5.0                                   # +-5 mm slot travel
Z_BELT0, Z_BELT1 = 105.0, 111.0
Z_HUB0 = 103.0                                  # bottom flange 103-105 (on the bed)
HUB_TUBE_OD, HUB_ID = 72.0, 60.0
HUB_FL_D = 80.0
HUB_SCREW_R = 33.0

# ---- motor (Jim: 42 mm square, M3 on 30 mm square; standard 31) ------------
NEMA_SIDE, NEMA_BODY = 42.0, 40.0
NEMA_HOLES = (30.0, 31.0)
PILOT_D = 22.0
Z_FACE = 90.0
Z_MP0, Z_MP1 = 86.0, 96.0                 # t166: 10 mm plate between the coplanar sticks (inner faces), z 86-96
Z_PUL0, Z_PUL1 = 97.0, 113.0

# ---- cup / nozzle -------------------------------------------------------------
WELL_FLOOR_T, CUP_H = 3.5, 70.1
Z_ARM0 = Z_LD1 + WELL_FLOOR_T + CUP_H + 20.0    # 221.6

# ==== t111 revision ==========================================================
# station hole with a 45 deg overload cone (lower disc prints TOP-DOWN, ribs up)
ST_R = 48.5                    # Ø97 top bore (already-printed lower disc, unchanged)
ST_Z_CONE = Z_LD0 + 6.0        # cone Z_LD0 -> +6 (r 42.5 -> 48.5), bore +6 -> +8; follows the 20 mm drop
PAD_GAP = 0.5                  # plug seating (and the original pad cone gap, pre-t146)
PAD_RIM_SHRINK = 1.0           # t144/t145: weigh pad cap radius shrink only, Ø96 → Ø94 (plugs stay Ø96)
PAD_CONE_GAP = 1.5             # t146: pad cone radial & vertical stop, matches cap-to-bore gap
PAD_UNDER_RELIEF = 1.0         # t137: underside thinned 1 mm (clears the cross stick and the cell)
PAD_SCREW_RECESS = 3.0         # t137: M4 flat heads sit 3 mm below the pad top
CELL_SPACER_T = 4.0            # default assembly spacer
CELL_SPACER_T_ALT = 5.0        # optional shim, exported as a separate STEP
RIB_W = 4.0
LD_RIB_H = 6.0                 # lower disc ribs hang z 114-120 (belt top 111, pulley top 112)
UD_RIB_H = 8.0                 # upper disc ribs on top, z 143.2-151.2
UD_RIB_W = 6.0
WEB_ANGLES = [0.0, 60.0, 120.0, 180.0, 240.0, 300.0]

# ==== t113 frame (Jim: 400 mm side rails run front-to-back and extend out the back to carry the electronics box)
Y_RAIL_X = (150.0, 170.0)      # t166: 300 mm BETWEEN the 400 mm sides; rails x = +-(150..170), 320 c/c, 340 outside, z 80-100
Y_RAIL_Y = (-130.0, 270.0)     # front end -130, rear overhang to +270 (box zone y 170-270)
TIE_F = (-150.0, -130.0)       # front tie 2020 x 300, ends butt the rail inner faces, also butts the rail front ends
TIE_R = (270.0, 290.0)         # rear tie 2020 x 300 between the 2040 uprights, butts the rail rear ends
LEG_FY = (-130.0, -110.0)      # 80 mm legs under the four rail ends
LEG_RY = (250.0, 270.0)
UPR_X = (150.0, 170.0)         # t166: same x as the rails (flush at the rear corners); inner span still 300
UPR_Y = (270.0, 310.0)
SHELF_Z = (150.0, 170.0)       # 2 x 2020 x 300 pump-shelf beams between the uprights (y 270-290, 290-310); z unchanged (disc stayed at 120)
BRIDGE_Z0 = Z_ARM0 + 12.0      # dispense bridge beam y 270-290, z 233.6-253.6
MAST_Y0 = 270.0                # arm ear bolts to the bridge's front face (y = 270)

FR_HW = 150.0                  # half length of every 300 mm cross member (sticks, ties, shelf beams, bridge)

# ---- electronics: RESERVED SPACE only (t135). Box not designed yet. Walls included in the envelopes.
ZONE_T = ((-148.0, 148.0), (213.0, 270.0), (0.0, 124.0))   # tall part: PSU on edge (115 tall); t166 widened to the new inner span (rails at +-150); t167 HX711s left the box
ZONE_L = ((-148.0, 148.0), (105.0, 213.0), (0.0, 70.0))    # low part (under the lower disc rim): Octopus, Pi, boost; t167 HX711s left the box
# t163 (COC-25): Jim's MOSFET boards no longer sit in a bay under the shelf; they hang on the OUTER faces of the two
# 2040 uprights (see the MOSFET CARRIER block below). The old ZONE_M reservation is removed.

# ---- t163/t165 PUMP WALL (rev2): one printed vertical wall on the REAR face of the rear shelf beam (y = 310), 8 pumps.
# Flanges + heads + tube ports face FORWARD (toward the turntable) on the wall's front face, in the open over / under the beams.
# Motors poke BACK through the wall, over / under the beams, toward the bottles. Wall stays on the rear beam so the little
# pump heads (y 283-307) stay 13 mm behind the electronics reservation (y 270) and do not enter zone T.
PW_HW = 144.0                  # wall half width (288 wide, fits the 290 K1 Max limit)
PW_Y0 = MAST_Y0 + 40.0         # 310: rear face of shelf_beam_r (beams y 270-310)
PW_T = 8.0                     # wall thickness
PW_Y1 = PW_Y0 + PW_T           # 318: pump flanges sit on this face, heads face +y
PW_Z = (96.0, 224.0)           # wall z span (128 tall); covers both flange rows after the t165 flip
PW_M5_X = (-130.0, -60.0, 60.0, 130.0)   # 4 x M5 into T-nuts in the beam's rear slot, z = 160 (beam centre); x chosen so no tube barb stands in front of a screw
PW_M5_Z = 160.0                # beam centre
PW_CB_D, PW_CB_T = 10.4, 4.0   # M5 button-head counterbore on the rear face
M3_TAP, M3_CLR, PW_TAP_DEPTH = 2.9, 3.4, 7.0   # self-tap M3: 7 deep into the 8 mm wall (1 mm floor)

# BIG pumps (INTLLAB 170-460 mL/min, Jim: 4 x 3.43 mm holes on 55.9 x 37.1, motor Ø37.1). Body dims are ASSUMED from photos.
BIG_HOLES = (55.9, 37.1)
BIG_MOTOR_D, BIG_MH_D = 37.1, 40.0       # motor, wall hole
BIG_FLANGE = (63.0, 45.0, 4.0)           # x, z, thickness (assumed)
BIG_HEAD_D, BIG_HEAD_L = 52.0, 30.0
BIG_MOTOR_L = 62.0                       # flange back face to the motor's rear end (assumed)
BIG_XC = (-99.0, -33.0, 33.0, 99.0)      # pitch 66 (flange 63)
BIG_ZC = 197.0                           # t165 flip: Ø52 head clears the beam top (head bottom 171, beam top 170) by 1 mm

# LITTLE pumps (INTLLAB 3 x 5 tube, Jim: 2 x 3.43 mm holes 48.9 apart, motor Ø29.0). Body dims ASSUMED.
SM_HOLES = 48.9
SM_MOTOR_D, SM_MH_D = 29.0, 32.0
SM_FLANGE = (59.0, 45.0, 3.0)
SM_HEAD_D, SM_HEAD_L = 36.0, 24.0
SM_MOTOR_L = 43.0                        # incl. solder lugs
SM_XC = (-105.0, -35.0, 35.0, 105.0)     # pitch 70 (flange 59)
SM_ZC = 120.0                            # t165 flip: flange + barbs stay under the beam (barb tip 148, beam bottom 150); head bottom 102 clears the rear tie (z 100) by 2 mm

# tube barbs (ASSUMED): little pump 2 parallel barbs on the head top, 14 apart; big pump 2 barbs, 18 apart (8 mm hose, adapt to 3 x 5)
SM_BARB_DX, BIG_BARB_DX, BARB_D, BARB_L = 7.0, 9.0, 8.0, 10.0
TUBE_D = 5.0                             # 3 x 5 silicone: OD 5

# ---- t163 MOSFET CARRIER (x2, one per 2040 upright, bolted to the uprights' OUTER x faces, 2 x 2 M5 into the 2 T-slots)
# Board = 4-channel opto MOSFET module, 56 x 50 mm (listing: "56 x 50 x 10 mm"), two M3 holes ASSUMED 33 mm apart, 5 mm from an edge.
MB_L, MB_W, MB_T = 56.0, 50.0, 1.6       # along the terminal rows (z), between them (y), pcb thickness
MB_CARRIER = (76.0, 84.0, 6.0)           # y, z, plate thickness (x)
MB_ZC = 174.0                            # carrier centre height on the upright
MB_PAD_H = 5.0                           # standoff height (solder leads clear)
MB_HOLE_DU, MB_HOLE_EDGE = 33.0, 5.0     # assumed hole spacing and distance from the bottom (v) edge
MB_SLOT_L = 10.0                         # tapped slot length (± 5 mm of hole position error)

BOTTLE_ROWS = (445.0, 535.0)   # t165: +30 mm so the Ø80 bottle fronts (y 405) clear the assumed 62 mm big-motor ends (y 372) by 33 mm


# ---- t167 HX711 DRIP HOOD (x6, one per station, bolted to the OUTER faces of the 2020 side rails)
# Board = Jim's measurement: 34.3 x 21.1 mm (1.35 x 0.832 in), 2 holes Ø2.54 (0.1 in) 15.24 mm (0.6 in) apart, 4.3 mm (0.17 in) from one short end.
HX_L, HX_W, HX_T = 34.3, 21.1, 1.6       # long (along the rail), short (in z), pcb thickness
HX_HOLE_SP, HX_HOLE_END = 15.24, 4.3     # hole spacing along the short axis; distance from one short end
HX_PIN_D, HX_PIN_H = 2.2, 5.5            # printed pins through the Ø2.54 holes (press + optional mushroom)
HX_SHLDR_D, HX_SHLDR_H = 4.4, 2.2        # shoulder stands the pcb off the plate for solder
HX_PLATE, HX_ROOF_T, HX_LIP, HX_WALL = 4.5, 3.0, 2.5, 2.2
HX_MY, HX_MZ, HX_OUT = 2.6, 1.6, 13.0    # y margin around the board, z margin above, roof past the board face
HX_M5_DY, HX_CB_T = 12.0, 3.0            # M5 from the hood centre along y; counterbore depth on the outer face
HX_SLOT_W, HX_SLOT_H = 8.0, 8.0          # downward U-slots in both end walls (cell in, Pi out)
# (sx, yc, station): +x rail = N, A, D; -x rail = S, B, C. S is shifted off the cell (y -119) so the 44 mm hood stays on the rail (y -130 to 270).
HX_PLACES = (
    (1, 119.0, "N"),
    (1, 59.5, "A"),
    (1, -59.5, "D"),
    (-1, -108.0, "S"),
    (-1, 59.5, "B"),
    (-1, -59.5, "C"),
)

# ---- t174 ELECTRONICS BOX rev2 (ebox_rev2.py): book box on the FRONT faces of the rear tie + front shelf beam,
# x +-138, y 150-270, z 1-218.5. Supersedes ZONE_T / ZONE_L and the in-box keep-outs (kept only for the old checks).
EBOX_X = 138.0

# ---- dispense head ------------------------------------------------------------
TUBE_OD = 5.0                  # Jim: 3 x 5 silicone (set 4.0 for 2 x 4)
TUBE_GRIP = 0.2                # hole = OD - grip
N_PORTS = 10                   # 8 pumps + 2 spare (9th / 10th) + 1 centre port
PORT_TILT = 6.0                # deg, converging toward the cup centre
import math as _m
PORT_R_TOP = max(15.0, (TUBE_OD + 5.3) / (2 * _m.sin(_m.pi / N_PORTS)))
HEAD_BODY_D = 2 * (PORT_R_TOP + TUBE_OD / 2 + 3.0)
HEAD_FL_D = HEAD_BODY_D + 18.0
HEAD_FL_T = 4.0
HEAD_DROP = 6.0                # body below the arm
TIP_L = 4.0
ARM_T = 12.0
HEAD_SCREW_Y = 119.0 + HEAD_FL_D / 2 - 5.0
