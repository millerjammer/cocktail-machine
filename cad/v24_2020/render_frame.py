"""Build the 2020 frame assembly (t92 H-ring layout), export STEP/STL, render views."""
from __future__ import annotations

import math
import zipfile
from pathlib import Path

import cadquery as cq
from cadquery import importers
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyBboxPatch, Circle, FancyArrowPatch
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors

import params as P
from params import QUADS, LANES
from frame import make_frame, make_assembly, _profile_points
from track import bbox_xyz

ROOT = Path(__file__).resolve().parent
STEP = ROOT / "step"
STL = ROOT / "stl"
RENDERS = ROOT / "renders"
ZIP_PATH = Path("/workspace/cocktail-machine-v24-frame.zip")   # t92: own zip; the track-quadrant zip is untouched
README = ROOT / "README.md"

CREAM = "#F6F3EC"
INK = "#1C2428"
ALU = "#C4C8CC"
ALU_DK = "#8E949A"
ZINC = "#9AA0A6"
ORANGE = "#C0561A"
POSTC = "#7B5EA7"      # printed corner posts
QUAD_COLORS = {"NE": "#1B8A8C", "NW": "#2F7C7E", "SW": "#C47A12", "SE": "#8A7B66"}
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")


def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def mesh(shape, tol=0.5):
    shp = shape.val() if hasattr(shape, "val") else shape
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], dtype=float)
    f = np.asarray(faces, dtype=int)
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
    # slightly cool the shadows
    shaded[:, 2] = np.clip(shaded[:, 2] + 0.02 * (1 - ndotl), 0, 1)
    return np.clip(shaded, 0, 1)


def add_mesh(ax, shape, color, tol=0.5, alpha=1.0):
    tris = mesh(shape, tol)
    if len(tris) == 0:
        return 0
    fc = shade(tris, color)
    coll = Poly3DCollection(list(tris), facecolors=fc, edgecolors="none",
                            linewidths=0, alpha=alpha)
    ax.add_collection3d(coll)
    return len(tris)


def load_tracks() -> dict:
    out = {}
    for name in ("NE", "NW", "SW", "SE"):
        path = STEP / f"track_{name}.step"
        print(f"  loading {path.name}")
        out[name] = importers.importStep(str(path))
    return out


def export_post():
    """Printed corner post, upright on the bed (z = 0)."""
    from cadquery import exporters
    import frame as FR
    post = FR.make_printed_post()
    bb = post.val().BoundingBox()
    post = post.translate((-bb.xmin - 10.0, -bb.ymin - 10.0, -bb.zmin))
    STEP.mkdir(exist_ok=True)
    STL.mkdir(exist_ok=True)
    exporters.export(post, str(STEP / "frame_post_printed.step"))
    exporters.export(post, str(STL / "frame_post_printed.stl"))
    # overhang audit: face normal steeper than 45 deg from vertical, above the bed
    verts, faces = post.val().tessellate(0.2)
    v = np.array([[p.x, p.y, p.z] for p in verts])
    zmin = v[:, 2].min()
    over = 0.0
    for f in faces:
        p0, p1, p2 = v[f[0]], v[f[1]], v[f[2]]
        cr = np.cross(p1 - p0, p2 - p0)
        area = np.linalg.norm(cr) / 2.0
        if area < 1e-9:
            continue
        nz = cr[2] / (2.0 * area)
        if nz < -0.7 and max(p0[2], p1[2], p2[2]) > zmin + 0.25:
            over += area
    print(f"  frame_post_printed: {bb.xmax-bb.xmin:.1f} x {bb.ymax-bb.ymin:.1f} x {bb.zmax-bb.zmin:.1f} mm, "
          f"upright, overhang {over:.2f} mm2, {post.val().Volume()*1.27e-3:.0f} g PETG")
    return over


def export_assembly(frame_parts, tracks):
    assy = make_assembly(tracks)
    out = STEP / "frame_2020_assembly.step"
    assy.save(str(out))
    print(f"  wrote {out}  ({out.stat().st_size/1e6:.1f} MB)")
    return out


def _style_3d(ax, elev=22, azim=-55):
    ax.set_facecolor(CREAM)
    ax.xaxis.pane.set_facecolor((0.96, 0.95, 0.93, 1))
    ax.yaxis.pane.set_facecolor((0.96, 0.95, 0.93, 1))
    ax.zaxis.pane.set_facecolor((0.93, 0.92, 0.90, 1))
    ax.xaxis.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.yaxis.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.zaxis.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.grid(False)
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlim(-220, 220)
    ax.set_ylim(-220, 220)
    ax.set_zlim(0, 160)
    try:
        ax.set_box_aspect((400, 400, 160))
    except Exception:
        pass
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.tick_params(labelsize=7)


