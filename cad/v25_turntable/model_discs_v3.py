"""v2.5 concept B2v3: 6 original Ø90 pucks, Ø280 discs, flush weigh pads.

6 of the v24 puck cylinders (cad/v24_2020/carriage/parts.py make_cylinder)
at 60 deg. Both discs are Ø280 so they print in one piece on the K1 Max
with ~10 mm margin on the 290 mm usable bed. Weigh pads are flush with
the lower-disc top; a 0.5 mm relief around each pad means the puck sits
on the pad only. Drive is the 17HS4401 through the printed 16T/96T 6:1
gear. No vertical motion.
Run: /tmp/cqenv/bin/python model_discs_v3.py
"""
from __future__ import annotations
import math, itertools, sys
import numpy as np
import cadquery as cq
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d

import model as M
from model import box, cyl, ring, polar, hcyl_y, CREAM, INK, RENDERS

sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage")
import cparams as CP
import parts as carriage_parts

M.C.update({
    "puck": "#8E6BBF", "pad": "#D6407A", "plug": "#8FC3C3",
    "cell": "#3E5EA8", "cell_opt": "#9FB2DA", "screw": "#222222",
    "stick": "#D9A441", "legs": "#8F979E", "gear": "#5B3A29",
})
M.LABEL.update({
    "puck": "v24 puck cylinder (Ø90, original)",
    "pad": "flush weigh pads", "plug": "flush plugs (optional stations)",
    "cell": "load cells (owned)", "cell_opt": "optional cells 3-6",
    "screw": "screws", "stick": "new 400 mm 2020 (uncut)",
    "legs": "reused: H-ring + 80 mm risers (as legs)",
    "print_fixed": "printed, fixed", "print_move": "printed, turns",
    "glass": "Norme 9 oz cups",
    "gear": "printed 16T / 96T gears (6:1)",
    "motor": "17HS4401 NEMA17 (owned)",
})

# ---- packing: 6 cups, Ø280 disc (K1 Max one-shot with margin) ------------
# Fully enclosed holes are impossible: bearing clearance wants R >= 118,
# a fully-on Ø91.2 hole wants disc >= Ø327. So a little breakout remains,
# but with 6 cups we can shrink the disc to Ø280 (10 mm margin on the
# 290 mm usable bed) and still keep 60% wrap.
N_CUPS = 6
R_ST = 119.0
OD = 280.0
PUCK_D = CP.CYL_OD          # 90.0
PUCK_H = CP.CYL_H           # 35.5
HOLE_D = CP.DECK_HOLE_D     # 91.2
CUP_RIM, CUP_BASE, CUP_H = CP.CUP_RIM_OD, CP.CUP_BASE_OD, CP.CUP_H
# flush pad + 0.5 mm relief past the puck footprint
FL_D, RELIEF_D, RELIEF = 70.0, 96.0, 0.5
CB_D, STEM_D, THRU_D = 72.0, 64.0, 66.0
STOP_GAP = 0.5
Z_LD0, LD_T = 120.0, 12.0
Z_LD1 = Z_LD0 + LD_T                            # 132  (pad top and disc top, flush)
Z_RELIEF = Z_LD1 - RELIEF                       # 131.5
Z_LEDGE = 128.0                                 # overload ledge
Z_FL_UNDER = Z_LEDGE + STOP_GAP                 # 128.5, cap underside
Z_BR0, Z_BR1 = Z_LD1, Z_LD1 + 10.0              # 132-142
Z_UD0 = Z_BR1 + 1.2
UD_T = 12.0
Z_UD1 = Z_UD0 + UD_T                            # 143.2-155.2
SP_T, CELL_H = 4.0, 12.7
Z_CELL1 = Z_LD0 - SP_T
Z_CELL0 = Z_CELL1 - CELL_H                      # 103.3-116
STICK_Y = 90.0                                  # moved out so mid stations can take cells
Z_ARM0 = Z_LD1 + CP.WELL_FLOOR_T + CUP_H + 20.0
# 6 stations: N/S = pour / load; A-D = mid positions at 30/150/210/330
STATIONS = {"N": 90.0, "S": 270.0, "A": 30.0, "B": 150.0, "C": 210.0, "D": 330.0}
WEIGHED = ("N", "S")
HOLE_ANGLES = [90.0 + 60.0 * k for k in range(N_CUPS)]

