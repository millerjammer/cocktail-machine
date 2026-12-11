#!/usr/bin/env python3
"""v2.3 concept diagrams: 8-position turntable with fixed load cells.

Outputs (this folder):
  v23_turntable_fixed_load_cells.png
  v23_turntable_index_animation.gif
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import (
    Arc,
    Circle,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MPath
from PIL import Image

OUT = Path("/workspace/cocktail-machine/docs/v23_concept")

# Geometry in mm. Glass-circle radius is raised from v2.2's 130 mm so that
# eight 100 mm pucks keep a ~11 mm gap (2*145*sin(22.5°) - 100).
N = 8
RG, RO, RI = 145.0, 212.0, 82.0
PUCK_D, FOOT_D, HOLE_D, GLASS_D = 100.0, 60.0, 104.0, 86.0
CELL_LEN, CELL_W, PAD_D, LED_R = 80.0, 12.7, 62.0, 198.0

# Section-view heights
PLATE_T, LIP_Z = 10.0, 10.0
FOOT_TRAVEL, LIFT = -4.0, 1.0
PAD_TOP = FOOT_TRAVEL + LIFT          # -3
RAMP_DROP, PAD_FLAT, RAMP_LEN = 3.5, 54.0, 20.0
HOLE = (FOOT_D + 4) / 2               # 32 mm half-width of the through-hole

def pos_angle(i: float) -> float:
    """Position 0 = front (−Y), increasing CCW from above (same as v2.2)."""
    return math.radians(-90.0 + 360.0 / N * i)

def xy(r, ang):
    return r * math.cos(ang), r * math.sin(ang)

# 4 make stations on the back/side arc, 4 load/unload on the guest arc.
# CCW order matches v2.2's Ice → Pour → Stir after a weigh-in station.
STATIONS = [
    dict(kind="pickup", name="PICKUP A", sub="load / unload", color="#1F8A4C"),
    dict(kind="pickup", name="PICKUP B", sub="load / unload", color="#1F8A4C"),
    dict(kind="glass",  name="GLASS / LOAD", sub="weigh-in  ·  make 1", color="#1C8A8A"),
    dict(kind="ice",    name="ICE", sub="make 2", color="#2E7BC4"),
    dict(kind="pour",   name="POUR", sub="make 3", color="#C47A12"),
    dict(kind="stir",   name="STIR", sub="make 4", color="#7A4EA3"),
    dict(kind="pickup", name="PICKUP C", sub="load / unload", color="#1F8A4C"),
    dict(kind="pickup", name="PICKUP D", sub="load / unload", color="#1F8A4C"),
]

# Explicit label anchors (x, y, ha, va) so nothing relies on radial guesswork.
LABEL_POS = {
    0: (0, -248, "center", "top"),
    1: (232, -188, "left", "center"),
    2: (258, 0, "left", "center"),
    3: (232, 188, "left", "center"),
    4: (0, 248, "center", "bottom"),
    5: (-232, 188, "right", "center"),
    6: (-258, 0, "right", "center"),
    7: (-232, -188, "right", "center"),
}

BG, INK, INK_SOFT = "#F6F3EC", "#1C2428", "#5A656C"
MOVES, FIXED = "#1B8A8C", "#C0561A"
PLATE, PLATE_EDGE = "#9ED4D6", "#2F7C7E"
PUCK, PUCK_EDGE = "#F4EFE6", "#8A7B66"
FOOT_C, FOOT_EDGE = "#E2D3B8", "#7A6A52"
FRAME_EDGE, DECK = "#7A7468", "#E7E1D4"
CELL_C, PAD_C, PAD_EDGE = "#C56A28", "#E8C27A", "#A07A30"
LED_DIM, LED_GREEN, LED_AMBER = "#D0CBC1", "#22C55E", "#F0A020"
LED_CYAN, LED_BLUE = "#20B8C8", "#3B82F6"
FONT = "IBM Plex Sans"


def setup_style():
    plt.rcParams.update({
        "font.family": FONT,
        "font.size": 9,
        "text.color": INK,
        "figure.facecolor": BG,
        "savefig.facecolor": BG,
        "axes.facecolor": BG,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def T(ax, x, y, s, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("fontfamily", FONT)
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    kw.setdefault("clip_on", False)
    return ax.text(x, y, s, **kw)


def circle_path(cx, cy, r, n=256, ccw=True):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    if not ccw:
        t = t[::-1]
    verts = np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])
    verts = np.vstack([verts, verts[0]])
    codes = [MPath.MOVETO] + [MPath.LINETO] * (n - 1) + [MPath.CLOSEPOLY]
    return verts, codes


def plate_path(angle_rad):
    verts, codes = circle_path(0, 0, RO, 360, True)
    v2, c2 = circle_path(0, 0, RI, 180, False)
    verts, codes = np.vstack([verts, v2]), codes + c2
    for i in range(N):
        x, y = xy(RG, pos_angle(i) + angle_rad)
        vh, ch = circle_path(x, y, HOLE_D / 2, 80, False)
        verts, codes = np.vstack([verts, vh]), codes + ch
    return MPath(verts, codes)


@dataclass
class Cup:
    stage: str
    weight: int


def default_cups():
    return [
        Cup("ready", 318), None,
        Cup("weighed", 184), Cup("iced", 246), Cup("poured", 322), Cup("stir", 322),
        None, Cup("empty", 180),
    ]


def led_for(kind, cup, moving):
    if moving:
        return "#E0C080" if kind in ("ice", "pour", "stir", "glass") else "#8FCB9B"
    if cup is None:
        return LED_DIM
    if kind in ("ice", "pour", "stir"):
        return LED_AMBER
    if kind == "glass":
        return LED_CYAN
    return LED_GREEN if cup.stage == "ready" else LED_BLUE


def action_label(kind, cup):
    if cup is None:
        return None
    return {
        "glass": "weigh",
        "ice": "ice",
        "pour": "pour",
        "stir": "stir",
        "pickup": "ready" if cup.stage == "ready" else "loaded",
    }[kind]


# ---------------------------------------------------------------------------
# Top view
# ---------------------------------------------------------------------------
def draw_fixed_hardware(ax, led_colors, glow=True):
    ax.add_patch(Circle((0, 0), 248, facecolor=DECK, edgecolor="none", zorder=0.5))
    rv, rc = circle_path(0, 0, 230, 360, True)
    v2, c2 = circle_path(0, 0, 186, 360, False)
    ax.add_patch(PathPatch(MPath(np.vstack([rv, v2]), rc + c2),
                           facecolor="#E1DACB", edgecolor=FRAME_EDGE,
                           lw=0.8, zorder=0.8, alpha=0.95))
    ax.add_patch(Circle((0, 0), 76, facecolor="#CFC8BA", edgecolor=FRAME_EDGE,
                        lw=0.8, zorder=0.9))
    ax.add_patch(Circle((0, 0), 64, facecolor="#E8E2D6", edgecolor=FRAME_EDGE,
                        lw=0.55, zorder=0.95, linestyle="--"))

    for i, st in enumerate(STATIONS):
        a = pos_angle(i)
        ux, uy = math.cos(a), math.sin(a)
        tx, ty = -uy, ux
        cx, cy = xy(RG, a)

        cell_cx = cx + ux * (CELL_LEN / 2 - 8)
        cell_cy = cy + uy * (CELL_LEN / 2 - 8)
        corners = []
        for sx, sy in [(-CELL_LEN / 2, -CELL_W / 2), (CELL_LEN / 2, -CELL_W / 2),
                       (CELL_LEN / 2, CELL_W / 2), (-CELL_LEN / 2, CELL_W / 2)]:
            corners.append((cell_cx + ux * sx + tx * sy,
                            cell_cy + uy * sx + ty * sy))
        ax.add_patch(Polygon(corners, closed=True, facecolor=CELL_C,
                             edgecolor="#7A3E14", lw=0.7, zorder=1.2))
        for off in (CELL_LEN / 2 - 10, CELL_LEN / 2 - 22):
            ax.add_patch(Circle((cell_cx + ux * off, cell_cy + uy * off), 1.8,
                                facecolor="#E8D2B8", edgecolor="#7A3E14",
                                lw=0.4, zorder=1.3))

        ax.add_patch(Circle((cx, cy), PAD_D / 2 + 1.5, facecolor=PAD_C,
                            edgecolor=PAD_EDGE, lw=0.9, zorder=1.4))
        ax.add_patch(Circle((cx, cy), 10, facecolor="#F3E2B5",
                            edgecolor=PAD_EDGE, lw=0.4, zorder=1.45, alpha=0.85))
        for sign in (-1, 1):
            p0 = (cx + tx * sign * (PAD_D / 2 - 2), cy + ty * sign * (PAD_D / 2 - 2))
            p1 = (cx + tx * sign * (PAD_D / 2 + 18) + ux * 14,
                  cy + ty * sign * (PAD_D / 2 + 18) + uy * 14)
            p2 = (cx + tx * sign * (PAD_D / 2 + 18) - ux * 14,
                  cy + ty * sign * (PAD_D / 2 + 18) - uy * 14)
            ax.add_patch(Polygon([p0, p1, p2], closed=True, facecolor=PAD_C,
                                 edgecolor=PAD_EDGE, lw=0.4, alpha=0.75, zorder=1.35))

        led_col = led_colors[i]
        arc0 = math.degrees(a) - 11
        if glow and led_col not in (LED_DIM,):
            ax.add_patch(Wedge((0, 0), LED_R + 10, arc0, arc0 + 22, width=16,
                               facecolor=led_col, edgecolor="none",
                               alpha=0.18, zorder=1.5))
        for k in range(5):
            lx, ly = xy(LED_R, a + math.radians(-9 + k * 4.5))
            ax.add_patch(Circle((lx, ly), 3.3, facecolor=led_col,
                                edgecolor="#333333", lw=0.3, zorder=1.6))
            if led_col != LED_DIM:
                ax.add_patch(Circle((lx, ly), 5.2, facecolor=led_col,
                                    edgecolor="none", alpha=0.28, zorder=1.55))


def draw_plate(ax, angle_rad, alpha=0.62):
    ax.add_patch(PathPatch(plate_path(angle_rad), facecolor=PLATE,
                           edgecolor=PLATE_EDGE, lw=1.4, alpha=alpha, zorder=2.0))
    ax.add_patch(Circle((0, 0), RO, fill=False, edgecolor="#E8FBFC",
                        lw=0.6, alpha=0.5, zorder=2.05))
    ax.add_patch(Circle((0, 0), RI, facecolor="#B8D4D5", edgecolor=PLATE_EDGE,
                        lw=0.9, alpha=min(1, alpha + 0.1), zorder=2.1))
    ax.add_patch(Circle((0, 0), 48, facecolor="#CDE3E4", edgecolor=PLATE_EDGE,
                        lw=0.6, zorder=2.12, alpha=alpha))
    tick_a = pos_angle(0) + angle_rad
    x0, y0 = xy(RI + 2, tick_a)
    x1, y1 = xy(RI + 18, tick_a)
    ax.plot([x0, x1], [y0, y1], color=PLATE_EDGE, lw=2.0, zorder=2.2,
            solid_capstyle="round")


def draw_glass_top(ax, x, y, stage, z=3.0):
    ax.add_patch(Circle((x, y), PUCK_D / 2, facecolor=PUCK, edgecolor=PUCK_EDGE,
                        lw=0.9, zorder=z))
    ax.add_patch(Circle((x, y), PUCK_D / 2 - 4, fill=False, edgecolor="#D9D0C2",
                        lw=0.5, zorder=z + 0.05))
    ax.add_patch(Circle((x, y), GLASS_D / 2, facecolor="#E7F2F6", edgecolor="#6E8F99",
                        lw=1.1, alpha=0.88, zorder=z + 0.1))
    ax.add_patch(Circle((x, y), GLASS_D / 2 - 3.2, facecolor="#F7FBFC",
                        edgecolor="#A8C2C8", lw=0.4, alpha=0.9, zorder=z + 0.12))
    liquid = None
    if stage == "iced":
        liquid = "#E8F2F8"
    elif stage in ("poured", "stir", "ready"):
        liquid = {"poured": "#B03A3A", "stir": "#A33B48", "ready": "#B13A44"}[stage]
    if liquid:
        ax.add_patch(Circle((x, y), GLASS_D / 2 - 5, facecolor=liquid,
                            edgecolor="none", alpha=0.72, zorder=z + 0.15))
    if stage in ("iced", "poured", "ready", "stir"):
        rng = np.random.default_rng(int(abs(x * 17 + y * 9)) % 10000)
        for _ in range(4):
            ox, oy = rng.uniform(-14, 14), rng.uniform(-14, 14)
            if ox * ox + oy * oy > 18 * 18:
                continue
            s = rng.uniform(5.5, 8.0)
            rec = Rectangle((x + ox - s / 2, y + oy - s / 2), s, s,
                            angle=rng.uniform(0, 45), facecolor="#F4FBFF",
                            edgecolor="#C5D8E0", lw=0.3, alpha=0.85,
                            zorder=z + 0.2, rotation_point="center")
            ax.add_patch(rec)
    ax.add_patch(Circle((x - 14, y + 16), 7.5, facecolor="white",
                        edgecolor="none", alpha=0.45, zorder=z + 0.25))


def color_dot(ax, x, y, color, r=4.0, z=8):
    ax.add_patch(Circle((x, y), r, facecolor=color, edgecolor="#2A2A2A",
                        lw=0.25, zorder=z, clip_on=False))


def draw_station_labels(ax, fs=8.2, fss=6.5):
    for i, st in enumerate(STATIONS):
        x, y, ha, va = LABEL_POS[i]
        # color dot on the plate-facing side of the label
        if ha == "center" and va == "bottom":      # top (POUR)
            color_dot(ax, x, y - 9, st["color"])
            T(ax, x, y, st["name"], fontsize=fs, fontweight="bold", ha=ha, va="bottom")
            T(ax, x, y + 13, st["sub"], fontsize=fss, ha=ha, va="bottom", color=INK_SOFT)
        elif ha == "center" and va == "top":       # bottom (PICKUP A)
            color_dot(ax, x, y + 9, st["color"])
            T(ax, x, y, st["name"], fontsize=fs, fontweight="bold", ha=ha, va="top")
            T(ax, x, y - 13, st["sub"], fontsize=fss, ha=ha, va="top", color=INK_SOFT)
        elif ha == "left":                         # right side
            color_dot(ax, x - 7, y, st["color"])
            T(ax, x + 1, y + 7, st["name"], fontsize=fs, fontweight="bold", ha=ha, va="center")
            T(ax, x + 1, y - 7, st["sub"], fontsize=fss, ha=ha, va="center", color=INK_SOFT)
        else:                                      # left side
            color_dot(ax, x + 7, y, st["color"])
            T(ax, x - 1, y + 7, st["name"], fontsize=fs, fontweight="bold", ha=ha, va="center")
            T(ax, x - 1, y - 7, st["sub"], fontsize=fss, ha=ha, va="center", color=INK_SOFT)


def draw_weight_badges(ax, cups, moving):
    """Compact grams readout in the centre of each parked glass."""
    if moving:
        return
    for i, st in enumerate(STATIONS):
        cup = cups[i]
        if cup is None:
            continue
        x, y = xy(RG, pos_angle(i))
        txt = f"{cup.weight} g"
        w, h = 32, 13
        ax.add_patch(FancyBboxPatch(
            (x - w / 2, y - h / 2), w, h,
            boxstyle="round,pad=0.25,rounding_size=3.2",
            facecolor="#FFFCF6", edgecolor=st["color"], lw=0.9,
            zorder=6.0, mutation_aspect=1, clip_on=False,
        ))
        T(ax, x, y, txt, fontsize=6.4, fontweight="medium", zorder=6.1, color=INK)


def draw_hub_arrow(ax, small=False):
    r = 36
    ax.add_patch(Arc((0, 0), 2 * r, 2 * r, angle=0, theta1=40, theta2=300,
                     color=MOVES, lw=1.6, zorder=5))
    head_a = math.radians(40)
    hx, hy = xy(r, head_a)
    ta = head_a + math.pi / 2
    ax.annotate(
        "",
        xy=(hx + 3 * math.cos(ta), hy + 3 * math.sin(ta)),
        xytext=(hx - 8 * math.cos(ta), hy - 8 * math.sin(ta)),
        arrowprops=dict(arrowstyle="-|>", color=MOVES, lw=1.6, mutation_scale=10),
        zorder=5,
    )
    T(ax, 0, -1, "45°", fontsize=8 if not small else 7.2, fontweight="bold", color=MOVES, zorder=5)
    T(ax, 0, -15, "CCW", fontsize=6.2 if not small else 5.6, color=MOVES, zorder=5)


def draw_scale_bar(ax, x0, y, length=100):
    ax.plot([x0, x0 + length], [y, y], color=INK, lw=1.6, solid_capstyle="butt",
            clip_on=False, zorder=8)
    ax.plot([x0, x0], [y - 4, y + 4], color=INK, lw=1.4, clip_on=False, zorder=8)
    ax.plot([x0 + length, x0 + length], [y - 4, y + 4], color=INK, lw=1.4,
            clip_on=False, zorder=8)
    T(ax, x0 + length / 2, y + 11, "100 mm", fontsize=6.5, color=INK, zorder=8)


def draw_in_ax_legend(ax, x, y):
    ax.add_patch(FancyBboxPatch(
        (x, y), 118, 36,
        boxstyle="round,pad=1.4,rounding_size=4",
        facecolor="#FFFCF6", edgecolor="#D0CBC1", lw=0.6, zorder=9, clip_on=False,
    ))
    ax.add_patch(Rectangle((x + 8, y + 20), 12, 10, facecolor=PLATE,
                           edgecolor=PLATE_EDGE, lw=0.6, zorder=9.1, clip_on=False))
    T(ax, x + 26, y + 25, "moves", fontsize=6.6, ha="left", color=MOVES,
      fontweight="bold", zorder=9.2)
    ax.add_patch(Rectangle((x + 8, y + 6), 12, 10, facecolor=CELL_C,
                           edgecolor="#7A3E14", lw=0.6, zorder=9.1, clip_on=False))
    T(ax, x + 26, y + 11, "fixed", fontsize=6.6, ha="left", color=FIXED,
      fontweight="bold", zorder=9.2)


def configure_top_ax(ax, lim=320):
    ax.set_aspect("equal")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.axis("off")


def draw_top_view(ax, plate_angle=0.0, cups=None, moving=False,
                  show_labels=True, show_weights=True, small=False, lim=320):
    if cups is None:
        cups = default_cups()
    leds = [led_for(STATIONS[i]["kind"], cups[i], moving) for i in range(N)]
    draw_fixed_hardware(ax, led_colors=leds, glow=not moving)
    draw_plate(ax, plate_angle, alpha=0.62 if not moving else 0.55)
    for i, cup in enumerate(cups):
        if cup is None:
            continue
        x, y = xy(RG, pos_angle(i) + plate_angle)
        draw_glass_top(ax, x, y, cup.stage)
    if show_labels:
        draw_station_labels(ax, fs=7.6 if small else 8.2, fss=6.0 if small else 6.5)
    if show_weights:
        draw_weight_badges(ax, cups, moving=moving or abs(plate_angle) > 0.02)
    draw_hub_arrow(ax, small=small)
    T(ax, 0, 292 if not small else 278, "BACK  OF  MACHINE",
      fontsize=6.6, color=INK_SOFT)
    T(ax, 0, -292 if not small else -288, "FRONT  ·  GUEST  SIDE",
      fontsize=6.6, color=INK_SOFT)
    # scale bar: lower right, clear of Pickup B
    if small:
        draw_scale_bar(ax, 175, -268)
    else:
        draw_scale_bar(ax, 175, -268)


# ---------------------------------------------------------------------------
# Side sections — zoomed on the lip / foot / pad, short rocks glass
# ---------------------------------------------------------------------------
GLASS_H = 52.0
GLASS_W = 86.0


def pad_polygon(cx=0.0):
    half, z_top, z_lo, th = PAD_FLAT / 2, PAD_TOP, PAD_TOP - RAMP_DROP, 6.0
    xs = [cx - half - RAMP_LEN, cx - half, cx + half, cx + half + RAMP_LEN]
    zs = [z_lo, z_top, z_top, z_lo]
    return list(zip(xs, zs)) + [
        (cx + half + RAMP_LEN, z_lo - th),
        (cx - half - RAMP_LEN, z_lo - th),
    ]


def puck_polygon(cx, shoulder_z):
    """Dish + foot. Shoulder underside is at shoulder_z (on the lip when z=LIP_Z)."""
    dz = shoulder_z - LIP_Z
    foot_bottom = FOOT_TRAVEL + dz
    half, fh, dish_h, floor = PUCK_D / 2, FOOT_D / 2, 7.0, 4.0
    pts = [
        (cx - fh, foot_bottom),
        (cx - fh, shoulder_z),
        (cx - half, shoulder_z),
        (cx - half, shoulder_z + dish_h),
        (cx - half + 5, shoulder_z + dish_h),
        (cx - half + 5, shoulder_z + floor),
        (cx + half - 5, shoulder_z + floor),
        (cx + half - 5, shoulder_z + dish_h),
        (cx + half, shoulder_z + dish_h),
        (cx + half, shoulder_z),
        (cx + fh, shoulder_z),
        (cx + fh, foot_bottom),
    ]
    return pts, shoulder_z + floor, foot_bottom


def glass_polygons(cx, z_base, h=GLASS_H, w=GLASS_W):
    wall = 3.0
    bot, top = w * 0.80, w
    z0, z1 = z_base, z_base + h
    outer = [(cx - bot / 2, z0), (cx - top / 2, z1), (cx + top / 2, z1), (cx + bot / 2, z0)]
    inner = [(cx - bot / 2 + wall, z0 + 2.2), (cx - top / 2 + wall, z1),
             (cx + top / 2 - wall, z1), (cx + bot / 2 - wall, z0 + 2.2)]
    return outer, inner


def liquid_poly(cx, z_base, liq_h, w=GLASS_W, h=GLASS_H):
    wall = 3.5
    bot = w * 0.80 - 2 * wall
    t = min(1.0, liq_h / h)
    top = (w * 0.80 + t * (w - w * 0.80)) - 2 * wall
    z0 = z_base + 2.2
    return [(cx - bot / 2, z0), (cx - top / 2, z0 + liq_h),
            (cx + top / 2, z0 + liq_h), (cx + bot / 2, z0)]


def draw_cell(ax, cx, label=True):
    z_pad_bot = PAD_TOP - RAMP_DROP - 6.0
    h, z1 = 12.7, z_pad_bot - 1.2
    z0 = z1 - h
    x0, w = cx - 18, 78
    ax.add_patch(FancyBboxPatch(
        (x0, z0), w, h, boxstyle="round,pad=0.15,rounding_size=1.1",
        facecolor=CELL_C, edgecolor="#7A3E14", lw=0.8, zorder=2,
    ))
    ax.add_patch(Rectangle((x0 + w * 0.38, z0 + 2), w * 0.18, h - 4,
                           facecolor="#E8A56A", edgecolor="#7A3E14", lw=0.3, zorder=2.1))
    if label:
        T(ax, x0 + w * 0.70, z0 + h / 2, "bar load cell  (fixed)",
          fontsize=6.0, color="white", fontweight="medium", zorder=2.2)
    return z0, z0 + h


def draw_deck(ax, x0, width):
    deck_top = -27.5
    ax.add_patch(Rectangle((x0, -48), width, deck_top + 48,
                           facecolor="#C8BFAE", edgecolor="none", zorder=0))
    ax.axhline(deck_top, color="#6E675A", lw=1.0, zorder=0.5)
    T(ax, x0 + 6, deck_top - 8, "fixed frame  /  deck", fontsize=6.2,
      ha="left", color="#4A453C", style="italic")
    return deck_top


def draw_plate_slab(ax, x_left, x_right):
    if x_right <= x_left:
        return
    ax.add_patch(Rectangle((x_left, 0), x_right - x_left, PLATE_T,
                           facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.8,
                           zorder=4, alpha=0.95))
    ax.plot([x_left, x_right], [PLATE_T, PLATE_T], color="#E8FBFC", lw=0.7, zorder=4.2)


def draw_short_glass(ax, cx, z_base, liquid_h, liquid_color):
    outer, inner = glass_polygons(cx, z_base)
    ax.add_patch(Polygon(outer, closed=True, facecolor="#DCECEE",
                         edgecolor="#5E7E86", lw=0.9, zorder=6, alpha=0.95))
    if liquid_h > 0:
        ax.add_patch(Polygon(liquid_poly(cx, z_base, liquid_h), closed=True,
                             facecolor=liquid_color, edgecolor="none",
                             alpha=0.7, zorder=6.1))
    ax.plot([inner[0][0], inner[1][0]], [inner[0][1], inner[1][1]],
            color="#5E7E86", lw=0.55, zorder=6.2)
    ax.plot([inner[2][0], inner[3][0]], [inner[2][1], inner[3][1]],
            color="#5E7E86", lw=0.55, zorder=6.2)


def annotate(ax, text, xy, xytext, ha="left", rad=0.05, color=INK, fs=6.5):
    ax.annotate(
        text, xy=xy, xytext=xytext, fontsize=fs, ha=ha, va="center",
        color=color, fontfamily=FONT, clip_on=False, zorder=9,
        arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.7,
                        connectionstyle=f"arc3,rad={rad}"),
    )


def draw_section_moving(ax):
    """Puck traveling in its pocket, approaching a pad still under the solid plate."""
    ax.set_facecolor("#F3EFE6")
    cx = -64.0
    pad_x = 40.0
    draw_deck(ax, -150, 300)
    draw_cell(ax, pad_x)
    ax.add_patch(Polygon(pad_polygon(pad_x), closed=True, facecolor=PAD_C,
                         edgecolor=PAD_EDGE, lw=0.8, zorder=3))

    led_x, led_z = pad_x + 70, -10
    ax.add_patch(Circle((led_x, led_z), 4.0, facecolor=LED_DIM,
                        edgecolor="#333", lw=0.4, zorder=3.5))
    T(ax, led_x + 8, led_z + 1, "WS2812B LED", fontsize=5.8, ha="left", color=INK_SOFT)
    T(ax, led_x + 8, led_z - 7, "(fixed, dim)", fontsize=5.6, ha="left", color=INK_SOFT)

    draw_plate_slab(ax, -150, cx - HOLE)
    draw_plate_slab(ax, cx + HOLE, 148)

    _, glass_z, foot_bottom = puck_polygon(cx, LIP_Z)
    fh = FOOT_D / 2
    ax.add_patch(Rectangle((cx - fh, foot_bottom), FOOT_D, LIP_Z - foot_bottom,
                           facecolor=FOOT_C, edgecolor=FOOT_EDGE, lw=0.7, zorder=5.1))
    half, dish_h, floor = PUCK_D / 2, 7.0, 4.0
    dish = [
        (cx - half, LIP_Z), (cx - half, LIP_Z + dish_h),
        (cx - half + 5, LIP_Z + dish_h), (cx - half + 5, LIP_Z + floor),
        (cx + half - 5, LIP_Z + floor), (cx + half - 5, LIP_Z + dish_h),
        (cx + half, LIP_Z + dish_h), (cx + half, LIP_Z),
    ]
    ax.add_patch(Polygon(dish, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=1.0, zorder=5.2))
    draw_short_glass(ax, cx, glass_z, liquid_h=18, liquid_color="#C45C3A")

    for xoff in (-140, 78, 118):
        ax.annotate("", xy=(xoff + 18, 5), xytext=(xoff, 5),
                    arrowprops=dict(arrowstyle="-|>", color=MOVES, lw=1.2, mutation_scale=8),
                    zorder=8)
    T(ax, 96, 17, "direction of travel", fontsize=6.2, color=MOVES,
      ha="left", fontweight="medium")
    T(ax, -148, 22, "PETG plate  (rotates)", fontsize=6.3, ha="left",
      color=MOVES, fontweight="medium")

    T(ax, cx - HOLE - 3, PLATE_T + 5, "lip", fontsize=6.0, ha="right",
      color=PLATE_EDGE, fontweight="medium")
    ax.plot([cx - HOLE - 2, cx - HOLE], [PLATE_T + 3, LIP_Z],
            color=PLATE_EDGE, lw=0.6, zorder=9)

    # saucer callout — left margin, clear of the plate label
    annotate(ax, "puck shoulder\nrests on the lip",
             xy=(cx - PUCK_D / 2 + 2, LIP_Z + 2), xytext=(-148, 58), rad=0.04)
    # foot callout — in the open sky between glass and pad, not on the glass
    annotate(ax, "loose puck rides with the plate;\nfoot hangs through the cutout",
             xy=(cx + fh, foot_bottom + 1), xytext=(8, 64), rad=-0.04)

    z_lo = PAD_TOP - RAMP_DROP
    dx = pad_x - PAD_FLAT / 2 - RAMP_LEN + 2
    ax.plot([cx + fh + 3, pad_x + 16], [FOOT_TRAVEL, FOOT_TRAVEL],
            color=INK_SOFT, lw=0.55, ls="--", zorder=8)
    ax.plot([dx, dx], [FOOT_TRAVEL, z_lo], color=FIXED, lw=1.05, zorder=9)
    ax.plot([dx - 2, dx + 2], [FOOT_TRAVEL, FOOT_TRAVEL], color=FIXED, lw=0.9, zorder=9)
    ax.plot([dx - 2, dx + 2], [z_lo, z_lo], color=FIXED, lw=0.9, zorder=9)
    T(ax, dx - 5, (FOOT_TRAVEL + z_lo) / 2, "2.5 mm\nclearance\nover ramps",
      fontsize=5.8, ha="right", va="center", color=FIXED, fontweight="medium", zorder=9)

    annotate(ax, "upcoming pad  (fixed)\ncrest is 1 mm above\ntraveling foot height",
             xy=(pad_x, PAD_TOP), xytext=(78, 58), rad=0.05)

    T(ax, pad_x + 8, z_lo - 2.4, "ramped lead-in",
      fontsize=5.8, ha="center", va="top", color=PAD_EDGE, zorder=3.2)

    ax.set_xlim(-152, 150)
    ax.set_ylim(-46, 88)
    ax.set_aspect("equal")
    ax.axis("off")
    T(ax, 0, 82, "WHILE MOVING  ·  weight stays on the plate lip",
      fontsize=8.3, fontweight="bold")



def draw_air_gap(ax, zorder=5.45):
    """Bright sliver in the 1 mm gap where the puck shoulder has lifted off the lip."""
    half = PUCK_D / 2
    for sign in (-1, 1):
        xa, xb = sign * HOLE, sign * half
        left, width = min(xa, xb), abs(xb - xa)
        ax.add_patch(Rectangle((left, LIP_Z), width, LIFT,
                               facecolor="#E85D04", edgecolor="none",
                               alpha=0.95, zorder=zorder, clip_on=True))


def populate_contact_closeup(ax):
    """True-scale close-up of the 1 mm lift at the lip, in millimetres."""
    ax.set_facecolor("#FFFCF6")
    shoulder_z = LIP_Z + LIFT
    foot_bottom = FOOT_TRAVEL + LIFT
    fh, half = FOOT_D / 2, PUCK_D / 2
    ax.add_patch(Rectangle((-80, 0), 80 - HOLE, PLATE_T,
                           facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.7, zorder=2))
    ax.add_patch(Polygon(pad_polygon(0), closed=True, facecolor=PAD_C,
                         edgecolor=PAD_EDGE, lw=0.7, zorder=1))
    ax.add_patch(Rectangle((-fh, foot_bottom), FOOT_D, shoulder_z - foot_bottom,
                           facecolor=FOOT_C, edgecolor=FOOT_EDGE, lw=0.7, zorder=3))
    dish_h, floor = 7.0, 4.0
    dish = [
        (-half, shoulder_z), (-half, shoulder_z + dish_h),
        (-half + 5, shoulder_z + dish_h), (-half + 5, shoulder_z + floor),
        (half - 5, shoulder_z + floor), (half - 5, shoulder_z + dish_h),
        (half, shoulder_z + dish_h), (half, shoulder_z),
    ]
    ax.add_patch(Polygon(dish, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=0.8, zorder=3.2))
    draw_air_gap(ax, zorder=4.0)
    # 1 mm gap dimension just outside the left lip
    dim_x = -HOLE - 2.8
    ax.plot([dim_x, dim_x], [LIP_Z, LIP_Z + LIFT], color=FIXED, lw=1.3, zorder=5)
    ax.plot([dim_x - 1.6, dim_x + 1.6], [LIP_Z, LIP_Z], color=FIXED, lw=1.1, zorder=5)
    ax.plot([dim_x - 1.6, dim_x + 1.6], [LIP_Z + LIFT, LIP_Z + LIFT], color=FIXED, lw=1.1, zorder=5)
    ax.text(dim_x - 1.8, LIP_Z + LIFT / 2, "1 mm", fontsize=7.0, ha="right", va="center",
            color=FIXED, fontfamily=FONT, fontweight="bold", clip_on=False, zorder=5)
    ax.text(-38, 15.5, "puck", fontsize=6.0, color=PUCK_EDGE, fontfamily=FONT, ha="center")
    ax.text(-20, -6.4, "pad", fontsize=6.0, color=PAD_EDGE, fontfamily=FONT, ha="center")
    ax.text(-HOLE - 8, 6.2, "lip", fontsize=6.0, color=PLATE_EDGE, fontfamily=FONT, ha="right")
    ax.set_xlim(-48, 14)
    ax.set_ylim(-8, 19)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#8A8478")
        spine.set_linewidth(0.9)
    ax.set_title("×3   contact at the lip", fontsize=6.4, pad=4,
                 fontfamily=FONT, fontweight="bold", color=INK)


def draw_section_stopped(ax):
    ax.set_facecolor("#F3EFE6")
    cx = 0.0
    shoulder_z = LIP_Z + LIFT
    draw_deck(ax, -150, 300)
    draw_cell(ax, cx)
    ax.add_patch(Polygon(pad_polygon(cx), closed=True, facecolor=PAD_C,
                         edgecolor=PAD_EDGE, lw=0.8, zorder=3))

    led_x, led_z = -100, -10
    ax.add_patch(Circle((led_x, led_z), 4.3, facecolor=LED_AMBER,
                        edgecolor="#333", lw=0.4, zorder=3.5))
    ax.add_patch(Circle((led_x, led_z), 7.2, facecolor=LED_AMBER,
                        edgecolor="none", alpha=0.25, zorder=3.4))
    ax.add_patch(Polygon(
        [(led_x - 8, led_z + 3), (led_x + 8, led_z + 3),
         (led_x + 14, -0.3), (led_x - 14, -0.3)],
        closed=True, facecolor=LED_AMBER, edgecolor="none", alpha=0.16, zorder=1.2,
    ))
    T(ax, led_x, led_z - 9, "WS2812B LED", fontsize=5.8, color=INK_SOFT)
    T(ax, led_x, led_z - 16, "(fixed, lit)", fontsize=5.6, color=INK_SOFT)

    draw_plate_slab(ax, -150, -HOLE)
    draw_plate_slab(ax, HOLE, 148)

    _, glass_z, foot_bottom = puck_polygon(cx, shoulder_z)
    fh = FOOT_D / 2
    ax.add_patch(Rectangle((cx - fh, foot_bottom), FOOT_D, shoulder_z - foot_bottom,
                           facecolor=FOOT_C, edgecolor=FOOT_EDGE, lw=0.7, zorder=5.0))
    half, dish_h, floor = PUCK_D / 2, 7.0, 4.0
    dish = [
        (cx - half, shoulder_z), (cx - half, shoulder_z + dish_h),
        (cx - half + 5, shoulder_z + dish_h), (cx - half + 5, shoulder_z + floor),
        (cx + half - 5, shoulder_z + floor), (cx + half - 5, shoulder_z + dish_h),
        (cx + half, shoulder_z + dish_h), (cx + half, shoulder_z),
    ]
    ax.add_patch(Polygon(dish, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=1.0, zorder=5.2))
    draw_air_gap(ax, zorder=5.4)
    draw_short_glass(ax, cx, glass_z, liquid_h=28, liquid_color="#B13A44")

    T(ax, -100, 5, "plate", fontsize=6.0, color="#E8FBFC", fontweight="medium")

    dim_x = HOLE + 8
    ax.plot([dim_x, dim_x], [LIP_Z, LIP_Z + LIFT], color=FIXED, lw=1.2, zorder=9)
    ax.plot([dim_x - 2.4, dim_x + 2.4], [LIP_Z, LIP_Z], color=FIXED, lw=1.0, zorder=9)
    ax.plot([dim_x - 2.4, dim_x + 2.4], [LIP_Z + LIFT, LIP_Z + LIFT], color=FIXED, lw=1.0, zorder=9)
    T(ax, dim_x + 5, LIP_Z + 0.5, "1 mm", fontsize=6.6, ha="left",
      color=FIXED, fontweight="bold", zorder=9)
    T(ax, -HOLE - 3, PLATE_T + 5, "lip", fontsize=6.0, ha="right",
      color=PLATE_EDGE, fontweight="medium")
    ax.plot([-HOLE - 2, -HOLE], [PLATE_T + 3, LIP_Z], color=PLATE_EDGE, lw=0.6, zorder=9)

    annotate(ax, "1 mm air gap  —  puck is lifted\noff the lip; the plate carries no load",
             xy=(-PUCK_D / 2 + 1, LIP_Z + LIFT / 2), xytext=(-148, 66), rad=0.04)
    # Keep this callout low on the right, under where the inset will sit
    annotate(ax, "foot sits fully on the pad;\nwhole glass weight is on the cell",
             xy=(fh - 2, PAD_TOP), xytext=(68, 20), rad=0.0)

    path_x = -122
    T(ax, path_x, 52, "weight path", fontsize=5.8, color=FIXED, fontweight="medium")
    ax.annotate("", xy=(path_x, -14), xytext=(path_x, 48),
                arrowprops=dict(arrowstyle="-|>", color=FIXED, lw=1.1, mutation_scale=8),
                zorder=9)
    T(ax, path_x + 6, 28, "glass → puck\n→ pad → cell\n→ frame",
      fontsize=5.8, ha="left", va="center", color=FIXED, zorder=9)

    T(ax, PAD_FLAT / 2 + RAMP_LEN - 2, PAD_TOP - RAMP_DROP - 2.2, "ramp",
      fontsize=5.8, ha="left", va="top", color=PAD_EDGE, zorder=3.2)

    ax.set_xlim(-152, 150)
    ax.set_ylim(-46, 88)
    ax.set_aspect("equal")
    ax.axis("off")
    T(ax, -20, 82, "AT A STOP  ·  weight transfers to the fixed load cell",
      fontsize=8.3, fontweight="bold")

    ins = ax.inset_axes([0.70, 0.55, 0.29, 0.38])
    populate_contact_closeup(ins)
    ax.indicate_inset_zoom(ins, edgecolor="#8A8478", linewidth=0.8, alpha=0.85)


def build_static():
    setup_style()
    fig = plt.figure(figsize=(15.0, 12.6), dpi=136)

    fig.text(0.5, 0.978, "v2.3  ·  How the cups move, and the load cells don’t",
             ha="center", va="top", fontsize=17.4, fontfamily=FONT,
             color=INK, fontweight="bold")
    fig.text(
        0.5, 0.952,
        "Eight-position turntable   ·   4 make stations + 4 load / unload   ·   "
        "electronics stay on the fixed frame  (no slip ring)",
        ha="center", va="top", fontsize=8.8, color=INK_SOFT, fontfamily=FONT,
    )
    fig.text(
        0.5, 0.932,
        "TOP VIEW   ·   the plate is clear / white PETG, so the fixed pads and LEDs show through",
        ha="center", va="top", fontsize=8.0, color=INK, fontfamily=FONT, fontweight="medium",
    )

    gs = fig.add_gridspec(
        2, 2,
        left=0.03, right=0.98, top=0.918, bottom=0.048,
        hspace=0.10, wspace=0.06,
        height_ratios=[1.22, 0.90],
    )
    ax_top = fig.add_subplot(gs[0, :])
    ax_mv = fig.add_subplot(gs[1, 0])
    ax_st = fig.add_subplot(gs[1, 1])

    configure_top_ax(ax_top, lim=312)
    draw_top_view(ax_top, cups=default_cups(), moving=False,
                  show_labels=True, show_weights=True, small=False)
    draw_in_ax_legend(ax_top, -308, 248)

    draw_section_moving(ax_mv)
    draw_section_stopped(ax_st)

    fig.text(
        0.5, 0.014,
        "Decoupling (same idea as the v2.2 pour pad, now at all 8 stops):  "
        "the puck sits on a stepped lip in the plate while traveling.  "
        "At each 45° stop a fixed pad — 1 mm above traveling foot height, with ramped lead-ins — "
        "picks up the foot, lifts the puck off the lip, and puts the whole glass weight on the load cell.",
        ha="center", va="bottom", fontsize=7.1, color=INK_SOFT, fontfamily=FONT,
    )

    png = OUT / "v23_turntable_fixed_load_cells.png"
    fig.savefig(png, dpi=136, facecolor=fig.get_facecolor())
    plt.close(fig)
    return png


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------
def snap(spec):
    return [None if it is None else Cup(*it) for it in spec]


def animation_story():
    return [
        snap([("ready", 318), None,
              ("weighed", 184), ("iced", 246), ("poured", 322), ("stir", 322),
              None, ("empty", 180)]),
        snap([("empty", 180), None,
              None, ("iced", 246), ("poured", 322), ("stir", 322),
              ("ready", 322), None]),
        snap([None, ("empty", 182),
              None, None, ("poured", 322), ("stir", 322),
              ("ready", 322), ("ready", 322)]),
        snap([("ready", 322), None,
              ("weighed", 182), None, None, ("stir", 322),
              ("ready", 322), ("ready", 322)]),
        snap([("ready", 322), ("ready", 322),
              None, ("iced", 244), None, None,
              ("ready", 322), None]),
        snap([None, ("ready", 322),
              ("weighed", 186), None, ("poured", 320), None,
              None, ("empty", 178)]),
        snap([("empty", 178), None,
              None, ("iced", 248), None, ("stir", 320),
              None, None]),
        snap([None, ("empty", 178),
              None, None, ("poured", 324), None,
              ("ready", 320), None]),
    ]


def ease_in_out(t):
    return t * t * (3.0 - 2.0 * t)


def draw_gif_chrome(ax, moving, step_i, n_steps=8):
    T(ax, 0, 318, "v2.3   ·   cups ride the plate,   load cells and LEDs stay fixed",
      fontsize=8.4, fontweight="bold")
    status = "indexing  45°" if moving else "stopped  ·  weighing"
    T(ax, 0, -308, status, fontsize=7.2, color=MOVES if moving else FIXED,
      fontweight="medium")
    total_w = 8 * 14
    x0 = -total_w / 2
    for k in range(n_steps):
        if k == step_i and not moving:
            col = FIXED
        elif k < step_i or (k == step_i and moving):
            col = MOVES
        else:
            col = "#D0CBC1"
        ax.add_patch(Circle((x0 + k * 14, -320), 3.3, facecolor=col,
                            edgecolor="none", zorder=8, clip_on=False))


def render_frame(cups, angle, moving, step_i, dpi=96):
    fig = plt.figure(figsize=(7.2, 7.55), dpi=dpi)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    configure_top_ax(ax, lim=328)
    draw_top_view(ax, plate_angle=angle, cups=cups, moving=moving,
                  show_labels=True, show_weights=not moving, small=True, lim=328)
    draw_in_ax_legend(ax, -322, 255)
    draw_gif_chrome(ax, moving, step_i)
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    plt.close(fig)
    return rgba


def build_gif():
    setup_style()
    states = animation_story()
    n = len(states)
    frames, durations = [], []
    MOVE_FRAMES, MOVE_MS, PAUSE_MS, HOLD_FIRST = 6, 480, 600, 700

    def add(rgba, ms):
        frames.append(Image.fromarray(rgba).convert("RGB"))
        durations.append(ms)

    for i, cups in enumerate(states):
        add(render_frame(cups, 0.0, False, i), HOLD_FIRST if i == 0 else PAUSE_MS)
        for f in range(MOVE_FRAMES):
            t = ease_in_out((f + 1) / MOVE_FRAMES)
            add(render_frame(cups, t * (2 * math.pi / N), True, i),
                MOVE_MS // MOVE_FRAMES)

    w, h = frames[0].size
    sample = frames[:: max(1, len(frames) // 6)]
    strip = Image.new("RGB", (w, h * len(sample)))
    for j, im in enumerate(sample):
        strip.paste(im, (0, j * h))
    palette = strip.quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]

    gif = OUT / "v23_turntable_index_animation.gif"
    q[0].save(
        gif, save_all=True, append_images=q[1:], duration=durations,
        loop=0, optimize=True, disposal=2,
    )
    return gif, len(frames), sum(durations)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    png = build_static()
    gif, nframes, total_ms = build_gif()
    print(f"PNG  {png}  {png.stat().st_size / 1024:.1f} KB")
    print(f"GIF  {gif}  {gif.stat().st_size / 1024:.1f} KB  "
          f"{nframes} frames  {total_ms / 1000:.2f} s")


if __name__ == "__main__":
    main()
