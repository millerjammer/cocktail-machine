"""Full-machine renders: frame, printed track, deck+drive, 8 pucks, weigh stations."""
from __future__ import annotations

import gc
import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors
import importlib.util

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "weigh"))
sys.path.insert(0, str(HERE))  # last, so `import parts` is the deck module

import params as P
import dparams as D
import cparams as C
import wparams as WW
import frame as FR
from parts import (
    make_stool,
    make_drive_hub, make_motor_mount, make_bearing,
    place_deck_quadrants, place_spider_yokes, place_motor,
)

def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

WP = _load("weigh_parts_mod", HERE.parent / "weigh" / "parts.py")
# carriage after weigh so `parts` in sys.modules is not weigh; load by path
CP = _load("carriage_parts_mod", HERE.parent / "carriage" / "parts.py")

RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)

CREAM = "#F6F3EC"
INK = "#1C2428"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")

# Distinct colours per subsystem
COL_FRAME = "#A8AEB3"       # 2020 extrusion
COL_TRACK = "#1B8A8C"       # printed track
COL_DECK = "#C47A12"        # disk + sectors + collars
COL_DRIVE = "#0E5E60"       # stool, yokes, mount
COL_BEARING = "#D5D8DC"     # lazy Susan
COL_HUB = "#3A3330"         # hub + GT2 ring
COL_MOTOR = "#5C6166"       # NEMA17 + pulley
COL_PUCK = "#B85C38"        # carriages
COL_WEIGH = "#C4A35A"       # weigh frames / bases / cells


def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def tessellate(shape, tol=0.8):
    shp = shape.val() if hasattr(shape, "val") else shape
    solids = []
    try:
        solids = list(shape.solids().vals()) if hasattr(shape, "solids") else [shp]
    except Exception:
        solids = [shp]
    chunks = []
    for s in solids:
        verts, faces = s.tessellate(tol)
        if not faces:
            continue
        v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
        f = np.asarray(faces, int)
        chunks.append(v[f])
    if not chunks:
        return np.zeros((0, 3, 3), float)
    return np.concatenate(chunks, axis=0)


def shade(tris, color, light=np.array([0.45, -0.35, 0.82])):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    light = light / np.linalg.norm(light)
    ndotl = np.clip(n @ light, 0.0, 1.0)
    rgb = np.array(mcolors.to_rgb(color))
    return np.clip(rgb * (0.28 + 0.72 * ndotl)[:, None], 0, 1)


def add_tris(ax, tris, color, alpha=1.0, zorder=1):
    if tris is None or len(tris) == 0:
        return
    fc = shade(tris, color)
    col = Poly3DCollection(tris, facecolors=fc, edgecolors="none",
                           linewidths=0, alpha=alpha, zorder=zorder)
    ax.add_collection3d(col)


def _clip_poly_x(verts, xmax):
    """Sutherland-Hodgman: keep the part of a polygon with x < xmax."""
    n = len(verts)
    out = []
    for i in range(n):
        a = verts[i]
        b = verts[(i + 1) % n]
        ain, bin_ = a[0] < xmax, b[0] < xmax
        if ain and bin_:
            out.append(b)
        elif ain and not bin_:
            t = (xmax - a[0]) / ((b[0] - a[0]) + 1e-15)
            out.append(a + t * (b - a))
        elif (not ain) and bin_:
            t = (xmax - a[0]) / ((b[0] - a[0]) + 1e-15)
            out.append(a + t * (b - a))
            out.append(b)
    return out


def clip_x(tris, xmax=10.0):
    """Clip a triangle soup to the half-space x < xmax, splitting edges."""
    if tris is None or len(tris) == 0:
        return tris
    xs = tris[:, :, 0]
    n_in = (xs < xmax).sum(axis=1)
    keep = [tris[n_in == 3]]
    mid = tris[(n_in > 0) & (n_in < 3)]
    extra = []
    for tri in mid:
        poly = _clip_poly_x(tri, xmax)
        if len(poly) == 3:
            extra.append(poly)
        elif len(poly) >= 4:
            for i in range(1, len(poly) - 1):
                extra.append([poly[0], poly[i], poly[i + 1]])
    if extra:
        keep.append(np.asarray(extra, float))
    return np.concatenate(keep, axis=0) if keep else np.zeros((0, 3, 3), float)


