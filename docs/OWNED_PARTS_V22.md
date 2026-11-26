# v2.2: Jim's owned motion parts and where they go

Source: Jim's Amazon order history (read-only, titles only, checked 2026-11-22).
`BOM.md` / `BOM.csv` show each owned line in the **Owned** column with `to_buy_usd = 0`.

## Owned part → v2.2 use

| Owned part | Qty used | Used in v2.2 for | Replaces (v2.1) | Saved |
|---|---|---|---|---|
| GT2 20T pulley, 5 mm bore (6 mm belt) | 1 | Turntable drive pulley on the NEMA17 (13.5:1 against the printed 270T GT2 ring) | Printed 20T spur pinion | – |
| GT2 20T toothless idler with bearings, 5 mm bore | 1 + 3 | 1 = belt tensioner on the slotted idler post; 3 = rim rollers under the table edge (on M5 axles) | 608ZZ bearings (none owned) | ~$8 |
| Iverntech NEMA17 + 310 mm T8 lead screw + nut | 1 | Stir lift Z axis (screw drives the printed carriage) | 300 mm linear-rail module | ~$62 |
| 8 mm hardened rod, 300 mm | 2 | Stir lift guide rods (±21 mm from the screw) | (part of the module) | – |
| LM8UU | 4 | Stir carriage (2 per rod) | (part of the module) | – |
| Bronze bushing 8 × 12 × 15 | 1 | Bottom block: steadies the lead screw tip | – | – |
| 2020 extrusion 400 mm | 2 | Stir spine and ice-tower upright | 2 × 300 mm extrusion | ~$12 |
| 5 mm rigid coupler | 1 | Spoon to the 5 mm brass sleeve / stir motor shaft | 4→5 mm flex coupler | ~$6 |
| 304 stainless rod 5 × 300 mm | 1 | Stir spoon shaft (cut to 230 mm) | 316 rod | ~$9 |
| Drag chain R15 | 1 | Stir motor and limit-switch leads on the moving carriage | – | – |

Owned value in the BOM: **~$77**. The motion changes net **-$92** against v2.1.

## Still to buy for the motion system

- **6 in (150 mm) lazy susan bearing**: nothing owned fits (no slewing bearing or 608s).
- **GT2 6 mm closed loop, 600 mm (300T)**: the owned closed loops stop at 400 mm. The owned open belt works too if spliced, but a closed loop is far more reliable.
- **NEMA17 42 × 48 mm** for the turntable (the Iverntech is used by the stir lift).
- **M5 × 30 socket screws + M5 nylocs**: idler and roller axles.
- **Brass tube 5 mm OD**: sleeve/adapter for the spoon on the stir motor.
- Micro limit switch (stir Z home), TMC2209s, A3144 + magnets, as in v2.1.

## Not used (kept for later)

Gearmotors (N20/GA12), the SBR16 rails, LM5/LM3/LM4UU, other GT2 pulleys (16T/30T/36T/40T/60T), T8 kits and pillow blocks. A 60T pulley + 20T on the stir motor
could give a slower, stronger stir if the JGA25-370 ever stalls in a thick drink.
