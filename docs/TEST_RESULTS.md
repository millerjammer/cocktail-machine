# Test results (v2.2, with the v2.1 record below)

v2.2 run on 2026-11-22 ~15:50 PST on Linux x86_64, simulation mode. **Nothing here has run on real hardware.**

## v2.2 summary
* **pytest: 54 passed** in the main tree (Python 3.13.5 and 3.10.22) and **54 passed** in the PC prototype (same software tree,
  `diff -r` identical). New `tests/test_latency.py`: v2.2 drive config (3600 steps per index, step rates ≤ 8 kHz), model
  latency of every Christmas drink < 80 s, express moves (Poinsettia goes A→C→A as two 3-slot moves), and sim latency of
  the two slowest drinks (Frosty Mulled Wine, Yule Log) < 90 s. Stir tests updated for the async rinse; the interlock test now
  allows the spoon to spin in the rinse cup while the table turns (it's above the table).
* **Order → ready, every Christmas drink, empty queue** (`tools/latency_table.py --speed 4`): 20-65 s with a 3 s glass
  placement, 25-70 s with 8 s. v2.1 was 38-138 s. Full table in `docs/LATENCY_V22.md`.
* **50-guest load test** (PC prototype, `tools/loadtest.py`, 20x): 50/50 served, **141 drinks/h**, 50th guest waits
  **22.6 min** (quoted 23.7 min), median 12.6 min. v2.1: 83 drinks/h, 37.5 min.
* **Clearance: 13/13 PASS** (new: `belt_vs_static`, `drive_vs_feet`, `under_vs_gutter`; `hub_sweep` now uses the GT2 hub).
  `under_vs_gutter` first failed on three under-deck parts touching the gutter wall (r 178): the motor-mount outer tabs, the
  hall-sensor mount plate and a pour-base corner (the last two already in v2.1). All three were trimmed.
* All 46 STLs export cleanly and fit the K1 Max's 300 mm bed.


# v2.1 record

Run on 2026-11-22 08:50 PST on Linux x86_64, Python 3.13.5, simulation mode. **Nothing here has run on real hardware.**

## v2.1 summary
* **pytest: 36 passed** (30 from v2 + 6 new in `tests/test_menus.py`: profiles listed, Christmas menu loads/validates
  (no shaking, toppers well-formed, ≥4 wine drinks, ≥1 zero-proof), Christmas loadout = 8 still bottles covering every
  drink with alcohol-free mocktails, classic loadout = default config, switch menu → apply loadout → theme on/off via the
  admin API, switch refused while an order is queued). `test_admin_carousel_endpoints` now retries a benign 409 "busy"
  that could occur right after the previous motion settled (seen once under load).
* **Live sim, Christmas menu** (`COCKTAIL_MENU=christmas`, `tools/live_sim.py PORT christmas`): Rudolph's Mule (via the real
  guest UI), Christmas Sangria and Frosty Mulled Wine pipelined around the turntable, all served. Screenshots in
  `docs/screenshots/christmas/`. Classic live sim re-run as a regression check (`docs/live_sim_log.txt`): 3/3 served.
* **Clearance: 10/10 PASS** incl. the new `ice_fill_access` (fill funnel + scoop column above the lid port vs load cell,
  bracket, yoke, stir unit, head, pumps, frame) and `ice_vs_rest` with the v2.1 hopper/lid plug.
* All 42 STLs export cleanly and fit the K1 Max bed (re-exported: all 8 ice parts incl. new `ice_lid_plug`, `ice_fill_funnel`).

<details><summary>pytest -v (v2.1)</summary>

