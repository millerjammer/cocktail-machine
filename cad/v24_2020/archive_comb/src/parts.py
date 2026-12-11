"""Printed weigh-station parts and a reference load-cell solid."""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq

import wparams as W
import params as P
from profile import z_lane
from fasteners import teardrop_solid, horiz_teardrop, clearance_d

INNER = P.FRAME_INNER


def _wp(s) -> cq.Workplane:
    return s if isinstance(s, cq.Workplane) else cq.Workplane().newObject([s])


def _union(items):
    items = [i for i in items if i is not None]
    acc = _wp(items[0])
    for it in items[1:]:
        acc = acc.union(_wp(it), clean=True)
    return acc


def _cut(body, tools):
    body = _wp(body)
    for t in tools:
        body = body.cut(_wp(t), clean=True)
    return body


def slot_xy(d, length, along="x") -> cq.Workplane:
    """Horizontal oval, centred, extruded later; returns a 2-D-ready WP? 
    We build a stadium solid along +Z of height 1 and caller extrudes by scale.
    """
    return slot_z(d, length, 4.0, along)


def slot_z(d, slot, h, along="x") -> cq.Workplane:
    """Vertical stadium solid, centred on origin, height h, along X or Y."""
    r = d / 2.0
    if along == "x":
        return (cq.Workplane("XY")
                .workplane(offset=-h / 2.0)
                .moveTo(-slot / 2.0, 0)
                .threePointArc((0, r), (slot / 2.0, 0))
                .threePointArc((0, -r), (-slot / 2.0, 0))
                .close()
                .extrude(h))
    return (cq.Workplane("XY")
            .workplane(offset=-h / 2.0)
            .moveTo(0, -slot / 2.0)
            .threePointArc((r, 0), (0, slot / 2.0))
            .threePointArc((-r, 0), (0, -slot / 2.0))
            .close()
            .extrude(h))


# ---------------------------------------------------------------------------
# Placement helpers
# ---------------------------------------------------------------------------
def tangent(mach_deg):
    t = math.radians(mach_deg)
    return -math.sin(t), math.cos(t)


def radial(mach_deg):
    t = math.radians(mach_deg)
    return math.cos(t), math.sin(t)


def station_origin(st: dict):
    m = P.proc_to_machine(st["proc"])
    tx, ty = tangent(m)
    cx = P.RG * math.cos(math.radians(m))
    cy = P.RG * math.sin(math.radians(m))
    return m, cx, cy, tx, ty


def m5_world(st: dict):
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    return [(cx + s * t * tx, cy + s * t * ty) for t in W.T_M5]


def m4_world(st: dict):
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    return [(cx + s * t * tx, cy + s * t * ty) for t in W.T_M4]


def nearest_face(fx, fy):
    cands = [
        ("+X", INNER - fx, (INNER, fy), (1.0, 0.0)),
        ("-X", fx - (-INNER), (-INNER, fy), (-1.0, 0.0)),
        ("+Y", INNER - fy, (fx, INNER), (0.0, 1.0)),
        ("-Y", fy - (-INNER), (fx, -INNER), (0.0, -1.0)),
    ]
    cands = [c for c in cands if c[1] > 0]
    return min(cands, key=lambda a: a[1])


def rail_frame(st: dict):
    """Canonical frame of the base: origin at the ear's face landing,
    +Y into the 2020, +X such that X × Y = +Z, in world XY.
    Returns land (x,y), X_can world, Y_can world (rail_dir), face name, dist.
    """
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    fx = cx + s * W.M5_CENTRE * tx * 0  # unused
    # use M5 centroid
    fx = cx + s * (0.5 * (W.T_M5[0] + W.T_M5[1])) * tx
    fy = cy + s * (0.5 * (W.T_M5[0] + W.T_M5[1])) * ty
    name, dist, land, rail_dir = nearest_face(fx, fy)
    rx, ry = rail_dir
    xx, xy = ry, -rx
    return {
        "face": name, "dist": dist, "land": land,
        "X": (xx, xy), "Y": (rx, ry),
        "mach": m, "cx": cx, "cy": cy, "tx": tx, "ty": ty,
        "fx": fx, "fy": fy,
    }


