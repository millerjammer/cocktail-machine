"""Export STEP / STL for the v2.4 deck, drive, and motor mount."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import exporters, importers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parent / "carriage"))

import params as P
import dparams as D
import parts as DP
from parts import (
    make_deck_quadrant, make_spider_yoke,
    make_stool, make_drive_hub, make_motor_mount, make_bearing_spacer,
    make_bearing, make_nema17, make_pulley_20t,
    place_deck_quadrants, place_spider_yokes, place_motor,
    deck_rotating_compound, deck_fixed_compound,
)
import print_check as PC

STEP = HERE / "step"
STL = HERE / "stl"
STEP.mkdir(exist_ok=True)
STL.mkdir(exist_ok=True)
PARENT_STEP = HERE.parent / "step"
WEIGH_STEP = HERE.parent / "weigh" / "step"
CAR_STEP = HERE.parent / "carriage" / "step"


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
    verts, faces = wp.val().tessellate(tol)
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


def bed_fit(xlen, ylen, bed=None):
    """Axis-aligned or rotated fit on the usable square bed.

    Returns (fits, angle_deg, proj_w, proj_h). angle is 0 if it already
    fits axis-aligned. Utilization is proj_w*proj_h / bed^2 after the
    chosen rotation (the axis-aligned packing box, not the part area).
    """
    import math
    bed = D.BED if bed is None else bed
    if xlen <= bed + 1e-6 and ylen <= bed + 1e-6:
        return True, 0.0, xlen, ylen
    best = None
    for i in range(0, 901):
        th = math.radians(i * 0.1)
        pw = xlen * abs(math.cos(th)) + ylen * abs(math.sin(th))
        ph = xlen * abs(math.sin(th)) + ylen * abs(math.cos(th))
        if pw <= bed + 1e-6 and ph <= bed + 1e-6:
            area = pw * ph
            if best is None or area < best[0]:
                best = (area, i * 0.1, pw, ph)
    if best is None:
        return False, None, xlen, ylen
    return True, best[1], best[2], best[3]


def estimate_print(volume_mm3, material="PETG"):
    """Rough filament mass and time. Label results as estimates.

    PETG 1.24 g/cm^3 at ~14 cm^3/h (0.2 mm, 5-6 perimeters, 35 % infill).
    TPU  1.20 g/cm^3 at ~7 cm^3/h (slower, 25 mm/s).
    """
    dens, rate = (1.24, 14.0) if material.upper() == "PETG" else (1.20, 7.0)
    vol_cm3 = volume_mm3 / 1000.0
    grams = vol_cm3 * dens
    hours = vol_cm3 / rate
    return grams, hours


def export_printables():
    print("Printable parts (print orientation, z=0 on the bed):")
    report = []
    items = [
        (make_deck_quadrant(True), "deck_quadrant", 4, "PETG"),
        (make_spider_yoke(True), "spider_yoke", 2, "PETG"),
        (make_stool(True), "bearing_stool", 1, "PETG"),
        (make_drive_hub(True), "drive_hub", 1, "PETG"),
        (make_motor_mount(True), "motor_mount", 1, "PETG"),
        (make_bearing_spacer(True), "bearing_spacer", 1, "PETG"),  # t92: 1.2 mm ring on the inner ring (replaces the V-groove and the old optional shim)
    ]
    stale = [
        "deck_hub_disk", "deck_sector", "spider_arm", "gt2_ring_120t",
        "hall_bracket", "deck_hub_disk_use", "deck_sector_use",
        "gt2_ring_120t_use", "bearing_uxcell_6in",
        # t89u: the floor ring and the idler arm are gone
        "floor_ring", "floor_ring_use", "idler_arm",
        # t92: the optional shim is replaced by the bearing spacer
        "bearing_shim", "bearing_shim_use",
    ]
    for stem in stale:
        for folder in (STEP, STL):
            f = folder / f"{stem}.step" if folder is STEP else folder / f"{stem}.stl"
            # also try the other suffix
        for f in (STEP / f"{stem}.step", STL / f"{stem}.stl"):
            if f.exists():
                f.unlink()
                print(f"  removed stale {f.name}")

    for wp, name, qty, mat in items:
        _, bb = _export(wp, name)
        oh_tot, _ = PC.summarize(name, wp, 0.35)
        oh = oh_tot["OTHER"]
        vol = float(wp.val().Volume())
        grams, hours = estimate_print(vol, mat)
        fits, ang, pw, ph = bed_fit(bb.xlen, bb.ylen)
        report.append((name, qty, bb, oh, vol, grams, hours, fits, ang, pw, ph, mat))
        if not fits:
            print(f"    ** does not fit 290 mm K1 Max usable bed, even on the diagonal **")
        elif ang:
            print(f"    place at {ang:.1f}° on the bed  "
                  f"(projected {pw:.1f}×{ph:.1f} mm)")
    print("\nOverhang / bed / estimate report (times and grams are estimates):")
    for name, qty, bb, oh, vol, grams, hours, fits, ang, pw, ph, mat in report:
        flag = "  ** REVIEW **" if oh > 0.5 else ""
        ori = "axis-aligned" if not ang else f"rotate {ang:.1f}°"
        print(f"  {name:16} x{qty:<3}  {bb.xlen:5.1f}×{bb.ylen:5.1f}×{bb.zlen:5.1f}  "
              f"{ori:16}  util {100*(pw*ph)/(D.BED*D.BED):4.0f}%  "
              f"{grams*qty:6.0f} g  {hours*qty:5.1f} h  "
              f"non-hole overhang {oh:5.1f} mm²{flag}")
    return report


def export_use_and_assembly():
    print("\nUse-orientation parts and assemblies:")
    _export(make_deck_quadrant(False), "deck_quadrant_use", also_stl=False)
    _export(make_spider_yoke(False), "spider_yoke_use", also_stl=False)
    _export(make_stool(False), "bearing_stool_use", also_stl=False)
    _export(make_motor_mount(False), "motor_mount_use", also_stl=False)
    _export(make_bearing_spacer(False), "bearing_spacer_use", also_stl=False)
    _export(make_drive_hub(False), "drive_hub_use", also_stl=False)
    _export(make_bearing(), "bearing_tambee_6in", also_stl=False)
    # Drop the previous uxcell reference solid if it is still on disk.
    for f in (STEP / "bearing_uxcell_6in.step", STL / "bearing_uxcell_6in.stl"):
        if f.exists():
            f.unlink()
            print(f"  removed stale {f.name}")

    _export(make_nema17(), "nema17_17HS4401", also_stl=False)

    # One full deck+drive compound at rot=0
    print("  building deck + drive compound ...")
    rot = deck_rotating_compound(0.0)
    fix = deck_fixed_compound()
    mot, pul = place_motor()
    shapes = rot.solids().vals() + fix.solids().vals() + mot.solids().vals() + pul.solids().vals()
    whole = cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])
    _export(whole, "deck_drive_assembly", also_stl=False)

    # Full machine if the other STEPs exist
    track_ok = all((PARENT_STEP / f"track_{q}.step").exists() for q in P.QUADS)
    weigh_ok = all((WEIGH_STEP / f"weigh_frame_{st['name']}.step").exists()
                   for st in P.STATIONS)
    frame_ok = (PARENT_STEP / "frame_2020_assembly.step").exists()
    car_ok = (CAR_STEP / "carriage_assembly_load.step").exists()
    if not (track_ok and weigh_ok and frame_ok):
        print("  (skipping full-machine STEP: frame, track or weigh missing)")
        return

    print("  building full-machine assembly STEP ...")
    # Named assembly
    assy = cq.Assembly()
    assy.add(importers.importStep(str(PARENT_STEP / "frame_2020_assembly.step")),
             name="frame", color=cq.Color(0.75, 0.78, 0.80, 1.0))
    for q in P.QUADS:
        assy.add(importers.importStep(str(PARENT_STEP / f"track_{q}.step")),
                 name=f"track_{q}", color=cq.Color(0.11, 0.54, 0.55, 1.0))
    assy.add(whole, name="deck_drive", color=cq.Color(0.15, 0.42, 0.55, 1.0))
    # World-placed weigh (the exported STEPs are print-oriented).
    import importlib.util
    sys.path.insert(0, str(HERE.parent / "weigh"))
    import wparams as WW
    wspec = importlib.util.spec_from_file_location(
        "weigh_parts_mod", HERE.parent / "weigh" / "parts.py")
    WP = importlib.util.module_from_spec(wspec)
    wspec.loader.exec_module(WP)
    for st in P.STATIONS:
        kind = "corner" if WW.is_corner(st["name"]) else "side"
        assy.add(WP.make_frame(st, False), name=f"weigh_{st['name']}",
                 color=cq.Color(0.77, 0.48, 0.07, 1.0))
        assy.add(WP.place_base(kind, st), name=f"weigh_base_{st['name']}",
                 color=cq.Color(0.55, 0.35, 0.08, 1.0))
        assy.add(WP.place_cell(st), name=f"cell_{st['name']}",
                 color=cq.Color(0.35, 0.35, 0.38, 1.0))

    if car_ok:
        try:
            cspec = importlib.util.spec_from_file_location(
                "carriage_parts_mod", HERE.parent / "carriage" / "parts.py")
            CP = importlib.util.module_from_spec(cspec)
            sys.path.insert(0, str(HERE.parent / "carriage"))
            cspec.loader.exec_module(CP)
            for st in P.STATIONS:
                assy.add(CP.carriage_compound(st["proc"]), name=f"puck_{st['name']}",
                         color=cq.Color(0.77, 0.48, 0.07, 1.0))
        except Exception as e:
            print(f"  (carriages not added: {e})")
    out = STEP / "full_machine_assembly.step"
    try:
        assy.save(str(out))
        print(f"  full_machine_assembly           {out.stat().st_size/1e3:.0f} kB")
    except Exception as e:
        print(f"  named assembly failed ({e}); writing a compound instead")
        body = whole
        for q in P.QUADS:
            body = body.union(importers.importStep(str(PARENT_STEP / f"track_{q}.step")))
        # Don't fuse everything (OCC drops bodies). Compound:
        shapes = body.solids().vals() if False else whole.solids().vals()
        for q in P.QUADS:
            shapes += importers.importStep(str(PARENT_STEP / f"track_{q}.step")).solids().vals()
        shapes += importers.importStep(str(PARENT_STEP / "frame_2020_assembly.step")).solids().vals()
        for st in P.STATIONS:
            shapes += importers.importStep(str(WEIGH_STEP / f"weigh_frame_{st['name']}.step")).solids().vals()
        _export(cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)]),
                "full_machine_assembly", also_stl=False)


if __name__ == "__main__":
    export_printables()
    export_use_and_assembly()
    print("done.")
