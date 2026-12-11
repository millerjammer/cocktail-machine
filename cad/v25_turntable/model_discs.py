"""v2.5 concept B2: two stacked discs, pucks, weighed pads. NO vertical motion.

Upper index disc (turns, on the TamBee bearing) with 8 holes; each hole holds a
loose puck (cup carrier). Lower disc is FIXED to the frame; pucks slide on it.
At the 4 cardinal stations the lower disc has a cutout with a mushroom pad that
hangs from its own load cell. Block model, not final STEP.
Run: /tmp/cqenv/bin/python model_discs.py
"""
from __future__ import annotations
import math, itertools
import numpy as np
import cadquery as cq
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
import model as M
from model import box, cyl, ring, polar, hcyl_y, CREAM, INK, RENDERS

M.C.update({"puck": "#8E6BBF", "pad": "#D6407A", "plug": "#8FC3C3", "cell": "#3E5EA8",
            "cell_opt": "#9FB2DA", "screw": "#222222", "stick": "#D9A441",
            "legs": "#8F979E"})
M.LABEL.update({"puck": "pucks (cup carriers, loose)", "pad": "weighed pads", "plug": "plugs (spare stations)",
                "cell": "load cells (owned)", "cell_opt": "optional cells 3 + 4", "screw": "screws",
                "stick": "new 400 mm 2020 (uncut)", "legs": "reused: H-ring + 80 mm risers (as legs)",
                "print_fixed": "printed, fixed", "print_move": "printed, turns"})

# ---------------------------------------------------------------- parameters
R_ST = 106.0            # station circle radius
OD = 290.0              # both discs (fits K1 Max, single print)
HOLE_D, PUCK_D, PUCK_H = 68.0, 66.0, 26.0
REC_D, REC_DEEP = 60.0, 8.0
FL_D, CB_D, CB_DEEP = 70.0, 72.0, 3.0
THRU_D, STEM_D = 66.0, 64.0
PROUD, STOP_GAP = 0.4, 0.5
Z_LD0, LD_T = 120.0, 12.0; Z_LD1 = Z_LD0 + LD_T                 # lower disc 120-132
Z_BR0, Z_BR1 = Z_LD1, Z_LD1 + 10.0                              # bearing 132-142
Z_UD0 = Z_BR1 + 1.2; UD_T = 12.0; Z_UD1 = Z_UD0 + UD_T          # upper disc 143.2-155.2
Z_LEDGE = Z_LD1 - CB_DEEP                                       # 129
Z_FL0, Z_FL1 = Z_LEDGE + STOP_GAP, Z_LD1 + PROUD                # pad flange 129.5-132.4
SP_T, CELL_H = 4.0, 12.7
Z_CELL1 = Z_LD0 - SP_T; Z_CELL0 = Z_CELL1 - CELL_H              # cell 103.3-116
STICK_Y = 55.0
Z_ARM0 = 311.0
STATIONS = {"N": 90.0, "S": -90.0, "E": 0.0, "W": 180.0}
WEIGHED = ("N", "S")                                            # baseline 2 cells; E/W optional

def csk(x, y, ztop, zbot, d=4.5, head=9.0):
    h = (head - d) / 2
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(d / 2, head / 2, h, cq.Vector(x, y, ztop - h), cq.Vector(0, 0, 1)))
    return cyl(d, zbot - 1, ztop, x, y).union(cone).union(cyl(head, ztop, ztop + 1, x, y))

def st_xy(k):
    return polar(R_ST, STATIONS[k])

def cell_geom(k):
    """loaded pair centre, fixed pair centre (x), cell x-range. N/S tangential, E/W radial inward."""
    cx, cy = st_xy(k)
    if k == "N":   fx = cx + 54.0
    elif k == "S": fx = cx - 54.0
    elif k == "E": fx = cx - 54.0
    else:          fx = cx + 54.0
    return cx, cy, fx