def world_to_can(wx, wy, rf):
    lx, ly = rf["land"]
    dx, dy = wx - lx, wy - ly
    xx, xy = rf["X"]
    rx, ry = rf["Y"]
    return dx * xx + dy * xy, dx * rx + dy * ry


def can_to_world(x, y, z, rf):
    lx, ly = rf["land"]
    xx, xy = rf["X"]
    rx, ry = rf["Y"]
    return lx + x * xx + y * rx, ly + x * xy + y * ry, z


def rotate_about_z(wp, deg):
    return _wp(wp).rotate((0, 0, 0), (0, 0, 1), deg)


def place_can(wp, rf):
    """A solid built in the canonical base frame, moved into the world."""
    # Canonical: +X_can, +Y_can. World X_can is (xx,xy,0), Y_can is (rx,ry,0).
    # Rotation about Z that takes (1,0) to X_can: atan2(xy, xx)
    xx, xy = rf["X"]
    ang = math.degrees(math.atan2(xy, xx))
    lx, ly = rf["land"]
    return _wp(wp).rotate((0, 0, 0), (0, 0, 1), ang).translate((lx, ly, 0))


# ---------------------------------------------------------------------------
# Reference load cell (not printed)
# ---------------------------------------------------------------------------
def make_cell() -> cq.Workplane:
    """Bar along +X, loaded tip at x=0, cable tip at x=80, centred in Y, z=0 at bottom."""
    bar = (cq.Workplane("XY")
           .box(W.CELL_L, W.CELL_W, W.CELL_H, centered=(False, True, False)))
    # light chamfer on the long edges
    try:
        bar = bar.edges("|X").chamfer(0.6)
    except Exception:
        pass
    # figure-8 style mid relief (visual, roughly 1.5 mm deep top and bottom)
    mid = (cq.Workplane("XY")
           .center(W.CELL_L / 2.0, 0)
           .box(16.0, W.CELL_W + 1, 3.0)
           .translate((0, 0, W.CELL_H)))
    mid_b = (cq.Workplane("XY")
             .center(W.CELL_L / 2.0, 0)
             .box(16.0, W.CELL_W + 1, 3.0)
             .translate((0, 0, -1.5)))
    # holes
    tools = []
    for s, d in ((W.M4_S[0], 4.0), (W.M4_S[1], 4.0),
                 (W.M5_S[0], 5.0), (W.M5_S[1], 5.0)):
        tools.append(cq.Workplane("XY").center(s, 0).circle(d / 2.0)
                     .extrude(W.CELL_H + 2).translate((0, 0, -1)))
    # cable stub at the M5 end, +X
    stub = (cq.Workplane("YZ")
            .center(0, W.CELL_H * 0.6)
            .circle(1.2)
            .extrude(12)
            .translate((W.CELL_L - 1, 0, 0)))
    cell = _cut(bar.cut(mid).cut(mid_b), tools)
    cell = cell.union(stub)
    return cell


def place_cell(st: dict) -> cq.Workplane:
    """Cell in the world, bottom at Z_CELL_BOT."""
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    # local cell x=0 is the loaded tip, which sits at station + T_LOADED_TIP * tangent
    ox = cx + s * W.T_LOADED_TIP * tx
    oy = cy + s * W.T_LOADED_TIP * ty
    ang = math.degrees(math.atan2(s * ty, s * tx))
    return (make_cell()
            .rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((ox, oy, W.Z_CELL_BOT)))


