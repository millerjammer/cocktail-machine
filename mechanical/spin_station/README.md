# Spin-mix station (station B)

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/upper_disc_spin.step`](step/upper_disc_spin.step) | 1 (replaces upper_disc) | PETG | 126 g, 3.4 h | Same as the upper disc plus 12 × Ø4.9 mm holes (2 per pocket) for the roller screws. You can drill an already printed disc with the jig instead. |
| [`step/spin_base.step`](step/spin_base.step) | 1 | PETG | 21 g, 0.7 h | Foot on the bed, column and towers up. 2 × M5 into the rail-top T-nuts. |
| [`step/spin_arm.step`](step/spin_arm.step) | 1 | PETG | 9 g, 0.3 h | Plate on the bed, pin up. |
| [`step/drive_wheel.step`](step/drive_wheel.step) | 1 | PETG | 12 g, 0.4 h | Wheel top on the bed, collar up. Two 44 × 3.5 O-ring grooves. |
| [`step/roller_drill_jig.step`](step/roller_drill_jig.step) | 1 | PETG | 13 g, 0.4 h | Only needed to drill an already-printed upper disc. |
| [`step/spin_station_assembly_engaged.step`](step/spin_station_assembly_engaged.step) | - | - | - | Do not print. Reference assembly with the arm engaged (334 × 363 mm in the assembly frame). |

## How it works

Station B (150°, back-left) is the spin-mix station. Every puck pocket in the upper disc has **two free-spinning rollers** (GT2 20T toothless idlers, 5 mm bore, Ø18 flanges, on M5 screws self-tapped into 4.9 mm holes). A swing arm pivots on a base bolted to the top of the −x 2020 rail. The arm carries a **pancake NEMA 17 (17HE08)** with the printed **drive wheel** (two 44 × 3.5 mm O-rings as the tyre). An **extension spring** pinches the puck between the wheel and its rollers with about 6 N, and the puck spins in place. A **servo (MG996R class, PCA9685 channel 15)** only *parks* the arm out of the way. The stepper runs on the Octopus's Y driver and turns back and forth (reversing agitation).

Hardware (from the CAD notes): 12 × M5×16 (button or socket) with 24 M5 washers (one under each idler, one under each head) for the deck rollers, 2 × M5×10 + 2 T-nuts for the base, 1 × M5×16 socket cap + washer for the arm pivot, 4 × M3×8 motor-to-arm, 1 × M3×5 or ×6 set screw wheel-to-shaft, 4 × M4×12 servo-to-base (self-tapped), 1 spring (about OD 6 to 7 mm, 0.8 to 0.9 mm wire, 18 to 20 mm hook-to-hook, about 1 N/mm), 2 × O-ring 44 × 3.5 mm (AS568-224, soft 50A grips best).

Full detail: [`cad/v25_turntable/spin_mix/README_spin_mix.md`](../../cad/v25_turntable/spin_mix/README_spin_mix.md).
In the software the spin step can be switched off (Admin, Spin-mix tab): the arm parks and drinks still finish.
