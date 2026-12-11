# v2.4 rotating deck and GT2 drive

A split, support-free PETG deck that sits on a 6-inch lazy-susan in the
centre of the 2020 frame, with a circular cutout and collar at each of
the eight pucks. A 120-tooth GT2 ring is fused to the drive hub and
driven at 6:1 by a 17HS4401 on a TMC2209, through a 280 mm closed 6 mm
belt. A hall sensor in a fin on the 90° stool leg reads a magnet in
the hub for homing.

**Do not change the printed track.** This pack fits the original
beam-window quadrants, the approved weigh stations, and the MR105 /
Ø90 mm cylinder carriages.

## What changed in t89u (read this first)

Jim asked for every deck part to print flat, with plain round holes, and
for machine screws that thread straight into the plastic like the
carriage, with no nuts. Done:

- **No nuts, no nylocs, no teardrops, no slots.** Every plastic joint is
  a socket-cap screw into an undersized thread-forming hole in a solid
  printed boss or block (M3 2.9 mm, M4 3.9 mm), or through a 3.4 / 4.5
  mm clearance hole. The only nuts left in the pack are the eight M5
  T-nuts that tie the yokes into the 2020 rails (see "T-nuts").
- **Every part prints on a flat face with no supports.** Automated
  overhang audit (`print_check.py`, same 45.5° rule as the carriage):
  **0.0 mm² of anything that is not the roof of a round hole.**
  `renders/deck_print_orientation.png` shows each part as printed.
- **Only three screw sizes you already ordered, plus one M4.** M3×20,
  M3×6 and M5×16 (the HEXPHANT 50-packs in the carriage order) cover
  every joint except the bearing, which needs 8 × M4×20 (flat/countersunk head).
- **Part count is 10 required (t89u had 9)**: the separate floor ring is gone
  (its job moved into the two yokes) and so is the optional idler arm,
  which had nowhere to mount. In t92 a required 1.2 mm bearing spacer ring
  replaced the old optional shim and the V-groove in the deck.
- **Seven defects in the previous design were found and fixed.** See
  "Latent bugs found and fixed". The worst were an interference between
  the two yokes and the floor ring, and a motor mount and pulley that
  sat inside the motor body.

## Print these

STEP and STL are in print orientation (z = 0 on the bed) in `step/` and
`stl/`. Slice the STL, or import the STEP. PETG, 0.2 mm layers, 5–6
perimeters, 30–40 % gyroid, no supports, K1 Max (290 mm usable).

| File | Qty | Material | Orientation on the bed | Bed footprint, mm | Non-hole overhang |
| --- | ---: | --- | --- | --- | ---: |
| `deck_quadrant` | 4 | PETG | plate underside on the bed, collars and seam blocks up | 255.9 × 183.7 × 52 | 0.0 mm² |
| `spider_yoke` | 2 | PETG | arc and arm underside on the bed, rail pads stand up | 281.7 × 253.1 × 18 | 0.0 mm² |
| `bearing_stool` | 1 | PETG | flange on the bed, legs, fin and bosses up | 166 × 172 × 88 | 0.0 mm² |
| `drive_hub` | 1 | PETG | belt flange on the bed (teeth axis-up), tube and lip up | 86 × 86 × 96 | 0.0 mm² |
| `motor_mount` | 1 | PETG | plate top on the bed, legs up | 52.5 × 52 × 24 | 0.0 mm² |
| `bearing_spacer` | 1 | PETG | flat | 112 × 112 × 1.2 | 0.0 mm² |

`bearing_spacer` is a flat 1.2 mm ring (Ø89–Ø112) that sits on the rotating inner ring of the bearing, under the deck, so the deck clears the stationary outer ring by 1.2 mm. It replaces both the old V-groove in the deck and the old optional 8.1 mm shim (the 10 mm height is now confirmed).

**Do not slice these** (reference and use-orientation files; they are
for fit-checking and for CAD): `*_use.step` (the same parts in machine
position), `bearing_tambee_6in.step` and `nema17_17HS4401.step` (the
purchased parts), `deck_drive_assembly.step` (the whole deck pack in
position), `full_machine_assembly.step` (82 MB; frame, track, weigh,
carriages and deck together).

