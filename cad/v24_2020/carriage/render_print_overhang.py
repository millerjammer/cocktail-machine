"""Print-orientation view of the chassis and rocker, overhang faces in red."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from parts import make_chassis, make_rocker
import render_carriage as RC

RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)
CREAM, INK = RC.CREAM, RC.INK

# Steeper than 45° from vertical (nz = -sin(angle)).
THRESH = -math.sin(math.radians(45.5))


def view_matrix(elev, azim):
    az, el = math.radians(azim), math.radians(elev)
    eye = np.array([
        math.cos(el) * math.cos(az),
        math.cos(el) * math.sin(az),
        math.sin(el),
    ])
    zc = eye / np.linalg.norm(eye)
    xc = np.cross(np.array([0.0, 0.0, 1.0]), zc)
    xc = xc / np.linalg.norm(xc)
    yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], axis=0)


def project(pts, M):
    cam = pts @ M.T
    return cam[:, 0], cam[:, 1], cam[:, 2]


def mesh(wp, tol=0.35):
    verts, faces = wp.val().tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
    return v[np.asarray(faces, int)]


def classify(tris, solid=None):
    """Downward faces steeper than 45.5°, with air below and material above.

    The material/air probe drops inverted-normal caps (e.g. a boss top
    whose tessellation winding points the wrong way).
    """
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN
    from OCP.gp import gp_Pnt
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1
    nu = n / ln[:, None]
    zc = tris[:, :, 2].mean(axis=1)
    xc = tris[:, :, 0].mean(axis=1)
    yc = tris[:, :, 1].mean(axis=1)
    cand = (nu[:, 2] < THRESH) & (zc > 0.6)
    if solid is None or not cand.any():
        return nu, area, zc, cand
    def is_in(x, y, z):
        clf = BRepClass3d_SolidClassifier(solid, gp_Pnt(float(x), float(y), float(z)), 1e-4)
        return clf.State() == TopAbs_IN
    bad = np.zeros(len(tris), dtype=bool)
    for i in np.where(cand)[0]:
        if (not is_in(xc[i], yc[i], zc[i] - 0.35)) and is_in(xc[i], yc[i], zc[i] + 0.35):
            bad[i] = True
    return nu, area, zc, bad


def shade(tris, color, light=np.array([0.45, -0.35, 0.82])):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    nd = np.clip((n / ln) @ (light / np.linalg.norm(light)), 0, 1)
    rgb = np.array(to_rgb(color))
    return np.clip(rgb * (0.42 + 0.58 * nd)[:, None], 0, 1)


def draw(ax, tris, colors, M, alpha=1.0, zorder=1):
    if len(tris) == 0:
        return
    flat = tris.reshape(-1, 3)
    x, y, d = project(flat, M)
    p2 = np.column_stack([x, y]).reshape(-1, 3, 2)
    depth = d.reshape(-1, 3).mean(axis=1)
    order = np.argsort(depth)
    ax.add_collection(PolyCollection(
        p2[order], facecolors=np.asarray(colors)[order],
        edgecolors="none", linewidths=0, alpha=alpha, zorder=zorder,
    ))


def draw_bed(ax, M, xspan, yspan, z=0.0):
    # A light rectangle at z=0, a bit larger than the part.
    pad = 8.0
    xs = np.array([-pad, xspan + pad])
    ys = np.array([-pad, yspan + pad])
    # We'll just draw a projected line at z=0 under the part after limits.

def main():
    RC._setup_font()
    print("building print solids ...")
    ch = make_chassis(for_print=True)
    rk = make_rocker(for_print=True)
    ct = mesh(ch, 0.4)
    rt = mesh(rk, 0.3)
    _, ca, cz, cbad = classify(ct, ch.val().wrapped)
    _, ra, rz, rbad = classify(rt, rk.val().wrapped)
    print(f"  chassis overhang >45.5°: {ca[cbad].sum():.1f} mm²")
    print(f"  rocker  overhang >45.5°: {ra[rbad].sum():.1f} mm²")

    fig, axes = plt.subplots(1, 2, figsize=(13.6, 8.2), facecolor=CREAM)
    items = (
        (axes[0], ct, cbad, "Chassis  —  interface on the bed, forks up",
         "#1B8A8C", 18, -48),
        (axes[1], rt, rbad, "Rocker  —  plate face on the bed, forks up",
         "#3A5F7A", 22, -50),
    )
    for ax, tris, bad, title, color, elev, azim in items:
        ax.set_facecolor(CREAM)
        ax.set_aspect("equal")
        ax.axis("off")
        M = view_matrix(elev, azim)
        ok = ~bad
        draw(ax, tris[ok], shade(tris[ok], color), M, zorder=1)
        if bad.any():
            red = np.tile(np.array([0.78, 0.12, 0.10]), (bad.sum(), 1))
            draw(ax, tris[bad], red, M, zorder=2)
        x, y, _ = project(tris.reshape(-1, 3), M)
        pad = 0.10 * (x.max() - x.min())
        ax.set_xlim(x.min() - pad, x.max() + pad)
        ax.set_ylim(y.min() - pad, y.max() + 1.8 * pad)
        ax.set_title(title, color=INK, fontsize=10, loc="left", pad=8)
        area = ca[cbad].sum() if ax is axes[0] else ra[rbad].sum()
        note = (f"Overhang faces steeper than 45° (in red): {area:.1f} mm²"
                if area > 0.5 else
                "No downward faces steeper than 45° above the bed.")
        ax.text(0.02, 0.02, note, transform=ax.transAxes,
                color="#A31A14" if area > 0.5 else "#3A5F48", fontsize=8)

    fig.suptitle(
        "v2.4 carriage  —  print orientation on the bed",
        color=INK, fontsize=15, x=0.07, ha="left",
    )
    fig.text(
        0.07, 0.025,
        "Both parts print forks-up, no supports.  Red = crowns of the round shaft, set-screw and pivot holes (short bridges, no teardrops).  "
        "The rocker’s plate-side face is flush with the bed.",
        color=INK, fontsize=8, alpha=0.9,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    path = RENDERS / "carriage_print_orientation.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
