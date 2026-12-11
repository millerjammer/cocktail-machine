"""v2.5 turntable DETAIL design (from concept B2v3).

Run:  /tmp/cqenv/bin/python model_detail.py
Writes step/*.step (print orientation), renders/*.png, print_estimates.csv and prints checks.
"""
from __future__ import annotations
import math, itertools, sys, csv, shutil, textwrap
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import model as M
from model import box, cyl, ring, polar, hcyl_y, CREAM, INK
sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage")
import cparams as CP
import parts as carriage_parts
sys.path.insert(0, str(HERE))
import dparams_v25 as D

STEP = HERE / "step"; STEP.mkdir(exist_ok=True)
REN = HERE / "renders"; REN.mkdir(exist_ok=True)

M.C.update({
    "puck": "#8E6BBF", "pad": "#D6407A", "plug": "#8FC3C3",
    "cell": "#3E5EA8", "cell_opt": "#9FB2DA", "screw": "#222222",
    "stick": "#D9A441", "legs": "#8F979E", "gt2": "#5B3A29",
    "belt": "#2B2B2B", "pulley": "#B8BEC4", "elec": "#E07A3F", "spacer": "#6FA86A", "board": "#2F8F5B", "tube": "#9ED3F0",
})
M.LABEL.update({
    "puck": "cup puck rev2 (Ø90, curved two-piece sole)", "pad": "flush weigh pads",
    "plug": "flush plugs (unweighed stations)", "cell": "load cells (owned)",
    "cell_opt": "optional cells (later)", "screw": "screws", "stick": "new 400 mm 2020 (uncut)",
    "legs": "reused: H-ring + 80 mm risers (legs)", "print_fixed": "printed, fixed",
    "print_move": "printed, turns", "glass": "Norme 9 oz cups", "gt2": "printed hub with 120T GT2 teeth",
    "belt": "GT2 280 mm loop, 6 mm", "pulley": "20T GT2 pulley (owned)",
    "motor": "NEMA17 42 mm, 40 mm body (owned)", "elec": "electronics keep-out (PSU / Pi / driver)",
    "spacer": "cell spacers 4 mm", "board": "HX711 and MOSFET boards", "tube": "3 x 5 outlet tubes (route sketch)",
})


# ---------------------------------------------------------------- helpers
def csk(x, y, ztop, zbot, d=4.5, head=8.6):
    h = (head - d) / 2
    cone = cq.Workplane("XY").add(
        cq.Solid.makeCone(d / 2, head / 2, h, cq.Vector(x, y, ztop - h), cq.Vector(0, 0, 1)))
    return cyl(d, zbot - 1, ztop, x, y).union(cone).union(cyl(head, ztop, ztop + 1, x, y))


def csk_up(x, y, zbot, ztop, d=5.5, head=10.5):
    """countersink opening DOWN (on the bed face of a plate): 45 deg cone, prints without support."""
    h = (head - d) / 2
    cone = cq.Workplane("XY").add(
        cq.Solid.makeCone(head / 2, d / 2, h, cq.Vector(x, y, zbot), cq.Vector(0, 0, 1)))
    return cyl(d, zbot, ztop + 1, x, y).union(cone).union(cyl(head, zbot - 1, zbot, x, y))


def rbox(L0, L1, W, z0, z1, ox, oy, yaw):
    """box from L0..L1 along local x, +-W/2 along local y, yawed about z, placed at (ox, oy)."""
    b = box(L0, L1, -W / 2, W / 2, z0, z1)
    return b.rotate((0, 0, 0), (0, 0, 1), yaw).translate((ox, oy, 0))


def slot_z(x0, y0, x1, y1, d, z0, z1, n=None):
    """vertical slot = union of round holes along a short line (keeps holes round, no teardrops)."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = n or max(2, int(L / 0.5) + 1)
    s = None
    for i in range(n):
        t = i / (n - 1)
        c = cyl(d, z0, z1, x0 + t * (x1 - x0), y0 + t * (y1 - y0))
        s = c if s is None else s.union(c)
    if L > 1.0:  # straight sides
        a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        s = s.union(rbox(0, L, d, z0, z1, x0, y0, a))
    return s


def hull2(points):
    pts = sorted(set(points))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def circ_pts(cx, cy, r, n=180):
    return [(round(cx + r * math.cos(2 * math.pi * i / n), 5), round(cy + r * math.sin(2 * math.pi * i / n), 5))
            for i in range(n)]


def gt2_profile(teeth, z0, z1, cx=0.0, cy=0.0):
    """GT2 pulley/ring external profile: tips on PD-0.508, round grooves 0.75 deep."""
    pd = teeth * 2 / math.pi
    rt = (pd - 0.508) / 2
    rg = 0.555
    rc = rt - 0.75 + rg
    c0 = max(-1.0, min(1.0, (rt * rt - rc * rc - rg * rg) / (2 * rc * rg)))
    ph0 = math.acos(c0)
    pts = []
    for i in range(teeth):
        th = 2 * math.pi * i / teeth
        ct, st = math.cos(th), math.sin(th)
        for j in range(9):
            ph = (2 * math.pi - ph0) - j * (2 * math.pi - 2 * ph0) / 8
            lx, ly = rc + rg * math.cos(ph), rg * math.sin(ph)
            pts.append((cx + lx * ct - ly * st, cy + lx * st + ly * ct))
        # one mid-tip point
        tm = th + math.pi / teeth
        pts.append((cx + rt * math.cos(tm), cy + rt * math.sin(tm)))
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0)), rt


def st_xy(k):
    return polar(D.R_ST, D.STATIONS[k])


def cell_frame(k):
    """loaded pair centred under the station; unit vector u from loaded to fixed end; yaw (deg)."""
    lx, ly = st_xy(k)
    if k == "N":
        yaw = -D.N_S_CELL_YAW
    elif k == "S":
        yaw = 180.0 - D.N_S_CELL_YAW
    else:
        yaw = 180.0 if lx > 0 else 0.0
    u = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    return (lx, ly), u, yaw


def cell_holes(k):
    (lx, ly), u, yaw = cell_frame(k)
    o = D.CELL_OFFSET
    L = [(lx + s * u[0], ly + s * u[1]) for s in (o - 5.0, o + 5.0)]
    F = [(lx + s * u[0], ly + s * u[1]) for s in (o + 49.0, o + 59.0)]
    return L, F


def screw_flat(x, y, ztop, L, d=3.8, head=8.0):
    h = (head - d) / 2
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(d / 2, head / 2, h, cq.Vector(x, y, ztop - h), cq.Vector(0, 0, 1)))
    return cyl(d, ztop - L, ztop - h + 0.01, x, y).union(cone)


def screw_flat_up(x, y, zbot, L, d=3.8, head=8.0):
    """flat head screw inserted from below, head flush at zbot."""
    return screw_flat(x, y, -zbot, L, d, head).mirror("XY")


def screw_button(x, y, zface, L, d, head_d, head_h, up=True):
    """head under/over a face; shank goes away from the head. up=True: head below zface, shank upward."""
    if up:
        return cyl(head_d, zface - head_h, zface, x, y).union(cyl(d, zface - 0.01, zface + L, x, y))
    return cyl(head_d, zface, zface + head_h, x, y).union(cyl(d, zface - L, zface + 0.01, x, y))


# ---------------------------------------------------------------- printed parts
def hub_gt2():
    """Printed as modelled: bottom flange on the bed. 120T GT2 band + 45° top flange chamfer."""
    fl0 = cyl(D.HUB_FL_D, D.Z_HUB0, D.Z_BELT0)
    band, rt = gt2_profile(D.RING_T, D.Z_BELT0 - 0.01, D.Z_BELT1 + 0.01)
    r_fl = D.HUB_FL_D / 2
    ch = r_fl - rt
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(rt, r_fl, ch, cq.Vector(0, 0, D.Z_BELT1), cq.Vector(0, 0, 1)))
    fl1 = cyl(D.HUB_FL_D, D.Z_BELT1 + ch - 0.01, D.Z_BELT1 + ch + 1.5)
    tube = cyl(D.HUB_TUBE_OD, D.Z_BELT1 + ch + 1.49, D.Z_UD0)
    h = fl0.union(band).union(cone).union(fl1).union(tube)
    h = h.cut(cyl(D.HUB_ID, D.Z_HUB0 - 1, D.Z_UD0 + 1))
    for a in range(0, 360, 60):
        x, y = polar(D.HUB_SCREW_R, a)
        h = h.cut(cyl(2.9, D.Z_UD0 - 12, D.Z_UD0 + 1, x, y))
    return h


def bearing_spacer():
    r = ring(112, 89, D.Z_BR1, D.Z_UD0)
    for a in (45, 135, 225, 315):
        x, y = polar(D.BR_IN_PCD / 2, a)
        r = r.cut(cyl(4.5, D.Z_BR1 - 1, D.Z_UD0 + 1, x, y))
    return r


def motor_xy():
    return D.MOTOR_C, 0.0


def cell_spacer(x, y, yaw, t=None):
    t = D.CELL_SPACER_T if t is None else t
    s = rbox(-12, 12, 12.7, D.Z_LD0 - t, D.Z_LD0, x, y, yaw)
    u = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    for d in (-5, 5):
        s = s.cut(cyl(4.5, D.Z_LD0 - t - 1, D.Z_LD0 + 1, x + d * u[0], y + d * u[1]))
    return s


_PUCK = None
def puck_at(cx, cy, z0, yaw=0.0):
    """t177 two-piece puck (curved sole + body), sits on the pad at z0."""
    global _PUCK
    if _PUCK is None:
        import puck_rev2 as pr
        _PUCK = pr.assembled()
    p = _PUCK.rotate((0, 0, 0), (0, 0, 1), yaw) if yaw else _PUCK
    return p.translate((cx, cy, z0))


def norme_cup(cx, cy, z0):
    def lof(d0, d1, hh, zz):
        return (cq.Workplane("XY").center(cx, cy).circle(d0 / 2).workplane(offset=hh)
                .circle(d1 / 2).loft().translate((0, 0, zz)))
    return lof(CP.CUP_BASE_OD, CP.CUP_RIM_OD, CP.CUP_H, z0).cut(
        lof(CP.CUP_BASE_OD - 2.4, CP.CUP_RIM_OD - 2.4, CP.CUP_H - 3, z0 + 3))


# ---------------------------------------------------------------- printed parts (t111 revision)
def station_hole(x, y):
    """Ø97 bore over a 45° cone (r 42.5 at the disc bottom -> 48.5): the cone is the pad's overload stop.
    The lower disc prints top-down, so the cone is a 45° overhang and the bore sits on the bed."""
    rb = D.ST_R - (D.ST_Z_CONE - D.Z_LD0)
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(rb, D.ST_R, D.ST_Z_CONE - D.Z_LD0,
                                                    cq.Vector(x, y, D.Z_LD0), cq.Vector(0, 0, 1)))
    return cone.union(cyl(2 * rb, D.Z_LD0 - 1, D.Z_LD0 + 0.01, x, y)).union(
        cyl(2 * D.ST_R, D.ST_Z_CONE - 0.01, D.Z_LD1 + 1, x, y))


def lower_ribs():
    """6 mm ribs on the underside, clipped wherever they would meet anything."""
    z0, z1 = D.Z_LD0 - D.LD_RIB_H, D.Z_LD0 + 0.01
    r = None
    def add(s):
        nonlocal r
        r = s if r is None else r.union(s)
    for a in D.WEB_ANGLES:
        add(rbox(58.0, D.OD / 2 - 1.0, D.RIB_W, z0, z1, 0, 0, a))
    add(ring(D.OD, D.OD - 5.0, z0, z1))                  # 2.5 mm edge skirt = drip edge
    add(ring(D.LD_HOLE + 7.0, D.LD_HOLE, z0, z1))         # collar round the Ø115 hole
    keep = cyl(D.OD, z0 - 1, z1 + 1).cut(cyl(D.LD_HOLE, z0 - 2, z1 + 2))
    r = r.intersect(keep)
    cut = None
    def ko(s):
        nonlocal cut
        cut = s if cut is None else cut.union(s)
    for k in D.STATIONS:
        x, y = st_xy(k)
        ko(cyl(2 * (D.ST_R + 1.5), z0 - 1, z1 + 1, x, y))
        (lx, ly), u, yaw = cell_frame(k)
        o = D.CELL_OFFSET
        ko(rbox(o - 10.5 - 3, o + 64.5 + 3, 12.7 + 6, z0 - 1, z1 + 1, lx, ly, yaw))
    for sy in (-1, 1):
        ko(box(-D.OD, D.OD, sy * D.STICK_Y - 11, sy * D.STICK_Y + 11, z0 - 1, z1 + 1))
    mx, my = motor_xy()
    ko(box(mx - 22, mx + 22, my - 14, my + 14, z0 - 1, z1 + 1))
    for a in D.EXP_ANGLES:
        x, y = polar(D.EXP_PCD / 2, a)
        ko(cyl(14.0, z0 - 1, z1 + 1, x, y))
    return r.cut(cut)


def lower_disc(ribs=True):
    d = cyl(D.OD, D.Z_LD0, D.Z_LD1).cut(cyl(D.LD_HOLE, D.Z_LD0 - 1, D.Z_LD1 + 1))
    if ribs:
        d = d.union(lower_ribs())
    z_lo = D.Z_LD0 - D.LD_RIB_H - 1
    for a in (45, 135, 225, 315):
        x, y = polar(D.BR_OUT_PCD / 2, a)
        d = d.cut(cyl(3.9, D.Z_LD1 - 6.5, D.Z_LD1 + 1, x, y))
    for k in D.STATIONS:
        x, y = st_xy(k)
        d = d.cut(station_hole(x, y))
        _, F = cell_holes(k)
        for fx, fy in F:
            d = d.cut(csk(fx, fy, D.Z_LD1, z_lo))
    for x, y in D.LD_STICK_SCREWS:
        d = d.cut(csk(x, y, D.Z_LD1, z_lo, d=5.5, head=10.5))
    for a in D.EXP_ANGLES:
        x, y = polar(D.EXP_PCD / 2, a)
        d = d.cut(csk(x, y, D.Z_LD1, z_lo))
    return d


def upper_ribs(z_top):
    z0, z1 = z_top - 0.01, z_top + D.UD_RIB_H
    r = None
    for a in D.WEB_ANGLES:
        s = rbox(D.BOSS_OD / 2 - 1, D.OD / 2 - 2.0, D.UD_RIB_W, z0, z1, 0, 0, a)
        r = s if r is None else r.union(s)
    r = r.union(ring(2 * 67.0, 2 * 63.0, z0, z1))
    for a in D.HOLE_ANGLES:
        x, y = polar(D.R_ST, a)
        r = r.cut(cyl(D.HOLE_D + 6.0, z0 - 1, z1 + 1, x, y))
    for a in D.EXP_ANGLES:
        x, y = polar(D.EXP_PCD / 2, a)
        r = r.cut(cyl(13.0, z0 - 1, z1 + 1, x, y))
    return r


def upper_disc(t=None, boss_id=None, boss_t=None, ribs=True):
    t = D.UD_T if t is None else t
    boss_id = D.BOSS_ID if boss_id is None else boss_id
    boss_t = D.BOSS_T if boss_t is None else boss_t
    z1 = D.Z_UD0 + t
    d = cyl(D.OD, D.Z_UD0, z1).union(ring(D.BOSS_OD, boss_id, z1 - 0.01, z1 + boss_t))
    if ribs:
        d = d.union(upper_ribs(z1))
    for a in D.HOLE_ANGLES:
        x, y = polar(D.R_ST, a)
        d = d.cut(cyl(D.HOLE_D, D.Z_UD0 - 1, z1 + 20, x, y))
    for a in (45, 135, 225, 315):
        x, y = polar(D.BR_IN_PCD / 2, a)
        d = d.cut(cyl(3.9, D.Z_UD0 - 1, D.Z_UD0 + 9.5, x, y))
    for a in range(0, 360, 60):
        x, y = polar(D.HUB_SCREW_R, a)
        d = d.cut(cyl(3.4, D.Z_UD0 - 1, z1 + boss_t + 1, x, y))
    for a in D.EXP_ANGLES:
        x, y = polar(D.EXP_PCD / 2, a)
        d = d.cut(csk(x, y, z1, D.Z_UD0))
    return d


def motor_mount():
    """t166: 10 mm plate BETWEEN the now-coplanar cross sticks, bolted into the sticks' INNER Y-face T-slots
    (slot centre z 90). M5 slots in x give belt tension. The already-printed disc stays at z 120 on 20 mm spacers,
    so this mount no longer hangs under the sticks (that would drop the pulley 20 mm below the hub)."""
    mx, my = motor_xy()
    yin = D.STICK_Y - 10                      # 71: inner face of each stick
    p = box(mx - 30, mx + 30, -yin, yin, D.Z_FACE, D.Z_MP1)          # 90-96, against the motor face
    for sy in (-1, 1):                                                # thicker pads at the stick ends, down to z 86, clear of the motor (y ±21)
        y0, y1 = sorted((sy * 50.0, sy * yin))
        p = p.union(box(mx - 30, mx + 30, y0, y1, D.Z_MP0, D.Z_FACE + 0.01))
    p = p.cut(cyl(D.PILOT_D + 0.6, D.Z_MP0 - 1, D.Z_MP1 + 1, mx, my))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):            # M3 slots: 30 (Jim) .. 31 (standard)
        a, b = D.NEMA_HOLES[0] / 2, D.NEMA_HOLES[1] / 2
        p = p.cut(slot_z(mx + sx * a, my + sy * a, mx + sx * b, my + sy * b, 3.4, D.Z_MP0 - 1, D.Z_MP1 + 1, n=3))
    # 2 x M5 into each stick's inner T-slot, slotted ±5 mm in x for belt tension; counterbore from the inside
    for sy in (-1, 1):
        y_face = sy * yin
        # holes along Y, through the last 8 mm of the plate, at z = 90 (slot centre)
        for dx in (-15, 15):
            p = p.cut(hz_y([(mx + dx, 90.0)], 5.5, y_face - (8 if sy > 0 else 0) - 1, y_face + (0 if sy > 0 else 8) + 1))
            # 10.4 mm counterbore 4 mm deep, opening toward the machine centre
            if sy > 0:
                p = p.cut(hz_y([(mx + dx, 90.0)], 10.4, y_face - 8, y_face - 4))
            else:
                p = p.cut(hz_y([(mx + dx, 90.0)], 10.4, y_face + 4, y_face + 8))
            # slot the 5.5 hole ± TENSION in x
            for t in list(np.linspace(-D.TENSION, D.TENSION, 6))[1:-1]:
                p = p.cut(hz_y([(mx + dx + t, 90.0)], 5.5, y_face - (8 if sy > 0 else 0) - 1, y_face + (0 if sy > 0 else 8) + 1))
    for sy in (-1, 1):                                            # cable-tie slots for the motor lead
        p = p.cut(box(mx + 24, mx + 27, sy * 30 - 5, sy * 30 + 5, D.Z_MP0 - 1, D.Z_MP1 + 1))
    return p


def stick_spacer(x, y):
    """20 mm spacer between a coplanar stick (top z 100) and the already-printed lower disc (bottom z 120).
    20 x 20 to match the stick, M5 clearance through. Qty 4."""
    p = box(x - 10, x + 10, y - 10, y + 10, D.Z_ST1, D.Z_LD0)
    return p.cut(cyl(5.5, D.Z_ST1 - 1, D.Z_LD0 + 1, x, y))


def pad(k):
    """Ø94 flush cap (top at z 128). t144/t145 shrinks the pad rim 2 mm (was Ø96).
    t146 opens the 45° overload cone so its gap matches the 1.5 mm cap-to-bore
    gap (r 42 at z 121 to r 47 at z 126). The pad can sit ~1.5 mm off-centre
    before any contact; vertical stop travel is also 1.5 mm. t137 relief and
    recessed heads are kept. Clamp bosses still come down to z 120. M4 heads
    sit 3 mm below the pad top."""
    cx, cy = st_xy(k)
    r_top = D.ST_R - D.PAD_GAP - D.PAD_RIM_SHRINK   # 47
    # 45° cone meets r_top where the disc cone is r_top + PAD_CONE_GAP → z 126
    zc = D.ST_Z_CONE - D.ST_R + r_top + D.PAD_CONE_GAP
    z_under = D.Z_LD0 + D.PAD_UNDER_RELIEF          # 121
    cap = cyl(2 * r_top, zc, D.Z_LD1, cx, cy)
    try:
        cap = cap.faces(">Z").edges().chamfer(0.5)
    except Exception:
        pass
    h = zc - z_under                                 # 5; 45° so r_bot = r_top - 5 = 42
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(r_top - h, r_top, h, cq.Vector(cx, cy, z_under), cq.Vector(0, 0, 1)))
    p = cap.union(cone)
    # clamp bosses: 1 mm down to z 120, over the loaded spacer, so the screws can clamp
    (lx, ly), u, yaw = cell_frame(k)
    o = D.CELL_OFFSET
    boss = rbox(-12, 12, 12.7, D.Z_LD0, z_under + 0.05,
                lx + o * u[0], ly + o * u[1], yaw)
    p = p.union(boss)
    L, _ = cell_holes(k)
    rec = D.PAD_SCREW_RECESS
    for x, y in L:
        p = p.cut(cyl(8.6, D.Z_LD1 - rec, D.Z_LD1 + 1, x, y))          # 3 mm counterbore
        p = p.cut(csk(x, y, D.Z_LD1 - rec, D.Z_LD0))                   # csk at the counterbore floor
    return p


def plug(k):
    """drop-in, no screws: rests ON the 45° cone (flush), hollow 3.5 mm shell.
    Unchanged in t144/t145 (still Ø96); only the weigh pad shrinks."""
    cx, cy = st_xy(k)
    r_top = D.ST_R - D.PAD_GAP                       # 48, Ø96
    zc = D.ST_Z_CONE - D.PAD_GAP                     # 125.5
    h = zc - D.Z_LD0
    outer = cyl(2 * r_top, zc - 0.01, D.Z_LD1, cx, cy).union(
        cq.Workplane("XY").add(cq.Solid.makeCone(r_top - h, r_top, h, cq.Vector(cx, cy, D.Z_LD0), cq.Vector(0, 0, 1))))
    inner = cq.Workplane("XY").add(cq.Solid.makeCone(r_top - h - 3.5 - 1, r_top - 3.5, h + 1,
                                                     cq.Vector(cx, cy, D.Z_LD0 - 1), cq.Vector(0, 0, 1)))
    return outer.cut(inner)


def hz_y(pts, d, y0, y1):
    """round holes along Y at (x, z) points."""
    return cq.Workplane("XZ").pushPoints(pts).circle(d / 2).extrude(-(y1 - y0)).translate((0, y0, 0))


def hz_x(pts, d, x0, x1):
    """round holes along X at (y, z) points."""
    return cq.Workplane("YZ").pushPoints(pts).circle(d / 2).extrude(x1 - x0).translate((x0, 0, 0))


def hcyl_x(d, x0, x1, y, z):
    """solid cylinder along X from x0 to x1, axis at (y, z)."""
    return (cq.Workplane("YZ").center(y, z).circle(d / 2).extrude(x1 - x0).translate((x0, 0, 0)))


ELEC_ITEMS = [   # (name, x0, x1, y0, y1, z0, z1): reserved keep-outs, positions inside the zones
    ("psu_on_edge", -135.0, 80.0, 216.0, 266.0, 3.0, 118.0),        # BOSYTRO 215 x 115 x 50, standing on its long edge
    ("octopus_v11", -135.0, 25.0, 108.0, 208.0, 9.0, 42.0),         # 160 x 100, holes 150 x 90, A4988s + heatsinks
    ("pi_4_5", 30.0, 115.0, 108.0, 164.0, 8.0, 30.0),
    ("boost_12_24", 30.0, 80.0, 168.0, 198.0, 8.0, 28.0),
    # t167: the 6 HX711 boards left the box; they sit in drip hoods on the rail outer faces (see hx711_hood)
]


def zone_solids():
    out = {}
    for nm, (xs, ys, zs) in (("zone_T", D.ZONE_T), ("zone_L", D.ZONE_L)):
        out[nm] = box(xs[0], xs[1], ys[0], ys[1], zs[0], zs[1])
    return out


def pump_wall():
    """t165 / COC-25 rev2: ONE vertical wall on the rear face of the rear shelf beam (y 310-318), 8 pumps.
    Flanges bolt to the FRONT face with M3 self-tap (heads face the turntable); motors poke BACK through the wall
    over / under the shelf beams toward the bottles. M5 counterbores stay on the rear face, between the motor rows."""
    hw, y0, y1, (z0, z1) = D.PW_HW, D.PW_Y0, D.PW_Y1, D.PW_Z
    w = box(-hw, hw, y0, y1, z0, z1).edges("|Y").fillet(6.0)
    pts = [(x, D.PW_M5_Z) for x in D.PW_M5_X]
    w = w.cut(hz_y(pts, 5.5, y0 - 1, y1 + 1)).cut(hz_y(pts, D.PW_CB_D, y1 - D.PW_CB_T, y1 + 1))
    bw, bh = D.BIG_HOLES
    for xc in D.BIG_XC:
        w = w.cut(hz_y([(xc, D.BIG_ZC)], D.BIG_MH_D, y0 - 1, y1 + 1))
        w = w.cut(hz_y([(xc + sx * bw / 2, D.BIG_ZC + sz * bh / 2) for sx in (-1, 1) for sz in (-1, 1)],
                       D.M3_TAP, y0 - 1, y0 + D.PW_TAP_DEPTH))
    for xc in D.SM_XC:
        w = w.cut(hz_y([(xc, D.SM_ZC)], D.SM_MH_D, y0 - 1, y1 + 1))
        w = w.cut(hz_y([(xc - D.SM_HOLES / 2, D.SM_ZC), (xc + D.SM_HOLES / 2, D.SM_ZC)], D.M3_TAP, y0 - 1, y0 + D.PW_TAP_DEPTH))
    return w


def _pump(xc, zc, fl, head_d, head_l, motor_d, motor_l, barb_dx):
    """Flange against the wall's FRONT face (y = PW_Y0); head toward the turntable; motor through the wall toward +y."""
    y0 = D.PW_Y0
    fw, fh, ft = fl
    p = box(xc - fw / 2, xc + fw / 2, y0 - ft, y0, zc - fh / 2, zc + fh / 2)
    p = p.union(hcyl_y(head_d, y0 - ft - head_l, y0 - ft, xc, zc))
    p = p.union(hcyl_y(motor_d, y0, y0 + motor_l, xc, zc))
    yb = y0 - ft - head_l / 2
    for sx in (-1, 1):
        p = p.union(cyl(D.BARB_D, zc + head_d / 2 - 3, zc + head_d / 2 + D.BARB_L, xc + sx * barb_dx, yb))
    return p


