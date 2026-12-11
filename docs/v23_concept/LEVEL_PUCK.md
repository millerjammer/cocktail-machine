# v2.3 concept — Level-ride pucks on two phase-shifted tracks

A follow-on to [CAM_TRACK.md](CAM_TRACK.md). Same cup, stations, planform and sleeve: Dart / Solo Ultra Clear TP9D, 90 mm puck, \(R_g = 134\) mm, deck Ø 392 mm, 500 × 490 mm frame. Same Z table at the *puck centre* (load −6, ice +12, pour +22, stir +14, C/D/A +24, B +10). What changes is the carriage under the puck.

The earlier single-axle design kept the cup plumb with a sleeve bushing while two wheels on one axle rode one rail. Jim’s refinement puts a **wheel at each corner** and sends the **front and rear pairs down separate tracks**, so the carriage stays level because both axles see the same height at the same time — not because the sleeve is holding it.

## Why two tracks, and why they can’t share a rail

On a ramp, two wheels on the *same* circular rail, a wheelbase apart, sit at different heights. A long wheelbase would tilt the drink. To stay level, the leading wheels and the trailing wheels must run on **different rails whose profiles are the same shape, shifted by the wheelbase angle**.

Those two rails cannot sit at the same radius — they would occupy the same space, and at any given angle they are usually at *different* heights (that is the phase shift). They also cannot be stacked in Z on one radius, because the two profiles cross. So the rails have to sit **side by side**.

A rectangular four-corner stance also needs an inner and an outer wheel on each axle. That means **four rail lanes in one plane**:

| Lane | Radius | Role |
|---|---|---|
| Inner leading | 114 mm | front-inner wheel |
| Inner trailing | 124 mm | rear-inner wheel |
| Outer leading | 144 mm | front-outer wheel |
| Outer trailing | 154 mm | rear-outer wheel |

Both axles are 30 mm long. The rear axle is staggered 10 mm outboard of the front one, so the plan is a shallow parallelogram, not a perfect square. That is the price of packing four lanes around \(R_g = 134\) mm with equal-length axles. The 90 mm puck still sits on the centreline. A true trapezoid with the leading wheels on the innermost and outermost lanes would give a narrow 16 mm rear stance; the staggered 30 mm + 30 mm layout is more stable.

Profiles are defined against *angle*, not arc length. The inner wheels travel a shorter arc than the outer ones, but they share a radial axle, so they always see the same machine angle and the same Z.

Do **not** put all four wheels on two concentric rings (inner + outer only). Front and rear would then share a rail and the carriage would tilt on every ramp — the original problem.

## Key numbers

- **Wheelbase:** 44 mm at \(R_g\) → **18.8°** of machine angle. Eight carriages at 45° (105 mm pitch) still have ~35 mm of clearance.
- **Track pack:** ~47 mm radially (lane centres 114–154 mm, 7 mm rail tops, 3 mm gaps). Fits between the hub (~70 mm) and the deck rim (196 mm). Inner guide wall at r ≈ 106 mm.
- **Wheels:** four **625ZZ** (5 × 16 × 5 mm) per puck, in printed forks at the corners. One **623ZZ** side roller against the inner guide, so the stagger does not walk the carriage out in radius.
- **Axles** lie on radial lines (pointing at the turntable centre) so both wheels of a pair share one angle.
- **Phase shift:** if \(z(\theta)\) is the puck-centre height from the cam-track note, and \(\alpha = 9.4°\):

  \[
  z_\text{lead}(\varphi) = z(\varphi - \alpha),\qquad
  z_\text{trail}(\varphi) = z(\varphi + \alpha).
  \]

  When the puck centre is at \(\theta\), the leading wheels are at \(\theta+\alpha\) and the trailing wheels at \(\theta-\alpha\), and both axles sit at \(z(\theta)\). The carriage is level on ramps and on flats.

