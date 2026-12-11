"""v2.5 concept B refined: simple flat turntable, no vertical motion.

Block-level model (not final STEP). Reuses the COC-20 bottom H-ring from
cad/v24_2020 (2 x 400 X rails at y=+-190, 2 x 360 Y rails at x=+-190, rail
z 0-20) with four 80 mm ALUMINIUM risers at the corners (z 20-100).
Run: /tmp/cqenv/bin/python model.py  ->  renders/*.png + checks printed
"""
from __future__ import annotations
import math, itertools, sys
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib.patches import Patch, Polygon as MPoly
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"; RENDERS.mkdir(exist_ok=True)
CREAM = "#F6F3EC"; INK = "#1C2428"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")

# --- colours / legend ------------------------------------------------------
C = {
    "reuse": "#8F979E",       # reused 2020 (frame as built, COC-20)
    "new2020": "#D9A441",     # new 400 mm sticks
    "print_fixed": "#1B8A8C", "print_move": "#C47A12",
    "bearing": "#2F3A44", "cell": "#C9A227", "motor": "#3A3330",
    "pump": "#B5473A", "bottle": "#7FA36B", "glass": "#A9D3E6",
    "optional": "#B9B2D6", "tube": "#4C7FA8",
}
LABEL = {
    "reuse": "reused: H-ring rails + 80 mm risers", "new2020": "new 400 mm 2020 (uncut)",
    "print_fixed": "printed, fixed", "print_move": "printed, turns",
    "bearing": "TamBee bearing (owned)", "cell": "load cells (owned) + 4 mm spacers",
    "motor": "NEMA17", "pump": "peristaltic pumps", "bottle": "bottles (upright)",
    "glass": "glasses", "optional": "optional front bar + display", "tube": "tubing",
}

# --- helpers ---------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").center(x, y).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))

def ring(od, idd, z0, z1, x=0.0, y=0.0):
    return cyl(od, z0, z1, x, y).cut(cyl(idd, z0 - 1, z1 + 1, x, y))

def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

def hcyl_y(d, y0, y1, x, z):     # cylinder along Y
    return (cq.Workplane("XZ").center(x, z).circle(d / 2).extrude(-(y1 - y0))
            .translate((0, y0, 0)))

# --- levels (mm, z=0 is the table / bottom of the rails) --------------------
Z_SHELF0, Z_SHELF1 = 25.0, 30.0          # cell-mount shelf
Z_SP_F1 = 34.0                           # fixed-end spacer top
Z_CELL0, Z_CELL1 = 34.0, 46.7            # 12.7 cell
Z_SP_L1 = 50.7                           # loaded-end spacer top = plate bottom
PLATE_T = 12.0
Z_PL0, Z_PL1 = 50.7, 62.7
Z_BR0, Z_BR1 = 62.7, 72.7                # bearing
SPACER_T = 1.2
Z_DISC0 = Z_BR1 + SPACER_T               # 73.9
DISC_T = 12.0
Z_DISC1 = Z_DISC0 + DISC_T               # 85.9
POCKET_D, POCKET_DEPTH = 88.0, 4.0
POCKET_R = 97.0
DISC_D = 288.0
Z_GLASS0 = Z_DISC1 - POCKET_DEPTH        # 81.9
POCKET_ANG = (90.0, 0.0, -90.0, 180.0)   # 90 = back = pour, -90 = front = load/serve
CELL_X = 130.0
CELL_L = 75.0
LOAD_Y = 105.5                           # loaded hole-pair centre
FIX_Y = 159.5                            # fixed hole-pair centre
HALF = 5.0

