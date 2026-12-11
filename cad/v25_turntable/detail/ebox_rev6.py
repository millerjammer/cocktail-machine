"""Electronics box rev6: rev5 + (1) 2020 cross member directly under the lower tray, (2) short SIDE tabs instead of the long end ears,
(3) U-shaped cable notches in the lower's walls (closed by the upper's wall once installed), (4) ribs.  Lid / upper / hinge / latch unchanged.
Machine frame arms (printed) carry the cross member out from the uprights' rear faces.
Run:  python ebox_rev6.py   (writes run_rev6.log, STEPs, CSV, pickle)"""
import math, csv, sys, pickle
from pathlib import Path
import numpy as np
import cadquery as cq
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import ebox_rev5 as R5
import ebox_rev4 as E
import model_detail as md
M = md.M
box, cyl = md.box, md.cyl
STEP = md.STEP
EX, W, Z_BOT, Z_FLOOR, Y_FRONT, Y_BACK, BACK_T = R5.EX, R5.W, R5.Z_BOT, R5.Z_FLOOR, R5.Y_FRONT, R5.Y_BACK, R5.BACK_T
ZS, LAP_H, LAP_T, LAP_CL = R5.ZS, R5.LAP_H, R5.LAP_T, R5.LAP_CL
J_BACK_X, J_BACK_Y, J_SIDE_X, J_SIDE_Y = R5.J_BACK_X, R5.J_BACK_Y, R5.J_SIDE_X, R5.J_SIDE_Y
to_machine = E.to_machine
YM = E.Y_MAP                                    # machine y = 650 - local y

# ---- cross member (machine coords): directly under the lower floor, behind the 1" hole row (holes occupy machine y 399.3..424.7)
CM = (-150.0, 150.0, 379.0, 399.0, 20.0, 40.0)
CM_YC = 0.5 * (CM[2] + CM[3])                   # 389 -> local y 261
TAB_Y = YM - CM_YC                              # 261
TAB_X0, TAB_X1, TAB_HX = EX - 0.1, 144.9, 141.5   # tab x 138..144.9 (lower stays <= 289.8 mm wide for the K1 Max), M3 hole at x 141.5
TAB_T = 6.0
TAB_Y0, TAB_Y1 = TAB_Y - 10.0, Y_BACK           # local y 251..270 (stays within the back-plate line)

# ---- U notches (local coords). ('x',+1/-1,y,width) side walls, ('y',x,width) back plate.  Round bottom, open at the split plane.
NOTCH_BOTTOM = 10.0                              # z of the lowest point (floor top is z 4)
NOTCHES = [("N1", "x", -1, 176.0, 16.0), ("N2", "x", 1, 176.0, 16.0),
           ("N3", "x", -1, 240.0, 16.0), ("N4", "x", 1, 240.0, 16.0),
           ("N5", "y", -100.0, None, 20.0), ("N6", "y", 55.0, None, 20.0)]

# ---- ribs
RIB_T, RIB_H = 3.0, 10.0
CROSS_RIB_Y = 214.0                              # between the side pillars (y 200) and the 1" holes (y 225..251)
BACK_GUSSET_X = (-70.0, 20.0, 90.0)

# ---- zip ties: rev5 list + two floor pairs inside the back notches
TIES = [dict(t) for t in R5.TIES]
_n = len([t for t in TIES if t["piece"] == "lower"])
for x, nm in ((-100.0, "N5"), (55.0, "N6")):
    _n += 1
    TIES.append(dict(id="L%d" % _n, piece="lower", plane="z", c=(x, 254.0), pair=6.0, note="floor, inside back notch %s (pump / harness leads)" % nm))
# keep lower ties first, upper after
TIES = [t for t in TIES if t["piece"] == "lower"] + [t for t in TIES if t["piece"] == "upper"]
R5.TIES[:] = TIES                                # tie_cutters of rev5 reads the dict itself, nothing else needed


