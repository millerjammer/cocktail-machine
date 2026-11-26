# Print settings: Creality K1 Max (v2.2)

All 46 STLs fit the 300 x 300 x 300 mm bed (`python3 stl_report.py` checks every file). The largest are the electronics box
(260 x 180 mm) and the turntable sector (118 x 197 mm, nests head-to-tail two per plate). Every part prints **without
supports in the orientation it was exported in**, except a buildplate-only support under the ice barrel's chute.

**Global profile:** Creality Print or OrcaSlicer "Generic PETG", nozzle 240 °C, bed 75 °C, door closed, fan 40 %, textured
PEI with glue stick as release. 5 mm brim on the electronics box, hopper and gutter segments.

**Two nozzles (new in v2):**
* **0.4 mm** (hardened steel/stainless) for the GT2 hub ring, stir carriage, auger, dispense head, pour pad, clips and other small parts.
* **0.6 mm** hardened nozzle at 0.28-0.32 mm layers for the big parts (sectors, gutter, riser, hopper, box, racks, pucks,
  brackets). That roughly halves their print time and is what makes the 3-day schedule work. A nozzle swap on the K1 Max
  takes about 2 minutes. Group plates by nozzle where you can (the queue in `BUILD_GUIDE.md` does).
* **Food contact** (hopper, auger, barrel, rinse cup, puck dish): natural/uncoloured PETG from a brand that publishes a
  food-contact declaration, stainless/hardened nozzle (not brass), 4+ walls, 5 top/bottom layers. Ice touches these parts;
  drinks never do.

Times and weights below are **conservative estimates** from `print_estimates.py` (STL volume x wall/infill fill factor at
6.5 mm³/s effective with the 0.4 mm nozzle, 13 mm³/s with the 0.6 mm one). Treat them as ±30 % and re-slice for real numbers.