# ---- printed 6:1 drive (17HS4401), same set as v2 -------------------------
GEAR_M = 2.0
PINION_T, RING_T = 16, 96
RATIO = RING_T / PINION_T
PINION_PD = GEAR_M * PINION_T                   # 32
RING_PD = GEAR_M * RING_T                       # 192
MOTOR_C = (PINION_PD + RING_PD) / 2.0           # 112
MOTOR_ANG = 0.0
GEAR_FACE = 14.0
Z_GEAR0, Z_GEAR1 = 78.0, 92.0
NEMA_SIDE, NEMA_BODY, NEMA_SHAFT_L = 42.3, 40.0, 22.0
Z_FACE = 70.0
Z_PLATE0, Z_PLATE1 = Z_FACE, Z_FACE + 6.0
Z_BODY0 = Z_FACE - NEMA_BODY                    # 30
HUB_OD, HUB_ID = 40.0, 16.0
Z_HUB0 = Z_GEAR1


def csk(x, y, ztop, zbot, d=4.5, head=9.0):
    h = (head - d) / 2
    cone = cq.Workplane("XY").add(
        cq.Solid.makeCone(d / 2, head / 2, h, cq.Vector(x, y, ztop - h), cq.Vector(0, 0, 1)))
    return cyl(d, zbot - 1, ztop, x, y).union(cone).union(cyl(head, ztop, ztop + 1, x, y))


def st_xy(k):
    return polar(R_ST, STATIONS[k])


def cell_geom(k):
    """Loaded pair at the station centre; fixed pair 54 mm along X toward the origin."""
    cx, cy = st_xy(k)
    fx = cx - 54.0 if cx >= 0 else cx + 54.0
    return cx, cy, fx


def wrap_frac(R=R_ST, rh=HOLE_D / 2, Rd=OD / 2):
    c = max(-1.0, min(1.0, (R * R + rh * rh - Rd * Rd) / (2 * R * rh)))
    beta = math.degrees(math.acos(c))
    return beta / 180.0, beta


def gear(teeth, pd, z0, z1, x=0.0, y=0.0, module=GEAR_M):
    add, ded = module, 1.25 * module
    ro, ri = pd / 2 + add, pd / 2 - ded
    pts = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth
        da = 2 * math.pi / teeth
        for f, r in ((0.00, ri), (0.18, ri), (0.32, ro), (0.68, ro), (0.82, ri)):
            a = a0 + f * da
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    return (cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0)
            .translate((0, 0, z0)))


def pinion():
    mx, my = polar(MOTOR_C, MOTOR_ANG)
    g = gear(PINION_T, PINION_PD, Z_GEAR0, Z_GEAR1, mx, my)
    return g.cut(cyl(5.2, Z_GEAR0 - 1, Z_GEAR1 + 1, mx, my))


def ring_gear():
    g = gear(RING_T, RING_PD, Z_GEAR0, Z_GEAR1)
    g = g.cut(cyl(HUB_OD + 0.4, Z_GEAR0 - 1, Z_GEAR1 + 1))
    for a in (45, 135, 225, 315):
        x, y = polar(28.0, a)
        g = g.cut(cyl(3.4, Z_GEAR0 - 1, Z_GEAR1 + 1, x, y))
    return g


def drive_hub():
    fl = cyl(80.0, Z_UD0 - 4.0, Z_UD0, 0, 0)
    tube = cyl(HUB_OD, Z_HUB0, Z_UD0 - 4.0)
    hub = fl.union(tube).cut(cyl(HUB_ID, Z_HUB0 - 1, Z_UD0 + 1))
    for a in (0, 90, 180, 270):
        x, y = polar(8.0, a)
        hub = hub.cut(cyl(3.4, Z_UD0 - 5, Z_UD0 + 1, x, y))
    for a in (45, 135, 225, 315):
        x, y = polar(28.0, a)
        hub = hub.cut(cyl(3.4, Z_HUB0 - 1, Z_HUB0 + 8, x, y))
    return hub


