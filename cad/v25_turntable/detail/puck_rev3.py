"""Cup puck rev3 (t234): chamfered two-piece puck + optional screw-on skid + TPU grip fingers.

Run: /workspace/cqenv/bin/python puck_rev3.py   (from cad/v25_turntable/detail)
Needs the repo (imports ../model.py, model_detail.py, v24 cparams) like puck_rev2.py.

Geometry (puck frame, z = 0 on the pad / lower-disc top, the bottom face):
  * Ø90 x 35.5, unchanged.  1/4" (6.35 mm) x 45 deg chamfer around the bottom outer edge:
    flat bottom Ø77.3, chamfer reaches Ø90 at z 6.35.
  * Split at z 3.5 (well floor, same as rev2): sole (flat plate, chamfer lower half) + body
    (well, chamfer upper half, taps, pins, 3 dovetail slots).  Seam is on the chamfer, 3.5 mm
    above the bottom face; the bottom face itself is one flat, seam-free, Ø77.3 disc.
  * 3 x M3x10 flat head (J) join sole to body; 3 more tapped holes (A) wait for the optional skid.
  * Skid = Ø80 x 3 mm add-on, R3 edge, held by 3 x M3x10 (A).  Fitted it raises the cup 3 mm.
  * TPU grip fingers: 3 strips, dovetail tail in 3 slots cut parallel to the well taper.
"""
from __future__ import annotations
import math, csv, sys
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, "/workspace/cocktail-machine/cad/v24_2020/carriage")
sys.path.insert(0, str(HERE))
import model as M
from model import cyl, CREAM, INK
import cparams as CP
import dparams_v25 as D
import model_detail as md

STEP, REN = md.STEP, md.REN
OUT = "rev3"

# ----------------------------------------------------------------------------- parameters (mm)
OD = CP.CYL_OD                    # 90, unchanged
R_OD = OD / 2.0
H = CP.CYL_H                      # 35.5, unchanged
JOINT_Z = CP.WELL_FLOOR_T         # 3.5 split plane = well floor = cup height on the pad (unchanged)
CH = 25.4 / 4.0                   # 6.35 chamfer leg, 45 deg
R_FLAT = R_OD - CH                # 38.65  -> flat bottom Ø77.3
R_CH_JOINT = R_FLAT + JOINT_Z     # 42.15  chamfer radius at the split plane
RELIEF_D = CP.CUP_BASE_OD - 1.0   # 49.8 (same 0.5 mm floor relief as rev2)
M3_CLR, M3_TAP = 3.4, 2.9
CSK_D = 6.9                        # M3 flat head (ISO 10642, dk 6.3 max): head ends 0.1 mm below the face
TAP_DEEP = 8.0
SCR_PCD = 66.0
J_ANG = (0.0, 120.0, 240.0)       # sole-to-body screws (always fitted)
A_ANG = (60.0, 180.0, 300.0)      # skid screws (holes always there, plugged by nothing)
PIN_ANG = (30.0, 150.0, 270.0)
F_ANG = (90.0, 210.0, 330.0)      # TPU finger slots
PIN_D, PIN_H, PIN_HOLE, PIN_HOLE_DEEP = 4.0, 2.0, 4.3, 2.3
# drains: centre Ø6 + 3 x Ø10 at r 15 (3-fold, so the skid fits in any of 3 positions)
DRAIN_C = CP.WELL_DRAIN
DRAIN_R, DRAIN_D, DRAIN_ANG = 15.0, 10.0, (30.0, 150.0, 270.0)
DRAIN_CH = 0.6

# well (identical to rev2 / v24)
SIDE0_H = 3.0
ID0 = CP.cup_od_at(SIDE0_H) + 2 * CP.CUP_CLEAR
ID1 = CP.cup_od_at(CP.WELL_DEPTH) + 2 * CP.CUP_CLEAR
R0, R1 = ID0 / 2.0, ID1 / 2.0
Z_TAPER0 = JOINT_Z + SIDE0_H      # 6.5
Z_TOP = H                         # 35.5
THETA = math.atan2(R1 - R0, Z_TOP - Z_TAPER0)
UR, UZ = math.sin(THETA), math.cos(THETA)     # slot axis, parallel to the well wall
NR, NZ = math.cos(THETA), -math.sin(THETA)    # outward normal of the well wall

# skid
SK_R, SK_T, SK_FIL = 40.0, 3.0, 3.0           # Ø80 x 3, R3 bottom edge -> flat patch Ø74
# dovetail slot / TPU finger
SL_D = 3.0                         # depth into the wall
SL_WN, SL_WB = 6.0, 9.0            # neck / back width
FIT = 0.0                          # TPU interference per side (0 = nominal; adjust in the slicer)
CROWN_SOFT, CROWN_FIRM = 0.8, 0.55 # proud of the well wall; the cup already has 0.4 clearance
STUB = 3.0                         # finger stands this far above the rim face (the handle)
RAMP = 6.0                         # lead-in at the top of the crown

