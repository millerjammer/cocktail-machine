# Software (v25)

Python 3.10+ · FastAPI/uvicorn · SQLite · pyserial (Marlin) · smbus2 (MCP23017, PCA9685) · lgpio (HX711) · vanilla JS, no build step.

**v25 hardware:** a flat turntable with **6 pucks** (17HS4401, 7.5:1 GT2) and **spin-mix at station B**. At B a servo lowers a sprung
arm and a pancake 17HE08 wheel spins the puck **back and forth**. There's no ice station and no stir spoon: ice goes into the glass
by hand. The Pi runs this app and talks G-code to a **BTT Octopus V1.1 running Marlin** (A4988s) over the Pi's GPIO UART (TFT header; USB still works). Pumps run through an
I2C expander and one MOSFET board (big pumps 1–4); small pumps 5–8 are on the Octopus PWM fan ports FAN0–FAN3 (v25.1), the servo through a PCA9685 (or a Pololu Maestro), and the load cells through HX711s (2 of up to 6
enabled). See `../firmware/README.md` and `../docs/WIRING.md`.

```
cocktail/
  __main__.py     one process, three listeners: guest :8000, admin :8001, kiosk :8002 (asyncio + 3 uvicorn servers)
  app.py          Runtime (one shared Machine) + create_app(role) / create_apps(); admin routes exist ONLY on the admin app
  machine.py      scheduler: 6-puck pipeline (load S → pour N → spin-mix B → pickup S), pickup hold, e-stop, wait model,
                  admin calibration API (turntable, spin, scales, pumps, servos, Octopus console)
  carousel.py     Interlocks, Turntable (Marlin X in table degrees: home G28 X, CCW-finishing moves, per-stop offsets),
                  SpinMixer (servo park/engage, alternating Y strokes, quick-stop)
  pumps.py        PumpController: timed parallel runs, pour-to-weight (sequential, heaviest first), watchdog, e-stop abort
  db.py           SQLite: orders, pumps (mapping/calibration/levels), settings (all calibrations persist here)
  hw/marlin.py    MarlinSerial: line numbers + checksums, ok/Resend/busy handling, timeouts, M400/M114/M119, emergency
                  M410/M112 bypass, reconnect.  FakeMarlin: a timed, fault-injectable Marlin twin for the simulator/tests
  hw/servo.py     PCA9685 + Pololu Micro Maestro (compact protocol) + sim, behind one ServoBus / NamedServo interface
  hw/pi_io.py     MCP23017 / PCF8575 expanders, pump outputs "pca:N" (PCA9685 ch, PWM) | "mcp:N" | "pcf:N" | "gpio:N" | "fan:N" (M106) | "m42:PIN"
  hw/hx711.py     HX711 reader (Pi 4 / Pi 5)
  hw/sim.py       simulation twin: table angle from FakeMarlin, pucks, glass weights, pump flow, scales, spin arm
  simapi.py       /api/sim/* (admin port only)
  static/         guest, admin (calibration), kiosk (iPad), sim pages; tt.js = 6-puck turntable diagram
config/config.yaml   ports, carousel/turntable, spin, octopus, hardware (expander, servos, scales), pump → output + bottle seed
config/recipes*.yaml menus (method build|mix, mix_s, ice_g = by-hand guide, density for weighed pours)
deploy/              install.sh, cocktail.service (3 ports, dialout/i2c/gpio), kiosk-setup.sh (optional Pi screen), uninstall.sh
scripts/             all_off.py (systemd ExecStopPost), make_qr.py
tools/               screenshots_v25.py (playwright), latency_table.py
tests/               pytest: serial driver vs fake serial, port separation, scales, spin-mix, 6-puck cap, scheduler, API, menus
```

## Run
```bash
./run_sim.sh                 # simulator: guest :8000, admin :8001 (+ /sim), kiosk :8002   (SPEED=10 ./run_sim.sh)
./run_tests.sh               # pytest
python -m cocktail --help    # --sim --speed --octopus COM5 --guest-port ... --single-port --menu --host-ip --config --db
```
On Windows use `run_sim.bat` / `run_sim.ps1` and `run_tests.bat` (see "Running on a Windows PC" below).