# --- frame (reused) --------------------------------------------------------
def frame_parts(p):
    for sy in (-1, 1):
        p.append(("reuse", "rail_X%+d" % sy, box(-200, 200, sy * 190 - 10, sy * 190 + 10, 0, 20)))
    for sx in (-1, 1):
        p.append(("reuse", "rail_Y%+d" % sx, box(sx * 190 - 10, sx * 190 + 10, -180, 180, 0, 20)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(("reuse", "riser_%+d%+d" % (sx, sy),
                      box(sx * 190 - 10, sx * 190 + 10, sy * 190 - 10, sy * 190 + 10, 20, 100)))

# --- printed: cell mount (NE; mirrored for the other three, part is symmetric
#     about the cell axis so all four are the SAME part) ----------------------
def cell_mount_ne():
    x = CELL_X
    ear = box(x - 14, x + 14, 172, 180, 6, 30)
    shelf = box(x - 10, x + 10, 78, 180, Z_SHELF0, Z_SHELF1)
    rib = lambda xa: (cq.Workplane("YZ").polyline([(172, 6), (172, 25), (112, 25)]).close()
                      .extrude(5).translate((xa, 0, 0)))
    body = ear.union(shelf).union(rib(x - 10)).union(rib(x + 5))
    for fy in (FIX_Y - HALF, FIX_Y + HALF):                 # fixed-end screws from below
        body = body.cut(cyl(4.5, Z_SHELF0 - 1, Z_SHELF1 + 1, x, fy))
        body = body.cut(cyl(8.4, Z_SHELF0 - 1, Z_SHELF0 + 3, x, fy))
    for ex in (x - 9, x + 9):                               # M5 into the rail slot
        body = body.cut(hcyl_y(5.5, 170, 182, ex, 10.0))
    return body

def mount_at(sx, sy):
    m = cell_mount_ne()
    if sx < 0:
        m = m.mirror("YZ")
    if sy < 0:
        m = m.mirror("XZ")
    return m

# --- printed: weighed plate (stool) ------------------------------------------
def cell_plate():
    plate = box(-140, 140, -118, 118, Z_PL0, Z_PL1)
    try:
        plate = plate.edges("|Z").fillet(10)
    except Exception:
        pass
    plate = plate.cut(cyl(115, Z_PL0 - 1, Z_PL1 + 1))
    plate = plate.union(box(-60, 60, -21, 21, Z_PL0, Z_PL1 - 1.0))   # motor bridge, 1 mm below the lip so the turning inner ring clears it
    plate = plate.cut(cyl(22.5, Z_PL0 - 1, Z_PL1 + 1))           # NEMA17 boss
    for sx, sy in itertools.product((-1, 1), (-1, 1)):            # NEMA17 31 mm square, M3 from above
        plate = plate.cut(cyl(3.4, Z_PL0 - 1, Z_PL1 + 1, sx * 15.5, sy * 15.5))
        plate = plate.cut(cyl(6.4, Z_PL1 - 4, Z_PL1 + 1, sx * 15.5, sy * 15.5))
    for a in (45, 135, 225, 315):                                 # bearing outer ring, M4 tap from above
        x, y = polar(63.5, a)
        plate = plate.cut(cyl(3.9, Z_PL1 - 10.5, Z_PL1 + 1, x, y))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):            # overload stops: 4 posts hang 0.5 mm over the mount shelves
        plate = plate.union(cyl(10, Z_SHELF1 + 0.5, Z_PL0 + 0.5, sx * CELL_X, sy * 85.0))
    for sx, sy in itertools.product((-1, 1), (-1, 1)):            # loaded-end cell screws from above
        for dy in (-HALF, HALF):
            x, y = sx * CELL_X, sy * (LOAD_Y + dy)
            plate = plate.cut(cyl(4.5, Z_PL0 - 1, Z_PL1 + 1, x, y))
            plate = plate.cut(cyl(8.4, Z_PL1 - 3, Z_PL1 + 1, x, y))
    return plate

# --- printed: turntable disc --------------------------------------------------
def disc():
    d = cyl(DISC_D, Z_DISC0, Z_DISC1)
    for a in POCKET_ANG:
        x, y = polar(POCKET_R, a)
        d = d.cut(cyl(POCKET_D, Z_DISC1 - POCKET_DEPTH, Z_DISC1 + 1, x, y))
    for a in (45, 135, 225, 315):                                 # bearing inner ring, M4 tap from below
        x, y = polar(50.0, a)
        d = d.cut(cyl(3.9, Z_DISC0 - 1, Z_DISC0 + 10.5, x, y))
    d = d.cut(cyl(5.5, Z_DISC0 - 1, Z_DISC0 + 3))                 # shaft end relief
    for a in (0, 90, 180, 270):                                   # 4 x M3 to the shaft flange hub
        x, y = polar(8.0, a)
        d = d.cut(cyl(3.4, Z_DISC0 - 1, Z_DISC1 + 1, x, y))
        d = d.cut(cyl(6.4, Z_DISC1 - 3, Z_DISC1 + 1, x, y))
    return d

def bearing():
    return ring(140, 89, Z_BR0, Z_BR1)

def bearing_spacer():
    r = ring(112, 89, Z_BR1, Z_DISC0)
    for a in (45, 135, 225, 315):
        x, y = polar(50.0, a)
        r = r.cut(cyl(4.5, Z_BR1 - 1, Z_DISC0 + 1, x, y))
    return r

def glass(x, y, z0, h=140.0, d=80.0):
    return ring(d, d - 6, z0 + 4, z0 + h, x, y).union(cyl(d, z0, z0 + 4, x, y))

def bottle(x, y):
    return (cyl(80, 0, 205, x, y)
            .union(cq.Workplane("XY").center(x, y).circle(40).workplane(offset=35).circle(15)
                   .loft().translate((0, 0, 205)))
            .union(cyl(30, 240, 300, x, y)))

def nema(x, y, z_top_face, h=40.0):
    return (box(x - 21, x + 21, y - 21, y + 21, z_top_face - h, z_top_face)
            .union(cyl(5, z_top_face, z_top_face + 22, x, y)))

# --- printed: nozzle arm (hangs on the mast's front slot) ----------------------
MAST_Y0, MAST_Y1 = 200.0, 220.0
Z_ARM0 = 231.0
def nozzle_arm():
    ear = box(-14, 14, MAST_Y0 - 8, MAST_Y0, Z_ARM0, Z_ARM0 + 40)
    bar = box(-14, 14, 79, MAST_Y0 - 8, Z_ARM0, Z_ARM0 + 16)
    blk = box(-22, 22, 79, 115, Z_ARM0, Z_ARM0 + 16)
    a = ear.union(bar).union(blk)
    for i in range(2):                                           # 8 tube holes, 2 x 4 grid at the pour spot
        for j in range(4):
            a = a.cut(cyl(6.3, Z_ARM0 - 1, Z_ARM0 + 17, -4.5 + 9 * i, 97 + (-13.5 + 9 * j)))
    for ez in (Z_ARM0 + 10, Z_ARM0 + 30):                         # 2 x M5 into mast T-nuts
        a = a.cut(hcyl_y(5.5, MAST_Y0 - 10, MAST_Y0 + 1, 0, ez))
    return a

def pump_strip(sx):
    return box(sx * 15 if sx > 0 else -195, 195 if sx > 0 else -15, 200, 206, 92, 128)

# --- full machine ----------------------------------------------------------------
def build(show_optional=True):
    p = []     # (kind, name, solid)
    frame_parts(p)
    # rear beam on the two back risers (uncut 400)
    p.append(("new2020", "rear_beam", box(-200, 200, 180, 200, 100, 120)))
    p.append(("new2020", "mast", box(-10, 10, MAST_Y0, MAST_Y1, 0, 400)))
    if show_optional:
        p.append(("optional", "front_bar", box(-200, 200, -200, -180, 100, 120)))
        p.append(("optional", "display", box(-60, 60, -214, -200, 96, 126)))
    # four cells + spacers + mounts
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        n = "%+d%+d" % (sx, sy)
        p.append(("print_fixed", "cell_mount_" + n, mount_at(sx, sy)))
        cx = sx * CELL_X
        y0, y1 = (95.0, 170.0) if sy > 0 else (-170.0, -95.0)
        p.append(("cell", "cell_" + n, box(cx - 6.35, cx + 6.35, y0, y1, Z_CELL0, Z_CELL1)))
        fy = sy * FIX_Y; ly = sy * LOAD_Y
        p.append(("cell", "spacer_fixed_" + n, box(cx - 6.35, cx + 6.35, fy - 12, fy + 12, Z_SHELF1, Z_SP_F1)))
        p.append(("cell", "spacer_loaded_" + n, box(cx - 6.35, cx + 6.35, ly - 12, ly + 12, Z_CELL1, Z_SP_L1)))
    p.append(("print_fixed", "cell_plate", cell_plate()))
    mot = nema(0, 0, Z_PL0)
    p.append(("motor", "nema17", mot))
    p.append(("bearing", "bearing", bearing()))
    p.append(("print_move", "bearing_spacer", bearing_spacer()))
    p.append(("print_move", "turntable_disc", disc()))
    for a in POCKET_ANG:
        x, y = polar(POCKET_R, a)
        p.append(("glass", "glass_%d" % a, glass(x, y, Z_GLASS0)))
    p.append(("new2020", "dummy", box(0, 0.001, 0, 0.001, 0, 0.001))) if False else None
    # nozzle, pumps, bottles
    p.append(("print_fixed", "nozzle_arm", nozzle_arm()))
    for sx in (-1, 1):
        p.append(("print_fixed", "pump_strip_%+d" % sx, pump_strip(sx)))
        for k in range(4):
            xc = sx * (35 + 45 * k)
            p.append(("pump", "pump_%+d_%d" % (sx, k), box(xc - 20, xc + 20, 206, 262, 92, 128)))
    for row, yb in enumerate((315.0, 405.0)):
        for k, xb in enumerate((-150.0, -50.0, 50.0, 150.0)):
            p.append(("bottle", "bottle_%d_%d" % (row, k), bottle(xb, yb)))
    # tubes: pump -> arm (a few straight runs for the picture only)
    return [t for t in p if t is not None]

# --- checks ------------------------------------------------------------------------
def pair_check(parts):
    bad = []
    bbs = {n: s.val().BoundingBox() for _, n, s in parts}
    for k, n, s in parts:
        assert s.val().isValid(), n
    for (k1, n1, s1), (k2, n2, s2) in itertools.combinations(parts, 2):
        a, b = bbs[n1], bbs[n2]
        if (a.xmax <= b.xmin or b.xmax <= a.xmin or a.ymax <= b.ymin or b.ymax <= a.ymin
                or a.zmax <= b.zmin or b.zmax <= a.zmin):
            continue
        try:
            v = s1.intersect(s2).val().Volume()
        except Exception:
            v = 0.0
        if v > 0.05:
            bad.append((n1, n2, round(v, 2)))
    return bad

def overhang(wp, rot=None, tol=0.5):
    """mm2 of faces steeper than 45.5 deg overhang above the bed, split into
    round-hole/pocket roofs (nz ~ -1, flat ceilings) and everything else."""
    s = wp
    if rot:
        s = s.rotate((0, 0, 0), rot[0], rot[1])
    bb = s.val().BoundingBox()
    s = s.translate((0, 0, -bb.zmin))
    verts, faces = s.val().tessellate(tol)
    v = np.array([[p.x, p.y, p.z] for p in verts], float)
    t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1
    nz = n[:, 2] / ln; area = 0.5 * np.linalg.norm(n, axis=1); zc = t[:, :, 2].mean(axis=1)
    flat = (nz < -0.98) & (zc > 0.6)
    steep = (nz < -0.7071) & (nz >= -0.98) & (zc > 0.6)
    return float(area[flat].sum()), float(area[steep].sum()), s.val().BoundingBox()

# --- rendering -----------------------------------------------------------------------
def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass

def tris_of(parts, tol=1.4):
    T, Cc, K = [], [], []
    light = np.array([0.45, -0.35, 0.82]); light /= np.linalg.norm(light)
    for kind, name, wp in parts:
        verts, faces = wp.val().tessellate(tol, min(0.6, 0.4 * tol))
        v = np.array([[p.x, p.y, p.z] for p in verts], float)
        t = v[np.asarray(faces, int)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        nd = np.clip((n / ln) @ light, 0, 1)
        rgb = np.array(mcolors.to_rgb(C[kind]))
        col = np.clip(rgb * (0.30 + 0.70 * nd)[:, None], 0, 1)
        a = 0.40 if kind == "glass" else 1.0
        T.append(t); Cc.append(np.hstack([col, np.full((len(col), 1), a)]))
    return np.vstack(T), np.vstack(Cc)

def render_iso(parts, path):
    t, c = tris_of(parts)
    fig = plt.figure(figsize=(11.5, 10.5), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-260, 260); ax.set_ylim(-240, 440); ax.set_zlim(0, 460)
    ax.set_box_aspect((520, 680, 460)); ax.view_init(elev=24, azim=-52)
    ax.set_facecolor(CREAM)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor((0.96, 0.95, 0.93, 1)); pane.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.tick_params(labelsize=6)
    fig.suptitle("v2.5 concept B, refined  ·  simple flat turntable, nothing moves up or down",
                 color=INK, fontsize=14, x=0.04, ha="left", y=0.975)
    fig.text(0.04, 0.935, "Front (guest) side is at the bottom-left of the picture. The turntable carries 4 glasses; the back glass sits under the\nfixed pour nozzle. Bottles stand upright behind; 8 pumps on the rear beam feed the nozzle.",
             color=INK, fontsize=9.2, va="top", linespacing=1.4)
    kinds = {k for k, _, _ in parts}
    fig.legend(handles=[Patch(facecolor=C[k], label=LABEL[k]) for k in C if k in kinds],
               loc="lower left", frameon=False, fontsize=8, ncol=2, labelcolor=INK)
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.10, top=0.88)
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig)