def collect_geometry():
    """Tessellate every subsystem once, then reuse for all views."""
    groups = {}

    print("  tessellating frame ...", flush=True)
    parts = FR.make_frame()
    chunks = []
    for p in parts.values():
        chunks.append(tessellate(p, tol=1.0))
        del p
    groups["frame"] = np.concatenate([c for c in chunks if len(c)], axis=0)
    del parts, chunks
    gc.collect()
    print(f"    frame {len(groups['frame'])} tris", flush=True)

    print("  tessellating track ...", flush=True)
    tchunks = []
    for q in P.QUADS:
        wp = importers.importStep(str(HERE.parent / "step" / f"track_{q}.step"))
        tchunks.append(tessellate(wp, tol=1.3))
        del wp
        gc.collect()
    groups["track"] = np.concatenate(tchunks, axis=0)
    del tchunks
    print(f"    track {len(groups['track'])} tris", flush=True)

    print("  tessellating weigh stations ...", flush=True)
    wchunks = []
    for st in P.STATIONS:
        kind = "corner" if WW.is_corner(st["name"]) else "side"
        wchunks.append(tessellate(WP.make_frame(st, False), tol=1.1))
        wchunks.append(tessellate(WP.place_base(kind, st), tol=1.0))
        wchunks.append(tessellate(WP.place_cell(st), tol=0.9))
        gc.collect()
    groups["weigh"] = np.concatenate([c for c in wchunks if len(c)], axis=0)
    del wchunks
    print(f"    weigh {len(groups['weigh'])} tris", flush=True)

    print("  tessellating deck + drive ...", flush=True)
    groups["deck"] = np.concatenate([
        *[tessellate(s, 1.1) for s in place_deck_quadrants(0.0)],
    ], axis=0)
    groups["bearing"] = tessellate(make_bearing(), 0.8)
    groups["hub"] = np.concatenate([
        tessellate(make_drive_hub(False), 0.8),
    ], axis=0)
    drive_parts = [make_stool(False),
                   make_motor_mount(False)]
    drive_parts.extend(place_spider_yokes())
    groups["drive"] = np.concatenate([tessellate(p, 0.9) for p in drive_parts], axis=0)
    mot, pul = place_motor()
    groups["motor"] = np.concatenate([
        tessellate(mot, 0.7),
        tessellate(pul, 0.5),
    ], axis=0)
    del drive_parts, mot, pul
    gc.collect()
    print(f"    deck {len(groups['deck'])}  drive {len(groups['drive'])}  "
          f"hub {len(groups['hub'])}", flush=True)

    print("  tessellating 8 pucks ...", flush=True)
    pch = []
    for st in P.STATIONS:
        puck = CP.carriage_compound(st["proc"])
        pch.append(tessellate(puck, 1.1))
        del puck
        gc.collect()
        print(f"    puck {st['name']}", flush=True)
    groups["pucks"] = np.concatenate(pch, axis=0)
    del pch
    gc.collect()
    print(f"    pucks {len(groups['pucks'])} tris", flush=True)
    return groups


def _style(ax, xlim, ylim, zlim, title, elev, azim):
    ax.set_facecolor(CREAM)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_zlim(*zlim)
    ax.view_init(elev=elev, azim=azim)
    ax.set_box_aspect((xlim[1]-xlim[0], ylim[1]-ylim[0], zlim[1]-zlim[0]))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(CREAM)
        axis.pane.set_edgecolor("#E4DFD6")
        axis.line.set_color("#E4DFD6")
    ax.set_title(title, color=INK, fontsize=13, loc="left", pad=10)


def _legend(fig, items):
    # items: list of (color, label)
    n = len(items)
    fig.subplots_adjust(bottom=0.12, top=0.90, left=0.03, right=0.99)
    x0 = 0.08
    span = 0.84
    w = span / n
    for i, (color, label) in enumerate(items):
        x = x0 + i * w
        fig.patches.append(Rectangle((x, 0.045), 0.018, 0.022,
                                     transform=fig.transFigure,
                                     facecolor=color, edgecolor=INK,
                                     linewidth=0.4, zorder=10,
                                     clip_on=False))
        fig.text(x + 0.024, 0.048, label, color=INK, fontsize=7.5,
                 ha="left", va="center")


LEGEND = [
    (COL_FRAME, "2020 frame"),
    (COL_TRACK, "Printed track"),
    (COL_WEIGH, "Weigh stations"),
    (COL_DECK, "Rotating deck"),
    (COL_DRIVE, "Stool & spider"),
    (COL_BEARING, "Lazy Susan"),
    (COL_HUB, "Hub & GT2 ring"),
    (COL_MOTOR, "Stepper"),
    (COL_PUCK, "Carriages"),
]

