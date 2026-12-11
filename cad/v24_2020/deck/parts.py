"""Printed deck quadrants, yokes, bearing stool, drive hub, motor mount.

t89u rework: every joint is a machine screw threading directly into an
undersized hole in a printed boss (no nuts), every part prints flat with
no supports, and holes are plain round holes (no teardrops). The only
nuts left are the 2020 T-nuts under the eight M5 rail screws.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import params as P
import dparams as D
from fasteners import clearance_d, thread_d


def _horiz_hole(origin, yaw, d, length):
    """Round hole along `yaw` in XY, starting at origin, length along +yaw."""
    ox, oy, oz = origin
    return (cq.Workplane("YZ")
            .circle(d / 2.0)
            .extrude(length)
            .rotate((0, 0, 0), (0, 0, 1), yaw)
            .translate((ox, oy, oz)))


def _ring(od, id_, h, z0=0.0):
    return (cq.Workplane("XY")
            .circle(od / 2.0)
            .circle(id_ / 2.0)
            .extrude(h)
            .translate((0, 0, z0)))


def make_bearing() -> cq.Workplane:
    """TamBee 6\" aluminum ring lazy susan, Ø140 x 10 mm, Ø89 bore."""
    # Two concentric rings in one 10 mm plane, balls in the gap.
    # Outer-ring ID / inner-ring OD use the assumed race radius.
    race = D.BEARING_RACE_R
    inner = _ring(2.0 * race - 1.0, D.BEARING_BORE, D.BEARING_H, 0.0)
    outer = _ring(D.BEARING_OD, 2.0 * race + 1.0, D.BEARING_H, 0.0)
    balls = _ring(2.0 * race + 1.0, 2.0 * race - 1.0, D.BEARING_H - 2.0, 1.0)
    body = inner.union(outer).union(balls)
    hr = D.BEARING_HOLE_D / 2.0
    for a, pcd in (
        *[(a, D.BEARING_OUTER_PCD) for a in D.bearing_outer_angles()],
        *[(a, D.BEARING_INNER_PCD) for a in D.bearing_inner_angles()],
    ):
        x, y = _polar(pcd / 2.0, a)
        body = body.cut(cq.Workplane("XY").circle(hr)
                        .extrude(D.BEARING_H + 1)
                        .translate((x, y, -0.5)))
    return body.translate((0, 0, D.BEARING_Z0))


def make_pulley_20t() -> cq.Workplane:
    """Simplified 20T GT2 6 mm pulley, 5 mm bore, 16 mm overall."""
    h = D.PULLEY_H
    od = D.PINION_OD
    body = (cq.Workplane("XY").circle(od / 2.0).extrude(h))
    body = body.cut(cq.Workplane("XY").circle(2.55).extrude(h + 1).translate((0, 0, -0.5)))
    return body


def make_nema17() -> cq.Workplane:
    """Reference 17HS4401 envelope, shaft down, face at MOTOR_FACE_Z."""
    s = D.NEMA_SIDE
    body = (cq.Workplane("XY")
            .rect(s, s)
            .extrude(D.NEMA_BODY)
            .edges("|Z").chamfer(2.0))
    # Position: face at z=MOTOR_FACE_Z, body going +Z, shaft going -Z
    body = body.translate((0, 0, D.MOTOR_FACE_Z))
    shaft = (cq.Workplane("XY")
             .circle(D.NEMA_SHAFT_D / 2.0)
             .extrude(D.NEMA_SHAFT_L)
             .translate((0, 0, D.MOTOR_FACE_Z - D.NEMA_SHAFT_L)))
    return body.union(shaft)


def _polar(r, a_deg):
    a = math.radians(a_deg)
    return (r * math.cos(a), r * math.sin(a))