def render_2d(parts, path, view="top"):
    """Orthographic painter. top: x right, y up. front: x right, z up."""
    t, c = tris_of(parts, 1.0)
    if view == "top":
        pts = t[:, :, :2]; depth = t[:, :, 2].mean(axis=1)
    else:
        pts = t[:, :, [0, 2]]; depth = -t[:, :, 1].mean(axis=1)   # looking toward +y from the front
    order = np.argsort(depth)
    fig, ax = plt.subplots(figsize=(10.5, 11.0) if view == "top" else (11.5, 6.8), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.set_aspect("equal"); ax.axis("off")
    if view == "top":
        ax.set_xlim(-265, 265); ax.set_ylim(-250, 470)
        # annotations
        def lab(x, y, s, **k):
            ax.text(x, y, s, fontsize=8.5, color=INK, ha=k.get("ha", "center"), va="center",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.9))
        lab(0, -108, "FRONT glass\nload / serve / ice by hand")
        lab(0, 108 + 0, "BACK glass\nPOUR (fixed nozzle above)")
        lab(0, 0, "NEMA17\nunder here")
        ax.text(0, 452, "bottles stand upright behind the machine (8 shown)", ha="center", fontsize=9, color=INK)
        ax.set_title("v2.5 concept B, refined  ·  top view  (turntable Ø288, 4 glass pockets at 90°)",
                     color=INK, fontsize=12, loc="left")
    else:
        ax.set_xlim(-245, 245); ax.set_ylim(-60, 440)
        ax.set_title("v2.5 concept B, refined  ·  front elevation", color=INK, fontsize=12, loc="left")
        for z, s in ((Z_DISC1, "turntable top z 86"), (Z_PL1, "weighed plate z 51–63"), (Z_SHELF1, "cell shelf z 25–30"),
                     (222, "glass rim z ≈ 222 (140 mm glass)"), (231, "nozzle arm z 231")):
            ax.plot([-245, -215], [z, z], color=INK, lw=0.8)
            ax.text(-212, z, s, fontsize=7.5, color=INK, va="center")
    kinds = {k for k, _, _ in parts}
    ax.legend(handles=[Patch(facecolor=C[k], label=LABEL[k]) for k in C if k in kinds],
              loc="lower center", bbox_to_anchor=(0.5, -0.04), ncol=3, frameon=False, fontsize=7.5)
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)

