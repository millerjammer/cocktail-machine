#!/usr/bin/env python3
"""v2.3 cup-dispenser concept figures.

Outputs in this folder:
  v23_cup_dispenser.png
  v23_cup_dispenser_cycle.gif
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
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from PIL import Image

OUT = Path("/workspace/cocktail-machine/docs/v23_concept")

# --- cup: Dart / Solo Ultra Clear TP9D (WebstaurantStore / Dart spec) ---
CUP_RIM = 79.4          # 3 1/8 in
CUP_BASE = 44.45        # 1 3/4 in
CUP_H = 96.84           # 3 13/16 in
CUP_RIM_T = 2.4         # rolled-rim thickness, approximate
PITCH = 10.0            # nominal nest pitch
# --- puck / plate (shrunk for this cup) ---
PUCK_D = 90.0
FOOT_D = 50.0
HOLE = 27.0             # half-width of the foot hole (Ø 54)
PAD_D = 48.0
CRADLE_H = 22.0
FLOOR_T = 3.0
STROKE = 30.0
DROP = 5.0              # cradle-to-hanging-base when fully raised
# --- style ---
BG, INK, INK_SOFT = "#F6F3EC", "#1C2428", "#5A656C"
MOVES, FIXED = "#1B8A8C", "#C0561A"
PLATE, PLATE_EDGE = "#9ED4D6", "#2F7C7E"
PUCK, PUCK_EDGE = "#F4EFE6", "#8A7B66"
FOOT_C, FOOT_EDGE = "#E2D3B8", "#7A6A52"
CELL_C, PAD_C, PAD_EDGE = "#C56A28", "#E8C27A", "#A07A30"
TUBE_C, TUBE_EDGE = "#D7E6EA", "#5E7E86"
SCREW_C, BELT_C = "#B7A48A", "#3D3A36"
CUP_FILL, CUP_EDGE, CUP_RIM_C = "#E7F2F6", "#5E7E86", "#4A6A74"
DECK = "#C8BFAE"
FONT = "IBM Plex Sans"

# Local z: plate top = 0
# Raised shoulder S = 1 + lift  (lift in 0..STROKE)
# Cradle floor = S + FLOOR_T
# Hanging base target = (1+STROKE+FLOOR_T) + DROP = 39
HANG_BASE = 1 + STROKE + FLOOR_T + DROP          # 39.0
CATCH_Z = HANG_BASE + CUP_H - CUP_RIM_T          # underside of rim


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


def cup_width_at(h_from_base):
    t = max(0.0, min(1.0, h_from_base / CUP_H))
    return CUP_BASE + (CUP_RIM - CUP_BASE) * t


def cup_outline(cx, z_base, hanging=False):
    """Outer profile, base at z_base. Rolled rim as a thickened top."""
    z0, z1 = z_base, z_base + CUP_H
    wb, wt = CUP_BASE / 2, CUP_RIM / 2
    # slightly inset just under the rim curl
    under = (CUP_RIM / 2) - 1.1
    pts = [
        (cx - wb, z0),
        (cx - wt + 1.1, z1 - CUP_RIM_T),
        (cx - wt, z1 - CUP_RIM_T * 0.35),
        (cx - wt, z1),
        (cx + wt, z1),
        (cx + wt, z1 - CUP_RIM_T * 0.35),
        (cx + wt - 1.1, z1 - CUP_RIM_T),
        (cx + wb, z0),
    ]
    return pts


def draw_cup(ax, cx, z_base, zorder=6, alpha=0.92, highlight=True):
    pts = cup_outline(cx, z_base)
    ax.add_patch(Polygon(pts, closed=True, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
                         lw=0.7, alpha=alpha, zorder=zorder))
    # rolled rim as a flat-ish capsule
    wr = CUP_RIM / 2
    z1 = z_base + CUP_H
    ax.add_patch(FancyBboxPatch(
        (cx - wr, z1 - CUP_RIM_T), 2 * wr, CUP_RIM_T,
        boxstyle="round,pad=0.05,rounding_size=0.9",
        facecolor=CUP_RIM_C, edgecolor=CUP_EDGE, lw=0.45, zorder=zorder + 0.2,
        alpha=min(1, alpha + 0.05),
    ))
    if highlight:
        ax.plot([cx - wr * 0.45, cx - wr * 0.15],
                [z_base + CUP_H * 0.55, z_base + CUP_H * 0.72],
                color="white", lw=1.0, alpha=0.45 * alpha, zorder=zorder + 0.3,
                solid_capstyle="round")


def draw_nested_stack(ax, cx, bottom_base_z, n=7, skip_bottom=False, zorder=6):
    """Draw n nested cups. bottom_base_z is the lowest cup's base."""
    cups = list(range(n - 1, 0, -1) if skip_bottom else range(n - 1, -1, -1))
    # draw top-to-bottom? actually back (upper) first, then lower in front
    for i in range(n - 1, -1, -1):
        if skip_bottom and i == 0:
            continue
        draw_cup(ax, cx, bottom_base_z + i * PITCH, zorder=zorder + i * 0.05,
                 alpha=0.78 if i else 0.92, highlight=(i < 2))


