"""Close-ups of the long pads that fill the printed track windows."""
from __future__ import annotations
import math, sys
from pathlib import Path
import cadquery as cq
from cadquery import importers
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib import colors as mcolors, font_manager

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P
import wparams as W
from profile import z_lane
from parts import make_frame, make_cell, make_base, make_spacer, place_cell, place_base, place_spacer_m4, place_spacer_m5, station_origin
import wparams as W2

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
PARENT_STEP = HERE.parent / "step"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")
CREAM, INK = "#F6F3EC", "#1C2428"
TEAL, ORANGE, ALU, WHEEL = "#1B8A8C", "#C47A12", "#C4C8CC", "#3A3F44"


def _setup_font():
    try:
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def mesh(shape, tol=0.35):
    shp = shape.val() if hasattr(shape, "val") else shape
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
    f = np.asarray(faces, int)
    return v[f]


def _to_local(pts, mach, r_ref):
    th = math.radians(mach)
    c, s = math.cos(th), math.sin(th)
    x, y = pts[..., 0], pts[..., 1]
    out = np.empty_like(pts)
    out[..., 0] = x * c + y * s - r_ref
    out[..., 1] = -x * s + y * c
    out[..., 2] = pts[..., 2]
    return out


def render_top(track, frame):
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    mach = P.proc_to_machine(st["proc"])
    r_ref = P.RG
    fig, ax = plt.subplots(figsize=(10.4, 7.2))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    for shape, color, zorder in ((track, TEAL, 3), (frame, ORANGE, 4)):
        tris = mesh(shape, 0.30)
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        zc = tris[:, :, 2].mean(axis=1)
        keep = (n[:, 2] > 0.15) & (zc > 80)
        loc = _to_local(tris[keep], mach, r_ref)
        plot = np.stack([loc[:, :, 1], loc[:, :, 0]], axis=-1)
        rgb = mcolors.to_rgb(color)
        ax.add_collection(PolyCollection(plot, facecolors=rgb, edgecolors=rgb,
                                         linewidths=0.15, alpha=0.96, zorder=zorder))
    for lane, r in P.LANES.items():
        y = r - r_ref
        ax.axhline(y, color=INK, lw=0.3, ls=":", alpha=0.35, zorder=2)
        ax.text(0, y + 5.0, lane, ha="center", va="bottom", color=INK, fontsize=8, zorder=8)
    # callouts on IL +s end
    r_il = P.LANES["IL"]
    ax.annotate("1.8 mm gap", xy=(35.0, r_il - r_ref), xytext=(44, r_il - r_ref + 12),
                fontsize=8, color=INK, arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7), zorder=9)
    ax.annotate("pad follows the cam\n(~69 mm, full window)",
                xy=(10, r_il - r_ref), xytext=(16, r_il - r_ref + 16),
                fontsize=8, color=INK, arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7), zorder=9)
    ax.set_aspect("equal")
    ax.set_xlim(-50, 55)
    ax.set_ylim(-28, 34)
    ax.set_xlabel("Travel along the lane  (mm, pour at 0)", color=INK, fontsize=9)
    ax.set_ylabel("Radial  (mm from 134 mm mid-track)", color=INK, fontsize=9)
    ax.tick_params(colors=INK, labelsize=8)
    for spn in ax.spines.values():
        spn.set_color("#B8B4AC")
    ax.set_title("Pour station  ·  long pads filling the printed windows   (top view)",
                 color=INK, fontsize=13, pad=10)
    ax.legend(handles=[
        Line2D([0], [0], color=TEAL, lw=8, label="Printed track"),
        Line2D([0], [0], color=ORANGE, lw=8, label="Weigh-frame pads"),
    ], loc="lower right", frameon=False, fontsize=8, labelcolor=INK)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.text(0.5, 0.012,
             "Each pad fills the 70 mm window minus a 1.5 mm isolation gap at each rail end. Track unchanged.",
             ha="center", va="bottom", color=INK, fontsize=7.5)
    path = RENDERS / "weigh_pads_top.png"
    fig.savefig(path, dpi=170, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


def _wheel(ax, s, zc, **kw):
    ax.add_patch(Circle((s, zc + 8), 8, fill=False, **kw))
    ax.add_patch(Circle((s, zc + 8), 2.5, fill=False, **kw))
    ax.plot([s, s], [zc + 5.5, zc + 10.5], **kw)
    ax.plot([s - 2.5, s + 2.5], [zc + 8, zc + 8], **kw)


def render_section():
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    sp, lane, r = st["proc"], "IL", P.LANES["IL"]
    a, b = W.pad_s_range(lane, r, sp)
    s0, s1 = W.window_s_range(lane, r, sp)
    zpad = z_lane(lane, sp)

    def zcam(s):
        return z_lane(lane, (sp + math.degrees(s / r)) % 360.0)

    fig, ax = plt.subplots(figsize=(10.2, 5.2))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    ss = np.linspace(-40, 40, 200)
    ax.plot(ss, [zcam(s) for s in ss], color="#B8B4AC", lw=0.6, ls="--", zorder=2)
    # rail outside the window
    def band(sa, sb, zfun, color):
        xs = np.linspace(sa, sb, 40)
        zt = [zfun(s) for s in xs]
        zb = [z - 3 for z in zt]
        poly = list(zip(xs, zt)) + list(zip(xs[::-1], zb[::-1]))
        ax.fill(*zip(*poly), color=color, linewidth=0, zorder=3)
    band(-40, s0, zcam, TEAL)
    band(s1, 40, zcam, TEAL)
    band(a, b, zcam, ORANGE)
    ax.axvspan(s0, a, color="#E8C4A0", alpha=0.45, zorder=1)
    ax.axvspan(b, s1, color="#E8C4A0", alpha=0.45, zorder=1)
    _wheel(ax, b + 0.9, zcam(b + 0.9), color=WHEEL, lw=1.3, zorder=6)
    ax.annotate("1.8 mm gap", xy=((b + s1) / 2, zcam(b)),
                xytext=(b + 8, zcam(b) - 6), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.6))
    ax.annotate("pad top follows the cam", xy=(10, zcam(10)),
                xytext=(-8, zcam(10) + 14), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.6))
    ax.set_xlim(-40, 44)
    ax.set_ylim(zpad - 8, zpad + 22)
    ax.set_aspect("equal")
    ax.set_xlabel("Travel along IL (mm, pour at 0)", color=INK, fontsize=9)
    ax.set_ylabel("z (mm)", color=INK, fontsize=9)
    ax.tick_params(colors=INK, labelsize=8)
    for spn in ax.spines.values():
        spn.set_color("#B8B4AC")
    ax.set_title("Pour  ·  wheel crossing the pad / rail joint  (IL centreline, true scale)",
                 color=INK, fontsize=13, loc="left")
    ax.legend(handles=[
        Line2D([0], [0], color=TEAL, lw=8, label="Printed rail"),
        Line2D([0], [0], color=ORANGE, lw=8, label="Long pad"),
        Line2D([0], [0], color=WHEEL, lw=1.3, label="625ZZ, 16 mm OD"),
    ], loc="lower right", frameon=False, fontsize=8, labelcolor=INK)
    fig.tight_layout()
    path = RENDERS / "weigh_pads_section.png"
    fig.savefig(path, dpi=170, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


def main():
    _setup_font()
    RENDERS.mkdir(exist_ok=True)
    print("loading printed NW + pour frame")
    track = importers.importStep(str(PARENT_STEP / "track_NW.step"))
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    frame = make_frame(st, for_print=False)
    render_top(track, frame)
    render_section()
    print("done")


if __name__ == "__main__":
    main()