def pump_small(xc):
    return _pump(xc, D.SM_ZC, D.SM_FLANGE, D.SM_HEAD_D, D.SM_HEAD_L, D.SM_MOTOR_D, D.SM_MOTOR_L, D.SM_BARB_DX)


def pump_big(xc):
    return _pump(xc, D.BIG_ZC, D.BIG_FLANGE, D.BIG_HEAD_D, D.BIG_HEAD_L, D.BIG_MOTOR_D, D.BIG_MOTOR_L, D.BIG_BARB_DX)


def mosfet_carrier(sx=1):
    """Plate on the OUTER x face of a 2040 upright (2 x 2 M5 into the two T-slots) carrying one 56 x 50 MOSFET module on slotted
    M3 self-tap bosses. sx=+1 is the model; the -x carrier is the mirror image (print one mirrored)."""
    py, pz, pt = D.MB_CARRIER
    xf = D.UPR_X[1]
    yc, zc = 290.0, D.MB_ZC
    pl = box(xf, xf + pt, yc - py / 2, yc + py / 2, zc - pz / 2, zc + pz / 2).edges("|X").fillet(5.0)
    h5 = [(yc + dy, zc + dz) for dy in (-10.0, 10.0) for dz in (-34.0, 34.0)]
    pl = pl.cut(hz_x(h5, 5.5, xf - 1, xf + pt + 1)).cut(hz_x(h5, D.PW_CB_D, xf + pt - 3.0, xf + pt + 1))
    xt, h = xf + pt, D.MB_PAD_H
    vb = -D.MB_L / 2 + D.MB_HOLE_EDGE           # hole row, 5 mm in from the bottom edge
    du = D.MB_HOLE_DU / 2
    for u in (-du, du):
        boss = box(xt - 0.01, xt + h, yc + u - 9.5, yc + u + 9.5, zc + vb - 4.5, zc + vb + 4.5).edges("|X").fillet(3.5)
        boss = boss.cut(hz_x([(yc + u - 3.55, zc + vb), (yc + u + 3.55, zc + vb)], D.M3_TAP, xt + 1, xt + h + 1))
        boss = boss.cut(box(xt + 1, xt + h + 1, yc + u - 3.55, yc + u + 3.55, zc + vb - 1.45, zc + vb + 1.45))
        pl = pl.union(boss)
        pad = cq.Workplane("YZ").center(yc + u, zc - vb).circle(4.0).extrude(h).translate((xt - 0.01, 0, 0))
        pl = pl.union(pad)
    return pl if sx > 0 else pl.mirror("YZ")


def mosfet_board(sx=1):
    """Visual model of the 4-ch opto MOSFET module (56 x 50 x ~13): pcb + 2 terminal rows (inputs one side, outputs the other)."""
    xf = D.UPR_X[1] + D.MB_CARRIER[2] + D.MB_PAD_H
    yc, zc = 290.0, D.MB_ZC
    b = box(xf, xf + D.MB_T, yc - D.MB_W / 2, yc + D.MB_W / 2, zc - D.MB_L / 2, zc + D.MB_L / 2)
    for y0, y1, zh in ((-25.0, -16.0, 12.0), (16.0, 25.0, 12.0)):
        b = b.union(box(xf + D.MB_T, xf + D.MB_T + zh, yc + y0, yc + y1, zc - 25.0, zc + 25.0))
    for dz in (-15.0, -5.0, 5.0, 15.0):                                  # the four MOSFET / opto stacks
        b = b.union(box(xf + D.MB_T, xf + D.MB_T + 9.0, yc - 7.0, yc + 7.0, zc + dz - 3.0, zc + dz + 3.0))
    return b if sx > 0 else b.mirror("YZ")


def tube_solids():
    """Outlet tubes (3 x 5, OD 5) from the FRONT-facing barbs to the dispense-arm ear.
    Big outlets rise in front of the wall and go over the bridge; little outlets duck under the shelf beams
    (z ~126, the slot between the box lid at 124 and the beam at 130), then rise in front of the front beam."""
    out = {}
    for order, xc in enumerate(D.BIG_XC):
        xb = xc - math.copysign(D.BIG_BARB_DX, xc)
        zb = D.BIG_ZC + D.BIG_HEAD_D / 2 + D.BARB_L
        yb = D.PW_Y0 - D.BIG_FLANGE[2] - D.BIG_HEAD_L / 2
        xt = -7.5 + 5.0 * order
        zt = D.BRIDGE_Z0 + 22.0 + 2 * order
        out[("big", xc)] = [(xb, yb, zb), (xb, yb, zt), (xt, 262.0, zt)]
    for order, xc in enumerate(D.SM_XC):
        xb = xc - math.copysign(D.SM_BARB_DX, xc)
        zb = D.SM_ZC + D.SM_HEAD_D / 2 + D.BARB_L
        yb = D.PW_Y0 - D.SM_FLANGE[2] - D.SM_HEAD_L / 2
        xt = -7.5 + 5.0 * order
        zt = D.BRIDGE_Z0 + 22.0 + 8.0 + 2 * order
        # t174: the electronics box (x +-138, y 150-270, up to z 218.5) now fills the space in front of the beams, so the
        # little outlets run sideways in the gap between the rear tie (top z 100) and the front shelf beam (bottom z 150),
        # just in front of the little heads (y 280), out to the -x lane beside the box (x -144), climb there, and cross
        # over the box top to the arm ear.
        k = 3 - order                       # lane: the +x-most tube runs lowest
        zl = 116.0 + 8.0 * k
        xl, yl = -(D.EBOX_X + 6.0), 262.0 - 6.0 * k
        out[("sm", xc)] = [(xb, yb, zb), (xb, yb, zl), (xb, 280.0, zl), (xl, 280.0, zl), (xl, yl, zl),
                           (xl, yl, 226.0 + 4.0 * k), (xt, 262.0, zt)]
    return out


def _tube_workplane(path, d):
    segs = []
    for a, b in zip(path[:-1], path[1:]):
        v = cq.Vector(*b) - cq.Vector(*a)
        segs.append(cq.Solid.makeCylinder(d / 2, v.Length, cq.Vector(*a), v.normalized()))
        segs.append(cq.Solid.makeSphere(d / 2, cq.Vector(*b)))
    return cq.Workplane("XY").add(cq.Compound.makeCompound(segs))


def dispense_arm():
    z0, T = D.Z_ARM0, D.ARM_T
    yb = D.HEAD_SCREW_Y + 9.0
    ye = D.MAST_Y0 - 8.0
    blk = box(-34, 34, D.R_ST - 30, yb, z0, z0 + T)
    bar = box(-20, 20, yb - 0.01, ye, z0, z0 + T)
    ear = box(-20, 20, ye, D.MAST_Y0, z0, z0 + 40)
    a = blk.union(bar).union(ear)
    for gx in (-20.0, 16.0):                                       # gussets (rise from the bar as printed)
        g = (cq.Workplane("YZ").polyline([(ye, z0 + T - 0.01), (ye, z0 + 38), (ye - 60, z0 + T - 0.01)]).close()
             .extrude(4.0).translate((gx, 0, 0)))
        a = a.union(g)
    W = D.HEAD_BODY_D + 0.6                                          # U-slot, open to the front
    a = a.cut(box(-W / 2, W / 2, D.R_ST - 31, D.R_ST, z0 - 1, z0 + T + 1)).cut(cyl(W, z0 - 1, z0 + T + 1, 0, D.R_ST))
    a = a.cut(cyl(2.9, z0 + T - 10, z0 + T + 1, 0, D.HEAD_SCREW_Y))  # head screw, M3 self-tap
    a = a.cut(hz_y([(-8.0, z0 + 22), (8.0, z0 + 22)], 5.5, D.MAST_Y0 - 10, D.MAST_Y0 + 1))   # 2 x M5 into bridge T-nuts
    for x in (-12.0, 8.0):                                           # zip-tie slots for the tube bundle
        a = a.cut(box(x, x + 4, 190, 200, z0 - 1, z0 + T + 1))
    return a


