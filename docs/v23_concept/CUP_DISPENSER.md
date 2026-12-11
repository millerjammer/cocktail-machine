# v2.3 concept — Cup dispenser at Glass / load

A vertical, automatically fed cup magazine at the Glass / load stop. It drops one 9 oz disposable cup into a lifted puck, then lowers the puck onto the station load cell for confirmation and weigh-in. The plate still indexes in 45° steps; the other seven stations are unchanged. No slip ring is required.

## The cup we sized around

**Target: Dart / Solo Ultra Clear TP9D, 9 oz tall PET cold cup, rolled rim.** This is the common “9 oz clear plastic cup” in foodservice. It is taller and narrower than the squat TP9R (which has a 3.64 in rim and will not fit this throat).

| Dimension | Imperial (listed) | Metric (used) | Source |
|---|---|---|---|
| Rim / top OD | 3 1/8 in | **79.4 mm** | [WebstaurantStore TP9D listing](https://www.webstaurantstore.com/dart-solo-ultraclear-tp9d-9-oz-clear-pet-plastic-tall-cold-cup-pack/999TP9D.html) (“Top Diameter: 3 1/8 Inches”) |
| Base OD | 1 3/4 in | **44.5 mm** | Same listing (“Bottom Diameter: 1 3/4 Inches”) |
| Height | 3 13/16 in | **96.8 mm** | Same listing (“Height: 3 13/16 Inches”) |
| Nest pitch | typical 8–12 mm for rolled-rim PET | **10 mm nominal** (measure the sleeve: stack 10, divide the extra height by 9) | Design value; confirm on the pack you buy |
| Mass | not listed as a unit weight | **~8–10 g net**, ~9–12 g including bag/carton | Dart spec sheet case weight **23.6 lb / 1,000 cups** ([dart_solo_clear_pet_cups.pdf](https://www.webstaurantstore.com/documents/specsheets/dart_solo_clear_pet_cups.pdf)); 50-pack ship weight 1.36 lb. Heavier than the 3–5 g typical of thin PP party cups — easier for the load cell, not harder. Weigh a real cup at bring-up. |
| Pack | 50 / sleeve, 1,000 / case | Magazine holds one sleeve (~50) | Same Dart sheet |

Cross-check: Cole Papers lists the same cup as 3.79 in H, 3.1 in top, 1.76 in base. Champion lists 3.8 in / 3.1 in / 1.8 in. Compatible lids: Dart 610TS / 610TP (and DLR610 / DNR610 domes).

## Why the puck and plate can shrink

v2.2 / the first v2.3 sketch used a 100 mm puck for mixed glassware up to ~90 mm. A TP9D rim is only 79.4 mm, so the puck becomes a **90 mm tapered cradle** (about 4–5 mm of wall and flange each side) with a **50 mm foot**.

Eight 90 mm pucks with a 12 mm gap need a glass-centre radius

\[
R_g \ge (90 + 12) / (2\sin 22.5^\circ) = 133.3\ \text{mm}
\]

**Chosen: \(R_g = 134\) mm, plate outer radius 196 mm, plate Ø 392 mm.** Adjacent-centre distance is 102.6 mm; puck gap is 12.6 mm. That is close to v2.2’s 370 mm plate and **fits the existing 500 × 490 mm frame** (54 mm of margin from plate to frame). The earlier 8-position sketch with 100 mm pucks needed \(R_g = 145\) mm and a Ø 424 mm plate; that growth is no longer necessary if the machine is disposable-cup only.

| | v2.2 (6 pos, glasses) | First 8-pos sketch | **This concept (9 oz cups)** |
|---|---|---|---|
| Puck OD | 100 mm | 100 mm | **90 mm** |
| Glass / cup radius \(R_g\) | 130 mm | 145 mm | **134 mm** |
| Plate diameter | 370 mm | 424 mm | **392 mm** |
| Frame | 500 × 490 mm | maybe wider | **keep 500 × 490 mm** |

The puck well is a 22 mm deep taper that matches the cup sidewall (the cup is located by the cone, not by balancing on its 44.5 mm base). The rim stands clear of the puck so guests can grab it, and so ice / pour / stir clear the rim. Drain holes in the well floor.

## Mechanism options (and the pick)

| Option | How it works | Verdict |
|---|---|---|
| **4 helical-thread separator screws, one stepper, GT2 belt** | A 10 mm-lead hook under the rolled rim. One revolution of all four screws lowers the stack by one pitch and drops exactly one cup. | **Pick.** This is what commercial automatic “cup droppers” use. Fully printable screws and pulleys, one motor, deterministic 1-cup / 1-rev, no vacuum, and it plays nicely with a short Z-lift so the cup falls only a few millimetres. |
| Spring-finger / pawl escapement | A ring of sprung fingers or a sliding gate lets one rim past under gravity. | Fewer parts, but thin PET rims double-drop or jam when the fingers wear or the stack weight changes. Harder to print a consistent preload. |
| Vacuum picker | A small cup on a tube grabs the base and pulls one free. | Needs a pump, a seal, and more time. Bases are only 44.5 mm and slightly flexible. Overkill. |
| Off-the-shelf gravity dispenser (San Jamar style) | Friction ring, pull one cup by hand. | Fine for a self-serve counter, not for dropping a cup into a moving puck on a 45° index. |

**Chosen: vertical tube (~50 cups) + 4 printed helical screws on a GT2 belt, driven by one slim NEMA17, plus a 30 mm lead-screw lift under the puck.** A 28BYJ-48 could turn the screws, but a NEMA17 on a TMC2209 (already in the machine) makes a clean 1-rev move in half a second and we already stock them.

The lift is what makes this tidy. Fixed ramps at the station catch the puck foot as the plate arrives (same 1 mm rise as the other stops). A circular pad, smaller than the foot hole, then rises **30 mm through the hole**, carrying the puck up so the empty cradle sits ~5 mm below the hanging cup. The screws turn, the cup drops those 5 mm and is centred by the taper, the load cell sees the step, and the pad lowers back to the travel height. The seated cup’s rim is then ~25 mm below the screw tips, so it can index out under the throat.

## Geometry at Glass / load (local z, plate top = 0)

| Item | z (mm) |
|---|---|
| Plate top / lip | 0 |
| Pad top, lowered (1 mm above traveling foot) | −3 (foot / pad interface under the plate) |
| Puck shoulder when on the lowered pad | +1 |
| Cradle floor, lowered | +4 |
| Seated cup rim, lowered | +100.8 |
| Lift stroke | **30** |
| Cradle floor, raised | +34 |
| Hanging cup base (5 mm drop) | +39 |
| Rim-catch plane (underside of rolled rim) | ≈ +133.5 |
| Screw-tip / throat clearance over a seated, lowered cup | ≈ 24 mm |

A 50-cup stack at 10 mm pitch is \(96.8 + 49\times 10 = 587\) mm, plus a lid — about a **620 mm tube** above the screws. With the plate ~100 mm above the deck and the catch plane at ~134 mm above the plate, the tube cap is ~850 mm above the deck (~900 mm overall). That is taller than the v2.2 stir motor. A 25-cup short magazine (\(97 + 24\times 10 = 337\) mm tube, overall ~650 mm) is the easy height cut if the room is tight; the throat is the same either way. The tube sits at the **right-hand** side of the machine (Glass / load), not over the guest arc or the ice hopper. Brace it to a 2020 upright off the station bar.

## Rim-catch tolerance

- Thread hook reaches **1.2 mm** under the rim (crest at Ø 77.0 mm vs rim Ø 79.4 mm).
- Allow **±1.0 mm on rim OD** and **±0.5 mm on cup height** before reprinting screws (a typical sleeve stays inside that; confirm with calipers on the pack you buy).
- Hook is a rounded trapezoid, 2 mm thick, with a 15° lead-in and a 1-pitch runoff at the bottom so the rim is unsupported at the end of the turn.
- Screw lead is **10 mm** (replaceable printed parts). If the measured nest pitch is 8 or 12 mm, print a matching set — the lead should be equal to or slightly greater than the pitch, never shorter.
- Four screws at 90° on a **Ø 95 mm** pitch circle keep the stack centred if one hook is a little late.

## Firmware sequence (Glass / load)

```
PUCK_ARRIVED          plate index done, foot on pad, weight stable
    tare / check empty puck                  0.25 s
LIFT_UP               pad + puck to +30 mm   0.75 s
    top endstop or step count, 0.10 s pause
DROP_CUP              screws +1.00 rev       0.50 s
    wait for drop                            0.30 s
CONFIRM               Δw ≥ 2.0 g
    expected +8–10 g; average 3 samples      0.25 s
LIFT_DOWN             pad back to travel     0.75 s
WEIGH_IN              record empty-cup mass
    hand off to Ice                          —
                         total  ≈ 2.9 s
```

Retry and faults:

- **No weight step** after the first revolution: reverse 40°, run +1.00 rev once more. If still no step → `JAM_FAULT` (lights the station red, stops the cycle, admin must clear).
- **Δw > 20 g** (two cups, or a fallen stack) → `DOUBLE_DROP_FAULT`, do not index; lower the lift and wait for a human.
- **Lift stall** or endstop timeout → `LIFT_FAULT`.
- **Stack-low**: IR (or a lever + microswitch) at the “~10 cups left” mark in the tube; the kiosk can show “cups low” and keep running. A second flag at the last 1–2 cups, plus a failed CONFIRM with a clear throat IR, is `STACK_EMPTY`.
- Weigh only with both motors idle (200 ms settle) so the lead-screw vibration is gone.

Target is **under 5 s** per cup including one retry (~4.2 s). Comfortably inside the 90 s/drink budget; the dispenser is not the bottleneck.

## Sensing

- Station **5 kg TAL220 + HX711** already under this stop: tare the empty puck, confirm the drop, then use the same cell for the empty-cup weigh-in that Ice / Pour later compare against. 8–10 g is many counts on a 5 kg cell; even a 3–5 g party cup would still clear a 2 g threshold if we ever swap brands.
- **IR break-beam or lever** through the tube at the 10-cup line (stack-low) and, optionally, a second beam just above the screws (throat empty / jam).
- **Hall or optical** on one screw for a 1-rev home, plus top/bottom endstops (or stall-guard) on the lift.

## Failure modes

| Failure | Detection | Recovery |
|---|---|---|
| Cup stuck in the screws | No Δw; throat IR still blocked | Reverse/retry once, then jam fault |
| Two cups drop | Δw > 20 g | Double-drop fault, do not index |
| Stack empty | No Δw, throat IR clear, stack-low already true | Empty fault, prompt a refill |
| Lift binds / puck tilts | Endstop timeout or eccentric weight | Lift fault |
| Rim OD out of tolerance | Chronic jam or double-drop on a new sleeve | Reprint screws at the measured lead / hook |
| Plate indexes with the lift up | Interlock: index is not allowed unless the lift is down and the weight is stable | Firmware interlock |
| Drips into the well | Puck drain holes, plate already sloped to the gutter | Wipe at end of night |

## Parts

### Printed (PETG; food-contact-declared PETG + steel nozzle for anything that touches a cup)

| Part | Qty | Notes |
|---|---|---|
| `puck_cradle` | 8 + 2 | 90 mm, 22 mm tapered well, 50 mm foot boss |
| `puck_foot` | 8 + 2 | 50 mm, 14 mm long, locating dimple for the pad |
| `throat_housing` | 1 | Holds 4 screw towers, belt path, tube socket; hangs off the station bar |
| `separator_screw` | 4 + 2 | 10 mm lead, 1.2 mm hook, 30 mm threaded length, 8 mm shaft |
| `screw_pulley_20T` | 4 | Or print the pulley on the screw |
| `motor_bracket` + `belt_tensioner` | 1 each | Slim NEMA17, offset toward the back, out of the cup sweep |
| `belt_guard` | 1 | Keeps fingers and rims out of the GT2 loop |
| `tube_cap` + `tube_collar` | 1 each | Lid is removable for a 50-cup refill; IR window in the collar |
| `lift_base` | 1 | Bolts to the free end of the TAL220 |
| `lift_carriage` + `lift_pad` | 1 | Ø 48 mm pad, 30 mm stroke, rises through the 54 mm foot hole |
| `lift_rake_ramps` | 1 pair | **Fixed** to the frame, not on the pad, so they can sit under the plate |
| `ir_mount` / `low_stack_flag` | 1–2 | |

### Purchased (Amazon-searchable; prices are rough estimates, check the listing)

| Item | Search terms | Est. | Why |
|---|---|---|---|
| Solo Ultra Clear TP9D, 50-pack or 1,000-case | `Solo Ultra Clear TP9D 9 oz` | ~$6–8 / 50, ~$80–120 / case | The cup this throat is cut for |
| Clear PETG or polycarbonate tube, **85–87 mm ID**, ~24 in | `clear PETG tube 3.5 inch` or `90 mm OD 3 mm wall clear tube` | $15–25 | Magazine; 3.25 in ID is too tight for a 79.4 mm rim |
| Slim NEMA17 stepper (screws) | `NEMA17 slim 22 mm stepper 1.8 deg` | $8–12 | One rev = one cup |
| Slim NEMA17 or N20 + T8 (lift) | `T8 lead screw 8 mm pitch 100 mm` + `NEMA17` | $12–20 | 30 mm in < 1 s (3.75 rev at T8×8) |
| 2 × 6 mm guide rods ~80–100 mm, bushings | `6 mm linear rod 100 mm` `LM6UU` | $8–12 | Lift anti-rotate |
| GT2 6 mm belt, ~200–280 mm loop, 20T pulleys if not printed | `GT2 6mm closed loop 250mm` | $8–12 | Syncs the 4 screws |
| 5 kg TAL220 bar + HX711 | `TAL220 5kg load cell HX711` | $10 (already in the 8-cell plan) | Confirm drop + weigh-in |
| IR break-beam pair, 3–5 V | `IR break beam sensor 3mm` | $6–8 | Stack-low / throat |
| Hall or optical endstops, M3 hardware | `AH49E hall sensor` / `optical endstop` | $5–8 | Screw home, lift ends |
| Optional: 28BYJ-48 + ULN2003 | `28BYJ-48` | $3 | Cheap screw-motor alternative; slower, less clean than a NEMA17 |

**Rough add-on, bought parts only, excluding cups and the load cell already budgeted: about $60–90.**

## What to measure on the first sleeve before printing the screws

1. Rim OD, base OD, and height of 5 cups (expect ≈ 79.4 / 44.5 / 96.8 mm).
2. Nest pitch: height of 10 nested cups, minus one cup height, divided by 9.
3. Mass of one cup on a kitchen scale (expect ≈ 8–10 g).
4. Rolled-rim radial projection (how far the curl sticks out from the sidewall) — sets the hook depth.

Then print one set of screws, test 20 drops into a held puck, and only then print the extras.
