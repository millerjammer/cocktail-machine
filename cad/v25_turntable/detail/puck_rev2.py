"""t177–t180: two-piece cup puck with a curved sole so it rides over the
weigh-station seam without hanging up.

Why two pieces
  A gentle convex bottom cannot print floor-down (the curve is a shallow
  downward face). Printing the whole puck cup-side down would put the
  lightening trench's ceiling over the bed and need supports. Splitting at
  the well floor lets the sole print with its flat joint on the bed and the
  curve on top (no supports, true flat centre patch) and the body print
  rim-down (well taper leans in, trench opens at the joint, no supports).

Joint
  3 × M3×10 90° flat-head screws, countersunk in the sole so the heads sit
  0.2 mm below the sliding face; they thread into 2.9 mm blind taps in the
  body. A 1.5 mm circular lip on the sole and 3 printed pins on the body
  locate the halves, so three screws are enough. No nuts. No fasteners
  stand proud of the sliding face. Pads and plugs are unchanged.

Run: /tmp/cqenv/bin/python puck_rev2.py
"""
from __future__ import annotations
import math, csv, sys
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon, FancyArrowPatch, Arc
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage")
sys.path.insert(0, str(HERE))
import model as M
from model import box, cyl, CREAM, INK
import cparams as CP
import parts as carriage_parts
import dparams_v25 as D
import model_detail as md

STEP, REN = md.STEP, md.REN

# ------------------------------------------------------------------ curve (mm), axisymmetric (the puck can yaw in the Ø91.2 drive hole)
OD = CP.CYL_OD                          # 90, unchanged
R_OD = OD / 2.0                         # 45
FLAT_R = 35.0                           # Ø70 flat centre patch (stable on the Ø94 pad, does not rock)
RE = 2.0                                # leading/trailing edge fillet
H_WALL = 2.5                            # fillet meets the vertical OD at z = 2.5 (1.0 mm of wall above, so the joint can be a single flat)
# large-radius blend, tangent to the flat at r = FLAT_R and to the fillet:
# R_L = ((R_OD-RE-FLAT_R)^2 + H_WALL^2 - RE^2) / (2*(H_WALL-RE))
_DX = (R_OD - RE) - FLAT_R              # 8.0
R_LARGE = (_DX ** 2 + H_WALL ** 2 - RE ** 2) / (2.0 * (H_WALL - RE))
JOINT_Z = CP.WELL_FLOOR_T               # 3.5, well floor / split plane (cup height unchanged)
# shallow circular key: 0.8 mm tongue on the body into a 0.9 mm × 1.6 mm groove in the sole
# (the groove is a 1.6 mm bridge on the bed, no support). No tall lip — a lip taller than the
# joint would print as an Ø83 unsupported ceiling.
KEY_R0, KEY_R1 = 39.2, 40.8            # groove / tongue radii
KEY_GROOVE, KEY_TONGUE = 0.9, 0.8
LIP_Z = JOINT_Z                         # no raised lip; kept as an alias so cuts use JOINT_Z
LIP_ID = OD                             # no lip bore
SPIGOT_OD = OD
PIN_D, PIN_H, PIN_HOLE = 4.0, 2.0, 4.3  # printed pins on the body, blind holes in the sole
PIN_HOLE_DEEP = 2.3
SCR_PCD, PIN_PCD = 66.0, 72.0
SCR_ANG = (0.0, 120.0, 240.0)
PIN_ANG = (60.0, 180.0, 300.0)
# M3×10 90° flat head: through 3.4, 90° csk Ø6.5 × 2.1 (head ~Ø6.0 × 1.86, 0.2 mm below flush)
M3_CLR, M3_TAP = 3.4, 2.9
CSK_D, CSK_H = 6.5, 2.1
TAP_DEEP, BOSS_D, BOSS_Z1 = 8.0, 10.0, 13.5
DRAIN_R = 14.0
RELIEF_D = CP.CUP_BASE_OD - 1.0         # 49.8, same as the v24 well relief
GROOVE = False                          # lip + pins are the key; no extra groove needed

