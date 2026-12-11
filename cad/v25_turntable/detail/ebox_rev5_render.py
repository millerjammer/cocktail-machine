"""rev5 renders (orthographic z-buffer renderer).  Usage: python ebox_rev5_render.py [exploded] [assembled] [hinge] [ties] [joint]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, cadquery as cq
import matplotlib.patches as mp
import ebox_rev5 as R
import ebox_rev4 as E
import ebox_rev4_render as R4
from ebox_ortho import Ortho
from ebox_annot import Fig, composite, INK, BG, HINGE, PORT
R4.C.update({"lower": "#2A8C82", "upper": "#5FA8D3", "lid": "#E2A23B", "cm": "#B0B7BD", "br": "#5C6F7A", "scr": "#444444", "ear": "#D9534F"})
C = R4.C
draw, tess, View, legend = R4.draw, R4.tess, R4.View, R4.legend
REN = R.REN
GREEN = "#2E7D32"


def L2(s, dz=0.0, dy=0.0):
    return s.translate((0, dy, dz))


def pieces():
    lo, up = R.lower_piece(), R.upper_piece()
    return lo, up


def cm_local():
    # machine (x, 290..310, z 20..40) -> local x mirrored (symmetric), y = 650 - ym, z = zm - 39
    return R.box(-150, 150, 650 - 310.0, 650 - 290.0, 20.0 - 39.0, 40.0 - 39.0)


def brackets_local():
    out = []
    for n, s in R.corner_brackets():
        out.append((n, s.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 650, -39))))
    return out


# ------------------------------------------------------------------ 1 exploded
def exploded():
    lo, up = pieces()
    lid = E.lid()
    LIFT = 75.0
    o = Ortho(34, -112, 3.05, 2700, 1300, center=(-60, 215, 100))
    draw(o, [("cm", "cm", cm_local())] + [("br", n, s) for n, s in brackets_local()], 0.5)
    draw(o, [("lower", "lower", lo)], 0.3)
    draw(o, [("upper", "upper", L2(up, LIFT))], 0.3)
    # lid pulled toward the camera
    o.draw(tess(lid.translate((-330.0, -20.0, 0.0)), 0.3), C["lid"])
    # joint screws (M4x35) above the floor line, lifted a little below the lower; M5 ear screws above the ears
    for x, y in [(x, R.J_BACK_Y) for x in R.J_BACK_X] + [(sx * R.J_SIDE_X, R.J_SIDE_Y) for sx in (-1, 1)]:
        o.draw(tess(cq.Workplane("XY").add(cq.Workplane("XY").circle(2).extrude(35).translate((x, y, -52.0)).val()), 0.3), C["scr"])
    for sx in (-1, 1):
        for ex in R.EAR_SLOT_X:
            o.draw(tess(R.cyl(5.0, 20.0, 36.0, sx * ex, R.EAR_SLOT_Y), 0.3), C["scr"])
    img = composite(o)
    F = Fig(2800, 2000); ox, oy = 50, 230
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(50, 36, "Electronics box rev5  ·  EXPLODED: lower tray + upper body + your printed lid", 40, weight="bold")
    F.text(50, 100, "The lid is the printed rev4 lid, unchanged. The fixed half is now two prints: the LOWER tray (hinge knuckles, floor with the 1\" holes, two ears) and the UPPER body\n"
           "(PSU shelf, IEC cut-out, converter bay, latch blocks). Five M4×35 screws go up from under the floor into the upper's self-tap pillars; a 5 mm lap (outer half of the side walls, inner half of the back plate) aligns them.", 24, va="top")
    V.call((-330, 150, 120), "", 0, 300, "#E2A23B", badge=1)
    V.call((-100, 156, 8), "", -250, 280, HINGE, badge=2)
    V.call((0, 215, 4 + LIFT + 20), "", 120, -330, "#2E7D32", badge=3)
    V.call((-12, R.J_BACK_Y, -30.0), "", -380, 120, INK, badge=4)
    V.call((-129.5, 270.0, R.ZS + 2.5), "", -340, -100, "#8E24AA", badge=5)
    V.call((-110, 238, 2), "", -400, 400, GREEN, badge=6)
    V.call((98, 320, 3.0), "", 380, 250, "#D9534F", badge=7)
    V.call((98, 350, -5.0), "", 330, 420, "#607D8B", badge=8)
    V.call((-130, 340.0, -9.0), "", -250, 360, "#607D8B", badge=9)
    items = [(1, "#E2A23B", "printed rev4 lid (frozen), moved aside so it does not hide the parts"),
             (2, HINGE, "hinge knuckles Ø11 on the LOWER tray: same knuckles, M3 pin holes (3.4 / 2.9) and web as rev4"),
             (3, "#2E7D32", "UPPER body lifted 75 mm: PSU shelf + cover columns, IEC cut-out (+x wall), converter / fuse bay, latch blocks"),
             (4, INK, "5 × M4×35 up from under the floor: 4.5 clearance in the lower pillars, 3.9 self-tap in the upper (counterbored heads)"),
             (5, "#8E24AA", "5 mm lap tongue: outer half of the side walls, inner half of the back plate; upper is notched +0.2 mm"),
             (6, GREEN, "five Ø25.4 holes in the floor: now vertical bores, print round with no bridging"),
             (7, "#D9534F", "two ears (flat tongues, 6 mm) lying on the cross member; 2 × M5×16 each in 5.5 × 9 slots, gussets to the back plate"),
             (8, "#607D8B", "new 2020×300 cross member between the two uprights (machine z 20–40, y 290–310)"),
             (9, "#607D8B", "4 × 2020 inside-corner brackets: one on top and one on the front face at each end")]
    legend(F, 60, 1560, items, size=22)
    F.save(REN / "ebox_rev5_exploded.png"); print("wrote exploded")


# ------------------------------------------------------------------ 2 assembled on the frame (machine coordinates)
def assembled():
    lo, up = pieces()
    frame = R.frame_parts()
    keep = ("upright_", "tie_rear", "tie_front", "shelf_beam", "pump", "tube_", "rail_Y", "leg_", "dispense_bridge", "dispense_arm", "pump_wall", "lower_disc", "upper_disc")
    fr = [(k, n, s) for k, n, s in frame if n.startswith(keep) and k != "screw"]
    parts = R.assemble_machine(lo, up, 0.0)
    cmap = {"ebox": "ebox", "ebox_lid": "ebox_lid", "psu": "psu", "mod": "mod", "bracket": "br", "screw": "scr"}
    # panel A: whole machine from the bottle side, lid shut
    oA = Ortho(26, 62, 2.0, 1500, 1250, center=(0, 330, 120))
    draw(oA, fr, 0.6)
    draw(oA, [(cmap.get(k, k), n, s) for k, n, s in parts if k not in ("mod", "psu")], 0.5)
    imgA = composite(oA)
    # panel B: close-up of the ears on the cross member (upper body + lid hidden, lower shown, uprights, brackets)
    oB = Ortho(32, 118, 4.6, 1500, 1250, center=(0, 340, 60))
    draw(oB, [(k, n, s) for k, n, s in fr if n.startswith(("upright_", "tie_rear", "shelf_beam", "pump_wall", "leg_", "rail_Y"))], 0.5)
    draw(oB, [("lower", "lower", R.to_machine(lo))], 0.3)
    draw(oB, [(cmap.get(k, k), n, s) for k, n, s in parts if k in ("bracket", "screw") and (n.startswith(("cross", "bracket", "ear")))], 0.3)
    imgB = composite(oB)
    F = Fig(3150, 1700)
    F.paste(imgA, 40, 300); F.paste(imgB, 1590, 300)
    VA = View(F, oA, 40, 300); VB = View(F, oB, 1590, 300)
    F.text(50, 36, "Electronics box rev5  ·  ASSEMBLED ON THE FRAME  ·  lower tray bolted to the new cross member", 40, weight="bold")
    F.text(50, 100, "Same place as rev4 (back plate 8 mm behind the big-pump motors, bottom 40 mm above the table). The L brackets are gone: the two ears lie on the new 2020×300\n"
           "cross member that spans the two 2040 uprights; the upper body sits on the lower (5 × M4×35). Left: bottle side, lid shut. Right: close-up of the ears, upper + lid hidden.", 24, va="top")
    VA.call((0, 500, 150), "", -300, 300, "#E2A23B", badge=1)
    VA.call((0, 380, 140), "", 380, -300, INK, badge=2)
    VB.call((100, 345, 43), "", 300, -280, "#D9534F", badge=3)
    VB.call((0, 300, 30), "", -330, 280, "#607D8B", badge=4)
    VB.call((140, 300, 50), "", 280, 250, "#607D8B", badge=5)
    items = [(1, "#E2A23B", "printed lid, shut (unchanged)"), (2, INK, "upper body on lower tray; split at machine z 63 (local z 24)"),
             (3, "#D9534F", "ear tongue on the cross member top, 4 × M5×16 + T-nuts (2 per ear, 24 mm apart)"),
             (4, "#607D8B", "2020×300 cross member, machine x ±150, y 290–310, z 20–40, between the uprights' inner faces"),
             (5, "#607D8B", "2020 inside-corner brackets (top + front face at each end): 8 × M5×8 + 8 T-nuts")]
    legend(F, 60, 1420, items, size=22)
    F.save(REN / "ebox_rev5_assembled_on_frame.png"); print("wrote assembled")


# ------------------------------------------------------------------ 3 hinge close-up with the printed lid
def hinge():
    lo, up = pieces()
    lid = E.lid()
    reg = R.box(-135, -70, 138, 200, -4, 70)
    F = Fig(3000, 1800)
    F.text(50, 36, "Electronics box rev5  ·  HINGE CLOSE-UP: your printed lid on the new lower tray", 40, weight="bold")
    F.text(50, 100, "Seen from inside the box (behind the hinge), x = −100 hinge pair only: the lid knuckle Ø11 sits between two fixed knuckles on the lower tray (M3×30 axle through 3.4 / 2.9 holes).\n"
           "Left: lid shut. Right: lid at 60°. Axis, knuckles, web and stop lip are the rev4 geometry (same code, identical volume), so the printed lid fits as before.", 24, va="top")
    for pi, ang in enumerate((0.0, 60.0)):
        o = Ortho(38, 70, 15.0, 1450, 1150, center=(-100, 165, 22))
        draw(o, [("lower", "lower", lo.intersect(reg))], 0.12)
        o.draw(tess(E.rot_lid(lid.intersect(reg), ang), 0.12), C["lid"])
        img = composite(o)
        ox = 40 + pi * 1480
        F.paste(img, ox, 300); V = View(F, o, ox, 300)
        if pi == 0:
            V.call((-111, 156, 8), "", -250, -260, HINGE, badge=1)
            V.call((-100, 152, 8), "", 300, -250, "#E2A23B", badge=2)
            V.call((-125, 185, 4), "", 80, 190, GREEN, badge=3)
        else:
            V.call((-111, 156, 8), "", -250, -230, HINGE, badge=1)
            V.call((-100, 152, 8), "", 330, -120, "#E2A23B", badge=2)
            V.call((-75, 163.0, 2.5), "", 250, 280, "#795548", badge=4)
    items = [(1, HINGE, "fixed knuckles (lower tray): Ø11, pin hole 3.4 / 2.9 for the M3×30 axle - unchanged"),
             (2, "#E2A23B", "printed lid knuckle between the two fixed ones"),
             (3, GREEN, "lower tray floor + rev5 5 × 2.5 zip-tie slots for the hinge loop"),
             (4, "#795548", "open-stop lip: the lid's bottom edge lands on it at about 92°")]
    legend(F, 60, 1500, items, size=22)
    F.save(REN / "ebox_rev5_hinge_closeup.png"); print("wrote hinge")


# ------------------------------------------------------------------ 4 zip-tie locations
def ties():
    lo, up = pieces()
    F = Fig(3300, 2250)
    F.text(50, 36, "Electronics box rev5  ·  ZIP-TIE LOCATIONS (%d slot pairs, 5 × 2 mm, for 3.6–4.8 mm ties)" % len(R.TIES), 40, weight="bold")
    F.text(50, 100, "Each badge is one tie: two 5 × 2 mm slots 5–9 mm apart, cut straight through a flat wall / plate, so they print with no supports. Green = lower tray, blue = upper body.", 24, va="top")
    # panel A: lower, top-down
    oA = Ortho(89.5, -90, 4.3, 1250, 1000, center=(0, 256, 20))
    draw(oA, [("lower", "lower", lo)], 0.2)
    imgA = composite(oA); F.paste(imgA, 40, 250); VA = View(F, oA, 40, 250)
    # panel B: upper from front-left (+x wall inside, back plate), panel C from front-right (-x wall inside)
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
    for t in R.TIES:
        p = site(t)
        if t["piece"] == "lower":
            VA.F.badge(*VA.P(p), t["id"], GREEN, r=26, size=19)
        else:
            for i, V in enumerate(panels):
                q = V.P(p)
                if (i == 0 and t["plane"] == "x" and p[0] < 0) or (i == 1 and t["plane"] == "x" and p[0] > 0):
                    continue
                F.badge(q[0], q[1], t["id"], "#1565C0", r=26, size=19)
    y = 1560
    F.text(60, y, "LOWER (green)", 26, weight="bold", color=GREEN); y += 45
    for t in R.TIES:
        if t["piece"] == "lower":
            F.text(60 + (0 if int(t["id"][1:]) <= 7 else 1000), y + 34 * ((int(t["id"][1:]) - 1) % 7), "%s  %s" % (t["id"], t["note"]), 21)
    y = 1560 + 45 + 34 * 7 + 20
    F.text(60, y, "UPPER (blue)", 26, weight="bold", color="#1565C0"); y += 45
    for i, t in enumerate([t for t in R.TIES if t["piece"] == "upper"]):
        F.text(60 + (0 if i < 5 else 1000), y + 34 * (i % 5), "%s  %s" % (t["id"], t["note"]), 21)
    F.save(REN / "ebox_rev5_zip_ties.png"); print("wrote ties")


# ------------------------------------------------------------------ 5 joint section through the back plate at x = -12 (local frame)
def joint():
    lo, up = pieces()
    slabA = R.box(-40, -12, 140, 380, -30, 230)
    slabB = R.box(60, 88, 269.5, 380, -30, 230)
    o = Ortho(0, 0, 5.2, 1500, 1500, center=(-12, 262, 40))
    draw(o, [("lower", "lower", lo.intersect(slabA))], 0.2)
    draw(o, [("lower", "lower", lo.intersect(slabB))], 0.2)
    draw(o, [("upper", "upper", up.intersect(R.box(-40, -12, 140, 380, -30, 130)))], 0.2)
    draw(o, [("cm", "cm", cm_local().intersect(R.box(-40, 88, 300, 380, -30, 230)))], 0.3)
    scr = R.cyl(3.9, R.Z_BOT + 2.4, R.Z_BOT + 37.4, -12, R.J_BACK_Y).union(R.cyl(7.6, R.Z_BOT, R.Z_BOT + 2.4, -12, R.J_BACK_Y))
    o.draw(tess(scr.intersect(R.box(-40, -12, 140, 380, -30, 230)), 0.2), C["scr"])
    img = composite(o)
    F = Fig(2300, 1900); ox, oy = 40, 300
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(50, 36, "Electronics box rev5  ·  JOINT SECTION through the back plate (x = −12)", 40, weight="bold")
    F.text(50, 100, "Side view, lid side at the left, frame side at the right (the ear is cut through its M5 slot at x = 88). Lower tray (green), ear on the cross member;\n"
           "inner-half 5 mm lap on the back plate; the M4×35 goes up from under the floor (counterbored head) into the upper's self-tap pillar.", 24, va="top")
    V.call((-20, 264.75, 27), "", 350, -330, "#8E24AA", badge=1)
    V.call((-12, J_Y := R.J_BACK_Y, 12), "", -420, 250, INK, badge=2)
    V.call((-12, 258, 36), "", -420, -300, "#1565C0", badge=3)
    V.call((-12, 320, 4), "", 300, 200, "#D9534F", badge=4)
    V.call((-12, 350, -8), "", 250, 420, "#607D8B", badge=5)
    items = [(1, "#8E24AA", "5 mm lap tongue on the inner half of the back plate, running between the pillars (outer half on the side walls): aligns the two prints"),
             (2, INK, "M4×35 from below, head in a Ø8.4 × 2.4 counterbore, 4.5 clearance through the lower pillar"),
             (3, "#1565C0", "upper pillar: 3.9 self-tap, 16 deep (14 mm of thread engagement)"),
             (4, "#D9534F", "ear tongue (6 mm) with gussets, sitting on the cross member top"),
             (5, "#607D8B", "2020 cross member, machine y 290–310")]
    legend(F, 60, 1560, items, size=22)
    F.save(REN / "ebox_rev5_joint_section.png"); print("wrote joint")


if __name__ == "__main__":
    for w in (sys.argv[1:] or ["exploded", "assembled", "hinge", "ties", "joint"]):
        globals()[w]()
