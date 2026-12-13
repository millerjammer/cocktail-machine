"""Turntable X homing-switch bracket (2 printed parts).  Jim t320u: limit switch, 2 holes d3.3 / 19 mm apart on 5 mm standoffs, 20 mm wide,
hangs from the UNDERSIDE of a 2020 rail, triggered by a screw driven into the printed 120T GT2 hub (main drive gear).
Run:  /workspace/cqenv/bin/python homing_switch_bracket.py
Writes (detail/step, detail/stl, detail/renders):
  homing_switch_bracket_A_rail_arm      printed as mounted (underside face on the bed)
  homing_switch_bracket_B_carrier       printed carrier-plate-flat (rotated from the mounted pose)
  homing_switch_bracket_assembly        mounted pose, A + B (nominal), for fit checks
  homing_switch_bracket_{iso,front,side}.png (with the front cross stick and the hub for context)

Machine coordinates (cad/v25_turntable/detail/dparams_v25.py): hub axis = (0,0); hub bottom flange (D80) z 103..105, band r37.94 z 105..111;
cross sticks 2020 x 300 along x at y = +-81 (y 71..91), z 80..100.  This bracket is drawn for the FRONT stick (y -91..-71); mirror it for the rear one.
"""
import math, sys
from pathlib import Path
import numpy as np
import cadquery as cq
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import model as M
from model import box, cyl, hcyl_y
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch

STEP, STL, REN = HERE / "step", HERE / "stl", HERE / "renders"
for d in (STEP, STL, REN): d.mkdir(exist_ok=True)
NAME = "homing_switch_bracket"

# ---------------------------------------------------------------- machine facts
ST_Y0, ST_Y1, ST_Z0, ST_Z1 = -91.0, -71.0, 80.0, 100.0   # front cross stick
SLOT_Y = -81.0
HUB_Z_BOT = 103.0                                          # underside of the hub's bottom flange
PIN_R, PIN_X = 33.5, 0.0                                   # trigger screw radius (hub wall r30..37.2 -> centre 33.5) and its x
PIN_Y = -PIN_R

# ---------------------------------------------------------------- part A: rail foot + arm
A_Z0, A_T = 74.0, 6.0                  # plate z 74..80 (6 thick), top face against the stick underside
A_X = 22.0                             # plate x -22..22
A_Y0, A_Y1 = ST_Y0, -27.0              # foot under the stick (y -91..-71) + arm out to y -27
M5_X = (-10.0, 10.0)                   # 2 x M5 into 2 sliding T-nuts, 20 apart, on the slot line
M5_CLR, CSK_D = 5.5, 10.4
TONGUE_W, TONGUE_H = 5.6, 1.2
TONGUE_SEG = ((-6.0, 6.0), (-19.0, -13.0), (13.0, 19.0))
RIB_X0, RIB_X1, RIB_Z1 = 18.0, 22.0, 88.0     # side ribs on the arm (y > -70.5)
M4_X = (-12.0, 12.0)                   # radial slots for the carrier screws
SLOT_YC, SLOT_TRAVEL, M4_CLR = -38.1, 14.0, 4.5   # slot centre-line travel 14 (centres -45.1 .. -31.1), 4.5 wide

# ---------------------------------------------------------------- part B: carrier
B_YO = -51.1                           # outer (bed) face of the plate; nominal position
B_TP = 5.0                             # plate thickness
B_YB = B_YO + B_TP                     # standoff base plane  (-46.1)
B_X = 17.7                             # half width (fits between the A ribs, 0.3 clearance)
B_Z0, B_Z1 = 80.0, 102.0               # plate z 80..102 (hub flange underside z 103, belt z 105)
FOOT_T, FOOT_L = 7.0, 20.0             # foot z 80..87, y B_YO .. B_YO+20
M4_TAP = 3.9
SW_Z, SW_PITCH = 95.5, 19.0            # switch hole line height, hole spacing (Jim)
SO_D, SO_H, SO_TAP = 6.5, 5.0, 2.9
SO_TAP_DEPTH = 8.0