def _sector_solid(r0, r1, a0, a1, h, z0=0.0, gap=0.0):
    """A 2-D annular sector extruded `h`, with `gap` mm taken off each ray."""
    # Convert a linear seam gap to an angle at the outer radius, apply
    # a constant angular inset so the gap is ~`gap` at mid-radius.
    rmid = 0.5 * (r0 + r1)
    dang = math.degrees(gap / rmid) if rmid > 1 else 0.0
    a0, a1 = a0 + dang, a1 - dang
    n = max(8, int((a1 - a0) / 2.0))
    outer = [_polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    inner = [_polar(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]
    pts = outer + inner
    return (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(h)
            .translate((0, 0, z0)))


def _gt2_outer_wire(teeth: int):
    """Closed list of (x, y) for an external GT2 pulley, tooth-tip out."""
    pd = teeth * D.GT2_PITCH / math.pi
    r_pitch = pd / 2.0
    r_tip = (pd - 0.508) / 2.0
    r_root = r_tip - D.GT2_TOOTH_H
    # Angular pitch
    da = 2.0 * math.pi / teeth
    # Tip half-angle ~ 0.27 mm of arc at the tip, root half-gap the rest
    tip_w = 0.60
    tip_ha = (tip_w / 2.0) / r_tip
    root_w = 0.80
    root_ha = (root_w / 2.0) / r_root
    pts = []
    for i in range(teeth):
        a = i * da
        # root left, flank, tip left, tip right, flank, root right
        pts.append((r_root * math.cos(a - da / 2.0 + root_ha),
                    r_root * math.sin(a - da / 2.0 + root_ha)))
        pts.append((r_tip * math.cos(a - tip_ha),
                    r_tip * math.sin(a - tip_ha)))
        pts.append((r_tip * math.cos(a + tip_ha),
                    r_tip * math.sin(a + tip_ha)))
        pts.append((r_root * math.cos(a + da / 2.0 - root_ha),
                    r_root * math.sin(a + da / 2.0 - root_ha)))
    return pts


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _cyl(d, z0, z1, x=0.0, y=0.0):
    return (cq.Workplane("XY").circle(d / 2.0).extrude(z1 - z0)
            .translate((x, y, z0)))


def _stadium_x(cx, cy, d, travel_lo, travel_hi, z0, z1):
    """Round-ended slot along +X; hole centre travels cx+travel_lo .. cx+travel_hi."""
    x0, x1 = cx + travel_lo, cx + travel_hi
    s = _cyl(d, z0, z1, x0, cy).union(_cyl(d, z0, z1, x1, cy))
    mid = (cq.Workplane("XY").box(x1 - x0, d, z1 - z0)
           .translate(((x0 + x1) / 2.0, cy, (z0 + z1) / 2.0)))
    return s.union(mid)


def _floor_hole(body, x, y, z_bottom=0.0):
    """M3 clearance hole through the 5 mm yoke arc, with a round head
    counterbore opening on the underside (the bed face). The cb ceiling is
    an annulus 1.5 mm wide around a round hole, not a teardrop case."""
    body = body.cut(_cyl(clearance_d(D.FLOOR_SCREW), z_bottom - 1.0, z_bottom + D.ARM_T + 1.0, x, y))
    return body.cut(_cyl(D.FLOOR_CB_D, z_bottom - 1.0, z_bottom + D.FLOOR_CB_DEPTH, x, y))


# ---------------------------------------------------------------------------
# Deck quadrants
# ---------------------------------------------------------------------------

def _sector_angles():
    """Local sector spans machine 22.5° .. 112.5° (the NE piece)."""
    return 22.5, 112.5


def _seam_block(r, a_deg, side, thick):
    """Upright block on a seam ray. side +1 = toward +angle; -1 toward -angle.
    Stands on the bed, full height SEAM_BLOCK_H."""
    a = math.radians(a_deg)
    er = (math.cos(a), math.sin(a))
    et = (-math.sin(a), math.cos(a))
    off = side * (D.SEAM_GAP + thick / 2.0)
    cx = r * er[0] + off * et[0]
    cy = r * er[1] + off * et[1]
    return (cq.Workplane("XY")
            .box(D.SEAM_BLOCK_RADIAL, thick, D.SEAM_BLOCK_H)
            .rotate((0, 0, 0), (0, 0, 1), a_deg)
            .translate((cx, cy, D.SEAM_BLOCK_H / 2.0)))


def make_deck_quadrant(for_print: bool = False) -> cq.Workplane:
    """One 90° pie of the deck. All four are identical. Print plate-down,
    collars and seam blocks up. No supports, no teardrops.

    Seams (22.5° + k·90°): clockwise ray a0 carries a 16 mm thread block
    with blind 2.9 mm holes; counterclockwise ray a1 carries a 6 mm wall
    with 3.4 mm clearance holes. M3x20, head on the outside of the wall.
    Hub: 2 x M3x20 per quadrant, counterbored from the deck top, into the
    16 mm hub lip. Bearing inner ring: 1 x M4x20 per quadrant from below
    into a 3.9 mm blind hole in a boss on the deck top.
    """
    a0, a1 = _sector_angles()
    h = D.DECK_T
    r_bore = D.QUAD_R_BORE
    r_out = D.DECK_OD / 2.0
    body = _sector_solid(r_bore, r_out, a0, a1, h, z0=0.0, gap=D.SECTOR_SEAM_GAP)

    screw_rs = tuple(D.QUAD_LAP_SCREWS_INNER) + tuple(D.QUAD_LAP_SCREWS_OUTER)
    for r in screw_rs:
        body = body.union(_seam_block(r, a0, +1.0, D.SEAM_THREAD_T))
        body = body.union(_seam_block(r, a1, -1.0, D.SEAM_WALL_T))

    for mach in (45.0, 90.0):
        cx, cy = _polar(D.HOLE_R, mach)
        body = body.cut(_cyl(D.COLLAR_ID, -1.5, h + 1.0, cx, cy))
        collar = (cq.Workplane("XY")
                  .circle(D.COLLAR_OD / 2.0)
                  .circle(D.COLLAR_ID / 2.0)
                  .extrude(D.COLLAR_Z1 - D.DECK_Z0)
                  .translate((cx, cy, 0)))
        body = body.union(collar)

    # Bearing inner-ring bosses (top of the deck) first, so the later
    # cuts go through them.
    r_in = D.BEARING_INNER_PCD / 2.0
    inner_pts = []
    for a in D.bearing_inner_angles():
        aa = a % 360.0
        if a0 - 0.5 <= aa <= a1 + 0.5:
            inner_pts.append(_polar(r_in, aa))
    for (x, y) in inner_pts:
        body = body.union(_cyl(D.BEARING_BOSS_D, h - 0.5, h + D.DECK_BOSS_H, x, y))
    for (x, y) in inner_pts:
        # Blind, thread-forming, opens on the bed face. Round hole top.
        body = body.cut(_cyl(thread_d(D.BEARING_SCREW), -1.0, D.BEARING_THREAD_DEPTH, x, y))

    # Head pockets for the OUTER-ring M4 screws. The deck underside is only
    # 1.2 mm above the outer ring (the spacer sits on the inner ring only), so
    # a screw head that stands proud of the ring (a cap head, or a countersunk
    # head that is not fully seated) needs a round pocket in the underside.
    # With the listing's flat-head screws sitting flush these stay empty.
    # Opens on the bed face; round hole top.
    r_o = D.BEARING_OUTER_PCD / 2.0
    for a in D.bearing_outer_angles():
        aa = a % 360.0
        if a0 - 0.5 <= aa <= a1 + 0.5:
            x, y = _polar(r_o, aa)
            body = body.cut(_cyl(D.BEARING_HEAD_POCKET_D, -1.0, D.BEARING_HEAD_POCKET_H, x, y))

    # Hub-to-deck M3x20: clearance + head counterbore from the top.
    for a in (45.0, 90.0):
        x, y = _polar(D.HUB_DECK_PCD, a)
        body = body.cut(_cyl(clearance_d("M3"), -1.5, h + 1.0, x, y))
        body = body.cut(_cyl(D.FLOOR_CB_D, h - D.FLOOR_CB_DEPTH, h + 1.0, x, y))

    # Seam screws: horizontal, round holes, mid-block.
    for r in screw_rs:
        a = math.radians(a1)
        et = (-math.sin(a), math.cos(a))
        far = -(D.SEAM_GAP + D.SEAM_WALL_T) - 1.0
        ox = r * math.cos(a) + far * et[0]
        oy = r * math.sin(a) + far * et[1]
        length = (D.SEAM_WALL_T + 1.0) + D.SEAM_GAP + 0.3
        body = body.cut(_horiz_hole((ox, oy, D.SEAM_AXIS_Z), a1 + 90.0,
                                    clearance_d("M3"), length))
        a = math.radians(a0)
        et = (-math.sin(a), math.cos(a))
        ox = r * math.cos(a) + (D.SEAM_GAP - 0.3) * et[0]
        oy = r * math.sin(a) + (D.SEAM_GAP - 0.3) * et[1]
        depth = D.SEAM_THREAD_T - 1.5
        body = body.cut(_horiz_hole((ox, oy, D.SEAM_AXIS_Z), a0 + 90.0,
                                    thread_d("M3"), depth + 0.3))

    if for_print:
        zmin = body.val().BoundingBox().zmin
        return body.translate((0, 0, -zmin))
    return body.translate((0, 0, D.DECK_Z0))


make_deck_sector = make_deck_quadrant


def place_deck_quadrants(rot_machine: float = 0.0) -> list:
    """Four identical quadrants, optionally rotated with the deck."""
    q0 = make_deck_quadrant(for_print=False)
    return [q0.rotate((0, 0, 0), (0, 0, 1), 90.0 * k + rot_machine) for k in range(4)]


place_deck_sectors = place_deck_quadrants


# ---------------------------------------------------------------------------
# Spider yokes (two identical parts; each carries a 180° floor arc)
# ---------------------------------------------------------------------------

def make_spider_arm() -> cq.Workplane:
    """Arm along the 22.5° ray. The bar sits at z=0-5 (under the weigh
    bases). At the +X rail a pad is jogged to y=ARM_PAD_TANG so it clears
    the side-station base, and rises to z=18 to meet the T-slot at z=10.
    Two M5x16 (cap head, head on the inboard face) go through the pad
    into T-nuts in the rail's inner slot.
    """
    a = 22.5
    z0, z1 = D.ARM_Z0, D.ARM_Z1
    h = z1 - z0
    r0 = D.YOKE_ARM_R0
    x1, y1 = D.RAIL_INNER, D.RAIL_INNER * math.tan(math.radians(a))
    r1 = math.hypot(x1, y1)
    r_bar_end = r1 - 6.0
    length = r_bar_end - r0
    bar = (cq.Workplane("XY")
           .box(length, D.ARM_W, h)
           .rotate((0, 0, 0), (0, 0, 1), a)
           .translate(((r0 + r_bar_end) / 2.0 * math.cos(math.radians(a)),
                       (r0 + r_bar_end) / 2.0 * math.sin(math.radians(a)),
                       z0 + h / 2.0)))
    pad_x = D.RAIL_INNER - D.ARM_PAD_INSET - D.ARM_PAD_T / 2.0
    pad_y = D.ARM_PAD_TANG
    pad_z1 = D.ARM_PAD_Z1
    pad = (cq.Workplane("XY")
           .box(D.ARM_PAD_T, D.ARM_PAD_W, pad_z1 - z0)
           .translate((pad_x, pad_y, (z0 + pad_z1) / 2.0)))
    y_lo = min(y1, pad_y - D.ARM_PAD_W / 2.0)
    y_hi = max(y1, pad_y + D.ARM_PAD_W / 2.0)
    rib = (cq.Workplane("XY")
           .box(D.ARM_PAD_T, max(4.0, y_hi - y_lo), h)
           .translate((pad_x, (y_lo + y_hi) / 2.0, z0 + h / 2.0)))
    body = bar.union(pad).union(rib)
    for dy in (-8.0, 8.0):
        hole = (cq.Workplane("YZ")
                .workplane(offset=D.RAIL_INNER - D.ARM_PAD_INSET - D.ARM_PAD_T - 1.0)
                .center(pad_y + dy, 10.0)
                .circle(clearance_d("M5") / 2.0)
                .extrude(D.ARM_PAD_T + 2.0))
        body = body.cut(hole)
    return body


def make_spider_yoke(for_print: bool = False) -> cq.Workplane:
    """Two arms (22.5° and 112.5°) plus a 180° floor arc (r 36-88, 5 mm).
    The arc replaces the old separate floor ring. Stool legs and the motor
    mount stand on it and are screwed UP into their feet from below
    (M3x20 through counterbored clearance holes). Print flat on the
    underside (z=0 on the bed); the pads rise as vertical walls.

    The part is used twice (the second rotated 180°). One hole pattern
    serves both: stool-foot holes at local 0° and 90°, motor-leg-1 hole
    at local 0°. Two holes on each yoke are therefore unused.
    """
    arm0 = make_spider_arm()
    arm1 = arm0.rotate((0, 0, 0), (0, 0, 1), 90.0)
    arc = _sector_solid(D.YOKE_ARC_R_IN, D.YOKE_ARC_R_OUT,
                        D.YOKE_ARC_A0, D.YOKE_ARC_A1, D.ARM_T,
                        z0=D.ARM_Z0, gap=D.YOKE_SEAM_GAP)
    body = arm0.union(arm1).union(arc)
    pts = []
    for a in (0.0, 90.0):
        for r in D.STOOL_FOOT_R:
            pts.append(_polar(r, a))
    pts.append(_polar(D.MOTOR_C + D.MOTOR_LEG1_DX, 0.0))
    for (x, y) in pts:
        body = _floor_hole(body, x, y, D.ARM_Z0)
    if for_print:
        zmin = body.val().BoundingBox().zmin
        body = body.translate((0, 0, -zmin))
    return body


def place_spider_yokes() -> list:
    y0 = make_spider_yoke(for_print=False)
    return [y0, y0.rotate((0, 0, 0), (0, 0, 1), 180.0)]


# ---------------------------------------------------------------------------
# Bearing stool
# ---------------------------------------------------------------------------

def make_stool(for_print: bool = False) -> cq.Workplane:
    """Three-leg bearing stool; open bay faces the motor at 0°.

    Print flange-down (flipped 180° about X): the 8 mm flange is on the
    bed, bosses and legs stand up from it. No supports.

    * 4 x M4x20 from above through the bearing outer ring into 3.9 mm
      blind holes (10.5 deep) in the flange + a 5 mm boss under it.
    * Legs: 63.5-84.5 mm long, 16 wide, z=5..93 (flush with the flange top).
      Each foot has two 2.9 mm thread-forming holes 18.2 mm deep, taking
      M3x20 from below through the yoke.
    * Hall fin on the 90° leg, relieved around the hub flange.
    """
    fl_t = D.STOOL_FLANGE_T
    fl_od = D.STOOL_FLANGE_OD
    fl_id = D.STOOL_FLANGE_ID
    z_top = D.STOOL_Z1
    z_fl0 = z_top - fl_t
    flange = (cq.Workplane("XY")
              .circle(fl_od / 2.0)
              .circle(fl_id / 2.0)
              .extrude(fl_t)
              .translate((0, 0, z_fl0)))
    body = flange

    # Outer-ring bosses under the flange, clipped to the flange footprint
    # (r >= flange ID) so every layer is supported.
    r_out_h = D.BEARING_OUTER_PCD / 2.0
    clip = _ring(2.0 * (fl_od / 2.0), fl_id + 0.2, D.STOOL_BOSS_H + 1.0,
                 z_fl0 - D.STOOL_BOSS_H)
    outer_pts = [_polar(r_out_h, a) for a in D.bearing_outer_angles()]
    for (x, y) in outer_pts:
        boss = _cyl(D.BEARING_BOSS_D, z_fl0 - D.STOOL_BOSS_H, z_fl0 + 0.5, x, y)
        body = body.union(boss.intersect(clip))
    for (x, y) in outer_pts:
        body = body.cut(_cyl(thread_d(D.BEARING_SCREW),
                             z_top - D.BEARING_THREAD_DEPTH, z_top + 1.0, x, y))

    for a in D.STOOL_LEG_ANGLES:
        rad = math.radians(a)
        z0, z1 = D.STOOL_Z0, D.STOOL_Z1
        r_in, r_out = D.STOOL_LEG_R_IN, D.STOOL_LEG_R_OUT
        length = r_out - r_in
        mid_r = 0.5 * (r_in + r_out)
        leg = (cq.Workplane("XY")
               .box(length, D.STOOL_LEG_W, z1 - z0)
               .rotate((0, 0, 0), (0, 0, 1), a)
               .translate((mid_r * math.cos(rad), mid_r * math.sin(rad),
                           (z0 + z1) / 2.0)))
        body = body.union(leg)
        for rr in D.STOOL_FOOT_R:
            x, y = _polar(rr, a)
            body = body.cut(_cyl(thread_d(D.FLOOR_SCREW), z0 - 0.5, z0 + 18.2, x, y))

    # Hall fin on the 90° leg (inner face HALL_AIR_GAP off the hub tube, 49°
    # ramp out to the flange ID). TO-92 hole at z=50.
    r_face = D.HUB_TUBE_OD / 2.0 + D.HALL_AIR_GAP          # 38.5
    r_fl = D.STOOL_FLANGE_ID / 2.0                          # 63.5
    rise = (r_fl - r_face) * 1.15
    ramp_z0 = D.STOOL_Z1 - rise
    prof = [(r_face, D.STOOL_Z0), (r_face, ramp_z0),
            (r_fl, D.STOOL_Z1), (r_fl, D.STOOL_Z0)]
    fin = (cq.Workplane("YZ")
           .polyline(prof).close()
           .extrude(D.STOOL_LEG_W)
           .translate((D.STOOL_LEG_W / 2.0, 0, 0)))
    body = body.union(fin)
    hall = (cq.Workplane("XZ")
            .workplane(offset=r_face - 1.0)
            .center(0.0, 50.0)
            .circle(2.6)
            .extrude((r_fl - r_face) + 2.0))
    body = body.cut(hall)

    if for_print:
        body = body.rotate((0, 0, 0), (1, 0, 0), 180)
        zmin = body.val().BoundingBox().zmin
        body = body.translate((0, 0, -zmin))
    return body


def make_bearing_spacer(for_print: bool = True) -> cq.Workplane:
    """Flat 1.2 mm ring that sits on the rotating INNER ring of the bearing,
    under the deck, so the deck clears the stationary outer ring (and no
    relief has to be cut into the deck). Ring Ø89 to Ø112 (r 44.5-56.0, inside
    the race) with four 4.5 mm M4 clearance holes on the 100 mm PCD, in line
    with the bearing's inner holes. Print flat."""
    t = D.BEARING_SPACER_T
    ring = _ring(D.BEARING_SPACER_OD, D.BEARING_SPACER_ID, t, 0.0)
    r = D.BEARING_INNER_PCD / 2.0
    for a in D.bearing_inner_angles():
        x, y = _polar(r, a)
        ring = ring.cut(_cyl(clearance_d("M4"), -1.0, t + 1.0, x, y))
    if for_print:
        return ring
    return ring.translate((0, 0, D.BEARING_SPACER_Z0))


make_bearing_shim = make_bearing_spacer      # old name (the shim is obsolete)


# ---------------------------------------------------------------------------
# Drive hub + GT2 ring
# ---------------------------------------------------------------------------

def make_drive_hub(for_print: bool = False) -> cq.Workplane:
    """120-tooth GT2 ring fused to the hub tube, with a 16 mm lip inside the
    89 mm bore. Print ring-down (teeth axis-up, 1 mm belt flange on the
    bed), tube up. No supports.

    Deck joint: 8 x M3x20 from the deck top (counterbored in the quadrants)
    into 2.9 mm thread-forming holes 15.5 mm deep in the lip.
    """
    pts = _gt2_outer_wire(D.RING_TEETH)
    h_ring = D.RING_W
    ring = (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(h_ring)
            .translate((0, 0, D.RING_Z0)))
    ring = ring.cut(cq.Workplane("XY").circle(D.HUB_TUBE_ID / 2.0)
                    .extrude(h_ring + 1).translate((0, 0, D.RING_Z0 - 0.5)))
    fl = (cq.Workplane("XY")
          .circle(D.RING_FLANGE_OD / 2.0)
          .circle(D.HUB_TUBE_ID / 2.0)
          .extrude(1.0)
          .translate((0, 0, D.RING_Z0)))
    low = ring.union(fl)
    tube_od, tube_id = D.HUB_TUBE_OD, D.HUB_TUBE_ID
    tube_z0 = D.RING_Z0 + 5.0
    lip_z0 = D.HUB_FLANGE_Z1 - D.HUB_LIP_T
    lip_z1 = D.HUB_FLANGE_Z1
    # Cone steeper than 45° from vertical (rise/step 1.15 = 49° from
    # horizontal), so no overhang. It starts at z~80, above the motor top (69).
    step = D.HUB_LIP_R - tube_od / 2.0
    rise = step * 1.15
    cone_z0 = lip_z0 - rise
    ri, ro, rl = tube_id / 2.0, tube_od / 2.0, D.HUB_LIP_R
    profile = [
        (ri, tube_z0), (ro, tube_z0), (ro, cone_z0),
        (rl, lip_z0), (rl, lip_z1), (ri, lip_z1),
    ]
    upper = (cq.Workplane("XZ").polyline(profile).close().revolve(360))
    body = low.union(upper)
    depth = D.HUB_LIP_T - 0.5
    for i in range(D.HUB_DECK_BOLTS):
        a = D.HUB_DECK_BOLT0 + i * (360.0 / D.HUB_DECK_BOLTS)
        x, y = _polar(D.HUB_DECK_PCD, a)
        body = body.cut(_cyl(thread_d("M3"), lip_z1 - depth, lip_z1 + 1.0, x, y))
    # Magnet pocket in the tube wall at machine 90° (load), z=50, opening outward.
    mag_depth = D.MAGNET_T + 0.3
    mag = (cq.Workplane("XZ")
           .workplane(offset=tube_od / 2.0 - mag_depth)
           .center(0, 50.0)
           .circle(D.MAGNET_D / 2.0 + 0.15)
           .extrude(mag_depth + 1.0))
    body = body.cut(mag)
    if for_print:
        zmin = body.val().BoundingBox().zmin
        body = body.translate((0, 0, -zmin))
    return body


make_hub = make_drive_hub


# ---------------------------------------------------------------------------
# Motor mount
# ---------------------------------------------------------------------------

def make_motor_mount(for_print: bool = False) -> cq.Workplane:
    """Slotted plate UNDER the motor (plate z 23-29, motor face z=29,
    shaft down through it), with two legs standing on the yokes.

    NEMA face: 4 x M3x6 from below (head in a 6.4 x 3.2 round-ended pocket
    on the plate underside, 3.4 slot through, ~3 mm into the motor's
    threads). Belt tension: slide the motor MOTOR_SLOT_MIN..MAX mm.
    Legs: 2 x M3x20 from below through the yoke into 2.9 mm holes 18.2 mm
    deep in the legs. Print plate-top on the bed, legs up. No supports.
    """
    t = D.MOTOR_PLATE_T
    z_top = D.MOTOR_FACE_Z
    z_bot = z_top - t
    c0 = D.MOTOR_C
    a = D.MOTOR_ANGLE
    x_in, x_out = 36.0, 91.0
    plate = (cq.Workplane("XY")
             .box(x_out - x_in, 52.0, t)
             .translate(((x_in + x_out) / 2.0, 0, z_bot + t / 2.0)))
    # Round relief around the hub: the hub (belt flange r=39.95) is lowered
    # from above past the finished mount, so the plate edge stays outside r=41.
    plate = plate.cut(_cyl(2.0 * D.MOUNT_HUB_RELIEF_R, z_bot - 1.0, z_top + 1.0))
    lo, hi = D.MOTOR_SLOT_MIN, D.MOTOR_SLOT_MAX
    z_foot = D.RING_FLOOR_Z1
    # Legs first (through the plate), then cut slots and the pilot opening.
    leg_xs = (c0 + D.MOTOR_LEG1_DX, D.STOOL_FOOT_R[1])
    for xh in leg_xs:
        leg = (cq.Workplane("XY")
               .box(D.MOTOR_LEG_W, 16.0, z_top - z_foot)
               .translate((xh, 0, (z_top + z_foot) / 2.0)))
        plate = plate.union(leg)
        plate = plate.cut(_cyl(thread_d(D.FLOOR_SCREW), z_foot - 0.5, z_foot + 18.2, xh, 0.0))
    # Pilot + shaft opening (Ø22.6 round-ended slot, through)
    plate = plate.cut(_stadium_x(c0, 0.0, D.NEMA_PILOT_D + 0.6, lo, hi, z_bot - 1.0, z_top + 1.0))
    for dx, dy in ((-D.NEMA_HOLES / 2, -D.NEMA_HOLES / 2),
                   (-D.NEMA_HOLES / 2,  D.NEMA_HOLES / 2),
                   ( D.NEMA_HOLES / 2, -D.NEMA_HOLES / 2),
                   ( D.NEMA_HOLES / 2,  D.NEMA_HOLES / 2)):
        plate = plate.cut(_stadium_x(c0 + dx, dy, clearance_d(D.MOTOR_SCREW), lo, hi,
                                     z_bot - 1.0, z_top + 1.0))
        plate = plate.cut(_stadium_x(c0 + dx, dy, D.FLOOR_CB_D, lo, hi,
                                     z_bot - 1.0, z_bot + D.FLOOR_CB_DEPTH))
    plate = plate.rotate((0, 0, 0), (0, 0, 1), a)
    if for_print:
        plate = plate.rotate((0, 0, 0), (1, 0, 0), 180)
        zmin = plate.val().BoundingBox().zmin
        plate = plate.translate((0, 0, -zmin))
    return plate


def place_motor(offset: float = 0.0):
    """NEMA17 + pulley at MOTOR_C + offset along MOTOR_ANGLE."""
    a = D.MOTOR_ANGLE
    x, y = _polar(D.MOTOR_C + offset, a)
    mot = make_nema17().rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 0))
    pul = (make_pulley_20t()
           .translate((0, 0, D.PULLEY_Z0))
           .rotate((0, 0, 0), (0, 0, 1), a)
           .translate((x, y, 0)))
    return mot, pul


# ---------------------------------------------------------------------------
# Assemblies
# ---------------------------------------------------------------------------

def deck_rotating_compound(rot_machine: float = 0.0) -> cq.Workplane:
    """4 quadrants + fused drive hub + bearing + spacer, rotated about Z."""
    parts = [make_drive_hub(False), make_bearing(), make_bearing_spacer(False)]
    parts.extend(place_deck_quadrants(rot_machine=0.0))
    shapes = []
    for p in parts:
        p = p.rotate((0, 0, 0), (0, 0, 1), rot_machine)
        shapes.extend(p.solids().vals())
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])


def deck_fixed_compound() -> cq.Workplane:
    """Stool (with hall fin), 2 yokes, motor mount."""
    parts = [make_stool(False), make_motor_mount(False)]
    parts.extend(place_spider_yokes())
    shapes = []
    for p in parts:
        shapes.extend(p.solids().vals())
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])