| Part (STL) | Qty | Size mm (X x Y x Z) | Material | Layer | Walls | Infill | Supports | g each | h each | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| `tt_hub_gt2_270.stl` | 1 | 180 x 180 x 24 | PETG | 0.12 | 5 | 40% gyroid | No | 276 | 9.29 | v2.2: 270T GT2 ring - bottom plate on bed, 0.12 layers + 0.4 nozzle for crisp 2 mm-pitch teeth |
| `tt_idler_post.stl` | 1 | 16 x 16 x 10 | PETG | 0.2 | 4 | 100% | No | 1 | 0.04 | v2.2: spacer under the owned toothless idler |
| `tt_motor_mount.stl` | 1 | 88 x 88 x 40 | PETG | 0.2 | 4 | 40% gyroid | No | 37 | 0.62 | Exported plate-down |
| `tt_riser.stl` | 1 | 184 x 184 x 36 | PETG | 0.24 | 3 | 20% grid | No | 136 | 2.28 |  |
| `tt_roller.stl` | 3 | 40 x 44 x 65 | PETG | 0.2 | 4 | 40% | No | 19 | 0.63 |  |
| `tt_sector.stl` | 5 | 118 x 197 x 12 | PETG | 0.2 | 4 | 25% gyroid | No | 83 | 1.40 | Underside on bed (textured PEI gives grip for pucks) |
| `tt_sector_home.stl` | 1 | 118 x 197 x 12 | PETG | 0.2 | 4 | 25% gyroid | No | 83 | 1.40 | Has the 6x3 magnet pocket; print in a contrasting colour = slot 1 |
| `tt_cap.stl` | 1 | 155 x 155 x 11 | PETG | 0.2 | 3 | 15% | No | 63 | 1.05 | Exported top-down |
| `puck_dish.stl` | 6 | 100 x 100 x 7 | PETG | 0.2 | 4 | 30% | No | 25 | 0.43 | Food-adjacent (glass sits on it) |
| `puck_foot.stl` | 6 | 60 x 60 x 19 | PETG | 0.2 | 4 | 30% | No | 23 | 0.38 | M3 x 5.7 inserts at the top |
| `gutter.stl` | 5 | 135 x 190 x 82 | PETG | 0.24 | 3 | 15% grid | No | 102 | 1.71 | Watertight: 3 walls, 5 top/bottom layers, seal laps with food-safe silicone |
| `gutter_drain.stl` | 1 | 135 x 190 x 82 | PETG | 0.24 | 3 | 15% grid | No | 105 | 1.77 | Hose-barb sector |
| `hall_mount.stl` | 1 | 24 x 30 x 65 | PETG | 0.2 | 3 | 40% | No | 10 | 0.35 |  |
| `pour_pad.stl` | 1 | 54 x 115 x 6 | PETG | 0.16 | 4 | 50% | No | 24 | 0.81 | Ramps up; sand the top smooth |
| `pad_spacer.stl` | 1 | 24 x 18 x 4 | PETG | 0.2 | 3 | 100% | No | 2 | 0.07 |  |
| `pour_base.stl` | 1 | 64 x 52 x 42 | PETG | 0.2 | 4 | 40% | No | 52 | 0.87 |  |
| `ir_mount.stl` | 3 | 23 x 26 x 66 | PETG | 0.2 | 3 | 40% | No | 14 | 0.46 |  |
| `ice_hopper.stl` | 1 | 144 x 130 x 176 | PETG | 0.24 | 4 | 15% grid | No | 204 | 3.42 | FOOD CONTACT: 4 walls, 5 top/bottom; vase-free |
| `ice_lid.stl` | 1 | 124 x 148 x 9 | PETG | 0.2 | 3 | 20% | No | 57 | 0.97 | Top face on bed; glue 6 mm foam in the pocket |
| `ice_lid_plug.stl` | 1 | 40 x 48 x 22 | PETG | 0.2 | 3 | 20% | No | 10 | 0.35 | v2.1: insulated plug for the lid top-up port; 5 mm foam in its pocket |
| `ice_fill_funnel.stl` | 1 | 52 x 50 x 41 | PETG | 0.2 | 3 | 15% | No | 20 | 0.67 | v2.1 optional: clip-in top-up funnel (nugget ice from a scoop) |
| `ice_barrel.stl` | 1 | 62 x 62 x 104 | PETG | 0.2 | 4 | 30% | Yes (buildplate only, under chute) | 70 | 2.37 | FOOD CONTACT |
| `ice_auger.stl` | 1 | 47 x 47 x 89 | PETG | 0.16 | 4 | 50% | No (2-start, 60 mm pitch) | 35 | 1.18 | FOOD CONTACT; print upright, slow outer walls |
| `ice_yoke.stl` | 1 | 158 x 34 x 34 | PETG | 0.2 | 4 | 50% | No | 49 | 0.83 |  |
| `ice_cell_bracket.stl` | 1 | 40 x 40 x 30 | PETG | 0.2 | 5 | 60% | No | 19 | 0.64 |  |
| `stir_hanger.stl` | 1 | 60 x 100 x 29 | PETG | 0.2 | 5 | 50% | No | 46 | 0.78 | v2.2: hangs the 2020 spine off the station bar |
| `stir_top_block.stl` | 1 | 66 x 59 x 20 | PETG | 0.28 | 4 | 40% gyroid | No | 49 | 0.83 | v2.2: Iverntech NEMA17 + rod tops (0.6 nozzle; ream rod holes 8.0) |
| `stir_bottom_block.stl` | 1 | 66 x 59 x 20 | PETG | 0.28 | 4 | 40% gyroid | No | 52 | 0.87 | v2.2: rod sockets + bronze bushing; exported top-down (0.6 nozzle) |
| `stir_carriage.stl` | 1 | 63 x 53 x 50 | PETG | 0.16 | 5 | 60% gyroid | No | 49 | 1.66 | v2.2: 4 x LM8UU press fit + T8 nut + spin-motor ring |
| `stir_servo_bracket.stl` | 1 | 37 x 55 x 58 | PETG | 0.2 | 4 | 40% | No | 18 | 0.61 | Exported side-plate-down |
| `rinse_cup.stl` | 1 | 61 x 50 x 44 | PETG | 0.2 | 4 | 100% | No | 20 | 0.68 | Watertight |
| `rinse_cup_arm.stl` | 1 | 40 x 16 x 4 | PETG | 0.2 | 4 | 100% | No | 2 | 0.08 |  |
| `head_rail_arm.stl` | 1 | 64 x 107 x 52 | PETG | 0.2 | 4 | 40% gyroid | No | 41 | 0.68 |  |
| `pump_bracket.stl` | 4 | 64 x 34 x 58 | PETG | 0.2 | 4 | 40% gyroid | No | 25 | 0.41 | Foot on bed: pumps 5-7 + rinse |
| `pump_bracket_hf.stl` | 5 | 76 x 38 x 74 | PETG | 0.2 | 4 | 40% gyroid | No | 35 | 0.59 | v2.2: Kamoer KPHM400 high-flow pumps 1-4 + 8 |
| `dispense_head.stl` | 1 | 66 x 66 x 90 | PETG | 0.16 | 5 | 40% gyroid | No | 128 | 4.32 | v2.2: wider nozzle, 5 x 8 mm + 3 x 5 mm tube channels (reprint) |
| `bottle_stopper.stl` | 4 | 36 x 36 x 31 | PETG or TPU 95A | 0.16 | 4 | 30% | No | 11 | 0.37 | Standard 5 mm tube lines |
| `bottle_stopper_hf.stl` | 5 | 36 x 36 x 31 | PETG or TPU 95A | 0.16 | 4 | 30% | No | 10 | 0.34 | v2.2: 8 mm tube (high-flow pumps) |
| `electronics_box.stl` | 1 | 260 x 180 x 65 | PETG (ABS ok) | 0.24 | 3 | 15% grid | No (bridges <60 mm) | 205 | 3.45 | v2 is bigger: reprint |
| `electronics_lid.stl` | 1 | 260 x 180 x 5 | PETG (ABS ok) | 0.24 | 3 | 20% grid | No | 93 | 1.57 | v2 size |
| `front_panel.stl` | 1 | 132 x 280 x 10 | PETG / PLA | 0.2 | 4 | 25% gyroid | No | 112 | 1.88 | Same as v1 |
| `qr_retainer.stl` | 1 | 113 x 113 x 2 | PETG | 0.2 | 3 | 100% | No | 12 | 0.39 | Same as v1 |
| `bottle_rack.stl` | 5 | 200 x 120 x 28 | PETG / PLA | 0.24 | 3 | 15% grid | No | 70 | 1.17 | v1 had 4: print 1 more |
| `bottle_rack_key.stl` | 4 | 11 x 12 x 4 | PETG | 0.2 | 3 | 100% | No | 1 | 0.02 | Optional |
| `cable_clip_wire.stl` | 30 | 16 x 16 x 9 | PETG | 0.16 | 3 | 100% | No | 1 | 0.03 |  |
| `tube_clip.stl` | 16 | 28 x 13 x 9 | PETG | 0.16 | 3 | 100% | No | 1 | 0.05 |  |
| **Total** | | | | | | | | **4166 g** | **86.0 h** | ~4.2 kg filament |