def part_a():
    p = box(-A_X, A_X, A_Y0, A_Y1, A_Z0, A_Z0 + A_T)
    for sx in (-1, 1):
        p = p.union(box(sx * RIB_X0 if sx > 0 else -RIB_X1, RIB_X1 if sx > 0 else -RIB_X0, -70.5, A_Y1, A_Z0 + A_T - 0.1, RIB_Z1))
    for x0, x1 in TONGUE_SEG:
        p = p.union(box(x0, x1, SLOT_Y - TONGUE_W / 2, SLOT_Y + TONGUE_W / 2, A_Z0 + A_T - 0.1, A_Z0 + A_T + TONGUE_H))
    for x in M5_X:                                                    # M5 clearance, 45 deg countersink opening on the bed face
        p = p.cut(cyl(M5_CLR, A_Z0 - 1, A_Z0 + A_T + 2, x, SLOT_Y))
        h = (CSK_D - M5_CLR) / 2
        cone = cq.Solid.makeCone(CSK_D / 2 + 0.5, M5_CLR / 2, h + 0.5, cq.Vector(x, SLOT_Y, A_Z0 - 0.5), cq.Vector(0, 0, 1))
        p = p.cut(cq.Workplane("XY").add(cone))
    for x in M4_X:                                                    # radial slots, M4 clearance
        s = cq.Workplane("XY").center(x, SLOT_YC).slot2D(SLOT_TRAVEL + M4_CLR, M4_CLR, 90).extrude(A_T + 2).translate((0, 0, A_Z0 - 1))
        p = p.cut(s)
    return p


def part_b(dy=0.0):
    yo, yb = B_YO + dy, B_YB + dy
    p = box(-B_X, B_X, yo, yb, B_Z0, B_Z1)
    p = p.union(box(-B_X, B_X, yo, yo + FOOT_L, B_Z0, B_Z0 + FOOT_T))
    wedge = cq.Workplane("YZ").polyline([(yb - 0.1, B_Z0 + FOOT_T - 0.1), (yb + 4.0, B_Z0 + FOOT_T - 0.1), (yb - 0.1, B_Z0 + FOOT_T + 4.0)]).close().extrude(2 * B_X).translate((-B_X, 0, 0))
    p = p.union(wedge)
    for sx in (-1, 1):
        x = sx * SW_PITCH / 2
        p = p.union(hcyl_y(SO_D, yb - 0.1, yb + SO_H, x, SW_Z))
        p = p.cut(hcyl_y(SO_TAP, yb + SO_H - SO_TAP_DEPTH, yb + SO_H + 1, x, SW_Z))   # M3 self-tap, blind, opens away from the plate
    for x in M4_X:                                                    # M4 self-tap from the foot's underside (z 80), blind
        p = p.cut(cyl(M4_TAP, B_Z0 - 1, B_Z0 + 6.0, x, SLOT_YC + dy))
    return p


def to_print_b(p):
    q = p.rotate((0, 0, 0), (1, 0, 0), 90)            # (x,y,z) -> (x,-z,y)
    bb = q.val().BoundingBox()
    return q.translate((0, -bb.ymin, -bb.zmin))


def to_print_a(p):
    bb = p.val().BoundingBox()
    return p.translate((0, 0, -bb.zmin))


