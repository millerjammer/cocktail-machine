"""COC electronics box rev4 (t204/t205/t210): full-size book lid that carries the control boards (converters + fuses stay in the
fixed half with the PSU); box moved to the BACK of the
vertical frame, lid facing the bottle area (Jim: "On the back of the vertical frame. It should open into the area for the
bottles. I will remove the bottles for service").

Why it moved: at the old spot (front of the back frame, behind the turntable) a full-height lid overlaps the back-station
puck / cup / weigh pad even when shut and hits the cups 1 deg into opening (see renders/ebox_rev4_fullheight_conflict.png).

Geometry is built in the rev3 LOCAL frame (lid face y 150, back plate y 270, bottom z 1, hinge on the lid's bottom edge) and
placed on the machine with  to_machine():  x' = -x,  y' = 650 - y,  z' = z + DZ.  So the lid faces +y (the bottles), the
back plate faces the pump motors, and local +x (IEC side) is machine -x.
t210 update (Jim): lid keeps its size; ALL power converters + fuses move to the fixed half next to the PSU; real connector
positions / plug keep-outs on the Octopus, Pi, PCA9685, Maestro and MOSFET boards; PCBs screwed through their own mounting holes
into printed self-tap bosses (M3 / M2.5 / M2, Jim-approved exception); Pi raised 12 mm so its microSD and USB can be reached with
the lid open; wire-routing test (plugs + bends + two service-loop bundles) through the whole swing.
Run: /tmp/cqenv/bin/python ebox_rev4.py        (checks + STEP + CSV + ebox_rev4_solids.pkl, ~10 min)
     /tmp/cqenv/bin/python ebox_rev4_render.py (renders, ~20 min)
"""
import math, csv, sys, pickle
from pathlib import Path
import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import model_detail as md
M = md.M
box, cyl = md.box, md.cyl
STEP, REN = md.STEP, md.REN

# ------------------------------------------------------------------ placement on the machine
Y_MAP, DZ = 650.0, 39.0          # back plate outer face local y 270 -> machine y 380 (8.0 mm behind the big-pump motors, y 372)
def to_machine(s):
    return s.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, Y_MAP, DZ))

# ------------------------------------------------------------------ parameters (mm, LOCAL frame, same as rev3)
EX = 138.0                 # half width (276)
W = 3.0                    # walls
Y_FRONT, Y_BACK, BACK_T = 150.0, 270.0, 6.0
Z_BOT, Z_FLOOR = 1.0, 4.0
Z_TOP = 218.5              # 217.5 tall, unchanged
Y_COVER = 208.0            # PSU cover front face (cover 208-212)
Z_SHELF0, Z_SHELF1 = 97.0, 100.0
Y_SHELF0 = 206.0           # rev4: shelf only under the PSU + cover (rev3 ran it to the lid)
HINGE_Y, HINGE_Z, KN_D = 155.5, 8.0, 11.0
HINGE_X = (-100.0, 100.0)
LID_X = EX - W - 0.5       # 134.5: lid sits between the side walls
LID_T, LID_BOT = 3.0, 2.5
LID_TOP = Z_TOP - 0.5      # 218.0: full height
YI = Y_FRONT + LID_T       # 153 lid inner face
PSU = (-126.0, 89.0, 213.0, 263.0, Z_SHELF1 + 0.5, Z_SHELF1 + 115.5)   # BOSYTRO 215 x 115 x 50 on edge, terminals at +x end
COVER_COLS = [(-131.0, 106.0), (131.0, 106.0), (-131.0, 209.0), (131.0, 160.0)]
IEC = (216.0, 263.5, 180.0, 207.5)    # +x side wall cutout (y, z) 47.5 x 27.5, snap-in C14 + switch + fuse
LATCH_X = (-110.0, 0.0)               # turn buttons in notches at the lid top edge
LATCH_Z = 211.0                       # pivot (M3x16 button, self-tap into the block)
HOLE_D = 25.4                         # 1 inch wire holes in the floor, under the PSU
HOLES_X = (-110.0, -65.0, -20.0, 25.0, 70.0)
HOLES_Y = 238.0
STOP_Y = 161.3                        # lid-open stop face (lid bottom edge lands here at ~91 deg)
BR_Y, BR_Z = 238.0, (35.0, 95.0)      # bracket screw bosses in both side walls (M5 self-tap 4.9)


# ------------------------------------------------------------------ screws / self-tap holes (t210: PCB screws, Jim-approved)
TAP = {"M3": 2.9, "M2.5": 2.2, "M2": 1.7}
CLR = {"M3": 3.4, "M2.5": 2.8, "M2": 2.4}
BOSS_D = {"M3": 7.0, "M2.5": 6.0, "M2": 5.0}

# ------------------------------------------------------------------ boards on the lid
# Each board: origin + mapping from board coords (u, v) [mm, from the board's own drawing] to lid (x, z) closed; pcb sits on bosses
# of height 'so' on the lid inner face (y 153).  Features: (name, u0, u1, v0, v1, height above pcb, plug: (dir, length) or None)
# dir is the direction the mating plug / wires leave in LID terms: '+y' (straight out of the board), '+x', '-x', '-z', '+z'.
def _map_oct(u, v):  return (-107.0 + u, 14.5 + v)        # Octopus V1.1 motor-header edge up, USB/SD edge (u = 160) toward +x
def _map_pi(u, v):   return (130.0 - u, 148.0 + v)        # Pi 4: microSD end (u = 0) at the lid's +x edge, USB/RJ45 end toward -x
def _map_pca(u, v):  return (-42.77 - u, 205.4 - v)       # PCA9685 rotated 180: servo headers on top, V+ terminal at the bottom
def _map_mae(u, v):  return (-36.0 + v, 180.0 + u)        # Maestro on its side: mini-USB end toward +x (toward the Pi USB-A)
def _map_mb1(u, v):  return (-105.0 + u, 122.0 + v)
def _map_mb2(u, v):  return (-32.0 + u, 122.0 + v)
def _map_hxj(u, v):  return (97.0 + u, 20.0 + v)

