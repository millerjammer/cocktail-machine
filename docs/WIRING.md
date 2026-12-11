# Wiring (v25: flat 6-puck turntable, spin-mix at B, Octopus + Pi)

> **12/24 V SELV only.** Mains stays inside the UL-listed brick(s). **Common ground** is mandatory between the supply, the
> Octopus, the MOSFET board, the MCP23017, the PCA9685, every HX711 and the Pi. Use one star point on the Wago GND bus.
> This is a *plan*: none of it has been powered on real hardware yet. Bring it up one channel at a time with
> `firmware/pin_test.py`. All pins below are the config defaults (`software/config/config.yaml`). Change them there, not in code.

## Block diagram
```mermaid
flowchart LR
  PSU["12 V (or 24 V) brick"] --> ES{{"E-STOP NC<br/>(optional, recommended)"}}
  ES --> MP["Octopus MOTOR_POWER"] --> OCT["BTT Octopus V1.1<br/>Marlin · A4988 ×2"]
  ES --> PR["Pump rail + fuse"] --> MOS1["MOSFET boards<br/>pumps 1-8 (v25.2)"]
  PSU --> BUCK5["12→5 V 5 A buck"] --> PI["Raspberry Pi 4/5"]
  PSU --> BUCK6["12→6 V buck"] --> SV["spin-arm servo V+"]
  PI -- "UART: TFT header PA9/PA10" --> OCT
  OCT -- "MOTOR0 = X" --> TT["17HS4401 turntable<br/>20T→120T GT2 (6:1)"]
  OCT -- "MOTOR1 = Y" --> SPIN["17HE08 pancake<br/>spin-mix wheel at B"]
  HALL["hall sensor<br/>(magnet under puck 1 ring)"] -- "X-STOP PG6" --> OCT
  PI -- "I2C-1 (GPIO2/3)" --> MCP["MCP23017 @0x20 (optional)"] & PCA["PCA9685 @0x40"]
  PCA -- "ch 0-7 (50 Hz PWM / on-off)" --> MOS1
  MCP -- "GPB0 in / GPB1 out" --- BTN["POUR button + LED"]
  PCA -- "ch 15" --> SV
  PI -- "GPIO 5/6" --> HXS["HX711 · S (load/pickup)"]
  PI -- "GPIO 20/21" --> HXN["HX711 · N (pour)"]
  PI -. "GPIO 12/13 · 16/19 · 22/23 · 24/25 (spares)" .-> HXX["HX711 · D, A, B, C<br/>(not fitted)"]
```

## Stations (top view, angles CCW from the front)
| Stop | Angle | Role | Scale (default) |
|---|---|---|---|
| **S** | 270° (front) | load an empty glass on the free puck / pick up the finished drink | **yes** (glass + pickup detection) |
| D | 330° | idle stop | – |
| A | 30° | idle stop | – |
| **N** | 90° (back) | **pour**: 8 lines into one fixed nozzle | **yes** (pour to weight) |
| **B** | 150° | **spin-mix**: servo lowers a sprung arm; a 17HE08 wheel spins the puck back and forth | – |
| C | 210° | idle stop | – |

6 pucks ride the table, so **at most 6 drinks are in flight**. Further orders wait in the queue until a drink is picked up.

## Octopus V1.1 (Marlin) - sockets and ports
| Octopus port | MCU pin(s) | Connects to | Notes |
|---|---|---|---|
| **MOTOR0** (X) | STEP PF13 · DIR PF12 · EN PF14 | turntable 17HS4401 | A4988, MS1-3 jumpers ON (1/16), Vref for 1.0 A |
| **MOTOR1** (Y) | STEP PG0 · DIR PG1 · EN PF15 | spin wheel 17HE08 | A4988, 1/16, Vref ≈ 70 % of motor rating |
| MOTOR2-7 | – | empty | |
| **X-STOP** | PG6 | hall sensor signal (active LOW) | **remove all DIAG jumpers**; see the 3.3 V / 5 V note in firmware/README.md |
| TFT header TX/RX | PA9 / PA10 (USART1) | Pi pin 10 (GPIO15 RX) / pin 8 (GPIO14 TX), + GND | UART link, 250000 baud; USB-C optional |
| J26 (Pi header) 5V / GND | – | Pi pin 2/4 (5 V) / pin 6/14 (GND) | powers the Pi |
| USB-C | – | (optional) Pi USB | `/dev/serial/by-id/usb-*Marlin*` / `*STM32*` |
| MOTOR_POWER | – | 12/24 V after the e-stop | 2-pin, observe polarity |
| FAN0-3 (free since v25.2; was small pumps 5-8) | PA8 · PE5 · PD12 · PD13 | `out: "fan:0"`…`"fan:3"` (optional) | PWM speed control via `M106 P<n> S<0-255>`; jumper each FAN port to the onboard 12 V rail (4 A total, ≤2 A per port per BIQU); flyback protection on board |
| HE0-3 / BED (optional pumps) | PA2(2) · PA3(3) · PB10(26) · PB11(27) · PA1(1) | `out: "m42:PIN"` | big MOSFETs. Marlin pin number in brackets |

