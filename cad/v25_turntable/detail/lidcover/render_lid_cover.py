import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent)]
import cadquery as cq
import ebox_lid_cover as L
import ebox_rev8 as R, ebox_rev4 as E
import ebox_rev4_render as R4
from ebox_ortho import Ortho
from ebox_annot import Fig, composite
R4.C.update({"lower": "#2A8C82", "upper": "#5FA8D3", "lid": "#E2A23B", "cover": "#D9745B", "latch": "#555555"})
tess, draw = R4.tess, R4.draw
lo, up, lid, cov = R.lower_piece6(), R.R5.upper_piece(), E.lid(), L.cover()
lat = [(n, s) for k, n, s in R.R5.latches()]

def scene(o, cover_dy=0.0, alpha_cover=1.0):
    draw(o, [("lower", "l", lo), ("upper", "u", up)], 0.4)
    draw(o, [("lid", "lid", lid)] + [("latch", n, s) for n, s in lat], 0.3)
    o.draw(tess(cov.translate((0, cover_dy, 0)), 0.3), R4.C["cover"], alpha=alpha_cover)

# 1 exploded-ish: cover pulled forward off the lid
F = Fig(2600, 1700)
F.text(50, 36, "Electronics box  ·  TEMPORARY LID COVER  ·  pulled forward off the lid (left) and in place (right)", 38)
o = Ortho(22, -118, 3.0, 1250, 1450, center=(-40, 190, 110))
scene(o, cover_dy=-110.0)
F.paste(composite(o), 20, 150)
o = Ortho(22, -118, 3.0, 1250, 1450, center=(0, 200, 110))
scene(o)
F.paste(composite(o), 1320, 150)
F.text(50, 1620, "Cover: 280 x 221.5 x 59.6 mm, walls/top 1.6 mm, 50 mm clear in front of the lid. Skirt laps 8 mm back over the box sides, top and bottom (0.4 mm clearance).\n"
       "4 x 25 mm U notches on the hinge (bottom) side, open at the skirt edge, R12.5 tops. No screws: it slips on and lifts off.", 24, va="top")
F.save(HERE / "ebox_lid_cover_on_box.png")

# 2 cover alone, outside iso + print orientation (inside up)
F = Fig(2600, 1500)
F.text(50, 36, "TEMPORARY LID COVER  ·  solid top face, hinge side with the 4 cable notches (left)  ·  print orientation, top face on the bed (right)", 38)
o = Ortho(-32, -118, 4.6, 1250, 1300, center=(0, 128, 110))
o.draw(tess(cov, 0.3), R4.C["cover"])
F.paste(composite(o), 20, 130)
o = Ortho(35, -55, 5.2, 1250, 1300, center=(0, 0, 25))
o.draw(tess(L.to_print(cov), 0.3), R4.C["cover"])
F.paste(composite(o), 1320, 130)
F.save(HERE / "ebox_lid_cover_views.png")
print("ok")