def render_iso(frame_parts, tracks):
    fig = plt.figure(figsize=(11.2, 10.0))
    fig.patch.set_facecolor(CREAM)
    ax = fig.add_subplot(111, projection="3d")
    n = 0
    for name, p in frame_parts.items():
        col = ZINC if name.startswith("bracket") else (POSTC if name.startswith("post") and P.POST_MODE == "printed" else ALU)
        n += add_mesh(ax, p, col, tol=0.40 if not name.startswith("bracket") else 0.55)
    for name, t in tracks.items():
        n += add_mesh(ax, t, QUAD_COLORS[name], tol=0.6)
    print(f"  iso triangles: {n}")
    _style_3d(ax, elev=22, azim=-52)
    ax.set_zlim(0, 125)
    try:
        ax.set_box_aspect((400, 400, 125))
    except Exception:
        pass
    ax.set_title("v2.4  ·  track in the 400 × 400 × 100 mm frame: 4 sticks, 2 saw cuts, 4 printed posts",
                 fontsize=13, color=INK, pad=8)
    for lab, sx, sy in (("NE", 1, 1), ("NW", -1, 1), ("SW", -1, -1), ("SE", 1, -1)):
        ax.text(sx * 175, sy * 175, 118, lab, color=QUAD_COLORS[lab],
                fontsize=9, ha="center", va="bottom", zorder=20, clip_on=False)
    ax.text(0, 195, 118, "N  (+Y)", color=INK, fontsize=8, ha="center", clip_on=False)
    # SE sits on the near corner and often projects off the 3D canvas;
    # a colour key keeps all four names readable.
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(facecolor=QUAD_COLORS[n], edgecolor="none", label=n)
                        for n in ("NE", "NW", "SW", "SE")],
               loc="lower right", bbox_to_anchor=(0.99, 0.01),
               frameon=False, fontsize=9, handlelength=1.1,
               labelcolor=INK)
    fig.subplots_adjust(left=0.04, right=0.98, bottom=0.04, top=0.93)
    path = RENDERS / "frame_iso.png"
    fig.savefig(path, dpi=160, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


def _draw_2020_top(ax, x0, y0, x1, y1, along):
    """Top-view 20 mm extrusion band with a centre slot line."""
    ax.add_patch(Rectangle((min(x0, x1), min(y0, y1)),
                           abs(x1 - x0), abs(y1 - y0),
                           facecolor=ALU, edgecolor=INK, lw=0.6, zorder=2))
    # slot centreline
    if along == "x":
        mid = (y0 + y1) / 2.0
        ax.plot([x0, x1], [mid, mid], color=ALU_DK, lw=1.0, zorder=3)
    else:
        mid = (x0 + x1) / 2.0
        ax.plot([mid, mid], [y0, y1], color=ALU_DK, lw=1.0, zorder=3)


def _draw_2020_end(ax, cx, cy, size=20):
    """Top-view of a 2020 post: square with a + of slots and a bore."""
    ax.add_patch(Rectangle((cx - size/2, cy - size/2), size, size,
                           facecolor=ALU, edgecolor=INK, lw=0.7, zorder=4))
    # four slot openings
    s, lip, cav = 6.0, 1.8, 11.0
    # simple + mark for the slots
    ax.plot([cx - 8.2, cx + 8.2], [cy, cy], color=ALU_DK, lw=1.2, zorder=5)
    ax.plot([cx, cx], [cy - 8.2, cy + 8.2], color=ALU_DK, lw=1.2, zorder=5)
    ax.add_patch(Circle((cx, cy), 2.6, facecolor=CREAM, edgecolor=ALU_DK, lw=0.5, zorder=5))


def _project_xy_up(ax, shape, color, tol=0.7, zorder=6, alpha=0.96):
    """Top-down: only upward-facing triangles, so walls don't smear."""
    from matplotlib.collections import PolyCollection
    tris = mesh(shape, tol)
    if len(tris) == 0:
        return
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    keep = n[:, 2] > 0.15
    xy = tris[keep][:, :, :2]
    rgb = mcolors.to_rgb(color)
    # Same-color hairline edges close tessellation cracks in the floors.
    coll = PolyCollection(xy, facecolors=rgb, edgecolors=rgb,
                          linewidths=0.25, alpha=alpha, zorder=zorder)
    ax.add_collection(coll)


def render_corner(frame_parts, tracks, azim=42, fname="frame_corner_detail.png", title=None):
    """Close-up of the NE corner: H-ring butt, printed post, brackets, track pads."""
    fig = plt.figure(figsize=(9.4, 8.2))
    fig.patch.set_facecolor(CREAM)
    ax = fig.add_subplot(111, projection="3d")
    for name, p in frame_parts.items():
        bb = p.val().BoundingBox()
        if bb.xmax < 110 or bb.ymax < 110 or bb.xmin < -30 and False:
            continue
        col = ZINC if name.startswith("bracket") else (POSTC if name.startswith("post") and P.POST_MODE == "printed" else ALU)
        if bb.xmax < 130 or bb.ymax < 130:
            continue
        add_mesh(ax, p, col, tol=0.3)
    tris = mesh(tracks["NE"], 0.5)
    cen = tris.mean(axis=1)
    keep = (cen[:, 0] > 150) & (cen[:, 1] > 150)      # only the corner arm and pads
    tris = tris[keep]
    ax.add_collection3d(Poly3DCollection(list(tris), facecolors=shade(tris, QUAD_COLORS["NE"]),
                                         edgecolors="none", linewidths=0))
    _style_3d(ax, elev=20, azim=azim)
    ax.set_xlim(130, 205)
    ax.set_ylim(130, 205)
    ax.set_zlim(0, 105)
    try:
        ax.set_box_aspect((75, 75, 105))
    except Exception:
        pass
    ax.set_title(title or "NE corner from outside  ·  400 mm rail (uncut) under the printed post",
                 fontsize=10, color=INK, pad=6)
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.03, top=0.9)
    path = RENDERS / fname
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


