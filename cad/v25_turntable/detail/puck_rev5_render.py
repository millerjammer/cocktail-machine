"""Renders for cup puck rev5.  DISPLAY=:7 /workspace/cqenv/bin/python puck_rev5_render.py"""
import sys; sys.path.insert(0, "/workspace/cocktail-machine/cad/v25_turntable/detail")
import math
import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch
import puck_rev5 as P5
P3 = P5.P3
D = P5.D
REN = P5.REN
CREAM, INK = P3.CREAM, P3.INK
COL = P3.COL
COL.update({"upper": "#4E86C6", "lower": "#B9B4A8", "base": "#1B8A8C", "ring": "#8E6BBF", "screw": "#2B2B2B", "pad": "#D6407A", "tpu": "#F2C230", "cup": "#9ED3F0"})
LAB = {"upper": "upper disc (top deck)", "lower": "lower disc", "base": "rev5 rounded base (PETG)", "ring": "rev5 upper ring (PETG)",
       "screw": "M3x6 low-head socket cap (DIN 7984)", "pad": "weigh pad Ø94", "tpu": "TPU fingers", "cup": "cup (ghost)"}

def load(n): return cq.importers.importStep(str(P5.STEP / (n + ".step")))
U = load("upper_disc").translate((0, -119, D.Z_UD0 - D.Z_LD1))
L = load("lower_disc").rotate((0, 0, 0), (1, 0, 0), 180).translate((0, -119, 0))
PD = load("weigh_pad").rotate((0, 0, 0), (1, 0, 0), 180)
BASE, RING = P5.make_base(), P5.make_ring()
FING = P5.fingers(True)
SCR = P5.screws()
CUP = P5.cup_envelope(P5.JOINT_Z)

def cylclip(s, r): return s.intersect(cq.Workplane("XY").circle(r).extrude(160).translate((0, 0, -60)))
def half_cut(s, ang_deg):
    """remove the half-space on the side of direction ang (deg, from +x)."""
    b = cq.Workplane("XY").box(700, 700, 400, centered=(True, False, False)).translate((0, 0, -100))
    b = b.rotate((0, 0, 0), (0, 0, 1), ang_deg - 90)
    return s.cut(b)

def station_parts(clipr=85, cut=None, fingers=True, screws=True, cup=True, discs=True):
    parts = []
    if discs:
        parts += [("lower", cylclip(L, clipr)), ("pad", PD), ("upper", cylclip(U, clipr))]
    parts += [("base", BASE), ("ring", RING)]
    if fingers: parts += [("tpu", f) for f in FING]
    if screws: parts += [("screw", s) for s in SCR]
    if cup: parts += [("cup", CUP)]
    if cut is not None:
        parts = [(k, half_cut(s, cut)) for k, s in parts]
    return parts

def legend(fig, kinds, **kw):
    fig.legend(handles=[Patch(facecolor=COL[k], label=LAB[k]) for k in kinds], frameon=False, fontsize=10, labelcolor=INK, **kw)

# ---------------------------------------------------------------- 3D renders
def render_exploded(path):
    parts = [("base", BASE.translate((0, 0, -16)))]
    parts += [("screw", s.translate((0, 0, -62))) for s in SCR]
    parts += [("ring", RING.translate((0, 0, 14)))]
    for a, f in zip(P5.F_ANG, FING):
        ar = math.radians(a)
        parts.append(("tpu", f.translate((34 * math.cos(ar), 34 * math.sin(ar), 34))))
    img = P3.vrender(parts, (170, -230, 120), (0, 0, 12), size=(1400, 1500), view_angle=28)
    fig = plt.figure(figsize=(9.2, 10.0), facecolor=CREAM)
    ax = fig.add_axes([0.0, 0.05, 1, 0.83]); ax.imshow(img); ax.axis("off")
    fig.suptitle("Cup puck rev5  ·  exploded", color=INK, fontsize=15, x=0.04, ha="left", y=0.975)
    fig.text(0.04, 0.925, "Bottom to top: 3 M3x6 low-head socket cap screws (from below), rounded base, upper ring, 3 TPU fingers.\nSplit at the cup-floor plane z 3.5. Overall height 35.5 mm, same as rev4 without its add-on.",
             color=INK, fontsize=10, va="top", linespacing=1.4)
    legend(fig, ["screw", "base", "ring", "tpu"], loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.005))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig); print("wrote", path)

def render_iso(path):
    # cut keeps y >= 0 (inward side and ...). camera from -y (inward) sees the cut face.
    parts = station_parts(clipr=82, cut=270)   # remove y<0 ? check
    img = P3.vrender(parts, (-130, -210, 105), (0, 0, 8), size=(1500, 1150), view_angle=24)
    fig = plt.figure(figsize=(10.4, 8.2), facecolor=CREAM)
    ax = fig.add_axes([0.0, 0.06, 1, 0.80]); ax.imshow(img); ax.axis("off")
    fig.suptitle("Cup puck rev5  ·  one station, cut away  ·  puck seated in the top deck", color=INK, fontsize=15, x=0.04, ha="left", y=0.975)
    fig.text(0.04, 0.925, "Upper ring (violet) sits in the upper-disc pocket; rounded base (teal) on the weigh pad (pink). Cut plane: finger (yellow) and a screw (black) in its alcove.",
             color=INK, fontsize=10, va="top")
    legend(fig, ["upper", "ring", "base", "tpu", "screw", "cup", "pad", "lower"], loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig); print("wrote", path)

def render_bottom(path):
    parts = [("base", BASE), ("ring", RING)] + [("screw", s) for s in SCR]
    img = P3.vrender(parts, (40, -110, -210), (0, 0, 2), size=(1400, 1300), view_angle=26, below=True)
    fig = plt.figure(figsize=(9.4, 9.2), facecolor=CREAM)
    ax = fig.add_axes([0.0, 0.06, 1, 0.80]); ax.imshow(img); ax.axis("off")
    fig.suptitle("Cup puck rev5  ·  from below: screw alcoves in the rounded base", color=INK, fontsize=15, x=0.04, ha="left", y=0.975)
    fig.text(0.04, 0.925, "3 alcoves Ø6.2 on the Ø70 flat centre patch (PCD 63). Head bottom is 0.6 mm above the sliding surface. 4 drains. The rounded edge is the outer rim.",
             color=INK, fontsize=10, va="top")
    legend(fig, ["base", "ring", "screw"], loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path, dpi=140, facecolor=CREAM); plt.close(fig); print("wrote", path)

if __name__ == "__main__":
    M = P5.M
    M._setup_font()
    render_exploded(REN / "puck5_iso_exploded.png")
    render_iso(REN / "puck5_closeup_iso.png")
    render_bottom(REN / "puck5_bottom.png")
