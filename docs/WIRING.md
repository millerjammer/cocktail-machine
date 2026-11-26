# Wiring (v2: turntable + ice + stir)

> **12 V SELV only.** Mains stays inside the UL-listed brick. **Common ground** between the 12 V rail, every driver/module
> logic GND, both HX711s, the MCP23017 and the Pi is mandatory (one star point on the Wago GND bus).
> Everything here is a *plan*: no part of it has been powered on real hardware yet. Bring it up channel by channel with
> `firmware/pin_test.py`.

## Block diagram
```mermaid
flowchart LR
  PSU["12 V 12.5 A brick<br/>(UL listed)"] --> JACK["Panel DC jack<br/>(box rear)"]
  JACK --> F1["Fuse 3 A"] --> BUCK["12→5 V 5 A<br/>USB-C buck"] --> PI["Raspberry Pi 4/5<br/>+ screw-terminal HAT"]
  F1 --> B5["LM2596 → 5.0 V<br/>IR sensors"]
  F1 --> B6["LM2596 → 6.0 V<br/>servo"]
  JACK --> ES{{"E-STOP<br/>NC contact"}} --> SW["Switched 12 V<br/>(Wago 221)"]
  SW --> F2["Fuse 7.5 A"] --> PR["Pump rail +12 V"]
  SW --> F3["Fuse 5 A"] --> MR["Motion rail +12 V"]
  PR --> MOS["D4184 x11<br/>pumps 1-8 · pump 9 rinse<br/>stir spin · POUR LED"]
  MR --> TMC1["TMC2209 #1<br/>turntable NEMA17"]
  MR --> TMC2["TMC2209 #2<br/>stir Z NEMA17"]
  MR --> DRV["DRV8871<br/>ice auger JGB37"]
  PI -- "GPIO17,27,22,23,24,25,16,26" --> MOS
  PI -- "I2C GPIO2/3" --> MCP["MCP23017 @0x20<br/>(3.3 V)"]
  MCP -- "GPB0-2" --> MOS
  MCP -- "GPB3/4 IN1/IN2" --> DRV
  MCP -- "GPA0-3 inputs" --- IN["POUR button<br/>IR load / ice / stir"]
  PI -- "STEP 12 · DIR 13" --> TMC1
  PI -- "STEP 10 · DIR 9" --> TMC2
  PI -- "EN GPIO4 (shared, active LOW)" --> TMC1 & TMC2
  HALL["A3144 hall<br/>(home magnet)"] -- "GPIO11" --> PI
  ZSW["Z top endstop"] -- "GPIO7" --> PI
  PI -- "GPIO18 PWM" --> SERVO["MG996R<br/>rinse cup"]
  LC1["5 kg cell · pour pad"] --> HX1["HX711 #1"] -- "DT 20 / SCK 21" --> PI
  LC2["10 kg cell · ice hopper"] --> HX2["HX711 #2"] -- "DT 5 / SCK 6" --> PI
  ES -. "NO contact → GPIO19" .-> PI
```
The e-stop's NC contact sits **before** the fuses for both actuator rails, so pressing it removes 12 V from **every pump and
motor** in hardware (v1 only cut the pumps). The Pi, its buck and the sensor/servo bucks stay powered so the software can
see the press, log it and show it on every screen. The servo is not on the switched rail, but the software detaches it on
e-stop and it only moves the light rinse cup. Use 18 AWG through the e-stop: worst case is ~8 A.

## Pin budget
* **Pi GPIO: 23 of 26 usable pins used.** Free: GPIO8, 14, 15 (keep GPIO0/1 for the HAT ID EEPROM). SPI must stay disabled
  (GPIO7-11 are used as plain I/O); I2C must be enabled (`install.sh` does `raspi-config nonint do_i2c 0`).
* **MCP23017: 9 of 16 used** (4 in, 5 out), 7 spare for an LED ring driver, door switch, low-ice LED, a second ice motor etc.
* Fast or timing-sensitive signals stay on the Pi (step pulses via lgpio `tx_pulse`, HX711 clocking, e-stop sense, homing
  sensors, servo PWM). Slow on/off loads and sensors that are polled every 50 ms go through the MCP23017.

