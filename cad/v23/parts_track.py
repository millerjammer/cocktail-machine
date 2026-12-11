"""Four-lane cam-track sectors, one unique solid per station."""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from params import LANES, RAIL_W, WEIGH_GAP, PAD_ARC, ALPHA
from profile import z_lane, sample_arc, z_puck_top
from parts_common import annular_sector, rail_loft, wp
from fasteners import clearance_d, nut_trap_solid, hex_diameter


def _pad_window(r: float, proc: float, z_top: float, z_bot: float,
                arc: float, radial: float) -> cq.Solid:
    """A rectangular cutter at (r, machine(proc)), tangential x radial x Z."""
    th = math.radians(P.proc_to_machine(proc))
    cx, cy = r * math.cos(th), r * math.sin(th)
    # local axes: u radial, v tangent
    ux, uy = math.cos(th), math.sin(th)
    vx, vy = -math.sin(th), math.cos(th)
    hw, hd = radial / 2.0, arc / 2.0
    # box along Z from z_bot to z_top, then rotate/translate
    box = cq.Workplane("XY").box(radial, arc, z_top - z_bot)
    # box is centred at origin, x=radial, y=tangent, z centred
    # rotate so +X -> radial, +Y -> tangent
    ang = P.proc_to_machine(proc)
    box = box.rotate((0, 0, 0), (0, 0, 1), ang).translate(
        (cx, cy, (z_top + z_bot) / 2.0)
    )
    return box.val()


def make_track_sector(i: int) -> cq.Workplane:
    st = P.STATIONS[i]
    p0, p1 = P.sector_proc_range(i)
    m0 = P.proc_to_machine(p0)
    m1 = P.proc_to_machine(p1)
    floor = annular_sector(P.TRACK_R_IN, P.TRACK_R_OUT, m0, m1,
                           P.Z_FLOOR_BOT, P.Z_FLOOR_TOP)
    procs = sample_arc(p0, p1, 1.5)
    body = floor
    for name, r in LANES.items():
        loft = rail_loft(r, procs, lambda p, n=name: z_lane(n, p), RAIL_W, 10.0,
                         z_floor=P.Z_FLOOR_BOT + 1.0)
        body = body.union(loft, clean=True)

    # inner guide wall
    z_guide_top = -6.0  # above the highest axle (~ -8)
    guide = annular_sector(P.GUIDE_R - P.GUIDE_T, P.GUIDE_R, m0, m1,
                           P.Z_FLOOR_TOP, z_guide_top)
    body = body.union(guide, clean=True)

    # --- weigh-frame windows (4 pads + beam channel) ---
    sp = st["proc"]
    z_pad = z_puck_top(sp) - P.TRACK_OFFSET
    # pad angular half-width: use a generous 20 mm + 2*gap, at the lane radius
    cutters = []
    for name, r in LANES.items():
        lead = name in ("IL", "OL")
        proc_pad = (sp + (ALPHA if lead else -ALPHA)) % 360.0
        arc = PAD_ARC + 2 * WEIGH_GAP + 1.0  # 1 mm extra clearance
        rad = RAIL_W + 2 * WEIGH_GAP + 1.0
        cutters.append(_pad_window(r, proc_pad, 2.0, P.Z_FLOOR_BOT - 1,
                                   arc, rad))
    # beam channel under the rails, between the two axles
    # a wedge / box from r=110 to 158, arc = WB + pad + gaps, below z_pad-8
    beam_arc = P.WB + PAD_ARC + 2 * WEIGH_GAP + 4.0
    # Through-cut (same Z as the pad windows) so there is no lintel to support.
    cutters.append(_pad_window(P.RG, sp, 2.0, P.Z_FLOOR_BOT - 1,
                               beam_arc, 54.0))
    for c in cutters:
        body = body.cut(c)

    # --- #8 clearance holes, 4 per sector (inner/outer, both joint ends) ---
    # Place 7° in from each joint, at r = 107 and r = 162.
    holes = []
    for end, sign in ((p0, +1), (p1, -1)):
        # move 7° toward the station from each joint
        proc_h = (end + sign * 7.0) % 360.0
        m = P.proc_to_machine(proc_h)
        for r in (107.0, 162.0):
            x, y = r * math.cos(math.radians(m)), r * math.sin(math.radians(m))
            holes.append((x, y))
    from parts_common import cut_z_holes
    d = clearance_d("8-32")
    body = cut_z_holes(body, holes, d, P.Z_FLOOR_BOT - 1, 5.0)
    return body


def all_track_sectors() -> dict[str, cq.Workplane]:
    out = {}
    for i, st in enumerate(P.STATIONS):
        out[f"track_sector_{st['name']}"] = make_track_sector(i)
    return out
