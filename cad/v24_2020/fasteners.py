"""Hole helpers: clearance, thread-forming, and (legacy) teardrops."""
from __future__ import annotations

import math
import cadquery as cq

from params import SCREWS


def hex_diameter(af: float) -> float:
    return 2.0 * af / math.sqrt(3.0)


def teardrop_solid(d: float, length: float) -> cq.Solid:
    """Teardrop prism along +Z, tip toward +Y, walls 40° from vertical."""
    r = d / 2.0
    wall = math.radians(40.0)
    tip_y = r / math.sin(wall)
    pts = []
    a = 130.0
    while a <= 360.0 + 50.0 + 1e-9:
        ang = a if a < 360.0 else a - 360.0
        rad = math.radians(ang)
        pts.append((r * math.cos(rad), r * math.sin(rad)))
        a += 5.0
    pts.append((0.0, tip_y))
    return (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(length)
            .val())


def clearance_d(size: str) -> float:
    return SCREWS[size]["clr"]


def thread_d(size: str) -> float:
    """Undersized hole that an M-series machine screw cuts its own thread in."""
    return SCREWS[size]["thread"]


def thread_min_depth(size: str) -> float:
    """Minimum engagement, 1.5× the nominal screw diameter."""
    return {"M3": 4.5, "M4": 6.0, "M5": 7.5}[size]


def horiz_teardrop(d: float, length: float, origin, axis_yaw_deg: float) -> cq.Workplane:
    """Horizontal teardrop along a yawed +X, tip in +Z, starting at origin.

    origin is the start of the extrusion (the 'back' end). axis_yaw_deg is
    the XY heading of the hole axis, in degrees from +X, CCW.
    """
    # Local teardrop along +Z, tip +Y. Rx +90: tip +Z, extrusion along -Y.
    # Then Rz by (axis_yaw + 90) to send the axis to the heading, and
    # translate so the solid covers origin .. origin+length*heading.
    # Simpler: build along +X, tip +Z, then rotate about Z.
    # teardrop along +Z, tip +Y; Ry +90: (x,y,z)->(z,y,-x): extrusion +Z -> +X,
    # tip +Y stays +Y. Then Rx -90 to send tip +Y -> +Z:
    # Better documented path used in v23 after the tip-direction fix:
    # rot 180 about Z, then -90 about X: tip +Z, extrusion +Y from 0 to length.
    # Then rotate about Z by (axis_yaw - 90) so extrusion goes along heading,
    # and translate to origin.
    body = (cq.Workplane()
            .newObject([teardrop_solid(d, length)])
            .rotate((0, 0, 0), (0, 0, 1), 180)
            .rotate((0, 0, 0), (1, 0, 0), -90)
            .rotate((0, 0, 0), (0, 0, 1), axis_yaw_deg - 90.0)
            .translate(origin))
    return body