# ---------------------------------------------------------------- context
def context():
    stick = box(-150, 150, ST_Y0, ST_Y1, ST_Z0, ST_Z1)
    band = cyl(2 * 37.94, 105.0, 111.0)
    hub = cyl(80.0, HUB_Z_BOT, 105.0).union(band).union(cyl(80.0, 111.0, 114.5)).union(cyl(72.0, 114.5, 135.0))
    hub = hub.cut(cyl(60.0, 100, 140))
    pin = cyl(3.0, 95.0, 111.0, PIN_X, PIN_Y).union(cyl(5.6, 93.2, 95.0, PIN_X, PIN_Y))       # M3x16 button head, 8 mm in, 8 mm out
    sw = box(PIN_X - 15, PIN_X + 15, B_YB + SO_H, B_YB + SO_H + 1.6, SW_Z - 6, SW_Z + 6)       # ghost: 30 x 12 x 1.6 board
    sw = sw.union(box(PIN_X - 6, PIN_X + 6, B_YB + SO_H + 1.6, B_YB + SO_H + 8.1, SW_Z - 3.5, SW_Z + 3.5))   # ghost: body 12 x 6.5 x 7
    lever = box(PIN_X - 0.5, PIN_X + 0.5, B_YB + SO_H + 8.1, B_YB + SO_H + 8.2, SW_Z - 0.5, SW_Z + 0.5)   # (lever not modelled: depends on the switch)
    return stick, hub, pin, sw.union(lever)


def checks(A, B, Ap, Bp):
    out = {}
    for n, w, wp in (("A", A, Ap), ("B", B, Bp)):
        s = w.val(); bb = wp.val().BoundingBox()
        flat, steep, _ = M.overhang(wp)
        out[n] = dict(valid=s.isValid(), solids=len(w.solids().vals()), vol=round(s.Volume()), print_bbox=(round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)),
                      flat_mm2=round(flat, 1), steep_mm2=round(steep, 1))
    stick, hub, pin, sw = context()
    def vol(a, b):
        i = a.intersect(b); return round(i.val().Volume(), 3) if i.vals() else 0.0
    out["interference_mm3"] = {}
    for dy in (-7.0, 0.0, 7.0):
        Bd = part_b(dy)
        out["interference_mm3"]["dy%+g" % dy] = dict(A_B=vol(A, Bd), B_hub=vol(Bd, hub), B_stick=vol(Bd, stick), A_hub=vol(A, hub), A_stick=vol(A, stick),
                                                      sw_hub=vol(sw.translate((0, dy, 0)), hub), B_pin=vol(Bd, pin))
    return out


# ---------------------------------------------------------------- renders
INK, CREAM = M.INK, M.CREAM
COL = {"A": "#2A8C82", "B": "#E2A23B", "stick": "#AEB6BD", "hub": "#8E6BBF", "pin": "#C0392B", "sw": "#3C3C3C"}


def tris(parts, tol=0.15, light=(0.45, -0.35, 0.82)):
    T, C = [], []
    L = np.array(light, float); L /= np.linalg.norm(L)
    for k, wp, alpha in parts:
        verts, faces = wp.val().tessellate(tol, 0.3)
        v = np.array([[q.x, q.y, q.z] for q in verts], float)
        t = v[np.asarray(faces, int)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        nd = np.clip((n / ln) @ L, 0, 1)
        rgb = np.array(matplotlib.colors.to_rgb(COL[k]))
        T.append(t); C.append(np.hstack([np.clip(rgb * (0.35 + 0.65 * nd)[:, None], 0, 1), np.full((len(t), 1), alpha)]))
    return np.vstack(T), np.vstack(C)


def scene(A, B):
    stick, hub, pin, sw = context()
    return [("stick", stick.intersect(box(-70, 70, -100, 0, 60, 110)), 0.35), ("hub", hub, 0.55), ("A", A, 1.0), ("B", B, 1.0), ("pin", pin, 1.0), ("sw", sw, 0.9)]


def render_iso(A, B, path):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    t, c = tris(scene(A, B))
    fig = plt.figure(figsize=(10.5, 8.5), facecolor=CREAM); ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-60, 60); ax.set_ylim(-100, 20); ax.set_zlim(60, 130); ax.set_box_aspect((120, 120, 70)); ax.view_init(elev=24, azim=-58)
    ax.set_facecolor(CREAM); ax.tick_params(labelsize=6)
    fig.suptitle("Homing-switch bracket on the front cross stick, trigger screw in the 120T hub  (grey: 2020 stick, purple: hub, red: M3 trigger screw, dark: switch ghost)",
                 color=INK, fontsize=9.5, x=0.03, ha="left", y=0.96)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.93); fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def _dim(ax, p0, p1, txt, off=(0, 0), fs=8):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="<->", mutation_scale=8, color=INK, lw=0.7))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha="center", va="center", fontsize=fs, color=INK, bbox=dict(fc="white", ec="none", pad=1))


