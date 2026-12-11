# Cup puck rev3 (t234): chamfered two-piece puck, optional screw-on skid, TPU grip fingers

Script: puck_rev3.py (run with /workspace/cqenv/bin/python and DISPLAY set for the VTK renders). STEPs in step/, renders in renders/puck3_*.png, estimates in puck_rev3_print_estimates.csv.
The rev2 files are untouched and backed up in backup_rev2_before_rev3/. Nothing was bought, uploaded or pushed.

## What did not change
Ø90 outside, 35.5 mm tall, same Norme 9 oz conformal well (R 26.64 at the floor to R 34.73 at the rim, 15.6° taper), same 3.5 mm floor, so the cup sits at the same height on the pad. Same Ø91.2 drive hole (0.6 mm radial), same Ø94 weigh pad (rev3 STEP checked: Ø94.0), same Ø97 bore and 1.5 mm seam. Pads, plugs and discs are not modified.

## 1. Puck: two pieces with a 1/4" chamfer
- Chamfer 6.35 x 6.35 mm, 45°, all the way round the bottom edge. Flat bottom Ø77.3 (r 38.65); the chamfer meets the Ø90 wall at z 6.35. 45° kept: it is what a 1/4" chamfer means, it clears the pad's 0.5 mm lip and the 1.5 mm seam, and it ends 4.85 mm below the Ø91.2 upper-disc hole (z 11.2), so nothing else changes.
- Still two pieces, because (a) the cup floor has to sit on a flat plate at z 3.5, and a one-piece puck would need a 53 mm bridge over the well floor if printed rim-down, or a 45° overhang plus a closed cavity if printed floor-down; (b) the sole prints joint-face-down so the chamfer converges upward (no overhang at all); (c) the optional skid screws to a plain flat plate. The split is the same z 3.5 plane as rev2.
- Sole (puck_sole_rev3): flat 3.5 mm plate, Ø84.3 at the joint, lower half of the chamfer, flat Ø77.3 sliding face. The bottom face is one flat, seam-free disc. The seam sits on the chamfer, 3.5 mm above the bottom. It has the 0.5 mm x Ø49.8 floor relief, 4 drains, 3 countersunk J holes, 3 A self-tap holes and 3 pin holes.
- Body (puck_body_rev3): well, upper chamfer, 3 pins, 6 taps, 3 dovetail slots. The rev2 lightening trench is gone (it was a closed void and the wall at the rim was 0.9 mm); the body is now a solid wall at 15 % infill, one shell, no thin webs. The ring key is gone too (it would have broken out of the chamfer); the 3 pins moved to PCD 66.
- Joint: 3 x M3x10 flat head (J) at PCD 66, 0/120/240°, clearance Ø3.4 in the sole, Ø2.9 x 8 tap in the body. Head ends 0.1 mm below the sliding face. Countersink is now Ø6.9 (rev2's Ø6.5 would pinch an ISO 10642 head, dk up to 6.3).
- Drains: centre Ø6 plus 3 x Ø10 at r 15 (264 mm2, rev2 229 mm2). 3-fold, so the skid fits in any of 3 positions. 0.6 mm x 45° chamfer on the rims.

## 2. Optional screw-on bottom (skid)
- puck_skid_rev3: Ø80 x 3.0 mm disc, R3 edge (a quarter round), flat patch Ø74. The flat joint face prints on the bed, rounded face up, no supports. Same 4 drains and 3 countersunk Ø3.4 holes (csk Ø6.9, 1.25 mm neck).
- Screws: 3 x M3x10 flat head (A) at PCD 66, 60/180/300°. The puck always has the three A holes: Ø2.9 self-tap, 0.6 mm lead-in chamfer, through the sole and into the body flange (8 mm blind taps). Unfitted they are small open holes in the flat bottom, harmless. Fitted, the screw tip lands at z 7.1: 7.1 mm of self-tapped thread (3.5 sole + 3.6 body).
- Height: fitted, the whole puck and cup sit 3.0 mm higher. The chamfer rides 3 mm clear of the pad. Dispense tips were 10 mm above the cup rim (z 211.6 vs 201.6), now 7 mm; the arm stays 17 mm above (was 20). No disc, spacer or pad change is needed; the load cell tare just moves by the skid weight. To keep the cup at the old height you would have to shorten the well by 3 mm, which I did not do.
- Lead-in: R3 at r 37-40 vs the chamfer's 45° at r 38.65-45. See renders/puck3_seam_crossing.png.

## 3. TPU grip fingers
- 3 dovetail slots (6 mm neck, 9 mm back, 3 mm deep) cut parallel to the well wall, at 90/210/330°, open at the rim and at the sole. They sit in the gaps between the screws and pins, so every slot stays at least 10 mm from every tap and the drains are untouched.
- The well itself is unchanged, so the puck still holds a cup with no insert. Fingers add a crown 0.8 mm proud of the wall; the cup already has 0.4 mm clearance, so net interference is 0.4 mm and 3 points centre the cup. A finger slides down from the rim and bottoms on the sole; the 3 mm stub above the rim is the handle to pull it out. A 6 mm ramp tops the crown as a lead-in.
- tpu_finger_soft_rev3: hollow arch tunnel under the crown (softer, try first). tpu_finger_firm_rev3: solid, 0.55 mm crown (net 0.15 mm, lighter touch, less give).
- 34 x 9 x 3.8 mm, 0.8 g each, 3 per puck. Print back-down (dovetail face on the bed), TPU 95A, 0.2 mm layers, slow (about 20-25 mm/s).
- Not offered: a full sleeve. The cup has only 0.4 mm clearance, so a sleeve would need the whole well opened up, and the puck would be loose without it.
- Retention is friction in the dovetail (FIT = 0.0, nominal). If a finger rides up when you pull a cup, scale it 101-102 % in X/Y or set FIT = 0.05 in the script.

## Print (PETG 3 walls, 15 % gyroid, 0.2 mm; TPU 95A 10 %)
| Part | Qty (6 pucks) | Size mm | g each | h each | Orientation |
|---|---|---|---|---|---|
| puck_sole_rev3 | 6 | 84.3 x 84.3 x 3.5 | 14 | 0.47 | joint on the bed, flat face up |
| puck_body_rev3 | 6 | 90 x 90 x 34.1 | 43 | 1.22 | rim on the bed |
| puck_skid_rev3 (optional) | 6 | 80 x 80 x 3 | 13 | 0.43 | flat joint face on the bed |
| tpu_finger_soft / firm | 18 | 34 x 9 x 3.8 | 0.8 | 0.16 | back face on the bed |

6 pucks in PETG: 341 g, 10.1 h (rev2: 390 g, 11.4 h). Skids add 76 g and 2.6 h. TPU fingers: about 15 g and 2.9 h for 18. Every part is 90 mm or less on the K1 Max bed. Overhang check (faces steeper than 45°): body 0 mm2, skid 0 mm2; sole only the 3 small pin-hole roofs (Ø4.3, 44 mm2); soft finger the 3.7 mm arch roof. The sole's 0.5 mm floor relief is a bed-side bridge over 0.5 mm of air.

## Screws (nothing ordered; screws stay on hold)
M3x10 90° flat head, no nuts: 3 per puck (J), plus 3 per puck for the skid (A). For 6 pucks: 18 now, 18 more if all get the skid. M3x8 would cut the skid's grip to 5.1 mm, so I kept M3x10.

## Check these
1. Cup size is still from the Norme 9 oz listing, never calipered (base Ø50.8, 3.54" top, 2.76" high). The fingers assume the cup wall is parallel to the well taper.
2. TPU stiffness is an estimate: print one soft and one firm finger and try a cup before printing 18.
3. A printed dovetail can come out 0.1-0.2 mm tight or loose; the first finger tells you.
4. Skid height +3 mm vs the dispense head clearance (7 mm instead of 10 mm to the cup rim).
5. The sole's 0.5 mm relief is the one bridge. It can be dropped if the bridge prints rough.
