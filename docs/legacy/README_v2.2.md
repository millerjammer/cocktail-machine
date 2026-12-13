> **LEGACY (v2.2) README.** This is the original README from the ice-station / stir-spoon design (v2.x). It is kept for history only.
> The machine that was actually built is the v25 flat turntable: start at the [top-level README](../../README.md),
> [docs/USING.md](../USING.md) and [docs/BUILDING.md](../BUILDING.md). Image links below point at screenshots that are not in this repo.

# Miller Mixology v2.2: QR-ordered cocktail machine with turntable, ice and stir (+ Christmas menu, ≤90 s drinks)

> **v25 software update (Dec 2026):** the software and firmware now target the **v25 hardware**: a flat 6-puck
> turntable (17HS4401, 6:1 GT2) with **spin-mix at station B** (servo arm + 17HE08 wheel, reversing agitation). There is
> no ice station and no stir spoon (ice goes in by hand), and a **BTT Octopus V1.1 running Marlin** (A4988) drives the
> steppers over USB from the Pi. All 8 pumps run through MOSFET boards driven by a PCA9685 16-channel PWM board (channels 0–7, v25.2), the spin-arm servo on PCA9685 channel 15 (or a Maestro),
> and 2 of up to 6 HX711 scales are on (S + N). The app listens on three ports: guest 8000 (QR), admin 8001, kiosk 8002
> (iPad). Start with `software/README.md`, `firmware/README.md` and `docs/WIRING.md`. The v2.x text below describes the
> earlier ice/stir design and its history.

A **Raspberry Pi** cocktail bar that pipelines drinks around an **indexed turntable**: guests put a glass at the front,
the table carries it to an **ice station** (auger + weight metering), the **pour station** (8 food-grade peristaltic
pumps) and a **stir station** (lifting, spinning stainless spoon with a rinse cup), then back to the front for pickup.
Up to three drinks are in progress at once. Guests scan a QR code, order on their phone and watch their drink move
from station to station. Frame: 2020 extrusion + HDPE deck. Printed parts: PETG on a **Creality K1 Max**. Electronics: **Amazon**.
Build: **3 workshop days** (with a ~44 h print-ahead). v2.2 reuses Jim's own GT2 pulleys/idlers, 8 mm rods, LM8UU, T8
lead-screw NEMA17 and 5 mm stainless rod, and gets every Christmas drink from order to ready in **≤90 s** (sim: 22-70 s).

| Guest phone | Drink sheet | Live tracker (stages) | Ready | Kiosk (turntable) | Admin |
|---|---|---|---|---|---|
| ![](../../docs/screenshots/guest-menu.png) | ![](../../docs/screenshots/guest-drink-sheet.png) | ![](../../docs/screenshots/guest-queue-tracker.png) | ![](../../docs/screenshots/guest-ready.png) | ![](../../docs/screenshots/kiosk.png) | ![](../../docs/screenshots/admin.png) |

**v2.1 Christmas menu** (`docs/CHRISTMAS_MENU.md`, screenshots from a live sim run in `docs/screenshots/christmas/`):

| Guest menu | Drink sheet | Live tracker | Ready (+ hand topper) | Kiosk | Admin → Menu |
|---|---|---|---|---|---|
| ![](../../docs/screenshots/christmas/guest-menu.png) | ![](../../docs/screenshots/christmas/guest-drink-sheet.png) | ![](../../docs/screenshots/christmas/guest-queue-tracker.png) | ![](../../docs/screenshots/christmas/guest-ready.png) | ![](../../docs/screenshots/christmas/kiosk.png) | ![](../../docs/screenshots/christmas/admin-menu-panel.png) |

![assembly](../../mechanical/renders/assembly.png)

