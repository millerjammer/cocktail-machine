"""Four unique 90° cam-track quadrants for the 2020 frame."""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq

import params as P
from params import LANES, QUADS, STATIONS
from profile import z_lane, sample_arc, z_puck_top_v23
from fasteners import clearance_d, teardrop_solid, hex_diameter, horiz_teardrop


FONT = "/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/IBMPlexSans-VariableFont_wdth,wght.ttf"


def _wp(solid) -> cq.Workplane:
    if isinstance(solid, cq.Workplane):
        return solid
    return cq.Workplane().newObject([solid])


def annular_sector(r_in, r_out, a0_deg, a1_deg, z0, z1) -> cq.Workplane:
    """Solid 90° annular sector (a1 = a0+90). Math degrees, CCW from +X."""
    h = z1 - z0
    ring = (cq.Workplane("XY").circle(r_out).circle(r_in).extrude(h))
    keep = (cq.Workplane("XY")
            .box(r_out + 1.0, r_out + 1.0, h, centered=(False, False, False)))
    return (ring.intersect(keep)
            .rotate((0, 0, 0), (0, 0, 1), a0_deg)
            .translate((0, 0, z0)))


def rail_loft(radius, proc_angles, z_fn, rail_w, z_floor) -> cq.Solid:
    wires = []
    for p in proc_angles:
        th = math.radians(P.proc_to_machine(p))
        ztop = z_fn(p)
        zbot = z_floor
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
    return cq.Solid.makeLoft(wires, ruled=True)


def _pad_window(r, proc, z_top, z_bot, arc, radial) -> cq.Solid:
    th = math.radians(P.proc_to_machine(proc))
    cx, cy = r * math.cos(th), r * math.sin(th)
    ang = P.proc_to_machine(proc)
    box = (cq.Workplane("XY")
           .box(radial, arc, z_top - z_bot)
           .rotate((0, 0, 0), (0, 0, 1), ang)
           .translate((cx, cy, (z_top + z_bot) / 2.0)))
    return box.val()


def _comb_hole(r, proc, z_top, z_bot) -> cq.Solid:
    """Comb-shaped opening: cuts the pad + isolation, leaves rail teeth.

    The leftover teeth are part of the rail loft, so their tops already
    follow the cam. The outline is mapped onto the lane circle so the
    1.2 mm isolation stays radial (a straight tangent box would drift
    1.4 mm off the inner lane at the finger tips). Walls are vertical
    (print floor-down, no overhang).
    """
    ang = P.proc_to_machine(proc)
    h = z_top - z_bot
    hole = (cq.Workplane("XY")
            .polyline(P.polar_polygon(P.comb_cut_points(), r, ang)).close()
            .extrude(h)
            .translate((0, 0, z_bot)))
    return hole.val()


def _xy(r, machine_deg):
    th = math.radians(machine_deg)
    return r * math.cos(th), r * math.sin(th)


def _tan_axes(machine_deg):
    """Radial (ux,uy) and tangent CCW (vx,vy) unit vectors."""
    th = math.radians(machine_deg)
    ux, uy = math.cos(th), math.sin(th)
    return ux, uy, -uy, ux


def _box_at(sx, sy, sz, cx, cy, cz, yaw_deg) -> cq.Workplane:
    return (cq.Workplane("XY")
            .box(sx, sy, sz)
            .rotate((0, 0, 0), (0, 0, 1), yaw_deg)
            .translate((cx, cy, cz)))


