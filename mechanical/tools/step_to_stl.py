#!/usr/bin/env python3
"""Convert STEP files to STL with CadQuery (pip install cadquery).

    python step_to_stl.py part.step [more.step ...]      # writes part.stl next to each input
    python step_to_stl.py mechanical/*/step/*.step

The STEP files are already in print orientation, so the STL is too.
"""
import sys
from pathlib import Path

import cadquery as cq


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    for a in argv:
        src = Path(a)
        dst = src.with_suffix(".stl")
        shape = cq.importers.importStep(str(src))
        cq.exporters.export(shape, str(dst), tolerance=0.02, angularTolerance=0.1)
        bb = shape.val().BoundingBox()
        print(f"{src} -> {dst}  ({bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
