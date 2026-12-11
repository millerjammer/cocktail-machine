# v2.5 whole-machine concepts (Dec 5, 2026)

Fresh start after Jim's t102u note. There are no tracks, rocker arms or bolted
track joints. Each concept is one circular carousel on the TamBee bearing, on a
2020 frame of **uncut 400 mm sticks** joined by bought 3-way corner cubes and
L-brackets (no saw cuts in any concept). These are block models to compare
architectures, not production CAD. Source: `concepts.py`
(`/tmp/cqenv/bin/python concepts.py`).

Renders: `renders/concept_A_bottle_carousel.png`, `renders/concept_B_glass_turntable.png`,
`renders/concept_C_crown_lift.png`, `renders/concepts_side_by_side.png`.

Assumed for all three: 750 ml bottles (Ø80), glass Ø80 × 120–150, Raspberry Pi +
TMC2209 stepper driver + MOSFET board, 12 V supply, QR queue unchanged in software.
Owned parts reused: TamBee bearing, 400 mm 2020, 1 kg load cells, NEMA17.
The largest print in every concept is a Ø280 plate (under the 290 mm limit).

| | A Bottle carousel | B Glass turntable | C Bottle crown + glass lift |
|---|---|---|---|
| What moves | the 6 bottles (plate on the bearing) | up to 5 glasses (turntable) | 1 glass on a rotating arm + lift |
| Drives | 1 NEMA17 + belt, 1 linear actuator | 1 NEMA17 + belt, ice auger motor, stir motor, 8 pumps | 2 NEMA17 (rotate, lift), 4 pumps |
| Spirits | 6 × bar optic (gravity, 25 ml shots) | 8 × peristaltic pump | 5 × bar optic |
| Mixers | 4 pumps | included in the 8 pumps | 4 pumps (6th crown slot) |
| Ice / stir | by hand | ice auger + stir station | by hand |
| 2020 | 14 × 400, 0 cuts, 440 cube | 8 × 400, 0 cuts, base + gantry | 14 × 400, 0 cuts, 440 cube |
| Printed parts | ~7 | ~14 | ~8 |
| Size | 440 × 440, ~760 tall with bottles | 440 × 440 × 420, bottles behind | 440 × 440, ~760 tall |
| Rough cost (new parts) | ~$180 | ~$230–270 | ~$190 |