OCT_MOTOR_U = [23.0 + 15.8 * i for i in range(8)]
BOARDS = {
    # BTT Octopus V1.1 (BTT docs: 160 x 100, holes 150 x 90 = 5 mm in, M3); connector positions scaled from BTT's Octopus_CAD / Dimension drawings
    "octopus": dict(size=(160.0, 100.0), map=_map_oct, so=6.0, screw="M3", holes=[(5, 5), (155, 5), (5, 95), (155, 95)], color="octo",
        feats=[("MOTOR%d" % i, u - 5, u + 5, 93, 99.5, 7.0, ("+y", 10.0)) for i, u in enumerate(OCT_MOTOR_U)]
            + [("driver%d" % i, u - 7.6, u + 7.6, 62, 90, 20.0, None) for i, u in enumerate(OCT_MOTOR_U)]
            + [("power terminals (motor / main / bed / bed-out)", 0, 12, 10, 92, 15.0, ("-x", 22.0)),
               ("HE0-HE3 terminals (unused)", 20, 60, 0, 10, 12.0, None),
               ("fan / endstop / probe headers", 62, 140, 3, 25, 9.0, ("+y", 10.0)),
               ("MCU + bulk caps", 66, 100, 28, 60, 13.0, None),
               ("EXP1 / EXP2", 95, 130, 55, 68, 9.0, None),
               ("J28 Pi 5V/UART header", 139, 146, 72, 88, 9.0, ("+y", 10.0)),
               ("USB-C", 150, 161, 74, 83, 3.5, ("+x", 24.0)),
               ("microSD (TF)", 145, 160.5, 56, 68, 2.0, ("+x", 16.0)),
               ("USB-A host", 142, 162, 31, 45, 7.0, None),
               ("CAN RJ11", 148, 161, 13, 25, 12.0, None)]),
    # Raspberry Pi 4 B mechanical drawing: 85 x 56, holes 58 x 49 from (3.5, 3.5), M2.5
    "pi": dict(size=(85.0, 56.0), map=_map_pi, so=12.0, screw="M2.5", holes=[(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)], color="pi",
        feats=[("USB-A 2.0 x2", 70, 87.1, 2.5, 15.6, 16.0, ("-x", 30.0)), ("USB-A 3.0 x2", 70, 87.1, 20.4, 33.5, 16.0, ("-x", 30.0)),
               ("RJ45", 66, 87.1, 37.6, 53.9, 13.5, None), ("USB-C power", 7.6, 14.8, -1.2, 6.0, 3.3, ("-z", 25.0)),
               ("micro-HDMI 0", 22.5, 29.5, -1.2, 6.0, 3.0, None), ("micro-HDMI 1", 36.0, 43.0, -1.2, 6.0, 3.0, None),
               ("audio", 50.5, 57.5, -2.0, 12.0, 6.0, None), ("GPIO 2x20", 7.1, 57.9, 49.5, 54.5, 8.5, ("+y", 6.0)),
               ("microSD (underside) [open]", -2.5, 13.0, 22.0, 34.0, -1.5, ("+x", 14.0))]),
    # Adafruit 815 PCA9685: 62.23 x 25.4, 4 x D2.5 holes on 55.88 x 19.05, M2.5
    "pca9685": dict(size=(62.23, 25.4), map=_map_pca, so=6.0, screw="M2.5", holes=[(3.17, 3.18), (59.05, 3.18), (3.17, 22.23), (59.05, 22.23)], color="pca",
        feats=[("servo headers 16 x 3", 9.0, 53.2, 0.0, 7.6, 8.5, ("+y", 6.0)), ("V+ terminal", 26.0, 36.2, 17.5, 25.4, 10.0, ("-z", 9.0)),
               ("I2C/power header (in)", 0.0, 2.54, 4.5, 19.7, 8.5, ("+y", 6.0)), ("I2C/power header (out)", 59.7, 62.23, 4.5, 19.7, 8.5, None)]),
    # Pololu Micro Maestro 6-ch (USC02A): 21.6 x 31.2 per the earlier spec, 2 x D2.18 holes, M2
    "maestro": dict(size=(21.6, 31.2), map=_map_mae, so=6.0, screw="M2", holes=[(2.5, 28.7), (19.1, 13.3)], color="pca",
        feats=[("servo + power pins 6 x 3", 1.0, 20.6, 0.0, 9.0, 8.5, ("+y", 6.0)), ("mini-USB", 6.8, 14.8, 27.5, 32.2, 4.0, ("+x", 22.0))]),
    # Jim's 4-ch MOSFET boards 2.0 x 2.2 in; 2 x 0.125 in holes 1.285 in c-c, 0.2 in from one 2.0 in edge (Jim); terminal layout ASSUMED
    "mosfet_1": dict(size=(50.8, 55.88), map=_map_mb1, so=5.0, screw="M3", holes=[(25.4 - 16.32, 50.8), (25.4 + 16.32, 50.8)], color="mosfet",
        feats=[("4 x load terminals (2-pin 5.08)", 0.0, 7.6, 2.0, 42.6, 10.0, ("-x", 15.0)), ("power-in terminal", 0.0, 7.6, 43.5, 53.7, 10.0, ("-x", 15.0)),
               ("signal header IN1-4 / VCC / GND", 45.8, 50.8, 5.0, 25.0, 8.5, ("+y", 6.0)), ("MOSFETs", 12.0, 40.0, 5.0, 40.0, 18.0, None)]),
    "hx711_jct": dict(size=(35.0, 70.0), map=_map_hxj, so=5.0, screw="M3", holes=[(17.5, 4.0), (17.5, 66.0)], color="mod",
        feats=[("6 x 4-pin XH load-cell inputs", 27.0, 35.0, 8.0, 58.0, 7.0, ("+y", 10.0)), ("2x5 output header", 4.0, 17.0, 58.0, 64.0, 8.5, ("+y", 6.0))]),
}
BOARDS["mosfet_2"] = dict(BOARDS["mosfet_1"], map=_map_mb2)


def _feat_box(b, u0, u1, v0, v1, y0, y1):
    xs, zs = zip(*[b["map"](u, v) for u in (u0, u1) for v in (v0, v1)])
    return box(min(xs), max(xs), min(y0, y1), max(y0, y1), min(zs), max(zs))


def board_solids(name):
    """[(kind, name, solid, is_plug)] in LOCAL closed coords: pcb (with real holes), connectors, plug / finger keep-outs."""
    b = BOARDS[name]
    ypcb = YI + b["so"]
    L, Wd = b["size"]
    out = []
    pcb = _feat_box(b, 0, L, 0, Wd, ypcb, ypcb + 1.6)
    for hu, hv in b["holes"]:
        x, z = b["map"](hu, hv)
        pcb = pcb.cut(md.hcyl_y(CLR[b["screw"]], ypcb - 1, ypcb + 3, x, z))
    out.append((b["color"], name + "_pcb", pcb, False))
    for fn, u0, u1, v0, v1, h, plug in b["feats"]:
        y0, y1 = (ypcb + 1.6, ypcb + 1.6 + h) if h > 0 else (ypcb + h, ypcb)
        out.append(("conn", "%s:%s" % (name, fn), _feat_box(b, u0, u1, v0, v1, y0, y1), False))
        if plug:
            d, ln = plug
            xs, zs = zip(*[b["map"](u, v) for u in (u0, u1) for v in (v0, v1)])
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            if d == "+y":
                kp = box(x0, x1, y1, y1 + ln, z0, z1)
            elif d == "+x":
                kp = box(x1, x1 + ln, y0, y1 + 0.5, z0, z1)
            elif d == "-x":
                kp = box(x0 - ln, x0, y0, y1, z0, z1)
            elif d == "-z":
                kp = box(x0, x1, y0, y1, z0 - ln, z0)
            out.append(("plug", "%s:%s plug" % (name, fn), kp, True))
    return out


def all_lid_boards():
    r = []
    for n in BOARDS:
        r += board_solids(n)
    return r


SCREWS = []   # filled by lid(): (board, size, length, count)