def _joint_features(m_seam: float, male: bool) -> tuple[cq.Workplane | None, list]:
    """Box-joint fingers + M3 bosses along one radial seam.

    male=True: fingers stick past the seam (CCW? CW?).
    The male lives on the a0 (start, clockwise) edge and points past a0
    *clockwise* (to a slightly smaller machine angle), so it mates with
    the next quadrant's female, which is on that quadrant's a1 edge.

    Returns (additive solid or None, list of cutter solids).
    """
    # Finger local frame: x = radial, y = tangent (CCW = +).
    # On the a0 (male) edge, the finger extends in the -tangent (CW) direction.
    # On the a1 (female) edge, the notch is cut in the -tangent direction
    # (into the body, which is CW of a1, i.e. inside the sector).
    ux, uy, vx, vy = _tan_axes(m_seam)
    z0, z1 = P.Z_FLOOR_BOT, P.Z_FLOOR_BOT + P.BOSS_H
    zh = P.BOSS_H
    # finger width (radial), length (past / into the seam), boss size
    fw, fl, bw, bl = 8.0, 7.0, 16.0, 14.0
    clr = 0.25
    adds = []
    cuts = []
    for r in P.JOINT_RADII:
        cx, cy = _xy(r, m_seam)
        yaw = m_seam
        if male:
            # boss on the inside of the seam (CCW of a0 = into the sector, +tan)
            # plus a finger extending CW of a0 (-tan) past the seam
            boss_cy = fl / 2.0  # shift along +tan into the body? 
            # Center of the body-side boss: half of (bl-fl) into the sector
            # Finger occupies y = -fl .. 0 in local tangent (CW is -y).
            # Boss occupies y = -1 .. (bl-1) so it overlaps the seam slightly
            # and covers the screw.
            # Simpler: one solid = boss in the sector + finger past the seam.
            # Local: x=0 at r, y=0 at the seam, y+ = CCW (into NE from a0? 
            # For male at a0, into the sector is +CCW = +y).
            # Finger: x=0, y= -fl/2 (centered on y=-fl/2), size fw x fl
            # Boss:  x=0, y= +bl/2, size bw x bl
            finger = _box_at(fw, fl, zh,
                             cx + vx * (-fl / 2.0), cy + vy * (-fl / 2.0),
                             z0 + zh / 2.0, yaw)
            boss = _box_at(bw, bl, zh,
                           cx + vx * (bl / 2.0), cy + vy * (bl / 2.0),
                           z0 + zh / 2.0, yaw)
            solid = boss.union(finger)
            adds.append(solid)
            # M3 clearance through the finger, axis along +tan (from CW into boss)
            # Start the teardrop well behind the finger tip.
            origin = (cx + vx * (-fl - 2.0), cy + vy * (-fl - 2.0), z0 + zh / 2.0)
            cuts.append(horiz_teardrop(clearance_d("M3"), fl + bl + 4.0,
                                       origin, yaw + 90.0))
            # head counterbore from the finger tip, 6 mm dia, 3.5 mm deep, teardrop
            origin2 = (cx + vx * (-fl - 1.0), cy + vy * (-fl - 1.0), z0 + zh / 2.0)
            cuts.append(horiz_teardrop(6.2, 3.8, origin2, yaw + 90.0))
        else:
            # Female: boss inside the sector (CW of a1 = -tan = into the sector)
            boss = _box_at(bw, bl, zh,
                           cx + vx * (-bl / 2.0), cy + vy * (-bl / 2.0),
                           z0 + zh / 2.0, yaw)
            adds.append(boss)
            # Notch for the male finger, with clearance, open at the seam
            notch = _box_at(fw + clr, fl + clr, zh + 2.0,
                            cx + vx * (-(fl + clr) / 2.0 + 0.05),
                            cy + vy * (-(fl + clr) / 2.0 + 0.05),
                            z0 + zh / 2.0, yaw)
            cuts.append(notch)
            # M3 nut slot from the TOP of the boss, hex + entry slot
            # Nut lives in the boss, past the notch, around local y = -(fl+clr) - 4
            nut_t = - (fl + clr) - 3.5
            nx, ny = cx + vx * nut_t, cy + vy * nut_t
            af = P.SCREWS["M3"]["af"] + 0.35
            hd = hex_diameter(af)
            trap_h = P.SCREWS["M3"]["trap_h"] + 0.2
            # hex extruded down from the top, plus a 5.7 mm slot from the top
            # so the nut drops in. Depth = trap_h from z1.
            hex_cut = (cq.Workplane("XY")
                       .polygon(6, hd)
                       .extrude(-trap_h - 0.2)
                       .rotate((0, 0, 0), (0, 0, 1), yaw)
                       .translate((nx, ny, z1 + 0.05)))
            cuts.append(hex_cut)
            # access slot: a rectangle from the top, same depth, toward the
            # inner/outer edge (radial) so the nut can be dropped in.
            slot = (cq.Workplane("XY")
                    .box(bw + 2.0, af + 0.4, trap_h + 0.4)
                    .rotate((0, 0, 0), (0, 0, 1), yaw)
                    .translate((nx, ny, z1 - trap_h / 2.0 + 0.1)))
            cuts.append(slot)
            # through hole for the screw (teardrop), along +tan, through boss
            origin = (cx + vx * (-bl - 2.0), cy + vy * (-bl - 2.0), z0 + zh / 2.0)
            cuts.append(horiz_teardrop(clearance_d("M3"), bl + 6.0,
                                       origin, yaw + 90.0))
    add_u = None
    for s in adds:
        add_u = s if add_u is None else add_u.union(s)
    return add_u, cuts


