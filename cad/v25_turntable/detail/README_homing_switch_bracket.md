# Turntable X homing-switch bracket (Jim t320u)

Generator: homing_switch_bracket.py (run with /workspace/cqenv/bin/python). Parts: A (rail foot + arm), B (switch carrier).
Drawn for the FRONT cross stick (y -91..-71, z 80..100 in dparams_v25.py); mirror both parts for the rear stick.

- Trigger: an M3x16 screw driven UP into the underside of the 120T hub's bottom flange (z 103) at r 33.5 (hub wall r30..37.2, solid z 103..111), 8 mm in, ~8 mm of shank + head hanging below.
- A: 44 x 64 x 14 (print as mounted). 2 x M5x10 countersunk into 2 sliding T-nuts (20 apart) in the stick's underside slot; 5.6 x 1.2 tongue segments key into the slot. Two M4 radial slots (14 mm travel). Side ribs to z 88.
- B: 35.4 x 22 x 20 (print plate-flat). 2 standoffs Dia 6.5 x 5, 19 apart, M3 self-tap (2.9). Foot has 2 M4 self-tap holes (3.9). Clamped to A with 2 x M4x12 + washer from below.
- Switch: 2 x M3x12 (switch holes 3.3, standoff holes 2.9).
- Homing: Marlin backs off 12 deg (= 7 mm of arc at r 33.5). The pin must hit the lever's free tip first so the switch releases within that back-off.