def port_axes():
    """(top point, unit direction) for each ring port; ring port 0 points to the back (mast)."""
    zt = D.Z_ARM0 + D.ARM_T + D.HEAD_FL_T
    th = math.radians(D.PORT_TILT)
    out = []
    for i in range(D.N_PORTS):
        a = math.radians(90 + 360.0 * i / D.N_PORTS)
        p = (D.PORT_R_TOP * math.cos(a), D.R_ST + D.PORT_R_TOP * math.sin(a), zt)
        dv = (-math.sin(th) * math.cos(a), -math.sin(th) * math.sin(a), -math.cos(th))
        out.append((p, dv))
    out.append(((0.0, D.R_ST, zt), (0.0, 0.0, -1.0)))               # centre port
    return out


def dispense_head():
    z0, T = D.Z_ARM0, D.ARM_T
    zt = z0 + T + D.HEAD_FL_T
    zb = z0 - D.HEAD_DROP
    h = cyl(D.HEAD_FL_D, z0 + T, zt, 0, D.R_ST).union(cyl(D.HEAD_BODY_D, zb, z0 + T + 0.01, 0, D.R_ST))
    hole_d = D.TUBE_OD - D.TUBE_GRIP
    tips, holes = None, None
    for p, dv in port_axes():
        L_b = (zt - zb) / -dv[2]
        pb = cq.Vector(p[0] + dv[0] * L_b, p[1] + dv[1] * L_b, zb)
        tl = D.TIP_L / -dv[2]
        back = cq.Vector(-dv[0] * 0.5, -dv[1] * 0.5, -dv[2] * 0.5)
        tip = cq.Workplane("XY").add(cq.Solid.makeCone(D.TUBE_OD / 2 + 1.4, D.TUBE_OD / 2 + 0.7, tl + 0.5,
                                                       pb + back, cq.Vector(*dv)))
        tips = tip if tips is None else tips.union(tip)
        Ltot = (zt - zb + D.TIP_L) / -dv[2] + 2.0
        hl = cq.Workplane("XY").add(cq.Solid.makeCylinder(hole_d / 2, Ltot + 2,
                                                          cq.Vector(p[0] - dv[0], p[1] - dv[1], zt + 1), cq.Vector(*dv)))
        holes = hl if holes is None else holes.union(hl)
    h = h.union(tips).cut(holes)
    h = h.cut(cyl(3.4, z0 + T - 1, zt + 1, 0, D.HEAD_SCREW_Y))
    return h


def tip_spacing():
    pts = []
    zt = D.Z_ARM0 + D.ARM_T + D.HEAD_FL_T
    zb = D.Z_ARM0 - D.HEAD_DROP
    for p, dv in port_axes():
        L_b = (zt - zb) / -dv[2]
        pts.append((p[0] + dv[0] * L_b, p[1] + dv[1] * L_b))
    return min(math.dist(a, b) for a, b in itertools.combinations(pts, 2)) - (D.TUBE_OD + 2.8)



# ---------------------------------------------------------------- bought parts
def bearing():
    b = ring(140, 89, D.Z_BR0, D.Z_BR1)
    for pcd in (D.BR_OUT_PCD, D.BR_IN_PCD):
        for a in (45, 135, 225, 315):
            x, y = polar(pcd / 2, a)
            b = b.cut(cyl(5.1, D.Z_BR0 - 1, D.Z_BR1 + 1, x, y))
    return b


def nema():
    mx, my = motor_xy()
    s = D.NEMA_SIDE / 2
    body = box(mx - s, mx + s, my - s, my + s, D.Z_FACE - D.NEMA_BODY, D.Z_FACE - 0.01)
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        body = body.cut(cyl(2.5, D.Z_FACE - 4.5, D.Z_FACE, mx + sx * 15, my + sy * 15))
    pilot = cyl(D.PILOT_D, D.Z_FACE - 0.02, D.Z_FACE + 2.0, mx, my)
    shaft = cyl(5.0, D.Z_FACE, D.Z_FACE + 24.0, mx, my)
    return body.union(pilot).union(shaft)


def pulley20():
    mx, my = motor_xy()
    band, rt = gt2_profile(D.PINION_T, D.Z_BELT0, D.Z_BELT1, mx, my)
    p = cyl(16, D.Z_PUL0, D.Z_BELT0, mx, my).union(band).union(cyl(16, D.Z_BELT1, D.Z_BELT1 + 1.0, mx, my))
    return p.cut(cyl(5.05, D.Z_PUL0 - 1, D.Z_PUL1 + 1, mx, my)), rt


def belt(rt_ring, rt_pin):
    mx, my = motor_xy()
    outer = hull2(circ_pts(0, 0, D.RING_PD / 2 + 0.63, 240) + circ_pts(mx, my, D.PIN_PD / 2 + 0.63, 60))
    inner = hull2(circ_pts(0, 0, rt_ring + 0.08, 240) + circ_pts(mx, my, rt_pin + 0.08, 60))
    o = cq.Workplane("XY").polyline(outer).close().extrude(D.Z_BELT1 - D.Z_BELT0 - 0.4).translate((0, 0, D.Z_BELT0 + 0.2))
    i = cq.Workplane("XY").polyline(inner).close().extrude(D.Z_BELT1 - D.Z_BELT0 + 2).translate((0, 0, D.Z_BELT0 - 1))
    return o.cut(i)


def overlaps(parts):
    kind = {n: k for k, n, _ in parts}
    raw = M.pair_check([p for p in parts if p[0] != "tube"])
    real, exp = [], []
    for a, b, v in raw:
        ka, kb = kind[a], kind[b]
        cup = (a.startswith("puck_") and b.startswith("cup_") and a.split("_")[1] == b.split("_")[1])
        if cup or (ka, kb) in EXPECTED or (kb, ka) in EXPECTED:
            exp.append((a, b, v))
        else:
            real.append((a, b, v))
    return real, exp


# ---------------------------------------------------------------- frame (Jim's stock, zero cuts)
FRAME = []   # (kind, name, stock, solid)


def frame_parts():
    f = []
    H = D.FR_HW
    for sx in (-1, 1):
        x0, x1 = sorted((sx * D.Y_RAIL_X[0], sx * D.Y_RAIL_X[1]))
        f.append(("f400", "rail_Y%+d" % sx, "2020 x 400 (side rail, extends out the back)",
                  box(x0, x1, D.Y_RAIL_Y[0], D.Y_RAIL_Y[1], 80, 100)))
        for tag, (ya, yb) in (("f", D.LEG_FY), ("r", D.LEG_RY)):
            f.append(("f80", "leg_%s%+d" % (tag, sx), "2020 x 80 (owned)", box(x0, x1, ya, yb, 0, 80)))
    f.append(("f300", "tie_front", "2020 x 300", box(-H, H, D.TIE_F[0], D.TIE_F[1], 80, 100)))
    f.append(("f300", "tie_rear", "2020 x 300", box(-H, H, D.TIE_R[0], D.TIE_R[1], 80, 100)))
    for sy in (-1, 1):
        f.append(("stick", "cross_stick_%+d" % sy, "2020 x 300",
                  box(-H, H, sy * D.STICK_Y - 10, sy * D.STICK_Y + 10, D.Z_ST0, D.Z_ST1)))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * D.UPR_X[0], sx * D.UPR_X[1]))
        f.append(("f2040", "upright_%+d" % sx, "2040 x 400 (owned)", box(x0, x1, D.UPR_Y[0], D.UPR_Y[1], 0, 400)))
    f.append(("f300", "shelf_beam_f", "2020 x 300", box(-H, H, D.MAST_Y0, D.MAST_Y0 + 20, D.SHELF_Z[0], D.SHELF_Z[1])))
    f.append(("f300", "shelf_beam_r", "2020 x 300", box(-H, H, D.MAST_Y0 + 20, D.MAST_Y0 + 40, D.SHELF_Z[0], D.SHELF_Z[1])))
    f.append(("f300", "dispense_bridge", "2020 x 300", box(-H, H, D.MAST_Y0, D.MAST_Y0 + 20, D.BRIDGE_Z0, D.BRIDGE_Z0 + 20)))
    return f


BRACKETS = [
    ("side rail front ends -> front tie", 4), ("side rail rear ends -> rear tie", 4), ("rear tie -> 2040 uprights", 4),
    ("legs (80) -> side rails (4 legs x 2)", 8), ("cross sticks (coplanar, butt) -> rail inner faces (4 ends x 2)", 8),
    ("2040 uprights -> rail rear ends (flush in x)", 2), ("pump-shelf beams -> uprights (4 ends x 2)", 8),
    ("dispense bridge -> uprights (2 ends x 2)", 4),
]


# ---------------------------------------------------------------- assembly

def hx711_hood(sx=1, yc=0.0):
    """t167 / COC-26: one-piece drip hood for an HX711, bolted to the OUTER face of a 2020 side rail.
    Built on the +x rail (outer face x = 170); the -x hood is the YZ mirror. Board long axis along the rail (y),
    short axis in z, centred on the T-slot at z 90. Print with flip='x' (rail face on the bed, pins and roof up)."""
    xf = D.Y_RAIL_X[1]
    T = D.HX_PLATE
    half = D.HX_L / 2 + D.HX_MY + D.HX_WALL
    y0, y1 = yc - half, yc + half
    zb1 = 90.0 + D.HX_W / 2
    z0, z1 = 80.0, zb1 + D.HX_MZ + D.HX_ROOF_T
    p = box(xf, xf + T, y0, y1, z0, z1)
    for dy in (-D.HX_M5_DY, D.HX_M5_DY):
        p = p.cut(hz_x([(yc + dy, 90.0)], 5.5, xf - 1, xf + T + 1))
        p = p.cut(hz_x([(yc + dy, 90.0)], 10.4, xf + T - D.HX_CB_T, xf + T + 1))
    y_h = yc - D.HX_L / 2 + D.HX_HOLE_END
    x_sh = xf + T + D.HX_SHLDR_H
    for sz in (-1, 1):
        z_h = 90.0 + sz * D.HX_HOLE_SP / 2
        p = p.union(hcyl_x(D.HX_SHLDR_D, xf + T - 0.05, x_sh, y_h, z_h))
        p = p.union(hcyl_x(D.HX_PIN_D, x_sh - 0.05, x_sh + D.HX_PIN_H, y_h, z_h))
    x_out = xf + T + D.HX_SHLDR_H + D.HX_T + D.HX_OUT
    roof = box(xf + T - 0.05, x_out, y0, y1, z1 - D.HX_ROOF_T, z1)
    # 45° drip edge (prints as a 45° overhang, not a flat roof)
    lip = (cq.Workplane("XZ")
           .polyline([(x_out - D.HX_LIP, z1 - D.HX_ROOF_T),
                      (x_out,            z1 - D.HX_ROOF_T),
                      (x_out,            z1 - D.HX_ROOF_T - D.HX_LIP)]).close()
           .extrude(-(y1 - y0)).translate((0, y0, 0)))
    p = p.union(roof).union(lip)
    for y_w0, y_w1 in ((y0, y0 + D.HX_WALL), (y1 - D.HX_WALL, y1)):
        w = box(xf + T - 0.05, x_out, y_w0, y_w1, z0, z1)
        xc = xf + T + D.HX_SHLDR_H + D.HX_T + 4.0
        w = w.cut(box(xc - D.HX_SLOT_W / 2, xc + D.HX_SLOT_W / 2, y_w0 - 1, y_w1 + 1,
                      z0 - 1, z0 + D.HX_SLOT_H - D.HX_SLOT_W / 2))
        w = w.cut(hcyl_x(D.HX_SLOT_W, xf + T - 0.2, x_out + 1, (y_w0 + y_w1) / 2,
                         z0 + D.HX_SLOT_H - D.HX_SLOT_W / 2))
        p = p.union(w)
    return p if sx > 0 else p.mirror("YZ")


def hx711_board(sx=1, yc=0.0):
    """Visual of Jim's HX711 (34.3 x 21.1 x 1.6) on the hood pins, terminals at the end opposite the holes."""
    xf = D.Y_RAIL_X[1] + D.HX_PLATE + D.HX_SHLDR_H
    p = box(xf, xf + D.HX_T, yc - D.HX_L / 2, yc + D.HX_L / 2, 90.0 - D.HX_W / 2, 90.0 + D.HX_W / 2)
    y_h = yc - D.HX_L / 2 + D.HX_HOLE_END
    for sz in (-1, 1):
        p = p.cut(hz_x([(y_h, 90.0 + sz * D.HX_HOLE_SP / 2)], 2.54, xf - 1, xf + D.HX_T + 1))
    ye = yc + D.HX_L / 2 - 6.0
    p = p.union(box(xf + D.HX_T, xf + D.HX_T + 8.0, ye, ye + 6.0, 90.0 - 8.0, 90.0 + 8.0))
    return p if sx > 0 else p.mirror("YZ")


def build():
    p = []
    for kind, name, stock, s in frame_parts():
        p.append((kind, name, s))
    p.append(("print_fixed", "lower_disc", lower_disc()))
    p.append(("bearing", "bearing", bearing()))
    p.append(("print_move", "bearing_spacer", bearing_spacer()))
    p.append(("print_move", "upper_disc", upper_disc()))
    p.append(("gt2", "hub_gt2", hub_gt2()))
    pl, rt_pin = pulley20()
    _, rt_ring = gt2_profile(D.RING_T, 0, 1)
    p.append(("pulley", "pulley_20t", pl))
    p.append(("belt", "belt_280", belt(rt_ring, rt_pin)))
    p.append(("print_fixed", "motor_mount", motor_mount()))
    p.append(("motor", "nema17", nema()))
    for nm, bx0, bx1, by0, by1, bz0, bz1 in ELEC_ITEMS:
        p.append(("elec", "keepout_" + nm, box(bx0, bx1, by0, by1, bz0, bz1)))
    p.append(("print_fixed", "pump_wall", pump_wall()))
    for i, xc in enumerate(D.BIG_XC):
        p.append(("pump", "pump_big_%d" % i, pump_big(xc)))
    for i, xc in enumerate(D.SM_XC):
        p.append(("pump", "pump_sm_%d" % i, pump_small(xc)))
    for sx in (-1, 1):
        p.append(("print_fixed", "mosfet_carrier_%+d" % sx, mosfet_carrier(sx)))
        p.append(("board", "mosfet_board_%+d" % sx, mosfet_board(sx)))
    for sx, yc, st in D.HX_PLACES:
        p.append(("print_fixed", "hx711_hood_" + st, hx711_hood(sx, yc)))
        p.append(("board", "hx711_board_" + st, hx711_board(sx, yc)))
    for (k, xc), path in tube_solids().items():
        p.append(("tube", "tube_%s_%d" % (k, xc), _tube_workplane(path, D.TUBE_D)))
    p.append(("print_fixed", "dispense_arm", dispense_arm()))
    p.append(("print_head", "dispense_head", dispense_head()))
    for k in D.STATIONS:
        (lx, ly), u, yaw = cell_frame(k)
        w = k in D.WEIGHED
        kind = "cell" if w else "cell_opt"
        o = D.CELL_OFFSET
        p.append((kind, "cell_" + k, rbox(o - 10.5, o + 64.5, 12.7, D.Z_LD0 - 4 - 12.7, D.Z_LD0 - 4, lx, ly, yaw)))
        fx, fy = lx + (o + 54) * u[0], ly + (o + 54) * u[1]
        p.append(("spacer", "spacer_fixed_" + k, cell_spacer(fx, fy, yaw)))
        if w:
            p.append(("spacer", "spacer_loaded_" + k, cell_spacer(lx + o * u[0], ly + o * u[1], yaw)))
        L, F = cell_holes(k)
        p.append(("pad", "pad_" + k, pad(k)) if w else ("plug", "plug_" + k, plug(k)))
        if w:
            for i, (x, y) in enumerate(L):
                p.append(("screw", "scr_cell_%s%d" % (k, i),
                          screw_flat(x, y, D.Z_LD1 - D.PAD_SCREW_RECESS, 16.0)))
            for i, (x, y) in enumerate(F):
                p.append(("screw", "scr_cell_%s%d" % (k, i + 2),
                          screw_flat(x, y, D.Z_LD1, 20.0)))
        else:
            for i, (x, y) in enumerate(F):
                p.append(("screw", "scr_cell_%s%d" % (k, i), screw_flat(x, y, D.Z_LD1, 20.0)))
    for i, a in enumerate(D.HOLE_ANGLES):
        x, y = polar(D.R_ST, a)
        p.append(("puck", "puck_%d" % i, puck_at(x, y, D.Z_LD1, yaw=a)))
        p.append(("glass", "cup_%d" % i, norme_cup(x, y, D.Z_LD1 + CP.WELL_FLOOR_T)))
    for row, yb in enumerate(D.BOTTLE_ROWS):
        for k, xb in enumerate((-150.0, -50.0, 50.0, 150.0)):
            p.append(("bottle", "bottle_%d_%d" % (row, k), M.bottle(xb, yb)))
    mx, _ = motor_xy()
    for a in (45, 135, 225, 315):
        x, y = polar(D.BR_OUT_PCD / 2, a)
        p.append(("screw", "scr_br_out_%d" % a, screw_flat(x, y, D.Z_BR1, 16.0)))
        x, y = polar(D.BR_IN_PCD / 2, a)
        p.append(("screw", "scr_br_in_%d" % a, screw_flat_up(x, y, D.Z_BR0, 20.0)))
    zb = D.Z_UD1 + D.BOSS_T
    for a in range(0, 360, 60):
        x, y = polar(D.HUB_SCREW_R, a)
        p.append(("screw", "scr_hub_%d" % a, screw_button(x, y, zb, 20.0, 2.8, 5.7, 1.65, up=False)))
    for x, y in D.LD_STICK_SCREWS:
        p.append(("spacer", "stick_spacer_%+d%+d" % (x, y), stick_spacer(x, y)))
        p.append(("screw", "scr_ld_%+d%+d" % (x, y), screw_flat(x, y, D.Z_LD1, 32.0, d=4.8, head=10.0)))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        p.append(("screw", "scr_nema_%+d%+d" % (sx, sy),
                  screw_button(mx + sx * 15, sy * 15, D.Z_MP1, 10.0, 2.8, 5.5, 3.0, up=False)))
    yin = D.STICK_Y - 10
    for sy in (-1, 1):
        yf = sy * yin
        for dx in (-15, 15):
            if sy > 0:
                sh = hcyl_y(4.8, yf - 8, yf + 10, mx + dx, 90.0).union(hcyl_y(10.0, yf - 8, yf - 5, mx + dx, 90.0))
            else:
                sh = hcyl_y(4.8, yf - 10, yf + 8, mx + dx, 90.0).union(hcyl_y(10.0, yf + 5, yf + 8, mx + dx, 90.0))
            p.append(("screw", "scr_mm_%+d%+d" % (dx, sy), sh))
    return p