def notch_cutter(n):
    nid, kind = n[0], n[1]
    zc = NOTCH_BOTTOM + n[4] / 2.0               # circle centre
    r = n[4] / 2.0
    ztop = ZS + 1.0
    if kind == "x":
        sx, yc = n[2], n[3]
        x0, x1 = sorted((sx * (EX - W - 0.3), sx * (EX + 0.3)))
        c = box(x0, x1, yc - r, yc + r, zc, ztop).union(md.hcyl_x(n[4], x0, x1, yc, zc))
        return c
    xc = n[2]
    y0, y1 = Y_BACK - BACK_T - 0.3, Y_BACK + 0.3
    return box(xc - r, xc + r, y0, y1, zc, ztop).union(md.hcyl_y(n[4], y0, y1, xc, zc))


def lap_breaks():
    """y/x intervals where the tongue is removed around each notch (notch width + 2 mm each side)"""
    side = {-1: [], 1: []}; back = []
    for n in NOTCHES:
        w = n[4]
        if n[1] == "x":
            side[n[2]].append((n[3] - w / 2 - 2.0, n[3] + w / 2 + 2.0))
        else:
            back.append((n[2] - w / 2 - 2.0, n[2] + w / 2 + 2.0))
    return side, back


def _segments(lo, hi, gaps):
    out, cur = [], lo
    for a, b in sorted(gaps):
        if a > cur:
            out.append((cur, a))
        cur = max(cur, b)
    if cur < hi:
        out.append((cur, hi))
    return out


def lower_piece6():
    p = R5.fixed_box5().intersect(box(-EX - 5, EX + 5, 140.0, 280.0, -10.0, ZS))
    side, back = lap_breaks()
    # lap tongue: outer half on the side walls (broken at the notches), inner half on the back plate between the pillars (broken at the notches)
    for sx in (-1, 1):
        for a, b in _segments(Y_FRONT, Y_BACK, side[sx]):
            xa, xb = sorted((sx * (EX - LAP_T), sx * EX))
            p = p.union(box(xa, xb, a, b, ZS - 0.1, ZS + LAP_H))
    YB0 = Y_BACK - BACK_T
    pil_gaps = [(x - 6.3, x + 6.3) for x in J_BACK_X]
    for a, b in _segments(-(EX - LAP_T), EX - LAP_T, pil_gaps + back):
        p = p.union(box(a, b, YB0, YB0 + LAP_T, ZS - 0.1, ZS + LAP_H))
    # joint pillars (unchanged from rev5)
    pil = []
    for x in J_BACK_X:
        p = p.union(box(x - 6, x + 6, J_BACK_Y - 6, Y_BACK - BACK_T + 0.1, Z_FLOOR - 0.1, ZS)); pil.append((x, J_BACK_Y))
    for sx in (-1, 1):
        xa, xb = sorted((sx * (J_SIDE_X - 6), sx * (EX - W + 0.1)))
        p = p.union(box(xa, xb, J_SIDE_Y - 6, J_SIDE_Y + 6, Z_FLOOR - 0.1, ZS)); pil.append((sx * J_SIDE_X, J_SIDE_Y))
    # ribs: cross rib on the floor + floor-to-back-plate gussets (45 deg, rise on the floor: no overhang)
    p = p.union(box(-(EX - W) + 0.1, (EX - W) - 0.1, CROSS_RIB_Y - RIB_T / 2, CROSS_RIB_Y + RIB_T / 2, Z_FLOOR - 0.1, Z_FLOOR + RIB_H))
    for gx in BACK_GUSSET_X:
        g = cq.Workplane("YZ").polyline([(YB0 + 0.1, Z_FLOOR - 0.1), (YB0 - 14.0, Z_FLOOR - 0.1), (YB0 + 0.1, Z_FLOOR + 14.0)]).close().extrude(RIB_T).translate((gx - RIB_T / 2, 0, 0))
        p = p.union(g)
    # side tabs: flat, 6 mm, landing on the cross member top (z = Z_BOT .. Z_BOT+6), M5 5.5 hole on the member's slot line, 2 gussets each
    for sx in (-1, 1):
        xa, xb = sorted((sx * TAB_X0, sx * TAB_X1))
        p = p.union(box(xa, xb, TAB_Y0, TAB_Y1, Z_BOT, Z_BOT + TAB_T))
        for gy in (TAB_Y0 + 1.5, TAB_Y1 - 1.5 - RIB_T):
            tri = [(TAB_X0 - 0.1, Z_BOT + TAB_T - 0.1), (TAB_X0 - 0.1, Z_BOT + TAB_T + 7.0), (TAB_X1, Z_BOT + TAB_T - 0.1)]
            tri = [(sx * a, b) for a, b in tri]
            g = cq.Workplane("XZ").polyline(tri).close().extrude(-RIB_T).translate((0, gy, 0))
            p = p.union(g)
        p = p.cut(cyl(3.4, Z_BOT - 1, Z_BOT + TAB_T + 1, sx * TAB_HX, TAB_Y))
    # joint holes
    for x, y in pil:
        p = p.cut(cyl(4.5, Z_BOT - 1, ZS + 1, x, y)).cut(cyl(8.4, Z_BOT - 1, Z_BOT + 2.4, x, y))
    # U notches
    for n in NOTCHES:
        p = p.cut(notch_cutter(n))
    for t in TIES:
        if t["piece"] == "lower" and t["id"] not in ("L1", "L2", "L3", "L4"):
            for c in R5.tie_cutters(t):
                p = p.cut(c)
    return p


