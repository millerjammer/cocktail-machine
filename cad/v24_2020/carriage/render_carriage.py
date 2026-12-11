"""Renders for the v2.4 carriages: exploded, level sides, tire, assembly, deck hole."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch, Rectangle, Polygon, Arc
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors
from matplotlib.collections import PolyCollection, LineCollection

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import cparams as C
from profile import z_lane
from parts import (
    make_tire, make_bearing, make_cylinder, make_chassis, make_deck_collar,
    make_rocker, make_rocker_pad, make_axle_sleeve,
    carriage_assembly, _wheel_xy, _axle_yaw, local_to_world,
    place_chassis, place_rocker, place_cylinder, place_deck_collar,
    _place_wheel,
)

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)
PARENT_STEP = HERE.parent / "step"
WEIGH_STEP = HERE.parent / "weigh" / "step"

CREAM = "#F6F3EC"
INK = "#1C2428"
ALU = "#C4C8CC"
TEAL = "#1B8A8C"
TEAL_DK = "#0E5E60"
ORANGE = "#C47A12"
AMBER = "#C0561A"
TPU = "#2A2A2E"
BEARING = "#B8BCC0"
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


def mesh(shape, tol=0.6):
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


def add_mesh(ax, shape, color, tol=0.6, alpha=1.0, zorder=1):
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
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    ax.xaxis.pane.set_facecolor(CREAM)
    ax.yaxis.pane.set_facecolor(CREAM)
    ax.zaxis.pane.set_facecolor(CREAM)
    ax.xaxis.pane.set_edgecolor("#E5E0D6")
    ax.yaxis.pane.set_edgecolor("#E5E0D6")
    ax.zaxis.pane.set_edgecolor("#E5E0D6")
    try:
        ax.xaxis.line.set_color("#E5E0D6")
        ax.yaxis.line.set_color("#E5E0D6")
        ax.zaxis.line.set_color("#E5E0D6")
    except Exception:
        pass
    if title:
        ax.set_title(title, color=INK, fontsize=13, pad=8, loc="left")


def render_exploded():
    """Exploded carriage in the local frame, axle plane at z=0."""
    fig = plt.figure(figsize=(11.5, 8.2), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    ax.set_facecolor(CREAM)

    items = [
        (make_chassis(), (0, 0, 0), TEAL, 0.7),
        (make_rocker(), (0, 0, -18), TEAL_DK, 0.7),
        (make_cylinder(), (0, 0, 48), ORANGE, 0.6),
    ]
    for lane in ("IL", "OL", "IT", "OT"):
        x, y = _wheel_xy(lane)
        yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
        tire = (make_tire().translate((0, 0, -C.TIRE_W / 2.0))
                .rotate((0, 0, 0), (0, 1, 0), -90)
                .rotate((0, 0, 0), (0, 0, 1), yaw)
                .translate((x, y, -28)))
        brg = (make_bearing()
               .rotate((0, 0, 0), (0, 1, 0), -90)
               .rotate((0, 0, 0), (0, 0, 1), yaw)
               .translate((x, y, -28)))
        items.append((tire, (0, 0, 0), TPU, 0.5))
        items.append((brg, (0, 0, 0), BEARING, 0.5))

    for shp, off, color, tol in items:
        add_mesh(ax, shp.translate(off), color, tol=tol)

    ax.text(0, 0, 100, "90 mm cup cylinder", color=AMBER, fontsize=8)
    ax.text(0, 52, 20, "chassis  (lead yokes)", color=TEAL_DK, fontsize=8)
    ax.text(0, -42, -10, "trail rocker", color=TEAL_DK, fontsize=8)
    ax.text(-32, 20, -36, "MR105 + TPU tire", color=INK, fontsize=8)

    _style_3d(ax, (-55, 55), (-55, 55), (-50, 140),
              title="v2.4 carriage — exploded", elev=18, azim=-60)
    fig.text(0.12, 0.04,
             "Four corner wheels on the printed 4-lane track.  Trail axle is a ±1.5 mm rocker.  "
             "The 90 mm cylinder is the keel — the deck's circular cutout pushes it around.",
             color=INK, fontsize=8, alpha=0.8)
    fig.tight_layout()
    path = RENDERS / "carriage_exploded.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def _rail_polyline(lane, proc0, proc1, step=2.0):
    pts = []
    span = (proc1 - proc0) % 360.0
    if span == 0:
        span = 360.0
    n = max(2, int(math.ceil(span / step)))
    for i in range(n + 1):
        proc = (proc0 + span * i / n) % 360.0
        phi = math.radians(P.proc_to_machine(proc))
        r = C.LANES[lane]
        z = z_lane(lane, proc)
        pts.append((r * math.cos(phi), r * math.sin(phi), z))
    return np.array(pts)


def render_level_sides():
    """Side views at load / pour / pickA, showing the cup stays level."""
    stations = [
        dict(name="load", proc=0.0, subtitle="load  —  lowest rail"),
        dict(name="pour", proc=90.0, subtitle="pour  —  mid-high"),
        dict(name="pickA", proc=270.0, subtitle="pick A  —  high plateau"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 6.2), facecolor=CREAM,
                             sharey=True)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.82, bottom=0.16, wspace=0.08)

    for ax, st in zip(axes, stations):
        ax.set_facecolor(CREAM)
        proc = st["proc"]
        phi = math.radians(P.proc_to_machine(proc))

        def to_tz(x, y, z, phi=phi):
            px = C.RG * math.cos(phi)
            py = C.RG * math.sin(phi)
            t = -(x - px) * math.sin(phi) + (y - py) * math.cos(phi)
            return t, z

        for lane, color, lw in (("IL", "#7A8084", 1.6), ("OL", "#7A8084", 1.0),
                                ("IT", TEAL, 1.6), ("OT", TEAL, 1.0)):
            ts, zs = [], []
            for d in np.linspace(-28, 28, 80):
                pr = (proc + d) % 360.0
                ph = math.radians(P.proc_to_machine(pr))
                r = C.LANES[lane]
                x, y = r * math.cos(ph), r * math.sin(ph)
                t, z = to_tz(x, y, z_lane(lane, pr))
                ts.append(t)
                zs.append(z)
            ax.plot(ts, zs, color=color, lw=lw, solid_capstyle="round")

        for lane in ("IL", "OL", "IT", "OT"):
            x, y = _wheel_xy(lane)
            wx = (C.RG + x) * math.cos(phi) - y * math.sin(phi)
            wy = (C.RG + x) * math.sin(phi) + y * math.cos(phi)
            za = C.z_axle(proc)
            t, z = to_tz(wx, wy, za)
            ax.add_patch(Circle((t, z), C.WHEEL_R, facecolor=TPU, edgecolor=INK,
                                lw=0.5, zorder=4))
            ax.add_patch(Circle((t, z), C.BEARING_OD / 2.0, facecolor=BEARING,
                                edgecolor="none", zorder=5))

        za = C.z_axle(proc)
        zi = C.z_interface(proc)
        zt = C.z_cyl_top(proc)
        # chassis riser, 90 mm, from just above the axle to the interface
        ax.add_patch(FancyBboxPatch((-45, za + 8), 90, zi - (za + 8),
                                    boxstyle="round,pad=0,rounding_size=1",
                                    facecolor=TEAL, edgecolor="none", zorder=3))
        # cylinder
        ax.add_patch(FancyBboxPatch((-45, zi), 90, C.CYL_H,
                                    boxstyle="round,pad=0,rounding_size=1.5",
                                    facecolor=ORANGE, edgecolor="none", zorder=3,
                                    alpha=0.95))
        # cup
        cup_base = zi + (C.WELL_FLOOR_T - C.WELL_RELIEF)
        rim = cup_base + C.CUP_H
        top_r, bot_r = C.CUP_RIM_OD / 2.0, C.CUP_BASE_OD / 2.0
        cup = np.array([[-bot_r, cup_base], [bot_r, cup_base],
                        [top_r, rim], [-top_r, rim]])
        ax.add_patch(Polygon(cup, closed=True, facecolor="#E8F0F0",
                             edgecolor=INK, lw=0.6, zorder=6, alpha=0.9))
        # deck collar ghost (same world Z at every station)
        ax.add_patch(Rectangle((-C.DECK_HOLE_D / 2.0, C.DECK_COLLAR_Z0),
                               C.DECK_HOLE_D, C.DECK_COLLAR_Z1 - C.DECK_COLLAR_Z0,
                               facecolor="none", edgecolor=TEAL_DK, lw=0.8,
                               ls="--", zorder=7))
        ax.axhline(zi, color=AMBER, lw=0.7, ls="--", zorder=7)
        ax.axhline(za, color=TEAL_DK, lw=0.5, ls=":", zorder=2)
        ax.text(50, zi + 3, f"interface  {zi:.0f}",
                color=AMBER, fontsize=7, va="bottom")
        ax.text(50, za - 4, f"axle  {za:.0f}", color=TEAL_DK, fontsize=7, va="top")

        ax.set_xlim(-70, 90)
        ax.set_ylim(40, 200)
        ax.set_aspect("equal")
        ax.set_title(st["subtitle"], color=INK, fontsize=11, loc="left", pad=6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#C8C3B8")
        ax.spines["bottom"].set_color("#C8C3B8")
        ax.tick_params(colors="#5A6058", labelsize=7)
        ax.set_xlabel("tangent  mm", color="#5A6058", fontsize=7)
        if ax is axes[0]:
            ax.set_ylabel("frame z  mm", color="#5A6058", fontsize=7)

    fig.suptitle("The cup stays level  —  same carriage at three stations",
                 color=INK, fontsize=14, x=0.07, ha="left")
    fig.text(0.07, 0.05,
             "Lead wheels (grey rails) and trail wheels (teal rails) run phase-shifted profiles, 44 mm / 18.8° apart.  "
             "With a 14 mm TPU-tired MR105 the axle sits 7 mm above the rail; both axles share that height at every angle.  "
             "Dashed teal box is the proposed deck collar (z=100–155); dashed amber is the cylinder floor.",
             color=INK, fontsize=7.5, alpha=0.85, wrap=True)
    path = RENDERS / "carriage_level_sides.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_tire_closeup():
    """Section and isometric of the TPU tire on an MR105."""
    fig = plt.figure(figsize=(11.4, 5.6), facecolor=CREAM)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.0], wspace=0.12,
                          left=0.06, right=0.97, top=0.84, bottom=0.12)

    ax = fig.add_subplot(gs[0, 0])
    ax.set_facecolor(CREAM)
    br_r, br_ri, br_w = C.BEARING_OD / 2.0, C.BEARING_ID / 2.0, C.BEARING_W
    ax.add_patch(Rectangle((br_ri, -br_w / 2.0), br_r - br_ri, br_w,
                           facecolor=BEARING, edgecolor=INK, lw=0.6, zorder=3))
    tr, ti, tw = C.TIRE_OD / 2.0, C.TIRE_ID / 2.0, C.TIRE_W
    ax.add_patch(Rectangle((ti, -tw / 2.0), tr - ti, tw,
                           facecolor=TPU, edgecolor=INK, lw=0.6, zorder=2))
    lip = C.TIRE_LIP
    ax.add_patch(Rectangle((ti - lip, -tw / 2.0), lip, 0.45,
                           facecolor=TPU, edgecolor=INK, lw=0.4, zorder=4))
    ax.add_patch(Rectangle((0, -tw / 2.0 - 2), br_ri, tw + 4,
                           facecolor="#8A9094", edgecolor=INK, lw=0.4, zorder=5))

    def dim(ax, x0, x1, y, text, side=1):
        ax.annotate("", xy=(x0, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="<->", color=INK, lw=0.6))
        ax.text((x0 + x1) / 2.0, y + 0.7 * side, text, ha="center",
                va="bottom" if side > 0 else "top", color=INK, fontsize=7)

    dim(ax, 0, tr, tw / 2.0 + 3.2, f"Ø {C.TIRE_OD:.0f}  tire", 1)
    dim(ax, 0, br_r, -tw / 2.0 - 3.6, f"Ø {C.BEARING_OD:.0f}  MR105", -1)
    dim(ax, 0, br_ri, 9.2, f"Ø {C.BEARING_ID:.0f}  M5 axle", 1)
    ax.annotate("", xy=(tr + 1.2, -tw / 2.0), xytext=(tr + 1.2, tw / 2.0),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.6))
    ax.text(tr + 2.0, 0, f"{C.TIRE_W:.1f} mm wide", color=INK, fontsize=7, va="center")
    ax.set_xlim(-1, 13)
    ax.set_ylim(-9, 12)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Section through the wheel", color=INK, fontsize=12, loc="left")
    ax.text(0.0, -8.4,
            "2.0 mm TPU wall, 0.5 mm stretch fit on the 10 mm race.\n"
            "Bed-side lip 0.3 mm; fork cheeks hem both faces.\n"
            "Print axis-up, one face on the bed, no supports.",
            color=INK, fontsize=7.5, va="top")

    ax3 = fig.add_subplot(gs[0, 1], projection="3d", computed_zorder=False)
    tire = make_tire().translate((0, 0, -C.TIRE_W / 2.0))
    brg = make_bearing()
    add_mesh(ax3, tire, TPU, tol=0.25)
    add_mesh(ax3, brg, BEARING, tol=0.3)
    _style_3d(ax3, (-9, 9), (-9, 9), (-6, 6),
              title="MR105 with stretch-on TPU tire", elev=18, azim=-50)
    fig.suptitle("TPU tire for the MR105  —  5 × 10 × 4 mm bearing, 14 mm tired OD",
                 color=INK, fontsize=14, x=0.06, ha="left")
    path = RENDERS / "carriage_tire_closeup.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_assembly_steps():
    """2D assembly-steps diagram."""
    fig, axes = plt.subplots(2, 3, figsize=(12.2, 8.0), facecolor=CREAM)
    fig.subplots_adjust(left=0.05, right=0.97, top=0.88, bottom=0.07,
                        wspace=0.10, hspace=0.28)
    steps = [
        ("1  Tires",
         "Print 32 TPU hoops (plus 8 spares) axis-up,\n"
         "0.2 mm layers, 95A, 25 mm/s, no supports.\n"
         "Warm the hoop in your fingers and stretch\n"
         "it onto an MR105 (5×10×4 mm). The bed-side\n"
         "lip and the fork cheeks keep it on the race."),
        ("2  Ø5 shafts  (each wheel)",
         "Cut Jim's 5 mm 304 rod: 3 × 13.7 mm and\n"
         "1 × 10.5 mm per carriage; deburr the ends.\n"
         "Shaft through the MR105 in its tire, into\n"
         "the blind socket.  IT/OT/OL: snug one\n"
         "M3×6 sideways onto the shaft (set screw).\n"
         "IL: press the 10.5 into its Ø4.9 cheek."),
        ("3  Trail rocker",
         "Slide the rocker boss between the chassis\n"
         "ears (0.5 mm each side).  One M3×20 from\n"
         "the clearance ear threads 5 mm into the\n"
         "far ear; no nut.  Stick the two TPU pads\n"
         "on the boss top.  Check ±1.5 mm of rock\n"
         "at the trail wheels."),
        ("4  Cup cylinder",
         "The 90 mm cylinder sits on the chassis\n"
         "plate, well up.  Four M5×16 go up from\n"
         "below through 5.5 mm plate holes and cut\n"
         "11 mm of thread in Ø4.9 holes in the\n"
         "cylinder bosses.  No nuts.  The well\n"
         "forms to the Norme 9 oz cup."),
        ("5  On the four rails",
         "Set the carriage on the four lanes at a\n"
         "station, cylinder up.  The tired wheels\n"
         "cross the 1.8 mm pad-end gaps with a\n"
         "0.06 mm drop.  The four rails hold yaw;\n"
         "the deck hole only drives the cylinder\n"
         "around and leaves it free in Z."),
        ("6  Eight pucks, then the deck",
         "One puck at each station — they are not\n"
         "linked like a train (heights differ by up\n"
         "to 30 mm on a ramp).  The deck is a Ø392\n"
         "plate on the 2020, with a Ø91.2 hole and\n"
         "a collar to z=155 at each puck.  That\n"
         "cutout is what pushes the carriage."),
    ]
    for ax, (title, body) in zip(axes.ravel(), steps):
        ax.set_facecolor(CREAM)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")
        ax.add_patch(FancyBboxPatch((0.15, 0.3), 9.7, 9.2,
                                    boxstyle="round,pad=0.15,rounding_size=0.3",
                                    facecolor="#EFEBE3", edgecolor="#D9D3C7", lw=0.8))
        ax.text(0.55, 8.7, title, color=TEAL_DK, fontsize=12, va="top",
                fontweight="medium")
        ax.text(0.55, 7.6, body, color=INK, fontsize=8.2, va="top",
                linespacing=1.45)
    fig.suptitle("Assembling one carriage", color=INK, fontsize=16, x=0.05, ha="left")
    fig.text(0.05, 0.93,
             "PETG, no supports, K1 Max.  Hardware is M3 / M5 only.  Repeat eight times — one puck per station.",
             color=INK, fontsize=9, alpha=0.85)
    path = RENDERS / "carriage_assembly_steps.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_on_track_iso():
    """Iso of one carriage at load on the four-lane track."""
    fig = plt.figure(figsize=(10.5, 8.0), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    ax.set_facecolor(CREAM)

    assy_items = [
        (place_chassis(0.0), TEAL, 0.8),
        (place_rocker(0.0), TEAL_DK, 0.8),
        (place_cylinder(0.0), ORANGE, 0.7),
    ]
    for lane in ("IL", "OL", "IT", "OT"):
        assy_items.append((_place_wheel(lane, 0.0, "tire"), TPU, 0.5))
        assy_items.append((_place_wheel(lane, 0.0, "bearing"), BEARING, 0.5))
    for shp, color, tol in assy_items:
        add_mesh(ax, shp, color, tol=tol)

    for lane, color in (("IL", "#889094"), ("IT", TEAL),
                        ("OL", "#889094"), ("OT", TEAL)):
        pts = _rail_polyline(lane, -25, 25, 2.0)
        ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], color=color, lw=1.2,
                solid_capstyle="round")

    _style_3d(ax, (-80, 80), (70, 200), (40, 170),
              title="Carriage at load, on the printed four-lane track",
              elev=18, azim=-70)
    fig.text(0.10, 0.04,
             "Load is at +Y.  Cylinder floor at z=100 (deck underside), top at 135.5.  "
             "The Ø392 deck sits on the 2020 and drives the 90 mm cylinder.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "carriage_on_track_load.png"
    fig.tight_layout()
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


def render_deck_hole():
    """Cylinder in the proposed deck hole, at load and at the high plateau."""
    fig = plt.figure(figsize=(12.2, 7.2), facecolor=CREAM)
    fig.subplots_adjust(left=0.04, right=0.98, top=0.84, bottom=0.10,
                        wspace=0.08)
    # Left: 2D section at load and at pickA, overlaid? Better two 3D views.
    views = [
        (0.0, "load  —  35.5 mm of engagement", -55),
        (270.0, "pick A  —  25 mm of engagement", -55),
    ]
    for i, (proc, subtitle, azim) in enumerate(views):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", computed_zorder=False)
        ax.set_facecolor(CREAM)
        add_mesh(ax, place_chassis(proc), TEAL, tol=0.9)
        add_mesh(ax, place_cylinder(proc), ORANGE, tol=0.7)
        add_mesh(ax, place_rocker(proc), TEAL_DK, tol=0.8)
        add_mesh(ax, place_deck_collar(proc), "#8AA0A4", tol=0.8, alpha=0.35)
        for lane in ("IL", "OL", "IT", "OT"):
            add_mesh(ax, _place_wheel(lane, proc, "tire"), TPU, tol=0.5)
            add_mesh(ax, _place_wheel(lane, proc, "bearing"), BEARING, tol=0.5)
        phi = math.radians(P.proc_to_machine(proc))
        cx = C.RG * math.cos(phi)
        cy = C.RG * math.sin(phi)
        _style_3d(ax, (cx - 80, cx + 80), (cy - 80, cy + 80), (40, 200),
                  title=subtitle, elev=12, azim=azim)
        # cup ghost as a thin line in Z is hard in 3d; skip

    fig.suptitle("The 90 mm cylinder rides in the deck's circular cutout",
                 color=INK, fontsize=15, x=0.05, ha="left")
    fig.text(0.05, 0.04,
             "Hole Ø91.2 mm  (0.6 mm radial clearance).  Collar from the deck underside (z=100) to z=155.  "
             "The cylinder can rise and fall 30 mm; yaw is held by the four rails, not the hole.  "
             "Neighbouring-puck gap 12.6 mm, deck web 11.4 mm.",
             color=INK, fontsize=8, alpha=0.85)
    path = RENDERS / "carriage_cylinder_in_deck_hole.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")


if __name__ == "__main__":
    _setup_font()
    print("Rendering carriages ...")
    render_exploded()
    render_level_sides()
    render_tire_closeup()
    render_assembly_steps()
    render_on_track_iso()
    render_deck_hole()
    print("renders done.")