## What's in the box
| Path | Contents |
|---|---|
| `BOM.md`, `BOM.csv` | 83 line items, est. prices, Amazon search links, **Owned** column + to-buy totals, v2.1→v2.2 delta |
| `docs/OWNED_PARTS_V22.md` | v2.2: which of Jim's owned motion parts go where, and what is still to buy |
| `docs/LATENCY_V22.md` | v2.2: per-drink order→ready times for the Christmas menu, drinks/hour, 50-guest load test |
| `BUILD_GUIDE.md` | Measure-first, print queue, 3-day hour-by-hour plan, operation, cleaning, troubleshooting |
| `docs/WIRING.md` | Block diagram, Pi + MCP23017 pin tables, GPIO budget, stepper/ice/load-cell wiring, power budget |
| `docs/TEST_RESULTS.md` | pytest, live 3-drink sim logs (classic + Christmas), clearance checks |
| `docs/ICE_OPTIONS.md` | v2.1: 4 countertop nugget ice makers compared (links, prices, specs), recommendation, how it feeds the hopper |
| `docs/CHRISTMAS_MENU.md` | 8-bottle Christmas loadout, 17 drinks (7 wine-based, 2 zero-proof), mulling syrup, shopping list |
| `software/` | FastAPI server, pipelining scheduler, turntable/ice/stir drivers, guest/admin/kiosk UIs, tests, installer |
| `firmware/` | Why the Pi drives everything (and when to add an MCU), safety layers, `pin_test.py` bring-up menu |
| `mechanical/` | Parametric OpenSCAD (46 STLs), renders, 13-check clearance checker, print settings/estimates/schedule |
| `tools/` | `make_bom.py` (BOM + link check), `live_sim.py` (3-drink end-to-end run with screenshots) |