def main():
    _setup_font()
    parts = build()
    bad = pair_check(parts)
    print("solids:", len(parts), " overlaps:", bad if bad else "none")
    # print checks
    P = {n: s for _, n, s in parts}
    print("\nprint-orientation overhang (flat ceilings = round-hole / pocket roofs, steep = other):")
    # explicit calls (kept simple)
    for nm, wp, ax_rot in (("turntable_disc", P["turntable_disc"], None), ("cell_plate (top face on the bed)", P["cell_plate"], (1, 0, 0)),
                           ("bearing_spacer", P["bearing_spacer"], None),
                           ("cell_mount (flipped, shelf down)", P["cell_mount_+1+1"], (1, 0, 0)),
                           ("nozzle_arm", P["nozzle_arm"], None), ("pump_strip", P["pump_strip_+1"], None)):
        s = wp
        if ax_rot:
            s = s.rotate((0, 0, 0), ax_rot, 180)
        bb = s.val().BoundingBox()
        s = s.translate((0, 0, -bb.zmin))
        fl, st, bb = overhang(s)
        print(f"  {nm:34s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm   flat roofs {fl:7.1f} mm2   steep {st:5.1f} mm2")
    vis = [t for t in parts]
    render_iso(vis, RENDERS / "turntable_iso.png")
    render_2d(vis, RENDERS / "turntable_top.png", "top")
    render_2d([t for t in vis if t[0] not in ("bottle", "optional")], RENDERS / "turntable_front.png", "front")
    print("renders written")

if __name__ == "__main__":
    main()
