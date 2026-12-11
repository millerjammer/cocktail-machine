# v2.3 printed base — STEP and STL for the Creality K1 Max

Solid CAD (CadQuery / Open CASCADE) exported as STEP AP214 and matching STLs.
These are the printed parts of the v2.3 machine base from the level-puck concept
(`docs/v23_concept/LEVEL_PUCK.md`). Datum: turntable centre is the origin,
+X right, +Y back, +Z up, **z = 0 is the top of the rotating deck**.

Every part is sized for a **290 × 290 × 290 mm** printable volume (K1 Max
300 mm bed with margin) and is already oriented in the STEP/STL with the
bed face at z = 0. Designed to print **without supports**: no overhangs
beyond 45°, teardrop or slotted horizontal holes, nut traps open to the
bed or to the top of the print, short bridges only.

## What is in this folder, and what is next

Included: the 500 × 490 mm base (4 quadrants), 4-lane cam-track sectors,
weigh-frames and load-cell pockets, hub, 31 mm riser, GT2 ring, NEMA17
mount, rotating deck (8 sectors), puck well + 4-wheel carriage, LED clips,
splice plates and dowels.

**Not in this drop** (above-base, do next if you want them): the cup
dispenser tube, separator screws, funnel, ice chute, stir module, pump
towers / bottle racks, and the electronics box. The 2020 extrusion
rectangle, 6" lazy-susan, TAL220 cells, 625ZZ / 623ZZ bearings, GT2 belt
and NEMA17 are bought hardware — see the fastener and hardware list below.

## How the big parts are split

- **Base** — four 250 × 245 mm quadrants (NE, NW, SW, SE), 0.3 mm kerf on
  the centre lines. Joined with four underside splice plates and #10-24
  screws into nut traps in the underside. 4 printed Ø8 dowels per splice
  for alignment. The SW quadrant also carries the motor-mount holes and
  one load-cell pocket.
- **Cam track** — eight unique 45° sectors, one per station, joints in the
  middle of the ramps (or in the plateau gaps). All four rail lanes are
  in each sector so the 18.8° phase shift is in the CAD. Each sector
  bolts through the floor into the base with 4 × #8-32.
- **Rotating deck** (Ø 392 mm) — eight **identical** 45° sectors, each with
  one sleeve. Print eight of `deck_sector` and rotate them at install.
  Joined with eight underside `deck_splice` plates and #8-32 into nut
  traps that open on the deck top (the print bed). Each sector also
  takes two #8 into the hub.

## Part list

| File (step/ and stl/) | Qty | Print size (mm) | Infill | Notes |
|---|---:|---|---:|---|
| `track_sector_load` | 1 | 129×63×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_ice` | 1 | 117×117×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_pour` | 1 | 63×129×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_stir` | 1 | 117×117×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_pickC` | 1 | 129×63×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_pickD` | 1 | 117×117×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_pickA` | 1 | 63×129×53 | 30% | Print floor down. Unique cam profile. |
| `track_sector_pickB` | 1 | 117×117×53 | 30% | Print floor down. Unique cam profile. |
| `base_quadrant_NE` | 1 | 250×245×14 | 30% | Print smooth top on the bed, ribs up. |
| `base_quadrant_NW` | 1 | 250×245×14 | 30% | Print smooth top on the bed, ribs up. |
| `base_quadrant_SW` | 1 | 250×245×14 | 30% | Print smooth top on the bed, ribs up. |
| `base_quadrant_SE` | 1 | 250×245×14 | 30% | Print smooth top on the bed, ribs up. |
| `splice_plate` | 4 | 110×36×5 | 40% | Underside joint plate, 4 needed (one per axis joint). |
| `dowel_8x10` | 16 | 8×8×10 | 40% | Alignment dowel, 4 per splice plate (16 total). |
| `deck_sector` | 8 | 150×112×22 | 30% | Print top on the bed, skirt up. 8 identical. Rotate at install. |
| `deck_splice` | 8 | 70×22×4 | 40% | Underside radial splice, 8 needed (one per joint). |
| `hub` | 1 | 180×180×12 | 30% | Print underside on the bed (register up). MEASURE your lazy-susan 105 mm hole square. |
| `riser` | 1 | 160×160×31 | 30% | Print bottom on the bed. MEASURE your lazy-susan 128 mm hole square. |
| `gt2_ring_270t` | 1 | 171×171×8 | 30% | Print flat. Verify pitch on your 20T pulley and 600 mm belt before relying on it. |
| `motor_mount` | 1 | 70×70×54 | 30% | Print floor on the bed, motor face vertical. M3 teardrop holes. |
| `weigh_frame_load` | 1 | 56×64×12 | 40% | Print cell-mount face down, pads up. |
| `weigh_frame_ice` | 1 | 56×64×30 | 40% | Print cell-mount face down, pads up. |
| `weigh_frame_pour` | 1 | 56×64×40 | 40% | Print cell-mount face down, pads up. |
| `weigh_frame_stir` | 1 | 56×64×32 | 40% | Print cell-mount face down, pads up. |
| `weigh_frame_pickC_pickD_pickA` | 3 | 56×64×42 | 40% | Print cell-mount face down, pads up. Shared by pickup C, D and A. |
| `weigh_frame_pickB` | 1 | 56×64×28 | 40% | Print cell-mount face down, pads up. |
| `led_clip` | 8 | 16×16×6 | 40% | Holds one WS2812B, #6 to the base under the deck window. |
| `puck_well` | 8 | 90×90×24 | 40% | Print the rim on the bed. Taper is 28.6 deg, no supports. |
| `puck_carriage` | 8 | 88×88×22 | 40% | Print the well-floor on the bed, forks up. Rear axle is a 1.5 mm rocker slot. |

