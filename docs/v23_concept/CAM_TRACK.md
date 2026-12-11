# v2.3 concept — Cam-track pucks under the deck

The rotating deck no longer *carries* the pucks in Z. It only **pushes** them around. Each puck rolls on a **fixed circular cam track** under the deck, so its height is set by where it is around the ring: lowest at cup-load, highest at unload. Load cells sit in isolated “weigh flats” in the track. LEDs stay on the frame. No slip ring, and the 30 mm lead-screw lift at Glass/load is no longer needed.

A later refinement — four corner wheels on two phase-shifted tracks, so the puck stays level without relying on the sleeve — is in [LEVEL_PUCK.md](LEVEL_PUCK.md).

Same cup and planform as the dispenser note: Dart / Solo Ultra Clear TP9D, 90 mm puck, \(R_g = 134\) mm, deck Ø 392 mm, 500 × 490 mm frame.

## The idea

A printed, segmented cam ring is bolted to the frame under the deck. Its top face is a 20 mm-wide rail whose height varies with angle. Each of the 8 pucks has a pair of bearings that roll on that rail, plus a side roller against an inner guide, and lives in a vertical sleeve in the deck. The existing NEMA17 + GT2 ring turns the deck; the sleeve walls push the pucks in θ while leaving them free in Z. The puck stays plumb because the sleeve is a short bushing — the rollers are *not* a long fore-aft wheelbase, which would tilt the drink on the ramps.

At Glass/load the track is at its valley, so the puck sits just below the deck. A **fixed** funnel (part of the dispenser throat, not a feature that rotates with every pocket) guides the falling cup through the sleeve into the tapered cradle. At unload the track has risen 30 mm and the puck stands 24 mm above the deck, presenting the whole cup like a little pedestal.

## Z table

Datum: **z = 0 is the top surface of the rotating deck.** Puck body is 28 mm tall (22 mm well + 6 mm chassis). 625ZZ wheels (16 mm OD) sit in a 2 mm fork, so:

\[
z_\text{track} = z_\text{puck top} - 38\ \text{mm},\quad
z_\text{cradle} = z_\text{puck top} - 22\ \text{mm},\quad
z_\text{cup rim} = z_\text{cradle} + 96.8\ \text{mm}.
\]

Stations in **process order** (the cup’s journey). Machine angle is the v2.2/v2.3 convention: position 0 = front (−Y), CCW from above.

| Station | Process | Machine | \(z\) puck top | \(z\) cradle | \(z\) track | \(z\) cup rim | Role |
|---|---|---|---|---|---|---|---|
| **Glass / load** | 0° | 90° (right) | **−6** | −28 | −44 | +68.8 | **Lowest.** Puck is 4 mm into the sleeve; cup drops ~15 mm through the fixed funnel. |
| Ice | 45° | 135° | +12 | −10 | −26 | +86.8 | Rise toward the chute, less ice bounce. |
| Pour | 90° | 180° (back) | +22 | 0 | −16 | +96.8 | Rim near the nozzle, less splash. |
| Stir | 135° | 225° | +14 | −8 | −24 | +88.8 | Slightly *lower* than pour so the existing spoon stroke reaches well in. |
| Pickup C | 180° | 270° (left) | **+24** | +2 | −14 | +98.8 | High plateau starts. Whole cup is above the deck. |
| Pickup D | 225° | 315° | **+24** | +2 | −14 | +98.8 | Plateau. |
| Pickup A | 270° | 0° (front) | **+24** | +2 | −14 | +98.8 | Plateau, main guest grab. |
| Pickup B | 315° | 45° | +10 | −12 | −28 | +84.8 | Descent, last-chance grab. Then back to load. |

**Total stroke: 30 mm** (−6 to +24 at the puck top).

### Why not all four pickups at the top