**Plate plan (K1 Max, 300 x 300 mm)** - plate time includes ~10 min heat/level/purge each.

| Plate | Contents | Est. time |
|---|---|---|
| 1 - Drive (critical path) | tt_hub_gt2_270, tt_motor_mount, tt_idler_post | 10.1 h |
| 2 - Base + pour scale | tt_riser, 3x tt_roller, hall_mount, pour_base, pour_pad, pad_spacer | 6.5 h |
| 3 - Sectors A | tt_sector_home + tt_sector (nested head-to-tail), 2x puck_dish, 2x puck_foot | 4.6 h |
| 4 - Sectors B | 2x tt_sector, 2x puck_dish, 2x puck_foot | 4.6 h |
| 5 - Sectors C | 2x tt_sector, 2x puck_dish, 2x puck_foot, tt_cap | 5.6 h |
| 6 - Gutter A + ice top-up | gutter_drain, gutter, 3x ir_mount, ice_lid_plug, ice_fill_funnel | 6.1 h |
| 7 - Gutter B | 2x gutter | 3.6 h |
| 8 - Gutter C | 2x gutter | 3.6 h |
| 9 - Ice hopper | ice_hopper, ice_lid | 4.6 h |
| 10 - Ice drive | ice_barrel, ice_auger, ice_yoke, ice_cell_bracket | 5.2 h |
| 11 - Stir lift | stir_hanger, stir_top_block, stir_bottom_block, stir_carriage, stir_servo_bracket, rinse_cup, rinse_cup_arm | 5.7 h |
| 12 - Pumps + head + small parts | 4x pump_bracket, 5x pump_bracket_hf, dispense_head, head_rail_arm, 4x bottle_stopper, 5x bottle_stopper_hf, 30x wire clip, 16x tube clip | 14.7 h |
| 13 - Electronics box | electronics_box | 3.6 h |
| 14 - Lid + panel | electronics_lid, front_panel, qr_retainer | 4.0 h |
| 15 - Bottle racks A | 2x bottle_rack | 2.5 h |
| 16 - Bottle racks B | 2x bottle_rack | 2.5 h |
| 17 - Bottle rack C | bottle_rack, 4x key | 1.4 h |
| **All plates** | | **88.9 h** |

**Upgrading an existing v1 machine** (reuse 4 of the v1 pump brackets and stoppers, the 4 racks and the panel; v2.2 reprints the dispense head and adds 5 high-flow brackets/stoppers): ~3582 g, ~74.6 h of printing (+ ~10 min per plate).

