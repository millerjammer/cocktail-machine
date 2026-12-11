"""Cup puck rev4 (t235): ONE-piece chamfered puck + optional curved bottom add-on + TPU fingers.

Run (from cad/v25_turntable/detail):  DISPLAY=:7 /workspace/cqenv/bin/python puck_rev4.py
Reuses the rev3 helpers (slot cutter, TPU finger, renderer) from puck_rev3.py, which stays untouched.

Puck (use frame: z = 0 is the flat bottom, which is also the print orientation: bottom on the bed)
  * Ø90 x 35.5, 6.35 x 45 deg chamfer, flat bottom Ø77.3, solid 3.5 mm floor, same well / drains / 3 dovetail slots.
  * 3 screw alcoves: Ø6.2 counterbore, seat z 1.5, cut up through the wall beside the floor (r 30), Ø3.4 clearance below.
Add-on (use frame: flat mating face z = 0, material z -t .. 0)
  * Ø80 x 5.8, flat patch Ø68, R18 blend, R2 edge. 3 blind Ø2.9 self-tap holes, 4.8 deep, from the mating face.
Screws: 3 x M3x6 socket head cap, from the top, tip 4.5 mm into the add-on.
"""
from __future__ import annotations
import math, csv, sys
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage"); sys.path.insert(0, str(HERE))
import puck_rev3 as P3
from puck_rev3 import (cyl, _revolve, _cone_hole, _xy, make_slot_cutter, make_finger, to_use, finger_print, cup_envelope,
                       R0, R1, THETA, H, OD, R_OD, CH, R_FLAT, JOINT_Z, Z_TAPER0, F_ANG, DRAIN_ANG, DRAIN_R, DRAIN_D, DRAIN_C,
                       DRAIN_CH, RELIEF_D, M3_CLR, M3_TAP, CP, D, M, md, STEP, REN, CREAM, INK)

# ---- screws / alcoves
S_ANG = (30.0, 150.0, 270.0)
S_R = 30.0                         # screw circle radius
CB_D, CB_Z = 6.2, 1.5              # counterbore Ø and seat height above the bottom face (1.5 mm of PETG under the head)
HEAD_D, HEAD_K = 5.5, 3.0          # M3 socket head cap, ISO 4762 / DIN 912
SCR_L = 6.0                        # M3x6
ENGAGE = SCR_L - CB_Z              # 4.5 mm of thread in the add-on
TAP_DEPTH = 4.8                    # blind, 0.3 mm deeper than the tip
# ---- add-on
A_T = 5.8                          # thickness at the flat patch: tap depth + 1.0 mm skin
A_R, A_FLAT, A_RE, A_HW = 40.0, 34.0, 2.0, 2.5   # Ø80, flat patch r 34, R2 edge fillet meeting the wall 2.5 above the patch
_dx = (A_R - A_RE) - A_FLAT
A_RL = (_dx ** 2 + A_HW ** 2 - A_RE ** 2) / (2.0 * (A_HW - A_RE))         # large blend radius (18.25)
_CE = (A_R - A_RE, A_HW); _CL = (A_FLAT, A_RL)

def _tang():
    n = math.hypot(_CE[0] - _CL[0], _CE[1] - _CL[1]); ux, uy = (_CE[0] - _CL[0]) / n, (_CE[1] - _CL[1]) / n
    return (_CL[0] + A_RL * ux, _CL[1] + A_RL * uy)
A_TANG = _tang()

def a_zs(r):
    """height of the sliding face above the flat patch at radius r."""
    r = abs(r)
    if r <= A_FLAT: return 0.0
    if r <= A_TANG[0]: return A_RL - math.sqrt(max(0.0, A_RL ** 2 - (r - A_FLAT) ** 2))
    if r <= A_R: return A_HW - math.sqrt(max(0.0, A_RE ** 2 - (r - _CE[0]) ** 2))
    return A_HW

