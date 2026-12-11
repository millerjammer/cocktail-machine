"""Shared solid helpers."""
from __future__ import annotations

import math
import cadquery as cq

from params import proc_to_machine


def annular_sector(r_in: float, r_out: float, a0_deg: float, a1_deg: float,
                   z0: float, z1: float, extra: float = 0.0) -> cq.Workplane:
    """Solid annular sector. Angles are machine degrees, CCW from +X.
    z0 < z1. `extra` widens the angle at both ends (for overlaps).
    Built at 0..span then rotated so the start is at a0.
    """
    a0 = a0_deg + 360.0 if a0_deg < 0 else a0_deg
    span = (a1_deg - a0_deg) % 360.0
    if span == 0:
        span = 360.0
    span += 2.0 * extra
    start = a0_deg - extra
    h = z1 - z0
    a = math.radians(span)
    c, s = math.cos(a), math.sin(a)
    # radiusArc: positive radius = CCW short arc. span is 45, so short.
    pie = (cq.Workplane("XY")
           .moveTo(0, 0)
           .lineTo(r_out, 0)
           .radiusArc((r_out * c, r_out * s), r_out)
           .lineTo(0, 0)
           .close()
           .extrude(h)
           .cut(cq.Workplane("XY").circle(r_in).extrude(h)))
    return pie.rotate((0, 0, 0), (0, 0, 1), start).translate((0, 0, z0))


def xy_at(r: float, machine_deg: float) -> tuple[float, float]:
    th = math.radians(machine_deg)
    return r * math.cos(th), r * math.sin(th)


def rail_loft(radius: float, proc_angles: list[float], z_fn, rail_w: float,
              rail_down: float, ruled: bool = True, z_floor=None) -> cq.Solid:
    """Loft a rectangular rail. z_fn(proc) is the rail-top height.
    If z_floor is set, the rail rises from that Z (support-free rib).
    Otherwise the rectangle hangs downward by rail_down.
    """
    wires = []
    for p in proc_angles:
        th = math.radians(proc_to_machine(p))
        ztop = z_fn(p)
        zbot = z_floor if z_floor is not None else ztop - rail_down
        cx, cy = radius * math.cos(th), radius * math.sin(th)
        ux, uy = math.cos(th), math.sin(th)
        hw = rail_w / 2.0
        corners = [
            cq.Vector(cx + ux * hw, cy + uy * hw, zbot),
            cq.Vector(cx - ux * hw, cy - uy * hw, zbot),
            cq.Vector(cx - ux * hw, cy - uy * hw, ztop),
            cq.Vector(cx + ux * hw, cy + uy * hw, ztop),
        ]
        wires.append(cq.Wire.makePolygon(corners, close=True))
    return cq.Solid.makeLoft(wires, ruled=ruled)


def bbox_xyz(shape) -> tuple[float, float, float]:
    solid = shape.val() if hasattr(shape, "val") else shape
    bb = solid.BoundingBox()
    return (bb.xmax - bb.xmin, bb.ymax - bb.ymin, bb.zmax - bb.zmin)


def shift_to_bed(shape, bed_is_min_z: bool = True) -> cq.Workplane:
    """Translate so the lowest Z is 0 (print bed)."""
    solid = shape.val() if hasattr(shape, "val") else shape
    bb = solid.BoundingBox()
    wp = shape if isinstance(shape, cq.Workplane) else cq.Workplane().newObject([solid])
    return wp.translate((0, 0, -bb.zmin))


def wp(solid) -> cq.Workplane:
    if isinstance(solid, cq.Workplane):
        return solid
    return cq.Workplane("XY").newObject([solid])


def cut_z_holes(body, points, d: float, z0: float, z1: float) -> cq.Workplane:
    """Cut vertical cylinders (world XY) from z0 to z1 through body."""
    h = abs(z1 - z0)
    z = min(z0, z1)
    body = wp(body)
    for x, y in points:
        tool = (cq.Workplane("XY")
                .center(x, y)
                .circle(d / 2.0)
                .extrude(h)
                .translate((0, 0, z)))
        body = body.cut(tool)
    return body


def cut_solid(body, tool) -> cq.Workplane:
    return wp(body).cut(wp(tool))
