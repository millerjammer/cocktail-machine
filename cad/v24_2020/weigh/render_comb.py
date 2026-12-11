"""Close-up renders of the comb rail/pad interface at the pour station."""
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
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle, FancyBboxPatch
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors
from matplotlib import font_manager

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import params as P
from profile import z_lane

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
PARENT_STEP = HERE.parent / "step"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")
CREAM, INK = "#F6F3EC", "#1C2428"
TEAL, ORANGE, ALU = "#1B8A8C", "#C47A12", "#C4C8CC"
WHEEL = "#3A3F44"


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


def shade(tris, color, light=np.array([0.35, -0.25, 0.90])):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    light = light / np.linalg.norm(light)
    ndotl = np.clip(n @ light, 0.0, 1.0)
    rgb = np.array(mcolors.to_rgb(color))
    return np.clip(rgb * (0.28 + 0.72 * ndotl)[:, None], 0, 1)


def _to_local(pts_xyz, mach_deg, r_ref):
    """World XY -> local (radial, tangent) about the station ray, mm."""
    th = math.radians(mach_deg)
    c, s = math.cos(th), math.sin(th)
    x, y = pts_xyz[..., 0], pts_xyz[..., 1]
    # radial / tangent components relative to origin, then subtract r_ref
    rad = x * c + y * s
    tan = -x * s + y * c
    out = np.empty_like(pts_xyz)
    out[..., 0] = rad - r_ref
    out[..., 1] = tan
    out[..., 2] = pts_xyz[..., 2]
    return out