def make_puck():
    """one piece. Print orientation = use frame (bottom on the bed)."""
    p = _revolve([(0, 0), (R_FLAT, 0), (R_OD, CH), (R_OD, H), (0, H)])
    well = _revolve([(0, JOINT_Z), (R0, JOINT_Z), (R0, Z_TAPER0), (R1 + 0.2 * math.tan(THETA), H + 0.2), (0, H + 0.2)])
    p = p.cut(well)
    p = p.cut(cyl(RELIEF_D, JOINT_Z - CP.WELL_RELIEF, JOINT_Z + 0.1))          # open-top 0.5 mm recess, no support needed
    p = _cone_hole(p, 0, 0, DRAIN_C, -1, JOINT_Z + 1, DRAIN_CH, 0.0, 1)
    for a in DRAIN_ANG:
        x, y = _xy(a, DRAIN_R); p = _cone_hole(p, x, y, DRAIN_D, -1, JOINT_Z + 1, DRAIN_CH, 0.0, 1)
    for a in F_ANG:                                                              # dovetail slots, open to the rim, end on the floor plane
        c = make_slot_cutter(a)
        keep = cq.Workplane("XY").box(300, 300, 100, centered=(True, True, False)).translate((0, 0, JOINT_Z))
        p = p.cut(c.intersect(keep))
    for a in S_ANG:                                                              # screw alcoves
        x, y = _xy(a, S_R)
        p = p.cut(cyl(M3_CLR, -1, CB_Z + 0.5, x, y))
        p = p.cut(cyl(CB_D, CB_Z, H + 1, x, y))
    solids = p.solids().vals()
    if len(solids) > 1:
        p = cq.Workplane("XY").newObject([max(solids, key=lambda s: s.Volume())])
    return p

def make_addon():
    """use frame: flat mating face z=0, sliding (curved) face below, flat patch at z=-A_T."""
    pts = [(0.0, 0.0), (A_R, 0.0), (A_R, -(A_T - A_HW))]
    n_arc, n_fil = 60, 30
    for i in range(1, n_fil + 1):                         # edge fillet, wall -> blend tangent point (top to bottom of the profile)
        pass
    rs = [A_R]
    # walk the sliding face from the rim inward to the centre
    prof = []
    N1, N2 = 40, 60
    for i in range(N1 + 1):                               # R2 fillet, r from A_R down to the tangent point
        r = A_R - (A_R - A_TANG[0]) * i / N1
        prof.append((r, -A_T + a_zs(r)))
    for i in range(1, N2 + 1):                            # R18 blend, tangent point -> flat patch
        r = A_TANG[0] - (A_TANG[0] - A_FLAT) * i / N2
        prof.append((r, -A_T + a_zs(r)))
    pts = [(0.0, 0.0), (A_R, 0.0)] + prof + [(0.0, -A_T)]
    s = _revolve(pts)
    s = _cone_hole(s, 0, 0, DRAIN_C, -A_T - 1, 1, DRAIN_CH, -A_T, 1)
    for a in DRAIN_ANG:
        x, y = _xy(a, DRAIN_R); s = _cone_hole(s, x, y, DRAIN_D, -A_T - 1, 1, DRAIN_CH, -A_T, 1)
    for a in S_ANG:                                       # blind self-tap, opens on the mating face only
        x, y = _xy(a, S_R)
        s = s.cut(cyl(M3_TAP, -TAP_DEPTH, 0.5, x, y))
    return s

def screw_shc(x, y, z_seat, L=SCR_L):
    """M3 socket head cap, head seated at z_seat (head goes up), shank down."""
    head = cq.Workplane("XY").circle(HEAD_D / 2).extrude(HEAD_K).translate((x, y, z_seat))
    hexs = cq.Workplane("XY").polygon(6, 2.5 / math.cos(math.radians(30))).extrude(1.6).translate((x, y, z_seat + HEAD_K - 1.5))
    shank = cq.Workplane("XY").circle(1.5).extrude(L).translate((x, y, z_seat - L))
    return head.cut(hexs).union(shank)

def screws(lift=0.0):
    return [screw_shc(*_xy(a, S_R), CB_Z + lift) for a in S_ANG]

def fingers(soft=True):
    f = make_finger(soft)
    return [to_use(f, a) for a in F_ANG]

# ---------------------------------------------------------------------------------- checks
def inter(a, b):
    try: return a.intersect(b).val().Volume()
    except Exception: return 0.0

