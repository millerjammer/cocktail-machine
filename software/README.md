# Software

Python 3.10+ · FastAPI · SQLite · vanilla JS (no build step) · gpiozero/lgpio on the Pi.

```
cocktail/
  app.py          FastAPI routes: pages, guest API, admin API, SSE, QR
  machine.py      v2 scheduler: station pipeline, turntable cycle, pickup hold, e-stop/recovery, planning, maintenance
  carousel.py     Turntable (homing, indexing), Interlocks, IceStation (weight metering, jam retry), Stirrer (Z, spin, rinse)
  pumps.py        PumpController: concurrent timed runs, watchdog, e-stop abort
  db.py           SQLite store: orders, pumps (mapping/calibration/levels), settings
  events.py       thread-safe SSE broadcaster
  config.py       YAML config + env overrides, Pi detection
  qr.py           QR + Wi-Fi QR payloads
  hw/             hardware layer (GPIO, lgpio steppers, MCP23017, HX711 x2, servo) + simulation twins (turntable, ice, IR)
  static/         guest.html/js, admin.html/js, kiosk.html, qrcard.html, tt.js (turntable diagram), style.css
config/config.yaml    machine, carousel, ice, stir, hardware pins, pump->bottle seed mapping
config/recipes.yaml   classic menu: 8 ingredients, 12 cocktails (ml, method build|stir, ice_g, stir_s) + bottle loadout
config/recipes_christmas.yaml   Christmas menu: 17 drinks (7 wine, 2 zero-proof), hand-poured `top:` toppers, garnish notes, per-drink emoji
deploy/               install.sh, cocktail.service, kiosk-setup.sh, uninstall.sh
scripts/              make_qr.py (print QR PNG), all_off.py (systemd safety)
tests/                49 pytest tests: core, app/API, carousel, menus, PC prototype (sim API, queue policy, ETAs, gzip SSE, LAN IP)
```

## Run
```bash
./run_sim.sh                 # simulation on :8000 (SPEED=5 ./run_sim.sh pours 5x faster)
./run_tests.sh               # pytest
python -m cocktail --help    # --sim --speed --port --config --db
```
Environment overrides: `COCKTAIL_SIM=1`, `COCKTAIL_SIM_SPEED`, `COCKTAIL_PORT`, `COCKTAIL_ADMIN_PIN`, `COCKTAIL_CONFIG`, `COCKTAIL_DB`, `COCKTAIL_RECIPES`.

## HTTP API
| Method & path | Who | Purpose |
|---|---|---|
| `GET /` · `/admin` · `/kiosk` · `/qr-card` | all | pages |
| `GET /qr.png` · `/qr-wifi.png` | all | QR images (order URL / Wi-Fi join) |
| `GET /api/info` · `/api/menu` · `/api/state` | guest | machine info, menu with availability, queue snapshot |
| `GET /api/events` | guest | **SSE** stream of snapshots (queue, progress, machine state) |
| `POST /api/orders {name, drink_id}` | guest | queue a drink → `{id, token}` (token kept in localStorage) |
| `POST /api/orders/{id}/go {token}` | guest | "my glass is on the front puck, start" (when no IR sensor) |
| `POST /api/orders/{id}/cancel {token}` | guest | cancel while still queued |
| `GET /api/admin/status` | admin | snapshot + pumps + scale + stats |
| `PATCH /api/admin/pumps/{id}` | admin | ingredient, ml_per_sec, level_ml, capacity_ml, enabled, refill |
| `POST /api/admin/pumps/{id}/prime` · `/calibrate/run` · `/calibrate/set` | admin | maintenance |
| `POST /api/admin/clean` · `/stop` · `/pause` · `/resume` · `/queue/clear` | admin | bar control |
| `POST /api/admin/orders/{id}/cancel` · `/go` | admin | cancel/abort, force start |
| `GET/POST /api/admin/scale[/tare|/calibrate]` | admin | pour-station load cell |
| `POST /api/admin/home` | admin | home stir Z then turntable (required after boot errors and every e-stop) |
| `POST /api/admin/turntable/jog {indexes|degrees}` | admin | jog (degree jogs un-home the table) |
| `GET /api/admin/interlocks` | admin | homed, moving, stir up, busy stations, what blocks rotation |
| `POST /api/admin/ice/test {grams}` · `/ice/reverse {seconds}` · `/ice/tare` · `/ice/calibrate {grams}` · `/ice/clear-fault` | admin | ice station |
| `POST /api/admin/stir/test {seconds}` · `/stir/rinse` | admin | stir station |
| `GET /api/admin/menu` | admin | v2.1: current menu profile, available profiles, bottle loadout (+ whether pumps match), hand toppers, theme |
| `POST /api/admin/menu/profile {profile}` | admin | switch menu (`classic`, `christmas`, … = `recipes_<name>.yaml`); refused while orders are queued |
| `POST /api/admin/menu/loadout` | admin | map pumps 1–8 to the menu's loadout and mark them full (after swapping bottles) |
| `POST /api/admin/menu/theme {mode}` | admin | seasonal theme `auto` (follow menu) / `on` / `off` |
Admin calls need the header `X-Admin-Pin`.

## Scheduler in one paragraph
Each **cycle**: for every station whose slot holds a glass that still needs that station (`load` waits for a new glass
at A, `ice`, `pour`, `stir`), run its task in its own thread; wait for all; then, if anything needs to move, rotate one index
(interlocked: no pump, auger or lowered spoon). A finished glass is held at A for `pickup_hold_s` (or until the IR sensor sees
it lifted). Failures (jam, empty bottle, missing glass) mark the drink failed but let it ride back to A. E-stop: everything off,
steppers disabled and un-homed, in-progress → failed, waiting → re-queued; nothing moves until Admin → Home.

## Adding drinks / ingredients
**Menus (v2.1):** `recipes.yaml` is the *classic* profile; any `recipes_<name>.yaml` next to it is another profile
(`title`, optional `theme: christmas`, `loadout:` pump → ingredient, `hand_toppers:`). Drinks should set `emoji` (unique per menu; falls back to 🍹), and may add `base`,
`garnish` (shown at pickup) and `top: [{name, ml, abv}]` for anything fizzy that's poured by hand - never put carbonated
liquids on a peristaltic pump. Pick the startup menu with `machine.menu_profile` / `COCKTAIL_MENU`, or switch in Admin → Menu.

Add the ingredient under `ingredients:` and the drink under `drinks:` in `recipes.yaml` (volumes in ml; `method: build` or `stir` with `stir_s`, `ice_g` in grams), restart, then map a pump to the
ingredient in Admin. The menu hides any drink whose ingredients aren't loaded or are too low, after accounting for orders already queued.
