"""Hub, lazy-susan riser, GT2 ring blank, and NEMA17 motor mount."""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from parts_common import cut_z_holes, wp
from fasteners import clearance_d, hex_diameter, teardrop_solid


def make_hub() -> cq.Workplane:
    """Rotating hub: bolts to the lazy-susan top (105 mm hole square, M5)
    and to the eight deck sectors (#8 at r=84). A 2 mm register rings
    the deck inner bore. Optional GT2 ring bolts to the underside."""
    z0, z1 = P.Z_HUB_BOT, P.Z_HUB_TOP  # -20 .. -10
    body = (cq.Workplane("XY")
            .circle(P.HUB_RO)
            .circle(P.HUB_RI)
            .extrude(P.HUB_T)
            .translate((0, 0, z0)))
    # 2 mm register into the deck, r = DECK_RI - 0.2
    reg_h = 2.0
    reg = (cq.Workplane("XY")
           .circle(P.DECK_RI - 0.25)
           .circle(P.HUB_RI)
           .extrude(reg_h)
           .translate((0, 0, z1)))
    body = body.union(reg)

    # lazy-susan top holes, 105 mm square, M5
    half = P.LS_HOLE_TOP / 2.0
    ls = [(sx * half, sy * half) for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
    body = cut_z_holes(body, ls, clearance_d("M5"), z0 - 1, z1 + reg_h + 1)

    # deck #8 holes at r=84, at every ±10° around each station (matches deck)
    deck_pts = []
    for i in range(8):
        m = P.proc_to_machine(P.STATIONS[i]["proc"])
        for da in (-10.0, 10.0):
            a = m + da
            deck_pts.append((84.0 * math.cos(math.radians(a)),
                             84.0 * math.sin(math.radians(a))))
    body = cut_z_holes(body, deck_pts, clearance_d("8-32"), z0 - 1, z1 + 1)
    # nut traps open on the hub underside (z0) so a screw can come from the deck top
    for x, y in deck_pts:
        trap = (cq.Workplane("XY")
                .polygon(6, hex_diameter(P.SCREWS["8-32"]["af"] + 0.35))
                .extrude(P.SCREWS["8-32"]["trap_h"])
                .translate((x, y, z0 - 0.05)))
        body = body.cut(trap)

    # GT2 ring #6 holes, 6 on a 70 mm circle
    ring_pts = []
    for k in range(6):
        a = math.radians(k * 60.0)
        ring_pts.append((70.0 * math.cos(a), 70.0 * math.sin(a)))
    body = cut_z_holes(body, ring_pts, clearance_d("6-32"), z0 - 1, z1 + 1)
    return body


def make_riser() -> cq.Workplane:
    """Fixed riser between the base and the lazy-susan bottom. 31 mm tall."""
    ro, ri, h = 80.0, 28.0, P.RISER_H
    z0 = P.Z_RISER_BOT
    body = (cq.Workplane("XY")
            .circle(ro).circle(ri)
            .extrude(h)
            .translate((0, 0, z0)))
    # 4 ribs on the underside-equivalent: actually vertical walls from a
    # 6 mm floor up, to print with the floor on the bed (riser bottom on bed).
    # The solid is already a solid tube; to save filament, cut 4 lightening
    # pockets from the top, leaving a 6 mm floor and 8 mm wall.
    # Skip lightening to keep the first print stiff and support-free.
    half = P.LS_HOLE_BOT / 2.0
    ls = [(sx * half, sy * half) for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
    body = cut_z_holes(body, ls, clearance_d("M5"), z0 - 1, z0 + h + 1)
    # base # matching holes are the same 128 mm square — already on the base
    return body


def make_gt2_ring() -> cq.Workplane:
    """270-tooth GT2 ring, 6 mm belt. Teeth are a trapezoidal approximation.

    Print flat (ring on the bed). Verify pitch against your 20T pulley
    and 600 mm belt before relying on it for positioning.
    """
    teeth = P.GT2_TEETH
    rp = P.GT2_RING_RP          # 85.94 pitch radius
    # tooth tip is slightly inside the pitch radius for an internal-? 
    # This is an EXTERNAL ring: teeth point outward, belt wraps the outside.
    # v2.2 used a ring with teeth on the OUTSIDE (gt2_ring_ro = rp - pld, wait)
    # In params.scad: gt2_ring_ro = rp - 0.254 — that's SMALLER than pitch,
    # which would be teeth pointing IN? Or the 'ro' is the trough?
    # "gt2_ring_ro = gt2_ring_rp - gt2_pld  // 85.69 tooth tip radius"
    # Tip radius < pitch radius means teeth point INWARD (internal gear /
    # belt on the inside of a large ring). That's a ring the belt runs
    # INSIDE, around a 20T pinion on the motor — a belt reduced from a
    # large internal ring? Or more typically a large pulley with external
    # teeth would have tip radius > pitch radius.
    # Re-read v2.2: "printed 270-tooth GT2 ring on the hub", motor 20T,
    # 600 mm closed loop, cd 130.8.
    # For two EXTERNAL pulleys, cd = (L - pi*(D+d)/2)/2 ... the formula in
    # params.scad is the standard two-external-pulley belt length.
    # So teeth point OUT. Then tip radius should be rp + something.
    # The comment 'tooth tip radius' at rp-0.254 is a bit confused (pld is
    # 'pitch line offset, belt pitch line -> pulley tip'). For a pulley,
    # the outer tip is slightly less than the pitch line? GT2 pulley OD is
    # actually PD - 0.254*2? Standard GT2 20T pulley OD is 11.5, PD is 12.73,
    # so tip is INSIDE the pitch circle (the belt teeth fill the gap). Yes:
    # pulley tip radius = PD/2 - 0.254. I'll follow that.
    tip_r = rp - 0.254
    root_r = tip_r - 0.75       # GT2 tooth depth ~0.75
    inner_r = 62.0
    h = 8.0                     # 6 mm belt + 1 mm flanges
    # body
    body = (cq.Workplane("XY")
            .circle(root_r)
            .circle(inner_r)
            .extrude(h))
    # 270 trapezoid teeth — unioning 270 solids is slow; build a 2D profile
    # by a polygon around the circle.
    # For a first-print ring I'll put a smooth cylindrical running face at
    # tip_r and mark this as a BLANK to be cut, OR generate teeth in 2D.
    # 2D profile: for each tooth, add a GT2-ish trapezoid.
    # To keep runtime down, use a 2D wire of all teeth.
    pts = []
    n = teeth
    for i in range(n):
        a = 2 * math.pi * i / n
        a0 = a - math.pi / n
        da = math.pi / n * 0.35
        pts.append((root_r * math.cos(a0), root_r * math.sin(a0)))
        pts.append((tip_r * math.cos(a - da), tip_r * math.sin(a - da)))
        pts.append((tip_r * math.cos(a + da), tip_r * math.sin(a + da)))
    # close is implied; last root meets first a0
    # drop any zero-length segments
    cleaned = [pts[0]]
    for q in pts[1:]:
        if (q[0] - cleaned[-1][0]) ** 2 + (q[1] - cleaned[-1][1]) ** 2 > 1e-8:
            cleaned.append(q)
    toothed = (cq.Workplane("XY")
               .polyline(cleaned).close()
               .circle(inner_r)
               .extrude(h))
    pts6 = [(70.0 * math.cos(math.radians(k * 60)),
             70.0 * math.sin(math.radians(k * 60))) for k in range(6)]
    toothed = cut_z_holes(toothed, pts6, clearance_d("6-32"), -1, h + 1)
    return toothed


def make_motor_mount() -> cq.Workplane:
    """NEMA17 bracket. Prints with the base plate on the bed, motor face vertical.

    The motor face is a vertical wall with teardrop M3 holes and a teardrop
    boss bore. #8 slots in the floor for belt tension, matching the SW
    quadrant.
    """
    # Floor 70 x 70 x 6, wall 70 x 6 x 50
    floor = cq.Workplane("XY").box(70, 70, 6).translate((0, 0, 3))
    wall = (cq.Workplane("XY")
            .box(70, 6, 48)
            .translate((0, -32, 6 + 24)))
    body = floor.union(wall)
    # slot / holes in the floor, 4 x #8, 8 mm slots along +X (tension direction
    # will be rotated at install). Use 4.3 x 12 mm slots (stadium).
    for x, y in ((-20, -20), (20, -20), (-20, 20), (20, 20)):
        slot = (cq.Workplane("XY")
                .center(x, y)
                .slot2D(12, clearance_d("8-32"), 0)
                .extrude(20)
                .translate((0, 0, -5)))
        body = body.cut(slot)
    # motor bore + 4 M3, on the wall (plane y = -32, facing -Y)
    # wall spans y=-35 to -29, z=6 to 54. Motor centre at z=6+21=27, x=0
    cz = 28.0
    bore = (cq.Workplane("XZ")
            .workplane(offset=-40)
            .center(0, cz)
            .circle(P.NEMA_BORE / 2.0)
            .extrude(20))
    # The workplane setup is fiddly; use a cylinder along Y
    bore = (cq.Workplane("XZ")
            .circle(P.NEMA_BORE / 2.0)
            .extrude(20)
            .translate((0, -40, cz)))
    body = body.cut(bore)
    # 4 M3 teardrop, 31 mm square, extruded along Y
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        hx = sx * P.NEMA_BOLT / 2.0
        hz = cz + sz * P.NEMA_BOLT / 2.0
        td = teardrop_solid(3.4, 20)
        # teardrop is along Z, tip +Y in its local frame. Rotate to along +Y,
        # tip along +Z (printer Z when the wall is vertical? At install the
        # whole mount is printed with floor on the bed, so the wall is
        # vertical and the hole axis is horizontal along Y. Tip should be
        # +Z (world).
        td = (cq.Workplane().newObject([td])
              .rotate((0, 0, 0), (1, 0, 0), 90)   # +Z hole -> -Y hole?
              .rotate((0, 0, 0), (0, 1, 0), 0)
              .translate((hx, -40, hz)))
        # After rotate 90 about X: the solid's +Z (extrude) goes to +Y? 
        # R_x 90: (x,y,z)->(x,-z,y). Extrude was +Z, now +Y. Tip was +Y, now -Z.
        # Want tip +Z: rotate the other way, R_x -90: (x,y,z)->(x,z,-y).
        # Extrude +Z -> -Y. Tip +Y -> +Z. Yes. And we need the hole to pass
        # through the wall at y=-32, so translate to y=-40 and length 20
        # covers y=-40 to -20.
        body = body.cut(td)
    # redo M3 properly
    body = floor.union(wall)
    for x, y in ((-20, -20), (20, -20), (-20, 20), (20, 20)):
        slot = (cq.Workplane("XY")
                .center(x, y)
                .slot2D(12, clearance_d("8-32"), 0)
                .extrude(20)
                .translate((0, 0, -5)))
        body = body.cut(slot)
    bore = (cq.Workplane().newObject([teardrop_solid(P.NEMA_BORE, 20)])
            .rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((0, -40, cz)))
    body = body.cut(bore)
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        hx = sx * P.NEMA_BOLT / 2.0
        hz = cz + sz * P.NEMA_BOLT / 2.0
        # local teardrop along +Z, tip +Y; rotate -90 about X
        td = (cq.Workplane().newObject([teardrop_solid(3.4, 20)])
              .rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), -90)
              .translate((hx, -40, hz)))
        body = body.cut(td)
    return body
