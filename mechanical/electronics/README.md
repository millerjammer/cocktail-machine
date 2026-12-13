# Electronics box

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/ebox_lower_rev8.step`](step/ebox_lower_rev8.step) | 1 | PETG | 117 g, 3.2 h | Floor on the bed, no supports. 276 × 120 × 28. Three inside mounting pads (M5 into a 2020 support). |
| [`step/ebox_upper_rev8.step`](step/ebox_upper_rev8.step) | 1 | PETG | 417 g, 11.1 h | Back plate on the bed, open front up. Screwed to the lower half with 5 × M4×35 from below. |
| [`step/ebox_lid_rev4.step`](step/ebox_lid_rev4.step) | 1 | PETG | 159 g, 4.3 h | Outer face on the bed, bosses and knuckles up. |
| [`step/ebox_psu_cover_rev4.step`](step/ebox_psu_cover_rev4.step) | 1 | PETG | 85 g, 2.3 h | Flat. |
| [`step/ebox_latch_rev4.step`](step/ebox_latch_rev4.step) | 2 | PETG | 1 g, 0.1 h each | Flat, tab up. |
| [`step/ebox_lid_cover_rev2.step`](step/ebox_lid_cover_rev2.step) | 1 (optional) | PETG | about 238 g, 6.3 h (estimator, not a slicer) | Cap that slips over the lid, 4 U cable notches on the hinge side only, solid top. Print upside down (top face on the bed). 280 × 221.5 mm, fits the K1 Max bed. |

## The box

A two-piece printed box (lower 276 × 120 × 28 mm, upper 276 × 194.5 × 120 mm) with a hinged lid (Raspberry Pi, PCA9685 and spare boards on printed pegs), a vented cover for the power supply and two latches. It sits between the two side rails and screws down to a 2020 support from **inside** the box: **3 × M5×16 button screws and washers into drop-in T-nuts** through three pads on the floor (reach them with a 3 mm L hex key through the open lid). The upper half is screwed to the lower with **5 × M4×35 from below**.

The **lid cover** is an optional temporary cap that slips over the front of the box and covers the lid (50 mm clear depth, four 25 mm U cable notches on the hinge side only, solid top, no screws).

**TODO (electronics layout):** the board layout inside the box (which Pi, PSU model, converters) is documented in `cad/v25_turntable/detail/README_ebox_rev3.md` to `README_ebox_rev8.md`. The CAD notes name a "BOSYTRO 480 W" supply; one note says 24 V, another says 12 V. Confirm what you actually use before wiring.
