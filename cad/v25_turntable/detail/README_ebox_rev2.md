# Electronics box rev2 (t174 / t175, COC-23): book box, bottom hinge

Script: `ebox_rev2.py` (`/tmp/cqenv/bin/python ebox_rev2.py`, about 5 min). STEPs in `step/`, renders in `renders/ebox_*.png`, estimates in `ebox_print_estimates.csv`.

## Size and mounting
- Outside: 276 wide x 217.5 tall x 120 deep (128 deep over the latch buttons). Box x ±138, y 150 to 270, z 1 to 218.5.
- Bolted to the FRONT faces of the rear tie (z 90 slot) and the front pump-shelf beam (z 160 slot) with 4 x M5x12 button screws and 2020 T-nuts.
- Clearances: dispense arm 3.1, side rails / uprights 12, pumps 6, cups 32, discs 22.9, cells 21, HX711 hoods 33. Lid sweep 0 to 90° leaves at least 0.5 mm everywhere (closest is the box's own hinge). Fully open, the lid is 2.5 mm above the table.
- The little-pump outlet tubes now run in a lane on the −x side of the box: 3.5 mm from the box, 2 mm from the frame, 0.5 mm from neighbouring pumps.

## Layout
- Fixed half, top: BOSYTRO 24 V 480 W PSU standing on its long edge behind a screwed, vented cover. The 3-in-1 IEC inlet (C14 + switch + fuse) is in the +x side wall. A 24 to 6 V servo regulator sits in the gap at the PSU's +x end, in a printed cradle held with a zip tie.
- Fixed half, bottom: Octopus V1.1 on 10 mm floor bosses; 24 to 12 V buck, 24 to 5 V buck and the DC bus strip on the floor; 2 MOSFET boards, the 4-way fuse block and the HX711 junction on the back wall.
- Lid (drops flat): Pi 4/5 (USB-A at the +x end, microSD at the −x end), PCA9685, USC02A Micro Maestro, and a spare M3 grid. All of them sit on printed pegs, so no M2/M2.5 screws.

## t175 boards (from real sources)
- PCA9685 (Adafruit 815 layout): 62.23 x 25.4 mm board, 4 x Ø2.5 holes on 55.88 x 19.05 centres, 3.17 / 3.18 mm in from the edges. The lid has Ø2.2 pegs on 3 mm standoffs. The servo header row is along the bottom long edge and the V+ terminal is at the top centre. Wiring: I²C SDA GPIO2 (pin 3), SCL GPIO3 (pin 5), VCC 3.3 V, GND, address 0x40. V+ comes from the 6 V regulator.
- USC02A is Pololu's PCB code for the Micro Maestro 6-channel USB servo controller (items 1350/1351): 21.6 x 31.2 x 4.2 mm, 2 x Ø2.18 holes at (2.5, 28.7) and (19.1, 13.3) mm from the bottom-left corner, mini-USB at the top. The lid has Ø1.9 pegs. Wiring: mini-USB to Pi USB-A #2; 6 V to the servo power pins. With the VSRV=VIN jumper in place, the logic also runs on 6 V (VIN range is 5 to 16 V).
