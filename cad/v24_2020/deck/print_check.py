"""Per-part overhang audit + print-orientation render for the deck pack.

Same rule as the carriage checker: a face is an overhang if it points
down steeper than 45.5° from vertical, has air below and material above,
and sits above the bed. Every flagged face is then classed:

  * crown   - the top of a round hole (horizontal cylinder), fine
  * ceiling - a flat face whose edges are all circles: the roof of a
              round blind hole, counterbore or pocket, or a short ring
              bridge. The span is reported.
  * OTHER   - anything else. Must be zero.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

THRESH = -math.sin(math.radians(45.5))      # nz below this = overhang
RENDERS = HERE / "renders"


def _inside(solid, x, y, z):
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN
    from OCP.gp import gp_Pnt
    clf = BRepClass3d_SolidClassifier(solid, gp_Pnt(float(x), float(y), float(z)), 1e-4)
    return clf.State() == TopAbs_IN


def _face_tris(face, tol):
    verts, faces = face.tessellate(tol)
    if not faces:
        return np.zeros((0, 3, 3))
    v = np.array([[p.x, p.y, p.z] for p in verts], float)
    return v[np.asarray(faces, int)]


def audit(wp, tol=0.3):
    """Return list of dicts for every flagged face group, plus total areas."""
    solid = wp.val().wrapped
    out = []
    for f in wp.faces().vals():
        tris = _face_tris(f, tol)
        if len(tris) == 0:
            continue
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ln[ln == 0] = 1
        nu = n / ln[:, None]
        area = 0.5 * ln
        zc = tris[:, :, 2].mean(axis=1)
        cand = (nu[:, 2] < THRESH) & (zc > 0.6)
        if not cand.any():
            continue
        flagged = np.zeros(len(tris), bool)
        for i in np.where(cand)[0]:
            c = tris[i].mean(axis=0)
            if (not _inside(solid, c[0], c[1], c[2] - 0.35)) and _inside(solid, c[0], c[1], c[2] + 0.35):
                flagged[i] = True
        if not flagged.any():
            continue
        a = float(area[flagged].sum())
        gt = f.geomType()
        z = float(zc[flagged].mean())
        info = dict(area=a, z=z, geom=gt, kind="OTHER", note="")
        bb = f.BoundingBox()
        if gt == "CYLINDER":
            # horizontal-axis cylinder = hole crown
            try:
                ax = f._geomAdaptor().Cylinder().Axis().Direction()
                horiz = abs(ax.Z()) < 1e-6
                rad = f._geomAdaptor().Cylinder().Radius()
            except Exception:
                horiz, rad = False, 0.0
            if horiz and rad <= 6.0:
                info.update(kind="crown", note=f"Ø{2*rad:.1f} horizontal hole")
        elif gt == "PLANE" and float(nu[flagged][:, 2].mean()) < -0.99:
            ws = f.Wires()
            edge_types = {e.geomType() for w in ws for e in w.Edges()}
            if edge_types <= {"CIRCLE"}:
                rs = sorted(e.radius() for w in ws for e in w.Edges())
                # disc: bridge = diameter; annulus: bridge = ring width
                span = (rs[-1] - rs[-2]) if len(rs) > 1 and rs[-2] > 0.01 else 2 * rs[-1]
                info.update(kind="ceiling", span=span, note=f"round roof, bridge span {span:.1f} mm")
        out.append(info)
    return out


def summarize(name, wp, tol=0.3, verbose=True):
    res = audit(wp, tol)
    tot = {"crown": 0.0, "ceiling": 0.0, "OTHER": 0.0}
    for r in res:
        tot[r["kind"]] += r["area"]
    spans = [r.get("span", 0.0) for r in res if r["kind"] == "ceiling"]
    tot["max_span"] = max(spans) if spans else 0.0
    if verbose:
        print(f"  {name:28} crown {tot['crown']:6.1f}  ceiling {tot['ceiling']:6.1f} (longest bridge {tot['max_span']:.1f} mm)  OTHER {tot['OTHER']:6.1f} mm²")
        for r in res:
            if r["kind"] == "OTHER":
                print(f"      ** OTHER {r['geom']} {r['area']:.1f} mm² at z={r['z']:.1f}")
    return tot, res


# ---------------------------------------------------------------- rendering
def _view_matrix(elev, azim):
    az, el = math.radians(azim), math.radians(elev)
    eye = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    zc = eye / np.linalg.norm(eye)
    xc = np.cross(np.array([0.0, 0.0, 1.0]), zc)
    xc /= np.linalg.norm(xc)
    yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], axis=0)


def _mesh(wp, tol):
    verts, faces = wp.val().tessellate(tol)
    v = np.array([[p.x, p.y, p.z] for p in verts], float)
    return v[np.asarray(faces, int)]


def _shade(tris, color, light=np.array([0.45, -0.35, 0.82])):
    from matplotlib.colors import to_rgb
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    nd = np.clip((n / ln) @ (light / np.linalg.norm(light)), 0, 1)
    return np.clip(np.array(to_rgb(color)) * (0.42 + 0.58 * nd)[:, None], 0, 1)


def _draw(ax, tris, colors, M, zorder=1):
    from matplotlib.collections import PolyCollection
    if len(tris) == 0:
        return
    cam = tris.reshape(-1, 3) @ M.T
    p2 = cam[:, :2].reshape(-1, 3, 2)
    depth = cam[:, 2].reshape(-1, 3).mean(axis=1)
    order = np.argsort(depth)
    ax.add_collection(PolyCollection(p2[order], facecolors=np.asarray(colors)[order],
                                     edgecolors="none", linewidths=0, zorder=zorder))


def render(items, path, title):
    """items: list of (label, wp, color, elev, azim, qty_note)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    CREAM, INK = "#F6F3EC", "#1C2428"
    n = len(items)
    cols = 3
    rows = int(math.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(5.4 * cols, 5.6 * rows + 0.8), facecolor=CREAM)
    axes = np.atleast_1d(axes).ravel()
    for ax in axes[n:]:
        ax.axis("off")
    for ax, (label, wp, color, elev, azim, note) in zip(axes, items):
        ax.set_facecolor(CREAM)
        ax.set_aspect("equal")
        ax.axis("off")
        tris = _mesh(wp, 0.35)
        tot, res = summarize(label, wp, 0.35, verbose=False)
        # recompute the flagged triangles for painting (same rule, whole mesh)
        solid = wp.val().wrapped
        n_ = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(n_, axis=1)
        ln[ln == 0] = 1
        nu = n_ / ln[:, None]
        zc = tris[:, :, 2].mean(axis=1)
        cand = (nu[:, 2] < THRESH) & (zc > 0.6)
        bad = np.zeros(len(tris), bool)
        for i in np.where(cand)[0]:
            c = tris[i].mean(axis=0)
            if (not _inside(solid, c[0], c[1], c[2] - 0.35)) and _inside(solid, c[0], c[1], c[2] + 0.35):
                bad[i] = True
        M = _view_matrix(elev, azim)
        _draw(ax, tris[~bad], _shade(tris[~bad], color), M, zorder=1)
        if bad.any():
            _draw(ax, tris[bad], np.tile(np.array([0.78, 0.12, 0.10]), (bad.sum(), 1)), M, zorder=2)
        cam = tris.reshape(-1, 3) @ M.T
        pad = 0.08 * (cam[:, 0].max() - cam[:, 0].min())
        ax.set_xlim(cam[:, 0].min() - pad, cam[:, 0].max() + pad)
        ax.set_ylim(cam[:, 1].min() - pad, cam[:, 1].max() + 1.5 * pad)
        ax.set_title(label, color=INK, fontsize=10, loc="left", pad=6)
        bb = wp.val().BoundingBox()
        msg = (f"{bb.xlen:.0f} × {bb.ylen:.0f} × {bb.zlen:.0f} mm   {note}\n"
               f"overhang: round-hole roofs/crowns {tot['crown'] + tot['ceiling']:.0f} mm²,  "
               f"anything else {tot['OTHER']:.0f} mm²")
        ax.text(0.02, -0.01, msg, transform=ax.transAxes, color="#3A5F48" if tot["OTHER"] < 0.5 else "#A31A14",
                fontsize=7.5, va="top")
    fig.suptitle(title, color=INK, fontsize=14, x=0.04, ha="left")
    fig.text(0.04, 0.012,
             "Every part is shown as printed (z=0 on the bed). Red = roofs of round holes, counterbores and pockets and crowns of "
             "horizontal round holes (short bridges, no teardrops). No supports on any part.",
             color=INK, fontsize=8, alpha=0.9)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94), h_pad=5.0)
    fig.savefig(path, dpi=140, facecolor=CREAM)
    plt.close(fig)
    print("wrote", path)


if __name__ == "__main__":
    import parts as DP
    items = [
        ("deck_quadrant ×4", DP.make_deck_quadrant(True), "#1B8A8C", 28, -52, "plate on the bed, collars up"),
        ("spider_yoke ×2", DP.make_spider_yoke(True), "#0E5E60", 30, -55, "arc underside on the bed, pads upright"),
        ("bearing_stool ×1", DP.make_stool(True), "#0E5E60", 24, -48, "flange on the bed, legs up"),
        ("drive_hub ×1", DP.make_drive_hub(True), "#3A3330", 14, -40, "belt flange on the bed, tube up"),
        ("motor_mount ×1", DP.make_motor_mount(True), "#1B8A8C", 30, -50, "plate top on the bed, legs up"),
        ("bearing_spacer ×1", DP.make_bearing_spacer(True), "#8A8F93", 40, -50, "flat"),
    ]
    for label, wp, *_ in items:
        summarize(label, wp, 0.35)
    render(items, RENDERS / "deck_print_orientation.png", "v2.4 deck pack  —  print orientation on the bed")
