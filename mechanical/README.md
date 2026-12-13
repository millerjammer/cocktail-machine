# Mechanical (v25 flat turntable)

All parts here are **STEP files in print orientation**, for a Creality K1 Max (bed 300 mm; every printed part is ≤ 290 mm in X and Y), PETG unless noted,
designed to print **without supports**, with **round horizontal holes** (no teardrops), and with **no nuts except 2020 T-nuts**:
plastic-to-plastic screw joints use a clearance hole on one side and an undersized hole the screw self-taps into on the other.

| Screw | Clearance hole | Self-tap hole |
|---|---|---|
| M3 | 3.4 mm | 2.9 mm |
| M4 | 4.5 mm | 3.9 mm |
| M5 | 5.5 mm | 4.9 mm |

Hardware is **M3, M4 and M5 only**. Heads are flat (countersunk), button or low-head cap as noted per assembly.

> **Estimates.** Masses and times below come from the CAD scripts' own estimator (PETG, 3 walls, 15 % gyroid, 0.2 mm layers), **not a slicer**.
> Treat them as ±20 %. "not estimated" means the CAD run did not produce an estimate for that part (the solid volume is given instead).

## Assemblies

| Folder | What it is |
|---|---|
| [`frame/`](frame/README.md) | The 2020/2040 extrusion frame: cut list and brackets (extrusion is bought, not printed) |
| [`turntable/`](turntable/README.md) | Lower and upper disc, hub, motor mount, spacers, homing stick |
| [`pucks/`](pucks/README.md) | The six two-piece cup pucks and their TPU grip fingers |
| [`scales/`](scales/README.md) | Weigh pads, plugs, cell spacers and HX711 drip hoods |
| [`pumps/`](pumps/README.md) | Pump wall, MOSFET carriers and the pour head |
| [`spin_station/`](spin_station/README.md) | Spin-mix station at B (optional) |
| [`electronics/`](electronics/README.md) | The electronics box and its lid cover |

## All parts

Dimensions are the STEP bounding box in mm (X × Y × Z, print orientation). Quantity is per machine. The last column is the CadQuery script that generates the part.


### Turntable (discs, hub, drive, homing)

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`lower_disc.step`](turntable/step/lower_disc.step) | Lower disc (fixed, carries the cells) | 1 | PETG | 280 × 268.5 × 14 | 105 g, 2.8 h | Print TOP DOWN on the bed (puck face flat), ribs up; the countersinks are 45° cones on the bed. Bolts to the 2020 cross sticks. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`upper_disc.step`](turntable/step/upper_disc.step) | Upper disc (turns, holds the 6 pucks) | 1 | PETG | 280 × 266.2 × 12 | 126 g, 3.4 h | Underside on the bed, ribs and boss up. **Use `upper_disc_spin` instead if you build the spin-mix station** (same part plus 12 holes). | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`hub_gt2_120t.step.gz.b64`](turntable/step/hub_gt2_120t.step.gz.b64) | Hub with 120T GT2 tooth band | 1 | PETG | 80 × 80 × 36.2 | 31 g, 0.9 h | Bottom flange on the bed. Six M3×20 screws join it to the upper disc. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) **Delivered compressed**: the STEP is 5.4 MB, so it is stored as `hub_gt2_120t.step.gz.b64`. Restore it with `base64 -d hub_gt2_120t.step.gz.b64 | gunzip > hub_gt2_120t.step` (sha256 `db209e3c17faa8dfb4ead434ffcc4715f7cfeb0c450b7787e131ed435717b297`), or regenerate it from the CadQuery script. |
| [`bearing_spacer.step`](turntable/step/bearing_spacer.step) | Bearing spacer (1.2 mm shim) | 1 | PETG | 112 × 112 × 1.2 | 5 g, 0.2 h | Flat. Sits on the bearing's inner ring. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`motor_mount.step`](turntable/step/motor_mount.step) | Turntable motor mount | 1 | PETG | 60 × 142 × 10 | 32 g, 0.9 h | Top face on the bed so the 4 mm end pads print upward. The M5 holes are in the side faces and may print slightly oval; ream to 5.5 mm if needed. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`stick_spacer_20mm.step`](turntable/step/stick_spacer_20mm.step) | 20 mm spacer (lower disc to cross stick) | 4 | PETG | 20 × 20 × 20 | 4 g, 0.2 h each | Stands the lower disc on the coplanar 2020 sticks. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`homing_switch_stick_100.step`](turntable/step/homing_switch_stick_100.step) | Homing-switch stick, 100 mm | 1 | PETG | 100 × 20 × 10 | not estimated (solid 8.4 cm³) | Flat 100 × 20 × 5 mm bar with a 65 mm M5 slot (slides on the 2020 rail) and two 6.5 mm standoffs, 19 mm apart, for the limit switch (M3 self-tap 2.9 mm). Standoffs up. | [`homing_switch_stick_100.py`](../cad/v25_turntable/detail/homing_switch_stick_100.py) |

