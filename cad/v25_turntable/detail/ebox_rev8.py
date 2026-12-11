"""Electronics box rev8: rev5 + (1) 2020 cross member directly under the lower tray, (2) short SIDE tabs instead of the long end ears,
(3) U-shaped cable notches in the lower's walls (closed by the upper's wall once installed), (4) ribs.  Lid / upper / hinge / latch unchanged.
Machine frame arms (printed) carry the cross member out from the uprights' rear faces.
Run:  python ebox_rev8.py   (writes run_rev8.log, STEPs, CSV, pickle)"""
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
RISE = 40.0   # rev8 update (Jim: top of the support 2020 is 80 mm above the table): whole box raised 40 mm


def to_machine(w):
    return E.to_machine(w).translate((0, 0, RISE))
YM = E.Y_MAP                                    # machine y = 650 - local y

# ---- cross member (machine coords): directly under the lower floor, behind the 1" hole row (holes occupy machine y 399.3..424.7)
# rev8: tabs at the mid-depth of the short side walls; support 2020 slid so its slot centreline is under the tab holes
# rev8 inside mount (Jim t249u): 3 pads on the floor at the box mid-depth. The top is closed, so the screws are driven with an
# L hex key brought in through the open lid (checked clear at mid-depth, under the PSU shelf).
MNT_Y = 0.5 * (Y_FRONT + Y_BACK)                 # local 210 -> machine y 440
TAB_Y = MNT_Y
CM_YC = YM - MNT_Y                              # 452
MNT_X = (-100.0, 0.0, 100.0)
MNT_PAD_D, MNT_PAD_H = 18.0, 4.0                 # pad dia 18 (M5 washer OD 10 + rim), 4 mm tall on the 3 mm floor
CM = (-150.0, 150.0, CM_YC - 10.0, CM_YC + 10.0, 60.0, 80.0)
TAB_X0, TAB_X1, TAB_HX = EX - 0.1, 150.0, 144.0  # tab x 138..150 (12 mm out, reaches the rail inner face), M5 hole 5.5 at x 144
TAB_T = 6.0
TAB_HALF = 14.0
TAB_Y0, TAB_Y1 = TAB_Y - TAB_HALF, TAB_Y + TAB_HALF   # local y 196..224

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
    for sx in (-1, 1):
    # lap tongue: outer half on the side walls (broken at the notches), inner half on the back plate between the pillars (broken at the notches)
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
        xa, xb = sorted((sx * (J_SIDE_X - 6), sx * (EX - W + 0.1)))
        p = p.union(box(xa, xb, J_SIDE_Y - 6, J_SIDE_Y + 6, Z_FLOOR - 0.1, ZS)); pil.append((sx * J_SIDE_X, J_SIDE_Y))
    # ribs: cross rib on the floor + floor-to-back-plate gussets (45 deg, rise on the floor: no overhang)
    p = p.union(box(-(EX - W) + 0.1, (EX - W) - 0.1, CROSS_RIB_Y - RIB_T / 2, CROSS_RIB_Y + RIB_T / 2, Z_FLOOR - 0.1, Z_FLOOR + RIB_H))
    for gx in BACK_GUSSET_X:
        g = cq.Workplane("YZ").polyline([(YB0 + 0.1, Z_FLOOR - 0.1), (YB0 - 14.0, Z_FLOOR - 0.1), (YB0 + 0.1, Z_FLOOR + 14.0)]).close().extrude(RIB_T).translate((gx - RIB_T / 2, 0, 0))
        p = p.union(g)
    # rev8 (Jim t249u: skip the tabs, mount from the inside): 3 M5 pads on the floor, on the support 2020's top-slot line
    for mx in MNT_X:
        p = p.union(cyl(MNT_PAD_D, Z_FLOOR - 0.1, Z_FLOOR + MNT_PAD_H, mx, MNT_Y))
    for mx in MNT_X:
        p = p.cut(cyl(5.5, Z_BOT - 1, Z_FLOOR + MNT_PAD_H + 1, mx, MNT_Y))
    # cross rib (local y 214) would run into the pads: gap it 24 mm wide around each pad (2.5 mm clear of the pad edge)
    for mx in MNT_X:
        p = p.cut(box(mx - 12.0, mx + 12.0, CROSS_RIB_Y - RIB_T, CROSS_RIB_Y + RIB_T, Z_FLOOR - 0.05, Z_FLOOR + RIB_H + 1))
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


# ---------------------------------------------------------------- extended horizontal side rails (Jim: they continue back past the uprights under the box)
# Jim: top of the support 2020 is 80 mm above the table -> support z 60..80. Rails drawn coplanar with it (z 60..80, tops flush at 80).
RAIL_Y0, RAIL_Y1 = 270.0, 560.0
RAIL_Z0, RAIL_Z1 = 60.0, 80.0