ENGAGE = [
    ("bearing outer -> lower disc", "M4x16 flat, 10 ring + 6.0 in Ø3.9x6.5 blind (1.5 floor)"),
    ("bearing inner -> upper disc", "M4x20 flat, 10 ring + 1.2 spacer + 8.8 in Ø3.9x9.5 blind (4 plate + 7 boss)"),
    ("hub -> upper disc", "M3x20 button from the boss top, 11 boss + 9 in Ø2.9x12 hub tap"),
    ("cell loaded (through pad)", "M4x16 flat, head 3 mm below pad top: 5 pad + 4 spacer + 7 into the cell thread (M4x20 would nearly poke through)"),
    ("cell fixed (through disc)", "M4x20 flat, 8 disc + 4 spacer + 8 into the cell thread (still M4x20 with the 5 mm spacer: 7 mm in the thread)"),
    ("lower disc -> sticks", "M5x32 flat into T-nut (8 disc + 20 spacer + ~4 in nut), t166 20 mm spacers"),
    ("motor mount -> sticks", "4 x M5x12 button from the inside, 4 mm counterbore (6 plate left) + 1.8 lip + 6.2 in the inner T-slot, t166"),
    ("motor -> mount", "M3x10 button, 6 plate + 4 into motor (30/31 slots)"),
    ("pump wall -> shelf beam (rear face)", "4 x M5x12 button from the BACK, 4 mm counterbore (4 wall left) + 1.8 slot lip + 6.2 in the T-nut; between the two motor rows at z 140"),
    ("pumps -> pump wall", "M3x10 button from the FRONT into Ø2.9 x 7 blind self-tap holes: little pump 3 flange + 7 in the wall, big pump 4 flange + 6 (1 mm floor at the rear face)"),
    ("MOSFET carrier -> upright", "2 x 2 M5x12 button, 3 mm counterbore (3 plate left) + 1.8 lip + 7.2 in the T-nut; both outer T-slots (y 280 / 300)"),
    ("MOSFET module -> carrier", "2 x M3x8 button through the pcb (1.6) into slotted Ø2.9 bosses (5 high + 6 plate): 6.4 mm in plastic"),
    ("HX711 hood -> rail outer T-slot", "2 x M5x12 button, 3 mm counterbore (1.5 plate left) + 1.8 lip + 7.2 in the T-nut; z 90, 24 mm apart"),
    ("HX711 board -> hood", "two printed Ø2.2 x 5.5 pins through Ø2.54 holes, 2.2 mm shoulder standoff; no board screws (optional mushroom or a drop of CA)"),
    ("dispense arm -> bridge", "2 x M5x12 button through the ear (8) into bridge T-nuts"),
    ("dispense head -> arm", "1 x M3x16 button, 4 flange + 10 in Ø2.9 arm tap"),
]


EXPECTED = (("screw", "cell"), ("screw", "cell_opt"), ("screw", "stick"), ("screw", "motor"),
            ("screw", "bearing"), ("screw", "gt2"), ("screw", "print_move"), ("screw", "print_fixed"),
            ("pulley", "motor"))

# ---------------------------------------------------------------- assembly
def clearances(P):
    def d(a, b):
        return P[a].val().distance(P[b].val())
    exp_xy = [polar(D.EXP_PCD / 2, a) for a in D.EXP_ANGLES]
    cell_fix = []
    for k in D.STATIONS:
        _, F = cell_holes(k)
        cell_fix += F
    min_exp_cell = min(math.hypot(a[0] - b[0], a[1] - b[1]) for a in exp_xy for b in cell_fix)
    def min_web(rad):
        best = 1e9
        for (x, y) in exp_xy:
            for a in D.HOLE_ANGLES:
                sx, sy = polar(D.R_ST, a)
                best = min(best, math.hypot(x - sx, y - sy) - rad - 8.6 / 2)
        return best
    fix_web = min(math.hypot(fx - st_xy(k)[0], fy - st_xy(k)[1]) - 4.3 - D.ST_R
                  for k in D.STATIONS for fx, fy in cell_holes(k)[1])
    cells = [n for n in P if n.startswith("cell_")]
    elec = [n for n in P if n.startswith("keepout_")]
    bottles = [n for n in P if n.startswith("bottle_")]
    pumps = [n for n in P if n.startswith("pump_") and n != "pump_wall"]
    carr = ["mosfet_carrier_-1", "mosfet_carrier_+1"]; brds = ["mosfet_board_-1", "mosfet_board_+1"]
    Zs = zone_solids()
    def dz(zn, n):
        return Zs[zn].val().distance(P[n].val())
    def ovl(zn, n):
        a, b = Zs[zn].val().BoundingBox(), P[n].val().BoundingBox()
        if a.xmax < b.xmin or b.xmax < a.xmin or a.ymax < b.ymin or b.ymax < a.ymin or a.zmax < b.zmin or b.zmax < a.zmin:
            return 0.0
        try:
            return Zs[zn].val().intersect(P[n].val()).Volume()
        except Exception:
            return 0.0
    others = [n for n in P if not n.startswith(("keepout_", "bottle_", "tube_"))]
    zone_ovl = sum(ovl(zn, n) for zn in Zs for n in others)
    zone_ovl_names = [(zn, n) for zn in Zs for n in others if ovl(zn, n) > 0.5]
    if zone_ovl_names:
        print("ZONE OVERLAPS:", zone_ovl_names)
    def margin(it):
        nm, x0, x1, y0, y1, z0, z1 = it
        best = None
        for zn, (xs, ys, zs) in (("T", D.ZONE_T), ("L", D.ZONE_L)):
            if xs[0] <= (x0 + x1) / 2 <= xs[1] and ys[0] <= (y0 + y1) / 2 <= ys[1] and zs[0] <= (z0 + z1) / 2 <= zs[1]:
                w = 2.4
                lid = 3.0
                best = min(x0 - xs[0] - w, xs[1] - w - x1, y0 - ys[0] - w, ys[1] - w - y1, z0 - zs[0], zs[1] - lid - z1)
        return -99.0 if best is None else best
    item_margin = min(margin(it) for it in ELEC_ITEMS)
    turn_parts = ["lower_disc", "upper_disc", "belt_280", "pulley_20t", "hub_gt2", "motor_mount", "nema17", "cross_stick_-1", "cross_stick_+1"] + cells
    zrim = D.Z_LD1 + CP.WELL_FLOOR_T + CP.CUP_H
    ztip = D.Z_ARM0 - D.HEAD_DROP - D.TIP_L
    pump_top = max(P[n].val().BoundingBox().zmax for n in pumps)
    bottle_top = 300.0
    return [
        ("-- frozen turntable (unchanged from t111) --", 0, ""),
        ("exp hole head edge -> upper slot edge (Ø91.2)", min_web(D.HOLE_D / 2), ">=3"),
        ("exp hole head edge -> station bore edge (Ø97)", min_web(D.ST_R), ">=3"),
        ("cell fixed-screw head -> station bore edge", fix_web, ">=2"),
        ("exp hole -> nearest cell fixed screw (c-c)", min_exp_cell, ">=9"),
        ("lower disc (ribs) vs any cell", min(d("lower_disc", c) for c in cells), ">=2"),
        ("lower disc (ribs) vs belt", d("lower_disc", "belt_280"), ">=2"),
        ("upper disc vs lower disc", d("upper_disc", "lower_disc"), "11.2"),
        ("puck N vs pad N (sits on pad)", d("puck_0", "pad_N"), "0"),
        ("pad N vs lower disc (overload stop)", d("pad_N", "lower_disc"), "~1.06"),
        ("pad N vs cell N (4 mm at the clamp bosses; 5 mm in the relief)", d("pad_N", "cell_N"), "4"),
        ("pad N vs cross stick + (was 0: pad sat on the stick)", d("pad_N", "cross_stick_+1"), ">=1"),
        ("pad S vs cross stick -", d("pad_S", "cross_stick_-1"), ">=1"),
        ("puck N vs cross stick + (z gap)", d("puck_0", "cross_stick_+1"), ">=8"),
        ("cell N vs cross stick +", d("cell_N", "cross_stick_+1"), ">=3"),
        ("-- frame (t135: all cross members 300 mm) --", 0, ""),
        ("rail inner span (300s butt between the 400s)", D.Y_RAIL_X[0] * 2, "300"),
        ("cross sticks / ties abut the rail inner faces (x)", abs(D.FR_HW - D.Y_RAIL_X[0]), "0"),
        ("side rails vs lower disc (nearest, 10 mm in x after t166)", min(d(r, "lower_disc") for r in ("rail_Y-1", "rail_Y+1")), ">=8"),
        ("side rails vs any cell / spacer (nearest)", min(d(r, c) for r in ("rail_Y-1", "rail_Y+1") for c in cells), ">=5"),
        ("side rails vs belt / pulley / hub", min(d(r, c) for r in ("rail_Y-1", "rail_Y+1") for c in ("belt_280", "pulley_20t", "hub_gt2")), ">=20"),
        ("motor mount vs side rail", min(d("motor_mount", "rail_Y-1"), d("motor_mount", "rail_Y+1")), ">=20"),
        ("front tie vs cups (nearest)", min(d("tie_front", "cup_%d" % i) for i in range(6)), ">=10"),
        ("front tie vs lower disc (z gap, disc stayed at 120)", d("tie_front", "lower_disc"), ">=10"),
        ("stick spacers sit on the sticks (abut)", min(d("stick_spacer_%+d%+d" % (x, y), "cross_stick_%+d" % (1 if y > 0 else -1)) for x, y in D.LD_STICK_SCREWS), "0"),
        ("motor mount vs sticks (abuts the inner faces)", min(d("motor_mount", "cross_stick_-1"), d("motor_mount", "cross_stick_+1")), "0"),
        ("upright vs bottles", min(d(u, bt) for u in ("upright_-1", "upright_+1") for bt in bottles), ">=10"),
        ("-- reserved electronics space (not designed yet) --", 0, ""),
        ("zone envelopes overlapping any frame / turntable part (mm3)", zone_ovl, "=0"),
        ("every keep-out inside its zone (min margin after 2.4 wall / 3 lid)", item_margin, ">=0"),
        ("zone L (low, y105-213, top z70) vs lower disc / cells / motor / sticks", min(dz("zone_L", n) for n in turn_parts), ">=5"),
        ("zone T (tall, top z124) vs lower disc", dz("zone_T", "lower_disc"), ">=10"),
        ("zone T vs rear tie / legs (abut = bolted)", min(dz("zone_T", n) for n in ("tie_rear", "leg_r-1", "leg_r+1")), ">=0"),
        ("zone T / L height vs side-rail top (z100)", 0.0, "box top 124 > rail top: box sits BETWEEN rails (x +-140)"),
        ("-- pumps: one wall on the rear shelf beam (t163, 4 big + 4 little) --", 0, ""),
        ("pump wall vs shelf beam r (abuts = bolted)", d("pump_wall", "shelf_beam_r"), "0"),
        ("pump wall vs uprights (x gap)", min(d("pump_wall", u) for u in ("upright_-1", "upright_+1")), ">=5"),
        ("pump wall vs bottles", min(d("pump_wall", bt) for bt in bottles), ">=50"),
        ("pumps (heads, barbs, motors) vs bottles", min(d(pm, bt) for pm in pumps for bt in bottles), ">=20"),
        ("big motor ends vs bottles (assumed 62 mm motors, bottles moved +30)", min(d(pm, bt) for pm in pumps if "big" in pm for bt in bottles), ">=20"),
        ("highest pump part (barb tip) below bottle tops (mm)", bottle_top - pump_top, ">0 (Jim: lower)"),
        ("highest pump part below full-bottle liquid ~z235 (mm)", 235.0 - pump_top, ">0 (no siphon above the pumps)"),
        ("big heads vs shelf beams (z / y pocket)", min(d(pm, b_) for pm in pumps if "big" in pm for b_ in ("shelf_beam_f", "shelf_beam_r")), ">=1"),
        ("little heads vs shelf beams", min(d(pm, b_) for pm in pumps if "sm" in pm for b_ in ("shelf_beam_f", "shelf_beam_r")), ">=1"),
        ("pump heads vs zone T (electronics box)", min(dz("zone_T", pm) for pm in pumps), ">=5"),
        ("pumps vs dispense bridge (barbs just behind the beam, assumed length)", min(d(pm, "dispense_bridge") for pm in pumps), ">=0.5"),
        ("pumps vs dispense arm (heads 6 mm behind the ear in y)", min(d(pm, "dispense_arm") for pm in pumps), ">=5"),
        ("big pumps vs shelf beams (head / motor over the beams)", min(d(pm, b_) for pm in pumps if "big" in pm for b_ in ("shelf_beam_f", "shelf_beam_r")), ">=1"),
        ("little pumps vs shelf beams (heads and barbs under the beams)", min(d(pm, b_) for pm in pumps if "sm" in pm for b_ in ("shelf_beam_f", "shelf_beam_r")), ">=1"),
        ("pumps vs rear tie / side rails / legs (little heads 2 mm over the rear tie)", min(d(pm, n) for pm in pumps for n in ("tie_rear", "rail_Y-1", "rail_Y+1", "leg_r-1", "leg_r+1")), ">=2"),
        ("pumps vs zone T (electronics box)", min(dz("zone_T", pm) for pm in pumps), ">=3"),
        ("pump vs pump (neighbour gap)", min(d(a_, b_) for a_, b_ in itertools.combinations(pumps, 2)), ">=2"),
        ("-- MOSFET carriers (outer faces of the uprights) --", 0, ""),
        ("carrier vs its upright (abuts = bolted)", max(d("mosfet_carrier_+1", "upright_+1"), d("mosfet_carrier_-1", "upright_-1")), "0"),
        ("carrier vs shelf beams / bridge / rails / ties (nearest)", min(d(c, n) for c in carr for n in ("shelf_beam_f", "shelf_beam_r", "dispense_bridge", "rail_Y-1", "rail_Y+1", "tie_rear", "tie_front")), ">=5"),
        ("carrier vs bottles", min(d(c, bt) for c in carr for bt in bottles), ">=30"),
        ("module vs bottles", min(d(b_, bt) for b_ in brds for bt in bottles), ">=30"),
        ("-- HX711 drip hoods (outer faces of the side rails, t167) --", 0, ""),
        ("hood vs its rail (abuts = bolted)", max(d("hx711_hood_N", "rail_Y+1"), d("hx711_hood_S", "rail_Y-1")), "0"),
        ("hoods vs legs (outer face only; S is next to the front-left leg)", min(d("hx711_hood_" + st, lg) for st in ("N", "A", "D", "S", "B", "C") for lg in ("leg_f-1", "leg_f+1", "leg_r-1", "leg_r+1")), ">=0"),
        ("hoods vs sticks / disc / cells / belt (outer, so they should miss)", min(d("hx711_hood_" + st, n) for st in ("N", "A", "D", "S", "B", "C") for n in ("cross_stick_-1", "cross_stick_+1", "lower_disc", "cell_N", "cell_S", "cell_A", "cell_B", "cell_C", "cell_D", "belt_280")), ">=5"),
        ("hoods vs MOSFET carriers / pump wall / bottles / zones", min([d("hx711_hood_" + st, n) for st in ("N", "A", "D", "S", "B", "C") for n in carr + ["pump_wall"] + bottles] + [dz(zn, "hx711_hood_" + st) for st in ("N", "A", "D", "S", "B", "C") for zn in Zs]), ">=10"),
        ("hood vs hood (neighbour gap along a rail; tightest is S-C because S is shifted to stay on the rail)", min(d("hx711_hood_" + a, "hx711_hood_" + b) for a, b in (("N", "A"), ("A", "D"), ("B", "C"), ("S", "C"))), ">=4"),
        ("-- dispense head (3x5) --", 0, ""),
        ("dispense tip end vs cup rim (z)", ztip - zrim, ">=8"),
        ("dispense arm vs nearest cup", min(d("dispense_arm", "cup_%d" % i) for i in range(6)), ">=15"),
        ("dispense head vs nearest cup", min(d("dispense_head", "cup_%d" % i) for i in range(6)), ">=8"),
        ("dispense arm vs zone T", dz("zone_T", "dispense_arm"), ">=50"),
        ("drip-tip clear gap (min, tip to tip)", tip_spacing(), ">=0.5"),
        ("dispense tip level vs full-bottle liquid (~z 235): tip - liquid", ztip - 235.0, "<0 => siphon risk, see README"),
    ]