def render_top(tracks):
    fig, ax = plt.subplots(figsize=(9.4, 9.6))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    H, e, inn = P.FRAME_HALF, P.EXT, P.FRAME_INNER
    _draw_ring(ax)

    # Real track geometry (floors, rails, corner arms, T-tongues)
    for name, t in tracks.items():
        _project_xy_up(ax, t, QUAD_COLORS[name], tol=0.7, zorder=6)
        q = QUADS[name]
        m0, m1 = q["m0"], q["m1"]
        t1, t2 = m0, m1 if m1 > m0 else m1 + 360.0
        mid = (t1 + (t2 - t1) / 2.0) % 360.0
        ax.text(130 * math.cos(math.radians(mid)),
                130 * math.sin(math.radians(mid)),
                name, ha="center", va="center", fontsize=12,
                color="white", zorder=9)

    ax.annotate("N", xy=(0, 242), xytext=(0, 222),
                ha="center", va="center", fontsize=10, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK))
    ax.set_aspect("equal")
    ax.set_xlim(-240, 240)
    ax.set_ylim(-240, 250)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_title("v2.4  ·  top view  ·  track seated in the 2020 T-slot frame")
    fig.tight_layout()
    path = RENDERS / "frame_top.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


# ---------- dimensioned drawing ----------
def _dim_h(ax, x0, x1, y, text, side=1, span=14, fs=8, color=INK):
    """Horizontal dimension at a given y, arrows between x0 and x1."""
    y1 = y + side * span
    ax.plot([x0, x0], [y, y1], color=color, lw=0.5, clip_on=False)
    ax.plot([x1, x1], [y, y1], color=color, lw=0.5, clip_on=False)
    ax.annotate("", xy=(x0, y1), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>", color=color, lw=0.7,
                                mutation_scale=9),
                clip_on=False)
    va = "bottom" if side > 0 else "top"
    ax.text((x0 + x1) / 2.0, y1 + side * 2.5, text,
            ha="center", va=va, fontsize=fs, color=color, clip_on=False)


def _dim_v(ax, x, y0, y1, text, side=1, span=14, fs=8, color=INK):
    x1 = x + side * span
    ax.plot([x, x1], [y0, y0], color=color, lw=0.5, clip_on=False)
    ax.plot([x, x1], [y1, y1], color=color, lw=0.5, clip_on=False)
    ax.annotate("", xy=(x1, y0), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>", color=color, lw=0.7,
                                mutation_scale=9),
                clip_on=False)
    ax.text(x1 + side * 2.5, (y0 + y1) / 2.0, text,
            ha="left" if side > 0 else "right", va="center",
            fontsize=fs, color=color, rotation=90 if False else 0,
            clip_on=False)


