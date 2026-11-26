# Build guide v2.2: 3 days (turntable · ice · pour · stir)

**What's new in v2.2:** the turntable is **belt-driven** (printed 270-tooth GT2 ring on the hub, Jim's 20T GT2 pulley on the
NEMA17, a 600 mm GT2 loop, Jim's toothless idler as tensioner); the rim rollers are Jim's toothless GT2 idlers instead of 608s;
the stir lift is **built from Jim's parts** (Iverntech NEMA17 + 310 mm T8 screw, 2 x 8 mm rods + 4 x LM8UU on a 2020 spine)
instead of the bought linear module; the spoon is Jim's 5 mm 304 rod in his 5 mm rigid coupler. For **≤ 90 s drinks**, pumps
1-4 and 8 are Kamoer KPHM400 high-flow pumps, the table makes **express moves** (skips stations a drink doesn't need) at
2.5x the old speed, and the spoon rinses in the background. See `docs/LATENCY_V22.md`.

**Crew:** 1-2 people (two makes Day 2 comfortable). **Tools:** hex keys (2/2.5/3/4/5 mm), soldering iron with heat-set
insert tips (M3/M4/M5), wire strippers, crimpers (JST-SM, JST-XH, ferrules), multimeter, flush cutters, drill + 5.5 mm bit,
jigsaw or track saw (HDPE deck), hole saw / step drill, file, feeler gauges, kitchen scale, 100 ml graduated cylinder,
500 g and 1 kg reference weights (bags of sugar work), a laptop.

**Stations** (looking down, table turns counter-clockwise, 60° per index, 6 glass slots):

| Station | Position | What happens | Sensing |
|---|---|---|---|
| **A · load / pickup** | front (0) | guest puts a glass on a puck, takes the finished drink | IR sensor |
| **B · ice** | back-right (2) | auger drops ice; the hanging hopper's load cell meters grams | IR + ice cell |
| **C · pour** | back (3) | 8 pumps through the v1 dispense head; puck rides up onto the 5 kg cell pad | pour cell |
| **D · stir** | back-left (4) | Z-lift lowers a spinning stainless spoon, lifts, rinses | IR |
| 1 and 5 | | transit slots | |

The scheduler pipelines: while drink 1 is being stirred, drink 2 pours and drink 3 gets ice. The table only turns when
no station is pouring, icing or has the spoon down (interlocked in software, and the e-stop removes motor power).

## Before you start: measure first (P-2 evening, ≈1.5 h)
Everything printed is parametric. These are typical sizes, **not** your parts. Measure and edit
`mechanical/scad/params.scad`, then run `mechanical/build_stls.sh` (~30 s) and `python3 mechanical/stl_report.py`:
* pumps: `pump_motor_d`, `pump_hole_sp`, tube OD (`tube_od`);
* lazy susan: outer size and both hole squares (`ls_size`, `ls_hole_sq_top`, `ls_hole_sq_bot`);
* bar load cells: hole spacing and section (`lc_*`) for both the 5 kg and 10 kg cell;
* v2.2 owned parts: idler flange OD / width / bore (`idler_od`, `idler_w`, `idler_bore`), LM8UU OD, the Iverntech screw
  length from the motor face (`lead_len`, 310) and the KPHM400 head holes (`hf_*`); JGB37/JGA25 gearbox diameters;
* your tallest/widest glass (`glass_max_h`, `glass_max_d`). The default sweep clears 145 x 90 mm.

Then print a **20 mm-tall GT2 test ring** (`linear_extrude(8) gt2_ring2d();` in a scratch file that `use`s `turntable.scad`,
~40 min) and wrap a scrap of GT2 belt round it: teeth must seat fully with no ride-up. Tune `gt2_extra` if not, then start the queue below.

## Print queue (one K1 Max, plates swapped 07:00-23:00 only)
~89 h of printing (v2.2) doesn't fit in 3 days with sleep, so the printer starts **at noon on P-2** (two days before Day 1).
Day 0 is just plate swaps (3 x 5 min) plus optional prep: flash the Pi, cut the deck, play with the simulator.
Bulk plates use the 0.6 mm nozzle (see `mechanical/PRINT_SETTINGS.md`). Regenerate with `python3 mechanical/print_schedule.py`.

| Plate | Contents | ≈Time | Start | Done | Needed for |
|---|---|---|---|---|---|
| 1 - Drive (critical path) | tt_hub_gt2_270, tt_motor_mount, tt_idler_post | 10.1 h | P-2 12:00 | P-2 22:07 | Day 1 AM: turntable drive |
| 2 - Base + pour scale | tt_riser, 3x tt_roller, hall_mount, pour_base, pour_pad, pad_spacer | 6.5 h | P-2 22:07 | Day 0 04:35 | Day 1 AM: riser, rollers, home sensor |
| 3 - Sectors A | tt_sector_home + tt_sector (nested head-to-tail), 2x puck_dish, 2x puck_foot | 4.6 h | Day 0 07:00 | Day 0 11:36 | Day 1 PM: sectors |
| 12 - Pumps + head + small parts | 4x pump_bracket, 5x pump_bracket_hf, dispense_head, head_rail_arm, 4x bottle_stopper, 5x bottle_stopper_hf, 30x wire clip, 16x tube clip | 14.7 h | Day 0 11:36 | Day 1 02:20 | Day 1 PM: pumps + head |
| 4 - Sectors B | 2x tt_sector, 2x puck_dish, 2x puck_foot | 4.6 h | Day 1 07:00 | Day 1 11:36 | Day 1 PM: sectors |
| 5 - Sectors C | 2x tt_sector, 2x puck_dish, 2x puck_foot, tt_cap | 5.6 h | Day 1 11:36 | Day 1 17:14 | Day 1 evening: sectors + cap |
| 13 - Electronics box | electronics_box | 3.6 h | Day 1 17:14 | Day 1 20:51 | Day 2 AM: electronics box |
| 14 - Lid + panel | electronics_lid, front_panel, qr_retainer | 4.0 h | Day 1 20:51 | Day 2 00:52 | Day 2 AM: e-stop panel |
| 9 - Ice hopper | ice_hopper, ice_lid | 4.6 h | Day 2 07:00 | Day 2 11:33 | Day 2 PM: ice |
| 10 - Ice drive | ice_barrel, ice_auger, ice_yoke, ice_cell_bracket | 5.2 h | Day 2 11:33 | Day 2 16:45 | Day 2 PM: ice |
| 11 - Stir lift | stir_hanger, stir_top_block, stir_bottom_block, stir_carriage, stir_servo_bracket, rinse_cup, rinse_cup_arm | 5.7 h | Day 2 16:45 | Day 2 22:25 | Day 2 evening: stir |
| 6 - Gutter A + ice top-up | gutter_drain, gutter, 3x ir_mount, ice_lid_plug, ice_fill_funnel | 6.1 h | Day 2 22:25 | Day 3 04:29 | Day 3 AM: gutter + IR mounts (+ ice plug/funnel) |
| 7 - Gutter B | 2x gutter | 3.6 h | Day 3 07:00 | Day 3 10:35 | Day 3 AM: gutter |
| 8 - Gutter C | 2x gutter | 3.6 h | Day 3 10:35 | Day 3 14:11 | Day 3 PM: gutter |
| 15 - Bottle racks A | 2x bottle_rack | 2.5 h | Day 3 14:11 | Day 3 16:41 | Cosmetic |
| 16 - Bottle racks B | 2x bottle_rack | 2.5 h | Day 3 16:41 | Day 3 19:12 | Cosmetic |
| 17 - Bottle rack C | bottle_rack, 4x key | 1.4 h | Day 3 19:12 | Day 3 20:36 | Cosmetic |

**Have a v1 machine already?** You reuse its pump brackets, head, racks, stoppers and panel; skip those and the queue is
~63 h, so it can start the evening before Day 1 if you also run a second printer for the gutters. **No second printer?** Buy
an ABS project box instead of plates 13/14 and stand bottles in a bus tub instead of plates 15-17.

## Day 0 (optional prep, ≈3 h)
1. Flash **Raspberry Pi OS Bookworm 64-bit** (Imager: hostname `cocktails`, user, Wi-Fi, SSH).
2. On the laptop, `cd software && ./run_sim.sh` then open `/`, `/kiosk` and `/admin` (PIN 2468) and order three drinks: watch
   the turntable diagram pipeline them. `python3 tools/live_sim.py PORT` does it for you.
3. **Cut the deck:** 500 x 490 mm from the 1/4" HDPE sheet, 21 x 21 mm notches at the 4 corners for the uprights, the 46 x 46 mm
   motor cutout (template: `deck()` in `scad/assembly.scad`, centre **130.8 mm** from the table centre at −120°, make it 54 x 46 mm
   long radially for the ±4 mm belt-tension slots), and the drain-hose
   hole under the gutter drain sector. Table centre = (250, 250) mm from the front-left corner.
4. Pre-solder: 11 D4184 flyback diodes, JST-SM pigtails on 9 pumps + 2 motors, JST-XH on both steppers.
5. **Cut Jim's 2020 x 400 mm extrusions:** one to **360 mm** (stir spine), one to **300 mm** (head drop rail). Square, deburr.

## Day 1 · Frame, turntable, pumps, bench electronics
### 08:00-10:00 · Frame (2020, no cutting)
1. Bottom rectangle: **500 mm** front/back rails with **450 mm** side rails between them (500 x 490 outside). 2 L-brackets per
   joint, M5x8 + T-nuts. Diagonals within 1 mm.
2. Lay the HDPE deck in, between the uprights' notches, resting on the bottom rails. Four **500 mm** uprights, then the identical top rectangle.
3. On top of the top side rails, lay the two cross rails: **station bar** with its front face at y = 230 mm and **pump rail 2**
   at y = 380 mm (measured from the front outside face). Hang the **300 mm drop rail** (Jim's 400 cut down) for the head from the top-back rail at x = 250.
4. **Pre-load T-nuts** (drop-ins later are fiddly): top-back rail ×12 (6 pumps), pump rail 2 ×6 (3 pumps), station bar ×10
   (ice cell bracket, stir hanger), front-left upright ×3 (panel), right side rails ×4 (electronics box), plus spares.
5. Rubber feet under the corners. Screw the deck to the bottom rails (4 x M5 + T-nuts) so it can't shift.

### 10:00-12:30 · Turntable base (plates 1 + 2)
1. `tt_riser` on the deck centred at (250, 250): 4 x M4 through the deck. Set 4 x M5 inserts in its corner bosses and bolt the
   lazy susan's **bottom** plate to it.
2. Hub (270T GT2 ring): 12 x M4 inserts (sector bolts), then bolt it to the lazy susan's **top** plate (4 x M5). Spin it: it
   must turn freely with < 0.5 mm wobble at the belt band.
3. Motor mount + NEMA17 hanging through the deck cutout. Jim's **20T GT2 pulley** on the shaft, hub down, grub screw on the
   flat, belt band level with the ring's band (z 77-83). Loop the **600 mm GT2 belt** round ring and pulley, slide the motor
   outward in its slots until the long span deflects ~3 mm under a fingertip, tighten. Fit `tt_idler_post` + a toothless idler
   in the idler slot (M5 x 30, nyloc under the plate) and push it into the slack span ~3 mm. Turn the hub by hand through
   360°: belt stays centred on the band, no tooth skipping when you hold the pulley and twist the hub.
4. Three rollers at 30°/150°/270° (r 168; Jim's toothless GT2 idler on an M5 x 30 + nyloc, axle radial, thin washer each side)
   and the hall sensor mount at −75° (A3144 face-up, legs down through the channel). Leave the rollers loose until the sectors are on.

### 12:30-13:15 · Lunch

### 13:15-15:30 · Pumps, tubing, head (plate 12)
1. Pumps 1-5 + rinse pump 9 on the top-back rail (x = 50…450, heads facing back), 6-8 on pump rail 2 (x = 250/330/410).
   **Pumps 1-4 and 8 are the Kamoer KPHM400s** on `pump_bracket_hf`; 5, 6, 7 and the rinse pump are the standard 12 V pumps.
2. Number everything **1-9**. Pump n = bottle n = head hole n (pump 9 = rinse water, its tube goes to the rinse cup, not the head).
3. Head: `head_rail_arm` on the drop rail; head drops into it, nozzle face 14 mm above the tallest glass (default z ≈ 269 mm above the floor).
4. Tubing: standard lines exactly as v1, one continuous 3 x 5 mm silicone run bottle → stopper → pump → head hole → trimmed
   flush. **High-flow lines** (1-4, 8): 5 x 8 mm silicone from a 6 mm stainless dip tube through `bottle_stopper_hf` to the
   KPHM400 inlet (barbed connector into its BPT tube), and from its outlet to an 8.4 mm head hole, trimmed flush. Bottles go in the
   **rear rack area behind the frame** (rows at 50 and 182 mm behind the back rail): nothing sits inside the frame any more.

### 15:30-19:00 · Bench electronics (see `docs/WIRING.md`)
1. GPIO HAT on the Pi. Perma-proto board: 2 x TMC2209 (100 µF on each VM), MCP23017 (A0-A2 → GND), DRV8871. Set the
   microstep pins: **both 1/8** (MS1 = MS2 = GND) in v2.2. Set Vref with motors unplugged (≈1.2 V turntable / ≈1.0 V Z).
2. Power: jack → e-stop NC → switched Wago → 7.5 A fuse (pump rail) + 5 A fuse (motion rail). Jack → 3 A fuse → Pi buck +
   the two LM2596s (set to **5.0 V** for IR sensors and **6.0 V** for the servo *before* connecting loads).
3. 11 D4184s (pumps 1-8 on Pi GPIO; LED, stir motor, rinse pump on MCP GPB0-2), both HX711s on **3V3**.
4. **Multimeter smoke test** before the Pi goes on: 12 V on both rails only with the e-stop released, 5.1/5.0/6.0 V on the bucks,
   no 12 V-GND short, GPIO4 high (drivers disabled) after boot.
5. Install and bring up:
   ```bash
   scp -r cocktail-machine cocktails.local: && ssh cocktails.local
   cd cocktail-machine && sudo ./software/deploy/install.sh   # deps, I2C on, venv, systemd
   sudo systemctl stop cocktail
   /opt/cocktail/venv/bin/python firmware/pin_test.py           # menu: inputs, pumps 1-9, MCP outputs/ice/servo, steppers
   ```
   `i2cdetect -y 1` must show `20`. Check every pump label, then the turntable stepper (belt on, table sectors off):
   **+1 index must turn the hub 60° counter-clockwise seen from above** (3600 steps, ~1.2 s); if not, swap one coil pair.

### 19:00-21:00 · Sectors and pucks (plates 3-5)
1. Glue the 6 x 3 mm magnet into the **home sector** (check polarity against the A3144 with `pin_test.py inputs` first).
2. Bolt the six sectors to the hub (countersunk M4) and to each other (M3 lap joints into M3 x 3 inserts), home sector on slot 1.
   Fit the cap. Adjust the three rollers to 0.2 mm under the rim (feeler gauge).
3. Pucks: foot + dish (3 x M3). Drop one into every sector boss. They must lift out easily for washing.
4. With the service running in admin, press **Home**: the table finds the magnet and parks slot 0 at A. Jog ±2° until the
   puck is dead centre at the front, note the steps (1° = 60 steps), put them in `carousel.home_offset_steps`, restart, re-home.

## Day 2 · Electronics box, pour station, ice, stir
### 08:00-10:30 · Electronics box + panel (plates 13 + 14)
1. Inserts: 4 x M3 (lid), 4 x M2.5 (Pi), perma-proto standoffs. Pi, 11 MOSFETs (pockets, glue dot), 2 HX711s, Wagos, bucks,
   fan in the lid.
2. Move the bench wiring in **one module at a time**, re-running `pin_test.py` after each group.
3. Box on the outside of the right side rails (M5 through the box wall into the T-nuts). Front panel with e-stop + POUR button on
   the front-left upright. Harnesses along the rails in clips; stepper leads and load-cell leads on **opposite** rails.
4. **E-stop test now:** start Admin → turntable `+1 index`, hit the e-stop mid-move. The motor must go limp instantly, admin
   shows `estop` and "needs homing". Twist to release → press **Home** → normal.

### 10:30-12:30 · Pour station (plate 2 parts)
1. `pour_base` on the deck under the head, 5 kg cell fixed end on it (M4 + nut traps), `pour_pad` on the free end.
2. Index a puck in and out: its foot must ride up the ramp and lift the dish **1-2 mm** off the sector at C (shim with
   `pad_spacer`), and drop back cleanly when leaving. Admin → Pour scale: tare, then calibrate with 500 g on a puck.
3. Dip tubes in water: Admin → **Prime 6s** each pump until bubble-free. Calibrate each: graduated cylinder (or a cup on the
   kitchen scale, 1 g = 1 ml) under the nozzle → **Cal 20s** → **Enter ml**. Expect 1.2-1.7 ml/s. Re-do pump 7 with real syrup later.

### 12:30-13:15 · Lunch

### 13:15-17:00 · Ice station (plates 9 + 10)
1. Hopper: food-safe silicone on the inside seams if any layer gaps show; closed-cell foam on the outside, in the lid and in
   the v2.1 lid plug's pocket (plug + fill funnel print overnight with Gutter A: test-fit them in the lid's top-up port on Day 3).
2. Barrel + auger + JGB37 on the barrel flange. Drain spigot hose → (temporary cup until the gutter is in).
3. `ice_cell_bracket` on the station bar's back face; 10 kg cell on it; `ice_yoke` on the free end; hopper hangs from the yoke
   lugs on the M5. **Nothing else may touch the hopper or barrel**: check all round with a feeler gauge, give the motor and
   cell cables a slack service loop.
4. DRV8871 test: `pin_test.py` → ice forward / reverse. Admin → Ice: **Tare (hopper EMPTY)**, then put the 1 kg weight in the
   hopper, enter 1000 and press **Calibrate**. Take the weight out: the level must read 0 ± 10 g.
5. Fill with the ice you'll serve (nugget ice from the maker recommended, `docs/ICE_OPTIONS.md`; for nugget use the preset in
   the `ice:` comments of `config.yaml`). **Test dispense 100 g** into a glass on the kitchen scale 5 times. Expect ±15 g; tune `ice.overshoot_g`.
   Try a deliberately jammed cube (big chunk): the log shows reverse-and-retry. **Reverse auger 1 s** clears by hand.

### 17:00-20:30 · Stir lift (plate 11) - built from Jim's parts
1. `stir_hanger` over the station bar at x ≈ 137 (2 x M5 into the bar's back slot). Slide the **360 mm 2020 spine** up behind
   it (spine z 260-620, i.e. its bottom 234 mm above the deck top) and fix it with 2 x M5 into the spine's back slot.
2. Press Jim's **8x12x15 bronze bushing** into `stir_bottom_block`; slide the block onto the spine (z 310-330), M5 side bolts.
3. Carriage: press **2 x LM8UU** into each bore, zip-tie through the grooves. Thread the **T8 nut** onto Jim's **Iverntech
   NEMA17's 310 mm screw**, slide the two **8 x 300 mm rods** through the carriage, seat them in the bottom block.
4. `stir_top_block` over the rod tops and onto the spine (z 600-620); motor on top (4 x M3 x 10 from below), screw end into the
   bushing. Bolt the T8 nut to the carriage top (4 x M3 x 12). Turn the screw by hand end to end: no binding (loosen the top
   block, let it find its place, retighten). **Micro limit switch** = Z home: zip-tie/screw it to the spine's side so the carriage top trips it at z ≈ 576 (24 mm under the top block = spoon parked, tip at z 315).
5. JGA25 into the carriage ring; **5 mm brass sleeve** on its 4 mm shaft (a drop of retaining compound), Jim's **5 mm rigid
   coupler**, then Jim's **5 mm 304 rod** (190 mm below the coupler, paddle flattened at the tip, deburred, washed). Spin-motor
   leads in Jim's R15 drag chain to the top block.
6. `stir_servo_bracket` on the bottom block's +X face + MG996R + `rinse_cup_arm` + `rinse_cup`; pump 9's tube into the cup, cup overflow tube → gutter (temporary cup).
7. Admin → **Home** (spoon goes up first, always). Then with a glass of water at D: **Stir test 5 s**. The spoon tip must
   stop ~15 mm above the glass floor (`stir.stir_depth_mm`), not touch the glass walls, and the cup must swing clear before
   it descends and back under it after. **Rinse spoon**: cup fills, spoon dips and spins, drips land in the cup.

## Day 3 · Gutter, sensors, integration, first party run
### 08:00-11:00 · Gutter (plates 6-8) + IR sensors
1. Dry-fit the 6 gutter sectors around the table on the deck; drain sector under the deck hole. Then bed every lap tongue in
   **food-safe silicone**, screw the deck tabs, wipe the squeeze-out. Drain hose → jug under the bench.
2. Move the ice-barrel drain and rinse-cup overflow tubes into the gutter.
3. IR mounts over the gutter wall at A, B and D; aim at the glass's lower third. **Test with your actual clear glasses**: turn
   the E18's pot until an empty clear tumbler triggers and an empty puck doesn't (`pin_test.py inputs`).
4. Let the silicone skin over (≥1 h) before any water test. Cure is 24 h: keep spills small until tomorrow.

### 11:00-12:30 · Rear rack, tubing tidy
Bottle racks (as they come off the printer, bottles can stand on the counter until then), stoppers, dip tubes, rinse-water bottle
on pump 9. Clip every tube and wire. **No wire near the turntable edge or the belt; no tube can reach the spoon.**

### 12:30-13:15 · Lunch

### 13:15-15:00 · Safety + calibration pass
* Reboot with lines full: no pump or motor may twitch during boot (GPIO4 holds the drivers off until the app homes).
* Admin interlock checks: try **+1 index** while a pump primes (refused), while the spoon is down (refused), while the auger runs (refused).
* E-stop during each: pour, ice, stir-down, turning. Everything stops; in-progress drink → failed; queue waits for **Home**.
* Pump 7 re-calibrated with real syrup; both scales re-checked; ice dispense re-checked with the gutter in place.

### 15:00-16:30 · Pipeline test with water + ice
Lines in water. From three phones order a Margarita (built, iced), a Cosmopolitan (stirred) and a Daiquiri. Put glasses on at A
as each phone says "Put your glass at the front". Watch the kiosk: up to three stations work at once and the table turns only
between steps. Each finished drink comes back to A and waits (`pickup_hold_s`); take it and the phone says "Enjoy".

### 16:30-18:00 · Real drinks, QR card, polish
Load real bottles (Admin → Full bottle + Prime), print the QR card (`/qr-card`), optional kiosk screen
(`software/deploy/kiosk-setup.sh`), adjust recipes in `software/config/recipes.yaml` (`method: build|stir`, `ice_g`, `stir_s`), then
`sudo systemctl restart cocktail`. Change `admin_pin`.

## Operating the bar
* **Guests:** scan → name → drink → the phone says when to put a glass at the front (A) → watch the stages (Glass → Ice → Pour →
  Stir → Pickup) → take the drink from the front when the phone says *Ready*.
* **Host (/admin):** pause/resume, cancel, **Home**, jog the table, ice test/reverse/tare/clear-fault, stir test/rinse, bottle
  levels, prime, calibrate, cleaning, stop all motors.
* **Ice:** refill when the admin bar turns amber (< 250 g): pull the lid plug, clip in the fill funnel, 1–2 scoops from the
  ice maker, plug back in. The hopper holds ~6 drinks of nugget ice; a 38 lb/day maker makes ~6 drinks/hour, so bank ice
  in a cooler before the party (`docs/ICE_OPTIONS.md`). Empty the melt jug every few hours.
* **Menus:** Admin → Menu switches between Classic and Christmas (queue must be empty). Swap the bottles shown with ⚠️,
  press **Apply loadout**, prime the swapped lines. Christmas toppers (Prosecco, ginger beer, soda) + garnish tray live at
  the pickup spot; guests' phones say what to add (`docs/CHRISTMAS_MENU.md`).
* **Hands:** the table turns by itself. Guests only reach in at A; the IR sensor and pickup hold stop it moving off while a glass
  is being placed or taken, but supervise kids and keep fingers off the table edge at B, C and D.

## Cleaning (end of every event, ≈25 min)
1. Lines: all dip tubes in warm water → Admin → Cleaning 30 s; Star San (1.5 ml/l) → 30 s, wait 2 min; fresh water → 30 s;
   tubes in the air → 15 s to purge. All 9 pumps.
2. Rinse spoon a few times (Admin → Stir rinse) with fresh water in bottle 9, then Star San, then water.
3. Empty the hopper; lift it off the yoke, wash hopper, lid, auger and barrel by hand (warm soapy water, **no dishwasher**),
   dry fully (open lid overnight).
4. Pucks out and washed; wipe sectors; flush the gutter with a cup of hot water and empty the drain jug.
5. Refrigerate juice/syrup bottles. Never leave citrus in the lines.

## Troubleshooting
| Symptom | Fix |
|---|---|
| Table won't move, admin says "needs homing" | After an e-stop or a homing failure the machine never homes by itself: press **Home** |
| Homing fails | Magnet polarity or height (A3144 ≤ 3 mm below the magnet); `pin_test.py inputs` must toggle `home` as you turn the table by hand |
| Table stops a few degrees off | `home_offset_steps`; skipped steps → raise Vref a little, re-tension the belt / push the idler in, lower `index_speed_sps` / `accel_sps2` |
| Belt rides up off the ring | Pulley not level with the ring band (move it on the shaft), belt too loose, or grooves too tight (`gt2_extra` +0.05, reprint) |
| Drinks slosh on fast moves | Lower `carousel.accel_sps2` (12000 → 8000 costs ~1 s per drink) |
| Stepper rough or stalls | lgpio step timing is software: stop other heavy loads on the Pi; see `firmware/README.md` "When to add an MCU" |
| Ice "jam" fault | Admin → Ice → Reverse 1 s, break up fused cubes, **Clear fault**. Persistent: cubes too big for the 50 mm barrel - use smaller ice |
| Ice amounts drift | Re-tare with an empty hopper; check nothing touches the hopper; cable service loop |
| Glass not seen at A/B/D | IR pot; clear glasses reflect poorly - frosted/white tape strip on the puck rim side helps; or `glass_detect: button` |
| Spoon hits glass | Lower `stir.stir_depth_mm` or re-centre station D (Jog + home offset); max glass 90 mm wide |
| Gutter leaks | More silicone at the lap; the gutter is a drip catcher, not a sink: big spills go on the bar mat |
| Pump runs backwards | Swap that pump's + and − at the JST |
| "Short pour" warnings | Bottle empty, dip tube lifted, stopper air leak, or recalibrate |
| Pour scale reads nothing | HX711 VCC must be **3V3**; re-tare with an empty puck on the pad; check the puck actually lifts at C |
| Phones can't open the URL | Same Wi-Fi; set `public_url` to the Pi's IP / a DHCP reservation and reprint the QR |
| Service won't start | `journalctl -u cocktail -e`; `COCKTAIL_SIM=1` isolates hardware problems |