## Totals
* **From scratch: ~86 h of printing (~89 h with plate swaps), ~4.2 kg PETG, 17 plates** (v2.1: ~84 h / 3.9 kg; v1 was ~45 h, 1.3 kg, 7 plates).
  v2.2 adds the DIY stir lift (hanger, 2 blocks, carriage: +3 h), 5 high-flow pump brackets + stoppers and a wider head (+2.6 h);
  the GT2 hub is a little quicker than the 120T gear and there's no pinion to print.
* **Upgrading a built v1:** ~75 h, ~3.6 kg (reuse 4 pump brackets + stoppers, 4 racks, front panel).
* One K1 Max can't print ~89 h inside a 72 h window with nights in it, so the build guide **starts printing ~44 h before
  Day 1** (noon on P-2). During that print-ahead you only swap plates. Ways to cut it:
  * a second printer (any 220 mm bed handles everything except the box, hub, riser, sectors and hopper): the guide's plates 6-17
    move to it and the print-ahead shrinks to the evening before Day 1;
  * buy a ~250 x 180 x 70 mm ABS project box instead of plates 13/14 (−7.6 h, then drill it to the `electronics_box.scad` layout);
  * reuse v1 racks or stand bottles in a bus tub (−6.4 h);
  * print the gutter at 0.8 mm nozzle / 0.4 mm layers (−3 h).

