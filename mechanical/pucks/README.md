# Cup pucks

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/puck_ring_rev5.step`](step/puck_ring_rev5.step) | 6 | PETG | 43 g, 1.2 h each | Joint face on the bed, rim up. |
| [`step/puck_base_rounded_rev5.step`](step/puck_base_rounded_rev5.step) | 6 | PETG | 16.6 g, 0.5 h each | Joint (cup-floor) face on the bed, curved sliding bottom up. Joined to the ring with 3 × M3×6 low-head cap screws from below. |
| [`step/tpu_finger_soft_rev5.step`](step/tpu_finger_soft_rev5.step) | 18 (soft or firm) | TPU 95A | 0.8 g, 0.16 h each | 3 fingers per puck. Back face on the bed. **TODO: which of soft/firm is the one in use is not recorded; print one type.** |
| [`step/tpu_finger_firm_rev5.step`](step/tpu_finger_firm_rev5.step) | (see above) | TPU 95A | 0.8 g, 0.16 h each | Alternative to the soft finger. |
| [`step/puck_assembled_rev5.step`](step/puck_assembled_rev5.step) | - | - | - | Do not print. Reference assembly of ring + base + fingers. |

Each puck is a **ring** (the cup well, Ø90 outside) plus a **rounded base** (a curved sole that slides over the weigh-pad seam), joined by **3 × M3×6 low-head socket cap screws (DIN 7984)** installed from the bottom into 2.9 mm self-tap holes in the ring. Three TPU fingers per puck press into dovetail slots in the ring to grip the cup. 6 pucks: about 358 g and 10.6 h in PETG; 18 fingers: about 14 g and 2.9 h in TPU.

The empty puck weighs **about 103 g** (a puck with a cup and no ice about 123 g). That number matters for cup detection: see [`docs/USING.md`](../../docs/USING.md).