def rail_extensions():
    return [("rail_ext_%+d" % sx, box(*sorted((sx * 150.0, sx * 170.0)), RAIL_Y0, RAIL_Y1, RAIL_Z0, RAIL_Z1)) for sx in (-1, 1)]


def cross_member():
    return box(*CM[:2], *CM[2:4], *CM[4:])


def screws_visual_local():
    return R5.screws_visual()


def machine_screws():
    out = []
    for mx in MNT_X:
        x = -mx
        # M5 x 16 button head + washer: washer 1 mm, head 2.8 mm, on pad top z 87; shank down into the T-nut
        out.append(("screw", "mnt_m5x16_%+d" % int(mx), cyl(5.0, 87.0 - 16.0, 87.0, x, CM_YC)
                    .union(cyl(10.0, 87.0, 88.0, x, CM_YC)).union(cyl(9.5, 88.0, 90.8, x, CM_YC))))
    return out


def assemble_machine(lo, up, lid_open=0.0):
    parts = [("ebox", "ebox_lower", to_machine(lo)), ("ebox", "ebox_upper", to_machine(up)), ("ebox", "psu_cover", to_machine(E.psu_cover()))]
    parts += [(k, n, to_machine(s)) for k, n, s in E.vis_fixed()]
    lid = E.lid()
    lp = [("ebox_lid", "ebox_lid", lid)] + [(k, n, s) for k, n, s in R5.latches()]
    if lid_open:
        lp = [(k, n, E.rot_lid(s, lid_open)) for k, n, s in lp]
    parts += [(k, n, to_machine(s)) for k, n, s in lp]
    parts.append(("bracket", "support_2020x300", cross_member()))
    parts += [("rail", n, s_) for n, s_ in rail_extensions()]
    parts += [("screw", "joint_m4x35_%d" % i, to_machine(s)) for i, (k, n, s) in enumerate(R5.screws_visual())]
    parts += machine_screws()
    return parts


