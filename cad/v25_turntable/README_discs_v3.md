# v25 concept B2v3: 6 original Ø90 pucks, Ø280 discs, flush weigh pads

Jim: "Can we reduce it to 6 cups and make the disk fit on my printers table in one shot I have k1 max. Can we make the weight cell flush?"

Concept-level block model (`model_discs_v3.py`). Earlier variants are kept (`model.py`, `model_discs.py`, `model_discs_v2.py` and their READMEs and renders). Nothing pushed, uploaded or bought. v24 untouched.

Renders: `renders/discs_v3_iso.png`, `renders/discs_v3_top.png`, `renders/discs_v3_section_station.png`.

## The short answers
- **Yes, 6 cups.** The original v24 Ø90 puck cylinder is unchanged. Cups sit 29 mm apart.
- **Yes, both discs print in one piece on the K1 Max.** They are Ø280 × 12 mm, which leaves about 10 mm of margin on the 290 mm usable bed (the bed itself is 300 × 300).
- **Fully enclosed holes are still impossible** with the Ø140 bearing and the Ø90 pucks: that would need a disc of at least Ø327 mm. The U-slots still break out a little, but they keep 60% wrap, so a puck cannot walk out.
- **Yes, the weigh pads are flush** with the lower-disc top. A 0.5 mm relief around each pad, larger than the puck floor, means that at the station the puck sits on the pad only, so the weight is accurate. There is no step up or down, so the sharp bottom edge of the original cylinder no longer has to climb a proud pad. The 0.5 mm overload stop is hidden under the pad cap.

## Packing (6 cups, Ø280 discs, TamBee Ø140 bearing)
Station radius R = 119 mm, hole Ø91.2 (the original deck clearance of 0.6 mm).

| | |
|---|---|
| Disc diameter | **Ø280 mm** (10 mm margin vs the 290 mm usable bed) |
| Pitch radius | 119 mm |
| Puck-to-puck gap | 29.0 mm |
| Cup-rim-to-rim gap (Norme 9 oz, Ø89.92) | 29.1 mm |
| Wrap of each U-slot | **60.0%** (216° horseshoe; same rule as v2) |
| Bearing clearance (puck inner edge to Ø140) | 4.0 mm |
| Puck overhang past the disc edge | 24 mm (about 19% of the floor is off the disc; the pad still supports the centre) |

A fully-on hole at R = 119 would need a disc of Ø329 mm, which will not fit the K1 Max. So a little breakout remains; 60% wrap is the minimum I would accept, and Ø280 lands exactly on that line. Going smaller than Ø280 would drop wrap below 60%.

## Flush weigh pad
The pad top and the lower-disc top are at the same height (0.0 mm nominal).

Around the pad, the disc has a **0.5 mm deep relief, Ø96**, which is larger than the puck floor (Ø90). At the station the puck is over the relief, so it touches the pad only and the cell reads a clean weight. While sliding, the puck rides on the disc top, which is at the same height as the pad, so it neither steps up nor down. The relief lip and the pad rim are chamfered so the 0.5 mm moat is a shallow ramp, not a square ditch. The 3.5 mm puck floor bridges it easily.

The overload stop is unchanged in spirit: the underside of the pad cap sits 0.5 mm above a printed ledge. A hard press bottoms on the ledge instead of bending the cell. The cap is Ø70; the stem is Ø64 in a Ø66 hole.

This is better than a proud pad for the original cylinder, which has a sharp 90° bottom edge (that catch was flagged in v2).

The check confirms it: at the pour station the puck-to-pad distance is 0.00 mm (contact) and the puck-to-disc distance is 0.50 mm (the relief).

## Weigh stations and the cross sticks
With 6 positions at 60°, pour (back, +Y) and load/serve (front, −Y) land on the Y axis. The other four sit at 30°, 150°, 210° and 330°, at y = ±59.5 mm.

The previous sticks at y = ±55 would have run right under those four. I moved the two 400 mm cross sticks out to **y = ±90**. Pour and load cells stay along X and clear the sticks by 13 mm. The mid-station cells also run along X and clear the sticks by 14 mm. The 17HS4401 still hangs from the two sticks, and the Ø280 disc is better supported (the sticks are 180 mm apart, under mid-radius).

