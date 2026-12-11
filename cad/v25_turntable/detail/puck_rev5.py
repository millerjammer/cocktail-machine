"""Cup puck rev5 (t238): TWO-piece cup holder = upper RING + lower ROUNDED BASE, 3 x M3 socket cap screws from the BOTTOM.

Run (from cad/v25_turntable/detail):  DISPLAY=:7 /workspace/cqenv/bin/python puck_rev5.py
Use frame: z = 0 flat centre patch of the sliding bottom (= pad top). Overall height 35.5, cup floor z 3.5.
Split plane = well floor plane z = 3.5.
  Base: rev2 curved bottom (flat patch dia 70, R66 blend, R2 edge), cup floor + drains, 3 screw alcoves opening downward.
  Ring: dia 90 outer wall + cup-well walls + 3 TPU dovetail slots, 3 blind dia 2.9 taps from the joint face.
"""
from __future__ import annotations
import math, csv, sys
from pathlib import Path
import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage"); sys.path.insert(0, str(HERE))
import puck_rev3 as P3
import puck_rev2 as P2
from puck_rev3 import (cyl, _revolve, _cone_hole, _xy, make_slot_cutter, make_finger, to_use, finger_print, cup_envelope,
                       R0, R1, THETA, H, OD, R_OD, JOINT_Z, Z_TAPER0, F_ANG, DRAIN_ANG, DRAIN_R, DRAIN_D, DRAIN_C,
                       DRAIN_CH, RELIEF_D, M3_CLR, M3_TAP, CP, D, M, md, STEP, REN)

SPLIT = JOINT_Z                    # 3.5
S_ANG = (0.0, 120.0, 240.0)         # screws (fingers 90/210/330, drains 30/150/270)
S_R = 31.5                         # PCD 63; alcove outer edge r 34.6, inside the dia 70 flat patch
CB_D = 6.2                         # alcove dia for the head (dia 5.5)
HEAD_D, HEAD_K = 5.5, 2.0          # DIN 7984 M3 low-head socket cap
RECESS = 0.6                       # head bottom above the sliding surface
SEAT = RECESS + HEAD_K             # 2.6
SHOULDER = SPLIT - SEAT            # 0.9
SCR_L = 6.0                        # M3x6
TIP_Z = SEAT + SCR_L               # 8.6
ENGAGE = TIP_Z - SPLIT             # 5.1
TAP_DEPTH = 5.5

def z_bottom(r): return P2.z_bottom(r)

def _slot_cut(p, z_lo, z_hi):
    for a in F_ANG:
        c = make_slot_cutter(a)
        keep = cq.Workplane("XY").box(300, 300, z_hi - z_lo, centered=(True, True, False)).translate((0, 0, z_lo))
        p = p.cut(c.intersect(keep))
    return p

def make_base():
    bot = P2._bottom_pts()
    poly = bot + [(R_OD, SPLIT), (0.0, SPLIT)]
    p = _revolve(poly)
    p = p.cut(cyl(RELIEF_D, SPLIT - CP.WELL_RELIEF, SPLIT + 0.1))
    p = _cone_hole(p, 0, 0, DRAIN_C, -1, SPLIT + 1, DRAIN_CH, 0.0, 1)
    for a in DRAIN_ANG:
        x, y = _xy(a, DRAIN_R); p = _cone_hole(p, x, y, DRAIN_D, -1, SPLIT + 1, DRAIN_CH, 0.0, 1)
    for a in S_ANG:
        x, y = _xy(a, S_R)
        p = p.cut(cyl(CB_D, -1.0, SEAT, x, y))
        p = p.cut(cyl(M3_CLR, SEAT - 0.5, SPLIT + 0.5, x, y))
    return p

def make_ring():
    p = cyl(OD, SPLIT, H)
    well = _revolve([(0, SPLIT - 0.2), (R0, SPLIT - 0.2), (R0, Z_TAPER0), (R1 + 0.2 * math.tan(THETA), H + 0.2), (0, H + 0.2)])
    p = p.cut(well)
    p = _slot_cut(p, SPLIT - 0.01, H + 5)
    for a in S_ANG:
        x, y = _xy(a, S_R)
        p = p.cut(cyl(M3_TAP, SPLIT - 0.5, SPLIT + TAP_DEPTH, x, y))
    return p

def screw_up(x, y):
    """low-head socket cap installed from below: head z SEAT-HEAD_K..SEAT, shank up."""
    head = cq.Workplane("XY").circle(HEAD_D / 2).extrude(HEAD_K).translate((x, y, SEAT - HEAD_K))
    hexs = cq.Workplane("XY").polygon(6, 2.0 / math.cos(math.radians(30))).extrude(1.0).translate((x, y, SEAT - HEAD_K))
    shank = cq.Workplane("XY").circle(1.5).extrude(SCR_L).translate((x, y, SEAT))
    return head.cut(hexs).union(shank)

def screws():
    return [screw_up(*_xy(a, S_R)) for a in S_ANG]

def fingers(soft=True):
    f = make_finger(soft)
    return [to_use(f, a) for a in F_ANG]

def inter(a, b):
    try: return a.intersect(b).val().Volume()
    except Exception: return 0.0

def overhang_scan(wp, label):
    bb = wp.val().BoundingBox(); s = wp.translate((0, 0, -bb.zmin))
    verts, faces = s.val().tessellate(0.15)
    v = np.array([[p.x, p.y, p.z] for p in verts]); t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1
    nz = n[:, 2] / ln; ar = 0.5 * np.linalg.norm(n, axis=1); zc = t[:, :, 2].mean(axis=1)
    ang = np.degrees(np.arcsin(np.clip(-nz, -1, 1)))
    down = (nz < 0) & (zc > 0.3)
    out = []
    for lo, hi in [(0, 45.5), (45.5, 89.5), (89.5, 90.1)]:
        m = down & (ang >= lo) & (ang < hi)
        out.append(float(ar[m].sum()))
    print("%-28s overhang <=45.5deg %7.1f | 45.5-89.5deg %7.1f | flat roof %7.1f mm2" % (label, *out))
    return out

def base_print():
    return md.to_print(make_base(), True)      # joint/floor face on the bed, curved bottom up

def ring_print():
    return make_ring().translate((0, 0, -SPLIT))   # joint face on the bed, rim up

if __name__ == "__main__":
    base, ring = make_base(), make_ring()
    for nm, s in [("base", base), ("ring", ring)]:
        b = s.val().BoundingBox()
        print("%s: solids %d vol %.2f cm3 z %.2f..%.2f" % (nm, len(s.solids().vals()), s.val().Volume() / 1000, b.zmin, b.zmax))
    scr = screws(); fs = fingers(True); cup = cup_envelope(JOINT_Z)
    print("screw vs base %.3f vs ring %.3f (thread interference in dia 2.9 tap is expected)" % (sum(inter(s, base) for s in scr), sum(inter(s, ring) for s in scr)))
    print("fingers vs base %.3f vs ring %.3f" % (sum(inter(f, base) for f in fs), sum(inter(f, ring) for f in fs)))
    print("cup vs base %.4f vs ring %.4f" % (inter(cup, base), inter(cup, ring)))
    print("seat %.2f head bottom %.2f shoulder %.2f tip %.2f engagement %.2f tap depth %.2f" % (SEAT, SEAT - HEAD_K, SHOULDER, TIP_Z, ENGAGE, TAP_DEPTH))
    overhang_scan(base_print(), "base print (joint on bed)")
    overhang_scan(ring_print(), "ring print (joint on bed)")
    overhang_scan(md.to_print(make_ring(), True), "ring print (rim on bed)")