# ------------------------------------------------------------------ power bay in the fixed half (t210): on the back plate, below the PSU shelf
YB_IN = Y_BACK - BACK_T                         # 264, back-plate inner face; modules stand toward -y
EA = (5.0, 37.0, 40.0, 86.0)                    # EA120-12V body 32 (x) x 46 (z) x 18 (y), terminal ends up / down
BUCK5 = (-70.0, -7.0, 62.0, 89.0)               # 24->5 V Pi buck 63 x 27 x 20 (body-held pocket + 1 tie)
SERVO6 = (-70.0, -29.4, 28.0, 53.4)             # 24->6 V servo regulator 40.6 x 25.4 x 15 (pocket + 1 tie)
FUSE4 = (45.0, 120.0, 57.0, 95.0)               # 4-way blade fuse block 75 x 38 (2 x M3, holes ASSUMED 65 apart)
FUSE10 = (45.0, 110.0, 34.0, 46.0)              # 10 A inline ATC holder on the EA120 +12 V lead (2 tie saddles)


def _pocket(p, rect, h, wall=2.0, ledge=True, tie=True):
    """body-held pocket on the back plate: 2 side walls + bottom ledge, 1 zip tie round body + walls through the plate."""
    x0, x1, z0, z1 = rect
    for xa, xb in ((x0 - wall - 0.3, x0 - 0.3), (x1 + 0.3, x1 + wall + 0.3)):
        p = p.union(box(xa, xb, YB_IN - h, YB_IN + 0.1, z0 - (2.0 if ledge else 0), z1))
    if ledge:
        p = p.union(box(x0 - 0.3, x1 + 0.3, YB_IN - h, YB_IN + 0.1, z0 - 2.0, z0))
    if tie:
        zc = (z0 + z1) / 2
        for xs in (x0 - wall - 4.0, x1 + wall + 1.0):
            p = p.cut(box(xs, xs + 3.0, YB_IN - 1, Y_BACK + 1, zc - 2.5, zc + 2.5))
    return p


def power_bay(p):
    # EA120-12V: rev3 cradle turned upright on the back plate: rails 14 high, bottom ledge, 2 rest pads 3 high, tie + vents through the plate
    x0, x1, z0, z1 = EA
    p = _pocket(p, EA, 14.0, wall=3.0)
    for zc in (z0 + 5, z1 - 5):
        p = p.union(box(x0 + 1, x1 - 1, YB_IN - 3.0, YB_IN + 0.1, zc - 3, zc + 3))
    for zs in (z0 + 14, z1 - 14):
        p = p.cut(box(x0 + 8, x1 - 8, YB_IN - 1, Y_BACK + 1, zs - 3, zs + 3))
    p = _pocket(p, BUCK5, 8.0)
    p = _pocket(p, SERVO6, 6.0)
    x0, x1, z0, z1 = FUSE4
    holes = []
    for hx in ((x0 + x1) / 2 - 32.5, (x0 + x1) / 2 + 32.5):
        p = p.union(md.hcyl_y(7.0, YB_IN - 3.0, YB_IN + 0.1, hx, (z0 + z1) / 2))
        holes.append(md.hcyl_y(2.9, YB_IN - 4.0, YB_IN + 4.0, hx, (z0 + z1) / 2))
    for h in holes:
        p = p.cut(h)
    x0, x1, z0, z1 = FUSE10
    for xc in (x0 + 8, x1 - 8):
        for zs in (z0 - 3.5, z1 + 0.5):
            p = p.cut(box(xc - 2.0, xc + 2.0, YB_IN - 1, Y_BACK + 1, zs, zs + 3.0))
    return p


def vis_power():
    v = []
    x0, x1, z0, z1 = EA;     v.append(("mod", "homelylife_ea120_12v_10a", box(x0, x1, YB_IN - 21.0, YB_IN - 3.0, z0, z1)))
    x0, x1, z0, z1 = BUCK5;  v.append(("mod", "buck_24_5v_pi", box(x0, x1, YB_IN - 20.0, YB_IN, z0, z1)))
    x0, x1, z0, z1 = SERVO6; v.append(("mod", "servo_reg_6v", box(x0, x1, YB_IN - 15.0, YB_IN, z0, z1)))
    x0, x1, z0, z1 = FUSE4;  v.append(("mod", "fuse_block_4way", box(x0, x1, YB_IN - 33.0, YB_IN - 3.0, z0, z1)))
    x0, x1, z0, z1 = FUSE10; v.append(("mod", "inline_fuse_10a", md.hcyl_x(12.0, x0, x1, YB_IN - 7.0, (z0 + z1) / 2)))
    return v

TIE_L = (-131.0, -112.0)      # left service-loop bundle tie slots (lid z 22-26, floor y 176-185); crossing outside the -x knuckle pair
TIE_C = (57.0, 79.0)          # centre bundle (load cells + Pi 5 V)


def prism_yz(pts, x0, x1):
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def lid_boss(x, z, h, d=7.0, tap=2.9, depth=8.0):
    """standoff on the lid inner face (axis +y; vertical in print, lid prints outer face down)"""
    return md.hcyl_y(d, YI - 0.1, YI + h, x, z), md.hcyl_y(tap, YI + h - depth, YI + h + 1, x, z)


def lid_peg(x, z, h, peg_d, peg_h=3.6, d=5.0):
    return md.hcyl_y(d, YI - 0.1, YI + h, x, z).union(md.hcyl_y(peg_d, YI + h - 0.1, YI + h + peg_h, x, z))