## Pin table — Raspberry Pi (BCM numbering, header pin in brackets)
| Function | BCM | Pin | Connects to | Boot default |
|---|---|---|---|---|
| Pump 1 (vodka) · KPHM400 | GPIO17 | 11 | D4184 #1 TRIG+ | pull-down ✔ |
| Pump 2 (gin / bourbon) · KPHM400 | GPIO27 | 13 | D4184 #2 TRIG+ | pull-down ✔ |
| Pump 3 (white rum / red wine) · KPHM400 | GPIO22 | 15 | D4184 #3 TRIG+ | pull-down ✔ |
| Pump 4 (tequila / pomegranate) · KPHM400 | GPIO23 | 16 | D4184 #4 TRIG+ | pull-down ✔ |
| Pump 5 (triple sec) | GPIO24 | 18 | D4184 #5 TRIG+ | pull-down ✔ |
| Pump 6 (lime) | GPIO25 | 22 | D4184 #6 TRIG+ | pull-down ✔ |
| Pump 7 (simple syrup) | GPIO16 | 36 | D4184 #7 TRIG+ | pull-down ✔ |
| Pump 8 (cranberry) · KPHM400 | GPIO26 | 37 | D4184 #8 TRIG+ | pull-down ✔ |
| I2C SDA (MCP23017) | GPIO2 | 3 | MCP SDA (board has 10k pull-ups to 3.3 V) | I2C |
| I2C SCL (MCP23017) | GPIO3 | 5 | MCP SCL | I2C |
| Stepper EN (both TMC2209) | GPIO4 | 7 | TMC #1 EN + TMC #2 EN (active LOW) | **pull-up ✔ → drivers OFF at boot** |
| Ice HX711 DT | GPIO5 | 29 | HX711 #2 DT | input |
| Ice HX711 SCK | GPIO6 | 31 | HX711 #2 SCK | input → app drives low |
| Stir Z home (top endstop) | GPIO7 | 26 | switch NO → GND (app enables pull-up) | pull-up ✔ |
| Stir Z DIR | GPIO9 | 21 | TMC #2 DIR | pull-down ✔ |
| Stir Z STEP | GPIO10 | 19 | TMC #2 STEP | pull-down ✔ |
| Turntable home (A3144) | GPIO11 | 23 | hall OUT (open collector, app pull-up) | pull-down → app pull-up |
| Turntable STEP | GPIO12 | 32 | TMC #1 STEP | pull-down ✔ |
| Turntable DIR | GPIO13 | 33 | TMC #1 DIR | pull-down ✔ |
| Rinse-cup servo (PWM) | GPIO18 | 12 | MG996R signal (servo power = 6 V buck) | pull-down ✔ |
| E-stop sense (NO) | GPIO19 | 35 | e-stop NO → GND | pull-down → app pull-up |
| Pour HX711 DT | GPIO20 | 38 | HX711 #1 DT | input |
| Pour HX711 SCK | GPIO21 | 40 | HX711 #1 SCK | output low |
| 3V3 | – | 1, 17 | both HX711 VCC, MCP23017 VCC, A3144 pull-up side | |
| GND | – | 6, 9, 14, 20, 25, 30, 34, 39 | all TRIG−, driver GNDs, sensor commons | |

Changed from v1: the POUR button (was GPIO4) and its LED (was GPIO13) moved to the MCP23017, so GPIO4's boot-time pull-up can
hold the stepper drivers disabled and GPIO12/13 can make step pulses.

## Pin table — MCP23017 (address 0x20: A0/A1/A2 → GND; RESET → 3.3 V)
| Pin | Dir | Function | Connects to |
|---|---|---|---|
| GPA0 | in (pull-up) | POUR button | button NO → GND |
| GPA1 | in (pull-up) | IR glass sensor, station A (load) | E18-D80NK black (NPN OUT) |
| GPA2 | in (pull-up) | IR glass sensor, station B (ice) | E18-D80NK black |
| GPA3 | in (pull-up) | IR glass sensor, station D (stir) | E18-D80NK black |
| GPB0 | out | POUR button LED | D4184 #9 TRIG+ |
| GPB1 | out | Stir spoon motor (JGA25-370) | D4184 #10 TRIG+ |
| GPB2 | out | Pump 9 — rinse water | D4184 #11 TRIG+ |
| GPB3 | out | Ice auger IN1 | DRV8871 IN1 |
| GPB4 | out | Ice auger IN2 | DRV8871 IN2 |
| GPA4-7, GPB5-7 | – | spare | |

