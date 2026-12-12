# Firmware (v25): BTT Octopus V1.1 running Marlin, driven by the Pi over UART (TFT header) or USB

**v25 split:** the Raspberry Pi runs the app (web UI, scheduler, pumps, scales, servos) and sends G-code to a
**BigTreeTech Octopus V1.1** (STM32F446ZET6) running **Marlin 2.1.x** with **A4988** stepper drivers. The Octopus does
the two steppers, the turntable home sensor and (v25.1) the four small pumps on its PWM fan ports. That's where Marlin is solid: hardware-timed steps, acceleration,
homing to a switch, and an emergency parser that acts mid-move.

| Job | Where | Why |
|---|---|---|
| Turntable 17HS4401 (7.5:1 GT2) | Octopus **MOTOR0 = X** | timed steps + trapezoid accel; homing to the hall sensor on **X-STOP** |
| Spin-mix wheel, pancake 17HE08 | Octopus **MOTOR1 = Y** | fast back-and-forth strokes (G91 G1 Y±…); see "Why Y and not E0" |
| Big pumps 1–4 | Pi → MCP23017 → 1 four-channel MOSFET board | `pumps[].out: "mcp:0"`…`"mcp:3"` |
| Small pumps 5–8 (v25.1) | Octopus **FAN0–FAN3** (PWM, 12 V rail jumper) | `pumps[].out: "fan:0"`…`"fan:3"`; speed = `M106 P<n> S<0-255>` |
| Spin-arm servo | Pi → PCA9685 ch 0 (or Pololu Micro Maestro) | one interface in `cocktail/hw/servo.py` |
| Load cells (up to 6, 2 on by default: S + N) | Pi → HX711s | bit-banged, median filtered |
| E-stop | app → **M410** (EMERGENCY_PARSER) + all outputs off + M18 | optional hardware NC contact on the motor supply |

### Why Y and not E0 for the spin wheel
* **E0 brings extruder machinery we'd have to defeat:** cold-extrusion protection (refuses E moves with no hot hotend),
  `EXTRUDE_MAXLENGTH`, E-only feedrate/retract paths, and E moves count as "printing" (different acceleration). With
  `EXTRUDERS 0` there is no E axis at all, so nothing can heat or "extrude".
* **Y is a plain linear axis:** degrees in, degrees out, its own M92/M203/M201, works in G90/G91 like X, and M114 reports it.
  Soft endstops are off (M211 S0), so it can spin forever in either direction.
* **Socket order:** MOTOR0/MOTOR1 are the first two sockets next to the motor-power input. Wiring is short and obvious.
  Z (MOTOR2) stays defined but empty so stock sanity checks pass.

## Units (1 unit = 1 degree)
| Axis | Motor | Driver / microsteps | Drive | steps/unit | App defaults |
|---|---|---|---|---|---|
| X | 17HS4401 (1.8°, 1.7 A) | A4988, 1/16 (MS1-3 jumpers ON) | 16T → 120T GT2 = 7.5:1 | 200×16×7.5/360 = **66.6667** | 45 °/s cruise, 120 °/s² accel, home 15 °/s |
| Y | 17HE08 pancake (1.8°) | A4988, 1/16 | wheel on the shaft | 200×16/360 = **8.8889** | 170 rpm (1020 °/s), reverse every 1.0 s, 6000 °/s² |

Feedrates in G-code are **units/min** (`G1 X60 F2700` = 60° at 45 °/s). The app sends on every connect:
`M92 X66.6667 · M203 X67.5 · M201 X120 · M211 S0 · G90 · M92 Y8.8889 · M203 Y1530 · M201 Y6000 · M204 P6000 T6000 · M84 S0`.
Change steps/° in **Admin → Turntable** (stored in the app DB, not EEPROM).

**Turntable moves always finish counter-clockwise** (positive X). A reverse move overshoots by `approach_deg` (2°) and comes
back, which takes the belt backlash out. X grows forever; the app re-zeroes it with `G92` once it passes 3600°.
**Homing:** `G28 X` runs CW (−X) at 15 °/s until the hall sensor triggers, backs off 3° and re-touches at 3.75 °/s.
X=0 is station S. Fine-trim each stop in Admin → Turntable (per-stop offsets) and the hall position with "home offset".