def _corner_tabs(sx: int, sy: int) -> tuple[cq.Workplane, list]:
    """L-gusset and two T-slot pads for the corner vertical.

    Returns (additive solid, list of cutters — M5 slots).
    """
    z0 = P.Z_FLOOR_BOT
    pad_h = 20.0
    pad_t = 8.0           # inward from the inner face
    pad_along = 16.0      # along the 20 mm face, centered
    face = P.FRAME_INNER  # 180
    # Slot centre is 10 mm from the inner corner along each face
    sc = face + P.EXT / 2.0   # 190
    # --- gusset: fill outside r=TRACK_R_OUT, inside the square to `face`,
    # in the corner quadrant, thick as the floor, then pads go up to pad_h.
    r0 = P.TRACK_R_OUT - 1.0
    # A polygon from the arc to the two faces. Use a boxy L + a wedge
    # so we don't have to loft an arc: a 2-rectangle L plus a triangle/box
    # from (r0*cos45, r0*sin45) is messy. Simpler: a thick sector from r0
    # to r=face*sqrt(2) clipped to x,y within [min, face].
    # Clip box for this corner:
    # x in [sx*r_min, sx*face] carefully with centered=False
    x_lo, x_hi = (min(sx * 110.0, sx * face), max(sx * 110.0, sx * face))
    y_lo, y_hi = (min(sy * 110.0, sy * face), max(sy * 110.0, sy * face))
    clip = (cq.Workplane("XY")
            .moveTo(x_lo, y_lo)
            .box(x_hi - x_lo, y_hi - y_lo, P.FLOOR_T,
                 centered=(False, False, False))
            .translate((0, 0, z0)))
    # ring from r0 to a generous outer, then intersect
    ring = (cq.Workplane("XY")
            .circle(face * math.sqrt(2.0) + 2.0)
            .circle(r0)
            .extrude(P.FLOOR_T)
            .translate((0, 0, z0)))
    gusset = ring.intersect(clip)
    # connector strips along each inner face so the pads (centred on the
    # 2020, 10 mm from the inner corner) actually meet the gusset
    # Face x = sx*face, strip y from sy*face to sy*(face+EXT-1)
    strip_a = (cq.Workplane("XY")
               .box(pad_t, P.EXT - 1.0, P.FLOOR_T)
               .translate((sx * (face - pad_t / 2.0),
                           sy * (face + (P.EXT - 1.0) / 2.0),
                           z0 + P.FLOOR_T / 2.0)))
    strip_b = (cq.Workplane("XY")
               .box(P.EXT - 1.0, pad_t, P.FLOOR_T)
               .translate((sx * (face + (P.EXT - 1.0) / 2.0),
                           sy * (face - pad_t / 2.0),
                           z0 + P.FLOOR_T / 2.0)))
    gusset = gusset.union(strip_a).union(strip_b)

    # two pads, standing up from the bed, against each inner face
    # Pad on x = sx*face, centered at y = sy*sc, inward by pad_t
    pads = []
    # Face A: x = sx*face, normal -sx
    # Pad occupies x from sx*face - sx*pad_t to sx*face, y from sy*sc ± pad_along/2
    pa = (cq.Workplane("XY")
          .box(pad_t, pad_along, pad_h)
          .translate((sx * (face - pad_t / 2.0), sy * sc, z0 + pad_h / 2.0)))
    # Face B: y = sy*face, normal -sy
    pb = (cq.Workplane("XY")
          .box(pad_along, pad_t, pad_h)
          .translate((sx * sc, sy * (face - pad_t / 2.0), z0 + pad_h / 2.0)))
    pads_u = pa.union(pb)

    # T-tongues: neck + hammer, starting at the bed, into each slot
    def tongue_on_xface():
        # neck: from x=sx*face to sx*(face+TONGUE_NECK), width TONGUE_W in Y
        neck = (cq.Workplane("XY")
                .box(P.TONGUE_NECK, P.TONGUE_W, pad_h)
                .translate((sx * (face + P.TONGUE_NECK / 2.0), sy * sc,
                            z0 + pad_h / 2.0)))
        ham = (cq.Workplane("XY")
               .box(P.TONGUE_HAMMER_D, P.TONGUE_HAMMER_W, pad_h)
               .translate((sx * (face + P.TONGUE_NECK + P.TONGUE_HAMMER_D / 2.0),
                           sy * sc, z0 + pad_h / 2.0)))
        return neck.union(ham)

    def tongue_on_yface():
        neck = (cq.Workplane("XY")
                .box(P.TONGUE_W, P.TONGUE_NECK, pad_h)
                .translate((sx * sc, sy * (face + P.TONGUE_NECK / 2.0),
                            z0 + pad_h / 2.0)))
        ham = (cq.Workplane("XY")
               .box(P.TONGUE_HAMMER_W, P.TONGUE_HAMMER_D, pad_h)
               .translate((sx * sc,
                           sy * (face + P.TONGUE_NECK + P.TONGUE_HAMMER_D / 2.0),
                           z0 + pad_h / 2.0)))
        return neck.union(ham)

    tongues = tongue_on_xface().union(tongue_on_yface())
    add = gusset.union(pads_u).union(tongues)

    # M5 vertical slots in each pad, teardrop-topped, through into the slot.
    # Slot ±5 mm in Z, width 5.4, centred in the pad.
    cuts = []
    slot_len = 12.0
    slot_w = clearance_d("M5")
    cz = z0 + pad_h / 2.0
    for (px, py, axis) in (
        (sx * (face - pad_t / 2.0), sy * sc, "x"),
        (sx * sc, sy * (face - pad_t / 2.0), "y"),
    ):
        # a stadium in the Z-vertical, extruded through the pad + tongue
        # Build in YZ or XZ and place.
        # Use a box + two teardrops (top) / cylinders (bottom) for a teardrop-top slot.
        if axis == "x":
            # extrude along X
            depth = pad_t + P.TONGUE_NECK + P.TONGUE_HAMMER_D + 4.0
            start_x = sx * (face - pad_t - 2.0)
            # box for the straight part
            box = (cq.Workplane("XY")
                   .box(depth, slot_w, slot_len - slot_w)
                   .translate((start_x + sx * depth / 2.0, py, cz)))
            # bottom cap (circle) and top teardrop
            bot = (cq.Solid.makeCylinder(slot_w / 2.0, depth,
                                         pnt=cq.Vector(start_x, py, cz - (slot_len - slot_w) / 2.0),
                                         dir=cq.Vector(sx, 0, 0)))
            top = (horiz_teardrop(slot_w, depth,
                                  (start_x if sx > 0 else start_x, py,
                                   cz + (slot_len - slot_w) / 2.0),
                                  0.0 if sx > 0 else 180.0))
            cuts.extend([box, _wp(bot), top])
        else:
            depth = pad_t + P.TONGUE_NECK + P.TONGUE_HAMMER_D + 4.0
            start_y = sy * (face - pad_t - 2.0)
            box = (cq.Workplane("XY")
                   .box(slot_w, depth, slot_len - slot_w)
                   .translate((px, start_y + sy * depth / 2.0, cz)))
            bot = (cq.Solid.makeCylinder(slot_w / 2.0, depth,
                                         pnt=cq.Vector(px, start_y, cz - (slot_len - slot_w) / 2.0),
                                         dir=cq.Vector(0, sy, 0)))
            top = (horiz_teardrop(slot_w, depth,
                                  (px, start_y,
                                   cz + (slot_len - slot_w) / 2.0),
                                  90.0 if sy > 0 else -90.0))
            cuts.extend([box, _wp(bot), top])
    return add, cuts