```
tests/test_app.py::test_pages_and_health PASSED                          [  2%]
tests/test_app.py::test_drink_pours_through_queue PASSED                 [  5%]
tests/test_app.py::test_fifo_order_and_positions PASSED                  [  8%]
tests/test_app.py::test_guest_limits_and_validation PASSED               [ 11%]
tests/test_app.py::test_admin_auth_and_pump_ops PASSED                   [ 13%]
tests/test_app.py::test_estop_requeues_waiting_order PASSED              [ 16%]
tests/test_app.py::test_phone_go_button_when_ir_misses_glass PASSED      [ 19%]
tests/test_app.py::test_admin_carousel_endpoints PASSED                  [ 22%]
tests/test_carousel.py::test_rotation_requires_homing PASSED             [ 25%]
tests/test_carousel.py::test_no_rotation_while_stirrer_down_or_pump_on PASSED [ 27%]
tests/test_carousel.py::test_no_lowering_or_pouring_while_turntable_moves PASSED [ 30%]
tests/test_carousel.py::test_ice_meters_by_weight PASSED                 [ 33%]
tests/test_carousel.py::test_ice_jam_reverse_and_retry_recovers PASSED   [ 36%]
tests/test_carousel.py::test_ice_persistent_jam_faults_safely PASSED     [ 38%]
tests/test_carousel.py::test_out_of_ice PASSED                           [ 41%]
tests/test_carousel.py::test_stir_cycle_lowers_spins_raises_rinses PASSED [ 44%]
tests/test_carousel.py::test_scheduler_pipelines_three_drinks PASSED     [ 47%]
tests/test_carousel.py::test_estop_cuts_all_motion_and_needs_home PASSED [ 50%]
tests/test_carousel.py::test_ice_jam_during_service_still_serves_drink PASSED [ 52%]
tests/test_carousel.py::test_db_migrates_v1_schema PASSED                [ 55%]
tests/test_core.py::test_recipes_valid_and_twelve PASSED                 [ 58%]
tests/test_core.py::test_bad_recipe_rejected PASSED                      [ 61%]
tests/test_core.py::test_every_drink_makeable_with_default_bottles PASSED [ 63%]
tests/test_core.py::test_pins_unique_and_safe PASSED                     [ 66%]
tests/test_core.py::test_recipe_v2_fields PASSED                         [ 69%]
tests/test_core.py::test_controller_concurrency_and_volume PASSED        [ 72%]
tests/test_core.py::test_estop_aborts_and_all_off PASSED                 [ 75%]
tests/test_core.py::test_watchdog_forces_pump_off PASSED                 [ 77%]
tests/test_core.py::test_plan_and_availability PASSED                    [ 80%]
tests/test_core.py::test_qr PASSED                                       [ 83%]
tests/test_menus.py::test_profiles_listed_and_valid PASSED               [ 86%]
tests/test_menus.py::test_christmas_menu_loads PASSED                    [ 88%]
tests/test_menus.py::test_christmas_loadout_is_8_still_bottles_and_covers_every_drink PASSED [ 91%]
tests/test_menus.py::test_classic_loadout_matches_default_config PASSED  [ 94%]
tests/test_menus.py::test_switch_menu_apply_loadout_and_theme PASSED     [ 97%]
tests/test_menus.py::test_switch_refused_with_active_orders PASSED       [100%]
======================== 36 passed, 1 warning in 52.25s ========================
```
</details>

<details><summary>Christmas live sim log</summary>

