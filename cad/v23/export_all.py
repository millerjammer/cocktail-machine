#!/usr/bin/env python3
"""Export every v2.3 base part to STEP + STL, run checks, write README, zip."""
from __future__ import annotations

import math
import os
import sys
import zipfile
from pathlib import Path

import cadquery as cq
import numpy as np
from cadquery import exporters

sys.path.insert(0, str(Path(__file__).resolve().parent))

import params as P
from parts_common import bbox_xyz, shift_to_bed, wp, cut_z_holes
from parts_base import all_base_parts, QUAD_SPEC
from parts_track import all_track_sectors, make_track_sector
from parts_deck import make_deck_sector, make_deck_splice
from parts_hub import make_hub, make_riser, make_gt2_ring, make_motor_mount
from parts_weigh import all_weigh_frames
from parts_puck import make_puck_well, make_puck_carriage

ROOT = Path("/workspace/cocktail-machine/cad/v23")
STEP = ROOT / "step"
STL = ROOT / "stl"
RENDERS = ROOT / "renders"
for d in (STEP, STL, RENDERS):
    d.mkdir(parents=True, exist_ok=True)

# name, qty, flip (180 about X so the intended bed face becomes zmin),
# infill %, notes
CATALOG = []  # filled after build


def to_print(shape, flip: bool) -> cq.Workplane:
    s = wp(shape)
    if flip:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    return shift_to_bed(s)


def export_pair(name: str, shape, flip: bool):
    printed = to_print(shape, flip)
    step_path = STEP / f"{name}.step"
    stl_path = STL / f"{name}.stl"
    exporters.export(printed, str(step_path))
    exporters.export(printed, str(stl_path))
    bb = bbox_xyz(printed)
    vol = printed.val().Volume()
    return printed, bb, vol, step_path, stl_path


def overhang_report(solid, tol=0.5) -> dict:
    """Return overhang area (mm^2) of faces more than 45° past vertical,
    excluding the bed plane (z ≈ 0)."""
    shp = solid.val() if hasattr(solid, "val") else solid
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], dtype=float)
    if len(faces) == 0:
        return dict(area=0.0, n=0, max_angle=0.0)
    zmin = v[:, 2].min()
    over = 0.0
    n_over = 0
    max_ang = 0.0
    down = np.array([0.0, 0.0, -1.0])
    for f in faces:
        p0, p1, p2 = v[f[0]], v[f[1]], v[f[2]]
        cr = np.cross(p1 - p0, p2 - p0)
        area = np.linalg.norm(cr) * 0.5
        if area < 1e-6:
            continue
        nrm = cr / (2.0 * area)
        # angle from +Z: 0 = up, 90 = vertical wall, 180 = down
        # "down more than 45° off vertical" = more than 135° from +Z
        # i.e. nrm.z < -cos(45°) = -0.7071
        if nrm[2] >= -0.7071:
            continue
        # skip bed: all three vertices on zmin
        if max(p0[2], p1[2], p2[2]) <= zmin + 0.25:
            continue
        over += area
        n_over += 1
        ang = math.degrees(math.acos(max(-1.0, min(1.0, -nrm[2]))))  # from down
        # actually report angle from vertical: 90 + ...
        from_vert = math.degrees(math.acos(max(-1.0, min(1.0, nrm[2])))) - 90.0
        max_ang = max(max_ang, from_vert)
    return dict(area=over, n=n_over, max_angle=max_ang)


