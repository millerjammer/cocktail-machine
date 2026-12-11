# v2.4 carriages / cup pucks  (MR105, cylinder-as-keel)

Four-corner level-ride pucks that carry Jim's Norme 9 oz cup around the
printed four-lane track.  They fit the track already printed (the original
beam-window quadrants) and the approved pad-fill weigh frames.

This pack supersedes the earlier 625ZZ / dedicated-keel / TP9D-insert
carriage.  The rotating deck itself is still the next drop; this pack
defines the hole and collar the deck will use.

**Do not change the printed track.**  Rail tops, lane radii and the 44 mm
wheelbase are locked.

Pucks are **not linked like a train.**  The deck spaces them at 45°.
Neighbouring pucks differ by up to 30 mm of height on a ramp, so a link
would bind.

## Bearing

Jim, t53u: "The bearing i have are 5mm ID, 10MM OD and 4mm thick."
That is an **MR105** (also sold as 105ZZ / MR105ZZ), 5 × 10 × 4 mm, on
a plain Ø5 mm stainless shaft cut from Jim's own 304 rod.  It replaces the earlier 625ZZ (5 × 16 × 5 mm) assumption.

## TPU tire

A stretch-on hoop in TPU 95A (not 85A — too soft to stay on the race):

|  | mm |
| --- | ---: |
| Radial wall | 2.0 |
| Inside diameter | 9.5  (0.5 mm tight on the 10 mm race) |
| Outside diameter | **14.0** |
| Width | 4.4 |
| Bed-side lip | 0.3  (no top lip — that would need supports) |

Tired radius **R = 7.0 mm**.  Print axis-up, one face on the bed, no
supports.  Warm the hoop and stretch it onto the bearing; the lip and
the fork cheeks retain it.

## How it stays level

Lead wheels run at r = 114 / 144 mm, trail wheels at r = 124 / 154 mm,
44 mm / 18.8° apart.  The trail profile is the lead profile shifted by
that angle, so both axles see the same rail height at the same time.
The axle sits **7 mm** above the rail (3 mm lower than the superseded
20 mm 625ZZ tire).  A 180-sample check around the ring must give a
**0.000 mm** lead-vs-trail axle delta — the cup stays level by
construction.

The trail axle is a **±1.5 mm walking-beam rocker** (M3×20 pivot) so a
four-wheel chassis cannot rock on print error.  Two 1 mm TPU pads on the
rocker boss stop the swing at ±1.5 mm under the chassis tie.  Each wheel
runs on its own **plain Ø5 mm stainless stub shaft** (see *Axles*).  A
through-shaft would cross a neighbouring concentric rail on a ramp.

### Weigh-pad gap

The approved pads leave a 1.8 mm end gap.  A 14 mm tire drops
**0.058 mm** into that gap (the 20 mm tire dropped 0.041 mm).  Still a
negligible bump.

### Ramps

The steepest cam is **13.1°** (grade 0.23).  The rails are a continuous
cam, not a curb, so the wheel rolls rather than climbs a step.  TPU on
PETG typically has μ ≈ 0.3–0.5, well above tan(13.1°) = 0.23, so
traction is comfortable, **not marginal**.  A smaller wheel actually
follows the cam more faithfully.

## Cup