def _xy(ang, r):
    a = math.radians(ang); return r * math.cos(a), r * math.sin(a)

# ----------------------------------------------------------------------------- geometry
def _revolve(pts):
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))

def _cone_hole(sec, x, y, d, z0, z1, ch, face_z, sign):
    """through hole Ø d from z0..z1 with a 45 deg chamfer cone of leg ch on the sliding face."""
    sec = sec.cut(cyl(d, z0, z1, x, y))
    cone = cq.Solid.makeCone(d / 2 + ch, d / 2 - 0.0, ch + 0.0, cq.Vector(x, y, face_z), cq.Vector(0, 0, sign))
    return sec.cut(cq.Workplane("XY").add(cone))

def _csk(sec, x, y, face_z, sign):
    h = (CSK_D / 2) / 1.0
    cone = cq.Solid.makeCone(CSK_D / 2.0, 0.05, CSK_D / 2.0, cq.Vector(x, y, face_z), cq.Vector(0, 0, sign))
    return sec.cut(cq.Workplane("XY").add(cone))

def make_sole():
    """Flat plate 3.5 mm, chamfered lower edge. Use frame: sliding face z=0, joint face z=3.5."""
    s = _revolve([(0, 0), (R_FLAT, 0), (R_CH_JOINT, JOINT_Z), (0, JOINT_Z)])
    # cup-floor relief (same 0.5 mm x Ø49.8 as rev2) in the joint face
    s = s.cut(cyl(RELIEF_D, JOINT_Z - CP.WELL_RELIEF, JOINT_Z + 0.1))
    # drains
    s = _cone_hole(s, 0, 0, DRAIN_C, -1, JOINT_Z + 1, DRAIN_CH, 0.0, 1)
    for a in DRAIN_ANG:
        x, y = _xy(a, DRAIN_R)
        s = _cone_hole(s, x, y, DRAIN_D, -1, JOINT_Z + 1, DRAIN_CH, 0.0, 1)
    # J: Ø3.4 clearance + 90 deg csk (head ends 0.2 below the face), always used
    for a in J_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        s = s.cut(cyl(M3_CLR, -1, JOINT_Z + 1, x, y))
        s = _csk(s, x, y, 0.0, 1)
    # A: Ø2.9 self-tap holes (they cut thread in the sole and continue into the body) + 0.6 mm lead-in chamfer
    for a in A_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        s = _cone_hole(s, x, y, M3_TAP, -1, JOINT_Z + 1, 0.6, 0.0, 1)
    # pin holes
    for a in PIN_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        s = s.cut(cyl(PIN_HOLE, JOINT_Z - PIN_HOLE_DEEP, JOINT_Z + 0.2, x, y))
    return s

def slot_plane(ang=0.0):
    """Plane at the start of the wall taper: local x = depth into the wall, y = lateral, normal = along the wall."""
    pl = cq.Plane(origin=(R0, 0, Z_TAPER0), xDir=(NR, 0, NZ), normal=(UR, 0, UZ))
    return pl

def make_slot_cutter(ang):
    pl = slot_plane()
    hw_n, hw_b = SL_WN / 2, SL_WB / 2
    pts = [(-1.2, -hw_n), (0.0, -hw_n), (SL_D, -hw_b), (SL_D, hw_b), (0.0, hw_n), (-1.2, hw_n)]
    L0, L1 = 4.5, 36.0
    c = cq.Workplane(pl).workplane(offset=-L0).polyline(pts).close().extrude(L0 + L1)
    return c.rotate((0, 0, 0), (0, 0, 1), ang)

def make_body():
    """Print rim-down. Use frame: joint face z=3.5, rim z=35.5."""
    p = _revolve([(0, JOINT_Z), (R_CH_JOINT, JOINT_Z), (R_OD, CH), (R_OD, H), (0, H)])
    # (chamfer top = z 6.35)
    well = _revolve([(0, JOINT_Z - 0.3), (R0, JOINT_Z - 0.3), (R0, Z_TAPER0),
                     (R1 + 0.2 * math.tan(THETA), H + 0.2), (0, H + 0.2)])
    p = p.cut(well)
    # 3 dovetail slots parallel to the well wall, open at the rim and at the sole
    for a in F_ANG:
        p = p.cut(make_slot_cutter(a))
    # taps: 6 x Ø2.9, 8 deep + cone (J and A)
    for a in J_ANG + A_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        p = p.cut(cyl(M3_TAP, JOINT_Z - 0.2, JOINT_Z + TAP_DEEP, x, y))
        r = M3_TAP / 2
        tip = cq.Workplane("XZ").polyline([(0, 0), (r, 0), (0, r)]).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((x, y, JOINT_Z + TAP_DEEP - 0.01))
        p = p.cut(tip)
    # pins
    for a in PIN_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        p = p.union(cyl(PIN_D, JOINT_Z - PIN_H, JOINT_Z + 0.3, x, y))
    solids = p.solids().vals()
    if len(solids) > 1:
        p = cq.Workplane("XY").newObject([max(solids, key=lambda s: s.Volume())])
    return p