- **Ramps** are unchanged and still ≤ 13.1° (load → ice is the steepest). Each track is only a shifted copy of the same profile, including the 12° work flats (now centred under each axle, not under the puck centre) and the 135° high plateau.
- **Stack:** 8 mm carriage plate under the 28 mm puck body, 2 mm fork, 16 mm wheels. \(z_\text{track} = z_\text{puck top} - 40\) mm (2 mm lower than the single-axle note). Lowest rail top is −46 mm at load.
- **Extra height under the deck:** about **4–6 mm** versus the single-rail concept (thicker plate + a weigh-frame beam). Footprint is unchanged; the riser may grow by that much.
- **Sleeve:** still a 93.5 mm ID pocket in the deck that *pushes* in θ and lets the carriage move freely in Z. It is no longer responsible for keeping the puck plumb, so the 12 mm skirt can stay as a light guide and anti-rotate (drip lip stays outboard). The fixed funnel at Glass/load is unchanged.

## Weighing

A single 20 mm isolated pad cannot catch both axles — they are 44 mm apart. Lengthening every flat to cover the whole wheelbase would steal too much ramp.

**Recommended: one rigid weigh-frame per station, on a single 5 kg TAL220.** The frame carries four short isolated rail pads (a leading pair and a trailing pair, 44 mm apart) at the same height, with 1.2 mm gaps to the fixed rails. Tare includes the frame. When the carriage is stopped, all four wheels sit on the pads and the cell sees carriage + puck + cup + drink. The 9 g cup-drop at load still clears a 2 g threshold; C/D/A still see a guest pickup.

Flush the pads to the neighbouring rails within **0.2 mm**. Because the four pads are one printed or aluminium piece, they are coplanar by construction — much easier than flushing eight independent segments. Do this at all eight stops, as before. LEDs stay on the frame.

A drain at the load valley still catches drips that run downhill. The frame’s beam sits *below* the rail tops so it does not become a drip ledge.

## Parts (Amazon search terms, estimated)

Estimates only, in addition to the earlier cam-track list.

- **625ZZ bearings**, 5 × 16 × 5 mm — 32 wheels (4 per puck) plus a few spares. Search “625ZZ 5x16x5”. Estimate **$18–28** for a 50-pack.
- **623ZZ**, 3 × 10 × 4 mm — 8–16 side rollers. Search “623ZZ 3x10x4”. Estimate **$8–12**.
- **M3 × 20–25 mm axle screws** or 5 mm dowel + clips. Estimate **$8–12**.
- **5 kg TAL220 bar cells + HX711** — still **eight**, not sixteen. Search “TAL220 5kg HX711”. Estimate unchanged, about **$40–60**.
- Extra PETG for four-lane cam segments and eight weigh-frames: roughly **double** the printed cam volume versus the single rail, still a couple of K1 Max trays. Estimate **+$8–15** in filament.

The Sequent MOSFET HAT, pumps, PSU, e-stop, WS2812B and cup-dispenser parts do not change.

## Risks

- **Phase alignment.** If the leading and trailing rings are clocked wrong by more than about half a degree, the carriage will tilt or the wheels will climb a step. Print the four lanes of each 45° sector as *one* segment so the shift is in the CAD, not in the assembly. Joints stay in the middle of ramps.
- **Four-wheel rock.** Inner and outer rails of the same axle are nominally the same Z, but print error can lift one wheel. Give one axle a light rocker (a few degrees about the radial axis) or a 1–2 mm sprung wheel rather than a fully stiff four-point chassis.
- **Stagger / yaw.** The parallelogram plan puts a small yaw load into the sleeve and the side roller. Keep the inner guide and the lozenge sleeve.
- **Weigh-frame flush.** Two pad locations × four lanes, still one piece, but both gaps (front and rear) must be flush. Check with a straight-edge and a feeler on first assembly.
- **Part count.** 32 wheels instead of 16, four lanes instead of one, eight weigh-frames instead of eight simple pads. None of that changes the GPIO story (still eight HX711s, shared SCK or a mux).
- Pinch at high unload, binding on a badly aimed axle, and the 0.2 mm rail step remain as in the cam-track note. Centrifugal load at a 0.5 s index is still negligible.

The cup, the 8-station layout, the Ø 392 mm deck and the 500 × 490 mm frame do not change.