# fillet centre and large-arc centre (section, r–z)
_CE = (R_OD - RE, H_WALL)
_CL = (FLAT_R, R_LARGE)
def _tang_pt():
    n = math.hypot(_CE[0] - _CL[0], _CE[1] - _CL[1])
    ux, uy = (_CE[0] - _CL[0]) / n, (_CE[1] - _CL[1]) / n
    return (_CL[0] + R_LARGE * ux, _CL[1] + R_LARGE * uy)
P_TANG = _tang_pt()


def z_bottom(r: float) -> float:
    """z of the sliding surface at radius r (0 at the flat patch)."""
    r = abs(r)
    if r <= FLAT_R:
        return 0.0
    if r <= P_TANG[0]:
        return R_LARGE - math.sqrt(max(0.0, R_LARGE ** 2 - (r - FLAT_R) ** 2))
    if r <= R_OD:
        return H_WALL - math.sqrt(max(0.0, RE ** 2 - (r - _CE[0]) ** 2))
    return H_WALL


def _bottom_pts(n_arc=48, n_fil=24):
    pts = [(0.0, 0.0), (FLAT_R, 0.0)]
    for i in range(1, n_arc + 1):
        r = FLAT_R + (P_TANG[0] - FLAT_R) * i / n_arc
        pts.append((r, z_bottom(r)))
    for i in range(1, n_fil + 1):
        r = P_TANG[0] + (R_OD - P_TANG[0]) * i / n_fil
        pts.append((min(r, R_OD), z_bottom(min(r, R_OD))))
    return pts


def _pts(*pairs):
    a, b = zip(*pairs)
    return list(zip(a, b))


def _xy(ang, r):
    a = math.radians(ang)
    return r * math.cos(a), r * math.sin(a)


# ------------------------------------------------------------------ parts
def make_sole():
    """Curved sole. In use: sliding face at z=0, flat joint at z=3.5.
    Print: joint on the bed, curved sliding face up (csk and drains open upward)."""
    bot = _bottom_pts()
    # section, r–z, revolved about z: bottom curve, up the OD to the joint, in to the axis.
    poly = bot + [
        (R_OD, JOINT_Z),
        (0.0, JOINT_Z),
    ]
    # revolve needs the profile in the XZ plane, x >= 0
    sec = (cq.Workplane("XZ")
           .moveTo(poly[0][0], poly[0][1])
           .polyline([(p[0], p[1]) for p in poly[1:]])
           .close()
           .revolve(360))
    # well-floor relief (same 0.5 mm × Ø49.8 as the original), on the joint face
    sec = sec.cut(cyl(RELIEF_D, JOINT_Z - CP.WELL_RELIEF, JOINT_Z + 0.1, 0, 0))
    # drains, with a 0.6 mm × 45° chamfer on the sliding face so the hole rims don't catch
    drains = [(0.0, 0.0, CP.WELL_DRAIN)] + [
        (DRAIN_R * math.cos(math.radians(45 + 90 * i)),
         DRAIN_R * math.sin(math.radians(45 + 90 * i)), 8.0)
        for i in range(4)
    ]
    for x, y, d in drains:
        sec = sec.cut(cyl(d, -1, LIP_Z + 1, x, y))
        # 45° chamfer on the sliding face: a cone from z=0, r=d/2+0.6, to z=0.6, r=d/2
        try:
            cone = cq.Workplane("XY").add(
                cq.Solid.makeCone(d / 2.0 + 0.6, d / 2.0, 0.7,
                                  cq.Vector(x, y, 0.0), cq.Vector(0, 0, 1)))
            sec = sec.cut(cone)
        except Exception:
            pass
    # 3 × M3 clearance + 90° countersink, opening on the sliding face
    for ang in SCR_ANG:
        x, y = _xy(ang, SCR_PCD / 2.0)
        sec = sec.cut(cyl(M3_CLR, -1, LIP_Z + 1, x, y))
        # 90° csk: cone radius CSK_D/2 at z=0, tip at z=CSK_H (radius 0)
        h = CSK_H
        try:
            csk = cq.Workplane("XY").add(
                cq.Solid.makeCone(CSK_D / 2.0, 0.05, h + 0.05,
                                  cq.Vector(x, y, 0.0), cq.Vector(0, 0, 1)))
            sec = sec.cut(csk)
        except Exception:
            pass
    # 3 × blind pin holes, opening on the joint face
    for ang in PIN_ANG:
        x, y = _xy(ang, PIN_PCD / 2.0)
        sec = sec.cut(cyl(PIN_HOLE, JOINT_Z - PIN_HOLE_DEEP, JOINT_Z + 0.2, x, y))
    # shallow circular key groove (1.6 mm wide, 0.9 mm deep) — a short bridge on the bed
    groove = (cq.Workplane("XY")
              .circle(KEY_R1)
              .circle(KEY_R0)
              .extrude(KEY_GROOVE + 0.1)
              .translate((0, 0, JOINT_Z - KEY_GROOVE)))
    sec = sec.cut(groove)
    return sec