def _labels(name: str, m0: float, m1: float, stations: tuple) -> list:
    """Engraved text cutters on the floor top (open upward, support-free)."""
    cuts = []
    z = P.Z_FLOOR_TOP
    mid = (m0 + ((m1 - m0) % 360.0) / 2.0) % 360.0
    r_lab = 161.5
    try:
        # quadrant name, mid-arc on the outer flange
        x, y = _xy(r_lab, mid)
        txt = (cq.Workplane("XY")
               .text(name, 7.0, -0.8, font="IBM Plex Sans", fontPath=FONT,
                     halign="center", valign="center", kind="regular")
               .rotate((0, 0, 0), (0, 0, 1), mid - 90.0)
               .translate((x, y, z + 0.02)))
        cuts.append(txt)
        # N arrow on the inner flange, pointing +Y
        # a simple chevron cut, plus "N"
        nx, ny = _xy(103.0, mid)
        arrow = (cq.Workplane("XY")
                 .moveTo(0, 4).lineTo(2.2, 0).lineTo(-2.2, 0).close()
                 .extrude(-0.8)
                 .rotate((0, 0, 0), (0, 0, 1), 0)  # already pointing +Y
                 .translate((nx, ny, z + 0.02)))
        cuts.append(arrow)
        ntxt = (cq.Workplane("XY")
                .text("N", 5.0, -0.8, font="IBM Plex Sans", fontPath=FONT,
                      halign="center", valign="center", kind="regular")
                .translate((nx, ny - 5.5, z + 0.02)))
        cuts.append(ntxt)
        for st in stations:
            sm = P.proc_to_machine(next(s["proc"] for s in STATIONS if s["name"] == st))
            sx, sy = _xy(161.5, sm)
            label = st.upper()
            t = (cq.Workplane("XY")
                 .text(label, 5.0, -0.8, font="IBM Plex Sans", fontPath=FONT,
                       halign="center", valign="center", kind="regular")
                 .rotate((0, 0, 0), (0, 0, 1), sm - 90.0)
                 .translate((sx, sy, z + 0.02)))
            cuts.append(t)
    except Exception as e:
        print("  label warning:", name, e)
    return cuts


