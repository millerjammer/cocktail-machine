# Frame

The frame is bought, not printed: **2020 and 2040 aluminium extrusion** joined with corner brackets. The only STEP here is a reference model of the 2020 support the electronics box screws to.

## Cut list (from the CAD notes, revision t166 "as built")

| Piece | Length (mm) | Qty | Where |
|---|---|---|---|
| 2020 | 400 | 2 | side rails, 300 mm inside / 320 centre-to-centre / 340 outside |
| 2020 | 300 | 7 | front tie, rear tie, 2 cross sticks (disc supports), 2 shelf beams, dispense bridge. They butt **between** the rails and uprights, all in one plane |
| 2040 | 400 | 2 | rear uprights, flush with the rails, behind the rail ends |
| 2020 | 80 | 4 | legs under the rail ends |
| 2020 corner brackets | - | 42 | each with 2 × M5×8 button screws and 2 T-nuts (84 + 84) |

The electronics box mounts to one more 2020 support (the reference STEP is 2020 × 300 mm). **TODO:** the notes do not say whether that support is one of the seven 300 mm pieces or an eighth; check against your build.

The CAD notes also mention a 2020 × 360 pair as owned spares; they are not used.

## Assembly order (base first)

1. Rails: 2 × 400 parallel, 300 mm inside.
2. Front tie and rear tie between the rails' ends (4 brackets each).
3. Legs: four 80 mm pieces under the rail ends (2 brackets each); square the frame, diagonals equal within about 1 mm.
4. Cross sticks (two 300 mm) at y = ±81 mm from the disc centre, 2 brackets per end. Leave snug until the lower disc is fitted.
5. Rear uprights (2040 × 400), then the two shelf beams (z 150 to 170) and the dispense bridge (z 233.6 to 253.6) between them.
6. Later: electronics box (between the rails), pump wall (rear face of the rear shelf beam), MOSFET carriers (outer faces of the uprights).

The full dimensioned write-up is in [`cad/v25_turntable/detail/README_detail.md`](../../cad/v25_turntable/detail/README_detail.md) section 1.
