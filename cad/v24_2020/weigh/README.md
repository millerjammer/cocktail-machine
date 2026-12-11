# v2.4 weigh stations

Eight isolated weigh stations for the 2020-frame cam track. Each station
is one load cell under a four-pad frame. The pads drop through the
windows already cut in the track quadrants and sit flush with the rails.
The cells are fixed to the bottom 2020, not to the track, so a drink on
the pads is the only load the cell should see.

Print these after you have the four track quadrants. Carriages, pucks,
wheels and the rotating deck are next, not in this zip.

## The load cell

Jim's listing is
[ShangHJ 4 Sets … Kit (1 kg), ASIN B09VYTQK9G](https://www.amazon.com/dp/B09VYTQK9G),
model S18X4. The pack is **4 × 1 kg bars + 4 × HX711**. You need **two
packs** for the eight stations.

**Measured by Jim (t99u/t100u photos, 5 Dec 2026).** The earlier
80 × 12.7 × 12.7 mm YZC-133 / TAL220 assumption (15–40–15, M5 on the fixed
end) is dropped.

| | Used in the CAD | Source |
|---|---|---|
| Capacity | **1 kg** (the default option; the same listing also sells 5 / 10 / 20 kg) | Read the stamping on the bar |
| Body | **75 × 12.7 × 12.7 mm** | Photo against a cm ruler: ~75 mm long, ~12.5 mm tall (12.7 used) |
| Holes | **4 × M4 threaded through-holes**, 2 at each end | Jim |
| Hole pitch | **10 mm** between the two holes at an end | Jim, confirmed on the ruler photo |
| Inner pair | **44 mm** between the two inner-most holes (64 mm outer to outer) | Jim, confirmed on the photo |
| Hole positions | 5.5, 15.5 | 59.5, 69.5 mm from the loaded tip, i.e. ±22 and ±32 mm from the centre | Derived from the 75 mm length |
| Cable | 4-core, leaves one end of the bar (modelled at the fixed end, toward the 2020) | Photo: it leaves one end. The hole pattern is symmetric, so which end is "loaded" is a choice. |
| Wiring | Red E+, black E−, green A+, white A− | |
| HX711 | One included per cell | |

The printed holes are plain **round Ø4.5 mm** clearance holes (the old
±1.2 mm slots are gone). That leaves ±0.25 mm of play on each hole, so print
**one** station first and check that the screws start by hand.

**Capacity.** A 9 oz drink + cup + puck is roughly 400–600 g, so 1 kg is
enough in normal use. Safe overload on this family is typically only
**120 % (1.2 kg)** and ultimate 150 %. A hand on a parked puck can exceed
that, which is why each station has an adjustable overload stop. If your
bars are the 5 kg option of the same listing, the body is the same and
these parts still fit; you just have more headroom.

## How it goes together

All eight stations use the same idea. The only differences are the stem
height of the weigh frame (the rail top changes with the cam) and whether
the base is the SIDE or the CORNER version (the arm to the 2020 is
square-on at load / pour / C / A, and at 45° at ice / stir / D / B).

**Load path**, top to bottom:

1. The four 625ZZ wheels of a parked puck sit on the four pads.
2. The pads and their stems are one printed **weigh frame** per station,
   so the four pads are coplanar by construction.
3. The frame bolts to the **loaded end** of the cell (two M4×16 from above),
   through a 4 mm spacer so the bar can flex and the white silicone is not
   pinched.
4. The **cable end** is the fixed end. It bolts (two M4×16 from below)
   through a 4 mm spacer to the printed **base**. All four screws thread
   into the cell's own M4 holes, 10.0 mm of thread (2.5 D), and the tips stay
   inside the bar.
5. The base's ear bolts to the **inner T-slot of the bottom 2020** with
   two M5 screws and T-nuts (unchanged). The track itself is not a load path.

The overload stop is the base's **anvil**, 0.5 mm below the frame plate.
The old M3 "stop screw" hole in the plate was 16.5 mm from the anvil and
never touched it, and it would now overlap the closer M4 holes, so it and
its M3 screws and jam nuts are removed.

A common bridge with per-station pad inserts was the other option. A
**single named frame per station** (plate + four stems as one part) is
cleaner: fewer joints, the pads cannot go out of plane, and the only
flush adjustment is a shim under the M4 spacer that raises all four pads
together.

Pad tops (frame z, rail top):

| Station | File | Rail / pad z | Stem (above the plate) | Base |
|---|---|---:|---:|---|
| load | `weigh_frame_load` | 59 mm | 22.3 mm | `weigh_base_side` |
| ice | `weigh_frame_ice` | 77 mm | 40.3 mm | `weigh_base_corner` |
| pour | `weigh_frame_pour` | 87 mm | 50.3 mm | `weigh_base_side` |
| stir | `weigh_frame_stir` | 79 mm | 42.3 mm | `weigh_base_corner` |
| pickC | `weigh_frame_pickC` | 89 mm | 52.3 mm | `weigh_base_side` |
| pickD | `weigh_frame_pickD` | 89 mm | 52.3 mm | `weigh_base_corner` |
| pickA | `weigh_frame_pickA` | 89 mm | 52.3 mm | `weigh_base_side` |
| pickB | `weigh_frame_pickB` | 75 mm | 38.3 mm | `weigh_base_corner` |

The plate underside is at z = 31.7 mm, well under the track floor
(z = 45). Stems go up through the **printed** track windows — the
original 70.4 × 54 mm beam cut, which is what was printed. The comb-end
track variant was dropped so you do not have to reprint the quadrants;
it is kept in `cad/v24_2020/archive_comb/` if you reprint later.

## Pads that fill the printed window

Each lane gets one long pad that fills the whole window minus a
**1.5 mm** isolation gap at each rail end (measured gap **1.8 mm**).
Pads are the full **7 mm** rail width. Because they are about **69 mm**
long they run onto the ramps, so the top follows the cam exactly —
there is no height step at either end. A 0.3 mm chamfer on each end
avoids a catch. A 16 mm 625ZZ wheel crosses a 1.8 mm gap with a drop of
about 0.05 mm.

Verified on all 8 stations × 4 lanes: unsupported span 1.8 mm, vertical
step 0.0 mm, track ∩ frame volume 0, sideways isolation clear. See
`renders/weigh_pads_top.png` and `weigh_pads_section.png`.

**Mass.** The longer pads make the frame heavier: about 93 g at load
and 150–181 g at the high stations (PETG, estimate). A drink + cup +
puck is roughly 400–600 g, so the 1 kg cell still has margin. The
overload stop is unchanged. The 5 kg version of the same bar would
give you more headroom if you prefer.

## Part list (printed)

Print **PETG**, 0.2 mm layers, 4 walls, 5 top/bottom skins, 30 % infill.
No supports. The two Ø8.4 counterbores on the underside of each base are
short 3 mm bridges on the bed face — PETG will span them; preview one
base in your slicer. Every part is already sitting on its bed face in the STL
and the STEP. Do not scale. Bed is the K1 Max, 290 mm limit; the tallest
frame is about 70 × 60 × 57 mm.

| File (`step/` and `stl/`) | Qty | Bed face | Notes |
|---|---:|---|---|
| `weigh_base_side` | 4 | shelf underside | load, pour, pickC, pickA |
| `weigh_base_corner` | 4 | shelf underside | ice, stir, pickD, pickB |
| `weigh_frame_<station>` | 1 each (8) | plate underside, stems up | Named on the file. Pad tops are the top of the print — a light sanding helps. |
| `spacer_4mm` | 16 | flat | Two per station (fixed end and loaded end, the same part). Two Ø4.5 holes 10 mm apart. Or use bought 4 mm nylon spacers. |
| `shim_0.2` / `shim_0.4` / `shim_1.0` | as needed | flat | Slip under the M4 spacer to raise the pads. A 0.2 mm print is at the edge of what PETG will do reliably; brass shim stock is better for the last 0.2 mm. |
| `hx711_clip` | 8 | tray floor | T-tongue slides into a 2020 side slot from the end of the rail. |

`load_cell_75mm.step` is a reference model of the measured bar, not a
printed part. Full assemblies:

- `station_<name>_assembly.step` — one station in world coordinates
- `frame_track_weigh_assembly.step` — 2020 frame, four track quadrants,
  and all eight stations

## Hardware

| Item | Qty | Where |
|---|---:|---|
| ShangHJ 1 kg bar + HX711 | 8 (2 × 4-packs) | One cell and one amplifier per station |
| **M4 × 16** button head | **32** | 4 per station: 2 from below through the base and spacer into the cell (fixed end), 2 from above through the frame plate and spacer into the cell (loaded end). All thread into the cell's M4 holes, 10.0 mm engaged. |
| **M5 × 10** button cap | **16** | 2 per base ear, into 2020 T-nuts (unchanged) |
| **M5 T-nut** (EU 2020, 6 mm drop-in or slide-in) | **16** | Inner slot of the bottom rails (unchanged) |

Removed in t100: 16 × M5 × 16 (the fixed-end screws are M4 now), 8 × M3 × 16
stop screws and 16 M3 jam nuts (the stop is the printed anvil).

Button heads (Ø7.6 × 2.2) are specified so they fit the Ø8.4 × 3 mm
pockets. The pockets are round, with a 1.6 mm web between the two at an end.
Do not use screws longer than 16 mm: at 16 mm the tips stop 2.7 mm short of
the far face of the bar. A 20 mm screw would jack the bar.

This is on top of the earlier track and frame hardware (M3 × 16 for the
quadrant joints, M5 × 20 for the track tongues, the 8 corner brackets of the t92 frame, etc.).

## Wiring

Each cell goes to its own HX711, as in the pack:

- Red → E+
- Black → E−
- Green → A+
- White → A−

The stock cable is about 180 mm, short of a single electronics bay, so
plan on a 4-wire extension along the bottom 2020 (route with the printed
clips or zip-ties, service loop at the cell, keep it away from the
stepper leads).

On the Pi side, the straightforward layout is **one shared SCK to all
eight HX711s and a unique DT per cell** (8 data pins). Alternatives: a
74HC4067 (or similar) mux on DT, or two banks of four. The HX711 is not
I2C. Power the modules at 3.3 V if they talk directly to Pi GPIO, or at
5 V with a level shifter on DT and SCK. VCC range is 2.6–5.5 V.

## Assembly, flush and calibration

See `renders/weigh_assembly_steps.png` for the numbered sheet, and
`weigh_exploded.png` / `weigh_section.png` for the stack.

Short version:

1. T-nuts in the inner slot of the bottom 2020, base ear against the
   inner face, two M5 × 10. SIDE bases at load, pour, C, A; CORNER
   bases at ice, stir, D, B. Introduce the T-nuts from the end of the
   rail before the last corner bracket goes on, or use drop-in nuts.
2. Spacer, cell (cable end toward the 2020), two M4 × 16 from below.
   Do not pinch the white silicone.
3. Spacer, named weigh frame lowered through the windows, two M4 × 16
   from above.
4. Check the **0.5 mm** gap between the plate underside and the anvil (a
   feeler or two business cards). It is built in; a shim under the loaded
   spacer raises the plate and opens it by the shim thickness.
5. Straight-edge across each pad and the neighbouring rail. Step within
   **0.2 mm**. Shim under the M4 spacer to raise all four pads together.
   Keep the 1.5 mm isolation gap clear — if a pad rubs the track, the
   reading will be short and noisy.
6. Wire to the HX711. Tare with the empty frame (and later the empty
   puck) on the pads. Calibrate with a known mass, ideally 200 g or
   500 g, sitting on the pads. At load, confirm a cup drop still reads
   at least 2 g above tare.

## Things to verify before you print the set

1. **Which end of the bar is the cable end.** The pattern is symmetric, so
   the model puts the cable at the end that bolts to the base. If your
   bar's F-arrow is at the cable end, flip it (the holes still fit) and tell
   me if the cable needs more room.
1b. **The 75 mm length** and 10 / 44 mm pattern are from the photo and
   Jim's numbers; a caliper on the real bar is still worth a minute.
2. **Capacity stamped on the bar** (1 / 5 / 10 / 20 kg). The parts fit
   all of those; the stop and the firmware full-scale change if you
   have 5 kg or more.
3. You have **eight cells** (two of the 4-packs).
4. **European 2020 with a 6 mm slot**, same as the track.
5. First article: fit **load** (SIDE base + `weigh_frame_load`) and
   check flush, the 1.8 mm end gaps, and that a firm press on the pads hits
   the stop before anything feels like it is bending the bar. Then print
   the rest.
6. Check results (t100): `python weigh_check.py` builds all eight
   stations with their four screws and finds 0.00 mm³ of overlap between
   base, frame, spacers, cell and screws, and against the four track
   quadrants and the H-ring 2020 frame; engagement 10.0 mm (2.5 D) in the
   cell, tips 2.7 mm inside the bar. `export_all.py` reports 0 mm² of
   non-hole overhang on every printed part. The deck `verify.py` also
   checks the weigh stations against the deck.

Source: `cad/v24_2020/weigh/*.py` (CadQuery 2.8). The four track
quadrants and the 2020 frame are in `cad/v24_2020/`.