# ---------------------------------------------------------------------------
# Printed spacers (4 mm, two-hole bar) — print flat
# ---------------------------------------------------------------------------
def make_spacer() -> cq.Workplane:
    body = (cq.Workplane("XY")
            .box(W.SPACER_L, W.SPACER_W, W.SPACER_H, centered=(True, True, False)))
    for x in (-W.HOLE_PITCH / 2.0, W.HOLE_PITCH / 2.0):
        body = body.cut(cq.Workplane("XY").center(x, 0).circle(W.M5_CLR / 2.0)
                        .extrude(W.SPACER_H + 1))
    return body


def place_spacer_m5(st: dict) -> cq.Workplane:
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    mx = cx + s * (0.5 * (W.T_M5[0] + W.T_M5[1])) * tx
    my = cy + s * (0.5 * (W.T_M5[0] + W.T_M5[1])) * ty
    ang = math.degrees(math.atan2(s * ty, s * tx))
    return (make_spacer()
            .rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((mx, my, W.Z_SHELF_TOP)))


def place_spacer_m4(st: dict) -> cq.Workplane:
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    mx = cx  # M4 centroid is the station
    my = cy
    ang = math.degrees(math.atan2(s * ty, s * tx))
    return (make_spacer()
            .rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((mx, my, W.Z_CELL_TOP)))


# ---------------------------------------------------------------------------
# Base (side and corner) — print shelf-down
# ---------------------------------------------------------------------------
def _m5_can(st: dict):
    rf = rail_frame(st)
    return rf, [world_to_can(x, y) if False else world_to_can(*xy, rf)
                for xy in m5_world(st)]


def make_base(kind: str) -> cq.Workplane:
    """Canonical printable base. kind is 'side' or 'corner'.
    Shelf bottom is at z = Z_SHELF_BOT; export shifts that to the bed.
    +Y is into the 2020 (the ear face is at y=0); the arm runs to -Y.
    """
    name = "load" if kind == "side" else "ice"
    st = W.station_by_name(name)
    rf, holes = _m5_can(st)
    m, cx, cy, tx, ty = station_origin(st)
    # Anvil sits under the bridge, offset inward of the cell so it does
    # not hit the 12.7 mm bar (cell is centred on the station tangent).
    rx, ry = (math.cos(math.radians(m)), math.sin(math.radians(m)))
    ax, ay = world_to_can(cx - 16.0 * rx, cy - 16.0 * ry, rf)
    mx = sum(h[0] for h in holes) / 2.0
    my = sum(h[1] for h in holes) / 2.0
    dx, dy = ax - mx, ay - my
    spine_ang = math.degrees(math.atan2(dy, dx))
    ux, uy = math.cos(math.radians(spine_ang)), math.sin(math.radians(spine_ang))
    h = W.SHELF_T
    z0 = W.Z_SHELF_BOT

    def box_xy(sx, sy, cx_, cy_):
        return (cq.Workplane("XY")
                .box(sx, sy, h, centered=(True, True, False))
                .translate((cx_, cy_, z0)))

    # ear pad, entirely on the machine side of the face (y <= 0)
    ear = box_xy(W.EAR_W, W.EAR_T, 0.0, -W.EAR_T / 2.0)
    # arm from the ear to 10 mm past the farther of the M5 holes / anvil-y
    y_inner = min(h_[1] for h_ in holes) - 12.0
    arm_len = abs(y_inner) - 1.0
    arm = box_xy(W.ARM_W, arm_len, 0.0, -1.0 - arm_len / 2.0)
    # spine along the cell, overlapping the arm and running past the anvil
    spine_len = math.hypot(dx, dy) + 18.0
    mid_x = (mx + ax) / 2.0
    mid_y = (my + ay) / 2.0
    spine = (cq.Workplane("XY")
             .box(spine_len, W.SPINE_W, h, centered=(True, True, False))
             .rotate((0, 0, 0), (0, 0, 1), spine_ang)
             .translate((mid_x, mid_y, z0)))
    anvil_foot = (cq.Workplane("XY")
                  .center(ax, ay)
                  .circle(W.ANVIL_D / 2.0 + 4.0)
                  .extrude(h)
                  .translate((0, 0, z0)))
    ear_wall = (cq.Workplane("XY")
                .box(W.EAR_W, W.EAR_T, W.EAR_Z1 - W.EAR_Z0,
                     centered=(True, True, False))
                .translate((0.0, -W.EAR_T / 2.0, W.EAR_Z0)))
    anvil = (cq.Workplane("XY")
             .center(ax, ay)
             .circle(W.ANVIL_D / 2.0)
             .extrude(W.Z_ANVIL_TOP - W.Z_SHELF_TOP)
             .translate((0, 0, W.Z_SHELF_TOP)))
    body = _union([ear, arm, spine, anvil_foot, ear_wall, anvil])

    cuts = []
    for hx, hy in holes:
        cuts.append(_stadium((hx, hy, W.Z_SHELF_BOT - 1),
                             W.M5_CLR, 2 * W.SLOT, ux, uy,
                             W.SHELF_T + 4))
        cuts.append(_stadium((hx, hy, W.Z_SHELF_BOT - 0.1),
                             W.CB_D, 2 * W.SLOT, ux, uy,
                             W.CB_H + 0.2))
    for ex in (-9.0, 9.0):
        # start in the opening and go +Y into the rail face
        origin = (ex, -W.EAR_T - 1.0, 10.0)
        cuts.append(horiz_teardrop(W.M5_CLR, W.EAR_T + 6.0, origin, 90.0))
    # shallow name tag, cut from the shelf top, on the arm
    tag_t = 0.7
    tag = (cq.Workplane("XY")
           .center(0, -16)
           .box(18, 8, tag_t, centered=(True, True, False))
           .translate((0, 0, W.Z_SHELF_TOP - tag_t)))
    cuts.append(tag)
    body = _cut(body, cuts)
    return body


