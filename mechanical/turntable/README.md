# Turntable (discs, hub, drive, homing)

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/lower_disc.step`](step/lower_disc.step) | 1 | PETG | 105 g, 2.8 h | Print TOP DOWN on the bed (puck face flat), ribs up; the countersinks are 45° cones on the bed. Bolts to the 2020 cross sticks. |
| [`step/upper_disc.step`](step/upper_disc.step) | 1 | PETG | 126 g, 3.4 h | Underside on the bed, ribs and boss up. **Use `upper_disc_spin` instead if you build the spin-mix station** (same part plus 12 holes). |
| [`step/hub_gt2_120t.step.gz.b64`](step/hub_gt2_120t.step.gz.b64) | 1 | PETG | 31 g, 0.9 h | Bottom flange on the bed. Six M3×20 screws join it to the upper disc. **Delivered compressed**: the STEP is 5.4 MB, so it is stored as `hub_gt2_120t.step.gz.b64`. Restore it with `base64 -d hub_gt2_120t.step.gz.b64 | gunzip > hub_gt2_120t.step` (sha256 `db209e3c17faa8dfb4ead434ffcc4715f7cfeb0c450b7787e131ed435717b297`), or regenerate it from the CadQuery script. |
| [`step/bearing_spacer.step`](step/bearing_spacer.step) | 1 | PETG | 5 g, 0.2 h | Flat. Sits on the bearing's inner ring. |
| [`step/motor_mount.step`](step/motor_mount.step) | 1 | PETG | 32 g, 0.9 h | Top face on the bed so the 4 mm end pads print upward. The M5 holes are in the side faces and may print slightly oval; ream to 5.5 mm if needed. |
| [`step/stick_spacer_20mm.step`](step/stick_spacer_20mm.step) | 4 | PETG | 4 g, 0.2 h each | Stands the lower disc on the coplanar 2020 sticks. |
| [`step/homing_switch_stick_100.step`](step/homing_switch_stick_100.step) | 1 | PETG | not estimated (solid 8.4 cm³) | Flat 100 × 20 × 5 mm bar with a 65 mm M5 slot (slides on the 2020 rail) and two 6.5 mm standoffs, 19 mm apart, for the limit switch (M3 self-tap 2.9 mm). Standoffs up. |

## How it goes together

The turntable is two Ø280 discs. The **lower disc** is fixed: it stands on four 20 mm spacers on the two 2020 cross sticks (four M5×32 flat-head screws into T-nuts) and carries the load cells. The **upper disc** turns on a **6-inch lazy-susan (TamBee) bearing** and holds the six pucks. The hub on the upper disc carries a 120-tooth GT2 band; a 20-tooth pulley on a NEMA 17 (17HS4401) drives it through a closed 6 mm GT2 belt (6:1).

Drive assembly, from the CAD notes (`cad/v25_turntable/detail/README_detail.md`, "Drive assembly"):

1. Pulley on the motor shaft with its 6 mm tooth band level with the hub's band; motor on the mount with 4 × M3×10.
2. Mount under the cross sticks with 4 × M5 flat-head screws through the ±5 mm tension slots into T-nuts (leave snug until the belt is on).
3. Lower disc on the sticks (spacers + 4 × M5×32).
4. Bearing on the lower disc, centred on the Ø115 hole: 4 × M4×16 flat-head through the outer ring (127 mm PCD).
5. 1.2 mm spacer on the inner ring, then upper disc + hub on top; from below 4 × M4×20 flat-head through the inner ring (100 mm PCD). Hub to upper disc with 6 × M3×20 button screws.
6. Belt over the hub band and the pulley; slide the motor away to tension (a light thumb press on the long span should deflect about 1 to 2 mm).

The belt is a **closed 6 mm GT2 loop, 280 mm pitch length (140 teeth)**; the slots accept 272 to 288 mm.

The **homing stick** bolts (M5, in the slot) to the underside of a 2020 rail. A limit switch is screwed to its two standoffs (M3×12 into the 2.9 mm taps). The trigger is a screw driven into the underside of the hub's flange. Marlin backs off 12° after the switch trips.
**TODO:** the exact trigger position and switch model are not recorded in the CAD notes beyond the earlier bracket design (`README_homing_switch_bracket.md`); set the screw so the switch releases within the 12° back-off.