Station C (pour) needs no IR sensor: its load cell sees the glass. The MCP powers up with all pins as **inputs**, so
every MCP-driven load is off at boot until the software configures it (the D4184 boards have their own gate pull-downs).
E18-D80NK: brown → 5 V buck, blue → GND, black → MCP input. The output is open-collector NPN, so the MCP's 3.3 V pull-up
sets the logic level and 5 V never reaches the MCP.

## Stepper drivers (TMC2209 modules, standalone STEP/DIR mode)
| | Turntable (TMC #1) | Stir Z (TMC #2) |
|---|---|---|
| VM | motion rail 12 V + **100 µF** cap at the module | same |
| VIO | Pi 3.3 V | Pi 3.3 V |
| MS1 / MS2 (common TMC2209 table) | GND / GND → **1/8** (v2.2; was 1/16) | GND / GND → **1/8** |
| Vref (≈ Irms × 1.41) | ~1.2 V for ~0.85 A rms (13.5:1 belt: ~2x the torque margin of the old 6:1 gear at the table) | ~1.0 V (Iverntech lead-screw motor, ≤ 1.0 A) |
| Steps | 3600 µsteps per 60° index (200 × 8 × 13.5 / 6), 6000 sps cruise | 200 steps/mm (T8, 8 mm lead), 8000 sps |

Check the MS-pin table printed for **your** module (BIGTREETECH and FYSETC boards differ). Never unplug a motor with VM live.
Set Vref with the motor disconnected and the e-stop released.

## Per-pump / motor channel (D4184, repeat for #1–#11)
```
 +12V pump rail ──► D4184 VIN+        D4184 OUT+ ──┬──────► load (+)  red
 GND bus ─────────► D4184 VIN−        D4184 OUT− ──┼──────► load (−)  black
                                                    └─|◄─┘  1N5819: stripe (cathode) to load +
 Pi GPIO / MCP GPB ► D4184 TRIG+
 GND ─────────────► D4184 TRIG−
```
Flyback diodes go at the motor terminals, heat-shrunk. JST-SM pairs in every motor lead so modules unplug for cleaning.

## Ice auger (DRV8871)
`VM` → motion rail (after the e-stop), `GND` → GND bus, `OUT1/OUT2` → JGB37 motor, `IN1/IN2` → MCP GPB3/GPB4.
IN1=1/IN2=0 forward (feeds ice), 0/1 reverse (clears a jam), 0/0 coast. The module's own current limit
(set by its R_lim, 30k default ≈ 2 A) is the stall protection. The software stops after `ice.max_s` regardless.

## Load cells → HX711 (both)
| Cell wire | HX711 |
|---|---|
| Red | E+ |
| Black | E− |
| White | A− |
| Green | A+ |
Use shielded 4-core cable for the runs; ground the shield at the HX711 end only and route it away from stepper leads.
The ice cell has a moving end (the hopper hangs from it): leave a 60 mm service loop so the cable doesn't carry weight.

## Power budget (12 V)
| Load | Current |
|---|---|
| 4 pumps at once (`pour_concurrency: 4`; v2.2 KPHM400s draw 0.7-0.8 A each) | ~3.2 A (was ~2.4 A) |
| Turntable stepper (only while indexing, ~1 s) | ~0.6 A from 12 V |
| Stir Z stepper + spin motor | ~0.5 A + ~0.3 A |
| Ice auger (normal / stall, DRV-limited) | ~0.8 A / 2 A |
| Rinse pump + servo (6 V buck) | ~0.5 A + ~0.4 A peak |
| Pi 4 + HAT via buck | ~0.8 A |
| Fan, IR sensors, logic | ~0.2 A |
| **Worst case (all stations busy, auger stalled)** | **≈ 9 A** on a 12.5 A supply (v2.2; the 7.5 A pump fuse still has 2x margin) |

v2.2 note: the KPHM400 is a brushed DC pump just like the small ones - same D4184 channel and 1N5819 flyback diode, same
JST-SM plug. Buy the **12 V** version (KPHM400-SW3B25); the 24 V one runs at half speed on 12 V.
