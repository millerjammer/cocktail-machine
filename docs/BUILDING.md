# Building the cocktail machine (for makers)

This is the v25 design: a flat six-puck turntable, eight peristaltic pumps, weighed pours and an optional spin-mix station.
It is a **big** build: roughly 53 hours of printing and a pile of 2020 extrusion. You should be comfortable with a 3D printer, M3/M4/M5 hardware, 12 V wiring, flashing firmware and a Raspberry Pi.

> **How trustworthy is this document?** It is assembled from the CAD notes, the software configuration and the firmware notes in this repo.
> Where the sources did not record a number (a part number, a quantity, a length) it says **TODO** rather than guessing.
> Some CAD notes say "not ordered" or "assumed"; those are repeated here. Treat the list as the author's as-built record, and check measurements against **your** parts before you print or cut anything.
> Photos and build notes from the author's garage: _TODO: add_.

Contents: [1 Overview](#1-overview) · [2 Bill of materials](#2-bill-of-materials) · [3 Printing](#3-printing) · [4 Assembly order](#4-assembly-order) · [5 Wiring](#5-wiring) · [6 Firmware](#6-firmware-flash-the-octopus) · [7 Raspberry Pi](#7-raspberry-pi-install) · [8 Calibration](#8-first-power-up-and-calibration)

## 1. Overview

```
 Phone ──Wi-Fi──► Raspberry Pi (hostname "cocktails", FastAPI app, SQLite)
                    │  I²C ──► PCA9685 ─ ch 0..7 ─► 2 × 4-ch MOSFET boards ─► 8 pumps
                    │                  └ ch 15 ──► spin-arm servo
                    │  GPIO ─► HX711 "S" (load/pickup) and HX711 "N" (pour)  [up to 6 stations fitted]
                    └  UART (TFT header) ─► BTT Octopus V1.1 + Marlin 2.1.x
                                              ├ MOTOR0 (X) ─► 17HS4401 turntable, 20T → 120T GT2 (6:1)
                                              ├ MOTOR1 (Y) ─► 17HE08 spin wheel at station B
                                              └ X-STOP    ◄─ homing switch
```

Stations, counter-clockwise seen from above, from the front: **S** (0, front: load and pickup) · **D** · **A** · **N** (pour, under the fixed nozzle) · **B** (spin-mix) · **C**. There is one puck at every station, so at most six drinks can be on the table.

## 2. Bill of materials

### 2.1 Printed parts

Everything printable is listed with quantity, material, estimated mass/time, bed orientation and generator script in **[`mechanical/README.md`](../mechanical/README.md)** (STEP files, one folder per assembly).
Totals from those estimates (PETG unless noted): about **1.8 kg** and **53 h** for the parts that have an estimate, plus about 14 g / 2.9 h of TPU for the 18 puck fingers, plus about 240 g / 6.3 h if you print the optional lid cover. The pour head and the homing stick have no estimate yet. The estimates are from the CAD scripts' estimator, not a slicer.

### 2.2 Aluminium extrusion (2020 and 2040, M5 T-slot)

| Item | Qty | Notes |
|---|---|---|
| 2020 × 400 mm | 2 | side rails |
| 2020 × 300 mm | 7 | front tie, rear tie, 2 cross sticks, 2 shelf beams, dispense bridge |
| 2040 × 400 mm | 2 | rear uprights |
| 2020 × 80 mm | 4 | legs |
| 2020 × 300 mm, support for the electronics box | **TODO** | the notes do not say whether this is one of the seven above |
| 2020 corner brackets | 42 | each with 2 × M5×8 button screws and 2 T-nuts |
| M5 T-nuts (drop-in / roll-in) | about 106 for the frame and its mounts per the CAD notes (84 brackets + 4 lower disc + 4 motor mount + 4 pump wall + 8 MOSFET carriers + 2 for the nozzle arm / pour head), **plus** 12 for the HX711 hoods, 2 for the spin base and 3 for the electronics box | **TODO:** the 106 figure is from an older revision; recount for your build |

### 2.3 Fasteners (counts from the CAD notes; metric, M3 / M4 / M5 only)

| Where | Qty | Screw |
|---|---|---|
| Frame brackets | 84 | M5×8 button |
| Lower disc to 20 mm spacers to cross sticks | 4 | M5×32 flat-head |
| Turntable motor mount to sticks | 4 | M5×12 button |
| Motor to mount | 4 | M3×10 button |
| Bearing outer ring to lower disc | 4 | M4×16 flat-head |
| Bearing inner ring to upper disc (through spacer) | 4 | M4×20 flat-head |
| Hub to upper disc | 6 | M3×20 button |
| Load cell, loaded end through the weigh pad (per weighed station: 2) | 4 for S and N | M4×16 flat-head |
| Load cell, fixed end through the lower disc (per weighed station: 2) | 4 for S and N | M4×20 flat-head |
| Pumps to pump wall | 24 | M3×10 button |
| Pump wall to rear shelf beam | 4 | M5×12 button |
| MOSFET boards to carriers | 4 | M3×8 button |
| MOSFET carriers to uprights | 8 | M5×12 button |
| HX711 hoods to side rails | 12 | M5×12 button |
| Pour head to dispense bridge | 2 (+ washers) | M5×16 |
| Pour head tube set screws | 7 | M3, length **TODO** |
| Pucks (ring to base) | 18 | M3×6 low-head cap screw, DIN 7984 |
| Electronics box upper to lower | 5 | M4×35 |
| Electronics box to its 2020 support | 3 (+ washers) | M5×16 button |
| Homing stick to rail | 2 | M5, length **TODO** (slot M5; the notes say M5 in the rail's T-slot) |
| Limit switch to the stick standoffs | 2 | M3×12 |
| Homing trigger screw in the hub flange | 1 | M3×16 (from the earlier bracket design; confirm) |
| Spin station | see [`mechanical/spin_station/README.md`](../mechanical/spin_station/README.md) | M5, M4, M3 |

### 2.4 Purchased mechanical parts

| Item | Qty | Notes |
|---|---|---|
| 6-inch lazy-susan bearing ("TamBee") | 1 | Ø140 × 10 mm, **89 mm bore**, 4 outer holes on a 127 mm PCD, 4 inner holes on a 100 mm PCD (M4) |
| GT2 pulley, 20T, 6 mm belt, 5 mm bore | 1 | on the turntable motor shaft (the hub is the 120T side) |
| GT2 closed loop, 6 mm wide, 280 mm pitch (140 teeth) | 1 | slots take 272 to 288 mm |
| NEMA 17 stepper 17HS4401 (1.8°, 1.7 A) | 1 | turntable |
| Bar-type load cell, M4 holes, about 75 to 80 × 12.7 mm | 2 (up to 6) | **TODO:** the notes mention both 1 kg 75 × 12.7 mm cells and a TAL220-style 5 kg 80 × 12.7 × 12.7 mm bar; pick one and measure it before printing the pad |
| Grip fingers | 18 | printed in TPU 95A (see mechanical README) |

### 2.5 Pumps and fluid

| Item | Qty | Notes |
|---|---|---|
| Big peristaltic pump, INTLLAB DP-520-460 class (170 to 460 mL/min), 4 mounting holes 55.9 × 37.1 mm | 4 | seeded at 5.5 ml/s in the config |
| Little peristaltic pump, INTLLAB DP-DIY-35 class (3 × 5 mm tube), 2 holes 48.9 mm apart | 4 | seeded at 1.2 to 1.5 ml/s |
| 4-channel opto-isolated MOSFET module (YYNMOS-4 class, 3.7 to 27 V, 10 A per channel) | 2 | **board hole spacing is an assumption**, measure yours |
| Silicone tube, 3 × 5 mm | **TODO** length | about 0.5 m per outlet plus inlets 0.1 to 0.3 m each |
| Barbed reducers, about 8 mm to 3 × 5 mm | 4 (big pumps) | big pumps take about 8 mm OD hose |
| Duckbill check valves | 8 | recommended in the notes |
| Stainless outlet tubes for the pour head | 4 × 6 mm OD and 4 × 4 mm OD | length **TODO** |
| Bottles | 8 | the CAD assumes about Ø80 mm bottles |

### 2.6 Electronics

| Item | Qty | Notes |
|---|---|---|
| Raspberry Pi 4 or 5, microSD, hostname `cocktails` | 1 | |
| BTT Octopus V1.1 (STM32F446) | 1 | |
| A4988 stepper driver + heatsink | 2 | turntable (X) and spin wheel (Y); 1/16 microstepping via the three MS jumpers |
| PCA9685 16-channel PWM board (I²C 0x40) | 1 | pumps on ch 0 to 7, servo on ch 15 |
| HX711 load-cell amplifier | 2 (up to 6) | |
| Servo, MG996R class | 1 | parks the spin arm (optional with the spin station) |
| Pancake NEMA 17 (17HE08, 42 × 42 × 23 mm, 5 mm D shaft) | 1 | spin wheel (optional) |
| Limit switch for homing | 1 | |
| Power supply | 1 | **TODO:** the CAD notes name a "BOSYTRO ES-12V-480W" (12 V, 40 A); another note says 24 V. Pumps are 12 V class. Confirm yours |
| 12 V to 24 V boost converter | 1 if your supply is 12 V | the Octopus logic input needs more than about 14.1 V |
| 5 V buck converter (Pi) and 6 V buck (servo) | 1 + 1 | see `docs/WIRING.md` |
| Fuses, Wago connectors, 10 A inline blade fuse on the pump rail | **TODO** | |
| Optional: MCP23017 (I²C 0x20) with a POUR button and LED | 1 | the shipped config reads the button on GPB0 and drives the LED on GPB1 |
| Optional: hardware normally-closed e-stop in the motor and pump supplies | 1 | recommended |
| Optional: iPad for the kiosk page | 1 | |

## 3. Printing

* **Printer:** Creality K1 Max (build volume 300 mm); every printed part is 290 mm or smaller in X and Y (the biggest are the two Ø280 discs and the 288 mm pump wall). The 280 × 221.5 mm lid cover also fits.
* **Material:** PETG for structure; TPU 95A for the puck fingers. The estimates assume PETG, 3 walls, 15 % gyroid, 0.2 mm layers.
* **Orientation:** the STEP files are in print orientation (each part's README line gives the bed face). All parts print **without supports**.
* **Holes:** small horizontal holes are modelled round (no teardrops); the K1 Max bridges them.
* **No nuts in plastic joints.** One side gets a clearance hole, the other an undersized hole that the machine screw self-taps into:

| Screw | Clearance hole | Self-tap hole |
|---|---|---|
| M3 | 3.4 mm | 2.9 mm |
| M4 | 4.5 mm | 3.9 mm |
| M5 | 5.5 mm | 4.9 mm |

  The only nuts are 2020 T-nuts. Horizontal M5 holes may print a little oval; ream them to 5.5 mm if needed.
* **Mirrored parts:** `hx711_hood` ×6 (print 3, mirror 3 in the slicer) and `mosfet_carrier` ×2 (print one mirrored).
* **Fit-check first:** print one puck and one weigh pad before the big parts and check them against your cup and load cell.
* No STL files are included; slicers that do not read STEP can use `mechanical/tools/step_to_stl.py`.

## 4. Assembly order

1. **Frame** ([`mechanical/frame/README.md`](../mechanical/frame/README.md)): rails, ties, legs, cross sticks, uprights, shelf beams, dispense bridge. Square it up and leave the cross-stick screws snug.
2. **Lower disc** on its four 20 mm spacers on the cross sticks.
3. **Weigh stations:** load cells with 4 mm spacers under both ends, weigh pads at S and N, plugs at the other four stations.
4. **Drive:** pulley and motor on the motor mount (mount under the sticks), bearing on the lower disc, bearing spacer, upper disc with hub, belt and tension (details in [`mechanical/turntable/README.md`](../mechanical/turntable/README.md)).
5. **Pucks:** assemble six (ring + base + 3 × M3×6 from below, TPU fingers pressed into the dovetails) and drop them in the pockets.
6. **Pumps:** screw the pumps to the pump wall *on the bench* (the screws are hard to reach once it is up), then hang the wall on the rear shelf beam. Bottles stand behind the machine (in the CAD the bottle fronts are 33 mm behind the longest assumed pump motor; they only sit on the counter, so move them back if your motors are longer).
7. **Pour head** on the dispense bridge, with the eight tubes. Route the eight outlet tubes from the pumps over the bridge to the head.
8. **MOSFET carriers** on the outer faces of the uprights; HX711 hoods on the rails.
9. **Electronics box** between the rails, screwed down from inside to its 2020 support. Wire it (section 5).
10. **Homing stick and switch**, then (optional) the **spin station** at B.

## 5. Wiring

The shipped `software/config/config.yaml` is the source of truth for pin numbers: change them there, not in the code. The block diagram and pin tables are in [`docs/WIRING.md`](WIRING.md). **Common ground** is mandatory between the supply, the Octopus, the MOSFET boards, the PCA9685, every HX711 and the Pi.

| Function | Connection |
|---|---|
| Pumps 1 to 8 | PCA9685 channels **0 to 7** (config names them `pca:0` to `pca:7`), each driving one MOSFET-board input; board V+ from the pump supply; pump on the channel's OUT terminals |
| Spin-arm servo | PCA9685 channel **15** (servo supply on a 6 V regulator, not the pump rail) |
| PCA9685 | I²C bus 1 (Pi GPIO 2 / 3), address 0x40, 50 Hz (one frequency for the whole chip, set by the servo) |
| HX711 **S** (load / pickup) | in the shipped config: DOUT GPIO **20**, SCK GPIO **21** |
| HX711 **N** (pour) | in the shipped config: DOUT GPIO **5**, SCK GPIO **6** |
| HX711 spares (D, A, B, C) | GPIO 12/13, 16/19, 22/23, 24/25 (disabled in the config) |
| Octopus ↔ Pi | UART: Octopus TFT header **TX (PA9)** to Pi pin 10 (GPIO15 RXD), Octopus **RX (PA10)** to Pi pin 8 (GPIO14 TXD), GND to GND; 250000 baud, `/dev/serial0`. USB-C still works (`port: auto`) |
| Turntable motor | Octopus MOTOR0 (X), A4988, 1/16 microstepping, Vref about 0.8 V for 1.0 A with 0.1 Ω sense resistors (check your modules' marking) |
| Spin motor | Octopus MOTOR1 (Y), A4988, about 70 % of the motor rating |
| Homing switch | Octopus X-STOP (PG6), active low (Marlin's pull-up is enabled); **remove all DIAG jumpers** on the Octopus |
| Optional POUR button / LED | MCP23017 @0x20, GPB0 (button to ground) and GPB1 (LED) |

Notes:

* In the author's machine the two HX711 boards are wired crosswise to their labels (the one wired as "N" sits under station S and the other way round), so the config swaps the **GPIO pins**, not the stations. If you wire S and N the obvious way, swap the `dout_gpio` / `sck_gpio` values in the `scales:` list. The Admin → Scales tab shows both pin pairs.
* The Octopus logic input needs more than about 14.1 V; power the motor inputs from the 12 V supply and the logic input from a 12 to 24 V boost converter (or power it from USB while bench testing).
* The Pi can be powered from the Octopus J26 header: use short 24 AWG or thicker wire. A thin or long 5 V lead can brown the Pi out; check `vcgencmd get_throttled` (should be `0x0`).
* Is a 3.3 V PCA9685 output enough for the MOSFET boards? The listing for the YYNMOS-4 class says 3 to 20 V trigger, but one review reports weak switching at 3.3 V. **Bench-test one channel first**; if the FET runs warm, drive the inputs from 5 V or add a buffer. Add a flyback diode across each pump if the board has none.
* The 8 pumps together can draw about 7.6 A (4 × 1.5 A big + 4 × 0.4 A little per the CAD notes: **check your labels**). Fuse the pump rail.

## 6. Firmware: flash the Octopus

The Marlin tree is in [millerjammer/cocktail-machine-marlin](https://github.com/millerjammer/cocktail-machine-marlin) (Marlin 2.1.2.10, board `BOARD_BTT_OCTOPUS_V1_1`, PlatformIO env `STM32F446ZE_btt`, A4988 drivers, no extruders, X in degrees, EMERGENCY_PARSER on, `SERIAL_PORT_2 1` for the UART link). Settings and the safety model are in [`firmware/README.md`](../firmware/README.md).

1. **Install the A4988s** with the power off, in STEP/DIR mode with MS1, MS2 and MS3 jumpers fitted (1/16) and the SLP to RST jumper fitted. Heatsink on each chip. Set Vref **before** you connect a motor.
2. **Build** (PlatformIO, VS Code or `pip install platformio`): open the firmware repo and run `pio run -e STM32F446ZE_btt`; the output is `.pio/build/STM32F446ZE_btt/firmware.bin` (about 83 KB). Or download a prebuilt `firmware.bin` from the repo's Releases page.
3. **Flash:** FAT32 microSD, copy `firmware.bin` to the root with exactly that name, put the card in the Octopus, power-cycle. After about 10 s the file is renamed `FIRMWARE.CUR`: it flashed. Then send `M502` and `M500` once.
4. **Check** (service stopped): `python3 -m serial.tools.miniterm /dev/serial0 250000`:
   * `M115` shows `MACHINE_TYPE:Cocktail v25`
   * `M119` shows `x_min: open`, and `TRIGGERED` when the switch is pressed (if backwards, flip `X_MIN_ENDSTOP_HIT_STATE`)
   * `M17`, `G91`, `G1 X10 F600`: the table turns 10° **counter-clockwise** seen from above (if clockwise, flip `INVERT_X_DIR` or the motor plug)
   * `G28 X` finds the switch.
5. The app sends its own step counts on every connect (`M92 X53.3333 …` for the 6:1 drive, `M92 Y8.8889 …` for the spin wheel), so the firmware's built-in defaults for X and Y steps do not matter. The steps per degree for your ratio are also editable in Admin → Turntable.

**TODO:** the firmware repo's README is partly out of date relative to the software (it still describes Y as a spare axis and says "no homing by default" in one place). The software expects Y as the spin wheel and X homing against the X-STOP switch with a 12° back-off. Check `Marlin/Configuration.h` of the build you flash: `USE_XMIN_PLUG`, `X_HOME_DIR -1`, `NUM_M106_FANS`, `SERIAL_PORT_2 1`.

## 7. Raspberry Pi install

1. Raspberry Pi OS (Bookworm or newer; the app supports a Pi 4 or a Pi 5), SSH on, hostname `cocktails` (optional).
2. **UART:** `sudo raspi-config` → Interface Options → Serial Port → login shell **No**, serial hardware **Yes**. Add `dtoverlay=disable-bt` to `/boot/firmware/config.txt`. Reboot. `/dev/serial0` is now the full PL011 UART.
3. Clone and install (the installer enables I²C, installs system packages, creates `/opt/cocktail/venv` and the systemd service):

```bash
git clone https://github.com/millerjammer/cocktail-machine.git ~/cocktail-machine
cd ~/cocktail-machine/software && sudo bash deploy/install.sh
```

   (The repo is private; clone with whatever GitHub access you use.)
4. To update later (this is the command to use every time):

```bash
cd ~/cocktail-machine && git pull && cd software && sudo bash deploy/install.sh && sudo systemctl restart cocktail
```

5. Open `http://<pi>:8001/` (admin; default PIN `2468`, **change it**; see [USING.md](USING.md#changing-settings-that-live-in-the-config-file)).
6. Hardware check, with the service stopped: `sudo systemctl stop cocktail`, then `firmware/pin_test.py` (menu: load cells, pumps, servo, Octopus). `scripts/uart_check.py` tests the UART link.
7. Simulator without hardware: `cd software && ./run_sim.sh`.

Logs: `journalctl -u cocktail -f`. All settings that are edited in Admin live in `/var/lib/cocktail/cocktail.db`.

## 8. First power-up and calibration

1. Power the Octopus with **no pump hoses connected** and check the Admin → Octopus tab shows the link. Check the turntable direction and the homing switch (section 6, step 4).
2. **Home**, then jog to station 1 and save the **home offset**, then set each stop's offset (Admin → Turntable). Check the spin arm parks and engages (Admin → Spin-mix).
3. **Scales:** tare with the pad empty, put a known weight on, **Cal**. Then learn each scale's **empty puck** weight (**Use as empty puck**). The shipped value of 103 g is the author's puck.
4. **Pumps:** assign bottles, **Prime**, then **Cal by scale** (or by cup) for every pump, then tune the fast/slow duty and `min_start_duty`.
5. **Resume bar**, order a drink from your phone. See [USING.md](USING.md) for the whole admin tour and troubleshooting.

The first full-machine run is worth doing with water in all eight bottles.