def _stadium(origin, d, slot, ux, uy, h) -> cq.Workplane:
    """Vertical stadium: centre origin (x,y,z0), axis of length `slot` along (ux,uy)."""
    r = d / 2.0
    x, y, z0 = origin
    # build along +X then rotate
    ang = math.degrees(math.atan2(uy, ux))
    solid = (cq.Workplane("XY")
             .moveTo(-slot / 2.0, 0)
             .threePointArc((0, r), (slot / 2.0, 0))
             .threePointArc((0, -r), (-slot / 2.0, 0))
             .close()
             .extrude(h)
             .rotate((0, 0, 0), (0, 0, 1), ang)
             .translate((x, y, z0)))
    return solid


def place_base(kind: str, st: dict) -> cq.Workplane:
    return place_can(make_base(kind), rail_frame(st))


# ---------------------------------------------------------------------------
# Weigh frame (per station) — print plate-down, stems up
# ---------------------------------------------------------------------------
def make_frame(st: dict, for_print: bool = False) -> cq.Workplane:
    """Bridge plate + four constant-section stems. Built in WORLD coordinates
    (or, if for_print, translated so the plate underside is on z=0 and the
    part is roughly centred, with pads pointing +Z).
    """
    m, cx, cy, tx, ty = station_origin(st)
    pads = W.pad_centers(st["proc"])
    z0 = W.Z_BRIDGE_BOT
    z1 = W.Z_BRIDGE_TOP
    zpad = W.rail_z(st["proc"])

    # plate: bounding box of M4 holes + stem feet, with margin
    xs = [cx + W.TANG_SIGN * t * tx for t in W.T_M4]
    ys = [cy + W.TANG_SIGN * t * ty for t in W.T_M4]
    for _, _, _, _, px, py, _ in pads:
        xs.append(px)
        ys.append(py)
    margin = 10.0
    xmin, xmax = min(xs) - margin, max(xs) + margin
    ymin, ymax = min(ys) - margin, max(ys) + margin
    plate = (cq.Workplane("XY")
             .moveTo(xmin, ymin)
             .lineTo(xmax, ymin).lineTo(xmax, ymax).lineTo(xmin, ymax)
             .close()
             .extrude(W.BRIDGE_T)
             .translate((0, 0, z0)))
    # round the corners slightly
    try:
        plate = plate.edges("|Z").fillet(3.0)
    except Exception:
        pass

    stems = []
    comb_pts = P.comb_pad_points()
    for lane, r, proc, mach, px, py, _ in pads:
        # Polar-mapped comb so the fingers stay on the circular lane.
        # Extrude high enough for valley stations (fingers rise with the
        # cam), then shave the top to z_pad on the body and z_lane on
        # the fingers so there is no step onto the rail teeth.
        z_span = P.PAD_ARC / 2.0 + P.COMB_FINGER + 1.0
        n = 10
        zs = []
        for i in range(n + 1):
            s = -z_span + 2 * z_span * i / n
            zs.append(z_lane(lane, (proc + math.degrees(s / r)) % 360.0))
        z_hi = max([zpad] + zs) + 0.4
        stem = (cq.Workplane("XY")
                .polyline(P.polar_polygon(comb_pts, r, mach)).close()
                .extrude(z_hi - z1)
                .translate((0, 0, z1)))
        # Shave in the local tangent YZ frame, wide enough to cover the
        # polar-mapped fingers. Body stays flat at z_pad; fingers follow
        # the cam.
        yb = P.PAD_ARC / 2.0
        ys, ztop = [], []
        for i in range(n + 1):
            s = -z_span + 2 * z_span * i / n
            ys.append(s)
            if abs(s) <= yb + 0.05:
                ztop.append(zpad)
            else:
                ztop.append(z_lane(lane, (proc + math.degrees(s / r)) % 360.0))
        loop = [(ys[i], ztop[i]) for i in range(len(ys))]
        loop += [(ys[-1], z_hi + 6.0), (ys[0], z_hi + 6.0)]
        shave = (cq.Workplane("YZ")
                 .polyline(loop).close()
                 .extrude(10.0, both=True)
                 .rotate((0, 0, 0), (0, 0, 1), mach)
                 .translate((px, py, 0)))
        stem = stem.cut(shave)
        stems.append(stem)
    body = _union([plate] + stems)

    # M4 slots at the cell holes, along the cell axis (tangent)
    s = W.TANG_SIGN
    cuts = []
    for t in W.T_M4:
        hx = cx + s * t * tx
        hy = cy + s * t * ty
        cuts.append(_stadium((hx, hy, z0 - 1), W.M4_CLR, 2 * W.SLOT,
                             s * tx, s * ty, W.BRIDGE_T + 4))
        # counterbore from the TOP of the plate (screw heads live above,
        # under the stems — wait: M4 screws come from above the plate down
        # into the cell, so heads sit in the top of the plate. The stems
        # must leave room. Counterbore from z1 down.
        cuts.append(_stadium((hx, hy, z1 - W.CB_H), W.CB_D, 2 * W.SLOT,
                             s * tx, s * ty, W.CB_H + 0.2))
    # overload-stop clearance hole, slightly toward the loaded tip from centre
    sx = cx + s * (-4.0) * tx
    sy = cy + s * (-4.0) * ty
    cuts.append(cq.Workplane("XY").center(sx, sy).circle(W.M3_CLR / 2.0)
                .extrude(W.BRIDGE_T + 2).translate((0, 0, z0 - 1)))
    body = _cut(body, cuts)

    # engraved name on the plate top, in a clear patch
    if not for_print:
        pass
    # for a label, put it on the plate, offset inward
    try:
        rx, ry = radial(m)
        lx, ly = cx - 22 * rx, cy - 22 * ry
        body = (body.faces(">Z").workplane()
                .center(0, 0))  # skip if this is fiddly
    except Exception:
        pass
    # simple recessed tag: a 0.6 mm pocket with the name, cut from plate top
    try:
        tag = (cq.Workplane("XY")
               .center(cx - 18 * radial(m)[0], cy - 18 * radial(m)[1])
               .text(st["name"].upper(), 6, -0.6, font="Arial"))
        # text as a cut is unreliable if the face isn't found; skip if it fails
        body = body.cut(tag.translate((0, 0, z1)))
    except Exception:
        pass

    if for_print:
        # shift so the plate underside is on z=0, centred in XY
        body = body.translate((-cx, -cy, -z0))
        # rotate so the stems stay +Z (already)
    return body


