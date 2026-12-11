"""COC electronics box rev5 (t241): the rev4 fixed half is split into a LOWER tray and an UPPER body.

  * The printed rev4 LID is frozen: ebox_rev4.lid() is imported unchanged (checked against the printed STEP volume).  The fixed half is
    rev4's fixed_box() source with only two edits (side bracket bosses removed, floor zip-tie slots widened); the hinge knuckles,
    latch blocks, stop lip, floor and walls are the same geometry, so the lid mates exactly as before.
  * LOWER (z 1..24, prints floor-down): hinge knuckles + stop lip, floor with the 5 one-inch holes, low walls / back plate, two ears
    (flat tongues) that sit on a new 2020x300 cross member between the two 2040 uprights.
  * UPPER (z 24..218.5, prints back-plate-down like the rev4 body): PSU shelf + cover columns + IEC cut-out + power bay (converters, fuses) + latch blocks.
  * Joint: outer-half lap (5 mm) + 5 x M4x35 from below (4.5 clearance in the lower, 3.9 self-tap in the upper).
Run:  /tmp/cqenv/bin/python ebox_rev5.py     (checks + STEP + CSV + pickle)
"""
import math, csv, sys, pickle, inspect, textwrap
from pathlib import Path
import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import ebox_rev4 as E
import model_detail as md
M = md.M
box, cyl = md.box, md.cyl
STEP, REN = md.STEP, md.REN
EX, W, Z_BOT, Z_FLOOR, Z_TOP, Y_FRONT, Y_BACK, BACK_T = E.EX, E.W, E.Z_BOT, E.Z_FLOOR, E.Z_TOP, E.Y_FRONT, E.Y_BACK, E.BACK_T
to_machine = E.to_machine

ZS = 24.0                    # split plane (local z); machine z = 63
LAP_H, LAP_T, LAP_CL = 5.0, 1.5, 0.2
# --- joint screws (M4, self-tap into the upper): back-plate pillars + one side pillar each
J_BACK_X = (-129.5, -12.0, 124.0)
J_BACK_Y = 258.0
J_SIDE_Y = 200.0
J_SIDE_X = 129.0
J_LEN = "M4x35"
# --- ears / cross member (machine frame: cross member 2020x300, x -150..150, y 290..310, z 20..40)
CM = (-150.0, 150.0, 290.0, 310.0, 20.0, 40.0)
EAR_X0, EAR_X1 = 68.0, 128.0
EAR_Y1 = E.Y_MAP - 288.0           # local y of the tongue's front tip = machine y 288
EAR_T = 6.0
EAR_SLOT_X = (88.0, 112.0)
EAR_SLOT_Y = E.Y_MAP - 300.0       # 350: on the cross member's slot line (machine y 300)


# ------------------------------------------------------------------ fixed half = rev4 fixed_box() source with two edits
def _fixed_src():
    src = textwrap.dedent(inspect.getsource(E.fixed_box))
    a = src.index("    for sx in (-1, 1):\n        xa, xb = sorted((sx * (EX - W - 11.0)")
    b = src.index("    for h in holes:")
    src = src[:a] + src[b:]                                               # no rev4 side bracket bosses (ears replace the L brackets)
    old = "p = p.cut(box(tx - 1.5, tx + 1.5, 176.0 + dy, 180.0 + dy, Z_BOT - 1, Z_FLOOR + 1))"
    assert old in src
    src = src.replace(old, "p = p.cut(box(tx - 2.5, tx + 2.5, 176.75 + dy, 179.25 + dy, Z_BOT - 1, Z_FLOOR + 1))")   # 5 x 2.5 zip-tie slots
    return src.replace("def fixed_box():", "def fixed_box5():")


_ns = dict(E.__dict__)
exec(_fixed_src(), _ns)
fixed_box5 = _ns["fixed_box5"]


def zslot_cutters(items):
    """items: list of (kind, a, b, c): see tie_cutters"""
    return items