# ------------------------------------------------------------------ fixed half: PSU + IEC + power bay (converters / fuses)
def fixed_box():
    yb = Y_BACK - BACK_T
    p = box(-EX, EX, yb, Y_BACK, Z_BOT, Z_TOP)                                     # back plate
    p = p.union(box(-EX, EX, 164.0, yb + 0.1, Z_BOT, Z_FLOOR))                     # floor
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - W), sx * EX))
        p = p.union(box(xa, xb, Y_FRONT, Y_BACK, Z_BOT, Z_TOP))                    # full-height side walls
    p = p.union(box(-EX, EX, YI + 0.5, Y_BACK, Z_TOP - W, Z_TOP))                  # top wall, behind the lid
    p = p.union(box(-EX, EX, Y_SHELF0, yb + 0.1, Z_SHELF0, Z_SHELF1))               # PSU shelf (rear 58 mm only)
    for s in HINGE_X:
        for xa, xb, dh in ((s - 16, s - 6, 3.4), (s + 6, s + 16, 2.9)):
            k = md.hcyl_x(KN_D, xa, xb, HINGE_Y, HINGE_Z)
            zt_ = HINGE_Z + KN_D / 2
            web = prism_yz([(HINGE_Y, Z_BOT), (HINGE_Y, zt_), (HINGE_Y + 2, zt_), (HINGE_Y + 2 + zt_ - Z_FLOOR, Z_FLOOR),
                            (HINGE_Y + 2 + zt_ - Z_FLOOR + 0.5, Z_FLOOR), (HINGE_Y + 2 + zt_ - Z_FLOOR + 0.5, Z_BOT)], xa, xb)
            p = p.union(k).union(web)
            p = p.cut(md.hcyl_x(dh, xa - 1, xb + 1, HINGE_Y, HINGE_Z))
    for xa, xb in ((-80.0, 45.0), (120.0, 130.0)):                                 # lid-open stop lip (gaps where the bundles cross)
        p = p.union(box(xa, xb, STOP_Y, 164.1, Z_BOT, Z_FLOOR))
    holes = []
    for xs in (PSU[0] - 3, PSU[1]):
        p = p.union(box(xs, xs + 3, PSU[2], yb + 0.1, Z_SHELF1 - 0.1, Z_SHELF1 + 12))
    for xs in (-80, 0, 80):
        p = p.union(box(xs - 4, xs + 4, PSU[3], yb + 0.1, Z_SHELF1 - 0.1, PSU[5]))
    for cx_, cz in COVER_COLS:
        p = p.union(md.hcyl_y(9.0, Y_COVER + 4, yb + 0.1, cx_, cz))
        holes.append(md.hcyl_y(2.9, Y_COVER + 3, Y_COVER + 4 + 14, cx_, cz))
    for lx in LATCH_X:
        p = p.union(prism_yz([(Y_FRONT, Z_TOP), (Y_FRONT, 206.5), (156.0, 206.5), (165.0, Z_TOP - W + 0.1), (165.0, Z_TOP)], lx - 8, lx + 8))
        holes.append(md.hcyl_y(2.9, Y_FRONT - 1, Y_FRONT + 11, lx, LATCH_Z))
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - W - 11.0), sx * (EX - W + 0.1)))
        for bz in BR_Z:
            p = p.union(box(xa, xb, BR_Y - 6.0, yb + 0.1, bz - 6.0, bz + 6.0))
            xh0, xh1 = sorted((sx * (EX - W - 12.0), sx * (EX + 1)))
            holes.append(md.hcyl_x(4.9, xh0, xh1, BR_Y, bz))
    for h in holes:
        p = p.cut(h)
    p = power_bay(p)
    for hx in HOLES_X:
        p = p.cut(cyl(HOLE_D, Z_BOT - 1, Z_FLOOR + 1, hx, HOLES_Y))
    for t0, t1 in (TIE_L, TIE_C):
        for tx in (t0, t1):
            for dy in (0.0, 8.0):
                p = p.cut(box(tx - 1.5, tx + 1.5, 176.0 + dy, 180.0 + dy, Z_BOT - 1, Z_FLOOR + 1))
    for vx in np.arange(-100, 101, 12.5):
        for z0, z1 in ((106.0, 145.0), (175.0, 212.0)):
            p = p.cut(box(vx - 2, vx + 2, yb - 1, Y_BACK + 1, z0, z1))
        p = p.cut(box(vx - 2, vx + 2, Y_COVER + 10, Y_BACK - 10, Z_TOP - W - 1, Z_TOP + 1))
        if all(abs(vx - lx) > 12 for lx in LATCH_X):
            p = p.cut(box(vx - 2, vx + 2, 170.0, 200.0, Z_TOP - W - 1, Z_TOP + 1))
    for vx in np.arange(-122.0, -80.0, 10.0):                                    # power-bay inlet vents (left of the modules)
        p = p.cut(box(vx - 2, vx + 2, yb - 1, Y_BACK + 1, 30.0, 88.0))
    for vz in np.arange(110, 211, 12.5):
        p = p.cut(box(-EX - 1, -EX + W + 1, 222.0, 256.0, vz - 2, vz + 2))
    p = p.cut(box(EX - W - 1, EX + 1, IEC[0], IEC[1], IEC[2], IEC[3]))
    p = p.cut(box(92.0, 112.0, 216.0, 258.0, Z_SHELF0 - 1, Z_SHELF1 + 1))
    return p


def psu_cover():
    p = box(-EX + W + 0.3, EX - W - 0.3, Y_COVER, Y_COVER + 4, Z_SHELF1, Z_TOP - W - 0.3)
    for vx in np.arange(-100, 101, 10):
        for z0, z1 in ((150.0, 178.0), (184.0, 210.0)):
            p = p.cut(box(vx - 2, vx + 2, Y_COVER - 1, Y_COVER + 5, z0, z1))
    for cx_, cz in COVER_COLS:
        p = p.cut(md.hcyl_y(3.4, Y_COVER - 1, Y_COVER + 5, cx_, cz))
    return p


# ------------------------------------------------------------------ the full-size lid (logic boards only)
def lid():
    SCREWS.clear()
    p = box(-LID_X, LID_X, Y_FRONT, YI, LID_BOT, LID_TOP)
    for lx in LATCH_X:
        p = p.cut(box(lx - 8.6, lx + 8.6, Y_FRONT - 1, YI + 1, 205.9, LID_TOP + 1))
    for s in HINGE_X:
        p = p.cut(box(s - 16.5, s - 5.5, Y_FRONT - 1, YI + 1, Z_BOT - 1, 14.0))
        p = p.cut(box(s + 5.5, s + 16.5, Y_FRONT - 1, YI + 1, Z_BOT - 1, 14.0))
        p = p.union(md.hcyl_x(KN_D, s - 5.5, s + 5.5, HINGE_Y, HINGE_Z))
        p = p.union(box(s - 5.5, s + 5.5, Y_FRONT, HINGE_Y, LID_BOT, HINGE_Z + KN_D / 2))
        p = p.cut(md.hcyl_x(3.4, s - 7, s + 7, HINGE_Y, HINGE_Z))
    for xa, xb in ((-LID_X, -LID_X + 2.5), (LID_X - 2.5, LID_X)):                  # side ribs (upper half), top rib
        p = p.union(box(xa, xb, YI - 0.1, YI + 6.0, 120.0, 214.8))
    p = p.union(box(-LID_X + 2.5, LID_X - 2.5, YI - 0.1, YI + 6.0, 212.0, 214.8)
                .cut(box(LATCH_X[0] - 9.5, LATCH_X[0] + 9.5, YI - 1, YI + 7, 200, 230))
                .cut(box(LATCH_X[1] - 9.5, LATCH_X[1] + 9.5, YI - 1, YI + 7, 200, 230)))
    holes = []
    for n, b in BOARDS.items():
        sz = b["screw"]
        for hu, hv in b["holes"]:
            x, z = b["map"](hu, hv)
            p = p.union(md.hcyl_y(BOSS_D[sz], YI - 0.1, YI + b["so"], x, z))
            holes.append(md.hcyl_y(TAP[sz], YI + b["so"] - 8.0, YI + b["so"] + 1, x, z))
        if n.startswith("mosfet"):                                              # rest pad at the hole-less edge
            x, z = b["map"](25.4, 6.0)
            p = p.union(md.hcyl_y(8.0, YI - 0.1, YI + b["so"], x, z))
        if n == "pi":                                                           # 12 mm Pi standoffs get 45 deg foot gussets? no: plain columns print fine
            pass
        L = {"M3": 8, "M2.5": 8 if b["so"] >= 8 else 6, "M2": 6}[sz]
        SCREWS.append((n, sz, L, len(b["holes"])))
    for h in holes:
        p = p.cut(h)
    for t0, t1 in (TIE_L, TIE_C):                                               # service-loop tie slots (one tie per bundle)
        for tx in (t0, t1):
            p = p.cut(box(tx - 1.5, tx + 1.5, Y_FRONT - 1, YI + 1, 22.0, 26.0))
    for tx in (-131.0, -112.0):                                                 # left channel ties higher up
        for tz in (70.0, 130.0, 190.0):
            p = p.cut(box(tx - 1.5, tx + 1.5, Y_FRONT - 1, YI + 1, tz - 2.0, tz + 2.0))
    return p