## Hardware set-up on the Octopus V1.1
| Item | Setting |
|---|---|
| MOTOR0 (X) | turntable 17HS4401. A4988 with **MS0/MS1/MS2 jumpers all fitted** under the socket (= 1/16) |
| MOTOR1 (Y) | spin 17HE08. A4988, all 3 MS jumpers fitted |
| MOTOR2–7 | empty (no driver) |
| **DIAG jumpers** | **remove them all.** They are for TMC sensorless homing and would tie the driver socket pin to X-STOP |
| X-STOP (PG6) | hall sensor: S = signal, G = GND, V = supply (see below). Active LOW, Marlin's pull-up enabled |
| Motor power | 12 V or 24 V into MOTOR_POWER (A4988 max 35 V). 24 V gives the pancake more top speed |
| TFT header (UART) | Pi GPIO UART: PA9 TX → Pi pin 10 (GPIO15 RX), PA10 RX ← Pi pin 8 (GPIO14 TX), GND. `SERIAL_PORT_2 1`, 250000 baud. App port `/dev/serial0` |
| USB-C | optional, still enabled (`SERIAL_PORT -1`) for debug / a PC. Shows up as `/dev/serial/by-id/usb-Marlin_…` or `…STM32…` (app port `auto` finds it) |
| Fans / heaters | unused unless you move pumps there (see below) |

