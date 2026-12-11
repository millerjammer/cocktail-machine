# Electronics box rev8 (inside mounting, per Jim t249u: "Skip the tabs and make a provision for mounting on the inside")

Rev7 is backed up in /workspace/ebox-rev7-final-backup/. The earlier mid-side-tab draft is in /workspace/ebox-rev8-tabs-draft/.

## Changes from rev7
- All outside tabs removed. The lower is back to 276.0 x 120.0 x 28.0 mm, which fits the K1 Max bed flat, with no diagonal rotation.
- Inside mounts: 3 raised pads on the lower's floor, dia 18 mm, 4 mm tall (pad top at local z 8). Each has a round 5.5 mm M5 clearance hole.
  - Positions: local x -100 / 0 / +100, local y 210, which is the box mid-depth, machine y 440.
  - Hardware per point: M5x16 button head + M5 washer into a drop-in T-nut in the support 2020's top slot.
- Support 2020 (your part): slot centreline at machine y 440, so it spans y 430-450, z 60-80.
  - The 1" floor holes occupy machine y 399.3-424.7, so the 2020 clears them by 5.3 mm. No shift needed.
- Cross rib (local y 214): gapped 24 mm wide around each of the 3 pads, leaving 2.5 mm clear of each pad edge.
- Unchanged: U notches, zip-tie slots (24), joint pillars and M4 counterbores, upper, lid (frozen, volume matches the printed rev4 lid), hinge, latches, PSU cover.

## Access (lid open, upper installed)
- The upper's top is closed, so the screws are reached through the open lid.
- An L hex key (3 mm, for an M5 button head) with its long arm running out toward the lid clears the upper, the PSU shelf, the converters and the lower at all 3 points.
- A straight driver from above is blocked by the top plate.
- Nearest features: cross rib 2.5 mm from the pad edge (gap), 1" holes >= 8.0 mm, zip-tie slots >= 13.5 mm, side pillars 14 mm.

## Joint screws and assembly order
- The 3 back M4 joint counterbores (machine y 392) are clear of the 2020.
- The 2 side M4 joint counterbores (local y 200, machine y 450) sit over the support 2020.
- Order:
  1. Screw the upper to the lower with the 5 M4x35 from below.
  2. Put drop-in T-nuts in the support's top slot and set the box on it.
  3. With the lid open, drive the 3 M5x16 from inside.

## Clearances (machine, modelled bottle solids ignored)
- Lower: pump motors 27.1, pump wall 62.0, uprights 71.0.
- Upper: pump motors 8.0.
- Lid sweep: minimum machine gap 85.0 mm (closed).

## Print (PETG, 3 walls, 15% gyroid, 0.2 mm)
- Lower: 117 g, 3.2 h, floor down, no supports.
- Upper: 417 g, 11.1 h.
- New parts: 534 g, 14.3 h.
- Whole box without the lid: 621 g, 16.8 h.

## Files
- step/ebox_lower_rev8.step, step/ebox_upper_rev8.step, step/support_2020x300_ref_rev8.step, step/ebox_rev8_assembly_on_frame.step
- renders/ebox_rev8_exploded.png, renders/ebox_rev8_inside_mount_closeup.png
- ebox_rev8_print_estimates.csv, run_rev8.log