Motor wiring: 17HS4401 / 17HE08 coils are normally black+green (A) and red+blue (B). If the motor only buzzes, swap one pair
within a coil. **Direction check:** `G91 G1 X10 F600` must turn the table **CCW seen from above**; otherwise flip `INVERT_X_DIR`.

## Raspberry Pi (BCM numbering, header pin in brackets)
| Function | BCM | Pin | Connects to |
|---|---|---|---|
| I2C SDA | GPIO2 | 3 | MCP23017 SDA + PCA9685 SDA (both boards have pull-ups; keep only one set if the bus misbehaves) |
| I2C SCL | GPIO3 | 5 | MCP23017 SCL + PCA9685 SCL |
| HX711 **S** DT / SCK | GPIO5 / GPIO6 | 29 / 31 | load/pickup cell (**enabled**) |
| HX711 **N** DT / SCK | GPIO20 / GPIO21 | 38 / 40 | pour cell (**enabled**) |
| HX711 D DT / SCK | GPIO12 / GPIO13 | 32 / 33 | spare (disabled) |
| HX711 A DT / SCK | GPIO16 / GPIO19 | 36 / 35 | spare (disabled) |
| HX711 B DT / SCK | GPIO22 / GPIO23 | 15 / 16 | spare (disabled) - e.g. to weigh at the mixer |
| HX711 C DT / SCK | GPIO24 / GPIO25 | 18 / 22 | spare (disabled) |
| E-stop sense (optional) | – | – | `hardware.estop_gpio: null` by default. Set a BCM pin and wire an NO contact → GND |
| 3V3 | – | 1, 17 | HX711 VCC (all), MCP23017 VCC, PCA9685 VCC (logic) |
| 5V | – | 2, 4 | hall sensor supply if the Octopus V pin is 3.3 V |
| GND | – | 6, 9, 14, 20, 25, 30, 34, 39 | star ground |

Enabling more scales is a config/admin change: wire the HX711 to the pins in the table, then tick it in **Admin → Load cells**
(stored in the DB) or set `enabled: true` in `hardware.scales`. Tare and calibrate each cell with a known weight.

## PCA9685 (I2C 0x40) → pump MOSFET boards (v25.2) and the spin-arm servo
| PCA9685 channel | Function | Connects to |
|---|---|---|
| ch 0 | Pump 1 (vodka) | MOSFET input for pump 1 (config `out: "pca:0"`) |
| ch 1 | Pump 2 (gin) | MOSFET input for pump 2 (`pca:1`) |
| ch 2 | Pump 3 (white rum) | MOSFET input for pump 3 (`pca:2`) |
| ch 3 | Pump 4 (tequila) | MOSFET input for pump 4 (`pca:3`) |
| ch 4 | Pump 5 (triple sec) | MOSFET input for pump 5 (`pca:4`) |
| ch 5 | Pump 6 (lime juice) | MOSFET input for pump 6 (`pca:5`) |
| ch 6 | Pump 7 (simple syrup) | MOSFET input for pump 7 (`pca:6`) |
| ch 7 | Pump 8 (cranberry juice) | MOSFET input for pump 8 (`pca:7`) |
| ch 8-14 | spare | |
| ch 15 | **spin-arm servo** (signal / V+ / GND) | servo (see below) |