def draw_puck(ax, cx, shoulder_z, zorder=5):
    """Tapered cradle + foot. shoulder underside at shoulder_z."""
    half, fh = PUCK_D / 2, FOOT_D / 2
    foot_len = 14.0
    foot_bottom = shoulder_z - 0 - foot_len  # foot hangs 14 mm below the shoulder
    # when shoulder is at 0 (on the lip), foot bottom = -14? Wait, earlier: foot
    # protrudes 4 mm below plate underside (plate is 10 mm), so foot_len = 14,
    # foot_bottom = shoulder_z - 14. When shoulder=0, foot at -14. But we wanted
    # foot at -4 when on the lip...
    # Correct: plate is 10 mm (z=0 top, z=-10 underside). Foot protrudes 4 mm
    # below underside: foot_bottom = -14? Underside is -10, +4 below = -14.
    # Previous v2.3 used foot at -4 with plate underside at 0 and top at 10.
    # Here plate top=0, underside=-10, foot bottom = -14 when shoulder=0.
    # Pad lowered top should be 1 mm above traveling foot: -13.
    # I'll use that consistently.
    foot_bottom = shoulder_z - 14.0
    # foot
    ax.add_patch(Rectangle((cx - fh, foot_bottom), FOOT_D, shoulder_z - foot_bottom,
                           facecolor=FOOT_C, edgecolor=FOOT_EDGE, lw=0.6, zorder=zorder))
    # dish / tapered well
    top = shoulder_z + CRADLE_H
    floor = shoulder_z + FLOOR_T
    # inner taper (the well)
    # well top ID ~ 76 mm (cup sits below the rim), floor ID ~ 52 mm
    well_top, well_bot = 76.0 / 2, 52.0 / 2
    outer = [
        (cx - half, shoulder_z),
        (cx - half, top),
        (cx + half, top),
        (cx + half, shoulder_z),
        (cx + fh, shoulder_z),
        (cx + fh, foot_bottom),
        (cx - fh, foot_bottom),
        (cx - fh, shoulder_z),
    ]
    # draw as solid puck with a well cut: path even-odd, or just draw outer and
    # fill the well with background/air later. Simpler: body minus well using
    # a polygon of the section (left wall + floor + right wall).
    body = [
        (cx - half, shoulder_z),
        (cx - half, top),
        (cx - well_top, top),
        (cx - well_bot, floor),
        (cx + well_bot, floor),
        (cx + well_top, top),
        (cx + half, top),
        (cx + half, shoulder_z),
    ]
    ax.add_patch(Polygon(body, closed=True, facecolor=PUCK, edgecolor=PUCK_EDGE,
                         lw=0.9, zorder=zorder + 0.2))
    return floor, foot_bottom


def draw_plate(ax, hole_x=0.0, x0=-130, x1=130):
    """Plate with a through-pocket that travels with the puck."""
    h0, h1 = hole_x - HOLE, hole_x + HOLE
    segments = []
    if h0 > x0:
        segments.append((x0, h0))
    if h1 < x1:
        segments.append((max(h1, x0), x1))
    for xa, xb in segments:
        if xb - xa < 0.5:
            continue
        ax.add_patch(Rectangle((xa, -10), xb - xa, 10,
                               facecolor=PLATE, edgecolor=PLATE_EDGE, lw=0.8,
                               zorder=4, alpha=0.95))
        ax.plot([xa, xb], [0, 0], color="#E8FBFC", lw=0.6, zorder=4.2)


