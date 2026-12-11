"""Weigh-frames (one unique height per station group) and LED clips."""
from __future__ import annotations

import math
import cadquery as cq

import params as P
from profile import z_puck_top
from parts_common import cut_z_holes, wp
from fasteners import clearance_d, hex_diameter


# cell top is flush with the base top
Z_CELL_TOP = P.Z_BASE_TOP  # -59


def frame_height(station_z_puck: float) -> float:
    z_pad = station_z_puck - P.TRACK_OFFSET
    return z_pad - Z_CELL_TOP  # pad top above cell top


# unique frames keyed by station name; pickC/D/A share
def make_weigh_frame(station_z: float, tag: str) -> cq.Workplane:
    """Print with the cell-mount face on the bed, pads up.

    The 4 pads are coplanar by construction. Beam sits below the rail
    running surface. Two M4 holes match the TAL220 free end.
    """
    z_pad = station_z - P.TRACK_OFFSET
    h = frame_height(station_z)          # total from cell top to pad top
    beam_t = 6.0
    # local coords: x = radial (inner -, outer +), y = tangent (trail -, lead +)
    # origin at (RG, 0) in the pad plane? Build with origin at the cell
    # free-end centre, which I'll put at r=190-15=175, i.e. 41 mm outside RG.
    # After printing, the frame is placed in world coordinates.
    # Pad positions relative to puck centre:
    #   IL: (r=114-134, y=+22) = (-20, +22)
    #   OL: (10, +22)
    #   IT: (-10, -22)
    #   OT: (20, -22)
    pads = {
        "IL": (-20.0,  P.WB / 2, P.LANES["IL"]),
        "OL": ( 10.0,  P.WB / 2, P.LANES["OL"]),
        "IT": (-10.0, -P.WB / 2, P.LANES["IT"]),
        "OT": ( 20.0, -P.WB / 2, P.LANES["OT"]),
    }
    # Use x = r - RG, y = tangent as above.
    # Beam: a plate covering x=-28..+28, y=-30..+30, thickness beam_t,
    # starting 1 mm above the cell top (M4 bosses), so pad columns rise
    # from the beam top to h.
    beam_z0 = 1.5
    beam = cq.Workplane("XY").box(56, 64, beam_t).translate((0, 0, beam_z0 + beam_t / 2))
    body = beam
    pad_h = h - (beam_z0 + beam_t)
    if pad_h < 3.0:
        # very short station (load): thicken by sinking the beam
        pad_h = 3.0
    for name, (x, y, r) in pads.items():
        pad = (cq.Workplane("XY")
               .box(P.PAD_W, P.PAD_ARC, pad_h)
               .translate((x, y, beam_z0 + beam_t + pad_h / 2)))
        body = body.union(pad)
    # two M4 through the beam, on the +X (outer) side, matching the cell
    # free end. Cell free end is toward the centre; I'll put the holes at
    # x = 20 (still on the beam), 15 mm apart in y, so the cell can sit
    # under the beam along +X.
    # Actually: cell is radial under the base, free end inward.
    # Holes at x=+24, y= ±7.5
    body = cut_z_holes(body, [(24.0, 7.5), (24.0, -7.5)],
                       clearance_d("M4"), -1, h + 2)
    return body


def make_led_clip() -> cq.Workplane:
    """#6 clip that holds one WS2812B (5 x 5 mm) pointing up, under the
    deck LED window. Prints flat, window up.
    """
    body = cq.Workplane("XY").box(16, 16, 6)
    # 5.3 mm square window through, plus a 1 mm lip
    body = body.cut(cq.Workplane("XY").box(5.4, 5.4, 10))
    # two #6 holes
    body = cut_z_holes(body, [(-5.5, 0), (5.5, 0)], clearance_d("6-32"), -5, 5)
    return body


def all_weigh_frames() -> dict[str, cq.Workplane]:
    # unique z values
    groups = {}
    for st in P.STATIONS:
        key = st["z"]
        groups.setdefault(key, []).append(st["name"])
    out = {}
    for z, names in groups.items():
        tag = "_".join(names)
        out[f"weigh_frame_{tag}"] = make_weigh_frame(z, tag)
    out["led_clip"] = make_led_clip()
    return out