def motor_mount():
    """Hangs the 17HS4401 from the two cross sticks (now at y=+-90)."""
    mx, my = polar(MOTOR_C, MOTOR_ANG)
    plate = box(mx - 35, mx + 35, my - (STICK_Y + 10), my + (STICK_Y + 10), Z_PLATE0, Z_PLATE1)
    plate = plate.cut(cyl(22.5, Z_PLATE0 - 1, Z_PLATE1 + 1, mx, my))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        px, py = mx + sx * 15.5, my + sy * 15.5
        plate = plate.cut(cyl(3.4, Z_PLATE0 - 1, Z_PLATE1 + 1, px - 2.5, py))
        plate = plate.cut(cyl(3.4, Z_PLATE0 - 1, Z_PLATE1 + 1, px + 2.5, py))
    mount = plate
    for sy in (-1, 1):
        ly0, ly1 = sorted((sy * (STICK_Y - 10), sy * (STICK_Y + 10)))
        # clip the plate already spans the sticks; legs rise from it, no ears
        leg = box(mx - 10, mx + 10, ly0, ly1, Z_PLATE1, 100.0)
        mount = mount.union(leg)
        for dx in (-6.0, 6.0):
            mount = mount.cut(cyl(5.5, 88, 101, mx + dx, sy * STICK_Y))
    return mount


def nema17():
    mx, my = polar(MOTOR_C, MOTOR_ANG)
    body = box(mx - NEMA_SIDE / 2, mx + NEMA_SIDE / 2,
               my - NEMA_SIDE / 2, my + NEMA_SIDE / 2, Z_BODY0, Z_FACE)
    shaft = cyl(5.0, Z_FACE, Z_FACE + NEMA_SHAFT_L, mx, my)
    pilot = cyl(22.0, Z_FACE, Z_FACE + 2.0, mx, my)
    return body.union(shaft).union(pilot)


def lower_disc():
    d = cyl(OD, Z_LD0, Z_LD1).cut(cyl(115, Z_LD0 - 1, Z_LD1 + 1))
    for a in (45, 135, 225, 315):
        x, y = polar(63.5, a)
        d = d.cut(cyl(3.9, Z_LD1 - 10.5, Z_LD1 + 1, x, y))
    for k in STATIONS:
        x, y = st_xy(k)
        # stem through-hole, overload counterbore, then 0.5 mm relief past the puck
        d = d.cut(cyl(THRU_D, Z_LD0 - 1, Z_LD1 + 1, x, y))
        d = d.cut(cyl(CB_D, Z_LEDGE, Z_LD1 + 1, x, y))
        d = d.cut(cyl(RELIEF_D, Z_RELIEF, Z_LD1 + 1, x, y))
        cx, cy, fx = cell_geom(k)
        for dx in (-5, 5):
            d = d.cut(csk(fx + dx, cy, Z_LD1, Z_LD0))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        d = d.cut(csk(sx * 70.0, sy * STICK_Y, Z_LD1, Z_LD0, d=5.5, head=10.5))
    return d


def upper_disc():
    d = cyl(OD, Z_UD0, Z_UD1)
    for a in HOLE_ANGLES:
        x, y = polar(R_ST, a)
        d = d.cut(cyl(HOLE_D, Z_UD0 - 1, Z_UD1 + 1, x, y))
    for a in (45, 135, 225, 315):
        x, y = polar(50.0, a)
        d = d.cut(cyl(3.9, Z_UD0 - 1, Z_UD0 + 9.5, x, y))
    d = d.cut(cyl(10.0, Z_UD0 - 1, Z_UD0 + 3))
    for a in (0, 90, 180, 270):
        x, y = polar(8.0, a)
        d = d.cut(cyl(3.4, Z_UD0 - 1, Z_UD1 + 1, x, y))
        d = d.cut(cyl(6.4, Z_UD1 - 3, Z_UD1 + 1, x, y))
    return d


