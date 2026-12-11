"""Printable carriage: chassis, trail rocker, conformal cup cylinder, TPU tires."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import cparams as C
from fasteners import clearance_d, thread_d
from profile import z_lane


# ---------------------------------------------------------------------------
# Local geometry helpers
# Local frame: origin at the puck centre, +X radial out, +Y tangent CCW,
# +Z up, axle plane at z = 0.
# ---------------------------------------------------------------------------

def _wheel_xy(lane: str) -> tuple[float, float]:
    """Wheel centre in the local frame. Lead lanes at +ALPHA, trail at -ALPHA."""
    sign = 1.0 if lane in ("IL", "OL") else -1.0
    r = C.LANES[lane]
    a = math.radians(sign * C.ALPHA)
    return r * math.cos(a) - C.RG, r * math.sin(a)


def _axle_yaw(side: str) -> float:
    """Heading of the axle (deg from local +X, CCW) for lead or trail."""
    return C.ALPHA if side == "lead" else -C.ALPHA


def _dir(yaw_deg: float) -> tuple[float, float]:
    a = math.radians(yaw_deg)
    return math.cos(a), math.sin(a)


def _cut_hole(body, origin, yaw, d, length):
    """Round horizontal hole along `yaw`, starting at origin."""
    ox, oy, oz = origin
    cutter = (_cyl(d, length, 0, 0, 0, axis="x")
              .rotate((0, 0, 0), (0, 0, 1), yaw)
              .translate((ox, oy, oz)))
    return body.cut(cutter)


def _cut_csk(body, origin, yaw_into, d_head, depth):
    """90° countersink. `origin` is the face centre; axis goes into the part."""
    # Cone along +X: radius d_head/2 at x=0, tip at x=depth.
    cone = (cq.Workplane("YZ")
            .polyline([(0.0, 0.0), (d_head / 2.0, 0.0), (0.0, depth)]).close()
            .revolve(360))
    # The sketch is in YZ with Y = radius and Z = along-axis, so the
    # revolve is about Z. Rotate +90 about Y to send +Z -> +X, then yaw.
    cone = (cone
            .rotate((0, 0, 0), (0, 1, 0), 90)
            .rotate((0, 0, 0), (0, 0, 1), yaw_into)
            .translate(origin))
    return body.cut(cone)


def _box(dx, dy, dz, cx, cy, cz) -> cq.Workplane:
    return cq.Workplane("XY").box(dx, dy, dz).translate((cx, cy, cz))


def _cyl(d, h, cx, cy, z0, axis="z") -> cq.Workplane:
    wp = cq.Workplane("XY").circle(d / 2.0).extrude(h)
    if axis == "x":
        # +90 about Y sends +Z to +X, so the cylinder runs from cx to
        # cx + h. (It used to be -90, which ran it toward -X and put
        # every _cut_hole on the wrong side of its origin.)
        wp = wp.rotate((0, 0, 0), (0, 1, 0), 90)
    elif axis == "y":
        wp = wp.rotate((0, 0, 0), (1, 0, 0), 90)
    return wp.translate((cx, cy, z0))


# ---------------------------------------------------------------------------
# Tire and bearing
# ---------------------------------------------------------------------------


def _guide_clearance_cut(body: cq.Workplane) -> cq.Workplane:
    """Remove material inboard of GUIDE_CLEAR_R (machine axis at local x=-RG)."""
    cut = (cq.Workplane("XY")
           .workplane(offset=-30)
           .center(-C.RG, 0.0)
           .circle(C.GUIDE_CLEAR_R)
           .extrude(120))
    return body.cut(cut)


def _neighbour_rail_keepout(body: cq.Workplane, lanes: tuple[str, ...]) -> cq.Workplane:
    """Trim any solid that dips into a neighbouring concentric rail.

    The four rails exist at every angle. A lead yoke at IL/OL would
    otherwise shave the IT/OT rails (3 mm gaps) on a ramp, when those
    rails rise toward the axle. The cut is an 8 mm-wide annulus about
    the machine axis, from z=-8 to z=+4 in the axle frame.
    """
    for name in lanes:
        r = C.LANES[name]
        ring = (cq.Workplane("XY")
                .workplane(offset=-8.0)
                .center(-C.RG, 0.0)
                .circle(r + 4.0)
                .circle(r - 4.0)
                .extrude(12.0))
        body = body.cut(ring)
    return body


def make_tire() -> cq.Workplane:
    """Stretch-on TPU hoop. Print axis-up, one face on the bed.

    Inner lips are 0.4 mm and the print-top lip is a 45° chamfer, so there
    is no 90° overhang. The bore is 0.6 mm tight on the 16 mm bearing OD.
    """
    od, id_, w = C.TIRE_OD, C.TIRE_ID, C.TIRE_W
    lip = C.TIRE_LIP
    # Main ring
    tire = (cq.Workplane("XY")
            .circle(od / 2.0)
            .circle(id_ / 2.0)
            .extrude(w))
    # Bottom lip (on the bed): a short inward ring, 0.4 mm tall, full 90°
    # is fine — it is the first layers, not an overhang.
    if lip > 0:
        lip_id = id_ - 2.0 * lip
        bot = (cq.Workplane("XY")
               .circle(id_ / 2.0 + 0.05)
               .circle(lip_id / 2.0)
               .extrude(0.45))
        tire = tire.union(bot)
        # Top lip: 45° chamfered ring, so the inner edge is supported.
        # A cone from z=w-0.45 (id) to z=w (id-2*lip).
        # Build as a revolve of a 45° triangle.
        pts = [
            (id_ / 2.0 - 0.02, w - 0.02),
            (id_ / 2.0 - lip, w),
            (id_ / 2.0 - 0.02, w),
        ]
        # Simpler and more robust: a short inner ring 0.35 mm tall whose
        # inside is already at the lip ID, then chamfer the underside
        # with a 45° cut (a cone subtracted from the inside corner).
        # No top lip: a 90° inward ring would be an overhang. The bed-side
        # lip plus the fork cheeks keep the tire on the race.
    return tire


def make_bearing() -> cq.Workplane:
    """Simplified MR105 for assembly views (shielded race, not a real cage)."""
    od, id_, w = C.BEARING_OD, C.BEARING_ID, C.BEARING_W
    body = (cq.Workplane("XY")
            .circle(od / 2.0)
            .circle(id_ / 2.0)
            .extrude(w))
    # Slight shield recess so it reads as a bearing in section.
    rec = (cq.Workplane("XY")
           .circle(od / 2.0 - 0.8)
           .circle(id_ / 2.0 + 0.8)
           .extrude(0.3))
    body = body.cut(rec)
    rec2 = rec.translate((0, 0, w - 0.3))
    body = body.cut(rec2)
    return body.translate((0, 0, -w / 2.0))


def make_axle_sleeve(length: float) -> cq.Workplane:
    return (cq.Workplane("XY")
            .circle(C.SPACER_OD / 2.0)
            .circle(C.SPACER_ID / 2.0)
            .extrude(length))


def make_rocker_pad() -> cq.Workplane:
    """1 mm TPU bumper on the rocker boss top, print flat. Two per rocker.
    X is along the beam (PAD_L), Y along the pivot axis (PAD_W)."""
    return cq.Workplane("XY").box(C.PAD_L, C.PAD_W, C.PAD_T)


# ---------------------------------------------------------------------------
# Conformal cup cylinder (the deck-driven keel)
# ---------------------------------------------------------------------------

def make_cylinder(for_print: bool = False, integrated: bool = False) -> cq.Workplane:
    """90 mm deck-driven cylinder with a conformal well for the Norme 9 oz cup.

    Print floor-down, well opening up. The cup taper is ~16° from vertical,
    so the well walls need no supports. A 45° flare is not required — the
    outer wall is a straight 90 mm cylinder.
    """
    od = C.CYL_OD
    h = C.CYL_H
    fl_t = C.WELL_FLOOR_T
    depth = C.WELL_DEPTH
    # Solid 90 mm cylinder
    cyl = (cq.Workplane("XY")
           .circle(od / 2.0)
           .extrude(h))
    # Conformal well: loft the cup taper plus CUP_CLEAR, from just above
    # the relieved floor up to the rim of the well.
    # Floor relief: a shallow recess under the base so a concave bottom
    # does not rock. Sidewall loft starts 3 mm up.
    side0_h = 3.0
    id0 = C.cup_od_at(side0_h) + 2.0 * C.CUP_CLEAR
    id1 = C.cup_od_at(depth) + 2.0 * C.CUP_CLEAR
    well = (cq.Workplane("XY")
            .workplane(offset=fl_t + side0_h)
            .circle(id0 / 2.0)
            .workplane(offset=depth - side0_h)
            .circle(id1 / 2.0)
            .loft())
    cyl = cyl.cut(well)
    # Relief under the base (diameter a little under the base OD)
    relief_d = C.CUP_BASE_OD - 1.0
    rel = (cq.Workplane("XY")
           .workplane(offset=fl_t - C.WELL_RELIEF)
           .circle(relief_d / 2.0)
           .extrude(C.WELL_RELIEF + side0_h + 0.2))
    cyl = cyl.cut(rel)
    # Drain: centre + 4
    drains = cq.Workplane("XY").circle(C.WELL_DRAIN / 2.0).extrude(fl_t + 1.0)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        x, y = 14.0 * math.cos(a), 14.0 * math.sin(a)
        drains = drains.union(
            cq.Workplane("XY").circle(4.0).extrude(fl_t + 1.0).translate((x, y, 0))
        )
    cyl = cyl.cut(drains)
    # Lighten: annular trench from the top, leaving a 4 mm outer wall,
    # a 4 mm well wall, and 4 radial ribs at the screw bosses. Opens
    # upward, so it prints without supports.
    # Well OD at mid-depth ~ 64, so inner trench wall at ~ well+4.
    mid_id = C.cup_od_at(C.WELL_DEPTH * 0.55) + 2.0 * C.CUP_CLEAR + 8.0
    trench_od = od - 8.0
    trench = (cq.Workplane("XY")
              .workplane(offset=fl_t + 0.2)
              .circle(trench_od / 2.0)
              .circle(mid_id / 2.0)
              .extrude(h - fl_t - 0.2))
    ribs = None
    for ang in _rib_angles():
        rib = (cq.Workplane("XY")
               .box(od / 2.0, 9.0, h - fl_t + 0.4)
               .rotate((0, 0, 0), (0, 0, 1), ang)
               .translate((0, 0, fl_t + (h - fl_t) / 2.0)))
        ribs = rib if ribs is None else ribs.union(rib)
    trench = trench.cut(ribs)
    cyl = cyl.cut(trench)

    # Cup holder screws from below: solid Ø11 bosses in the trench up to
    # z = 15 (they open upward in the floor-down print), each with a
    # 4.9 mm M5 thread-forming hole 13 mm deep from the floor. Nothing
    # pierces the well. Omitted when fused to the chassis.
    if not integrated:
        for (x, y) in _cyl_pads():
            boss = (cq.Workplane("XY")
                    .circle(C.CYL_BOSS_D / 2.0)
                    .extrude(C.CYL_BOSS_TOP)
                    .translate((x, y, 0)))
            cyl = cyl.union(boss)
        # Re-cut the well so a boss can never encroach on the cup.
        cyl = cyl.cut(well)
        for (x, y) in _cyl_pads():
            hole = (cq.Workplane("XY")
                    .workplane(offset=-0.5)
                    .circle(thread_d(C.CYL_SCREW_SIZE) / 2.0)
                    .extrude(C.CYL_THREAD_DEPTH + 0.5)
                    .translate((x, y, 0)))
            # 90° cone tip, so the blind end is two 45° walls, not a
            # flat 4.9 mm bridge, in the floor-down print.
            r = thread_d(C.CYL_SCREW_SIZE) / 2.0
            tip = (cq.Workplane("XZ")
                   .polyline([(0.0, 0.0), (r, 0.0), (0.0, r)]).close()
                   .revolve(360, (0, 0, 0), (0, 1, 0))
                   .translate((x, y, C.CYL_THREAD_DEPTH - 0.01)))
            cyl = cyl.cut(hole).cut(tip)
    if for_print:
        zmin = cyl.val().BoundingBox().zmin
        cyl = cyl.translate((0, 0, -zmin))
    return cyl


def make_deck_collar() -> cq.Workplane:
    """Reference solid for the deck hole + collar (not a printed part).

    An annular tube from DECK_COLLAR_Z0 to DECK_COLLAR_Z1, inner diameter
    DECK_HOLE_D, 4 mm wall, plus a 8 mm deck-plate washer. Built in world
    Z, centred on the origin; place it at a puck centre to show the
    interface.
    """
    id_ = C.DECK_HOLE_D
    od = id_ + 8.0
    z0, z1 = 0.0, C.DECK_COLLAR_Z1 - C.DECK_COLLAR_Z0   # local, 0 at underside
    tube = (cq.Workplane("XY")
            .circle(od / 2.0)
            .circle(id_ / 2.0)
            .extrude(z1))
    # 8 mm "deck plate" flange, 20 mm of radial web
    flange = (cq.Workplane("XY")
              .circle((id_ / 2.0) + 20.0)
              .circle(id_ / 2.0)
              .extrude(C.DECK_Z_TOP - C.DECK_Z_UNDERSIDE))
    return tube.union(flange)


def _cut_shaft_hole(body, lane: str):
    """Shaft hole for `lane`: blind end exact, open end out through the
    face. IL: clearance through the cap socket and window, Ø4.9 press
    fit in the outboard cheek. Re-applied after any union that could
    refill the hole (the rocker beam)."""
    L = C.AXLE_LAYOUT[lane]
    x0, y0 = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    ux, uy = _dir(yaw)
    half = C.FORK_INSIDE / 2.0
    s_in0, s_out1 = -half - L["in_l"], half + L["out_l"]
    s0, s1 = C.shaft_span(lane)
    a, b = (s0, s_out1 + 0.5) if L["blind"] == "in" else (s_in0 - 0.5, s1)

    def along(s):
        return x0 + s * ux, y0 + s * uy

    if L["grip"] == "press":
        ox, oy = along(a)
        body = _cut_hole(body, (ox, oy, 0.0), yaw, C.SHAFT_HOLE_D, half - a)
        ox, oy = along(half - 0.1)
        return _cut_hole(body, (ox, oy, 0.0), yaw, C.SHAFT_PRESS_D, b - half + 0.1)
    ox, oy = along(a)
    return _cut_hole(body, (ox, oy, 0.0), yaw, C.SHAFT_HOLE_D, b - a)


def _yoke_at(lane: str, closed_inboard: bool) -> cq.Workplane:
    """A fork around `lane`, axle along the pair's radial line, axle at z=0.

    Plain Ø5 mm stainless shaft (cut from Jim's 304 rod). One end sits
    in a blind socket in a printed block; the open end is flush with
    the other block's face (0.2 mm under it) and is held by an M3×6
    socket screw threaded tangentially (+n) into a 4.9 mm pad on that
    block, its tip clamping the shaft. IL is a light press fit (Ø4.9)
    in its 3.5 mm outboard cheek. Ø6.4 × 0.4 mm rings on both cheek
    faces touch only the MR105 inner race. See C.AXLE_LAYOUT.
    """
    L = C.AXLE_LAYOUT[lane]
    x0, y0 = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    ux, uy = _dir(yaw)          # along the axle, + = outboard (larger r)
    nx, ny = -uy, ux            # +n, tangential
    half = C.FORK_INSIDE / 2.0
    h = C.FORK_H
    z0 = -C.FORK_BELOW
    wide = C.FORK_WIDE

    def along(s, n=0.0):
        return x0 + s * ux + n * nx, y0 + s * uy + n * ny

    def block(s0, s1, width=wide, zlo=z0, zhi=z0 + h):
        cx, cy = along((s0 + s1) / 2.0)
        return (cq.Workplane("XY")
                .box(s1 - s0, width, zhi - zlo)
                .rotate((0, 0, 0), (0, 0, 1), yaw)
                .translate((cx, cy, (zlo + zhi) / 2.0)))

    s_in0, s_out1 = -half - L["in_l"], half + L["out_l"]
    yoke = block(s_in0, -half).union(block(half, s_out1))
    # Bridge over the window (z 5..8) ties the two blocks together.
    yoke = yoke.union(block(-half - 0.01, half + 0.01, zlo=z0 + h - 3.0))

    # Raised inner-race rings on both cheek faces (window 5.4 -> 4.6).
    for s_r0 in (-half - 0.05, half - C.RACE_RING_H):
        rx, ry = along(s_r0)
        ring = (_cyl(C.RACE_RING_D, C.RACE_RING_H + 0.05, 0, 0, 0, axis="x")
                .rotate((0, 0, 0), (0, 0, 1), yaw)
                .translate((rx, ry, 0.0)))
        yoke = yoke.union(ring)

    # Set-screw pad: 4.9 wide along the axle, n 4.9..8.3, z -4..4 with
    # a 45° top up into the block (no flat overhang in either flip).
    grip_side = {"screw_out": 1.0, "screw_in": -1.0}.get(L["grip"])
    if grip_side is not None:
        blk = L["out_l"] if grip_side > 0 else L["in_l"]
        s_c = grip_side * (half + blk / 2.0)
        n0, n1 = 4.9, C.GRIP_PAD_N
        prof = [(n0, z0), (n1, z0), (n1, 4.0), (n0, 4.0 + (n1 - n0))]
        pad = (cq.Workplane("YZ").polyline(prof).close()
               .extrude(C.GRIP_PAD_W)
               .translate((-C.GRIP_PAD_W / 2.0, 0.0, 0.0)))
        cx, cy = along(s_c)
        pad = (pad.rotate((0, 0, 0), (0, 0, 1), yaw)
               .translate((cx, cy, 0.0)))
        yoke = yoke.union(pad)

    yoke = _cut_shaft_hole(yoke, lane)

    # M3 set-screw thread along +n, from inside the shaft hole out
    # through the pad face. Round, no teardrop.
    if grip_side is not None:
        tx, ty = along(s_c, 1.0)
        yoke = _cut_hole(yoke, (tx, ty, 0.0), yaw + 90.0,
                         thread_d(C.RETAIN_SIZE), C.GRIP_PAD_N + 0.5 - 1.0)
    return yoke


def grip_screw_pose(lane: str):
    """(x, y, z, heading_deg, s_c) of the set screw's seat-face centre,
    local frame, or None. Heading points from the head into the part."""
    L = C.AXLE_LAYOUT[lane]
    side = {"screw_out": 1.0, "screw_in": -1.0}.get(L["grip"])
    if side is None:
        return None
    x0, y0 = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    ux, uy = _dir(yaw)
    nx, ny = -uy, ux
    half = C.FORK_INSIDE / 2.0
    blk = L["out_l"] if side > 0 else L["in_l"]
    s_c = side * (half + blk / 2.0)
    n = C.GRIP_PAD_N
    return (x0 + s_c * ux + n * nx, y0 + s_c * uy + n * ny, 0.0,
            yaw - 90.0, s_c)


# ---------------------------------------------------------------------------
# Chassis (lead yokes + plate + rocker ears + pads)
# ---------------------------------------------------------------------------


def _gable_prism(cx, cy, z_face, yaw, length, width, wall_deg=40.0):
    """Prism that turns a flat top into a 40°-from-vertical gable.

    Ridge along `yaw` through (cx, cy) at z_face. `width` is the span
    perpendicular to the ridge. Two extruded triangles clip the top
    corners and leave a printable roof (the same cut works for a
    window floor, which is just the top of the plug under the window).
    """
    drop = math.tan(math.radians(90.0 - wall_deg)) * (width / 2.0)
    L = length + 6.0
    body = None
    for side in (-1.0, 1.0):
        y1 = side * (width / 2.0 + 2.0)
        # 2D section in YZ; extrusion along +X (the ridge).
        # The closing edge is the keep-plane. The first point sits
        # a hair above the ridge so the ridge itself stays solid.
        pts = [
            (0.0, z_face + 0.02),
            (0.0, z_face + 2.0),
            (y1, z_face + 2.0),
            (y1, z_face - drop - 2.0),
            (side * (width / 2.0), z_face - drop),
        ]
        prism = (cq.Workplane("YZ")
                 .polyline(pts).close()
                 .extrude(L)
                 .translate((-L / 2.0, 0.0, 0.0)))
        prism = (prism
                 .rotate((0, 0, 0), (0, 0, 1), yaw)
                 .translate((cx, cy, 0.0)))
        body = prism if body is None else body.union(prism)
    return body


def _cyl_pads() -> list[tuple[float, float]]:
    """Cup-holder screw positions (M5 from below, chassis -> cylinder)."""
    pts = []
    for ang in C.CYL_SCREW_ANGLES:
        a = math.radians(ang)
        pts.append(((C.CYL_PCD / 2.0) * math.cos(a),
                    (C.CYL_PCD / 2.0) * math.sin(a)))
    return pts


def _rib_angles() -> list[float]:
    """Lightening-trench rib angles (unchanged from the earlier pack)."""
    return [45.0 + 90.0 * i for i in range(4)]



def _keep_largest_solid(body: cq.Workplane) -> cq.Workplane:
    """Drop leftover chips from a boolean (keep the main body)."""
    solids = body.solids().vals()
    if len(solids) <= 1:
        return body
    biggest = max(solids, key=lambda s: s.Volume())
    return cq.Workplane("XY").newObject([biggest])


def make_chassis(for_print: bool = False, integrated: bool = False) -> cq.Workplane:
    """Lead yokes, scalloped riser, rocker ears, cylinder-mount plate.

    The 90 mm cylinder (conformal well) screws onto the top face at
    z = INTERFACE_Z. That face sits at the deck underside at load, so
    the riser below it is under the guide top and is scalloped at r=108.
    """
    z_top = C.INTERFACE_Z                       # 34, cylinder floor
    z_bot = C.INTERFACE_Z - 5.0                 # 4–5 mm plate
    od = C.CYL_OD

    # Riser: 90 mm tube/solid from just above the forks (z=8) to z_top.
    # It is later scalloped inboard. A 5 mm top plate carries the M3 threads.
    riser = (cq.Workplane("XY")
             .workplane(offset=8.0)
             .circle(od / 2.0)
             .extrude(z_top - 8.0))
    # Lighten the riser: a central bore, leaving a 6 mm wall, closed at
    # the top by the 5 mm plate (so we bore only up to z_bot). Opens
    # upward in the forks-up print. The M3 threads live in the plate
    # itself, which is a full disk, so the bore lip can nick the
    # underside slightly without losing engagement.
    bore = (cq.Workplane("XY")
            .workplane(offset=8.0 - 0.2)
            .circle(od / 2.0 - 6.0)
            .extrude(z_bot - 8.0 + 0.2))
    riser = riser.cut(bore)

    body = riser

    # Lead yokes, roofed into the riser.
    for lane, closed in (("IL", True), ("OL", False)):
        body = body.union(_yoke_at(lane, closed_inboard=closed))
        x, y = _wheel_xy(lane)
        yaw = _axle_yaw("lead")
        L = C.AXLE_LAYOUT[lane]
        s_a = -C.FORK_INSIDE / 2.0 - L["in_l"]
        s_b = C.FORK_INSIDE / 2.0 + L["out_l"]
        ux, uy = _dir(yaw)
        sm = (s_a + s_b) / 2.0
        roof = (cq.Workplane("XY")
                .box(s_b - s_a, C.FORK_WIDE, z_top - 6.0)
                .rotate((0, 0, 0), (0, 0, 1), yaw)
                .translate((x + sm * ux, y + sm * uy, 6.0 + (z_top - 6.0) / 2.0)))
        body = body.union(roof)

    # Rocker pivot ears + a tie up into the plate. The ears flank the
    # rocker boss along the pivot axis (n), 0.5 mm each side; rotating
    # about n never closes that gap. M3 pivot: clearance ear on -n
    # (head side), threaded ear on +n (5 mm engaged by an M3×20).
    mid_x = (_wheel_xy("IT")[0] + _wheel_xy("OT")[0]) / 2.0
    mid_y = (_wheel_xy("IT")[1] + _wheel_xy("OT")[1]) / 2.0
    trail_yaw = _axle_yaw("trail")
    piv_yaw = trail_yaw + 90.0
    px, py = _dir(piv_yaw)
    g = C.EAR_GAP / 2.0
    for n0, n1 in ((-g - C.EAR_T_CLR, -g), (g, g + C.EAR_T_THD)):
        nc = (n0 + n1) / 2.0
        ear = (cq.Workplane("XY")
               .box(C.EAR_W, n1 - n0, C.EAR_H - C.EAR_Z0)
               .rotate((0, 0, 0), (0, 0, 1), trail_yaw)
               .translate((mid_x + nc * px, mid_y + nc * py,
                           (C.EAR_Z0 + C.EAR_H) / 2.0)))
        body = body.union(ear)
    n0, n1 = -g - C.EAR_T_CLR, g + C.EAR_T_THD
    nc = (n0 + n1) / 2.0
    tie = (cq.Workplane("XY")
           .box(C.EAR_W, n1 - n0, z_bot - C.TIE_Z0 + 0.5)
           .rotate((0, 0, 0), (0, 0, 1), trail_yaw)
           .translate((mid_x + nc * px, mid_y + nc * py,
                       C.TIE_Z0 + (z_bot - C.TIE_Z0 + 0.5) / 2.0)))
    body = body.union(tie)
    # Clearance through the -n ear, thread through the +n ear.
    hx, hy = mid_x + (n0 - 0.5) * px, mid_y + (n0 - 0.5) * py
    body = _cut_hole(body, (hx, hy, C.PIVOT_Z), piv_yaw,
                     clearance_d(C.PIVOT_SIZE), C.EAR_T_CLR + 0.5 + 0.2)
    tx, ty = mid_x + (g - 0.2) * px, mid_y + (g - 0.2) * py
    body = _cut_hole(body, (tx, ty, C.PIVOT_Z), piv_yaw,
                     thread_d(C.PIVOT_SIZE), C.EAR_T_THD + 0.7)

    # Swing pocket in the riser underside over the OT yoke: at the
    # pad-limited tilt (~5.9°) the OT outboard block rises ~2.5 mm
    # into the riser wall at r≈39–41. Pocket z 7.9..11.3. Its ceiling
    # faces up in the plate-down print.
    ot_x, ot_y = _wheel_xy("OT")
    tux, tuy = _dir(trail_yaw)
    s_a, s_b = -7.0, C.FORK_INSIDE / 2.0 + C.GRIP_BLOCK_L + 1.0
    sm = (s_a + s_b) / 2.0
    n_a, n_b = -6.0, C.GRIP_PAD_N + C.RETAIN_HEAD_H + 1.0
    nm = (n_a + n_b) / 2.0
    pocket = (cq.Workplane("XY")
              .box(s_b - s_a, n_b - n_a, 11.3 - 7.9)
              .rotate((0, 0, 0), (0, 0, 1), trail_yaw)
              .translate((ot_x + sm * tux - nm * tuy, ot_y + sm * tuy + nm * tux,
                          (7.9 + 11.3) / 2.0)))
    body = body.cut(pocket)

    # M5 clearance holes in the 5 mm plate for the cup-holder screws,
    # which go up from below (heads on the plate underside, inside the
    # riser bore) and thread into the cylinder bosses. No nuts.
    if not integrated:
        for (ix, iy) in _cyl_pads():
            th = (cq.Workplane("XY")
                  .workplane(offset=z_bot - 0.2)
                  .circle(clearance_d(C.CYL_SCREW_SIZE) / 2.0)
                  .extrude((z_top - z_bot) + 0.4)
                  .translate((ix, iy, 0)))
            body = body.cut(th)

    # Drain alignment holes through the top plate (match the cylinder floor).
    for x, y in [(0, 0)] + [
        (14.0 * math.cos(math.radians(45 + 90 * i)),
         14.0 * math.sin(math.radians(45 + 90 * i)))
        for i in range(4)
    ]:
        d = 6.0 if (x, y) == (0, 0) else 5.0
        hole = (cq.Workplane("XY")
                .workplane(offset=z_bot - 0.2)
                .circle(d / 2.0)
                .extrude((z_top - z_bot) + 0.4)
                .translate((x, y, 0)))
        body = body.cut(hole)

    body = _guide_clearance_cut(body)
    body = _neighbour_rail_keepout(body, ("IT", "OT"))
    body = _keep_largest_solid(body)

    if for_print:
        body = body.rotate((0, 0, 0), (1, 0, 0), 180)
        zmin = body.val().BoundingBox().zmin
        body = body.translate((0, 0, -zmin))

    return body


# Chassis + cylinder stay separate printed parts. A fused, no-support
# print is not possible: in use orientation the guide scallop leaves
# the cylinder floor as a mid-air roof, and in the forks-up chassis
# print the cylinder would sit below the bed. They screw together from
# below with 4 x M5×16 into thread-forming holes in the cylinder bosses.

# ---------------------------------------------------------------------------
# Rocker beam (trail axle)
# ---------------------------------------------------------------------------

def make_rocker(for_print: bool = False) -> cq.Workplane:
    body = _yoke_at("IT", closed_inboard=True)
    body = body.union(_yoke_at("OT", closed_inboard=False))

    mid_x = (_wheel_xy("IT")[0] + _wheel_xy("OT")[0]) / 2.0
    mid_y = (_wheel_xy("IT")[1] + _wheel_xy("OT")[1]) / 2.0
    yaw = _axle_yaw("trail")
    ux, uy = _dir(yaw)

    # Beam joining the two yoke tops, and a pivot boss at mid-span, z=6.
    # Distance between wheel centres:
    span = math.hypot(_wheel_xy("OT")[0] - _wheel_xy("IT")[0],
                      _wheel_xy("OT")[1] - _wheel_xy("IT")[1])
    beam = (cq.Workplane("XY")
            .box(span - C.FORK_INSIDE, C.ROCKER_BEAM_W, C.ROCKER_BEAM_T)
            .rotate((0, 0, 0), (0, 0, 1), yaw)
            .translate((mid_x, mid_y, 2.0 + C.ROCKER_BEAM_T / 2.0)))
    body = body.union(beam)

    # Pivot boss: the beam thickened to z 0..8 over ±5 mm at mid-span,
    # 10 mm along the pivot axis (same as the beam), clearance for the
    # M3 pivot screw at z = PIVOT_Z. The screw threads into the chassis
    # +n ear, not into the rocker.
    boss = (cq.Workplane("XY")
            .box(C.ROCKER_BOSS_L, C.ROCKER_BEAM_W, 8.0)
            .rotate((0, 0, 0), (0, 0, 1), yaw)
            .translate((mid_x, mid_y, 4.0)))
    body = body.union(boss)
    piv_yaw = yaw + 90.0
    px, py = _dir(piv_yaw)
    length = C.ROCKER_BEAM_W + 2.0
    ox = mid_x - (length / 2.0) * px
    oy = mid_y - (length / 2.0) * py
    body = _cut_hole(body, (ox, oy, C.PIVOT_Z), piv_yaw,
                     clearance_d(C.PIVOT_SIZE), length)
    # The beam (z 2..8) refills the top of the shaft holes; re-cut.
    for lane in ("IT", "OT"):
        body = _cut_shaft_hole(body, lane)

    # Trail yokes must not dip into the lead rails they sit beside.
    body = _neighbour_rail_keepout(body, ("IL", "OL"))

    if for_print:
        # Flip the same way as the chassis: plate-facing side on the
        # bed, forks pointing +Z.
        z_ref = 12.0
        body = body.rotate((0, 0, 0), (1, 0, 0), 180)
        zmin = body.val().BoundingBox().zmin
        body = body.translate((0, 0, -zmin))
    return body


# ---------------------------------------------------------------------------
# Placement and full carriage assembly
# ---------------------------------------------------------------------------

def local_to_world(wp: cq.Workplane, proc: float) -> cq.Workplane:
    """Place a local-frame solid (axle at z=0) at process angle `proc`."""
    phi = math.radians(P.proc_to_machine(proc))
    za = C.z_axle(proc)
    return (wp
            .rotate((0, 0, 0), (0, 0, 1), math.degrees(phi))
            .translate((C.RG * math.cos(phi), C.RG * math.sin(phi), za)))


def _place_wheel(lane: str, proc: float, kind: str) -> cq.Workplane:
    """kind is 'tire' or 'bearing'. Oriented with the axle along the pair."""
    x, y = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    # Tire / bearing are modeled along +Z, centred later. Rotate to the
    # axle: +Z -> +axle heading. +Z to +X is rot about Y -90, then Z by yaw.
    if kind == "tire":
        solid = make_tire().translate((0, 0, -C.TIRE_W / 2.0))
    else:
        solid = make_bearing()
    solid = (solid
             .rotate((0, 0, 0), (0, 1, 0), -90)
             .rotate((0, 0, 0), (0, 0, 1), yaw)
             .translate((x, y, 0)))
    return local_to_world(solid, proc)


def place_cylinder(proc: float) -> cq.Workplane:
    z0 = C.INTERFACE_Z
    return local_to_world(make_cylinder().translate((0, 0, z0)), proc)


def place_chassis(proc: float) -> cq.Workplane:
    return local_to_world(make_chassis(), proc)


def place_rocker(proc: float) -> cq.Workplane:
    return local_to_world(make_rocker(), proc)


def place_deck_collar(proc: float) -> cq.Workplane:
    """World-placed reference collar, not part of the carriage compound."""
    phi = math.radians(P.proc_to_machine(proc))
    return (make_deck_collar()
            .rotate((0, 0, 0), (0, 0, 1), math.degrees(phi))
            .translate((C.RG * math.cos(phi), C.RG * math.sin(phi),
                        C.DECK_COLLAR_Z0)))


def carriage_assembly(proc: float = 0.0) -> cq.Assembly:
    assy = cq.Assembly()
    assy.add(place_chassis(proc), name="chassis",
             color=cq.Color(0.11, 0.54, 0.55, 1.0))
    assy.add(place_rocker(proc), name="rocker",
             color=cq.Color(0.15, 0.42, 0.55, 1.0))
    assy.add(place_cylinder(proc), name="cylinder",
             color=cq.Color(0.77, 0.48, 0.07, 1.0))
    for lane in ("IL", "OL", "IT", "OT"):
        assy.add(_place_wheel(lane, proc, "tire"), name=f"tire_{lane}",
                 color=cq.Color(0.18, 0.18, 0.20, 1.0))
        assy.add(_place_wheel(lane, proc, "bearing"), name=f"bearing_{lane}",
                 color=cq.Color(0.72, 0.74, 0.76, 1.0))
    return assy


def carriage_compound(proc: float = 0.0) -> cq.Workplane:
    """Non-fusing compound of printed + hardware solids, for collision checks."""
    parts = [
        place_chassis(proc),
        place_rocker(proc),
        place_cylinder(proc),
    ]
    for lane in ("IL", "OL", "IT", "OT"):
        parts.append(_place_wheel(lane, proc, "tire"))
        parts.append(_place_wheel(lane, proc, "bearing"))
    shapes = []
    for p in parts:
        shapes.extend(p.solids().vals())
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])