* Each pump channel's PWM pin goes to the MOSFET board's IN (the board's own GND to the PCA9685 GND). The V+ terminal powers
  only the servo (6 V buck); the pump supply is separate. Leave **OE unconnected** (or tie it to GND) so the outputs are enabled.
* A pump is driven fully ON (steady) at duty 255 and fully OFF (steady) at 0. In between (the slow finish of each pour,
  Admin duty test) it is PWM'd. **The PCA9685 has ONE PWM frequency for all 16 channels: 50 Hz**
  (`hardware.pca9685.freq_hz`), set by the servo. MOSFET boards drive motor pumps fine at 50 Hz. The software opens the
  chip once and shares it between the pumps and the servo, and refuses servo test commands on a pump channel.
* A pump that starts from off at a duty below 255 gets `hardware.pca9685.kickstart_ms` (150 ms) of full power first.
* All pump channels are forced OFF at start-up, on e-stop, on shutdown and by `scripts/all_off.py` (systemd ExecStopPost).
  If the PCA9685 is unreachable, the pumps are reported unavailable and never switched on.

## MCP23017 (OPTIONAL since v25.2; I2C 0x20: A0/A1/A2 → GND, RESET → 3.3 V)
| MCP pin | Dir | Function | Connects to |
|---|---|---|---|
| GPA0-7 | out | free; use for pumps with `out: "mcp:N"` if wanted | MOSFET board IN |
| GPB0 | in (pull-up) | POUR button | NO → GND |
| GPB1 | out | POUR button LED | via a spare MOSFET channel or a 1 k resistor for a small LED |
| GPB2-7 | – | spare | |

* Mapping is per pump in `config.yaml` → `pumps[].out` (`"mcp:0"` … `"mcp:7"`). `hardware.expander.type` can be `mcp23017`,
  `pcf8575` or `none`. `active_high: true` = IN high turns the pump on. Flip it for an active-low (opto) board.
* The MCP powers up with every pin as an **input**, so the MOSFET boards' own pull-downs keep every pump off until the app starts.
  **Check that your MOSFET board switches fully at a 3.3 V IN** (logic-level MOSFETs/opto LED). If it needs 5 V, power the
  MCP23017 at 5 V *only if* you also level-shift SDA/SCL, or use an opto board with 3.3 V-compatible inputs.
* Pump + goes to the board's OUT+, pump − to OUT−. Put a 1N5819 across each pump (stripe to +) unless the board has one.

## Spin-arm servo (PCA9685 ch 15 by default)
| PCA9685 | Connects to |
|---|---|
| VCC | Pi 3V3 (logic) |
| V+ (terminal) | 6 V buck (servo power), **not** the Pi's 5 V |
| GND | star ground |
| ch 15 PWM/V+/GND | spin-arm servo (signal / red / brown) |

Defaults: park 112°, engage 90°, 500-2500 µs. Set the real angles with the slider in **Admin → Spin-mix** (Save as PARK /
ENGAGE). The table won't turn unless the arm is parked. **Pololu Micro Maestro alternative:** set
`hardware.servos.spin_arm.controller: maestro` and plug the Maestro's USB into the Pi. Set its serial mode to
"USB Dual Port" in the Maestro Control Center. Power the servo rail from the 6 V buck.

## Load cells → HX711 (each)
| Cell wire | HX711 |
|---|---|
| Red | E+ |
| Black | E− |
| White | A− |
| Green | A+ |
### OPTIONAL: small pumps on Octopus FAN0-FAN3 (how v25.1 had pumps 5-8; v25.2 uses pca:4-7 instead)
| Pump | Ingredient | Octopus port | STM32 pin | App command |
|---|---|---|---|---|
| 5 | triple sec | FAN0 | PA8 | `M106 P0 S<duty>` / `M107 P0` |
| 6 | lime juice | FAN1 | PE5 | `M106 P1 S<duty>` / `M107 P1` |
| 7 | simple syrup | FAN2 | PD12 | `M106 P2 S<duty>` / `M107 P2` |
| 8 | cranberry juice | FAN3 | PD13 | `M106 P3 S<duty>` / `M107 P3` |

* Each FAN port is a 2-pin header (+ and switched −). Put the port's **voltage-select jumper on the 12 V rail** position.
* Pump + → FAN+ , pump − → FAN−. The fan outputs include flyback protection, so no extra diode is needed.
* **Rail budget:** the onboard 12 V fan rail is 4 A total and ≤2 A per port (BIQU). Four small pumps at ~0.3 A each ≈ 1.2 A,
  fine. A big 0.8 A pump would leave little margin for all four together; keep big pumps on the MOSFET board.
* MOSFET board #2 is no longer used. Big pumps 1-4 stay on MOSFET board #1 via MCP23017 GPA0-GPA3.
* **If the Pi dies mid-pour** (crash, USB unplugged) Marlin keeps the last fan duty: the small pump keeps running. Marlin's
  inactivity timer (M85) only counts moves and halts the board, so it can't serve as a pump watchdog. The app turns the
  fan pumps off on e-stop, Admin soft e-stop, shutdown and on every (re)connect, but it can't if it is gone. Wire the
  hardware **NC e-stop in the pump 12 V feed** (it cuts the Octopus 12 V rail too) for a guaranteed stop.

HX711 VCC → 3V3, GND → GND, DT/SCK → the Pi pins above. RATE pin: tie it high for 80 SPS if your board exposes it (faster
weighed pours). The default 10 SPS works, with ~0.1 s more lag. Use shielded 4-core cable, ground the shield at the HX711 end
only, and keep it away from the stepper leads.

## Power budget (12 V)
| Load | Current |
|---|---|
| 1 pump at a time when pouring by weight (big KPHM400 ~0.8 A); up to 4 at once in timed mode | 0.8 A / ~3.2 A |
| Turntable 17HS4401 at 1.0 A/phase (holding all evening) | ~0.7 A from 12 V |
| Spin 17HE08 at ~0.7 A/phase | ~0.5 A |
| Octopus logic + fans | ~0.3 A |
| Pi 4/5 via buck | ~0.8-1.2 A |
| Servo (6 V buck) | ~0.4 A peak |
| **Worst case** | **≈ 6.5 A** on a 12.5 A supply |
