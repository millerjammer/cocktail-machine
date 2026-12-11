"""Export STEP / STL for the v2.4 weigh stations and the full assembly."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import exporters, importers

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import wparams as W
from parts import (
    make_cell, make_spacer, make_shim, make_hx711_clip,
    make_base, make_frame,
    place_cell, place_base, place_spacer_loaded, place_spacer_fixed,
    station_screws,
)
from frame import make_frame as make_2020, make_assembly as make_frame_assembly

HERE = Path(__file__).resolve().parent
STEP = HERE / "step"
STL = HERE / "stl"
PARENT_STEP = HERE.parent / "step"


def _export(wp, stem: str, also_stl: bool = True, print_z_shift: float = 0.0):
    wp = wp.translate((0, 0, print_z_shift)) if print_z_shift else wp
    s_path = STEP / f"{stem}.step"
    exporters.export(wp, str(s_path))
    if also_stl:
        exporters.export(wp, str(STL / f"{stem}.stl"))
    bb = wp.val().BoundingBox()
    n = len(wp.solids().vals())
    print(f"  {stem:28} n={n}  {bb.xlen:6.1f}×{bb.ylen:5.1f}×{bb.zlen:5.1f}  "
          f"{s_path.stat().st_size/1e3:.0f} kB")
    return wp, bb


def overhang_mm2(wp, z_bed=0.0, tol=0.6) -> float:
    """Area of faces that hang more than 45° past vertical, ignoring the bed."""
    import numpy as np
    shp = wp.val()
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
    f = np.asarray(faces, int)
    tris = v[f]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1
    nz = n[:, 2] / ln
    zc = tris[:, :, 2].mean(axis=1)
    bad = (nz < -0.7071) & (zc > z_bed + 0.6)
    return float(area[bad].sum())


def station_assembly(st: dict) -> cq.Assembly:
    kind = "corner" if W.is_corner(st["name"]) else "side"
    assy = cq.Assembly()
    assy.add(place_base(kind, st), name="base",
             color=cq.Color(0.20, 0.45, 0.48, 1))
    assy.add(place_spacer_fixed(st), name="spacer_fixed",
             color=cq.Color(0.75, 0.55, 0.15, 1))
    assy.add(place_cell(st), name="cell",
             color=cq.Color(0.72, 0.74, 0.76, 1))
    assy.add(place_spacer_loaded(st), name="spacer_loaded",
             color=cq.Color(0.75, 0.55, 0.15, 1))
    assy.add(make_frame(st, for_print=False), name="weigh_frame",
             color=cq.Color(0.77, 0.48, 0.07, 1))
    for nm, sc in station_screws(st):
        assy.add(sc, name=nm, color=cq.Color(0.30, 0.34, 0.36, 1))
    return assy


def full_assembly() -> cq.Assembly:
    assy = make_frame_assembly()  # 2020 + no tracks yet
    # add tracks
    colors = {
        "NE": cq.Color(0.11, 0.54, 0.55, 1.0),
        "NW": cq.Color(0.18, 0.49, 0.49, 1.0),
        "SW": cq.Color(0.77, 0.48, 0.07, 1.0),
        "SE": cq.Color(0.54, 0.48, 0.40, 1.0),
    }
    for name in ("NE", "NW", "SW", "SE"):
        t = importers.importStep(str(PARENT_STEP / f"track_{name}.step"))
        assy.add(t, name=f"track_{name}", color=colors[name])
    for st in P.STATIONS:
        sub = station_assembly(st)
        assy.add(sub, name=f"weigh_{st['name']}")
    return assy


def main():
    STEP.mkdir(exist_ok=True)
    STL.mkdir(exist_ok=True)
    report = []

    print("== printed parts ==")
    _, bb = _export(make_base("side"), "weigh_base_side",
                    print_z_shift=-W.Z_SHELF_BOT)
    report.append(("weigh_base_side", 4, bb, overhang_mm2(
        make_base("side").translate((0, 0, -W.Z_SHELF_BOT)))))
    _, bb = _export(make_base("corner"), "weigh_base_corner",
                    print_z_shift=-W.Z_SHELF_BOT)
    report.append(("weigh_base_corner", 4, bb, overhang_mm2(
        make_base("corner").translate((0, 0, -W.Z_SHELF_BOT)))))

    for st in P.STATIONS:
        wp = make_frame(st, for_print=True)
        _, bb = _export(wp, f"weigh_frame_{st['name']}")
        report.append((f"weigh_frame_{st['name']}", 1, bb, overhang_mm2(wp)))

    _, bb = _export(make_spacer(), "spacer_4mm")
    report.append(("spacer_4mm", 16, bb, overhang_mm2(make_spacer())))
    for t, name in ((0.2, "shim_0.2"), (0.4, "shim_0.4"), (1.0, "shim_1.0")):
        _, bb = _export(make_shim(t), name)
        report.append((name, "as needed", bb, overhang_mm2(make_shim(t))))
    _, bb = _export(make_hx711_clip(), "hx711_clip")
    report.append(("hx711_clip", 8, bb, overhang_mm2(make_hx711_clip())))

    print("== reference cell (not printed) ==")
    _export(make_cell(), "load_cell_75mm", also_stl=False)

    print("== station assemblies ==")
    for st in P.STATIONS:
        path = STEP / f"station_{st['name']}_assembly.step"
        station_assembly(st).save(str(path))
        print(f"  {path.name:28} {path.stat().st_size/1e6:.2f} MB")

    print("== full frame + track + weigh assembly ==")
    path = STEP / "frame_track_weigh_assembly.step"
    full_assembly().save(str(path))
    print(f"  {path.name:28} {path.stat().st_size/1e6:.2f} MB")

    print("\n== overhang check (print orientation, ignore bed) ==")
    print(f"  {'part':28} {'qty':>10}  {'size mm':>18}  overhang mm²")
    for name, qty, bb, area in report:
        flag = "OK" if area < 20 else ("REVIEW" if area < 200 else "FAIL")
        size = f"{bb.xlen:.0f}×{bb.ylen:.0f}×{bb.zlen:.1f}"
        print(f"  {name:28} {str(qty):>10}  {size:>18}  {area:7.1f}  {flag}")
        if bb.xlen > P.BED_MAX or bb.ylen > P.BED_MAX or bb.zlen > P.BED_MAX:
            print("    ** exceeds 290 mm bed **")


if __name__ == "__main__":
    main()
