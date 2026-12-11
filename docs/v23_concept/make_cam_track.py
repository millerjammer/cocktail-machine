#!/usr/bin/env python3
"""v2.3 cam-track concept figures.

  v23_cam_track.png
  v23_cam_track_cycle.gif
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
    FancyArrowPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.collections import LineCollection
from PIL import Image

OUT = Path("/workspace/cocktail-machine/docs/v23_concept")

# --- geometry (mm), same cup / planform as CUP_DISPENSER.md ---
CUP_RIM, CUP_BASE, CUP_H = 79.4, 44.45, 96.84
PUCK_D, WELL_D, BODY_H, WELL_H = 90.0, 22.0, 28.0, 22.0
WHEEL_D = 16.0
# z_track = z_puck_top - 38
TRACK_OFFSET = 38.0
RG, RO, N = 134.0, 196.0, 8
SLEEVE_ID = 93.5
DECK_T = 10.0

# process-angle knots for z_puck_top (deg, mm). 0 = Glass/load.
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
    dict(proc=0,   z=-6,  name="GLASS / LOAD", sub="lowest  ·  cup drop", color="#1C8A8A", kind="load"),
    dict(proc=45,  z=12,  name="ICE",          sub="toward the chute",    color="#2E7BC4", kind="ice"),
    dict(proc=90,  z=22,  name="POUR",         sub="near the nozzle",     color="#C47A12", kind="pour"),
    dict(proc=135, z=14,  name="STIR",         sub="spoon reach",         color="#7A4EA3", kind="stir"),
    dict(proc=180, z=24,  name="PICKUP C",     sub="high plateau",        color="#1F8A4C", kind="pickup"),
    dict(proc=225, z=24,  name="PICKUP D",     sub="high plateau",        color="#1F8A4C", kind="pickup"),
    dict(proc=270, z=24,  name="PICKUP A",     sub="main grab  ·  front", color="#1F8A4C", kind="pickup"),
    dict(proc=315, z=10,  name="PICKUP B",     sub="descent",             color="#1F8A4C", kind="pickup"),
]

# machine angle: pos 0 = front = Pickup A = process 270
def proc_to_machine(proc):
    return (proc + 90) % 360  # load at 90, A at 0

BG, INK, INK_SOFT = "#F6F3EC", "#1C2428", "#5A656C"
MOVES, FIXED = "#1B8A8C", "#C0561A"
PLATE, PLATE_EDGE = "#9ED4D6", "#2F7C7E"
PUCK, PUCK_EDGE = "#F4EFE6", "#8A7B66"
FOOT_C, CELL_C = "#E2D3B8", "#C56A28"
PAD_C, PAD_EDGE, RAIL = "#E8C27A", "#A07A30", "#C9A45A"
CUP_FILL, CUP_EDGE, CUP_RIM_C = "#E7F2F6", "#5E7E86", "#4A6A74"
DECK_C = "#C8BFAE"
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


def z_track(deg):
    return z_puck_top(deg) - TRACK_OFFSET


def z_cradle(deg):
    return z_puck_top(deg) - WELL_H


def z_rim(deg):
    return z_cradle(deg) + CUP_H


# ---------------------------------------------------------------------------
# Unrolled profile
# ---------------------------------------------------------------------------
def draw_profile(ax):
    ax.set_facecolor("#F3EFE6")
    deg = np.linspace(0, 360, 721)
    zt = z_track(deg)
    zp = z_puck_top(deg)
    zr = z_rim(deg)

    for st in STATIONS:
        ax.axvspan(st["proc"] - 22.5, st["proc"] + 22.5,
                   color=st["color"], alpha=0.06, zorder=0)
        ax.axvline(st["proc"], color=st["color"], lw=0.5, alpha=0.45, zorder=1)

    ax.axhline(0, color=PLATE_EDGE, lw=1.1, ls=(0, (3, 2)), zorder=2)
    T(ax, 358, 4.0, "deck top  z = 0", fontsize=6.2, ha="right", va="bottom",
      color=PLATE_EDGE)

    ax.plot(deg, zr, color="#7A3B42", lw=1.0, alpha=0.7, zorder=3)
    ax.plot(deg, zp, color=MOVES, lw=1.8, zorder=4)
    ax.fill_between(deg, zt - 6, zt, color=RAIL, alpha=0.95, zorder=3, linewidth=0)
    ax.plot(deg, zt, color=PAD_EDGE, lw=1.3, zorder=4)

    flats = [(0, 6), (39, 51), (84, 96), (129, 141),
             (174, 276), (309, 321), (354, 360)]
    for a, b in flats:
        mid = (a + b) / 2
        ax.plot([a, b], [z_track(mid), z_track(mid)], color=FIXED, lw=2.2,
                solid_capstyle="butt", zorder=5)

    # slope labels sit in the open band between puck-top and cup-rim
    T(ax, 22, 40, "13.1 deg up", fontsize=6.0, color=FIXED)
    T(ax, 338, 40, "11.7 deg down", fontsize=6.0, color=FIXED)
    ax.plot([22, 22], [18, 34], color=FIXED, lw=0.5, zorder=5)
    ax.plot([338, 338], [8, 34], color=FIXED, lw=0.5, zorder=5)

    # z values just above or below the puck-top line, clear of the plateau note
    z_off = {0: -8, 45: 8, 90: 8, 135: -8, 180: 8, 225: 8, 270: 8, 315: 8}
    for st in STATIONS:
        T(ax, st["proc"], st["z"] + z_off[st["proc"]],
          f"{st['z']:+.0f} mm", fontsize=6.2, color=MOVES)

    # plateau bracket in the open mid-band
    ax.annotate(
        "", xy=(276, 48), xytext=(174, 48),
        arrowprops=dict(arrowstyle="<->", color="#1F8A4C", lw=1.1,
                        mutation_scale=8),
        zorder=6,
    )
    T(ax, 225, 55, "high unload plateau  ·  135 deg  ·  no Z change while grabbing",
      fontsize=6.4, color="#1F8A4C")

    T(ax, 8, z_track(0) - 12, "weigh flats  (isolated 20 mm rail on a 5 kg cell)",
      fontsize=5.8, ha="left", color=FIXED)

    # station names in a reserved band, well above the cup-rim line (~99)
    for st in STATIONS:
        T(ax, st["proc"], 128, st["name"], fontsize=7.0, color=st["color"])
        T(ax, st["proc"], 120, st["sub"], fontsize=5.8, color=INK_SOFT)

    ax.set_xlim(-4, 364)
    ax.set_ylim(-64, 140)
    ax.set_yticks([-50, -25, 0, 25, 50, 75, 100])
    ax.set_xticks([s["proc"] for s in STATIONS] + [360])
    tick_names = []
    for s in STATIONS:
        tick_names.append("LOAD" if s["kind"] == "load" else (
            s["name"] if "PICKUP" in s["name"] else s["name"].split()[0]))
    ax.set_xticklabels(tick_names + ["LOAD"])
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
        plt.Line2D([0], [0], color=PAD_EDGE, lw=2.2, label="cam track"),
        plt.Line2D([0], [0], color=MOVES, lw=1.8, label="puck top"),
        plt.Line2D([0], [0], color="#7A3B42", lw=1.0, label="cup rim"),
        plt.Line2D([0], [0], color=PLATE_EDGE, lw=1.1, ls=(0, (3, 2)), label="deck top"),
        plt.Line2D([0], [0], color=FIXED, lw=2.2, label="weigh / work flat"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, fontsize=6.2,
              facecolor="#FFFCF6", edgecolor="#D0CBC1", framealpha=0.95,
              bbox_to_anchor=(1.0, 0.02))
    T(ax, 4, 140, "Unrolled cam   ·   process order, one lap   ·   true scale in z",
      fontsize=6.8, ha="left", va="bottom", color=INK_SOFT)


# ---------------------------------------------------------------------------
# Cup / puck primitives for side sections
# ---------------------------------------------------------------------------
def draw_cup(ax, cx, z_base, zorder=6, alpha=0.92, liquid=None):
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
        if isinstance(liquid, (int, float)):
            col, liq_h = "#B13A44", float(liquid)
        else:
            col, liq_h = "#B13A44", 48.0
        t = min(1, liq_h / CUP_H)
        topw = (CUP_BASE + t * (CUP_RIM - CUP_BASE)) / 2 - 2
        ax.add_patch(Polygon(
            [(cx - (wb - 2), z_base + 2), (cx - topw, z_base + 2 + liq_h),
             (cx + topw, z_base + 2 + liq_h), (cx + (wb - 2), z_base + 2)],
            closed=True, facecolor=col, edgecolor="none", alpha=0.7,
            zorder=zorder + 0.1,
        ))


def draw_puck_side(ax, cx, z_top, zorder=5):
    half = PUCK_D / 2
    z_bot = z_top - BODY_H
    z_floor = z_top - WELL_H
    well_top, well_bot = 76 / 2, 52 / 2
    body = [
        (cx - half, z_bot), (cx - half, z_top),
        (cx - well_top, z_top), (cx - well_bot, z_floor),
        (cx + well_bot, z_floor), (cx + well_top, z_top),
        (cx + half, z_top), (cx + half, z_bot),
    ]
    ax.add_patch(Polygon(body, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=0.9, zorder=zorder))
    ax.add_patch(Polygon(
        [(cx + half, z_top - 2), (cx + half + 4, z_top - 2),
         (cx + half + 4, z_bot + 4), (cx + half, z_bot + 4)],
        closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE, lw=0.5, zorder=zorder,
    ))
    return z_floor, z_bot


def draw_wheels_and_track(ax, cx, z_top, isolate=True, zorder=3):
    z_bot = z_top - BODY_H
    z_axle = z_bot - 2
    z_tr = z_axle - WHEEL_D / 2
    for off in (-8, 8):
        ax.add_patch(Circle((cx + off, z_axle), WHEEL_D / 2,
                            facecolor="#D8D2C6", edgecolor="#5A5448",
                            lw=0.6, zorder=zorder + 0.4))
        ax.add_patch(Circle((cx + off, z_axle), 2.4, facecolor="#EEEAE2",
                            edgecolor="#5A5448", lw=0.4, zorder=zorder + 0.45))
    ax.plot([cx - 14, cx + 14], [z_axle, z_axle], color="#5A5448", lw=1.2,
            zorder=zorder + 0.5)
    ax.add_patch(Circle((cx - 28, z_axle + 2), 5, facecolor="#C5BBA8",
                        edgecolor="#5A5448", lw=0.5, zorder=zorder + 0.4))

    rail_h = 6
    if isolate:
        gap, seg = 1.2, 20
        pieces = [
            (cx - 70, cx - seg / 2 - gap, RAIL),
            (cx - seg / 2, cx + seg / 2, "#E8C27A"),
            (cx + seg / 2 + gap, cx + 70, RAIL),
        ]
        for x0, x1, col in pieces:
            ax.add_patch(Rectangle((x0, z_tr - rail_h), x1 - x0, rail_h,
                                   facecolor=col, edgecolor=PAD_EDGE, lw=0.5,
                                   zorder=zorder))
        ax.add_patch(FancyBboxPatch(
            (cx - 26, z_tr - rail_h - 18), 52, 12.7,
            boxstyle="round,pad=0.15,rounding_size=1.1",
            facecolor=CELL_C, edgecolor="#7A3E14", lw=0.7, zorder=zorder - 0.2,
        ))
        T(ax, cx, z_tr - rail_h - 11.5, "bar load cell  (fixed)",
          fontsize=5.6, color="white", zorder=zorder + 0.2)
    else:
        ax.add_patch(Rectangle((cx - 70, z_tr - rail_h), 140, rail_h,
                               facecolor=RAIL, edgecolor=PAD_EDGE, lw=0.5,
                               zorder=zorder))
    ax.add_patch(Rectangle((cx - 36, z_tr - 22), 3, 28,
                           facecolor="#B0A898", edgecolor="#6A6458", lw=0.4,
                           zorder=zorder - 0.1))
    return z_tr, z_axle


def draw_deck_sleeve(ax, cx, high=False):
    half_deck = 80
    half_id = SLEEVE_ID / 2
    for x0, x1 in ((-half_deck, -half_id), (half_id, half_deck)):
        ax.add_patch(Rectangle((x0, -DECK_T), x1 - x0, DECK_T,
                               facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.8,
                               zorder=4, alpha=0.95))
        ax.plot([x0, x1], [0, 0], color="#E8FBFC", lw=0.6, zorder=4.2)
    skirt = 12
    for sign in (-1, 1):
        ax.add_patch(Rectangle(
            (sign * half_id - (2 if sign < 0 else 0), -DECK_T - skirt),
            2, skirt, facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.5, zorder=4))
    ch = 3
    for sign in (-1, 1):
        tip = sign * (half_id + ch)
        ax.add_patch(Polygon(
            [(sign * half_id, 0), (tip, 0), (sign * half_id, -ch)],
            closed=True, facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.4, zorder=4.1,
        ))


def draw_section_load(ax):
    ax.set_facecolor("#F3EFE6")
    cx = 0
    z_top = -6
    draw_deck_sleeve(ax, cx, high=False)
    z_floor, z_bot = draw_puck_side(ax, cx, z_top)
    z_tr, z_axle = draw_wheels_and_track(ax, cx, z_top, isolate=True)

    # mid-drop: 8 mm still to go, rim is inside the tall fixed funnel
    z_fall = z_floor + 8
    draw_cup(ax, cx, z_fall, zorder=7, alpha=0.92)
    z_rim_now = z_fall + CUP_H  # ~76.8

    # tall fixed funnel from just above the puck up toward the dispenser
    # throat ~84 mm at mid-height, mouth ~100 mm at the top
    z_fun_bot, z_fun_top = 8, 100
    mouth, throat = 50, 42
    for sign in (-1, 1):
        # outer wall
        pts = [
            (cx + sign * mouth, z_fun_top),
            (cx + sign * (mouth + 3.5), z_fun_top),
            (cx + sign * (throat + 3.5), 40),
            (cx + sign * (SLEEVE_ID / 2 + 1), z_fun_bot),
            (cx + sign * (SLEEVE_ID / 2 - 1), z_fun_bot),
            (cx + sign * throat, 40),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor="#D7E6EA",
                             edgecolor="#5E7E86", lw=0.7, zorder=8, alpha=0.88))
    # cropped dispenser tube above the funnel
    ax.add_patch(Rectangle((cx - 46, 100), 92, 28,
                           facecolor="#E4EEF0", edgecolor="#5E7E86", lw=0.7,
                           zorder=8, alpha=0.9))
    # a hint of the next cup sitting in the tube
    wr = CUP_RIM / 2
    ax.add_patch(Rectangle((cx - wr + 2, 118), 2 * wr - 4, 10,
                           facecolor=CUP_FILL, edgecolor=CUP_EDGE, lw=0.5,
                           zorder=8.2, alpha=0.85))

    # drop arrow, to the right of the cup wall but inside the open mid-gap
    ax.annotate("", xy=(cx + 18, z_fall + 6), xytext=(cx + 18, z_fall + 28),
                arrowprops=dict(arrowstyle="-|>", color=FIXED, lw=1.1,
                                mutation_scale=8), zorder=9)

    # ---- labels in the side margins, clear of the mechanism ----
    # left column
    T(ax, -118, 4, "rotating deck", fontsize=6.2, ha="right", color=MOVES)
    ax.annotate("", xy=(-80, 0), xytext=(-100, 4),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, -118, -22, "sleeve  Ø 93.5\n(pushes in theta, free in Z)",
      fontsize=6.0, ha="right", color=MOVES)
    ax.annotate("", xy=(-SLEEVE_ID / 2, -8), xytext=(-100, -18),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, -118, z_axle, "625ZZ wheels\nsame theta", fontsize=6.0, ha="right",
      color="#5A5448")
    ax.annotate("", xy=(-8, z_axle), xytext=(-100, z_axle),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, -118, z_tr - 10, "cam track\n(lowest)", fontsize=6.0, ha="right",
      color=PAD_EDGE)
    ax.annotate("", xy=(-20, z_tr - 3), xytext=(-100, z_tr - 8),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    # right column
    T(ax, 118, 86, "fixed funnel\ncentres the rim\n(on the frame,\nnot the deck)",
      fontsize=6.2, ha="left", color="#5E7E86")
    ax.annotate("", xy=(CUP_RIM / 2 + 2, z_rim_now), xytext=(114, 88),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, 118, z_fall + 22, "~15 mm\nguided drop", fontsize=6.0, ha="left",
      color=FIXED)
    ax.annotate("", xy=(26, z_fall + 16), xytext=(114, z_fall + 22),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, 118, z_tr + 4, "weigh flat\non a 5 kg cell", fontsize=6.0, ha="left",
      color=FIXED)
    ax.annotate("", xy=(10, z_tr - 8), xytext=(114, z_tr + 4),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    T(ax, 0, 142, "CUP LOAD  ·  lowest  ·  z puck top = -6 mm",
      fontsize=8.0)
    ax.set_xlim(-155, 155)
    ax.set_ylim(-72, 152)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_section_unload(ax):
    ax.set_facecolor("#F3EFE6")
    cx = 0
    z_top = 24
    draw_deck_sleeve(ax, cx, high=True)
    z_floor, z_bot = draw_puck_side(ax, cx, z_top)
    z_tr, z_axle = draw_wheels_and_track(ax, cx, z_top, isolate=True)
    draw_cup(ax, cx, z_floor, zorder=7, liquid=50)

    gx = 58
    ax.annotate("", xy=(gx, z_floor + 8), xytext=(gx, z_floor + CUP_H - 4),
                arrowprops=dict(arrowstyle="<->", color="#1F8A4C", lw=1.1,
                                mutation_scale=8), zorder=9)
    T(ax, 118, z_floor + 52, "whole cup is\nabove the deck", fontsize=6.2,
      ha="left", color="#1F8A4C")
    ax.annotate("", xy=(gx + 1, z_floor + 50), xytext=(114, z_floor + 52),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    T(ax, -118, 6, "rotating deck", fontsize=6.2, ha="right", color=MOVES)
    ax.annotate("", xy=(-80, 0), xytext=(-100, 6),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, -118, 36, "puck stands\n24 mm above\nthe deck", fontsize=6.2,
      ha="right", color=PUCK_EDGE)
    ax.annotate("", xy=(-PUCK_D / 2, z_top), xytext=(-100, 36),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, -118, z_tr - 6, "cam track\n(highest)", fontsize=6.0, ha="right",
      color=PAD_EDGE)
    ax.annotate("", xy=(-20, z_tr - 3), xytext=(-100, z_tr - 4),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    T(ax, 118, 10, "3 mm chamfer\nIR interlock so the\ndeck will not index\nwith a hand in the pocket",
      fontsize=5.8, ha="left", color=INK_SOFT)
    ax.annotate("", xy=(SLEEVE_ID / 2, 2), xytext=(114, 12),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, 118, z_tr + 4, "weigh flat  ·  knows\nwhen the guest takes it",
      fontsize=6.0, ha="left", color=FIXED)
    ax.annotate("", xy=(10, z_tr - 8), xytext=(114, z_tr + 4),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))

    T(ax, 0, 142, "UNLOAD  (A / C / D)  ·  highest  ·  z puck top = +24 mm",
      fontsize=8.0)
    ax.set_xlim(-155, 155)
    ax.set_ylim(-72, 152)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------------------
# Top view
# ---------------------------------------------------------------------------
def machine_xy(proc_deg, r=RG):
    math_ang = math.radians(-90 + proc_to_machine(proc_deg))
    return r * math.cos(math_ang), r * math.sin(math_ang)


def draw_top(ax):
    ax.set_facecolor("#F3EFE6")
    ax.add_patch(Circle((0, 0), 248, facecolor="#E7E1D4", edgecolor="none", zorder=0))
    ax.add_patch(Circle((0, 0), RG + 12, fill=False, edgecolor=PAD_EDGE, lw=7,
                        alpha=0.35, zorder=1))
    ax.add_patch(Circle((0, 0), RG - 12, fill=False, edgecolor=PAD_EDGE, lw=1.0,
                        linestyle=(0, (2, 2)), alpha=0.6, zorder=1))
    ax.add_patch(Circle((0, 0), RO, facecolor=PLATE, edgecolor=PLATE_EDGE,
                        lw=1.3, alpha=0.62, zorder=2))
    ax.add_patch(Circle((0, 0), 70, facecolor="#B8D4D5", edgecolor=PLATE_EDGE,
                        lw=0.8, zorder=2.1))
    ax.add_patch(Arc((0, 0), 70, 70, angle=0, theta1=40, theta2=300,
                     color=MOVES, lw=1.5, zorder=5))
    ha = math.radians(40)
    ax.annotate("", xy=(35 * math.cos(ha) + 2, 35 * math.sin(ha) + 2),
                xytext=(28 * math.cos(ha), 28 * math.sin(ha)),
                arrowprops=dict(arrowstyle="-|>", color=MOVES, lw=1.4,
                                mutation_scale=9), zorder=5)
    T(ax, 0, -2, "45 deg", fontsize=7.0, color=MOVES, zorder=5)
    T(ax, 0, -16, "CCW", fontsize=5.8, color=MOVES, zorder=5)

    states = {
        0: "empty", 45: "iced", 90: "poured", 135: "poured",
        180: "ready", 225: "ready", 270: "ready", 315: None,
    }
    led_col = {
        "load": "#20B8C8", "ice": "#F0A020", "pour": "#F0A020", "stir": "#F0A020",
    }
    for st in STATIONS:
        x, y = machine_xy(st["proc"])
        ax.add_patch(Circle((x, y), SLEEVE_ID / 2, fill=False, edgecolor=PLATE_EDGE,
                            lw=1.0, zorder=3))
        ax.add_patch(Circle((x, y), SLEEVE_ID / 2 + 3, fill=False, edgecolor="#C5E0E1",
                            lw=0.5, zorder=3))
        lift = (st["z"] + 6) / 30
        ax.add_patch(Circle((x + 2, y - 2), PUCK_D / 2, facecolor="#000000",
                            edgecolor="none", alpha=0.06 + 0.10 * lift, zorder=3.1))
        ax.add_patch(Circle((x, y), PUCK_D / 2, facecolor=PUCK, edgecolor=PUCK_EDGE,
                            lw=0.8, zorder=3.2))
        stage = states[st["proc"]]
        if stage:
            ax.add_patch(Circle((x, y), CUP_RIM / 2, facecolor=CUP_FILL,
                                edgecolor=CUP_EDGE, lw=0.7, zorder=3.4, alpha=0.9))
            if stage in ("iced", "poured", "ready"):
                col = {"iced": "#E8F2F8", "poured": "#B03A3A", "ready": "#B13A44"}[stage]
                ax.add_patch(Circle((x, y), CUP_RIM / 2 - 5, facecolor=col,
                                    edgecolor="none", alpha=0.7, zorder=3.5))
        ux, uy = (x / RG, y / RG)
        lx, ly = x + ux * 58, y + uy * 58
        if st["kind"] == "pickup":
            col = "#22C55E" if stage == "ready" else "#D0CBC1"
        else:
            col = led_col[st["kind"]]
        ax.add_patch(Circle((lx, ly), 4.0, facecolor=col, edgecolor="#333",
                            lw=0.3, zorder=4))
        lx2, ly2 = x + ux * 96, y + uy * 96
        if abs(ux) < 0.3 and uy < 0:
            ha, va = "center", "top"
        elif abs(ux) < 0.3 and uy > 0:
            ha, va = "center", "bottom"
        elif ux > 0:
            ha, va = "left", "center"
        else:
            ha, va = "right", "center"
        T(ax, lx2, ly2, st["name"], fontsize=6.6, ha=ha, va=va,
          color=st["color"], zorder=6)
        if va == "top":
            T(ax, lx2, ly2 - 11, f"{st['z']:+.0f} mm", fontsize=5.6, ha=ha, va="top",
              color=INK_SOFT, zorder=6)
        elif va == "bottom":
            T(ax, lx2, ly2 + 11, f"{st['z']:+.0f} mm", fontsize=5.6, ha=ha, va="bottom",
              color=INK_SOFT, zorder=6)
        else:
            T(ax, lx2, ly2 - 9, f"{st['z']:+.0f} mm", fontsize=5.6, ha=ha, va="center",
              color=INK_SOFT, zorder=6)

    lx, ly = machine_xy(0)
    ax.add_patch(Circle((lx, ly), 50, fill=False, edgecolor="#5E7E86", lw=1.4,
                        linestyle=(0, (2, 1)), zorder=5))
    T(ax, lx + 58, ly + 38, "fixed funnel", fontsize=5.8, ha="left", color="#5E7E86")

    T(ax, 0, 292, "TOP VIEW  ·  deck pushes,  track sets the height,  cells stay put",
      fontsize=8.0)
    T(ax, 0, 276, "BACK  OF  MACHINE", fontsize=6.2, color=INK_SOFT)
    T(ax, 0, -276, "FRONT  ·  GUEST  SIDE", fontsize=6.2, color=INK_SOFT)

    # compact legend under the front label, clear of Stir and the ring
    ax.add_patch(FancyBboxPatch(
        (-70, -312), 140, 22,
        boxstyle="round,pad=1.0,rounding_size=3",
        facecolor="#FFFCF6", edgecolor="#D0CBC1", lw=0.6, zorder=8, clip_on=False,
    ))
    ax.add_patch(Rectangle((-62, -306), 10, 8, facecolor=PLATE, edgecolor=PLATE_EDGE,
                           lw=0.5, zorder=8.1, clip_on=False))
    T(ax, -50, -302, "deck", fontsize=5.6, ha="left", color=MOVES, zorder=8.2)
    ax.add_patch(Rectangle((-12, -306), 10, 8, facecolor=RAIL, edgecolor=PAD_EDGE,
                           lw=0.5, zorder=8.1, clip_on=False))
    T(ax, 0, -302, "track", fontsize=5.6, ha="left", color=FIXED, zorder=8.2)
    T(ax, 38, -302, "shadow = height", fontsize=5.6, ha="left", color=INK_SOFT, zorder=8.2)

    ax.set_aspect("equal")
    ax.set_xlim(-300, 300)
    ax.set_ylim(-322, 304)
    ax.axis("off")


# ---------------------------------------------------------------------------
# Static figure
# ---------------------------------------------------------------------------
def build_static():
    setup_style()
    fig = plt.figure(figsize=(15.4, 14.6), dpi=136)
    fig.text(0.5, 0.980, "v2.3  ·  A cam track under the deck sets the puck height",
             ha="center", va="top", fontsize=17.0, fontfamily=FONT, color=INK)
    fig.text(0.5, 0.956,
             "The deck only pushes.  Pucks roll on a fixed ring  ·  lowest at cup-load,  "
             "highest at unload  ·  weigh flats in the track,  LEDs on the frame",
             ha="center", va="top", fontsize=8.4, color=INK_SOFT, fontfamily=FONT)

    gs = fig.add_gridspec(
        2, 3,
        left=0.045, right=0.985, top=0.934, bottom=0.036,
        hspace=0.16, wspace=0.08,
        height_ratios=[0.70, 1.20],
        width_ratios=[1.0, 1.0, 1.08],
    )
    ax_pr = fig.add_subplot(gs[0, :])
    ax_lo = fig.add_subplot(gs[1, 0])
    ax_un = fig.add_subplot(gs[1, 1])
    ax_tp = fig.add_subplot(gs[1, 2])

    draw_profile(ax_pr)
    draw_section_load(ax_lo)
    draw_section_unload(ax_un)
    draw_top(ax_tp)

    fig.text(
        0.5, 0.008,
        "Puck  Ø 90 mm  ·  deck  Ø 392 mm  ·  R = 134 mm  ·  30 mm stroke  ·  ramps ≤ 13.1 deg  ·  "
        "still fits the 500 × 490 mm frame.   Weighing is done on isolated 20 mm track segments, one 5 kg cell per stop.",
        ha="center", va="bottom", fontsize=6.9, color=INK_SOFT, fontfamily=FONT,
    )
    png = OUT / "v23_cam_track.png"
    fig.savefig(png, dpi=136, facecolor=fig.get_facecolor())
    plt.close(fig)
    return png


# ---------------------------------------------------------------------------
# Animation — unrolled view, X in mm of arc, Z exaggerated
# ---------------------------------------------------------------------------
ZEX = 2.4
DEG2MM = RG * math.pi / 180.0  # ~2.338 mm / deg, 45 deg = 105 mm
PAUSE, MOVE = 0.70, 0.50
CYCLE = PAUSE + MOVE  # 1.20 s per index
N_INDEX = 8


def ease(t):
    return t * t * (3.0 - 2.0 * t)


def xmm(deg):
    return np.asarray(deg, dtype=float) * DEG2MM


def draw_cup_unrolled(ax, x, z_floor, stage, zorder=6):
    wr, wb = CUP_RIM / 2 * 0.82, CUP_BASE / 2 * 0.82
    h = CUP_H * 0.78
    z0, z1 = z_floor, z_floor + h
    ax.add_patch(Polygon(
        [(x - wb, z0), (x - wr, z1), (x + wr, z1), (x + wb, z0)],
        closed=True, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
        lw=0.6, zorder=zorder, alpha=0.95))
    if stage in ("iced", "poured", "ready", "stir", "empty_cup"):
        if stage == "empty_cup":
            return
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


def draw_puck_unrolled(ax, x, z_top_disp, zorder=5):
    half = PUCK_D / 2 * 0.82
    z_bot = z_top_disp - BODY_H
    z_floor = z_top_disp - WELL_H
    well_t, well_b = 31, 21
    body = [
        (x - half, z_bot), (x - half, z_top_disp),
        (x - well_t, z_top_disp), (x - well_b, z_floor),
        (x + well_b, z_floor), (x + well_t, z_top_disp),
        (x + half, z_top_disp), (x + half, z_bot),
    ]
    ax.add_patch(Polygon(body, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=0.7, zorder=zorder))
    z_axle = z_bot - 2
    ax.add_patch(Circle((x, z_axle), 7, facecolor="#D8D2C6", edgecolor="#5A5448",
                        lw=0.5, zorder=zorder + 0.2))
    return z_floor


def motion_state(t):
    """Return steps (float), moving, phase, pause_frac (0-1 during a pause)."""
    if t < PAUSE:
        return 0.0, False, "stopped  ·  cup drop at load", t / PAUSE
    tt = min(t - PAUSE, N_INDEX * CYCLE)
    n_done = int(tt // CYCLE)
    rem = tt - n_done * CYCLE
    if n_done >= N_INDEX:
        return float(N_INDEX), False, "stopped  ·  back at load", 1.0
    if rem < MOVE:
        return n_done + ease(rem / MOVE), True, "indexing  45 deg  ·  the deck pushes,  the track lifts", 0.0
    # pause after this move
    return float(n_done + 1), False, "stopped  ·  working", (rem - MOVE) / PAUSE


def puck_stage(i, steps, moving, pause_frac):
    """Stage of puck i, plus an optional falling-cup offset in mm (True-scale)."""
    s_int = int(math.floor(steps + 1e-9))
    left_idx = (i + s_int) % 8
    # 0 load, 1 ice, 2 pour, 3 stir, 4 C, 5 D, 6 A, 7 B
    after = {0: "empty_cup", 1: "iced", 2: "poured", 3: "ready",
             4: "ready", 5: "ready", 6: "ready", 7: None}
    drop_mm = None
    stage = after[left_idx]

    if left_idx == 0:
        if moving:
            # already received the cup, carry it toward ice
            stage, drop_mm = "empty_cup", None
        else:
            # drop during the first 0.55 of the pause, then seated
            if pause_frac < 0.20:
                stage, drop_mm = None, None  # not yet released
            elif pause_frac < 0.75:
                frac = (pause_frac - 0.20) / 0.55
                stage, drop_mm = "empty_cup", 16 * (1 - frac)
            else:
                stage, drop_mm = "empty_cup", 0.0
    elif left_idx == 6:
        # Pickup A: guest takes the cup late in the pause, and it stays gone
        if moving:
            stage = None
        elif pause_frac > 0.45:
            stage = None
    elif left_idx == 7:
        stage = None
    return stage, drop_mm


def render_gif_frame(t, dpi=96):
    fig = plt.figure(figsize=(8.4, 5.6), dpi=dpi)
    ax = fig.add_axes([0.04, 0.13, 0.93, 0.78])
    ax.set_facecolor("#F3EFE6")

    steps, moving, phase, pause_frac = motion_state(t)
    deg = np.linspace(-8, 368, 761)
    zt = z_track(deg) * ZEX
    ax.axhline(0, color=PLATE_EDGE, lw=1.0, ls=(0, (3, 2)), zorder=2, alpha=0.8)
    ax.fill_between(xmm(deg), zt - 8, zt, color=RAIL, zorder=2, linewidth=0)
    ax.plot(xmm(deg), zt, color=PAD_EDGE, lw=1.2, zorder=3)

    for st in STATIONS:
        ax.axvline(xmm(st["proc"]), color=st["color"], lw=0.5, alpha=0.35, zorder=1)
        T(ax, xmm(st["proc"]), 150, st["name"], fontsize=5.8, color=st["color"])

    # faint funnel at load
    xload = xmm(0)
    ax.plot([xload - 22, xload - 18], [90, 8], color="#5E7E86", lw=0.8,
            alpha=0.45, zorder=3)
    ax.plot([xload + 22, xload + 18], [90, 8], color="#5E7E86", lw=0.8,
            alpha=0.45, zorder=3)

    for i in range(8):
        proc_unwrapped = 45.0 * i + 45.0 * steps
        base = proc_unwrapped % 360.0
        copies = (base, base - 360.0, base + 360.0)
        zpt = float(z_puck_top(proc_unwrapped))
        zpt_d = zpt * ZEX
        z_floor_d = zpt_d - WELL_H
        stage, drop_mm = puck_stage(i, steps, moving, pause_frac)
        for proc in copies:
            # show a peek at the left edge when wrapping from B, but
            # do not repeat the load station at 360 deg on the right
            if proc < -22 or proc > 348:
                continue
            x = xmm(proc)
            draw_puck_unrolled(ax, x, zpt_d, zorder=5)
            # deck-slot tick
            ax.plot([x, x], [-5, 6], color=PLATE_EDGE, lw=3.2, alpha=0.35,
                    zorder=4, solid_capstyle="round")
            if drop_mm is not None:
                draw_cup_unrolled(ax, x, z_floor_d + drop_mm, "empty_cup", zorder=7)
            elif stage:
                draw_cup_unrolled(ax, x, z_floor_d, stage, zorder=6)

    T(ax, xmm(174), 168, "v2.3   ·   cam-track cycle   ·   unrolled  ·   Z  x  2.4",
      fontsize=8.2)
    # status + pips well below the track valley (z_track at load * 2.4 ~= -106)
    T(ax, xmm(174), -124, phase, fontsize=7.0,
      color=MOVES if moving else FIXED)
    completed = int(round(steps)) if not moving else int(math.floor(steps))
    pip0 = xmm(8)
    for k in range(8):
        if k < completed:
            col = MOVES
        elif k == completed and not moving and steps >= k:
            col = FIXED
        else:
            col = "#D0CBC1"
        ax.add_patch(Circle((pip0 + k * 16, -124), 4.0, facecolor=col,
                            edgecolor="none", zorder=8, clip_on=False))

    ax.set_xlim(-62, xmm(348))
    ax.set_ylim(-142, 182)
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
    gif = OUT / "v23_cam_track_cycle.gif"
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
