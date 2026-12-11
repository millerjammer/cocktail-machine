# v2.5 turntable detail design, revision t177 (curved two-piece cup puck) + t167 (HX711 drip hoods) + t166 (as-built frame) + t165 (pump wall rev2)

Run `/tmp/cqenv/bin/python model_detail.py` (about 5 min). It needs the repo, because it imports `../model.py` and the v24 puck code. It writes:
- `step/`: STEP files in print orientation
- `renders/`
- `print_estimates.csv`
- `run_log.txt`: all checks

Parameters are in `dparams_v25.py`. Backups: t117 state and zip at `/workspace/cocktail-machine-work/t135/` (taken before the t135 rework), t113 at `.../t113/`, t111 at `.../t111/`.

## t177–t180 update (read first): two-piece cup puck with a curved sole

The flat-bottomed v24 pucks were catching slightly on the weigh-station seam (Ø94 pad in a Ø97 bore, 1.5 mm gap; plugs Ø96). Only the bottom changed. The well, Ø90, 35.5 mm height, pad sitting height and the Ø91.2 drive hole are the same. The weigh pads and plugs are **not** modified (the pad already has a 0.5 mm top chamfer).

**Why two pieces.** A gentle convex bottom cannot print floor-down (it is a shallow downward face). Printing a one-piece puck cup-side down would put the lightening-trench ceiling over the bed and need supports. The split is at the well floor (z 3.5):

- **Sole** (`puck_sole_rev2`): joint face on the bed, curved sliding face up. No supports. The Ø70 flat patch is a true top surface; the R66 blend and R2 leading edge print as a convex top. 90 × 90 × 3.5 mm, **16 g, 0.5 h** each, qty 6.
- **Body** (`puck_body_rev2`): rim on the bed, well taper leaning in, 45° trench roof, joint / pins / M3 taps up. No supports. 90 × 90 × 34.1 mm, **49 g, 1.4 h** each, qty 6.

**Curve** (axisymmetric, because the puck can yaw in the drive hole):

- Ø70 flat centre patch (sits level and steady on the Ø94 pad; 12 mm radial margin, even with ±0.6 mm wander).
- R 66.25 mm blend, tangent to the flat at r 35 and to the edge fillet at r 43.25, z 0.52.
- R 2.0 mm leading/trailing fillet, meets the vertical Ø90 wall at z 2.5.

**Joint**, 3 fasteners per puck (cap), no nuts, nothing proud of the sliding face:

- 3 × **M3×10 90° flat-head** (ISO 10642 or equivalent), PCD 66 mm, at 0° / 120° / 240°.
- Sole: Ø3.4 through, 90° countersink Ø6.5 × 2.1 deep so the head (≈ Ø6.0 × 1.86) sits **0.2 mm below** the flat patch. Drain holes have a 0.6 mm × 45° chamfer on the sliding face for the same reason.
- Body: Ø2.9 blind tap, 8 mm deep + 45° cone, in the 10 mm solid joint flange.
- Location: 3 printed Ø4 × 2 mm pins on the body into Ø4.3 × 2.3 mm blind holes in the sole (PCD 72, at 60° / 180° / 300°), plus a shallow ring key (r 39.2–40.8, 0.8 mm tongue into a 0.9 × 1.6 mm groove). The groove is a 1.6 mm bridge on the bed, no support.

Script: `puck_rev2.py`. STEPs in `step/puck_sole_rev2.step`, `puck_body_rev2.step`, `puck_assembled_rev2.step`. Renders: `renders/puck_bottom_section.png` (before/after + mid-crossing), `puck_iso_assembled.png`, `puck_iso_exploded.png`. Estimates: `puck_rev2_print_estimates.csv`. The assembly (`puck_at` in `model_detail.py`) now uses the new puck. Total for 6 pucks: 390 g, 11.4 h PETG.

See `README_puck_rev2.md` for the same notes in one place.

## t167 update (read first): drip-proof brackets for the 6 HX711 boards

Jim asked for brackets for the load-cell amplifier boards, attached to the rails, that protect them from drips. The boards are his measured **34.3 × 21.1 mm** (1.35 × 0.832 in), with two **Ø2.54 mm** (0.1 in) holes **15.24 mm** (0.6 in) apart and **4.3 mm** (0.17 in) from one short end. Qty 6: one at each station, including the four that are not weighed yet.

**Where they go.** The six hoods bolt to the **OUTER faces of the 2020 side rails** (x > 170 and x < −170), 2 × M5 button into the outer T-slot at z 90. The rail itself is the first drip shield; the printed roof covers anything that runs over the rail. This misses the sticks (they occupy the inner faces), the disc (r 140, rails start at 150), the electronics zones (inside the rails), the motor, and the MOSFET carriers (on the uprights).

Assignment:
- **+x rail:** N at y 119, A at y 59.5, D at y −59.5 (each next to its cell).
- **−x rail:** S at y −108, B at y 59.5, C at y −59.5. S is shifted 11 mm off the cell (y −119) so the 44 mm hood stays on the rail, which starts at y −130. That leaves a **4.6 mm gap** between the S and C hoods; every other neighbour gap is 15 mm or more.

**The part.** One-piece hood, no lid, no supports:
- 4.5 mm back plate against the rail, 2 × M5 through with a 3 mm × Ø10.4 counterbore on the outer face (1.5 mm of plate left).
- Board vertical, long axis (34.3) along the rail, short axis (21.1) in z, centred on the T-slot (z 90). The hood is 44 × 25 × 21 mm (along the rail × height × out from the rail). The open bottom is flush with the rail bottom (z 80); the roof tops out at z 105, under the disc.
- Two printed **Ø2.2 × 5.5 mm pins** on **Ø4.4 × 2.2 mm shoulders** go through the Ø2.54 holes. No board screws, no nuts. A gentle melt of the pin tips, or a drop of CA, holds the board if the press fit is light. Components face out, 2.2 mm of solder clearance.
- Roof over the terminals (13 mm past the board face) with a **45° drip edge**. Bottom is open so anything that gets in can leave. Both end walls have an **8 × 8 mm downward U-slot**: cell wires drop under the rail toward the station; Pi wires (VCC, GND, DT, SCK) run along the outside of the rail toward the box at the back.