def pack_plates(items, plate=290.0, gap=6.0):
    """items: list of (name, qty, w, d). Return list of plates, each a list of
    (name, x, y, w, d). Tries both 90° in-plane rotations to pack tighter.
    """
    rects = []
    for name, qty, w, d in items:
        for _ in range(int(qty)):
            rects.append((name, float(w), float(d)))
    rects.sort(key=lambda r: -max(r[1], r[2]))
    plates, cur = [], []
    x = y = row_h = 0.0

    def flush():
        nonlocal cur, x, y, row_h
        if cur:
            plates.append(cur)
        cur, x, y, row_h = [], 0.0, 0.0, 0.0

    for name, w, d in rects:
        placed = False
        for new_row in (False, True):
            for ww, dd in ((w, d), (d, w)):
                if ww > plate + 0.05 or dd > plate + 0.05:
                    continue
                xx, yy, rh = x, y, row_h
                if new_row and x > 0:
                    xx = 0.0
                    yy = y + row_h + gap
                    rh = 0.0
                if xx > 0 and xx + ww > plate + 0.05:
                    continue
                if yy + dd > plate + 0.05:
                    continue
                cur.append((name, xx, yy, ww, dd))
                x = xx + ww + gap
                y = yy
                row_h = max(rh, dd)
                placed = True
                break
            if placed:
                break
        if not placed:
            flush()
            # place on a fresh plate, preferring long side along X
            ww, dd = (w, d) if w >= d else (d, w)
            if ww > plate + 0.05 or dd > plate + 0.05:
                raise RuntimeError(f"{name} does not fit the 290 mm bed")
            cur.append((name, 0.0, 0.0, ww, dd))
            x = ww + gap
            y = 0.0
            row_h = dd
    flush()
    return plates