def draw_fixed_ramps(ax, cx=0):
    """Ramps stay under the plate, leading onto the lowered pad."""
    # left and right wedges just outside the hole, under the plate
    z_top = -13.0  # meets lowered pad
    z_lo = z_top - 3.5
    for sign in (-1, 1):
        inner = sign * HOLE
        outer = sign * (HOLE + 18)
        pts = [
            (inner, z_top),
            (inner, z_top - 5),
            (outer, z_lo - 5),
            (outer, z_lo),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor=PAD_C, edgecolor=PAD_EDGE,
                             lw=0.5, zorder=3.2, alpha=0.95))


def draw_lift(ax, cx, lift, zorder=2):
    """Rising circular pad on a T8 lead screw, TAL220 under it."""
    pad_top_down = -13.0
    pad_top = pad_top_down + lift
    pad_h = 6.0
    # pad
    ax.add_patch(FancyBboxPatch(
        (cx - PAD_D / 2, pad_top - pad_h), PAD_D, pad_h,
        boxstyle="round,pad=0.05,rounding_size=1.2",
        facecolor=PAD_C, edgecolor=PAD_EDGE, lw=0.8, zorder=zorder + 0.6,
    ))
    # carriage column
    col_w = 16
    col_bot = -36
    ax.add_patch(Rectangle((cx - col_w / 2, col_bot), col_w, (pad_top - pad_h) - col_bot,
                           facecolor="#D9D0C2", edgecolor="#8A7B66", lw=0.6,
                           zorder=zorder + 0.3))
    # T8 screw (symbolic)
    ax.plot([cx, cx], [col_bot - 2, pad_top - pad_h], color="#6E675A", lw=1.3,
            zorder=zorder + 0.4, linestyle=(0, (1.2, 0.8)))
    # guide rods
    for off in (-10, 10):
        ax.plot([cx + off, cx + off], [col_bot, pad_top - pad_h],
                color="#9A9488", lw=1.0, zorder=zorder + 0.35)
    # load cell under the column
    z0, h, w = -50, 12.7, 78
    x0 = cx - 16
    ax.add_patch(FancyBboxPatch(
        (x0, z0), w, h, boxstyle="round,pad=0.15,rounding_size=1.1",
        facecolor=CELL_C, edgecolor="#7A3E14", lw=0.8, zorder=zorder,
    ))
    ax.add_patch(Rectangle((x0 + w * 0.38, z0 + 2), w * 0.18, h - 4,
                           facecolor="#E8A56A", edgecolor="#7A3E14", lw=0.3,
                           zorder=zorder + 0.1))
    return pad_top, z0, z0 + h


def draw_deck(ax, x0, width):
    deck_top = -52.5
    ax.add_patch(Rectangle((x0, -70), width, deck_top + 70,
                           facecolor=DECK, edgecolor="none", zorder=0))
    ax.axhline(deck_top, color="#6E675A", lw=1.0, zorder=0.5)
    return deck_top


def draw_screws(ax, cx, angle_deg, zorder=8):
    """Two visible separator screws (left & right) with a simple helical flange."""
    pc = 47.5  # shaft centre from axis
    shaft_r, flange = 4.0, 9.0
    z_bot, z_top = CATCH_Z - 12, CATCH_Z + 18
    for sign in (-1, 1):
        sx = cx + sign * pc
        ax.add_patch(Rectangle((sx - shaft_r, z_bot), 2 * shaft_r, z_top - z_bot,
                               facecolor=SCREW_C, edgecolor="#6A5A46", lw=0.5,
                               zorder=zorder))
        # 3 turns of a hook flange, phase-shifted by angle
        for k in range(4):
            zc = z_bot + 4 + k * PITCH + (angle_deg / 360.0) * PITCH * 0.0
            # show a hook pointing inward at a phase
            phase = (angle_deg + k * 90) * math.pi / 180.0
            # hook visible when the thread is on the inner side
            inward = math.cos(phase)  # 1 = hook toward the cup
            if sign < 0:
                inward = math.cos(phase + math.pi)
            tip = sx - sign * (shaft_r + 5.5)
            if (sign < 0 and math.cos(phase) > -0.15) or (sign > 0 and math.cos(phase) < 0.15):
                z_k = CATCH_Z - 6 + k * (PITCH / 2) + (angle_deg / 360.0) * 2
                z_k = z_bot + 3 + ((k * 90 + angle_deg) % 360) / 360.0 * (z_top - z_bot - 8)
                ax.add_patch(Polygon(
                    [(sx - sign * shaft_r, z_k - 1.2),
                     (tip, z_k),
                     (sx - sign * shaft_r, z_k + 1.2)],
                    closed=True, facecolor="#8A6A3A", edgecolor="#5A4A30",
                    lw=0.4, zorder=zorder + 0.2,
                ))
        # pulley above the throat
        pr = 8.0
        ax.add_patch(Circle((sx, z_top + 8), pr, facecolor="#E8E0D4",
                            edgecolor="#5A5044", lw=0.6, zorder=zorder + 0.3))
        # rotation tick
        a = math.radians(angle_deg)
        ax.plot([sx, sx + pr * math.cos(a)], [z_top + 8, z_top + 8 + pr * math.sin(a)],
                color=FIXED, lw=1.2, zorder=zorder + 0.4, solid_capstyle="round")
    return z_top + 8