_CYL_CACHE = None


def puck_at(cx, cy, z0, yaw=0.0):
    """Original v24 cylinder, unaltered, sitting on its flat floor."""
    global _CYL_CACHE
    if _CYL_CACHE is None:
        _CYL_CACHE = carriage_parts.make_cylinder(for_print=False, integrated=False)
    p = _CYL_CACHE
    if yaw:
        p = p.rotate((0, 0, 0), (0, 0, 1), yaw)
    return p.translate((cx, cy, z0))


def pad(cx, cy):
    """Flush mushroom: cap top at disc top, hidden flange 0.5 mm above the ledge."""
    cap = cyl(FL_D, Z_FL_UNDER, Z_LD1, cx, cy)
    try:
        cap = cap.edges(">Z").chamfer(0.5)
    except Exception:
        pass
    stem = cyl(STEM_D, Z_LD0, Z_FL_UNDER + 0.01, cx, cy)
    p = cap.union(stem).intersect(cyl(OD, Z_LD0 - 1, Z_LD1 + 1))
    for dx in (-5, 5):
        p = p.cut(csk(cx + dx, cy, Z_LD1, Z_LD0))
    return p


def plug(cx, cy):
    """Stepped flush plug: Ø95.4 in the 0.5 mm relief, Ø71.4 on the ledge, stem in the through hole."""
    top = cyl(RELIEF_D - 0.6, Z_RELIEF, Z_LD1, cx, cy)
    mid = cyl(CB_D - 0.6, Z_FL_UNDER, Z_RELIEF + 0.01, cx, cy)
    stem = cyl(THRU_D - 1.0, Z_LD0, Z_FL_UNDER + 0.01, cx, cy)
    return top.union(mid).union(stem).intersect(cyl(OD, Z_LD0 - 1, Z_LD1 + 1))


def bearing_spacer():
    r = ring(112, 89, Z_BR1, Z_UD0)
    for a in (45, 135, 225, 315):
        x, y = polar(50.0, a)
        r = r.cut(cyl(4.5, Z_BR1 - 1, Z_UD0 + 1, x, y))
    return r


def nozzle_arm():
    ear = box(-14, 14, 192, 200, Z_ARM0, Z_ARM0 + 40)
    bar = box(-14, 14, R_ST + 18, 192, Z_ARM0, Z_ARM0 + 16)
    blk = box(-22, 22, R_ST - 18, R_ST + 18, Z_ARM0, Z_ARM0 + 16)
    a = ear.union(bar).union(blk)
    for i in range(2):
        for j in range(4):
            a = a.cut(cyl(6.3, Z_ARM0 - 1, Z_ARM0 + 17, -4.5 + 9 * i, R_ST + (-13.5 + 9 * j)))
    for ez in (Z_ARM0 + 10, Z_ARM0 + 30):
        a = a.cut(hcyl_y(5.5, 190, 201, 0, ez))
    return a


def norme_cup(cx, cy, z0):
    wall = 1.2

    def lof(d0, d1, hh, zz):
        return (cq.Workplane("XY").center(cx, cy).circle(d0 / 2)
                .workplane(offset=hh).circle(d1 / 2).loft().translate((0, 0, zz)))

    return lof(CUP_BASE, CUP_RIM, CUP_H, z0).cut(
        lof(CUP_BASE - 2 * wall, CUP_RIM - 2 * wall, CUP_H - 3, z0 + 3))


def screw_flat(x, y, ztop, L, d=4.0):
    cone = cq.Workplane("XY").add(
        cq.Solid.makeCone(2.0, 4.0, 2.0, cq.Vector(x, y, ztop - 2.0), cq.Vector(0, 0, 1)))
    return cyl(d, ztop - L, ztop - 2.0, x, y).union(cone)