# ------------------------------------------------------------------ zip-tie sites (local coords).  Slot = 5 x 2 mm, pair centres 8-9 mm apart.
# (id, piece, plane, centre, note).  plane 'z': slots through a horizontal plate, pair split along y; 'x': through a side wall, pair split along z;
# 'y': through the back plate, pair split along z.
TIE_SLOT_W, TIE_SLOT_T = 5.0, 2.0
TIES = []
def _t(i, piece, plane, c, pair, note):
    TIES.append(dict(id=i, piece=piece, plane=plane, c=c, pair=pair, note=note))
# lower
_n = 0
for x, nm in ((-131.0, "hinge loop L"), (-112.0, "hinge loop L"), (57.0, "hinge loop C"), (79.0, "hinge loop C")):      # rev4 slots, widened to 5 x 2.5
    _n += 1; _t("L%d" % _n, "lower", "z", (x, 182.0), 8.0, nm + " (floor, y 178/186)")
for x in (-129.0, -87.5, -42.5, 2.5, 47.5, 95.0, 125.0):
    _n += 1; _t("L%d" % _n, "lower", "z", (x, 238.0), 9.0, "1\" hole row, between / beside holes")
for sx, nm in ((-1, "left wall"), (1, "right wall")):
    _n += 1; _t("L%d" % _n, "lower", "x", (sx * (EX - W / 2), 225.0, 13.0), 8.0, "low " + nm + " (lid harness / spare)")
# upper
_n = 0
for x in (-100.0, -45.0, 30.0, 130.0):
    _n += 1; _t("U%d" % _n, "upper", "y", (x, 264.0 + 3.0, 93.0), 5.0, "under-shelf row (PSU -> converters)")
for y in (226.0, 252.0):
    _n += 1; _t("U%d" % _n, "upper", "x", (EX - W / 2, y, 170.0), 6.0, "AC inlet lead (below the IEC cut-out)")
_n += 1; _t("U%d" % _n, "upper", "x", (-(EX - W / 2), 240.0, 63.0), 6.0, "spare, left wall")
_n += 1; _t("U%d" % _n, "upper", "x", (EX - W / 2, 175.0, 63.0), 6.0, "spare, right wall (front)")
_n += 1; _t("U%d" % _n, "upper", "z", (124.0, 229.5), 9.0, "beside the shelf pass-through (+24 V / GND down to the bay)")


def tie_cutters(t):
    """two slot boxes for one tie site (extra margin through the wall/plate)"""
    c, h = t["c"], t["pair"] / 2.0
    w, th = TIE_SLOT_W, TIE_SLOT_T
    if t["plane"] == "z":
        x, y = c
        return [box(x - w / 2, x + w / 2, y + s * h - 1.25, y + s * h + 1.25, Z_BOT - 1, Z_FLOOR + 1) if t["piece"] == "lower" and t["id"] in ("L1", "L2", "L3", "L4") else
                box(x - w / 2, x + w / 2, y + s * h - th / 2, y + s * h + th / 2, (Z_BOT - 1) if t["piece"] == "lower" else E.Z_SHELF0 - 1,
                    (Z_FLOOR + 1) if t["piece"] == "lower" else E.Z_SHELF1 + 1) for s in (-1, 1)]
    if t["plane"] == "x":
        x, y, z = c
        return [box(x - 3.0, x + 3.0, y - w / 2, y + w / 2, z + s * h - th / 2, z + s * h + th / 2) for s in (-1, 1)]
    x, y, z = c
    return [box(x - w / 2, x + w / 2, y - 4.0, y + 4.0, z + s * h - th / 2, z + s * h + th / 2) for s in (-1, 1)]