def draw_tube_and_motor(ax, cx, pulley_z, zorder=7):
    id_ = 86.0 / 2
    od = 91.0 / 2
    z0, z1 = CATCH_Z + 16, 210
    # tube walls
    for sign in (-1, 1):
        ax.add_patch(Rectangle((cx + sign * id_ if sign < 0 else cx + id_, z0),
                               od - id_, z1 - z0,
                               facecolor=TUBE_C, edgecolor=TUBE_EDGE, lw=0.6,
                               zorder=zorder))
        # actually both walls:
    ax.add_patch(Rectangle((cx - od, z0), od - id_, z1 - z0,
                           facecolor=TUBE_C, edgecolor=TUBE_EDGE, lw=0.6, zorder=zorder))
    ax.add_patch(Rectangle((cx + id_, z0), od - id_, z1 - z0,
                           facecolor=TUBE_C, edgecolor=TUBE_EDGE, lw=0.6, zorder=zorder))
    # throat housing (a block around the screws)
    ax.add_patch(FancyBboxPatch(
        (cx - 62, CATCH_Z - 16), 124, 42,
        boxstyle="round,pad=0.2,rounding_size=3",
        facecolor="#E4DDD0", edgecolor="#8A8478", lw=0.7, zorder=zorder - 0.4,
        alpha=0.55,
    ))
    # GT2 belt around pulleys + motor pulley on the right
    mx, mz = cx + 78, pulley_z
    ax.add_patch(Circle((mx, mz), 9, facecolor="#E8E0D4", edgecolor="#5A5044",
                        lw=0.6, zorder=zorder + 0.5))
    # belt as two lines + arcs (schematic)
    ax.add_patch(Arc((cx, pulley_z), 47.5 * 2 + 16, 22, angle=0,
                     theta1=200, theta2=340, color=BELT_C, lw=1.6,
                     zorder=zorder + 0.45))
    ax.plot([cx + 47.5, mx - 6], [pulley_z + 8, mz + 6], color=BELT_C, lw=1.6,
            zorder=zorder + 0.45)
    ax.plot([cx + 47.5, mx - 6], [pulley_z - 8, mz - 6], color=BELT_C, lw=1.6,
            zorder=zorder + 0.45)
    # motor body
    ax.add_patch(FancyBboxPatch(
        (mx + 8, mz - 16), 18, 32,
        boxstyle="round,pad=0.15,rounding_size=1.5",
        facecolor="#4A4F55", edgecolor="#2A2C2E", lw=0.6, zorder=zorder + 0.55,
    ))
    T(ax, mx + 17, mz - 24, "NEMA17", fontsize=5.6, color=INK_SOFT)


def draw_weight_badge(ax, x, y, text, ok=False):
    w = 52
    color = "#1F8A4C" if ok else FIXED
    ax.add_patch(FancyBboxPatch(
        (x - w / 2, y - 8), w, 16,
        boxstyle="round,pad=0.25,rounding_size=3.2",
        facecolor="#FFFCF6", edgecolor=color, lw=0.9, zorder=12, clip_on=False,
    ))
    T(ax, x, y, text, fontsize=6.6, fontweight="medium", color=color, zorder=12.1)