def make_skid():
    """Use frame: joint (top) face z=0, sliding face z=-3."""
    r_p = SK_R - SK_FIL
    pts = [(0, 0), (SK_R, 0)]
    if SK_T > SK_FIL + 1e-6:
        pts.append((SK_R, -(SK_T - SK_FIL)))
    n = 24
    for i in range(1, n + 1):          # quarter round, centre (r_p, -(SK_T-SK_FIL)) -> bottom at r_p
        t = (math.pi / 2) * i / n
        pts.append((r_p + SK_FIL * math.cos(t), -(SK_T - SK_FIL) - SK_FIL * math.sin(t)))
    pts.append((0, -SK_T))
    s = _revolve(pts)
    s = _cone_hole(s, 0, 0, DRAIN_C, -SK_T - 1, 1, DRAIN_CH, -SK_T, 1)
    for a in DRAIN_ANG:
        x, y = _xy(a, DRAIN_R)
        s = _cone_hole(s, x, y, DRAIN_D, -SK_T - 1, 1, DRAIN_CH, -SK_T, 1)
    for a in A_ANG:
        x, y = _xy(a, SCR_PCD / 2)
        s = s.cut(cyl(M3_CLR, -SK_T - 1, 1, x, y))
        s = _csk(s, x, y, -SK_T, 1)
    return s

# ---- TPU finger, built in its own frame: x = along the wall, y = lateral, z = q (0 at the back, up toward the cup)
def finger_plane():
    # origin on the slot back, at the start of the taper
    o = (R0 + SL_D * NR, 0, Z_TAPER0 + SL_D * NZ)
    return cq.Plane(origin=o, xDir=(UR, 0, UZ), normal=(-NR, 0, -NZ))

def _hw(q):                                    # half width of the dovetail at height q above the back
    return SL_WB / 2 - (SL_WB - SL_WN) / 2 * q / SL_D + FIT

def make_finger(soft=True):
    crown = CROWN_SOFT if soft else CROWN_FIRM
    qn = SL_D                                  # neck / wall plane
    qt = qn + crown
    hwc = SL_WN / 2 - 0.1                      # crown half-width 2.9
    sag = crown
    pts = [(-_hw(0), 0.0), (_hw(0), 0.0), (_hw(qn), qn), (hwc, qn)]
    prof = cq.Workplane("YZ").moveTo(*pts[0]).lineTo(*pts[1]).lineTo(*pts[2]).lineTo(*pts[3]) \
        .threePointArc((0.0, qt), (-hwc, qn)).lineTo(-_hw(qn), qn).close()
    L = 40.0
    f = prof.extrude(L)                        # x 0..40 along the wall
    if soft:   # hollow arch tunnel under the crown
        v = cq.Workplane("YZ").moveTo(-1.8, 0.9).lineTo(1.8, 0.9).lineTo(1.8, 1.5) \
            .threePointArc((0.0, 2.85), (-1.8, 1.5)).close().extrude(L + 2).translate((-1, 0, 0))
        f = f.cut(v)
    # trim: bottom on the sole top face (z 3.5), top 3 mm proud of the rim (z 38.5) -- done in the puck frame
    pl = finger_plane()
    loc = cq.Location(pl)
    fp = f.val().moved(loc)
    box_ = cq.Workplane("XY").box(200, 200, (Z_TOP + STUB) - JOINT_Z, centered=(True, True, False)).translate((0, 0, JOINT_Z))
    fp = cq.Workplane("XY").add(fp).intersect(box_)
    back = fp.val().moved(loc.inverse)
    f = cq.Workplane("XY").add(back)
    # lead-in ramp: crown comes down to 0.4 mm proud over the top RAMP mm
    s_top = (Z_TOP + STUB - Z_TAPER0) / UZ - SL_D * NZ / UZ   # s where the front line (q=3) reaches the top cut
    q_end = qn + 0.4
    ramp = (cq.Workplane("XZ").polyline([(s_top - RAMP, qt + 0.3), (s_top + 3.0, qt + 0.3),
                                          (s_top + 3.0, qt - (qt - q_end) * (RAMP + 3.0) / RAMP), (s_top - RAMP, qt)]).close()
            .extrude(10, both=True))
    f = f.cut(ramp)
    return f

def to_use(f, ang):
    """finger (own frame) -> puck frame, at slot angle ang."""
    v = f.val().moved(cq.Location(finger_plane()))
    return cq.Workplane("XY").add(v).rotate((0, 0, 0), (0, 0, 1), ang)

