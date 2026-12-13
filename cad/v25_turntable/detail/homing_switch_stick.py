"""Homing switch stick (Jim t327u): flat 50 x 20 x 5 stick, lengthwise M5 slot in one half, 2 switch standoffs in the other.
Run: /workspace/cqenv/bin/python homing_switch_stick.py
Writes step/homing_switch_stick.step, stl/homing_switch_stick.stl, renders/homing_switch_stick_iso.png
Print orientation = modelled: plate bottom on the bed, standoffs up.
x along the stick (0..50), y across (0..20), z up."""
import sys
from pathlib import Path
import numpy as np, cadquery as cq
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import model as M
from model import box, cyl
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

L, W, T = 50.0, 20.0, 5.0
SLOT_W, SLOT_L = 5.5, 20.0          # overall length 20 (rounded ends); centre travel 14.5
SLOT_X0 = 2.5                       # slot from x 2.5 to 22.5, centred in the first half (x 0..25), y centre 10
SO_D, SO_H, SO_TAP = 6.5, 5.0, 2.9
SO_PITCH = 19.0
SO_X = (26.25, 26.25 + SO_PITCH)    # 26.25 and 45.25: standoff edges 23.0 .. 48.5, lengthwise along the stick

def slot(cx0, cx1, w, z0, z1, y):
    s = box(cx0, cx1, y - w / 2, y + w / 2, z0, z1)
    return s.union(cyl(w, z0, z1, cx0, y)).union(cyl(w, z0, z1, cx1, y))

def part():
    p = box(0, L, 0, W, 0, T)
    half = SLOT_L - SLOT_W
    p = p.cut(slot(SLOT_X0 + SLOT_W / 2, SLOT_X0 + SLOT_W / 2 + half, SLOT_W, -1, T + 1, W / 2))
    for x in SO_X:
        p = p.union(cyl(SO_D, T - 0.1, T + SO_H, x, W / 2))
        p = p.cut(cyl(SO_TAP, -1, T + SO_H + 1, x, W / 2))
    return p

def render(p, path):
    verts, faces = p.val().tessellate(0.08, 0.2)
    v = np.array([[q.x, q.y, q.z] for q in verts]); t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    lt = np.array([0.45, -0.35, 0.82]); lt /= np.linalg.norm(lt)
    nd = np.clip((n / ln) @ lt, 0, 1)
    c = np.clip(np.array(matplotlib.colors.to_rgb("#2A8C82")) * (0.3 + 0.7 * nd)[:, None], 0, 1)
    fig = plt.figure(figsize=(10, 7.5), facecolor=M.CREAM); ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-5, 55); ax.set_ylim(-20, 40); ax.set_zlim(0, 20); ax.set_box_aspect((60, 60, 20)); ax.view_init(elev=32, azim=-60)
    ax.set_facecolor(M.CREAM); ax.tick_params(labelsize=6)
    fig.suptitle("Homing switch stick  -  50 x 20 x 5, M5 slot 20 long (travel 14.5), 2 standoffs Ø6.5 x 5, 19 apart, M3 self-tap Ø2.9",
                 color=M.INK, fontsize=10, x=0.03, ha="left", y=0.95)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.92); fig.savefig(path, dpi=140, facecolor=M.CREAM); plt.close(fig)

def main():
    p = part(); s = p.val(); bb = s.BoundingBox()
    flat, steep, _ = M.overhang(p)
    cq.exporters.export(p, str(HERE / "step" / "homing_switch_stick.step"))
    cq.exporters.export(p, str(HERE / "stl" / "homing_switch_stick.stl"), tolerance=0.02, angularTolerance=0.1)
    render(p, HERE / "renders" / "homing_switch_stick_iso.png")
    print(dict(valid=s.isValid(), solids=len(p.solids().vals()), vol=round(s.Volume()), size=(round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)),
               flat=round(flat, 1), steep=round(steep, 1), slot_travel=SLOT_L - SLOT_W))

main()