**A4988 current (Vref): set it before you plug in a motor.** I = Vref / (8 × Rcs). Check the sense resistors on your modules:
R100 (0.1 Ω) → Vref = 0.8 × I; R068 → 0.544 × I; R050 → 0.4 × I.
* Turntable 17HS4401: **1.0 A** (an A4988 without a heatsink fan can't do the 1.7 A rating; the 6:1 belt has plenty of torque).
  Vref ≈ 0.80 V (R100) / 0.54 V (R068).
* Spin 17HE08: about 70 % of its rating (e.g. 0.7 A for a 1.0 A part). Vref ≈ 0.56 V (R100).
* Stick a heatsink on each A4988 and point a fan at them. Holding current is on all evening (`M84 S0`).

**Hall sensor supply:** an A3144 needs **4.5 V min**. If your Octopus endstop **V** pin is 3.3 V (check with a meter, it varies by
board revision), power the hall from the 5 V pin of an unused fan/probe header (or the Pi's 5 V), keep its GND common, and wire
only the signal to X-STOP S. Its open-collector output is pulled up to 3.3 V by the board, so the signal level is safe.
Or use a 3.3 V-rated hall (DRV5032/DRV5023, SS49E-style digital) and power it from V.

### Small pumps on the Octopus fan ports (v25.1)
Pumps 5–8 are on **FAN0–FAN3**, PWM speed-controlled: `M106 P<n> S<1-255>` sets the duty, `M107 P<n>` stops. The app pours
the bulk at each pump's **fast duty**, then the last few ml at its **slow duty** (Admin → Pumps, second row per PWM pump).
Firmware settings (see the deltas):
* `NUM_M106_FANS 4` (Configuration.h): FAN0–FAN3 answer to `M106/M107 P0..P3`.
* `FAN_KICKSTART_TIME 150` ms at `FAN_KICKSTART_POWER 255`: a short full-power kick every time a pump starts from off, so a
  small pump reliably starts even at the slow duty.
* `FAN_MIN_PWM` / `FAN_MAX_PWM` **off**: they rescale S into a sub-range; the app enforces a per-pump *min start duty* instead,
  so S stays linear.
* `FAST_PWM_FAN` + `FAST_PWM_FAN_FREQUENCY 20000`: 20 kHz, above hearing (no whine), gentler on the MOSFET than 31 kHz.
  The STM32 default would be 1 kHz. **Verify after flashing**: on STM32 a fan pin without a hardware PWM timer only switches
  on/off (on at S ≥ 128).
* No auto fan (`E0_AUTO_FAN_PIN` etc.) and no controller fan on FAN0–FAN3.
* `EMERGENCY_PARSER`: M112/M410 act immediately. **M410 does not turn fans off**, so the app sends `M106 P<n> S0`
  (unnumbered) for each fan pump right after M410. Marlin queues M106 (it is not an emergency command) but runs it as soon as
  the move that M410 aborted finishes.

**Pi failure:** if the Pi crashes or the USB cable is pulled while a small pump runs, Marlin keeps the last duty. M85 only
counts moves and halts the board, so it is not a pump watchdog, and there is no host-timeout in Marlin that turns fans off.
Use the hardware NC e-stop in the pump 12 V feed (see `docs/WIRING.md`).

## Build & flash
1. Get Marlin: `git clone -b 2.1.2.5 https://github.com/MarlinFirmware/Marlin` (or `bugfix-2.1.x`). Use VS Code + **PlatformIO**
   (or the "Auto Build Marlin" extension).
2. Start from **stock** `Marlin/Configuration.h` and `Configuration_adv.h` (not a printer example) and apply
   [`marlin/Configuration.h.delta`](marlin/Configuration.h.delta) and [`marlin/Configuration_adv.h.delta`](marlin/Configuration_adv.h.delta).
3. In `platformio.ini` set `default_envs = STM32F446ZE_btt` (the Octopus V1.1 F446 chip; the bootloader sits at 0x8000).
   Build: `pio run -e STM32F446ZE_btt`. Output: `.pio/build/STM32F446ZE_btt/firmware.bin`.
4. Copy `firmware.bin` to the root of a **FAT32 microSD**, put it in the Octopus, power-cycle. After ~10 s the file is renamed
   `FIRMWARE.CUR`, which means it flashed. (No SD? Hold BOOT0, tap RESET and use `dfu-util` / STM32CubeProgrammer at 0x08008000.)
5. Check from the Pi, service stopped: `python3 -m serial.tools.miniterm /dev/ttyACM0 250000`, then
   * `M115` → `FIRMWARE_NAME:Marlin … MACHINE_TYPE:Cocktail v25 … EXTRUDER_COUNT:0`
   * `M119` → `x_min: open`. Hold the magnet at the sensor → `TRIGGERED`. If it's backwards, flip `X_MIN_ENDSTOP_HIT_STATE`.
   * `M17`, `G91`, `G1 X10 F600` → the table turns **10° counter-clockwise seen from above**. If it turns CW,
     flip `INVERT_X_DIR` (or the motor plug).
   * `G28 X` → finds the magnet. `G1 Y720 F30000` → the wheel turns two revolutions.
   * `M410` mid-move stops at once (emergency parser). `M18` releases the motors.
6. Or run `firmware/pin_test.py octopus` (below), which does those checks through the app's own driver.

## Bring-up tool
`firmware/pin_test.py` uses the server's driver code (`cocktail.hw.build_pi`). Stop the service first:
```
sudo systemctl stop cocktail
/opt/cocktail/venv/bin/python firmware/pin_test.py            # menu: 1 load cells+button, 2 pumps, 3 servo, 4 Octopus
/opt/cocktail/venv/bin/python firmware/pin_test.py octopus    # M115, M119, G28 X, one lap with a pause at each stop, wheel test
```
After that: Admin → **Home**, then **Turntable → Go to stop** N and B. Trim each stop with ±0.1° and **Save offset**, then run
**Spin-mix → slider** to find the park and engage angles (Save as PARK / ENGAGE). Then do Scales (tare, known weight) and
Pumps (prime, calibrate).

## Safety layers
1. **E-stop:** Admin E-STOP (or the optional `hardware.estop_gpio` NO contact) → **M410** quick-stop over the emergency parser,
   all pumps off, **M18**. The arm servo is left where it is (Home parks it before anything moves). Drinks in progress fail and the table needs Home. For a hardware stop, put an NC mushroom in the
   Octopus **motor-power** and pump 12 V feeds. The Pi stays up and the app notices the lost moves.
2. **Interlocks (app):** the table may move only when the Octopus is connected, the table is homed, the spin arm is **parked**,
   the wheel is still and no pump is on. Pumps and the arm only work when the table is homed, on a stop and not moving.
3. **Marlin:** watchdog on, EMERGENCY_PARSER, HOST_KEEPALIVE. If USB drops, the app marks the table un-homed and re-homes
   after it reconnects.
4. **Process exit:** systemd `ExecStopPost` runs `software/scripts/all_off.py`: expander outputs off, then M410 + fan/M42 outputs
   off + M18 on the Octopus.

## UART firmware (v25.1 + SERIAL_PORT_2)
Built binary: `/workspace/cocktail-firmware-uart/firmware.bin` (with `FLASHING.md`). `SERIAL_PORT -1` (USB) stays on;
`SERIAL_PORT_2 1` adds USART1 on PA9/PA10 (TFT header) at `BAUDRATE 250000`. Source tree: `/workspace/marlin-octopus/uart-v25`.