def render_top(track, frame):
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    mach = P.proc_to_machine(st["proc"])  # 180°
    r_ref = P.RG  # 134
    # Tessellate and keep upward faces near the rail top
    zmin = 80.0
    chunks = []
    for shape, color, zorder in ((track, TEAL, 3), (frame, ORANGE, 4)):
        tris = mesh(shape, 0.30)
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        zc = tris[:, :, 2].mean(axis=1)
        keep = (n[:, 2] > 0.15) & (zc > zmin)
        loc = _to_local(tris[keep], mach, r_ref)
        chunks.append((loc, color, zorder))

    fig, ax = plt.subplots(figsize=(10.4, 7.2))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    for loc, color, zorder in chunks:
        xy = loc[:, :, :2]
        # local x = radial (outward to the right if we flip?), 
        # I want travel horizontal and inner lane at the bottom.
        # local x (radial, 114-154 -> -20 to +20 about 134), y = tangent.
        # Plot travel on X of the figure, radial on Y of the figure
        # (inner at bottom): fig_x = local_y, fig_y = -local_x  wait
        # local x = r - 134, inner IL is -20, outer OT is +20.
        # fig: X = travel (local y), Y = local x (inner bottom? or outer top)
        # Convention: outer at the top of the page (larger r up).
        plot = np.stack([loc[:, :, 1], loc[:, :, 0]], axis=-1)
        rgb = mcolors.to_rgb(color)
        ax.add_collection(PolyCollection(
            plot, facecolors=rgb, edgecolors=rgb, linewidths=0.15,
            alpha=0.96, zorder=zorder))

    # Lane centre guidelines and labels
    for lane, r in P.LANES.items():
        y = r - r_ref
        ax.axhline(y, color=INK, lw=0.3, ls=":", alpha=0.35, zorder=2)
        lead = lane in ("IL", "OL")
        # pad centre along travel
        dproc = P.ALPHA if lead else -P.ALPHA
        # y_tangent of pad centre ≈ r * dproc_rad, but from station
        # station is at local y=0 (proc 90 / mach 180). pad at r * tan(dproc)
        # polar: s = r * radians(dproc)
        s = r * math.radians(dproc)
        ax.text(s, y + 5.2, lane, ha="center", va="bottom",
                color=INK, fontsize=8, zorder=8)

    # Dimension one interface (IL, exit side of pad = +s for lead)
    r_il = P.LANES["IL"]
    s_il = r_il * math.radians(P.ALPHA)
    y_il = r_il - r_ref
    # tip gap at s_il+18 to s_il+19
    ax.annotate(
        "1.0 mm tip gap",
        xy=(s_il + 18.5, y_il), xytext=(s_il + 28, y_il + 14),
        fontsize=8, color=INK,
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7),
        zorder=9,
    )
    ax.annotate(
        "8 mm fingers, 7 mm overlap",
        xy=(s_il + 14, y_il), xytext=(s_il + 8, y_il + 16),
        fontsize=8, color=INK,
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7),
        zorder=9,
    )
    # isolation callout at mid-finger of IL
    ax.annotate(
        "1.2 mm isolation",
        xy=(s_il + 14, y_il + 1.3), xytext=(s_il - 6, y_il + 14),
        fontsize=8, color=INK,
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7),
        zorder=9,
    )

    ax.set_aspect("equal")
    ax.set_xlim(-55, 55)
    ax.set_ylim(-28, 34)
    ax.set_xlabel("Travel along the lane  (mm, pour at 0)", color=INK, fontsize=9)
    ax.set_ylabel("Radial  (mm from 134 mm mid-track)", color=INK, fontsize=9)
    ax.tick_params(colors=INK, labelsize=8)
    for spn in ax.spines.values():
        spn.set_color("#B8B4AC")
    ax.set_title("Pour station  ·  rail / pad comb on all four lanes   (top view)",
                 color=INK, fontsize=13, pad=10)
    handles = [
        Line2D([0], [0], color=TEAL, lw=8, label="Track (rail teeth)"),
        Line2D([0], [0], color=ORANGE, lw=8, label="Weigh-frame pads"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8,
              labelcolor=INK)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.text(0.5, 0.012,
             "Lead pads (IL, OL) sit ahead of the station; trail pads (IT, OT) sit behind, 18.8° apart.",
             ha="center", va="bottom", color=INK, fontsize=7.5)
    path = RENDERS / "weigh_comb_top.png"
    fig.savefig(path, dpi=170, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


def _wheel_circle(ax, s, z_contact, r=8.0, **kw):
    c = Circle((s, z_contact + r), r, fill=False, **kw)
    ax.add_patch(c)
    # bore 5 mm
    ax.add_patch(Circle((s, z_contact + r), 2.5, fill=False, **kw))
    ax.plot([s, s], [z_contact + r - 2.5, z_contact + r + 2.5], **kw)
    ax.plot([s - 2.5, s + 2.5], [z_contact + r, z_contact + r], **kw)


def _rail_pad_section(ax, title, x_off, st_proc, lane="IL"):
    """2D section along one lane: travel vs z, at a given radial offset."""
    r = P.LANES[lane]
    lead = lane in ("IL", "OL")
    proc_pad = (st_proc + (P.ALPHA if lead else -P.ALPHA)) % 360.0
    zpad = z_lane(lane, proc_pad)

    # sample cam
    ss = np.linspace(-28, 28, 200)
    zs = [z_lane(lane, (proc_pad + math.degrees(s / r)) % 360.0) for s in ss]

    # Draw support regions theoretically (and as a backdrop)
    # Rail body: |s| >= 19, width full; rail teeth at |x| in [1.9,3.5] for 11<=|s|<=19
    # Pad body: |s|<=10, |x|<=3.5; pad finger |x|<=0.7, 10<=|s|<=18
    rail_h = 3.0  # visual thickness of the running surface
    def band(s0, s1, zfun, color, label=None):
        # zfun(s) top
        xs = np.linspace(s0, s1, 40)
        zt = [zfun(s) for s in xs]
        zb = [z - rail_h for z in zt]
        poly = list(zip(xs, zt)) + list(zip(xs[::-1], zb[::-1]))
        ax.fill(*zip(*poly), color=color, linewidth=0, zorder=3, label=label)

    def zcam(s):
        return z_lane(lane, (proc_pad + math.degrees(s / r)) % 360.0)

    # Always show the cam as a thin reference
    ax.plot(ss, zs, color="#B8B4AC", lw=0.6, ls="--", zorder=2)

    # Regions present at this x_off
    xa = abs(x_off)
    # rail body outside the window
    if xa <= 3.5:
        band(-28, -19, zcam, TEAL)
        band(19, 28, zcam, TEAL)
    # rail teeth
    if 1.9 <= xa <= 3.5:
        band(-19, -11, zcam, TEAL)
        band(11, 19, zcam, TEAL)
    # pad body
    if xa <= 3.5:
        band(-10, 10, lambda s: zpad, ORANGE)
    # pad fingers
    if xa <= 0.7:
        band(-18, -10, zcam, ORANGE)
        band(10, 18, zcam, ORANGE)

    # mark gaps
    for s0, s1 in ((-19, -18), (18, 19), (-11, -10), (10, 11)):
        # only the gaps that exist on this section
        if xa <= 0.7 and abs((s0+s1)/2) > 14:
            # pad-tooth tip gap
            ax.axvspan(s0, s1, color="#E8C4A0", alpha=0.45, zorder=1)
        if 1.9 <= xa <= 3.5 and abs((s0+s1)/2) < 12:
            ax.axvspan(s0, s1, color="#E8C4A0", alpha=0.45, zorder=1)

    # One wheel per panel: mid-overlap on the rail-tooth line (x=2.7),
    # tip-gap crossing on the centreline (x=0).
    if abs(x_off) < 0.5:
        z_gap = zcam(18.5)
        _wheel_circle(ax, 18.5, z_gap, 8.0, color=WHEEL, lw=1.3, zorder=6)
        ax.annotate("1.0 mm tip gap", xy=(18.5, z_gap),
                    xytext=(22, z_gap - 5), fontsize=7, color=INK,
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.6))
    else:
        z_ol = zcam(14.5)
        _wheel_circle(ax, 14.5, z_ol, 8.0, color=WHEEL, lw=1.3, zorder=6)
        ax.annotate("7 mm overlap", xy=(14.5, z_ol),
                    xytext=(20, z_ol - 5), fontsize=7, color=INK,
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.6))

    ax.set_xlim(-28, 32)
    ax.set_ylim(zpad - 8, zpad + 22)
    ax.set_aspect("equal")
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel("Travel along IL (mm, pad centre at 0)", color=INK, fontsize=8)
    ax.set_ylabel("z (mm)", color=INK, fontsize=8)
    ax.tick_params(colors=INK, labelsize=7)
    for spn in ax.spines.values():
        spn.set_color("#B8B4AC")
    ax.set_facecolor(CREAM)