def latch_lever(lx, closed=True):
    """turn button: 4 mm plate on an M3x16 button screw in the top block; tab presses the lid face below its notch."""
    p = box(lx - 6, lx + 6, Y_FRONT - 8, Y_FRONT - 4, 190.0, 216.0).union(box(lx - 6, lx + 6, Y_FRONT - 4.1, Y_FRONT - 0.2, 192.0, 203.0))
    p = p.cut(md.hcyl_y(3.4, Y_FRONT - 9, Y_FRONT - 3, lx, LATCH_Z))
    if not closed:
        p = p.rotate((lx, 0, LATCH_Z), (lx, 1, LATCH_Z), 90)
    return p


def rot_lid(s, ang):
    return s.rotate((0, HINGE_Y, HINGE_Z), (1, HINGE_Y, HINGE_Z), ang)


# ------------------------------------------------------------------ frame brackets (machine coordinates), 1 STEP printed twice
BR_ZM = (BR_Z[0] + DZ, BR_Z[1] + DZ)          # 74, 134
BR_Z0, BR_Z1 = BR_ZM[0] - 15.0, BR_ZM[1] + 15.0   # 59 .. 149 (symmetric about 104 so the same part mirrors)
UP_HOLES_Z = (70.0, 138.0)                    # M5 into drop-in T-nuts in the upright's rear slot (x = +-160)
def bracket(sx=1):
    """L in plan: flange on the 2040 upright's rear face (y 310), arm along the box side wall (x 138..146), 45 deg gusset."""
    ym = Y_MAP - BR_Y                                                  # 412 = box boss y on the machine
    yb_box = Y_MAP - Y_BACK                                           # 380 box back face
    fl = box(146.0, 169.0, 310.0, 320.0, BR_Z0, BR_Z1)
    arm = box(138.2, 146.0, 319.0, ym + 22.0, BR_Z0, BR_Z1)
    gus = cq.Workplane("XY").polyline([(146.0 - 0.1, 319.9), (169.0, 319.9), (146.0 - 0.1, 342.0)]).close().extrude(BR_Z1 - BR_Z0 - 40.0).translate((0, 0, BR_Z0 + 20.0))
    # 45 deg chamfers under (and, mirrored, over) the gusset so it prints with no flat overhang; the part stays symmetric about z 104
    g0 = BR_Z0 + 20.0
    wx = cq.Workplane("XZ").polyline([(140, g0 - 50), (180, g0 - 50), (180, g0 + 34), (146.0 - 0.1, g0), (140, g0)]).close().extrude(60, both=True).translate((0, 330, 0))
    wy = cq.Workplane("YZ").polyline([(300, g0 - 50), (360, g0 - 50), (360, g0 + 40.1), (319.9, g0), (300, g0)]).close().extrude(60, both=True).translate((160, 0, 0))
    lo = wx.intersect(wy)
    gus = gus.cut(lo).cut(lo.mirror("XY", basePointVector=(0, 0, (BR_Z0 + BR_Z1) / 2.0)))
    p = fl.union(arm).union(gus)
    for hz in UP_HOLES_Z:
        p = p.cut(md.hcyl_y(5.5, 305.0, 325.0, 160.0, hz))
    for hz in BR_ZM:
        p = p.cut(md.hcyl_x(5.5, 135.0, 150.0, ym, hz))
    if sx < 0:
        p = p.mirror("YZ")
    return p


# ------------------------------------------------------------------ visual parts (not printed), LOCAL frame
def vis_fixed():
    return [("psu", "psu_24v_480w", box(*PSU)),
            ("mod", "iec_inlet_switch_fuse", box(105.0, EX - W, IEC[0] + 1, IEC[1] - 1, IEC[2] + 1, IEC[3] - 1)
             .union(box(EX, EX + 3, IEC[0] - 1.5, IEC[1] + 1.5, IEC[2] - 1.5, IEC[3] + 1.5)))] + vis_power()


def vis_lid(with_plugs=True):
    return [(k, n, s) for k, n, s, ip in all_lid_boards() if with_plugs or not ip]


M.C.update({"pca": "#0B7A75", "ebox": "#3E7C8C", "ebox_lid": "#E2A23B", "psu": "#9AA3AB", "octo": "#1F5FAF", "pi": "#2E9E5B",
            "mosfet": "#C4453A", "mod": "#7A5BA6", "bracket": "#5C6F7A", "conn": "#2B2B2B", "plug": "#F2C94C", "cable": "#555555"})


# ------------------------------------------------------------------ cables (routing test), LOCAL closed coordinates
# Each: (name, colour, diameter, lid_path, fixed_path). lid_path rides on the lid (moves with it); fixed_path stays in the fixed half.
BUNDLE_L_D, BUNDLE_C_D = 15.0, 11.0
LID_TIE_L = (-121.5, YI + BUNDLE_L_D / 2 + 0.5, 24.0)
LID_TIE_C = (68.0, YI + BUNDLE_C_D / 2 + 0.5, 24.0)
FLOOR_TIE_L = (-121.5, 180.0, Z_FLOOR + BUNDLE_L_D / 2 + 0.5)
FLOOR_TIE_C = (68.0, 180.0, Z_FLOOR + BUNDLE_C_D / 2 + 0.5)
LOOP_LEN = 80.0      # free bundle length between the lid tie and the floor tie