# ---------------------------------------------------------------- frame arms (printed), machine coordinates, +x side; mirrored for -x
ARM_X0, ARM_X1 = 120.0, 170.0
ARM_Y0, ARM_Y1 = 310.0, 399.0
ARM_Z0, ARM_Z1 = 12.0, 20.0
FL_T, FL_ZTOP = 8.0, 60.0
FL_HOLE_Z = (28.0, 50.0)                         # M5 clearance, x = 160 (upright rear slot)
PL_HOLE_X = (132.0, 144.0)                       # M5 clearance into T-nuts in the cross member's bottom slot, y = CM_YC


def frame_arm(sx=1):
    p = box(ARM_X0, ARM_X1, ARM_Y0, ARM_Y1, ARM_Z0, ARM_Z1).union(box(ARM_X0, ARM_X1, ARM_Y0, ARM_Y0 + FL_T, ARM_Z0, FL_ZTOP))
    yf = ARM_Y0 + FL_T
    tri = [(yf - 0.1, ARM_Z1 - 0.1), (yf - 0.1, FL_ZTOP - 4.0), (yf + 36.0, ARM_Z1 - 0.1)]
    g = cq.Workplane("YZ").polyline(tri).close().extrude(28.0).translate((ARM_X0, 0, 0))     # gusset only on the x 120..148 side: bolt heads at x 160 stay open
    p = p.union(g)
    for hz in FL_HOLE_Z:
        p = p.cut(md.hcyl_y(5.5, ARM_Y0 - 1, ARM_Y0 + FL_T + 1, 160.0, hz))
    for hx in PL_HOLE_X:
        p = p.cut(cyl(5.5, ARM_Z0 - 1, ARM_Z1 + 1, hx, CM_YC))
    if sx < 0:
        p = p.mirror("YZ")
    return p


def cross_member():
    return box(*CM[:2], *CM[2:4], *CM[4:])


def screws_visual_local():
    return R5.screws_visual()


def machine_screws():
    out = []
    for sx in (-1, 1):
        x = sx * (-TAB_HX)                      # lower is mirrored to machine
        out.append(("screw", "tab_m3x10_%+d" % sx, cyl(3.0, 46.0 - 10.0, 46.0, x, CM_YC).union(cyl(5.7, 46.0, 48.0, x, CM_YC))))
        for hx in PL_HOLE_X:
            out.append(("screw", "arm_plate_m5x16_%+d_%d" % (sx, hx), cyl(5.0, ARM_Z0 + 2.0 - 0.0, ARM_Z1 + 8.0, sx * hx, CM_YC).union(cyl(9.5, ARM_Z0 - 3.0, ARM_Z0, sx * hx, CM_YC))))
        for hz in FL_HOLE_Z:
            out.append(("screw", "arm_flange_m5x16_%+d_%d" % (sx, hz), md.hcyl_y(5.0, ARM_Y0 + FL_T - 8.0, ARM_Y0 + FL_T + 8.0, sx * 160.0, hz).union(md.hcyl_y(9.5, ARM_Y0 + FL_T, ARM_Y0 + FL_T + 3.0, sx * 160.0, hz))))
    return out


