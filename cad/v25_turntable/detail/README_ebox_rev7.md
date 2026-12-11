# Electronics box rev7 (updated) - box raised to sit on the support 2020, top at 80 mm

Jim: "80mm" - the top of the support 2020 is 80 mm above the table. Previous rev7 is backed up in `/workspace/ebox-rev7-backup/`.

## New z values
* Support 2020x300: x +-150, machine y 379-399, **z 60-80** (top 80).
* Extended side rails (drawn back past the uprights, y 270-560, inner faces x +-150): **z 60-80**, coplanar with the support, tops flush at 80.
  Chosen because the support spans BETWEEN the rails, so coplanar members put the support top at the rail top (80). The alternative
  (rails z 80-100, support hung under them) would put the support top at 80 only if it hangs from the rail bottom, which does not fit
  "installed on the rails" as well. The modelled rails in front of the uprights are z 80-100; the extension is drawn 20 mm lower to match.
* Whole box (lid, lower, upper) raised **+40 mm**: tray floor / box bottom **z 80** (was 40), box top **z 297.5** (upper), lid top z 297.
  x/y unchanged (machine y 380-500).

## Unchanged
Printed parts are identical to rev6/rev7: lower 120 g / 3.3 h (289.8 x 120 x 28, floor-down), upper 417 g / 11.1 h (back-plate-down).
Tabs on the short (+-x) ends, M3x10 + M3 T-nut (2). 6 U notches, ribs, 24 zip-tie slot pairs. Lid, hinge, latches frozen:
lid volume 182.913 cm3 = printed lid; hinge region 13.988 cm3 both; lid-to-lower / lid-to-upper 0.50 mm; lower/upper overlap 0.

## Clearances at the new height (closed)
| part | pumps | pump wall | uprights | rear tie/shelf beams/rails | tubes |
|---|---|---|---|---|---|
| lower | 27.1 (small pumps) | 62 | 70.2 | 81.6 | 83.9 |
| upper | 8.0 (big-pump motors) | 62 | 71.0 | 70 | 82.5 |
| lid | 115.1 | 167 | 176 | 182 | 192 |
| support 2020 | 36.4 | 63 | 69 | 89 | 89 |
| rail extensions | 23.4 | 19.1 | 0 (butt) | 0 (butt) | 34 |

Lid swing 0/30/60/90/92 deg, bare lid + board/cable envelope, machine parts (bottles ignored): minimum gap 85.0 mm (closed, big-pump motor),
110.0, 120.4, 135.7, 136.9 mm. Lid to its fixed half 0.11-0.50 mm. Nothing in the model is above z 240 behind the box, so nothing is above the box top (297.5).
Tightest new spot: lower to the small-pump motors 27.1 mm (was 49 at the old height).

Modelled bottle solids are ignored and hidden in the renders (Jim: plenty of room).

## Hardware
1 x Jim's 2020x300 support (existing), 2 x M3x10 button head + 2 M3 T-nuts (tabs), 5 x M4x35 joint screws, M3x30 hinge axle(s).
Screw the upper to the lower before setting the box on the support (3 joint-screw counterbores sit over the 2020).

## Print (PETG)
lower 120 g 3.3 h; upper 417 g 11.1 h; new parts 537 g 14.4 h; whole box less lid 624 g 16.9 h.