def render_section():
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    fig, axes = plt.subplots(2, 1, figsize=(10.0, 8.4), sharex=False)
    fig.patch.set_facecolor(CREAM)
    _rail_pad_section(
        axes[0],
        "Centreline of IL  ·  the pad finger (orange) meets the rail (teal) at a 1.0 mm tip gap",
        x_off=0.0, st_proc=st["proc"], lane="IL")
    _rail_pad_section(
        axes[1],
        "Rail-tooth line of IL (1.6 mm tooth at the outer edge)  ·  7 mm overlap, 1.0 mm gap at the pad body",
        x_off=2.7, st_proc=st["proc"], lane="IL")
    # shared legend
    handles = [
        Line2D([0], [0], color=TEAL, lw=8, label="Rail / rail teeth"),
        Line2D([0], [0], color=ORANGE, lw=8, label="Pad / pad finger"),
        Line2D([0], [0], color=WHEEL, lw=1.3, label="625ZZ wheel, 16 mm OD"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8, labelcolor=INK, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Pour  ·  wheel on the comb seam  (IL section, true scale)",
                 color=INK, fontsize=13)
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    path = RENDERS / "weigh_comb_section.png"
    fig.savefig(path, dpi=170, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)
    return path


def main():
    _setup_font()
    RENDERS.mkdir(exist_ok=True)
    print("loading track_NW + pour frame (world coordinates)")
    track = importers.importStep(str(PARENT_STEP / "track_NW.step"))
    from parts import make_frame
    st = next(s for s in P.STATIONS if s["name"] == "pour")
    frame = make_frame(st, for_print=False)
    render_top(track, frame)
    render_section()
    print("done")


if __name__ == "__main__":
    main()