LIM = dict(xlim=(-205, 205), ylim=(-205, 205), zlim=(0, 200))


def _draw_stack(ax, g, deck_tris, alpha_deck=1.0):
    add_tris(ax, g["frame"], COL_FRAME)
    add_tris(ax, g["track"], COL_TRACK)
    add_tris(ax, g["weigh"], COL_WEIGH)
    add_tris(ax, g["drive"], COL_DRIVE)
    add_tris(ax, g["bearing"], COL_BEARING)
    add_tris(ax, g["hub"], COL_HUB)
    add_tris(ax, g["motor"], COL_MOTOR)
    add_tris(ax, g["pucks"], COL_PUCK)
    add_tris(ax, deck_tris, COL_DECK, alpha=alpha_deck)


def render_iso(g):
    fig = plt.figure(figsize=(11.4, 8.8), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    _draw_stack(ax, g, g["deck"])
    _style(ax, title="Full assembly — frame, track, deck and eight carriages",
           elev=22, azim=-55, **LIM)
    fig.text(0.08, 0.078,
             "Eight pucks sit at the stations, each at the height of its track.  "
             "The deck floats 8 mm above the 2020 frame on the centre bearing.",
             color=INK, fontsize=8, alpha=0.85)
    _legend(fig, LEGEND)
    path = RENDERS / "full_assembly_iso.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}", flush=True)
    return path


def render_cutaway(g):
    fig = plt.figure(figsize=(11.4, 8.8), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    # Section the +X half of the deck, track, pucks, weigh and frame so
    # the cut goes through the load carriage (at +Y) and shows the wheels
    # sitting on the four cam lanes. The centre drive is left whole.
    xcut = 12.0
    gcut = dict(g)
    for key in ("deck", "track", "pucks", "weigh", "frame"):
        gcut[key] = clip_x(g[key], xmax=xcut)
    _draw_stack(ax, gcut, gcut["deck"])
    _style(ax, title="Cutaway — section through the track, wheels and deck",
           elev=16, azim=-22, **LIM)
    fig.text(0.08, 0.078,
             "A cut in the YZ plane opens the machine.  Carriages on the cut are sectioned "
             "so their wheels sit on the four cam lanes; weigh pads fill the printed track windows.",
             color=INK, fontsize=8, alpha=0.85)
    _legend(fig, LEGEND)
    path = RENDERS / "full_assembly_cutaway.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}", flush=True)
    return path


def render_side(g):
    fig = plt.figure(figsize=(12.2, 7.2), facecolor=CREAM)
    ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
    ax.set_proj_type("ortho")
    _draw_stack(ax, g, g["deck"])
    # Tighter box so the machine fills the frame in an elevation
    side_lim = dict(xlim=(-200, 200), ylim=(-200, 200), zlim=(0, 190))
    _style(ax, title="Side elevation — looking from the pick-A side",
           elev=8, azim=-12, **side_lim)
    fig.text(0.08, 0.078,
             "Frame is 100 mm tall.  The deck underside is at z=103, 3 mm above the top rails.  "
             "Pucks step from the load height up to the pick-A plateau.",
             color=INK, fontsize=8, alpha=0.85)
    _legend(fig, LEGEND)
    path = RENDERS / "full_assembly_side.png"
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}", flush=True)
    return path


CACHE = HERE / "renders" / "_full_assembly_tris.npz"


def save_cache(g):
    np.savez_compressed(CACHE, **g)
    print(f"  cached {CACHE}", flush=True)


def load_cache():
    data = np.load(CACHE, allow_pickle=False)
    return {k: data[k] for k in data.files}


if __name__ == "__main__":
    import argparse
    _setup_font()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse", action="store_true")
    args, _ = ap.parse_known_args()
    if args.reuse and CACHE.exists():
        print("Loading cached triangles ...", flush=True)
        g = load_cache()
        for k, v in g.items():
            print(f"    {k} {len(v)} tris", flush=True)
    else:
        print("Collecting geometry ...", flush=True)
        g = collect_geometry()
        save_cache(g)
    print("Rendering ...", flush=True)
    render_iso(g)
    render_cutaway(g)
    render_side(g)
    print("done.", flush=True)
