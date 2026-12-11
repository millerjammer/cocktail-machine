"""European 2020 T-slot frame, 400 x 400 x 100 mm, H-ring layout (t92): two
uncut 400 mm rails + two 360 mm rails + four posts, 8 corner brackets."""
from __future__ import annotations

import math
import cadquery as cq

import params as P


def _slot_local() -> list[tuple[float, float]]:
    """One T-slot as (u, d): u across the slot, d depth from the face.

    Opening 6.0, lip 1.8, cavity 11 wide with 45 degree lower walls that run
    down to the core at d = 6.1. The sloped walls leave a diagonal web of
    ~1.6 mm between neighbouring slots. The old rectangular cavity (11 wide
    all the way to d = 6.1) made neighbouring slots overlap at the corners,
    so the profile was a self-intersecting polygon and the solid was invalid
    (boolean intersections against it silently returned 0).
    Returned left to right across the slot, d increasing then decreasing.
    """
    ow = P.SLOT_OPEN / 2.0     # 3.0
    cw = P.SLOT_CAVITY / 2.0   # 5.5
    lip = P.SLOT_LIP           # 1.8
    dep = P.SLOT_DEPTH         # 6.1
    hw_b = 2.8                 # cavity half width at the floor
    d_t = dep - (cw - hw_b)    # where the 45 degree wall starts (3.4)
    return [(-ow, 0.0), (-ow, lip), (-cw, lip), (-cw, d_t), (-hw_b, dep),
            (hw_b, dep), (cw, d_t), (cw, lip), (ow, lip), (ow, 0.0)]


def _profile_points() -> list[tuple[float, float]]:
    """Closed CCW outline of a European 2020: chamfered square + 4 T-slots."""
    w = P.EXT / 2.0          # 10
    ch = 0.8
    loc = _slot_local()

    def on_face(k: int):
        # rotate the +Y-face slot by k*90 deg CCW. For the +Y face, walking
        # CCW means going toward -X, so x = -u with u running -u -> +u.
        pts = []
        for u, d in loc:
            x, y = -u, w - d          # +Y face: across = -x, depth = -y
            for _ in range(k):
                x, y = -y, x          # rotate 90 deg CCW
            pts.append((x, y))
        return pts

    pts = [(w, w - ch), (w - ch, w)]
    pts += on_face(0)
    pts += [(-w + ch, w), (-w, w - ch)]
    pts += on_face(1)
    pts += [(-w, -w + ch), (-w + ch, -w)]
    pts += on_face(2)
    pts += [(w - ch, -w), (w, -w + ch)]
    pts += on_face(3)
    return pts


def profile_2020(length: float) -> cq.Workplane:
    """A length of European 2020, centred, extruded along +Z from -L/2 to +L/2.

    Outer 20 x 20 with 0.8 mm corner chamfers, four T-slots, Ø5.2 centre bore.
    """
    h = length
    bar = (cq.Workplane("XY")
           .polyline(_profile_points()).close()
           .extrude(h / 2.0, both=True))
    bore = (cq.Workplane("XY")
            .circle(2.6)
            .extrude(h / 2.0 + 1.0, both=True))
    return bar.cut(bore)


def _orient_bar(length: float, axis: str) -> cq.Workplane:
    """2020 of `length` along axis 'x', 'y' or 'z', still centred at the origin."""
    bar = profile_2020(length)  # along Z
    if axis == "z":
        return bar
    if axis == "x":
        return bar.rotate((0, 0, 0), (0, 1, 0), 90)
    if axis == "y":
        return bar.rotate((0, 0, 0), (1, 0, 0), -90)
    raise ValueError(axis)


def make_corner_bracket(leg: float = 20.0) -> cq.Workplane:
    """90° inside-corner bracket, 20 mm wide, 3 mm thick.

    Local frame: sits on the +Z side of the XY plane (leg A) and the +X
    side of the YZ plane (leg B), width along Y, inner corner at the origin.
    M5 clearance holes — two per leg if the leg is long enough, else one.
    Bottom brackets use 20 mm legs so they stay below the track pads
    (z=45); top brackets use 12 mm legs so they stay above them (z=65).
    """
    t = 3.0
    wide = P.EXT  # 20
    # Leg on XY (z = t/2), from x=0..leg, y=-wide/2..wide/2
    a = (cq.Workplane("XY")
         .box(leg, wide, t)
         .translate((leg / 2.0, 0, t / 2.0)))
    # Leg on X= t/2, from z=0..leg, y=-wide/2..wide/2
    b = (cq.Workplane("XY")
         .box(t, wide, leg)
         .translate((t / 2.0, 0, leg / 2.0)))
    body = a.union(b)
    holes = (8.0, 16.0) if leg >= 20.0 else (8.0,)
    for x in holes:
        body = body.cut(cq.Workplane("XY").center(x, 0).circle(2.7).extrude(t + 2)
                        .translate((0, 0, -1)))
    for z in holes:
        hole = (cq.Workplane("YZ")
                .center(0, z)
                .circle(2.7)
                .extrude(-t - 2)
                .translate((t + 1, 0, 0)))
        body = body.cut(hole)
    return body