def build():
    p = []
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        p.append(("legs", "leg_%+d%+d" % (sx, sy),
                  box(sx * 190 - 10, sx * 190 + 10, sy * 190 - 10, sy * 190 + 10, 0, 80)))
    for sy in (-1, 1):
        p.append(("legs", "rail_X%+d" % sy, box(-200, 200, sy * 190 - 10, sy * 190 + 10, 80, 100)))
    for sx in (-1, 1):
        p.append(("legs", "rail_Y%+d" % sx, box(sx * 190 - 10, sx * 190 + 10, -180, 180, 80, 100)))
    for sy in (-1, 1):
        p.append(("stick", "cross_stick_%+d" % sy,
                  box(-200, 200, sy * STICK_Y - 10, sy * STICK_Y + 10, 100, 120)))
    p.append(("stick", "mast", box(-10, 10, 200, 220, 0, 400)))
    p.append(("optional", "display", box(-60, 60, -214, -200, 76, 106)))
    p.append(("print_fixed", "lower_disc", lower_disc()))
    p.append(("bearing", "bearing", ring(140, 89, Z_BR0, Z_BR1)))
    p.append(("print_move", "bearing_spacer", bearing_spacer()))
    p.append(("print_move", "upper_disc", upper_disc()))
    p.append(("print_move", "drive_hub", drive_hub()))
    p.append(("gear", "ring_gear", ring_gear()))
    p.append(("gear", "pinion", pinion()))
    p.append(("print_fixed", "motor_mount", motor_mount()))
    p.append(("motor", "nema17_17HS4401", nema17()))
    for k in STATIONS:
        cx, cy, fx = cell_geom(k)
        w = k in WEIGHED
        kind = "cell" if w else "cell_opt"
        x0, x1 = min(cx, fx) - 10.5, max(cx, fx) + 10.5
        p.append((kind, "cell_" + k, box(x0, x1, cy - 6.35, cy + 6.35, Z_CELL0, Z_CELL1)))
        p.append((kind, "spacer_fixed_" + k, box(fx - 12, fx + 12, cy - 6.35, cy + 6.35, Z_CELL1, Z_LD0)))
        p.append((kind, "spacer_loaded_" + k, box(cx - 12, cx + 12, cy - 6.35, cy + 6.35, Z_CELL1, Z_LD0)))
        if w:
            p.append(("pad", "pad_" + k, pad(cx, cy)))
            for dx in (-5, 5):
                p.append(("screw", "scr_l_%s%+d" % (k, dx), screw_flat(cx + dx, cy, Z_LD1, 25.0)))
        else:
            p.append(("plug", "plug_" + k, plug(cx, cy)))
        for dx in (-5, 5):
            p.append(("screw", "scr_f_%s%+d" % (k, dx), screw_flat(fx + dx, cy, Z_LD1, 25.0)))
    ang_name = {int(v) if v <= 180 else int(v): k for k, v in STATIONS.items()}
    # 270 -> S, 330 -> D, 30 -> A, etc. keys as int angles
    name_of = {}
    for k, a in STATIONS.items():
        name_of[int(round(a)) % 360] = k
    for i, a in enumerate(HOLE_ANGLES):
        x, y = polar(R_ST, a)
        z0 = Z_LD1          # flush: same height on disc or on pad
        p.append(("puck", "puck_%d" % i, puck_at(x, y, z0, yaw=a)))
        p.append(("glass", "cup_%d" % i, norme_cup(x, y, z0 + CP.WELL_FLOOR_T)))
    p.append(("print_fixed", "nozzle_arm", nozzle_arm()))
    for sx in (-1, 1):
        p.append(("print_fixed", "pump_strip_%+d" % sx,
                  box(15 if sx > 0 else -195, 195 if sx > 0 else -15, 200, 206, 82, 118)))
        for k in range(4):
            xc = sx * (35 + 45 * k)
            p.append(("pump", "pump_%+d_%d" % (sx, k), box(xc - 20, xc + 20, 206, 262, 82, 118)))
    for row, yb in enumerate((315.0, 405.0)):
        for k, xb in enumerate((-150.0, -50.0, 50.0, 150.0)):
            p.append(("bottle", "bottle_%d_%d" % (row, k), M.bottle(xb, yb)))
    return p


def pair_check(parts):
    return M.pair_check([t for t in parts if t[0] != "screw"])


