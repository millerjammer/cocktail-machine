"""Export STEP / STL for the v2.4 carriages and a full-ring assembly."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import exporters, importers

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import cparams as C
from parts import (
    make_tire, make_bearing, make_cylinder, make_chassis, make_deck_collar,
    make_rocker, make_rocker_pad, make_axle_sleeve, place_deck_collar,
    carriage_assembly, carriage_compound,
)

HERE = Path(__file__).resolve().parent
STEP = HERE / "step"
STL = HERE / "stl"
PARENT_STEP = HERE.parent / "step"
WEIGH_STEP = HERE.parent / "weigh" / "step"

STEP.mkdir(exist_ok=True)
STL.mkdir(exist_ok=True)

# Short inner-race spacer (stub axles; no through-bolt — a long sleeve
# would cross the neighbouring concentric rail on a ramp).
SLEEVE_L = 3.0


def _export(wp, stem: str, also_stl: bool = True):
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
    # 45.5° from vertical, so a true 45° gable or 40° teardrop wall is allowed.
    bad = (nz < -0.7193) & (zc > z_bed + 0.6)
    return float(area[bad].sum())


def export_printables():
    print("Printable parts (print orientation, z=0 on the bed):")
    report = []
    items = [
        (make_tire(), "tire_mr105_tpu", 40, "TPU"),
        (make_cylinder(for_print=True), "puck_cylinder", 8, "PETG"),
        (make_chassis(for_print=True), "carriage_chassis", 8, "PETG"),
        (make_rocker(for_print=True), "carriage_rocker", 8, "PETG"),
        (make_rocker_pad(), "rocker_pad_tpu", 16, "TPU"),
        # (axle_spacer dropped: the plain-shaft yokes need no spacer)
    ]
    for stem in ("puck_body", "puck_body_use"):
        for f in (STEP / f"{stem}.step", STL / f"{stem}.stl"):
            if f.exists():
                f.unlink()
                print(f"  removed stale {f.name}")
    for wp, name, qty, mat in items:
        _, bb = _export(wp, name)
        oh = overhang_mm2(wp)
        report.append((name, qty, bb, oh, mat, float(wp.val().Volume())))
    print()
    for name, qty, bb, oh, mat, vol in report:
        flag = "  ** REVIEW **" if oh > 15.0 else ""
        dens, rate = (1.24, 14.0) if mat == "PETG" else (1.20, 7.0)
        grams = vol / 1000.0 * dens * qty
        hours = vol / 1000.0 / rate * qty
        overflow = ""
        if max(bb.xlen, bb.ylen) > C.BED:
            overflow = "  ** exceeds 290 mm **"
        print(f"  {name:22} x{qty:<3}  bed {bb.xlen:5.1f}×{bb.ylen:5.1f}×{bb.zlen:5.1f}  "
              f"{grams:6.0f} g  {hours:5.1f} h  overhang {oh:6.1f} mm²{flag}{overflow}")
        print(f"    (grams and hours are estimates, {mat})")
    return report


def export_use_and_assembly():
    print("\nUse-orientation parts and assemblies:")
    _export(make_chassis(for_print=False), "carriage_chassis_use", also_stl=False)
    _export(make_rocker(for_print=False), "carriage_rocker_use", also_stl=False)
    _export(make_cylinder(for_print=False), "puck_cylinder_use", also_stl=False)
    _export(make_bearing(), "bearing_MR105", also_stl=False)
    _export(place_deck_collar(0.0), "deck_collar_reference_load", also_stl=False)

    # One carriage at load, as a compound STEP (easier to drop into a viewer)
    print("  building carriage at load ...")
    one = carriage_compound(0.0)
    _export(one, "carriage_assembly_load", also_stl=False)

    # Assembly object (named parts, colours)
    assy = carriage_assembly(0.0)
    assy_path = STEP / "carriage_assembly_load_named.step"
    assy.save(str(assy_path))
    print(f"  carriage_assembly_load_named    {assy_path.stat().st_size/1e3:.0f} kB")

    # Eight carriages on the printed track + weigh frames, if those STEPs exist
    track_ok = all((PARENT_STEP / f"track_{q}.step").exists() for q in P.QUADS)
    weigh_ok = all((WEIGH_STEP / f"weigh_frame_{st['name']}.step").exists()
                   for st in P.STATIONS)
    if not (track_ok and weigh_ok):
        print("  (skipping full-ring STEP: track or weigh frames missing)")
        return

    print("  building 8-puck + track + weigh assembly ...")
    full = cq.Assembly()
    colors = {
        "NE": cq.Color(0.11, 0.54, 0.55, 1.0),
        "NW": cq.Color(0.10, 0.44, 0.50, 1.0),
        "SW": cq.Color(0.14, 0.50, 0.48, 1.0),
        "SE": cq.Color(0.16, 0.46, 0.52, 1.0),
    }
    for q in P.QUADS:
        tr = importers.importStep(str(PARENT_STEP / f"track_{q}.step"))
        full.add(tr, name=f"track_{q}", color=colors[q])
    for st in P.STATIONS:
        wf = importers.importStep(str(WEIGH_STEP / f"weigh_frame_{st['name']}.step"))
        full.add(wf, name=f"weigh_{st['name']}", color=cq.Color(0.77, 0.48, 0.07, 1.0))
        full.add(carriage_assembly(st["proc"]), name=f"puck_{st['name']}")
    out = STEP / "frame_track_weigh_carriages.step"
    # The 8 named carriage assemblies are already cq.Assembly; add() of an
    # Assembly nests it. Save.
    try:
        full.save(str(out))
        print(f"  frame_track_weigh_carriages     {out.stat().st_size/1e3:.0f} kB")
    except Exception as e:
        print(f"  full-ring named assembly failed ({e}); writing a compound instead")
        # Fall back: compound of tracks + weigh + 8 carriage compounds
        body = None
        for q in P.QUADS:
            tr = importers.importStep(str(PARENT_STEP / f"track_{q}.step"))
            body = tr if body is None else body.union(tr)
        for st in P.STATIONS:
            wf = importers.importStep(str(WEIGH_STEP / f"weigh_frame_{st['name']}.step"))
            body = body.union(wf)
            body = body.union(carriage_compound(st["proc"]))
        _export(body, "frame_track_weigh_carriages", also_stl=False)


if __name__ == "__main__":
    export_printables()
    export_use_and_assembly()
    print("done.")
