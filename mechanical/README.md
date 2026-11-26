# Mechanical design (v2.2)

![assembly](renders/assembly.png)

| View | File |
|---|---|
| Isometric | `renders/assembly.png` |
| Front | `renders/assembly_front.png` |
| Rear (pumps + bottle rack) | `renders/assembly_back.png` |
| Top | `renders/assembly_top.png` |
| Spoon lowered into a glass at station D | `renders/assembly_stir_down.png` |
| v2.2 belt drive (table hidden): GT2 ring, 600 mm loop, pulley, idler, idler rollers | `renders/v22_belt_drive.png` |
| v2.2 DIY stir lift (spine, rods, LM8UU carriage, Iverntech motor) | `renders/v22_stir_lift.png` |
| v2.2 printed 270T GT2 ring close-up | `renders/v22_gt2_ring_closeup.png` |
| All 46 printed parts | `renders/parts_plate.png` |

## Layout (mm, origin at the front-left-bottom corner of the frame)
* **Frame:** 2020 extrusion, **500 W x 490 D x 540 H**, from stock lengths with L-brackets: 10 x 500 mm
  (4 width rails, 4 uprights, station bar, pump rail 2), 4 x 450 mm depth rails, 1 x 300 mm drop rail (v2.2: one of Jim's
  400 mm extrusions cut down; a second one cut to 360 mm is the stir spine). Two cross rails lie on
  the top depth rails: the **station bar** (front face y = 230) carries the ice and stir modules, **pump rail 2** (y = 380)
  carries pumps 6-8. Overall with the stir motor on top: ~690 mm tall; ~730 mm wide with the side-mounted electronics box;
  ~760 mm deep with the bottle rack.
* **Deck:** 1/4" HDPE (500 x 490) on the bottom rails. Wipeable, stiff, and the turntable base screws into it.
* **Turntable:** 370 mm diameter, 6 printed sectors (lap-jointed, top sloped 1.5° outward) on a printed hub carrying a
  **270-tooth GT2 ring** (pitch Ø171.9, 8 mm band at z 76-84, cone lip below, Ø180 flange above as belt guides), on a 6"
  lazy-susan bearing raised by a printed riser. A NEMA17 under the deck (130.8 mm out at −120°) drives it through Jim's
  **20T GT2 pulley** and a **6 mm GT2 600 mm closed loop**: **13.5:1, 3600 microsteps per 60° index at 1/8**. Tension = radial
  ±4 mm motor slots; Jim's **toothless idler** on `tt_idler_post` presses the slack span in ~3 mm (wrap ~105° + idler ≈ 6
  teeth engaged). Belt + idler top out at z ≈ 88, under the puck feet (z 90). Three of Jim's **toothless GT2 idlers** (M5
  axles, r 168) under the rim stop it tipping when a glass is set down hard (they replace the 608s). A magnet in the home
  sector + A3144 hall sensor give the home position.
* **Pucks:** each slot has a 100 mm dish (glass sits in its locating rim) on a 60 mm foot that drops 4 mm through the sector.
  At station C the foot rides up a ramp onto the **pour pad** on the 5 kg load cell, lifting the dish 1.5 mm so the cell weighs
  only that glass. Everywhere else the dish rests on the sector.
* **Gutter:** a stationary 6-segment ring under the table rim (inner wall above the sector underside, outer wall 14 mm above
  the table) catches drips off the sloped top and drain grooves, plus the ice-barrel melt drain and rinse-cup overflow,
  and drains through a hose barb to a jug under the bench.
* **Station A (front):** load and pickup; IR sensor on the gutter wall.
* **Station B (back-right) ice:** 1.5 kg hopper (insulated outside with closed-cell foam) → 50 mm barrel with a 2-start
  auger on a JGB37 gear motor, chute ending just above the glass line. The **whole module hangs from a 10 kg bar cell** on the
  station bar, so ice is metered by the hopper's weight loss (no scale under the glass needed). Jam = no weight change
  for 2 pulses → reverse, retry up to 3 times, then fault.
* **Station C (back) pour:** the dispense head (v2.2: 37 mm nozzle face, 5 x 8 mm + 3 x 5 mm tube channels) on a rail arm
  hanging from the drop rail, nozzle 14 mm above the tallest glass (145 mm). The pour cell checks the glass and verifies the pour.
* **Station D (back-left) stir (v2.2 DIY lift):** a 2020 spine (360 mm) hangs off the station bar's back face on
  `stir_hanger`. `stir_bottom_block` (z 310-330, bronze 8x12x15 bushing) and `stir_top_block` (z 600-620, Iverntech NEMA17
  with its 310 mm T8 screw pointing down) clamp the spine and hold **2 x 8 x 300 mm rods** (x = stir ± 21 mm). The
  `stir_carriage` runs on **4 x LM8UU**, carries the T8 flange nut and clamps the JGA25 gear motor; the spoon is Jim's 5 mm 304
  rod in his 5 mm rigid coupler (4 mm motor shaft sleeved with 5 mm brass tube). 190 mm stroke, carriage z 336-576.
  Parked, the spoon sits in a servo-swung rinse cup that pump 9 fills; the servo bracket bolts to the bottom block.