def assemble_machine(lo, up, lid_open=0.0):
    parts = [("ebox", "ebox_lower", to_machine(lo)), ("ebox", "ebox_upper", to_machine(up)), ("ebox", "psu_cover", to_machine(E.psu_cover()))]
    parts += [(k, n, to_machine(s)) for k, n, s in E.vis_fixed()]
    lid = E.lid()
    lp = [("ebox_lid", "ebox_lid", lid)] + [(k, n, s) for k, n, s in R5.latches()]
    if lid_open:
        lp = [(k, n, E.rot_lid(s, lid_open)) for k, n, s in lp]
    parts += [(k, n, to_machine(s)) for k, n, s in lp]
    parts.append(("bracket", "cross_member_2020x300", cross_member()))
    parts.append(("arm", "frame_arm_+1", frame_arm(1)))
    parts.append(("arm", "frame_arm_-1", frame_arm(-1)))
    parts += [("screw", "joint_m4x35_%d" % i, to_machine(s)) for i, (k, n, s) in enumerate(R5.screws_visual())]
    parts += machine_screws()
    return parts


def main():
    log = open(HERE / "run_rev6.log", "w")
    def pr(*a):
        s = " ".join(str(x) for x in a); print(s); log.write(s + "\n"); log.flush()
    lo, up = lower_piece6(), R5.upper_piece()
    # ---- lid / upper frozen checks
    printed = cq.importers.importStep(str(STEP / "ebox_lid_rev4.step")).val().Volume()
    lv = E.lid().val().Volume()
    pr("== lid frozen: ebox_rev4.lid() volume %.3f cm3 vs printed ebox_lid_rev4.step %.3f cm3 (diff %.4f)" % (lv / 1000, printed / 1000, (lv - printed) / 1000))
    b4, b5 = E.fixed_box(), lo
    reg = box(-118, 118, 140, 175, -5, 20)
    pr("   hinge region (knuckles, webs, stop lip, floor strip): rev4 %.3f cm3, rev6 lower %.3f cm3" % (b4.intersect(reg).val().Volume() / 1000, b5.intersect(reg).val().Volume() / 1000))
    up5 = cq.importers.importStep(str(HERE.parents[3] / "ebox-rev5-backup" / "step" / "ebox_upper_rev5.step"))
    pr("   upper rev6 volume %.3f cm3 (rev5 upper step: %.3f cm3; print-orientation step, so compare volumes only)" % (up.val().Volume() / 1000, up5.val().Volume() / 1000))
    x = lo.intersect(up)
    pr("   lower/upper overlap volume: %.3f mm3 (should be 0)" % (x.val().Volume() if x.vals() else 0.0))
    lid = E.lid()
    pr("   lid to lower %.2f mm, lid to upper %.2f mm (rev4: 0.5)" % (lid.val().distance(lo.val()), lid.val().distance(up.val())))
    # ---- notch / rib / tab sanity
    pr("\n== features")
    for n in NOTCHES:
        c = notch_cutter(n)
        # removed wall volume check + clearance to pillars / ties / knuckles
        pr("   %s  %s  centre %s width %.0f  bottom z %.1f (round R %.0f)  cutter-to-pillar min dist: %.1f mm" % (
            n[0], "side wall %s" % ("-x" if n[2] == -1 else "+x") if n[1] == "x" else "back plate", (n[3] if n[1] == "x" else n[2]), n[4], NOTCH_BOTTOM, n[4] / 2,
            min(c.val().distance(box(px - 6, px + 6, J_BACK_Y - 6, J_BACK_Y + 6, 0, ZS).val()) for px in J_BACK_X) if n[1] == "y" else
            min(c.val().distance(box(*sorted((sx * (J_SIDE_X - 6), sx * (EX - W))), J_SIDE_Y - 6, J_SIDE_Y + 6, 0, ZS).val()) for sx in (-1, 1))))
    # ---- machine clearances (closed)
    base = R5.frame_parts()
    P = {n: s for _, n, s in base}
    parts = assemble_machine(lo, up, 0.0)
    B = {n: s for _, n, s in parts}
    near = [n for n in P if P[n].val().BoundingBox().ymax > 250 and P[n].val().BoundingBox().ymin < 520]
    pr("\n== closed box + tabs + cross member + arms vs the machine (bottles ignored, per Jim)")
    groups = {"ebox_lower (incl. tabs)": ["ebox_lower"], "ebox_upper": ["ebox_upper"], "lid + latches": [n for n in B if n == "ebox_lid" or n.startswith("latch_")],
              "cross member": ["cross_member_2020x300"], "frame arms": ["frame_arm_+1", "frame_arm_-1"]}
    cats = (("pump motors", ("pump_big", "pump_sm")), ("pump wall", ("pump_wall",)), ("uprights", ("upright_",)),
            ("rear tie / shelf beams / bridge / legs / rails", ("tie_rear", "shelf_beam", "dispense_bridge", "leg_", "rail_")), ("outlet tubes", ("tube_",)),
            ("old mosfet carriers", ("mosfet_",)), ("turntable: puck/cup/pad/discs/cells/hoods", ("lower_disc", "upper_disc", "puck_", "cup_", "pad_", "cell_", "hx711_")))
    for gname, gn in groups.items():
        pr("  %s" % gname)
        for cname, pat in cats:
            names = [n for n in near if n.startswith(pat)] if cname != "turntable: puck/cup/pad/discs/cells/hoods" else [n for n in P if n.startswith(pat)]
            if not names:
                continue
            g = min((B[a].val().distance(P[n].val()), a, n) for a in gn for n in names)
            pr("     %-48s %8.2f mm  (%s ~ %s)" % (cname, g[0], g[1], g[2]))
    zb = min(B[n].val().BoundingBox().zmin for n in ("ebox_lower", "ebox_upper", "ebox_lid"))
    pr("  box lowest point z %.2f (table z 0); box bottom on cross member top z %.1f" % (zb, CM[5]))
    bbl = B["ebox_lower"].val().BoundingBox()
    pr("  lower (with tabs) machine bbox: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (bbl.xmin, bbl.xmax, bbl.ymin, bbl.ymax, bbl.zmin, bbl.zmax))
    for a, b in (("frame_arm_+1", "upright_+1"), ("frame_arm_-1", "upright_-1"), ("cross_member_2020x300", "ebox_lower"), ("frame_arm_+1", "cross_member_2020x300")):
        pr("  contact check %s ~ %s: %.2f mm" % (a, b, (B.get(a) or P[a]).val().distance((B.get(b) or P[b]).val())))
    ov = B["cross_member_2020x300"].intersect(B["ebox_lower"]) if False else None
    # ---- lid sweep, closed -> 92 deg
    pr("\n== lid sweep (printed lid, unchanged) on the machine, bare lid + board/cable envelope")
    env = box(-E.LID_X, E.LID_X, E.YI + 0.5, 193.0, 10.0, E.LID_TOP - 6)
    near2 = [n for n in P if P[n].val().BoundingBox().ymax > 300]
    sweep = []
    for ang in (0, 30, 60, 90, 92):
        mv = [to_machine(E.rot_lid(s, ang)).val() for s in (lid, env)]
        g1 = min((m.distance(P[n].val()), n) for m in mv for n in near2)
        gl = min(mv[0].distance(f) for f in [to_machine(lo).val(), to_machine(up).val()]) if ang == 0 else min(E.rot_lid(lid, ang).val().distance(f) for f in [lo.val(), up.val()])
        gt = min(m.distance(B["cross_member_2020x300"].val()) for m in mv)
        ga = min(m.distance(B[a].val()) for m in mv for a in ("frame_arm_+1", "frame_arm_-1"))
        zmin = min(m.BoundingBox().zmin for m in mv)
        sweep.append((ang, g1[0], g1[1], gl, gt, ga, zmin))
        pr("  %3d deg  machine gap %7.2f (%s)  lid to its own fixed half %5.2f  to cross member %6.1f  to arms %6.1f  lowest z %.1f" % (ang, g1[0], g1[1], gl, gt, ga, zmin))
    # ---- ties
    pr("\n== zip-tie sites (5 x 2 mm slot pairs, 3.6-4.8 mm ties): %d" % len(TIES))
    for t in TIES:
        pr("  %-4s %-6s %-2s %s  %s" % (t["id"], t["piece"], t["plane"], tuple(round(v, 1) for v in t["c"]), t["note"]))
    # ---- print numbers + STEP
    pr("\n== print (PETG, 3 walls, 15%% gyroid, 0.2 layer)")
    rows = []
    arm = frame_arm(1).rotate((0, 0, 0), (0, 1, 0), -90)            # lies on its x = 120 face (x -> z), gusset on the bed side
    items = [("ebox_lower_rev6", lo, None, 1, "floor on the bed, hinge knuckles / tabs / pillars / ribs up, no supports"),
             ("ebox_upper_rev6", up, "y-", 1, "back plate on the bed, open front up, same orientation as the rev4 body (unchanged from rev5)"),
             ("frame_arm_rev6", arm, None, 2, "lying on its inner side face (x 120), mirror one for the other side"),
             ("ebox_psu_cover_rev4", E.psu_cover(), "y", 1, "unchanged rev4 part"),
             ("ebox_latch_rev4", E.latch_lever(0.0), "y", 2, "unchanged rev4 part")]
    for fname, s, flip, qty, note in items:
        sp = md.to_print(s, flip) if fname != "frame_arm_rev6" else s
        bb0 = sp.val().BoundingBox(); sp = sp.translate((0, 0, -bb0.zmin))
        fl, st, bb = M.overhang(sp)
        if "rev6" in fname:
            cq.exporters.export(sp, str(STEP / (fname + ".step")))
        vol, g, h = md.estimate(sp)
        rows.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        pr("  %-22s x%d %6.1f x %6.1f x %6.1f  flat-roof %7.1f mm2  steep %7.1f mm2  %6.1f cm3  %4.0f g  %4.1f h" % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    with open(HERE / "ebox_rev6_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    new = [r for r in rows if "rev6" in r[0]]
    pr("  NEW PARTS (lower + upper + 2 arms): %.0f g, %.1f h;   rev5 lower+upper was 570 g, 15.2 h" % (sum(r[1] * r[8] for r in new), sum(r[1] * r[9] for r in new)))
    pr("  WHOLE BOX + arms (lower + upper + cover + 2 latches; lid already printed): %.0f g, %.1f h" % (sum(r[1] * r[8] for r in rows), sum(r[1] * r[9] for r in rows)))
    cq.exporters.export(cross_member(), str(STEP / "cross_member_2020x300_ref_rev6.step"))
    asm = cq.Assembly()
    for k, n, s in parts:
        asm.add(s, name=n.replace(":", "_").replace(" ", "_").replace("/", "_"))
    asm.save(str(STEP / "ebox_rev6_assembly_on_frame.step"))
    keep = ("rail_Y", "tie_", "upright_", "shelf_beam", "leg_", "cross_stick", "dispense_bridge", "dispense_arm", "dispense_head", "pump", "tube_",
            "lower_disc", "upper_disc", "cup_", "puck_", "pad_", "plug_", "cell_", "hx711_", "nema", "motor_mount", "mosfet_")
    frame = [(k, n, s.val()) for k, n, s in base if n.startswith(keep) and k != "screw"]
    pickle.dump({"frame": frame, "sweep": sweep}, open(HERE / "ebox_rev6_solids.pkl", "wb"))
    pr("done")


if __name__ == "__main__":
    main()
