# Cup puck rev4 (Dec 9, 2026)  -  one-piece puck + optional curved bottom, M3 cap screws from the top

Replaces rev3 (two-piece chamfered puck + screw-on skid). rev3 is untouched: see backup_rev3/ in the zip and puck_rev3.py in the repo.

## Parts (STEP in step/)
| part | qty (6 stations) | size | PETG/TPU | each | print orientation |
|---|---|---|---|---|---|
| puck_rev4 | 6 | 90 x 90 x 35.5 | PETG | 50.4 g, 1.42 h | bottom on the bed |
| puck_curved_bottom_rev4 (optional) | 6 | 80 x 80 x 5.8 | PETG | 16.2 g, 0.53 h | flat mating face on the bed, curved face up |
| tpu_finger_soft_rev4 or tpu_finger_firm_rev4 | 18 | 34 x 9 x 3.8 | TPU 95A | 0.8 g, 0.16 h | back face on the bed (same as rev3) |
| M3x6 socket head cap screw (ISO 4762) | 18 | - | steel | - | only needed when the curved bottom is used |

Totals: pucks 302 g / 8.5 h, add-ons 97 g / 3.2 h, fingers 14 g / 2.9 h. All parts fit the K1 Max bed. (rev3 6 pucks + skids: 417 g.)
Assembled models: puck_assembled_rev4.step, puck_assembled_with_curved_bottom_rev4.step (add-on shown fitted, 5.8 mm lower).

## Puck
- One piece, 1/4 in (6.35 mm) x 45 deg chamfer all round the bottom edge, flat bottom dia 77.3.
- Same as rev3: dia 90, 35.5 high, cup floor at z 3.5, dia 91.2 disc fit, 4 drains, 3 TPU dovetail slots, 0.5 mm floor relief (open to the top).
- Printed bottom-down. The chamfer is exactly 45 deg and faces outward/down, so it prints without supports. The cup-well floor starts on the bed side so there is no bridge. The well and bore lean outward as they rise (nothing overhangs). The slots run parallel to the well wall. Overhang check: 0 mm2 steeper than 45 deg, 0 flat roofs.
- 3 screw alcoves at r 30, angles 30/150/270 deg (finger slots at 90/210/330, 22 mm away): dia 6.2 counterbore, seat at z 1.5, cut up through the wall beside the floor, dia 3.4 clearance hole below. The alcoves are open vertical grooves, so they need no supports.

## Why the screw heads are in alcoves
The cup floor is only 3.5 mm thick and an M3 cap head is 3.0 mm tall (dia 5.5). A counterbore inside the floor would leave 0.5 mm under the head. So the head sits on a ledge at z 1.5, at the floor edge outside the cup footprint (head top z 4.5, cup radius there about 25.7, head edge at r 27.25, 1.5 mm clear). The screws still go in from the top with a 2.5 mm hex key. Alternative: low-head DIN 7984 M3 screws (2.0 mm head) could go inside the floor, but they are less common than standard cap screws.

## Optional curved bottom
- Dia 80, 5.8 thick. Flat patch dia 68 (under the screws), R18.25 blend, R2 edge, 3.3 mm wall. Same drain pattern as the puck, aligned (drain area 264 mm2).
- 3 blind dia 2.9 self-tap holes, 4.8 deep, opening on the mating face only. The curved face is smooth with 1.0 mm skin over each tap. 3 x M3x6 give 4.5 mm of thread in PETG (the puck holes are clearance, so all engagement is in the add-on). M3x8 would break through, do not use it.
- Printed mating-face-down with the curved face up: no downward-facing curve. The only overhangs are the 3 tap-hole roofs (dia 2.9, 20 mm2 total).
- With no add-on fitted the three dia 3.4 holes are open on the flat bottom. They are harmless (they sit in the alcoves, away from the pad edge and the weigh seam).

## Height change and dispense clearance (important)
Fitting the add-on lifts the puck, cup and fingers by 5.8 mm. Tip to cup-rim clearance goes from 10 mm to about 4.2 mm, arm clearance from 20 mm to about 14.2 mm. Check this on the machine before committing 6 add-ons. A thinner add-on (about 4.8 mm, 3.5 mm engagement with M3x5) would give back 1 mm. I did not recess the add-on into the puck: a recess would need a boss on the mating face, and a boss can't be printed from a flat bed face.

## Checks (run_rev4_puck.log)
cup vs puck 0 mm3; screw head to cup 1.51 mm; fingers vs puck / screws / drains 0; screw to finger slot 22 mm.

## Assumptions
M3 screws are ISO 4762 (head 5.5 x 3.0), 0.4 nozzle PETG, self-tap hole 2.9. Soft vs firm finger unchanged from rev3: print one of each first.

Renders (renders/): puck4_section_ortho.png, puck4_section_iso.png, puck4_iso_exploded.png, puck4_seam_crossing.png, puck4_views.png.
Rebuild: DISPLAY=:7 /workspace/cqenv/bin/python puck_rev4.py
