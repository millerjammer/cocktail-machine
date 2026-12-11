"""Rotating deck sectors — eight identical 45° pieces, one sleeve each."""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from parts_common import annular_sector, cut_z_holes, wp
from fasteners import clearance_d, hex_diameter


def make_deck_sector() -> cq.Workplane:
    """One 45° sector, centred on +Y (machine 90° / process 0).

    Print with the top face on the bed: nut traps open to the bed,
    the sleeve skirt prints upward, splice bosses print upward.
    Rotate at install to the station.
    """
    # Build centred on +X so the sector runs machine 67.5 .. 112.5
    m0, m1 = 67.5, 112.5
    z0, z1 = -P.DECK_T, 0.0  # -10 .. 0
    body = annular_sector(P.DECK_RI, P.DECK_RO, m0, m1, z0, z1)

    # sleeve at Rg, machine 90° = (+RG, 0). Build the skirt as a solid
    # boss first (overlaps the plate), then punch the bore through both
    # so the union cannot leave a detached tube.
    cx, cy = 0.0, P.RG  # machine 90° = +Y
    r0 = P.SLEEVE_ID / 2.0
    ch = P.SLEEVE_CHAMFER
    skirt_h = P.SLEEVE_SKIRT
    skirt = (cq.Workplane("XY")
             .center(cx, cy)
             .circle(r0 + 3.0)
             .extrude(-(skirt_h + 1.0))
             .translate((0, 0, z0 + 1.0)))
    body = body.union(skirt)
    bore = (cq.Workplane("XY")
            .center(cx, cy)
            .circle(r0)
            .extrude(50)
            .translate((0, 0, -30)))
    body = body.cut(bore)
    cutter = (cq.Workplane("XY")
              .circle(r0 + ch)
              .workplane(offset=-ch)
              .circle(r0)
              .loft()
              .translate((cx, cy, 0.02)))
    body = body.cut(cutter)

    # two anti-rotate flats on the sleeve ID, 4 mm wide, radial (along +X)
    # skipped as a cut into the ID — two thin boxes
    for sign in (-1, 1):
        flat = (cq.Workplane("XY")
                .box(8.0, 4.0, P.DECK_T + skirt_h + 2)
                .translate((cx + sign * (r0 - 0.8), cy, z0 - skirt_h / 2)))
        # actually a box at the inner/outer (+X) sides
        pass  # keep the bore circular for a first print; flats can be filed
    # LED window, r=176, on +X
    body = cut_z_holes(body, [(0.0, 176.0)], 8.0, z0 - 1, z1 + 1)

    # hub #8 holes, two per sector at r=84, ±10° from the centre
    hub_pts = []
    for da in (-10.0, 10.0):
        m = 90.0 + da
        hub_pts.append((84.0 * math.cos(math.radians(m)),
                        84.0 * math.sin(math.radians(m))))
    body = cut_z_holes(body, hub_pts, clearance_d("8-32"), z0 - 1, z1 + 1)
    # nut traps open at the TOP (z=0, the bed when printed top-down)
    for x, y in hub_pts:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["8-32"]["af"] + 0.35))
                .extrude(-P.SCREWS["8-32"]["trap_h"])
                .translate((x, y, 0.02)))
        body = body.cut(trap)

    # splice #8 holes, two per radial edge, at r=120 and r=175, 5° in from the joint
    splice_pts = []
    for edge in (67.5, 112.5):
        sign = 1 if edge < 90 else -1
        m = edge + sign * 5.0
        for r in (120.0, 175.0):
            splice_pts.append((r * math.cos(math.radians(m)),
                               r * math.sin(math.radians(m))))
    body = cut_z_holes(body, splice_pts, clearance_d("8-32"), z0 - 1, z1 + 1)
    for x, y in splice_pts:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["8-32"]["af"] + 0.35))
                .extrude(-P.SCREWS["8-32"]["trap_h"])
                .translate((x, y, 0.02)))
        body = body.cut(trap)
    return body


def make_deck_splice() -> cq.Workplane:
    """Underside radial splice, 70 x 22 x 4 mm, two #8 holes."""
    plate = cq.Workplane("XY").box(70.0, 22.0, 4.0)
    plate = cut_z_holes(plate, [(-22, 0), (22, 0)], clearance_d("8-32"), -4, 4)
    return plate