# ---------------------------------------------------------------- printed
def lower_disc():
    d = cyl(OD, Z_LD0, Z_LD1).cut(cyl(115, Z_LD0 - 1, Z_LD1 + 1))
    d = d.union(box(-60, 60, -21, 21, Z_LD0, Z_LD1 - 1.0))              # gearmotor bridge, 1 mm relief under the turning ring
    d = d.cut(cyl(22.5, Z_LD0 - 1, Z_LD1 + 1))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):                    # gearbox flange, M3 from above
        d = d.cut(cyl(3.4, Z_LD0 - 1, Z_LD1 + 1, sx * 15.5, sy * 15.5))
        d = d.cut(cyl(6.4, Z_LD1 - 4, Z_LD1 + 1, sx * 15.5, sy * 15.5))
    for a in (45, 135, 225, 315):                                         # bearing outer ring, M4 tap
        x, y = polar(63.5, a)
        d = d.cut(cyl(3.9, Z_LD1 - 10.5, Z_LD1 + 1, x, y))
    for k in STATIONS:                                                    # pad cutouts, stepped
        x, y = st_xy(k)
        d = d.cut(cyl(THRU_D, Z_LD0 - 1, Z_LD1 + 1, x, y))
        d = d.cut(cyl(CB_D, Z_LEDGE, Z_LD1 + 1, x, y))
        cx, cy, fx = cell_geom(k)
        ztop = Z_LD1 if k in "NS" else Z_LD1 - 1.0                       # E/W fixed end sits in the relief
        for dx in (-5, 5):
            d = d.cut(csk(fx + dx, cy, ztop, Z_LD0))                    # cell fixed end, M4 flat head
    for sx, sy in itertools.product((-1, 1), (-1, 1)):                    # to the 2 cross sticks, M5 flat head
        d = d.cut(csk(sx * 75.0, sy * STICK_Y, Z_LD1, Z_LD0, d=5.5, head=10.5))
    return d

def upper_disc():
    d = cyl(OD, Z_UD0, Z_UD1)
    for k in range(8):
        x, y = polar(R_ST, 45.0 * k)
        d = d.cut(cyl(HOLE_D, Z_UD0 - 1, Z_UD1 + 1, x, y))
    for a in (45, 135, 225, 315):                                         # bearing inner ring, M4 tap from below
        x, y = polar(50.0, a)
        d = d.cut(cyl(3.9, Z_UD0 - 1, Z_UD0 + 9.5, x, y))
    d = d.cut(cyl(10.0, Z_UD0 - 1, Z_UD0 + 3))                            # shaft end relief
    for a in (0, 90, 180, 270):                                           # hub flange, M3 from above
        x, y = polar(8.0, a)
        d = d.cut(cyl(3.4, Z_UD0 - 1, Z_UD1 + 1, x, y))
        d = d.cut(cyl(6.4, Z_UD1 - 3, Z_UD1 + 1, x, y))
    return d

def puck(cx, cy, z0):
    p = cyl(PUCK_D, z0, z0 + PUCK_H, cx, cy)
    p = p.faces("<Z").edges().chamfer(1.0).faces(">Z").edges().chamfer(1.0)
    p = p.cut(cyl(REC_D, z0 + PUCK_H - REC_DEEP, z0 + PUCK_H + 1, cx, cy))
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(REC_D / 2, REC_D / 2 + 2.0, 2.0, cq.Vector(cx, cy, z0 + PUCK_H - 2.0), cq.Vector(0, 0, 1)))
    return p.cut(cone)

def pad(cx, cy):
    p = cyl(FL_D, Z_FL0, Z_FL1, cx, cy).union(cyl(STEM_D, Z_LD0, Z_FL0 + 0.01, cx, cy))
    p = p.faces(">Z").edges().chamfer(PROUD)
    for dx in (-5, 5):
        p = p.cut(csk(cx + dx, cy, Z_FL1, Z_LD0))
    return p

def plug(cx, cy):
    return cyl(CB_D - 0.5, Z_LEDGE, Z_LD1, cx, cy)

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

# ---------------------------------------------------------------- bought / owned
def cup(cx, cy, z0, h=140.0, db=58.0, dt=76.0, wall=2.5):
    def lof(d0, d1, hh, zz):
        return (cq.Workplane("XY").center(cx, cy).circle(d0 / 2).workplane(offset=hh).circle(d1 / 2).loft()
                .translate((0, 0, zz)))
    k = (dt - db) / h
    return lof(db, dt, h, z0).cut(lof(db - 2 * wall + 0 * k, dt - 2 * wall, h - 3, z0 + 3))

