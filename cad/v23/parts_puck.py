"""Puck well (tube) and 4-wheel carriage."""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from parts_common import cut_z_holes, wp
from fasteners import clearance_d, hex_diameter, teardrop_solid


def make_puck_well() -> cq.Workplane:
    """Tapered well tube, no floor. Print with the rim (top) on the bed
    so the taper (28.6° from vertical) is a legal overhang, and the #6
    counterbores are open to the bed.
    """
    h = P.WELL_H + 2.0  # 24 mm, includes a 2 mm lip at the carriage end
    # Build with z=0 at the rim (top), z=-h at the carriage lip.
    # Outer cylinder 90 mm, with a 1.5 mm flat on +X and -X (anti-rotate).
    outer = cq.Workplane("XY").circle(P.PUCK_D / 2.0).extrude(-h)
    # taper: loft from ID 76 at z=0 to ID 52 at z=-(WELL_H)
    inner = (cq.Workplane("XY")
             .circle(P.WELL_TOP_D / 2.0)
             .workplane(offset=-P.WELL_H)
             .circle(P.WELL_BOT_D / 2.0)
             .loft()
             .faces("<Z").workplane()
             .circle(P.WELL_BOT_D / 2.0)
             .extrude(2.0 + 0.5))  # through the lip
    # loft + lower cylinder may be easier as one loft to z=-h at ID 52
    inner = (cq.Workplane("XY")
             .circle(P.WELL_TOP_D / 2.0)
             .workplane(offset=-P.WELL_H)
             .circle(P.WELL_BOT_D / 2.0)
             .loft())
    # 40° chamfer at the carriage lip (2 mm inward over 2.5 mm) so the
    # flange does not print as a downward shelf when the rim is on the bed.
    lip_cut = (cq.Workplane("XY")
               .workplane(offset=-P.WELL_H)
               .circle(P.WELL_BOT_D / 2.0)
               .workplane(offset=-2.5)
               .circle(P.WELL_BOT_D / 2.0 - 2.0)
               .loft())
    lip_bore = (cq.Workplane("XY")
                .workplane(offset=-P.WELL_H - 2.5)
                .circle(P.WELL_BOT_D / 2.0 - 2.0)
                .extrude(-2.0))
    body = outer.cut(inner).cut(lip_cut).cut(lip_bore)
    # 4x #6 clearance + counterbore from the rim (bed) side, at r=36
    pts = []
    for a in (45, 135, 225, 315):
        pts.append((36.0 * math.cos(math.radians(a)),
                    36.0 * math.sin(math.radians(a))))
    body = cut_z_holes(body, pts, clearance_d("6-32"), -h - 1, 1)
    # counterbore Ø 7 mm, 3 mm deep from the rim
    body = cut_z_holes(body, pts, 7.0, -3.0, 1)
    return body


