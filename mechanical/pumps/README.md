# Pumps, pour head and MOSFET boards

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/pump_wall.step`](step/pump_wall.step) | 1 | PETG | 114 g, 3.1 h | 288 × 128 × 8. Print with the **front (flange) face up**: the M3 taps open upward, the M5 counterbores sit on the bed. |
| [`step/mosfet_carrier.step`](step/mosfet_carrier.step) | 2 | PETG | 23 g, 0.7 h each | Plate on the bed, board face up. Print one mirrored. **The board's mounting-hole spacing in the CAD is an assumption, see README.** |
| [`step/pour_head_v3.step`](step/pour_head_v3.step) | 1 | PETG | not estimated (solid 50.5 cm³) | Flat on the bed, no supports. Screws enter from the front. Reach 76 mm from the bar face to the cluster axis. |

## Layout

The **pump wall** (288 × 128 × 8 mm) screws to the rear face of the rear shelf beam with 4 × M5 button screws into T-nuts. Pumps screw to it with M3×10 button screws into 2.9 mm self-tap holes (24 total: 16 for the big pumps, 8 for the little ones). The pump heads and tube ports face forward (toward the turntable) in the open pockets over and under the shelf beams; the motors poke back through the wall toward the bottles. Four big pumps' motors pass over the beams, four little pumps' motors pass under.

| Pump | Mounting holes | Motor |
|---|---|---|
| Big (INTLLAB DP-520-460 class, 170 to 460 mL/min) | 4 holes, 55.9 × 37.1 mm, Ø3.43 | Ø37.1 mm |
| Little (INTLLAB DP-DIY-35 class, 3 × 5 mm tube) | 2 holes, 48.9 mm apart, Ø3.43 | Ø29.0 mm |

The hole patterns and motor diameters were measured by the builder. **Assumed (not measured), per the CAD notes:** flange sizes (little 59 × 45 × 3, big 63 × 45 × 4), head sizes (Ø36 × 24, Ø52 × 30), motor lengths (43 and 62 mm) and barb positions. These affect clearances, not the wall's holes. Measure yours before printing.
The big pumps take about 8 mm OD silicone hose; use a barbed reducer to 3 × 5 mm at each big pump.

**MOSFET carriers:** two 4-channel opto-isolated MOSFET boards (YYNMOS-4 class, listing says 56 × 50 mm) hang on the outer faces of the two 2040 uprights, 2 × M5×12 per carrier. **The board's mounting-hole spacing in the CAD (two M3 holes 33 mm apart, 5 mm from one 50 mm edge) is an assumption from product photos;** the carrier's slotted bosses tolerate about ±8 mm. Measure your board; edit `MB_*` in `cad/v25_turntable/detail/dparams_v25.py` if needed.

**Pour head v3:** mounts on the **front face** of a horizontal 2020 bar (the dispense bridge), 2 × M5×16 with washers into 2 T-nuts, with the screws entering from the front. Eight vertical holes on a 13.5 mm radius ring, alternating Ø6.1 mm (4 × 6 mm tubes) and Ø4.1 mm (4 × 4 mm tubes), stainless outlet tubes held with M3 set screws (self-tap 2.9 mm) on 7 of the 8 tubes. Reach is 76 mm (v2 was 96 mm). **TODO:** set-screw length and the stainless tube lengths are not recorded.
`README_pour_head.md` in `cad/v25_turntable/detail/` still describes v1 (reach 96 mm); the v3 script and STEP are the current ones.