def gearmotor(top_z, length=68.0):
    return (box(-21, 21, -21, 21, top_z - length, top_z)
            .union(cyl(8, top_z, top_z + 20)))

def screw_flat(x, y, ztop, L, d=4.0):
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(2.0, 4.0, 2.0, cq.Vector(x, y, ztop - 2.0), cq.Vector(0, 0, 1)))
    return cyl(d, ztop - L, ztop - 2.0, x, y).union(cone)

# ---------------------------------------------------------------- assembly
def build():
    p = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(("legs", "leg_%+d%+d" % (sx, sy), box(sx * 190 - 10, sx * 190 + 10, sy * 190 - 10, sy * 190 + 10, 0, 80)))
    for sy in (-1, 1):
        p.append(("legs", "rail_X%+d" % sy, box(-200, 200, sy * 190 - 10, sy * 190 + 10, 80, 100)))
    for sx in (-1, 1):
        p.append(("legs", "rail_Y%+d" % sx, box(sx * 190 - 10, sx * 190 + 10, -180, 180, 80, 100)))
    for sy in (-1, 1):
        p.append(("stick", "cross_stick_%+d" % sy, box(-200, 200, sy * STICK_Y - 10, sy * STICK_Y + 10, 100, 120)))
    p.append(("stick", "mast", box(-10, 10, 200, 220, 0, 400)))
    p.append(("optional", "display", box(-60, 60, -214, -200, 76, 106)))
    p.append(("print_fixed", "lower_disc", lower_disc()))
    p.append(("motor", "gearmotor", gearmotor(Z_LD0)))
    p.append(("bearing", "bearing", ring(140, 89, Z_BR0, Z_BR1)))
    p.append(("print_move", "bearing_spacer", bearing_spacer()))
    p.append(("print_move", "upper_disc", upper_disc()))
    # stations
    for k in STATIONS:
        cx, cy, fx = cell_geom(k)
        w = k in WEIGHED
        kind = "cell" if w else "cell_opt"
        x0, x1 = (min(cx, fx) - 10.5, max(cx, fx) + 10.5)
        p.append((kind, "cell_" + k, box(x0, x1, cy - 6.35, cy + 6.35, Z_CELL0, Z_CELL1)))
        p.append((kind, "spacer_fixed_" + k, box(fx - 12, fx + 12, cy - 6.35, cy + 6.35, Z_CELL1, Z_LD0)))
        p.append((kind, "spacer_loaded_" + k, box(cx - 12, cx + 12, cy - 6.35, cy + 6.35, Z_CELL1, Z_LD0)))
        if w:
            p.append(("pad", "pad_" + k, pad(cx, cy)))
            for dx in (-5, 5):
                p.append(("screw", "scr_l_%s%+d" % (k, dx), screw_flat(cx + dx, cy, Z_FL1, 25.0)))
        else:
            p.append(("plug", "plug_" + k, plug(cx, cy)))
        ztop = Z_LD1 if k in "NS" else Z_LD1 - 1.0
        for dx in (-5, 5):
            p.append(("screw", "scr_f_%s%+d" % (k, dx), screw_flat(fx + dx, cy, ztop, 25.0)))
    # pucks (8), cups (5)
    for k in range(8):
        a = 45.0 * k
        x, y = polar(R_ST, a)
        name = {90: "N", -90: "S", 0: "E", 180: "W"}.get(int(round(a)) if a <= 180 else int(round(a)) - 360)
        z0 = Z_LD1 + (PROUD if name in WEIGHED else 0.0)
        p.append(("puck", "puck_%d" % k, puck(x, y, z0)))
        if k in (0, 2, 4, 5, 6):
            p.append(("glass", "cup_%d" % k, cup(x, y, z0 + PUCK_H - REC_DEEP)))
    # nozzle, pumps, bottles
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