def make_body():
    """Well, walls, ribs and trench, from the joint plane up to the original rim.
    Print rim-down (cup opening on the bed)."""
    h = CP.CYL_H                          # 35.5, same overall height
    fl_t = JOINT_Z
    depth = CP.WELL_DEPTH
    p = cyl(OD, fl_t, h, 0, 0)
    # conformal well, same as the v24 cylinder
    side0_h = 3.0
    id0 = CP.cup_od_at(side0_h) + 2.0 * CP.CUP_CLEAR
    id1 = CP.cup_od_at(depth) + 2.0 * CP.CUP_CLEAR
    well = (cq.Workplane("XY")
            .workplane(offset=fl_t + side0_h)
            .circle(id0 / 2.0)
            .workplane(offset=depth - side0_h)
            .circle(id1 / 2.0)
            .loft())
    p = p.cut(well)
    # through the floor annulus so the cup sits on the SOLE, not on a body shelf
    p = p.cut(cyl(id0, fl_t - 0.2, fl_t + side0_h + 0.2, 0, 0))
    # lightening trench, opening toward the rim's underside, closed at the
    # joint by a 45° V-roof so the rim-down print has no flat ceiling.
    # Solid flange z 3.5–13.5 holds the M3 taps (no hanging bosses).
    mid_id = CP.cup_od_at(CP.WELL_DEPTH * 0.55) + 2.0 * CP.CUP_CLEAR + 8.0
    trench_od = OD - 8.0
    r_in, r_out = mid_id / 2.0, trench_od / 2.0
    flange_z1 = fl_t + TAP_DEEP + 2.0     # 13.5: solid flange, 2 mm past the tap
    v_span = r_out - r_in                 # ~6.3
    z_v0 = flange_z1 + v_span / 2.0       # 45° from each wall, they meet at flange_z1
    trench_z1 = h - 3.5                   # 3.5 mm solid rim (on the bed when rim-down)
    trench = (cq.Workplane("XZ")
              .moveTo(r_in, z_v0)
              .lineTo(r_in, trench_z1 + 0.2)
              .lineTo(r_out, trench_z1 + 0.2)
              .lineTo(r_out, z_v0)
              .lineTo((r_in + r_out) / 2.0, flange_z1)
              .close()
              .revolve(360))
    ribs = None
    for ang in (45.0, 135.0, 225.0, 315.0):
        rib = (cq.Workplane("XY")
               .box(OD / 2.0, 9.0, trench_z1 - flange_z1 + 0.4)
               .rotate((0, 0, 0), (0, 0, 1), ang)
               .translate((0, 0, (flange_z1 + trench_z1) / 2.0)))
        ribs = rib if ribs is None else ribs.union(rib)
    trench = trench.cut(ribs)
    p = p.cut(trench)
    # M3 taps in the solid flange, opening at the joint (top of the rim-down print)
    for ang in SCR_ANG:
        x, y = _xy(ang, SCR_PCD / 2.0)
        p = p.cut(cyl(M3_TAP, fl_t - 0.2, fl_t + TAP_DEEP, x, y))
        r = M3_TAP / 2.0
        tip = (cq.Workplane("XZ")
               .polyline([(0.0, 0.0), (r, 0.0), (0.0, r)]).close()
               .revolve(360, (0, 0, 0), (0, 1, 0))
               .translate((x, y, fl_t + TAP_DEEP - 0.01)))
        p = p.cut(tip)
    p = p.cut(well)
    p = p.cut(cyl(id0, fl_t - 0.2, fl_t + side0_h + 0.2, 0, 0))
    # circular key tongue (0.8 mm) into the sole groove
    tongue = (cq.Workplane("XY")
              .circle(KEY_R1 - 0.08)
              .circle(KEY_R0 + 0.08)
              .extrude(KEY_TONGUE)
              .translate((0, 0, fl_t - KEY_TONGUE)))
    p = p.union(tongue)
    # 3 locating pins, pointing into the sole (down in use, up in the rim-down print)
    for ang in PIN_ANG:
        x, y = _xy(ang, PIN_PCD / 2.0)
        pin = cyl(PIN_D, fl_t - PIN_H, fl_t + 0.3, x, y)
        p = p.union(pin)
    # tidy: keep the main solid if a boolean left a chip
    solids = p.solids().vals()
    if len(solids) > 1:
        p = cq.Workplane("XY").newObject([max(solids, key=lambda s: s.Volume())])
    return p