def draw_side(ax, lift=0.0, screw_ang=0.0, cup_lower=0.0, cup_in_puck=False,
              puck_x=0.0, labels=False, weight=None, title=None,
              show_full_stack=True, tight=False):
    """cup_lower: 0..DROP mm that the released / lowering cup has come down
    from the initial hanging base, while still (or no longer) on the hook.
    """
    ax.set_facecolor("#F3EFE6")
    cx = 0.0
    px = puck_x
    draw_deck(ax, -150, 310)
    pad_top, cell_z0, cell_z1 = draw_lift(ax, cx, lift)
    draw_fixed_ramps(ax, cx)
    draw_plate(ax, hole_x=px, x0=-130, x1=118)

    shoulder = 1.0 + lift          # on the lowered pad at lift=0
    floor, foot_bottom = draw_puck(ax, px, shoulder)

    # stack: the hanging cups sit in the tube. The whole stack lowers by
    # min(cup_lower, DROP) during the screw turn, then the bottom cup is
    # in the puck and the remaining stack stays at HANG_BASE + PITCH - DROP
    # after release.
    stack_shift = min(cup_lower, DROP)
    bottom_hang = HANG_BASE - stack_shift
    n_show = 6 if tight else 7
    if cup_in_puck:
        # seated in the cradle
        draw_cup(ax, px, floor, zorder=6.4)
        # remaining stack, next cup now at the catch
        next_base = HANG_BASE - DROP + PITCH
        draw_nested_stack(ax, cx, next_base, n=n_show, skip_bottom=False, zorder=6.6)
    else:
        draw_nested_stack(ax, cx, bottom_hang, n=n_show, skip_bottom=False, zorder=6.4)

    pulley_z = draw_screws(ax, cx, screw_ang)
    draw_tube_and_motor(ax, cx, pulley_z)

    if weight:
        draw_weight_badge(ax, 86, 70 if not tight else 78, weight,
                          ok=("OK" in weight or "+" in weight))

    if labels:
        # keep labels in the margins, no crossings
        T(ax, -128, 8, "PETG plate  (indexes 45°)", fontsize=6.2, ha="left",
          color=MOVES, fontweight="medium")
        T(ax, -128, -22, "fixed ramps", fontsize=5.8, ha="left", color=PAD_EDGE)
        ax.annotate("", xy=(-HOLE - 8, -14), xytext=(-100, -22),
                    arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6),
                    zorder=12)
        T(ax, 36, cell_z0 + 6, "bar load cell  (fixed)", fontsize=6.0,
          color="white", fontweight="medium", zorder=3)
        T(ax, 16, -30, "T8 lift  ·  30 mm", fontsize=5.8, ha="left", color=FIXED)
        T(ax, -128, 55, "tapered puck\ncradle  Ø 90", fontsize=6.2, ha="left",
          color=PUCK_EDGE)
        ax.annotate("", xy=(px - PUCK_D / 2, shoulder + 8), xytext=(-80, 58),
                    arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6),
                    zorder=12)
        T(ax, 118, CATCH_Z + 4, "helical screws\n10 mm lead", fontsize=6.2,
          ha="left", color="#6A5A46")
        ax.annotate("", xy=(47, CATCH_Z), xytext=(100, CATCH_Z + 10),
                    arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6),
                    zorder=12)
        T(ax, -128, 170, "clear tube  ·  ~50 cups", fontsize=6.4, ha="left",
          color=TUBE_EDGE, fontweight="medium")
        T(ax, -128, 158, "stack  587 mm at 10 mm pitch", fontsize=5.6, ha="left",
          color=INK_SOFT)
        # 5 mm gap callout when raised and not yet dropped
        if lift >= STROKE - 0.5 and not cup_in_puck and cup_lower < 1:
            gap_x = 42
            z0, z1 = floor, HANG_BASE
            ax.plot([gap_x, gap_x], [z0, z1], color=FIXED, lw=1.05, zorder=12)
            ax.plot([gap_x - 2.2, gap_x + 2.2], [z0, z0], color=FIXED, lw=0.9, zorder=12)
            ax.plot([gap_x - 2.2, gap_x + 2.2], [z1, z1], color=FIXED, lw=0.9, zorder=12)
            T(ax, gap_x + 5, (z0 + z1) / 2, "5 mm\nhand-off", fontsize=5.8,
              ha="left", color=FIXED, fontweight="medium")
        T(ax, 118, pulley_z + 4, "GT2 belt", fontsize=6.0, ha="left", color=BELT_C)

    if title:
        T(ax, 0, 232 if not tight else 236, title, fontsize=8.2, fontweight="bold")

    ax.set_aspect("equal")
    ax.axis("off")


def configure_side(ax, tight=False, labels=False):
    if tight:
        ax.set_xlim(-100, 130)
        ax.set_ylim(-90, 248)
    else:
        ax.set_xlim(-150, 155)
        ax.set_ylim(-72, 242)