def _place_bottom_bracket(sx: int, sy: int, along: str) -> cq.Workplane:
    """Bottom-corner bracket at (sx, sy) attaching the post to one rail.

    along='x' -> joins the post to the rail that runs along X (the ±Y rail).
    along='y' -> joins the post to the ±X rail.
    The bracket sits on the TOP of the bottom rail (z=20) and on the
    inner face of the post.
    """
    br = make_corner_bracket(20.0)
    face = P.FRAME_INNER          # 180
    # After placement we want:
    #  - floor leg on z=20, extending inward along the rail
    #  - wall leg on the post's inner face, going up
    # Bracket local: floor leg +X from origin, wall leg +Z, width +Y.
    if along == "x":
        # Rail is at y = sy*190, top z=20, ends at x = sx*180.
        # Post inner face toward -X is x = sx*180 (for sx=+1, face x=180
        # facing -X). Floor leg should extend toward -sx (inward in X).
        # Width along Y, centred on the 20 mm rail (y = sy*190).
        # Local +X should map to world -sx (inward), local +Z to world +Z,
        # local +Y to world sy? Width should align with the rail's 20 mm in Y.
        # Rotate about Z so local +X -> world angle of -sx (180° if sx=+1).
        yaw = 180.0 if sx > 0 else 0.0
        br = br.rotate((0, 0, 0), (0, 0, 1), yaw)
        br = br.translate((sx * face, sy * (face + P.EXT / 2.0), P.EXT))
    else:
        # Rail along Y at x = sx*190. Floor leg extends inward in Y (-sy).
        # Local +X -> world -sy.
        yaw = -90.0 if sy > 0 else 90.0
        br = br.rotate((0, 0, 0), (0, 0, 1), yaw)
        br = br.translate((sx * (face + P.EXT / 2.0), sy * face, P.EXT))
    return br


def _place_top_bracket(sx: int, sy: int, along: str) -> cq.Workplane:
    """Top-corner bracket, mirrored: on the BOTTOM of the top rail (z=80)."""
    # Start from a bottom bracket, then rotate 180° about the rail axis
    # and lift so the floor leg is at z=80, hanging down the post.
    br = make_corner_bracket(12.0)
    face = P.FRAME_INNER
    # Flip so local +Z (wall leg) becomes world -Z, floor leg at z=0 becomes
    # a ceiling leg. Rotate 180 about X, then the floor is at z=0 with
    # thickness going to z=-3; we'll place the origin at z=80.
    br = br.rotate((0, 0, 0), (1, 0, 0), 180)
    if along == "x":
        yaw = 180.0 if sx > 0 else 0.0
        br = br.rotate((0, 0, 0), (0, 0, 1), yaw)
        br = br.translate((sx * face, sy * (face + P.EXT / 2.0), P.FRAME_H - P.EXT))
    else:
        yaw = -90.0 if sy > 0 else 90.0
        br = br.rotate((0, 0, 0), (0, 0, 1), yaw)
        br = br.translate((sx * (face + P.EXT / 2.0), sy * face, P.FRAME_H - P.EXT))
    return br


def _post_z1() -> float:
    return P.FRAME_H - P.EXT if P.TOP_RING else P.POST_Z1


def make_printed_post(z0: float | None = None, z1: float | None = None) -> cq.Workplane:
    """Printed corner post for the NE corner (centre 190, 190), world coords.

    A 20 x 20 block with a vertical T-slot on each of its two INNER faces
    (x = 180 and y = 180) so the track tongues and bracket T-nuts fit exactly
    as in a 2020. Printed upright, so every layer is the plain 2-D profile:
    no overhang and no support. The two outer faces are plain. Slot opening
    is 6.2 (print tolerance on the 6.0), lip 1.8, cavity 11 x 4.3.
    A Ø4.9 thread-forming bore runs the full height (optional M5 screw).
    """
    z0 = P.POST_Z0 if z0 is None else z0
    z1 = _post_z1() if z1 is None else z1
    h = z1 - z0
    c = P.FRAME_INNER + P.EXT / 2.0
    face = P.FRAME_INNER
    lip = P.SLOT_LIP
    depth = P.SLOT_DEPTH
    body = (cq.Workplane("XY").box(P.EXT, P.EXT, h, centered=(True, True, False))
            .translate((c, c, z0)))
    # slot on the x = 180 face (runs along z, centred y = 190)
    open_x = (cq.Workplane("XY").box(lip + 0.2, P.PRINT_SLOT_OPEN, h + 2,
                                     centered=(False, True, False))
              .translate((face - 0.2, c, z0 - 1)))
    cav_x = (cq.Workplane("XY").box(depth - lip, P.PRINT_CAV_W, h + 2,
                                    centered=(False, True, False))
             .translate((face + lip, c, z0 - 1)))
    open_y = (cq.Workplane("XY").box(P.PRINT_SLOT_OPEN, lip + 0.2, h + 2,
                                     centered=(True, False, False))
              .translate((c, face - 0.2, z0 - 1)))
    cav_y = (cq.Workplane("XY").box(P.PRINT_CAV_W, depth - lip, h + 2,
                                    centered=(True, False, False))
             .translate((c, face + lip, z0 - 1)))
    bore = (cq.Workplane("XY").center(c, c).circle(4.9 / 2.0).extrude(h + 2)
            .translate((0, 0, z0 - 1)))
    for cut in (open_x, cav_x, open_y, cav_y, bore):
        body = body.cut(cut)
    return body