# ---------------------------------------------------------------- checks
def clearances(P):
    def d(a, b): return P[a].val().distance(P[b].val())
    rows = [
        ("puck (N) bottom vs lower disc top (puck rides on pad)", d("puck_2", "lower_disc"), ">0"),
        ("puck (diag) bottom vs pad flange (puck slides over)", d("puck_1", "pad_N"), ">0"),
        ("puck vs upper-disc hole wall", d("puck_2", "upper_disc"), "1.0 radial"),
        ("puck vs bearing OD", min(d("puck_%d" % k, "bearing") for k in range(8)), ">=1.5"),
        ("upper disc underside vs lower disc top", d("upper_disc", "lower_disc"), "~11"),
        ("upper disc vs pad flange top", d("upper_disc", "pad_N"), ">10"),
        ("pad flange vs counterbore wall (radial)", (CB_D - FL_D) / 2, "1.5"),
        ("pad stem vs through-hole wall (radial)", (THRU_D - STEM_D) / 2, "1.0"),
        ("pad flange underside vs ledge (overload stop)", STOP_GAP, "0.5"),
        ("pad vs lower disc (solid-to-solid)", d("pad_N", "lower_disc"), "0.5 stop"),
        ("cell (N) bottom vs rail top", Z_CELL0 - 100.0, ">=3"),
        ("cell (E, optional) vs cross stick", min(d("cell_E", "cross_stick_-1"), d("cell_E", "cross_stick_+1")), ">20"),
        ("pad stem (N) vs cross stick", min(d("pad_N", "cross_stick_-1"), d("pad_N", "cross_stick_+1")), ">5"),
        ("gearmotor vs cross sticks", min(d("gearmotor", "cross_stick_-1"), d("gearmotor", "cross_stick_+1")), ">5"),
        ("gearmotor bottom above floor", Z_LD0 - 68.0, ">=40"),
        ("bearing vs lower-disc bridge relief", d("bearing", "lower_disc"), "0 on lip"),
        ("tallest cup rim vs nozzle arm underside", Z_ARM0 - (Z_LD1 + PUCK_H - REC_DEEP + PROUD + 140.0), ">=15"),
    ]
    return rows

def pair_check(parts):
    sub = [t for t in parts if t[0] != "screw"]
    return M.pair_check(sub)

def overhang_rows(P):
    rows = []
    for nm, key, rot in (("lower_disc (top up)", "lower_disc", None),
                         ("upper_disc (underside on bed)", "upper_disc", None),
                         ("puck (base on bed)", "puck_1", None),
                         ("pad (puck face on bed, stem up)", "pad_N", (1, 0, 0)),
                         ("plug", "plug_E", None),
                         ("bearing_spacer", "bearing_spacer", None),
                         ("nozzle_arm", "nozzle_arm", None)):
        s = P[key]
        if rot:
            s = s.rotate((0, 0, 0), rot, 180)
        bb = s.val().BoundingBox(); s = s.translate((0, 0, -bb.zmin))
        fl, st, bb = M.overhang(s)
        rows.append((nm, bb.xlen, bb.ylen, bb.zlen, fl, st))
    return rows