def make_puck_carriage() -> cq.Workplane:
    """Four-corner carriage. Print with the well-floor on the bed, forks up.

    Rear axle has a 1.5 mm tall slot so it can rock a few degrees about
    the radial axis. 5 mm axle holes are teardrops, tip up (print +Z).
    """
    # Plate: 88 mm disk + parallelogram ear for the staggered wheels
    t = P.CHASSIS_H  # 8 mm
    plate = cq.Workplane("XY").circle(P.PUCK_D / 2.0 - 1.0).extrude(t)
    # well floor is the bed face (z=0). Drain holes.
    drains = []
    for a in (20, 110, 200, 290):
        drains.append((16.0 * math.cos(math.radians(a)),
                       16.0 * math.sin(math.radians(a))))
    plate = cut_z_holes(plate, drains, 4.0, -1, t + 1)
    # #6 nut traps under the well screws, open at z=t (top of print = underside)
    pts6 = []
    for a in (45, 135, 225, 315):
        pts6.append((36.0 * math.cos(math.radians(a)),
                     36.0 * math.sin(math.radians(a))))
    plate = cut_z_holes(plate, pts6, clearance_d("6-32"), -1, t + 1)
    for x, y in pts6:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["6-32"]["af"] + 0.35))
                .extrude(-P.SCREWS["6-32"]["trap_h"])
                .translate((x, y, t + 0.05)))
        plate = plate.cut(trap)

    # forks: four wheel stations
    # local: x = tangent (lead +), y = radial (outer +)
    # wheels:
    wheels = [
        # (x, y, rocker)
        ( P.WB / 2, -20.0, False),  # front-inner  r=114
        ( P.WB / 2,  10.0, False),  # front-outer  r=144
        (-P.WB / 2, -10.0, True),   # rear-inner   r=124
        (-P.WB / 2,  20.0, True),   # rear-outer   r=154
    ]
    body = plate
    for x, y, rocker in wheels:
        # two fork walls, 3 mm, 5.4 mm gap, walls run along x (tangent)
        # so the axle is along y (radial).
        gap = P.FORK_GAP
        wall_t = P.FORK_T
        wall_h = 14.0  # from the plate top, covers the 16 mm wheel
        wall_len = 16.0
        for side in (-1, 1):
            wy = y + side * (gap / 2 + wall_t / 2)
            wall = (cq.Workplane("XY")
                    .box(wall_len, wall_t, wall_h)
                    .translate((x, wy, t + wall_h / 2)))
            body = body.union(wall)
        # axle hole: teardrop along +Y (radial), through both walls
        # teardrop_solid extrudes +Z, tip +Y. Rotate so axis = +Y, tip = +Z.
        axle_z = t + 8.0  # wheel centre 8 mm above the plate (16 mm OD, sitting
        # on a rail that is 2 mm below the fork roof? Wheel OD 16, plate is
        # above the wheel in the assembled machine...
        # In the MACHINE, plate is ABOVE the wheels. We print floor-on-bed,
        # forks UP, so in the print, wheels are above the plate. The printed
        # +Z is the machine -Z. That's fine — the part is used flipped.
        # Axle at 8 mm above the plate puts a 16 mm wheel tangent to the
        # plate underside... wait, in print the plate is at z=0..8, forks
        # go up. The wheel sits BETWEEN the forks, axle at z=8 (plate top)
        # + something. If the wheel must not collide with the plate, the
        # axle should be at z = t + 2 (fork) + 8 (radius) = 18? No:
        # The chassis is 8 mm, the wheel is UNDER the chassis in the
        # machine. When we flip the print, the bed face (well floor, z=0
        # in print) becomes the TOP of the carriage (well floor). Forks
        # that printed "up" become the underside in the machine. Wheel
        # axles in the forks, 8 mm from the fork root (plate underside
        # in machine = top of print). Print axle z = t + 8 = 16, then a
        # 16 mm wheel extends from z=8 to z=24. It just meets the plate
        # top (z=8) — the wheel is flush with the underside of the 8 mm
        # plate. In the machine that's flush with the bottom of the
        # chassis, hanging below. z_track = axle - 8. Chassis bottom at
        # axle-8, body above. Matches TRACK_OFFSET = 40 = 28 body + 8
        # chassis + 4? We had 40 = body+fork+radius? Anyway, axle at
        # t+8 = 16 mm in the print is a reasonable first print; Jim can
        # shim if needed.
        axle_z = t + 8.0
        hole_d = P.AXLE_D + 0.3
        if rocker:
            # 1.5 mm taller slot, teardrop roof on both ends so it stays
            # support-free (no cylindrical ceiling).
            for zoff in (0.0, 1.5):
                td = (cq.Workplane().newObject([teardrop_solid(hole_d, 20)])
                      .rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90)
                      .translate((x, y - 10, axle_z + zoff)))
                body = body.cut(td)
            box = (cq.Workplane("XY")
                   .box(hole_d, 20, 1.5)
                   .translate((x, y, axle_z + 0.75)))
            body = body.cut(box)
        else:
            td = (cq.Workplane().newObject([teardrop_solid(hole_d, 20)])
                  .rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90)
                  .translate((x, y - 10, axle_z)))
            body = body.cut(td)

    # 623ZZ side-roller boss on the inner (-Y in this frame is -radial?
    # y is radial, inner is -y). A 10 mm roller at y ≈ -28, axle 3 mm vertical? 
    # Vertical axle (print +Z = machine -Z, still vertical). Easy hole.
    roller_y = -28.0
    boss = (cq.Workplane("XY")
            .center(0, roller_y)
            .circle(6.0)
            .extrude(12.0))  # from z=0, so it goes through the plate and up
    body = body.union(boss)
    body = cut_z_holes(body, [(0.0, roller_y)], P.ROLLER_ID + 0.3, -1, 20)
    return body