**Bearing dimensions are measured.** Jim calipered the TamBee: Ø140 × 10 mm,
Ø89 bore, 4 holes on a 127 mm PCD in the outer ring and 4 on a 100 mm PCD
in the inner ring, all Ø5.1, inner holes radially in line with the outer
ones (`BEARING_INNER_OFFSET_DEG = 0`, kept as a parameter in `dparams.py`).
The only bearing numbers still assumed are the race radius (r 56.75, midway
between the two PCDs) and the counterbore size (about Ø9–10, see "Bearing").

Rough print estimates (PETG 1.24 g/cm³, ~14 cm³/h, estimates only):

| Part | Qty | Grams | Hours |
| --- | ---: | ---: | ---: |
| `deck_quadrant` | 4 | 1334 | 76.8 |
| `spider_yoke` | 2 | 207 | 12.0 |
| `bearing_stool` | 1 | 231 | 13.3 |
| `drive_hub` | 1 | 315 | 18.2 |
| `motor_mount` | 1 | 21 | 1.2 |
| `bearing_spacer` | 1 | 5 | 0.3 |
| **required total** | 10 | **~2110** | **~122** |

Plate plan (`renders/plate_*.png`): 4 plates with one quadrant each, 2
with one yoke each, 1 with the stool, 1 with hub + mount + spacer. Eight
PETG plates.

## Fasteners

Socket-cap screws throughout. "Thread" = undersized thread-forming hole
in PETG (M3 2.9 mm, M4 3.9 mm); "clear" = clearance hole (M3 3.4 mm, M4
4.5 mm, M5 5.5 mm). Engagement is measured in the CAD (`verify.py`).

| Joint | Qty | Screw | Through | Into | Engagement |
| --- | ---: | --- | --- | --- | --- |
| Quadrant seams (3 per seam) | 12 | M3×20 | 6 mm wall, clear, head on its outside face | 16 mm block, 2.9 mm thread, 14.5 mm deep | 13.7 mm (4.6 D) |
| Hub lip to deck | 8 | M3×20 | 8 mm deck, clear, head in a Ø6.4 × 3.2 counterbore | 16 mm hub lip, 2.9 mm thread, 15.5 mm deep | 15.2 mm (5 D) |
| Bearing inner ring to deck | 4 | M4×20 flat head | bearing (10 mm) + 1.2 mm spacer, from below (inner-ring counterbores face down) | Ø11 boss on the deck top, 3.9 mm thread, 10.5 mm deep | 8.8 mm (2.2 D) |
| Bearing outer ring to stool | 4 | M4×20 flat head | bearing (10 mm), from above (outer-ring counterbores face up; before the deck goes on) | flange + Ø11 boss under it, 3.9 mm thread, 10.5 mm deep | 10.0 mm (2.5 D) |
| Stool feet to yokes | 6 | M3×20 | 5 mm yoke from below, clear, head in a Ø6.4 × 3.2 counterbore | stool foot, 2.9 mm thread, 18.2 mm deep | 18.2 mm (6 D) |
| Motor-mount legs to yokes | 2 | M3×20 | same | mount leg, 2.9 mm thread, 18.2 mm deep | 18.2 mm (6 D) |
| NEMA face to mount | 4 | M3×6 | 2.8 mm plate from below, 3.4 slot, head in a 6.4 × 3.2 pocket | motor's own M3 threads | 3.2 mm (steel) |
| Yoke pads to 2020 rail | 8 | M5×16 | 8 mm pad, clear 5.5 mm | M5 T-nut in the rail's inner slot | T-nut |

### Final deck hardware list

| Screw | Deck qty | Carriage qty | Total | Pack |
| --- | ---: | ---: | ---: | --- |
| M3×20 socket cap | 28 | 8 | 36 | HEXPHANT 50-pack (carriage order) |
| M3×6 socket cap | 4 | 24 | 28 | HEXPHANT 50-pack (carriage order) |
| M5×16 socket cap | 8 | 32 | 40 | HEXPHANT 50-pack (carriage order) |
| **M4×20 flat (countersunk) head** | **8** | 0 | 8 | **new, not in the cart.** The listing recommends M4 countersunk, and Jim's counterbores (about Ø9–10) match one. If they turn out to be cylindrical and 4 mm deep, a socket cap also fits, but it then pokes 14 mm into the plastic, so use M4×16 with caps. Buy a 10+ pack with spares. |
| M5 T-nut for 2020 (6 mm slot) | 8 | 0 | 8 | 2020 hardware, see "T-nuts" |