# ---------------------------------------------------------------- renders
def render_iso(parts, path):
    t, c = M.tris_of(parts, 0.7)
    fig = plt.figure(figsize=(12, 10.5), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-260, 260); ax.set_ylim(-240, 440); ax.set_zlim(0, 460)
    ax.set_box_aspect((520, 680, 460)); ax.view_init(elev=24, azim=-52)
    ax.set_axis_off(); ax.patch.set_visible(False)
    fig.suptitle("v2.5 concept B2  ·  two discs, 8 loose pucks, weighed pad stations  ·  nothing moves up or down",
                 color=INK, fontsize=13.5, x=0.03, ha="left", y=0.975)
    fig.text(0.03, 0.935, "Front (guest) side is bottom-left. The upper disc turns the pucks over the fixed lower disc. Pour is at the back station.",
             color=INK, fontsize=9.2, va="top")
    ax.set_proj_type("persp", focal_length=0.9) if False else None
    def note(xyz, text, off, ha="left"):
        x2, y2, _ = proj3d.proj_transform(*xyz, ax.get_proj())
        ax.annotate(text, xy=(x2, y2), xytext=off, textcoords="offset points", fontsize=8.3, color=INK,
                    ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.92))
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.10, top=0.9)
    fig.canvas.draw()
    note((0, 106.0, 175), "POUR station (back): pad + cell", (-90, 120), "right")
    note((0, -106.0, 175), "LOAD / SERVE (front): pad + cell", (-80, -40), "right")
    note((-60, -80, 150), "upper index disc (turns)", (-110, 40), "right")
    note((135, -40, 132), "lower disc (fixed)", (170, -130))
    note((0, 150, 318), "fixed nozzle arm", (30, 120))
    note((100, 230, 100), "8 pumps on rear rail", (150, -10))
    note((150, 410, 200), "bottles stand upright behind", (60, 90))
    kinds = {k for k, _, _ in parts}
    fig.legend(handles=[Patch(facecolor=M.C[k], label=M.LABEL[k]) for k in M.C if k in kinds],
               loc="lower left", frameon=False, fontsize=8, ncol=3, labelcolor=INK)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)

def render_top(parts, path, title, labels, overlay_kinds=(), xlim=(-265, 265), ylim=(-250, 470), bottles_note=True):
    base = [t for t in parts if t[0] not in overlay_kinds]
    t, c = M.tris_of(base, 0.35)
    pts = t[:, :, :2]; order = np.argsort(t[:, :, 2].mean(axis=1))
    fig, ax = plt.subplots(figsize=(10.5, 11.0), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    if overlay_kinds and any(t_[0] in overlay_kinds for t_ in parts):
        ov = [t_ for t_ in parts if t_[0] in overlay_kinds]
        t2, c2 = M.tris_of(ov, 1.0)
        c2 = c2.copy(); c2[:, 3] = 0.45
        o2 = np.argsort(t2[:, :, 2].mean(axis=1))
        ax.add_collection(PolyCollection(t2[:, :, :2][o2], facecolors=c2[o2], edgecolors="#202020", linewidths=0.2))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    for (x, y, s) in labels:
        ax.text(x, y, s, fontsize=8.3, color=INK, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.92))
    if bottles_note:
        ax.text(0, 452, "bottles stand upright behind the machine (8 shown)", ha="center", fontsize=9, color=INK)
    ax.set_title(title, color=INK, fontsize=12, loc="left")
    kinds = {k for k, _, _ in parts}
    ax.legend(handles=[Patch(facecolor=M.C[k], label=M.LABEL[k]) for k in M.C if k in kinds],
              loc="lower center", bbox_to_anchor=(0.5, -0.07), ncol=3, frameon=False, fontsize=7.5)
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)