def finger_print(f):
    bb = f.val().BoundingBox()
    return f.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))

# ----------------------------------------------------------------------------- assemblies / checks
def sole_use(): return make_sole()
def body_use(): return make_body()

def place_skid(s):  # skid in puck frame is the same frame (top face at z=0), already below the puck
    return s

def assembled(with_skid=False, fingers="soft"):
    parts = [make_body(), make_sole()]
    if fingers:
        f = make_finger(fingers == "soft")
        parts += [to_use(f, a) for a in F_ANG]
    if with_skid:
        parts.append(make_skid())
    return parts

def cup_envelope(z_floor=JOINT_Z):
    pts = [(0, z_floor)]
    for i in range(0, 46):
        h = i
        pts.append((CP.cup_od_at(h) / 2, z_floor + h))
    pts.append((0, z_floor + 45))
    return _revolve(pts)

def vol(w): return w.val().Volume()

def inter_vol(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0

def report():
    sole, body = make_sole(), make_body()
    print("chamfer: %.2f x 45 deg, flat Ø%.2f, chamfer top z %.2f, at split plane r %.2f" % (CH, 2 * R_FLAT, CH, R_CH_JOINT))
    print("well: R0 %.3f R1 %.3f taper %.2f deg" % (R0, R1, math.degrees(THETA)))
    bb = body.val().BoundingBox(); print("body bb z %.2f..%.2f xy %.2f" % (bb.zmin, bb.zmax, bb.xlen))
    print("body vs sole overlap  %.4f mm3" % inter_vol(body, sole))
    print("shells: body %d, sole %d" % (len(body.val().Shells()), len(sole.val().Shells())))
    skid = make_skid()
    print("skid vs sole overlap (should be 0, touching) %.4f" % inter_vol(skid, sole))
    print("skid vs body %.4f" % inter_vol(skid, body))
    cup = cup_envelope()
    print("cup vs body (should be 0) %.4f mm3" % inter_vol(cup, body))
    print("cup vs sole %.4f" % inter_vol(cup, sole))
    for nm, soft in (("soft", True), ("firm", False)):
        f = make_finger(soft)
        fu = [to_use(f, a) for a in F_ANG]
        print("finger %s: vol %.3f cm3, bb %s" % (nm, vol(f) / 1000, tuple(round(x, 2) for x in (f.val().BoundingBox().xlen, f.val().BoundingBox().ylen, f.val().BoundingBox().zlen))))
        print("   vs body (fit overlap) %.3f mm3, vs sole %.3f, vs cup (grip interference) %.2f mm3 each" % (
            inter_vol(fu[0], body), inter_vol(fu[0], sole), inter_vol(fu[0], cup)))
        # drains: vertical cylinders through every drain hole must see no finger
        blk = 0.0
        for x, y, d in [(0, 0, DRAIN_C)] + [(*_xy(a, DRAIN_R), DRAIN_D) for a in DRAIN_ANG]:
            blk += inter_vol(cyl(d, -4, 45, x, y), fu[0]) + inter_vol(cyl(d, -4, 45, x, y), fu[1]) + inter_vol(cyl(d, -4, 45, x, y), fu[2])
        print("   finger volume inside the drain-hole columns: %.4f mm3" % blk)
        zb = max(w.val().BoundingBox().zmax for w in fu); print("   finger top z %.2f (rim %.1f)" % (zb, H))
    asm = assembled(False, "soft")
    z0 = min(w.val().BoundingBox().zmin for w in asm); z1 = max(w.val().BoundingBox().zmax for w in asm[:2])
    print("puck height %.2f (was %.1f), OD %.2f" % (z1 - z0, H, max(asm[0].val().BoundingBox().xlen, asm[1].val().BoundingBox().xlen)))
    # wall thickness at the screws and slots
    print("wall between tap edge and well at z 9 (J/A r=33): %.2f mm" % (33 - M3_TAP / 2 - (R0 + (R1 - R0) * (9 - Z_TAPER0) / (Z_TOP - Z_TAPER0))))

# ----------------------------------------------------------------------------- print orientation + estimates
def est(s, tpu=False):
    if tpu:   # TPU 95A: slow flow, denser walls, 10 % infill, 1.21 g/cm3
        return md.estimate(s, flow=3.5, infill=0.10, shell_t=0.8, dens=1.21)
    return md.estimate(s)

def print_parts():
    sole, body, skid = make_sole(), make_body(), make_skid()
    fs, ff = make_finger(True), make_finger(False)
    return {
        "puck_sole_rev3": (md.to_print(sole, True), 6, False,
            "joint face on the bed, sliding face up (chamfer converges upward, csk / drains open up); 0.5 mm floor-relief is a short bed-side bridge"),
        "puck_body_rev3": (md.to_print(body, True), 6, False,
            "rim on the bed, well leans in (15.6 deg), joint face / pins / taps / slot ends up; chamfer converges upward"),
        "puck_skid_rev3": (md.to_print(skid, True), 6, False,
            "OPTIONAL. flat joint face on the bed, R3 sliding face up; csk + drains open up"),
        "tpu_finger_soft_rev3": (finger_print(fs), 18, True,
            "TPU 95A, back (dovetail) face on the bed, crown up; hollow arch tunnel is a 3.7 mm round roof"),
        "tpu_finger_firm_rev3": (finger_print(ff), 18, True,
            "TPU 95A, back face on the bed, solid low crown (alternative to soft)"),
    }

def export_all():
    rows = []
    pp = print_parts()
    print("\nprint estimates (PETG 3 walls/15% gyroid/0.2; TPU 95A 10%):")
    for name, (wp, qty, tpu, note) in pp.items():
        cq.exporters.export(wp, str(STEP / (name + ".step")))
        fl, st, bb = M.overhang(wp)
        vol, g, h = est(wp, tpu)
        rows.append((name, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1),
                     round(vol, 2), round(g, 1), round(h, 2), note))
        print("  %-22s x%-2d %6.1f x %6.1f x %5.1f  flat %7.1f  steep %6.1f  %6.2f cm3  %5.1f g  %4.2f h" % (name, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    # assemblies (reference, in-use orientation)
    base = assembled(False, "soft")
    full = assembled(True, "soft")
    cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound([w.val() for w in base])), str(STEP / "puck_assembled_rev3.step"))
    cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound([w.val() for w in full])), str(STEP / "puck_assembled_with_skid_rev3.step"))
    with open(HERE / "puck_rev3_print_estimates.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["part", "qty_for_6_pucks", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    return rows

# ----------------------------------------------------------------------------- renders (VTK offscreen, smooth shaded)
import vtk, io
from matplotlib.patches import Patch
COL = {"screw": "#2B2B2B", "cup": "#9ED3F0", "body": "#8E6BBF", "sole": "#1B8A8C", "skid": "#E08A1E", "tpu": "#F2C230", "pad": "#D6407A", "disc": "#B9B4A8"}
LAB = {"screw": "M3×10 flat heads", "cup": "Norme 9 oz cup (ghost)", "body": "puck body (PETG)", "sole": "puck sole (PETG)", "skid": "optional skid (PETG)", "tpu": "TPU grip fingers",
       "pad": "weigh pad Ø94", "disc": "lower disc"}
PAD_STEP = Path("/workspace/cup-puck-rev3-work/weigh-pad-rev3/weigh_pad.step")

def pad_use():
    p = cq.importers.importStep(str(PAD_STEP)).rotate((0, 0, 0), (1, 0, 0), 180)
    return p.translate((0, 0, -p.val().BoundingBox().zmax))      # cap face at z = 0, body hangs below

def disc_use():
    return cyl(150, -8, 0).cut(cyl(2 * D.ST_R, -9, 1))

def _poly(wp, tol=0.08, ang=0.15):
    verts, faces = wp.val().tessellate(tol, ang)
    pts = vtk.vtkPoints()
    for v in verts:
        pts.InsertNextPoint(v.x, v.y, v.z)
    cells = vtk.vtkCellArray()
    for t in faces:
        cells.InsertNextCell(3); [cells.InsertCellPoint(int(i)) for i in t]
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    nf = vtk.vtkPolyDataNormals(); nf.SetInputData(pd); nf.SetFeatureAngle(35); nf.SplittingOn(); nf.Update()
    return nf.GetOutput()

def vrender(parts, cam_pos, focal, up=(0, 0, 1), size=(1500, 1100), ortho_scale=None, view_angle=24, bg=CREAM, below=False):
    from matplotlib import colors as mc
    ren = vtk.vtkRenderer()
    ren.SetBackground(*mc.to_rgb(bg))
    for kind, wp in parts:
        m = vtk.vtkPolyDataMapper(); m.SetInputData(_poly(wp))
        act = vtk.vtkActor(); act.SetMapper(m)
        pr = act.GetProperty(); pr.SetColor(*mc.to_rgb(COL[kind])); pr.SetAmbient(0.25); pr.SetDiffuse(0.75)
        pr.SetSpecular(0.18); pr.SetSpecularPower(30)
        if kind == "cup":
            pr.SetOpacity(0.22)
        ren.AddActor(act)
    ren.RemoveAllLights()
    sg = -1 if below else 1
    for pos, inten in (((1, -1.2, 1.6 * sg), 0.85), ((-1.5, -0.4, 0.8 * sg), 0.45), ((0.3, 1.5, 0.7 * sg), 0.35)):
        l = vtk.vtkLight(); l.SetLightTypeToSceneLight(); l.SetPosition(*pos); l.SetFocalPoint(0, 0, 0); l.SetIntensity(inten)
        ren.AddLight(l)
    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*up)
    if ortho_scale:
        cam.ParallelProjectionOn(); cam.SetParallelScale(ortho_scale)
    else:
        cam.SetViewAngle(view_angle)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetMultiSamples(8); rw.SetSize(*size); rw.AddRenderer(ren)
    ren.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetWriteToMemory(1); wr.SetInputConnection(w.GetOutputPort()); wr.Write()
    img = plt.imread(io.BytesIO(bytes(memoryview(wr.GetResult()))), format="png")
    return img