def _front_elevation(ax):
    """Front view (looking +Y): X horizontal, Z vertical."""
    H, e, inn = P.FRAME_HALF, P.EXT, P.FRAME_INNER
    z0, z1 = P.POST_Z0, P.POST_Z1
    ax.add_patch(Rectangle((-H, 0), 2 * H, e, facecolor=ALU, edgecolor=INK, lw=0.7))
    ax.plot([-H, H], [e / 2, e / 2], color=ALU_DK, lw=0.9)
    for x0 in (-H, inn):
        ax.add_patch(Rectangle((x0, z0), e, z1 - z0, facecolor=POSTC, edgecolor=INK, lw=0.7))
        ax.plot([x0 + e / 2] * 2, [z0, z1], color=ALU_DK, lw=0.9)
    # Y rails seen end-on at x = +-190 would hide behind the posts; show bracket
    for sx in (-1, 1):
        bx = sx * inn
        ax.add_patch(Rectangle((bx - (3 if sx > 0 else 0), z0), 3, 20,
                               facecolor=ZINC, edgecolor=INK, lw=0.4, zorder=5))
    ax.add_patch(Rectangle((-P.TRACK_R_OUT, 45), 2 * P.TRACK_R_OUT, 54,
                           facecolor=QUAD_COLORS["SW"], edgecolor=INK,
                           lw=0.4, alpha=0.25, zorder=1))
    ax.text(0, 72, "track  (corner pads z 45-65 on the posts)", ha="center", va="center",
            fontsize=8, color=QUAD_COLORS["SW"], alpha=0.95)
    _dim_h(ax, -H, H, P.FRAME_H, "400 mm outer (rail uncut)", side=1, span=36, fs=9)
    _dim_h(ax, -inn, inn, P.FRAME_H, "360 mm inner span", side=1, span=16, fs=8)
    _dim_h(ax, -H, -inn, 0, "20", side=-1, span=12, fs=7)
    _dim_h(ax, inn, H, 0, "20", side=-1, span=12, fs=7)
    _dim_v(ax, H, 0, P.FRAME_H, "100 mm tall", side=1, span=28, fs=9)
    _dim_v(ax, -H, z0, z1, "80 mm post (x4)\nz 20-100", side=-1, span=22, fs=8)
    ax.set_aspect("equal")
    ax.set_xlim(-300, 300)
    ax.set_ylim(-55, 175)
    ax.axis("off")
    ax.set_title("Front elevation  (looking +Y)", fontsize=10, color=INK, loc="left")
    ax.text(0, -50, "2020 EU  ·  6 mm T-slot  ·  M5", ha="center", fontsize=8, color=INK)


def _draw_ring(ax, lab=False):
    """Plan of the H-ring: two 400 mm rails along X, two 360 mm along Y, 4 posts."""
    H, e, inn = P.FRAME_HALF, P.EXT, P.FRAME_INNER
    _draw_2020_top(ax, -H, inn, H, H, "x")          # +Y rail, 400, uncut
    _draw_2020_top(ax, -H, -H, H, -inn, "x")        # -Y rail, 400, uncut
    _draw_2020_top(ax, inn, -inn, H, inn, "y")      # +X rail, 360
    _draw_2020_top(ax, -H, -inn, -inn, inn, "y")    # -X rail, 360
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        cx, cy = sx * (inn + e / 2), sy * (inn + e / 2)
        ax.add_patch(Rectangle((cx - e / 2, cy - e / 2), e, e, facecolor=POSTC,
                               edgecolor=INK, lw=0.7, zorder=4))
        ax.add_patch(Circle((cx, cy), 2.45, facecolor=CREAM, edgecolor=INK, lw=0.4, zorder=5))