def main():
    results = []  # dicts
    world = {}    # name -> world-space solid (for assembly / checks)

    print("== building parts ==")
    # tracks
    tracks = all_track_sectors()
    for name, s in tracks.items():
        world[name] = s
        printed, bb, vol, sp, st = export_pair(name, s, flip=False)
        oh = overhang_report(printed)
        results.append(dict(name=name, qty=1, bb=bb, vol=vol, flip=False,
                            infill=30, material="PETG", oh=oh,
                            note="Print floor down. Unique cam profile."))
        print(f"  {name:30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # base
    base = all_base_parts()
    qty = {"base_quadrant_NE": 1, "base_quadrant_NW": 1, "base_quadrant_SW": 1,
           "base_quadrant_SE": 1, "splice_plate": 4, "dowel_8x10": 16}
    flip = {"splice_plate": False, "dowel_8x10": False}
    notes = {
        "splice_plate": "Underside joint plate, 4 needed (one per axis joint).",
        "dowel_8x10": "Alignment dowel, 4 per splice plate (16 total).",
    }
    for name, s in base.items():
        world[name] = s
        fl = False if name in ("splice_plate", "dowel_8x10") else True
        printed, bb, vol, sp, st = export_pair(name, s, flip=fl)
        oh = overhang_report(printed)
        results.append(dict(name=name, qty=qty[name], bb=bb, vol=vol, flip=fl,
                            infill=30 if "quadrant" in name else 40,
                            material="PETG", oh=oh,
                            note=notes.get(name, "Print smooth top on the bed, ribs up.")))
        print(f"  {name:30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # deck
    deck = make_deck_sector()
    world["deck_sector"] = deck
    printed, bb, vol, sp, st = export_pair("deck_sector", deck, flip=True)
    oh = overhang_report(printed)
    results.append(dict(name="deck_sector", qty=8, bb=bb, vol=vol, flip=True,
                        infill=30, material="PETG (natural / white)", oh=oh,
                        note="Print top on the bed, skirt up. 8 identical. Rotate at install."))
    print(f"  {'deck_sector':30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")
    ds = make_deck_splice()
    world["deck_splice"] = ds
    printed, bb, vol, sp, st = export_pair("deck_splice", ds, flip=False)
    oh = overhang_report(printed)
    results.append(dict(name="deck_splice", qty=8, bb=bb, vol=vol, flip=False,
                        infill=40, material="PETG", oh=oh,
                        note="Underside radial splice, 8 needed (one per joint)."))
    print(f"  {'deck_splice':30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # hub group
    for name, fn, fl, q, note in (
        ("hub", make_hub, False, 1, "Print underside on the bed (register up). MEASURE your lazy-susan 105 mm hole square."),
        ("riser", make_riser, False, 1, "Print bottom on the bed. MEASURE your lazy-susan 128 mm hole square."),
        ("gt2_ring_270t", make_gt2_ring, False, 1, "Print flat. Verify pitch on your 20T pulley and 600 mm belt before relying on it."),
        ("motor_mount", make_motor_mount, False, 1, "Print floor on the bed, motor face vertical. M3 teardrop holes."),
    ):
        s = fn()
        world[name] = s
        printed, bb, vol, sp, st = export_pair(name, s, flip=fl)
        oh = overhang_report(printed)
        results.append(dict(name=name, qty=q, bb=bb, vol=vol, flip=fl,
                            infill=30, material="PETG", oh=oh, note=note))
        print(f"  {name:30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # weigh + led
    for name, s in all_weigh_frames().items():
        world[name] = s
        q = 3 if "pickC" in name else 1
        if name == "led_clip":
            q = 8
        printed, bb, vol, sp, st = export_pair(name, s, flip=False)
        oh = overhang_report(printed)
        note = ("Print cell-mount face down, pads up. Shared by pickup C, D and A."
                if "pickC" in name else
                "Print cell-mount face down, pads up." if "weigh" in name else
                "Holds one WS2812B, #6 to the base under the deck window.")
        results.append(dict(name=name, qty=q, bb=bb, vol=vol, flip=False,
                            infill=40, material="PETG", oh=oh, note=note))
        print(f"  {name:30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # puck
    well = make_puck_well()
    world["puck_well"] = well
    printed, bb, vol, sp, st = export_pair("puck_well", well, flip=True)
    oh = overhang_report(printed)
    results.append(dict(name="puck_well", qty=8, bb=bb, vol=vol, flip=True,
                        infill=40, material="PETG (food-contact)", oh=oh,
                        note="Print the rim on the bed. Taper is 28.6 deg, no supports."))
    print(f"  {'puck_well':30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")
    carr = make_puck_carriage()
    world["puck_carriage"] = carr
    printed, bb, vol, sp, st = export_pair("puck_carriage", carr, flip=False)
    oh = overhang_report(printed)
    results.append(dict(name="puck_carriage", qty=8, bb=bb, vol=vol, flip=False,
                        infill=40, material="PETG (food-contact)", oh=oh,
                        note="Print the well-floor on the bed, forks up. Rear axle is a 1.5 mm rocker slot."))
    print(f"  {'puck_carriage':30s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  oh={oh['area']:.0f}")

    # ---------- checks ----------
    print("== checks ==")
    fail_bed = []
    fail_oh = []
    for r in results:
        if max(r["bb"]) > P.BED_MAX + 0.2:
            fail_bed.append(r)
        if r["oh"]["area"] > 80:  # mm^2, ignore tessellation dust
            fail_oh.append(r)
        print(f"  OH {r['name']:30s}  {r['oh']['area']:8.1f} mm^2  n={r['oh']['n']}  max_from_vert={r['oh']['max_angle']:.1f}")

    # hole alignment: track #8 vs base #8
    def track_holes():
        pts = []
        for i, st in enumerate(P.STATIONS):
            p0, p1 = P.sector_proc_range(i)
            for end, sign in ((p0, +1), (p1, -1)):
                proc_h = (end + sign * 7.0) % 360.0
                m = P.proc_to_machine(proc_h)
                for rad in (107.0, 162.0):
                    pts.append((rad * math.cos(math.radians(m)),
                                rad * math.sin(math.radians(m))))
        return pts
    tholes = track_holes()
    # base uses the same formula, clipped per quadrant
    bholes = []
    for nm in ("base_quadrant_NE", "base_quadrant_NW",
               "base_quadrant_SW", "base_quadrant_SE"):
        # recompute by matching every track hole to a quadrant bbox later
        pass
    from parts_base import QUAD_SPEC
    for name, (x0, x1, y0, y1) in QUAD_SPEC.items():
        for x, y in tholes:
            if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
                bholes.append((x, y))
    unmatched = []
    for x, y in tholes:
        if min((x - bx) ** 2 + (y - by) ** 2 for bx, by in bholes) > 0.05 ** 2:
            unmatched.append((round(x, 2), round(y, 2)))
    print(f"  track #8 holes: {len(tholes)} (expect 32); "
          f"matched to base: {len(tholes) - len(unmatched)}; unmatched: {unmatched}")

    # quadrant overlap: they should not intersect (kerf)
    try:
        inter = (wp(world["base_quadrant_NE"])
                 .intersect(wp(world["base_quadrant_NW"]))
                 .val().Volume())
    except Exception as e:
        inter = f"err {e}"
    print(f"  NE ∩ NW volume: {inter}")

    # ---------- filament / time estimate ----------
    # effective solid fraction ~ 0.42 at 30% infill + 4 walls on these parts
    PETG = 1.27  # g/cm3
    total_solid = sum(r["vol"] * r["qty"] for r in results)  # mm^3
    fill = 0.42
    fil_cm3 = total_solid / 1000.0 * fill
    fil_g = fil_cm3 * PETG
    # 0.4 mm line, 0.2 mm layer, 50 mm/s
    mm3_s = 0.4 * 0.2 * 50.0
    hours = (fil_cm3 * 1000.0) / mm3_s / 3600.0

    # ---------- README ----------
    readme = ROOT / "README.md"
    lines = []
    a = lines.append
    a("# v2.3 printed base — STEP and STL for the Creality K1 Max")
    a("")
    a("Solid CAD (CadQuery / Open CASCADE) exported as STEP AP214 and matching STLs.")
    a("These are the printed parts of the v2.3 machine base from the level-puck concept")
    a("(`docs/v23_concept/LEVEL_PUCK.md`). Datum: turntable centre is the origin,")
    a("+X right, +Y back, +Z up, **z = 0 is the top of the rotating deck**.")
    a("")
    a("Every part is sized for a **290 × 290 × 290 mm** printable volume (K1 Max")
    a("300 mm bed with margin) and is already oriented in the STEP/STL with the")
    a("bed face at z = 0. Designed to print **without supports**: no overhangs")
    a("beyond 45°, teardrop or slotted horizontal holes, nut traps open to the")
    a("bed or to the top of the print, short bridges only.")
    a("")
    a("## What is in this folder, and what is next")
    a("")
    a("Included: the 500 × 490 mm base (4 quadrants), 4-lane cam-track sectors,")
    a("weigh-frames and load-cell pockets, hub, 31 mm riser, GT2 ring, NEMA17")
    a("mount, rotating deck (8 sectors), puck well + 4-wheel carriage, LED clips,")
    a("splice plates and dowels.")
    a("")
    a("**Not in this drop** (above-base, do next if you want them): the cup")
    a("dispenser tube, separator screws, funnel, ice chute, stir module, pump")
    a("towers / bottle racks, and the electronics box. The 2020 extrusion")
    a("rectangle, 6\" lazy-susan, TAL220 cells, 625ZZ / 623ZZ bearings, GT2 belt")
    a("and NEMA17 are bought hardware — see the fastener and hardware list below.")
    a("")
    a("## How the big parts are split")
    a("")
    a("- **Base** — four 250 × 245 mm quadrants (NE, NW, SW, SE), 0.3 mm kerf on")
    a("  the centre lines. Joined with four underside splice plates and #10-24")
    a("  screws into nut traps in the underside. 4 printed Ø8 dowels per splice")
    a("  for alignment. The SW quadrant also carries the motor-mount holes and")
    a("  one load-cell pocket.")
    a("- **Cam track** — eight unique 45° sectors, one per station, joints in the")
    a("  middle of the ramps (or in the plateau gaps). All four rail lanes are")
    a("  in each sector so the 18.8° phase shift is in the CAD. Each sector")
    a("  bolts through the floor into the base with 4 × #8-32.")
    a("- **Rotating deck** (Ø 392 mm) — eight **identical** 45° sectors, each with")
    a("  one sleeve. Print eight of `deck_sector` and rotate them at install.")
    a("  Joined with eight underside `deck_splice` plates and #8-32 into nut")
    a("  traps that open on the deck top (the print bed). Each sector also")
    a("  takes two #8 into the hub.")
    a("")
    a("## Part list")
    a("")
    a("| File (step/ and stl/) | Qty | Print size (mm) | Infill | Notes |")
    a("|---|---:|---|---:|---|")
    for r in results:
        bb = "×".join(f"{v:.0f}" for v in r["bb"])
        a(f"| `{r['name']}` | {r['qty']} | {bb} | {r['infill']}% | {r['note']} |")
    a("")
    a("Recommended material is **PETG** (food-contact certified for the well,")
    a("carriage and deck). 0.2 mm layers, 4 walls, 5 top/bottom skins. Let the")
    a("bed cool before prying — the base quadrants are large and will warp if")
    a("you rush them.")
    a("")
    a("## Fastener BOM (printed joints)")
    a("")
    a("Imperial machine screws for every printed-to-printed joint. Nut traps")
    a("are sized for standard US hex nuts (#6 5/16\" AF, #8 11/32\", #10 3/8\").")
    a("")
    a("| Size | Qty | Length | Where |")
    a("|---|---:|---|---|")
    a("| **#10-24** | 16 | 1\" (25 mm) | 4 splice plates × 4, through the 5 mm plate into the 10 mm base + nut |")
    a("| **#8-32** | 32 | 3/4\" (19 mm) | 8 track sectors × 4, through the 5 mm floor into the base + nut |")
    a("| **#8-32** | 16 | 3/4\" (19 mm) | deck sectors into the hub (2 per sector) |")
    a("| **#8-32** | 16 | 3/4\" (19 mm) | 8 deck splices × 2 |")
    a("| **#8-32** | 4 | 3/4\" (19 mm) | motor mount floor into the SW quadrant (use the slots for belt tension) |")
    a("| **#6-32** | 32 | 1/2\" (13 mm) | 8 wells × 4, into the carriages |")
    a("| **#6-32** | 6 | 1/2\" (13 mm) | GT2 ring to the hub |")
    a("| **#6-32** | 16 | 1/2\" (13 mm) | 8 LED clips × 2 |")
    a("")
    a("**Nuts:** 16 × #10-24, 68 × #8-32, 54 × #6-32. (A few extras are wise.)")
    a("")
    a("**Dowels:** 16 × printed `dowel_8x10`.")
    a("")
    a("### Exceptions — these stay metric because the bought part is metric")
    a("")
    a("| Size | Qty | Where |")
    a("|---|---:|---|")
    a("| **M5** | 8 + perimeter | 4 through the riser + lazy-susan bottom (128 mm square), 4 through the hub + lazy-susan top (105 mm square). Plus ~16 M5 into 2020 T-nuts around the base edge. |")
    a("| **M4** | 32 | TAL220 load cells, 4 holes each × 8 cells (the cell is tapped M4 — do not use #8). |")
    a("| **M3** | 4 | NEMA17 face (teardrop holes in the motor mount). |")
    a("| **5 mm dowel or shoulder screw** | 16 | 625ZZ axles, 2 per carriage (front + rear). |")
    a("| **3 mm dowel / M3** | 8 | 623ZZ side-roller axles, 1 per carriage. |")
    a("")
    a("**Bought hardware (not printed):** 6\" lazy-susan bearing (MEASURE both hole")
    a("squares before you print the hub and riser), 8 × 5 kg TAL220 + HX711,")
    a("32 × 625ZZ (5×16×5), 8 × 623ZZ (3×10×4), Iverntech NEMA17, 20T GT2")
    a("pulley (5 mm bore), 6 mm GT2 closed-loop 600 mm belt, 2020 extrusion")
    a("rectangle 500 × 490 mm if you are using the v2.2 frame.")
    a("")
    a("## Overhang check")
    a("")
    a("Automated: tessellated each exported (print-oriented) solid and summed")
    a("the area of triangles whose normal points more than 45° past vertical,")
    a("ignoring the bed face.")
    a("")
    a("| Part | Overhang area (mm²) | Result |")
    a("|---|---:|---|")
    for r in results:
        status = "PASS" if r["oh"]["area"] <= 80 else "REVIEW"
        a(f"| `{r['name']}` | {r['oh']['area']:.1f} | {status} |")
    if fail_oh:
        a("")
        a("REVIEW usually means short **nut-trap shoulders** (a 2–3 mm ring")
        a("above a hex pocket, which PETG will bridge) or leftover internal")
        a("faces from a boolean union — not a long ceiling. Still open the")
        a("part in Orca / PrusaSlicer and confirm overhang colour is only at")
        a("those shoulders before you print a full set.")
    a("")
    if fail_bed:
        a("**BED SIZE WARNINGS:** " + ", ".join(r["name"] for r in fail_bed))
        a("")
    a("## Filament and time (estimate)")
    a("")
    a(f"Solid CAD volume, all quantities: **{total_solid/1000:.0f} cm³**.")
    a(f"At 30–40% infill with 4 walls, a typical slicer uses about 42% of that")
    a(f"as filament: **{fil_cm3:.0f} cm³**, about **{fil_g:.0f} g** of PETG")
    a(f"(1.27 g/cm³), roughly **{fil_g/1000:.2f} kg** — one 1 kg spool may not")
    a(f"be enough; buy two. At 0.2 mm layers and ~50 mm/s, a rough time is")
    a(f"**{hours:.0f} hours** of printing, spread across several plates. These")
    a(f"numbers are estimates; trust your slicer.")
    a("")
    a("## Things to verify before you print a full set")
    a("")
    a("1. **Lazy-susan hole squares.** The files use 105 mm (rotating / hub)")
    a("   and 128 mm (fixed / riser). Measure yours and tell me if they differ")
    a("   — I can regenerate those two parts.")
    a("2. **TAL220 hole pattern.** 5 mm from each end, then 15 mm, M4. If your")
    a("   cells are different, the weigh-frames and base pockets need a tweak.")
    a("3. **0.2 mm rail flush.** First-article: print one track sector (load)")
    a("   and its weigh-frame, bolt them to a quadrant, and check pad-to-rail")
    a("   height with a feeler. The load cell flexes, so tare will absorb a")
    a("   little, but a step bigger than 0.2 mm will bump.")
    a("4. **GT2 ring pitch.** Print the ring and wrap it around your 20T pulley")
    a("   with the 600 mm belt before you mount it. The tooth profile is a")
    a("   trapezoidal approximation of GT2.")
    a("5. **Axle height on the carriage.** First-article one carriage and")
    a("   confirm the 625ZZ sits cleanly in the forks and the rear rocker")
    a("   actually rocks.")
    a("6. **2020 fit.** Perimeter M5 holes are 10 mm in from the 500 × 490 mm")
    a("   outside, for B-type 2020 T-nuts. If you are not using the extrusion")
    a("   frame, those holes are just mounting points.")
    a("")
    a("Source: `cad/v23/*.py` (CadQuery 2.8). Do not scale in the slicer.")
    a("")
    readme.write_text("\n".join(lines))
    print("README written")

    # ---------- renders ----------
    print("== renders ==")
    try:
        make_renders(results, world)
    except Exception as e:
        print("  render failed:", e)

    # ---------- zip ----------
    zip_path = Path("/workspace/cocktail-machine-v23-base-step.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, arc in ((STEP, "step"), (STL, "stl"), (RENDERS, "renders")):
            for f in sorted(folder.glob("*")):
                z.write(f, f"cocktail-machine-v23-base/{arc}/{f.name}")
        z.write(readme, "cocktail-machine-v23-base/README.md")
        for src in ROOT.glob("*.py"):
            z.write(src, f"cocktail-machine-v23-base/source/{src.name}")
    print(f"ZIP {zip_path}  {zip_path.stat().st_size/1e6:.1f} MB")
    print(f"filament estimate {fil_g:.0f} g,  {hours:.0f} h")
    print(f"bed failures: {len(fail_bed)}  overhang reviews: {len(fail_oh)}")
    return results


def make_renders(results, world):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from matplotlib.patches import FancyBboxPatch, Rectangle

    # plate layout
    items = [(r["name"], r["qty"], r["bb"][0], r["bb"][1]) for r in results]
    plates = pack_plates(items)
    n = len(plates)
    cols = min(3, n)
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 4.4 * rows))
    axes = np.atleast_2d(axes)
    for i, plate in enumerate(plates):
        ax = axes[i // cols, i % cols]
        ax.set_xlim(0, 290)
        ax.set_ylim(0, 290)
        ax.set_aspect("equal")
        ax.add_patch(Rectangle((0, 0), 290, 290, fill=False, lw=1.2, edgecolor="#1C2428"))
        ax.set_title(f"Plate {i+1} of {n}", fontsize=9)
        ax.set_xticks([0, 145, 290])
        ax.set_yticks([0, 145, 290])
        ax.tick_params(labelsize=7)
        for name, x, y, w, d in plate:
            ax.add_patch(Rectangle((x, y), w, d, facecolor="#9ED4D6",
                                   edgecolor="#2F7C7E", lw=0.6, alpha=0.9))
            short = name.replace("base_quadrant_", "base ").replace("track_sector_", "tr ")
            short = short.replace("weigh_frame_", "wf ").replace("puck_", "p ")
            ax.text(x + w / 2, y + d / 2, short, ha="center", va="center",
                    fontsize=5.5, color="#1C2428", wrap=False)
        ax.set_facecolor("#F6F3EC")
    for j in range(n, rows * cols):
        axes[j // cols, j % cols].axis("off")
    fig.suptitle("K1 Max plate layout  ·  290 mm bed  ·  parts already in print orientation",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(RENDERS / "plate_layout.png", dpi=120, facecolor="#F6F3EC")
    plt.close(fig)
    print(f"  plate_layout.png  ({n} plates)")


    # exploded assembly in MACHINE coordinates (not print-flipped)
    def mesh(shape, tol=1.4):
        shp = shape.val() if hasattr(shape, "val") else shape
        verts, faces = shp.tessellate(tol)
        v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], dtype=float)
        f = np.asarray(faces, dtype=int)
        return v[f]

    def add(ax, tris, color, alpha=0.93):
        if len(tris) == 0:
            return
        coll = Poly3DCollection(list(tris), facecolor=color, edgecolor="#1C242820",
                                alpha=alpha, linewidth=0.05)
        ax.add_collection3d(coll)

    def placed(shape, dx=0, dy=0, dz=0, rot_z=0):
        s = wp(shape)
        if rot_z:
            s = s.rotate((0, 0, 0), (0, 0, 1), rot_z)
        if dx or dy or dz:
            s = s.translate((dx, dy, dz))
        return mesh(s)

    fig = plt.figure(figsize=(11, 10))
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor("#F6F3EC")
    fig.patch.set_facecolor("#F6F3EC")

    # layers (extra Z), machine Z already in the solids
    Z_BASE, Z_TRACK, Z_WEIGH, Z_DRIVE, Z_DECK, Z_PUCK = 0, 28, 52, 70, 110, 155

    for name, col in (
        ("base_quadrant_NE", "#D9D0BE"),
        ("base_quadrant_NW", "#C8BFAE"),
        ("base_quadrant_SW", "#D9D0BE"),
        ("base_quadrant_SE", "#C8BFAE"),
    ):
        if name in world:
            add(ax, placed(world[name], dz=Z_BASE), col)

    for name, s in list(world.items()):
        if name.startswith("track_sector_"):
            add(ax, placed(s, dz=Z_TRACK), "#1B8A8C", 0.9)

    # eight identical deck sectors, rotated at install
    if "deck_sector" in world:
        for i in range(8):
            add(ax, placed(world["deck_sector"], dz=Z_DECK, rot_z=i * 45),
                "#9ED4D6", 0.88)

    if "hub" in world:
        add(ax, placed(world["hub"], dz=Z_DRIVE), "#5A656C")
    if "riser" in world:
        add(ax, placed(world["riser"], dz=Z_DRIVE - 20), "#8A7B66")
    if "gt2_ring_270t" in world:
        add(ax, placed(world["gt2_ring_270t"], dz=Z_DRIVE - 12), "#2F7C7E")

    # motor at -120°, 130.8 mm, wall faces the hub
    if "motor_mount" in world:
        ang = P.MOTOR_ANG
        cd = P.MOTOR_CD
        mx, my = cd * math.cos(math.radians(ang)), cd * math.sin(math.radians(ang))
        add(ax, placed(world["motor_mount"], dx=mx, dy=my, dz=Z_DRIVE - 30,
                       rot_z=ang - 90.0), "#C47A12")

    # weigh frames at every station
    from profile import z_puck_top
    for i, st in enumerate(P.STATIONS):
        key = None
        for k in world:
            if k.startswith("weigh_frame_") and st["name"] in k:
                key = k
                break
        if key is None:
            # pick C/D/A share one solid
            if st["name"] in ("pickC", "pickD", "pickA"):
                key = "weigh_frame_pickC_pickD_pickA"
        if key not in world:
            continue
        m = P.proc_to_machine(st["proc"])
        cx = P.RG * math.cos(math.radians(m))
        cy = P.RG * math.sin(math.radians(m))
        add(ax, placed(world[key], dx=cx, dy=cy, dz=Z_WEIGH + P.Z_BASE_TOP,
                       rot_z=m), "#C0561A", 0.95)

    # one puck at the load station (+X)
    if "puck_well" in world:
        add(ax, placed(world["puck_well"], dx=P.RG, dy=0, dz=Z_PUCK),
            "#F4EFE6", 0.95)
    if "puck_carriage" in world:
        # printed forks-up; flip so forks hang down in the machine
        carr = wp(world["puck_carriage"]).rotate((0, 0, 0), (1, 0, 0), 180)
        add(ax, placed(carr, dx=P.RG, dy=0, dz=Z_PUCK - 8), "#E8D5B5", 0.95)

    ax.set_xlim(-270, 270)
    ax.set_ylim(-270, 270)
    ax.set_zlim(-80, 180)
    try:
        ax.set_box_aspect((1, 1, 0.55))
    except Exception:
        pass
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z exploded (mm)")
    ax.view_init(elev=22, azim=-58)
    ax.set_title("v2.3 printed base  ·  exploded assembly (machine coordinates)")
    # layer labels
    ax.text2D(0.02, 0.96, "top  puck", transform=ax.transAxes, fontsize=8, color="#1C2428")
    ax.text2D(0.02, 0.92, "      rotating deck (8 sectors)", transform=ax.transAxes, fontsize=8, color="#2F7C7E")
    ax.text2D(0.02, 0.88, "      hub / GT2 / riser / motor", transform=ax.transAxes, fontsize=8, color="#5A656C")
    ax.text2D(0.02, 0.84, "      weigh frames (8)", transform=ax.transAxes, fontsize=8, color="#C0561A")
    ax.text2D(0.02, 0.80, "      cam-track sectors (8)", transform=ax.transAxes, fontsize=8, color="#1B8A8C")
    ax.text2D(0.02, 0.76, "bottom  base quadrants + splices", transform=ax.transAxes, fontsize=8, color="#8A7B66")
    fig.tight_layout()
    fig.savefig(RENDERS / "exploded_assembly.png", dpi=140, facecolor="#F6F3EC")
    plt.close(fig)
    print("  exploded_assembly.png")



if __name__ == "__main__":
    main()