def compose(imgs, title, sub, path, kinds, figsize=(10.4, 7.6), ncols=1, captions=None):
    n = len(imgs); nrows = (n + ncols - 1) // ncols
    fig = plt.figure(figsize=figsize, facecolor=CREAM)
    for i, im in enumerate(imgs):
        ax = fig.add_subplot(nrows, ncols, i + 1); ax.imshow(im); ax.axis("off")
        if captions:
            ax.text(0.02, 0.97, captions[i], transform=ax.transAxes, color=INK, fontsize=10, va="top")
    fig.suptitle(title, color=INK, fontsize=13.2, x=0.03, ha="left", y=0.985)
    fig.text(0.03, 0.935, sub, color=INK, fontsize=8.7, va="top", linespacing=1.4)
    fig.legend(handles=[Patch(facecolor=COL[k], label=LAB[k]) for k in kinds], loc="lower left", frameon=False, fontsize=8.5, ncol=len(kinds), labelcolor=INK)
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.06, top=0.86 if sub.count("\n") else 0.88, hspace=0.02, wspace=0.02)
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig)
    print("wrote", path)

def m3_flat(x, y, z_head_top, L=10.0):
    pts = [(0, z_head_top), (3.15, z_head_top), (3.15, z_head_top + 0.2), (1.5, z_head_top + 1.85), (1.5, z_head_top + L), (0, z_head_top + L)]
    return _revolve(pts).translate((x, y, 0))