# ---------------------------------------------------------------------------
# HX711 clip — print flat, slides into a 2020 T-slot from the end
# ---------------------------------------------------------------------------
def make_hx711_clip() -> cq.Workplane:
    """A small tray for one HX711 board, with a T-tongue for the 2020
    side slot. Print tray-down; the tongue is a 2 mm neck + 3 mm hammer
    on the back edge, no downward overhang (tongue is in the tray plane
    plus a short vertical lip).
    """
    tray_t = 3.0
    wall = 2.0
    lip = 4.0
    # tray floor and three walls (open at the cable end)
    floor = (cq.Workplane("XY")
             .box(W.HX_L + 2 * wall, W.HX_W + 2 * wall + 4, tray_t,
                  centered=(True, True, False)))
    # walls on three sides, 4 mm tall, open at +X
    def wall_box(sx, sy, cx, cy):
        return (cq.Workplane("XY").center(cx, cy)
                .box(sx, sy, lip, centered=(True, True, False))
                .translate((0, 0, tray_t)))
    walls = _union([
        wall_box(W.HX_L + 2 * wall, wall,
                 0, -(W.HX_W / 2.0 + wall / 2.0 + 2)),
        wall_box(W.HX_L + 2 * wall, wall,
                 0, +(W.HX_W / 2.0 + wall / 2.0 + 2)),
        wall_box(wall, W.HX_W + 2 * wall + 4,
                 -(W.HX_L / 2.0 + wall / 2.0), 0),
    ])
    # T-tongue on the -Y side, in the tray plane (slides into a vertical
    # 2020's side slot, or a horizontal rail's side slot). The neck and
    # hammer are coplanar with the floor so the part prints flat.
    neck = (cq.Workplane("XY")
            .center(0, -(W.HX_W / 2.0 + wall + 2 + P.TONGUE_NECK / 2.0))
            .box(P.TONGUE_W, P.TONGUE_NECK, tray_t,
                 centered=(True, True, False)))
    hammer = (cq.Workplane("XY")
              .center(0, -(W.HX_W / 2.0 + wall + 2 + P.TONGUE_NECK
                           + P.TONGUE_HAMMER_D / 2.0))
              .box(P.TONGUE_HAMMER_W, P.TONGUE_HAMMER_D, tray_t,
                   centered=(True, True, False)))
    # M3 clearance through the floor so a zip-tie or a screw can hold the board
    body = _union([floor, walls, neck, hammer])
    body = body.cut(cq.Workplane("XY").center(0, 0).circle(1.6).extrude(tray_t + 1))
    return body


# ---------------------------------------------------------------------------
# Shims
# ---------------------------------------------------------------------------
def make_shim(t: float) -> cq.Workplane:
    body = (cq.Workplane("XY")
            .box(W.SPACER_L, W.SPACER_W, t, centered=(True, True, False)))
    # open slot so it can slip over an already-started screw
    slot = _stadium((0, 0, -0.5), W.M5_CLR, W.SPACER_L * 0.7 + 2, 1, 0, t + 2)
    # actually a slot from the centre out one side
    slit = (cq.Workplane("XY")
            .center(W.SPACER_L / 4.0, 0)
            .box(W.SPACER_L / 2.0 + 1, W.M5_CLR, t + 2, centered=(True, True, False))
            .translate((0, 0, -1)))
    holes = []
    for x in (-W.HOLE_PITCH / 2.0, W.HOLE_PITCH / 2.0):
        holes.append(cq.Workplane("XY").center(x, 0).circle(W.M5_CLR / 2.0)
                     .extrude(t + 2).translate((0, 0, -1)))
    return _cut(body, holes + [slit])