def main():
    log = open(HERE / "run_rev8.log", "w")
    def pr(*a):
        s = " ".join(str(x) for x in a); print(s); log.write(s + "\n"); log.flush()
    lo, up = lower_piece6(), R5.upper_piece()
    # ---- lid / upper frozen checks
    printed = cq.importers.importStep(str(STEP / "ebox_lid_rev4.step")).val().Volume()
    lv = E.lid().val().Volume()
    pr("== lid frozen: ebox_rev4.lid() volume %.3f cm3 vs printed ebox_lid_rev4.step %.3f cm3 (diff %.4f)" % (lv / 1000, printed / 1000, (lv - printed) / 1000))
    b4, b5 = E.fixed_box(), lo
    reg = box(-118, 118, 140, 175, -5, 20)
    pr("   hinge region (knuckles, webs, stop lip, floor strip): rev4 %.3f cm3, rev8 lower %.3f cm3" % (b4.intersect(reg).val().Volume() / 1000, b5.intersect(reg).val().Volume() / 1000))
    up5 = cq.importers.importStep(str(HERE.parents[3] / "ebox-rev5-backup" / "step" / "ebox_upper_rev5.step"))
    pr("   upper rev8 volume %.3f cm3 (rev5 upper step: %.3f cm3; print-orientation step, so compare volumes only)" % (up.val().Volume() / 1000, up5.val().Volume() / 1000))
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
    base = [t for t in md.build() if not t[1].startswith(("keepout_", "bottle"))]      # bottle solids ignored (Jim: plenty of room)
    P = {n: s for _, n, s in base}
    parts = assemble_machine(lo, up, 0.0)
    B = {n: s for _, n, s in parts}
    near = [n for n in P if P[n].val().BoundingBox().ymax > 250 and P[n].val().BoundingBox().ymin < 520]
    pr("\n== closed box + tabs + cross member + arms vs the machine (modelled bottle solids ignored, per Jim)")
    groups = {"ebox_lower": ["ebox_lower"], "ebox_upper": ["ebox_upper"], "lid + latches": [n for n in B if n == "ebox_lid" or n.startswith("latch_")],
              "support 2020": ["support_2020x300"], "rail extensions": ["rail_ext_+1", "rail_ext_-1"]}
    cats = (("pump motors", ("pump_big", "pump_sm")), ("pump wall", ("pump_wall",)), ("uprights", ("upright_",)),
            ("rear tie / shelf beams / bridge / legs / rails", ("tie_rear", "shelf_beam", "dispense_bridge", "leg_", "rail_")), ("outlet tubes", ("tube_",)),
            ("old mosfet carriers", ("mosfet_",)), ("turntable: puck/cup/pad/discs/cells/hoods", ("lower_disc", "upper_disc", "puck_", "cup_", "pad_", "cell_", "hx711_")),
            ("bottles", ("bottle",)))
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
    pr("  lower machine bbox: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (bbl.xmin, bbl.xmax, bbl.ymin, bbl.ymax, bbl.zmin, bbl.zmax))
    for a, b in (("support_2020x300", "ebox_lower"), ("support_2020x300", "rail_ext_+1"), ("rail_ext_+1", "upright_+1")):
        pr("  contact check %s ~ %s: %.2f mm" % (a, b, B[a].val().distance((B.get(b) or P[b]).val())))
    # ---- lid sweep, closed -> 92 deg
    pr("\n== lid sweep (printed lid, unchanged) on the machine, bare lid + board/cable envelope")
    env = box(-E.LID_X, E.LID_X, E.YI + 0.5, 193.0, 10.0, E.LID_TOP - 6)
    near2 = [n for n in P if P[n].val().BoundingBox().ymax > 300]
    sweep = []
    for ang in (0, 30, 60, 90, 92):
        mv = [to_machine(E.rot_lid(s, ang)).val() for s in (lid, env)]
        tops = [max(m.BoundingBox().zmax for m in mv)]
        g1 = min((m.distance(P[n].val()), n) for m in mv for n in near2)
        gl = min(mv[0].distance(f) for f in [to_machine(lo).val(), to_machine(up).val()]) if ang == 0 else min(E.rot_lid(lid, ang).val().distance(f) for f in [lo.val(), up.val()])
        gt = min(m.distance(B["support_2020x300"].val()) for m in mv)
        ga = 0.0
        zmin = min(m.BoundingBox().zmin for m in mv)
        sweep.append((ang, g1[0], g1[1], gl, gt, ga, zmin))
        pr("        highest point of lid/envelope z %.1f" % tops[0])
        pr("  %3d deg  machine gap %7.2f (%s)  lid to its own fixed half %5.2f  to cross member %6.1f  lowest z %.1f" % (ang, g1[0], g1[1], gl, gt, zmin))
    # ---- ties
    pr("\n== zip-tie sites (5 x 2 mm slot pairs, 3.6-4.8 mm ties): %d" % len(TIES))
    for t in TIES:
        pr("  %-4s %-6s %-2s %s  %s" % (t["id"], t["piece"], t["plane"], tuple(round(v, 1) for v in t["c"]), t["note"]))
    # ---- print numbers + STEP
    pr("\n== print (PETG, 3 walls, 15%% gyroid, 0.2 layer)")
    rows = []
    items = [("ebox_lower_rev8", lo, None, 1, "floor on the bed, hinge knuckles / tabs / pillars / ribs up, no supports"),
             ("ebox_upper_rev8", up, "y-", 1, "back plate on the bed, open front up, same orientation as the rev4 body (unchanged from rev5)"),
             ("ebox_psu_cover_rev4", E.psu_cover(), "y", 1, "unchanged rev4 part"),
             ("ebox_latch_rev4", E.latch_lever(0.0), "y", 2, "unchanged rev4 part")]
    for fname, s, flip, qty, note in items:
        sp = md.to_print(s, flip)
        bb0 = sp.val().BoundingBox(); sp = sp.translate((0, 0, -bb0.zmin))
        fl, st, bb = M.overhang(sp)
        if "rev8" in fname:
            cq.exporters.export(sp, str(STEP / (fname + ".step")))
        vol, g, h = md.estimate(sp)
        rows.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        pr("  %-22s x%d %6.1f x %6.1f x %6.1f  flat-roof %7.1f mm2  steep %7.1f mm2  %6.1f cm3  %4.0f g  %4.1f h" % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    with open(HERE / "ebox_rev8_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    new = [r for r in rows if "rev8" in r[0]]
    pr("  NEW PARTS (lower + upper): %.0f g, %.1f h;   rev5 lower+upper was 570 g, 15.2 h" % (sum(r[1] * r[8] for r in new), sum(r[1] * r[9] for r in new)))
    pr("  WHOLE BOX (lower + upper + cover + 2 latches; lid already printed): %.0f g, %.1f h" % (sum(r[1] * r[8] for r in rows), sum(r[1] * r[9] for r in rows)))
    cq.exporters.export(cross_member(), str(STEP / "support_2020x300_ref_rev8.step"))
    asm = cq.Assembly()
    for k, n, s in parts:
        asm.add(s, name=n.replace(":", "_").replace(" ", "_").replace("/", "_"))
    asm.save(str(STEP / "ebox_rev8_assembly_on_frame.step"))
    keep = ("rail_Y", "tie_", "upright_", "shelf_beam", "leg_", "cross_stick", "dispense_bridge", "dispense_arm", "dispense_head", "pump", "tube_",
            "lower_disc", "upper_disc", "cup_", "puck_", "pad_", "plug_", "cell_", "hx711_", "nema", "motor_mount", "mosfet_")
    frame = [(k, n, s.val()) for k, n, s in base if n.startswith(keep) and k != "screw"]
    pickle.dump({"frame": frame, "sweep": sweep}, open(HERE / "ebox_rev8_solids.pkl", "wb"))
    pr("done")


if __name__ == "__main__":
    main()
