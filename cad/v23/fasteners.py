"""Support-free holes, teardrops and nut traps."""
from __future__ import annotations

import math
import cadquery as cq

from params import PRINT_CLR, SCREWS


def hex_circ_d(af: float) -> float:
    """Circumscribed-circle diameter for a hex with the given across-flats."""
    return 2.0 * (af / math.sqrt(3.0)) * 1.0  # AF / cos(30°) = AF / (√3/2) = 2AF/√3
    # R = AF / √3 ? apothem = AF/2 = R*cos(30)=R*√3/2 => R = AF/√3
    # diameter = 2R = 2 AF / √3


# fix: 2*AF/sqrt(3)
def hex_diameter(af: float) -> float:
    return 2.0 * af / math.sqrt(3.0)


def teardrop(wp: cq.Workplane, d: float, depth: float, tip_up: bool = True) -> cq.Workplane:
    """Cut a teardrop (circle + 45° tip) from the current workplane, into -normal.

    The tip points to +Y of the workplane if tip_up else -Y. Call this on a
    workplane whose +Y is the printer's +Z (so the tip is the overhang relief).
    """
    r = d / 2.0
    # Tip extends r * (sqrt(2)-1) past the circle in the tip direction,
    # so the two 45° sides are tangent to the circle.
    tip = r / math.tan(math.radians(45))  # r  (the 45° tangents meet at 1*r past centre in y)
    # Tangent from a point on the +Y axis at y = r/tan(45°) = r... wait.
    # Standard 3D-print teardrop: 45° sides tangent to the circle, meeting above.
    # The intersection of 45° lines tangent to a circle of radius r is at
    # y = r / sin(45°) = r*sqrt(2) from the centre? 
    # A 45° line tangent to the circle touches at 135° / 45°.
    # Touch points at angles 45° and 135° from +X if tip is +Y: touch at 45 and 135,
    # tangents meet at (0, r/sin(45°)) = (0, r*sqrt(2)).
    tip_y = r * math.sqrt(2.0)
    sign = 1.0 if tip_up else -1.0
    sk = (cq.Workplane(wp.plane)
          .moveTo(-r, 0)
          .threePointArc((0, -r * sign if not tip_up else 0), (0, -r))  # this is messy
          )
    # Cleaner: circle union a 45-45-90 triangle / a 2D polygon
    # Polygon: half-circle approximated by CQ circle + wedge
    pts = []
    # go around the lower 270° of the circle (if tip is +Y), then up to the tip
    # From angle 45° to 135°+360 we skip, replacing with the tip.
    # Angles from +X, CCW. Tip at +Y (90°). Skip arc 45°->135°, replace with tip.
    for a in range(135, 361, 8):
        rad = math.radians(a)
        pts.append((r * math.cos(rad), r * math.sin(rad)))
    for a in range(0, 46, 8):
        rad = math.radians(a)
        pts.append((r * math.cos(rad), r * math.sin(rad)))
    pts.append((0.0, tip_y))
    if not tip_up:
        pts = [(x, -y) for x, y in pts]
    return wp.pushPoints([(0, 0)]).polygon([p for p in pts]).cutBlind(-depth)


def teardrop_solid(d: float, length: float) -> cq.Solid:
    """A teardrop prism along +Z, length long, for cutting.

    Profile is in XY, tip toward +Y. Walls are 40° from vertical so the
    slicer overhang stays safely under 45°. Extrude 0..length along +Z.
    """
    r = d / 2.0
    wall = math.radians(40.0)
    tip_y = r / math.sin(wall)
    # Touch points at 50° and 130° from +X; walk the long arc 130° -> 50°.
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


def through_hole(wp: cq.Workplane, d: float, depth: float) -> cq.Workplane:
    return wp.hole(d, depth)


def nut_trap_solid(size: str, trap_extra: float = 0.35) -> cq.Solid:
    """Hex prism, slightly oversized, along +Z, trap depth tall."""
    s = SCREWS[size]
    af = s["af"] + trap_extra
    h = s["trap_h"]
    d = hex_diameter(af)
    return cq.Workplane("XY").polygon(6, d).extrude(h).val()


def clearance_d(size: str) -> float:
    return SCREWS[size]["clr"]