PRINTED = [
    ("lower_disc", "lower_disc", True, 1, "TOP DOWN on the bed (puck face flat), ribs up; csk = 45° bed cones"),
    ("upper_disc", "upper_disc", False, 1, "underside on bed, ribs + boss up, csk on top"),
    ("hub_gt2_120t", "hub_gt2", False, 1, "bottom flange on bed"),
    ("bearing_spacer", "bearing_spacer", False, 1, "flat"),
    ("motor_mount", "motor_mount", True, 1, "t166: top face on the bed so the 4 mm end pads print upward; M5 side holes"),
    ("stick_spacer_20mm", "stick_spacer_+45+81", False, 4, "t166: 20 mm spacer, M5 through, between coplanar stick and lower disc"),
    ("weigh_pad", "pad_N", True, 2, "cap face on bed; t146 Ø94, 1.5 mm cone gap, t137 relief, heads 3 mm recessed"),
    ("station_plug", "plug_A", True, 4, "lid face on bed, hollow up; unchanged Ø96"),
    ("cell_spacer_4mm", "spacer_fixed_A", False, 4, "flat, default in the assembly (8 more if all 6 stations weighed)"),
    ("cell_spacer_5mm", "__spacer5__", False, 4, "optional 5 mm shim, same footprint; swap in at either end of the cell"),
    ("pump_wall", "pump_wall", "y-", 1, "t165: wall on the bed, FRONT (flange) face up: M3 taps open upward, M5 counterbores on the bed, no supports"),
    ("mosfet_carrier", "mosfet_carrier_+1", "x", 2, "t163: plate on the bed, board face up (print one mirrored)"),
    ("hx711_hood", "hx711_hood_N", "x", 6, "t167: rail face on the bed, pins and 45° drip edge up; print 3, then 3 mirrored in the slicer"),
    ("dispense_arm", "dispense_arm", False, 1, "arm on bed, ear + gussets up"),
    ("dispense_head", "dispense_head", True, 1, "flange on bed, drip tips up"),
]

def slab_I(solid, axis, c, w=2.0):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    cut = box(-300, 300, c - w / 2, c + w / 2, 0, 600) if axis == "y" else box(c - w / 2, c + w / 2, -300, 300, 0, 600)
    s = solid.intersect(cut).val()
    pr = GProp_GProps(); BRepGProp.VolumeProperties_s(s.wrapped, pr)
    V = pr.Mass(); Mx = pr.MatrixOfInertia()
    i_rot = Mx.Value(1, 1) if axis == "y" else Mx.Value(2, 2)
    return (i_rot - V * w * w / 12.0) / w, V / w


def stiffness_report():
    rows = []
    old_l, new_l = lower_disc(ribs=False), lower_disc(ribs=True)
    for nm, c in (("lower disc, span between sticks (section y=40)", 40.0),
                  ("lower disc, overhang past stick (section y=100)", 100.0)):
        I0, A0 = slab_I(old_l, "y", c); I1, A1 = slab_I(new_l, "y", c)
        rows.append((nm, I0, I1, A0, A1))
    old_u = upper_disc(t=6.0, boss_id=80.0, boss_t=6.0, ribs=False)
    new_u = upper_disc()
    for nm, c in (("upper disc, cantilever (section x=75)", 75.0), ("upper disc, near rim (section x=125)", 125.0)):
        I0, A0 = slab_I(old_u, "x", c); I1, A1 = slab_I(new_u, "x", c)
        rows.append((nm, I0, I1, A0, A1))
    return rows



# ---------------------------------------------------------------- print orientation / STEP / estimates
def to_print(s, flip):
    if flip is True:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    elif flip == "y":
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    elif flip == "y-":
        s = s.rotate((0, 0, 0), (1, 0, 0), -90)
    elif flip == "x":
        s = s.rotate((0, 0, 0), (0, 1, 0), -90)
    bb = s.val().BoundingBox()
    return s.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def estimate(s, flow=10.0, infill=0.15, shell_t=0.9, dens=1.27):
    v = s.val().Volume()
    a = s.val().Area()
    shell = min(v, a * shell_t)
    dep = shell + infill * (v - shell)
    t_h = dep / flow / 3600 * 1.2 + 0.1
    return v / 1000, dep * dens / 1000, t_h


# ---------------------------------------------------------------- renders
def _fig3d(parts, lims, view, title, sub, tol=0.7, size=(12, 10.5)):
    t, c = M.tris_of(parts, tol)
    fig = plt.figure(figsize=size, facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    (x0, x1), (y0, y1), (z0, z1) = lims
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(*view)
    ax.set_axis_off(); ax.patch.set_visible(False)
    fig.suptitle(title, color=INK, fontsize=12.4, x=0.03, ha="left", y=0.975)
    fig.text(0.03, 0.935, sub, color=INK, fontsize=8.8, va="top")
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.10, top=0.90)
    fig.canvas.draw()
    kinds = {k for k, _, _ in parts}
    fig.legend(handles=[Patch(facecolor=M.C[k], label=M.LABEL[k]) for k in M.C if k in kinds],
               loc="lower left", frameon=False, fontsize=8, ncol=3, labelcolor=INK)

    def note(xyz, text, off, ha="left"):
        x2, y2, _ = proj3d.proj_transform(*xyz, ax.get_proj())
        ax.annotate(text, xy=(x2, y2), xytext=off, textcoords="offset points", fontsize=8.3, color=INK,
                    ha=ha, va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.92))
    return fig, ax, note


EXPLODE = {
    "lower_disc": 0, "pad_": 25, "plug_": 25, "spacer_": -25, "cell_": -50, "scr_cell": 40,
    "bearing": 55, "scr_br_out": 75, "bearing_spacer": 85, "scr_br_in": 30,
    "upper_disc": 120, "scr_hub": 150, "hub_gt2": -70, "belt_280": -100, "pulley_20t": -110,
    "motor_mount": -150, "nema17": -200, "scr_nema": -130, "scr_mm": -170, "puck_": 180,
    "scr_ld": 30,
}


def render_exploded(parts, path):
    sub = []
    for k, n, s in parts:
        if k in ("f80", "f300", "f360", "f400", "f2040", "bottle", "pump", "glass", "elec", "print_head", "board", "tube") or \
                n in ("dispense_arm", "dispense_bridge") or n.startswith(("pump_wall", "mosfet_", "upright", "box_", "rail_", "tie_", "shelf_", "leg_", "cross_")):
            continue
        dz = None
        for key in sorted(EXPLODE, key=len, reverse=True):
            if n == key or n.startswith(key):
                dz = EXPLODE[key]; break
        if dz is None:
            dz = 0
        sub.append((k, n, s.translate((0, 0, dz))))
    fig, ax, note = _fig3d(sub, ((-200, 200), (-200, 200), (-140, 360)), (18, -58),
                           "v2.5 turntable detail  ·  exploded",
                           "Stack, bottom-up: motor mount under the sticks → hub (120T GT2) → lower disc + pads/cells → "
                           "bearing → 1.2 spacer → upper disc → pucks.", tol=0.8)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_drive(parts, path):
    keep = ("hub_gt2", "belt_280", "pulley_20t", "nema17", "motor_mount", "bearing",
            "cross_stick", "scr_nema", "scr_mm", "scr_br_in")
    sub = [t for t in parts if t[1].startswith(keep)]
    cut = box(-60, 130, -110, 110, 0, 160)
    sub = [(k, n, s.intersect(cut)) for k, n, s in sub]
    sub = [t for t in sub if t[2].val().isValid() and t[2].val().Volume() > 1e-3]
    fig, ax, note = _fig3d(sub, ((-60, 130), (-100, 100), (40, 150)), (30, -40),
                           "Drive close-up (discs and pucks hidden)  ·  20T pulley → 280 mm GT2 loop → 120 GT2 teeth printed on the hub (6:1)",
                           "Motor mount hangs under both cross sticks; M5 slots give ±5 mm of belt tension. M3 slots take the 30 mm (measured) "
                           "or 31 mm (standard) pattern.", tol=0.4)
    mx, _ = motor_xy()
    note((mx, 0, D.Z_PUL0 + 8), "owned 20T pulley on the 5 mm D-shaft", (60, 60))
    note((mx + 15, 85, 92), "M5 tension slots (±5)", (80, 60))
    note((0, -38, 108), "120T GT2 band + 45° flange", (-120, -60), "right")
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig)


def render_section(parts, path):
    """plane y=0, looking toward +y."""
    keep = ("lower_disc", "upper_disc", "bearing", "bearing_spacer", "hub_gt2", "belt_280", "pulley_20t",
            "nema17", "motor_mount", "cross_stick",
            "scr_br", "scr_hub", "scr_nema", "scr_mm", "puck_", "cup_", "cell_A", "cell_B", "rail_Y", "leg_")
    cutter = box(-210, 210, 0.0, 300, -1, 260)
    sub = []
    for k, n, s in parts:
        if n.startswith(keep):
            try:
                cs = s.intersect(cutter)
                if cs.val().Volume() > 1e-3:
                    sub.append((k, n, cs))
            except Exception:
                pass
    t, c = M.tris_of(sub, 0.35)
    pts = t[:, :, [0, 2]]
    depth = -t[:, :, 1].mean(axis=1)
    order = np.argsort(depth, kind="stable")
    fig, ax = plt.subplots(figsize=(14, 7.6), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-205, 205); ax.set_ylim(30, 215)

    def call(xy, txy, s, ha="left"):
        ax.annotate(s, xy=xy, xytext=txy, fontsize=8.3, color=INK, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5))
    mx, _ = motor_xy()
    call((0, 150), (-200, 205), "upper disc 4 mm + 6 mm top ribs + Ø112/56 × 7 boss (inner-ring M4 taps, hub M3s)")
    call((-60, 133), (-200, 190), "TamBee bearing: outer ring → lower disc (M4×16 flat, from top)")
    call((-48, 138.6), (-200, 175), "1.2 mm bearing_spacer; inner ring → upper disc (M4×20 flat, from below)")
    call((-100, 124), (-200, 160), "lower disc 8 mm + 6 mm underside ribs, sits on the cross sticks")
    call((-36, 108), (-200, 120), "hub: 120 GT2 teeth, Ø60 bore, 6 × M3×20 from the boss top")
    call((mx, 70), (120, 60), "NEMA17, 40 mm body")
    call((mx, 104), (120, 115), "20T pulley + 280 loop")
    call((mx + 20, 93), (120, 90), "motor mount plate 10 mm (z 86–96, between the sticks)")
    ax.set_title("Centre section (plane y = 0)  ·  bearing, hub and GT2 drive", color=INK, fontsize=11.5, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_top(parts, path):
    sub = [t for t in parts if t[0] not in ("bottle", "glass", "screw", "f80", "f300", "f360", "elec", "pump", "board", "tube") and t[1] not in ("dispense_bridge",)
           and not t[1].startswith(("upright", "rail_", "pump_wall", "mosfet_", "box_", "tie_", "shelf_"))]
    t, c = M.tris_of(sub, 0.4)
    pts = t[:, :, :2]; order = np.argsort(t[:, :, 2].mean(axis=1))
    fig, ax = plt.subplots(figsize=(10, 10), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-210, 210); ax.set_ylim(-210, 270)
    for a in D.EXP_ANGLES:
        x, y = polar(D.EXP_PCD / 2, a)
        ax.annotate("%d°" % a, (x, y), xytext=(x * 1.13, y * 1.13), fontsize=6.5, color=INK, ha="center", va="center")
    ax.set_title("Top  ·  12 × M4 csk expansion holes: 6 pairs at each web centre ±4° (PCD 260, both discs)",
                 color=INK, fontsize=11, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


# ---------------------------------------------------------------- renders (t111)
M.C.update({"f300": "#E0B85C", "f400": "#D9A441", "f360": "#6F94B8", "f2040": "#C0603A", "f80": "#8F979E",
            "print_head": "#2E9E5B"})
M.LABEL.update({"f300": "2020 × 300 ties / beams / bridge (uncut)", "f400": "2020 × 400 rails (uncut)", "f360": "2020 × 360 (owned)", "f2040": "2040 × 400 (owned)",
                "f80": "2020 × 80 legs (owned)", "stick": "2020 × 300 cross sticks (uncut)", "print_head": "dispense head (lift-off)",
                "elec": "reserved electronics (PSU on edge, Octopus, Pi, boost)",
                "pump": "peristaltic pumps (8)"})


def _tag(ax, x, y, z, t, fs=7.8):
    ax.text(x, y, z, t, fontsize=fs, color=INK, ha="center", va="center", zorder=50,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=INK, lw=0.4, alpha=0.9))


def _wire(ax, zone, color="#1F5F9F", lw=1.0):
    (x0, x1), (y0, y1), (z0, z1) = zone
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for p in c:
        for q in c:
            if sum(a != b for a, b in zip(p, q)) == 1 and p < q:
                ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]], color=color, lw=lw, ls="--", zorder=40)


