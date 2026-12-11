"""Four base quadrants, splice plates and alignment dowels.

The 500 x 490 mm floor is split on the X and Y axes into four
250 x 245 mm quadrants that sit on (and bolt to) a 2020 rectangle.
Joint alignment is by underside splice plates and vertical dowels.
"""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from parts_common import wp, cut_z_holes
from fasteners import clearance_d, nut_trap_solid, hex_diameter


# Quadrant extents (world, inclusive at the inner edges with a 0.3 mm kerf)
KERF = 0.3
QUAD_SPEC = {
    # name: (x0, x1, y0, y1)  — after kerf
    "NE": (KERF / 2,  250.0,  KERF / 2,  245.0),  # back-right  (+X +Y)
    "NW": (-250.0, -KERF / 2,  KERF / 2,  245.0),
    "SW": (-250.0, -KERF / 2, -245.0, -KERF / 2),  # front-left, also holds the motor
    "SE": (KERF / 2,  250.0, -245.0, -KERF / 2),
}


def _ribs(x0, x1, y0, y1, z_bot, z_top, pitch=40.0, t=4.0) -> cq.Workplane:
    """Underside rib grid, plus a ring under the cam annulus."""
    ribs = None
    xs = []
    x = math.ceil(x0 / pitch) * pitch
    while x < x1 - 2:
        if abs(x) > 2:  # leave a gap on the split line
            xs.append(x)
        x += pitch
    ys = []
    y = math.ceil(y0 / pitch) * pitch
    while y < y1 - 2:
        if abs(y) > 2:
            ys.append(y)
        y += pitch
    h = z_top - z_bot
    for x in xs:
        # clip to this quadrant
        bar = (cq.Workplane("XY")
               .moveTo(x - t / 2, y0 + 2)
               .box(t, (y1 - y0) - 4, h, centered=(False, False, False))
               .translate((0, 0, z_bot)))
        ribs = bar if ribs is None else ribs.union(bar)
    for y in ys:
        bar = (cq.Workplane("XY")
               .moveTo(x0 + 2, y - t / 2)
               .box((x1 - x0) - 4, t, h, centered=(False, False, False))
               .translate((0, 0, z_bot)))
        ribs = bar if ribs is None else ribs.union(bar)
    # annular rib under the track (r 100-168), 4 mm wide at r=108 and r=160
    # only the portion inside this quadrant: make full rings and intersect
    for r, w in ((110, 5), (160, 5)):
        ring = (cq.Workplane("XY")
                .circle(r + w / 2).extrude(h)
                .cut(cq.Workplane("XY").circle(r - w / 2).extrude(h))
                .translate((0, 0, z_bot)))
        ribs = ring if ribs is None else ribs.union(ring)
    # clip ribs to the quadrant rectangle
    clip = (cq.Workplane("XY")
            .moveTo(x0, y0)
            .box(x1 - x0, y1 - y0, h + 2, centered=(False, False, False))
            .translate((0, 0, z_bot - 1)))
    return ribs.intersect(clip)


