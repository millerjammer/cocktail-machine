# Cup puck rev5 (Dec 9, 2026) - two-piece cup holder: upper RING + lower ROUNDED BASE, 3 x M3 cap screws from the BOTTOM

Jim: "Let's do a 2 piece cup holder. Make the upper a ring and the lower part of the cup holder the rounded part. Put alcoves amount the edge to hide the heads of 3mm cap screws installed from the bottom."

rev4 (one-piece chamfered puck + optional curved bottom) is kept as a backup in backup_rev4/ in the zip.

## Parts (STEP in step/, print orientation)
| part | qty | size (mm) | material | each | orientation |
|---|---|---|---|---|---|
| puck_ring_rev5 | 6 | 90 x 90 x 32.0 | PETG | 43.0 g, 1.23 h | joint face on the bed, rim up |
| puck_base_rounded_rev5 | 6 | 90 x 90 x 3.5 | PETG | 16.6 g, 0.54 h | joint / cup-floor face on the bed, curved bottom up |
| tpu_finger_soft_rev5 or tpu_finger_firm_rev5 | 18 | 34 x 9 x 3.8 | TPU 95A | 0.8 g, 0.16 h | back face on the bed (same finger as rev3/rev4) |
| M3x6 low-head socket cap, DIN 7984 | 18 | - | steel | - | installed from the bottom |

6 pucks (ring + base): about 358 g, 10.6 h. 18 fingers: about 14 g, 2.9 h. Assembled: step/puck_assembled_rev5.step, step/puck_assembled_with_screws_rev5.step.

## Geometry (puck frame: z = 0 = pad top = sliding surface)
- Overall height 35.5, cup floor z 3.5: unchanged from rev4 without its add-on. No +5.8 mm, no separate add-on.
- Split plane = cup-floor plane z 3.5.
- Upper ring: dia 90 outer wall, cup-well walls, 3 TPU dovetail finger slots (90/210/330 deg), 3 blind dia 2.9 self-tap holes from the joint face.
- Rounded base: rev2 curved sole (flat centre patch dia 70, gentle R66 blend, R2 edge; rim meets the dia 90 wall at z 2.5), well floor with 0.5 mm x dia 49.8 relief, 4 drains (centre dia 6 + 3 x dia 10 at r 15, 30/150/270 deg), 3 screw alcoves.

## Screws
- 3 x M3x6 LOW-HEAD socket cap screws, DIN 7984 (head dia 5.5 x 2.0), per puck. 18 for 6 pucks.
- Installed from the bottom. Head sits in an alcove dia 6.2; head bottom is 0.6 mm above the sliding surface (z 0.6), seat at z 2.6. Shoulder of base above the seat: 0.9 mm.
- Shank up through dia 3.4 clearance in the base into the blind dia 2.9 self-tap in the ring. Tip at z 8.6: 5.1 mm engaged, tap depth 5.5 (0.4 mm to the tap roof).
- Positions: r 31.5 (PCD 63), angles 0/120/240 deg. Drains at 30/150/270, fingers at 90/210/330.
- Clearances: screw to finger-slot cutter 8.6 mm; alcove to drain 11.9 mm; tap to cup well 2.7 mm (well radius 27.3 at the tap top vs tap inner edge r 30.05); alcove outer edge r 34.6, inside the dia 70 flat patch, so the alcove opening is on the flat surface, not on the curve.
- Pad seam: pad dia 94 (r 47), lower-disc bore r 48.5. Puck edge r 45. Alcove openings are at r 28.4-34.6 on the flat patch, far inside the seam, so they cannot catch it.
- Why low-head: the base is only 3.5 mm thick (split at the floor so it can print joint-down). A standard ISO 4762 M3 head is 3.0 mm tall; with a 0.6 recess it would need 3.6 mm plus a shoulder. The DIN 7984 head is 2.0 mm, which fits: 0.6 recess + 2.0 head + 0.9 shoulder = 3.5.

## Printing, no supports
- Base: joint/floor face down, curve up. No downward curve. The 0.5 mm x dia 49.8 floor relief is a shallow bed-side bridge (as in rev2). Exported STEP overhang scan: 0 mm2 steeper than 45.5 deg.
- Ring: joint face down, rim up. Only the 3 blind tap roofs (dia 2.9, 19.8 mm2). Exported STEP: 0 mm2 steeper than 45.5 deg.
- Splitting above the floor would put a cup-well ceiling in the base when printed curve-up, or put the shallow curve on the bed when printed bottom-down. Splitting at the floor avoids both.

## Top deck engagement
- Upper-disc plate is z 11.2 to 15.2 in the puck frame: 4.0 mm of straight dia 90 wall, all on the ring.
- Radial gap 0.6 mm (disc hole dia 91.2 vs puck dia 90).
- The upper-disc station is a U-slot opening outward, so the deck wall wraps about 216 deg of the puck, not the full circle.

## Renders (renders/)
puck5_iso_exploded.png, puck5_section_screw_finger.png, puck5_bottom.png, puck5_deck_section.png, puck5_closeup_iso.png.

Rebuild: DISPLAY=:7 /workspace/cqenv/bin/python puck_rev5.py