## Running on a Windows PC
Put this `software` folder in `C:\Users\mille\source\repos\cocktail-machine\` (or keep the whole repo there) and double-click:

| File | Does |
|---|---|
| `run_sim.bat` | creates `.venv` (`py -3 -m venv .venv`) on first run, installs `requirements-dev.txt`, starts the simulator on guest **8000**, admin **8001**, kiosk **8002**, and opens the admin page in the browser |
| `run_sim.ps1` | same from PowerShell: `.\run_sim.ps1`, or `.\run_sim.ps1 -Octopus COM5 -Speed 10`; `-NoBrowser` to skip the browser. If scripts are blocked: `powershell -ExecutionPolicy Bypass -File .\run_sim.ps1` |
| `run_tests.bat` | installs the dev requirements and runs pytest (simulation only) |

Pass extra options through: `run_sim.bat --octopus COM5`, `run_sim.bat --guest-port 9000 --admin-port 9001 --kiosk-port 9002`.
`set SPEED=10` before `run_sim.bat` for 10× speed.

* **No Pi libraries needed.** `requirements.txt` only has PC-friendly packages. lgpio, gpiozero and smbus2 are imported lazily
  (only when real Pi hardware is built) and listed in `requirements-pi.txt` behind `platform_machine == 'aarch64'` markers.
  Off a Raspberry Pi the app always starts in simulation (`simulation: auto`).
* **Database:** on Windows the SQLite file is `%LOCALAPPDATA%\cocktail-machine\cocktail.db` (a user-writable folder, so the
  repo can be in OneDrive/read-only). On the Pi it stays in `software/data/`. Override with `--db` or `COCKTAIL_DB`.
* **LAN / iPad / phone:** the servers bind to `0.0.0.0` and the banner prints the LAN URLs (`http://192.168.x.y:8000/` guest,
  `:8002/` kiosk, `:8001/` admin). **Windows Firewall** pops up "Allow Python to communicate on these networks" the first time:
  tick **Private networks** and Allow, otherwise phones and the iPad can't connect. If you missed it: Windows Security →
  Firewall & network protection → Allow an app through firewall → Python.
