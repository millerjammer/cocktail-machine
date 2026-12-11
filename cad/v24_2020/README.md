# v2.4 track quadrants — 2020 frame, four 90° pieces

Solid CAD (CadQuery / Open CASCADE) exported as STEP AP214 and matching STLs.
These four printed pieces are the carriage cam track for the v2.4 lower
frame. They slide into the T-slots of the corner posts of a 400 × 400 × 100 mm
European 2020 frame (t92: two uncut 400 mm rails, two 360 mm rails, four
printed posts, see the cut list) and screw to each other with M3, and to
the frame with M5.

Datum: turntable centre is the origin, +X right, +Y back, +Z up,
**z = 0 is the bottom of the 2020 frame**. The four STEP files are in
this assembly coordinate system — import them all at the origin and they
fit together. In the slicer, put the **flat floor on the bed** (already
the lowest face of each part). Do not scale.

## Frame assumptions

European-standard **2020 T-slot** (B-type, 6 mm slot opening, ~1.8 mm lip,
M5 T-nuts). Outer envelope **400 × 400 × 100 mm**.

## 2020 cut list and hardware (t92, H-ring frame)

European-standard **2020 T-slot** (6 mm slot opening, M5 T-nuts), the
400 mm sticks Jim already owns (BOM: "2020 400 mm x12"; the v2.2 notes
earmark two of them for the stir spine and head rail, which still leaves
ten). Outer envelope still **400 x 400 x 100 mm**, inner clear span still
**360 mm**, every inner face still at +-180 mm, so the printed track,
weigh stations and deck pack are untouched.

| Qty | Piece | Length | Saw cuts |
|---:|---|---:|---:|
| 2 | rail along X at y = +-190 (bottom, z 0-20) | **400 mm, UNCUT** | 0 |
| 2 | rail along Y at x = +-190 (bottom, z 0-20), butted between the X rails | **360 mm** | 1 each (40 mm off one end) |
| 4 | corner post, 20 x 20, z 20-100, on the ends of the 400 mm rails | **80 mm, PRINTED** (`frame_post_printed`) | 0 |
| | **Total** | **4 sticks, 2 saw cuts** | **2** |

The two 400 mm rails run the full 400 mm and fill the four corner squares;
the 360 mm rails are the only cut. The 40 mm offcuts are scrap (or spare
T-nut sliders). There is no top ring: nothing in the track, weigh or deck
pack attaches to one. A top ring is an option (+2 cuts, +4 sticks, +8
brackets, posts shortened to 60 mm: set `TOP_RING = True` in `params.py`).

Hardware (frame only):

| Item | Qty | Notes |
|---|---:|---|
| 2020 90 deg corner bracket, 20 mm legs, 2 holes per leg | 8 | one per post per rail: floor leg on the rail top, wall leg on the post's inner face at z 20-40 (below the track pads at z 45-65) |
| M5 x 8 socket or button cap | 32 | 4 per bracket |
| M5 T-nut (drop-in or slide-in) | 32 | 2 in each rail top slot, 2 in each post slot per bracket |
| `frame_post_printed` (PETG, upright) | 4 | thread-forming M5 4.9 mm bore through each post if you want a top screw later |

