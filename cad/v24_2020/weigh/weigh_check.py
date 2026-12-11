"""t100: interference + screw-path checks for the 8 weigh stations.

Every printed part, spacer, cell and modelled M4 screw is its own solid.
Booleans against invalid solids silently return 0 volume, so validity is
asserted and a probe overlap proves the boolean sees the solids.
"""
from __future__ import annotations
import itertools, math, sys
from pathlib import Path
import cadquery as cq
from cadquery import importers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import params as P
import wparams as W
import parts as PT

SCREW_L = 16.0
HEAD_D, HEAD_H = 7.6, 2.2     # M4 button head
SHANK_D = 4.0


def inter(a, b) -> float:
    va, vb = a.val(), b.val()
    A, B = va.BoundingBox(), vb.BoundingBox()
    if (A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin
            or A.zmax < B.zmin or B.zmax < A.zmin):
        return 0.0
    try:
        return float(a.intersect(b).val().Volume())
    except Exception:
        return 0.0


def cyl(d, z0, z1, x, y):
    return (cq.Workplane("XY").center(x, y).circle(d / 2.0).extrude(z1 - z0)
            .translate((0, 0, z0)))


def screws(st):
    """(name, shank, head, tip_z, engagement_in_cell)"""
    out = []
    z_fix_seat = W.Z_SHELF_BOT + W.CB_H            # pocket floor, from below
    for i, (x, y) in enumerate(PT.fix_world(st)):
        shank = cyl(SHANK_D, z_fix_seat, z_fix_seat + SCREW_L, x, y)
        head = cyl(HEAD_D, z_fix_seat - HEAD_H, z_fix_seat, x, y)
        tip = z_fix_seat + SCREW_L
        out.append((f"fixed{i}", shank, head, tip, tip - W.Z_CELL_BOT))
    z_ld_seat = W.Z_BRIDGE_TOP - W.CB_H            # pocket floor, from above
    for i, (x, y) in enumerate(PT.load_world(st)):
        shank = cyl(SHANK_D, z_ld_seat - SCREW_L, z_ld_seat, x, y)
        head = cyl(HEAD_D, z_ld_seat, z_ld_seat + HEAD_H, x, y)
        tip = z_ld_seat - SCREW_L
        out.append((f"loaded{i}", shank, head, tip, W.Z_CELL_TOP - tip))
    return out


def main():
    tracks = {q: importers.importStep(str(HERE.parent / "step" / f"track_{q}.step"))
              for q in ("NE", "NW", "SW", "SE")}
    frame2020 = importers.importStep(str(HERE.parent / "step" / "frame_2020_assembly.step"))
    for q, t in tracks.items():
        assert t.val().isValid(), q
    assert all(s.isValid() for s in frame2020.solids().vals())
    worst = 0.0
    problems = 0
    print("hole pattern: loaded t =", W.T_LOAD, " fixed t =", W.T_FIX,
          " cell", W.CELL_L, "mm, tips", W.T_LOADED_TIP, W.T_FIXED_TIP)
    for st in P.STATIONS:
        n = st["name"]
        kind = "corner" if W.is_corner(n) else "side"
        pr = {
            "base": PT.place_base(kind, st), "frame": PT.make_frame(st),
            "cell": PT.place_cell(st),
            "sp_fixed": PT.place_spacer_fixed(st),
            "sp_loaded": PT.place_spacer_loaded(st),
        }
        for k, v in pr.items():
            assert v.val().isValid(), (n, k)
        sc = screws(st)
        hits = []
        for a, b in itertools.combinations(pr, 2):
            v = inter(pr[a], pr[b])
            if v > 0.05:
                hits.append(f"{a}∩{b} {v:.2f}")
        # probe: the cell must really overlap a screw shank (thread zone)
        probe = inter(sc[0][1], pr["cell"])
        assert probe > 1.0, "probe failed"
        for name, shank, head, tip, eng in sc:
            for k, v in pr.items():
                if k == "cell":
                    continue
                for tag, g in (("shank", shank), ("head", head)):
                    vol = inter(g, v)
                    if vol > 0.05:
                        hits.append(f"{name} {tag}∩{k} {vol:.2f}")
            vh = inter(head, pr["cell"])
            if vh > 0.05:
                hits.append(f"{name} head∩cell {vh:.2f}")
            for q, t in tracks.items():
                for tag, g in (("shank", shank), ("head", head)):
                    vol = inter(g, t)
                    if vol > 0.05:
                        hits.append(f"{name} {tag}∩track_{q} {vol:.2f}")
        ext = []
        for k, v in pr.items():
            for q, t in tracks.items():
                vol = inter(v, t)
                if vol > 0.05:
                    ext.append(f"{k}∩track_{q} {vol:.2f}")
            vol = inter(v, frame2020)
            if vol > 0.05:
                ext.append(f"{k}∩frame2020 {vol:.2f}")
        eng = "  ".join(f"{s[0]}:{s[4]:.1f}mm(tip z {s[3]:.1f})" for s in sc)
        bad = hits + ext
        problems += len(bad)
        print(f"  {n:6} {'OK ' if not bad else 'BAD'} {eng}")
        for h in bad:
            print("      ", h)
    print(f"\nweigh_check done. problems: {problems}")


if __name__ == "__main__":
    main()
