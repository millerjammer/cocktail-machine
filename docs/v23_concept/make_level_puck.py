#!/usr/bin/env python3
"""v2.3 level-ride puck figures.

  v23_level_puck.png
  v23_level_puck_cycle.gif
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import (
    Arc,
    Circle,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    FancyArrowPatch,
)
from PIL import Image

OUT = Path("/workspace/cocktail-machine/docs/v23_concept")

# --- geometry (mm) ---
CUP_RIM, CUP_BASE, CUP_H = 79.4, 44.45, 96.84
PUCK_D, WELL_H, BODY_H = 90.0, 22.0, 28.0
WHEEL_D = 16.0
CHASSIS_H = 8.0  # carriage plate; stack is 2 mm deeper than the single-axle note
TRACK_OFFSET = 40.0  # z_track = z_puck_top - 40
RG, RO, N = 134.0, 196.0, 8
SLEEVE_ID = 93.5
DECK_T = 10.0
WB = 44.0  # wheelbase at Rg, mm
THETA_WB = math.degrees(WB / RG)  # 18.81 deg
ALPHA = THETA_WB / 2.0  # 9.40 deg

# lane centres (mm)
R_IN_LEAD, R_IN_TRAIL = 114.0, 124.0
R_OUT_LEAD, R_OUT_TRAIL = 144.0, 154.0

KNOTS = np.array([
    [0, -6], [6, -6],
    [39, 12], [51, 12],
    [84, 22], [96, 22],
    [129, 14], [141, 14],
    [174, 24], [276, 24],
    [309, 10], [321, 10],
    [354, -6], [360, -6],
], dtype=float)

STATIONS = [
    dict(proc=0,   z=-6,  name="GLASS / LOAD", sub="lowest",            color="#1C8A8A"),
    dict(proc=45,  z=12,  name="ICE",          sub="toward the chute",  color="#2E7BC4"),
    dict(proc=90,  z=22,  name="POUR",         sub="near the nozzle",   color="#C47A12"),
    dict(proc=135, z=14,  name="STIR",         sub="spoon reach",       color="#7A4EA3"),
    dict(proc=180, z=24,  name="PICKUP C",     sub="high plateau",      color="#1F8A4C"),
    dict(proc=225, z=24,  name="PICKUP D",     sub="high plateau",      color="#1F8A4C"),
    dict(proc=270, z=24,  name="PICKUP A",     sub="main grab",         color="#1F8A4C"),
    dict(proc=315, z=10,  name="PICKUP B",     sub="descent",           color="#1F8A4C"),
]

BG, INK, INK_SOFT = "#F6F3EC", "#1C2428", "#5A656C"
MOVES, FIXED = "#1B8A8C", "#C0561A"
LEAD_C, TRAIL_C = "#1B7F8A", "#C0561A"
LEAD_FILL, TRAIL_FILL = "#7EB8BE", "#E0A078"
PLATE, PLATE_EDGE = "#9ED4D6", "#2F7C7E"
PUCK, PUCK_EDGE = "#F4EFE6", "#8A7B66"
CELL_C, RAIL = "#C56A28", "#C9A45A"
CUP_FILL, CUP_EDGE, CUP_RIM_C = "#E7F2F6", "#5E7E86", "#4A6A74"
CHASSIS_C = "#D9C9A8"
FONT = "IBM Plex Sans"


def setup_style():
    plt.rcParams.update({
        "font.family": FONT, "font.size": 9, "text.color": INK,
        "figure.facecolor": BG, "savefig.facecolor": BG, "axes.facecolor": BG,
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def T(ax, x, y, s, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("fontfamily", FONT)
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    kw.setdefault("clip_on", False)
    return ax.text(x, y, s, **kw)


def z_puck_top(deg):
    d = np.asarray(deg, dtype=float) % 360
    return np.interp(d, KNOTS[:, 0], KNOTS[:, 1], period=None)


def z_lead_track(deg):
    return z_puck_top(np.asarray(deg, dtype=float) - ALPHA) - TRACK_OFFSET


def z_trail_track(deg):
    return z_puck_top(np.asarray(deg, dtype=float) + ALPHA) - TRACK_OFFSET


def z_cradle(deg):
    return z_puck_top(deg) - WELL_H


def z_rim(deg):
    return z_cradle(deg) + CUP_H


# ---------------------------------------------------------------------------
# Unrolled dual profile
# ---------------------------------------------------------------------------
def draw_profile(ax):
    ax.set_facecolor("#F3EFE6")
    deg = np.linspace(0, 360, 721)
    zl, zt = z_lead_track(deg), z_trail_track(deg)
    zp, zr = z_puck_top(deg), z_rim(deg)

    for st in STATIONS:
        ax.axvspan(st["proc"] - 22.5, st["proc"] + 22.5,
                   color=st["color"], alpha=0.06, zorder=0)
        ax.axvline(st["proc"], color=st["color"], lw=0.5, alpha=0.45, zorder=1)

    ax.axhline(0, color=PLATE_EDGE, lw=1.1, ls=(0, (3, 2)), zorder=2)
    T(ax, 358, 4.0, "deck top  z = 0", fontsize=6.2, ha="right", va="bottom",
      color=PLATE_EDGE)

    ax.plot(deg, zr, color="#7A3B42", lw=1.0, alpha=0.7, zorder=3)
    ax.plot(deg, zp, color="#2A3A40", lw=1.6, zorder=4)

    ax.fill_between(deg, zt - 5.5, zt, color=TRAIL_FILL, alpha=0.95, zorder=3, linewidth=0)
    ax.plot(deg, zt, color=TRAIL_C, lw=1.35, zorder=4)
    ax.fill_between(deg, zl - 5.5, zl, color=LEAD_FILL, alpha=0.85, zorder=3.2, linewidth=0)
    ax.plot(deg, zl, color=LEAD_C, lw=1.35, zorder=4.2)

    # sample level carriage on the Load -> Ice ramp (centre at 22 deg)
    mid = 22.0
    zc = float(z_puck_top(mid))
    x_f, x_r = mid + ALPHA, mid - ALPHA
    z_ax = zc - TRACK_OFFSET + WHEEL_D / 2  # axle height
    # chassis / puck body, horizontal
    body_top, body_bot = zc, zc - BODY_H
    ax.add_patch(FancyBboxPatch(
        (x_r - 2, body_bot), (x_f - x_r) + 4, BODY_H,
        boxstyle="round,pad=0.15,rounding_size=1.2",
        facecolor=PUCK, edgecolor=PUCK_EDGE, lw=0.8, zorder=6,
    ))
    for xw in (x_r, x_f):
        ax.add_patch(Circle((xw, z_ax), 3.2, facecolor="#D8D2C6",
                            edgecolor="#5A5448", lw=0.5, zorder=6.2))
    ax.plot([x_r, x_f], [z_ax, z_ax], color="#1F8A4C", lw=1.4, zorder=6.3)
    T(ax, mid, body_top + 7, "LEVEL", fontsize=6.2, color="#1F8A4C")

    # ghost: both wheels on the LEADING rail only, offset onto the next ramp
    mid_b = 70.0
    xb_f, xb_r = mid_b + ALPHA, mid_b - ALPHA
    z_f_bad = float(z_lead_track(xb_f)) + WHEEL_D / 2
    z_r_bad = float(z_lead_track(xb_r)) + WHEEL_D / 2
    ax.plot([xb_r, xb_f], [z_r_bad, z_f_bad], color="#8A3040", lw=1.15,
            ls=(0, (2, 1.5)), zorder=6, alpha=0.9)
    ax.add_patch(Circle((xb_r, z_r_bad), 2.6, facecolor="none",
                        edgecolor="#8A3040", lw=0.7, zorder=6, linestyle=(0, (2, 1))))
    ax.add_patch(Circle((xb_f, z_f_bad), 2.6, facecolor="none",
                        edgecolor="#8A3040", lw=0.7, zorder=6, linestyle=(0, (2, 1))))
    T(ax, mid_b, 42, "one shared rail would tilt",
      fontsize=5.8, color="#8A3040")
    ax.plot([mid_b, mid_b], [(z_f_bad + z_r_bad) / 2 + 2, 36], color="#8A3040",
            lw=0.5, zorder=5)

    # phase-shift callout in the open mid-band, not on the rails
    T(ax, 210, 40, "trailing rail  =  leading rail  shifted  18.8 deg",
      fontsize=6.2, color=TRAIL_C)
    ax.annotate("", xy=(210, float(z_trail_track(210)) + 2),
                xytext=(210, 36),
                arrowprops=dict(arrowstyle="-", color=TRAIL_C, lw=0.6))

    T(ax, 22, 42, "13.1 deg up", fontsize=6.0, color=FIXED)
    ax.plot([22, 22], [18, 36], color=FIXED, lw=0.5, zorder=5)
    T(ax, 338, 42, "11.7 deg down", fontsize=6.0, color=FIXED)
    ax.plot([338, 338], [8, 36], color=FIXED, lw=0.5, zorder=5)

    z_off = {0: -8, 45: 8, 90: 8, 135: -8, 180: 8, 225: 8, 270: 8, 315: 8}
    for st in STATIONS:
        T(ax, st["proc"], st["z"] + z_off[st["proc"]],
          f"{st['z']:+.0f} mm", fontsize=6.2, color="#2A3A40")
        T(ax, st["proc"], 128, st["name"], fontsize=7.0, color=st["color"])
        T(ax, st["proc"], 120, st["sub"], fontsize=5.8, color=INK_SOFT)

    ax.annotate("", xy=(276, 50), xytext=(174, 50),
                arrowprops=dict(arrowstyle="<->", color="#1F8A4C", lw=1.1,
                                mutation_scale=8), zorder=6)
    T(ax, 225, 57, "high unload plateau  ·  135 deg  ·  cup stays level here too",
      fontsize=6.4, color="#1F8A4C")

    ax.set_xlim(-4, 364)
    ax.set_ylim(-68, 140)
    ax.set_yticks([-50, -25, 0, 25, 50, 75, 100])
    ax.set_xticks([s["proc"] for s in STATIONS] + [360])
    names = []
    for s in STATIONS:
        names.append("LOAD" if s["proc"] == 0 else (
            s["name"] if "PICKUP" in s["name"] else s["name"].split()[0]))
    ax.set_xticklabels(names + ["LOAD"])
    for lab in ax.get_xticklabels():
        lab.set_fontsize(6.2)
        lab.set_color(INK_SOFT)
    ax.set_ylabel("z  (mm)   ·   deck top = 0", fontsize=7.5, color=INK_SOFT)
    ax.tick_params(axis="y", labelsize=6.5, colors=INK_SOFT)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#C8C3B8")
    ax.spines["bottom"].set_color("#C8C3B8")
    handles = [
        plt.Line2D([0], [0], color=LEAD_C, lw=2.2, label="leading track"),
        plt.Line2D([0], [0], color=TRAIL_C, lw=2.2, label="trailing track"),
        plt.Line2D([0], [0], color="#2A3A40", lw=1.6, label="puck top (centre)"),
        plt.Line2D([0], [0], color="#7A3B42", lw=1.0, label="cup rim"),
        plt.Line2D([0], [0], color=PLATE_EDGE, lw=1.1, ls=(0, (3, 2)), label="deck top"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, fontsize=6.2,
              facecolor="#FFFCF6", edgecolor="#D0CBC1", framealpha=0.95,
              bbox_to_anchor=(1.0, 0.02))
    T(ax, 4, 140, "Unrolled cam   ·   two rails,  same shape,  shifted by the 18.8 deg wheelbase   ·   true scale in z",
      fontsize=6.8, ha="left", va="bottom", color=INK_SOFT)


# ---------------------------------------------------------------------------
# Carriage top view (local, developed)
# ---------------------------------------------------------------------------
def draw_carriage_top(ax):
    ax.set_facecolor("#F3EFE6")
    # x = tangential (motion to the right), y = radius (outer at the top)
    # origin at puck centre, r = 134 at y=0
    # lanes relative to Rg
    lanes = [
        (R_IN_LEAD - RG, LEAD_FILL, LEAD_C, "inner lead  114"),
        (R_IN_TRAIL - RG, TRAIL_FILL, TRAIL_C, "inner trail  124"),
        (R_OUT_LEAD - RG, LEAD_FILL, LEAD_C, "outer lead  144"),
        (R_OUT_TRAIL - RG, TRAIL_FILL, TRAIL_C, "outer trail  154"),
    ]
    for y, fill, edge, _ in lanes:
        ax.add_patch(Rectangle((-80, y - 3.5), 160, 7,
                               facecolor=fill, edgecolor=edge, lw=0.5, zorder=1))

    # parallelogram chassis: front axle at x=+22, rear at x=-22
    xf, xr = WB / 2, -WB / 2
    # front axle wheels at r 114 and 144; rear at 124 and 154
    front = [(xf, R_IN_LEAD - RG), (xf, R_OUT_LEAD - RG)]
    rear = [(xr, R_IN_TRAIL - RG), (xr, R_OUT_TRAIL - RG)]
    chassis = [
        (xr - 6, R_IN_TRAIL - RG - 8),
        (xf + 6, R_IN_LEAD - RG - 8),
        (xf + 6, R_OUT_LEAD - RG + 8),
        (xr - 6, R_OUT_TRAIL - RG + 8),
    ]
    ax.add_patch(Polygon(chassis, closed=True, facecolor=CHASSIS_C,
                         edgecolor="#7A6A50", lw=0.8, zorder=2, alpha=0.95))
    # puck
    ax.add_patch(Circle((0, 0), PUCK_D / 2, facecolor=PUCK, edgecolor=PUCK_EDGE,
                        lw=0.9, zorder=3, alpha=0.92))
    ax.add_patch(Circle((0, 0), 38, fill=False, edgecolor=PUCK_EDGE, lw=0.5,
                        zorder=3.1, linestyle=(0, (2, 1))))
    ax.add_patch(Circle((0, 0), CUP_RIM / 2, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
                        lw=0.6, zorder=3.2, alpha=0.9))
    # sleeve
    ax.add_patch(Circle((0, 0), SLEEVE_ID / 2, fill=False, edgecolor=PLATE_EDGE,
                        lw=1.15, zorder=3.3))

    # axles and wheels
    ax.plot([xf, xf], [R_IN_LEAD - RG, R_OUT_LEAD - RG], color=LEAD_C, lw=1.4, zorder=4)
    ax.plot([xr, xr], [R_IN_TRAIL - RG, R_OUT_TRAIL - RG], color=TRAIL_C, lw=1.4, zorder=4)
    for (x, y), col in [(front[0], LEAD_C), (front[1], LEAD_C),
                        (rear[0], TRAIL_C), (rear[1], TRAIL_C)]:
        ax.add_patch(Circle((x, y), 8, facecolor="#D8D2C6", edgecolor=col,
                            lw=0.8, zorder=4.2))
        ax.add_patch(Circle((x, y), 2.4, facecolor="#EEEAE2", edgecolor="#5A5448",
                            lw=0.4, zorder=4.3))

    # guide roller at inner wall
    ax.add_patch(Circle((-4, -28), 5, facecolor="#C5BBA8", edgecolor="#5A5448",
                        lw=0.5, zorder=4.2))
    ax.plot([-70, 70], [-28 - 6, -28 - 6], color="#6A6458", lw=2.0, zorder=1)

    # motion arrow
    ax.annotate("", xy=(70, 38), xytext=(40, 38),
                arrowprops=dict(arrowstyle="-|>", color=MOVES, lw=1.2, mutation_scale=9))
    T(ax, 55, 45, "motion", fontsize=6.0, color=MOVES)

    # dimension: wheelbase
    ax.annotate("", xy=(xf, -42), xytext=(xr, -42),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8, mutation_scale=7))
    T(ax, 0, -49, "44 mm wheelbase  (18.8 deg)", fontsize=6.2, color=INK)

    # dimension: 10 mm stagger
    ax.annotate("", xy=(60, R_OUT_TRAIL - RG), xytext=(60, R_OUT_LEAD - RG),
                arrowprops=dict(arrowstyle="<->", color=TRAIL_C, lw=0.8, mutation_scale=7))
    T(ax, 72, (R_OUT_TRAIL + R_OUT_LEAD) / 2 - RG, "10 mm\nstagger",
      fontsize=5.8, ha="left", color=TRAIL_C)

    # Axle identity is carried by the teal / rust colours; labels on the
    # rails themselves were unreadable (teal on teal).

    # lane labels on the left, outside the puck
    for y, fill, edge, lab in lanes:
        T(ax, -92, y, lab, fontsize=5.6, ha="right", color=edge)

    T(ax, 0, 62, "CARRIAGE  ·  top view  ·  30 mm axles,  10 mm stagger",
      fontsize=8.0)
    T(ax, 0, 54, "puck centred on  R = 134   ·   sleeve pushes,  tracks set the height",
      fontsize=6.0, color=INK_SOFT)

    ax.set_xlim(-118, 92)
    ax.set_ylim(-62, 70)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------------------
# Ramp side section (1:1), puck level
# ---------------------------------------------------------------------------
def _cup(ax, cx, z_base, liquid=None, zorder=7, alpha=0.92):
    wr, wb = CUP_RIM / 2, CUP_BASE / 2
    z1 = z_base + CUP_H
    pts = [
        (cx - wb, z_base), (cx - wr + 1.1, z1 - 2.4),
        (cx - wr, z1 - 0.8), (cx - wr, z1),
        (cx + wr, z1), (cx + wr, z1 - 0.8),
        (cx + wr - 1.1, z1 - 2.4), (cx + wb, z_base),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
                         lw=0.7, alpha=alpha, zorder=zorder))
    ax.add_patch(FancyBboxPatch(
        (cx - wr, z1 - 2.4), 2 * wr, 2.4,
        boxstyle="round,pad=0.04,rounding_size=0.8",
        facecolor=CUP_RIM_C, edgecolor=CUP_EDGE, lw=0.4, zorder=zorder + 0.2,
        alpha=min(1, alpha + 0.05),
    ))
    if liquid:
        h = float(liquid)
        t = min(1, h / CUP_H)
        topw = (CUP_BASE + t * (CUP_RIM - CUP_BASE)) / 2 - 2
        ax.add_patch(Polygon(
            [(cx - (wb - 2), z_base + 2), (cx - topw, z_base + 2 + h),
             (cx + topw, z_base + 2 + h), (cx + (wb - 2), z_base + 2)],
            closed=True, facecolor="#B13A44", edgecolor="none", alpha=0.7,
            zorder=zorder + 0.1,
        ))


def draw_ramp_section(ax):
    """Side view along the track, mid Load->Ice ramp. x in mm of arc, z in mm."""
    ax.set_facecolor("#F3EFE6")
    deg2mm = RG * math.pi / 180.0
    # show a window of process angle 0..45 deg, x = 0 at process 0
    deg = np.linspace(-8, 52, 400)
    x = (deg - 22.0) * deg2mm  # centre the mid-ramp puck at x=0
    ax.fill_between(x, z_trail_track(deg) - 5, z_trail_track(deg),
                    color=TRAIL_FILL, linewidth=0, zorder=2)
    ax.plot(x, z_trail_track(deg), color=TRAIL_C, lw=1.3, zorder=3)
    ax.fill_between(x, z_lead_track(deg) - 5, z_lead_track(deg),
                    color=LEAD_FILL, linewidth=0, zorder=2.2, alpha=0.9)
    ax.plot(x, z_lead_track(deg), color=LEAD_C, lw=1.3, zorder=3.2)

    # deck as two slabs with a sleeve gap, at z=0, around the puck
    half_id = SLEEVE_ID / 2
    for x0, x1 in ((-120, -half_id), (half_id, 120)):
        ax.add_patch(Rectangle((x0, -DECK_T), x1 - x0, DECK_T,
                               facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.7,
                               zorder=4, alpha=0.92))
    ax.axhline(0, color="#E8FBFC", lw=0.5, zorder=4.2)

    # puck at process 22 deg, x=0, LEVEL
    zc = float(z_puck_top(22.0))
    z_floor = zc - WELL_H
    z_bot = zc - BODY_H
    # body
    well_t, well_b = 38, 26
    body = [
        (-PUCK_D / 2, z_bot), (-PUCK_D / 2, zc),
        (-well_t, zc), (-well_b, z_floor),
        (well_b, z_floor), (well_t, zc),
        (PUCK_D / 2, zc), (PUCK_D / 2, z_bot),
    ]
    ax.add_patch(Polygon(body, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=0.9, zorder=5))
    # carriage plate
    ax.add_patch(FancyBboxPatch(
        (-WB / 2 - 8, z_bot - CHASSIS_H), WB + 16, CHASSIS_H,
        boxstyle="round,pad=0.1,rounding_size=1.0",
        facecolor=CHASSIS_C, edgecolor="#7A6A50", lw=0.6, zorder=5.1,
    ))
    # wheels: rear at x=-22 (on trail), front at x=+22 (on lead)
    z_axle = zc - TRACK_OFFSET + WHEEL_D / 2
    for xw, col in ((-WB / 2, TRAIL_C), (WB / 2, LEAD_C)):
        ax.add_patch(Circle((xw, z_axle), WHEEL_D / 2, facecolor="#D8D2C6",
                            edgecolor=col, lw=0.8, zorder=6))
        ax.add_patch(Circle((xw, z_axle), 2.4, facecolor="#EEEAE2",
                            edgecolor="#5A5448", lw=0.4, zorder=6.1))
    # level line through both axles
    ax.plot([-WB / 2, WB / 2], [z_axle, z_axle], color="#1F8A4C", lw=1.3, zorder=6.2)
    ax.plot([-WB / 2 - 10, WB / 2 + 10], [z_axle, z_axle], color="#1F8A4C",
            lw=0.4, ls=(0, (2, 1.5)), zorder=6.15)

    _cup(ax, 0, z_floor, liquid=48, zorder=7)

    # labels in the margins
    T(ax, -108, 6, "rotating deck", fontsize=6.2, ha="left", color=MOVES)
    T(ax, 78, z_axle + 4, "both axles\nat the same Z", fontsize=6.2, ha="left",
      color="#1F8A4C")
    ax.annotate("", xy=(WB / 2 + 2, z_axle), xytext=(76, z_axle + 4),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, 78, z_lead_track(22 + ALPHA) - 8, "leading rail", fontsize=6.0, ha="left",
      color=LEAD_C)
    T(ax, -108, z_trail_track(22 - ALPHA) - 8, "trailing rail", fontsize=6.0,
      ha="left", color=TRAIL_C)
    T(ax, 0, zc + 8, f"puck top  {zc:+.0f} mm  ·  level", fontsize=6.2,
      color="#2A3A40")

    # wheelbase dim
    ax.annotate("", xy=(WB / 2, z_bot - CHASSIS_H - 8),
                xytext=(-WB / 2, z_bot - CHASSIS_H - 8),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7, mutation_scale=7))
    T(ax, 0, z_bot - CHASSIS_H - 14, "44 mm", fontsize=5.8)

    T(ax, 0, 118, "ON A RAMP  ·  Load to Ice,  centre at 22 deg  ·  1:1",
      fontsize=8.0)
    T(ax, 0, 108, "the two rails are at different heights at a given angle;\nthe front and rear wheels still sit level",
      fontsize=6.0, color=INK_SOFT)

    ax.set_xlim(-120, 120)
    ax.set_ylim(-64, 128)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------------------
# Radial section: four lanes + weigh frame
# ---------------------------------------------------------------------------
def draw_weigh_section(ax):
    ax.set_facecolor("#F3EFE6")
    # x = radius, origin at Rg=134. Show r=100..170
    # y = z, deck at 0. We are at a station (Pour, z_puck_top=+22) looking along theta.
    zc = 22.0
    z_tr = zc - TRACK_OFFSET  # -18
    z_axle = z_tr + WHEEL_D / 2

    # The sleeve opening sits over the whole track pack, so the deck is
    # clear in this cut. Show it as a dashed reminder, not a solid bar.
    ax.plot([96, 172], [0, 0], color=PLATE_EDGE, lw=1.0, ls=(0, (3, 2)), zorder=2)
    T(ax, 134, 5, "sleeve opening  ·  deck is clear here", fontsize=5.6, color=MOVES)

    lanes = [
        (R_IN_LEAD, LEAD_FILL, LEAD_C, "IL"),
        (R_IN_TRAIL, TRAIL_FILL, TRAIL_C, "IT"),
        (R_OUT_LEAD, LEAD_FILL, LEAD_C, "OL"),
        (R_OUT_TRAIL, TRAIL_FILL, TRAIL_C, "OT"),
    ]
    # weigh frame beam under all four
    ax.add_patch(FancyBboxPatch(
        (R_IN_LEAD - 8, z_tr - 6 - 8), (R_OUT_TRAIL - R_IN_LEAD) + 16, 8,
        boxstyle="round,pad=0.15,rounding_size=1.2",
        facecolor="#C4B496", edgecolor="#7A6A50", lw=0.7, zorder=3,
    ))
    T(ax, 108, z_tr - 10, "weigh-frame\n(one piece)", fontsize=5.6,
      ha="right", color="#5A4A36")

    for r, fill, edge, lab in lanes:
        ax.add_patch(Rectangle((r - 3.5, z_tr - 6), 7, 6,
                               facecolor=fill, edgecolor=edge, lw=0.7, zorder=4))
        # labels sit below the pads, on the frame, so wheels cannot cover them
        T(ax, r, z_tr - 9, lab, fontsize=5.6, color=edge)

    # gaps hinted as ticks
    T(ax, R_IN_LEAD - 14, z_tr + 1, "1.2 mm\ngaps", fontsize=5.4, ha="right",
      color=FIXED)

    # two visible wheels of the LEAD axle (inner-lead, outer-lead)
    for r in (R_IN_LEAD, R_OUT_LEAD):
        ax.add_patch(Circle((r, z_axle), WHEEL_D / 2, facecolor="#D8D2C6",
                            edgecolor=LEAD_C, lw=0.8, zorder=5))
        ax.add_patch(Circle((r, z_axle), 2.4, facecolor="#EEEAE2",
                            edgecolor="#5A5448", lw=0.4, zorder=5.1))
    ax.plot([R_IN_LEAD, R_OUT_LEAD], [z_axle, z_axle], color=LEAD_C, lw=1.3, zorder=5.2)
    T(ax, 158, z_axle + 2, "lead axle\n(trail axle is\n44 mm behind,\nsame height)",
      fontsize=5.6, ha="left", color=LEAD_C)
    ax.annotate("", xy=(R_OUT_LEAD + 8, z_axle), xytext=(156, z_axle + 2),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    # bar cell under the frame
    ax.add_patch(FancyBboxPatch(
        (114, z_tr - 6 - 8 - 16), 52, 12.7,
        boxstyle="round,pad=0.15,rounding_size=1.1",
        facecolor=CELL_C, edgecolor="#7A3E14", lw=0.7, zorder=2.5,
    ))
    T(ax, 140, z_tr - 6 - 8 - 9.5, "5 kg bar cell  (fixed)", fontsize=5.6,
      color="white")

    # inner guide wall
    ax.add_patch(Rectangle((106 - 2, z_tr - 28), 3, 34,
                           facecolor="#B0A898", edgecolor="#6A6458", lw=0.4, zorder=3))
    T(ax, 96, z_tr - 8, "inner\nguide", fontsize=5.6, ha="right", color="#5A5448")

    # radius axis ticks
    for r, lab in ((114, "114"), (124, "124"), (134, "134"), (144, "144"), (154, "154")):
        ax.plot([r, r], [z_tr - 32, z_tr - 29], color=INK_SOFT, lw=0.5)
        T(ax, r, z_tr - 36, lab, fontsize=5.4, color=INK_SOFT)
    T(ax, 134, z_tr - 44, "radius  (mm)", fontsize=5.8, color=INK_SOFT)

    T(ax, 134, 28, "WEIGH-FRAME  ·  all four pads on one cell",
      fontsize=8.0)
    T(ax, 134, 20, "looking along the track at Pour  ·  pads sit at two angles,  coplanar",
      fontsize=6.0, color=INK_SOFT)

    ax.set_xlim(88, 188)
    ax.set_ylim(z_tr - 52, 36)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------------------
# Static figure
# ---------------------------------------------------------------------------
def build_static():
    setup_style()
    fig = plt.figure(figsize=(15.4, 14.6), dpi=136)
    fig.text(0.5, 0.980,
             "v2.3  ·  Front and rear wheels on two tracks keep the puck level",
             ha="center", va="top", fontsize=16.5, fontfamily=FONT, color=INK)
    fig.text(0.5, 0.956,
             "A wheel at each corner.  The trailing rail is the leading rail shifted by the 18.8 deg wheelbase, "
             "so both axles always sit at the same height.  Sleeve only pushes.",
             ha="center", va="top", fontsize=8.4, color=INK_SOFT, fontfamily=FONT)

    gs = fig.add_gridspec(
        2, 3,
        left=0.045, right=0.985, top=0.934, bottom=0.036,
        hspace=0.18, wspace=0.08,
        height_ratios=[0.72, 1.18],
        width_ratios=[1.05, 1.05, 0.95],
    )
    ax_pr = fig.add_subplot(gs[0, :])
    ax_tp = fig.add_subplot(gs[1, 0])
    ax_rp = fig.add_subplot(gs[1, 1])
    ax_wg = fig.add_subplot(gs[1, 2])

    draw_profile(ax_pr)
    draw_carriage_top(ax_tp)
    draw_ramp_section(ax_rp)
    draw_weigh_section(ax_wg)

    fig.text(
        0.5, 0.008,
        "Wheelbase  44 mm  ·  four rail lanes at r = 114 / 124 / 144 / 154 mm  ·  30 mm axles  ·  "
        "ramps still ≤ 13.1 deg  ·  deck  Ø 392 mm,  500 × 490 mm frame unchanged  ·  "
        "about 4–6 mm extra under the deck.",
        ha="center", va="bottom", fontsize=6.9, color=INK_SOFT, fontfamily=FONT,
    )
    png = OUT / "v23_level_puck.png"
    fig.savefig(png, dpi=136, facecolor=fig.get_facecolor())
    plt.close(fig)
    return png


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------
ZEX = 2.4
DEG2MM = RG * math.pi / 180.0
PAUSE, MOVE = 0.70, 0.50
CYCLE = PAUSE + MOVE
N_INDEX = 8


def ease(t):
    return t * t * (3.0 - 2.0 * t)


def xmm(deg):
    return np.asarray(deg, dtype=float) * DEG2MM


def motion_state(t):
    if t < PAUSE:
        return 0.0, False, "stopped  ·  cup drop at load", t / PAUSE
    tt = min(t - PAUSE, N_INDEX * CYCLE)
    n_done = int(tt // CYCLE)
    rem = tt - n_done * CYCLE
    if n_done >= N_INDEX:
        return float(N_INDEX), False, "stopped  ·  back at load", 1.0
    if rem < MOVE:
        return (n_done + ease(rem / MOVE), True,
                "indexing  45 deg  ·  both axles stay level", 0.0)
    return float(n_done + 1), False, "stopped  ·  working", (rem - MOVE) / PAUSE


def puck_stage(i, steps, moving, pause_frac):
    s_int = int(math.floor(steps + 1e-9))
    left_idx = (i + s_int) % 8
    after = {0: "empty_cup", 1: "iced", 2: "poured", 3: "ready",
             4: "ready", 5: "ready", 6: "ready", 7: None}
    drop_mm, stage = None, after[left_idx]
    if left_idx == 0:
        if moving:
            stage, drop_mm = "empty_cup", None
        else:
            if pause_frac < 0.20:
                stage, drop_mm = None, None
            elif pause_frac < 0.75:
                stage, drop_mm = "empty_cup", 16 * (1 - (pause_frac - 0.20) / 0.55)
            else:
                stage, drop_mm = "empty_cup", 0.0
    elif left_idx == 6:
        if moving or pause_frac > 0.45:
            stage = None
    elif left_idx == 7:
        stage = None
    return stage, drop_mm


def draw_cup_unrolled(ax, x, z_floor, stage, zorder=6):
    wr, wb = CUP_RIM / 2 * 0.82, CUP_BASE / 2 * 0.82
    h = CUP_H * 0.78
    z0, z1 = z_floor, z_floor + h
    ax.add_patch(Polygon(
        [(x - wb, z0), (x - wr, z1), (x + wr, z1), (x + wb, z0)],
        closed=True, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
        lw=0.6, zorder=zorder, alpha=0.95))
    if stage in ("iced", "poured", "ready", "stir"):
        col = {"iced": "#E8F2F8", "poured": "#B03A3A", "stir": "#A33B48",
               "ready": "#B13A44"}[stage]
        liq = 0.42 * h if stage == "iced" else 0.55 * h
        tw = wb + (wr - wb) * (liq / h)
        ax.add_patch(Polygon(
            [(x - wb + 1, z0 + 2), (x - tw, z0 + 2 + liq),
             (x + tw, z0 + 2 + liq), (x + wb - 1, z0 + 2)],
            closed=True, facecolor=col, edgecolor="none", alpha=0.7,
            zorder=zorder + 0.1,
        ))


def render_gif_frame(t, dpi=96):
    fig = plt.figure(figsize=(8.4, 5.6), dpi=dpi)
    ax = fig.add_axes([0.04, 0.13, 0.93, 0.78])
    ax.set_facecolor("#F3EFE6")

    steps, moving, phase, pause_frac = motion_state(t)
    deg = np.linspace(-8, 368, 761)
    zl = z_lead_track(deg) * ZEX
    zt = z_trail_track(deg) * ZEX
    ax.axhline(0, color=PLATE_EDGE, lw=1.0, ls=(0, (3, 2)), zorder=2, alpha=0.8)
    ax.fill_between(xmm(deg), zt - 6, zt, color=TRAIL_FILL, zorder=2, linewidth=0)
    ax.plot(xmm(deg), zt, color=TRAIL_C, lw=1.05, zorder=3)
    ax.fill_between(xmm(deg), zl - 6, zl, color=LEAD_FILL, zorder=2.2,
                    linewidth=0, alpha=0.85)
    ax.plot(xmm(deg), zl, color=LEAD_C, lw=1.05, zorder=3.2)

    for st in STATIONS:
        ax.axvline(xmm(st["proc"]), color=st["color"], lw=0.5, alpha=0.35, zorder=1)
        T(ax, xmm(st["proc"]), 150, st["name"], fontsize=5.8, color=st["color"])

    xload = xmm(0)
    ax.plot([xload - 22, xload - 18], [90, 8], color="#5E7E86", lw=0.8,
            alpha=0.45, zorder=3)
    ax.plot([xload + 22, xload + 18], [90, 8], color="#5E7E86", lw=0.8,
            alpha=0.45, zorder=3)

    half_wb_deg = ALPHA  # leading is +alpha in process angle

    for i in range(8):
        proc_unwrapped = 45.0 * i + 45.0 * steps
        base = proc_unwrapped % 360.0
        zpt = float(z_puck_top(proc_unwrapped))
        zpt_d = zpt * ZEX
        z_floor_d = zpt_d - WELL_H
        z_axle_d = zpt_d - TRACK_OFFSET * ZEX + (TRACK_OFFSET - WHEEL_D / 2)
        # The axle is at z_track + r_wheel, and z_track = z_puck_top - 40.
        # Display: we exaggerate track/puck-top z, but keep body and wheel size true.
        # z_axle_true = zpt - 40 + 8 = zpt - 32
        # If we put z_axle_d = zpt_d - 32, the wheels stay a fixed offset below the
        # (exaggerated) puck, so the body stays visually level and the wheels sit
        # on the exaggerated rails... but the rails are z_track*ZEX = (zpt-40)*ZEX
        # + wheel radius un-exaggerated = (zpt-40)*ZEX + 8, while zpt_d - 32 = zpt*ZEX - 32.
        # These only match if ZEX==1. For the wheels to sit on the rails:
        z_axle_d = (zpt - TRACK_OFFSET) * ZEX + WHEEL_D / 2
        # And the body should stay level just above the axles, with true body height:
        # Use z_bot_d = z_axle_d + 2 (fork), z_top_d = z_bot_d + BODY_H
        # That way the puck is level (constant z) and rides the (exaggerated) rails.
        z_bot_d = z_axle_d + 2
        z_top_d = z_bot_d + BODY_H
        z_floor_d = z_top_d - WELL_H

        stage, drop_mm = puck_stage(i, steps, moving, pause_frac)
        copies = (base, base - 360.0, base + 360.0)
        for proc in copies:
            if proc < -22 or proc > 348:
                continue
            x = xmm(proc)
            x_f = xmm(proc + ALPHA)
            x_r = xmm(proc - ALPHA)
            # chassis
            half = PUCK_D / 2 * 0.82
            well_t, well_b = 31, 21
            body = [
                (x - half, z_bot_d), (x - half, z_top_d),
                (x - well_t, z_top_d), (x - well_b, z_floor_d),
                (x + well_b, z_floor_d), (x + well_t, z_top_d),
                (x + half, z_top_d), (x + half, z_bot_d),
            ]
            ax.add_patch(Polygon(body, closed=True, facecolor=PUCK,
                                 edgecolor=PUCK_EDGE, lw=0.7, zorder=5))
            # level axle line + two wheels
            ax.plot([x_r, x_f], [z_axle_d, z_axle_d], color="#1F8A4C",
                    lw=1.05, zorder=5.4)
            ax.add_patch(Circle((x_r, z_axle_d), 6.5, facecolor="#D8D2C6",
                                edgecolor=TRAIL_C, lw=0.6, zorder=5.5))
            ax.add_patch(Circle((x_f, z_axle_d), 6.5, facecolor="#D8D2C6",
                                edgecolor=LEAD_C, lw=0.6, zorder=5.5))
            ax.plot([x, x], [-5, 6], color=PLATE_EDGE, lw=3.2, alpha=0.35,
                    zorder=4, solid_capstyle="round")
            if drop_mm is not None:
                draw_cup_unrolled(ax, x, z_floor_d + drop_mm, "empty_cup", zorder=7)
            elif stage:
                draw_cup_unrolled(ax, x, z_floor_d, stage, zorder=6)

    T(ax, xmm(174), 168,
      "v2.3   ·   level-ride cycle   ·   unrolled  ·   Z  x  2.4",
      fontsize=8.2)
    T(ax, xmm(174), -128, phase, fontsize=7.0, color=MOVES if moving else FIXED)
    completed = int(round(steps)) if not moving else int(math.floor(steps))
    pip0 = xmm(8)
    for k in range(8):
        if k < completed:
            col = MOVES
        elif k == completed and not moving and steps >= k:
            col = FIXED
        else:
            col = "#D0CBC1"
        ax.add_patch(Circle((pip0 + k * 16, -128), 4.0, facecolor=col,
                            edgecolor="none", zorder=8, clip_on=False))

    ax.set_xlim(-62, xmm(348))
    ax.set_ylim(-146, 182)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    plt.close(fig)
    return rgba


def build_gif():
    setup_style()
    duration_s = 10.4
    fps = 12
    n = int(duration_s * fps)
    frames, durations = [], []
    for i in range(n):
        frames.append(Image.fromarray(render_gif_frame(i / fps)).convert("RGB"))
        durations.append(int(1000 / fps))
    durations[-1] = 800
    w, h = frames[0].size
    sample = frames[:: max(1, len(frames) // 6)]
    strip = Image.new("RGB", (w, h * len(sample)))
    for j, im in enumerate(sample):
        strip.paste(im, (0, j * h))
    palette = strip.quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    gif = OUT / "v23_level_puck_cycle.gif"
    q[0].save(gif, save_all=True, append_images=q[1:], duration=durations,
              loop=0, optimize=True, disposal=2)
    return gif, len(frames), sum(durations)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    png = build_static()
    gif, n, ms = build_gif()
    print(f"PNG  {png}  {png.stat().st_size/1024:.1f} KB")
    print(f"GIF  {gif}  {gif.stat().st_size/1024:.1f} KB  {n} frames  {ms/1000:.2f} s")


if __name__ == "__main__":
    main()
