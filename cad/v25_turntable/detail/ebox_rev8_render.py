"""rev8 renders.  Usage: python ebox_rev8_render.py [exploded] [assembled] [notch] [ties]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, cadquery as cq
import ebox_rev8 as R6
import ebox_rev5 as R5
import ebox_rev4 as E
import ebox_rev4_render as R4
from ebox_ortho import Ortho
from ebox_annot import Fig, composite, INK, BG, HINGE, PORT
R4.C.update({"lower": "#2A8C82", "upper": "#5FA8D3", "lid": "#E2A23B", "cm": "#B0B7BD", "br": "#5C6F7A", "scr": "#444444", "rail": "#9AA3AB", "bottle": "#C9D8A8"})
C = R4.C
draw, tess, View, legend = R4.draw, R4.tess, R4.View, R4.legend
REN = R5.REN
GREEN = "#2E7D32"
box, cyl = R5.box, R5.cyl
YM = 650.0


def to_local(s):                       # machine -> local (involution), undoing the +40 mm box raise
    return s.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 650, -39 - R6.RISE))


def cm_local():
    return to_local(R6.cross_member())


def rails_local():
    return [(n, to_local(s)) for n, s in R6.rail_extensions()]


def pieces():
    return R6.lower_piece6(), R5.upper_piece()


def screws_local():
    out = []
    for k, n, s in R6.machine_screws():
        out.append((n, to_local(s)))
    return out


# ------------------------------------------------------------------ exploded
def exploded():
    lo, up = pieces()
    lid = E.lid()
    LIFT = 75.0
    o = Ortho(42, -122, 3.3, 2700, 1300, center=(-60, 262, 40))
    DROP = -90.0
    draw(o, [("cm", "cm", cm_local().translate((0, 0, DROP)))] + [("rail", n, s.translate((0, 0, DROP))) for n, s in rails_local()], 0.5)
    draw(o, [("lower", "lower", lo)], 0.3)
    draw(o, [("upper", "upper", up.translate((0, 0, LIFT)))], 0.3)
    o.draw(tess(lid.translate((-400.0, -60.0, 20.0)), 0.3), C["lid"])
    for x, y in [(x, R5.J_BACK_Y) for x in R5.J_BACK_X] + [(sx * R5.J_SIDE_X, R5.J_SIDE_Y) for sx in (-1, 1)]:
        o.draw(tess(cq.Workplane("XY").add(cq.Workplane("XY").circle(2).extrude(35).translate((x, y, -52.0)).val()), 0.3), C["scr"])
    for n, sc in screws_local():
        o.draw(tess(sc.translate((0, 0, 30.0)), 0.3), C["scr"])
    img = composite(o)
    F = Fig(2800, 2000); ox, oy = 50, 230
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(50, 36, "Electronics box rev8  ·  EXPLODED: lower tray + upper body + your printed lid + support 2020 under the tray", 40, weight="bold")
    F.text(50, 100, "New in rev8: no outside tabs. The lower tray is bolted from the inside: 3 raised pads on the floor (M5, 5.5 mm holes) on the support 2020's top-slot line.\n"
           "The support 2020 is at the box mid-depth (machine y 430–450, centre 440), top at 80 mm. U notches, zip-tie slots, upper, lid, hinge and latches are unchanged.", 24, va="top")
    V.call((-400, 90, 140), "", -60, -330, "#E2A23B", badge=1)
    V.call((0, 215, 4 + LIFT + 20), "", 120, -330, "#2E7D32", badge=2)
    V.call((0, 210, 8), "", 350, 150, "#D9534F", badge=3)
    V.call((136.5, 240, 24), "", 380, -180, "#F2994A", badge=4)
    V.call((60, 214, 8), "", -330, 300, "#8E24AA", badge=5)
    V.call((0, 210, -9 - 90), "", -250, 330, "#607D8B", badge=6)
    V.call((145, 300, -22 - 90), "", 330, 200, "#C98A4B", badge=7)
    V.call((-12, R5.J_BACK_Y, -30.0), "", -380, 120, INK, badge=8)
    items = [(1, "#E2A23B", "printed rev4 lid (frozen), moved aside so it does not hide the parts"),
             (2, "#2E7D32", "UPPER body lifted 75 mm: unchanged from rev5 (PSU shelf, IEC cut-out, converters, latch blocks)"),
             (3, "#D9534F", "3 inside mounting pads (dia 18, 4 mm tall) at x -100 / 0 / +100 on the mid-depth line, local y 210; M5x16 button head + washer into a T-nut (screws shown above)"),
             (4, "#F2994A", "6 U-shaped notches (16 / 20 mm, round bottom) open at the split plane; the upper's wall closes them. Unchanged"),
             (5, "#8E24AA", "ribs: cross rib on the floor (gapped 24 mm around each pad) and 3 floor-to-back-plate gussets"),
             (6, "#607D8B", "Jim's support 2020x300, directly under the tray floor at mid-depth (machine y 430-450, z 60-80)"),
             (7, "#9AA3AB", "horizontal side rails (2020) extended back under the box, inner faces x +/-150; drawn coplanar with the support, z 60-80"),
             (8, INK, "5 x M4x35 from under the floor into the upper's self-tap pillars (as rev5); the 2 side ones sit over the 2020, so join upper to lower first")]
    legend(F, 60, 1560, items, size=22)
    F.save(REN / "ebox_rev8_exploded.png"); print("wrote exploded")


# ------------------------------------------------------------------ assembled on the frame
def assembled():
    lo, up = pieces()
    frame = R6.md.build()
    keep = ("upright_", "tie_rear", "shelf_beam", "pump", "tube_", "rail_Y", "leg_", "dispense_bridge", "pump_wall")
    fr = [(("bottle" if n.startswith("bottle") else k), n, s) for k, n, s in frame if n.startswith(keep) and k != "screw"]
    parts = R6.assemble_machine(lo, up, 0.0)
    cmap = {"ebox": "ebox", "ebox_lid": "ebox_lid", "psu": "psu", "mod": "mod", "bracket": "cm", "rail": "rail", "screw": "scr"}
    oA = Ortho(24, -125, 1.45, 1650, 1300, center=(0, 400, 160))
    draw(oA, fr, 0.6)
    draw(oA, [(cmap.get(k, k), n, s) for k, n, s in parts if k not in ("mod", "psu")], 0.5)
    imgA = composite(oA)
    F = Fig(1750, 1900)
    F.paste(imgA, 40, 300)
    VA = View(F, oA, 40, 300)
    F.text(50, 36, "Electronics box rev8  ·  ON THE FRAME  ·  box on the support 2020", 32, weight="bold")
    F.text(50, 96, "Seen from the bottle side (modelled bottle solids hidden: they overlap the box).\nSame x/y as rev5/rev6 (machine y 380–500); raised 40 mm, box bottom z 80 on the support 2020.\n"
           "The side rails (grey extensions) run back past the uprights under the box; the support 2020 spans between them.", 22, va="top")
    VA.call((0, 500, 190), "", -350, 200, "#E2A23B", badge=1)
    VA.call((0, 420, 210), "", 380, -260, INK, badge=2)
    VA.call((144, 389, 84), "", 420, 120, "#D9534F", badge=3)
    VA.call((-60, 389, 70), "", -380, 330, "#607D8B", badge=4)
    VA.call((160, 470, 70), "", 330, 330, "#9AA3AB", badge=5)
    items = [(1, "#E2A23B", "printed lid, shut (unchanged)"), (2, INK, "upper body on the lower tray"),
             (3, "#D9534F", "short tab on the short (±x) end of the lower: 1 × M3×10 + T-nut down into the support's top slot"),
             (4, "#607D8B", "support 2020×300, x ±150, y 379–399, z 60–80 (top 80 mm above the table), under the tray floor"),
             (5, "#9AA3AB", "side-rail extension drawn coplanar with the support, z 60–80 (tops flush at 80)")]
    legend(F, 60, 1640, items, size=21)
    F.save(REN / "ebox_rev8_assembled_on_frame.png"); print("wrote assembled")


# ------------------------------------------------------------------ inside mount close-up
def tab():
    lo, up = pieces()
    # view in local coords: looking into the lower tray from the open lid side, upper body hidden
    F = Fig(3100, 1960)
    F.text(50, 36, "Electronics box rev8  ·  INSIDE MOUNT CLOSE-UP  (lower tray, upper body and lid hidden)", 40, weight="bold")
    F.text(50, 100, "Left: looking down into the tray from the lid side. Right: section through the middle pad (x 0), looking along x.\n"
           "3 pads, dia 18 x 4 mm tall on the 3 mm floor, M5 clearance 5.5, at x -100 / 0 / +100, local y 210 (machine y 440). M5x16 button head + washer into a drop-in T-nut.", 24, va="top")
    sup = [("cm", "cm", cm_local())]
    scr = [("scr", n, s) for n, s in screws_local()]
    oA = Ortho(35, -125, 5.2, 1500, 1350, center=(0, 212, 5))
    draw(oA, sup, 0.5); draw(oA, [("lower", "lower", lo)], 0.25); draw(oA, scr, 0.2)
    imgA = composite(oA); F.paste(imgA, 40, 250); VA = View(F, oA, 40, 250)
    cut = R6.box(-4, 4, 140, 280, -30, 60)
    oB = Ortho(12, 18, 13.0, 1500, 1350, center=(0, 210, 0))
    draw(oB, [("cm", "cm", cm_local().intersect(R6.box(-16, 60, 140, 280, -30, 60)))], 0.5)
    draw(oB, [("lower", "lower", lo.intersect(cut))], 0.25)
    draw(oB, [("scr", n, s.intersect(cut)) for n, s in screws_local() if n.endswith("_+0")], 0.2)
    imgB = composite(oB); F.paste(imgB, 1560, 250); VB = View(F, oB, 1560, 250)
    VA.call((-100, 210, 8), "", -250, -300, "#D9534F", badge=1)
    VA.call((0, 210, 10), "", 100, -330, INK, badge=2)
    VA.call((30, 214, 12), "", 300, -200, "#8E24AA", badge=3)
    VA.call((120, 238, 3), "", 330, 250, "#F2994A", badge=4)
    VB.call((0, 210, 9), "", -200, -300, INK, badge=2)
    VB.call((0, 210, -8), "", 250, 250, "#607D8B", badge=5)
    items = [(1, "#D9534F", "raised pad dia 18, 4 mm tall: seat for an M5 washer (OD 10) + button head (dia 9.5)"),
             (2, INK, "M5x16 button head + washer, through the 5.5 mm hole into a drop-in T-nut in the support's top slot; drive with an L hex key through the open lid"),
             (3, "#8E24AA", "cross rib (local y 214), gapped 24 mm around each pad"),
             (4, "#F2994A", "1\" floor holes (local y 238): 5.3 mm clear of the support 2020"),
             (5, "#607D8B", "support 2020x300 under the floor, machine y 430-450, top z 80")]
    legend(F, 60, 1650, items, size=22)
    F.save(REN / "ebox_rev8_inside_mount_closeup.png"); print("wrote mount closeup")


# ------------------------------------------------------------------ notch + rib close-up
def notch():
    lo, up = pieces()
    F = Fig(3100, 1950)
    F.text(50, 36, "Electronics box rev8  ·  U-NOTCH + RIB CLOSE-UP  (lower tray, +x back corner)", 40, weight="bold")
    F.text(50, 100, "Left: lower tray alone, from inside and above. Right: upper body installed, seen from outside the +x wall: the upper's wall closes the notch (the notch is open only while the upper is off).\n"
           "Notches are 16 mm (side walls) and 20 mm (back plate) wide with a round bottom, and the lap tongue is broken around them.", 24, va="top")
    reg = box(40, 160, 140, 300, -10, 60)
    oA = Ortho(42, -150, 5.0, 1500, 1250, center=(10, 235, 8))
    draw(oA, [("lower", "lower", lo)], 0.15)
    imgA = composite(oA); F.paste(imgA, 40, 250); VA = View(F, oA, 40, 250)
    oB = Ortho(14, -22, 8.5, 1500, 1250, center=(138, 232, 20))
    draw(oB, [("lower", "lower", lo)], 0.15)
    draw(oB, [("upper", "upper", up.intersect(box(100, 160, 100, 300, 20, 70)))], 0.15)
    imgB = composite(oB); F.paste(imgB, 1560, 250); VB = View(F, oB, 1560, 250)
    VA.call((136.5, 240, 17), "", 300, -250, "#F2994A", badge=1)
    VA.call((55, 267, 17), "", -300, -250, "#F2994A", badge=2)
    VA.call((20, 256, 10), "", -250, 250, "#8E24AA", badge=3)
    VA.call((0, 214, 9), "", -280, 340, "#8E24AA", badge=4)
    VA.call((141.5, 261, 7), "", 320, 120, "#D9534F", badge=5)
    VB.call((138, 240, 22), "", 250, -300, "#F2994A", badge=1)
    VB.call((141, 255, 12), "", 290, 280, "#D9534F", badge=5)
    items = [(1, "#F2994A", "side-wall U notch N4 (16 wide, round bottom at z 10); N1–N4 on both side walls"),
             (2, "#F2994A", "back-plate U notch N6 (20 wide); N5 mirrors it at x = −100. The tongue (lap) ends 2 mm short of every notch"),
             (3, "#8E24AA", "floor-to-back-plate gusset (3 thick, 45°): three along the back plate"),
             (4, "#8E24AA", "cross rib (3 thick, 10 high) across the floor between the side pillars and the 1\" holes"),
             (5, "#D9534F", "side tab (x 138–145) with an M3 hole (3.4) and two 45° gussets")]
    legend(F, 60, 1640, items, size=22)
    F.save(REN / "ebox_rev8_notch_rib_closeup.png"); print("wrote notch")


# ------------------------------------------------------------------ zip-tie map
def ties():
    lo, up = pieces()
    F = Fig(3300, 2350)
    F.text(50, 36, "Electronics box rev8  ·  ZIP-TIE LOCATIONS (%d slot pairs, 5 × 2 mm, for 3.6–4.8 mm ties) and cable notches" % len(R6.TIES), 40, weight="bold")
    F.text(50, 100, "Each badge is one tie: two 5 × 2 mm slots 5–9 mm apart, cut straight through a flat wall / plate (no supports). Green = lower tray, blue = upper body, orange N = U-shaped cable notch.\n"
           "rev8 adds L14 / L15 on the floor inside the two back notches; the rest are as rev5.", 24, va="top")
    oA = Ortho(89.5, -90, 4.3, 1250, 1000, center=(0, 256, 20))
    draw(oA, [("lower", "lower", lo)], 0.2)
    imgA = composite(oA); F.paste(imgA, 40, 250); VA = View(F, oA, 40, 250)
    panels = []
    for az, ox in ((-106, 1330), (-74, 2300)):
        o = Ortho(30, az, 3.5, 980, 1250, center=(0, 215, 120))
        draw(o, [("upper", "upper", up)], 0.25)
        img = composite(o); F.paste(img, ox, 250); panels.append(View(F, o, ox, 250))
    def site(t):
        c = t["c"]
        if t["plane"] == "z":
            return (c[0], c[1], 4.0) if t["piece"] == "lower" else (c[0], c[1], 100.0)
        if t["plane"] == "x":
            sx = 1 if c[0] > 0 else -1
            return (sx * (E.EX - E.W - 0.2), c[1], c[2])
        return (c[0], 264.0, c[2])
    for t in R6.TIES:
        p = site(t)
        if t["piece"] == "lower":
            VA.F.badge(*VA.P(p), t["id"], GREEN, r=26, size=19)
        else:
            for i, V in enumerate(panels):
                q = V.P(p)
                if (i == 0 and t["plane"] == "x" and p[0] < 0) or (i == 1 and t["plane"] == "x" and p[0] > 0):
                    continue
                F.badge(q[0], q[1], t["id"], "#1565C0", r=26, size=19)
    for n in R6.NOTCHES:
        p = (n[2] * 146.0, n[3], 4.0) if n[1] == "x" else (n[2], 279.0, 4.0)
        VA.F.badge(*VA.P(p), n[0], "#F2994A", r=26, size=19)
    y = 1330
    F.text(60, y, "LOWER (green)", 26, weight="bold", color=GREEN); y += 45
    low = [t for t in R6.TIES if t["piece"] == "lower"]
    for i, t in enumerate(low):
        F.text(60 + (0 if i < 8 else 1200), y + 34 * (i % 8), "%s  %s" % (t["id"], t["note"]), 21)
    y += 34 * 8 + 20
    F.text(60, y, "UPPER (blue)", 26, weight="bold", color="#1565C0"); y += 45
    for i, t in enumerate([t for t in R6.TIES if t["piece"] == "upper"]):
        F.text(60 + (0 if i < 5 else 1200), y + 34 * (i % 5), "%s  %s" % (t["id"], t["note"]), 21)
    y += 34 * 5 + 20
    F.text(60, y, "NOTCHES (orange): N1 / N2 side walls y 176 (16 wide), N3 / N4 side walls y 240 (16), N5 back plate x −100 (20), N6 back plate x +55 (20). All round-bottomed, bottom at z 10.", 21)
    F.save(REN / "ebox_rev8_zip_ties.png"); print("wrote ties")


if __name__ == "__main__":
    for w in (sys.argv[1:] or ["exploded", "assembled", "notch", "ties"]):
        globals()[w]()