# ---------------------------------------------------------------------------
# Top view of the separator
# ---------------------------------------------------------------------------
def draw_separator_top(ax):
    ax.set_facecolor("#F3EFE6")
    # housing
    ax.add_patch(Circle((0, 0), 68, facecolor="#E4DDD0", edgecolor="#8A8478",
                        lw=0.8, zorder=1, alpha=0.7))
    # tube wall
    ax.add_patch(Circle((0, 0), 45.5, facecolor="#F3EFE6", edgecolor=TUBE_EDGE,
                        lw=0.0, zorder=1.2))
    ax.add_patch(Circle((0, 0), 45.5, fill=False, edgecolor=TUBE_EDGE, lw=2.2, zorder=3))
    ax.add_patch(Circle((0, 0), 43.0, fill=False, edgecolor=TUBE_C, lw=1.4, zorder=3))
    # cup rim (top view of the bottom cup)
    ax.add_patch(Circle((0, 0), CUP_RIM / 2, facecolor=CUP_FILL, edgecolor=CUP_EDGE,
                        lw=1.0, zorder=2))
    ax.add_patch(Circle((0, 0), CUP_RIM / 2 - 1.2, fill=False, edgecolor=CUP_RIM_C,
                        lw=2.0, zorder=2.1))
    ax.add_patch(Circle((0, 0), CUP_BASE / 2, facecolor="#F7FBFC", edgecolor="#A8C2C8",
                        lw=0.5, zorder=2.2))
    T(ax, 0, 4, "TP9D", fontsize=6.2, color=CUP_EDGE, zorder=4)
    T(ax, 0, -8, "Ø 79.4 rim", fontsize=5.6, color=INK_SOFT, zorder=4)

    # 4 screws
    pc = 47.5
    for i, ang in enumerate([45, 135, 225, 315]):
        a = math.radians(ang)
        sx, sy = pc * math.cos(a), pc * math.sin(a)
        ax.add_patch(Circle((sx, sy), 9.0, facecolor=SCREW_C, edgecolor="#6A5A46",
                            lw=0.6, zorder=4))
        ax.add_patch(Circle((sx, sy), 4.0, facecolor="#E8E0D4", edgecolor="#5A5044",
                            lw=0.5, zorder=4.1))
        # hook pointing inward
        ux, uy = math.cos(a), math.sin(a)
        tip = (sx - ux * 14, sy - uy * 14)
        ax.add_patch(Polygon(
            [(sx - ux * 4 - uy * 2.2, sy - uy * 4 + ux * 2.2),
             tip,
             (sx - ux * 4 + uy * 2.2, sy - uy * 4 - ux * 2.2)],
            closed=True, facecolor="#8A6A3A", edgecolor="#5A4A30", lw=0.4, zorder=4.2,
        ))
        # pulley
        ax.add_patch(Circle((sx, sy), 11.5, fill=False, edgecolor="#5A5044",
                            lw=0.7, zorder=4.3))
    # belt around the 4 pulleys (rounded square / circle)
    ax.add_patch(Circle((0, 0), 59.0, fill=False, edgecolor=BELT_C, lw=2.0, zorder=3.5,
                        linestyle="-"))
    # motor
    mx, my = 86, 0
    ax.add_patch(Circle((mx, my), 9.5, facecolor="#E8E0D4", edgecolor="#5A5044",
                        lw=0.6, zorder=5))
    ax.add_patch(FancyBboxPatch((mx + 8, my - 14), 22, 28,
                                boxstyle="round,pad=0.2,rounding_size=2",
                                facecolor="#4A4F55", edgecolor="#2A2C2E", lw=0.6,
                                zorder=5))
    # belt to motor
    ax.plot([59, mx - 9], [8, 7], color=BELT_C, lw=2.0, zorder=3.6)
    ax.plot([59, mx - 9], [-8, -7], color=BELT_C, lw=2.0, zorder=3.6)
    T(ax, mx + 19, my, "NEMA17", fontsize=5.6, color="white", zorder=5.2, rotation=90)

    # labels
    T(ax, 0, 86, "TOP VIEW  ·  4 separator screws on the rim",
      fontsize=8.0, fontweight="bold")
    T(ax, -78, 52, "1.2 mm hook\nunder the rim", fontsize=6.0, ha="right", color="#6A5A46")
    ax.annotate("", xy=(-38, 28), xytext=(-62, 48),
                arrowprops=dict(arrowstyle="-", color=INK_SOFT, lw=0.6))
    T(ax, 0, -78, "GT2 belt  ·  one rev of the motor = one cup",
      fontsize=6.4, color=BELT_C, fontweight="medium")
    T(ax, 78, 52, "Ø 95 mm\npitch circle", fontsize=6.0, ha="left", color=INK_SOFT)
    ax.set_aspect("equal")
    ax.set_xlim(-115, 128)
    ax.set_ylim(-95, 98)
    ax.axis("off")