# ------------------------------------------------------------------ pieces
def lower_piece():
    p = fixed_box5().intersect(box(-EX - 5, EX + 5, 140.0, 280.0, -10.0, ZS))
    # lap tongue on the OUTER half of the side walls (the lid sits inside, clear of it) and the INNER half of the back plate (keeps the upper printable back-plate-down)
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - LAP_T), sx * EX))
        p = p.union(box(xa, xb, Y_FRONT, Y_BACK, ZS - 0.1, ZS + LAP_H))
    # back plate: tongue on the INNER half (so the upper, printed back-plate-down, has a plain step, no cantilever); skipped where the pillars rise
    YB0 = Y_BACK - BACK_T
    edges = [-(EX - LAP_T)] + [v for x in J_BACK_X for v in (x - 6.3, x + 6.3)] + [EX - LAP_T]
    for a, b in zip(edges[0::2], edges[1::2]):
        p = p.union(box(a, b, YB0, YB0 + LAP_T, ZS - 0.1, ZS + LAP_H))
    # joint pillars: back plate (3) + side walls (2): M4 4.5 clearance, counterbore for the head under the floor (prints round, floor-down)
    pil = []
    for x in J_BACK_X:
        p = p.union(box(x - 6, x + 6, J_BACK_Y - 6, Y_BACK - BACK_T + 0.1, Z_FLOOR - 0.1, ZS))
        pil.append((x, J_BACK_Y))
    for sx in (-1, 1):
        xa, xb = sorted((sx * (J_SIDE_X - 6), sx * (EX - W + 0.1)))
        p = p.union(box(xa, xb, J_SIDE_Y - 6, J_SIDE_Y + 6, Z_FLOOR - 0.1, ZS))
        pil.append((sx * J_SIDE_X, J_SIDE_Y))
    for x, y in pil:
        p = p.cut(cyl(4.5, Z_BOT - 1, ZS + 1, x, y)).cut(cyl(8.4, Z_BOT - 1, Z_BOT + 2.4, x, y))
    # ears: flat tongues on the back of the plate, gussets, M5 slots (5.5 x 9, ends round)
    for sx in (-1, 1):
        xa, xb = sorted((sx * EAR_X0, sx * EAR_X1))
        p = p.union(box(xa, xb, Y_BACK - 0.1, EAR_Y1, Z_BOT, Z_BOT + EAR_T))
        for gx in (xa, xb - 4.0):
            g = cq.Workplane("YZ").polyline([(Y_BACK - 0.1, Z_BOT + EAR_T - 0.1), (Y_BACK - 0.1, ZS), (Y_BACK + 17.0, Z_BOT + EAR_T - 0.1)]).close().extrude(4.0).translate((gx, 0, 0))
            p = p.union(g)
        for ex in EAR_SLOT_X:
            x = sx * ex
            cut = box(x - 4.5, x + 4.5, EAR_SLOT_Y - 2.75, EAR_SLOT_Y + 2.75, Z_BOT - 1, Z_BOT + EAR_T + 1).union(
                cyl(5.5, Z_BOT - 1, Z_BOT + EAR_T + 1, x - 4.5, EAR_SLOT_Y)).union(cyl(5.5, Z_BOT - 1, Z_BOT + EAR_T + 1, x + 4.5, EAR_SLOT_Y))
            p = p.cut(cut)
    for t in TIES:
        if t["piece"] == "lower" and t["id"] not in ("L1", "L2", "L3", "L4"):      # L1-L4 are already in fixed_box5
            for c in tie_cutters(t):
                p = p.cut(c)
    return p


def upper_piece():
    p = fixed_box5().intersect(box(-EX - 5, EX + 5, 140.0, 280.0, ZS, Z_TOP + 5))
    # notch for the lower's lap tongue: outer half on the side walls, inner half of the back plate (+0.2 clearance)
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - LAP_T - LAP_CL), sx * (EX + 1)))
        p = p.cut(box(xa, xb, Y_FRONT - 1, Y_BACK + 1, ZS - 1, ZS + LAP_H + LAP_CL))
    YB0 = Y_BACK - BACK_T
    p = p.cut(box(-EX - 1, EX + 1, YB0 - 0.5, YB0 + LAP_T + LAP_CL, ZS - 1, ZS + LAP_H + LAP_CL))
    # tapped pillars: back plate (3) rise off the plate; sides get a 45 deg wedge tab (no support)
    pil = []
    for x in J_BACK_X:
        p = p.union(box(x - 6, x + 6, J_BACK_Y - 6, Y_BACK - BACK_T + LAP_T + LAP_CL + 0.1, ZS, ZS + 20.0))
        pil.append((x, J_BACK_Y))
    for sx in (-1, 1):
        xin, xw = sx * (J_SIDE_X - 6), sx * (EX - W + 0.1)
        wedge = cq.Workplane("XY").polyline([(xw, J_SIDE_Y - 6), (xin, J_SIDE_Y - 6), (xin, J_SIDE_Y + 6), (xw, J_SIDE_Y + 6 + abs(xw - xin))]).close().extrude(20.0).translate((0, 0, ZS))
        p = p.union(wedge)
        pil.append((sx * J_SIDE_X, J_SIDE_Y))
    for x, y in pil:
        p = p.cut(cyl(3.9, ZS - 1, ZS + 16.0, x, y))
    for t in TIES:
        if t["piece"] == "upper":
            for c in tie_cutters(t):
                p = p.cut(c)
    return p