def expected_overlap(b):
    a, c = b[0], b[1]
    if set((a, c)) == {"pinion", "ring_gear"}:
        return True
    if a.startswith("puck_") and c.startswith("cup_") and a.split("_")[1] == c.split("_")[1]:
        return True
    return False


def clearances(P):
    def d(a, b):
        return P[a].val().distance(P[b].val())
    pitch = 2 * R_ST * math.sin(math.pi / N_CUPS)
    w, _ = wrap_frac()
    return [
        ("count N / disc OD / radius R", float(N_CUPS), "6 / 280 / 119"),
        ("wrap fraction (rule >= 0.60)", w, ">=0.60"),
        ("puck-to-puck gap", pitch - PUCK_D, "~29"),
        ("cup-rim-to-rim gap", pitch - CUP_RIM, "~29"),
        ("print margin vs 290 usable bed", 290.0 - OD, ">=10"),
        ("hole radial clearance (original)", (HOLE_D - PUCK_D) / 2, "0.6"),
        ("puck vs bearing (inner gap)", R_ST - PUCK_D / 2 - 70.0, "4.0"),
        ("puck outer overhang past disc", R_ST + PUCK_D / 2 - OD / 2, "24.0"),
        ("pad top vs disc top (flush)", 0.0, "0.0"),
        ("relief depth around pad", RELIEF, "0.5"),
        ("puck (N) vs lower disc (should be 0.5, over the relief)", d("puck_0", "lower_disc"), "0.5 relief"),
        ("puck (N) vs pad (sits on pad)", d("puck_0", "pad_N"), "0 = contact"),
        ("neighbour pucks solid", d("puck_0", "puck_1"), "~29"),
        ("upper vs lower disc", d("upper_disc", "lower_disc"), "~11"),
        ("pad vs lower disc (0.5 stop + relief)", d("pad_N", "lower_disc"), "0.5 stop"),
        ("optional cell A vs cross sticks", min(d("cell_A", "cross_stick_-1"), d("cell_A", "cross_stick_+1")), ">10"),
        ("cell N vs cross sticks", min(d("cell_N", "cross_stick_-1"), d("cell_N", "cross_stick_+1")), ">10"),
        ("ring gear vs cross sticks", min(d("ring_gear", "cross_stick_-1"), d("ring_gear", "cross_stick_+1")), ">2"),
        ("nema vs cross sticks", min(d("nema17_17HS4401", "cross_stick_-1"), d("nema17_17HS4401", "cross_stick_+1")), ">2"),
        ("nema vs cell N / A", min(d("nema17_17HS4401", "cell_N"), d("nema17_17HS4401", "cell_A")), ">5"),
        ("cup rim vs nozzle underside", Z_ARM0 - (Z_LD1 + CP.WELL_FLOOR_T + CUP_H), ">=15"),
        ("motor body above floor", Z_BODY0, ">=20"),
    ]


def overhang_rows(P):
    rows = []
    for nm, key, rot in (
        ("lower_disc (top up)", "lower_disc", None),
        ("upper_disc (underside on bed)", "upper_disc", None),
        ("puck cylinder (floor on bed, original)", "puck_1", None),
        ("pad (puck face on bed)", "pad_N", (1, 0, 0)),
        ("plug (top on bed)", "plug_A", (1, 0, 0)),
        ("bearing_spacer", "bearing_spacer", None),
        ("nozzle_arm", "nozzle_arm", None),
        ("ring_gear (flat, teeth up)", "ring_gear", None),
        ("pinion (flat, teeth up)", "pinion", None),
        ("drive_hub (flange on bed)", "drive_hub", (1, 0, 0)),
        ("motor_mount (plate on bed)", "motor_mount", None),
    ):
        s = P[key]
        if rot:
            s = s.rotate((0, 0, 0), rot, 180)
        bb = s.val().BoundingBox()
        s = s.translate((0, 0, -bb.zmin))
        fl, st, bb = M.overhang(s)
        rows.append((nm, bb.xlen, bb.ylen, bb.zlen, fl, st))
    return rows