Already counted elsewhere and unchanged: track pads 8 x M5x20 + 8 T-nuts
(post slots), weigh bases 16 x M5x10 + 16 T-nuts and deck yoke pads
8 x M5x16 + 8 T-nuts (all in the bottom rails' inner slots).

Alternative (all aluminium): swap the printed posts for 80 mm aluminium
posts (+4 saw cuts, 1 more stick). Check the track tongues first: the
10 x 3 mm hammer in the track corner tabs clips the diagonal web of a
real 2020 slot (CAD: 48 mm3 per post with a 45 deg cavity). The printed post has
a cavity cut to the hammer, so nothing needs filing.

The track ring (outer radius 168 mm, diameter 336 mm) sits **inside** this
span with **12 mm of clearance** at the mid-side of each rail (inner face
at 180 mm from the centre). The four corner arms reach the **vertical
posts** and slide in their inner T-slots.

### Vertical stack (z = 0 at the bottom of the frame)

| z (mm) | What |
|---:|---|
| 0–20 | bottom 2020 rails (ring), weigh ears z 6–18, deck-yoke pads z 6–18 |
| 20–100 | corner posts (printed); bracket wall legs z 20–40 |
| 45–51 | track floor (6 mm), mounted to the verticals at this height |
| 59 | lowest rail top (cup-load) |
| 89 | highest rail top (pickup C/D/A plateau) |
| 99 | inner guide wall top (above the highest axle) |
| 100 | top of the posts. No top rails (optional ring, see above) |
| 105 | recommended future deck top (5 mm above the frame) |
| 99 / 129 | puck top at load / at the high plateau |

The Ø 392 mm rotating deck from v2.3 **does not fit inside** the 360 mm
opening. It should sit **on top of** this 100 mm frame; the pucks rise
through the top opening (same +24 mm stroke above the deck as before).
The cam, wheelbase, lane radii and station heights are unchanged from
the level-puck concept — only the datum shifted so z = 0 is the frame
bottom (add 105 mm to a v2.3 deck-top z to get a frame z).

## How the four pieces split

Stations are every 45°. A split on the cardinal axes would have put a
seam on load, pour, pick C and pick A. The seams are rotated **22.5°**
so they fall mid-way between stations: mid-ramp on three joints, and
mid-plateau (a flat) on the pick C–pick D joint. No seam lands on a
weigh station or a 12° work flat. Each piece is unique because the cam
profile changes with angle.

| File | Machine angles | Stations on this piece | Corner post |
|---|---|---|---|
| `track_NE` | 22.5°–112.5° | pick B, load | +X +Y |
| `track_NW` | 112.5°–202.5° | ice, pour | −X +Y |
| `track_SW` | 202.5°–292.5° | stir, pick C | −X −Y |
| `track_SE` | 292.5°–22.5° | pick D, pick A | +X −Y |

Each floor is engraved (0.8 mm) with the quadrant name, the two station
names, and an **N** chevron pointing +Y (back).

## Joints and frame mounts

**Quadrant-to-quadrant:** three box-joint fingers per seam (at r = 104,
134 and 162 mm, in the floor and in the gap between the inner and outer
lane pairs — not on a running surface). The rails themselves butt with a
**0.2 mm** designed gap and a matching height (same cam equation on both
sides). Each finger takes an **M3 × 16 mm socket-head cap screw** into a
**captive M3 hex nut** dropped into a slot that is open at the top of a
12 mm boss (no heat-set insert, no unsupported ceiling). Male fingers are
on the clockwise edge of each piece; assemble in-plane, NE → NW → SW → SE.

**Frame mounts:** each quadrant has an L-shaped arm to its corner
vertical, with two pads (one on each inner face of the post). A 5.8 mm
T-tongue (neck through the 6 mm opening, 10 mm hammer behind the 1.8 mm
lip) slides **down the vertical slot from the top of the post** (open; before
any optional top ring goes on). An **M5 vertical slot** (±5 mm) in each pad, with a
teardrop top, lets you level the ring; tighten into a **drop-in or
slide-in M5 T-nut** in the same slot, above or below the tongue.

Suggested assembly: slide the T-nuts into the rails (weigh 16, deck 8 in
the inner slots, 2 per bracket in each top slot) while the ends are still
free; lay the two 400 mm rails, butt the two 360 mm rails between them,
stand the four posts on the 400 mm rail ends and screw the eight brackets
on; assemble the four track pieces on the bench (M3); lower the ring so
the eight tongues slide down the open posts; level with the M5 slots.
(With the optional top ring the posts are closed, so the tongues go in
before the top rails.)

## Part list

| File (step/ and stl/) | Qty | Size (mm) | Infill | Notes |
|---|---:|---|---:|---|
| `track_NE` | 1 | 264×167×54 | 30% | Print floor down. Stations: pick B + load. Male fingers at 22.5°. |
| `track_NW` | 1 | 167×264×54 | 30% | Print floor down. Stations: ice + pour. |
| `track_SW` | 1 | 264×167×54 | 30% | Print floor down. Stations: stir + pick C. |
| `track_SE` | 1 | 167×264×54 | 30% | Print floor down. Stations: pick D + pick A. |

Recommended: **PETG**, 0.2 mm layers, 4 walls, 5 top/bottom skins, 30%
infill. No supports. Let the bed cool before prying.

## Fastener BOM (this drop)

| Item | Qty | Where |
|---|---:|---|
| **M3 × 16 mm** socket-head cap | 12 | 3 per seam × 4 seams, through the box-joint fingers |
| **M3 hex nut** (5.5 mm AF, standard) | 12 | Captive in the top-open slots, female side of each finger |
| **M5 × 20 mm** socket-head or button cap | 8 | 2 per quadrant, through the pad and lip into a T-nut |
| **M5 T-nut** (EU 2020, 6 mm drop-in or slide-in) | 8 | Inner slot of each vertical, two per post |

Frame hardware is in the cut list above: 8 × 2020 90° corner brackets,
32 × M5 × 8 and 32 × M5 T-nuts (was 16 brackets, 48 + 48).

## Weigh-pad windows

These are the quadrants as first uploaded to Drive (28 Nov 2026) and as
printed. Each station has a 70.4 × 54 mm beam window through all four
rails, plus a short 23.4 mm per-lane opening. Do not reprint the track
to get a different window: the weigh frames were redone to fill this
cut, leaving a 1.5 mm isolation gap at each rail end so a 16 mm wheel
rolls across with no step.

A later comb-end track (interlocking fingers) is archived in
`cad/v24_2020/archive_comb/` if you reprint the track later.

Close-ups of the pads in these printed windows are in the weigh-stations
zip: `renders/weigh_pads_top.png` and `renders/weigh_pads_section.png`.


## Overhang check

Automated: tessellated each part as it sits floor-down and summed
triangles whose normal points more than 45° past vertical, ignoring
the bed face.

| Part | Overhang area (mm²) | Result |
|---|---:|---|
| `track_NE` | 154.1 | REVIEW |
| `track_NW` | 152.7 | REVIEW |
| `track_SW` | 147.2 | REVIEW |
| `track_SE` | 151.8 | REVIEW |

REVIEW areas are usually short nut-slot or boolean residual faces,
not a long ceiling. Preview in Orca / PrusaSlicer before a full set.

## Frame checks and renders (t92)

`python frame_check.py` (about 1.5 min) asserts every solid is valid and then
measures overlap volumes: frame vs frame, frame vs the four printed track
quadrants, and frame vs all eight weigh stations (frame, base, load cell,
spacers). All are **0.00 mm³**, and the inner faces sit at ±180 mm. (The old
2020 profile polygon was self-overlapping and invalid, so booleans against it
returned 0 silently; the profile is fixed and a probe box confirms the checks
now see the solids.) The deck pack's `verify.py` also runs against this frame
step: 0.00 mm³ for the fixed pack, the rotating group swept 0–45° and the M5
heads.

Renders: `renders/frame_dimensioned.png`, `frame_iso.png`, `frame_top.png`,
`frame_corner_detail.png` (outside), `frame_corner_inside.png`. Steps:
`step/frame_2020_assembly.step`, `step/frame_post_printed.step`;
`stl/frame_post_printed.stl` (print 4, upright).

## Things to verify

1. **Your 2020 is European 6 mm slot**, not the 8 mm 20-series 80/20
   (American) profile. The tongue is 5.8 mm for a 6 mm opening.
2. **Rail lengths.** The two Y rails must be 360 mm (cut square, within
   about 0.3 mm, they set the 360 mm inner span). The two X rails are the
   uncut sticks, so a stick that is really 399 or 401 mm only moves the
   outer face, never the inner faces the weigh bases and track land on.
3. **First-article seam:** print NE and SE, join them at 22.5°, and
   feel the four rail tops with a fingertip or a feeler. They should
   be flush; the designed gap is 0.2 mm.
4. **T-slot slide:** the tongue is a full T (neck + hammer). It must
   be introduced from the **open top of the post** (it is open now: there
   is no top ring unless you add one). If you want to drop the ring into an already-closed cube,
   say so and I will switch to a neck-only tongue (alignment only,
   T-nut does the clamping).
5. Weigh-frames, the rotating deck (on top of this frame), the hub /
   lazy-susan / motor, pucks, cup dispenser and pump towers are next,
   not in this zip.

Source: `cad/v24_2020/*.py` (CadQuery 2.8).