CABLES = [
    # on the lid -> left channel -> bundle L (crosses the hinge outboard of the -x knuckle pair)
    ("pumps big (MOSFET 1 load terminals)", "#C4453A", 5.0, [(-112, 165, 144), (-116, 165, 134), (-116, 165, 60), LID_TIE_L], None),
    ("pumps small (MOSFET 2, over MOSFET 1)", "#E57373", 5.0, [(-40, 165, 144), (-45, 182, 144), (-80, 188, 140), (-114, 180, 135), (-119, 172, 120), (-119, 172, 60), LID_TIE_L], None),
    ("steppers (Octopus MOTOR0 / MOTOR1)", "#1F5FAF", 6.0, [(-76, 182, 111), (-100, 184, 116), (-113, 176, 108), (-113, 172, 60), LID_TIE_L], None),
    ("Octopus 24 V in", "#C62828", 4.0, [(-128, 161, 55), (-128, 161, 38), LID_TIE_L], None),
    ("servos (PCA9685 headers)", "#0B7A75", 6.0, [(-74, 178, 201), (-110, 180, 203), (-124, 168, 190), (-124, 168, 60), LID_TIE_L], None),
    ("servos (Maestro pins, over the PCA)", "#26A69A", 4.0, [(-31.5, 178, 191), (-40, 190, 191), (-108, 188, 192), (-127, 176, 180), (-127, 176, 60), LID_TIE_L], None),
    ("+6 V servo / +12 V MOSFET / GND", "#00796B", 5.0, [(-73, 167, 172), (-100, 178, 172), (-121, 178, 165), (-121, 178, 60), LID_TIE_L], None),
    # on the lid -> bundle C (crosses between the knuckle pairs)
    ("load cells (6 x 4-wire) -> HX711 jct", "#6A1B9A", 7.0, [(128, 179, 40), (118, 176, 20), (90, 166, 22), LID_TIE_C], None),
    ("Pi +5 V (USB-C)", "#C2185B", 4.0, [(119, 170, 122), (100, 174, 108), (91, 168, 85), (91, 166, 55), (80, 162, 32), LID_TIE_C], None),
    # lid only
    ("USB Pi USB-A -> Octopus USB-C (90° plug)", "#00838F", 4.5, [(13, 174, 157), (-12, 178, 157), (-12, 184, 126), (40, 184, 118), (70, 174, 108), (70, 166, 97)], None),
    ("USB Pi USB-A -> Maestro mini-USB", "#26A69A", 4.0, [(13, 174, 175), (-8, 180, 175), (-8, 186, 206), (30, 182, 202), (30, 172, 191), (18.2, 167, 191)], None),
    ("GPIO ribbon -> MOSFET 2 IN", "#1565C0", 3.0, [(97, 184, 200), (60, 190, 208), (5, 190, 208), (12, 190, 165), (16, 180, 137)], None),
    ("GPIO -> MOSFET 1 IN", "#1565C0", 2.5, [(12, 190, 165), (-30, 190, 160), (-57, 180, 137)], None),
    ("GPIO -> HX711 jct out", "#6A1B9A", 2.5, [(110, 184, 198), (106, 188, 150), (104, 180, 120), (107, 174, 86)], None),
    ("I2C Pi -> PCA9685", "#795548", 2.5, [(5, 190, 208), (-44, 184, 196)], None),
    # fixed half
    ("bundle L floor -> holes A / B / C", "#444444", BUNDLE_L_D, None, [FLOOR_TIE_L, (-118, 205, 12.5), (-110, 230, 12.5), (-110, HOLES_Y, 0), (-110, HOLES_Y, -15)]),
    ("bundle C floor -> hole E", "#444444", BUNDLE_C_D, None, [FLOOR_TIE_C, (69, 205, 10.5), (70, 230, 10.5), (70, HOLES_Y, 0), (70, HOLES_Y, -15)]),
    ("supply 24 / 12 / 6 V -> bundle L", "#00796B", 6.0, None, [(20, 242, 38), (-40, 228, 14), (-100, 200, 12), FLOOR_TIE_L]),
    ("Pi 5 V buck -> bundle C", "#C2185B", 4.0, None, [(-38, 243, 60), (-20, 236, 14), (40, 200, 10), FLOOR_TIE_C]),
    ("PSU 24 V -> fuse block", "#C62828", 5.0, None, [(100, 237, 101), (100, 236, 96), (90, 229, 92)]),
    ("AC IEC -> PSU", "#795548", 5.0, None, [(118, 240, 194), (100, 232, 180), (92, 232, 150)]),
]


BEND_LOG = {}