# ------------------------------------------------------------------ hardware (visual / BOM): cross member + 4 corner brackets + screws
def cross_member():
    return box(*CM[:2], *CM[2:4], *CM[4:])           # (x0,x1,y0,y1,z0,z1) in MACHINE coordinates


def corner_brackets():
    """4 x 2020 inside-corner brackets, machine coords: on the TOP face and on the FRONT face of the cross member at each end."""
    out = []
    t = 3.0
    for sx in (-1, 1):
        xe = sx * 150.0
        def xr(a, b):
            return sorted((sx * a, sx * b))
        # top: horizontal leg on the cross member top face (z 40..43), vertical leg against the upright inner face (x 147..150), z 40..60
        a0, a1 = xr(130.0, 150.0); b0, b1 = xr(147.0, 150.0)
        out.append(("bracket_top_%+d" % sx, box(a0, a1, 290.0, 310.0, 40.0, 40.0 + t).union(box(b0, b1, 290.0, 310.0, 40.0, 60.0))))
        # front: leg on the cross member front face (y 287..290), other leg against the upright inner face (x 147..150), y 270..290
        out.append(("bracket_front_%+d" % sx, box(a0, a1, 290.0 - t, 290.0, 20.0, 40.0).union(box(b0, b1, 270.0, 290.0, 20.0, 40.0))))
    return out


def screws_visual():
    """joint M4x35 (local coords, from the floor underside z 3.4 to z 38.4) and ear M5x16 (machine coords handled by caller)"""
    out = []
    for x, y in [(x, J_BACK_Y) for x in J_BACK_X] + [(sx * J_SIDE_X, J_SIDE_Y) for sx in (-1, 1)]:
        out.append(("screw", "joint_m4x35", cyl(3.9, Z_BOT + 2.4, Z_BOT + 2.4 + 35.0, x, y).union(cyl(7.6, Z_BOT, Z_BOT + 2.4, x, y))))
    return out


def ear_screws_machine():
    out = []
    for sx in (-1, 1):
        for ex in EAR_SLOT_X:
            x = -sx * ex                       # to_machine mirrors x
            out.append(("screw", "ear_m5x16", cyl(5.0, 40.0 + 6.0 - 16.0 + 6.0, 46.0 + 0.0, x, 300.0).union(cyl(9.5, 46.0, 49.0, x, 300.0))))
    return out


def vis_fixed5():
    return E.vis_fixed()


def lid_frozen():
    return E.lid()


def latches():
    return [("ebox_lid", "latch_%+d" % lx, E.latch_lever(lx, closed=True)) for lx in E.LATCH_X]


# ------------------------------------------------------------------ assembly, checks, print numbers
def assemble_machine(lo, up, lid_open=0.0):
    parts = [("ebox", "ebox_lower", to_machine(lo)), ("ebox", "ebox_upper", to_machine(up)), ("ebox", "psu_cover", to_machine(E.psu_cover()))]
    parts += [(k, n, to_machine(s)) for k, n, s in E.vis_fixed()]
    lid = E.lid()
    lp = [("ebox_lid", "ebox_lid", lid)] + [(k, n, s) for k, n, s in latches()]
    if lid_open:
        lp = [(k, n, E.rot_lid(s, lid_open)) for k, n, s in lp]
    parts += [(k, n, to_machine(s)) for k, n, s in lp]
    parts.append(("bracket", "cross_member_2020x300", cross_member()))
    parts += [("bracket", n, s) for n, s in corner_brackets()]
    parts += [("screw", "joint_m4x35_%d" % i, to_machine(s)) for i, (k, n, s) in enumerate(screws_visual())]
    parts += [("screw", "ear_m5x16_%d" % i, s) for i, (k, n, s) in enumerate(ear_screws_machine())]
    return parts


