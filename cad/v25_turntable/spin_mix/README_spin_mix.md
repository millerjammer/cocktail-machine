# Spin-mix station (t199): spins the puck at one station to mix the drink

Scripts: `spin_params.py` (all dimensions), `spin_parts.py` (geometry), `run_spin_mix.py` (checks, STEP, renders, estimates).
Run `/tmp/cqenv/bin/python run_spin_mix.py` from this folder. It takes about 2 minutes and imports `../detail/model_detail.py` and `ebox_rev3.py`.
Output goes to `step/`, `renders/`, `spin_print_estimates.csv` and `run_log.txt` (all checks).
Nothing has been pushed, uploaded or bought.

## How it works
1. Every puck pocket in the upper deck gets **two free-spinning rollers on its hub side, 60° apart (±30°)**. The rollers are Jim's **owned GT2 20T toothless idlers** (5 mm bore, Ø18 flanges) on M5 screws self-tapped into the deck.
2. The mix station is **station B (150°, back-left)**. A swing arm pivots on a base bolted to the top of the −x 2020 rail.
   - The arm carries a **pancake NEMA17** (hanging under the arm, shaft up) with a printed **drive wheel** that has a **2 × O-ring tyre**.
   - An **extension spring** pulls the wheel in. The tyre pinches the puck against its two rollers with about **6 N**, and the puck spins in place.
   - The stepper runs on a spare Octopus driver, so it can turn back and forth to mix.