# ---------------------------------------------------------------------------
# Sequence thumbnails
# ---------------------------------------------------------------------------
SEQ = [
    dict(key="1", title="1  ·  Arrive",
         lift=0, screw=0, lower=0, in_puck=False, puck_x=0,
         blurb="Puck rides the ramps\nonto the lowered pad"),
    dict(key="2", title="2  ·  Lift  30 mm",
         lift=STROKE, screw=0, lower=0, in_puck=False, puck_x=0,
         blurb="Cradle stops 5 mm\nunder the hanging cup"),
    dict(key="3", title="3  ·  Screws turn",
         lift=STROKE, screw=220, lower=DROP, in_puck=False, puck_x=0,
         blurb="One rev lowers the cup\ninto the taper, hook runs off"),
    dict(key="4", title="4  ·  Lower",
         lift=STROKE * 0.35, screw=360, lower=DROP, in_puck=True, puck_x=0,
         blurb="Pad carries the seated\ncup back to travel height"),
    dict(key="5", title="5  ·  Confirm",
         lift=0, screw=360, lower=DROP, in_puck=True, puck_x=0,
         blurb="Load cell sees +9 g\nweigh-in is done  (~2.9 s)"),
]


def draw_mini(ax, spec, badge=None):
    draw_side(ax, lift=spec["lift"], screw_ang=spec["screw"], cup_lower=spec["lower"],
              cup_in_puck=spec["in_puck"], puck_x=spec["puck_x"],
              labels=False, weight=badge, title=None, show_full_stack=True, tight=True)
    configure_side(ax, tight=True)
    T(ax, 15, 236, spec["title"], fontsize=7.4, fontweight="bold")
    T(ax, 15, -84, spec["blurb"], fontsize=5.8, color=INK_SOFT, va="center")


# ---------------------------------------------------------------------------
# Static figure
# ---------------------------------------------------------------------------
def build_static():
    setup_style()
    fig = plt.figure(figsize=(15.2, 13.4), dpi=136)
    fig.text(0.5, 0.978,
             "v2.3  ·  Cup dispenser at Glass / load",
             ha="center", va="top", fontsize=17.2, fontfamily=FONT,
             color=INK, fontweight="bold")
    fig.text(0.5, 0.954,
             "9 oz Dart / Solo Ultra Clear TP9D  ·  4 helical screws drop one cup into a lifted puck  ·  "
             "the station load cell confirms it",
             ha="center", va="top", fontsize=8.6, color=INK_SOFT, fontfamily=FONT)

    gs = fig.add_gridspec(
        2, 5,
        left=0.03, right=0.98, top=0.932, bottom=0.042,
        hspace=0.16, wspace=0.08,
        height_ratios=[1.28, 0.92],
        width_ratios=[1, 1, 1, 1, 1],
    )
    ax_side = fig.add_subplot(gs[0, 0:3])
    ax_top = fig.add_subplot(gs[0, 3:5])

    # hero: raised, just before the drop — shows the 5 mm hand-off
    draw_side(ax_side, lift=STROKE, screw_ang=20, cup_lower=0, cup_in_puck=False,
              labels=True, title="SIDE  ·  puck raised, 5 mm under the hanging cup",
              tight=False)
    configure_side(ax_side, tight=False, labels=True)

    draw_separator_top(ax_top)

    badges = [None, None, None, None, "+9 g   OK"]
    for i, spec in enumerate(SEQ):
        ax = fig.add_subplot(gs[1, i])
        draw_mini(ax, spec, badge=badges[i])

    fig.text(
        0.5, 0.014,
        "Puck Ø 90 mm  ·  plate Ø 392 mm  (R = 134 mm)  —  still fits the 500 × 490 mm v2.2 frame.   "
        "Cycle ≈ 2.9 s  (under 5 s with one retry).   "
        "Cup: rim 79.4 mm, base 44.5 mm, height 96.8 mm  (WebstaurantStore / Dart TP9D).",
        ha="center", va="bottom", fontsize=7.0, color=INK_SOFT, fontfamily=FONT,
    )

    png = OUT / "v23_cup_dispenser.png"
    fig.savefig(png, dpi=136, facecolor=fig.get_facecolor())
    plt.close(fig)
    return png


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------
def ease(t):
    return t * t * (3.0 - 2.0 * t)