A 45° sector at \(R = 134\) mm is 105 mm of arc. With a 12° weigh-flat at each make station, 33° (77 mm) is left for the ramp. At a **15°** slope that allows only ~21 mm of ΔZ; at the 20° cap, ~28 mm. The 30 mm climb from load to the first unload is therefore spread over Ice → Pour → Stir → Pickup C (four easy ramps, steepest is **load → ice at 13.1°**). The drop from the plateau back to load is spread over **two** sectors (A → B → load), so B is a mid-height step, not a fourth high pedestal. C, D and A form one continuous high ledge (~135°), which is nicer to grab from than four isolated peaks.

### Flats and ramp angles (all ≤ 15°)

- Weigh / work flats: **12°** of arc (28 mm) at Load, Ice, Pour, Stir, and B — just enough for a 16 mm wheel to sit fully on a 20 mm isolated weigh segment with 1.2 mm isolation gaps and a few millimetres of approach rail.
- Unload plateau: continuous from 6° before Pickup C through 6° after Pickup A.
- Ramps use the remaining 33° (77 mm) of each make-sector:

| Sector | Δz (puck top) | Slope |
|---|---|---|
| Load → Ice | +18 mm | **13.1°** (steepest climb) |
| Ice → Pour | +10 mm | 7.4° |
| Pour → Stir | −8 mm | 5.9° |
| Stir → Pickup C | +10 mm | 7.4° |
| C → D → A | 0 | plateau |
| A → B | −14 mm | 10.3° (with the plateau ending 6° after A) |
| B → Load | −16 mm | 11.7° (steepest descent) |

13° of tilt is mild for a cocktail on the move, and the sleeve keeps the puck itself vertical — the *wheels* climb, the *cup* does not lean. Centrifugal acceleration at a 0.5 s index is under 0.05 g and can be ignored.

## Puck

- **Cradle:** the same 90 mm, 22 mm tapered well as the dispenser note, drain holes in the floor, a small outboard drip lip.
- **Chassis:** 6 mm under the floor, 28 mm overall height excluding wheels.
- **Z guidance:** the 90 mm body slides in a **93.5 mm ID sleeve** in the deck (~1.75 mm diametral clearance) with a 3 mm top chamfer. A 12 mm skirt under the deck gives ~16 mm of bushing length so the 0.23 W side load on a 13° ramp does not cock the puck. Ribbed PETG, or a pair of thin PTFE/POM pads if it scuffs.
- **Drive:** the sleeve walls push the puck in θ. No dog, no pin.
- **Wheels:** two **625ZZ** (5 × 16 × 5 mm) on a single *tangential* axle, placed under the chassis on a radial line — both see the same cam height. One **623ZZ** (3 × 10 × 4 mm) with a vertical axle rides the inner guide face and holds \(R_g = 134\) mm. The axle is under the well, not through the drink.
- **Anti-rotate:** the sleeve is a slightly lozenge / flattened circle, or two short ribs, so the drip lip stays outboard.
- **Removable:** raise the deck off the hub (same as v2.2) and lift each puck off the track for a sink wash.

Do **not** put three wheels at 120° around the puck. At a 35 mm radius they would sit 15° apart in machine angle and would be on three different parts of the cam.

## Track, weigh flats, LEDs

The cam is **eight printed PETG segments**, joints sitting in the *middle of ramps*, never on a weigh flat. A 20 mm-wide flat-top rail, inner vertical guide at r ≈ 122 mm, optional outer lip. Bolt bosses to a 2020 ring or to the machine deck.

**Weighing, recommended: a load-cell “weigh flat” at all 8 stops.** A 20 mm length of rail, isolated by 1.2 mm gaps, is mounted on the free end of a 5 kg TAL220. Tare includes the segment. When the wheels are fully on it (which is what the 12° flat is for), the cell sees puck + cup + drink. The 9 g cup-drop at load still clears a 2 g threshold; ice and pour use the same cell they would have used under a pad; C/D/A tell the UI the guest has picked up. Flush the segment to the neighbouring rail within **0.2 mm** or the wheel will bump and the reading will see a step. The 30 mm lead-screw lift goes away — the valley *is* the low position.