def screws(skid_fitted, lift=0.0):
    out = []
    for a in J_ANG:
        x, y = _xy(a, SCR_PCD / 2); out.append(m3_flat(x, y, 0.1 + lift))
    if skid_fitted:
        for a in A_ANG:
            x, y = _xy(a, SCR_PCD / 2); out.append(m3_flat(x, y, 0.1))   # skid bottom is at z=0 (puck lifted by lift)
    return out

def _fingers(soft=True):
    f = make_finger(soft)
    return [to_use(f, a) for a in F_ANG]

def render_exploded(path):
    body, sole, skid = make_body(), make_sole(), make_skid()
    parts = [("skid", skid.translate((0, 0, -22))), ("sole", sole.translate((0, 0, -9))), ("body", body.translate((0, 0, 10)))]
    for a, fu in zip(F_ANG, _fingers(True)):
        parts.append(("tpu", fu.translate((UR * 34 * math.cos(math.radians(a)), UR * 34 * math.sin(math.radians(a)), UZ * 34 + 10))))
    im = vrender(parts, (170, -215, 170), (0, 0, 30), size=(1500, 1500), view_angle=30)
    compose([im], "Cup puck rev3  ·  exploded",
            "Bottom to top: optional skid (3 × M3×10 up into the sole and body), sole, body, then 3 TPU grip fingers that slide down the dovetail slots from the rim.\n"
            "A 6.35 mm (1/4\") × 45° chamfer runs around the bottom edge. The seam is on the chamfer; the flat Ø77.3 bottom face is one piece.",
            path, ["skid", "sole", "body", "tpu"], figsize=(9.2, 9.6))

def render_bottom(path):
    sole, body, skid = make_sole(), make_body(), make_skid()
    base = [("body", body), ("sole", sole)] + [("tpu", w) for w in _fingers(True)]
    fit = [("body", body.translate((0, 0, SK_T))), ("sole", sole.translate((0, 0, SK_T))), ("skid", skid.translate((0, 0, SK_T)))] + \
          [("tpu", w.translate((0, 0, SK_T))) for w in _fingers(True)]
    scr1 = [("screw", w) for w in screws(False)]
    scr2 = [("screw", w) for w in screws(True, SK_T)]
    i1 = vrender(base + scr1, (0, -150, -120), (0, 0, 14), size=(1100, 1000), view_angle=26, below=True)
    i2 = vrender(fit + scr2, (0, -150, -115), (0, 0, 16), size=(1100, 1000), view_angle=26, below=True)
    compose([i1, i2], "Cup puck rev3  ·  from underneath",
            "Left: as printed. Flat Ø77.3 bottom, 1/4\" chamfer, 3 countersunk M3 heads (J) and 3 open Ø2.9 self-tap holes (A) with a lead-in chamfer, 4 drains.\n"
            "Right: optional skid fitted with 3 × M3×10 into the A holes; its R3 edge is the lead-in. Cup sits 3 mm higher.",
            path, ["body", "sole", "skid", "tpu"], figsize=(11.6, 6.4), ncols=2, captions=["as printed", "with the optional skid"])