def render_iso(parts, path):
    vis = [t for t in parts if t[0] != "screw"]
    fig, ax, note = _fig3d(vis, ((-250, 250), (-200, 520), (0, 330)), (24, -52),
                           "v2.5 turntable detail (t166 frame + t165 pumps)  ·  300 mm BETWEEN the 400 mm sides, all coplanar  ·  motors toward the back",
                           "Front (guest) is bottom-left. Two 2020×400 rails (inner span 300, 320 c/c) run %d mm past the turntable; the 300s sit BETWEEN the rails, same plane.\nDashed blue = reserved "
                           "electronics envelopes. t165: 8 pumps on one wall, motors out the back, MOSFET modules on the uprights." % (D.Y_RAIL_Y[1] - 130))
    for z in (D.ZONE_T, D.ZONE_L):
        _wire(ax, z)
    note((0, 119, 236), "dispense head (3×5 tubing)", (-90, 120), "right")
    note((0, -119, 170), "LOAD / SERVE: flush pad + cell", (-80, -60), "right")
    note((-60, 240, 118), "reserved: PSU on edge (tall part)", (-100, 60), "right")
    note((0, 105, 40), "reserved: Octopus, Pi (low part)", (-110, -10), "right")
    note((100, 330, 200), "8 pumps on one wall (4 big + 4 little)", (60, 60))
    note((150, 100, 90), "2020 × 400 side rail", (70, -40))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_back(parts, path):
    vis = [t for t in parts if t[0] not in ("screw", "glass") and not t[1].startswith(("bottle_",))]
    fig, ax, note = _fig3d(vis, ((-230, 230), (100, 380), (0, 240)), (22, 62),
                           "Back view  ·  frame, pump shelf and the reserved electronics space (t135)",
                           "Dashed blue = reserved envelopes: tall part (PSU on edge, y 213-270), low part under the disc rim (y 105-213).\n"
                           "t163: pump wall on the rear shelf beam (8 pumps), MOSFET modules on the outer faces of the uprights.", tol=0.8, size=(12.5, 8.5))
    for z in (D.ZONE_T, D.ZONE_L):
        _wire(ax, z)
    for (x, y, zz, t) in ((-30, 273, 60, "PSU 215×115×50 on edge"), (95, 273, 14, "2 × HX711"),
                          (0, D.PW_Y1 + 4, 232, "pump wall (8 pumps)")):
        _tag(ax, x, y, zz, t)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_reserve_top(parts, path):
    from matplotlib.patches import Rectangle, Circle
    fig, ax = plt.subplots(figsize=(13, 8.2), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_patch(Circle((0, 0), 140, fc="#D6D6D0", ec=INK, lw=0.6, alpha=0.5))
    for k, n, s in parts:
        bb = s.val().BoundingBox()
        if n.startswith(("rail_", "tie_", "upright", "leg_", "cross_stick", "shelf_beam")):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#E7C46C", ec=INK, lw=0.5, alpha=0.7))
        elif n.startswith(("pump_wall", "mosfet_carrier")):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#BFD8C0", ec=INK, lw=0.5, alpha=0.6))
        elif n.startswith("pump_"):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#6FAF7A", ec=INK, lw=0.5))
        elif n.startswith("mosfet_board"):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#2F8F5B", ec=INK, lw=0.5))
    for nm, (xs, ys, zs), col in (("zone_T", D.ZONE_T, "#1F5F9F"), ("zone_L", D.ZONE_L, "#1F5F9F")):
        ax.add_patch(Rectangle((xs[0], ys[0]), xs[1] - xs[0], ys[1] - ys[0], fc="none", ec=col, lw=1.6, ls="--"))
    for nm, x0, x1, y0, y1, z0, z1 in ELEC_ITEMS:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#9AB6D8", ec=INK, lw=0.7, alpha=0.9))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, nm.replace("_", " ") + "\n%d × %d × %d" % (x1 - x0, y1 - y0, z1 - z0),
                ha="center", va="center", fontsize=7.2, color=INK)
    ax.text(0, 272, "TALL PART  y 213-270, top z124", ha="center", fontsize=8.5, color="#1F5F9F", va="bottom")
    ax.text(0, 100, "LOW PART  y 105-213, top z70 (under the disc rim)", ha="center", fontsize=8.5, color="#1F5F9F", va="top")
    ax.text(0, 372, "t163: pump wall y 310-318 (motors poke forward to y 256-275), MOSFET carriers outside the uprights", ha="center", fontsize=8.5, color="#2F6F3F", va="bottom")
    ax.text(-198, -165, "front (guest side)", fontsize=8.5, color=INK)
    ax.set_xlim(-215, 215); ax.set_ylim(-165, 390); ax.set_aspect("equal")
    ax.set_title("Reserved electronics space, top view (t135, pumps t163)  ·  rails 300 c/c, interior x ±137.6  ·  circle = lower disc Ø280",
                 color=INK, fontsize=11.5, loc="left")
    ax.set_axis_off()
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_side(parts, path):
    vis = [t for t in parts if t[0] not in ("screw", "glass") and not t[1].endswith(("-1",)) and
           not t[1].startswith(("bottle_0_0", "bottle_0_1", "bottle_1_0", "bottle_1_1"))]
    vis = [(k, n, s) for k, n, s in vis if not n.endswith("-1")]
    pump_top = max(t[2].val().BoundingBox().zmax for t in parts if t[1].startswith("pump_") and t[1] != "pump_wall")
    fig, ax, note = _fig3d(vis, ((-30, 520), (-30, 700), (0, 330)), (3, 0),
                           "Side view  ·  pumps sit well below the bottle tops",
                           "Seen from +x (guest side is left). The pump bank (wall on the shelf beam, barb tips z %.0f) stands %.0f mm lower than the bottle tops (z 300) "
                           "and %.0f mm below the full-bottle liquid line (≈ z 235)." % (pump_top, 300 - pump_top, 235 - pump_top), tol=0.8, size=(13, 7.5))
    xs = 215
    for z, t, c in ((300, "bottle top z=300", "#B03030"), (235, "full-bottle liquid ≈ z 235", "#2C6EA8"),
                    (pump_top, "pump tops z=%.0f" % pump_top, "#2E7D32"), (D.ZONE_T[2][1], "electronics tall part top z=%d" % D.ZONE_T[2][1], "#555555")):
        ax.plot([xs, xs], [-20, 535], [z, z], color=c, lw=1.4, ls="--")
        ax.text(xs, 540, z - 3, t, fontsize=8.5, color=c, ha="left")
    ax.plot([xs, xs], [370, 370], [pump_top, 300], color="k", lw=1.6)
    ax.text(xs, 374, (pump_top + 300) / 2, "Δ %.0f mm" % (300 - pump_top), fontsize=9, color="k", ha="left")
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


PUMP_SHOW = ("pump_wall", "pump_big_", "pump_sm_", "tube_", "mosfet_", "upright_", "shelf_beam_", "dispense_bridge", "dispense_arm", "tie_rear", "rail_Y")


def _sliced(vis, names=("pump_wall", "shelf_beam_", "dispense_bridge", "tie_rear"), step=24.0):
    """cut long flat parts into slabs so the painter's-algorithm depth sort inside matplotlib stays right"""
    out = []
    for k, n, s_ in vis:
        if n.startswith(names):
            bb = s_.val().BoundingBox()
            x = bb.xmin
            while x < bb.xmax - 0.01:
                piece = s_.intersect(box(x, min(x + step, bb.xmax), bb.ymin - 1, bb.ymax + 1, bb.zmin - 1, bb.zmax + 1))
                if piece.val().Volume() > 1.0:
                    out.append((k, n + "#%d" % int(x), piece))
                x += step
        else:
            out.append((k, n, s_))
    return out



