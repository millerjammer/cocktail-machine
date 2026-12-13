"""Pour head v3: screws go in from the FRONT.  Jim t318u: v1's flare covered the M5 holes so the heads could not be reached.
Run:  /workspace/cqenv/bin/python pour_head_v3.py   (writes step/pour_head_v3.step, stl/pour_head_v3.stl, renders/pour_head_v3_{iso,front,side}.png, run_pour_head_v3.log)

Coordinates = print orientation = mounted orientation:
  x along the 2020 bar (slot runs along x), y out of the bar's FRONT face (face plane y = 0, toward the cup side), z up (bed z = 0).
  The flange seats on the bar's front face (20 mm tall: z 0..20). Screws enter from +y (the front), horizontal, into T-nuts in the front slot.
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

STEP = HERE / "step"; STL = HERE / "stl"; REN = HERE / "renders"
for d in (STEP, STL, REN): d.mkdir(exist_ok=True)

# ---------------------------------------------------------------- parameters (mm)
REACH = 76.0                      # v3: 20 mm shorter than v2 (96) - Jim t325u
FL_W, FL_T, FL_H = 64.0, 8.0, 20.0          # flange x -32..32, y 0..8, z 0..20 (20 = bar face height)
SCREW_X = (-22.0, 22.0)           # 44 apart, outboard of the arm (|x| > 17 clear of the arm + webs)
SLOT_Z = FL_H / 2.0
M5_CLR = 5.5                      # clearance hole (standing rule)
CB_D, CB_DEPTH = 10.5, 3.5        # counterbore for an M5 button head (dia 9.5 x 2.75) - also clears a hex key
KEY_W, KEY_D, KEY_X = 5.6, 1.2, 16.0        # tongue for the 6 mm slot, x -16..16 (between the screws)
HEAD_Z, HEAD_R, RING_R = 18.0, 21.0, 13.5
BIG_D, SMALL_D = 6.1, 4.1
BIG_ANG = (45.0, 135.0, 225.0, 315.0)       # 6 mm tubes (10 mm tubing)
SMALL_ANG = (0.0, 90.0, 180.0, 270.0)       # 4 mm tubes (6 mm tubing); 270 faces the arm
SET_D, SET_Z = 2.9, 9.0                     # M3 self-tap set-screw holes
ARM_W = 20.0
WEB_HALF, WEB_L = 14.0, 20.0                # webs: +-14 at the flange narrowing to +-10 over 20 mm (stays inside |x| 17)
RIB_W, RIB_Z, RIB_L = 5.0, 34.0, 16.0       # centre rib: 5 wide, 45 deg gusset from the arm top (z 18) up to z 34 at the flange face
CH_TOP, CH_BOT, HOLE_CH = 0.8, 0.4, 0.5
CY = REACH


def part():
    flange = box(-FL_W / 2, FL_W / 2, 0.0, FL_T, 0.0, FL_H)
    web = (cq.Workplane("XY").polyline([(-WEB_HALF, FL_T - 0.1), (WEB_HALF, FL_T - 0.1), (ARM_W / 2, FL_T + WEB_L), (-ARM_W / 2, FL_T + WEB_L)]).close().extrude(HEAD_Z))
    arm = box(-ARM_W / 2, ARM_W / 2, FL_T + WEB_L - 0.1, CY, 0.0, HEAD_Z)
    # centre gusset: triangle in the y-z plane, hypotenuse rises toward the flange (faces up, no overhang)
    rib = (cq.Workplane("YZ").polyline([(FL_T - 0.1, HEAD_Z - 0.1), (FL_T - 0.1, RIB_Z), (FL_T + RIB_L + (RIB_Z - HEAD_Z - 16), HEAD_Z - 0.1)]).close()
           .extrude(RIB_W).translate((-RIB_W / 2, 0, 0)))
    head = cyl(2 * HEAD_R, 0.0, HEAD_Z, 0.0, CY)
    head = head.faces(">Z").edges().chamfer(CH_TOP).faces("<Z").edges().chamfer(CH_BOT)
    p = flange.union(web).union(arm).union(rib).union(head)
    p = p.union(box(-KEY_X, KEY_X, -KEY_D, 0.1, SLOT_Z - KEY_W / 2, SLOT_Z + KEY_W / 2))
    for x in SCREW_X:
        p = p.cut(hcyl_y(M5_CLR, -KEY_D - 1, FL_T + 1, x, SLOT_Z))
        p = p.cut(hcyl_y(CB_D, FL_T - CB_DEPTH, FL_T + 1, x, SLOT_Z))
    tubes = [(a, BIG_D) for a in BIG_ANG] + [(a, SMALL_D) for a in SMALL_ANG]
    for a, d in tubes:
        x, y = M.polar(RING_R, a); y += CY
        p = p.cut(cyl(d, -1.0, HEAD_Z + 1.0, x, y))
        top = cq.Solid.makeCone(d / 2, d / 2 + HOLE_CH + 0.5, HOLE_CH + 0.5, cq.Vector(x, y, HEAD_Z - HOLE_CH), cq.Vector(0, 0, 1))
        bot = cq.Solid.makeCone(d / 2 + HOLE_CH + 0.5, d / 2, HOLE_CH + 0.5, cq.Vector(x, y, -0.5), cq.Vector(0, 0, 1))
        p = p.cut(cq.Workplane("XY").add(top)).cut(cq.Workplane("XY").add(bot))
        if abs(a - 270.0) > 1e-6:
            L = HEAD_R + 2.0 - RING_R
            s = cq.Workplane("YZ").circle(SET_D / 2).extrude(L).translate((RING_R, 0, SET_Z))
            p = p.cut(s.rotate((0, 0, 0), (0, 0, 1), a).translate((0, CY, 0)))
    return p


def checks(p):
    s = p.val(); bb = s.BoundingBox()
    flat, steep, _ = M.overhang(p)
    pts = [(M.polar(RING_R, a), 10.0) for a in BIG_ANG] + [(M.polar(RING_R, a), 6.0) for a in SMALL_ANG]
    worst = min(math.hypot(pts[i][0][0] - pts[j][0][0], pts[i][0][1] - pts[j][0][1]) - (pts[i][1] + pts[j][1]) / 2
                for i in range(8) for j in range(i + 1, 8))
    # driver access: a dia-10 cylinder along each screw axis from the counterbore floor out to y = 80 (72 mm beyond the flange face; the head disc only reaches x 17 at y 84) must hit nothing
    blocked = []
    for x in SCREW_X:
        axis = hcyl_y(10.0, FL_T - 0.01, 80.0, x, SLOT_Z)
        blocked.append(p.intersect(axis).val().Volume() if p.intersect(axis).vals() else 0.0)
    return dict(valid=s.isValid(), solids=len(p.solids().vals()), volume=round(s.Volume()), bbox=tuple(round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)),
                flat_ceiling_mm2=round(flat, 1), steep_mm2=round(steep, 1), min_tubing_gap=round(worst, 2), driver_axis_blocked_mm3=[round(b, 3) for b in blocked])


# ---------------------------------------------------------------- renders
INK, CREAM, PCOL = M.INK, M.CREAM, "#2A8C82"


def tris(p, tol=0.1, light=(0.45, -0.35, 0.82)):
    verts, faces = p.val().tessellate(tol, 0.2)
    v = np.array([[q.x, q.y, q.z] for q in verts], float)
    t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    light = np.array(light, float); light /= np.linalg.norm(light)
    nd = np.clip((n / ln) @ light, 0, 1)
    return t, np.clip(np.array(matplotlib.colors.to_rgb(PCOL)) * (0.30 + 0.70 * nd)[:, None], 0, 1)


def render_iso(p, path):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    t, c = tris(p)
    fig = plt.figure(figsize=(10, 8), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    bar = np.array([[-50, -20, 0], [50, -20, 0], [50, 0, 0], [-50, 0, 0], [-50, -20, 20], [50, -20, 20], [50, 0, 20], [-50, 0, 20]], float)
    fc = [[0, 1, 5, 4], [3, 2, 6, 7], [0, 3, 7, 4], [1, 2, 6, 5], [4, 5, 6, 7], [0, 1, 2, 3]]
    ax.add_collection3d(Poly3DCollection([bar[f] for f in fc], facecolors=(0.62, 0.65, 0.68, 0.45), edgecolors=(0.4, 0.4, 0.4, 0.5), linewidths=0.4))
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    for x in SCREW_X:   # driver axes
        ax.plot([x, x], [FL_T, 70], [SLOT_Z, SLOT_Z], color="#C0392B", lw=1.2, ls="--")
    ax.set_xlim(-55, 55); ax.set_ylim(-20, 120); ax.set_zlim(0, 40)
    ax.set_box_aspect((110, 140, 40)); ax.view_init(elev=30, azim=62)
    ax.set_facecolor(CREAM); ax.tick_params(labelsize=6)
    fig.suptitle("Pour head v3  -  screws from the front (red dashes = driver axes, clear of the arm).  Grey: 2020 bar", color=INK, fontsize=11, x=0.04, ha="left", y=0.95)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.92)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)


def _dim(ax, p0, p1, txt, off=(0, 0)):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="<->", mutation_scale=9, color=INK, lw=0.8))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha="center", va="center", fontsize=8.5, color=INK, bbox=dict(fc="white", ec="none", pad=1.2))


def render_front(p, path):
    """looking at the part from the front (from +y toward the bar); x right, z up"""
    t, c = tris(p, 0.08, (0.3, 0.8, 0.6))
    pts = t[:, :, [0, 2]]; order = np.argsort(t[:, :, 1].mean(axis=1))
    fig, ax = plt.subplots(figsize=(10, 5.2), facecolor=CREAM); ax.set_facecolor(CREAM)
    ax.add_patch(Rectangle((-50, 0), 100, 20, fc="#C9CED2", ec="#7A828A", lw=0.8))
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    for x in SCREW_X:
        ax.add_patch(Circle((x, SLOT_Z), CB_D / 2, fc="none", ec=INK, lw=0.8))
        ax.add_patch(Circle((x, SLOT_Z), M5_CLR / 2, fc="white", ec=INK, lw=0.8))
        ax.add_patch(Circle((x, SLOT_Z), 5.0, fc="none", ec="#C0392B", lw=1.0, ls="--"))
    ax.plot([-KEY_X, KEY_X], [SLOT_Z - 6, SLOT_Z - 6], color=INK, lw=0)
    _dim(ax, (-22, 40), (22, 40), "2 x M5 screws, 44 apart (z 10)", (0, 2.5))
    _dim(ax, (-32, -4), (32, -4), "flange 64 x 20 x 8", (0, -2.5))
    ax.text(0, 48, "view from the front (cup side): red dashed = Ø10 driver / hex-key axes, nothing in the way;\ncounterbore Ø10.5 x 3.5 deep, Ø5.5 clearance hole;  arm 20 wide, tube head Ø42 behind", ha="center", fontsize=8, color="#444")
    ax.set_aspect("equal"); ax.set_xlim(-52, 52); ax.set_ylim(-9, 54); ax.axis("off")
    ax.set_title("Pour head v3  -  front view", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def render_side(p, path):
    """from the +x side: y right, z up"""
    t, c = tris(p, 0.08, (0.8, 0.2, 0.6))
    pts = t[:, :, [1, 2]]; order = np.argsort(t[:, :, 0].mean(axis=1))
    fig, ax = plt.subplots(figsize=(11, 4.6), facecolor=CREAM); ax.set_facecolor(CREAM)
    ax.add_patch(Rectangle((-20, 0), 20, 20, fc="#C9CED2", ec="#7A828A", lw=0.8))
    ax.text(-10, 10, "2020 bar", ha="center", va="center", fontsize=8, color=INK)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    for x in SCREW_X[1:]:
        ax.plot([FL_T, 70], [SLOT_Z, SLOT_Z], color="#C0392B", lw=1.2, ls="--")
    ax.text(40, 24, "M5 driver axis (screw enters from the front)", color="#C0392B", fontsize=8)
    ax.axvline(0, color=INK, lw=0.5, ls="-."); ax.axvline(CY, color=INK, lw=0.5, ls="-.")
    _dim(ax, (0, 40), (CY, 40), "%.1f reach (bar face to cluster axis)" % REACH, (0, 2.5))
    _dim(ax, (CY + 26, 0), (CY + 26, HEAD_Z), "18", (4, 0))
    ax.text(FL_T + 2, 31, "centre gusset (45°)", fontsize=8, color=INK)
    ax.text(-1, -6, "tongue 1.2 deep in the 6 mm slot", fontsize=8, color=INK, ha="right")
    ax.set_aspect("equal"); ax.set_xlim(-24, 132); ax.set_ylim(-9, 48); ax.axis("off")
    ax.set_title("Pour head v3  -  side view (print orientation, bed at z = 0)", color=INK, fontsize=12, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


def main():
    p = part(); r = checks(p)
    cq.exporters.export(p, str(STEP / "pour_head_v3.step"))
    cq.exporters.export(p, str(STL / "pour_head_v3.stl"), tolerance=0.02, angularTolerance=0.1)
    render_iso(p, REN / "pour_head_v3_iso.png"); render_front(p, REN / "pour_head_v3_front.png"); render_side(p, REN / "pour_head_v3_side.png")
    (HERE / "run_pour_head_v3.log").write_text("pour_head_v3: " + str(r) + "\n")
    print(r)


if __name__ == "__main__":
    main()