def render_assembled(path):
    pad, disc = pad_use(), disc_use()
    parts = [("pad", pad), ("disc", disc), ("body", make_body()), ("sole", make_sole())] + [("tpu", w) for w in _fingers(True)]
    im = vrender(parts, (130, -170, 55), (0, 0, 10), size=(1500, 1000), view_angle=24)
    compose([im], "Cup puck rev3  ·  on the weigh pad, as printed (no skid)",
            "Ø90 × 35.5 mm. The 1/4\" chamfer (teal and violet) rides above the 1.5 mm pad-to-bore seam; the flat Ø77.3 bottom sits on the Ø94 pad. TPU fingers stand 3 mm above the rim as handles.",
            path, ["body", "sole", "tpu", "pad", "disc"], figsize=(10.4, 7.2))

def _section_parts(psi, lift=SK_T, cup=True):
    """everything rotated by psi about z, then the x > 0 half cut away (camera looks from +x)."""
    pad, disc = pad_use(), disc_use()
    cutter = cq.Workplane("XY").box(130, 150, 150, centered=(False, True, True)).translate((0, 0, 20))
    items = [("pad", pad), ("disc", disc), ("skid", make_skid().translate((0, 0, lift))),
             ("sole", make_sole().translate((0, 0, lift))), ("body", make_body().translate((0, 0, lift)))]
    items += [("tpu", w.translate((0, 0, lift))) for w in _fingers(True)]
    items += [("screw", w) for w in screws(True, lift)]
    if cup:
        items.append(("cup", cup_envelope(JOINT_Z + lift)))
    out = []
    for k, w in items:
        w = w.rotate((0, 0, 0), (0, 0, 1), psi)
        c = w.cut(cutter)
        if c.vals() and c.val().Volume() > 1e-3:
            out.append((k, c))
    return out

def render_section(path_iso, path_finger, path_screws):
    kinds = ["skid", "sole", "body", "tpu", "screw", "cup", "pad", "disc"]
    p0 = _section_parts(0.0)
    i1 = vrender(p0, (170, -150, 110), (0, 0, 16), size=(1500, 1100), view_angle=20)
    compose([i1], "Cup puck rev3  ·  section through puck + TPU finger + optional skid, on the pad",
            "Cut plane through one finger slot. With the skid fitted the whole puck, cup and fingers sit 3.0 mm higher; the chamfer stays clear of the pad.",
            path_iso, kinds, figsize=(10.4, 7.8))
    i2 = vrender(p0, (300, 0, 24), (0, 0, 24), size=(1600, 1000), ortho_scale=46)
    compose([i2], "Cup puck rev3  ·  straight-on section through a TPU finger (right), skid fitted",
            "TPU finger (yellow) in its dovetail slot, crown 0.8 mm proud of the well wall and 0.4 mm into the cup (ghost). Skid (orange) under the sole (teal) and body (violet); pad and disc below z 0.",
            path_finger, kinds, figsize=(10.4, 7.2))
    p1 = _section_parts(30.0)
    i3 = vrender(p1, (300, 0, 12), (0, 0, 12), size=(1600, 800), ortho_scale=34)
    compose([i3], "Cup puck rev3  ·  section through the screws, skid fitted",
            "Right: skid screw (A), M3×10 through the skid (R3 edge, countersunk) and the sole, self-tapping 7.1 mm into sole + body. Left: sole-to-body screw (J), M3×10, tapping into the body.",
            path_screws, kinds, figsize=(10.4, 6.6))

