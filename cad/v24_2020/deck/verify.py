"""Deck checks (t89u): engagement, per-part interference, screw paths,
and the standard track / frame / weigh / carriage / full-revolution runs.

Every printed part is tested as its own solid. (The old version merged
parts into one compound, which hid the 29,475 mm³ yoke/floor-ring overlap
and the mount/motor overlap.)
"""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parent / "carriage"))

import params as P
import dparams as D
import cparams as C
import parts as DP
from fasteners import clearance_d, thread_d


def _vol(wp) -> float:
    return sum(s.Volume() for s in wp.solids().vals())


def _bb_hit(a, b, pad=0.0) -> bool:
    ba, bb = a.val().BoundingBox(), b.val().BoundingBox()
    return not (ba.xmax + pad < bb.xmin or bb.xmax + pad < ba.xmin or
                ba.ymax + pad < bb.ymin or bb.ymax + pad < ba.ymin or
                ba.zmax + pad < bb.zmin or bb.zmax + pad < ba.zmin)


def inter(a, b) -> float:
    """Volume of a ∩ b, solid by solid. 0 if the bounding boxes miss."""
    if not _bb_hit(a, b):
        return 0.0
    total = 0.0
    for s in a.solids().vals():
        va = s.Volume()
        if va <= 1e-6:
            continue
        wp = cq.Workplane("XY").newObject([s])
        try:
            total += max(0.0, va - _vol(wp.cut(b)))
        except Exception as e:  # pragma: no cover
            print("    intersect error:", e)
            return -1.0
    return total


def report_geometry() -> None:
    print("Deck / collar engagement (frame z, mm):")
    print(f"  {'station':8} {'proc':>6} {'iface':>7} {'cyl_top':>8} {'engage':>7}")
    for st in P.STATIONS:
        e = D.engagement(st["proc"])
        print(f"  {st['name']:8} {st['proc']:6.1f} {C.z_interface(st['proc']):7.1f} "
              f"{C.z_cyl_top(st['proc']):8.1f} {e:7.1f}")
    print(f"\nDeck Ø{D.DECK_OD:.0f}, plate {D.DECK_T:.0f} mm, underside z={D.DECK_Z0:.0f} "
          f"({D.DECK_Z0 - 100:.0f} mm above the 2020 top).")
    print(f"  Collar ID Ø{D.COLLAR_ID:.1f}, wall {D.COLLAR_WALL:.0f}, z={D.COLLAR_Z0:.0f}–{D.COLLAR_Z1:.0f}.")
    print(f"\nBearing: {D.BEARING_NAME}  ({D.BEARING_URL})")
    print(f"  Ø{D.BEARING_OD:.0f} × {D.BEARING_H:.0f} mm, bore Ø{D.BEARING_BORE:.0f}, "
          f"holes Ø{D.BEARING_HOLE_D:.1f} (4+4, M4), outer PCD {D.BEARING_OUTER_PCD:.1f}, "
          f"inner PCD {D.BEARING_INNER_PCD:.1f} (measured), inner offset {D.BEARING_INNER_OFFSET_DEG:.1f}°, "
          f"race r {D.BEARING_RACE_R:.2f} (assumed), spacer {D.BEARING_SPACER_T:.1f} mm.")
    print(f"\nDrive: {D.RING_TEETH}T ring fused to the hub + {D.PINION_TEETH}T pulley, {D.RATIO:.0f}:1")
    print(f"  Centre distance {D.MOTOR_C:.2f} mm (slot {D.MOTOR_SLOT_MIN:+.0f}..{D.MOTOR_SLOT_MAX:+.0f}), "
          f"belt z={D.BELT_Z:.0f}, pulley z={D.PULLEY_Z0:.0f}–{D.PULLEY_Z0 + D.PULLEY_H:.0f}, "
          f"motor face z={D.MOTOR_FACE_Z:.0f}, body to z={D.MOTOR_BODY_Z1:.0f}")
    r_out = D.MOTOR_C + D.MOTOR_SLOT_MAX + D.NEMA_SIDE / 2.0
    print(f"  NEMA body r_out at full slide {r_out:.1f} mm; track inner r=100, clearance {100 - r_out:.1f} mm")


