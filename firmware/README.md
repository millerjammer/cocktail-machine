# Firmware (v2): still no microcontroller

**Decision: the Raspberry Pi still drives everything directly.** That covers 8+1 pump MOSFETs, two STEP/DIR stepper
drivers (turntable and stir Z), an MCP23017 I2C expander for the slow I/O, two HX711 load cells and a servo.
There's nothing to flash, and the whole stack still runs and is tested in simulation.

| Requirement | Why the Pi alone is enough |
|---|---|
| Pour accuracy | Pours are timed in seconds at ~1.5 ml/s (standard pumps) or ~5.5 ml/s (v2.2 KPHM400 on pumps 1-4, 8). 1-10 ms of Linux jitter is < 0.06 ml. |
| Steppers | `lgpio.tx_pulse` emits **exact pulse counts** in short ramp segments (`hw/base.py: trapezoid`), so position stays exact. Step rates are modest: 6000 sps at the turntable (v2.2: 1/8 microstepping, 13.5:1 GT2 belt, 60° in ~1.2 s) and 8 000 sps peak at Z (1/8 microstepping, T8 lead screw). The TMC2209s interpolate to 1/256 microsteps, which smooths out timing jitter. Nothing is closed-loop or time-critical: every move starts from rest and ends at rest. |
| Load cells | HX711 is bit-banged. Preempted reads (>4 ms) are discarded and the rest are median-filtered. The pour cell checks the glass and verifies the pour. The ice cell meters ice with a pulse-then-weigh loop, so the motor is always stopped when it reads. |
| Slow I/O | An MCP23017 (I2C @0x20) takes the POUR button, 3 IR glass sensors, LED, stir motor, rinse pump and the DRV8871 ice-motor inputs. These need ms, not µs, timing. |
| Safety | Interlocks are enforced in one place (`cocktail/carousel.py: Interlocks`), plus the hardware e-stop below. |

### Safety layers (from strongest to weakest)
1. **Hardware e-stop (v2: whole actuator rail).** The NC contact breaks the 12 V rail that feeds the pumps, the TMC2209 VM
   (both steppers), the DRV8871 (ice auger), the stir motor and the rinse pump. The Pi and the 5 V logic are fed from *before* the
   e-stop, so they stay up, see the e-stop input (GPIO19), mark in-progress drinks failed, re-queue the waiting guest and
   **refuse to move again until an admin presses Home**. Nothing auto-homes after an e-stop.
2. **Interlocks (software, checked before every motion and continuously):**
   - The turntable may rotate only when: the e-stop is released, the table is homed, the stir spoon is fully up, no pump is on,
     the ice auger is stopped and the stir motor is off (`rotation_blockers()`).
   - Pumps, the ice auger and lowering the spoon are allowed only when the table is homed, aligned on an index and not moving
     (`station_blocker()`). The pump watchdog drops every pump if the table starts moving.
   - Admin index jogs are refused while glasses are on the table. Degree jogs un-home it.
3. **Boot-safe pins.** Pump and STEP pins are all in BCM 9-27 (pull-down at power-on). The shared TMC2209 **EN is on BCM4,
   which pulls UP at boot = drivers disabled** until the software enables them. The MCP23017 resets with all pins as inputs,
   so the motor/pump MOSFET gate pull-downs keep them off. Unit tests enforce the pin rules.
4. **Watchdogs.** The pump watchdog (20 Hz) enforces `max_pump_seconds`. The ice auger has a 30 s run cap plus jam detection
   (no weight loss for 2 pulses → reverse 0.6 s → retry ×3 → fault). The stir motor only runs inside `Stirrer.stir/rinse`.
5. **Process exit.** Everything goes off in `finally` blocks, and systemd `ExecStopPost` runs `scripts/all_off.py`
   (pumps low, EN high, MCP outputs low).

### Pin budget (BCM). See docs/WIRING.md for the full table.
Pi GPIO in use: 23 of 26 (2/3 I2C, 4 EN, 5/6 ice HX711, 7 Z home, 9/10 Z DIR/STEP, 11 table home, 12/13 table STEP/DIR,
16/17/22-27 pumps, 18 servo, 19 e-stop, 20/21 pour HX711). Free: 8, 14, 15 (UART, can be used for TMC2209 UART config later).
MCP23017: 9 of 16 used, so 7 are spare for a future shaker or second ice flavour.

### Driver layer (`software/cocktail/hw/`)
| File | Purpose |
|---|---|
| `base.py` | Abstract PumpBank, Inputs, ScaleBase, Indicator, DigitalOut/In, Servo, HBridge, StepperAxis and the `trapezoid()` ramp planner |
| `gpio_driver.py` | Pi implementations: pumps, `Mcp23017` (smbus2), `GpioStepper` (lgpio tx_pulse), servo (gpiozero AngularServo, detached when idle so it doesn't buzz) |
| `hx711.py` | HX711 reader (Pi 4 and Pi 5 gpiochip auto-detect) |
| `sim.py` | Physics-lite twin: turntable slots, glass contents, hopper ice, auger jams, pump flow into the glass at the pour station |
| `../carousel.py` | `Interlocks`, `Turntable` (homing, indexing), `IceStation` (pulse-weigh, jam retry), `Stirrer` (Z lift, spin, rinse) |

### Stepper drivers (TMC2209, standalone STEP/DIR)
- MS1/MS2 jumpers: **both 1/8** in v2.2 (MS1 = MS2 = GND; the TMC2209 interpolates to 1/256). Standalone mode can't do 1/4, so Z stays at 40 mm/s / 8 kHz; UART-configured 1/4 step would allow 80 mm/s. The pin pattern differs between carriers, so check yours.
- Set the current with Vref before connecting the motor. The turntable runs at ~0.8 A RMS. For the Z motor (Jim's Iverntech NEMA17 with the
  integrated T8 screw), use its rating (≈1.0 A). Vref ≈ I_rms × 1.41 (for 0.11 Ω sense resistors, the common case). **Measure on your board.**
- UART is not used. StealthChop is the default in standalone mode, so it's quiet.

### Bring-up tool
`firmware/pin_test.py` uses the same drivers. Stop the service first (`sudo systemctl stop cocktail`):
```
python3 firmware/pin_test.py           # menu: 1 inputs, 2 pumps 1-9, 3 MCP outputs/ice/servo, 4 steppers
python3 firmware/pin_test.py inputs    # live: e-stop, button, IR A/B/D, home sensors, both load cells
```
After a clean pin test, open Admin → **Home**, then **+1 index** six times. Slot 1 must come back to A exactly.
If it doesn't, set `carousel.home_offset_steps`.

### When to add an MCU
Add one if the steppers stall or sound rough under load (lgpio pulse timing is software, not DMA). You'd also want one for a
third axis (shaker), or encoders and closed loop. The fix is an RP2040 (Pico) on USB-serial running the step generators with
its own watchdog. The `StepperAxis` interface is the seam to swap in.