LEDs stay on the frame, one WS2812B cluster at each stop, shining up through the clear/white PETG deck beside the sleeve.

A drain at the **load valley** (the lowest point) catches drips that run downhill along the track. The previous gutter under the rim can stay for the deck top.

## Cup-load, without the lift

The dispenser screws and 50-cup tube are unchanged. The active Z-lift is deleted. The throat sits lower, and a **fixed** funnel (on the station bar, not on the deck) ends just above the sleeve. The hanging cup falls about **15 mm** into the cradle, centred by the funnel and then by the taper. That is more than the 5 mm hand-off of the lift version, but it is a guided 15 mm, and it removes a motor, two endstops and a lot of mechanism. As the puck indexes out, the seated rim (z = +68.8) passes 15-odd mm under the screw tips, then climbs toward Ice.

## Pinch, binding, rinse

- **Pinch at unload.** On the high plateau the puck is already up before anyone reaches for the cup, and C → D → A is a level move, so there is no vertical pinch during a grab. The remaining hazard is a finger in the 1.5 mm sleeve gap while the deck *indexes*. Mitigations: 3 mm radiused chamfers, an IR “hand over the pocket” at Pickup A (and C if you want), and firmware that will not index a high pocket whose weight has just changed. Do not put a tall rotating funnel on every pocket — it would get in the way of the grab. Only the load station has a funnel, and it is fixed to the frame.
- **Binding.** The dangerous case was a long fore-aft wheelbase on a ramp, which would tilt the puck 13° and jam it in the sleeve. A single-axle, same-θ wheel pair plus a 16 mm bushing keeps the puck vertical. Radial location is the inner guide roller, not the sleeve (the sleeve has clearance on purpose). If a printed sleeve scuffs, add PTFE pads; don’t tighten the bore.
- **Rinse / cleaning.** Drain holes in the well, drip lip outboard, track pitched slightly to the load-valley drain. End of night: lift the deck, pull the eight pucks, hand-wash (food-contact PETG). The weigh-flat gaps are a place for sticky residue — they’re accessible from below. No wash-down of the cells; wipe only.

## Frame and deck size

The planform is unchanged from the dispenser note: **\(R_g = 134\) mm, deck Ø 392 mm, 500 × 490 mm frame, 54 mm of margin.** The cam, wheels and cells live in the volume that used to hold the puck feet and the pour pad. Track at the valley is at z = −44 mm under the deck top; with a 6 mm rail, a 13 mm cell and a mount, budget ~70 mm under the deck. v2.2’s rotating top is ~104 mm above the machine deck, so this fits, with perhaps a **10–15 mm taller riser** if the cell mounts feel tight. No reason to widen the frame.

## Firmware (index cycle)

The Glass/load sequence loses the lift, and every station can now read a weight after the index settle:

1. Index 45° (ramp or plateau) and wait 200 ms for the wheels to sit on the weigh flat.
2. Read all 8 cells.
3. At **Load**, if the puck is empty: run the dispenser +1 rev, wait 300 ms, confirm Δw ≥ 2 g (retry once, then jam/empty as in `CUP_DISPENSER.md`). Tare the empty-cup weight.
4. At **Ice / Pour**, run the station against the new weight. At **Stir**, just confirm the cup is still there. At **C/D/A**, a drop of ~the finished-drink weight means the guest took it (LED goes from green to dim).
5. Interlock: do not index if a high pocket’s weight is changing, or if the load-funnel IR sees a hand.

Index time is unchanged (~0.5 s move). The load cycle without a lift is about **1.3 s** (dispense + confirm), faster than the 2.9 s lift version.

## Parts

### Printed (PETG; food-contact-declared for cradles, funnel, anything that touches a cup)