* **Pumps:** 5 + rinse on the top-back rail (x = 50…450), 3 on pump rail 2 (x = 250/330/410). Heads face outward. v2.2:
  **pumps 1-4 and 8 are Kamoer KPHM400 high-flow pumps** on 76 mm `pump_bracket_hf` (fits the 80 mm pitch).
* **Bottles (fixed v1 collision):** five 2-bottle racks in **two rows behind the frame** (y = 540 and 672), 9 positions
  (8 spirits/mixers + rinse water). Nothing inside the frame's footprint. Checked by `bottles_frame` below.
* **Electronics box:** outside the right side rails (M5 through the box wall into rail T-nuts); 12 MOSFET pockets, 2 HX711
  pockets, perma-proto standoffs for the TMC2209s, MCP23017 and DRV8871, fan vent in the lid.
* **Front panel:** front-left upright, as v1 (QR window, e-stop, POUR button).

## Clearance checks (`check_clearance.py`, OpenSCAD intersections)
Each check intersects two groups of solids in OpenSCAD; an empty result (or zero-volume face contact) = pass.

| Check | What it proves |
|---|---|
| `bottles_frame` | Bottles + racks don't touch the frame (the v1 collision) |
| `glass_sweep` | The tallest/widest glass swept through 360° clears every station, the head, chute, spoon and frame |
| `table_sweep` | The rotating table clears the rollers, hall mount, pour base, gutter, motor mount, belt and idler |
| `foot_sweep` | Puck feet sweep clear of everything under the table except the intended pour pad |
| `hub_sweep` | Hub + GT2 ring swept (r 90.5) vs. the riser, motor mount, pulley, idler (face contact on the bearing only) |
| `ice_vs_rest` | The hanging ice module touches nothing but its yoke (so it weighs correctly) |
| `stir_vs_rest` | Stir module vs. frame, ice module, head, tubes |
| `stir_cup_vs_glass` | The swung-out rinse cup clears a glass at D |
| `spoon_down_vs_puck` | The lowered spoon stops above the puck (no crash at full `stir_depth`) |
| `belt_vs_static` | v2.2: the 600 mm GT2 loop clears the riser, lazy susan, gutter and IR mounts |
| `drive_vs_feet` | v2.2: pulley, idler, idler post and rollers stay under the puck-foot sweep |
| `under_vs_gutter` | v2.2: rollers, motor mount, hall mount and pour base clear the gutter ring |

Latest run: see `docs/TEST_RESULTS.md` (v2.2: 13 checks). Takes ~6 min with 5 checks in parallel.

## Fluid path (food safety by design)
Drinks: `bottle → stainless dip tube → silicone → pump → silicone straight through the head → glass`: silicone and stainless
only, as v1. **Ice** touches printed PETG (hopper, barrel, auger), so print those in food-contact-declared PETG with a steel
nozzle and hand-wash them after every event. The spoon is 304 stainless (v2.2, Jim's rod); the rinse cup holds only water.
The KPHM400s' pump tube is PharMed BPT (food/pharma grade).

## Files
* `scad/params.scad`: every shared dimension, with **MEASURE** notes on the parts that vary by seller.
* `scad/turntable.scad` (v2.2: `gt2_ring2d`, belt/idler helpers), `ice.scad`, `stir.scad` (v2.2 DIY lift): new in v2.
  `gears.scad` (involute gears) is kept as a library but no longer used. `dispense_head.scad` gained `rail_arm`;
  `pump_bracket.scad` and `bottle_stopper.scad` have `variant="hf"`.
* `scad/assembly.scad`: the whole machine (`-D tt_index=…`, `-D stir_z=…`, `-D cup_in=…` for poses). `scad/check.scad`: clearance groups.
* `build_stls.sh` exports all 46 STLs (~30 s). `render.sh` makes the 10 renders. `check_clearance.py` runs the 13 checks.
* `stl_report.py` (fit + volume), `print_estimates.py` (time/filament table), `print_schedule.py` (3-day print queue),
  `make_parts_plate.py` (overview layout).

## Parts not printed (mechanical)
| Item | How used |
|---|---|
| 6" lazy-susan bearing | Main turntable bearing between riser and hub. **Measure** both hole squares. |
| Jim's toothless GT2 idlers (4) + M5 x 30 + nylocs | 3 anti-tip rollers + belt tensioner |
| Jim's 20T GT2 pulley (5 mm) + GT2 6 mm 600 mm closed loop (buy) | Turntable drive |
| 6 x 3 mm magnet | Home sector, glued |
| 1/4" HDPE sheet | Deck |
| Jim's Iverntech NEMA17 + 310 mm T8, 2 x 8 x 300 rods, 4 x LM8UU, 8x12x15 bushing, 2020 x 400 (cut 360) | Stir Z lift |
| Jim's 5 mm rigid coupler + 5 mm brass tube sleeve (buy) | JGA25 4 mm shaft -> spoon |
| Jim's 304 stainless rod 5 x 300 | Spoon: flatten/bend a 15 mm paddle at the tip, deburr, polish |
| Food-safe silicone | Gutter laps, hopper seams |
| Closed-cell foam 6 mm | Hopper outside + lid pocket |
| 8 mm silicone drain tube | Gutter drain, ice-barrel drain, rinse-cup overflow |
| Stainless dip tubes, acrylic, rubber feet, L-brackets | As v1 |