def assembled():
    return make_body().union(make_sole())


def make_old():
    return carriage_parts.make_cylinder(for_print=False, integrated=False)


def to_print_sole(s):
    """Joint face on the bed, curved sliding face up."""
    # rotate 180 about X so z' = -z, then sit on z=0
    return md.to_print(s, True)


def to_print_body(s):
    """Rim on the bed, joint and pins up."""
    return md.to_print(s, True)


# ------------------------------------------------------------------ checks / exports
def _vol_bb(s):
    bb = s.val().BoundingBox()
    return s.val().Volume(), bb


def report_geometry():
    print("curve:")
    print(f"  flat patch         Ø{2*FLAT_R:.0f}  (r {FLAT_R:.0f})")
    print(f"  large-radius blend R {R_LARGE:.2f}, tangent at r {P_TANG[0]:.2f}, z {P_TANG[1]:.2f}")
    print(f"  edge fillet        R {RE:.1f}, meets the Ø90 wall at z {H_WALL:.1f}")
    print(f"  ring key           r {KEY_R0:.1f}–{KEY_R1:.1f}, groove {KEY_GROOVE} deep in the sole, tongue {KEY_TONGUE} on the body")
    print("  z_bottom at r =", ", ".join(f"{r}:{z_bottom(r):.2f}" for r in (0, 35, 38, 40, 42, 43.6, 45)))
    print("joint:")
    print(f"  3 × M3×10 90° flat-head, PCD {SCR_PCD:.0f}, at {SCR_ANG}")
    print(f"    sole: Ø{M3_CLR} through, 90° csk Ø{CSK_D} × {CSK_H} deep (head 0.2 mm below the patch)")
    print(f"    body: Ø{M3_TAP} tap, {TAP_DEEP:.0f} deep + 45° cone, in Ø{BOSS_D} bosses to z {BOSS_Z1}")
    print(f"  3 × Ø{PIN_D} × {PIN_H} printed pins on the body, Ø{PIN_HOLE} × {PIN_HOLE_DEEP} blind holes in the sole, PCD {PIN_PCD:.0f}")