def make_quadrant(name: str) -> cq.Workplane:
    q = QUADS[name]
    m0, m1 = q["m0"], q["m1"]
    p0 = P.machine_to_proc(m0)
    p1 = P.machine_to_proc(m1)
    # Floor covers the full 90°, rails stop SEAM_GAP/2 short of each end
    # so neighbouring rail tops don't bind. Z still matches at the seam angle.
    floor = annular_sector(P.TRACK_R_IN, P.TRACK_R_OUT, m0, m1,
                           P.Z_FLOOR_BOT, P.Z_FLOOR_TOP)
    # Angular setback so the linear gap at r=154 is SEAM_GAP
    dang = math.degrees(P.SEAM_GAP / 154.0)  # ~0.074°
    # process setback: machine and process share the same scale
    procs = sample_arc((p0 + dang) % 360.0, (p1 - dang) % 360.0, 1.5)
    body = floor
    for lane, r in LANES.items():
        loft = rail_loft(r, procs, lambda p, n=lane: z_lane(n, p),
                         P.RAIL_W, P.Z_FLOOR_TOP - 1.0)
        body = body.union(loft, clean=True)

    guide = annular_sector(P.GUIDE_R - P.GUIDE_T, P.GUIDE_R, m0, m1,
                           P.Z_FLOOR_TOP - 1.0, P.Z_GUIDE_TOP)
    body = body.union(guide, clean=True)

    # weigh-pad through-windows at this quadrant's two stations
    for st in STATIONS:
        if st["name"] not in q["stations"]:
            continue
        sp = st["proc"]
        # One comb-shaped window per lane. The old 70 mm "beam" cutter
        # went through all four rails and left a 40–50 mm void next to
        # each 20 mm pad; it is gone. The cut leaves two rail teeth at
        # each end (uncut loft, cam height intact) so a wheel is never
        # unsupported by more than the 1 mm tip gap.
        for lane, r in LANES.items():
            lead = lane in ("IL", "OL")
            proc_pad = (sp + (P.ALPHA if lead else -P.ALPHA)) % 360.0
            body = body.cut(_comb_hole(r, proc_pad, P.Z_GUIDE_TOP + 2,
                                       P.Z_FLOOR_BOT - 1))

    # joints: male on a0, female on a1
    add0, cuts0 = _joint_features(m0, male=True)
    add1, cuts1 = _joint_features(m1, male=False)
    if add0 is not None:
        body = body.union(add0)
    if add1 is not None:
        body = body.union(add1)
    for c in cuts0 + cuts1:
        body = body.cut(c)

    # corner T-slot tabs
    tabs, tcuts = _corner_tabs(q["sx"], q["sy"])
    body = body.union(tabs)
    for c in tcuts:
        body = body.cut(c)

    # engraved labels
    for c in _labels(name, m0, m1, q["stations"]):
        try:
            body = body.cut(c)
        except Exception as e:
            print("  label cut skipped:", name, e)

    return body


def all_quadrants() -> dict[str, cq.Workplane]:
    return {name: make_quadrant(name) for name in ("NE", "NW", "SW", "SE")}


def bbox_xyz(shape) -> tuple[float, float, float]:
    solid = shape.val() if hasattr(shape, "val") else shape
    bb = solid.BoundingBox()
    return (bb.xmax - bb.xmin, bb.ymax - bb.ymin, bb.zmax - bb.zmin)


def shift_to_bed(shape) -> cq.Workplane:
    solid = shape.val() if hasattr(shape, "val") else shape
    bb = solid.BoundingBox()
    wp = shape if isinstance(shape, cq.Workplane) else cq.Workplane().newObject([solid])
    return wp.translate((0, 0, -bb.zmin))