def render_hx711_iso(parts, path):
    keep = ("rail_Y", "cross_stick", "tie_front", "leg_f", "hx711_", "cell_", "pad_", "plug_", "lower_disc", "stick_spacer")
    vis = [t for t in parts if t[1].startswith(keep) and t[0] != "screw"]
    fig, ax, note = _fig3d(vis, ((-230, 230), (-180, 280), (70, 160)), (22, -48),
                           "t167 HX711 drip hoods  ·  6 boards on the OUTER faces of the 2020 side rails",
                           "The rails themselves shield the boards from disc drips; each hood adds a roof and a 45° drip edge. "
                           "Open bottom, U-slot cable exits at both ends (cell under the rail, Pi along the outside toward the box).\n"
                           "+x rail: N, A, D.  −x rail: S, B, C.  S sits at y −108 so the 44 mm hood stays on the rail (the S cell is at y −119).",
                           tol=0.5, size=(13, 8.5))
    note((191, 119, 105), "N  ·  2 × M5 into the outer T-slot", (80, 90))
    note((191, 59.5, 105), "A", (40, 20))
    note((191, -59.5, 105), "D", (40, -80))
    note((-191, -108, 105), "S  (shifted 11 mm off the cell)", (-80, -110), "right")
    note((-191, 59.5, 105), "B", (-40, 40), "right")
    note((-191, -59.5, 105), "C", (-40, -40), "right")
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_hx711_closeup(parts, path):
    """Crop the rail to a short stub so matplotlib 3D does not smear a 400 mm bar across the window."""
    hood = next(s for k, n, s in parts if n == "hx711_hood_N")
    board = next(s for k, n, s in parts if n == "hx711_board_N")
    rail = box(D.Y_RAIL_X[0], D.Y_RAIL_X[1], 90.0, 150.0, 80.0, 100.0)
    vis = [("f400", "rail_stub", rail), ("print_fixed", "hx711_hood_N", hood), ("board", "hx711_board_N", board)]
    fig, ax, note = _fig3d(vis, ((155, 210), (90, 155), (70, 125)), (14, 42),
                           "t167 HX711 hood, close-up  ·  station N on the +x rail",
                           "One-piece PETG hood, rail face on the bed, no supports. Board 34.3 × 21.1 (Jim) stands on 2.2 mm shoulders; "
                           "two printed Ø2.2 pins through the Ø2.54 holes, no nuts.\n"
                           "Roof covers the terminals; 45° drip edge; downward U-slots (8 × 8) in both end walls. 2 × M5×12 button + T-nuts in the rail's outer slot at z 90.",
                           tol=0.25, size=(12, 8.5))
    note((188, 119, 104), "drip roof + 45° lip", (50, 75))
    note((176.5, 106.2, 90), "printed pins, no board screws", (30, -85))
    note((182, 97.2, 84), "U-slot (cell wires under the rail)", (55, -120))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_pumps_iso(parts, path):
    vis = _sliced([t for t in parts if t[1].startswith(PUMP_SHOW) and t[0] != "screw"])
    fig, ax, note = _fig3d(vis, ((-200, 200), (240, 430), (70, 280)), (24, 58),
                           "t165 pump shelf rev2  ·  motors toward the BACK, heads face the turntable  ·  4 big + 4 little on ONE wall",
                           "Seen from behind and above (bottles removed). Wall = 288 × 128 × 8 on the rear face of the rear shelf beam, 4 × M5 from the back.\n"
                           "Heads + tube ports face FORWARD (over / under the beams). Motors poke BACK toward the bottles: big ones over the beams, little ones under. "
                           "Outlet tubes (blue) run forward to the dispense-arm ear.", tol=0.5, size=(13, 9))
    note((-99, D.PW_Y1 + 40, 200), "4 big pumps, motors out the back (Ø37, 4 × M3 on 55.9 × 37.1)", (-230, 120), "right")
    note((-105, D.PW_Y1 + 40, 95), "4 little pumps, motors out the back (Ø29, 2 × M3, 48.9 apart)", (-240, -80), "right")
    note((-181, 290, 140), "MOSFET module 56 × 50 on its carrier", (-120, -150), "right")
    note((0, 262, 246), "outlet bundle to the dispense arm (forward)", (150, 120))
    note((130, D.PW_Y1, D.PW_M5_Z), "wall: 4 × M5 from the back, between the motor rows", (140, -110))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_pumps_rear(parts, path):
    vis = _sliced([t for t in parts if t[1].startswith(PUMP_SHOW) and t[0] != "screw" and not t[1].startswith("tube_")])
    fig, ax, note = _fig3d(vis, ((-190, 190), (300, 390), (70, 230)), (14, 84),
                           "t165 pump wall rev2  ·  rear elevation (from the bottle side)  ·  motors toward you",
                           "Big pumps (top row, 66 pitch) and little pumps (bottom row, 70 pitch); the 4 M5 screws sit at z 140 between the motor rows (x ±60, ±130). "
                           "Heads are on the far side of the wall, facing the turntable.", tol=0.5, size=(13, 6.2))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_pumps_top(parts, path):
    from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
    fig, ax = plt.subplots(figsize=(13, 8.6), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    for k, n, s in parts:
        bb = s.val().BoundingBox()
        if n.startswith("bottle_"):
            ax.add_patch(Circle(((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2), bb.xlen / 2, fc="#E6D9C3", ec=INK, lw=0.5, alpha=0.7))
        elif n.startswith(("upright", "shelf_beam", "dispense_bridge", "tie_rear", "rail_Y")):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#E7C46C", ec=INK, lw=0.5, alpha=0.75))
        elif n == "dispense_arm":
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#D9A441", ec=INK, lw=0.5, alpha=0.9))
        elif n.startswith("pump_wall") or n.startswith("mosfet_carrier"):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#8FC3C3", ec=INK, lw=0.6))
        elif n.startswith("mosfet_board"):
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#2F8F5B", ec=INK, lw=0.6))
    for k, n, s in parts:
        if n.startswith("pump_sm_") or n.startswith("pump_big_"):
            bb = s.val().BoundingBox()
            ax.add_patch(Rectangle((bb.xmin, bb.ymin), bb.xlen, bb.ylen, fc="#6FAF7A" if "big" in n else "#9FD6A8", ec=INK, lw=0.6, alpha=0.9))
    for (k, xc), path_ in tube_solids().items():
        xy = [(p[0], p[1]) for p in path_]
        ax.plot([p[0] for p in xy], [p[1] for p in xy], color="#1F6FB0" if k == "big" else "#4AA3DF", lw=1.6, zorder=6)
        ax.add_patch(FancyArrowPatch(xy[-2], xy[-1], arrowstyle="-|>", mutation_scale=9, color="#1F6FB0", zorder=7))
        inx = xc + math.copysign(D.BIG_BARB_DX if k == "big" else D.SM_BARB_DX, xc)
        yb = D.PW_Y0 - (D.BIG_FLANGE[2] + D.BIG_HEAD_L / 2 if k == "big" else D.SM_FLANGE[2] + D.SM_HEAD_L / 2)
        xo = inx + math.copysign(22.0, inx)
        ax.plot([inx, xo, xo], [yb, yb, 405], color="#B03030", lw=1.2, ls="--", zorder=6)
        ax.add_patch(FancyArrowPatch((xo, 398), (xo, 405), arrowstyle="-|>", mutation_scale=8, color="#B03030", zorder=7))
    ax.text(-212, 300, "2020 beams +\nbridge (y 270-310)", fontsize=8, color=INK, va="center")
    ax.text(0, 248, "heads + barbs face FORWARD (toward the turntable)  ·  motors poke BACK (big ends y 372, little y 353), over / under the beams",
            ha="center", va="top", fontsize=8, color="#2E7D32")
    ax.text(-212, 262, "blue arrows = outlets, to the dispense head\n(front of the machine)", fontsize=8.5, color="#1F6FB0", va="center")
    ax.text(-212, 430, "dashed red = inlets, over the wall then back to the bottles (fronts at y 405, rows at 445 / 535)", fontsize=8.5, color="#B03030", va="center")
    for sx in (-1, 1):
        ax.text(sx * 188, 335, "MOSFET\nmodule", ha="center", fontsize=7.5, color=INK)
    ax.set_xlim(-215, 215); ax.set_ylim(225, 460); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("t165 pumps rev2, top view  ·  motors toward the back  ·  blue = outlets to the arm, red dashed = inlets over the wall to the bottles (fronts at y 405)",
                 color=INK, fontsize=10.5, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_head(parts, path):
    keep = ("dispense_arm", "dispense_head", "puck_0", "cup_0", "dispense_bridge", "upright_+1")
    sub = []
    for k, n, s in parts:
        if n in keep:
            if n == "upright_+1":
                continue
            if n == "dispense_bridge":
                s = s.intersect(box(-60, 60, 260, 300, 150, 300))
            sub.append((k, n, s))
    ex = [(k, n + "_x", s.translate((95, 0, 45))) for k, n, s in sub if n == "dispense_head"]
    fig, ax, note = _fig3d(sub + ex, ((-70, 170), (60, 300), (150, 300)), (24, -60),
                           "Dispense head close-up  ·  3×5 tubing  ·  drops into the arm's U-slot, 1 × M3 holds it",
                           "Tubes (Ø%.0f OD, 3 mm bore) push through %d ring ports + 1 centre port; ports converge %.0f°; tube ends sit in "
                           "drip tips %.0f mm above the cup rim. Lift-off copy shown at right." %
                           (D.TUBE_OD, D.N_PORTS, D.PORT_TILT, (D.Z_ARM0 - D.HEAD_DROP - D.TIP_L) -
                            (D.Z_LD1 + CP.WELL_FLOOR_T + CP.CUP_H)), tol=0.25)
    note((95, 119, D.Z_ARM0 + 60), "head (lifted off)", (40, 40))
    note((0, D.HEAD_SCREW_Y, D.Z_ARM0 + D.ARM_T + 4), "1 × M3 retaining screw", (-80, 60), "right")
    note((0, D.MAST_Y0 - 4, D.Z_ARM0 + 30), "arm ear: 2 × M5 into bridge T-nuts", (-90, 100), "right")
    note((0, 119, D.Z_ARM0 - D.HEAD_DROP - D.TIP_L), "drip tips", (-100, -40), "right")
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig)



def render_frame_plan(path):
    """Labelled plan + side elevation of the as-built t166 frame: 300s between the 400s, all coplanar."""
    from matplotlib.patches import Rectangle, FancyBboxPatch
    fig, (axp, axs) = plt.subplots(1, 2, figsize=(14.5, 8.2), facecolor=CREAM,
                                   gridspec_kw={"width_ratios": [1.15, 0.85]})
    for ax in (axp, axs):
        ax.set_facecolor(CREAM)
        ax.set_aspect("equal")
        ax.axis("off")
    # --- plan (x, y) ---
    def rail(x0, y0, dx, dy, fc="#E7C46C"):
        axp.add_patch(Rectangle((x0, y0), dx, dy, fc=fc, ec=INK, lw=0.8))
    # rails
    for sx in (-1, 1):
        x0 = sx * D.Y_RAIL_X[1] if sx < 0 else sx * D.Y_RAIL_X[0]
        rail(x0, D.Y_RAIL_Y[0], 20, 400)
        # legs (dashed outline under the rail ends)
        for ya, yb in (D.LEG_FY, D.LEG_RY):
            rail(x0, ya, 20, 20, fc="#C4C4BE")
        # uprights
        x0u = sx * D.UPR_X[1] if sx < 0 else sx * D.UPR_X[0]
        rail(x0u, D.UPR_Y[0], 20, 40, fc="#C0603A")
    H = D.FR_HW
    # front / rear ties, sticks, shelf, bridge (bridge and shelf overlap uprights in y; draw them)
    rail(-H, D.TIE_F[0], 300, 20)
    rail(-H, D.TIE_R[0], 300, 20)
    for sy in (-1, 1):
        rail(-H, sy * D.STICK_Y - 10, 300, 20)
    rail(-H, D.MAST_Y0, 300, 40, fc="#E0B85C")          # both shelf beams
    # dimensions
    _hdim(axp, -D.Y_RAIL_X[0], D.Y_RAIL_X[0], D.Y_RAIL_Y[0] - 28, "300 mm inside (the 300s fit between)", above=False)
    _hdim(axp, -160, 160, D.Y_RAIL_Y[0] - 48, "320 mm centre-to-centre", above=False)
    _hdim(axp, -D.Y_RAIL_X[1], D.Y_RAIL_X[1], D.Y_RAIL_Y[0] - 68, "340 mm outside", above=False)
    _vdim(axp, D.Y_RAIL_Y[0], D.Y_RAIL_Y[1], D.Y_RAIL_X[1] + 28, "400 mm rails", left=False)
    _vdim(axp, D.UPR_Y[0], D.UPR_Y[1], D.Y_RAIL_X[1] + 50, "40 mm 2040", left=False)
    axp.text(0, 81, "cross sticks\n(disc sits here)", ha="center", va="center", fontsize=8, color=INK)
    axp.text(0, -140, "front tie", ha="center", va="center", fontsize=8, color=INK)
    axp.text(0, 280, "rear tie", ha="center", va="center", fontsize=8, color=INK)
    axp.text(0, 300, "shelf beams\n(z 150–170)", ha="center", va="center", fontsize=7.5, color=INK)
    axp.text(160, 290, "2040\nupright", ha="left", va="center", fontsize=8, color=INK)
    axp.text(-205, -160, "front (guest)", fontsize=9, color=INK)
    axp.set_xlim(-220, 230)
    axp.set_ylim(-200, 360)
    axp.set_title("Plan  ·  as built: 300 mm between the 400 mm sides, all in one plane", color=INK, fontsize=11, loc="left")

    # --- side elevation (y, z), looking from +x ---
    def ev(y0, z0, dy, dz, fc="#E7C46C"):
        axs.add_patch(Rectangle((y0, z0), dy, dz, fc=fc, ec=INK, lw=0.8))
    ev(D.Y_RAIL_Y[0], 80, 400, 20)                 # rail
    ev(D.LEG_FY[0], 0, 20, 80, fc="#C4C4BE")
    ev(D.LEG_RY[0], 0, 20, 80, fc="#C4C4BE")
    ev(D.UPR_Y[0], 0, 40, 400, fc="#C0603A")
    ev(D.TIE_F[0], 80, 20, 20)
    ev(D.TIE_R[0], 80, 20, 20)
    ev(D.STICK_Y - 10, 80, 20, 20)                 # +y stick (the -y one is at y=-81, also shown)
    ev(-D.STICK_Y - 10, 80, 20, 20)
    ev(D.MAST_Y0, D.SHELF_Z[0], 40, 20, fc="#E0B85C")
    ev(D.MAST_Y0, D.BRIDGE_Z0, 20, 20, fc="#E0B85C")
    # disc stack hint
    axs.add_patch(Rectangle((-140, D.Z_LD0), 280, D.LD_T, fc="#D6D6D0", ec=INK, lw=0.6, alpha=0.8))
    axs.text(0, D.Z_LD0 + 4, "lower disc z %d–%d, 20 mm spacers" % (D.Z_LD0, D.Z_LD1), ha="center", fontsize=7.5, color=INK)
    _vdim(axs, 0, 80, -160, "80 mm legs", left=True)
    _vdim(axs, 80, 100, -160, "rails + sticks\ncoplanar", left=True)
    _vdim(axs, D.Z_LD0, D.Z_LD1, 150, "disc on sticks", left=False)
    _vdim(axs, D.SHELF_Z[0], D.SHELF_Z[1], 330, "shelf\n150–170", left=False)
    _vdim(axs, D.BRIDGE_Z0, D.BRIDGE_Z0 + 20, 330, "bridge", left=False)
    axs.text(70, 90, "400 mm rail", fontsize=8, color=INK, ha="center")
    axs.text(290, 20, "2040×400", fontsize=8, color="#C0603A", ha="center")
    axs.text(280, D.SHELF_Z[1] + 6, "shelf beams", fontsize=7.5, color=INK, ha="center")
    axs.set_xlim(-190, 370)
    axs.set_ylim(-20, 430)
    axs.set_title("Side  ·  looking from +x   ·  20 mm spacers on the coplanar sticks keep the already-printed disc at z 120",
                  color=INK, fontsize=11, loc="left")
    fig.suptitle("t166 frame as Jim built it  ·  no extrusion lengths change  ·  2 × 400, 7 × 300, 2 × 2040×400, 4 × 80",
                 color=INK, fontsize=13, x=0.03, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight")
    plt.close(fig)


def render_frame(path):
    fp = frame_parts()
    sub = [(k, n, s) for k, n, st, s in fp]
    nb = sum(c for _, c in BRACKETS)
    fig, ax, note = _fig3d(sub, ((-200, 200), (-170, 330), (0, 430)), (24, -55),
                           "Frame as built (t166)  ·  300 mm BETWEEN the 400 mm sides, rails and cross braces coplanar  ·  %d corner brackets" % nb,
                           "Rails at x ±(150–170), 320 c/c, 340 outside. 300s butt between the inner faces. Cross sticks at z 80–100 (same as the rails), not on top.", tol=1.0, size=(12, 10))
    counts = {}
    for k, n, st, s in fp:
        counts[st] = counts.get(st, 0) + 1
    lines = ["CUT LIST (no cuts)", ""]
    for st, c in counts.items():
        lines.append("%2d × %s" % (c, st))
    lines += ["", "STOCK: 4 × 2020×400 (use 2, spare 2); 300s: use 7;", "2 × 2040×400, 4 × 80 used; 2 × 360 unused (not needed)"]
    lines += ["", "BRACKETS (2020 corner, 2 × M5×8 + 2 T-nuts each)"]
    for nm, c in BRACKETS:
        lines.append("%2d  %s" % (c, nm))
    lines.append("%2d  total -> %d × M5×8, %d T-nuts" % (nb, 2 * nb, 2 * nb))
    fig.text(0.02, 0.92, "\n".join(lines), fontsize=8.0, color=INK, va="top", family="monospace",
             bbox=dict(boxstyle="round,pad=0.5", fc="white", ec=INK, lw=0.5))
    note((0, 280, 140), "pump-shelf beams 2020×300 (z 150–170)", (-40, 40), "right")
    note((160, 290, 300), "2040×400 uprights (flush with the rails in x)", (70, 10))
    note((0, 280, 225), "dispense bridge 2020×300 (z 213.6–233.6)", (-60, 30), "right")
    note((0, 81, 90), "cross sticks 2020×300, coplanar with the rails (z 80–100)", (-80, -70), "right")
    note((160, 220, 90), "side rails 2020×400 (x ±(150–170), overhang to y=270)", (70, -40))
    note((-150, -120, 40), "legs 2020×80", (-60, -20), "right")
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_ribs(parts, path):
    P = {n: s for _, n, s in parts}
    fig = plt.figure(figsize=(15, 7.4), facecolor=CREAM)
    for idx, (key, kind, title, elev) in enumerate((
            ("lower_disc", "print_fixed", "Lower disc from BELOW: 6 mm ribs, Ø140 drip skirt, hub collar (clipped round cells, sticks, motor)", -38),
            ("upper_disc", "print_move", "Upper disc from ABOVE: 6 × 6 mm-wide 8 mm ribs, inner ring, Ø112 boss", 38))):
        ax = fig.add_subplot(1, 2, idx + 1, projection="3d")
        t, c = M.tris_of([(kind, key, P[key])], 0.5)
        ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
        z0 = (105 if idx == 0 else 135) + (D.Z_LD0 - 120.0)
        ax.set_xlim(-145, 145); ax.set_ylim(-145, 145); ax.set_zlim(z0, z0 + 30)
        ax.set_box_aspect((290, 290, 30)); ax.view_init(elev, -60); ax.set_axis_off(); ax.set_facecolor(CREAM)
        ax.set_title(title, color=INK, fontsize=9.5, loc="left")
    fig.subplots_adjust(left=0, right=1, wspace=0.02)
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


# ---------------------------------------------------------------- main
# ---------------------------------------------------------------- t136 sections (no geometry change)

def _thin_slice(parts, keep, cutter, orig, uxy, half_hint=0.7):
    """Intersect named parts with a thin slab; return (kind, name, solid) that have volume."""
    out = []
    for k, n, s in parts:
        if not any(n == p or n.startswith(p) for p in keep):
            continue
        try:
            cs = s.intersect(cutter)
            if cs.val().Volume() > 5e-4:
                out.append((k, n, cs))
        except Exception:
            pass
    return out


def _section_collection(sub, origin, uxy, tol=0.22):
    """Project a thin-slab tessellation onto the (s, z) plane, painter-sorted by depth."""
    t, c = M.tris_of(sub, tol)
    ux, uy = uxy
    ox, oy = origin
    s = (t[:, :, 0] - ox) * ux + (t[:, :, 1] - oy) * uy
    z = t[:, :, 2]
    # depth along the plane normal (n = (-uy, ux)): nearer first after argsort
    depth = (t[:, :, 0] - ox) * (-uy) + (t[:, :, 1] - oy) * ux
    order = np.argsort(depth.mean(axis=1), kind="stable")
    pts = np.dstack((s, z))
    return pts[order], c[order]


def _leader(ax, xy, text, txy, fs=10.0, ha="left", va="center"):
    ax.annotate(text, xy=xy, xytext=txy, fontsize=fs, color=INK, ha=ha, va=va,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=INK, lw=0.55, alpha=0.95),
                zorder=80)


def _hdim(ax, x0, x1, y, text, above=True, fs=9.0):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
    ax.plot([x0, x0], [y - 1.2, y + 1.2], color=INK, lw=0.8, clip_on=False)
    ax.plot([x1, x1], [y - 1.2, y + 1.2], color=INK, lw=0.8, clip_on=False)
    ax.text((x0 + x1) / 2, y + (2.4 if above else -2.4), text, ha="center",
            va="bottom" if above else "top", fontsize=fs, color=INK,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=80)


def _vdim(ax, y0, y1, x, text, left=True, fs=9.0):
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
    ax.plot([x - 1.2, x + 1.2], [y0, y0], color=INK, lw=0.8, clip_on=False)
    ax.plot([x - 1.2, x + 1.2], [y1, y1], color=INK, lw=0.8, clip_on=False)
    ax.text(x + (-2.6 if left else 2.6), (y0 + y1) / 2, text, ha="right" if left else "left",
            va="center", fontsize=fs, color=INK, rotation=90,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=80)


def render_weigh_section(parts, path, station="S"):
    """Vertical section through a weighed station, along the load-cell long axis."""
    (lx, ly), u, yaw = cell_frame(station)
    o = D.CELL_OFFSET
    dz = D.Z_LD0 - 120.0
    s0, s1, z0, z1, half = -56.0, 86.0, 99.0 + dz, 170.0 + dz, 0.7
    cutter = box(s0, s1, -half, half, z0, z1).rotate((0, 0, 0), (0, 0, 1), yaw).translate((lx, ly, 0))
    ang = D.STATIONS[station]
    pidx = int(round((ang - 90.0) / 60.0)) % D.N_CUPS
    keep = ("lower_disc", "pad_" + station, "cell_" + station,
            "spacer_loaded_" + station, "spacer_fixed_" + station,
            "puck_%d" % pidx, "cup_%d" % pidx, "scr_cell_" + station)
    sub = _thin_slice(parts, keep, cutter, (lx, ly), u)
    pts, cols = _section_collection(sub, (lx, ly), u, tol=0.18)

    fig = plt.figure(figsize=(11.0, 11.0), facecolor=CREAM)
    gs = fig.add_gridspec(3, 1, height_ratios=[1.70, 0.22, 1.20], hspace=0.10)
    ax = fig.add_subplot(gs[0])
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts, facecolors=cols, edgecolors="#2A2A2A", linewidths=0.18))
    ax.set_aspect("equal")
    ax.set_xlim(-56, 88)
    ax.set_ylim(97 + dz, 172 + dz)
    ax.axis("off")

    # cup crop
    ax.text(0, 170.6, "Norme cup (70 mm tall, cropped)", ha="center", va="bottom", fontsize=9.5, color=INK)

    # LEFT leaders
    _leader(ax, (0, 152 + dz), "v24 puck (Ø90), sits on the pad", (-54, 164), fs=10.4)
    _leader(ax, (0, 133 + dz), "cup sits on the puck well floor (3.5 mm)", (-54, 154), fs=10.2)
    _leader(ax, (2, 125 + dz), "M4×16 flat, head 3 mm below the pad top\n(5 mm pad + 4 mm spacer + 7 mm in the cell)", (-54, 142), fs=10.0)
    _leader(ax, (7, 118 + dz), "4 mm spacer, loaded end\n(5 mm also provided)", (-54, 122), fs=10.2)
    _leader(ax, (7, 120.5 + dz), "clamp boss, sits on the spacer", (-54, 112), fs=10.0)
    _leader(ax, (28, 118.5 + dz), "4 mm flex gap (cell top → disc)\n5 mm pad-to-cell in the relief", (-54, 102), fs=10.0)

    # RIGHT leaders
    _leader(ax, (28, 127.4 + dz), "flush weigh pad Ø94\n1.5 mm radial gap to the Ø97 bore\ntop still flush with the disc top", (72, 162), fs=10.0)
    _leader(ax, (66, 127 + dz), "M4×20 flat, through the disc\nand the spacer, into the cell", (72, 150), fs=10.2)
    _leader(ax, (42, 124.0 + dz), "1.5 mm overload stop (matches bore gap)\n(45° cone, r 42 at disc+1 to r 47 at disc+6)", (72, 138), fs=9.8)
    _leader(ax, (30, 121.2 + dz), "1 mm underside relief", (72, 128), fs=10.2)
    _leader(ax, (61, 118 + dz), "4 mm spacer, fixed end", (72, 112), fs=10.2)
    _leader(ax, (35, 110 + dz), "bar load cell 12.7 mm (owned)", (72, 102), fs=10.2)

    _vdim(ax, 121 + dz, 128 + dz, 32, "7 mm", left=False, fs=9.2)
    _hdim(ax, 19, 49, 101.6 + dz, "30 mm free span (cell can flex)", above=False, fs=9.2)

    # s axis
    ax.annotate("", xy=(-48, 98.4), xytext=(70, 98.4),
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    ax.text(71, 98.4, "s, mm", fontsize=8.6, color=INK, va="center")
    for s, lab in ((0, "0  station centre"),):
        ax.plot([s, s], [97.7, 99.1], color=INK, lw=0.7)
        ax.text(s, 99.3, lab, fontsize=8.2, color=INK, ha="center", va="bottom")
    ax.text(-54, 99.3, "rim", fontsize=8.2, color=INK, ha="left", va="bottom")

    ax.set_title("Weigh station  ·  section along the load cell  ·  LOAD / SERVE (S) at the front",
                 color=INK, fontsize=13.0, loc="left", pad=10)

    axc = fig.add_subplot(gs[1])
    axc.set_facecolor(CREAM); axc.axis("off")
    axc.text(0.0, 0.55,
             "t146: the Ø94 pad's 45° cone gap is opened to 1.5 mm to match the cap-to-bore gap, so the pad can "
             "float ~1.5 mm off-centre before any contact. Vertical stop travel is also 1.5 mm. Plugs and the "
             "lower disc stay as printed. t137 relief kept (1 mm to the stick, 5 mm to the cell in the relief).",
             transform=axc.transAxes, fontsize=10.4, color=INK, ha="left", va="center", wrap=True)

    # ---------- plan ----------
    axp = fig.add_subplot(gs[2])
    axp.set_facecolor(CREAM)
    from matplotlib.patches import Rectangle, Circle, Polygon as MPolygon
    axp.add_patch(Circle((0, 0), 140, fc="#E8E0C8", ec=INK, lw=0.9))
    axp.add_patch(Circle((0, 0), 57.5, fc=CREAM, ec=INK, lw=0.7))
    for sy in (-1, 1):
        axp.add_patch(Rectangle((-150, sy * 81 - 10), 300, 20, fc="#D9A441", ec=INK, lw=0.7, alpha=0.95, zorder=2))
    axp.text(-168, 81, "cross stick\ny = +81", ha="right", va="center", fontsize=9.2, color=INK)
    axp.text(-168, -81, "cross stick\ny = −81  (front)", ha="right", va="center", fontsize=9.2, color=INK)
    for k, name, tx, ty, ha in (("S", "LOAD / SERVE  (S)", 20, -160, "left"),
                                ("N", "weighed  (N)", 58, 150, "left")):
        cx, cy = st_xy(k)
        axp.add_patch(Circle((cx, cy), 47, fc="#D6407A", ec=INK, lw=0.6, alpha=0.85, zorder=3))
        axp.add_patch(Circle((cx, cy), 45, fc="#8E6BBF", ec=INK, lw=0.5, alpha=0.45, zorder=3))
        axp.text(tx, ty, name, fontsize=9.2, color=INK, ha=ha,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=INK, lw=0.4), zorder=8)
    for k in ("S", "N"):
        (cx, cy), uu, _yw = cell_frame(k)
        sA, sB = D.CELL_OFFSET - 10.5, D.CELL_OFFSET + 64.5
        nrm = (-uu[1], uu[0])
        w = 6.35
        pts4 = [(cx + s * uu[0] + sg * w * nrm[0], cy + s * uu[1] + sg * w * nrm[1])
                for s, sg in ((sA, -1), (sA, 1), (sB, 1), (sB, -1))]
        axp.add_patch(MPolygon(pts4, closed=True, fc="#3E5EA8", ec=INK, lw=0.6, alpha=0.95, zorder=4))
    for x, y in D.LD_STICK_SCREWS:
        axp.plot(x, y, "o", color="#111", ms=6, zorder=5)
        axp.plot(x, y, "o", color="white", ms=2.4, zorder=6)
    axp.text(100, -55, "4 × M5×12\nat (±45, ±81)", fontsize=9.2, color=INK, ha="left", va="center",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=INK, lw=0.4), zorder=8)
    (cx, cy), uu, _yw = cell_frame("S")
    axp.plot([cx - 55 * uu[0], cx + 90 * uu[0]], [cy - 55 * uu[1], cy + 90 * uu[1]],
             color="#1F5F9F", lw=1.8, ls="--", zorder=7)
    # label the section line at its inboard end (near the front stick)
    axp.text(145, -118, "section plane", fontsize=9.2, color="#1F5F9F", ha="left", va="center", zorder=8,
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#1F5F9F", lw=0.5))
    axp.annotate("4.5 mm clearance\ncell → stick", xy=(-67.8, -95.5), xytext=(-166, -132),
                 fontsize=9.5, color=INK, ha="right", va="center",
                 arrowprops=dict(arrowstyle="-", color=INK, lw=0.85),
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5), zorder=8)
    axp.text(0, -178, "front  (guest)", fontsize=9.6, color=INK, ha="center")
    axp.set_xlim(-210, 190)
    axp.set_ylim(-188, 180)
    axp.set_aspect("equal")
    axp.axis("off")
    axp.set_title("Plan  ·  the weigh stations sit past the sticks; the disc carries the cell load to the four screws",
                  color=INK, fontsize=12.0, loc="left", pad=6)

    fig.suptitle("Lower disc and a weigh station  ·  v2.5 / t146, weigh pad Ø94, 1.5 mm cone gap",
                 color=INK, fontsize=14.5, x=0.06, ha="left", y=0.995)
    fig.savefig(path, dpi=180, facecolor=CREAM, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


def render_disc_to_stick_section(parts, path, xy=(45.0, 81.0)):
    """Section through a lower-disc-to-cross-stick screw, perpendicular to the stick (plane x = const)."""
    sx, sy = xy
    dz = D.Z_ST0 - 100.0
    y0, y1, z0, z1, half = 30.0, 136.0, 84.0 + dz, 162.0 + dz, 0.8
    cutter = box(sx - half, sx + half, y0, y1, z0, z1)
    tnut = (box(sx - 8, sx + 8, sy - 2.7, sy + 2.7, 117.8 + dz, 119.8 + dz)
            .union(box(sx - 8, sx + 8, sy - 5.0, sy + 5.0, 114.2 + dz, 117.9 + dz)))
    tnut = tnut.cut(cyl(5.0, 113 + dz, 121 + dz, sx, sy))
    stick_name = "cross_stick_%+d" % (1 if sy > 0 else -1)
    P = {n: s for _, n, s in parts}
    slot = box(sx - 10, sx + 10, sy - 3.1, sy + 3.1, 118.0 + dz, 120.2 + dz).union(
        box(sx - 10, sx + 10, sy - 5.6, sy + 5.6, 113.8 + dz, 118.1 + dz))
    try:
        stick_cut = P[stick_name].cut(slot)
    except Exception:
        stick_cut = P[stick_name]
    local = [("tnut", "t_nut", tnut), ("stick", stick_name + "_cut", stick_cut)]
    keep = ("lower_disc", "upper_disc", "motor_mount", "stick_spacer_",
            "scr_ld_%+d%+d" % (int(sx), int(sy)), stick_name)
    sub = _thin_slice(parts, keep, cutter, (sx, 0.0), (0.0, 1.0))
    sub = [(k, n, s) for k, n, s in sub if n != stick_name]
    for k, n, s in local:
        try:
            cs = s.intersect(cutter)
            if cs.val().Volume() > 5e-4:
                sub.append((k, n, cs))
        except Exception:
            pass
    M.C.setdefault("tnut", "#6B6B6B")
    pts, cols = _section_collection(sub, (sx, 0.0), (0.0, 1.0), tol=0.16)

    fig, ax = plt.subplots(figsize=(11.0, 8.6), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts, facecolors=cols, edgecolors="#2A2A2A", linewidths=0.18))
    ax.set_aspect("equal")
    ax.set_xlim(28, 142)
    ax.set_ylim(82 + dz, 166 + dz)
    ax.axis("off")

    _leader(ax, (sy, 146), "upper disc, 4 mm  (ribs on top)", (110, 160), fs=10.6)
    _leader(ax, (sy + 22, 133.6), "11.2 mm gap  (the bearing is inboard,\nr ≤ 70; this cut is at r 92.7)", (110, 150), fs=10.3)
    _leader(ax, (sy, 128), "M5×12 flat, flush\n8 mm through the disc + ~4 mm in the T-nut", (110, 133), fs=10.6)
    _leader(ax, (sy + 18, 124), "lower disc, 8 mm, sits on the stick", (110, 118), fs=10.5)
    _leader(ax, (sy + 5, 116.4), "T-nut in the top slot\n(schematic, typical 2020)", (110, 103), fs=10.5)
    _leader(ax, (sy - 8, 110), "cross stick  2020 × 300\ny 71–91,  z 80–100", (30, 112), fs=10.5)
    if any(n.startswith("motor_mount") for _, n, _ in sub):
        _leader(ax, (sy, 93), "motor mount under the stick\n(M5 into the bottom slot,\n1.8 mm out of this plane)",
                (30, 88), fs=10.0)

    _vdim(ax, 120 + dz, 128 + dz, sy + 16, "8 mm", left=False, fs=9.4)
    _vdim(ax, 100 + dz, 120 + dz, sy - 18, "20 mm", left=True, fs=9.4)
    _hdim(ax, sy - 10, sy + 10, 98.6, "20 mm", above=False, fs=9.2)
    _vdim(ax, 128, 139.2, 48, "11.2 mm", left=True, fs=9.2)

    ax.text(126, 86, "y, mm   →  toward station N (y 119)", fontsize=9.2, color=INK, va="center")
    ax.annotate("", xy=(100, 86), xytext=(124, 86), arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    ax.text(30, 163, "section plane  x = +45 mm,  perpendicular to the stick", fontsize=10.4, color=INK, va="top")

    fig.suptitle("Lower disc → cross stick  ·  section through the M5×12 at (x 45, y 81)",
                 color=INK, fontsize=14.2, x=0.06, ha="left", y=0.98)
    fig.text(0.06, 0.018,
             "Yes: the lower disc screws straight down into the two cross sticks. Four flush M5×12 flats into T-nuts "
             "in the sticks' top slots, at (±45, ±81).  The side rails are at x ±(150–170), out of this plane — "
             "the stick sits on them at its ends.",
             color=INK, fontsize=9.6, va="bottom")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.90, bottom=0.08)
    fig.savefig(path, dpi=180, facecolor=CREAM, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)