def render_crossing(path):
    """2D: leading edge crossing the Ø94 pad / Ø97 bore seam, rev2 curve vs rev3 chamfer vs rev3 + skid."""
    fig, ax = plt.subplots(figsize=(11.4, 5.6), facecolor=CREAM)
    ax.set_facecolor(CREAM); ax.set_aspect("equal")
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    pad_r, bore = D.ST_R - D.PAD_GAP - D.PAD_RIM_SHRINK, D.ST_R           # 47, 48.5
    ax.add_patch(MPoly([(30, -4), (pad_r - 0.5, -4), (pad_r - 0.5, 0), (pad_r, -0.5), (pad_r, -4)], closed=True, fc="#D6407A", ec="#A32258", lw=0.8))
    ax.add_patch(MPoly([(bore, -4), (60, -4), (60, 0), (bore, 0)], closed=True, fc="#B9B4A8", ec="#8A857A", lw=0.8))
    ax.text(35, -2.2, "Ø94 pad (0.5 mm top chamfer)", fontsize=8, color="#fff")
    ax.annotate("1.5 mm seam", xy=((pad_r + bore) / 2, -0.2), xytext=(49.5, 4.4), fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    cx = pad_r + 1.0 - R_OD          # leading edge of the puck wall 1 mm past the pad lip (puck centre x)
    # rev3 chamfer profile (leading side), z up from the pad
    xs = [cx + R_FLAT - 12, cx + R_FLAT, cx + R_OD, cx + R_OD]
    zs = [0, 0, CH, CH + 6]
    ax.plot(xs, zs, color="#6B3FA0", lw=2.8, label="rev3: 1/4\" × 45° chamfer (flat to r 38.65)")
    ax.fill_between(xs, zs, [CH + 6] * 4, color="#8E6BBF", alpha=0.25, lw=0)
    # rev3 + skid: lifted 3 mm, skid R3 edge
    cx2 = cx - 0.0
    th = np.linspace(0, math.pi / 2, 40)
    xr = [cx2 + SK_R - SK_FIL + SK_FIL * math.sin(t) for t in th]
    zr = [SK_FIL - SK_FIL * math.cos(t) for t in th]
    ax.plot([cx2 + SK_R - SK_FIL - 12, cx2 + SK_R - SK_FIL] + xr[1:] + [cx2 + SK_R], [0, 0] + zr[1:] + [SK_FIL], color="#E08A1E", lw=2.8, label="rev3 + skid: R3 edge, puck 3 mm higher")
    ax.plot([cx2 + SK_R - 12 + 0, cx2 + SK_R], [SK_FIL, SK_FIL], color="#E08A1E", lw=1.0, ls=":")
    # rev2 curve (Dec 6) for reference: z_bottom from the old sole
    import puck_rev2 as P2
    rs = np.linspace(-12 + P2.R_OD, P2.R_OD, 200)
    ax.plot(cx + rs, [P2.z_bottom(r) for r in rs], color="#9A8A7A", lw=2.0, ls="--", label="rev2 (Dec 6): Ø70 flat, R66 blend, R2 edge")
    ax.plot([cx + R_OD - 12, cx + R_OD], [0, 0], color="#555", lw=1.0, ls=":")
    ax.set_xlim(34, 62); ax.set_ylim(-4.5, 11)
    ax.set_xlabel("radius from the station centre (mm), travel is outward", color=INK, fontsize=8.5)
    ax.set_ylabel("z above the pad top (mm)", color=INK, fontsize=8.5)
    ax.tick_params(colors=INK, labelsize=8)
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ax.annotate("chamfer meets the Ø90 wall at z 6.35;\nthe Ø91.2 disc hole starts at z 11.2", xy=(cx + R_OD, CH + 0.1), xytext=(52.5, 7.2), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    fig.suptitle("Leading edge crossing the weigh-pad seam: rev2 curve vs rev3 chamfer vs rev3 + skid", color=INK, fontsize=12.5, x=0.04, ha="left", y=0.97)
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig); print("wrote", path)

def render_fingers(path):
    fs, ff = finger_print(make_finger(True)), finger_print(make_finger(False))
    parts = [("tpu", fs.translate((0, 9, 0))), ("tpu", ff.translate((0, -9, 0)))]
    im = vrender(parts, (-70, -60, 55), (0, 0, 2), size=(1500, 900), view_angle=22)
    # end-on section of each (cut at mid length) to show the arch tunnel
    def mid(w):
        bb = w.val().BoundingBox()
        return w.cut(cq.Workplane("XY").box(100, 100, 100, centered=(False, True, True)).translate(((bb.xmin + bb.xmax) / 2, 0, 0)))
    parts2 = [("tpu", mid(fs).translate((0, 6, 0))), ("tpu", mid(ff).translate((0, -6, 0)))]
    im2 = vrender(parts2, (-60, 0, 6), (0, 0, 2), size=(1500, 700), ortho_scale=14.0)
    compose([im, im2], "TPU grip fingers  ·  soft (hollow arch crown) and firm (solid low crown)",
            "34 mm long, 9 mm wide dovetail tail, 3 mm deep, printed back-down. Soft: 0.8 mm crown over a hollow arch.\n"
            "Firm: 0.55 mm solid crown. The top 6 mm ramps down as a cup lead-in. Bottom row: end-on sections (soft left, firm right).",
            path, ["tpu"], figsize=(9.8, 9.2), captions=["", ""])

if __name__ == "__main__":
    M._setup_font()
    report()
    export_all()
    render_exploded(REN / "puck3_iso_exploded.png")
    render_assembled(REN / "puck3_iso_assembled.png")
    render_bottom(REN / "puck3_bottom_views.png")
    render_section(REN / "puck3_section_iso.png", REN / "puck3_section_finger.png", REN / "puck3_section_screws.png")
    render_crossing(REN / "puck3_seam_crossing.png")
    render_fingers(REN / "puck3_tpu_fingers.png")
