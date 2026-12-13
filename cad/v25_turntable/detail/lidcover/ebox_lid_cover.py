"""Temporary cover for the electronics box lid (Jim t322u): an open-bottom cap over the lid, 50 mm clear inside,
4 x 25 mm U cable notches on the hinge (bottom) side. Prints top-face-down, no supports.
Local box frame: lid outer face y 150, hinge side at the bottom (z 2.5), box outside x +-138, z 1..218.5."""
import sys
from pathlib import Path
import cadquery as cq
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent)]
import ebox_rev8 as R
import ebox_rev4 as E
box = R.box

WT, TT = 1.6, 1.6          # wall / top thickness (4 x 0.4 lines)
CL = 0.4                   # slip clearance per side
SKIRT = 8.0                # how far the skirt laps back over the box sides
CLEAR_H = 50.0
Y_LID = 150.0
XI, ZI0, ZI1 = 138.0 + CL, 1.0 - CL, 218.5 + CL
XO, ZO0, ZO1 = XI + WT, ZI0 - WT, ZI1 + WT
Y_IN = Y_LID - CLEAR_H     # 100: inside face of the top
Y_OUT = Y_IN - TT          # 98.4
Y_RIM = Y_LID + SKIRT      # 158
NOTCH_W, NOTCH_H = 25.0, 32.0          # U: 19.5 straight + R12.5 top
NOTCH_X = (-100.5, -33.5, 33.5, 100.5)  # evenly spaced over the lid width 269 (pitch 67)


def notch_cutter(x):
    """U in the plane of the hinge-side (bottom) wall: 25 wide in x, 32 long from the rim (y 158) toward the top,
    R12.5 rounded end at y 126. Cut through that wall's thickness only (z), never into the top plate."""
    r = NOTCH_W / 2
    y_c = Y_RIM - (NOTCH_H - r)                  # centre of the rounded end
    c = box(x - r, x + r, y_c, Y_RIM + 1, ZO0 - 1, ZI0 + 1)
    cyl = cq.Workplane("XY").center(x, y_c).circle(r).extrude(ZI0 - ZO0 + 2).translate((0, 0, ZO0 - 1))
    return c.union(cyl)


def cover():
    p = box(-XO, XO, Y_OUT, Y_RIM, ZO0, ZO1)
    p = p.cut(box(-XI, XI, Y_IN, Y_RIM + 1, ZI0, ZI1))
    for x in NOTCH_X:
        p = p.cut(notch_cutter(x))
    return p


def to_print(p):
    # top face on the bed: rotate so -y becomes +z
    q = p.rotate((0, 0, 0), (1, 0, 0), 90)
    b = q.val().BoundingBox()
    return q.translate((0, 0, -b.zmin))


if __name__ == "__main__":
    c = cover()
    b = c.val().BoundingBox()
    print("cover bbox x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f  vol %.1f cm3 solids %d" % (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax, c.val().Volume() / 1000, len(c.solids().vals())))
    lo, up, lid = R.lower_piece6(), R.R5.upper_piece(), E.lid()
    parts = [("lower", lo), ("upper", up), ("lid", lid)] + [(n, s) for k, n, s in R.R5.latches()]
    for n, s in parts:
        i = c.intersect(s); v = i.val().Volume() if i.vals() else 0.0
        print("overlap cover ~", n, round(v, 3), " dist", round(c.val().distance(s.val()), 3))
    # latch clearance to inside of top
    for k, n, s in R.R5.latches():
        print(n, "latch front y", s.val().BoundingBox().ymin, "-> gap to cover inside", s.val().BoundingBox().ymin - Y_IN)
    pp = to_print(c)
    b = pp.val().BoundingBox(); print("print bbox %.1f x %.1f x %.1f" % (b.xlen, b.ylen, b.zlen))
    cq.exporters.export(pp, str(HERE / "ebox_lid_cover.step"))
    cq.exporters.export(pp, str(HERE / "ebox_lid_cover.stl"), tolerance=0.05, angularTolerance=0.2)
    cq.exporters.export(c, str(HERE / "ebox_lid_cover_as_installed.step"))
    asm = cq.Assembly()
    asm.add(lo, name="lower", color=cq.Color(0.16, 0.55, 0.51))
    asm.add(up, name="upper", color=cq.Color(0.37, 0.66, 0.83))
    asm.add(lid, name="lid", color=cq.Color(0.89, 0.64, 0.23))
    for k, n, s in R.R5.latches():
        asm.add(s, name=n)
    asm.add(c, name="lid_cover", color=cq.Color(0.85, 0.45, 0.35))
    asm.save(str(HERE / "ebox_lid_cover_on_box.step"))
    print("exported")