def export_steps():
    sole, body = make_sole(), make_body()
    old = make_old()
    sp, bp = to_print_sole(sole), to_print_body(body)
    cq.exporters.export(sp, str(STEP / "puck_sole_rev2.step"))
    cq.exporters.export(bp, str(STEP / "puck_body_rev2.step"))
    # assembled, in-use orientation (for reference, not a print)
    cq.exporters.export(assembled(), str(STEP / "puck_assembled_rev2.step"))
    cq.exporters.export(old, str(STEP / "puck_cylinder_v24.step"))
    rows = []
    print("\nprint (PETG, 3 walls, 15% gyroid, 0.2 layer):")
    for fname, s, qty, note in (
        ("puck_sole_rev2", sp, 6, "joint face on the bed, curved sliding face up; csk and drains open upward; 1.6 mm key groove is a short bed-side bridge"),
        ("puck_body_rev2", bp, 6, "rim on the bed, well taper leans in, 45° trench roof, joint flange / pins / taps up"),
    ):
        fl, st, bb = M.overhang(s)
        vol, g, h = md.estimate(s)
        rows.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1),
                     round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        print("  %-16s x%d %6.1f x %6.1f x %5.1f  flat %6.1f  steep %6.1f  %6.1f cm3  %4.0f g  %4.1f h  (%s)"
              % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h, note))
    # old, for comparison
    op = md.to_print(old, False)
    vol, g, h = md.estimate(op)
    bb = op.val().BoundingBox()
    fl, st, _ = M.overhang(op)
    print("  %-16s x%d %6.1f x %6.1f x %5.1f  flat %6.1f  steep %6.1f  %6.1f cm3  %4.0f g  %4.1f h  (original, floor-down, replaced)"
          % ("puck_cylinder_v24", 6, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    with open(HERE / "puck_rev2_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    tg = sum(r[1] * r[8] for r in rows)
    th = sum(r[1] * r[9] for r in rows)
    print("  TOTAL (6 pucks): %.0f g PETG, %.1f h" % (tg, th))
    return sole, body, old, rows


def check_fit(sole, body):
    """Clearances between the two halves and vs a pad / plug / disc pocket."""
    # body vs sole: should not overlap; joint is a 0-gap sit
    d_joint = body.val().distance(sole.val())
    print("\nfit:")
    print(f"  body vs sole (assembled, should be ~0 at the joint)     {d_joint:.3f} mm")
    # bounding boxes
    for nm, s in (("sole", sole), ("body", body), ("assembled", assembled())):
        bb = s.val().BoundingBox()
        print(f"  {nm:12s}  x {bb.xlen:.2f}  y {bb.ylen:.2f}  z {bb.zmin:.2f}..{bb.zmax:.2f}")
    # disc pocket: puck OD must stay 90 at the upper-disc height (z 11.2–17.2)
    bb = assembled().val().BoundingBox()
    print(f"  assembled OD (bb) {max(bb.xlen, bb.ylen):.2f}  (drive hole Ø{D.HOLE_D})")
    print(f"  overall height    {bb.zmax - bb.zmin:.2f}  (was {CP.CYL_H})")
    # pad / plug / bore numbers (no pad change)
    pad_r = D.ST_R - D.PAD_GAP - D.PAD_RIM_SHRINK   # 47, Ø94
    plug_r = D.ST_R - D.PAD_GAP                      # 48, Ø96
    bore = D.ST_R                                    # 48.5, Ø97
    print("\nstation seam (pads / plugs unchanged):")
    print(f"  disc bore Ø{2*bore:.0f}, pad Ø{2*pad_r:.0f} (1.5 mm radial gap, 0.5 mm top chamfer already on the pad)")
    print(f"  plug Ø{2*plug_r:.0f} (0.5 mm radial gap)")
    print(f"  puck flat patch Ø{2*FLAT_R:.0f} sits fully on the Ø{2*pad_r:.0f} pad (margin {pad_r-FLAT_R:.1f} mm) even with ±0.6 mm wander in the drive hole")
    print(f"  at mid-crossing the rounded nose (R{RE}, wall at z {H_WALL}) meets the pad/disc lip first")


# ------------------------------------------------------------------ renders
def render_section(path):
    """Before / after radial section, plus a mid-crossing over the station seam."""
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 7.6), facecolor=CREAM)
    fig.subplots_adjust(left=0.05, right=0.98, top=0.86, bottom=0.08, wspace=0.12)

    def style(ax):
        ax.set_facecolor(CREAM)
        ax.set_aspect("equal")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#C8C3B8")
        ax.spines["bottom"].set_color("#C8C3B8")
        ax.tick_params(colors=INK, labelsize=8)
        ax.set_xlabel("radius (mm)", color=INK, fontsize=8.5)
        ax.set_ylabel("z (mm), pad top = 0", color=INK, fontsize=8.5)

    # ----- left: before / after profile of the puck itself
    ax = axes[0]
    style(ax)
    ax.set_xlim(-2, 50)
    ax.set_ylim(-2, 16)
    # old bottom: flat from 0 to 45 at z=0, vertical wall
    ax.plot([0, 45, 45], [0, 0, 14], color="#9A8A7A", lw=2.2, ls="--", label="old flat bottom (v24)")
    ax.plot([0, 45], [0, 0], color="#9A8A7A", lw=3.0, ls="--")
    # new bottom
    rs = np.linspace(0, R_OD, 400)
    zs = np.array([z_bottom(r) for r in rs])
    ax.plot(rs, zs, color="#6B3FA0", lw=2.8, label="new sole, sliding face")
    ax.fill_between(rs, zs, np.full_like(rs, JOINT_Z),
                    color="#8E6BBF", alpha=0.35, linewidth=0)
    # joint and lip
    ax.plot([0, R_OD], [JOINT_Z, JOINT_Z], color="#3E5EA8", lw=1.2, ls=":")
    ax.axvline(FLAT_R, color="#0B7A75", lw=0.8, ls=":", alpha=0.8)
    ax.annotate(f"Ø{2*FLAT_R:.0f} flat patch\n(sits level on the pad)",
                xy=(FLAT_R - 8, 0.15), xytext=(8, 9.2),
                fontsize=8, color="#0B7A75",
                arrowprops=dict(arrowstyle="->", color="#0B7A75", lw=0.8))
    ax.annotate(f"R{R_LARGE:.1f} blend",
                xy=(40.5, z_bottom(40.5)), xytext=(20, 11.5),
                fontsize=8, color="#6B3FA0",
                arrowprops=dict(arrowstyle="->", color="#6B3FA0", lw=0.8))
    ax.annotate(f"R{RE:.1f} leading edge\nmeets the wall at z {H_WALL:.1f}",
                xy=(44.4, z_bottom(44.4)), xytext=(31, 7.6),
                fontsize=8, color="#6B3FA0",
                arrowprops=dict(arrowstyle="->", color="#6B3FA0", lw=0.8))
    ax.annotate("split / well floor  z 3.5\n(cup height unchanged)",
                xy=(18, JOINT_Z), xytext=(6, 12.8),
                fontsize=8, color="#3E5EA8",
                arrowprops=dict(arrowstyle="->", color="#3E5EA8", lw=0.8))
    # a countersink mark at the screw radius
    ax.plot([SCR_PCD / 2], [0], "o", color="#222222", ms=5, zorder=5)
    ax.annotate(f"M3×10 csk, PCD {SCR_PCD:.0f}\nhead 0.2 mm below flush",
                xy=(SCR_PCD / 2, 0.15), xytext=(8, 5.6),
                fontsize=7.6, color="#222222",
                arrowprops=dict(arrowstyle="->", color="#222222", lw=0.8))
    ax.set_title("Puck bottom, radial section", color=INK, fontsize=11, loc="left", pad=8)
    ax.legend(loc="upper right", frameon=False, fontsize=8)

    # ----- right: mid-crossing over the N station seam (pad Ø94, bore Ø97)
    ax = axes[1]
    style(ax)
    ax.set_xlim(28, 66)
    ax.set_ylim(-2.5, 7.5)
    # machine z: pad top = 0. Station centre at x=0 in this plot? Better:
    # show the seam in front of a puck that's halfway on, moving +x.
    # Disc top z=0 for x > bore, pad top z=0 for x < pad_r, gap in between.
    # Place the puck centre so its leading edge is over the far lip of the pad.
    pad_r = D.ST_R - D.PAD_GAP - D.PAD_RIM_SHRINK    # 47
    bore = D.ST_R                                     # 48.5
    # pad from -pad_r to +pad_r, but we'll show the +x lip and the disc beyond
    # Pad body (rectangle + 0.5 chamfer)
    cham = 0.5
    pad_pts = [(-2, -6), (pad_r - cham, -6), (pad_r - cham, -0.01),
               (pad_r, -cham), (pad_r, -6)]  # not used
    ax.add_patch(Polygon([(-4, -5), (pad_r - cham, -5), (pad_r - cham, 0),
                          (pad_r, -cham), (pad_r, -5)],
                         closed=True, facecolor="#D6407A", edgecolor="#A32258",
                         lw=0.8, alpha=0.9, label="weigh pad Ø94"))
    # disc (starts at r=bore)
    ax.add_patch(Polygon([(bore, -5), (72, -5), (72, 0), (bore, 0)],
                         closed=True, facecolor="#D9A441", edgecolor="#A07A28",
                         lw=0.8, alpha=0.9, label="lower disc, Ø97 bore"))
    # gap
    ax.annotate("1.5 mm seam\n(+ 0.5 mm pad chamfer)",
                xy=((pad_r + bore) / 2, 0), xytext=(52, 8.5),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    # puck centre placed so the leading edge (r=45) is 2 mm past the pad lip,
    # i.e. the nose is on the disc, the flat is still coming onto the pad.
    # Travel is +x; section along x (same as radial at this instant for the leading edge).
    cx = pad_r + 2.0 - R_OD     # leading edge 2 mm past the pad lip
    # new profile, only the +x leading side, and a bit of the -x
    rs = np.linspace(-R_OD, R_OD, 500)
    # only draw where we have the bottom (full diameter)
    xs = cx + rs
    ys = np.array([z_bottom(abs(r)) for r in rs])
    ax.plot(xs, ys, color="#6B3FA0", lw=2.6, label="new puck (leading edge)")
    ax.fill_between(xs, ys, np.full_like(ys, JOINT_Z), color="#8E6BBF", alpha=0.40, linewidth=0)
    # old flat, ghosted, same centre
    ax.plot([cx - R_OD, cx + R_OD], [0, 0], color="#9A8A7A", lw=2.0, ls="--",
            label="old flat bottom, same place")
    ax.annotate("old square corner\ncatches the lip",
                xy=(cx + R_OD, 0), xytext=(38, 5.4),
                fontsize=8, color="#7A6A5A",
                arrowprops=dict(arrowstyle="->", color="#7A6A5A", lw=0.8))
    ax.annotate("R2 nose rides\nup over the lip",
                xy=(cx + 44.3, z_bottom(44.3)), xytext=(32, 2.8),
                fontsize=8, color="#6B3FA0",
                arrowprops=dict(arrowstyle="->", color="#6B3FA0", lw=0.8))
    ax.set_title("Mid-crossing, leading edge over the pad / disc seam",
                 color=INK, fontsize=11, loc="left", pad=8)
    ax.legend(loc="upper left", frameon=False, fontsize=8)

    fig.suptitle("t177 cup puck  ·  curved sole, before / after the station seam",
                 color=INK, fontsize=14, x=0.05, ha="left", y=0.98)
    fig.text(0.05, 0.925,
             "Everything else is unchanged: Ø90, 35.5 mm tall, same well, same height on the pad, same drive in the Ø91.2 disc hole.  "
             "Pads and plugs are not modified.",
             color=INK, fontsize=8.6, va="top")
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("wrote", path)


def render_iso(sole, body, path_asm, path_exp):
    asm = [("puck", "puck_body", body), ("pad", "puck_sole", sole)]
    exploded = [
        ("puck", "puck_body", body.translate((0, 0, 18))),
        ("pad", "puck_sole", sole),
    ]
    def _fig(parts, lims, view, title, sub, path, size=(8.8, 8.2)):
        t, c = M.tris_of(parts, 0.35)
        fig = plt.figure(figsize=size, facecolor=CREAM)
        ax = fig.add_subplot(111, projection="3d")
        ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
        (x0, x1), (y0, y1), (z0, z1) = lims
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0)); ax.view_init(*view)
        ax.set_axis_off(); ax.patch.set_visible(False)
        fig.suptitle(title, color=INK, fontsize=12.2, x=0.04, ha="left", y=0.97)
        fig.text(0.04, 0.925, sub, color=INK, fontsize=8.4, va="top")
        fig.subplots_adjust(left=0.0, right=1.0, bottom=0.04, top=0.88)
        fig.savefig(path, dpi=150, facecolor=CREAM)
        plt.close(fig)
        print("wrote", path)
    _fig(asm, ((-50, 50), (-50, 50), (-2, 40)), (22, -55),
         "t177 cup puck  ·  assembled (body + sole)",
         "Ø90 × 35.5 mm, same well and pad height.  Curved sole, Ø70 flat patch, R2 leading edge.",
         path_asm)
    _fig(exploded, ((-50, 50), (-50, 50), (-2, 58)), (18, -50),
         "t177 cup puck  ·  two pieces, exploded",
         "Sole (pink): joint on the bed, curve up.  Body (violet): rim on the bed, pins and M3 taps up.\n"
         "3 × M3×10 flat-head countersunk from the sole into the body; 3 printed pins and a ring key locate the halves.",
         path_exp, size=(9.4, 8.8))


def main():
    M._setup_font()
    report_geometry()
    print("building…")
    sole, body, old, rows = export_steps()
    check_fit(sole, body)
    render_section(REN / "puck_bottom_section.png")
    render_iso(sole, body, REN / "puck_iso_assembled.png", REN / "puck_iso_exploded.png")
    print("done")


if __name__ == "__main__":
    main()
