# v25 concept B, refined: simple flat turntable (no vertical motion)

Concept level only (block model + checks, no final STEP). Built from `model.py` (run with `/tmp/cqenv/bin/python model.py`).
Renders: `renders/turntable_iso.png`, `renders/turntable_top.png`, `renders/turntable_front.png`.
v24 files untouched. Nothing uploaded, pushed or bought.

## How a drink is made
1. Guest scans the QR code and picks a drink. The order joins the queue.
2. You (or the guest) put a glass, with ice by hand, in the FRONT pocket of the turntable.
3. One NEMA17 under the turntable turns it 180 degrees. The glass is now at the BACK, under the fixed pour nozzle.
4. The pumps run one after another. Each pump pulls from its bottle (bottles stand upright behind the machine) and sends liquid down a tube to the nozzle. The four weigh cells under the whole platform read the weight gain at the pour spot. The pump stops at the target weight.
5. The turntable turns the glass back to the FRONT and the guest takes it. Nothing ever moves up or down.

## Layout
- Base: the COC-20 H-ring (2x 400 X rails, 2x 360 Y rails, 400x400) reused as is, plus 4x 80 mm aluminium risers at the corners.
- Rear: one 400 mm rear beam across the back risers (pumps sit on it), and one 400 mm mast standing behind it. A printed nozzle arm clamps to the mast and reaches over the pour spot.
- Weighed platform: a printed plate (280x236x12) rides on 4 load cells. The cells (75x12.7, M4) are fixed to 4 printed L-brackets bolted (M5 + T-nuts) to the inner faces of the two X rails.
- TamBee bearing: outer ring screwed to the plate (M4 flat heads, 127 PCD). Inner ring screws up into the turntable disc (M4 from below, 100 PCD).
- Drive: the NEMA17 hangs from the plate. Its shaft goes up through the bearing bore, and a bought 5 mm flange hub bolted to the disc joins them (direct drive, no belt). The bearing carries all loads.
- Turntable: one flat disc, Ø288x12, 4 glass pockets (Ø88x4 deep) at 90 degrees. Two are in use (load/serve and pour). The other two are spare.
- Overload stop: 4 posts hang from the weighed plate and stop 0.5 mm above the bracket shelves, so a hard press on the table can't overload a cell.
- Tubes cross from the fixed side to the weighed plate with slack loops so they don't add force.

## Printed parts (10 pieces, 6 designs, all print flat, no supports; Ø5 and smaller holes are round)
| Part | Qty | Size (mm) | Notes |
|---|---|---|---|
| turntable_disc | 1 | Ø288 x 12 (largest print) | blind M4 holes from the underside are round roofs only |
| cell_plate | 1 | 280 x 236 x 12 (+20 posts) | print upside down so the posts point up. About 32 mm tall. |
| cell_mount | 4 | 28 x 102 x 24 | identical, print shelf down, ear up |
| bearing_spacer | 1 | Ø112 x 1.2 | thin on purpose (it is only a shim) |
| nozzle_arm | 1 | 44 x 121 x 40 | 8 tube holes, round |
| pump_strip | 2 | 180 x 6 x 36 | simple bars for the pumps. Make them 8 mm if you worry. |
Plus 8 of the 4 mm cell spacers (24x12.7x4) from the weigh-stations pack. All parts fit under 290 mm. No printed-to-printed bolted joints.

Overhang check (model.py): only small round roofs (holes up to Ø8.4 mm bridging) remain: disc 72 mm2, plate 456 mm2 (all Ø8.4 or smaller round pockets), cell_mount 23 mm2 flat + 57 mm2 steep (horizontal round M5 holes), nozzle_arm 22 + 54 mm2 (round holes). Slice them to confirm.

## 2020 aluminium
Reused (owned): 2x 400 X rails, 2x 360 Y rails, 4x 80 mm risers, plus the COC-20 corner brackets and T-nuts.
New, standard 400 mm uncut: 1 rear beam, 1 mast. Optional: 1 front bar (for display/QR holder). So 2 sticks, or 3 with the front bar.
New hardware: about 4-6 corner brackets, about 8 T-nuts for the cell mounts and more for the rear beam, mast and pump strips, M5x8/M5x10 screws.

## Bought parts and rough cost
| Item | Qty | Rough cost |
|---|---|---|
| 400 mm 2020 sticks | 2 (3) | $20-30 |
| Corner brackets, T-nuts, M5 screws | lot | $15 |
| M4 button/flat-head screws (M4x16 for cells, M4x20 flat head for bearing) | lot | $10 |
| 8 peristaltic pumps (12 V) + tubing | 8 | $60-110 |
| 5 mm flange shaft hub | 1 | $6 |
| NEMA17 + driver (if not owned) | 1 | $0-25 |
| 5 kg load cells instead of the 1 kg ones (recommended) | 4 | $0-20 |
| Total | | about $200 baseline, about $280 worst case |
Already owned: TamBee bearing, 4 load cells (1 kg, 75x12.7 M4), the frame, risers. Check: Pi, PSU, HX711 boards.

## Stirring without vertical motion
- None. The guest stirs (my recommendation).
- A magnetic stir bar in the glass with a spinning magnet under the pour pocket. Marginal, about 20 mm coupling through the disc.
- A software swirl: turntable oscillates +-20 degrees at 1-2 Hz after the pour. Free, but only good for mixing sugary or light drinks.
Ice auger and stir head are dropped. Ice by hand at the load spot.

## Risks and notes
- Mass vs 1 kg cells: worst case about 3.7 kg across 4 cells (plate, disc, motor, glasses full). That is marginal. 5 kg cells recommended for production.
- Spills can reach cells and the motor. Add a small drip tray/skirt later.
- Hub and coupler alignment, and motor holding current at idle (heat), are detail-design items. A flexible coupler may be needed.
- Pump flow rates and priming need testing.
- Photos from Jim were not readable by me. The design uses the written measurements only.

## Open questions for Jim
1. How many spirits and mixers? I assumed 8 pumps.
2. Glass size? I assumed Ø80 and up to 140 mm tall.
3. Do the front risers carry a display and QR holder (optional front bar)?
4. Do you own the NEMA17, PSU and Pi?
5. Is 4 pockets (only 2 used) fine, or do you want 5-6?
6. OK with 5 kg cells?