```
Live sim on port 8093, wall-clock seconds (server --speed applies)
    0.7s  idx=0  state=moving     busy=-              Jim:in_progress/loaded  Bob:queued/-  Cy:queued/-
    1.5s  idx=1  state=running    busy=load           Jim:in_progress/transit  Bob:waiting_glass/load  Cy:queued/-
    2.0s  idx=1  state=moving     busy=-              Jim:in_progress/transit  Bob:in_progress/loaded  Cy:queued/-
    2.7s  idx=2  state=running    busy=load,ice       Jim:in_progress/ice  Bob:in_progress/transit  Cy:waiting_glass/load
    3.2s  idx=2  state=running    busy=ice            Jim:in_progress/ice  Bob:in_progress/transit  Cy:in_progress/loaded
    6.5s  idx=2  state=moving     busy=-              Jim:in_progress/ice  Bob:in_progress/transit  Cy:in_progress/loaded
    7.3s  idx=3  state=running    busy=ice,pour       Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   10.2s  idx=3  state=running    busy=pour           Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   17.3s  idx=3  state=running    busy=-              Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   17.8s  idx=3  state=moving     busy=-              Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   18.6s  idx=4  state=running    busy=ice,pour       Jim:in_progress/to_pickup  Bob:in_progress/pour  Cy:in_progress/ice
   20.8s  idx=4  state=running    busy=pour           Jim:in_progress/to_pickup  Bob:in_progress/pour  Cy:in_progress/ice
   38.8s  idx=4  state=running    busy=-              Jim:in_progress/to_pickup  Bob:in_progress/pour  Cy:in_progress/ice
   39.3s  idx=4  state=moving     busy=-              Jim:in_progress/to_pickup  Bob:in_progress/pour  Cy:in_progress/ice
   40.1s  idx=5  state=running    busy=pour,stir      Jim:in_progress/to_pickup  Bob:in_progress/stir  Cy:in_progress/pour
   48.5s  idx=5  state=running    busy=pour           Jim:in_progress/to_pickup  Bob:in_progress/stir  Cy:in_progress/pour
   66.7s  idx=5  state=running    busy=-              Jim:in_progress/to_pickup  Bob:in_progress/stir  Cy:in_progress/pour
   67.5s  idx=5  state=moving     busy=-              Jim:in_progress/to_pickup  Bob:in_progress/stir  Cy:in_progress/pour
   68.3s  idx=0  state=running    busy=stir           Jim:ready/pickup  Bob:in_progress/to_pickup  Cy:in_progress/stir
   76.9s  idx=0  state=moving     busy=-              Bob:in_progress/to_pickup  Cy:in_progress/stir
   77.6s  idx=1  state=pickup     busy=-              Bob:ready/pickup  Cy:in_progress/to_pickup
   79.1s  idx=1  state=moving     busy=-              Cy:in_progress/to_pickup
   79.9s  idx=2  state=pickup     busy=-              Cy:ready/pickup
   81.2s  idx=2  state=idle       busy=-              

Screenshots: {"pipeline": "7.3s busy=['ice', 'pour']", "ready": "68.3s"}

Results:
  #1 Jim  Rudolph's Mule         done   Enjoy!
  #2 Bob  Christmas Sangria      done   Enjoy!
  #3 Cy   Frosty Mulled Wine     done   Enjoy!
```
</details>

<details><summary>check_clearance.py (v2.1)</summary>

```
PASS  bottles_frame          74.9s  
PASS  glass_sweep           112.5s  
PASS  table_sweep           117.7s  
PASS  foot_sweep             57.9s  
PASS  hub_sweep              33.7s  (face contact only: overlap bbox 152.0x152.0x0.0 mm, 0 mm^3)
PASS  ice_vs_rest           255.2s  (face contact only: overlap bbox 40.0x0.0x18.3 mm, 0 mm^3)
PASS  ice_fill_access        74.8s  
PASS  stir_vs_rest          214.1s  (face contact only: overlap bbox 60.0x20.0x20.0 mm, 0 mm^3)
PASS  stir_cup_vs_glass      16.7s  
PASS  spoon_down_vs_puck    122.3s
```
</details>

---

# Test results (v2) - kept for reference

Run on 2026-11-21 19:11 PST on Linux x86_64, Python 3.13.5, simulation mode. **Nothing here has run on real hardware**: the sim
models the turntable, ice hopper/auger (incl. jams), stirrer, IR sensors, pumps and both load cells.

