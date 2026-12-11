"""Printed weigh-station parts and a reference load-cell solid."""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq
from cadquery import importers

import wparams as W
import params as P
from profile import z_lane
from track import _pad_window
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


def fix_world(st: dict):
    """World XY of the two fixed-end (cable end, base) M4 holes."""
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    return [(cx + s * t * tx, cy + s * t * ty) for t in W.T_FIX]


def load_world(st: dict):
    """World XY of the two loaded-end (weigh frame) M4 holes."""
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    return [(cx + s * t * tx, cy + s * t * ty) for t in W.T_LOAD]


m5_world = fix_world      # old names, kept for older scripts
m4_world = load_world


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
    # the ear's landing on the 2020 is frozen at the old fixed-pair centroid
    fx = cx + s * W.T_FIXED_LAND * tx
    fy = cy + s * W.T_FIXED_LAND * ty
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
    """Bar along +X, loaded tip at x=0, cable tip at x=75, centred in Y, z=0 at bottom."""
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
    for s in W.LOAD_S + W.FIX_S:
        tools.append(cq.Workplane("XY").center(s, 0).circle(W.CELL_HOLE_TAP / 2.0)
                     .extrude(W.CELL_H + 2).translate((0, 0, -1)))
    # cable stub at the fixed (cable) end, +X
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
        body = body.cut(cq.Workplane("XY").center(x, 0).circle(W.M4_CLR / 2.0)
                        .extrude(W.SPACER_H + 1))
    return body


def place_spacer_fixed(st: dict) -> cq.Workplane:
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    mx = cx + s * (0.5 * (W.T_FIX[0] + W.T_FIX[1])) * tx
    my = cy + s * (0.5 * (W.T_FIX[0] + W.T_FIX[1])) * ty
    ang = math.degrees(math.atan2(s * ty, s * tx))
    return (make_spacer()
            .rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((mx, my, W.Z_SHELF_TOP)))


def place_spacer_loaded(st: dict) -> cq.Workplane:
    m, cx, cy, tx, ty = station_origin(st)
    s = W.TANG_SIGN
    mx = cx  # M4 centroid is the station
    my = cy
    ang = math.degrees(math.atan2(s * ty, s * tx))
    return (make_spacer()
            .rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((mx, my, W.Z_CELL_TOP)))


def make_screw(x, y, z_seat, up: bool, length=16.0, head_d=7.6, head_h=2.2):
    """Reference M4 button-head screw (not printed): head seated at z_seat,
    shank going up (fixed end, from below) or down (loaded end, from above)."""
    sgn = 1.0 if up else -1.0
    shank = (cq.Workplane("XY").center(x, y).circle(2.0)
             .extrude(sgn * length).translate((0, 0, z_seat)))
    head = (cq.Workplane("XY").center(x, y).circle(head_d / 2.0)
            .extrude(-sgn * head_h).translate((0, 0, z_seat)))
    return shank.union(head)


def station_screws(st: dict):
    """The four M4x16 of a station: [(name, solid)]."""
    out = []
    zf = W.Z_SHELF_BOT + W.CB_H
    zl = W.Z_BRIDGE_TOP - W.CB_H
    for i, (x, y) in enumerate(fix_world(st)):
        out.append((f"screw_fixed{i}", make_screw(x, y, zf, True)))
    for i, (x, y) in enumerate(load_world(st)):
        out.append((f"screw_loaded{i}", make_screw(x, y, zl, False)))
    return out


place_spacer_m5 = place_spacer_fixed     # old names, kept for older scripts
place_spacer_m4 = place_spacer_loaded


# ---------------------------------------------------------------------------
# Base (side and corner) — print shelf-down
# ---------------------------------------------------------------------------
def _fix_can(st: dict):
    rf = rail_frame(st)
    return rf, [world_to_can(x, y) if False else world_to_can(*xy, rf)
                for xy in fix_world(st)]


def make_base(kind: str) -> cq.Workplane:
    """Canonical printable base. kind is 'side' or 'corner'.
    Shelf bottom is at z = Z_SHELF_BOT; export shifts that to the bed.
    +Y is into the 2020 (the ear face is at y=0); the arm runs to -Y.
    """
    name = "load" if kind == "side" else "ice"
    st = W.station_by_name(name)
    rf, holes = _fix_can(st)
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
    # arm from the ear to 12 mm past the farther of the fixed-end holes / anvil-y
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
    # M4 screws come up from below through the shelf and the spacer into
    # the tapped holes of the cell. Round 4.5 mm holes, round Ø8.4
    # button-head pockets open to the bed face (3 mm bridges).
    for hx, hy in holes:
        cuts.append(cq.Workplane("XY").center(hx, hy).circle(W.M4_CLR / 2.0)
                    .extrude(W.SHELF_T + 4).translate((0, 0, W.Z_SHELF_BOT - 1)))
        cuts.append(cq.Workplane("XY").center(hx, hy).circle(W.CB_D / 2.0)
                    .extrude(W.CB_H + 0.1).translate((0, 0, W.Z_SHELF_BOT - 0.1)))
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
def _lane_poly(r, mach, s0, s1, half_w, n=28):
    ss = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
    outer = [W.polar_xy(half_w, s, r, mach) for s in ss]
    inner = [W.polar_xy(-half_w, s, r, mach) for s in reversed(ss)]
    return outer + inner


