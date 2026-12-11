# v25 concept B2: two stacked discs, loose pucks, weighed pad stations

Jim's idea: "2 central disks with 8 holes that rotate one on top of the other. The holes fit the cup carriers and the cups slide on the lower disk. The cutouts on the lower disk can have disks that support and weight at each station."
Concept-level block model (`model_discs.py`, run with `/tmp/cqenv/bin/python model_discs.py`). The earlier variant (`model.py`, README.md) is kept.
Nothing pushed, uploaded or bought. v24 untouched.

Renders (`renders/`): `discs_iso.png`, `discs_top.png`, `discs_top_lower.png` (upper disc and pucks removed, cells shown underneath), `discs_section_station.png` (close-up section of the pour station).

## How I read the idea
- Upper index disc: 8 round holes, turns on the TamBee bearing, driven by one motor.
- Each hole holds a loose puck (cup carrier). The puck holds the cup.
- Lower disc: FIXED to the frame. The pucks slide on its top face as the upper disc pushes them around.
- At a station the lower disc has a round cutout with a pad in it. The pad hangs from its own load cell, so the puck and cup are carried and weighed there.
- No vertical motion. Bottles upright behind. Base is the existing H-ring and 80 mm risers.

## How a drink is made
1. Guest orders by QR code.
2. A puck waits at the front LOAD/SERVE station (weighed). You put a cup in it, ice by hand. The scale confirms a cup is there.
3. The upper disc steps 45 degrees at a time. The cup travels to the back POUR station (weighed), sitting under the fixed nozzle.
4. Pumps run one at a time. The pour pad reads the weight gain and each pump stops at its target.
5. The disc steps the cup round to the front. Guest lifts the cup out; the puck stays.
Several cups can be on the wheel at once: the 6 non-weighed positions are waiting spots. Every move ends by approaching the station from the same direction (removes gearbox backlash).

## Layout and load path
- Legs and frame: the 4 x 80 mm aluminium risers go UNDER the H-ring as legs (z 0-80), H-ring on top (z 80-100). This makes room under the discs for the gearmotor and electronics. (Option: risers on top as before; then the motor needs a 34 mm body and 12 mm feet.)
- 2 new 400 mm sticks lie across the Y rails at y = +-55 (z 100-120), ends flush with the rails. Standard angle brackets, one flange on the rail top and one against the stick side.
- Lower disc (Ø290 x 12, z 120-132) sits on the 2 sticks and is screwed down with 4 x M5 flat heads into T-nuts.
- Bearing: outer ring screwed into the lower disc lip (4 x M4x20 from above). Inner ring carries the upper disc (1.2 mm spacer ring, 4 x M4x20 from below, same as the v24 deck).
- Upper disc (Ø290 x 12, z 143-155) floats 11.2 mm above the lower disc, carried only by the bearing. It touches the pucks sideways only.
- Gearmotor hangs under the lower disc (M3 from above), shaft up through the bearing bore, a flange hub joins it to the upper disc.
- Weigh station load path: cup -> puck -> pad flange -> pad stem -> 4 mm spacer -> load cell loaded end -> cell fixed end -> 4 mm spacer -> lower disc -> 2 sticks -> H-ring -> legs. The upper disc, bearing and motor do NOT go through the cells. Only puck + cup + liquid is weighed.
- Fixed pour nozzle on the 400 mm mast (as in the earlier variant), 8 pumps on the rear rail, bottles behind.

## Station layout and load cells
- Stations are the 8 hole positions at 45 degrees on R = 106. Cutouts exist at the 4 cardinal ones: N pour, S load/serve, E, W.
- Baseline: 2 pads + 2 cells (pour + load/serve). E and W get printed plugs until Jim has more cells.
- Maximum with this frame: 4 weighed stations. The two cross sticks block the 45 degree positions (the cells would hang into them). 8 weighed stations is not possible here, and only one nozzle exists, so it adds nothing. Recommendation: 2 cells now, 4 later if a second pour station or a garnish/ice scale is wanted.
- Cell count needed: 2 (baseline), 4 (max). Jim's 75x12.7 M4 cells: confirm how many he owns. Each pad cell sees one cup (about 0.8 kg full cup + puck), so a 1 kg cell is at its limit: use 2 kg or 5 kg cells at the pour and load stations.
- Cell mounting: both ends hang from the lower disc underside on 4 mm spacers (24x12.7x4, reused from the weigh pack). M4x25 flat head screws go from above through the disc/pad, flush with the surface, into the cell's own threads (about 10 mm engagement).
- N and S cells lie tangentially, E and W radially inward (fixed end on the motor bridge). All four sit clear of the sticks and motor.

## Pad, puck and gaps
- Pad: mushroom shape. Flange Ø70 x 2.9 sits in a Ø72 counterbore; stem Ø64 passes through a Ø66 hole. Prints with the puck face on the bed.
- Pad flange is 0.4 mm PROUD of the lower disc, with 0.4 mm chamfer. The puck's base is chamfered 1 mm. So the puck steps up onto the pad and rests on the pad only. At rest it floats 0.4 mm over the lower disc.
- Gap: 1.0 mm radial around the flange, 1.0 mm radial around the stem.
- Overload stop: flange underside is 0.5 mm above the counterbore ledge. Anything pressed down bottoms out on the printed ledge instead of bending the cell. Pulling up on the cup just lifts the puck off the pad (the puck is not attached), so no tension on the cell.
- Puck: Ø66 x 26 PETG, Ø60 x 8 recess for the cup base (2 mm lead-in), 1 mm chamfers top and bottom. Sits in a Ø68 hole in the upper disc (1 mm radial play). About 85 g solid, about 50 g with 20 % infill. Weigh the puck+cup before the pour and subtract it (tare).
- Low friction: PTFE or UHMW self-adhesive tape disc on the underside of each puck (on the puck, so there are no tape edges on the lower disc). PETG on PETG would be about mu 0.3; tape gives about 0.1-0.15.
- Anti-tip: puck is Ø66 and the cup's centre of mass is about 85 mm up, so it tips only above mu about 0.4. With tape (mu 0.15) there is a margin of about 2.5 x. The upper disc pushes it 11-23 mm above its base, which also helps. Ramp the motor.
- Cups: base up to Ø60, rim up to Ø77 (pitch between neighbours is 81 mm), height up to 140. Bigger cups need a bigger wheel (see risks).