- **Baseline: 2 pads** (pour and load/serve). The other four stations get flush plugs so a sliding puck does not drop into a hole.
- **Maximum: 6 pads**, one at every position, if you have enough cells.

## Drive (unchanged in principle)
Jim's **17HS4401** NEMA17 (40 mm body, 5 mm D-shaft, ~0.40 N·m holding) drives a printed **16T pinion / 96T ring, module 2 mm, 6:1**. The ring hangs under the lower disc on a hub that comes down through the bearing bore. No gearbox, no belt.

With only 6 cups the sliding friction is lower than for 8 (about 0.60 N·m vs 0.80 N·m), so the 2× margin gets a little better. Always approach a station from the same direction to take up printed-gear backlash (~0.4 mm at the cup).

## How a drink is made
1. A puck waits at the front load/serve station (flush pad, weighed). You put a Norme 9 oz cup in it, ice by hand.
2. The 17HS4401 turns the upper disc 60° at a time through the 6:1 gears. The cylinder slides on the lower disc, level the whole way, to the back pour station under the fixed nozzle.
3. Pumps run one at a time. The pour pad reads the weight gain and each pump stops at its target.
4. The disc steps the cup back to the front. The guest lifts the cup out; the puck stays.
5. The other four positions are waiting spots.

## Printed parts (all flat, no supports, all well under 290 mm)
| Part | Qty | Size (mm) | Notes |
|---|---|---|---|
| lower_disc | 1 | Ø280 × 12 (largest) | top up; flush face, 0.5 mm reliefs. No overhangs |
| upper_disc | 1 | Ø280 × 12 | underside on the bed; 6 U-slots. Only round blind-hole roofs (126 mm²) |
| puck cylinder | 6 | Ø90 × 35.5 | **original v24 part, unchanged** |
| pad | 2 (6 max) | Ø70 × 12 | contact face on the bed; cap is flush in use |
| plug | 4 | ~Ø95 × 12 | flush, stepped, so pucks slide over unused stations |
| bearing_spacer | 1 | Ø112 × 1.2 | |
| drive_hub | 1 | Ø80 × 51 | flange on the bed |
| ring_gear | 1 | Ø196 × 14 | teeth up |
| pinion | 1 | Ø36 × 14 | teeth up, D-bore |
| motor_mount | 1 | 70 × 200 × 30 | plate on the bed, legs up to the sticks, no overhang |
| nozzle_arm | 1 | 44 × 99 × 40 | round holes only |
| pump_strip | 2 | 180 × 6 × 36 | |

Plus 4 reused 4 mm cell spacers (12 if all six stations are weighed). About 22 printed pieces in 12 designs (6 of them the original cylinder). Overlap check: 92 solids, no unexpected overlaps. The original cylinder still shows its own 13 mm² of steep faces (the designed M5 hole tips); we did not change it.

## 2020 and bought parts
Reused: 2×400 X rails, 2×360 Y rails, 4×80 mm risers as legs, brackets, T-nuts, TamBee bearing, 17HS4401, TMC2209, load cells, the v24 puck cylinders if already printed.

New, 400 mm uncut: 2 cross sticks + 1 mast = 3 sticks (same as v2; the sticks just sit farther out).

Bought (not ordered): 8 pumps + tubing ~$60–110, PTFE/UHMW tape ~$8, HX711 ×2 ~$5, brackets and screws ~$25, 2 kg or 5 kg cells if swapping. No gearbox, no belt. Baseline about $110–180, plus Pi, PSU and driver if not owned.

## Risks
- The 0.5 mm flush moat should be smoother than the old 0.4 mm proud step, but test one station: chamfer size and tape on the puck floor matter.
- Spills can still run through the 1 mm stem gap onto the cell. Seal the cells; drip tray later.
- Printed-gear wear: PETG, module 2 mm, herringbone preferred in production. Unidirectional approach.
- 1 kg cells still see about 0.5–0.8 kg at a pad. 2 kg or 5 kg is safer.
- Ice by hand only.

## Questions
1. Is Ø280 with a 10 mm bed margin and a little U-slot breakout (60% wrap) what you wanted?
2. Start with 2 weighed stations (pour and load), or fit cells at all 6?
3. Confirm the turntable motor is the 17HS4401 (40 mm body)? Either that or a 48 mm / 0.59 N·m motor works with this 6:1.