**Print.** Rail face on the bed, pins and drip edge up (`flip="x"`). Footprint 25 × 44 mm, 21 mm tall. PETG, 3 walls, 15% gyroid: **about 7 g / 0.3 h each, 43 g / 1.7 h for six**. Flat roofs ≈ 0; the 45° drip is a steep overhang, no supports. Print 3 as-modeled, then 3 mirrored in the slicer (same as the MOSFET carriers). Fits the K1 Max easily. Already-printed hub, weigh pad and lower disc are unchanged; no extrusion lengths change.

**Hardware** (do not buy yet — screws are on hold):
- 12 × M5×12 button (2 per hood) + 12 × 2020 M5 T-nuts in the rails' outer slots.
- No board screws.

The four in-box HX711 keep-outs were removed, which frees space in zones T and L for the electronics box (still not designed). STEP, renders and this README are in `/workspace/hx711-brackets-rev1.zip`. Nothing uploaded to Drive, nothing pushed to GitHub.

## t166 update (read first): the frame as Jim built it
Jim built the base with the **300 mm cross pieces butted BETWEEN the two 400 mm side rails, all in one plane**. The rails and the cross braces share the same z (80–100), instead of the sticks sitting on top of the rails.

**As-built dimensions:**
- Rails (2 × 2020×400) at x ±(150–170): **300 mm inside, 320 mm centre-to-centre, 340 mm outside**, y −130 to 270, z 80–100.
- Cross sticks, front tie and rear tie (7 × 2020×300 in total, with the two shelf beams and the bridge) **butt between the rail / upright inner faces**. No overlap on top of the rails.
- 2040 uprights stay at x ±(150–170), y 270–310: they are now **flush with the rails in x**, meeting them at y = 270.
- **No extrusion lengths change.** Still 2 × 400, 7 × 300, 2 × 2040×400, 4 × 80. The 300s still fit between the uprights for the shelf and the bridge.

**Least-change choice for z:** the already-printed lower disc, weigh pad and hub **stay at their original height** (disc z 120–128). If the disc had dropped 20 mm with the sticks, its front rim would have sat on the front tie. So:
- 4 × printed **20 mm spacers** (`stick_spacer_20mm`) sit on the coplanar sticks at the existing holes (±45, ±81). Disc screws become **M5×32** (8 mm disc + 20 mm spacer + ~4 mm in the T-nut).
- The **motor mount is revised** (it was never printed): a 10 mm plate **between** the sticks, z 86–96, bolted with 4 × M5×12 button into the sticks' **inner Y-face T-slots** at z 90 (slot centre). The pulley and belt stay at z 105–111, in line with the hub. Print the plate with its top face on the bed so the 4 mm end pads point up; the M5 holes are in the side faces and may print slightly oval (ream to 5.5 if needed).

**Already printed (hub, a weigh pad, the lower disc): no reprints.** The new parts to print for the frame change are the 4 spacers (0.2 h / 4 g each) and the revised motor mount (0.9 h / 32 g).

See `renders/detail_frame_plan.png` (labelled plan + side) and `renders/detail_frame_cutlist.png`.

The reserved electronics envelopes are widened to x ±148, using the new 300 mm inner span. Keep-outs are unchanged.

## t165 update: pumps flipped, motors toward the back
The pump wall stays on the **rear face of the rear shelf beam** (y 310–318). Putting it on the front of the front beam would have driven the little-pump heads into the electronics reservation.

**What flipped:**
- Flanges, heads and tube ports face **FORWARD** (toward the turntable), in the open pockets over and under the two shelf beams.
- Motors poke **BACK** through the wall, over / under the beams, toward the bottles. Assumed motor ends: big y 372, little y 353.
- Outlets run forward to the dispense-arm ear. Inlets climb over the wall, then go back to the bottles.

**Bottles moved +30 mm**, to y 445 / 535. The Ø80 bottle fronts are then at y 405, **33 mm** behind the assumed 62 mm big-motor ends. If a real motor is longer than 62 mm, measure it before printing; we can push the bottles further back (they only sit on the counter).

**Wall:** 288 × 128 × 8, still fits the 290 mm bed and the 300 mm inner span (6 mm from each upright). Print with the **front (flange) face up**: M3 taps open upward, M5 counterbores (used from the back, between the motor rows at z 160) sit on the bed. 3.1 h / 114 g. Mount the pumps on the wall on the bench, then hang the wall — the M3s and barbs are in the beam pocket and are harder to reach once it is up.

**Clearances that got tighter** (all still clear, but worth knowing):
- Big-pump barbs (assumed 10 mm) end 0.6 mm behind the dispense bridge and **2 mm below** the full-bottle liquid line (z 235).
- Little-pump heads pass **2 mm above** the rear tie (z 100) and their barb tips sit 2 mm under the shelf beams.
- Pump heads are 6 mm behind the arm ear in y, and 13 mm behind the electronics reservation (zone T ends at y 270).
- Tube ports are reached from the front, in the 40 mm-deep pocket over / under the beams — worse access than the old rear-facing layout.
- The machine now grows ~54 mm further out the back (motors to y 372, plus bottles to y 535).

MOSFET carriers are unchanged (outer faces of the uprights). Hardware for the pumps is unchanged (24 × M3×10, 4 × M3×8, 12 × M5×12, 12 T-nuts) plus the new disc and mount screws above. Nothing bought, nothing uploaded to Drive, nothing pushed to GitHub.

Renders: `renders/pumps_iso.png`, `renders/pumps_top_tubing.png`, `renders/pumps_rear_elevation.png`. Zip: `/workspace/pump-mounts-rev2.zip`.

## t163 update (COC-25): pump wall + MOSFET carriers (superseded in part by t165 / t166, kept for the 3.3 V note)
Jim's real pumps and boards replace the old 2 × 2 drip trays. **4 big + 4 little pumps = 8, no spare slots.** Only two new printed parts; the frame and the turntable are unchanged.

