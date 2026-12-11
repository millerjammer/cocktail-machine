# v25 concept B2v2: original Ø90 puck cylinders, 8 U-slots, printed 6:1 drive

Jim: "Make sure you use the puck carriers from the original design. How many cups can we support if we use the existing lazy Susan bearing and it's ok if the holes break out a bit on the edges." Then: "I'd prefer to use the NEMAs we already have."

Concept-level block model (`model_discs_v2.py`). The earlier variants are kept (`model.py`, `model_discs.py`, their READMEs and renders). Nothing pushed, uploaded or bought. v24 untouched.

Renders: `renders/discs_v2_iso.png`, `renders/discs_v2_top.png`.

## The original puck
The carrier is the v24 **puck cylinder**, not a new Ø66 puck.

- Source: `cad/v24_2020/carriage/parts.py` `make_cylinder()`, parameters in `cad/v24_2020/carriage/cparams.py`. STEP: `cad/v24_2020/carriage/step/puck_cylinder.step`.
- **Ø90 × 35.5 mm** (CYL_OD 90, CYL_H = WELL_FLOOR_T 3.5 + WELL_DEPTH 32).
- Conformal well for the **Norme 9 oz** cup (Amazon B0C24GJXLX): rim Ø89.92, base Ø50.80, height 70.10. Rim stands about 38 mm above the cylinder, so a guest can grab it.
- Deck hole was Ø91.2 (0.6 mm radial clearance). The upper disc uses that same hole.
- 4 M5 bosses on a 68 mm PCD in the floor (for the old chassis). Drain holes in the floor. Printed floor-down, no supports.
- The v23 puck was also Ø90, but 24 mm tall with a different well. The v24 cylinder is the one the rotating deck was designed to drive.

### How it sits on the lower disc (no redesign)
The wheeled chassis, trail rocker and TPU tires are track-specific and are **not used** (Jim already dropped the rocker arms). The cylinder itself was always the "deck-driven keel": a round body pushed by a hole in a turning plate, with a flat floor.

In B2 it sits on that flat floor and slides on the fixed lower disc (PTFE or UHMW tape on the underside). The 4 M5 floor holes are unused and do not protrude. The drain holes will drip onto the pad or disc, as they did before.

**Flag, not changed:** the original cylinder has a sharp 90° bottom edge, so a 0.4 mm proud pad may catch. Options later: a 1 mm chamfer on the cylinder (small adaptation), or a flush pad. The pad already has a 0.4 mm lead-in chamfer. Tape has to be a ring or pads, not a full disc, because of the drain and M5 holes. The upper disc is only 12 mm thick, so it engages about 12 mm of the 35.5 mm wall (the old deck collar was much taller).

## How many cups?  Eight.
Rule used: U-slots may break out at the rim, but each hole is centred so **at least 60% of the carrier circumference stays wrapped** (a 216° horseshoe). That keeps a positive outward catch, so a puck cannot walk out of the slot. The lower disc may let a puck overhang its edge, as long as most of the floor and the weigh pad under the centre stay on the disc.

Both discs are Ø290 (K1 Max limit). The TamBee bearing is Ø140. The original puck is Ø90, hole Ø91.2, cup rim Ø89.92 (the pucks, not the rims, limit spacing).

Without breakout this is impossible: bearing clearance wants R ≥ 116.5 mm, a fully-on hole wants R ≤ 99.4 mm.

With breakout, at R = 122 mm:

| N | At R=122, gap between Ø90 pucks | Wrap | Notes |
|---|---|---|---|
| 8 (touching) | 0.3 mm at R=117.6 | 66% | printable clearance is too tight |
| **8, recommended** | **3.4 mm** (rim gap 3.5 mm) | **61.9%** | 7 mm to the bearing, 22 mm outer overhang, 81% of the floor still on the disc |
| 8, 5 mm gap | 5.3 mm at R=124.1 | 60.1% | just on the wrap limit |
| 9, touching | needs R=131.6 | **54%** | 32 mm overhang, 31% of the floor off the disc. Not recommended |
| 10 | hole centres on or outside the rim | <50% | no |