* **Hybrid mode (real Octopus, simulated rest):** `run_sim.bat --octopus COM5`, `.\run_sim.ps1 -Octopus COM5`, or set
  `COCKTAIL_OCTOPUS_PORT=COM5`. The Octopus link is the real board over USB serial (pyserial; install the board's USB driver
  if Windows doesn't show a COM port). Turntable, spin wheel and the **small pumps on FAN0–FAN3 are real**; the MCP23017 pumps,
  scales and the PCA9685 servo stay simulated. Find the COM port in Device Manager → Ports (COM & LPT), or in
  **Admin → Octopus → Octopus link**, which lists all serial ports with **Connect** (and "simulated Octopus" to go back).
  Switching is refused while drinks are on the table.

`--single-port` serves everything on one port (dev only: admin is then reachable from the guest URL).
Environment overrides: `COCKTAIL_SIM=1`, `COCKTAIL_SIM_SPEED`, `COCKTAIL_GUEST_PORT` (alias `COCKTAIL_PORT`), `COCKTAIL_ADMIN_PORT`,
`COCKTAIL_KIOSK_PORT`, `COCKTAIL_ADMIN_PIN`, `COCKTAIL_HOST_IP`, `COCKTAIL_CONFIG`, `COCKTAIL_DB`, `COCKTAIL_MENU`.

## Pi ↔ Octopus over UART (TFT header)
The Pi talks to the Octopus over header-pin UART instead of USB, and is powered from the Octopus **J26** header.

**Wiring (3 wires, 3.3 V logic both sides, no level shifter):**
| Octopus TFT header | Pi GPIO header | Signal |
|---|---|---|
| TX = **PA9** (USART1) | pin 10 = **GPIO15** (RXD) | Octopus → Pi |
| RX = **PA10** (USART1) | pin 8 = **GPIO14** (TXD) | Pi → Octopus |
| GND | pin 6, 9 or 14 (GND) | common ground |

Leave the TFT header's 5V and RST pins unconnected. Unplug the USB cable between the Pi and the Octopus.

**Pi power from J26:** J26 5V → Pi pin 2/4 (5 V), J26 GND → Pi pin 6/14 (GND). Use short wire of 24 AWG or thicker (thin
Dupont jumpers can brown the Pi out), and don't plug in the Pi's own USB-C supply at the same time.

**Pi setup:**
1. `sudo raspi-config` → *Interface Options* → *Serial Port*: "login shell over serial?" → **No**; "serial port hardware enabled?" → **Yes**.
2. Add to `/boot/firmware/config.txt` (older OS: `/boot/config.txt`):
   ```
   dtoverlay=disable-bt
   ```
   This puts the full PL011 UART on GPIO14/15 (otherwise the Bluetooth mini-UART is there, and it is unreliable at 250000 baud).
3. `sudo reboot`. `/dev/serial0` now points to the PL011 UART.
4. Flash the UART firmware (`firmware.bin` with `SERIAL_PORT_2 1`), see `../firmware/README.md`.

**Config:** `config/config.yaml` → `octopus.port: /dev/serial0`, `octopus.baud: 250000`. A named port is used as given (no
auto search). For USB instead, set `port: auto`.

**Smoke test:** stop the service, then
```bash
sudo systemctl stop cocktail
.venv/bin/python scripts/uart_check.py            # opens /dev/serial0 @ 250000, sends M115, prints the reply
```
A `FIRMWARE_NAME:Marlin 2.1.2.10 ... MACHINE_TYPE:Cocktail v25` line followed by `ok` means the link works.

## Three ports, one machine
| Port | Who | Serves |
|---|---|---|
| **8000 guest** | phones (the QR code points here) | menu, ordering, order tracking, `/api/events` |
| **8001 admin** | Jim's phone / iPad (PIN) | `/` = admin, `/sim`, `/qr-card`, `/api/admin/*`, `/api/sim/*`, `/docs` |
| **8002 kiosk** | the bar iPad | `/` = kiosk (full-screen web app), `/manifest.webmanifest`, read-only state |

All three share **one** `Machine` (one process, one serial port). Admin and simulator routes **are not registered** on the guest
and kiosk apps (404, not just 401), so a guest can't reach them even with the PIN. Ordering is only on the guest port. For real
isolation, firewall 8001 to your own devices if you like (`ufw allow from 192.168.1.0/24 to any port 8001`). Change ports in
`machine.ports` or with the env vars above.

## iPad kiosk (replaces the Pi-screen kiosk)
1. iPad on the same Wi-Fi. In **Safari** open `http://<pi-ip>:8002/` (the admin page shows the exact URL; give the Pi a DHCP
   reservation so it never changes).
2. **Share → Add to Home Screen** ("Bar"). Opened from the Home Screen it runs full-screen with no Safari bars
   (`apple-mobile-web-app-capable` + manifest).
3. **Settings → Display & Brightness → Auto-Lock → Never**, and keep the iPad on a charger.
4. **Guided Access:** Settings → Accessibility → Guided Access → On (set a passcode). Open the Bar app, **triple-click** the
   top/side button → Start. Guests can't leave the page. Triple-click + passcode to exit.
5. The page reconnects by itself after Wi-Fi blips or Pi restarts. Landscape is the intended layout.
`deploy/kiosk-setup.sh` (Chromium kiosk on a screen attached to the Pi) still works as a secondary option:
`kiosk-setup.sh http://localhost:8002/`.

## Admin (port 8001) - calibration checklist
Works on a phone and an iPad. Settings persist in the DB (`settings` table) and survive restarts.
1. **Octopus:** status, firmware, M114/M119 read, console (`M503`, `M119`…), Reconnect. Motion commands are refused while drinks
   are on the table.
2. **Turntable:** Home; jog by stop, by degrees (±0.1/±1/any) or by motor steps; **Go to** any stop; **Save offset** at the
   current position for that stop; steps/° (default 200×16×7.5/360 = 66.6667), speed, accel, home offset; **Test lap**.
3. **Spin-mix:** live servo slider → Save as PARK / ENGAGE; park/engage buttons; wheel rpm, reverse interval, accel; mix test
   (engaged or in free air).
4. **Load cells:** per stop enable/disable (S and N on by default), live grams (1 s refresh), Tare, Cal with a known weight, pins shown.
5. **Pumps:** bottle/ingredient, level/capacity/full, ml/s; Prime 6 s; Run N s; **Cal by cup** (run N s, then Enter ml) or
   **Cal by scale** (weighs at N and sets ml/s using the ingredient's density); enable/disable.
6. **Servo channel test:** any PCA9685/Maestro channel, µs slider, release.
7. **E-STOP** button pinned at the top: M410 + every output off + M18. Release, then Home.

## Pouring
* **By weight** whenever the pour stop (N) has an enabled scale: one pump at a time, heaviest liquid first (syrups `density: 1.25`),
  stopping early by `weight_lead_s` × flow for what's still in the tube. An empty bottle (no weight gain for 4 s) aborts with
  "no flow". **Timed** (ml ÷ ml/s, pumps in parallel) when N has no scale, or set `machine.pour_mode: timed`.
* **Speed-controlled pumps (v25.2):** all 8 pumps are on PCA9685 channels 0–7 (`out: "pca:N"`, 50 Hz PWM, shared chip with the servo on
  ch 15; `fan:N` Octopus fan ports work the same way). Each has **fast duty**,
  **slow duty**, **min start duty** (1–255, M106 S values), **slow ml/s** and **finish slow for last N ml**, seeded in
  `config.yaml` and overridden in Admin (stored in the DB). A pour runs at fast duty for the bulk and slow duty for the last
  N ml; a dose ≤ N ml is all slow. By weight: switch to slow when the scale reaches target − N ml. Big pumps 1–4 are on/off.
  Firmware kickstart (150 ms full power) applies on every start from off.
* Cup detection (S pickup check and the N pre-pour check): the scales read the WHOLE weight on the pad, so a cup is present when the reading is >= **empty puck + cup minimum** (`hardware.scale_defaults.puck_g` 103 g + `cup_min_g` 10 g = 113 g). Admin → Load cells edits both (persisted, beats config) and **Use as empty puck** measures the puck for one scale (redo after a Tare). A failed check reports measured vs needed grams. The spin station has an on/off tick box in Admin → Spin-mix (`POST /api/admin/spin/enable`); off = recipes skip mixing. Glass detection at S uses the S scale. Without a scale at S, a
  glass is assumed when the guest presses "Go" and a pickup is assumed after `pickup_hold_s`.

## Scheduler in one paragraph
Each **cycle**: every stop whose puck holds a glass that still needs that station (`load` at S, `pour` at N, `mix` at B) runs its
task in its own thread; wait for all; then, if anything needs to move, rotate (interlocked: Octopus connected, homed, arm parked,
wheel still, no pump on). Express moves skip idle stops. A finished drink rides back to S and is held for pickup. **Only 6 pucks:**
at most 6 drinks are on the table. New orders start only when the free puck is at S, so with 6 ready drinks waiting for pickup the
queue simply waits (the wait estimate includes this bound). E-stop: M410, everything off, M18, un-homed, in-progress → failed,
waiting → re-queued, then Admin → Home.

## HTTP API
| Method & path | Port | Purpose |
|---|---|---|
| `GET /` | all | guest / admin / kiosk page (by port) |
| `GET /qr.png` · `/qr-wifi.png` · `/api/info` · `/api/menu` · `/api/state` · `/api/wait` · `/api/events` (SSE) | all | read-only |
| `POST /api/orders {name, drink_id}` · `/api/orders/{id}/go` · `/cancel` | guest | order, "my glass is on the puck", cancel |
| `GET /api/admin/status` · `POST /api/admin/login` | admin | everything the admin page shows |
| `POST /api/admin/estop {on}` · `/home` · `/pause` · `/resume` · `/stop` · `/queue/clear` · `/clean` | admin | bar control |
| `POST /api/admin/turntable/jog {indexes|degrees|steps}` · `/goto {index}` · `/test` · `/save-offset` · `/settings` | admin | turntable |
| `POST /api/admin/spin/servo {deg}` · `/spin/park` · `/spin/test {seconds, engage}` · `/spin/settings` | admin | spin-mix |
| `GET /api/admin/scales` · `POST /api/admin/scales/{pos}/enable|tare|calibrate` | admin | load cells |
| `PATCH /api/admin/pumps/{id}` · `POST …/prime|run|calibrate/run|calibrate/set|calibrate/weigh` | admin | pumps |
| `POST /api/admin/servo {controller, channel, us}` | admin | raw servo channel test |
| `GET /api/admin/octopus` · `POST /api/admin/octopus/send {line}` · `/reconnect` | admin | Marlin console |
| `GET /api/sim/state` · `POST /api/sim/action` | admin (sim only) | simulator |
| `/api/admin/menu`, `/menu/profile`, `/menu/loadout`, `/menu/theme` | admin | menus |
| `GET/POST /api/admin/recipes`, `PUT/DELETE /recipes/{id}`, `POST /recipes/{id}/hidden`, `/recipes-restore`, `POST/DELETE /api/admin/ingredients` | admin | recipe editor (stored in the DB) |
Admin calls need the `X-Admin-Pin` header.

## Adding drinks / ingredients
**Admin → Recipes** adds, edits, hides and deletes drinks (and adds catalog ingredients). Those edits live in the database (`data/cocktail.db`, settings key `recipe_overlay`) and are layered over the YAML, so `git pull` never overwrites them and a deleted built-in stays deleted until you press Restore. Each recipe has an **Ice** setting: *No ice*, *Ice always* (cup comes with ice, recipe volumes already allow for it) or *Ice optional* (the guest picks Ice / No ice when ordering; with ice every ingredient is reduced by `ice_reduction_pct`, default `machine.ice_volume_reduction_pct` = 30 %, editable in Admin → Recipes). The choice is stored on the order (`ice`, `vol_factor`) and the load prompt becomes "Place your cup with ice at the load station" (otherwise "Place your cup at the load station"). Water is in the catalog (`optional_bottle`): put it on a pump in Admin → Pumps to enable the Water drink.

`recipes.yaml` is the *classic* menu; `recipes_<name>.yaml` adds profiles (switch in Admin → Menu). Volumes in ml;
`method: build` or `mix` with `mix_s` (3-30 s; v22's `stir`/`stir_s` still load as mix). `ice_g` is shown to the guest as
the ice to put in by hand. Set `density` on syrups for exact weighed pours. Fizzy toppers are `top:` (hand-poured), never pumped.