def _load_mod(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --------------------------------------------------------------------- parts
def world_parts(motor_offset: float = 0.0, rot: float = 0.0) -> dict:
    """Every deck-pack part as its own solid, in use position."""
    mot, pul = DP.place_motor(motor_offset)
    quads = DP.place_deck_quadrants(rot)
    y0, y1 = DP.place_spider_yokes()
    parts = {
        "quad0": quads[0], "quad1": quads[1], "quad2": quads[2], "quad3": quads[3],
        "hub": DP.make_drive_hub(False).rotate((0, 0, 0), (0, 0, 1), rot),
        "bearing": DP.make_bearing(),
        "spacer": DP.make_bearing_spacer(False).rotate((0, 0, 0), (0, 0, 1), rot),
        "stool": DP.make_stool(False),
        "yoke0": y0, "yoke1": y1,
        "mount": DP.make_motor_mount(False),
        "motor": mot, "pulley": pul,
    }
    return parts


def pairwise_matrix() -> int:
    print("\nPairwise interference of the deck pack (every part its own solid):")
    bad = 0
    for off in (D.MOTOR_SLOT_MIN, 0.0, D.MOTOR_SLOT_MAX):
        parts = world_parts(off)
        names = list(parts)
        hits = []
        for a, b in itertools.combinations(names, 2):
            v = inter(parts[a], parts[b])
            if v > 0.05:
                hits.append((a, b, v))
        tag = f"motor slide {off:+.0f} mm"
        if hits:
            for a, b, v in hits:
                print(f"    [{tag}] {a} ∩ {b}: {v:.2f} mm³  **")
                bad += 1
        else:
            print(f"    [{tag}] no part touches any other part (13 solids)")
    return bad


def assembly_sweep() -> int:
    """The finished mount, motor and stool are bolted to the yokes from
    underneath before the yokes go on the table, so the hub (with the deck
    on top of it) has to be lowered from above past all of them. Sweep the
    hub's belt flange (r=39.95) and lip (r=43) straight down the axis."""
    print("\nAssembly sweep: hub + deck lowered from above onto the finished stool/mount/motor:")
    parts = world_parts(D.MOTOR_SLOT_MIN)
    flange = (cq.Workplane("XY").circle(D.RING_FLANGE_OD / 2.0).extrude(130.0 - D.RING_Z0)
              .translate((0, 0, D.RING_Z0)))
    lip = (cq.Workplane("XY").circle(D.HUB_LIP_R).extrude(130.0 - (D.DECK_Z0 - D.HUB_LIP_T))
           .translate((0, 0, D.DECK_Z0 - D.HUB_LIP_T)))
    bad = 0
    for label, env in (("belt-flange column r=39.95 (z 7..130)", flange), ("lip column r=43 (z 87..130)", lip)):
        for n in ("stool", "yoke0", "yoke1", "mount", "bearing"):
            v = inter(env, parts[n])
            if v > 0.05:
                print(f"    ** {label} hits {n}: {v:.2f} mm³")
                bad += 1
    if not bad:
        print("    clear: nothing in the fixed pack or the bearing bore is in the hub's path")
    # The motor + pulley go in last (dropped onto the plate from above, the
    # pulley through the Ø22.6 pilot slot, belt already on the ring). At the
    # inner end of the slot the motor face is closer to the axis than the
    # flange is wide, but it is 21+ mm higher, so only the tube is near it.
    mot = parts["motor"].val().BoundingBox()
    print(f"    motor + pulley are installed after the hub. Motor face x={mot.xmin:.2f} at slide "
          f"{D.MOTOR_SLOT_MIN:+.0f}: {mot.xmin - D.HUB_TUBE_OD/2:.2f} mm from the hub tube, "
          f"flange (z 7-8) is 21 mm below the motor body (z>=29)")
    return bad


# --------------------------------------------------------------- screw paths
def _cyl_along(p, d, length, dia, back=0.0):
    """Cylinder from p - back*d to p + length*d along unit vector d."""
    d = cq.Vector(*d)
    start = cq.Vector(*p) - d * back
    solid = cq.Solid.makeCylinder(dia / 2.0, length + back, start, d)
    return cq.Workplane("XY").newObject([solid])


def _joint_list():
    z103 = D.DECK_Z0
    J = []   # (label, seat, dir, length, shank, head_d, head_h, clearance parts, thread parts, min_engage)
    # 1. Seams (one seam, 3 screws; the other three are 90° copies)
    a = math.radians(112.5)
    er = (math.cos(a), math.sin(a)); et = (-math.sin(a), math.cos(a))
    for r in tuple(D.QUAD_LAP_SCREWS_INNER) + tuple(D.QUAD_LAP_SCREWS_OUTER):
        off = -(D.SEAM_GAP + D.SEAM_WALL_T)
        seat = (r * er[0] + off * et[0], r * er[1] + off * et[1], z103 + D.SEAM_AXIS_Z)
        J.append((f"seam r={r:.0f}", seat, (et[0], et[1], 0.0), D.SEAM_SCREW_LEN, 3.0, 5.5, 3.0,
                  ["quad0"], ["quad1"], 12.0))
    # 2. Hub lip, 8 screws
    for i in range(D.HUB_DECK_BOLTS):
        ang = D.HUB_DECK_BOLT0 + i * 45.0
        x, y = DP._polar(D.HUB_DECK_PCD, ang)
        seat = (x, y, D.DECK_Z1 - D.FLOOR_CB_DEPTH)
        J.append((f"hub lip {ang:.0f}°", seat, (0, 0, -1), 20.0, 3.0, 5.5, 3.0,
                  ["quad0", "quad1", "quad2", "quad3"], ["hub"], 12.0))
    # 3. Bearing inner ring, 4 x M4 from below
    for ang in D.bearing_inner_angles():
        x, y = DP._polar(D.BEARING_INNER_PCD / 2.0, ang)
        J.append((f"bearing inner {ang:.0f}°", (x, y, D.BEARING_Z0), (0, 0, 1), D.BEARING_SCREW_LEN,
                  4.0, 7.0, 4.0, ["bearing", "spacer"], ["quad0", "quad1", "quad2", "quad3"], 8.0))
    # 4. Bearing outer ring, 4 x M4 from above (installed before the deck)
    for ang in D.bearing_outer_angles():
        x, y = DP._polar(D.BEARING_OUTER_PCD / 2.0, ang)
        J.append((f"bearing outer {ang:.0f}°", (x, y, D.BEARING_Z1), (0, 0, -1), D.BEARING_SCREW_LEN,
                  4.0, 7.0, 4.0, ["bearing"], ["stool"], 9.0))
    # 5. Stool feet (6) and motor-mount legs (2), M3x20 from below through the yokes
    z_seat = D.FLOOR_CB_DEPTH
    for ang in D.STOOL_LEG_ANGLES:
        for rr in D.STOOL_FOOT_R:
            x, y = DP._polar(rr, ang)
            J.append((f"stool foot {ang:.0f}° r={rr}", (x, y, z_seat), (0, 0, 1), D.FLOOR_SCREW_LEN,
                      3.0, 5.5, 3.0, ["yoke0", "yoke1"], ["stool"], 12.0))
    for xh in (D.MOTOR_C + D.MOTOR_LEG1_DX, D.STOOL_FOOT_R[1]):
        J.append((f"mount leg x={xh:.1f}", (xh, 0.0, z_seat), (0, 0, 1), D.FLOOR_SCREW_LEN,
                  3.0, 5.5, 3.0, ["yoke0", "yoke1"], ["mount"], 12.0))
    # 6. NEMA face, 4 x M3x6 from below (checked at the slot centre)
    z_bot = D.MOTOR_FACE_Z - D.MOTOR_PLATE_T
    mid = 0.5 * (D.MOTOR_SLOT_MIN + D.MOTOR_SLOT_MAX)
    for dx in (-D.NEMA_HOLES / 2, D.NEMA_HOLES / 2):
        for dy in (-D.NEMA_HOLES / 2, D.NEMA_HOLES / 2):
            J.append((f"NEMA face ({dx:+.1f},{dy:+.1f})",
                      (D.MOTOR_C + mid + dx, dy, z_bot + D.FLOOR_CB_DEPTH), (0, 0, 1),
                      D.MOTOR_SCREW_LEN, 3.0, 5.5, 3.0, ["mount"], ["motor"], 3.0))
    return J


def screw_paths() -> int:
    print("\nScrew-path check: shank must be free in every clearance hole, end in its\n"
          "thread part with the stated engagement, touch nothing else, and each head\n"
          "must sit in free space (no overlap with any part):")
    parts = world_parts(0.0)
    bad = 0
    for (label, seat, d, length, dia, hd, hh, clr, thr, min_eng) in _joint_list():
        shank = _cyl_along(seat, d, length, dia)
        head = _cyl_along(seat, (-d[0], -d[1], -d[2]), hh - 0.05, hd, back=0.0)
        issues = []
        eng = None
        for name, part in parts.items():
            vs = inter(shank, part)
            vh = inter(head, part)
            if name in clr:
                if vs > 0.02:
                    issues.append(f"shank hits clearance part {name} ({vs:.2f} mm³)")
            elif name in thr:
                if name == "motor":      # the motor solid has no threaded hole: whole shank is "in" it
                    ann = math.pi / 4.0 * dia ** 2
                else:
                    ann = math.pi / 4.0 * (dia ** 2 - thread_d(f"M{int(round(dia))}") ** 2)
                if vs > 0.0:
                    e = vs / ann
                    eng = e if eng is None else eng + e
            else:
                if vs > 0.02:
                    issues.append(f"shank hits {name} ({vs:.2f})")
            if vh > 0.02:
                issues.append(f"head hits {name} ({vh:.2f})")
        if eng is None:
            issues.append("shank never reaches the thread part")
        elif eng < min_eng:
            issues.append(f"engagement only {eng:.1f} mm (< {min_eng})")
        ok = "OK " if not issues else "** "
        eng_s = "—" if eng is None else f"{eng:5.1f} mm"
        print(f"    {ok}{label:28} engagement {eng_s:>9}  " + ("; ".join(issues)))
        bad += bool(issues)
    return bad


# ------------------------------------------------------------ external checks
def interference() -> None:
    print("\nDeck pack vs the rest of the machine (slim pairwise, world-placed weigh):")
    PARENT_STEP = HERE.parent / "step"
    sys.path.insert(0, str(HERE.parent / "weigh"))
    import wparams as WW
    WP = _load_mod("weigh_parts_mod", HERE.parent / "weigh" / "parts.py")
    CP = _load_mod("carriage_parts_mod", HERE.parent / "carriage" / "parts.py")

    fixed_names = ("stool", "yoke0", "yoke1", "mount", "motor", "pulley")
    rot_names = ("quad0", "quad1", "quad2", "quad3", "hub", "bearing", "spacer")
    worst = 0.0

    def chk(label, group, other, thresh=2.0):
        nonlocal worst
        tot = 0.0
        which = []
        for n, p in group.items():
            v = inter(p, other)
            if v > 0.0:
                tot += v
                which.append(f"{n} {v:.1f}")
        flag = "  **" if tot > thresh else ""
        worst = max(worst, tot if tot > thresh else 0.0)
        print(f"    {label:40} {tot:8.2f} mm³{flag}" + (f"   [{', '.join(which)}]" if tot > thresh else ""))

    all_parts = {}
    for off in (D.MOTOR_SLOT_MIN, D.MOTOR_SLOT_MAX):
        wp = world_parts(off)
        all_parts[off] = {k: wp[k] for k in fixed_names}
    parts0 = world_parts(0.0)
    fixed = {k: parts0[k] for k in fixed_names}
    rot0 = {k: parts0[k] for k in rot_names}

    # M5 rail-screw heads (Ø8.5 x 5, on the inboard face of each pad)
    heads = []
    for k in range(4):
        for dy in (-8.0, 8.0):
            px = D.RAIL_INNER - D.ARM_PAD_INSET - D.ARM_PAD_T
            h = (cq.Workplane("YZ").workplane(offset=px - 5.0).center(D.ARM_PAD_TANG + dy, 10.0)
                 .circle(4.25).extrude(5.0))
            heads.append(h.rotate((0, 0, 0), (0, 0, 1), 90.0 * k))
    head_comp = cq.Workplane("XY").newObject([s for h in heads for s in h.solids().vals()])
    head_group = {"M5 heads": head_comp}

    tracks = {q: importers.importStep(str(PARENT_STEP / f"track_{q}.step")) for q in P.QUADS}
    for q, tr in tracks.items():
        chk(f"fixed pack ∩ track_{q}", fixed, tr)
        chk(f"bearing ∩ track_{q}", {"bearing": parts0["bearing"]}, tr)
        chk(f"M5 heads ∩ track_{q}", head_group, tr)
    frame_path = PARENT_STEP / "frame_2020_assembly.step"
    if frame_path.exists():
        fr = importers.importStep(str(frame_path))
        chk("fixed pack ∩ frame_assembly", fixed, fr)
        chk("rotating group ∩ frame_assembly", rot0, fr)
        chk("M5 heads ∩ frame_assembly (expected: heads sit proud of the pad, not in the rail)", head_group, fr)
        del fr

    # Full revolution: deck + hub swept in 7.5° steps (one 45° station period).
    print("  Full revolution (rotating group stepped 0..45° every 7.5°; the stations repeat every 45°):")
    for rot in (0.0, 7.5, 15.0, 22.5, 30.0, 37.5, 45.0):
        wp = world_parts(0.0, rot)
        rg = {k: wp[k] for k in rot_names if k != "bearing"}
        if frame_path.exists():
            fr = importers.importStep(str(frame_path))
            chk(f"  rot {rot:5.1f}° ∩ frame", rg, fr)
            del fr
        for q, tr in tracks.items():
            chk(f"  rot {rot:5.1f}° ∩ track_{q}", rg, tr)
        chk(f"  rot {rot:5.1f}° ∩ fixed pack (stool/yokes/mount/motor)", rg,
            cq.Workplane("XY").newObject([s for v in fixed.values() for s in v.solids().vals()]))

    for st in P.STATIONS:
        kind = "corner" if WW.is_corner(st["name"]) else "side"
        wf = WP.make_frame(st, False)
        base = WP.place_base(kind, st)
        cell = WP.place_cell(st)
        name = st["name"]
        for off, grp in all_parts.items():
            chk(f"fixed pack (slide {off:+.0f}) ∩ weigh_frame_{name}", grp, wf)
        chk(f"fixed pack ∩ weigh_base_{name}", fixed, base)
        chk(f"fixed pack ∩ cell_{name}", fixed, cell)
        chk(f"M5 heads ∩ weigh_frame_{name}", head_group, wf)
        chk(f"M5 heads ∩ weigh_base_{name}", head_group, base)
        chk(f"rotating group ∩ weigh_frame_{name}", rot0, wf)
        del wf, base, cell

    quads_only = {k: parts0[k] for k in rot_names if k.startswith("quad")}
    for st in P.STATIONS:
        puck = CP.carriage_compound(st["proc"])
        chk(f"puck_{st['name']} ∩ deck quadrants", quads_only, puck)
        chk(f"puck_{st['name']} ∩ fixed pack", fixed, puck)
        del puck
    print(f"  (values under ~2 mm³ are tessellation slivers; worst real hit: {worst:.2f} mm³)")


if __name__ == "__main__":
    report_geometry()
    n1 = pairwise_matrix()
    n3 = assembly_sweep()
    n2 = screw_paths()
    interference()
    print(f"\nverify done. pairwise hits: {n1}, assembly-sweep hits: {n3}, screw-path problems: {n2}")