def scene_at(t):
    """t in seconds, 0..8.2. Returns kwargs for draw_side + status + chrome."""
    # 0.0-1.0  arrive (puck_x from -70 to 0)
    # 1.0-1.5  tare
    # 1.5-2.5  lift
    # 2.5-3.5  screws + lower cup into cradle
    # 3.5-4.3  confirm
    # 4.3-5.4  lower
    # 5.4-8.2  hold (loop-friendly)
    if t < 1.0:
        u = ease(t / 1.0)
        return dict(lift=0, screw_ang=0, cup_lower=0, cup_in_puck=False,
                    puck_x=-48 * (1 - u),
                    weight=None, status="puck arriving", step=0)
    if t < 1.5:
        return dict(lift=0, screw_ang=0, cup_lower=0, cup_in_puck=False, puck_x=0,
                    weight="tare  0 g", status="tare empty puck", step=1)
    if t < 2.5:
        u = ease((t - 1.5) / 1.0)
        return dict(lift=STROKE * u, screw_ang=0, cup_lower=0, cup_in_puck=False,
                    puck_x=0, weight=None, status="lift  30 mm", step=2)
    if t < 3.5:
        u = ease((t - 2.5) / 1.0)
        seated = u > 0.85
        return dict(lift=STROKE, screw_ang=360 * u, cup_lower=DROP * min(1, u / 0.85),
                    cup_in_puck=seated, puck_x=0, weight=None,
                    status="one revolution  ·  one cup", step=3)
    if t < 4.3:
        return dict(lift=STROKE, screw_ang=360, cup_lower=DROP, cup_in_puck=True,
                    puck_x=0, weight="+9 g   OK", status="load cell confirms the cup",
                    step=4)
    if t < 5.4:
        u = ease((t - 4.3) / 1.1)
        return dict(lift=STROKE * (1 - u), screw_ang=360, cup_lower=DROP,
                    cup_in_puck=True, puck_x=0, weight="+9 g   OK",
                    status="lower to travel height", step=5)
    return dict(lift=0, screw_ang=360, cup_lower=DROP, cup_in_puck=True,
                puck_x=0, weight="+9 g   OK", status="ready for Ice  ·  2.9 s",
                step=6)


def render_gif_frame(t, dpi=96):
    fig = plt.figure(figsize=(7.3, 8.0), dpi=dpi)
    ax = fig.add_axes([0.04, 0.07, 0.92, 0.86])
    s = scene_at(t)
    status = s.pop("status")
    step = s.pop("step")
    draw_side(ax, labels=False, title=None, tight=True, **s)
    configure_side(ax, tight=True)
    T(ax, 15, 236, "v2.3   ·   cup dispenser cycle   ·   Glass / load",
      fontsize=8.0, fontweight="bold")
    col_s = FIXED if any(w in status for w in ("confirm", "OK", "ready", "+9")) else MOVES
    T(ax, 20, -84, status, fontsize=7.4, color=col_s, fontweight="medium", va="center")
    for k in range(7):
        col = FIXED if k == step else (MOVES if k < step else "#D0CBC1")
        ax.add_patch(Circle((-80 + k * 12, -84), 3.0, facecolor=col,
                            edgecolor="none", zorder=12, clip_on=False))
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    plt.close(fig)
    return rgba


def build_gif():
    setup_style()
    duration_s = 8.2
    fps = 12
    n = int(duration_s * fps)
    frames, durations = [], []
    for i in range(n):
        t = i / fps
        frames.append(Image.fromarray(render_gif_frame(t)).convert("RGB"))
        durations.append(int(1000 / fps))
    # hold the last frame a little longer so the loop reads cleanly
    durations[-1] = 700

    w, h = frames[0].size
    sample = frames[:: max(1, len(frames) // 6)]
    strip = Image.new("RGB", (w, h * len(sample)))
    for j, im in enumerate(sample):
        strip.paste(im, (0, j * h))
    palette = strip.quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    gif = OUT / "v23_cup_dispenser_cycle.gif"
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