[Norme 9 oz red-rimmed plastic cup, 50-pack](https://www.amazon.com/dp/B0C24GJXLX),
ASIN B0C24GJXLX.  Listing fetched 28–29 Nov 2026:

> “approximately 3.54 inches across the top, 2 inches across the base,
> and 2.76 inches high.”

The same bullet restates those as 3.54 in / 9 cm, 2 in / 5 cm, 2.76 in /
7 cm.  The product-information row is 3.54"W × 2.76"H.  **Inch figures
are used** (the centimetre values are rounded):

|  | in | mm |
| --- | ---: | ---: |
| Rim OD | 3.54 | 89.92 |
| Base OD | 2.00 | 50.80 |
| Height | 2.76 | 70.10 |

The listing calls it cylindrical (a tumbler, not stemmed), with a
“stable base” and a “smooth, rounded rim.”  **No bottom drawing is
published.**  Assumed: a straight sidewall taper and a nearly flat,
slightly concave base.  The well locates on the taper; the floor is
relieved 0.5 mm so a dimple does not rock.

The conformal well is 32 mm deep.  At that height the cup OD is about
68.2 mm (plus 0.40 mm radial clearance).  The rim stands proud of the
cylinder by ~38 mm so a guest can grab it, and is essentially flush
with the 90 mm cylinder OD.

**Caliper a real cup before a full print run.**  If the taper or base
disagree, the well is the only part that has to change.

## Cylinder = the keel

There is no dedicated keel blade.  The carriage outside is a **Ø90 mm
cylinder**, 35.5 mm tall.  The rotating deck has a circular cutout at
each puck; that hole is what pushes the carriage around and leaves it
free to rise and fall.

|  | mm |
| --- | ---: |
| Cylinder OD | 90.0 |
| Deck-hole radial clearance | 0.60 |
| Deck hole | **Ø91.2** |
| Proposed deck underside | z = 100  (on the 2020 top) |
| Proposed deck plate | 8 mm, top at z = 108 |
| Collar | z = 100 to **155** |

The cylinder floor is at the chassis interface:

| station | rail | axle | interface | cyl top | cup rim | engagement in collar |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| load | 59 | 66 | 100 | 135.5 | 173.1 | 35.5 |
| high plateau (C/D/A) | 89 | 96 | 130 | 165.5 | 203.1 | 25.0 |

25 mm of engagement remains at the high plateau (limited by the collar
top, not the cylinder).  A circular hole does not constrain yaw; the
four rails do.

Eight pucks at 45° have a pitch of **102.60 mm**:

- neighbouring-cylinder gap **12.6 mm**
- deck web between holes **11.4 mm**  (reasonable)

Cylinder r_max is 179 mm, 1 mm inside the 2020 inner face (r = 180).
The chassis riser (below the deck underside at load) is scalloped at
r = 108 so it clears the inner guide; the cylinder itself is a complete
circle, because it starts at z = 100.

The cylinder prints floor-down, well opening up.  The cup taper is
~16° from vertical, so the well needs no supports.  An annular
lightening trench opens from the top, leaving a ~4 mm outer wall, a
well wall, and four ribs.

The cup holder is screwed on **from below** with four **M5×16** socket
cap screws (t84u).  Each goes up through a 5.5 mm clearance hole in the
5 mm chassis plate (head Ø8.5 × 5 under the plate, inside the riser
bore) and cuts **11 mm** of thread in a 4.9 mm hole, 13 mm deep with a
45° cone tip, in a Ø11 solid boss that rises from the cylinder floor
to z = 16.5 inside the lightening trench.  Nothing pierces the well.
Screws sit on a 68 mm PCD at 30°, 110°, 250° and 340°: every one has a
straight Ø9.2 head/key path from below, and none is over the guide
(the old 190° spot put an M5 head into the guide wall).  No nuts.

## Axles  (t84u: plain Ø5 shaft, no shoulder bolt)

Each wheel turns on a stub of Jim's **304 stainless 5 mm rod**
(he owns 5 × 300 mm and 5 × 150 mm rods).  One end of each shaft sits
in a **blind socket** in a printed block; the other end is held by a
**short screw**.  Nothing may stick out along the axle: inboard of
IL/IT is the guide (2.30 mm), and the neighbouring concentric rail
rises to **+4.08 mm above the axle** on a ramp, 0.3 mm past the IL/OL
outboard cheeks and the IT/OT inboard faces.  So the screw goes in
**sideways** (tangentially, +n) as a set screw: an **M3×6** socket cap
threads 5.7 mm into a 2.9 mm hole in a 4.9 mm-wide pad on the block,
and its tip clamps the shaft.

| Wheel | Shaft (cut) | Blind socket | Open end | Held by |
| --- | ---: | --- | --- | --- |
| IL (chassis) | 10.5 mm | 2.0 mm in the inboard cap | 0.4 mm under the 3.5 mm outboard cheek | light press fit, Ø4.9 in the cheek (no room for a screw) |
| OL (chassis) | 13.7 mm | 2.0 mm in the outboard cheek | 0.2 mm under the 6.5 mm inboard block | M3×6 set screw in the inboard block |
| IT (rocker) | 13.7 mm | 5.5 mm in the 6.5 mm outboard block | 0.2 mm under the inboard cap | M3×6 set screw in the outboard block |
| OT (rocker) | 13.7 mm | 2.0 mm in the inboard cheek | 0.2 mm under the 6.5 mm outboard block | M3×6 set screw in the outboard block |

Ø6.4 × 0.4 mm rings on both cheek faces touch only the MR105 inner
race; bearing end play is **0.60 mm** (5.4 window − 2 × 0.4 rings −
4.0 race) and the tire has 0.50 mm each side.  Shaft holes are 5.2 mm
(round, no teardrop).  Insert IL from outboard and OL from inboard,
through the 14.6 mm gap between the two lead yokes (OL's 13.7 mm shaft
fits with 0.9 mm to spare); IT goes in through the cap, OT from
outboard.  Cut lengths ±0.2 mm, ends deburred.  All 32 pieces need about
**445 mm** of rod (24 × 13.7 + 8 × 10.5 = 413 mm, plus ~1 mm kerf
each): three of the 150 mm rods, or one 300 mm + one 150 mm. That
leaves at least one 150 mm and three 300 mm rods spare.

If the IL press fit ever loosens, a drop of retaining compound is the
fix; a screw cannot fit there.

## Rocker pivot

The rocker boss is the 10 mm-wide beam thickened to z 0..8 over ±5 mm
at mid-span.  Chassis ears flank it **along the pivot axis** with 0.5 mm
side gaps (rotating about that axis never closes them), from z 2.5 up
into a tie block whose underside is at z 9.5.  One **M3×20** goes
through the 4 mm clearance ear (3.4 mm) and the rocker (3.4 mm) and
threads 5.0 mm into the 5.5 mm ear (2.9 mm).  The two TPU pads on the
boss top touch the tie at ±5.7°, i.e. ±1.50 mm at the trail wheels.  A
swing pocket in the riser underside clears the OT block at full tilt.
(t84u fix: the earlier ears and boss were rotated 90° and overlapped
the rocker by 166 mm³ at rest.)

## Printed parts (per 8 pucks)

Part count is unchanged in this pack. A fused chassis + cylinder was
tried (t58u) and rejected: in use orientation the guide scallop at
r = 108 leaves the inboard cylinder floor as a mid-air roof, and a
45° chamfer under that floor would hit the guide at load (only 1 mm
of air above the guide top). In the forks-up chassis print the
cylinder would sit below the bed. The trail rocker must stay a
separate pivoting part. Tires and rocker pads are TPU and cannot
merge with the PETG body. So the printable set is the same; plate
efficiency is the gain — all 8 cylinders fit on one 290 mm plate, as
do all 8 chassis.

| Part | Qty | Material | Bed footprint, mm | Orientation |
| --- | ---: | --- | --- | --- |
| `tire_mr105_tpu` | 32 + 8 spares | TPU 95A | Ø14.0 × 4.4 | axis up |
| `puck_cylinder` | 8 | PETG | 90.0 × 90.0 × 35.5 | floor on the bed, well up |
| `carriage_chassis` | 8 | PETG | 76.1 × 90.0 × 38.1 | interface on the bed, forks up |
| `carriage_rocker` | 8 | PETG | 45.9 × 19.0 × 12.0 | plate face on the bed, forks up |
| `rocker_pad_tpu` | 16 | TPU 95A | 4.0 × 8.0 × 1.0 | flat |

No supports. Usable K1 Max bed is 290 mm; every part fits
axis-aligned with room for a 3×3 packing of the cylinders or
chassis (8 per plate, one cell empty). See `renders/plate_carriages.png`.
Small horizontal holes are round — the K1 Max does not need teardrops
at M3/M5. See `renders/carriage_print_orientation.png`.

Suggested PETG: 0.2 mm layers, 5–6 perimeters, 30–40 % gyroid, 250 °C /
80 °C. TPU 95A: 0.2 mm, 25 mm/s, 3–4 perimeters, 230 °C / 40 °C.

Rough print estimates (PETG 1.24 g/cm³ at ~14 cm³/h, TPU 1.20 g/cm³
at ~7 cm³/h; labelled as estimates):

| Part | Qty | Estimate, g | Estimate, h |
| --- | ---: | ---: | ---: |
| `puck_cylinder` | 8 | 849 | 48.9 |
| `carriage_chassis` | 8 | 635 | 36.6 |
| `carriage_rocker` | 8 | 33 | 1.9 |
| `tire_mr105_tpu` | 40 | 18 | 2.1 |
| `rocker_pad_tpu` | 16 | 1 | 0.1 |
| **required PETG** |  | **~1517** | **~87** |
| **required TPU** |  | **~19** | **~2.2** |

## Hardware for 8 pucks

Per carriage: 4 shafts (cut), 3 × M3×6, 1 × M3×20, 4 × M5×16, 4 × MR105.
No nuts, no washers, no inserts.

| Item | Qty (8 pucks) | Status | Notes |
| --- | ---: | --- | --- |
| MR105 / 105ZZ (5 × 10 × 4 mm) | 32 | owned | |
| Ø5 mm 304 stainless shaft, cut 13.7 mm | 24 | owned rod | IT / OT / OL. From Jim's 5 × 150 / 5 × 300 rods. |
| Ø5 mm 304 stainless shaft, cut 10.5 mm | 8 | owned rod | IL, light press fit. |
| M3×6 socket cap (DIN 912) | 24 | to buy | Tangential set screws, 5.7 mm in a 2.9 mm hole, tip on the shaft. |
| M3×20 socket cap (DIN 912) | 8 | to buy | Rocker pivot: 3.4 mm through one ear and the rocker, 5.0 mm into the 5.5 mm ear (2.9 mm). |
| M5×16 socket cap (DIN 912) | 32 | to buy | Cup holder from below: 5.5 mm plate hole, 11 mm into the Ø4.9 cylinder boss. M5×12 would give only 7 mm. |

No screws are confirmed owned (no fastener orders were found in the
mailbox or the order-history snapshot); check the shop bins before
buying.

## Files

- `cparams.py` / `parts.py` — parameters and solids
- `hardware.py` — shafts and screws in the use frame (for checks and renders)
- `verify.py` — level-ride, gap drop, ramp check, hardware and rocker-swing
  checks, interference vs the printed track and the eight weigh frames
- `step/` and `stl/` — printables, use-orientation parts, one carriage
  at load, and an 8-puck + track + weigh assembly
- `renders/`
  - `carriage_exploded.png`
  - `carriage_level_sides.png`
  - `carriage_tire_closeup.png`
  - `carriage_assembly_steps.png`
  - `carriage_on_track_load.png`
  - `carriage_cylinder_in_deck_hole.png`
  - `carriage_z_exploded.png`
  - `carriage_z_exploded_side.png`
  - `carriage_print_orientation.png` (chassis and rocker on the bed)
  - `plate_carriages.png` (K1 Max packing; also in the deck renders)
- `deck_collar_reference_load.step` is a reference solid for the hole
  and collar, not a printed part.


The chassis and rocker print forks-up, interface / plate face on the
bed, with no supports and no mid-air shelves. Small horizontal holes
are round. The set-screw pads have a 45° top. The M5 thread holes in
the cylinder bosses end in a 45° cone, not a flat bridge. See
`renders/carriage_print_orientation.png`: the only faces the checker
flags are the crowns of the round shaft, set-screw and pivot holes
(108 mm² chassis, 140 mm² rocker; short bridges). The cylinder is
0.6 mm².

`verify.py` (t84u) also checks the hardware. Shafts, set screws, the
pivot screw and the M5s are 0.00 mm³ against every printed part (IL's
intended press fit is 2.4 mm³). The rocker swings to the pad stop
(±5.9°) at 0.00 mm³ against the chassis. The M5 head/key paths are
clear. A full-revolution check against the printed track and the
eight weigh frames is **0.00 mm³ at all 16 process angles**, for the
printed parts and for the hardware. The old 337.5° sliver came from
the pivot ear bottoms over the OL rail; the ears now start at z 2.5.
Neighbour ∩ 0.00 mm³. Level check 0.0000 mm. Guide clearance at the
IL cap is 2.30 mm.

## Assumptions to verify

1. The bearings in the shop are in fact 5 × 10 × 4 mm (MR105).
1a. The 5 mm rod is a slip fit in a printed 5.2 mm hole and a light
    press in the 4.9 mm IL cheek. Print one chassis, try one IL shaft
    and one set-screw shaft, and adjust SHAFT_HOLE_D / SHAFT_PRESS_D
    in `cparams.py` if your printer runs tight or loose.
2. Caliper a real Norme 9 oz cup (rim, base, height, and whether the
   sidewall is a straight taper and the base is slightly concave).
3. The 0.5 mm stretch fit and 0.3 mm lip keep the TPU tire on the
   10 mm race after a few laps; print one tire and try it first.
4. The 14 mm wheel still feels fine across the 1.8 mm pad-end gaps
   (predicted drop 0.058 mm).
5. 25 mm of collar engagement at the high plateau is enough; the
   collar height can grow if the deck design wants more.
6. 0.6 mm radial clearance in the Ø91.2 hole is enough for print
   tolerance and a little tilt from the rocker, without slop that
   would let the cylinder bang the hole.
7. Carriage mass is acceptable on the 1 kg load cells.  The lightened
   cylinder is about 84 cm³ (~107 g of PETG); the whole puck is
   heavier once the chassis, wheels and a full cup are added.  Weigh
   one built carriage empty and with a full 9 oz pour.
8. The T-tongues of the printed track still go in before the top
   2020 rails (unchanged).