def _post(name: str, sx: int, sy: int) -> cq.Workplane:
    c = P.FRAME_INNER + P.EXT / 2.0
    z0, z1 = P.POST_Z0, _post_z1()
    if P.POST_MODE == "alu":
        return _orient_bar(z1 - z0, "z").translate((sx * c, sy * c, (z0 + z1) / 2.0))
    p = make_printed_post(z0, z1)
    if sx < 0:
        p = p.mirror("YZ")
    if sy < 0:
        p = p.mirror("XZ")
    return p


def make_frame() -> dict[str, cq.Workplane]:
    """All frame parts, keyed by name, already in world coordinates.

    H-ring frame: two uncut 400 mm rails along X (y = +-190) with two 360 mm
    rails along Y (x = +-190) butted between them, all at z = 0-20; four
    corner posts stand on the ends of the 400 mm rails.
    """
    parts: dict[str, cq.Workplane] = {}
    c = P.FRAME_INNER + P.EXT / 2.0      # 190, centreline of a post/rail

    levels = [(P.EXT / 2.0, "bot")]
    if P.TOP_RING:
        levels.append((P.FRAME_H - P.EXT / 2.0, "top"))
    for z, tag in levels:
        for name, sy in ((f"rail_{tag}_Ypos", 1), (f"rail_{tag}_Yneg", -1)):
            parts[name] = _orient_bar(P.RAIL_LONG, "x").translate((0, sy * c, z))
        for name, sx in ((f"rail_{tag}_Xpos", 1), (f"rail_{tag}_Xneg", -1)):
            parts[name] = _orient_bar(P.RAIL_SHORT, "y").translate((sx * c, 0, z))

    for name, sx, sy in (("post_NE", 1, 1), ("post_NW", -1, 1),
                         ("post_SW", -1, -1), ("post_SE", 1, -1)):
        parts[name] = _post(name, sx, sy)

    # 8 bottom corner brackets (+8 top if TOP_RING): same placement as before
    i = 0
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        for along in ("x", "y"):
            i += 1
            parts[f"bracket_bot_{i}"] = _place_bottom_bracket(sx, sy, along)
            if P.TOP_RING:
                parts[f"bracket_top_{i}"] = _place_top_bracket(sx, sy, along)
    return parts


def cut_list() -> list[dict]:
    """The saw cuts. Everything else is used at full 400 mm."""
    cuts = [dict(qty=2, piece="rail along Y (x = +-190)", length=P.RAIL_SHORT,
                 stick=P.FRAME_OUTER, waste=P.FRAME_OUTER - P.RAIL_SHORT, cuts=1)]
    if P.POST_MODE == "alu":
        n = 4
        cuts.append(dict(qty=4, piece="corner post", length=_post_z1() - P.POST_Z0,
                         stick=P.FRAME_OUTER, waste=0, cuts=n))
    if P.TOP_RING:
        cuts.append(dict(qty=2, piece="top rail along Y", length=P.RAIL_SHORT,
                         stick=P.FRAME_OUTER, waste=P.FRAME_OUTER - P.RAIL_SHORT, cuts=1))
    return cuts


def frame_compound(parts: dict[str, cq.Workplane] | None = None) -> cq.Workplane:
    if parts is None:
        parts = make_frame()
    solids = []
    for p in parts.values():
        solids.extend(p.solids().vals())
    return cq.Workplane().newObject(solids)


def make_assembly(track: dict[str, cq.Workplane] | None = None) -> cq.Assembly:
    """Named STEP assembly: 4 uncut/cut rails, 4 posts, 8 brackets, optional track."""
    assy = cq.Assembly()
    parts = make_frame()
    alu = cq.Color(0.72, 0.74, 0.76, 1.0)
    zinc = cq.Color(0.55, 0.56, 0.58, 1.0)
    for name, p in parts.items():
        color = zinc if name.startswith("bracket") else alu
        assy.add(p, name=name, color=color)
    if track:
        colors = {
            "NE": cq.Color(0.11, 0.54, 0.55, 1.0),
            "NW": cq.Color(0.18, 0.49, 0.49, 1.0),
            "SW": cq.Color(0.77, 0.48, 0.07, 1.0),
            "SE": cq.Color(0.54, 0.48, 0.40, 1.0),
        }
        for name, t in track.items():
            assy.add(t, name=f"track_{name}", color=colors.get(name, alu))
    return assy