def make_base_quadrant(name: str) -> cq.Workplane:
    x0, x1, y0, y1 = QUAD_SPEC[name]
    z0, z1 = P.Z_BASE_BOT, P.Z_BASE_TOP
    plate = (cq.Workplane("XY")
             .moveTo(x0, y0)
             .box(x1 - x0, y1 - y0, P.BASE_T, centered=(False, False, False))
             .translate((0, 0, z0)))
    # center opening for cables, r=24; riser sits on the plate (no big hole)
    if min(abs(x0), abs(x1)) < 24 and min(abs(y0), abs(y1)) < 24:
        plate = plate.cut(cq.Workplane("XY").circle(24).extrude(P.BASE_T + 2)
                          .translate((0, 0, z0 - 1)))

    ribs = _ribs(x0, x1, y0, y1, z0 - 4.0, z0)  # 4 mm ribs below the plate
    # ribs go BELOW the plate (more negative Z). Print orientation: we'll
    # flip so the smooth top is on the bed and the ribs point up in the print.
    body = plate.union(ribs)

    # --- holes ---
    holes_m5 = []   # 2020 T-nuts around the outer edges
    holes_10 = []   # splice #10
    holes_8 = []    # track-sector #8, must match track
    dowel = []      # Ø 8.3 x 5.5 deep, opened from the underside
    riser_m5 = []   # lazy-susan riser, M5, 128 mm hole square

    # perimeter M5, 15 mm in from the frame edge, every 60 mm
    def on_outer(x, y):
        return (abs(x) > 230 or abs(y) > 225)
    # along outer X edges (x = ±250)
    if x1 > 240:
        for y in range(int(y0) + 25, int(y1) - 15, 60):
            holes_m5.append((240.0, float(y)))
    if x0 < -240:
        for y in range(int(y0) + 25, int(y1) - 15, 60):
            holes_m5.append((-240.0, float(y)))
    if y1 > 235:
        for x in range(int(x0) + 25, int(x1) - 15, 60):
            holes_m5.append((float(x), 235.0))
    if y0 < -235:
        for x in range(int(x0) + 25, int(x1) - 15, 60):
            holes_m5.append((float(x), -235.0))

    # splice #10: two holes on each inner edge, 40 mm and 120 mm from the centre
    def maybe(x, y):
        if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
            holes_10.append((x, y))

    if name in ("NE", "SE"):  # along +X axis joint (y ~ 0)
        maybe(80.0, 10.0 if name == "NE" else -10.0)
        maybe(160.0, 10.0 if name == "NE" else -10.0)
    if name in ("NW", "SW"):
        maybe(-80.0, 10.0 if name == "NW" else -10.0)
        maybe(-160.0, 10.0 if name == "NW" else -10.0)
    if name in ("NE", "NW"):  # along +Y axis joint (x ~ 0)
        maybe(10.0 if name == "NE" else -10.0, 80.0)
        maybe(10.0 if name == "NE" else -10.0, 160.0)
    if name in ("SE", "SW"):
        maybe(10.0 if name == "SE" else -10.0, -80.0)
        maybe(10.0 if name == "SE" else -10.0, -160.0)

    # dowel holes (underside, next to the splice screws)
    def maybe_d(x, y):
        if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
            dowel.append((x, y))
    if name in ("NE", "SE"):
        y = 10.0 if name == "NE" else -10.0
        maybe_d(100.0, y); maybe_d(140.0, y)
    if name in ("NW", "SW"):
        y = 10.0 if name == "NW" else -10.0
        maybe_d(-100.0, y); maybe_d(-140.0, y)
    if name in ("NE", "NW"):
        x = 10.0 if name == "NE" else -10.0
        maybe_d(x, 100.0); maybe_d(x, 140.0)
    if name in ("SE", "SW"):
        x = 10.0 if name == "SE" else -10.0
        maybe_d(x, -100.0); maybe_d(x, -140.0)

    # track #8 holes — same coordinates as the track sectors
    for i, st in enumerate(P.STATIONS):
        p0, p1 = P.sector_proc_range(i)
        for end, sign in ((p0, +1), (p1, -1)):
            proc_h = (end + sign * 7.0) % 360.0
            m = P.proc_to_machine(proc_h)
            for r in (107.0, 162.0):
                x = r * math.cos(math.radians(m))
                y = r * math.sin(math.radians(m))
                if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
                    holes_8.append((x, y))

    # riser M5, 128 mm hole square (bottom of lazy susan)
    half = P.LS_HOLE_BOT / 2.0
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        x, y = sx * half, sy * half
        if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
            riser_m5.append((x, y))

    body = cut_z_holes(body, holes_m5, clearance_d("M5"), z0 - 6, z1 + 1)
    body = cut_z_holes(body, holes_10, clearance_d("10-24"), z0 - 6, z1 + 1)
    body = cut_z_holes(body, holes_8, clearance_d("8-32"), z0 - 6, z1 + 1)
    body = cut_z_holes(body, riser_m5, clearance_d("M5"), z0 - 6, z1 + 1)
    # dowel pockets 5.5 mm deep from the underside (z0)
    body = cut_z_holes(body, dowel, 8.3, z0 - 0.1, z0 + 5.5)

    # load-cell pocket + fixed-end M4 holes, one or two per quadrant
    for i, st in enumerate(P.STATIONS):
        m = P.proc_to_machine(st["proc"])
        # cell sits radially, centre at r=190, under the base top
        r_c = 190.0
        cx = r_c * math.cos(math.radians(m))
        cy = r_c * math.sin(math.radians(m))
        if not (x0 - 5 <= cx <= x1 + 5 and y0 - 5 <= cy <= y1 + 5):
            continue
        # pocket 84 x 16, 13 mm deep from the top, plus a 4 mm underside boss
        pocket = (cq.Workplane("XY")
                  .box(16.0, 84.0, 14.0)
                  .rotate((0, 0, 0), (0, 0, 1), m)
                  .translate((cx, cy, z1 - 7.0)))
        body = body.cut(pocket)
        # two M4 at the outer end of the cell (fixed end)
        # cell extends r=190±40; fixed end is the outer end
        for inset in (P.LC_HOLE_INSET, P.LC_HOLE_INSET + P.LC_HOLE_SP):
            rr = r_c + 40.0 - inset
            hx = rr * math.cos(math.radians(m))
            hy = rr * math.sin(math.radians(m))
            body = cut_z_holes(body, [(hx, hy)], clearance_d("M4"), z0 - 6, z1 + 1)

    # motor-mount #8 holes, only in SW (motor at -120°, cd 130.8)
    if name == "SW":
        mx = P.MOTOR_CD * math.cos(math.radians(P.MOTOR_ANG))
        my = P.MOTOR_CD * math.sin(math.radians(P.MOTOR_ANG))
        # a 4-hole 30 mm square around the motor centre, plus slot room
        pts = []
        for dx, dy in ((-20, -20), (20, -20), (-20, 20), (20, 20)):
            # rotate into the radial frame of the motor
            th = math.radians(P.MOTOR_ANG)
            pts.append((mx + dx * math.cos(th) - dy * math.sin(th),
                        my + dx * math.sin(th) + dy * math.cos(th)))
        body = cut_z_holes(body, pts, clearance_d("8-32"), z0 - 6, z1 + 1)

    # #10 nut traps on the underside (open at z0, 3.8 mm up) at each splice hole
    # A hex pocket at z0, so the nut is inserted from under the machine.
    for x, y in holes_10:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["10-24"]["af"] + 0.35))
                .extrude(P.SCREWS["10-24"]["trap_h"] + 0.2)
                .translate((x, y, z0 - 0.05)))
        body = body.cut(trap)
    for x, y in holes_8:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["8-32"]["af"] + 0.35))
                .extrude(P.SCREWS["8-32"]["trap_h"] + 0.2)
                .translate((x, y, z0 - 0.05)))
        body = body.cut(trap)
    return body


def make_splice_plate() -> cq.Workplane:
    """Underside splice, 110 x 36 x 5 mm, four #10 holes, two dowel holes."""
    L, W, T = 110.0, 36.0, 5.0
    plate = cq.Workplane("XY").box(L, W, T)
    pts = [(-40, 10), (40, 10), (-40, -10), (40, -10)]
    plate = cut_z_holes(plate, pts, clearance_d("10-24"), -T, T)
    plate = cut_z_holes(plate, [(-20, 10), (20, 10), (-20, -10), (20, -10)], 8.3, -T, T)
    return plate


def make_dowel() -> cq.Workplane:
    """Ø 8 x 10 mm alignment dowel. Prints on its end (10 mm tall)."""
    # slight taper 0.15 mm so it starts easy
    return (cq.Workplane("XY")
            .circle(4.0)
            .workplane(offset=10)
            .circle(3.85)
            .loft())


def all_base_parts() -> dict[str, cq.Workplane]:
    out = {f"base_quadrant_{n}": make_base_quadrant(n) for n in QUAD_SPEC}
    out["splice_plate"] = make_splice_plate()
    out["dowel_8x10"] = make_dowel()
    return out