def _top_plan(ax):
    H, e, inn = P.FRAME_HALF, P.EXT, P.FRAME_INNER
    _draw_ring(ax)
    from matplotlib.patches import Wedge
    ax.add_patch(Wedge((0, 0), P.TRACK_R_OUT, 0, 360,
                       width=P.TRACK_R_OUT - P.TRACK_R_IN,
                       facecolor=QUAD_COLORS["NE"], edgecolor=INK,
                       lw=0.3, alpha=0.35, zorder=5))
    _dim_h(ax, -H, H, H, "400 mm outer = the +Y and -Y rails, UNCUT", side=1, span=40, fs=9)
    _dim_h(ax, -inn, inn, H, "360 mm inner span", side=1, span=18, fs=8)
    _dim_v(ax, H, -H, H, "400 mm outer", side=1, span=40, fs=9)
    _dim_v(ax, -H, -inn, inn, "360 mm rail\n(cut, x2)", side=-1, span=22, fs=8)
    ax.text(0, -H - 38, "the two X-direction rails run the full 400 and fill the four corners;\n"
            "the two 360 mm Y rails butt between them; the posts stand on the 400 mm rail ends",
            ha="center", va="top", fontsize=8, color=INK)
    ax.annotate("N", xy=(0, 55), xytext=(0, 0),
                ha="center", va="center", fontsize=9, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK))
    ax.set_aspect("equal")
    ax.set_xlim(-300, 300)
    ax.set_ylim(-300, 300)
    ax.axis("off")
    ax.set_title("Top plan", fontsize=10, color=INK, loc="left")


def render_dimensioned():
    fig = plt.figure(figsize=(12.2, 11.0))
    fig.patch.set_facecolor(CREAM)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 0.95],
                          width_ratios=[1.55, 0.9], hspace=0.18, wspace=0.08)
    ax_top = fig.add_subplot(gs[0, :])
    ax_front = fig.add_subplot(gs[1, 0])
    ax_list = fig.add_subplot(gs[1, 1])
    for a in (ax_top, ax_front, ax_list):
        a.set_facecolor(CREAM)
    _top_plan(ax_top)
    _front_elevation(ax_front)
    ax_list.axis("off")
    ax_list.set_xlim(0, 1)
    ax_list.set_ylim(0, 1)
    box = (
        "CUT LIST  (owned 400 mm sticks)\n"
        "2020 EU T-slot, 6 mm slot\n"
        "\n"
        "  2 x 400   UNCUT  rails along X\n"
        "  2 x 360   CUT    rails along Y\n"
        "  ─────────────────────────────\n"
        "  4 sticks used, 2 saw cuts\n"
        "  (one 40 mm cut off each 360)\n"
        "\n"
        "  4 x post  PRINTED (PETG), 80\n"
        "    mm, upright, no support\n"
        "  (alu 80 mm post: +4 cuts)\n"
        "\n"
        "Hardware (see README)\n"
        "  8 x 90° corner brackets\n"
        "  32 x M5x8, 32 x M5 T-nuts\n"
        "  + track: 8 x M5x20, 8 T-nuts\n"
        "  + weigh 16, deck 8 T-nuts\n"
        "    in the bottom-rail slots"
    )
    ax_list.text(0.04, 0.96, box, ha="left", va="top", fontsize=8.2,
                 color=INK, family="monospace", linespacing=1.35,
                 bbox=dict(boxstyle="round,pad=0.55", facecolor="white",
                           edgecolor=INK, lw=0.6, alpha=0.97))
    fig.suptitle("v2.4  ·  2020 T-slot frame (H-ring, t92)  ·  dimensions (mm)",
                 fontsize=13, color=INK)
    fig.subplots_adjust(left=0.04, right=0.98, top=0.93, bottom=0.03)
    path = RENDERS / "frame_dimensioned.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


