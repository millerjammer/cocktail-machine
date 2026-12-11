# Electronics box rev5 - fixed half split into LOWER + UPPER, mounted on a new cross member

Your printed rev4 lid is untouched. Only the fixed half changed. (Checked in code: lid volume 182.913 cm3 = the printed
`ebox_lid_rev4.step`; the hinge region [knuckles, webs, stop lip] is 18.041 cm3 in rev4 and in rev5; the latch/top region is
109.870 cm3 in both; lid-to-lower and lid-to-upper clearance are 0.50 mm, same as rev4.)

## What changed
* **LOWER tray** (print 1): floor + the first 24 mm of the walls, the two hinge knuckle pairs (same axis y155.5/z8, same 3.4/2.9
  M3 pin holes), the five 25.4 mm (1") holes, the lid stop lip, and two **ears** at the back that bolt to the new cross member.
* **UPPER body** (print 1): everything from z24 up: PSU shelf + cover columns, IEC cut-out, converter bay, fuse model seat, latch blocks.
  The PSU, IEC inlet and converters did not move. They are all on the UPPER (the joint is at z24, below the shelf at ~z86, so no mount is cut).
* The old side bracket bosses of rev4 are gone (the two printed L brackets are no longer needed).

## Orientation (no supports anywhere)
* LOWER: floor on the bed (28 mm tall). Ear tongues lie flat, the 1" holes are vertical round bores, the hinge knuckles are horizontal
  cylinders standing on their web. The ears are behind the back plate, so a back-plate-down print is impossible for this piece.
* UPPER: back plate on the bed, open front up, same as the rev4 body (120 mm tall, 276 x 194.5). All walls vertical.
* Both fit the 290 mm bed: lower 276 x 212 x 28, upper 276 x 194.5 x 120.

## Joint (plastic to plastic, no nuts)
* Split plane z = 24 (machine z 63). 5 x **M4 x 35** from under the floor up into the upper: 4.5 mm clearance through the lower
  pillars, 8.4 x 2.4 counterbore for the head (round, prints on the bed), 3.9 mm self-tap hole 16 mm deep in the upper pillars
  (14 mm of thread). Locations (local x,y): back plate (-129.5, 258), (-12, 258), (124, 258); side walls (+-129, 200).
  Side pillars carry 45 degree wedge tabs in the upper, so no supports.
* Alignment: 5 mm tall x 1.5 mm lap. Tongue on the lower, notch (+0.2 mm) in the upper: on the OUTER half of the side walls (the lid
  sits inside) and the INNER half of the back plate (so the upper, printed back-plate-down, has a plain step, not a cantilever).
  The back tongue stops at the pillars.

## Mounting
* New cross member: **2020 x 300 mm, between the two 2040 uprights' inner faces (x +-150), machine y 290-310, z 20-40**, directly
  behind the rear tie, in front of the pump wall (y310). Mount with 4 standard 2020 inside-corner brackets: one on top and one on the
  front face at each end (8 x M5 x 8 + 8 drop-in T-nuts).
* Box position unchanged: back plate outer face at machine y380 (8 mm behind the big-pump motors), box bottom at z40.
* Ears: 2 tongues, x 68..128 on each side, 6 mm thick, lying on the cross member top (z40). Each has two 5.5 x 9 slots with round ends
  (x = 88, 112) for **M5 x 16 button head + drop-in T-nuts** (4 in total) - M5 clearance 5.5. Gussets run up the back plate.
* The upper is carried only through the lower (compression on the lap/pillar faces, 5 x M4 hold it together). The ears carry
  the weight; the tilt moment is small (~3 kg box about 140 mm behind the support, rough hand estimate ~100-140 N per ear in
  tension), well inside what an M5 in a T-nut holds, but it is an estimate, not an FEA.

## Zip ties: 22 slot pairs (5 x 2 mm, 5-9 mm apart), cut straight through flat walls/floor, for 3.6-4.8 mm ties
LOWER (13): L1-L4 hinge loop (floor, y 178/186); L5-L11 along the 1" hole row (floor, between/beside the holes);
L12/L13 low left/right walls (lid harness / spare).
UPPER (9): U1-U4 under-shelf row (PSU -> converters); U5/U6 AC inlet lead, below the IEC cut-out; U7/U8 spare side walls;
U9 beside the shelf pass-through (+24 V / GND down to the bay). Image: `ebox_rev5_zip_ties.png`.
The two hinge-loop slots in the lid itself are only 3 mm wide, so use ~2.5 mm ties there.

## Hardware list
| qty | item |
|---|---|
| 1 | 2020 x 300 aluminium extrusion (you have it) |
| 4 | 2020 inside-corner brackets (assumed ~20 x 20 x 3 mm legs) |
| 8 + 8 | M5 x 8 + drop-in T-nuts for the brackets |
| 4 + 4 | M5 x 16 button head + drop-in T-nuts for the ears |
| 5 | M4 x 35 (joint, self-tapping into the upper) |
| 1-2 | M3 x 30 hinge axle(s) as rev4 |
Not needed any more: the two printed L brackets and their 4 M5 + 4 T-nuts.

## Print numbers (PETG, 3 walls, 15% gyroid, 0.2 layer)
| part | qty | size mm | g | h |
|---|---|---|---|---|
| ebox_lower_rev5 | 1 | 276 x 212 x 28 | 153 | 4.1 |
| ebox_upper_rev5 | 1 | 276 x 194.5 x 120 | 417 | 11.1 |
| lid (already printed) | - | - | 159 | 4.3 |
| psu cover rev4 (unchanged) | 1 | | 85 | 2.3 |
| latch rev4 (unchanged) | 2 | | 1 each | 0.1 |
New parts 570 g / 15.2 h (rev4 body was 515 g / 13.6 h). Whole box less the lid 657 g / 17.7 h.

## Clearances (closed; machine frame, bottles ignored)
Upper: same as rev4 (8.0 mm to the big-pump motors, 62 to the pump wall, 71 to the uprights). Lower with ears: 46 to the pump motors,
50 to the pump wall, 22 to the uprights, 28 to the rear-tie/legs, 156 to the turntable. Lid and board/cable envelope swept 0/30/60/90/92 deg:
>= 85 mm to the machine (back-station puck, cup, weigh pad included), >= 147 mm to the cross member; lid to its own fixed half 0.11-0.5 mm.
The cross member touches the uprights by design (0 mm).

## Assumptions
2020 corner bracket size is generic; if yours differ move the 8 bracket screws, the ears do not depend on them.
Ear tongues print with some elephant foot; the underside may need a light scrape. STEP files are in `step/`.
Source: `ebox_rev5.py` (needs `ebox_rev4.py` and the repo's `model_detail.py`), renders `ebox_rev5_render.py`.