def render_front(A, B, path):
    """from the front (-y looking +y): x right, z up"""
    t, c = tris(scene(A, B), 0.12, (0.2, -0.6, 0.7))
    pts = t[:, :, [0, 2]]; order = np.argsort(-t[:, :, 1].mean(axis=1))      # far (large y) first
    fig, ax = plt.subplots(figsize=(10.5, 6), facecolor=CREAM); ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    _dim(ax, (-22, 68), (22, 68), "A: 44 wide, M5 / T-nut screws 20 apart", (0, -3))
    _dim(ax, (-B_X, 105), (B_X, 105), "B carrier 35.4 wide, z 80-102", (0, 3))
    ax.text(0, 57, "front view (from the cup side).  Trigger screw: M3x16 up into the hub underside at r33.5, 8 mm in / 8 mm out", ha="center", fontsize=8, color="#444")
    ax.set_aspect("equal"); ax.set_xlim(-62, 62); ax.set_ylim(54, 128); ax.axis("off")
    ax.set_title("Homing-switch bracket  -  front view", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_side(A, B, path):
    """from +x: y right, z up (the stick on the left, the hub on the right)"""
    sc = scene(A, B)
    sc[0] = ("stick", sc[0][1], 0.35)
    t, c = tris(sc, 0.12, (0.8, 0.2, 0.6))
    pts = t[:, :, [1, 2]]; order = np.argsort(t[:, :, 0].mean(axis=1))
    fig, ax = plt.subplots(figsize=(11, 6.2), facecolor=CREAM); ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.axvline(0, color=INK, lw=0.5, ls="-."); ax.text(0.8, 66, "hub axis y = 0", fontsize=7, color=INK)
    _dim(ax, (PIN_Y - 0.0, 108), (0, 108), "pin radius 33.5", (0, 2.5))
    _dim(ax, (-50 - 7, 63), (-50 + 7, 63), "radial slot travel 14 (M4)", (0, -2.5))
    _dim(ax, (-91, 106), (-71, 106), "2020 stick", (0, 2.5))
    ax.text(-90, 71, "arm: 6 thick + side ribs to z 88", fontsize=8, color=INK)
    ax.text(-68, 112.5, "belt z 105-111, hub bottom flange z 103", fontsize=7.5, color="#444")
    ax.set_aspect("equal"); ax.set_xlim(-95, 45); ax.set_ylim(60, 118); ax.axis("off")
    ax.set_title("Homing-switch bracket  -  side view (from +x)", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def main():
    A, B = part_a(), part_b()
    Ap, Bp = to_print_a(A), to_print_b(B)
    r = checks(A, B, Ap, Bp)
    asm = A.union(B)
    for nm, w in (("A_rail_arm", Ap), ("B_carrier", Bp)):
        cq.exporters.export(w, str(STEP / ("%s_%s.step" % (NAME, nm))))
        cq.exporters.export(w, str(STL / ("%s_%s.stl" % (NAME, nm))), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(cq.Workplane("XY").add(A.val()).add(B.val()), str(STEP / (NAME + "_assembly.step")))
    render_iso(A, B, REN / (NAME + "_iso.png")); render_front(A, B, REN / (NAME + "_front.png")); render_side(A, B, REN / (NAME + "_side.png"))
    (HERE / ("run_%s.log" % NAME)).write_text(str(r) + "\n")
    print(r)


if __name__ == "__main__":
    main()