## Changelog: v2.1 → v2.2 (owned motion parts + 90-second drinks)
**Mechanical** (uses Jim's owned parts, `docs/OWNED_PARTS_V22.md`)
* **Turntable belt drive:** printed 120T gear + 20T pinion replaced by a **printed 270T GT2 ring** on the hub, the owned
  **GT2 20T pulley** on the NEMA17 and a closed **600 mm GT2 loop** (13.5:1, 60 steps per degree at 1/8 step), tensioned by an
  owned **toothless 20T idler** on a slotted post. Belt plane z 80, below the puck feet. Still 6 slots and hall homing.
* **Rim rollers:** 3 owned toothless idlers on M5 axles (r 168) instead of 608 bearings (none owned).
* **Stir lift:** the $62 linear module is replaced by a DIY lift: 2 × owned 8 mm × 300 rods, 4 owned LM8UU, the owned
  **Iverntech NEMA17 + 310 mm T8** lead screw, printed top/bottom blocks, carriage and hanger on a 400 mm 2020 spine.
* **Spoon:** owned 304 stainless 5 mm rod + owned 5 mm rigid coupler (brass 5 mm sleeve on the motor shaft).
* **High-flow pumps:** pumps 1-4 and 8 (wine, vodka, juice, syrups) are Kamoer KPHM400 (~5.5 ml/s, 5 × 8 mm tube) with a new
  `pump_bracket_hf`, `bottle_stopper_hf` and a larger dispense head.
* Clearance checks 9 → 13 (belt vs static parts, drive vs puck feet, under-deck parts vs gutter); the motor mount tabs,
  hall mount and pour-station base were trimmed to clear the gutter wall. All parts still fit the 300 mm bed.

**Software** (≤90 s order → ready)
* **Express moves:** the table jumps straight to the next station that has work (e.g. a pour-only drink goes A→C→A in two 3-slot
  moves) instead of stepping slot by slot. Faster table: 6000 steps/s, 12000 steps/s².
* **Async rinse:** the spoon rinses in the background once it is clear of the table, so the table can leave the stir station at once.
* ETA model rebuilt from the real move profile; new `tools/latency_table.py` and `tests/test_latency.py` (54 tests).
* Results (sim): order→ready **22-70 s** for the Christmas drinks (v2.1: up to 138 s); ~135 drinks/h model capacity.

**BOM:** core to buy **≈$1,220** (v2.1: ≈$1,161) with ≈$77 of owned parts. Motion −$92, high-flow pumps/tubing +$131, 1 more PETG spool +$20.

## Changelog: v2 → v2.1 (nugget ice + Christmas menu)
**Ice** (`docs/ICE_OPTIONS.md`)
* Researched countertop nugget ice makers (GE Profile Opal 2.0 Ultra, Silonn SLIM87T, EUHOMY, Antarctic Star); recommended
  the **Opal 2.0 Ultra ($399)**, Silonn (~$127) as the budget pick; added as an optional BOM line. Integration = maker on the
  bench beside the electronics box, ice scooped into the hopper (gravity chute / servo-lever options rejected: height, and a
  chute would load the weighing cell).
* `ice.scad`: lid **top-up port** + new `ice_lid_plug.stl` (insulated) + optional `ice_fill_funnel.stl`; funnel 60 → 75 mm
  (≥62° walls against nugget-ice bridging); melt drain 4 → 6 mm. New clearance check `ice_fill_access` (funnel + a scoop
  column above it hits nothing). Nugget preset in `config.yaml` comments; hopper capacity now stated per ice type.
* New render `mechanical/renders/ice_station_fill.png`.

**Menus**
* **Menu profiles**: `recipes.yaml` = classic, `recipes_<name>.yaml` = others; `machine.menu_profile` in `config.yaml`,
  `COCKTAIL_MENU` env, or **Admin → Menu** at runtime (remembered; refused while orders are queued). Each profile carries
  its **bottle loadout**; *Apply loadout* maps pumps 1–8 and marks them full.
* **Christmas menu** (`recipes_christmas.yaml`): 17 drinks incl. 7 wine-based and 2 zero-proof on 8 still bottles; fizz
  (Prosecco / ginger beer / soda) is a hand-poured **`top:`** shown on the card, drink sheet and ready screen with the
  garnish note. ABV includes toppers.
* **Seasonal theme**: red/green, candy-stripe cards, gentle snow (honours reduce-motion) on guest + kiosk; auto/on/off in Admin.
* Drinks can carry `emoji`, `garnish`, `base`, `top`; new glass icons (flute, wine).
* Every classic and Christmas recipe has its own `emoji` (guest menu, drink sheet, queue, ready screen, kiosk and admin), with 🍹 as the fallback.
* Tests: 30 → 36 (`tests/test_menus.py`); one timing-sensitive admin test made robust to a benign 409 race.

## Changelog: v1 (checkpoint 1) → v2
**Mechanical**
* **Bottle/frame collision fixed:** bottles moved to a 2-row rear rack entirely behind the frame (9 positions); verified by an
  automated OpenSCAD intersection check and the renders.
* New **turntable** (6 slots, 6:1 printed involute gear, NEMA17 + TMC2209, lazy susan + anti-tip rollers, hall homing),
  **pucks** with a load-cell lift pad at the pour station, a sealed **drain gutter**.
* New **ice station**: insulated hopper, 2-start auger, JGB37 motor with forward/reverse, hopper hung from a 10 kg cell.
* New **stir station**: linear Z module, spinning 316 spoon, servo rinse cup fed by pump 9.
* Frame grew from 400 x 340 x 340 to 500 x 490 x 540 (still uncut stock lengths), HDPE deck, bigger electronics box.
* v1 glass platform, load-cell base, drip tray/grate and dispense arm retired (the head now hangs from a drop rail).
  16 → 40 printed parts. 9 automated clearance checks (v1 had none).

**Electronics**
* +2 TMC2209 stepper drivers, MCP23017 I/O expander (I2C), DRV8871 for the auger, 2nd HX711 (ice), 3 IR glass sensors,
  hall + endstop, servo, 3 more MOSFET channels. 12.5 A supply.
* The **e-stop now cuts 12 V to every motor and pump** (v1: pumps only) and latches the machine un-homed until the host presses **Home**.
* POUR button and LED moved to the MCP23017; GPIO4 now holds the stepper drivers disabled at boot. 23/26 Pi GPIOs used.

**Software** (version 2.0.0)
* **Pipelining scheduler:** each cycle runs every station that has work at the same time, then indexes once; the
  load station waits for a glass but yields to keep others moving; a finished drink is held at the front for pickup.
* **Interlocks:** no rotation while pumping, icing or with the spoon below the rinse height; no spoon descent or pouring while
  the table moves; IR checks at each station; homing required before any motion; e-stop → everything off, re-home.
* Recipes gain `method` (build/stir), `stir_s` and `ice_g` (grams). Menu tags show *iced*/*stirred*.
* Ice metering by weight with overshoot compensation, jam detection, reverse-and-retry, fault + out-of-ice handling.
* Guest UI: per-drink stage chips (Glass → Ice → Pour → Stir → Pickup) and "where is my drink" text; kiosk turntable diagram;
  admin Turntable (home, jog, interlocks), Ice (test, reverse, tare, calibrate, clear fault) and Stir (test, rinse) panels.
* Database migration from v1 (new columns, new states `in_progress`/`ready`); restart recovery.
* Tests 16 → 30 (new `test_carousel.py`); live end-to-end sim of 3 drinks with screenshots.

## Architecture
```mermaid
flowchart TB
  subgraph Guests["Guests' phones (same Wi-Fi)"]
    G1["Mobile web app<br/>menu · order · live stage tracker"]
  end
  subgraph Pi["Raspberry Pi 4/5 · cocktail.service"]
    API["FastAPI<br/>REST + Server-Sent Events"]
    Q["Orders · SQLite (WAL)"]
    S["Scheduler thread<br/>cycle: stations in parallel → index"]
    IL["Interlocks<br/>homed · moving · pouring · icing · spoon down · e-stop"]
    TT["Turntable<br/>TMC2209 / lgpio tx_pulse"]
    ICE["Ice station<br/>auger + hopper cell"]
    POUR["PumpController<br/>timed, concurrent, watchdog"]
    STIR["Stirrer<br/>Z axis · spin · rinse cup"]
    K["Kiosk page<br/>turntable diagram · queue"]
  end
  QR["QR card"] -. scan .-> G1
  G1 <--> API
  ADM["Host /admin (PIN)"] <--> API
  API <--> Q
  S <--> Q
  S --> TT & ICE & POUR & STIR
  IL -. gates .- TT & ICE & POUR & STIR
  API --> K
```

**Order lifecycle:** `queued → waiting_glass → in_progress (ice → pour → stir, as the recipe needs) → ready → done`, with
`cancelled`, `missed` and `failed` as side exits. A failed drink (e-stop, jam, empty bottle) still rides back to the front
so the glass can be removed. ETA and progress come from the scheduler's model of the remaining station steps.

## Key design decisions
* **Turntable, not a conveyor:** one motor, compact, prints in sectors, and the glass returns to where the guest stands.
* **Weigh the ice by the hopper, not the glass:** one cell meters ice at B without needing a scale under every slot. The pour
  station keeps its own cell for verification.
* **Stir, not shake** (as discussed): a spinning spoon in an open glass has no seals or violent motion. A shaker can be a v3
  module on the free station slot (1 or 5).
* **Still no microcontroller:** step rates are modest (6 kHz turntable, 8 kHz Z) and lgpio emits exact pulse counts;
  `firmware/README.md` says when to add one.
* **Simulation everywhere:** the scheduler, turntable, ice physics and stirrer all run in sim, so the tests and the 3-drink
  live run happen on any laptop.

## Quick start

This repository is private. On a Raspberry Pi (or any machine) you need GitHub authentication to clone it: an SSH key added to your GitHub account, or HTTPS with a personal access token.

```bash
# SSH (recommended)
git clone git@github.com:millerjammer/cocktail-machine.git
cd cocktail-machine

# HTTPS (you'll be prompted for a GitHub username and a personal access token, not your password)
# git clone https://github.com/millerjammer/cocktail-machine.git
# cd cocktail-machine
```

### Simulation and tests (laptop or Pi, no hardware needed)

`software/run_sim.sh` and `software/run_tests.sh` create `software/.venv` and install `software/requirements-dev.txt` (which includes `software/requirements.txt` plus pytest) if that venv is missing.

```bash
cd software
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt    # pulls in requirements.txt + pytest

./run_sim.sh                           # http://localhost:8000 · /admin (PIN 2468) · /kiosk
# same as: python -m cocktail --sim --speed 1 --port 8000

./run_tests.sh                         # 54 tests
# same as: COCKTAIL_SIM=1 python -m pytest -v tests
```

From the repo root, you can also just run:

```bash
cd software && ./run_sim.sh            # http://localhost:8000 · /admin (PIN 2468) · /kiosk
./run_tests.sh                          # 54 tests
```

Edit `software/config/config.yaml` first (**change `admin_pin`**). Measure your parts and edit `mechanical/scad/params.scad` before printing.

### Install as a systemd service on the Pi

When you are ready for the app to start on boot (the same path `BUILD_GUIDE.md` uses after wiring):

```bash
sudo ./software/deploy/install.sh            # service only
# sudo ./software/deploy/install.sh --kiosk  # + full-screen kiosk on an attached touchscreen
```

`software/deploy/install.sh` copies the software into `/opt/cocktail`, creates a venv at `/opt/cocktail/venv` with `pip install -r /opt/cocktail/software/requirements.txt`, and enables the **`cocktail`** systemd service (`software/deploy/cocktail.service`).

```bash
sudo systemctl status cocktail
sudo systemctl restart cocktail
journalctl -u cocktail -n 100
```

## Cost & effort
* **Core BOM ≈ $1,297 list, ≈ $1,220 to buy** once Jim's owned parts (≈$77) are taken off (v2.1: ≈$1,161). Optional extras
  (touchscreen, ice maker, guard...) ≈ $502. See `BOM.md`.
* **Printing:** 46 STLs, ≈4.2 kg PETG, **≈86 h** (≈89 h with plate swaps) across 17 plates (≈75 h when upgrading a v1). Needs a 0.6 mm nozzle for
  bulk parts. See `mechanical/PRINT_SETTINGS.md`.
* **Build:** 3 workshop days, hour by hour in `BUILD_GUIDE.md`, starting the printer the evening two days before Day 1.

## Safety notes: read before the party
### Moving parts (new in v2)
* **Pinch points:** the table rim against the station hardware at B, C and D, and the GT2 belt where it meets the pulley,
  idler and ring under the table. v2.2 turns faster (~1.2 s per 60°, express moves of 180° in ~2.4 s) and the stepper is
  current-limited, but it will not stop for a finger. The stir lift's lead screw and rods are a pinch point too. Guests only reach in at
  station A. Add the optional polycarbonate guard around the sides and back, and keep kids away.
* **E-stop** removes 12 V from all pumps and motors in hardware. Test it before every event during a turn, a pour, an ice
  dispense and with the spoon down. After an e-stop nothing moves until the host presses **Home**.
* The spoon descends only with a glass detected at D and the table locked; the rinse cup swings clear first.
### Food safety
* **Drinks touch only silicone and stainless** (as v1). **Ice touches printed PETG** (hopper, barrel, auger): use
  food-contact-declared, uncoloured PETG and a steel nozzle, hand-wash after every event, dry it fully, and replace the auger if
  it scuffs. PETG softens at ~70 °C: no dishwasher. If that margin isn't enough for you, coat the ice parts in food-safe
  epoxy or buy a stainless funnel/auger.
* The spoon is 304 stainless (v2.2, owned rod) and is rinsed after every stir; sanitise it at the end of the night.
* Tubing: food-grade platinum silicone, replace every ~6 months. Juice and syrup spoil: flush and sanitise after every event.
* Melt water and drips go to the gutter and a jug: empty it every few hours so it doesn't overflow.
### Responsible service
* 21+ notice, a zero-proof drink, max 2 active orders per guest, host can pause or clear the queue. The machine is not an ID check.
### Electrical
* Only **12 V SELV** inside; mains stays in a UL-listed brick. Fused rails (7.5 A pumps, 5 A motion, 3 A logic), 18 AWG power,
  flyback diodes, common ground, drivers disabled by a boot-time pull-up until the app homes.
* Keep the electronics box closed; it hangs outside the right side, away from the gutter and drips.

## Status / known limits
All of this has been designed, simulated and tested in software. **None of it has run on real hardware yet.** Measure the
parts, bring up each channel with `firmware/pin_test.py`, and expect to tune: lgpio software step timing, IR sensing of clear
glass, the hanging hopper's weighing (cable drag, swing), ice cube size vs. the 50 mm barrel, GT2 ring tooth quality and belt tension, the DIY stir lift's
alignment, and the KPHM400 flow rates (calibrate `ml_per_sec`).