def overhang(wp):
    """wp in print orientation. returns (area of faces steeper than 45.5 deg from vertical, flat-roof area above z 0.6, area at 44.5-45.5 deg)"""
    bb = wp.val().BoundingBox(); s = wp.translate((0, 0, -bb.zmin))
    verts, faces = s.val().tessellate(0.3)
    v = np.array([[p.x, p.y, p.z] for p in verts]); t = v[np.asarray(faces, int)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1
    nz = n[:, 2] / ln; ar = 0.5 * np.linalg.norm(n, axis=1); zc = t[:, :, 2].mean(axis=1)
    ang = np.degrees(np.arcsin(np.clip(-nz, -1, 1)))            # overhang angle from vertical for downward faces
    down = (nz < 0) & (zc > 0.6)
    steep = down & (ang > 45.5) & (nz >= -0.98)
    flat = down & (nz < -0.98)
    band = down & (ang >= 44.0) & (ang <= 45.5)
    return float(ar[steep].sum()), float(ar[flat].sum()), float(ar[band].sum())

def report():
    puck, addon = make_puck(), make_addon()
    print("puck: shells %d, vol %.2f cm3, bb z %.2f..%.2f xy %.2f" % (len(puck.val().Shells()), puck.val().Volume() / 1000,
          puck.val().BoundingBox().zmin, puck.val().BoundingBox().zmax, puck.val().BoundingBox().xlen))
    print("add-on: shells %d, vol %.2f cm3, bb z %.2f..%.2f xy %.2f" % (len(addon.val().Shells()), addon.val().Volume() / 1000,
          addon.val().BoundingBox().zmin, addon.val().BoundingBox().zmax, addon.val().BoundingBox().xlen))
    print("add-on blend R %.2f, tangent r %.2f, z %.2f; rim wall height %.2f" % (A_RL, A_TANG[0], A_TANG[1], A_T - A_HW))
    cup = cup_envelope(JOINT_Z)
    print("cup vs puck (0): %.4f" % inter(cup, puck))
    scr = screws(0.0)
    print("screw head vs cup (0): %.4f ; min head-to-cup distance %.2f mm" % (sum(inter(cup, s) for s in scr), min(s.val().distance(cup.val()) for s in scr)))
    print("screw vs puck material (shank in the Ø3.4 hole, head on ledge): %.3f mm3" % sum(inter(s, puck) for s in scr))
    print("screw tip depth below mating face %.2f ; tap depth %.2f ; skin to the curved face at the screw radius %.2f" % (SCR_L - CB_Z, TAP_DEPTH, A_T - TAP_DEPTH))
    print("min add-on thickness at r %.1f (screw): %.2f" % (S_R, A_T - a_zs(S_R)))
    fs = fingers(True)
    print("fingers vs puck %.3f, vs screws %.3f" % (sum(inter(f, puck) for f in fs), sum(inter(f, s) for f in fs for s in scr)))
    dr = 0.0
    for x, y, d in [(0, 0, DRAIN_C)] + [(*_xy(a, DRAIN_R), DRAIN_D) for a in DRAIN_ANG]:
        for f in fs: dr += inter(cyl(d, -4, 45, x, y), f)
    print("finger volume in drain columns: %.4f" % dr)
    # drains line up through the add-on: the add-on drain holes equal the puck's (same radius / angles)
    dist = min(s.val().distance(make_slot_cutter(a).val()) for s in scr for a in F_ANG)
    print("min screw-to-finger-slot distance %.2f mm" % dist)
    rmax = max(R0 + (R1 - R0) * 0 , 0)
    z_exit = Z_TAPER0 + (S_R + CB_D / 2 - R0) / math.tan(THETA)
    print("alcove exits the well wall at z %.1f ; outer wall left at the alcove: %.1f mm" % (z_exit, R_OD - (S_R + CB_D / 2)))
    print("head top z %.1f (floor surface %.1f); head edge radius %.2f vs cup wall at that height %.2f" % (CB_Z + HEAD_K, JOINT_Z, S_R - HEAD_D / 2, CP.cup_od_at(CB_Z + HEAD_K - JOINT_Z) / 2))
    print("height fitted: +%.1f mm. tips: 10 -> %.1f mm above the cup rim, arm 20 -> %.1f" % (A_T, 10 - A_T, 20 - A_T))
    print("drain area %.0f mm2" % (math.pi * DRAIN_C ** 2 / 4 + 3 * math.pi * DRAIN_D ** 2 / 4))

def print_parts():
    return {
        "puck_rev4": (make_puck(), 6, False, "BOTTOM on the bed (flat Ø77.3), chamfer 45 deg outward overhang, well opens up, floor is solid"),
        "puck_curved_bottom_rev4": (md.to_print(make_addon(), True), 6, False, "OPTIONAL. flat mating face on the bed, curved face up, taps open on the bed"),
        "tpu_finger_soft_rev4": (finger_print(make_finger(True)), 18, True, "TPU 95A, back face on the bed (same part as rev3)"),
        "tpu_finger_firm_rev4": (finger_print(make_finger(False)), 18, True, "TPU 95A, back face on the bed, solid low crown (same as rev3)"),
    }

def export_all():
    rows = []
    print("\nprint estimates:")
    for name, (wp, qty, tpu, note) in print_parts().items():
        cq.exporters.export(wp, str(STEP / (name + ".step")))
        steep, flat, band = overhang(wp)
        vol, g, h = P3.est(wp, tpu); bb = wp.val().BoundingBox()
        rows.append((name, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(steep, 1), round(flat, 1), round(band, 1), round(vol, 2), round(g, 1), round(h, 2), note))
        print("  %-26s x%-2d %5.1f x %5.1f x %5.1f  >45.5deg %6.1f  flat %5.1f  44-45.5deg %7.1f mm2  %6.2f cm3 %5.1f g %4.2f h" % (name, qty, bb.xlen, bb.ylen, bb.zlen, steep, flat, band, vol, g, h))
    base = [make_puck()] + fingers(True)
    full = [make_addon().translate((0, 0, 0))] + [w.translate((0, 0, A_T)) for w in base]
    # in the assembled files the add-on sits with its flat patch on the pad (z=0): shift it up by A_T
    full[0] = make_addon().translate((0, 0, A_T))
    cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound([w.val() for w in base])), str(STEP / "puck_assembled_rev4.step"))
    cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound([w.val() for w in full])), str(STEP / "puck_assembled_with_curved_bottom_rev4.step"))
    with open(HERE / "puck_rev4_print_estimates.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["part", "qty", "x", "y", "z", "steep_gt45_5deg_mm2", "flat_roof_mm2", "band_44_45_5deg_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    return rows

# ---------------------------------------------------------------------------------- renders
P3.LAB.update({"body": "one-piece puck (PETG)", "skid": "optional curved bottom (PETG)", "screw": "M3×6 socket cap screws"})
vrender, compose = P3.vrender, P3.compose
pad_use, disc_use = P3.pad_use, P3.disc_use

def render_exploded(path):
    p = make_puck(); a = make_addon()
    parts = [("skid", a.translate((0, 0, -26))), ("body", p.translate((0, 0, 0)))]
    parts += [("screw", w.translate((0, 0, 40))) for w in screws(0.0)]
    for ang, fu in zip(F_ANG, fingers(True)):
        k = 30.0; ar = math.radians(ang)
        parts.append(("tpu", fu.translate((P3.UR * k * math.cos(ar), P3.UR * k * math.sin(ar), P3.UZ * k))))
    im = vrender(parts, (175, -225, 190), (0, 0, 28), size=(1500, 1500), view_angle=30)
    compose([im], "Cup puck rev4  ·  exploded",
            "Bottom to top: optional curved bottom, one-piece puck, 3 M3×6 cap screws (dropped in from the top),\n3 TPU fingers (slide down the dovetail slots). Printed bottom-down: the 45° chamfer self-supports, the floor is solid.",
            path, ["skid", "body", "screw", "tpu"], figsize=(9.2, 9.6))

def _section_parts(lift=A_T, cup=True, psi=0.0):
    pad, disc = pad_use(), disc_use()
    cutter = cq.Workplane("XY").box(130, 150, 160, centered=(False, True, True)).translate((0, 0, 20))
    items = [("pad", pad), ("disc", disc), ("skid", make_addon().translate((0, 0, lift))), ("body", make_puck().translate((0, 0, lift)))]
    items += [("tpu", w.translate((0, 0, lift))) for w in fingers(True)]
    items += [("screw", w) for w in screws(lift)]
    if cup: items.append(("cup", cup_envelope(JOINT_Z + lift)))
    out = []
    for k, w in items:
        w = w.rotate((0, 0, 0), (0, 0, 1), psi)
        c = w.cut(cutter)
        if c.vals() and c.val().Volume() > 1e-3: out.append((k, c))
    return out

def render_section(p_iso, p_ortho):
    kinds = ["skid", "body", "tpu", "screw", "cup", "pad", "disc"]
    parts = _section_parts()
    i1 = vrender(parts, (175, -150, 120), (0, 0, 18), size=(1500, 1100), view_angle=20)
    compose([i1], "Cup puck rev4  ·  section through puck + TPU finger + curved bottom + screw, on the pad",
            "Cut plane runs through a finger slot (right) and a screw alcove (left). With the curved bottom fitted the puck, cup and fingers sit 5.8 mm higher.",
            p_iso, kinds, figsize=(10.4, 7.8))
    i2 = vrender(parts, (320, 0, 20), (0, 0, 20), size=(1600, 1000), ortho_scale=48)
    compose([i2], "Cup puck rev4  ·  straight-on section, curved bottom fitted",
            "Left: M3×6 cap screw on its ledge (seat 1.5 mm up), shank through the Ø3.4 hole, 4.5 mm into the blind Ø2.9 tap in the add-on. Right: TPU finger in its dovetail slot.",
            p_ortho, kinds, figsize=(10.4, 7.2))

def render_seam(path):
    fig, ax = plt.subplots(figsize=(11.4, 5.4), facecolor=CREAM)
    ax.set_facecolor(CREAM); ax.set_aspect("equal")
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    pad_r, bore = D.ST_R - D.PAD_GAP - D.PAD_RIM_SHRINK, D.ST_R
    from matplotlib.patches import Polygon as MP
    ax.add_patch(MP([(30, -4), (pad_r, -4), (pad_r, -0.5), (pad_r - 0.5, 0), (30, 0)], closed=True, fc="#D6407A", ec="#A32258", lw=0.8))
    ax.add_patch(MP([(bore, -4), (66, -4), (66, 0), (bore, 0)], closed=True, fc="#B9B4A8", ec="#8A857A", lw=0.8))
    ax.text(35, -2.6, "weigh pad Ø94 (0.5 mm top chamfer)", fontsize=8, color="white")
    ax.text(bore + 1, -2.6, "disc ring", fontsize=8, color="#4a4640")
    ax.annotate("1.5 mm seam", xy=((pad_r + bore) / 2, -0.2), xytext=(50.5, 3.2), fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    x0 = pad_r - 4.0                              # leading edge of the flat sliding surface, 4 mm before the seam; travel is outward (right)
    xs = [x0 - 12, x0, x0 + CH, x0 + CH]; zs = [0, 0, CH, CH + 3]
    ax.plot(xs, zs, color="#6B3FA0", lw=2.8, label="puck alone: flat bottom, 1/4\" x 45 deg chamfer (flat edge at r 38.65)")
    rs = np.linspace(A_FLAT, A_R, 300)
    ax.plot(x0 + (rs - A_FLAT), [a_zs(r) for r in rs], color="#E08A1E", lw=2.8, label="curved bottom fitted: flat patch, R18 blend, R2 edge")
    ax.plot([x0 + (A_R - A_FLAT)] * 2, [A_HW, A_HW + 2], color="#E08A1E", lw=2.8)
    ax.plot([x0 - 12, x0], [0, 0], color="#E08A1E", lw=2.8)
    ax.set_xlim(34, 66); ax.set_ylim(-4.2, 9)
    ax.set_xlabel("radius from the station centre (mm), the puck moves outward (right)", color=INK, fontsize=8.5)
    ax.set_ylabel("height above the pad top (mm)", color=INK, fontsize=8.5)
    ax.tick_params(colors=INK, labelsize=8); ax.legend(loc="upper left", frameon=False, fontsize=8.3)
    fig.suptitle("Leading edge approaching the weigh-pad seam: chamfer alone vs with the curved bottom", color=INK, fontsize=12.5, x=0.04, ha="left", y=0.97)
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig); print("wrote", path)

def render_views(path):
    p = make_puck(); a = make_addon()
    top = vrender([("body", p)] + [("tpu", w) for w in fingers(True)] + [("screw", w) for w in screws(0.0)], (0, -60, 190), (0, 0, 10), up=(0, 1, 0), size=(1100, 1000), view_angle=26)
    bot = vrender([("body", p)], (0, -150, -120), (0, 0, 14), size=(1100, 1000), view_angle=26, below=True)
    fit = vrender([("skid", a.translate((0, 0, A_T))), ("body", p.translate((0, 0, A_T)))], (0, -150, -105), (0, 0, 16), size=(1100, 1000), view_angle=26, below=True)
    compose([top, bot, fit], "Cup puck rev4  ·  from above, from below, and with the curved bottom",
            "Left: three screw alcoves at the floor edge (heads clear of the cup), three finger slots, 4 drains. Middle: flat Ø77.3 bottom + chamfer; the 3 Ø3.4 holes are harmless. Right: curved bottom fitted, smooth underneath.",
            path, ["body", "skid", "screw", "tpu"], figsize=(13.2, 5.6), ncols=3, captions=["from above (screws shown seated)", "bottom, as printed", "curved bottom fitted"])

if __name__ == "__main__":
    M._setup_font()
    report()
    export_all()
    render_exploded(REN / "puck4_iso_exploded.png")
    render_section(REN / "puck4_section_iso.png", REN / "puck4_section_ortho.png")
    render_seam(REN / "puck4_seam_crossing.png")
    render_views(REN / "puck4_views.png")