def frame_parts():
    base = [t for t in md.build() if not t[1].startswith("keepout_") and not t[1].startswith("bottle")]
    return base


def main():
    log = open(HERE / "run_rev5.log", "w")
    def pr(*a):
        s = " ".join(str(x) for x in a); print(s); log.write(s + "\n"); log.flush()
    lo, up = lower_piece(), upper_piece()
    # ---- lid frozen check
    printed = cq.importers.importStep(str(STEP / "ebox_lid_rev4.step")).val().Volume()
    lv = E.lid().val().Volume()
    pr("== lid frozen: ebox_rev4.lid() volume %.3f cm3 vs printed ebox_lid_rev4.step %.3f cm3 (diff %.4f)" % (lv / 1000, printed / 1000, (lv - printed) / 1000))
    b4, b5 = E.fixed_box(), fixed_box5()
    reg = box(-140, 140, 140, 175, -5, 20)
    pr("   hinge region (knuckles, webs, stop lip, floor strip): rev4 %.3f cm3, rev5 fixed half %.3f cm3 (identical = same knuckles/pin holes)" %
       (b4.intersect(reg).val().Volume() / 1000, b5.intersect(reg).val().Volume() / 1000))
    reg2 = box(-140, 140, 140, 280, 205, 225)
    pr("   latch blocks + top wall region: rev4 %.3f, rev5 %.3f cm3" % (b4.intersect(reg2).val().Volume() / 1000, b5.intersect(reg2).val().Volume() / 1000))
    x = lo.intersect(up)
    pr("   lower/upper overlap volume: %.3f mm3 (should be 0)" % (x.val().Volume() if x.vals() else 0.0))
    lid = E.lid()
    pr("   lid to lower %.2f mm, lid to upper %.2f mm (rev4: 0.5)" % (lid.val().distance(lo.val()), lid.val().distance(up.val())))
    # ---- machine clearances (closed)
    base = frame_parts()
    P = {n: s for _, n, s in base}
    parts = assemble_machine(lo, up, 0.0)
    B = {n: s for _, n, s in parts}
    near = [n for n in P if P[n].val().BoundingBox().ymax > 250 and P[n].val().BoundingBox().ymin < 520]
    pr("\n== closed box + ears + cross member vs the machine (bottles ignored, per Jim)")
    groups = {"ebox_lower (incl. ears)": ["ebox_lower"], "ebox_upper": ["ebox_upper"], "lid + latches": [n for n in B if n == "ebox_lid" or n.startswith("latch_")],
              "cross member": ["cross_member_2020x300"], "corner brackets": [n for n in B if n.startswith("bracket_")]}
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
    pr("  box lowest point z %.2f (table z 0)" % zb)
    bbl = B["ebox_lower"].val().BoundingBox()
    pr("  lower (with ears) machine bbox: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (bbl.xmin, bbl.xmax, bbl.ymin, bbl.ymax, bbl.zmin, bbl.zmax))
    pr("  ear tongue vs cross member top: tongue underside z %.2f, cross member top z %.2f" % (bbl.zmin, CM[5]))
    # ---- lid sweep, closed -> 92 deg
    pr("\n== lid sweep (printed lid, unchanged) on the machine, bare lid + board/cable envelope")
    ymax_b = 193.0
    env = box(-E.LID_X, E.LID_X, E.YI + 0.5, ymax_b, 10.0, E.LID_TOP - 6)
    near2 = [n for n in P if P[n].val().BoundingBox().ymax > 300]
    fixed_m = [to_machine(lo).val(), to_machine(up).val()]
    sweep = []
    for ang in (0, 30, 60, 90, 92):
        mv = [to_machine(E.rot_lid(s, ang)).val() for s in (lid, env)]
        g1 = min((m.distance(P[n].val()), n) for m in mv for n in near2)
        gl = min(mv[0].distance(f) for f in [lo.val(), up.val()]) if ang == 0 else min(E.rot_lid(lid, ang).val().distance(f) for f in [lo.val(), up.val()])
        gt = min(m.distance(B["cross_member_2020x300"].val()) for m in mv)
        zmin = min(m.BoundingBox().zmin for m in mv)
        sweep.append((ang, g1[0], g1[1], gl, gt, zmin))
        pr("  %3d deg  machine gap %7.2f (%s)  lid to its own fixed half %5.2f  to cross member %6.1f  lowest z %.1f" % (ang, g1[0], g1[1], gl, gt, zmin))
    # ---- ties
    pr("\n== zip-tie sites (5 x 2 mm slot pairs, 3.6-4.8 mm ties): %d" % len(TIES))
    for t in TIES:
        pr("  %-4s %-6s %-2s %s  %s" % (t["id"], t["piece"], t["plane"], tuple(round(v, 1) for v in t["c"]), t["note"]))
    # ---- print numbers + STEP
    pr("\n== print (PETG, 3 walls, 15%% gyroid, 0.2 layer)")
    rows = []
    items = [("ebox_lower_rev5", lo, None, 1, "floor on the bed, hinge knuckles / ears / pillars up, no supports (holes print as vertical round bores)"),
             ("ebox_upper_rev5", up, "y-", 1, "back plate on the bed, open front up, same orientation as the rev4 body"),
             ("ebox_psu_cover_rev4", E.psu_cover(), "y", 1, "unchanged rev4 part"),
             ("ebox_latch_rev4", E.latch_lever(0.0), "y", 2, "unchanged rev4 part")]
    for fname, s, flip, qty, note in items:
        sp = md.to_print(s, flip)
        fl, st, bb = M.overhang(sp)
        if "rev5" in fname:
            cq.exporters.export(sp, str(STEP / (fname + ".step")))
        vol, g, h = md.estimate(sp)
        rows.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        pr("  %-22s x%d %6.1f x %6.1f x %6.1f  flat-roof %7.1f mm2  steep %7.1f mm2  %6.1f cm3  %4.0f g  %4.1f h" % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h))
    with open(HERE / "ebox_rev5_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(rows)
    new = [r for r in rows if "rev5" in r[0]]
    pr("  NEW PARTS (lower + upper): %.0f g, %.1f h;   rev4 body was 515 g, 13.6 h" % (sum(r[1] * r[8] for r in new), sum(r[1] * r[9] for r in new)))
    pr("  WHOLE BOX (lower + upper + cover + 2 latches; lid already printed): %.0f g, %.1f h" % (sum(r[1] * r[8] for r in rows), sum(r[1] * r[9] for r in rows)))
    # small hardware reference STEPs + assembly
    cq.exporters.export(cross_member(), str(STEP / "cross_member_2020x300_ref_rev5.step"))
    br = None
    for n, s in corner_brackets()[:2]:
        pass
    cq.exporters.export(corner_brackets()[0][1], str(STEP / "corner_bracket_2020_ref_rev5.step"))
    asm = cq.Assembly()
    for k, n, s in parts:
        asm.add(s, name=n.replace(":", "_").replace(" ", "_").replace("/", "_"))
    asm.save(str(STEP / "ebox_rev5_assembly_on_frame.step"))
    keep = ("rail_Y", "tie_", "upright_", "shelf_beam", "leg_", "cross_stick", "dispense_bridge", "dispense_arm", "dispense_head", "pump", "tube_",
            "lower_disc", "upper_disc", "cup_", "puck_", "pad_", "plug_", "cell_", "hx711_", "nema", "motor_mount", "mosfet_")
    frame = [(k, n, s.val()) for k, n, s in base if n.startswith(keep) and k != "screw"]
    pickle.dump({"frame": frame, "sweep": sweep}, open(HERE / "ebox_rev5_solids.pkl", "wb"))
    pr("done")


if __name__ == "__main__":
    main()
