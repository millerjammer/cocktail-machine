"""Pour head (8 SS outlet tubes) for the 2020 bridge bar.  Jim t299u: 4 x 6 mm OD + 4 x 4 mm OD stainless tubes, straight and vertical,
silicone tubing over the tops (10 mm / 6 mm OD), mounts to a 2020 bar with T-nuts, 96 mm out.
Run:  /workspace/cqenv/bin/python pour_head.py     (writes step/pour_head.step, stl/pour_head.stl, renders/pour_head_*.png, run_pour_head.log)

Coordinates = print orientation = mounted orientation:
  x along the 2020 bar (slot runs along x), y out of the bar face (bar face is the plane y = 0), z up (bed at z = 0).
  The part is mounted on the FRONT vertical face of a HORIZONTAL 2020 bar, like the dispense bridge (the bar face is 20 mm tall: z 0..20).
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
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch

STEP = HERE / "step"; STEP.mkdir(exist_ok=True)
STL = HERE / "stl"; STL.mkdir(exist_ok=True)
REN = HERE / "renders"; REN.mkdir(exist_ok=True)

# ---------------------------------------------------------------- parameters (mm)
REACH = 96.0                    # bar face (y = 0) to the centre of the tube cluster (y = 96)
PLATE_W, PLATE_T, PLATE_H = 48.0, 8.0, 20.0      # x -24..24, y 0..8, z 0..20 (20 = 2020 face height, seats flat)
SCREW_X = (-16.0, 16.0)         # two M5 screws on the slot centreline (z = 10), 32 mm apart
SLOT_Z = PLATE_H / 2.0
M5_CLR = 5.5                    # standing rule, M5 clearance
KEY_W, KEY_D, KEY_X = 5.6, 1.2, 10.0            # tongue for the 6 mm slot: 5.6 wide, 1.2 deep (lip is 1.8), x -10..10 between the screws
HEAD_Z = 18.0                   # head / arm height (vertical hole length 18 >= 15)
HEAD_R = 21.0                   # head disc radius (dia 42)
RING_R = 13.5                   # outlet ring radius: alternating big / small, 45 deg apart
BIG_D, SMALL_D = 6.1, 4.1       # holes for 6.0 and 4.0 mm SS tubes (printed vertical: snug press / slip)
BIG_ANG = (45.0, 135.0, 225.0, 315.0)          # 6 mm tubes (10 mm tubing)
SMALL_ANG = (0.0, 90.0, 180.0, 270.0)          # 4 mm tubes (6 mm tubing); 270 deg faces the arm (-y)
SET_D = 2.9                     # M3 self-tap (set screw) hole, standing rule
SET_Z = 9.0
ARM_W = 20.0
ARM_Y0 = PLATE_T
FLARE_L = 30.0                  # webs: arm widens from 20 to the plate width over 30 mm (the stiffening gusset)
CH_TOP, CH_BOT = 0.8, 0.4       # head chamfers (bottom one beats elephant foot)
HOLE_CH = 0.5                   # 45 deg lead-in on top, elephant-foot relief at the bed side
CY = REACH


def part():
    # plate + flared arm (flat on the bed, no overhang) + head disc
    plate = box(-PLATE_W / 2, PLATE_W / 2, 0.0, PLATE_T, 0.0, PLATE_H)
    flare = (cq.Workplane("XY").polyline([(-PLATE_W / 2, PLATE_T - 0.1), (PLATE_W / 2, PLATE_T - 0.1),
                                          (ARM_W / 2, PLATE_T + FLARE_L), (-ARM_W / 2, PLATE_T + FLARE_L)]).close().extrude(HEAD_Z))
    arm = box(-ARM_W / 2, ARM_W / 2, PLATE_T + FLARE_L - 0.1, CY, 0.0, HEAD_Z)
    head = cyl(2 * HEAD_R, 0.0, HEAD_Z, 0.0, CY)
    head = head.faces(">Z").edges().chamfer(CH_TOP).faces("<Z").edges().chamfer(CH_BOT)
    p = plate.union(flare).union(arm).union(head)
    # alignment tongue for the 6 mm slot (45 deg lower flank is not possible: it must stay <= slot opening)
    p = p.union(box(-KEY_X, KEY_X, -KEY_D, 0.1, SLOT_Z - KEY_W / 2, SLOT_Z + KEY_W / 2))
    # M5 clearance holes (horizontal, round)
    for x in SCREW_X:
        p = p.cut(hcyl_y(M5_CLR, -KEY_D - 1, PLATE_T + 1, x, SLOT_Z))
    # tube holes (vertical) with lead-in chamfers
    tubes = [(a, BIG_D) for a in BIG_ANG] + [(a, SMALL_D) for a in SMALL_ANG]
    for a, d in tubes:
        x, y = M.polar(RING_R, a); y += CY
        p = p.cut(cyl(d, -1.0, HEAD_Z + 1.0, x, y))
        top = cq.Solid.makeCone(d / 2, d / 2 + HOLE_CH + 0.5, HOLE_CH + 0.5, cq.Vector(x, y, HEAD_Z - HOLE_CH), cq.Vector(0, 0, 1))
        bot = cq.Solid.makeCone(d / 2 + HOLE_CH + 0.5, d / 2, HOLE_CH + 0.5, cq.Vector(x, y, -0.5), cq.Vector(0, 0, 1))
        p = p.cut(cq.Workplane("XY").add(top)).cut(cq.Workplane("XY").add(bot))
        # M3 set-screw hole, radial, horizontal, round (skipped for the tube that faces the arm)
        if abs(a - 270.0) > 1e-6:
            L = HEAD_R + 2.0 - RING_R
            s = cq.Workplane("YZ").circle(SET_D / 2).extrude(L).translate((RING_R, 0, SET_Z))
            s = s.rotate((0, 0, 0), (0, 0, 1), a).translate((0, CY, 0))
            p = p.cut(s)
    return p


def checks(p):
    s = p.val()
    bb = s.BoundingBox()
    flat, steep, _ = M.overhang(p)
    gaps = []
    pts = [(M.polar(RING_R, a), BIG_D, 10.0) for a in BIG_ANG] + [(M.polar(RING_R, a), SMALL_D, 6.0) for a in SMALL_ANG]
    worst = 1e9
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            (x1, y1), _, o1 = pts[i]; (x2, y2), _, o2 = pts[j]
            worst = min(worst, math.hypot(x1 - x2, y1 - y2) - (o1 + o2) / 2)
    return dict(valid=s.isValid(), solids=len(p.solids().vals()), volume=s.Volume(), bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax),
                flat_ceiling_mm2=flat, steep_mm2=steep, min_tubing_gap=worst)


# ---------------------------------------------------------------- renders
INK, CREAM = M.INK, M.CREAM
PCOL = "#2A8C82"


def tris(p, tol=0.25):
    verts, faces = p.val().tessellate(tol, 0.2)
    v = np.array([[q.x, q.y, q.z] for q in verts], float)
    t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    light = np.array([0.45, -0.35, 0.82]); light /= np.linalg.norm(light)
    nd = np.clip((n / ln) @ light, 0, 1)
    rgb = np.array(matplotlib.colors.to_rgb(PCOL))
    return t, np.clip(rgb * (0.30 + 0.70 * nd)[:, None], 0, 1)


def render_iso(p, path):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    t, c = tris(p, 0.08)
    fig = plt.figure(figsize=(10, 8), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    # the bar (context): 2020 along x, face at y = 0
    bar = np.array([[-45, -20, 0], [45, -20, 0], [45, 0, 0], [-45, 0, 0], [-45, -20, 20], [45, -20, 20], [45, 0, 20], [-45, 0, 20]], float)
    fc = [[0, 1, 5, 4], [3, 2, 6, 7], [0, 3, 7, 4], [1, 2, 6, 5], [4, 5, 6, 7], [0, 1, 2, 3]]
    ax.add_collection3d(Poly3DCollection([bar[f] for f in fc], facecolors=(0.62, 0.65, 0.68, 0.55), edgecolors=(0.4, 0.4, 0.4, 0.5), linewidths=0.4))
    ax.set_xlim(-50, 50); ax.set_ylim(-20, 120); ax.set_zlim(0, 40)
    ax.set_box_aspect((100, 140, 40)); ax.view_init(elev=32, azim=58)
    ax.set_facecolor(CREAM)
    ax.tick_params(labelsize=6)
    fig.suptitle("Pour head  -  4 x 6 mm + 4 x 4 mm SS tubes, 96 mm reach  (grey: the 2020 bar it bolts to)", color=INK, fontsize=12, x=0.04, ha="left", y=0.95)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.92)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def render_top(p, path):
    t, c = tris(p, 0.05)
    pts = t[:, :, :2]; order = np.argsort(t[:, :, 2].mean(axis=1))
    fig, ax = plt.subplots(figsize=(10, 11.5), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_patch(Rectangle((-45, -20), 90, 20, fc="#C9CED2", ec="#7A828A", lw=0.8))
    ax.text(-43, -16, "2020 bar (slot runs along x, face at y = 0)", fontsize=8, color=INK, va="center")
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    for a in BIG_ANG:
        x, y = M.polar(RING_R, a); y += CY
        ax.add_patch(Circle((x, y), 5.0, fc="none", ec="#C0392B", lw=1.0, ls="--"))
        ax.add_patch(Circle((x, y), BIG_D / 2, fc="white", ec=INK, lw=0.7))
    for a in SMALL_ANG:
        x, y = M.polar(RING_R, a); y += CY
        ax.add_patch(Circle((x, y), 3.0, fc="none", ec="#2E6DB4", lw=1.0, ls="--"))
        ax.add_patch(Circle((x, y), SMALL_D / 2, fc="white", ec=INK, lw=0.7))
    ax.add_patch(Circle((0, CY), RING_R, fc="none", ec="#888", lw=0.6, ls=":"))
    ax.plot([0], [CY], "+", color=INK, ms=10)
    ink = dict(color=INK, fontsize=8.5)
    def dim(p0, p1, txt, off=(0, 0), ha="center"):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="<->", mutation_scale=9, color=INK, lw=0.8))
        ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha=ha, va="center", bbox=dict(fc="white", ec="none", pad=1.2), **ink)
    dim((-34, 0), (-34, CY), "96.0 reach\n(bar face to cluster centre)", off=(0, 0))
    ax.plot([-36, 36], [0, 0], color=INK, lw=0.6, ls="-.")
    ax.plot([-36, 0], [CY, CY], color=INK, lw=0.5, ls="-.")
    dim((-HEAD_R, CY + 46), (HEAD_R, CY + 46), "head Ø42", off=(0, 3))
    dim((-24, 20), (24, 20), "plate 48 x 8 thick x 20 tall", off=(0, 3))
    dim((-ARM_W / 2, 50), (ARM_W / 2, 50), "arm 20 x 18 tall", off=(0, 3))
    dim((-34, CY - 0), (-34, CY - 0), "")
    dim((-16, -4), (16, -4), "M5 Ø5.5 holes, 32 apart (z 10)", off=(0, -3.5))
    ax.text(0, -28, "2 x M5x16 + washer into 2 T-nuts;  tongue 5.6 x 1.2 in the 6 mm slot (x -10..10)", ha="center", **ink)
    for x in SCREW_X:
        ax.add_patch(Circle((x, 4.0 + 0.0), 0.01))
    for a in BIG_ANG:
        x, y = M.polar(RING_R, a); y += CY
        ax.annotate("Ø6.1\n(6 mm tube,\n10 mm tubing)", (x, y), xytext=(x + (14 if x > 0 else -14), y + (10 if y > CY else -12)), ha="center", fontsize=7.5, color="#C0392B",
                    arrowprops=dict(arrowstyle="-", color="#C0392B", lw=0.6))
    for a in SMALL_ANG:
        x, y = M.polar(RING_R, a); y += CY
        dx, dy = {0: (27, 0), 90: (0, 22), 180: (-27, 0), 270: (30, -20)}[int(a)]
        ax.annotate("Ø4.1\n(4 mm tube,\n6 mm tubing)", (x, y), xytext=(x + dx, y + dy), ha="center", fontsize=7.5, color="#2E6DB4",
                    arrowprops=dict(arrowstyle="-", color="#2E6DB4", lw=0.6))
    ax.text(0, -34, "dashed circles = tubing OD above the head (Ø10 red, Ø6 blue);  M3 self-tap set-screw holes (Ø2.9, z 9) radial on 7 of 8", ha="center", fontsize=7.5, color="#555")
    ax.set_aspect("equal"); ax.set_xlim(-50, 50); ax.set_ylim(-38, CY + 54); ax.axis("off")
    ax.set_title("Pour head  -  top view (print orientation: flat on the bed, z up)", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def main():
    p = part()
    r = checks(p)
    cq.exporters.export(p, str(STEP / "pour_head.step"))
    cq.exporters.export(p, str(STL / "pour_head.stl"), tolerance=0.02, angularTolerance=0.1)
    render_iso(p, REN / "pour_head_iso.png")
    render_top(p, REN / "pour_head_top.png")
    lines = ["pour_head: " + str(r)]
    (HERE / "run_pour_head.log").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