## pytest: 30 passed
New in v2: `test_carousel.py` (homing required, rotation interlocks, no pour/lower while moving, ice metering, jam
recovery, persistent jam fault, out of ice, stir cycle, 3-drink pipelining, e-stop needs re-home, jam during service, v1→v2
DB migration) plus v2 pin-safety, recipe-field, admin-endpoint and e-stop/home API tests.
```
tests/test_app.py::test_pages_and_health PASSED                          [  3%]
tests/test_app.py::test_drink_pours_through_queue PASSED                 [  6%]
tests/test_app.py::test_fifo_order_and_positions PASSED                  [ 10%]
tests/test_app.py::test_guest_limits_and_validation PASSED               [ 13%]
tests/test_app.py::test_admin_auth_and_pump_ops PASSED                   [ 16%]
tests/test_app.py::test_estop_requeues_waiting_order PASSED              [ 20%]
tests/test_app.py::test_phone_go_button_when_ir_misses_glass PASSED      [ 23%]
tests/test_app.py::test_admin_carousel_endpoints PASSED                  [ 26%]
tests/test_carousel.py::test_rotation_requires_homing PASSED             [ 30%]
tests/test_carousel.py::test_no_rotation_while_stirrer_down_or_pump_on PASSED [ 33%]
tests/test_carousel.py::test_no_lowering_or_pouring_while_turntable_moves PASSED [ 36%]
tests/test_carousel.py::test_ice_meters_by_weight PASSED                 [ 40%]
tests/test_carousel.py::test_ice_jam_reverse_and_retry_recovers PASSED   [ 43%]
tests/test_carousel.py::test_ice_persistent_jam_faults_safely PASSED     [ 46%]
tests/test_carousel.py::test_out_of_ice PASSED                           [ 50%]
tests/test_carousel.py::test_stir_cycle_lowers_spins_raises_rinses PASSED [ 53%]
tests/test_carousel.py::test_scheduler_pipelines_three_drinks PASSED     [ 56%]
tests/test_carousel.py::test_estop_cuts_all_motion_and_needs_home PASSED [ 60%]
tests/test_carousel.py::test_ice_jam_during_service_still_serves_drink PASSED [ 63%]
tests/test_carousel.py::test_db_migrates_v1_schema PASSED                [ 66%]
tests/test_core.py::test_recipes_valid_and_twelve PASSED                 [ 70%]
tests/test_core.py::test_bad_recipe_rejected PASSED                      [ 73%]
tests/test_core.py::test_every_drink_makeable_with_default_bottles PASSED [ 76%]
tests/test_core.py::test_pins_unique_and_safe PASSED                     [ 80%]
tests/test_core.py::test_recipe_v2_fields PASSED                         [ 83%]
tests/test_core.py::test_controller_concurrency_and_volume PASSED        [ 86%]
tests/test_core.py::test_estop_aborts_and_all_off PASSED                 [ 90%]
tests/test_core.py::test_watchdog_forces_pump_off PASSED                 [ 93%]
tests/test_core.py::test_plan_and_availability PASSED                    [ 96%]
tests/test_core.py::test_qr PASSED                                       [100%]
======================== 30 passed, 1 warning in 51.58s ========================
```