**Jim's measured numbers (they override everything):**
| Pump | Mounting holes | Motor | Holes in mm |
|---|---|---|---|
| Little (INTLLAB DP-DIY-35 class, 3 × 5 tube) | 2 × 0.135" (Ø3.43) 1.925" apart | Ø1.14" | 48.9 apart, motor Ø29.0 |
| Big (INTLLAB DP-520-460 class, 170–460 mL/min) | 4 × 0.135" (Ø3.43) on 2.2" × 1.46" | Ø1.46" | 55.9 × 37.1, motor Ø37.1 |

**Layout:** one printed **pump wall** (`pump_wall`, 288 × 120 × 8) bolted flat to the **rear face of the rear shelf beam** (y 310–318). Heads and tube ports face the bottles (+y). Each pump's motor pokes **forward** through a round hole in the wall: the 4 big motors (Ø37, z centre 192) pass **over** the 2020 shelf beams (3.5 mm above), the 4 little motors (Ø29, z centre 130) pass **under** them (5.5 mm below). Big pitch 66, little pitch 70. Every pump flange is on the rear face, so all screws and tube ports are reachable from behind.
- Wall bolts: 4 × M5 button (x ±60, ±130, z 160, 4 mm counterbores on the rear face) into T-nuts in the beam's rear slot. The M5 positions are clear of every barb, so a hex key reaches them.
- Pump screws: M3 × 10 button into Ø2.9 × 7 mm blind self-tap holes in the wall (little 3 + 7, big 4 + 6). 16 for the big pumps, 8 for the little ones = **24**.
- Pump tops: the highest part is a big pump's barb tip at **z 228**: 72 mm below the bottle tops (z 300), 7 mm below the full-bottle liquid line (≈ z 235). The siphon notes in section 3 still apply.
- Motor clearances: big motors end at y 256, 11 mm below the dispense arm (z 221.6) and 3.5 mm above the beams. Little motors end at y 275 and are 5.5 mm under the beams. In plan the little motors are **5 mm from the electronics reservation** (zone T ends at y 270; their z 115–145 overlaps its z 0–124 range, so the box's rear wall must stay inside y 270).
- Bottles stay at y 415/505 (front face ≈ y 378). The big heads end at y 352, 26 mm short. Nothing else changed.

**Tubes (route sketch: `renders/pumps_top_tubing.png`, `renders/pumps_iso.png`):**
- Inlets run straight back (+y) from each pump's inlet barb to its bottle: 0.1–0.3 m.
- Outlets run **up behind the wall, over the dispense bridge (top z 253.6) and the arm ear, then along the arm** to the head's ring ports (zip-tie slots on the arm already exist). The little pumps' tubes rise through the gaps between the big heads (x 0, ±66) and at the outer ends (±133). The outlet bundle is 8 tubes, two layers of 4, about 20 mm wide: it fits between the arm's gussets. Allow about 0.5 m per outlet.
- **Big-pump hoses are thicker than 3 × 5.** The DP-520 head takes about 8 mm OD silicone: use a barbed reducer/adapter to 3 × 5 at each big pump (or a short 8 mm stub). The model draws every tube as Ø5 and the big barbs as Ø8.

**MOSFET modules (Jim's 4-channel opto boards, 2 of them = 8 channels):** hung on the **outer x faces of the two 2040 uprights**, outside the frame (x 170–176), at z 132–216, not in the electronics box. One `mosfet_carrier` per upright (76 × 84 × 6 plate, 2 × 2 M5 into both outer T-slots at y 280 / 300, counterbores outside the board's footprint so the screws stay reachable with the module fitted). The module sits on 5 mm slotted M3 bosses so the solder leads clear. It is 49 mm from the nearest bottle, with ≥ 20 mm to every frame part. Run the wires down the upright / rail to the box with zip ties.
- **ASSUMPTION: board size.** I could not find a drawing. The listings (YYNMOS-4 class: 4-channel opto, 3.7–27 V, 10 A/ch) say **56 × 50 mm**, about 10–15 mm tall with the terminal blocks, 27 g. The two M3 holes are an **assumption read from the product photos: 33 mm apart, 5 mm from one 50 mm edge**. The carrier has slotted bosses (± 4 mm along the 50 mm edge), so it tolerates an error of about 8 mm in the spacing. If the holes sit on the other edge, move `MB_HOLE_EDGE` or rotate the board (the plate is 84 × 76, so it fits either way). Measure your board and tell me, or edit `dparams_v25.py` (`MB_*`).
- The carrier STEP is for the **+x** upright; **print the other one mirrored** (qty 2 total).

**Driving the boards: is 3.3 V Pi GPIO enough?** The listing gives the trigger signal as **3–20 V** (PWM or level), so a 3.3 V GPIO is **inside the stated range, but at its bottom edge**. An opto LED plus its resistor needs about 1.2 V + a few mA, which a Pi pin gives, but one buyer's review says the board **did not switch fully at 3.3 V** (weak drive: the FET runs warm). So:
1. Bench-test one channel with a pump at full speed from a GPIO before wiring all 8. If the FET stays cold and the pump runs at full speed, it works.
2. If it is weak, feed the inputs from **5 V** (a 74HCT/ULN2003 buffer, or the module's own 5 V jumper if it has one), or add a 2N7002/BC337 stage per channel. Do not connect the input GND to the 12 V side: the inputs are optically isolated, the input GND goes to the Pi GND only.
3. The existing Marlin config for this machine uses the Octopus's PG6 / PG9–PG15 outputs (`M42 P102`, `P105`–`P111`) as the 8 pump pins. Those are also 3.3 V logic, so the same test applies. Pi GPIO is fine for on/off; for PWM keep it ≤ about 1 kHz (optocoupler speed).
4. Add a flyback diode across each pump motor if the module has none (the listing does not say; this is a DC motor load).
5. Power: the 12 V PSU goes to the module's DC+ / GND terminals (output side); each pump on its channel's OUT terminals. Little pump ≈ 0.4 A, big pump: check its label (not measured), but 10 A/ch is far above any pump of this class.

**Assumptions to confirm (I could not measure these):**
- **Pump identification** comes from Jim's Amazon orders (INTLLAB DP-DIY-35 ×? and DP-520-460 ×?, quantities inferred). The measured hole pattern and motor diameters are from Jim. **Assumed from photos:** the flange sizes (little 59 × 45 × 3, big 63 × 45 × 4), head sizes (Ø36 × 24, Ø52 × 30), motor lengths (43, 62 incl. solder lugs) and the barb positions (little 14 apart, big 18 apart, pointing up). Jim measuring those four numbers per pump lets me tighten the model; none of them change the wall's holes, only the tube / clearance sketch.
- The pump motors are assumed to carry their hole pattern with the long axis **horizontal** (the 55.9 / 48.9 mm dimension in x). If a pump's holes run vertically the wall needs a different pattern.

**Print:** `pump_wall` ×1: 288 × 120 × 8, rear face up (counterbores and taps open upward), no supports, **2.9 h / 106 g**. `mosfet_carrier` ×2: 84 × 76 × 11, board face up, **0.7 h / 23 g each** (1.4 h / 46 g). New total: **4.3 h, 152 g**. **Fasteners:** 24 × M3×10 button (pumps), 4 × M3×8 button (2 per module), 12 × M5×12 button (4 wall + 8 carriers), 12 drop-in / roll-in T-nuts (4 in the beam's rear slot, 8 in the uprights' outer slots). Not bought.

**Renders:** `renders/pumps_iso.png` (the pump shelf with pumps, tubes and modules), `renders/pumps_top_tubing.png` (tubing direction), `renders/pumps_rear_elevation.png`. The old `pump_tray` (and its STEP) and the ZONE_M bay are removed.

## t146 update
**t146 — cone gap opened to 1.5 mm.** Jim asked to open the Ø94 pad's overload cone to match the 1.5 mm radial gap to the Ø97 bore, so the pad can float the full ~1.5 mm off-centre before any contact. Only the pad changed. Station plugs stay Ø96, and the already-printed lower disc is unchanged.

The 45° cone now runs r 42 at z 121 to r 47 at z 126, so both the radial cone clearance and the vertical overload-stop travel are **1.5 mm** (the cap-to-bore gap is also 1.5 mm). t137 relief is kept: 1 mm to the cross stick, 5 mm to the cell in the relief, heads 3 mm recessed, M4×16 at the loaded end. **Reprint the weigh pad.**

**Stop travel vs the load cell.** Jim's pour cell is a TAL220-style 5 kg bar, 80 × 12.7 × 12.7 mm. Maker datasheets (HTC TAL220 / YZC-133 class) give a safe overload of 120% of full scale and an ultimate of 150%, but they do not publish a rated deflection. Typical rated deflection for this class of aluminium parallel-beam cell is about 0.4–0.8 mm, so 1.5 mm of stop travel is likely past ultimate overload, not inside the safe range. Everyday cocktail loads (a few hundred grams) only flex a fraction of a millimetre, so normal use is fine. The risk is a heavy lean, a dropped bottle, or someone pressing on the pad: the cell can be damaged before the cones catch.

## t144 / t145 update
**t144 / t145 — weigh pad Ø94.** Jim asked to shrink the pucks by 2 mm, then clarified: shrink **only the weigh pad** (Ø96 → Ø94) and leave the already-printed lower disc (Ø97 bore) alone. The goal is enough clearance for assembly imperfections so the pad floats free of the disc bore. Station plugs stay Ø96 and still seat on the disc cone. The first cut shortened the cone so the 0.5 mm stop was kept; t146 opens that cone gap to 1.5 mm (see above).

## t137 / t138 update
**t137 — weigh pad.** Jim's test-fit showed the pad's inboard rim sitting on the 2020 cross stick (0 mm). The pad underside is now thinned 1 mm (except the loaded-end clamp bosses), so the pad clears the stick by 1 mm and, in the relief, the cell by 5 mm. The pad top stays flush at z 128. The 0.5 mm overload stop still works (the cone now starts at z 121, r 43). Screw heads in the pad sit 3 mm below the top face; use **M4×16** at the loaded end (M4×20 would nearly poke through the cell). A 5 mm spacer is exported alongside the 4 mm one so either can be used as a shim. **The already-printed weigh pad should be reprinted.** The lower disc, hub and other already-printed parts are unchanged.

**t138 — drive assembly.** A 6-step sheet for the hub, bearing, motor mount and belt is in `renders/assembly_drive.png`, with the exact screws from the CAD. If you have open GT2 belt stock, see "Making a 280 mm loop" below.

## t135 update
Jim's real stock is **only 4 × 2020×400** plus plenty of 2020×300 (and, assumed still owned: 2 × 2020×360, 2 × 2040×400, 4 × 2020×80). The t117 frame used 9 × 400, so it was reworked with zero cuts:
- **Rails stay 2020×400**, but are now **300 centre-to-centre** (x ±(140..160)). Everything that crossed them is a **2020×300**: 2 cross sticks, front tie, rear tie, 2 shelf beams, dispense bridge.
- The 2040 posts move in to x ±(150..170) so the rear tie, shelf beams and bridge (all 300) span between them.
- The old 150-deep electronics box (trays, lids, hold-down bars) is **gone**. Its STEP files are deleted. Only a **reserved space** is modelled (section 2). The box itself is a later job.
- The pumps now lie 56 (x) × 40 (y), **2 × 2 per tray**, because the shelf is only 300 wide. Pump trays are the **only printed part that changed**.
- The design does **not** depend on the 2 × 360.

## Status of the turntable and weigh stations: DONE and FROZEN
Discs, hub, drive, plugs, pucks, motor mount and the lower disc are **unchanged** from t135 (plugs stay Ø96). The **weigh pad** is revised in t137 (1 mm underside relief, 3 mm recessed heads), t144/t145 (Ø94 cap) and t146 (cone gap opened to 1.5 mm). A **5 mm cell spacer** is added as a second STEP; the 4 mm spacer is still the default in the assembly. The lower disc's 4 stick screws at (±45, ±81) still land on 2020, and the motor mount still lands on both sticks.

## 1. Frame from Jim's stock (zero cuts, t135)

### Choice: narrow frame (rails 300 c/c, all cross members 300)
Compared with a wider frame (rails ≈ 360 c/c, cross members 360–400):
- The wider frame needs 7 cross members of 360–400 mm, but after the 2 rails there are only 2 × 400 and 2 × 360 left. It is 3 members short, and the 300s can't span it. So it cannot be built from this stock.
- The narrow frame uses only 2 of the 4 × 400, leaves 2 × 400 spare, and needs no 360s. Everything else is plentiful 300s.
- Costs: the box interior is 280 wide (x ±137.6 between the rails), and the lower disc's rim (r140) sits directly above the rails' inner faces with a 14 mm vertical gap. Both are fine (clearances below).

### Stock usage
| Piece | Length | Used | Owned | Left | Where |
|---|---|---|---|---|---|
| 2020 | 400 | **2** | 4 | 2 | side rails, x ±(140..160), y −130..270, z 80–100 |
| 2020 | 300 | **7** | plenty | – | front tie, rear tie, 2 cross sticks, 2 shelf beams, dispense bridge |
| 2020 | 80 | 4 | 4 | 0 | legs under the rail ends |
| 2040 | 400 | 2 | 2 | 0 | rear posts, x ±(150..170), y 270–310 |
| 2020 | 360 | 0 | 2 (assumed) | 2 | unused spares, not needed |

Layout, front to back (all 2020 unless noted):
- Rails y −130 to 270. Front tie y −150 to −130 (butts the rail ends). Legs (80) under the four rail ends.
- Cross sticks (300, x ±150, y ±81, z 100–120) lie on the rails with 10 mm overlap at each end, and carry the lower disc exactly as before.
- Rear tie y 270–290 (x ±150), between the 2040 posts. The rails' rear ends butt the tie and the posts.
- Shelf beams at z 150–170 (y 270–290 and 290–310) and dispense bridge at z 233.6–253.6, all 300 between the posts' inner faces.
- Rails run 140 mm past the turntable at the rear (y 134 to 270). That overhang is where the electronics live (section 2).

**Brackets** (2020 corner brackets, each 2 × M5×8 + 2 T-nuts): **42 brackets, 84 M5×8, 84 T-nuts** (unchanged count).
| Joint | Brackets |
|---|---|
| Side rail front ends → front tie | 4 |
| Side rail rear ends → rear tie | 4 |
| Rear tie → 2040 posts | 4 |
| Legs → side rails | 8 |
| Cross sticks → side rails | 8 |
| 2040 posts → rail rear ends | 2 |
| Shelf beams → posts | 8 |
| Dispense bridge → posts | 4 |

### Frame assembly order (base first)
1. **Rails:** 2 × 2020×400 parallel, 300 mm centre-to-centre (320 outside, 280 inside).
2. **Front tie** (300) between the rail centrelines at the front ends (it overlaps each rail 10 mm), 4 brackets. **Rear tie** (300) at the rear ends, 4 brackets.
3. **Legs:** four 80 mm, under the rail ends, flush, 2 brackets each (8). Stand the frame up and square it: diagonals equal within ~1 mm.
4. **Cross sticks** (300) on top of the rails, centrelines 49 and 211 mm back from the front end of the rails (y ±81), 10 mm overlap each end, 2 brackets per end (8). Leave the screws snug until the lower disc is fitted.
5. **Rear posts:** the 2 × 2040×400 behind the rail ends (x ±(150..170), y 270..310), standing on the table; 2 brackets to the rail rear ends and 4 to the rear tie.
6. **Shelf beams** (300) at z 150–170 and the **dispense bridge** (300) at z 233.6–253.6, between the posts, 2 brackets per end (8 + 4).
7. Later: electronics box between the rails (section 2), pump wall on the rear shelf beam (t163), MOSFET carriers on the uprights.

### How the lower disc and weigh stations mount (t136 / t137 / t144 / t146)

Yes: the lower disc screws straight down into the two cross sticks.

**Load path.** Drink weight goes cup → puck → flush pad → the two M4×16 flats at the cell's loaded end → the bar load cell → the two M4×20 flats at the fixed end → the lower disc → four M5×12 flats at (±45, ±81) into T-nuts in the sticks' top slots → the sticks → the side rails → the legs. A weigh station is not over a stick: the front (LOAD / SERVE) and rear cells sit past the sticks and clear them by 4.5 mm. The disc carries that load inboard to the four screws.

**t137 test-fit.** The pad's inboard rim was sitting on the 2020 cross stick (0 mm clearance, y 77–91 at z 120). That is almost certainly what "the pucks kinda sit on the cross bar" referred to — the v24 puck itself still clears the stick by 8 mm. The 1 mm underside relief fixes it (pad-to-stick is now 1 mm) and also opens the pad-to-cell gap in the flex span from 4 mm to 5 mm. The clamp bosses still come down to z 120 and sit on the spacer, so at the loaded screws the pad-to-cell gap stays 4 mm (filled by the spacer). No stick change was made.

![Section through the LOAD / SERVE weigh station, along the load cell](renders/section_weigh_station.png)

The pad top stays flush with the disc top (z 128). After t144 the cap is Ø94, so it has a 1.5 mm radial gap to the unchanged Ø97 bore (was 0.5 mm). After t146 the 45° overload cone matches that gap: it runs r 42 at z 121 to r 47 at z 126 (against the disc cone, r 43.5 → 48.5 over those heights). Radial cone clearance, cap-to-bore gap and vertical stop travel are all **1.5 mm**, so the pad can sit ~1.5 mm off-centre before any contact. A 4 mm spacer is the default under each end of the cell; a 5 mm spacer (`cell_spacer_5mm.step`) is also exported, same 24 × 12.7 mm footprint. Between the spacers the cell has a 30 mm free span and a 4 mm flex gap up to the disc underside (5 mm if you fit the 5 mm spacers).

**Screws, 4 mm spacers (default):**
- Loaded end (through the pad): **M4×16** flat, head 3 mm below the pad top. Stack under the head: 5 mm of pad + 4 mm spacer + **7 mm into the cell**. Material under the head is about 3.9–5 mm (above the 2 mm minimum). An M4×20 would go 11 mm into the 12.7 mm cell and nearly poke through — don't use it here.
- Fixed end (through the disc): **M4×20** flat, 8 mm disc + 4 mm spacer + **8 mm into the cell**.

**If you fit the 5 mm spacers:** the cell drops 1 mm. Pad-to-cell in the relief becomes 6 mm; the flex gap under the disc becomes 5 mm. Loaded M4×16 still works (6 mm into the cell). Fixed M4×20 still works (7 mm into the cell). You do not need M4×25.

The already-printed weigh pad should be reprinted (Ø94, t137 relief kept). Station plugs, the lower disc and the 4 mm spacers already printed (if any) are still usable.

![Section through a lower-disc-to-cross-stick M5 at (45, 81)](renders/section_disc_to_stick.png)

The second section is perpendicular to the +Y stick at x = 45, through one of the four disc screws. The M5×12 flat is flush in the 8 mm disc and engages about 4 mm in the T-nut (the T-nut and the slot are drawn schematically; the CAD models the stick as a solid 20×20). The stick sits on the side rails at its ends, which are out of this plane (rails at x ±(140–160)). The motor mount is under the stick, bolted into the bottom slot 1.8 mm out of the section.

## 2. Electronics: reserved space only (box redesign later)
The previous 150 × 69 box is withdrawn. Two envelopes are reserved (walls included), all inside the rails' inner span (x ±140):
| Zone | Envelope (x, y, z) | Holds |
|---|---|---|
| **Tall part** | x ±140, y 213–270, z 0–124 | BOSYTRO PSU 215×115×50 **on edge** (215 × 50 footprint, 115 tall) at x −135..80, y 216..266; 2 × HX711 (38×21) beside it |
| **Low part** | x ±140, y 105–213, z 0–70 | BTT Octopus V1.1 (160×100, A4988 drivers on it), x −135..25; Pi 4/5 (85×56); 12→24 V boost converter (50×30); 2 × HX711 |

Why a stepped box rather than one 100-deep box: a single 100-deep level has about 45,000 mm² of floor, and the PSU, Octopus, Pi, boost converter and 4 HX711 need about 52,000. So the box is 163 deep: a tall rear part (PSU on edge) and a low front part that tucks under the disc rim (rim z 114, low part top z 70). The MOSFET boards are not in it: since t163 they hang on the outer faces of the uprights. All of it stands on the counter between the rails and bolts to the rails' inner T-slots (about 4 more T-nuts).

Envelope checks (no overlap with any frame or turntable part, all keep-outs inside their zones): see Checks. `renders/detail_electronics_reservation_top.png` shows the plan.

**Octopus V1.1 notes:** its logic input needs > 14.1 V, so it needs the 12→24 V boost converter (reserved above). The A4988 drivers plug into it and need heatsinks (included in the z 9–42 envelope). The PSU is the 12 V 480 W BOSYTRO unit.

## 3. Pumps (below the bottles)
- **Placement (t163):** 8 pumps (4 big, 4 little) on one wall on the rear shelf beam. See the t163 section at the top: geometry, screws, tubes. The old drip trays are gone.
- **Bottles:** rows at y 415/505; the pump heads stop 26 mm short of the bottle front face.
- **Tube runs:** about 0.15–0.3 m bottle → pump, 0.25–0.35 m pump → head. About 0.4–0.6 m per line, ≈ 3–4 mL to prime each line with 3 mm bore.
- **Siphon: please read.**
  - The dispense tips (z 211.6) are **23 mm below a full bottle's liquid level (≈ z 235)**, and the head grows to ≈ 200 mm when a bottle is near empty. Any open liquid-filled path from the bottle to the tip will siphon.
  - **A high loop does not stop a siphon.** A siphon needs only that the outlet is below the source surface and the tube is full.
  - What actually stops it:
    1. **Pump occlusion.** A peristaltic pump closes its tube. Bench-test each pump with a full bottle and the lowest tip.
    2. **Inline 5 mm duckbill check valves** at the pump outlet (cracking pressure ≈ 0.5–2 psi, above a 200 mm head).
    3. **Short reverse after each pour** (≈ 0.3 s) to pull the drop back from the tip.
    4. **Bottle venting:** a sealed bottle starves the pump, so vent the cap. A vent makes a siphon possible again, so use the check valve.

## 4. Dispense head (3×5 tubing)
- `TUBE_OD` = 5.0 (Ø3 bore), so the head grows: body Ø44.3, flange Ø62.3, ports at radius ≈ 16.7. Each port hole is OD − 0.2, so silicone grips.
- **Arm:** 12 mm, with an ear that bolts to the bridge's front face (2 × M5 into T-nuts), gussets, a U-slot open to the front, and 2 zip-tie slots. The arm bar now runs back to the bridge at y 270.
- **Head:** drops into the slot, held by 1 × M3×16. Undo one screw and lift off with the tubes still in for cleaning.
- **Ports:** 10 ring ports (8 pumps + 2 spare) plus 1 centre port; converge 6° toward the cup centre; each tube ends in a drip tip. Tip-to-tip gap **1.07 mm**; tip ends 10 mm above the cup rim; arm 20 mm above the cups.
- **Printing:** the head prints flange-down with the tips up, no supports.

## 5. Disc ribs (unchanged from t111)
Each disc prints flat with ribs on one side only (the side facing up on the bed), with no supports.
- **Lower disc:** prints top-down, so the puck surface is the bed face. Use a smooth PEI sheet for the lowest sliding friction.
  - Ribs on the underside, 6 deep (z 114–120): 6 radial ribs on the webs, a 2.5 mm skirt at Ø280 that doubles as a drip edge, and a collar round the Ø115 hole.
  - They are clipped automatically wherever they would meet something: station bores (+1.5), cells and spacers (+3), cross sticks, motor/pulley, and the 12 expansion holes (Ø14 keep-out).
  - Clearances: cells 3.0, belt 3.7, pulley 6.0, hub 17.5.
- **Upper disc:** prints underside-down, with ribs on top.
  - 6 radial web ribs, 6 × 8 mm, kept 3 mm away from the puck slots and the expansion holes. Inner ring r 63–67.
  - The ribs top out at z 151, well clear of everything (the cups sit inside the pucks, and the dispense tips are at z 211.6).

**Stiffness:** measured from the CAD sections (second moment of area per mm of a slab through each disc), before → after.
| Section | Stiffness | Self-weight sag |
|---|---|---|
| Lower, span between sticks (y=40) | ×2.40 | ×0.49 |
| Lower, overhang past the stick (y=100) | ×1.38 | ×0.76 |
| Upper, cantilever off the bearing (x=75) | ×1.45 | ×0.52 |
| Upper, near the rim (x=125) | ×2.55 | ×0.34 |

So the lower disc goes from ≈0.10 mm to ≈0.04 mm with cups between the sticks, and the upper disc self-weight sag from ≈0.013 mm to ≈0.007 mm.

- **Thickness:** the upper disc plate drops from 6 to 4 mm. The lower disc stays at 8 mm, because the 45° stop cone needs 6 mm and the cell screws need the engagement.
- **Print time:** the two discs go from 6.7 h / 245 g to 6.2 h / 231 g.

## Printed parts (PETG, 0.2 mm, K1 Max; estimated from volumes, ±30%)
| Part | Qty | Size (print) | Orientation | g each | h each |
|---|---|---|---|---|---|
| lower_disc | 1 | 280.1 × 268.7 × 14.1 | TOP DOWN on the bed (puck face flat), ribs up; csk = 45° bed cones | 105 | 2.8 |
| upper_disc | 1 | 280.0 × 266.3 × 12.1 | underside on bed, ribs + boss up, csk on top | 126 | 3.4 |
| hub_gt2_120t | 1 | 80.0 × 80.0 × 36.2 | bottom flange on bed | 31 | 0.9 |
| bearing_spacer | 1 | 112.0 × 112.0 × 1.2 | flat | 5 | 0.2 |
| motor_mount | 1 | 60.0 × 142.0 × 10.0 | t166: top face on the bed, 4 mm end pads up; M5 side holes | 32 | 0.9 |
| stick_spacer_20mm | 4 | 20.0 × 20.0 × 20.0 | t166: M5 through, between coplanar stick and lower disc | 4 | 0.2 |
| weigh_pad | 2 | 94.1 × 94.1 × 8.0 | cap face on bed; t146 Ø94, 1.5 mm cone gap, t137 relief, heads recessed 3 mm | 23 | 0.7 |
| station_plug | 4 | 96.1 × 96.1 × 8.1 | lid face on bed, hollow up; unchanged Ø96 | 23 | 0.7 |
| cell_spacer_4mm | 4 | 24.0 × 12.7 × 4.0 | flat, default in the assembly (8 more if all 6 stations weighed) | 1 | 0.1 |
| cell_spacer_5mm | 4 | 24.0 × 12.7 × 5.0 | optional 5 mm shim, same footprint | 1 | 0.1 |
| pump_wall | 1 | 288.0 × 128.0 × 8.0 | t165: wall on the bed, FRONT (flange) face up, no supports | 114 | 3.1 |
| mosfet_carrier | 2 | 84.0 × 76.0 × 11.0 | t163: plate on the bed, board face up (print one mirrored) | 23 | 0.7 |
| dispense_arm | 1 | 68.0 × 181.0 × 40.0 | arm on bed, ear + gussets up | 45 | 1.3 |
| dispense_head | 1 | 62.4 × 62.3 × 26.3 | flange on bed, drip tips up | 21 | 0.6 |
| puck_cylinder_v24 | 6 | 90.0 × 90.0 × 35.5 | original v24 STEP, unchanged | 62 | 1.7 |
| **Total** | | | | **≈1059 g** | **≈30.6 h** |

Without the 6 pucks: ≈687 g, ≈20.4 h. The electronics box is no longer in this list (it comes later).

**Print check:** every part prints with no supports and fits the 290 mm limit. No teardrops: all small holes are round.

**What changed in t163:** `pump_tray` is replaced by `pump_wall` + `mosfet_carrier` (new STEP files). Nothing already printed (hub, a weigh pad, lower disc) is affected.

## Checks (`run_log.txt`)
137 solids, **no unexpected overlaps**. 42 expected contacts (screws in taps/threads/T-nuts, cups in wells, pulley on the shaft). Key clearances (mm):
| Clearance | mm |
|---|---|
| Cross-stick overlap on the rails (each end) | 10 |
| Side rails vs lower disc (rim above the rail inner face) | 14 |
| Side rails vs nearest cell / belt-pulley-hub | 33.6 / 70.2 |
| Motor mount vs side rail | 48.2 |
| Front tie vs cups / lower disc | 31.5 / 14 |
| Reserved zones overlapping any frame or turntable part | 0 mm³ |
| Every keep-out inside its zone (min margin after walls and lid) | 0.6 |
| Low part vs lower disc / cells / motor mount / sticks | 24.4 |
| Tall part vs lower disc | 78.7 |
| Pump wall vs uprights (x) / vs bottles | 6 / 57 |
| Pump heads + barbs vs bottles | 23 |
| Highest pump part below bottle tops / below full-bottle liquid | 72 / 7 |
| Pumps vs dispense bridge / arm | 23 / 13.8 |
| Big motors vs shelf beams / little motors vs shelf beams | 3.45 / 5.5 |
| Pumps vs electronics zone T | 5.0 |
| MOSFET carrier vs frame (beams, bridge, rails) / vs bottles | 20 / 49 |
| Head tip gap / tips to cup rim | 1.07 / 10 |
| Dispense tip vs full-bottle liquid | −23 (siphon note, section 3) |

Frozen parts re-exported this run (STEP volumes identical to the t135 backup): lower and upper disc, hub, bearing spacer, motor mount, weigh pad, plug, cell spacer, puck, dispense arm, dispense head. Changed: pump tray replaced by the pump wall + MOSFET carriers. Removed: the box trays, lids and hold-down bar.

## Hardware (not ordered, per "hold off on the screws")
| Item | Qty | Use |
|---|---|---|
| M4×16 flat | 8 | bearing outer 4, pad (loaded end) 4 |
| M4×20 flat | 8 | bearing inner 4, cell fixed end 4 (+8 per extra station, still M4×20) |
| M3×20 button | 6 | hub |
| M3×10 button | 4 | motor |
| M3×16 button | 1 | dispense head |
| M3×10 button | 24 | pump flanges (16 big, 8 little), t163 |
| M3×8 button | 4 | MOSFET modules (2 each), t163 |
| M5×32 flat | 4 | lower disc → 20 mm spacers → stick T-nuts (t166, was M5×12) |
| M5×12 button | 4 | motor mount → stick inner T-slots (t166, was M5×16 flat from below) |
| M5×12 button | 12 | pump wall 4 + MOSFET carriers 8, t163 |
| M5×8 button | 84 | 42 brackets |
| M5×12 button | 2 | dispense arm |
| 2020 / 2040 T-nuts (M5) | **106** (+ about 4 later for the box) | 84 brackets + 4 disc + 4 mount + 4 pump wall + 8 MOSFET carriers + 2 arm |
| 2020 corner brackets | **42** | frame |
| GT2 6 mm loop 272–288 (280 design) | 1 | check Jim's loops |

Screws for the electronics boards, the box and its fasteners are counted when the box is designed. Not ordered: duckbill check valves (8, recommended), blade fuses and Wago 221 (in the BOM), HX711 modules, a 12→24 V boost converter for the Octopus logic input.

## Drive assembly (t138)

![Drive assembly, six steps](renders/assembly_drive.png)

Do this after the lower disc is on the two cross sticks (4 × M5×12 into T-nuts at ±45, ±81). Screws and engagement below are taken from the CAD.

1. **20T pulley and motor on the mount.** Slide the pulley onto the NEMA17 D-shaft so its 6 mm tooth band is at z 105–111, level with the hub's 120T band (the pulley's lower flange sits at z 97–105, the upper flange at z 111–112). Tighten the grub screw on the shaft flat. Bolt the motor on with **4 × M3×10 button**, from the top of the 6 mm plate, through the 30/31 mm slots, 4 mm into the motor.
2. **Mount under the cross sticks.** From below, **4 × M5×16 flat**, flush, through the mount's ±5 mm tension slots, into T-nuts in the sticks' bottom slots (2 per stick, 15 mm either side of the motor centre). Leave them snug until the belt is tensioned. The motor hangs under the sticks; the pulley stands up between them.
3. **Hub to the upper disc (on the bench).** **6 × M3×20 button**, from the top of the Ø112 × 7 mm boss, through 11 mm of boss + disc, 9 mm into the hub's Ø2.9 × 12 taps. The hub seats on the underside of the upper disc. The 120T band will sit at z 105–111, under the lower disc, once the stack is in the machine.
4. **TamBee bearing on the lower disc.** Sit the bearing on the lower disc, centred on the Ø115 hole. **4 × M4×16 flat**, from the top, through the outer ring (PCD 127), 6 mm into the lower disc's Ø3.9 × 6.5 blind holes (1.5 mm floor).
5. **Spacer, upper disc and inner-ring screws.** Drop the 1.2 mm bearing spacer on the inner ring, then lower the upper disc + hub onto it (the hub slides down through the bearing bore and the lower disc's centre hole). From below, through that hole: **4 × M4×20 flat**, up through the inner ring (PCD 100) and the spacer, 8.8 mm into the upper disc's Ø3.9 × 9.5 blind holes (4 mm plate + 7 mm boss).
6. **Belt and tension.** Loop a 6 mm GT2 belt around the 120T hub band and the 20T pulley (both tooth bands at z 105–111). Slide the mount along the ±5 mm slots — move the motor away from the hub to tighten. A light thumb press on the long span (~62 mm) should deflect the belt about 1–2 mm. Don't over-tension: the 120T teeth are printed. Then tighten the 4 × M5.

### Making a 280 mm loop from open belt stock
The design is a **closed 6 mm GT2 loop of 280 mm pitch length (140 teeth)**. The tension slots will accept a 272–288 mm loop. A ready-made closed loop is the better option, because a clip joint does not like wrapping around a 20T pulley.

If you are cutting open / by-the-metre belt:
1. Count **140 teeth** and cut in the valley between teeth (a clean, square cut).
2. The best join for this drive is a **welded or fused splice** (a GT2 belt welder, or carefully melted ends) so the joint is almost as thin as the belt and can run on the 20T pulley.
3. A metal zipper / clip joiner will work only if you park the clip on the 120T hub (the large radius) and never let it wrap around the 20T. Super-gluing a 1–2 tooth overlap is a last resort: it is lumpy and weaker.
4. Check the length on the machine before you join: drape the cut belt around the hub and the pulley with the mount at its design centre (C 61.8 mm). It should meet tooth-to-tooth with a little slack for the slots to take up.

## Drive, centre support, expansion holes
These are the same as t110:
- 120T GT2 printed on the hub, 6:1, C 61.8, ±5 mm tension slots
- motor mount with 30/31 mm M3 slots
- 12 × M4 countersunk on PCD 260 as 6 pairs at the web centres ±4°: 4, 56, 64, 116, 124, 176, 184, 236, 244, 296, 304, 356°

Countersink faces:
- **Upper disc:** top (as printed: up).
- **Lower disc:** top. As printed this is the bed face, so the cones are small 45° bed overhangs, which Jim accepted.

**Torque:** ≈0.84 N·m (≈1.0 crossing the gap ring) at the disc. The motor needs ≈0.16–0.19 N·m vs ≈0.27 N·m running, a 1.5–2× margin.

## To confirm with Jim
1. **Stock:** confirm the 2 × 2040×400 and 4 × 2020×80 are still owned (the 2 × 360 are not needed). The frame needs 2 × 400, 7 × 300.
2. **Rail clearance:** the lower disc's rim sits directly over the rails' inner faces (14 mm gap). OK?
3. **Box:** a stepped box 280 wide × 163 deep, 124 tall at the rear (PSU on edge) and 70 tall at the front. OK to design it to this envelope?
4. **MOSFET boards and pumps (t163):** the board's real size and hole spacing (assumed 56 × 50, holes 33 apart), and the pump body dimensions (flange, head, motor length, barb positions) are assumed from photos. The hole patterns are Jim's.
5. **Octopus:** its 12→24 V boost converter and A4988 driver heatsinks are reserved. Check the converter's size.
6. **Belt:** do you have a closed 280 mm (or 272–288 mm) 6 mm GT2 loop, or open / by-the-metre stock to join?
