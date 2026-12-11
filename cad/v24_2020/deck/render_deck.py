"""Renders for the v2.4 deck and drive."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon, FancyArrowPatch, Wedge, Arc
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parent / "carriage"))

import params as P
import dparams as D
import cparams as C
from profile import z_lane
from parts import (
    make_deck_quadrant, make_spider_yoke, make_stool,
    make_drive_hub, make_motor_mount, make_bearing, make_nema17,
    make_pulley_20t,
    place_deck_quadrants, place_spider_yokes, place_motor,
)
# carriage placement for the section
import importlib.util
spec = importlib.util.spec_from_file_location(
    "carriage_parts_mod", HERE.parent / "carriage" / "parts.py")
car = importlib.util.module_from_spec(spec)
spec.loader.exec_module(car)

RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)

CREAM = "#F6F3EC"
INK = "#1C2428"
ALU = "#C4C8CC"
TEAL = "#1B8A8C"
TEAL_DK = "#0E5E60"
ORANGE = "#C47A12"
AMBER = "#C0561A"
TPU = "#2A2A2E"
PETG = "#1B8A8C"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")


def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def mesh(shape, tol=0.8):
    shp = shape.val() if hasattr(shape, "val") else shape
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
    f = np.asarray(faces, int)
    return v[f]


def shade(tris, color, light=np.array([0.45, -0.35, 0.82])):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    light = light / np.linalg.norm(light)
    ndotl = np.clip(n @ light, 0.0, 1.0)
    rgb = np.array(mcolors.to_rgb(color))
    shaded = rgb * (0.28 + 0.72 * ndotl)[:, None]
    return np.clip(shaded, 0, 1)


def add_mesh(ax, shape, color, tol=0.8, alpha=1.0, zorder=1):
    tris = mesh(shape, tol)
    if len(tris) == 0:
        return 0
    fc = shade(tris, color)
    col = Poly3DCollection(tris, facecolors=fc, edgecolors="none",
                           linewidths=0, alpha=alpha, zorder=zorder)
    ax.add_collection3d(col)
    return len(tris)


def _style_3d(ax, xlim, ylim, zlim, title=None, elev=22, azim=-55):
    ax.set_facecolor(CREAM)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_zlim(*zlim)
    ax.view_init(elev=elev, azim=azim)
    ax.set_box_aspect((xlim[1]-xlim[0], ylim[1]-ylim[0], zlim[1]-zlim[0]))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    ax.xaxis.pane.set_facecolor(CREAM)
    ax.yaxis.pane.set_facecolor(CREAM)
    ax.zaxis.pane.set_facecolor(CREAM)
    ax.xaxis.pane.set_edgecolor("#E4DFD6")
    ax.yaxis.pane.set_edgecolor("#E4DFD6")
    ax.zaxis.pane.set_edgecolor("#E4DFD6")
    if title:
        ax.set_title(title, color=INK, fontsize=12, loc="left", pad=8)


def render_deck_top():
    """Plan view of the deck, holes, collars, and the 2020 frame."""
    fig, ax = plt.subplots(figsize=(9.6, 9.2), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    # Frame square
    half = P.FRAME_HALF
    ax.add_patch(Rectangle((-half, -half), 2*half, 2*half,
                           facecolor="none", edgecolor=ALU, lw=2.0, zorder=1))
    ax.add_patch(Rectangle((-P.FRAME_INNER, -P.FRAME_INNER),
                           2*P.FRAME_INNER, 2*P.FRAME_INNER,
                           facecolor="none", edgecolor="#B0B4B8", lw=0.8, ls="--", zorder=1))
    # Deck
    ax.add_patch(Circle((0, 0), D.DECK_OD/2, facecolor="#E8F0F0",
                        edgecolor=TEAL_DK, lw=1.2, zorder=2))
    ax.add_patch(Circle((0, 0), D.DISK_R, facecolor="#D5E4E4",
                        edgecolor=TEAL, lw=0.7, zorder=3))
    # Bearing (round TamBee ring)
    ax.add_patch(Circle((0, 0), D.BEARING_OD/2, facecolor="none",
                        edgecolor="#8A9094", lw=1.0, zorder=4))
    ax.add_patch(Circle((0, 0), D.BEARING_BORE/2, facecolor=CREAM,
                        edgecolor="#8A9094", lw=0.6, zorder=4))
    # Holes + collars + seam lines
    for k in range(8):
        a = math.radians(D.machine_of_puck(k))
        x, y = C.RG * math.cos(a), C.RG * math.sin(a)
        ax.add_patch(Circle((x, y), D.COLLAR_OD/2, facecolor="#E8C48A",
                            edgecolor=ORANGE, lw=0.6, zorder=5))
        ax.add_patch(Circle((x, y), D.COLLAR_ID/2, facecolor=CREAM,
                            edgecolor=AMBER, lw=0.6, zorder=6))
    for a in D.ARM_ANGLES:
        rad = math.radians(a)
        ax.plot([0, (D.DECK_OD/2)*math.cos(rad)],
                [0, (D.DECK_OD/2)*math.sin(rad)],
                color="#C8C3B8", lw=0.6, ls=":", zorder=3)
    # Motor
    mx, my = D.MOTOR_C * math.cos(math.radians(D.MOTOR_ANGLE)), D.MOTOR_C * math.sin(math.radians(D.MOTOR_ANGLE))
    ax.add_patch(Circle((mx, my), D.NEMA_SIDE/2, facecolor="#889094",
                        edgecolor=INK, lw=0.5, zorder=7, alpha=0.85))
    ax.set_aspect("equal")
    ax.set_xlim(-220, 220)
    ax.set_ylim(-220, 220)
    ax.axis("off")
    ax.set_title("Rotating deck — plan", color=INK, fontsize=16, loc="left")
    fig.text(0.08, 0.05,
             f"Ø{D.DECK_OD:.0f} mm, 8 × Ø{D.COLLAR_ID:.1f} holes with collars to z=155.  "
             f"Seams at 22.5°.  TamBee Ø140 ring bearing in the centre.  "
             f"3 mm air gap above the 2020 top; the Ø140 bearing sits inside the track ring.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "deck_top.png"
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight")
    plt.close()
    print(f"  wrote {path}")


def render_exploded():
    fig = plt.figure(figsize=(11.5, 8.4), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    items = [
        (make_bearing().translate((0, 0, 8)), ALU, 0.8),
        (make_stool(False).translate((0, 0, -10)), TEAL_DK, 1.2),
        (make_drive_hub(False).translate((0, 0, -20)), ORANGE, 0.9),
    ]
    for k, s in enumerate(place_deck_quadrants(0.0)):
        items.append((s.translate((0, 0, 55)), ORANGE, 1.2))
    for arm in place_spider_yokes():
        items.append((arm.translate((0, 0, -18)), TEAL, 1.0))
    for shp, color, tol in items:
        add_mesh(ax, shp, color, tol=tol)
    _style_3d(ax, (-220, 220), (-220, 220), (0, 230),
              title="v2.4 deck and drive — exploded", elev=18, azim=-60)
    fig.text(0.10, 0.04,
             "Four identical quadrants join with M3x20 screws into thread blocks.  The 16 mm hub lip is screwed "
             "up into the deck from above.  The two yokes carry the stool and the motor mount.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "deck_exploded.png"
    fig.tight_layout()
    fig.savefig(path, dpi=130, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_drive_closeup():
    fig = plt.figure(figsize=(11.0, 7.6), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    add_mesh(ax, make_stool(False), TEAL_DK, tol=1.0)
    add_mesh(ax, make_drive_hub(False), ORANGE, tol=0.8)
    add_mesh(ax, make_bearing(), ALU, tol=0.8, alpha=0.7)
    add_mesh(ax, make_motor_mount(False), TEAL, tol=0.7)
    mot, pul = place_motor()
    add_mesh(ax, mot, "#6A7074", tol=0.7)
    add_mesh(ax, pul, ALU, tol=0.5)
    for arm in place_spider_yokes():
        add_mesh(ax, arm, TEAL, tol=1.0)
    _style_3d(ax, (-120, 140), (-120, 120), (0, 120),
              title="GT2 drive, 17HS4401 and bearing stool", elev=16, azim=-50)
    fig.text(0.10, 0.04,
             f"120T ring + 20T pulley, 6:1, 280 mm GT2 6 mm belt, centre distance {D.MOTOR_C:.1f} mm.  "
             f"Slotted motor mount for tension.  Shaft points down, motor stays inside r=100.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "deck_drive_closeup.png"
    fig.tight_layout()
    fig.savefig(path, dpi=130, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_machine_iso():
    fig = plt.figure(figsize=(10.8, 8.2), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    # Lightweight: frame as four top + four bottom rails (boxes) + posts
    def bar(p0, p1, w=10, color=ALU):
        # skip solid, just plot a line for speed? Better a thin box if easy.
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], [p0[2], p1[2]],
                color=color, lw=4.0, solid_capstyle="butt")

    inn, h, top = P.FRAME_INNER, P.FRAME_H, 100.0
    # Top and bottom squares at rail centres (r ~ 190)
    c = P.FRAME_HALF - 10
    for z in (10, 90):
        bar((-c, -c, z), (c, -c, z))
        bar((c, -c, z), (c, c, z))
        bar((c, c, z), (-c, c, z))
        bar((-c, c, z), (-c, -c, z))
    for x, y in ((-c, -c), (c, -c), (c, c), (-c, c)):
        bar((x, y, 0), (x, y, 100), color="#9AA0A4")

    # Deck parts
    for s in place_deck_quadrants(0.0):
        add_mesh(ax, s, ORANGE, tol=1.4)
    add_mesh(ax, make_stool(False), TEAL_DK, tol=1.2)
    add_mesh(ax, make_drive_hub(False), "#C47A12", tol=1.0)
    mot, pul = place_motor()
    add_mesh(ax, mot, "#6A7074", tol=0.8)
    add_mesh(ax, make_motor_mount(False), TEAL, tol=0.8)
    # One puck at load, one at pickA to show the range
    try:
        add_mesh(ax, car.carriage_compound(0.0), TEAL, tol=1.0)
        add_mesh(ax, car.carriage_compound(270.0), TEAL, tol=1.0)
    except Exception as e:
        print("  (pucks skipped in iso:", e, ")")

    _style_3d(ax, (-220, 220), (-220, 220), (0, 210),
              title="Full machine — frame, deck and two pucks", elev=18, azim=-55)
    fig.text(0.10, 0.04,
             "Load puck (front) sits at the deck underside; the pick-A puck is on the high plateau, "
             "still 25 mm in its collar.  The deck is supported only on the centre bearing.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "deck_machine_iso.png"
    fig.tight_layout()
    fig.savefig(path, dpi=130, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_sections():
    """Side sections at load and pick A, through a puck and the deck hole."""
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 6.4), facecolor=CREAM, sharey=True)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.82, bottom=0.14, wspace=0.08)
    views = [
        (0.0, f"load  —  {D.engagement(0.0):.1f} mm of engagement"),
        (270.0, f"pick A  —  {D.engagement(270.0):.1f} mm of engagement"),
    ]
    for ax, (proc, subtitle) in zip(axes, views):
        ax.set_facecolor(CREAM)
        phi = math.radians(P.proc_to_machine(proc))

        def to_tz(x, y, z, phi=phi):
            px = C.RG * math.cos(phi)
            py = C.RG * math.sin(phi)
            t = -(x - px) * math.sin(phi) + (y - py) * math.cos(phi)
            return t, z

        # Rails
        for lane, color, lw in (("IL", "#7A8084", 1.5), ("OL", "#7A8084", 1.0),
                                ("IT", TEAL, 1.5), ("OT", TEAL, 1.0)):
            ts, zs = [], []
            for d in np.linspace(-28, 28, 70):
                pr = (proc + d) % 360.0
                ph = math.radians(P.proc_to_machine(pr))
                r = C.LANES[lane]
                t, z = to_tz(r*math.cos(ph), r*math.sin(ph), z_lane(lane, pr))
                ts.append(t); zs.append(z)
            ax.plot(ts, zs, color=color, lw=lw, solid_capstyle="round")

        za = C.z_axle(proc)
        zi = C.z_interface(proc)
        zt = C.z_cyl_top(proc)
        # wheels
        for lane in ("IL", "OL", "IT", "OT"):
            # approximate tangent positions ± WB/2
            s = C.WB/2 if lane in ("IL", "OL") else -C.WB/2
            ax.add_patch(Circle((s, za), C.WHEEL_R, facecolor=TPU, edgecolor=INK, lw=0.4, zorder=4))
            ax.add_patch(Circle((s, za), C.BEARING_OD/2, facecolor=ALU, edgecolor="none", zorder=5))
        # chassis
        ax.add_patch(FancyBboxPatch((-45, za+8), 90, zi-(za+8),
                                    boxstyle="round,pad=0,rounding_size=1",
                                    facecolor=TEAL, edgecolor="none", zorder=3))
        # cylinder
        ax.add_patch(FancyBboxPatch((-45, zi), 90, C.CYL_H,
                                    boxstyle="round,pad=0,rounding_size=1",
                                    facecolor=ORANGE, edgecolor="none", zorder=3))
        # deck plate + collar
        ax.add_patch(Rectangle((-80, D.DECK_Z0), 160, D.DECK_T,
                               facecolor=TEAL_DK, edgecolor="none", zorder=6, alpha=0.9))
        wall = D.COLLAR_WALL
        # collar walls either side of the hole
        ax.add_patch(Rectangle((-D.COLLAR_OD/2, D.COLLAR_Z0), wall, D.COLLAR_Z1-D.COLLAR_Z0,
                               facecolor="#8AA0A4", edgecolor="none", zorder=7))
        ax.add_patch(Rectangle((D.COLLAR_ID/2, D.COLLAR_Z0), wall, D.COLLAR_Z1-D.COLLAR_Z0,
                               facecolor="#8AA0A4", edgecolor="none", zorder=7))
        # cup
        cup_base = zi + (C.WELL_FLOOR_T - C.WELL_RELIEF)
        rim = cup_base + C.CUP_H
        top_r, bot_r = C.CUP_RIM_OD/2, C.CUP_BASE_OD/2
        ax.add_patch(Polygon([[-bot_r, cup_base], [bot_r, cup_base],
                              [top_r, rim], [-top_r, rim]],
                             closed=True, facecolor="#E8F0F0",
                             edgecolor=INK, lw=0.5, zorder=8, alpha=0.9))
        # 2020 top rail ghost at the outboard side
        ax.add_patch(Rectangle((46, 80), 20, 20, facecolor=ALU, edgecolor="none",
                               alpha=0.6, zorder=2))
        ax.axhline(D.DECK_Z0, color=AMBER, lw=0.6, ls="--", zorder=9)
        ax.set_xlim(-90, 90)
        ax.set_ylim(40, 220)
        ax.set_aspect("equal")
        ax.set_title(subtitle, color=INK, fontsize=11, loc="left", pad=6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#C8C3B8")
        ax.spines["bottom"].set_color("#C8C3B8")
        ax.tick_params(colors="#5A6058", labelsize=7)
        ax.set_xlabel("tangent  mm", color="#5A6058", fontsize=7)
        if ax is axes[0]:
            ax.set_ylabel("frame z  mm", color="#5A6058", fontsize=7)
    fig.suptitle("Section through a puck at a low and a high station",
                 color=INK, fontsize=14, x=0.07, ha="left")
    fig.text(0.07, 0.04,
             "Dashed amber is the deck underside (z=103), 3 mm above the 2020 top. The Ø140 bearing (r=70) sits inside the track ring at z=93–103.  "
             "The cup stays level; the cylinder rises in the collar.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "deck_section_load_and_high.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


if __name__ == "__main__":
    _setup_font()
    print("Rendering deck ...")
    render_deck_top()
    render_sections()
    render_drive_closeup()
    render_exploded()
    render_machine_iso()
    print("renders done.")
