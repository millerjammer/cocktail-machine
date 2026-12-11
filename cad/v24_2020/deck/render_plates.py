"""K1 Max plate-layout figures for the consolidated v2.4 printables."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import dparams as D

RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)

CREAM = "#F6F3EC"
INK = "#1C2428"
BED = 290.0
BED_NOM = 300.0
MARGIN = 4.0


def _bed(ax, title):
    ax.set_aspect("equal")
    ax.set_xlim(-8, BED_NOM + 8)
    ax.set_ylim(-8, BED_NOM + 8)
    ax.add_patch(Rectangle((0, 0), BED_NOM, BED_NOM, fill=False,
                            edgecolor="#B0B6BA", lw=0.8, ls="--"))
    ax.add_patch(Rectangle(((BED_NOM - BED) / 2, (BED_NOM - BED) / 2),
                            BED, BED, fill=True, facecolor="#E7E3DA",
                            edgecolor=INK, lw=1.1))
    ax.set_title(title, loc="left", color=INK, fontsize=11, pad=8)
    ax.axis("off")
    ax.text(BED_NOM / 2, -6, "dashed = 300 mm nominal   solid = 290 mm usable",
            ha="center", va="top", color="#5C656A", fontsize=7)


def _rect(ax, x, y, w, h, label, color="#1B8A8C", angle=0.0):
    # lower-left, axis-aligned (angle used only as a label suffix)
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=2",
                                 facecolor=color, edgecolor=INK, lw=0.7, alpha=0.85))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
            color="white", fontsize=7, fontweight="bold")


def render():
    # Plate plan (PETG deck + drive, then carriages, then TPU)
    # Coordinates are in the 290 mm usable square, origin at its lower left,
    # which is at ((300-290)/2, same) = (5, 5) in the 300 mm frame.
    o = (BED_NOM - BED) / 2  # 5

    # FIG 1: deck quadrants — one per plate, 4 plates as a 2x2 of beds
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 10.2), facecolor=CREAM)
    fig.suptitle("Deck quadrants — 4 plates, 1 part each  (255.9 × 183.7 mm, axis-aligned)",
                 color=INK, fontsize=12, fontweight="bold", x=0.02, ha="left")
    for i, ax in enumerate(axes.ravel()):
        ax.set_facecolor(CREAM)
        _bed(ax, f"Plate D{i+1}  ·  deck_quadrant  ×1")
        # place with a little margin, widest along X
        _rect(ax, o + 8, o + (BED - 183.7) / 2, 255.9, 183.7,
              "deck_quadrant\n255.9 × 183.7 × 52.0")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(RENDERS / "plate_deck_quadrants.png", dpi=140, facecolor=CREAM)
    plt.close(fig)

    # FIG 2: yokes — 2 plates
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 5.4), facecolor=CREAM)
    fig.suptitle("Spider yokes — 2 plates, 1 part each  (281.7 × 253.1 mm, axis-aligned, 4 mm side margin)",
                 color=INK, fontsize=11, fontweight="bold", x=0.02, ha="left")
    for i, ax in enumerate(axes):
        ax.set_facecolor(CREAM)
        _bed(ax, f"Plate Y{i+1}  ·  spider_yoke  ×1")
        _rect(ax, o + (BED - 281.7) / 2, o + (BED - 253.1) / 2, 281.7, 253.1,
              "spider_yoke\n281.7 × 253.1 × 18.0", color="#0E5E60")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(RENDERS / "plate_spider_yokes.png", dpi=140, facecolor=CREAM)
    plt.close(fig)

    # FIG 3: remaining deck PETG, packed onto two plates
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 5.4), facecolor=CREAM)
    fig.suptitle("Stool, drive hub, motor mount, bearing spacer — 2 plates",
                 color=INK, fontsize=11, fontweight="bold", x=0.02, ha="left")
    ax = axes[0]
    ax.set_facecolor(CREAM)
    _bed(ax, "Plate S  ·  bearing_stool  ×1")
    _rect(ax, o + (BED - 166) / 2, o + (BED - 172) / 2, 166, 172,
          "bearing_stool\n166 × 172 × 88.0", color="#0E5E60")

    ax = axes[1]
    ax.set_facecolor(CREAM)
    _bed(ax, "Plate H  ·  drive_hub + motor_mount + bearing_spacer")
    _rect(ax, o + 8, o + 8, 86.1, 86.1, "drive_hub\n86 × 86 × 96", color="#C47A12")
    _rect(ax, o + 8 + 86.1 + 8, o + 8, 52.5, 52.0, "motor\nmount", color="#1B8A8C")
    _rect(ax, o + 8, o + 8 + 86.1 + 8, 112.1, 112.1, "bearing_spacer ×1\n112 × 112 × 1.2", color="#5C656A")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(RENDERS / "plate_deck_other.png", dpi=140, facecolor=CREAM)
    plt.close(fig)

    # FIG 4: carriages PETG — 8 cylinders (4+4), 8 chassis (4+4), 8 rockers (one plate)
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 10.2), facecolor=CREAM)
    fig.suptitle("Carriages — 3 PETG plates + 1 TPU plate  (8 cylinders, 8 chassis, 8 rockers)",
                 color=INK, fontsize=11, fontweight="bold", x=0.02, ha="left")

    def pack_grid(ax, title, w, h, nx, ny, n, name, color):
        _bed(ax, title)
        gap = 4.0
        total_w = nx * w + (nx - 1) * gap
        total_h = ny * h + (ny - 1) * gap
        x0 = o + (BED - total_w) / 2
        y0 = o + (BED - total_h) / 2
        k = 0
        for j in range(ny):
            for i in range(nx):
                if k >= n:
                    return
                _rect(ax, x0 + i * (w + gap), y0 + j * (h + gap), w, h,
                      name if n == 1 or (i == 0 and j == ny - 1) else "",
                      color=color)
                k += 1

    # We'll draw representative plates (C1 cylinders, H1 chassis, R rockers, and a note)
    pack_grid(axes[0, 0], "Plate C  ·  puck_cylinder  ×8  (3×3 grid, one empty)",
              90, 90, 3, 3, 8, "puck_cylinder\nØ90 × 35.5", "#C47A12")
    pack_grid(axes[0, 1], "Plate H  ·  carriage_chassis  ×8  (76.1 × 90.0)",
              76.1, 90.0, 3, 3, 8, "carriage_chassis\n76.1 × 90.0 × 38", "#1B8A8C")
    # rockers 47.4 x 17.5, 8 of them plus leftover for spacers
    ax = axes[1, 0]
    ax.set_facecolor(CREAM)
    _bed(ax, "Plate R  ·  carriage_rocker  ×8  + axle_spacer  ×32 (optional)")
    rw, rh, gap = 47.4, 17.5, 3.0
    # 2 rows of 4 rockers
    total_w = 4 * rw + 3 * gap
    x0 = o + (BED - total_w) / 2
    y0 = o + 30
    for i in range(8):
        r, c = divmod(i, 4)
        _rect(ax, x0 + c * (rw + gap), y0 + r * (rh + gap + 4), rw, rh,
              "rocker" if i == 0 else "", color="#0E5E60")
    # spacers as a 8x4 grid of 6.8 mm circles / boxes
    sw, gap_s = 6.8, 2.0
    xs = o + 20
    ys = y0 + 2 * (rh + gap + 4) + 16
    for i in range(32):
        r, c = divmod(i, 8)
        _rect(ax, xs + c * (sw + gap_s), ys + r * (sw + gap_s), sw, sw, "", color="#8AA0A4")
    ax.text(xs, ys + 4 * (sw + gap_s) + 4, "axle_spacer ×32 (optional)",
            color=INK, fontsize=7)

    ax = axes[1, 1]
    ax.set_facecolor(CREAM)
    _bed(ax, "Plate T  ·  TPU 95A  ·  tire ×40  +  rocker_pad ×16")
    # tires OD 14, 8x5 = 40
    tw, gap_t = 14.0, 3.0
    cols, rows = 8, 5
    total_w = cols * tw + (cols - 1) * gap_t
    x0 = o + (BED - total_w) / 2
    y0 = o + 40
    for i in range(40):
        r, c = divmod(i, cols)
        cx = x0 + c * (tw + gap_t) + tw / 2
        cy = y0 + r * (tw + gap_t) + tw / 2
        ax.add_patch(Circle((cx, cy), tw / 2, facecolor="#2A2A2E", edgecolor=INK, lw=0.3))
    ax.text(o + BED / 2, y0 - 8, "tire_mr105_tpu ×40  (Ø14 × 4.4, axis up)",
            ha="center", color=INK, fontsize=7)
    # pads 8x6, two rows of 8
    pw, ph, gap_p = 8.0, 6.0, 3.0
    total_w = 8 * pw + 7 * gap_p
    x0 = o + (BED - total_w) / 2
    y0 = y0 + 5 * (tw + gap_t) + 20
    for i in range(16):
        r, c = divmod(i, 8)
        _rect(ax, x0 + c * (pw + gap_p), y0 + r * (ph + gap_p), pw, ph, "", color="#5C656A")
    ax.text(o + BED / 2, y0 + 2 * (ph + gap_p) + 6, "rocker_pad_tpu ×16  (8 × 6 × 1, flat)",
            ha="center", color=INK, fontsize=7)

    for ax in axes.ravel():
        ax.set_facecolor(CREAM)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(RENDERS / "plate_carriages.png", dpi=140, facecolor=CREAM)
    plt.close(fig)
    print("wrote", RENDERS / "plate_deck_quadrants.png")
    print("wrote", RENDERS / "plate_spider_yokes.png")
    print("wrote", RENDERS / "plate_deck_other.png")
    print("wrote", RENDERS / "plate_carriages.png")


if __name__ == "__main__":
    render()