**Answer: 8 cups.** That is also the largest count that meets the 60% wrap rule. 9 is only possible if we accept a wide U-slot (~54% wrap) and a large overhang; I would not.

Cup rim size: the Norme 9 oz rim (Ø89.92) is 0.08 mm inside the cylinder, so the cylinders touch first. A rim above about Ø90 + 3.4 = Ø93.4 would touch a neighbour at this spacing. Larger cups would mean skipping every second position or a bigger disc (segmented, past 290 mm).

The pucks overhang the lower disc by 22 mm (about 19% of the floor area). The Ø70 weigh pad is under the centre and is clipped to the disc envelope, so it also breaks out slightly at the outer edge. The overload ledge becomes a horseshoe, open outward; it still works.

## Weigh pads and cross sticks
Unchanged in principle. Cutouts exist at the 4 cardinals (N pour, S load/serve, E, W). The two 400 mm cross sticks at y=±55 sit under the 45° positions, so those four cannot have cells with this frame. **Baseline: 2 pads + 2 cells (pour and load/serve). Maximum: 4.** E and W get plugs until there are more cells. 8 weighed stations is not possible here.

## Drive: Jim's 17HS4401, printed 6:1, no gearbox
The v24 deck is designed around a **17HS4401** NEMA17: 40 mm body, 5 mm D-shaft, 22 mm shaft, ~0.40 N·m holding (40 N·cm), 1.7 A, on a TMC2209. (`cad/v24_2020/deck/dparams.py`, `nema17_17HS4401.step`.) The BOM also lists a 42×48 mm ~0.5 N·m / 59 N·cm class turntable motor; the earlier owned-parts note said that one was still to buy as of v2.2, while the Iverntech NEMA17 + 310 mm T8 is reserved for a stir lift. I sized the reduction for the weaker 17HS4401 so either motor works. Do not use the Iverntech for the turntable.

**Why not direct drive:** 8 full cups sliding on PTFE (μ ≈ 0.15) at R=122 need about 0.67 N·m, plus climbing the 0.4 mm pad chamfers, call it **0.80 N·m**. The 17HS4401 has about 0.32 N·m running at a slow index, so a bare motor is not enough.

**Chosen drive:** a printed **module 2 mm, 16T pinion / 96T ring = 6:1** gear set under the lower disc. A printed hub comes down through the bearing bore and bolts to the ring. The 17HS4401 hangs from a printed mount on the two cross sticks, along +X, shaft up, with ±2.5 mm radial slots to set the mesh. Production tooth form should be herringbone (self-centring, no axial thrust); the block model shows the same envelope as a spur.

Torque at the disc: 0.40 × 6 × 0.70 (printed-gear efficiency) ≈ **1.68 N·m**, about **2.1×** margin on 0.80 N·m. Comfortable even if friction is a bit worse.

Indexing: 200 steps/rev × 8 microsteps × 6 = 9600 steps per disc turn. A 45° index is 1200 steps. Resolution 0.0375° ≈ 0.08 mm at the cup. Printed-gear backlash of ~0.3 mm at the pitch radius (96 mm) is 0.18° ≈ 0.38 mm at the cup. The pad has 1 mm radial play. **Always approach a station from the same direction** and the effective backlash is ~0. The motor slots take up mesh.

Alternative, if Jim has a 280 mm GT2 6 mm loop (the v24 deck belt) and his owned 20T pulleys: a printed 120T GT2 ring at 6:1, same as v24. His owned closed loops are ≤400 mm; a 600 mm loop would be needed for a larger ring. The printed gear needs no belt, so I went with that.