3. A **servo** (MG996R class, on a spare PCA9685 channel) only parks the arm. Its horn pushes a pin on the arm to swing the arm 15° clockwise, out of the way.
   - When engaging, the horn backs off 3 mm past the contact point, so the **spring alone sets the pinch force** (puck size tolerance doesn't matter).
   - The horn also acts as a stop, so with no puck the wheel can only swing about 5 mm further in.
4. Parked, every part of the station is **≥ 10 mm outside the ring that passing pucks and cups sweep**, so the turntable indexes freely.

### Why station B
- It is the software's existing `"stir": 4` station (`software/cocktail/config.py`: load 0, ice 2, pour 3, stir 4 × 60° CCW from S = 150°). It comes right after the pour at N.
- It is unweighed (it has a flush plug, not a load cell), so spinning there doesn't disturb a scale.
- The −x rail top behind it is free. It is clear of the HX711 hood (y 37–82 on the rail's outer face), the e-box (x ≥ −138, y ≥ 150), the e-box lid sweep and the pump-tube lane.
- The dispense head and nozzles are at N, far away. The front stations (S, C, D) stay clear for guests' hands.

## What changed on existing parts (exactly)
| Part | Change |
|---|---|
| **Upper deck** | **12 × Ø4.9 mm through holes** in the 4 mm deck web, 2 per pocket. Nothing else. You can **drill your printed deck** (drawing + jig below) or reprint `upper_disc_spin.step`. |
| Pucks (rev2) | **None.** The grip is on the drive wheel (O-rings), not the puck. |
| Pocket Ø91.2 | **None.** See the clearance check below. |
| Lower disc, plugs, pads, hub, frame, e-box | **None.** The base uses the existing top T-slot of the −x rail (2 new T-nuts). |

### Hole positions (deck from above, origin = deck centre, +y = back, front/guest = −y)
- Each pair forms an **equilateral triangle with the pocket centre**:
  - each hole is **53.8 mm** from the pocket centre;
  - the two holes are **53.8 mm** apart;
  - they sit on the hub side, symmetric about the line from the pocket centre to the deck centre.
- Measured from the deck centre, each hole is at **R 77.24 mm, at the station angle ±20.38°**.

| Station | Hole 1 (x, y) | Hole 2 (x, y) |
|---|---|---|
| N 90° | (−26.90, 72.41) | (26.90, 72.41) |
| A 30° | (49.26, 59.50) | (76.16, 12.91) |
| B 150° | (−76.16, 12.91) | (−49.26, 59.50) |
| C 210° | (−49.26, −59.50) | (−76.16, −12.91) |
| S 270° | (26.90, −72.41) | (−26.90, −72.41) |
| D 330° | (76.16, −12.91) | (49.26, −59.50) |

- **Drill jig** (`roller_drill_jig.step`, print once, 13 g):
  - A plug drops into the pocket, and the plate sits on the deck between the two neighbouring ribs, so it can't rotate.
  - Drill through its two Ø5 guides with a **#10 (4.9 mm) bit**.
  - Move it to the next pocket and repeat 6 times.
- Drawing: `renders/deck_drill_drawing.png`.
- **Measure an idler's flange OD first.** The positions assume **Ø18.0**. If yours differ by more than about 0.2 mm, tell me and I'll regenerate the jig and deck.

### Clearance checks (run_log.txt)
- **Pocket vs puck:** Ø91.2 vs Ø90 leaves 0.60 mm radial play.
  - The roller contact circle (R 44.8) sits 0.8 mm inside the pocket wall. When the wheel presses, the puck moves **0.23 mm** outward onto the rollers.
  - While it spins, the nearest wall gap is **0.53 mm** at the mouth corners and **0.83 mm** on the hub side. So the puck touches only the 2 rollers and the tyre, and the pocket doesn't need to change.
  - Before drilling, check that each printed puck turns freely by hand in its pocket. If one rubs, a light sanding of the pocket wall is enough.
- **Rollers vs deck:** the roller flanges clear the 6 mm ribs and the Ø134 rib ring by **0.91 mm** (the jig makes that repeatable). Nothing fixed is in the rollers' swept ring.
- **Screw tips:** the screw tips poke 1.5 mm below the deck, 4.7 mm clear of the bearing's outer ring and 9.7 mm above the lower disc.
- **Engaged:** no interference. The tyre touches the puck; the arm and motor are 5.1 mm from the puck. The wheel is 46 mm from the deck edge.
- **Parked:** no interference. Distances to the ring passing pucks and cups sweep: tyre 10.0, wheel 11.2, motor 11.5, arm 11.7, base 22 mm.
- **Frame and e-box:** checked against the frame, HX711 hoods, cells, the e-box rev3 (lid at 0/30/60/90°), tubes and pumps. No hits.
- **Glasses:** the Norme cups are inside the puck's Ø90, and every station part is below z 160 near the cups. A much wider glass (rim radius > 55 mm past the pocket centre) would need checking.

## New parts
| Part | Qty | Size (print orientation) | PETG est. | Orientation, notes |
|---|---|---|---|---|
| `spin_base` | 1 | 62 × 114 × 41 | 21 g, 0.7 h | Foot on the bed. Holds the Ø9 pivot sleeve, the servo towers (M4 taps) and the spring post (45° neck). 2 × M5 into rail top T-nuts. |
| `spin_arm` | 1 | 56 × 92 × 15 | 9 g, 0.3 h | Plate on the bed, Ø10 pin up. Turns on the base's sleeve. Motor face M3s; spring hook hole. |
| `drive_wheel` | 1 | Ø50 × 19.5 | 12 g, 0.4 h | Wheel top on the bed, collar up. 2 grooves with 45° roofs for O-rings, D bore, M3 set-screw hole (round). |
| `roller_drill_jig` | 1 (tool) | 99 × 113 × 8.5 | 13 g, 0.4 h | Top on the bed, plug up. Only needed if you drill the printed deck. |
| `upper_disc_spin` | 0 or 1 | Ø280 × 12 | (126 g, 3.4 h) | Only if you'd rather reprint than drill. Same as the current deck plus the 12 holes. |

- **Machine parts:** 3 prints, **42 g, about 1.4 h**. With the jig: **55 g, about 1.8 h**.
- All parts fit the K1 Max and print with **no supports**. The overhang check found 0 mm² on the base, arm and jig. The wheel's 14 mm² is only its Ø2.9 horizontal set-screw hole, which stays round.
- The estimates come from the model's volume and infill estimator (same as `print_estimates.csv`), not a slicer.
- `step/spin_station_assembly_engaged.step` is an in-use reference assembly.

## Hardware (screws are on hold per Jim; list only)
| Where | Qty | Item |
|---|---|---|
| Deck rollers | 12 + 24 | M5 × 16 button (or socket) head + M5 washers (one under each idler, one under each head). Self-taps into the deck's Ø4.9 hole. |
| Base → −x rail top | 2 + 2 | M5 × 10 button + 2020 M5 T-nuts, 3 mm counterbores. |
| Arm pivot | 1 + 1 | M5 × 16 SHCS + M5 washer into the Ø4.9 sleeve tap. It clamps the sleeve, which stands 0.3 mm proud of the arm, so the arm stays free. |
| Motor → arm | 4 | M3 × 8 button (5 mm plate + 3 mm in the motor). |
| Wheel → shaft | 1 | M3 × 5 (or × 6) set screw onto the D flat. |
| Servo → base | 4 | M4 × 12, self-tapped into the Ø3.9 tower holes. |
| Spring | 1 | Hooks through the arm's Ø3.6 hole and onto the post's neck. |

## Owned parts used
- **12 × GT2 20T toothless idler, 5 mm bore** (BOM: "20T idlers toothed + toothless x20"). Toothed ones also work if you're short, because the puck rolls on the Ø18 flanges.
- BTT Octopus spare driver slot (A4988, like the turntable). PCA9685 spare channel, powered from the e-box's existing 6 V servo regulator.

## To buy (NOT ordered; Prime two-day not checked)
| Item | Qty | Suggestion | Notes |
|---|---|---|---|
| Pancake NEMA17, 42 × 42 × 23, 5 mm D shaft ≥ 20 mm, ~1 A | 1 | STEPPERONLINE 17HE08-1004S (Amazon B0B93PNYCP), 17 N·cm, 20 mm shaft / 17 mm D | Your 17HS4401 is on the turntable, and the Iverntech has a lead screw, so a pancake is needed. A 40 mm body won't fit (it would hit the puck and rail). |
| Standard servo, MG996R class | 1 | MG996R metal gear (skip if you have one; the old v2 BOM had a 2-pack) | About 0.35 N·m needed to park against the spring; an MG996R gives about 0.9. |
| O-rings 44 × 3.5 NBR (AS568-224, 44.04 × 3.53) | 2 | Soft 50A grips best: USA Sealing ZUSAH50224 10-pack (B082WL4GXH). 70A works too (B0FB6VVB3R, 50-pack) | Go on the wheel's 45.5 mm groove roots (3 % stretch). Tyre OD about 52.4. |
| Extension spring | 1 | Assortment. Look for OD 6–7 mm, wire 0.8–0.9 mm, about 18–20 mm hook-to-hook, about 1 N/mm | Installed length 26 mm (hook centres) when engaged, 32.6 mm parked. About 10 N engaged gives about 6 N on the tyre. |
| A4988 | 0–1 | Only if you don't have a spare | Set Vref for about 0.8 A. |

## Numbers
- **Geometry:** tyre Ø52.4 vs puck Ø90 → the puck turns at 0.58 × wheel speed. 300 rpm at the motor → about 175 rpm at the cup. **Start gentle:** about 100 rpm at the puck, reversing every 1–1.5 s, for the recipe's 8–12 s.
- **Torque:** puck sole friction is about 0.04 N·m at the puck, or about 0.025 N·m at the motor. The 17HE08 gives 0.17 N·m holding, a 4–6× margin. The tyre can transmit about 4.8 N, and the rollers stay loaded as long as traction is < 3.5 N.
- **Arm geometry:**
  - pivot at (−144.9, 129.9); wheel axis engaged at (−164.9, 95.2), 40 mm from the pivot, perpendicular to the station radius, so the wheel moves radially;
  - servo shaft at (−162.0, 176.8); spring post at (−186.0, 140.4);
  - horn angle −95.0° engaged (3 mm back-off), −73.9° parked (21° travel). Contact is about 26 mm out on the horn, so use the long single-arm horn.
- **Turntable holding:** the spin reaction on the deck is < 0.2 N·m, about 0.03 N·m at the 17HS4401 through the 6:1. Keep that driver enabled while spinning.

## Firmware sequence (not written yet)
1. The pour finishes at N; index the turntable to put the cup at B. The servo must be **parked** before any index (add this to the rotation interlocks).
2. Servo to the engage angle, then wait 0.3 s.
3. Stepper: ramp to speed, about 1.5 wheel turns one way, ramp down, reverse. Repeat for the stir time.
4. Stop, servo to park, wait 0.3 s, then the turntable may index.
5. At boot, park the servo before homing the turntable. Unpowered, the spring pulls the arm in until the horn stops it.

## Files
- `step/upper_disc_spin.step`, `spin_base.step`, `spin_arm.step`, `drive_wheel.step`, `roller_drill_jig.step` (print orientation)
- `step/spin_station_assembly_engaged.step` (reference, in place)
- `renders/spin_iso_full.png`: full assembly with the station engaged
- `renders/spin_closeup_engaged.png`, `renders/spin_closeup_parked.png`, `renders/spin_top_engaged_vs_parked.png`
- `renders/deck_drill_drawing.png`: drill locations for the printed deck
- `renders/spin_parts_print.png`, `spin_print_estimates.csv`, `run_log.txt`

## To confirm with Jim
1. The idler flange OD (assumed 18.0) and how many toothless ones he has (12 needed).
2. Whether he has an MG996R (or similar standard servo) and a spare A4988.
3. Drill the printed deck (recommended, about 15 minutes with the jig) or reprint it.
