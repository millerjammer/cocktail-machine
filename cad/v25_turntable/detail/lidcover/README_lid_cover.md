# Temporary cover for the electronics box lid (Jim, t322u)

A cap that slips over the front of the Rev8 electronics box and covers the lid. It is one printed piece.

## Size
- Outside: 280.0 (x) x 221.5 (z) x 59.6 deep.
- Walls and top are 1.6 mm (4 lines of a 0.4 nozzle).
- Clear inside depth is 50 mm, measured from the lid's outer face (y 150) to the inside of the top (y 100).
- It fits the K1 Max bed (280 x 221.5), so no split is needed.

## How it locates
- A skirt laps 8 mm back over the outside of the box on all four sides: sides x ±138, top z 218.5, bottom z 1.
- The skirt's inside is 0.4 mm clear of the box on each side.
- There are no screws. The lid has no convenient front holes, so the cover slips on and lifts off.
- The two latch levers stick out to y 142. They sit inside the cover with 42 mm to spare in front and at least 2.9 mm around them.

## Cable notches
- 4 U notches on the hinge (bottom) side, each 25 mm wide and 32 mm tall, with an R12.5 rounded top.
- They are open at the skirt edge.
- Centres are at local x -100.5, -33.5, 33.5 and 100.5, spaced evenly at a 67 mm pitch.

## Hinges
- The hinge knuckles sit flush with the lid face and don't stick out in front.
- The hinges are not reused, and the cover needs no cutouts for them.

## Printing
- Print upside down with the top face on the bed. No supports are needed; a check found 0 mm2 of overhang.
- Because the part is inverted, the notches open upward, and their rounded tops are floors, not bridges.
- Estimate with no slicer available, using the same estimator as the box (PETG, 3 walls, 15% infill, 0.2 mm layers): 178 cm3, about 226 g, about 6.0 h.
- A thinner or faster profile would cut the time.

## Files
- ebox_lid_cover.step and ebox_lid_cover.stl: print orientation.
- ebox_lid_cover_as_installed.step: in the box's local frame.
- ebox_lid_cover_on_box.step: assembly with the lower, upper, lid and latches.
- ebox_lid_cover_on_box.png and ebox_lid_cover_views.png: renders.
- ebox_lid_cover.py and render_lid_cover.py: scripts.

## Rev2 (Jim, t326u: "on the lid the top should be solid no slots, keep the u channels only on the side")
- Rev1 is backed up in rev1_backup/.
- In rev1 the notch cutters ran through the full depth, including the top plate. That left 4 slots in the top, each 25 mm wide, running 32 mm in from the hinge edge. The rounded tops were only in the top plate.
- Rev2 cuts the 4 U notches only through the hinge-side (bottom) wall.
  - Each is 25 mm wide and 32 mm long from the skirt edge, with an R12.5 rounded end.
  - The rounded ends stop 26 mm short of the inside of the top.
- The top plate is now fully solid: 62,020 mm2, with nothing missing. The other three walls are uncut.
- Estimate: about 238 g, about 6.3 h.