CUT_LIST_MD = '''
## 2020 cut list and hardware (t92, H-ring frame)

European-standard **2020 T-slot** (6 mm slot opening, M5 T-nuts), the
400 mm sticks Jim already owns (BOM: "2020 400 mm x12"; the v2.2 notes
earmark two of them for the stir spine and head rail, which still leaves
ten). Outer envelope still **400 x 400 x 100 mm**, inner clear span still
**360 mm**, every inner face still at +-180 mm, so the printed track,
weigh stations and deck pack are untouched.

| Qty | Piece | Length | Saw cuts |
|---:|---|---:|---:|
| 2 | rail along X at y = +-190 (bottom, z 0-20) | **400 mm, UNCUT** | 0 |
| 2 | rail along Y at x = +-190 (bottom, z 0-20), butted between the X rails | **360 mm** | 1 each (40 mm off one end) |
| 4 | corner post, 20 x 20, z 20-100, on the ends of the 400 mm rails | **80 mm, PRINTED** (`frame_post_printed`) | 0 |
| | **Total** | **4 sticks, 2 saw cuts** | **2** |

The two 400 mm rails run the full 400 mm and fill the four corner squares;
the 360 mm rails are the only cut. The 40 mm offcuts are scrap (or spare
T-nut sliders). There is no top ring: nothing in the track, weigh or deck
pack attaches to one. A top ring is an option (+2 cuts, +4 sticks, +8
brackets, posts shortened to 60 mm: set `TOP_RING = True` in `params.py`).

Hardware (frame only):

| Item | Qty | Notes |
|---|---:|---|
| 2020 90 deg corner bracket, 20 mm legs, 2 holes per leg | 8 | one per post per rail: floor leg on the rail top, wall leg on the post's inner face at z 20-40 (below the track pads at z 45-65) |
| M5 x 8 socket or button cap | 32 | 4 per bracket |
| M5 T-nut (drop-in or slide-in) | 32 | 2 in each rail top slot, 2 in each post slot per bracket |
| `frame_post_printed` (PETG, upright) | 4 | thread-forming M5 4.9 mm bore through each post if you want a top screw later |

Already counted elsewhere and unchanged: track pads 8 x M5x20 + 8 T-nuts
(post slots), weigh bases 16 x M5x10 + 16 T-nuts and deck yoke pads
8 x M5x16 + 8 T-nuts (all in the bottom rails' inner slots).

Alternative (all aluminium): swap the printed posts for 80 mm aluminium
posts (+4 saw cuts, 1 more stick). Check the track tongues first: the
10 x 3 mm hammer in the track corner tabs clips the diagonal web of a
real 2020 slot (CAD: 48 mm3 per post with a 45 deg cavity). The printed post has
a cavity cut to the hammer, so nothing needs filing.
'''


def update_readme():
    text = README.read_text()
    # Replace the short "Construction (corner brackets...)" paragraph and
    # the following table plus the join sentence, by inserting the cut list
    # after "Frame assumptions" intro and trimming the duplicated table.
    start = text.find("Construction (corner brackets, no corner cubes):")
    end = text.find("The track ring (outer radius 168 mm")
    if start == -1 or end == -1:
        if "## 2020 cut list and hardware" not in text:
            text = text.replace("## How the four pieces split",
                                CUT_LIST_MD + "\n## How the four pieces split")
            README.write_text(text)
            print("  README: appended cut list (anchor not found, used fallback)")
        else:
            # replace existing cut-list section
            s2 = text.find("## 2020 cut list and hardware")
            e2 = text.find("\n## ", s2 + 10)
            text = text[:s2] + CUT_LIST_MD.strip() + "\n" + (text[e2:] if e2 != -1 else "")
            README.write_text(text)
            print("  README: replaced existing cut-list section")
        return
    text = text[:start] + CUT_LIST_MD.strip() + "\n\n" + text[end:]
    README.write_text(text)
    print("  README updated with cut list")


def update_zip():
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for folder, arc in ((STEP, "step"), (STL, "stl"), (RENDERS, "renders")):
            if not folder.exists():
                continue
            for f in sorted(folder.glob("*")):
                z.write(f, f"cocktail-machine/cad/v24_2020/{arc}/{f.name}")
        z.write(README, "cocktail-machine/cad/v24_2020/README.md")
        for f in sorted(ROOT.glob("*.py")):
            z.write(f, f"cocktail-machine/cad/v24_2020/{f.name}")
    print(f"  zip {ZIP_PATH}  {ZIP_PATH.stat().st_size/1e6:.2f} MB")


def main():
    import sys
    only = "--renders-only" in sys.argv
    _setup_font()
    print("== frame ==")
    frame_parts = make_frame()
    print(f"  {len(frame_parts)} frame parts")
    print("== tracks ==")
    tracks = load_tracks()
    if not only:
        print("== assembly STEP ==")
        export_assembly(frame_parts, tracks)
        print("== printed post ==")
        export_post()
    print("== renders ==")
    render_iso(frame_parts, tracks)
    render_corner(frame_parts, tracks)
    render_corner(frame_parts, tracks, azim=-138, fname="frame_corner_inside.png",
                  title="NE corner from inside  ·  360 mm rail butted, two brackets, track pads on the post faces")
    render_top(tracks)
    render_dimensioned()
    print("== README + zip ==")
    # t92: README is edited by hand (the cut-list section sits above other
    # tables), so update_readme() is no longer called here.
    update_zip()
    print("done")


if __name__ == "__main__":
    main()