def render_iso(parts, path):
    t, c = M.tris_of(parts, 0.7)
    fig = plt.figure(figsize=(12, 10.5), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-250, 250); ax.set_ylim(-230, 430); ax.set_zlim(0, 460)
    ax.set_box_aspect((500, 660, 460)); ax.view_init(elev=24, azim=-52)
    ax.set_axis_off(); ax.patch.set_visible(False)
    fig.suptitle("v2.5 concept B2v3  ·  6 original Ø90 pucks  ·  Ø280 discs (K1 Max, one shot)  ·  flush weigh pads",
                 color=INK, fontsize=12.4, x=0.03, ha="left", y=0.975)
    fig.text(0.03, 0.935,
             "Front (guest) is bottom-left. Six U-slots at 60°. Pads are flush with the lower disc; a 0.5 mm relief around each pad means the puck is weighed on the pad only.",
             color=INK, fontsize=8.8, va="top")
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.10, top=0.90)
    fig.canvas.draw()

    def note(xyz, text, off, ha="left"):
        x2, y2, _ = proj3d.proj_transform(*xyz, ax.get_proj())
        ax.annotate(text, xy=(x2, y2), xytext=off, textcoords="offset points", fontsize=8.3, color=INK,
                    ha=ha, va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.92))

    note((0, 119, 206), "POUR (back): flush pad + cell", (-80, 110), "right")
    note((0, -119, 206), "LOAD / SERVE (front): flush pad + cell", (-80, -50), "right")
    note((-80, -70, 150), "upper disc Ø280, 6 U-slots", (-110, 30), "right")
    note((140, -70, 132), "lower disc Ø280, flush top", (170, -30))
    mx, my = polar(MOTOR_C, MOTOR_ANG)
    note((mx, my, 40), "17HS4401 + printed 16T pinion", (10, -120))
    note((50, 30, 85), "printed 96T ring (6:1)", (100, -20))
    note((0, 150, 226), "fixed nozzle arm", (30, 100))
    note((150, 410, 200), "bottles stand upright behind", (60, 90))
    kinds = {k for k, _, _ in parts}
    fig.legend(handles=[Patch(facecolor=M.C[k], label=M.LABEL[k]) for k in M.C if k in kinds],
               loc="lower left", frameon=False, fontsize=8, ncol=3, labelcolor=INK)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_top(parts, path, title, labels):
    t, c = M.tris_of(parts, 0.35)
    pts = t[:, :, :2]; order = np.argsort(t[:, :, 2].mean(axis=1))
    fig, ax = plt.subplots(figsize=(10.5, 11.0), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-255, 255); ax.set_ylim(-250, 470)
    for (x, y, s) in labels:
        ax.text(x, y, s, fontsize=8.3, color=INK, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.92))
    ax.text(0, 452, "bottles stand upright behind the machine (8 shown)", ha="center", fontsize=9, color=INK)
    ax.set_title(title, color=INK, fontsize=11.5, loc="left")
    kinds = {k for k, _, _ in parts}
    ax.legend(handles=[Patch(facecolor=M.C[k], label=M.LABEL[k]) for k in M.C if k in kinds],
              loc="lower center", bbox_to_anchor=(0.5, -0.07), ncol=3, frameon=False, fontsize=7.5)
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_section(parts, path):
    """Section through the POUR station, plane y = R_ST, looking toward +y."""
    Y0 = R_ST
    # puck_0 is at 90° = N
    keep = {"lower_disc", "upper_disc", "puck_0", "cup_0", "pad_N",
            "cell_N", "spacer_fixed_N", "spacer_loaded_N",
            "scr_l_N-5", "scr_l_N+5", "scr_f_N-5", "scr_f_N+5",
            "puck_1", "puck_5"}
    cutter = box(-80, 130, Y0 - 0.05, Y0 + 55, 95, 220)
    sub = []
    for kind, name, s in parts:
        if name in keep:
            try:
                cs = s.intersect(cutter)
                if cs.val().Volume() > 1e-3:
                    sub.append((kind, name, cs))
            except Exception:
                pass
    t, c = M.tris_of(sub, 0.45)
    pts = t[:, :, [0, 2]]
    depth = -t[:, :, 1].mean(axis=1)
    order = np.argsort(depth, kind="stable")
    fig, ax = plt.subplots(figsize=(12.8, 8.4), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-82, 132); ax.set_ylim(78, 198)

    def call(xy, txy, s, ha="left"):
        ax.annotate(s, xy=xy, xytext=txy, fontsize=8.5, color=INK, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5))

    call((-33, 168), (-78, 186), "original Ø90 puck (unchanged),\nNorme 9 oz cup in the well")
    call((30, 150), (48, 184), "upper index disc Ø280:\nfloats 11 mm over the lower disc")
    call((-30, 132.0), (-78, 160), "FLUSH: pad top and disc top are at the same height.\nPuck steps neither up nor down.")
    call((-35, 131.6), (-78, 146), "0.5 mm relief (Ø96, past the puck floor):\nat the station the puck sits on the pad only")
    call((-35, 128.2), (-78, 112), "0.5 mm gap under the cap = overload stop")
    call((-31, 124), (48, 108), "Ø64 stem in Ø66 hole")
    call((0, 116), (-78, 96), "4 mm spacer; cell hangs free below the disc")
    call((0, 110), (22, 90), "load cell, loaded end under the pad")
    call((54, 116), (58, 96), "fixed end, same 4 mm spacer")
    call((80, 126), (82, 142), "lower disc Ø280 × 12,\nscrewed to the cross sticks")
    ax.set_title("Weigh station section (pour, through the cell axis)  ·  flush pad, 0.5 mm relief, 0.5 mm overload stop",
                 color=INK, fontsize=11.5, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def main():
    M._setup_font()
    parts = build()
    P = {n: s for _, n, s in parts}
    bad = pair_check(parts)
    real = [b for b in (bad or []) if not expected_overlap(b)]
    print("solids:", len(parts), " overlaps:", real if real else "none (mesh + cup-in-well ignored)")
    if bad:
        print("  raw pairs:", bad)
    w, beta = wrap_frac()
    pitch = 2 * R_ST * math.sin(math.pi / N_CUPS)
    print(f"\nPACKING: N={N_CUPS}  disc Ø{OD:.0f}  R={R_ST} mm  wrap={w*100:.1f}% (beta={beta:.1f} deg)  "
          f"pitch={pitch:.2f}  puck gap={pitch-PUCK_D:.2f}  rim gap={pitch-CUP_RIM:.2f}  "
          f"bearing gap={R_ST-PUCK_D/2-70:.1f}  overhang={R_ST+PUCK_D/2-OD/2:.1f}  "
          f"print margin vs 290={290-OD:.0f} mm")
    print(f"DRIVE: 17HS4401  {PINION_T}T/{RING_T}T  module {GEAR_M}  ratio {RATIO:.0f}:1  "
          f"C={MOTOR_C:.1f} mm  sticks at y=±{STICK_Y:.0f}")
    print("PAD: flush with disc top; 0.5 mm Ø96 relief; 0.5 mm overload gap under the cap")
    print("\nclearances (mm):")
    for nm, v, tgt in clearances(P):
        print(f"  {nm:66s} {v:7.2f}   target {tgt}")
    print("\nprint-orientation overhang:")
    for nm, x, y, z, fl, st in overhang_rows(P):
        print(f"  {nm:44s} {x:6.1f} x {y:6.1f} x {z:5.1f} mm   flat roofs {fl:7.1f}   steep {st:6.1f} mm2")
    render_iso(parts, RENDERS / "discs_v3_iso.png")
    render_top(parts, RENDERS / "discs_v3_top.png",
               "v2.5 concept B2v3  ·  top  ·  6 original Ø90 pucks on Ø280 discs  ·  flush weigh pads",
               [(0, -119, "LOAD / SERVE\n(flush pad)"), (0, 119, "POUR\n(flush pad)"),
                (0, 0, "hub through\nthe bearing")])
    render_section(parts, RENDERS / "discs_v3_section_station.png")
    print("renders written")


if __name__ == "__main__":
    main()