No nuts, washers or nylocs anywhere else. (The old list had M3×16 ×22,
M3×12 ×10, M3×10 ×8, M5×12 button ×8, M5×20 ×1–2, M4×20 ×8 + 8 nylocs.)

### T-nuts

The only nuts left are the eight M5 T-nuts under the yoke rail screws.
They sit inside the 2020 slot, which is the extrusion's own hardware,
not a plastic joint. There is no nut-free way to clamp a printed pad to
a T-slot (a screw needs something to thread into in the slot) short of
drilling and tapping the 2020 rails, so I left them. **If Jim objects,
the options are to drill and tap the rail face (M5) or to use drop-in
roll-in T-nuts that you can add after the frame is built.** Slide-in
T-nuts must be in the rail before the frame is assembled; drop-in ones
can go in later.

## Support and size

The Ø392 mm deck from the carriage pack is kept. Its underside is at
**z = 103**, 3 mm above the 2020 top (z = 100) and 4 mm above the
guide top (z = 99). The TamBee Ø140 mm ring (r = 70) sits 30 mm
inside the track's inner edge at r = 100, so the bearing lives down
inside the track ring at z = 91.8–101.8 (spacer on top, z 101.8–103). The deck never sits on the rails.
The centre bearing is the only support for the deck. The plate overlaps
the inner 16 mm of each top-rail position in plan (the t92 frame has no top rails, only the printed post tops at z = 100, so it is simply 3 mm above the frame top), and stays 4 mm shy of the
frame's outer face. It does not reach the corner posts.

**Pedestal (t89u).** No extrusion is added. Two identical spider yokes
sit on the table inside the bottom rails. Each yoke is two arms (22.5°
and 112.5°, rotated 180° for the other yoke) joined by a **180° floor
arc, r 36–90 mm, 5 mm thick**, which does the job of the old separate
floor ring. Yoke 0 owns machine −55° to 125°; yoke 1 owns 125° to 305°
(0.8 mm apart). The stool legs (90° / 180° / 270°) and the two motor
mount legs stand on the arcs and are screwed *up* into their feet from
under the yoke, so all eight M3×20 are installed with the sub-assembly
upside down, before the yokes go on the table. The arm bars sneak under
the weigh bases (z = 6) at z = 0–5; each rail pad rises to z = 6–18 so
its M5 hits the T-slot at z = 10, jogged along the rail past the
side-station base. The yokes are one part, so each carries the full hole
pattern and one clearance hole on each is simply unused (the r = 68 stool
hole under the motor bay on one; the mount's inner-leg hole under the
180° stool leg on the other). Legs at 90° /
180° / 270° stay 45° from the corner weigh frames (which reach inward
to r ≈ 63). Cut-list addition: **none**.

The deck is four identical 90° quadrants (inner disk merged in) so it
fits the K1 Max (≤290 mm usable). A two-piece deck does **not** fit: a
392 × 196 mm half projects to ~416 mm even on the diagonal. Each
quadrant is 255.9 × 183.7 × 52 mm and prints axis-aligned. Seams are at
machine 22.5° / 112.5° / 202.5° / 292.5°, same as the track.

**Seams (t89u).** The web between a hole and a seam is only 5.7 mm, too
tight for a joint, so each seam has three pairs of upright blocks that
stand on the bed (r = 61–85 and 184–196; 3 × M3×20 per seam, 12 total).
The clockwise edge carries a 16 mm thread block with blind 2.9 mm holes;
the counterclockwise edge carries a 6 mm wall with 3.4 mm clearance holes.
All four quadrants are the same part; a 90° copy mates them. The head
sits on the outer face of the wall, in open air above the 8 mm plate, so
a hex key reaches it from above. (In the old design the clearance hole
started 7 mm inside solid plastic, so the screw could not be inserted.)

## Holes and engagement

Each hole is Ø91.2 mm (0.60 mm radial clearance on the 90 mm
cylinder) with a 5 mm wall collar from z = 103 to **155**.

