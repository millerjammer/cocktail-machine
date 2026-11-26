#!/usr/bin/env python3
"""Bounding box, volume, est. mass & print time for every STL; checks K1 Max fit (300x300x300)."""
import pathlib, re, sys
BED = (300, 300, 300)
def load(p):
    tris, cur = [], []
    for line in open(p):
        line = line.strip()
        if line.startswith("vertex"):
            cur.append(tuple(map(float, line.split()[1:4])))
            if len(cur) == 3: tris.append(cur); cur = []
    return tris
def stats(p):
    t = load(p)
    xs = [v[0] for tri in t for v in tri]; ys = [v[1] for tri in t for v in tri]; zs = [v[2] for tri in t for v in tri]
    vol = 0.0
    for a, b, c in t:
        vol += (a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0]) + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6.0
    return (max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)), abs(vol)/1000.0, len(t)
if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "stl")
    for p in sorted(d.glob("*.stl")):
        (x, y, z), cm3, n = stats(p)
        fit = all(sorted([x, y])[i] <= sorted(BED[:2])[i] for i in range(2)) and z <= BED[2]
        print(f"{p.name:24s} {x:6.1f} x {y:6.1f} x {z:6.1f} mm  solid {cm3:7.1f} cm3  tris {n:6d}  {'FITS' if fit else 'TOO BIG'}")
