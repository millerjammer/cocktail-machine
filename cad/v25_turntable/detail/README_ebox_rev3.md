# Electronics box rev3 (t188): rev2 book box with the HOMELYLIFE EA120-12V pump converter

Script: `ebox_rev3.py` (`/tmp/cqenv/bin/python ebox_rev3.py`, about 15 min; `ebox_rev3_closeup.py` makes the cradle close-ups; rev2 script kept as `ebox_rev2.py` in the repo). STEPs in `step/`, renders in `renders/ebox_*.png`, estimates in `ebox_print_estimates.csv`.

## Size and mounting
- Outside: 276 wide x 217.5 tall x 120 deep (128 deep over the latch buttons). Box x ±138, y 150 to 270, z 1 to 218.5.
- Bolted to the FRONT faces of the rear tie (z 90 slot) and the front pump-shelf beam (z 160 slot) with 4 x M5x12 button screws and 2020 T-nuts.
- Clearances: dispense arm 3.1, side rails / uprights 12, pumps 6, cups 32, discs 22.9, cells 21, HX711 hoods 33. Lid sweep 0 to 90° leaves at least 0.5 mm everywhere (closest is the box's own hinge). Fully open, the lid is 2.5 mm above the table.
- The little-pump outlet tubes now run in a lane on the −x side of the box: 3.5 mm from the box, 2 mm from the frame, 0.5 mm from neighbouring pumps.

## Layout
- Fixed half, top: BOSYTRO 24 V 480 W PSU standing on its long edge behind a screwed, vented cover. The 3-in-1 IEC inlet (C14 + switch + fuse) is in the +x side wall. A 24 to 6 V servo regulator sits in the gap at the PSU's +x end, in a printed cradle held with a zip tie.
- Fixed half, bottom: Octopus V1.1 on 10 mm floor bosses; HOMELYLIFE EA120-12V (24 to 12 V, 10 A) in its floor cradle, 24 to 5 V buck and the DC bus strip on the floor; 2 MOSFET boards, the 4-way fuse block and the HX711 junction on the back wall.
- Lid (drops flat): Pi 4/5 (USB-A at the +x end, microSD at the −x end), PCA9685, USC02A Micro Maestro, and a spare M3 grid. All of them sit on printed pegs, so no M2/M2.5 screws.

## t175 boards (from real sources)
- PCA9685 (Adafruit 815 layout): 62.23 x 25.4 mm board, 4 x Ø2.5 holes on 55.88 x 19.05 centres, 3.17 / 3.18 mm in from the edges. The lid has Ø2.2 pegs on 3 mm standoffs. The servo header row is along the bottom long edge and the V+ terminal is at the top centre. Wiring: I²C SDA GPIO2 (pin 3), SCL GPIO3 (pin 5), VCC 3.3 V, GND, address 0x40. V+ comes from the 6 V regulator.
- USC02A is Pololu's PCB code for the Micro Maestro 6-channel USB servo controller (items 1350/1351): 21.6 x 31.2 x 4.2 mm, 2 x Ø2.18 holes at (2.5, 28.7) and (19.1, 13.3) mm from the bottom-left corner, mini-USB at the top. The lid has Ø1.9 pegs. Wiring: mini-USB to Pi USB-A #2; 6 V to the servo power pins. With the VSRV=VIN jumper in place, the logic also runs on 6 V (VIN range is 5 to 16 V).

## rev3 change: 24 to 12 V pump converter = HOMELYLIFE EA120-12V (Amazon B07V6X6L89)
- Module: 18-32 V in, 12 V 10 A / 120 W out, body 46 x 32 x 18 mm, screw terminals (in at one end, out at the other). Make sure the listing variant is the **10 A** one (there is also a 5 A version).
- No mounting-hole pattern is published, so it is held by its **body** (no guessed holes):
  - two 3 mm side rails, 14 mm high, 32.5 mm apart, run along y from the back plate (they print as vertical walls), each with two airflow windows;
  - two 45 degree rest ribs, 3 mm high, under the body ends; the tunnel between them lets one zip tie (up to 3.6 mm wide) go under the module and out through a 5 mm window in each rail, then over the top of the body;
  - two 45 degree back stops at the +y end (against the back wall) so it cannot slide back; two 6 x 24 mm vent slots through the floor under the body;
  - terminal ends face the front and the back wall (12 mm clear toward the back-wall pump-wire slot).
  Module position: centre x 69, y 206 to 252 on the floor of the lower compartment (the old 72 x 55 buck space was x 33-105, y 203-258).
- Nothing else moved: the box is still 276 x 217.5 x 120. Four floor bosses (old buck ears) are gone, replaced by the cradle, so ebox_body is +4 g / +0.1 h.
- Wiring: F2 in the 4-way block is now **7.5 A** on the 24 V input of the EA120 (about 5.5 A at full load). Add a **10 A inline blade fuse** on the +12 V output lead to the two MOSFET boards (new fuse + holder, not in the box print). All 8 pumps on at once is about 7.6 A (4 x 1.5 A big + 4 x 0.4 A small, check labels), and one reviewer measured the module holding about 7.5 A (90 W) for long stretches, so keep 2-3 big pumps at a time or change to a 20 A converter later (needs a bigger cradle).

## BOM delta (rev2 to rev3)
- Remove: 24 to 12 V 20 A buck (72 x 55 mm class).
- Add: 1 x HOMELYLIFE EA120-12V 24 V to 12 V 10 A (B07V6X6L89); 1 x zip tie (about 3.6 x 150 mm); 1 x 10 A ATC inline fuse holder + 10 A blade fuse; 1 x 7.5 A blade fuse in place of the 15 A at F2.
- Printed parts: unchanged list (ebox_body, ebox_lid, ebox_psu_cover, ebox_latch x 2); see ebox_print_estimates.csv.
