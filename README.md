# Miller Mixology: an automated cocktail machine

A guest scans a QR code, picks a drink on their phone, puts a cup on the machine, and a turntable carries it to a
pour station where eight peristaltic pumps fill it **by weight**. Optionally the cup is spun to mix, then it is carried
back to the front for pickup.

It was designed and built by Jim Miller (a Raspberry Pi, a 3D printer, a lot of 2020 aluminium extrusion and a messy garage)
and is run at his annual Cookies and Cocktails party.

> **Status:** works on the real machine and in a full simulator. The mechanical files in this repo are the **v25** design
> (flat 6-puck turntable). Anything about v2.x (ice station, stir spoon, OpenSCAD parts) is **legacy**, see [Legacy](#legacy-v2x-material).

<!-- TODO(Jim): photo of the finished machine (hero shot) -->
<!-- TODO(Jim): photo of the machine being built in the garage (2 photos coming) -->
<!-- TODO(Jim): video of the machine making margaritas at the party -->

| | |
|---|---|
| **Hero photo** | _placeholder: finished machine_ |
| **Build photos** | _placeholder: 2 photos from the garage_ |
| **Video** | _placeholder: margaritas at the party_ |

## How it works

1. **Order.** A guest scans the QR code on the machine and opens the guest page (port **8000**) on their phone. They enter a
   name and pick a drink (and ice, for drinks that allow it). The order joins the queue.
2. **Load.** When it is their turn the guest is told to put their cup on the front (load) station. The table can tell a cup
   is there from the load-station scale (or the guest taps **Go**, or the host presses the POUR button).
3. **Pour.** The turntable (a 17HS4401 stepper through a 6:1 GT2 belt, driven by a Marlin firmware on a BTT Octopus) swings
   the cup to the pour station under a fixed 8-tube nozzle. The pumps run **one at a time, heaviest first, fast then slow**, and
   stop when the HX711 load cell says the right weight has been added.
4. **Mix (optional).** At station B a servo swings a sprung arm so a small stepper-driven wheel spins the puck back and forth.
5. **Pickup.** The table carries the cup back to the front. The guest's phone says it is ready.

The bar is run from an **admin page** (port **8001**, PIN protected) and a **kiosk page** (port **8002**, meant for an iPad that shows
the table and queue).

## What is in the box

| Piece | What it is |
|---|---|
| Brain | Raspberry Pi (hostname `cocktails`) running a FastAPI app: guest, admin and kiosk ports in one process, SQLite for state and calibration |
| Motion | BTT Octopus V1.1 running Marlin 2.1.x (A4988 drivers): turntable on X (degrees), spin-wheel on Y, homing switch on X-STOP. The Pi talks G-code over the Pi UART (or USB) |
| Pumps | 8 peristaltic pumps (4 big, 4 small) through two 4-channel MOSFET boards, driven by a **PCA9685** PWM board: **pumps = `pca:0` to `pca:7`**, spin-arm servo on **channel 15** |
| Scales | **HX711** load-cell amplifiers: **S** (load and pickup, cup detection) and **N** (pour, weighed pours). Up to 6 stations can be fitted; 2 are used |
| Turntable | 6 cup pucks on a flat Ø280 mm disc pair; stations are S (front load/pickup), D, A, N (pour), B (spin-mix), C |
| Frame | 2020 and 2040 aluminium extrusion with 3D-printed parts (Creality K1 Max, PETG) |

## Repository map

| Path | Contents |
|---|---|
| [`docs/USING.md`](docs/USING.md) | **Just want one?** Set-up, guest ordering, admin, bottles, calibration, troubleshooting |
| [`docs/BUILDING.md`](docs/BUILDING.md) | **Makers:** bill of materials, printing, assembly order, wiring, firmware, Pi install, calibration |
| [`mechanical/`](mechanical/README.md) | Current CAD: STEP files by assembly, with quantity, material and print notes for every part |
| [`cad/`](cad/v25_turntable/) | The CadQuery (Python) scripts that generate the STEP files (`cad/v25_turntable/` is current; `v23` and `v24_2020` are earlier iterations) |
| [`software/`](software/README.md) | The Pi app, simulator, tests and installer |
| [`firmware/`](firmware/README.md) | How the Octopus firmware is set up and flashed (the Marlin tree itself is in [millerjammer/cocktail-machine-marlin](https://github.com/millerjammer/cocktail-machine-marlin)) |
| [`docs/WIRING.md`](docs/WIRING.md) | Block diagram and pin tables |
| `config/` (inside `software/`) | `config.yaml` (ports, turntable, scales, pumps) and the drink menus |

## Quick start

**Try it without any hardware** (simulator, on a PC or a Pi):

```bash
cd software
./run_sim.sh          # guest :8000, admin :8001 (+ /sim), kiosk :8002
./run_tests.sh        # pytest
```

**Install on the Raspberry Pi** (after cloning this repo to `~/cocktail-machine`):

```bash
cd ~/cocktail-machine/software && sudo bash deploy/install.sh
```

**Update a running machine:**

```bash
cd ~/cocktail-machine && git pull && cd software && sudo bash deploy/install.sh && sudo systemctl restart cocktail
```

Then open `http://<pi-address>:8000/` (guests), `:8001` (admin) and `:8002` (kiosk). See [docs/USING.md](docs/USING.md).

## Legacy (v2.x) material

The first design (v2.x) had an ice auger and a stir spoon and was modelled in OpenSCAD. It was never the machine that got built.
Those files are still here so history is not lost, but **do not build from them**:

* `mechanical/scad/`, `mechanical/stl/` and the OpenSCAD-era scripts in `mechanical/` (`build_stls.sh`, `check_clearance.py`, `print_estimates.py`, `PRINT_SETTINGS.md`, ...)
* `BOM.md`, `BOM.csv`, `BUILD_GUIDE.md` at the repo root (v2.2 bill of materials and build plan)
* [`docs/legacy/README_v2.2.md`](docs/legacy/README_v2.2.md) (the old top-level README)
* `cad/v23/` and `cad/v24_2020/` (earlier CadQuery iterations: carriage track, weigh-station frames, deck)

## Story

_TODO: link to the write-up / website page once it is published._

## License

_TODO: no license file has been chosen for this repository yet._ The firmware repo is Marlin, GPLv3.