def rounded(points, d):
    """Polyline -> dense points with each corner rounded (bend radius target 4 x d, limited by the segment
    lengths).  Records the tightest radius actually achieved in BEND_LOG."""
    P = [np.array(p, float) for p in points]
    if len(P) < 3:
        return [tuple(p) for p in P], 1e9
    out = [P[0]]
    rmin = 1e9
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u = a - b; w = c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u /= lu; w /= lw
        th = math.acos(max(-1.0, min(1.0, float(u @ w))))      # interior angle
        if th > math.radians(175):
            out.append(b); continue
        tan_half = math.tan(th / 2.0)
        R = 4.0 * d
        t = R / tan_half
        tmax = 0.48 * min(lu, lw)
        if t > tmax:
            t = tmax; R = t * tan_half
        rmin = min(rmin, R)
        p0, p2 = b + u * t, b + w * t
        for k in range(6):
            q = k / 5.0
            out.append((1 - q) ** 2 * p0 + 2 * (1 - q) * q * b + q * q * p2)
    out.append(P[-1])
    dense = [out[0]]
    for p in out[1:]:
        L = np.linalg.norm(p - dense[-1])
        if L < 0.3:
            continue
        n = int(L // 15)
        for k in range(1, n + 1):
            dense.append(dense[-1] + (p - dense[-1]) * (1.0 / (n + 1 - k + 1)) if False else None) if False else None
        dense.append(p)
    return [tuple(map(float, p)) for p in dense], rmin


def path_length(points):
    return sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def tube(points, d, name=None):
    import ebox_cables as _c
    pts, rmin = rounded(points, d)
    if name:
        BEND_LOG[name] = (rmin, path_length(pts))
    return _c.tube(pts, d / 2.0)


def loop_path(ang, tie_lid, tie_floor, length=LOOP_LEN):
    """bundle between the lid tie (rotating) and the floor tie: a 3-point spline whose bulge is solved to match the free length."""
    a = math.radians(ang)
    dy, dz = tie_lid[1] - HINGE_Y, tie_lid[2] - HINGE_Z
    p0 = np.array([tie_lid[0], HINGE_Y + dy * math.cos(a) - dz * math.sin(a), HINGE_Z + dy * math.sin(a) + dz * math.cos(a)])
    p2 = np.array(tie_floor, float)
    mid = (p0 + p2) / 2
    # bulge direction: up and back (+y, +z) away from the hinge axis
    ax = np.array([tie_lid[0], HINGE_Y, HINGE_Z])
    nrm = mid - ax; nrm[0] = 0; nrm /= np.linalg.norm(nrm)
    def L(h):
        pts = [p0, mid + nrm * h, p2]
        e = cq.Edge.makeSpline([cq.Vector(*map(float, q)) for q in pts])
        return e.Length(), pts
    lo, hi = 0.0, 80.0
    for _ in range(30):
        h = (lo + hi) / 2
        if L(h)[0] < length:
            lo = h
        else:
            hi = h
    ln, pts = L((lo + hi) / 2)
    return [tuple(map(float, q)) for q in pts], ln


def assemble_local(open_deg=0.0):
    fx = [("ebox", "ebox_body", fixed_box()), ("ebox", "psu_cover", psu_cover())] + vis_fixed()
    lp = [("ebox_lid", "ebox_lid", lid())] + vis_lid(False)
    lp = [(k, n, rot_lid(s, open_deg) if open_deg else s) for k, n, s in lp]
    lev = [("ebox_lid", "latch_%+d" % lx, latch_lever(lx, closed=(open_deg == 0))) for lx in LATCH_X]
    return fx + lp + lev


def assemble_machine(open_deg=0.0):
    parts = [(k, n, to_machine(s)) for k, n, s in assemble_local(open_deg)]
    return parts + [("bracket", "bracket_+x", bracket(1)), ("bracket", "bracket_-x", bracket(-1))]


# ---- clearance of a cable (centre-line samples) to obstacles; OCC's solid-solid distance is unreliable on swept B-spline tubes
def sample_path(points, d, step=2.0):
    pts, _ = rounded(points, d)
    P = [np.array(pts[0])]
    for q in pts[1:]:
        q = np.array(q); a = P[-1]; L = np.linalg.norm(q - a)
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            P.append(a + (q - a) * k / n)
    return np.array(P)


def _is_box(sol):
    bb = sol.BoundingBox()
    return abs(sol.Volume() - bb.xlen * bb.ylen * bb.zlen) < 0.02 * bb.xlen * bb.ylen * bb.zlen, bb


def clearance(P, r, wp):
    """min surface gap (negative = penetration) from a tube of radius r along sample points P to solid wp"""
    sol = wp.val() if hasattr(wp, "val") else wp
    isb, bb = _is_box(sol)
    lo = np.array([bb.xmin, bb.ymin, bb.zmin]); hi = np.array([bb.xmax, bb.ymax, bb.zmax])
    dout = np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0.0), axis=1)
    if isb:
        din = np.min(np.minimum(P - lo, hi - P), axis=1)
        dd = np.where(dout > 0, dout, -np.maximum(din, 0.0))
        return float(dd.min() - r)
    best = 1e9
    for i in np.argsort(dout)[: max(12, len(P) // 4)]:
        if dout[i] - r > best:
            break
        p = cq.Vector(*map(float, P[i]))
        dist = sol.distance(cq.Vertex.makeVertex(*map(float, P[i])))
        if dist < 1e-6 and sol.isInside(p):
            dist = -0.5      # inside (depth not resolved)
        best = min(best, dist - r)
    return float(best)


def unrot(P, ang):
    """rotate points by -ang about the hinge axis (machine-frame lid angle -> lid closed frame)"""
    a = -math.radians(ang)
    y, z = P[:, 1] - HINGE_Y, P[:, 2] - HINGE_Z
    Q = P.copy()
    Q[:, 1] = HINGE_Y + y * math.cos(a) - z * math.sin(a)
    Q[:, 2] = HINGE_Z + y * math.sin(a) + z * math.cos(a)
    return Q


def owners(pt, solids, tol=4.0):
    v = cq.Vertex.makeVertex(*map(float, pt))
    return {n for k, n, so in solids if so.val().distance(v) < tol or so.val().isInside(cq.Vector(*map(float, pt)))}


def cable_solids():
    """[(name, colour, d, solid, on_lid, endpoints)]"""
    out = []
    for name, c, d, lp, fp in CABLES:
        path = lp or fp
        out.append((name, c, d, tube(path, d, name), lp is not None, (path[0], path[-1])))
    return out


def main():
    log = open(HERE / "run_rev4.log", "w")
    def pr(*a):
        s = " ".join(str(x) for x in a); print(s); log.write(s + "\n"); log.flush()
    base = [t for t in md.build() if not t[1].startswith("keepout_") and not t[1].startswith("bottle")]
    P = {n: s for _, n, s in base}
    closed = assemble_machine(0.0)
    B = {n: s for _, n, s in closed}
    boxnames = [n for n in B if not n.startswith("bracket")]
    def dmin(names_a, names_b, PA, PB):
        best = (1e9, "", "")
        for a in names_a:
            for b in names_b:
                d = PA[a].val().distance(PB[b].val())
                if d < best[0]:
                    best = (d, a, b)
        return best
    shell = ["ebox_body", "psu_cover", "ebox_lid"]
    pr("== closed box on the back of the frame vs machine (bottles ignored, per Jim)")
    for label, pat in (("pump motors (big + small)", ("pump_big", "pump_sm")), ("pump wall", ("pump_wall",)), ("uprights", ("upright_",)),
                       ("rear tie / shelf beams / bridge", ("tie_rear", "shelf_beam", "dispense_bridge")),
                       ("outlet tubes", ("tube_",)), ("old mosfet carriers (outside uprights)", ("mosfet_",)),
                       ("turntable (discs, pucks, cups, pads, cells)", ("lower_disc", "upper_disc", "puck_", "cup_", "pad_", "cell_", "hx711_")),
                       ("rear legs / rails", ("leg_", "rail_"))):
        names = [n for n in P if n.startswith(pat)]
        g = dmin(shell, names, B, P); gb = dmin(["bracket_+x", "bracket_-x"], names, B, P)
        pr("  %-45s box %7.2f (%s~%s)   brackets %7.2f (%s~%s)" % (label, g[0], g[1], g[2], gb[0], gb[1], gb[2]))
    zb = min(B[n].val().BoundingBox().zmin for n in shell)
    pr("  box lowest point z %.2f (table z 0): gap under the 1 inch holes %.1f mm" % (zb, zb))
    pr("  brackets: vs uprights %.2f / %.2f, vs box %.2f / %.2f" % (B["bracket_+x"].val().distance(P["upright_+1"].val()), B["bracket_-x"].val().distance(P["upright_-1"].val()),
                                                                 B["bracket_+x"].val().distance(B["ebox_body"].val()), B["bracket_-x"].val().distance(B["ebox_body"].val())))
    # ---- lid shut: boards / connectors / plug keep-outs vs the fixed half (LOCAL)
    pr("\n== lid shut: lid boards, connectors and plug keep-outs vs the fixed half (PSU, cover, power bay, walls) -- LOCAL frame")
    fx = [("ebox", "ebox_body", fixed_box()), ("ebox", "psu_cover", psu_cover())] + vis_fixed()
    LB = all_lid_boards()
    worst = {}
    for k, n, s, ip in LB:
        if '[open]' in n:
            continue
        g, fn = min((s.val().distance(f.val()), fn) for _, fn, f in fx)
        bd = n.split(":")[0].replace("_pcb", "")
        if bd not in worst or g < worst[bd][0]:
            worst[bd] = (g, n, fn)
    for bd, (g, n, fn) in worst.items():
        pr("  %-10s nearest fixed-half part %6.2f mm  (%s  <->  %s)" % (bd, g, n, fn))
    pr("  bare lid vs fixed half: %.2f mm" % lid().val().distance(fx[0][2].val()))
    # boards vs each other on the lid (plug keep-outs must not hit other boards / connectors)
    pr("\n== lid: plug / finger keep-outs vs other boards and connectors (want no overlap)")
    bad = []
    lidp = lid()
    for k, n, s, ip in LB:
        bd = n.split(":")[0].replace("_pcb", "")
        for k2, n2, s2, ip2 in LB:
            bd2 = n2.split(":")[0].replace("_pcb", "")
            if bd2 == bd or (ip and ip2) or n2 <= n and not ip:
                continue
            if s.val().distance(s2.val()) < 1e-6:
                v = s.intersect(s2).val().Volume()
                if v > 1.0:
                    bad.append((n, n2, round(v)))
        if s.val().distance(lidp.val()) < 1e-6 and not n.endswith("_pcb"):
            v = s.intersect(lidp).val().Volume()
            if v > 1.0:
                bad.append((n, "ebox_lid", round(v)))
    for b in bad:
        pr("  OVERLAP", b)
    pr("  overlaps:", len(bad))
    # ---- wire routing test
    pr("\n== wire routing test (cable centre lines sampled every 2 mm; gap = surface to surface; owners = the connector / plug zone a cable starts or ends in)")
    CS = cable_solids()
    lid_obst = [("ebox_lid", "ebox_lid", lidp)] + [(k, n, s) for k, n, s, ip in LB if not ip]
    allown = lid_obst + [(k, n, s) for k, n, s, ip in LB] + fx
    tight = []
    route = []
    for name, c, d, lp, fp in CABLES:
        path = lp or fp
        P = sample_path(path, d)
        own = owners(path[0], allown, 2.0 + d) | owners(path[-1], allown, 2.0 + d)
        own |= {n.replace(" plug", "") for n in own} | {n + " plug" for n in own}
        obst = (lid_obst + fx) if lp else (fx + [("ebox_lid", "ebox_lid", lidp)])
        own -= {"ebox_lid", "ebox_body"}
        Pe = P[(np.linalg.norm(P - np.array(path[0]), axis=1) > d) & (np.linalg.norm(P - np.array(path[-1]), axis=1) > d)]
        res = []
        for k, n, so in obst:
            if n in own:
                continue
            g = clearance(Pe if n in ("ebox_lid", "ebox_body") else P, d / 2.0, so)
            res.append((g, n))
        res.sort()
        g, n = res[0]
        rmin, L = BEND_LOG.get(name) or (rounded(path, d)[1], path_length(rounded(path, d)[0]))
        route.append((name, d, L, rmin, g, n))
        flag = "HIT" if g < -0.3 else ("tight" if g < 1.0 else "ok")
        if flag != "ok":
            tight.append((name, round(g, 1), n))
        pr("  %-40s d%4.1f  len %4.0f mm  tightest bend R%5.1f (%.1f x d)  closest %6.2f mm to %s  [%s]" % (name, d, L, min(rmin, 999), min(rmin, 999) / d, g, n, flag))
    pr("  tight / hits:", tight or "none")
    # loop through the swing
    pr("\n== hinge service loop (free length %.0f mm) through the swing; lid + boards rotate with it" % LOOP_LEN)
    loops = {}
    lidonly = [lidp] + [s for k, n, s, ip in LB if not ip]
    body = fx[0][2]
    for tag, tl, tf, d in (("L", LID_TIE_L, FLOOR_TIE_L, BUNDLE_L_D), ("C", LID_TIE_C, FLOOR_TIE_C, BUNDLE_C_D)):
        for ang in (0, 30, 60, 90, 92):
            pts, ln = loop_path(ang, tl, tf)
            loops[(tag, ang)] = pts
            P = sample_path(pts, d, 1.5)
            P = P[(np.linalg.norm(P - np.array(pts[0]), axis=1) > d) & (np.linalg.norm(P - np.array(pts[-1]), axis=1) > d)]
            Pl = unrot(P, ang)
            gl = min(clearance(Pl, d / 2, s) for s in lidonly)
            gb = clearance(P, d / 2, body)
            ax_d = float(np.min(np.hypot(P[:, 1] - HINGE_Y, P[:, 2] - HINGE_Z)))
            chord = math.dist(pts[0], pts[-1])
            bend = rounded(pts, d)[1]
            pr("  bundle %s Ø%.0f @%3d deg: tie-to-tie chord %5.1f mm (free length %.0f)  gap to lid+boards %6.2f  to fixed body %6.2f  closest to hinge axis %5.1f mm"
               % (tag, d, ang, chord, LOOP_LEN, gl, gb, ax_d))
    # ---- lid sweep on the machine
    pr("\n== lid sweep on the machine (lid + boards + plug keep-outs + lid cables) vs machine parts and the fixed half")
    ymax_b = max(193.0, max(s.val().BoundingBox().ymax for k, n, s, ip in LB if not ip))
    env = box(-LID_X, LID_X, YI + 0.5, ymax_b, 10.0, LID_TOP - 6)      # envelope of every board + connector (cables stay inside it)
    pr("  board + cable envelope used for the sweep: y up to %.1f (%.1f mm proud of the lid face)" % (ymax_b, ymax_b - YI))
    P = {n: s for _, n, s in base}
    movers_local = [lidp, env]
    near = [n for n in P if P[n].val().BoundingBox().ymax > 300]
    fxm = to_machine(fx[0][2]).val()
    sweep = []
    for ang in (0, 30, 60, 90, 92):
        mv = [to_machine(rot_lid(s, ang)).val() for s in movers_local]
        g1 = min((m.distance(P[n].val()), n) for m in mv for n in near)
        g2 = mv[0].distance(fxm)
        zmin = min(m.BoundingBox().zmin for m in mv)
        sweep.append((ang, g1[0], g1[1], g2, zmin))
        pr("  %3d deg  machine gap %7.2f (%s)  bare lid to own fixed half %6.2f  lowest z %.1f" % (ang, g1[0], g1[1], g2, zmin))
    # ---- screws
    pr("\n== PCB screws (into printed self-tap bosses; Jim has these)")
    lid()
    for n, sz, L, cnt in SCREWS:
        pr("  %-10s %d x %s x %d   boss D%.0f, tap %.1f, %s standoff %.0f mm" % (n, cnt, sz, L, BOSS_D[sz], TAP[sz], "PCB", BOARDS[n]["so"]))
    # ---- print + STEP
    printed = [("ebox_body", fixed_box(), "y-", 1, "back plate on the bed, open front up; hole axes horizontal print round"),
               ("ebox_lid", lid(), "y", 1, "outer face on the bed, bosses / ribs / knuckles up"),
               ("ebox_psu_cover", psu_cover(), "y", 1, "flat, vents through"),
               ("ebox_latch", latch_lever(0.0), "y", 2, "flat, tab up"),
               ("ebox_frame_bracket", bracket(1), None, 2, "L footprint on the bed (z up), print 2; flip one over for the other side")]
    est = []
    pr("\n== print (PETG, 3 walls, 15% gyroid, 0.2 layer)")
    for fname, s, flip, qty, note in printed:
        sp = md.to_print(s, flip) if flip else md.to_print(s, None)
        fl, st, bb = M.overhang(sp)
        cq.exporters.export(sp, str(STEP / (fname + "_rev4.step")))
        vol, g, h = md.estimate(sp)
        est.append((fname + "_rev4", qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        pr("  %-20s x%d %6.1f x %6.1f x %5.1f  flat-roof %6.1f mm2  steep %6.1f mm2  %6.1f cm3  %4.0f g  %4.1f h" % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    with open(HERE / "ebox_rev4_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(est)
    pr("  TOTAL: %.0f g, %.1f h" % (sum(r[1] * r[8] for r in est), sum(r[1] * r[9] for r in est)))
    asm = cq.Assembly()
    for k, n, s in closed:
        asm.add(s, name=n.replace(":", "_").replace(" ", "_").replace("/", "_"))
    asm.save(str(STEP / "ebox_rev4_assembly_on_frame.step"))
    keep = ("rail_Y", "tie_", "upright_", "shelf_beam", "leg_", "cross_stick", "dispense_bridge", "dispense_arm", "dispense_head", "pump", "tube_",
            "lower_disc", "upper_disc", "cup_", "puck_", "pad_", "plug_", "cell_", "hx711_", "nema", "motor_mount", "mosfet_")
    frame = [(k, n, s.val()) for k, n, s in base if n.startswith(keep) and k != "screw"]
    pickle.dump({"frame": frame, "sweep": sweep, "loops": loops, "route": route}, open(HERE / "ebox_rev4_solids.pkl", "wb"))
    pr("done")


if __name__ == "__main__":
    main()
