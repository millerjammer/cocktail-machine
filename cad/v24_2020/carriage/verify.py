"""Level-ride math, clearances, and interference vs the printed track."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import cparams as C
from profile import z_lane
from parts import (
    make_chassis, make_rocker, make_cylinder,
    place_chassis, place_rocker, place_cylinder,
    _place_wheel, _wheel_xy, carriage_compound,
)

HERE = Path(__file__).resolve().parent
PARENT_STEP = HERE.parent / "step"
WEIGH_STEP = HERE.parent / "weigh" / "step"


def level_check(step=2.0) -> None:
    """With equal tired radii, both axles must sit at the same Z at every angle."""
    print("Level-ride check (tired wheel radius = {:.1f} mm):".format(C.WHEEL_R))
    worst_axle = 0.0
    worst_pair = 0.0
    worst_a = 0.0
    worst_p = 0.0
    n = 0
    for proc in [i * step for i in range(int(360 / step))]:
        z_il = z_lane("IL", proc + C.ALPHA) + C.WHEEL_R
        z_ol = z_lane("OL", proc + C.ALPHA) + C.WHEEL_R
        z_it = z_lane("IT", proc - C.ALPHA) + C.WHEEL_R
        z_ot = z_lane("OT", proc - C.ALPHA) + C.WHEEL_R
        axle_delta = abs((z_il + z_ol) / 2.0 - (z_it + z_ot) / 2.0)
        pair_delta = max(abs(z_il - z_ol), abs(z_it - z_ot))
        if axle_delta > worst_axle:
            worst_axle, worst_a = axle_delta, proc
        if pair_delta > worst_pair:
            worst_pair, worst_p = pair_delta, proc
        n += 1
    print(f"  samples {n}, worst lead-vs-trail axle delta {worst_axle:.4f} mm at proc {worst_a:.1f}°")
    print(f"  worst inner-vs-outer on one axle {worst_pair:.4f} mm at proc {worst_p:.1f}°")
    print(f"  (inner-vs-outer is why the trail axle is a ±{C.ROCKER_TRAVEL} mm rocker)")
    print("  Heights at the eight stations (frame z, mm):")
    print(f"  {'station':8} {'proc':>6} {'rail':>7} {'axle':>7} {'iface':>7} {'cyl_top':>8} {'cup_rim':>8} {'engage':>7}")
    for st in P.STATIONS:
        za = C.z_axle(st["proc"])
        zr = z_lane("IL", st["proc"] + C.ALPHA)
        zi = C.z_interface(st["proc"])
        zt = C.z_cyl_top(st["proc"])
        # Cup base sits on the relieved floor (0.5 mm above the well floor
        # underside + floor - relief).
        cup_base = zi + (C.WELL_FLOOR_T - C.WELL_RELIEF)
        cup_rim = cup_base + C.CUP_H
        eng = min(zt, C.DECK_COLLAR_Z1) - max(zi, C.DECK_COLLAR_Z0)
        print(f"  {st['name']:8} {st['proc']:6.1f} {zr:7.1f} {za:7.1f} {zi:7.1f} {zt:8.1f} {cup_rim:8.1f} {eng:7.1f}")


def gap_drop() -> None:
    """How far the tired MR105 drops into a 1.8 mm pad-end gap."""
    gap = 1.8
    r = C.WHEEL_R
    drop = r - math.sqrt(r * r - (gap / 2.0) ** 2)
    print(f"\nPad-end gap {gap} mm, tire Ø{2*r:.1f} mm (MR105 + 2 mm TPU): drop {drop:.3f} mm")
    print("  The previous 20 mm tire dropped 0.041 mm; this is still a negligible bump.")


def ramp_check() -> None:
    """Can the smaller wheel follow the ≤13.1° cam ramps?"""
    grade = math.tan(math.radians(13.1))
    print(f"\nRamp climb: steepest cam is 13.1° (grade {grade:.3f}, 23 %).")
    print("  The rails are a continuous cam, not a curb, so the wheel rolls rather")
    print("  than climbs a step. TPU on PETG typically has μ ≈ 0.3–0.5, well above")
    print("  tan(13.1°) = 0.23, so traction is comfortable, not marginal. A smaller")
    print("  wheel actually follows the cam more faithfully (less profile smoothing).")


def local_clearances() -> None:
    print("\nLocal clearances (one puck, local frame):")
    x, y = _wheel_xy("IL")
    yaw = C.ALPHA
    ux, uy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    s_in = -(C.FORK_INSIDE / 2.0 + C.CAP_WALL)
    cx, cy = x + s_in * ux, y + s_in * uy

    def r_world(lx, ly, proc=0.0):
        phi = math.radians(P.proc_to_machine(proc))
        wx = (C.RG + lx) * math.cos(phi) - ly * math.sin(phi)
        wy = (C.RG + lx) * math.sin(phi) + ly * math.cos(phi)
        return math.hypot(wx, wy)

    r_cap = r_world(cx, cy)
    print(f"  IL inboard cap face at r={r_cap:.2f} mm  (guide at r=106, clearance {r_cap-106:.2f} mm)")
    r_max = C.RG + C.CYL_OD / 2.0
    print(f"  cylinder r_max={r_max:.1f} mm  (frame inner 180, clearance {180-r_max:.1f} mm)")
    print(f"  8 pucks at 45°, pitch {C.PUCK_PITCH:.1f} mm; cylinder gap "
          f"{C.PUCK_PITCH - C.CYL_OD:.1f} mm; deck-hole web "
          f"{C.PUCK_PITCH - C.DECK_HOLE_D:.1f} mm")
    print(f"  deck hole Ø{C.DECK_HOLE_D:.1f} mm  ({C.DECK_HOLE_CLEAR_R:.1f} mm radial clearance)")
    print("  Pucks are not linked like a train — the deck spaces them, and")
    print("  neighbouring pucks differ by up to 30 mm of Z on a ramp.")

    # Plain Ø5 shaft stack.
    win = C.FORK_INSIDE
    brg = C.BEARING_W
    end_play = win - 2.0 * C.RACE_RING_H - brg
    print(f"  bearing end play {end_play:.2f} mm  (window {win:.1f} − rings "
          f"2×{C.RACE_RING_H:.1f} − race {brg:.1f}); tire side gap "
          f"{(win - C.TIRE_W) / 2.0:.2f} mm each side")
    for lane in ("IL", "IT", "OT", "OL"):
        L = C.AXLE_LAYOUT[lane]
        s0, s1 = C.shaft_span(lane)
        print(f"  {lane}: shaft {C.shaft_len(lane):.1f} mm, blind {L['depth']:.1f} mm "
              f"{'inboard' if L['blind']=='in' else 'outboard'}, open end "
              f"{L['open_recess']:.1f} under the face, hold = {L['grip']}")
    eng = C.GRIP_PAD_N - (C.SHAFT_HOLE_D / 2.0)
    print(f"  M3×6 set screw: seat at n={C.SHAFT_D/2 + C.RETAIN_SCREW_L:.1f}, tip on the "
          f"shaft at n={C.SHAFT_D/2:.1f}; thread in plastic {eng:.1f} mm "
          f"(n {C.SHAFT_HOLE_D/2:.1f}..{C.GRIP_PAD_N:.1f}; min 4.5 = 1.5D)")
    piv_eng = (C.PIVOT_SCREW_L - C.EAR_T_CLR - C.EAR_GAP)
    print(f"  rocker pivot M3×{C.PIVOT_SCREW_L:.0f}: {piv_eng:.1f} mm into the "
          f"{C.EAR_T_THD:.1f} mm threaded ear; side gaps "
          f"{(C.EAR_GAP - C.ROCKER_BEAM_W)/2:.2f} mm")
    cyl_eng = C.CYL_SCREW_L - C.CHASSIS_PLATE_T
    print(f"  cup holder M5×{C.CYL_SCREW_L:.0f} from below: {cyl_eng:.1f} mm into the "
          f"{C.CYL_THREAD_DEPTH:.0f} mm Ø4.9 holes (min 7.5 = 1.5D)")


def hardware_checks() -> None:
    """Hardware vs printed parts, rocker swing, and access paths."""
    import hardware as H
    print("\nHardware / rocker-swing checks (local frame):")
    ch = make_chassis(); rk = make_rocker()
    cyl = make_cylinder().translate((0, 0, C.INTERFACE_Z))
    # Thread-minor shanks so real thread engagement is not counted.
    chw = H.chassis_hardware(2.5, 4.2)
    rkw = H.rocker_hardware(2.5)
    worst = 0.0
    for name, sol in chw:
        for pname, part in (("chassis", ch), ("rocker", rk), ("cylinder", cyl)):
            v = _intersect_vol(sol, part)
            if name == "shaft_IL" and pname == "chassis":
                print(f"  shaft_IL press fit in the Ø4.9 cheek: {v:.2f} mm³ (intended)")
                continue
            if v > 0.05:
                print(f"    {name} ∩ {pname} {v:.2f} mm³  **")
            worst = max(worst, v)
    for name, sol in rkw:
        for pname, part in (("rocker", rk), ("chassis", ch)):
            v = _intersect_vol(sol, part)
            if v > 0.05:
                print(f"    {name} ∩ {pname} {v:.2f} mm³  **")
            worst = max(worst, v)
    print(f"  worst hardware ∩ printed part {worst:.2f} mm³ (want 0)")
    # Rocker swing to the pad stop (~5.9°, ±1.54 mm at the wheels).
    w2 = 0.0
    for t in (-5.9, -4.0, -2.0, 2.0, 4.0, 5.9):
        r = H.rocker_tilt(rk, t)
        v = _intersect_vol(r, ch)
        vh = sum(_intersect_vol(H.rocker_tilt(sol, t), ch) for _, sol in rkw)
        vc = sum(_intersect_vol(r, sol) for n, sol in chw if not n.startswith("m3x20"))
        print(f"    tilt {t:+.1f}°: rocker ∩ chassis {v:.2f}, rocker hw ∩ chassis {vh:.2f}, "
              f"rocker ∩ chassis hw {vc:.2f} mm³")
        w2 = max(w2, v, vh, vc)
    pad_gap = C.TIE_Z0 - 8.0 - C.PAD_T
    th = math.degrees(math.asin(pad_gap / (C.PAD_S + C.PAD_L / 2.0)))
    print(f"  pad stop at ±{th:.1f}° = ±{15.0*math.sin(math.radians(th)):.2f} mm at the "
          f"trail wheels; worst swing ∩ {w2:.2f} mm³")
    # Hex-key / head paths for the M5s, straight up from below.
    from parts import _cyl_pads
    wk = 0.0
    for (x, y) in _cyl_pads():
        col = (cq.Workplane("XY").workplane(offset=-12.0)
               .circle(4.6).extrude(C.INTERFACE_Z - C.CHASSIS_PLATE_T - C.M5_HEAD_H + 12.0 - 0.01)
               .translate((x, y, 0)))
        wk = max(wk, _intersect_vol(col, ch), _intersect_vol(col, rk))
    print(f"  M5 head/key path Ø9.2 from z=-12 to the head: worst ∩ {wk:.2f} mm³")


def _vol(wp) -> float:
    return sum(s.Volume() for s in wp.solids().vals())


def _intersect_vol(a, b) -> float:
    """Volume of A that also lies in B, via per-solid cut.

    Cutting a compound in one shot is unreliable in OCC (volume can
    vanish even when the parts do not meet).  Each solid is cut alone.
    """
    total = 0.0
    for s in a.solids().vals():
        va = s.Volume()
        if va <= 1e-6:
            continue
        wp = cq.Workplane("XY").newObject([s])
        try:
            cut = wp.cut(b)
            vc = _vol(cut)
            total += max(0.0, va - vc)
        except Exception as e:
            print("    intersect error:", e)
            return -1.0
    return total


def body_only(proc: float):
    """Printed structure, no tires (tires *should* touch the rails).

    Use a non-fusing compound — OCC union of disjoint carriage parts
    was dropping solids and reporting a bogus volume.
    """
    shapes = []
    for fn in (place_chassis, place_rocker, place_cylinder):
        shapes.extend(fn(proc).solids().vals())
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])


def hardware_world(proc: float):
    import hardware as H
    from parts import local_to_world
    shapes = []
    for _, sol in H.chassis_hardware() + H.rocker_hardware():
        shapes.extend(local_to_world(sol, proc).solids().vals())
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])


def interference() -> None:
    print("\nInterference vs printed track and weigh frames (structure only, no tires):")
    missing = []
    for q in P.QUADS:
        if not (PARENT_STEP / f"track_{q}.step").exists():
            missing.append(f"track_{q}")
    for st in P.STATIONS:
        if not (WEIGH_STEP / f"weigh_frame_{st['name']}.step").exists():
            missing.append(f"weigh_frame_{st['name']}")
    if missing:
        print("  skipped, missing STEPs:", ", ".join(missing))
        return

    print("  importing track + weigh STEPs ...")
    track = None
    for q in P.QUADS:
        tr = importers.importStep(str(PARENT_STEP / f"track_{q}.step"))
        track = tr if track is None else track.union(tr)
    weigh = None
    for st in P.STATIONS:
        wf = importers.importStep(str(WEIGH_STEP / f"weigh_frame_{st['name']}.step"))
        weigh = wf if weigh is None else weigh.union(wf)

    # Stations + mid-ramp / seam angles
    angles = [st["proc"] for st in P.STATIONS]
    for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
        if a not in angles:
            angles.append(a)
    angles = sorted(angles)
    print(f"  checking {len(angles)} process angles ...")
    worst_t = 0.0
    worst_w = 0.0
    worst_t_a = 0.0
    worst_w_a = 0.0
    worst_h, worst_h_a = 0.0, 0.0
    for a in angles:
        body = body_only(a)
        vt = _intersect_vol(body, track)
        vh = _intersect_vol(hardware_world(a), track)
        if vh > worst_h:
            worst_h, worst_h_a = vh, a
        vw = _intersect_vol(body, weigh)
        tag = ""
        if vt > 1.0 or vw > 1.0:
            tag = "  **"
        print(f"    proc {a:6.1f}°  ∩ track {vt:8.2f} mm³   ∩ weigh {vw:8.2f} mm³{tag}")
        if vt > worst_t:
            worst_t, worst_t_a = vt, a
        if vw > worst_w:
            worst_w, worst_w_a = vw, a
    print(f"  worst ∩ track {worst_t:.2f} mm³ at {worst_t_a}°; "
          f"worst ∩ weigh {worst_w:.2f} mm³ at {worst_w_a}°")
    print(f"  hardware (shafts, screw heads) ∩ track worst {worst_h:.2f} mm³ at {worst_h_a}°")
    print("  (values under ~2 mm³ are typically tessellation slivers)")

    # Neighbouring pucks at the 8 station pose (the tight packed case)
    print("  neighbouring-puck check at the 8-station pose ...")
    compounds = [body_only(st["proc"]) for st in P.STATIONS]
    worst = 0.0
    pair = ("", "")
    for i, a in enumerate(compounds):
        b = compounds[(i + 1) % 8]
        v = _intersect_vol(a, b)
        names = (P.STATIONS[i]["name"], P.STATIONS[(i + 1) % 8]["name"])
        print(f"    {names[0]:6} vs {names[1]:6}  ∩ {v:.2f} mm³")
        if v > worst:
            worst, pair = v, names
    print(f"  worst neighbour ∩ {worst:.2f} mm³ ({pair[0]} vs {pair[1]})")


if __name__ == "__main__":
    level_check()
    gap_drop()
    ramp_check()
    local_clearances()
    hardware_checks()
    # Chassis still a single solid after the side-roller offset?
    ch = make_chassis()
    n = len(ch.solids().vals())
    print(f"\nChassis solids: {n}  (want 1)")
    interference()
    print("verify done.")