## How a drink is made
1. A puck waits at the front load/serve station (weighed). You put a Norme 9 oz cup in it, ice by hand.
2. The 17HS4401 turns the upper disc 45° at a time through the 6:1 gears. The cylinder is pushed by its U-slot and slides on the lower disc to the back pour station, under the fixed nozzle.
3. Pumps run one at a time. The pour pad reads the weight gain and each pump stops at its target.
4. The disc steps the cup back to the front. The guest lifts the cup out; the puck stays.
5. The other six positions are waiting spots, so several drinks can be on the wheel at once.

## Printed parts (all flat, no supports, none over 290 mm)
| Part | Qty | Size (mm) | Notes |
|---|---|---|---|
| lower_disc | 1 | Ø290 × 12 (largest) | top up; U-notches at the 4 cardinals. No overhangs |
| upper_disc | 1 | Ø290 × 12 | underside on the bed; 8 U-slots. Only round blind-hole roofs (126 mm²) |
| puck cylinder | 8 | Ø90 × 35.5 | **original v24 part, unchanged** |
| pad | 2 (4 max) | Ø70 × 12.4 | clipped to the disc envelope |
| plug | 2 | ~Ø72 × 3 | E/W until cells 3 and 4 |
| bearing_spacer | 1 | Ø112 × 1.2 | |
| drive_hub | 1 | Ø80 × 51 | flange on the bed, tube up. 19 mm² hole roofs |
| ring_gear | 1 | Ø196 × 14 | teeth up, no overhang |
| pinion | 1 | Ø36 × 14 | teeth up, D-bore for the 5 mm shaft |
| motor_mount | 1 | 70 × 110 × 30 | plate on the bed, legs up to the sticks, no overhang |
| nozzle_arm | 1 | 44 × 96 × 40 | round holes only |
| pump_strip | 2 | 180 × 6 × 36 | |

Plus 4 reused 4 mm cell spacers (8 with four cells). About 24 printed pieces in 12 designs (8 of them the original cylinder). Overlap check: 84 solids, no unexpected overlaps (gear mesh and the cup sitting in its well are expected).

## 2020 and bought parts
Reused: 2×400 X rails, 2×360 Y rails, 4×80 mm risers as legs, brackets, T-nuts, TamBee bearing, 17HS4401, TMC2209, 2 (or 4) load cells, 4 mm spacers, the v24 puck cylinders if already printed.

New, 400 mm uncut: 2 cross sticks + 1 mast = 3 sticks.

Bought (not ordered): 8 peristaltic pumps + tubing ~$60–110, PTFE/UHMW tape ~$8, HX711 ×2 ~$5, a few angle brackets and M5/M4/M3 screws ~$25, 2 kg or 5 kg cells if swapping ~$0–30. **No gearbox, no belt required.** Baseline about $110–180, plus Pi, PSU and driver if not owned. The 5:1 planetary gearmotor from the previous variant is dropped.

## Risks
- Sharp puck edge vs 0.4 mm proud pad (flag above). Test one station first.
- Spills through the 1 mm pad gaps and the puck drains onto the cells. Seal the cells; drip tray later.
- Printed-gear wear and mesh: PETG, module 2 mm, herringbone preferred. Check backlash after a few hundred indexes. Unidirectional approach.
- Hub length and flange fit in the Ø89 bore (4.5 mm radial). Caliper the 17HS4401 body and shaft.
- 1 kg cells at each pad still see about 0.5–0.8 kg (puck + full cup). 2 kg or 5 kg is safer.
- Ice by hand only.

## Questions
1. Is 8 cups with a 3.4 mm gap and 62% wrap the number you wanted, or would you rather have 9 with a wider slot?
2. Please confirm the turntable motor is the 17HS4401 (40 mm body) rather than a 48 mm / 0.59 N·m one. Either works with this 6:1.
3. Are the Norme 9 oz cups (Ø90 rim) still the plan?
4. OK with risers as legs, and with only pour + load/serve weighed at first?
5. Want a 1 mm chamfer added to the original cylinder's bottom edge so it walks onto the pad more easily?