## Per-part notes
| Part | Notes |
|---|---|
| tt_hub_gt2_270 | Critical-path part. **0.4 mm nozzle, 0.12 mm layers**, 5 walls, so the 270 GT2 teeth (2 mm pitch, 0.76 mm deep grooves) come out crisp; `gt2_extra` in `params.scad` widens the grooves 0.15 mm for PETG - if the belt rides up, print a 20 mm test ring (`linear_extrude(8) gt2_ring2d()`) and nudge it. Bottom plate on the bed; the lower belt lip is a printable 50° cone, the upper flange (r 90) is the top belt guide. Set 12 x M4 heat-set inserts for the sector bolts; 4 x M5 bolt it to the lazy-susan top plate (**measure** `ls_hole_sq_top`). *Plan B if the teeth print badly:* sand the band smooth and glue a 540 mm strip of Jim's open GT2 belt round it **teeth out** (CA + a zip tie while it cures); the drive belt meshes with it the same way (count the teeth: must be a multiple of 3, then set `gear_ratio = teeth / 20`). |
| tt_motor_mount | Exported plate-down. The NEMA17 hangs below the deck; the owned **20T GT2 pulley** goes on hub-down, belt band at z 77-83 (flush with the ring). Radial ±4 mm motor slots tension the 600 mm loop (C = 130.8 mm): pull the motor outward until the long span deflects ~3 mm under a fingertip, then tighten. The idler slot carries the owned **toothless idler** on `tt_idler_post` (M5 x 30 down through idler, post and plate, nyloc under the plate) pressing the slack span in ~3 mm so ≥ 6 pulley teeth stay engaged. |
| tt_idler_post | 100 % infill spacer under the tension idler. The idler + bolt head top out at z ≈ 88: 2 mm under the puck feet. |
| tt_riser | Square tube that lifts the lazy susan above the deck so the belt clears the deck. 4 x M4 through the deck flange; M5 heat-set inserts in the corner bosses take the lazy-susan bottom plate (**measure** `ls_hole_sq_bot`). |
| tt_sector / tt_sector_home (6) | Countersunk M4 into the hub inserts; countersunk M3 lap joints into M3 x 3 inserts in the neighbour's tongue. The home sector has the 6 x 3 mm magnet pocket on its underside: glue the magnet in with the A3144-facing pole down (test with the sensor before the glue sets). Print it in a contrasting colour so slot 1 is obvious. Drip groove on top drains outward into the gutter. |
| tt_cap | Covers the hub; exported top-down. |
| tt_roller (3) | v2.2: one of Jim's **toothless GT2 idlers** (flanged, 5 mm bore) on an M5 x 30 + nyloc, axle radial, an M5 washer each side (set `idler_bore = 3` for 3 mm idlers); the rollers stop the outer table edge from tipping when a glass is set down hard. Shim so they just kiss the underside (0.2 mm gap) with the table bolted up. |
| puck_dish + puck_foot (6 each) | Split so both print flat. The foot's spigot locates in the dish; join with 3 x countersunk M3 into M3 inserts in the foot. The foot rides in the sector's boss; the dish carries the glass and lifts 1.5 mm off the sector on the pour pad so the cell weighs only the glass. |
| gutter (5) + gutter_drain (1) | Watertight ring under the table rim. Bed each lap tongue in food-safe silicone. The drain sector's hose barb takes the 8 mm silicone tube to a jug below the bench. Test with a cup of water before installing electronics. |
| pour_pad + pad_spacer + pour_base | The 5 kg cell's fixed end bolts to `pour_base`; the free end carries `pour_pad`, whose ramps lift the arriving puck as the table indexes in. Shim with `pad_spacer`(s) so the puck lifts 1-2 mm. **Measure** your cell's hole spacing first. |
| hall_mount | A3144 face-up 2.5 mm under the table at −75°. 2 x M3 to the deck. Trim the exact home position in software with `turntable.home_offset_steps` (find it with the ±2° jog buttons in Admin → Turntable: 1° = 60 steps at 1/8 microstepping through the 13.5:1 belt). |
| ir_mount (3) | Clamps over the gutter outer wall at stations A, B and D. Aim at the glass's lower third. |
| ice_hopper + ice_lid (+ v2.1 ice_lid_plug, ice_fill_funnel) | ~1.1 kg of cubes or ~0.75 kg of nugget ice to the MAX line (v2.1 funnel is steeper for nugget ice). Top up through the lid port: pull the plug, clip in the funnel, pour from a scoop; plug back in (5 mm foam in its pocket) to keep the cold in. Line the outside (not the inside) with 6 mm closed-cell foam. The lid slides out to the front; foam in its pocket. Hand-wash only (PETG softens ~70 °C). |
| ice_barrel | 50 mm bore, chute ends just above the nozzle line at station B. Buildplate-only support under the chute. Melt-water drain spigot at the low end → 8 mm tube → gutter. |
| ice_auger | 2-start, 60 mm pitch, D-bore for the JGB37's 6 mm shaft. 0.4 mm nozzle, 0.16 mm layers, slow outer walls for a smooth finish. Food contact. |
| ice_yoke + ice_cell_bracket | The whole ice module hangs from the 10 kg cell's free end via the yoke (M5 through the hopper lugs). Nothing else may touch the hopper or it steals weight: check with a feeler gauge. |
| stir_hanger / stir_top_block / stir_bottom_block / stir_carriage / stir_servo_bracket | v2.2 DIY lift from Jim's parts. `stir_hanger` hooks over the station bar and carries the **2020 spine** (owned 400 mm cut to 360). Both blocks slide over the spine and lock with 2 x M5 into its side slots: bottom block z 310-330 (bronze 8x12x15 bushing pressed in, rods 12 mm deep), top block z 600-620 (rods 18 mm deep, Iverntech NEMA17 on top with 4 x M3 x 10 from below). Ream the 8 mm rod holes so the rods are a light press fit. `stir_carriage` (0.4 mm nozzle, 0.16 layers): press 2 x LM8UU into each bore and zip-tie through the grooves; T8 flange nut on top (4 x M3 x 12); the JGA25 gearbox clamps in the ring. `stir_servo_bracket` bolts to the bottom block's +X face (2 x M4 inserts). Square the rods: carriage must fall freely under its own weight with the screw disengaged. |
| rinse_cup + rinse_cup_arm | The cup swings under the spoon whenever it's parked, catching drips. Pump 9 fills it; the overflow spout drains to the gutter. 100 % infill so it's watertight. |
| dispense_head + head_rail_arm | v2.2 head: 37 mm nozzle face, five 8.4 mm channels (pumps 1-4, 8) + three 5.4 mm (5-7), numbered on the flange. The arm hangs it from the drop rail (owned 2020 400 cut to 300) over station C. |
| pump_bracket (4) + pump_bracket_hf (5) | Standard brackets for pumps 5-7 + rinse; `_hf` for the Kamoer KPHM400s on pumps 1-4 (back rail) and 8 (rail 2): 37 mm motor hole, long horizontal + vertical M4 slots (40-66 mm) so any KPHM400 batch fits. Test-fit; tune `hf_*` / `pump_*` in `scad/params.scad`. |
| bottle_stopper (4) + bottle_stopper_hf (5) | `_hf` grips the 8 mm OD line of the high-flow pumps. |
| electronics_box / lid | v2 box is bigger (255 x 175 x 62 interior): 12 MOSFET pockets, 2 HX711 pockets, perma-proto standoffs for the TMC2209s/MCP/DRV8871. It mounts on the outside of the right side rails. 40 mm fan on the lid vent. |
| front_panel, qr_retainer, bottle_rack, stoppers, clips | Same as v1. |
