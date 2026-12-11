# Cup puck rev2 (t177–t180): curved two-piece sole

Script: `/tmp/cqenv/bin/python puck_rev2.py`. STEPs in `step/`, renders in `renders/puck_*.png`, estimates in `puck_rev2_print_estimates.csv`.

## Why two pieces
A one-piece puck with a gentle convex bottom cannot print without supports: floor-down, the curve is a shallow downward face; cup-side down, the lightening trench becomes a large ceiling. Splitting at the well floor (z 3.5) lets each half print support-free on the K1 Max, keeps a true Ø70 flat centre patch for a steady load-cell reading, and leaves the sliding surface as one piece — there is no seam or step on the bottom.

Pads and plugs do not change. The pad already has a 0.5 mm top chamfer; the puck now rides over the 1.5 mm pad-to-bore gap (0.5 mm on the plugs) and any slight lip.

## What stayed the same
Ø90 outside, 35.5 mm overall height, same conformal well for the Norme 9 oz cup, same 3.5 mm well floor (cup height on the pad unchanged), same location and drive in the Ø91.2 upper-disc hole.

The unused v24 M5 chassis holes in the floor are gone (they would have opened on the sliding face).

## Curve (axisymmetric — the puck can yaw in the drive hole)
- Ø70 flat centre patch (r 0–35), z = 0. Sits fully on the Ø94 pad with 12 mm of radial margin, even with ±0.6 mm wander in the drive hole, so the puck does not rock and the scale stays steady.
- R 66.25 mm convex blend, tangent to the flat at r 35 and to the edge fillet at r 43.25, z 0.52.
- R 2.0 mm leading/trailing-edge fillet, meets the vertical Ø90 wall at z 2.5.

## Joint
- **3 × M3×10 90° flat-head screws** per puck (ISO 10642 or equivalent). No nuts. Cap is three.
- Sole: Ø3.4 clearance through, 90° countersink Ø6.5 × 2.1 mm deep. The head (≈ Ø6.0 × 1.86) sits 0.2 mm below the sliding face. PCD 66 mm, at 0° / 120° / 240°.
- Body: Ø2.9 blind tap, 8 mm deep plus a 45° cone, in the 10 mm solid joint flange.
- **3 printed locating pins**, Ø4 × 2 mm, on the body, into Ø4.3 × 2.3 mm blind holes in the sole, PCD 72 mm, at 60° / 180° / 300°.
- **Ring key**: r 39.2–40.8, 0.8 mm tongue on the body into a 0.9 × 1.6 mm groove in the sole. The groove is a 1.6 mm-wide bridge on the bed and does not need support.
- Drain holes (same pattern as v24) have a 0.6 mm × 45° chamfer on the sliding face so their rims do not catch.

## Print (PETG, 3 walls, 15% gyroid, 0.2 mm layers, no supports)

| Part | Qty | Size (mm) | Weight | Time | Orientation |
|---|---|---|---|---|---|
| puck_sole_rev2 | 6 | 90 × 90 × 3.5 | 16 g | 0.5 h | joint on the bed, curve up |
| puck_body_rev2 | 6 | 90 × 90 × 34.1 | 49 g | 1.4 h | rim on the bed, pins and taps up |
| **6 pucks total** |  |  | **390 g** | **11.4 h** |  |

The original one-piece v24 cylinder was 62 g / 1.7 h, printed floor-down.

## Files
- `step/puck_sole_rev2.step` — print orientation
- `step/puck_body_rev2.step` — print orientation
- `step/puck_assembled_rev2.step` — in-use orientation, reference only
- `step/puck_cylinder_v24.step` — the replaced original, kept for comparison
- `renders/puck_bottom_section.png` — before/after profile and mid-crossing over the station seam
- `renders/puck_iso_assembled.png`, `renders/puck_iso_exploded.png`