| station | interface | cyl top | engagement |
| --- | ---: | ---: | ---: |
| load | 100 | 135.5 | 32.5 |
| ice | 118 | 153.5 | 35.5 |
| pour | 128 | 163.5 | 27.0 |
| stir | 120 | 155.5 | 35.0 |
| pick C/D/A | 130 | 165.5 | 25.0 |
| pick B | 116 | 151.5 | 35.5 |

25 mm remains at the high plateau, limited by the collar top (kept
at 155). Lowering the deck picked up 5 mm of engagement at load
(32.5 mm). A circular hole does not constrain yaw; the four rails
do. Neighbouring hole web is 11.4 mm (pitch 102.6, hole Ø91.2).
Neighbouring collar gap is 1.4 mm (collar OD 101.2).

The hub tube (OD 74) passes through the 89 mm bore. A **16 mm lip**
inside the bore (r = 43) is screwed to the deck with eight M3×20 at
r = 38, at 0° / 45° / … (none on a seam): clearance + a 3.2 mm head
counterbore in the quadrants, 2.9 mm thread-forming holes 15.5 mm deep
in the lip. The cone from the tube to the lip starts at z ≈ 80, 11 mm
above the motor top (z = 69), and is steeper than 45° so it prints.

The **bearing inner ring** is screwed up into four Ø11 bosses (4.5 mm
tall) on top of the deck with M4×20; the **outer ring** is screwed down
into the stool flange and four Ø11 bosses under it with M4×20. This matches
the bearing's own counterbores: the outer ring's are on the top face, the
inner ring's on the bottom face. The two screw sets sit on the same four
radial lines (45°, 135°, 225°, 315°), 13.5 mm apart (r 50 and r 63.5), one
set pointing up into the deck and one down into the stool, so they never
meet. The deck underside needs one small feature: four Ø8 × 4.6 mm
**pockets** over the outer-ring screw heads (empty if the heads sit flush
in the bearing's countersinks). The rotating deck clears the stationary
outer ring with a printed **1.2 mm spacer** under the deck on the inner
ring, so there is no groove cut into the deck.

Clearances for the hole circles (worked out in the CAD, then `verify.py`):
inner bosses (r 44.5–55.5) are 3.3 mm from the hub-screw counterbores
(r 34.8–41.2), 5.5 mm inside the seam blocks (r ≥ 61), and level with the
bore edge (r 44.5), which only exists below the deck. The outer bosses
(r 58–69, under the flange) are 31 mm from the stool legs; the head pockets
are 4 mm from the seam block; the flange keeps 4 mm of wall between its
inner edge (r 57.5) and the screw hole.

## Bearing

[TamBee 6 Inch Lazy Susan Bearing Base, aluminum, black, base only](https://www.amazon.com/dp/B0GTQ7HGHY),
ASIN **B0GTQ7HGHY**. Jim's short link was
[https://a.co/d/098ItlA2](https://a.co/d/098ItlA2). Fetched 29 Nov
2026 (America/Los_Angeles): **$14.99**, in stock. This replaces the
uxcell 154 mm square (B076HFNBCY), which is no longer available.

|  | Value | Source |
| --- | --- | --- |
| Overall | Ø140.0 mm, round | **Measured by Jim.** |
| Bore / inner opening | Ø89.0 mm | **Measured by Jim.** This is the through-bore. |
| Thickness | 10.0 mm | **Measured by Jim** (calipers, 4 Dec 2026). |
| Holes | 4 on the outer ring, 4 on the inner, Ø5.1 mm | **Measured by Jim.** The outer-ring holes are counterbored (about Ø9–10, approximate, from his photo) on the **top** face; the inner-ring holes on the **bottom** face (the face that had the rubber feet). |
| Hole PCDs | outer **127 mm**, inner **100 mm**, offset **0°** | **Measured by Jim.** Inner holes sit radially in line with the outer ones (`BEARING_INNER_OFFSET_DEG`). Replaces the 133.6 / 118.6 / 4° photo guesses. |
| Race / ring split | r ≈ 56.75 mm | **Assumed:** midway between the two PCDs. The stool flange ID (r 57.5) and the spacer OD (r 56.0) are set to it. A ±1 mm error changes nothing: the flange still carries only the outer ring and the spacer only the inner ring. |
| Capacity | 88 lb / 40 kg | Feature bullets and size chart. |
| Balls | 5 mm | Feature bullets. |

The title, product-details "Item Diameter", and A+ copy also say
"6-inch diameter" (152.4 mm). That is treated as the size class; the
design uses the table and the dimensioned photo (140 mm). Rubber pads
(4 + 4) occupy the same holes as the screws — pull them out.

The deck is a few kilograms of PETG; the pucks ride on the track, not
on this bearing, so 88 lb is plenty.

**Which plate is which (assumption).** Jim's photo of the outer-ring counterbores shows the face the deck sits on, so that face is the top. The normal lazy-Susan arrangement then holds: each plate's screws go in from the side where the counterbore lets the head sit flush, and the shank goes into the printed part on the far side. Outer ring: screws from above into the stool. Inner ring: screws from below into the deck. If the bearing is mounted the other way up, swap which part each screw set goes into; the printed parts would have to be mirrored.

The bearing sits at z = 91.8–101.8, on the stool flange (no locating pocket, which would be a downward face in the flange-down print), with the 1.2 mm spacer on the inner ring (z 101.8–103) and the deck on the spacer (underside z = 103, unchanged). The stool is 1.2 mm shorter than before for the same reason.

## Drive

- **Ring:** 120-tooth external GT2, fused to the drive hub, 8 mm
  wide, printed axis-up with a bed-side flange only. Pitch diameter
  76.39 mm. The old ring-to-hub M3 bolts are gone.
- **Pinion:** [WINSINN GT2 20T, 5 mm bore, 6 mm belt, 5-pack](https://www.amazon.com/dp/B077GNZK3J),
  ASIN B077GNZK3J, about **$6.99**.
- **Ratio:** 6:1  (better than the 5:1 minimum).
- **Belt:** [Bemonoc GT2 280-2GT-6 closed loop, 6 mm, 140 teeth, 10-pack](https://www.amazon.com/dp/B014SLWP68),
  ASIN B014SLWP68. Fetched 28 Nov 2026: **$9.99**, in stock.
- **Centre distance:** 61.80 mm nominal, with the motor slotted from
  −1 to +4 mm (slide it out to tension, then tighten the four NEMA
  screws). The 17HS4401 is along machine **0°** (pickA / +X), shaft
  pointing down. A placement on a 22.5° seam put a NEMA corner into a
  corner weigh frame (those frames reach inward to r ≈ 63). On a
  cardinal axis the side-station frames only come in to r = 100.7.
  Orient the motor so a **flat faces radially out**; at full slide
  the body is at r ≤ 87, 13 mm inside the track's inner edge (r = 100).
- **Stack, bottom to top (t89u, belt plane lowered from z = 32 to 11):**
  yoke arc z 0–5; hub belt flange z 7–8, teeth z 7–15 (belt centre
  z = 11); pulley z 6–22; 1 mm gap; mount plate z 23–29; motor face
  z = 29, body z 29–69, shaft end z = 7. The old stack had the mount
  plate and the pulley *inside* the motor body (see "Latent bugs").
- **Idler arm: removed.** The old optional arm had no mounting point
  at all (its M5 pivot needed a nut and nothing in the pack carried it).
  The slotted motor mount is the tensioner. If you later want an idler,
  it is a new part, not a spare.
- **Tie to the frame:** the two spider yokes carry the stool and the
  mount, and bolt to the 2020 bottom rails with M5 T-nuts.
- **TMC2209:** STEP/DIR/EN on Pi GPIO, 12–24 V, as already discussed.
  The 16-channel PWM board is not used for the stepper.

A 160-tooth ring (8:1) was considered, but it wants a 400 mm belt and
a ~100 mm centre distance, which puts the NEMA17 body into the track.
6:1 in the centre well is the clean fit.

The GT2 tooth profile on the ring is a printable trapezoidal
approximation (tip 0.60 mm, height 0.75 mm, pitch 2 mm). Print 0.2 mm
layers, 5–6 perimeters, and test-mesh with the 20T pulley before a
final print. A 0.1–0.2 mm radial shrink-comp can be added if the belt
is tight.

## Home sensor

A unipolar hall (A3144 / AH3144, TO-92) sits in a printed fin on
the 90° stool leg (no separate bracket). The fin's inner face is
3.8 mm from the hub tube (r = 40.8, just outside the hub's belt flange so the hub can be lowered past the fin), then ramps out to the flange so it
meets the flange and prints flange-down with no shelf. A 6 × 3 mm
neodymium is seated in the hub tube wall at z = 50. Home is when the
magnet is at machine 90° (load). Any equivalent unipolar hall pack
is fine; a typical 10-pack is
[https://www.amazon.com/dp/B01N47P67U](https://www.amazon.com/dp/B01N47P67U)
— confirm the listing still matches before ordering.

## Assembly order

1. Print everything. Pull the clear rubber feet out of the bearing.
2. **Pedestal, upside down.** Stool on the bench flange-down, feet up.
   Lay the two yokes on the feet (arcs face-down on the feet) and the
   mount legs beside them. Drive the eight M3×20 from the yoke
   undersides (heads sink into the counterbores) into the feet and mount
   legs. Flip the assembly and set it on the table; the M5×16 go
   through the pads into the T-nuts (heads face inboard).
3. Bearing onto the stool flange (outer-ring counterbores up); the four
   outer-ring M4×20 go in from above. Lay the 1.2 mm spacer on the inner
   ring, holes in line with the inner holes.
4. **Deck and hub.** Screw the four quadrants together (12 × M3×20 into
   the thread blocks). Prop the deck up and push the hub up through the
   bore from underneath; drive the eight hub M3×20 from the deck top.
   Put the belt on the ring. Lower the deck and hub onto the bearing
   (the hub clears the finished mount, the hall fin and the bearing
   bore; `verify.py` sweeps it), align the inner ring holes and drive the
   four inner-ring M4×20 up from below (their counterbores face down).
5. Drop the motor and pulley in from above (the pulley passes through the
   plate's Ø22.6 opening) and tighten the four M3×6 from below with a
   ball-end key. The belt passes 1–2 mm from the two inboard screws;
   slide the motor out to tension, then tighten.

## Printed-part notes

The K1 Max will bridge the small round hole roofs. The longest is the
Ø8 head pocket in the deck underside. Everything else is a round hole,
counterbore, or M3/M4/M5 crown. No groove or recess is cut into the deck any more. No mid-air shelves.

## Latent bugs found and fixed in t89u

All of these were in the previous (v2.4 deck) design:

1. **Both yokes occupied the same plane as the floor ring**: 29,475 mm³
   of overlap each (z 0–5, r up to 78). It could not be assembled.
   Fixed by folding the ring into the yokes (180° arcs).
2. **The mount plate, the pulley and the motor body overlapped** (plate
   ∩ motor 6,916 mm³, plate ∩ pulley 73 mm³, motor ∩ pulley 1,445 mm³):
   the plate was at z 36–42 and the motor body at z 36–76. Fixed by
   lowering the belt plane to z = 11 and putting the plate under the motor
   face.
3. **The seam clearance hole was an internal void**: it started 7 mm
   inside solid plastic, so a screw could not be put in.
4. **Stool leg inner end (r = 61) ran under the rotating bearing inner
   ring** (which bottoms at z = 93, the legs' top), and the r = 62 foot
   hole broke out of the leg end. Legs now start at the flange ID (r =
   63.5).
5. **The deck underside (z = 103) rested on the stationary outer ring**
   as well as the inner ring (both are flush at z = 103), so it would have
   dragged. Fixed first with a V-groove, now with a 1.2 mm spacer ring on
   the inner ring.
6. **The outer-ring screw heads would have hit the deck** (screw heads from
   above at z 103–107 against a deck at z ≥ 103). Pockets added.
7. **The hub's belt flange (r = 39.95) overlapped the hall fin face
   (r = 38.5)** by 0.88 mm³, and would have blocked lowering the hub past
   the fin. The fin face is now at r = 40.8 (3.8 mm magnet gap).
8. The old `verify.py` merged parts into one compound before testing, so
   it hid bugs 1 and 2 (it reported 0.00). The new one tests every part
   pairwise as its own solid, at three motor slide positions.

## Checks (all run in this pack)

`python verify.py` (4 min). Output saved as `verify_output.txt`.

- **Pairwise, all 13 deck-pack solids** (4 quadrants, hub, bearing, spacer, stool,
  2 yokes, mount, motor, pulley) at motor slide −1 / 0 / +4: **0.00 mm³**.
- **Screw paths**: all 31 screw groups free in their clearance holes, end
  in the intended thread part, touch nothing else, and every head sits in
  free space.
- **Assembly sweep**: the hub belt flange and lip swept straight down the
  axis hit nothing.
- **Against the machine**, all **0.00 mm³**: fixed pack and bearing vs the
  four track quadrants and the 2020 frame; the deck/hub swept at 0, 7.5,
  15, 22.5, 30, 37.5 and 45° vs frame, tracks, and the fixed pack; all
  eight weigh frames, bases, load cells vs the fixed pack (motor at both
  ends of its slot) and the rotating group; the M5 rail-screw heads vs
  tracks, frame, weigh frames and bases; the eight carriage pucks vs the
  deck quadrants and the fixed pack.
- **Overhang**: `print_check.py`, per part (table above).
- The printed track was not modified.

Part-count history: 15 (v2.3) → 10 (t58u) → 9 (t89u) → **10 (t92, spacer)**.

## Files

- `dparams.py` / `parts.py` — parameters and solids
- `verify.py` — engagement, belt math, pairwise interference, screw
  paths, assembly sweep, machine interference
- `print_check.py` — per-part overhang audit and print-orientation render
- `export_all.py` — STEP/STL export and print estimates
- `step/` and `stl/` — printables (see "Print these"), use-orientation
  parts, assemblies
- `renders/`
  - `deck_print_orientation.png` — each part as printed, round-hole roofs in red
  - `deck_top.png`, `deck_exploded.png`, `deck_drive_closeup.png`,
    `deck_machine_iso.png`, `deck_section_load_and_high.png`
  - `full_assembly_iso.png`, `full_assembly_cutaway.png`,
    `full_assembly_side.png`
  - `plate_deck_quadrants.png`, `plate_spider_yokes.png`,
    `plate_deck_other.png`, `plate_carriages.png`

## Assumptions to verify

1. Bearing: OD, bore, thickness, both PCDs, hole size and the 0° offset are
   Jim's measurements. Still assumed: the race radius (r 56.75), the
   counterbore size (about Ø9–10) and which face is the top (see
   "Bearing"). The holes in the printed parts are fixed round holes.
2. Confirm the rubber pads pull out of the through-holes cleanly, and
   that an M4 flat head sits flush in the countersink. If the counterbores
   are cylindrical, use M4×16 socket caps instead of M4×20.
3. 88 lb is a furniture rating; the load is only the deck, and the
   pucks ride on the track.
4. Caliper the 17HS4401 body length, shaft, and the depth of the M3
   threads in its face. The mount assumes a 40 mm body, a 22 mm shaft,
   and **at least 3.2 mm of thread** for the M3×6 (typical NEMA17 holes
   are 3–4.5 mm deep). If they are shallower, use M3×5 or sink the
   pockets less (`FLOOR_CB_DEPTH`).
5. Mesh the printed 120T ring with the 20T pulley and the 280 mm belt
   before gluing anything down. Tension with the motor slot (−1 to +4 mm).
6. Orient the NEMA17 with a flat radially out. Confirm the motor at
   machine 0° (the +X / pickA side) is a convenient place to work around.
7. The 3 mm air gap above the frame top (z = 100) is enough after the stool is
   levelled; shim under the stool flange if the deck is high or low.
8. The hall-to-magnet gap is now 3.8 mm; glue the magnet in with the
   south (or north — pick one and stick to it) facing the sensor. If
   the A3144 does not trip, shim the sensor forward in its 5.2 mm hole.
9. Confirm the A3144 pack still matches before ordering, and that the
   belt and bearing listings are still the same SKUs.
10. Confirm the weigh-base height is z = 6 at the underside, and test-fit
    one yoke under a side-station base (1 mm designed gap) and that the
    jogged pad at y = 88 on the +X rail clears the printed ear and still
    finds the T-slot. The M5×16 cap heads now sit 5 mm proud of the pad
    inboard face (the old button heads were shorter); `verify.py` shows
    them clear of the weigh frames and bases.
11. Confirm your extrusion has a 6 mm slot, as assumed for the M5 T-nuts.
12. M3×20 into the 2.9 mm holes is a long thread-forming run, but the
    holes only cut ~0.05–0.2 mm; if a screw is stiff, run it in and out
    once or open one hole with a 3.0 mm drill.