def _extrude_poly(pts, z0, z1) -> cq.Workplane:
    return (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(z1 - z0)
            .translate((0, 0, z0)))


def _cam_shave(lane, r, sp, s0, s1, z_hi) -> cq.Workplane:
    """Cutter occupying z > z_lane along the pad, so the top follows the cam."""
    n = max(12, int(round((s1 - s0) / 3.0)))
    ds = (s1 - s0) / n + 1.2
    boxes = []
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        proc = (sp + math.degrees(s / r)) % 360.0
        z = z_lane(lane, proc)
        mach = P.proc_to_machine(proc)
        th = math.radians(mach)
        cx, cy = r * math.cos(th), r * math.sin(th)
        h = (z_hi + 8.0) - z
        if h <= 0.05:
            continue
        boxes.append(
            cq.Workplane("XY")
            .box(12.0, ds, h)
            .rotate((0, 0, 0), (0, 0, 1), mach)
            .translate((cx, cy, z + h / 2.0))
        )
    return _union(boxes)


def _allowed_region(sp, inset=W.PAD_TIP_GAP, z0=28.0, z1=110.0) -> cq.Workplane:
    """Union of the printed beam and pad windows, shrunk by `inset` mm.

    Intersecting a pad with this solid keeps a 1 mm isolation gap to the
    track, including at the rectangular-to-polar corners of the cut.
    """
    parts = [_pad_window(P.RG, sp, z1, z0,
                         W.BEAM_TANG - 2 * inset,
                         W.BEAM_RAD - 2 * inset)]
    for lane, r in P.LANES.items():
        lead = lane in ("IL", "OL")
        proc_pad = (sp + (P.ALPHA if lead else -P.ALPHA)) % 360.0
        parts.append(_pad_window(r, proc_pad, z1, z0,
                                 W.PAD_WIN_TANG - 2 * inset,
                                 W.PAD_WIN_RAD - 2 * inset))
    acc = cq.Workplane().newObject([parts[0]])
    for pth in parts[1:]:
        acc = acc.union(pth, clean=True)
    return acc


def _end_chamfer(r, sp, s_end, toward, lane) -> cq.Workplane:
    """0.3 mm top chamfer at a pad end, extruded across the rail width."""
    proc = (sp + math.degrees(s_end / r)) % 360.0
    z = z_lane(lane, proc)
    mach = P.proc_to_machine(proc)
    ch = W.PAD_CHAMFER
    # YZ triangle in a frame at the end, then rotate/translate.
    # toward = +1 at the +s end: chamfer faces +s.
    # Points in local (y=tangent, z): the cutter sits on the top corner.
    y0 = -toward * ch
    loop = [
        (y0, z),
        (y0 + toward * (ch + 2.0), z + 2.0),
        (y0 + toward * (ch + 2.0), z - ch - 2.0),
        (y0, z - ch),
    ]
    # Place at the end point: rotate YZ extrusion (along +X) to the radial
    # direction, then move to the pad end.
    th = math.radians(mach)
    cx, cy = r * math.cos(th), r * math.sin(th)
    return (cq.Workplane("YZ")
            .polyline(loop).close()
            .extrude(8.0, both=True)
            .rotate((0, 0, 0), (0, 0, 1), mach)
            .translate((cx, cy, 0)))



_TRACK_CACHE = {}
_QUAD_OF = {
    "pickB": "NE", "load": "NE",
    "ice": "NW", "pour": "NW",
    "stir": "SW", "pickC": "SW",
    "pickD": "SE", "pickA": "SE",
}


def _printed_track(name: str) -> cq.Workplane:
    q = _QUAD_OF[name]
    if q not in _TRACK_CACHE:
        path = Path(__file__).resolve().parents[1] / "step" / f"track_{q}.step"
        _TRACK_CACHE[q] = importers.importStep(str(path))
    return _TRACK_CACHE[q]


def _cut_printed_track(body, st):
    try:
        return body.cut(_printed_track(st["name"]), clean=True)
    except Exception as e:
        print("  warn: could not subtract printed track:", e)
        return body


