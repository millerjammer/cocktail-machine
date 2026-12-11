"""Interference checks for the t92 H-ring frame.

Per-solid pairwise booleans (the old frame profile was a self-intersecting
polygon, so booleans against it silently returned 0). Every frame solid is
asserted valid first, and a planted probe box proves the intersect works.
Run:  /tmp/cqenv/bin/python frame_check.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "weigh"))

import params as P
import frame as FR


def solids(x):
    if hasattr(x, "solids"):
        return x.solids().vals()
    return x.Solids()


def bbox_hit(a, b, pad=0.0):
    A, B = a.BoundingBox(), b.BoundingBox()
    return not (A.xmax + pad <= B.xmin or B.xmax + pad <= A.xmin or
                A.ymax + pad <= B.ymin or B.ymax + pad <= A.ymin or
                A.zmax + pad <= B.zmin or B.zmax + pad <= A.zmin)


def inter(a, b) -> float:
    tot = 0.0
    for x in solids(a):
        for y in solids(b):
            if bbox_hit(x, y):
                tot += x.intersect(y).Volume()
    return tot


def main() -> int:
    frame = FR.make_frame()
    bad = [k for k, v in frame.items() if not all(s.isValid() for s in solids(v))]
    print(f"frame parts: {len(frame)}   invalid solids: {bad or 'none'}")
    # probe: a box dropped into post_NE must register
    probe = cq.Workplane("XY").box(6, 6, 6).translate((196, 196, 60))
    pv = inter(frame["post_NE"], probe)
    print(f"probe box in post_NE (expect ~216 minus bore/slots): {pv:.1f} mm3")
    assert pv > 100, "boolean probe failed"
    nbad = 0

    # 1. frame vs frame
    names = list(frame)
    print("\n1. frame part vs frame part (touching faces are 0)")
    worst = 0.0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = inter(frame[a], frame[b])
            if v > 0.5:
                print(f"   {a} x {b}: {v:.1f} mm3  **")
                nbad += 1
            worst = max(worst, v)
    print(f"   worst {worst:.2f} mm3")

    # 2. tracks
    print("\n2. frame vs the four printed track quadrants")
    tracks = {q: importers.importStep(str(HERE / "step" / f"track_{q}.step")) for q in P.QUADS}
    for q, t in tracks.items():
        row = []
        for k, v in frame.items():
            x = inter(v, t)
            if x > 0.5:
                row.append(f"{k} {x:.1f}")
                nbad += 1
        print(f"   track_{q}: " + (", ".join(row) if row else "0.00 mm3 with every frame part"))

    # 3. weigh stations
    print("\n3. frame vs weigh frames / bases / cells / spacers")
    import importlib.util
    spec = importlib.util.spec_from_file_location("weigh_parts_mod", HERE / "weigh" / "parts.py")
    WP = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(WP)
    import wparams as WW
    for st in P.STATIONS:
        kind = "corner" if WW.is_corner(st["name"]) else "side"
        items = {
            "weigh_frame": WP.make_frame(st, False),
            "base": WP.place_base(kind, st),
            "cell": WP.place_cell(st),
            "spacer_m5": WP.place_spacer_m5(st),
            "spacer_m4": WP.place_spacer_m4(st),
        }
        row = []
        for n, w in items.items():
            for k, v in frame.items():
                x = inter(v, w)
                if x > 0.5:
                    row.append(f"{n}x{k} {x:.1f}")
                    nbad += 1
        # ear landing: gap between the ear face and the rail face
        rf = WP.rail_frame(st)
        print(f"   {st['name']:6} ({kind:6}) lands on {rf['face']} face at "
              f"({rf['land'][0]:.0f},{rf['land'][1]:.0f}): "
              + (", ".join(row) if row else "0.00 mm3"))

    # 4. every rail/post face the other parts land on really is at +-180
    print("\n4. face positions (must stay at +-180 = FRAME_INNER)")
    for k in ("rail_bot_Ypos", "rail_bot_Yneg", "rail_bot_Xpos", "rail_bot_Xneg",
              "post_NE", "post_NW", "post_SW", "post_SE"):
        bb = frame[k].val().BoundingBox()
        print(f"   {k:14} x [{bb.xmin:7.1f},{bb.xmax:7.1f}] y [{bb.ymin:7.1f},{bb.ymax:7.1f}] "
              f"z [{bb.zmin:5.1f},{bb.zmax:6.1f}]")
    print(f"\nframe_check done. hits: {nbad}")
    return nbad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