## Live end-to-end sim: 3 drinks through the real server
`python -m cocktail --sim --speed 3 --port 18471` + `python tools/live_sim.py 18471` (Playwright drives the guest UI for
Jim's Cosmopolitan (stirred); Bob's Margarita and Cy's Daiquiri go in through the API; glasses are auto-placed/removed by
the sim). Times are wall-clock at 3x speed. Note the cycle where **ice, pour and stir all run at once**, and that the table
only moves (`state=moving`) with no station busy. Screenshots in `docs/screenshots/`.
```
Live sim on port 18471, wall-clock seconds (server --speed applies)
    0.8s  idx=0  state=moving     busy=-              Jim:in_progress/loaded  Bob:queued/-  Cy:queued/-
    1.5s  idx=1  state=running    busy=load           Jim:in_progress/transit  Bob:waiting_glass/load  Cy:queued/-
    2.0s  idx=1  state=moving     busy=-              Jim:in_progress/transit  Bob:in_progress/loaded  Cy:queued/-
    2.8s  idx=2  state=running    busy=load,ice       Jim:in_progress/ice  Bob:in_progress/transit  Cy:waiting_glass/load
    3.3s  idx=2  state=running    busy=ice            Jim:in_progress/ice  Bob:in_progress/transit  Cy:in_progress/loaded
    4.8s  idx=2  state=moving     busy=-              Jim:in_progress/ice  Bob:in_progress/transit  Cy:in_progress/loaded
    5.6s  idx=3  state=running    busy=ice,pour       Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
    8.6s  idx=3  state=running    busy=pour           Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   14.6s  idx=3  state=running    busy=-              Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   15.1s  idx=3  state=moving     busy=-              Jim:in_progress/pour  Bob:in_progress/ice  Cy:in_progress/transit
   15.9s  idx=4  state=running    busy=ice,pour,stir  Jim:in_progress/stir  Bob:in_progress/pour  Cy:in_progress/ice
   18.2s  idx=4  state=running    busy=pour,stir      Jim:in_progress/stir  Bob:in_progress/pour  Cy:in_progress/ice
   27.0s  idx=4  state=running    busy=pour           Jim:in_progress/stir  Bob:in_progress/pour  Cy:in_progress/ice
   27.3s  idx=4  state=running    busy=-              Jim:in_progress/stir  Bob:in_progress/pour  Cy:in_progress/ice
   27.8s  idx=4  state=moving     busy=-              Jim:in_progress/stir  Bob:in_progress/pour  Cy:in_progress/ice
   28.6s  idx=5  state=running    busy=pour           Jim:in_progress/to_pickup  Bob:in_progress/to_pickup  Cy:in_progress/pour
   42.0s  idx=5  state=running    busy=-              Jim:in_progress/to_pickup  Bob:in_progress/to_pickup  Cy:in_progress/pour
   42.5s  idx=5  state=moving     busy=-              Jim:in_progress/to_pickup  Bob:in_progress/to_pickup  Cy:in_progress/pour
   43.3s  idx=0  state=running    busy=stir           Jim:ready/pickup  Bob:in_progress/to_pickup  Cy:in_progress/stir
   54.4s  idx=0  state=moving     busy=-              Bob:in_progress/to_pickup  Cy:in_progress/stir
   55.1s  idx=1  state=pickup     busy=-              Bob:ready/pickup  Cy:in_progress/to_pickup
   56.4s  idx=1  state=moving     busy=-              Cy:in_progress/to_pickup
   57.2s  idx=2  state=pickup     busy=-              Cy:ready/pickup
   58.4s  idx=2  state=idle       busy=-              

Screenshots: {"pipeline": "5.6s busy=['ice', 'pour']", "ready": "43.3s"}

Results:
  #1 Jim  Cosmopolitan done   Enjoy!
  #2 Bob  Margarita    done   Enjoy!
  #3 Cy   Daiquiri     done   Enjoy!
```

## Mechanical clearance (`mechanical/check_clearance.py`, OpenSCAD 2021.01 intersections)
Empty intersection = PASS; zero-volume face contact (parts that are meant to sit on each other) = PASS.
```
PASS  bottles_frame          72.8s  
PASS  glass_sweep           102.6s  
PASS  table_sweep           109.8s  
PASS  foot_sweep             55.4s  
PASS  hub_sweep              32.0s  (face contact only: overlap bbox 152.0x152.0x0.0 mm, 0 mm^3)
PASS  ice_vs_rest           240.8s  (face contact only: overlap bbox 40.0x0.0x18.3 mm, 0 mm^3)
PASS  stir_vs_rest          207.4s  (face contact only: overlap bbox 60.0x20.0x20.0 mm, 0 mm^3)
PASS  stir_cup_vs_glass      15.9s  
PASS  spoon_down_vs_puck    118.7s
```
Also: all 40 STLs export cleanly ("Simple: yes", no CGAL warnings) and fit the K1 Max bed (`mechanical/stl_report.py`).
Renders (`mechanical/renders/`) inspected by eye: bottles fully behind the frame, spoon stops above the puck at full depth,
hopper clears the top rails, nothing intersects the turntable sweep.