def render_section(parts, path):
    """section through the POUR station along the cell axis: plane y = 106, looking toward +y"""
    Y0 = R_ST
    keep = ("lower_disc", "upper_disc", "puck_2", "cup_2", "pad_N", "cell_N", "spacer_fixed_N", "spacer_loaded_N",
            "scr_l_N-5", "scr_l_N+5", "scr_f_N-5", "scr_f_N+5", "puck_1", "puck_3")
    cutter = box(-75, 125, Y0, Y0 + 60, 95, 215)
    sub = []
    for kind, name, s in parts:
        if name in keep:
            try:
                cs = s.intersect(cutter)
                if cs.val().Volume() > 1e-3:
                    sub.append((kind, name, cs))
            except Exception:
                pass
    t, c = M.tris_of(sub, 0.5)
    cut = np.all(np.abs(t[:, :, 1] - Y0) < 1e-3, axis=1)
    c = c.copy()
    cc = c[cut]; cc[:, :3] = np.clip(cc[:, :3] * 1.0, 0, 1)
    for i, idx in enumerate(np.where(cut)[0]):
        pass
    pts = t[:, :, [0, 2]]; depth = -t[:, :, 1].mean(axis=1)
    order = np.argsort(depth, kind="stable")
    # cut faces: flat colour (no shading) -> take the base kind colour
    kinds_of = []
    for kind, name, s in sub:
        n = len(s.val().tessellate(0.5)[1]); kinds_of += [kind] * n
    kinds_of = np.array(kinds_of)
    for i in np.where(cut)[0]:
        c[i, :3] = np.array(__import__("matplotlib.colors", fromlist=["x"]).to_rgb(M.C[kinds_of[i]]))
        c[i, 3] = 1.0
    fig, ax = plt.subplots(figsize=(12.5, 8.2), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors=np.where(cut[order, None], "#14181b", "none").tolist() if False else "none"))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-78, 128); ax.set_ylim(78, 192)
    def call(xy, txy, s, ha="left"):
        ax.annotate(s, xy=xy, xytext=txy, fontsize=8.6, color=INK, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5))
    call((-33, 168), (-74, 180), "puck (PETG, PTFE tape on its base),\nloose in the upper-disc hole (1 mm radial play)")
    call((-8, 154), (-74, 188), "cup base sits in the Ø60 recess (8 deep)")
    call((30, 150), (50, 181), "upper index disc: floats 11 mm over the\nlower disc, carried only by the bearing")
    call((-30, 132.2), (-74, 160), "pad flange stands 0.4 mm proud: puck rests on\nthe pad only (chamfered lead-in both sides)")
    call((-35.5, 129.2), (-74, 146), "0.5 mm gap flange-to-ledge = overload stop")
    call((-31, 124), (-74, 100), "Ø64 stem in Ø66 hole (1 mm play)")
    call((0, 117), (-74, 88), "4 mm spacer: cell hangs free below the disc")
    call((54, 117), (50, 88), "same 4 mm spacer at the fixed end")
    call((20, 105), (-5, 81), "load cell (loaded end under the pad), 2 x M4x25 flat head")
    call((80, 126), (82, 142), "lower disc (fixed), 12 mm,\nscrewed to the cross sticks")
    ax.set_title("Weigh station section (pour station, plane through the cell axis)", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- main
def main():
    M._setup_font()
    parts = build()
    P = {n: s for _, n, s in parts}
    bad = pair_check(parts)
    print("solids:", len(parts), " overlaps:", bad if bad else "none")
    print("\nclearances (mm):")
    for nm, v, tgt in clearances(P):
        print(f"  {nm:58s} {v:7.2f}   target {tgt}")
    print("\nprint-orientation overhang:")
    for nm, x, y, z, fl, st in overhang_rows(P):
        print(f"  {nm:36s} {x:6.1f} x {y:6.1f} x {z:5.1f} mm   flat roofs {fl:7.1f}   steep {st:6.1f} mm2")
    for n in ("lower_disc", "upper_disc"):
        print(f"  mass estimate {n}: {P[n].val().Volume() * 1.27e-3 * 0.55:.0f} g at ~55% effective fill")
    render_iso(parts, RENDERS / "discs_iso.png")
    render_top(parts, RENDERS / "discs_top.png",
               "v2.5 concept B2  ·  top view (as the guest sees it)",
               [(0, -106.0, "LOAD / SERVE\n(weighed)"), (0, 106.0, "POUR (weighed)"),
                (0, 0, "hub + gearmotor\nunder here")],
               overlay_kinds=("zz",))
    lower = [t for t in parts if t[0] not in ("puck", "glass", "print_move", "bearing", "motor", "bottle", "pump", "stick")
             and t[1] != "nozzle_arm" and not t[1].startswith("pump_strip")]
    lower += [t for t in parts if t[1].startswith("cross_stick") or t[0] in ("bearing",)]
    render_top(lower, RENDERS / "discs_top_lower.png",
               "v2.5 concept B2  ·  lower fixed disc with the upper disc and pucks removed  (cells shown underneath)",
               [(0, -128, "S: pad + cell\n(load / serve)"), (0, 128, "N: pad + cell\n(pour)"),
                (150, 0, "E: plug\n(cell optional)"), (-150, 0, "W: plug\n(cell optional)")],
               overlay_kinds=("cell", "cell_opt", "motor"), ylim=(-205, 205), xlim=(-215, 215), bottles_note=False)
    render_section(parts, RENDERS / "discs_section_station.png")
    print("renders written")

if __name__ == "__main__":
    main()