### Cup pucks

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`puck_ring_rev5.step`](pucks/step/puck_ring_rev5.step) | Puck ring (upper half) | 6 | PETG | 90 × 90 × 32 | 43 g, 1.2 h each | Joint face on the bed, rim up. | [`puck_rev5.py`](../cad/v25_turntable/detail/puck_rev5.py) |
| [`puck_base_rounded_rev5.step`](pucks/step/puck_base_rounded_rev5.step) | Puck base (rounded sole) | 6 | PETG | 90 × 90 × 3.5 | 16.6 g, 0.5 h each | Joint (cup-floor) face on the bed, curved sliding bottom up. Joined to the ring with 3 × M3×6 low-head cap screws from below. | [`puck_rev5.py`](../cad/v25_turntable/detail/puck_rev5.py) |
| [`tpu_finger_soft_rev5.step`](pucks/step/tpu_finger_soft_rev5.step) | TPU grip finger, soft | 18 (soft or firm) | TPU 95A | 34.1 × 9 × 3.8 | 0.8 g, 0.16 h each | 3 fingers per puck. Back face on the bed. **TODO: which of soft/firm is the one in use is not recorded; print one type.** | [`puck_rev5.py`](../cad/v25_turntable/detail/puck_rev5.py) |
| [`tpu_finger_firm_rev5.step`](pucks/step/tpu_finger_firm_rev5.step) | TPU grip finger, firm | (see above) | TPU 95A | 34.1 × 9 × 3.5 | 0.8 g, 0.16 h each | Alternative to the soft finger. | [`puck_rev5.py`](../cad/v25_turntable/detail/puck_rev5.py) |
| [`puck_assembled_rev5.step`](pucks/step/puck_assembled_rev5.step) | Puck, assembled (reference only) | - | - | 90 × 90 × 38.5 | - | Do not print. Reference assembly of ring + base + fingers. | [`puck_rev5.py`](../cad/v25_turntable/detail/puck_rev5.py) |

### Weigh stations (load cells and HX711 hoods)

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`weigh_pad.step`](scales/step/weigh_pad.step) | Weigh pad (Ø94, sits on the load cell) | 2 | PETG | 94 × 94 × 8 | 23 g, 0.7 h each | One per weighed station (S and N). 6 if all stations are weighed. Cap face on the bed. M4×16 at the loaded end (not M4×20). | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`station_plug.step`](scales/step/station_plug.step) | Station plug (Ø96, un-weighed station) | 4 | PETG | 96 × 96 × 8 | 23 g, 0.7 h each | One per un-weighed station. Lid face on the bed, hollow up. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`cell_spacer_4mm.step`](scales/step/cell_spacer_4mm.step) | Load-cell spacer, 4 mm (default) | 4 | PETG | 24 × 12.7 × 4 | 1 g, 0.1 h each | 2 per weighed station (one under each end of the cell). 8 more if all 6 stations are weighed. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`cell_spacer_5mm.step`](scales/step/cell_spacer_5mm.step) | Load-cell spacer, 5 mm (optional shim) | - | PETG | 24 × 12.7 × 5 | 1 g, 0.1 h each | Same footprint as the 4 mm one; use instead of it if you want 1 mm more flex gap. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`hx711_hood.step`](scales/step/hx711_hood.step) | HX711 drip hood | 6 | PETG | 25.2 × 43.9 × 21.3 | 7 g, 0.3 h each | Print 3 as modelled and 3 mirrored in the slicer. Rail face on the bed, pins and drip edge up. Board holes 2.54 mm on 15.24 mm centres. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |

### Pumps, pour head and MOSFET boards

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`pump_wall.step`](pumps/step/pump_wall.step) | Pump wall (8 pumps) | 1 | PETG | 288 × 128 × 8 | 114 g, 3.1 h | 288 × 128 × 8. Print with the **front (flange) face up**: the M3 taps open upward, the M5 counterbores sit on the bed. | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`mosfet_carrier.step`](pumps/step/mosfet_carrier.step) | MOSFET-board carrier | 2 | PETG | 84 × 76 × 11 | 23 g, 0.7 h each | Plate on the bed, board face up. Print one mirrored. **The board's mounting-hole spacing in the CAD is an assumption, see README.** | [`model_detail.py`](../cad/v25_turntable/detail/model_detail.py) |
| [`pour_head_v3.step`](pumps/step/pour_head_v3.step) | Pour head v3 (8 tube holes, front-mounted) | 1 | PETG | 64 × 98.2 × 34 | not estimated (solid 50.5 cm³) | Flat on the bed, no supports. Screws enter from the front. Reach 76 mm from the bar face to the cluster axis. | [`pour_head_v3.py`](../cad/v25_turntable/detail/pour_head_v3.py) |

### Spin-mix station (station B)

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`upper_disc_spin.step`](spin_station/step/upper_disc_spin.step) | Upper disc with spin-roller holes | 1 (replaces upper_disc) | PETG | 280 × 266.2 × 12 | 126 g, 3.4 h | Same as the upper disc plus 12 × Ø4.9 mm holes (2 per pocket) for the roller screws. You can drill an already printed disc with the jig instead. | [`run_spin_mix.py`](../cad/v25_turntable/spin_mix/run_spin_mix.py) |
| [`spin_base.step`](spin_station/step/spin_base.step) | Spin-arm base | 1 | PETG | 62.1 × 114 × 40.5 | 21 g, 0.7 h | Foot on the bed, column and towers up. 2 × M5 into the rail-top T-nuts. | [`spin_parts.py`](../cad/v25_turntable/spin_mix/spin_parts.py) |
| [`spin_arm.step`](spin_station/step/spin_arm.step) | Spin swing arm | 1 | PETG | 56.4 × 92.1 × 15 | 9 g, 0.3 h | Plate on the bed, pin up. | [`spin_parts.py`](../cad/v25_turntable/spin_mix/spin_parts.py) |
| [`drive_wheel.step`](spin_station/step/drive_wheel.step) | Spin drive wheel (O-ring tyre) | 1 | PETG | 50 × 50 × 19.5 | 12 g, 0.4 h | Wheel top on the bed, collar up. Two 44 × 3.5 O-ring grooves. | [`spin_parts.py`](../cad/v25_turntable/spin_mix/spin_parts.py) |
| [`roller_drill_jig.step`](spin_station/step/roller_drill_jig.step) | Deck drill jig (optional) | 1 | PETG | 98.5 × 112.7 × 8.5 | 13 g, 0.4 h | Only needed to drill an already-printed upper disc. | [`spin_parts.py`](../cad/v25_turntable/spin_mix/spin_parts.py) |
| [`spin_station_assembly_engaged.step`](spin_station/step/spin_station_assembly_engaged.step) | Spin station assembly (reference only) | - | - | 334 × 363.1 × 59.5 | - | Do not print. Reference assembly with the arm engaged (334 × 363 mm in the assembly frame). | [`run_spin_mix.py`](../cad/v25_turntable/spin_mix/run_spin_mix.py) |

