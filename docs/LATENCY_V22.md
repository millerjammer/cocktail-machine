# v2.2 latency: every drink ≤ 90 s from order to ready

**Target:** one drink, empty queue, guest orders → drink is back at the front (station A) and marked ready in **≤ 90 s**.
**Result (simulation): 20-65 s with a quick 3 s glass placement, 25-70 s with a slow 8 s one.** v2.1 was 38-138 s, and
5 of 12 drinks were over 90 s. Nothing here has run on real hardware yet; the pump flow rates and the stepper speeds are
the numbers to check first.

How it was measured: `software/tools/latency_table.py --speed 4` runs the real scheduler in simulation, orders each
drink alone (ice refilled, rinse finished, glass placed after N s) and times order → `ready`. The **model** column is the
scheduler's own ETA (`Machine` ETA model); it is deliberately a few seconds pessimistic so the quote on the guest's phone
doesn't undershoot. `--speed 4` is used because at 20x the simulator's sleep overhead inflates the stir and rinse times.

| Drink | Stations | Ice g | Pour s (v2.1 → v2.2) | Stir s | v2.1 order→ready (s) | **v2.2, 3 s placement** (s) | v2.2, 8 s placement (s) | v2.2 model (3 s) | Line cost v2.1 → v2.2 (s) |
|---|---|---|---|---|---|---|---|---|---|
| Poinsettia | pour | 0 | 30 → 10 | 0 | 52 | **22** | 27 | 25 | 34 → 15 |
| Mistletoe Royale | pour | 0 | 17 → 8 | 0 | 38 | **20** | 25 | 23 | 21 → 13 |
| Frosty Mulled Wine | ice+pour+stir | 90 | 80 → 22 | 8 | 138 | **63** | 67 | 67 | 84 → 30 |
| Christmas Sangria | ice+pour+stir | 120 | 60 → 16 | 6 | 119 | **57** | 62 | 62 | 64 → 28 |
| Christmas Eve Sour | ice+pour | 120 | 33 → 17 | 0 | 64 | **38** | 43 | 43 | 37 → 22 |
| Christmas Cosmo | ice+pour+stir | 120 | 30 → 10 | 12 | 94 | **56** | 62 | 61 | 34 → 34 |
| Rudolph's Mule | ice+pour | 150 | 30 → 10 | 0 | 63 | **33** | 38 | 39 | 34 → 17 |
| Yule Log Old Fashioned | ice+pour+stir | 120 | 40 → 11 | 20 | 113 | **65** | 70 | 70 | 44 → 42 |
| Sleigh Ride | ice+pour+stir | 120 | 30 → 10 | 10 | 93 | **54** | 59 | 59 | 34 → 32 |
| Red Ribbon Gimlet | ice+pour+stir | 120 | 33 → 13 | 12 | 98 | **60** | 65 | 65 | 37 → 34 |
| Jingle Juice Spritz | ice+pour | 120 | 40 → 12 | 0 | 66 | **34** | 39 | 39 | 44 → 17 |
| Reindeer Punch | ice+pour+stir | 100 | 40 → 17 | 6 | 89 | **57** | 61 | 60 | 44 → 28 |

Max / mean order→ready: v2.1 **138 / 86 s**; v2.2 **65 / 47 s** (3 s placement), 70 / 52 s (8 s placement). Mean line cost 42.6 → 26.0 s per drink.

*Line cost* = how long that drink holds the machine in a continuous queue (sets drinks/hour).

## What changed to get there

| Change | Where | Effect |
|---|---|---|
| **High-flow pumps** (Kamoer KPHM400, ~5.5 ml/s, 5 × 8 mm tube) on pumps 1-4 and 8: vodka, bourbon, red wine, pomegranate, cranberry | BOM, `config.yaml` (`ml_per_sec: 5.5`), `pump_bracket_hf`, `bottle_stopper_hf`, dispense head | Biggest win: 120 ml of wine 80 s → 22 s. Pumps 5-7 (orange liqueur, lime, mulling syrup) pour ≤ 20 ml and stay standard. |
| **Express turntable moves** | `machine.py` `_express_k()`, `config.yaml` `express_moves: true` | The table goes straight to the next station that has work instead of stepping slot by slot, e.g. a pour-only drink is two 3-slot moves (A→C→A); a full ice+pour+stir drink skips the empty slots after D. |
| **Faster belt-driven table** (GT2 13.5:1, 1/8 step, 6000 steps/s, 12000 steps/s²) | `config.yaml`, `config.py`, mechanical | One 60° index ~1.2 s (v2.1 ~1.6 s); 180° in ~2.4 s. |
| **Background spoon rinse** | `carousel.py` `Stirrer` (`rinse_async: true`) | Once the spoon is above the table, the table can leave the stir station while the spoon rinses. Interlocks now key off "spoon clear of the table", not "spoon idle". |
| **ETA model rebuilt** | `machine.py`, `Turntable.move_time()` | Uses the real trapezoid move profile, per-stop overhead and the stir travel, so quotes match the new behaviour. |

Considered and **not** done:
* **Ice and pour at the same time** (one station): saves only one express move (~1-1.5 s) for iced drinks, but needs the
  ice chute and the dispense head over the same glass and makes the pour scale useless while ice is dropping. Not worth it.
* **Faster stir Z** (1/4 step): the TMC2209 in standalone mode only offers 1/8, 1/16, 1/32 and 1/64 microstepping, so Z
  stays at 1/8 step, 200 steps/mm, 40 mm/s (8 kHz). With UART wiring 1/4 step would allow ~70 mm/s and save ~1 s per
  stirred drink. Optional.
* **Shorter stirs**: the Yule Log's 20 s stir is the slowest drink (65-70 s) and still has 20 s of margin; recipes unchanged.

## Throughput and the 50-guest rush

| | v2.1 | **v2.2** |
|---|---|---|
| Mean line cost, Christmas mix | 42.6 s | **26.0 s** |
| Model throughput (`latency_table.py`) | ~85 drinks/h | **~135-138 drinks/h** |
| 50-guest load test, 20x (PC prototype) | 83 drinks/h, 50th guest 37.5 min, median 20 min | **141 drinks/h, 50th guest 22.6 min** (quoted 23.7), median 12.6 min |
| 50-guest load test, 5x | – | 152 drinks/h, 50th guest 20.7 min (quoted 23.8), median 10.5 min |

In a 50-order rush the first drinks take longer than the single-drink numbers (~1.5-2 min), because the table fills all
6 slots and every cycle waits for its slowest station. The ≤ 90 s target is for a drink ordered when the machine is free.

Re-run:
```bash
cd software && python tools/latency_table.py --speed 4 --md /tmp/latency.md            # 3 s placement
python tools/latency_table.py --speed 4 --place-s 8 --md /tmp/latency_p8.md            # 8 s placement
pytest tests/test_latency.py
```