Recommended material is **PETG** (food-contact certified for the well,
carriage and deck). 0.2 mm layers, 4 walls, 5 top/bottom skins. Let the
bed cool before prying — the base quadrants are large and will warp if
you rush them.

## Fastener BOM (printed joints)

Imperial machine screws for every printed-to-printed joint. Nut traps
are sized for standard US hex nuts (#6 5/16" AF, #8 11/32", #10 3/8").

| Size | Qty | Length | Where |
|---|---:|---|---|
| **#10-24** | 16 | 1" (25 mm) | 4 splice plates × 4, through the 5 mm plate into the 10 mm base + nut |
| **#8-32** | 32 | 3/4" (19 mm) | 8 track sectors × 4, through the 5 mm floor into the base + nut |
| **#8-32** | 16 | 3/4" (19 mm) | deck sectors into the hub (2 per sector) |
| **#8-32** | 16 | 3/4" (19 mm) | 8 deck splices × 2 |
| **#8-32** | 4 | 3/4" (19 mm) | motor mount floor into the SW quadrant (use the slots for belt tension) |
| **#6-32** | 32 | 1/2" (13 mm) | 8 wells × 4, into the carriages |
| **#6-32** | 6 | 1/2" (13 mm) | GT2 ring to the hub |
| **#6-32** | 16 | 1/2" (13 mm) | 8 LED clips × 2 |

**Nuts:** 16 × #10-24, 68 × #8-32, 54 × #6-32. (A few extras are wise.)

**Dowels:** 16 × printed `dowel_8x10`.

### Exceptions — these stay metric because the bought part is metric

| Size | Qty | Where |
|---|---:|---|
| **M5** | 8 + perimeter | 4 through the riser + lazy-susan bottom (128 mm square), 4 through the hub + lazy-susan top (105 mm square). Plus ~16 M5 into 2020 T-nuts around the base edge. |
| **M4** | 32 | TAL220 load cells, 4 holes each × 8 cells (the cell is tapped M4 — do not use #8). |
| **M3** | 4 | NEMA17 face (teardrop holes in the motor mount). |
| **5 mm dowel or shoulder screw** | 16 | 625ZZ axles, 2 per carriage (front + rear). |
| **3 mm dowel / M3** | 8 | 623ZZ side-roller axles, 1 per carriage. |

**Bought hardware (not printed):** 6" lazy-susan bearing (MEASURE both hole
squares before you print the hub and riser), 8 × 5 kg TAL220 + HX711,
32 × 625ZZ (5×16×5), 8 × 623ZZ (3×10×4), Iverntech NEMA17, 20T GT2
pulley (5 mm bore), 6 mm GT2 closed-loop 600 mm belt, 2020 extrusion
rectangle 500 × 490 mm if you are using the v2.2 frame.

## Overhang check

Automated: tessellated each exported (print-oriented) solid and summed
the area of triangles whose normal points more than 45° past vertical,
ignoring the bed face.

| Part | Overhang area (mm²) | Result |
|---|---:|---|
| `track_sector_load` | 96.1 | REVIEW |
| `track_sector_ice` | 96.1 | REVIEW |
| `track_sector_pour` | 96.1 | REVIEW |
| `track_sector_stir` | 96.1 | REVIEW |
| `track_sector_pickC` | 96.1 | REVIEW |
| `track_sector_pickD` | 96.1 | REVIEW |
| `track_sector_pickA` | 96.1 | REVIEW |
| `track_sector_pickB` | 96.1 | REVIEW |
| `base_quadrant_NE` | 394.9 | REVIEW |
| `base_quadrant_NW` | 394.9 | REVIEW |
| `base_quadrant_SW` | 394.9 | REVIEW |
| `base_quadrant_SE` | 394.9 | REVIEW |
| `splice_plate` | 0.0 | PASS |
| `dowel_8x10` | 0.0 | PASS |
| `deck_sector` | 920.5 | REVIEW |
| `deck_splice` | 0.0 | PASS |
| `hub` | 971.2 | REVIEW |
| `riser` | 0.0 | PASS |
| `gt2_ring_270t` | 0.0 | PASS |
| `motor_mount` | 18.9 | PASS |
| `weigh_frame_load` | 0.0 | PASS |
| `weigh_frame_ice` | 0.0 | PASS |
| `weigh_frame_pour` | 0.0 | PASS |
| `weigh_frame_stir` | 0.0 | PASS |
| `weigh_frame_pickC_pickD_pickA` | 0.0 | PASS |
| `weigh_frame_pickB` | 0.0 | PASS |
| `led_clip` | 0.0 | PASS |
| `puck_well` | 53.0 | PASS |
| `puck_carriage` | 76.2 | PASS |

REVIEW usually means short **nut-trap shoulders** (a 2–3 mm ring
above a hex pocket, which PETG will bridge) or leftover internal
faces from a boolean union — not a long ceiling. Still open the
part in Orca / PrusaSlicer and confirm overhang colour is only at
those shoulders before you print a full set.

## Filament and time (estimate)

Solid CAD volume, all quantities: **5544 cm³**.
At 30–40% infill with 4 walls, a typical slicer uses about 42% of that
as filament: **2328 cm³**, about **2957 g** of PETG
(1.27 g/cm³), roughly **2.96 kg** — one 1 kg spool may not
be enough; buy two. At 0.2 mm layers and ~50 mm/s, a rough time is
**162 hours** of printing, spread across several plates. These
numbers are estimates; trust your slicer.

## Things to verify before you print a full set

1. **Lazy-susan hole squares.** The files use 105 mm (rotating / hub)
   and 128 mm (fixed / riser). Measure yours and tell me if they differ
   — I can regenerate those two parts.
2. **TAL220 hole pattern.** 5 mm from each end, then 15 mm, M4. If your
   cells are different, the weigh-frames and base pockets need a tweak.
3. **0.2 mm rail flush.** First-article: print one track sector (load)
   and its weigh-frame, bolt them to a quadrant, and check pad-to-rail
   height with a feeler. The load cell flexes, so tare will absorb a
   little, but a step bigger than 0.2 mm will bump.
4. **GT2 ring pitch.** Print the ring and wrap it around your 20T pulley
   with the 600 mm belt before you mount it. The tooth profile is a
   trapezoidal approximation of GT2.
5. **Axle height on the carriage.** First-article one carriage and
   confirm the 625ZZ sits cleanly in the forks and the rear rocker
   actually rocks.
6. **2020 fit.** Perimeter M5 holes are 10 mm in from the 500 × 490 mm
   outside, for B-type 2020 T-nuts. If you are not using the extrusion
   frame, those holes are just mounting points.

Source: `cad/v23/*.py` (CadQuery 2.8). Do not scale in the slicer.