## Disc sizes vs the K1 Max bed
- Both discs are Ø290 x 12, single prints with no supports and no splits (right at the 290 limit; check your slicer does not clip the purge line).
- Driven by: the pucks must clear the bearing (OD 140), so R >= 106, and 8 stations around it with a 68 mm hole each.
- If bigger cups are wanted (pitch above 81 mm) the discs grow past 290 and would need to be printed in segments. I do not recommend that.

## Printed parts (all flat, no supports, no printed-to-printed bolted joints)
| Part | Qty | Largest print (mm) | Notes |
|---|---|---|---|
| lower_disc | 1 | Ø290 x 12 | top up. No overhangs at all. About 680 g solid, long print (about 12-16 h) |
| upper_disc | 1 | Ø290 x 12 | underside on the bed. Only round blind-hole roofs (126 mm2). About 560 g solid |
| puck | 8 | Ø66 x 26 | base on bed, no overhang |
| pad | 2 (4 max) | Ø70 x 12.4 | puck face on the bed, stem up |
| plug | 2 | Ø72 x 3 | for E/W until cells 3 and 4 exist |
| bearing_spacer | 1 | Ø112 x 1.2 | |
| nozzle_arm | 1 | 44 x 112 x 40 | round holes only |
| pump_strip | 2 | 180 x 6 x 36 | |
Total: 18 printed pieces in 8 designs, plus 4 reused 4 mm spacers (8 with cells 3 and 4). Overlap check: 77 solids, no overlaps. Fixed clearances computed in model_discs.py.

## 2020 aluminium
- Reused (owned): 2 x 400 X rails, 2 x 360 Y rails, 4 x 80 mm risers (now legs), corner brackets, T-nuts.
- New standard 400 mm uncut: 2 cross sticks + 1 mast = 3 sticks. The rear pump rail is the existing rear X rail, so the earlier rear beam is gone. Optional front display sits on the front rail.
- New hardware: about 8 angle brackets for sticks and mast, a few more for the legs, T-nuts, M5x8.

## Bought parts, rough cost (not ordered)
| Item | Cost |
|---|---|
| 3 x 400 mm 2020 | $15 |
| Angle brackets, T-nuts, M5 screws | $25 |
| M4x25 flat head (8, or 16 with 4 cells), M4x20 flat head x8, M3x12 x4, M3x16 x4, M5x16 flat x4 | $15 |
| 8 peristaltic pumps + tubing | $60-110 |
| NEMA17 with 5:1 planetary gearbox (about 1.6 N.m out) | $30 |
| 8 mm flange hub | $8 |
| PTFE/UHMW tape | $8 |
| HX711 boards x2 (x4) | $5 |
| Rubber feet (optional) | $5 |
| 2-4 cells: owned, or 2 kg/5 kg swap | $0-30 |
Baseline about $190, worst case about $270 (plus Pi, PSU, driver if not owned).

## Risks and open items
- Motor torque: friction of 8 full cups on the lower disc is about 0.8 N.m at mu 0.12. A bare NEMA17 (about 0.4 N.m) is not enough, so I specified a 5:1 planetary gearmotor (the gearbox adds about 28 mm below the disc; it fits with 52 mm to spare to the floor). Backlash up to 1 degree is about 1.8 mm at the station; the 1 mm pad margin plus approach-from-one-side handles it.
- Hub length and shaft projection (about 20 mm) must match the flange hub; adjust with the 1.2 mm bearing spacer or a thicker spacer.
- Spills run through the 1 mm gaps around each pad onto the cell and its spacers. Seal the cells (silicone or conformal coating, tape the wire exits) and add a drip tray later.
- A thin 3 mm rim stays outside the pad counterbores at N/S/E/W (disc is at its 290 mm limit). It is only a lip, not structural.
- Pucks sliding over the pad edge and counterbore gap (1 mm): chamfers on both, tape on the puck. Test one station first.
- Neighbouring cups: rim above Ø77 will touch a neighbour. Large cups mean skipping every second position.
- Whole machine is 400 high at the mast. Cup rim 291 mm, nozzle arm underside 311 mm (20 mm clearance, 140 mm cups).
- Correction to the earlier variant (model.py): the motor bridge in the weighed plate was flush with the lip, so the turning inner ring would have rubbed on it. Fixed by lowering the bridge 1 mm (the new discs have the same 1 mm relief).

## Questions for Jim
1. Is my reading right: fixed lower disc, pucks slide on it, upper disc pushes them?
2. How many load cells does he own, and what rating? (2 needed, 4 max.)
3. Cup sizes: base up to Ø60 and rim up to Ø77 OK? Anything bigger?
4. Is 8 positions with only front, back, E and W weighable OK, or does he want weighing at the 45 degree positions too (needs a different frame)?
5. OK with risers as legs under the H-ring (more room, higher machine)?
6. OK with a 5:1 gearmotor instead of a bare NEMA17?