| Part | Qty | Notes |
|---|---|---|
| `puck_cradle` (90 mm, 22 mm well, drip lip, drain holes) | 8+2 | Same well as the dispenser note |
| `puck_chassis` / wheel fork | 8+2 | Can be printed onto the cradle |
| `deck_sector` with 93.5 mm sleeve + 12 mm skirt + 3 mm chamfer | 8 | Lap-jointed, same 6- or 8-piece idea as v2.2 |
| `cam_segment` (joints mid-ramp) | 8 | 20 mm rail, inner guide |
| `weigh_flat` (20 mm isolated rail) | 8 | Bolts to the TAL220 free end |
| `cell_mount` / `cam_ring_bracket` | 8 / 8 | Fixed end of the bar cell, ties to 2020 |
| `funnel_load` | 1 | Fixed to the dispenser throat, not to the deck |
| `led_hood` | 8 | |

### Purchased (Amazon-searchable; prices are rough estimates)

| Item | Search terms | Est. | Why |
|---|---|---|---|
| 625ZZ bearings, 5×16×5 mm, pack of 20 | `625ZZ bearing 5x16x5` | $8–12 / 20 | Two load wheels per puck + spares |
| 623ZZ bearings, 3×10×4 mm, pack of 20 | `623ZZ bearing 3x10x4` | $6–10 / 20 | Inner guide roller per puck + spares |
| 5 mm and 3 mm axles, e-clips or nyloc | `5mm stainless shaft 50mm` `e-clip 5mm` | $8–12 | Wheel axles |
| PTFE or POM pad stock, or flanged 6 mm bushes | `PTFE sheet 1mm` / `POM flanged bushing 6mm` | $8–10 | If the printed sleeve starts to scuff |
| 5 kg TAL220 + HX711, ×8 | `TAL220 5kg load cell HX711` | already in the 8-cell plan | Weigh flats |
| WS2812B, 8 clusters | `WS2812B 8 bit` (or a short strip) | already planned | Station LEDs |
| IR break-beam, 2–3 pairs | `IR break beam sensor 3mm` | $12–18 | Load funnel, Pickup A (and C) |
| Same GT2 drive, 6" lazy susan, NEMA17 | — | already owned | Deck only; no second Z motor |

**Bought add-on versus the previous “lift + pad” concept:** the bearings and axles are about **$25–35**. You *drop* the lift NEMA17, T8 screw, rods and endstops (~$20–30), so the cam-track version is roughly a wash, and simpler in firmware.

## Risks (the ones to prototype first)

1. **Weigh-flat flush and gaps.** A 0.3 mm step or a sticky 1.2 mm gap will show up as weight noise and as a bump you can hear. Print the first two segments, roll a puck over the joint, and only then print the set.
2. **Sleeve friction.** PETG-on-PETG with a 13° side load may scuff after a night of parties. Leave pad pockets in the first sleeve print.
3. **Finger pinch** at the high sleeves during an index. Treat the IR interlock as required, not optional, at Pickup A.
4. **Cup drop of ~15 mm** (no lift). Test with a real TP9D and the printed funnel before committing to a throat height; if cups bounce out of the taper, add 5 mm more funnel or a slightly deeper well, don’t bring the lift back unless you have to.
5. **Track joints mid-ramp** must be smooth. A lap or a steel-dowel alignment is worth the bother.
6. **Load-cell cables** for 8 cells along the cam ring — same GPIO problem as before (shared SCK, 8 data lines, or a mux). Route around the perimeter, not through the lazy susan.

## What to measure on a first article

1. A puck rolls the full circle, empty and with a 300 g “drink”, with no scrape in the sleeve and no climb of the inner rail.
2. Weight on each flat is stable to ±0.5 g after a 200 ms settle, including the 9 g cup step at load.
3. A cup released into the load funnel lands in the taper 20 times in a row.
4. A hand at Pickup A is seen and the deck refuses to index.
5. Ramp slopes, flat lengths and the 30 mm stroke match this table within 1 mm.