def render_drive_assembly(parts, path):
    """6-panel step-by-step sheet for the hub, bearing, motor mount and belt."""
    def pick(*pref):
        out = []
        for k, n, s in parts:
            if any(n == p or n.startswith(p) for p in pref):
                out.append((k, n, s))
        return out

    panels = [
        (pick("motor_mount", "nema17", "pulley_20t", "scr_nema"),
         ((20, 110), (-50, 50), (45, 125)), (22, -48),
         "1  ·  20T pulley and motor on the mount",
         "4 × M3×10 button, from the top of the 6 mm plate, through the 30/31 mm slots, 4 mm into the motor.\n"
         "Set the pulley on the D-shaft so its 6 mm tooth band is at z 105–111, level with the hub's 120T band.\n"
         "Lower flange z 97–105, upper flange z 111–112. Tighten the grub screw on the shaft flat."),
        (pick("motor_mount", "nema17", "pulley_20t", "scr_nema", "scr_mm",
              "cross_stick_+1", "cross_stick_-1"),
         ((0, 130), (-110, 110), (70, 140)), (18, -55),
         "2  ·  Mount under the cross sticks",
         "4 × M5×16 flat, from below, flush, through the ±5 mm tension slots, into T-nuts in the sticks' bottom slots\n"
         "(2 per stick, 15 mm either side of the motor centre). Leave them snug until the belt is tensioned.\n"
         "The motor hangs under the sticks; the pulley stands up between them."),
        (pick("upper_disc", "hub_gt2", "scr_hub"),
         ((-90, 90), (-90, 90), (95, 165)), (24, -50),
         "3  ·  Hub to the upper disc  (on the bench)",
         "6 × M3×20 button, from the top of the Ø112 × 7 mm boss, through 11 mm of boss + disc,\n"
         "9 mm into the hub's Ø2.9 × 12 taps. The hub seats on the underside of the upper disc.\n"
         "The 120T GT2 band will sit at z 105–111, under the lower disc, once the stack is in the machine."),
        (pick("lower_disc", "bearing", "scr_br_out"),
         ((-90, 90), (-90, 90), (110, 160)), (28, -55),
         "4  ·  TamBee bearing on the lower disc",
         "The lower disc sits on 20 mm spacers on the two cross sticks (4 × M5×32 flat into T-nuts at ±45, ±81).\n"
         "4 × M4×16 flat, from the top, through the outer ring (PCD 127), 6 mm into the lower disc's\n"
         "Ø3.9 × 6.5 blind holes (1.5 mm floor). Centre the bearing on the Ø115 hole."),
        (pick("lower_disc", "bearing", "bearing_spacer", "upper_disc", "hub_gt2",
              "scr_br_out", "scr_br_in", "scr_hub"),
         ((-90, 90), (-90, 90), (95, 175)), (18, -40),
         "5  ·  Spacer, upper disc and inner-ring screws",
         "Drop the 1.2 mm bearing spacer on the inner ring, then lower the upper disc + hub onto it\n"
         "(the hub slides down through the bearing bore and the lower disc's centre hole).\n"
         "4 × M4×20 flat, from below, through the centre hole, up through the inner ring (PCD 100)\n"
         "and the spacer, 8.8 mm into the upper disc's Ø3.9 × 9.5 blinds (4 mm plate + 7 mm boss)."),
        (pick("lower_disc", "bearing", "bearing_spacer", "upper_disc", "hub_gt2", "belt_280",
              "pulley_20t", "nema17", "motor_mount", "cross_stick_+1", "cross_stick_-1",
              "scr_br_out", "scr_br_in", "scr_hub", "scr_nema", "scr_mm"),
         ((-80, 140), (-120, 120), (70, 180)), (16, -58),
         "6  ·  Belt routing and tension",
         "Loop a 6 mm GT2 belt around the 120T hub and the 20T pulley (both tooth bands at z 85–91).\n"
         "Design length: 280 mm closed loop (140 teeth). The ±5 mm slots accept a 272–288 mm loop.\n"
         "Move the motor away from the hub to tighten. A light thumb press on the long span (~62 mm)\n"
         "should deflect the belt about 1–2 mm. Don't over-tension: the 120T is printed. Then tighten the 4 × M5."),
    ]

    fig = plt.figure(figsize=(16.4, 13.2), facecolor=CREAM)
    gs = fig.add_gridspec(4, 3, height_ratios=[1.2, 0.42, 1.2, 0.50],
                          hspace=0.08, wspace=0.08, left=0.03, right=0.98, top=0.93, bottom=0.05)
    for i, (sub, lims, view, title, cap) in enumerate(panels):
        row, col = (0, i) if i < 3 else (2, i - 3)
        ax = fig.add_subplot(gs[row, col], projection="3d")
        t, c = M.tris_of(sub, 0.45)
        ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
        (x0, x1), (y0, y1), (z0, z1) = lims
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
        ax.view_init(*view)
        ax.set_axis_off()
        ax.set_facecolor(CREAM)
        ax.patch.set_facecolor(CREAM)
        ax.set_title(title, color=INK, fontsize=12.0, loc="left", pad=6)
        axc = fig.add_subplot(gs[row + 1, col])
        axc.set_facecolor(CREAM)
        axc.axis("off")
        wrapped = "\n".join(textwrap.fill(para, width=48) for para in cap.split("\n"))
        axc.text(0.02, 0.96, wrapped, transform=axc.transAxes, fontsize=8.3, color=INK,
                 va="top", ha="left", clip_on=True,
                 bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=INK, lw=0.45, alpha=0.97))
    fig.suptitle("Drive assembly  ·  hub, bearing, motor mount and belt  ·  v2.5",
                 color=INK, fontsize=17, x=0.03, ha="left", y=0.985)
    fig.savefig(path, dpi=160, facecolor=CREAM)
    plt.close(fig)
    print("wrote", path)



def main():
    M._setup_font()
    parts = build()
    P = {n: s for _, n, s in parts}
    real, exp = overlaps(parts)
    print("solids:", len(parts))
    print("unexpected overlaps:", real if real else "none")
    print("expected (screw in its tap / cell thread / T-nut / bearing cone, cup in well, pulley on shaft):", len(exp))
    print("\nthread engagement (self-tapped printed holes):")
    for row in ENGAGE:
        print("  %-34s %s" % row)
    print("\nrib stiffness (section second moment I, mm^4 per mm of slab; A = mm^2):")
    for nm, I0, I1, A0, A1 in stiffness_report():
        print("  %-52s before I %9.0f A %6.0f  ->  after I %9.0f A %6.0f   stiffness x%.2f  self-weight sag x%.2f"
              % (nm, I0, A0, I1, A1, I1 / I0, (A1 / A0) * (I0 / I1)))
    print("\nclearances (mm):")
    for nm, v, tgt in clearances(P):
        print("  %-58s %8.2f   target %s" % (nm, v, tgt))
    print("\nprint orientation, STEP, estimate (PETG, 3 walls, 15% gyroid, 0.2 layer):")
    rows = []
    for fname, key, flip, qty, note in PRINTED:
        raw = cell_spacer(0, 0, 0, t=D.CELL_SPACER_T_ALT) if key == "__spacer5__" else P[key]
        s = to_print(raw, flip)
        fl, st, bb = M.overhang(s)
        cq.exporters.export(s, str(STEP / (fname + ".step")))
        vol, g, h = estimate(s)
        rows.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1),
                     round(vol, 1), round(g, 0), round(h, 1), note))
        print("  %-18s x%d %6.1f x %6.1f x %5.1f  flat roofs %6.1f  steep %6.1f mm2  %6.1f cm3  %4.0f g  %4.1f h  (%s)"
              % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h, note))
    shutil.copy("/workspace/cocktail-machine/cad/v24_2020/carriage/step/puck_cylinder.step", STEP / "puck_cylinder_v24.step")
    pk = carriage_parts.make_cylinder(for_print=True, integrated=False) if True else None
    try:
        vol, g, h = estimate(pk)
        bb = pk.val().BoundingBox()
        rows.append(("puck_cylinder_v24", 6, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), 0, 0,
                     round(vol, 1), round(g, 0), round(h, 1), "original v24 STEP, unchanged"))
    except Exception as ex:
        print("puck estimate failed", ex)
    with open(HERE / "print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    tg = sum(r[1] * r[8] for r in rows); th = sum(r[1] * r[9] for r in rows)
    print("  TOTAL (all qty): %.0f g PETG, %.1f h" % (tg, th))
    render_iso(parts, REN / "detail_iso.png")
    render_exploded(parts, REN / "detail_exploded.png")
    render_drive(parts, REN / "detail_drive_closeup.png")
    render_section(parts, REN / "detail_centre_section.png")
    render_top(parts, REN / "detail_top_holes.png")
    render_back(parts, REN / "detail_back_electronics.png")
    render_side(parts, REN / "detail_side_pump_heights.png")
    render_reserve_top(parts, REN / "detail_electronics_reservation_top.png")
    render_head(parts, REN / "detail_dispense_head.png")
    render_pumps_iso(parts, REN / "pumps_iso.png")
    render_pumps_top(parts, REN / "pumps_top_tubing.png")
    render_pumps_rear(parts, REN / "pumps_rear_elevation.png")
    render_hx711_iso(parts, REN / "hx711_hoods_iso.png")
    render_hx711_closeup(parts, REN / "hx711_hood_closeup.png")
    render_frame(REN / "detail_frame_cutlist.png")
    render_frame_plan(REN / "detail_frame_plan.png")
    render_ribs(parts, REN / "detail_disc_ribs.png")
    render_weigh_section(parts, REN / "section_weigh_station.png")
    render_disc_to_stick_section(parts, REN / "section_disc_to_stick.png")
    render_drive_assembly(parts, REN / "assembly_drive.png")
    print("renders written")


if __name__ == "__main__":
    main()
