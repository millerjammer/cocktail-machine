# Electronics box rev6 - cross member under the tray, side tabs, U notches, ribs

Rev5 is backed up in `/workspace/ebox-rev5-backup/`. Lid, upper body, hinge and latches are unchanged from rev5/rev4
(lid volume 182.913 cm3 = the printed `ebox_lid_rev4.step`; hinge region 13.988 cm3 in rev4 and rev6; upper volume 568.898 cm3 = rev5;
lid-to-lower and lid-to-upper clearance 0.50 mm; lower/upper overlap 0).

## 1. Cross member directly under the tray
* 2020 x 300, x +-150, **machine y 379-399, z 20-40** (local y 251-271). Tray floor (z 40) rests on it. Box position is unchanged.
* Why there: the five 1" holes (machine y 399.3-424.7) must stay open, so the 2020 sits just behind them, under the back-wall region and the
  PSU/converter weight (centre of mass is about 10-30 mm in front of it). The floor in front of the member is stiffened by the rib (below),
  and the two tabs hold the box down against tipping.
* **Important finding:** the uprights and side rails stop at machine y 310, but the box is at y 380-500, so a 2020 under the tray cannot be
  bolted straight to the uprights with corner brackets. rev6 adds **two printed frame arms** (the rev4 L-bracket idea): a flange on each
  upright's rear face (y 310, 2 x M5 into T-nuts in the rear slot at x +-160) and a 8 mm plate under the end of the 2020
  (y 310-399, z 12-20), 2 x M5 up into T-nuts in the 2020's bottom slot (x +-132, +-144). The standard corner brackets are not used.
  Alternative: two 2020 stubs (about 90 mm) from the uprights' rear faces to the cross member's ends, with standard brackets.
* Clearance (closed): arms to pump motors 37.5 mm, to the pump wall 36 mm, to the rear tie 28 mm; cross member to pump motors 70 mm;
  tray to pump motors 49 mm, to the uprights 70 mm. Lid swept 0-92 deg: 85 mm or more to the machine, 58.7 mm to the cross member
  (closed, the tightest), 64.8 mm to the arms.
* Assembly order: join the upper to the lower first (the M4 head counterbores sit directly over the 2020), then lay the tray on the cross member.

## 2. Side tabs
* Tabs: 7 mm out from each side wall (x 138-144.9), 19 mm long (local y 251-270), 6 mm thick, one M3 (3.4 mm) hole at x +-141.5 on the
  2020's slot line, two 3 mm 45-degree gussets each. Flat on the bed, no supports. **M3 x 10 button head + M3 drop-in T-nut** in the
  member's top slot (2 total).
* Why M3, and why this reading: tabs go off the left/right walls onto the top face of the 2020 in the ~12 mm beyond the box.
  An M5 tab needs to reach x = 150 and makes the lower 300 mm wide, which does not fit the K1 Max with the 290 mm limit
  (rev6 lower: 289.8 x 120 x 28). The tabs only stop tipping and lifting; the weight is carried by the 2020.
* Alternative to offer Jim: M5 tabs (x to 150, lower 300 wide, needs the full 300 mm bed), or down-turned tabs on the back
  plate bolting into the 2020's rear slot (would need a different print orientation).

## 3. U notches (6)
Round-bottomed, bottom at z 10 (floor top z 4), open at the split plane z 24, closed by the upper's wall. Bottom edge z 10, cut through the wall only.
| id | wall | centre | width |
|---|---|---|---|
| N1 / N2 | -x / +x side walls | y 176 | 16 |
| N3 / N4 | -x / +x side walls | y 240 (N4 is under the IEC inlet lead) | 16 |
| N5 / N6 | back plate | x -100 / +55 | 20 (pump / harness leads) |
Clear of the M4 pillars by 10 mm or more, of the hinge knuckles, of the 1" holes and of the L12/L13 tie slots. The alignment lap tongue stops 2 mm
short of each notch, so every segment is still a plain support-free block and the joint stays aligned. The upper is not changed.
No front-wall notch: the front is the lid hinge side.

## 4. Ribs
Cross rib on the floor (y 214, 3 mm thick, 10 high, wall to wall); 3 floor-to-back-plate gussets (x -70, 20, 90; 3 mm, 45 degree);
2 gussets on each tab. All print without supports and clear the tie slots, counterbores and notches.

## Zip ties: 24 slot pairs (was 22)
L1-L13 and U1-U9 unchanged. New: L14 and L15, floor pairs inside the two back notches (x -100 and +55, y 254).

## Hardware
| qty | item |
|---|---|
| 1 | 2020 x 300 cross member (have) |
| 2 | printed frame arms (STEP, print 2, mirror one) |
| 8 + 8 | M5 x 16 + drop-in / slide-in T-nuts for the arms (4 per arm: 2 into the upright's rear slot, 2 into the 2020's bottom slot) |
| 2 + 2 | M3 x 10 button head + M3 T-nuts (6 mm slot) for the tabs |
| 5 | M4 x 35 joint screws (as rev5) |
| 1-2 | M3 x 30 hinge axle(s) as rev4 |
No longer needed: the 4 corner brackets, 8 x M5 x 8 and the M5 x 16 ear screws of rev5.

## Print numbers (PETG, 3 walls, 15% gyroid, 0.2 layer)
| part | qty | size mm | g | h |
|---|---|---|---|---|
| lower rev6 | 1 | 289.8 x 120 x 28 (floor down) | 120 | 3.3 |
| upper rev6 (= rev5) | 1 | 276 x 194.5 x 120 (back plate down) | 417 | 11.1 |
| frame arm | 2 | 48 x 89 x 50 (on its inner side) | 29 | 0.9 |
| psu cover, latches (unchanged) | 1 / 2 | | 85 / 1 | 2.3 / 0.1 |
New prints 595 g / 16.2 h (rev5 lower + upper 570 g / 15.2 h). Whole box less lid, with arms: 682 g / 18.7 h.

## Assumptions
M3 T-nuts and the rear-slot T-nuts are standard 2020 / 2040 parts. The arms are PETG cantilevers like the rev4 L brackets (about 2 N m
for a roughly 2-3 kg box, shared by two arms; hand estimate, not FEA). The 1" holes stay open because the 2020 is 20 mm wide and sits behind them.