def make_frame(st: dict, for_print: bool = False) -> cq.Workplane:
    """Bridge plate + four long cam-top pads that fill the printed windows.

    Each pad spans the 70 mm beam window (and the short OT extension)
    minus a 1.0 mm gap at each rail end, is 7 mm wide, and follows the
    cam so there is no step onto the rail. A 3 mm rib under each pad
    keeps the frame light for the 1 kg cell. Print plate-down, stems up.
    """
    m, cx, cy, tx, ty = station_origin(st)
    sp = st["proc"]
    z0 = W.Z_BRIDGE_BOT
    z1 = W.Z_BRIDGE_TOP

    # Pad ranges and heights
    lanes = []
    zs_all = []
    pad_pts = []
    for lane, r in P.LANES.items():
        a, b = W.pad_s_range(lane, r, sp)
        zmin = zmax = z_lane(lane, sp)
        for s in (a, (a + b) / 2.0, b):
            z = z_lane(lane, (sp + math.degrees(s / r)) % 360.0)
            zmin, zmax = min(zmin, z), max(zmax, z)
            zs_all.append(z)
        lanes.append((lane, r, a, b, zmin, zmax))
        # plate footprint: both ends and mid of each pad
        for s in (a, b, 0.0):
            pad_pts.append(W.polar_xy(0.0, s, r, m))

    z_hi = max(zs_all) + 0.6

    xs = [cx + W.TANG_SIGN * t * tx for t in W.T_LOAD]
    ys = [cy + W.TANG_SIGN * t * ty for t in W.T_LOAD]
    for px, py in pad_pts:
        xs.append(px)
        ys.append(py)
    margin = 8.0
    xmin, xmax = min(xs) - margin, max(xs) + margin
    ymin, ymax = min(ys) - margin, max(ys) + margin
    plate = (cq.Workplane("XY")
             .moveTo(xmin, ymin)
             .lineTo(xmax, ymin).lineTo(xmax, ymax).lineTo(xmin, ymax)
             .close()
             .extrude(W.BRIDGE_T)
             .translate((0, 0, z0)))
    try:
        plate = plate.edges("|Z").fillet(3.0)
    except Exception:
        pass

    allowed = _allowed_region(sp, inset=1.5)
    stems = []
    for lane, r, a, b, zmin, zmax in lanes:
        # Rib through the floor hole, slightly inset from the pad ends.
        rib_a, rib_b = a + 1.5, b - 1.5
        rib = _extrude_poly(
            _lane_poly(r, m, rib_a, rib_b, W.RIB_W / 2.0),
            z1, z_hi)
        # Pad cap: full 7 mm width, full pad length, shaved to the cam.
        cap = _extrude_poly(
            _lane_poly(r, m, a, b, W.PAD_W / 2.0),
            z1, z_hi)
        shave = _cam_shave(lane, r, sp, a - 1.0, b + 1.0, z_hi)
        cap = cap.cut(shave)
        rib = rib.cut(shave)
        # Clip to the inset printed window so the rectangular beam cut
        # and the polar pad never overlap at a corner.
        cap = cap.intersect(allowed, clean=True)
        rib = rib.intersect(allowed, clean=True)
        # Chamfer the two top ends
        cap = cap.cut(_end_chamfer(r, sp, a, toward=-1, lane=lane))
        cap = cap.cut(_end_chamfer(r, sp, b, toward=+1, lane=lane))
        stems.append(cap.union(rib, clean=True))

    body = _union([plate] + stems)

    # Two round M4 clearance holes + round button-head pockets from the top
    # (the screws go down through the plate and the spacer into the cell).
    # The overload stop is the 0.5 mm gap between the plate underside and
    # the base's anvil (unchanged). The old M3 "stop screw" hole sat 16.5 mm
    # from the anvil and did nothing; it is gone, and it would now overlap
    # the closer M4 holes.
    s = W.TANG_SIGN
    cuts = []
    for t in W.T_LOAD:
        hx = cx + s * t * tx
        hy = cy + s * t * ty
        cuts.append(cq.Workplane("XY").center(hx, hy).circle(W.M4_CLR / 2.0)
                    .extrude(W.BRIDGE_T + 4).translate((0, 0, z0 - 1)))
        cuts.append(cq.Workplane("XY").center(hx, hy).circle(W.CB_D / 2.0)
                    .extrude(W.CB_H + 0.2).translate((0, 0, z1 - W.CB_H)))
    body = _cut(body, cuts)

    try:
        tag = (cq.Workplane("XY")
               .center(cx - 18 * radial(m)[0], cy - 18 * radial(m)[1])
               .text(st["name"].upper(), 6, -0.6, font="Arial"))
        body = body.cut(tag.translate((0, 0, z1)))
    except Exception:
        pass

    # Subtract the printed track so the frame fits the actual window,
    # including any small leftover from the original boolean cut.
    body = _cut_printed_track(body, st)

    if for_print:
        body = body.translate((-cx, -cy, -z0))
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
    # actually a slot from the centre out one side
    slit = (cq.Workplane("XY")
            .center(W.SPACER_L / 4.0, 0)
            .box(W.SPACER_L / 2.0 + 1, W.M4_CLR, t + 2, centered=(True, True, False))
            .translate((0, 0, -1)))
    holes = []
    for x in (-W.HOLE_PITCH / 2.0, W.HOLE_PITCH / 2.0):
        holes.append(cq.Workplane("XY").center(x, 0).circle(W.M4_CLR / 2.0)
                     .extrude(t + 2).translate((0, 0, -1)))
    return _cut(body, holes + [slit])