### Electronics box

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`ebox_lower_rev8.step`](electronics/step/ebox_lower_rev8.step) | Electronics box, lower half | 1 | PETG | 276 × 120 × 28 | 117 g, 3.2 h | Floor on the bed, no supports. 276 × 120 × 28. Three inside mounting pads (M5 into a 2020 support). | [`ebox_rev8.py`](../cad/v25_turntable/detail/ebox_rev8.py) |
| [`ebox_upper_rev8.step`](electronics/step/ebox_upper_rev8.step) | Electronics box, upper half | 1 | PETG | 276 × 194.5 × 120 | 417 g, 11.1 h | Back plate on the bed, open front up. Screwed to the lower half with 5 × M4×35 from below. | [`ebox_rev8.py`](../cad/v25_turntable/detail/ebox_rev8.py) |
| [`ebox_lid_rev4.step`](electronics/step/ebox_lid_rev4.step) | Electronics box lid (hinged) | 1 | PETG | 269 × 215.5 × 15 | 159 g, 4.3 h | Outer face on the bed, bosses and knuckles up. | [`ebox_rev4.py`](../cad/v25_turntable/detail/ebox_rev4.py) |
| [`ebox_psu_cover_rev4.step`](electronics/step/ebox_psu_cover_rev4.step) | Power-supply cover (vented) | 1 | PETG | 269.4 × 115.2 × 4 | 85 g, 2.3 h | Flat. | [`ebox_rev4.py`](../cad/v25_turntable/detail/ebox_rev4.py) |
| [`ebox_latch_rev4.step`](electronics/step/ebox_latch_rev4.step) | Lid latch | 2 | PETG | 12 × 26 × 7.8 | 1 g, 0.1 h each | Flat, tab up. | [`ebox_rev4.py`](../cad/v25_turntable/detail/ebox_rev4.py) |
| [`ebox_lid_cover_rev2.step`](electronics/step/ebox_lid_cover_rev2.step) | Temporary cover for the lid | 1 (optional) | PETG | 280 × 221.5 × 59.6 | about 238 g, 6.3 h (estimator, not a slicer) | Cap that slips over the lid, 4 U cable notches on the hinge side only, solid top. Print upside down (top face on the bed). 280 × 221.5 mm, fits the K1 Max bed. | [`ebox_lid_cover.py`](../cad/v25_turntable/detail/lidcover/ebox_lid_cover.py) |

### Frame (2020 extrusion)

| Part (STEP) | Name | Qty | Material | Size (mm) | Est. each | Print notes | Source script |
|---|---|---|---|---|---|---|---|
| [`support_2020x300_ref_rev8.step`](frame/step/support_2020x300_ref_rev8.step) | 2020 × 300 support (REFERENCE, not printed) | - | aluminium | 300 × 20 × 20 | - | A model of the 2020 stick the electronics box screws to, so the box model can be checked. Cut a real 2020 extrusion instead. | [`ebox_rev8.py`](../cad/v25_turntable/detail/ebox_rev8.py) |

## Superseded or skipped (on purpose)

These exist on the author's computer but are **not** the current machine, so they are not in this repo:

* **v24 deck, carriages, track quadrants, weigh frames** (`cad/v24_2020`, `cad/v23`): replaced by the v25 turntable. The scripts remain under `cad/` for history.
* **Older pucks (rev2 to rev4), older electronics boxes (rev2 to rev7), `ebox_frame_bracket_rev4`, `frame_arm_rev6`:** replaced by puck rev5 and electronics box rev8.
* **`dispense_arm.step` and `dispense_head.step`** (the original nozzle arm and head) and **`pour_head.step` / `pour_head_v2.step`:** replaced by `pour_head_v3`.
  (The notes only say the original head could not be installed on the as-built 2020 bar and that v3 is 20 mm shorter than v2; I did not find a note saying the old arm/head are retired in so many words. **Ambiguous:** if you built the original arm, its STEP is in `cad/v25_turntable/` only as a script, regenerate it with `model_detail.py`.)
* **`homing_switch_stick.step` (50 mm) and `homing_switch_bracket_*.step`:** replaced by the 100 mm stick.
* **`frame_2020_assembly.step`, `full_machine_assembly.step`, `frame_track_weigh_*.step`** (23 to 80 MB each): whole-machine assemblies, too large for the repo and for the older v24 design.
* **STL files:** none are included (they are binary and were not part of this upload). Import the STEP files straight into your slicer, or use `tools/step_to_stl.py` below.

## Making STL files

Most slicers import STEP directly. If yours does not, `tools/step_to_stl.py` converts with CadQuery (`pip install cadquery`):

```bash
python mechanical/tools/step_to_stl.py mechanical/turntable/step/lower_disc.step      # writes lower_disc.stl next to it
```

## Legacy OpenSCAD (v2.x)

`mechanical/scad/`, `mechanical/stl/`, `PRINT_SETTINGS.md`, `build_stls.sh`, `check_clearance.py`, `print_estimates.py` and friends in this folder belong to the **v2.2 ice-and-stir design**.
They are not the machine that was built. Do not print them.
