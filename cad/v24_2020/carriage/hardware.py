"""Purchased / cut hardware for one v2.4 carriage, in the local use frame
(axle at z=0, chassis plate top at z=INTERFACE_Z). Used by verify.py for
interference checks and by the renders. Not printed.

Per carriage:
  4  Ø5 mm 304 stainless shafts, cut from Jim's rod (3 × 13.7, 1 × 10.5)
  3  M3×6 socket cap screws, tangential set screws on the IT/OT/OL shafts
  1  M3×20 socket cap screw, rocker pivot (threads into the +n ear)
  4  M5×16 socket cap screws, cup holder from below (11 mm into the cylinder)
"""
from __future__ import annotations

import math

import cadquery as cq

import cparams as C
from parts import _wheel_xy, _axle_yaw, _dir, _cyl_pads, grip_screw_pose

M3_HEAD_D, M3_HEAD_H = 5.5, 3.0
M5_HEAD_D, M5_HEAD_H = C.M5_HEAD_D, C.M5_HEAD_H


def _lane_frame(lane):
    x0, y0 = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    return x0, y0, yaw


def _rod_x(d, x0, x1):
    """Cylinder along +X from x0 to x1, axis on y=z=0."""
    return (cq.Workplane("YZ").workplane(offset=x0)
            .circle(d / 2.0).extrude(x1 - x0))


def shaft(lane: str, d: float = C.SHAFT_D) -> cq.Workplane:
    x0, y0, yaw = _lane_frame(lane)
    s0, s1 = C.shaft_span(lane)
    return (_rod_x(d, s0, s1)
            .rotate((0, 0, 0), (0, 0, 1), yaw)
            .translate((x0, y0, 0.0)))


def socket_screw(d, length, head_d, head_h, shank_d=None):
    """Socket cap screw along +X: head x=-head_h..0, shank 0..length."""
    head = _rod_x(head_d, -head_h, 0.0)
    shank = _rod_x(shank_d or d, 0.0, length)
    return head, shank


def set_screw(lane: str, shank_d: float = 3.0):
    """M3×6 with its tip on the shaft surface (n = 2.5)."""
    pose = grip_screw_pose(lane)
    if pose is None:
        return None
    x0, y0, yaw = _lane_frame(lane)
    ux, uy = _dir(yaw)
    nx, ny = -uy, ux
    s_c = pose[4]
    n_seat = C.SHAFT_D / 2.0 + C.RETAIN_SCREW_L      # 8.5
    head, shank = socket_screw(3.0, C.RETAIN_SCREW_L, M3_HEAD_D, M3_HEAD_H, shank_d)
    # +X of the screw must point along -n (into the part).
    def xf(w):
        return (w.rotate((0, 0, 0), (0, 0, 1), yaw - 90.0)
                .translate((x0 + s_c * ux + n_seat * nx,
                            y0 + s_c * uy + n_seat * ny, 0.0)))
    return xf(head), xf(shank)


def pivot_screw(shank_d: float = 3.0, tilt_deg: float = 0.0):
    it, ot = _wheel_xy("IT"), _wheel_xy("OT")
    mx, my = (it[0] + ot[0]) / 2.0, (it[1] + ot[1]) / 2.0
    piv = _axle_yaw("trail") + 90.0
    px, py = _dir(piv)
    n_face = -(C.EAR_GAP / 2.0 + C.EAR_T_CLR)
    head, shank = socket_screw(3.0, C.PIVOT_SCREW_L, M3_HEAD_D, M3_HEAD_H, shank_d)
    def xf(w):
        return (w.rotate((0, 0, 0), (0, 0, 1), piv)
                .translate((mx + n_face * px, my + n_face * py, C.PIVOT_Z)))
    return xf(head), xf(shank)


def cup_screws(shank_d: float = 5.0):
    """M5×16 up from below: head under the plate (z 24..29), tip z 45."""
    z_plate_bot = C.INTERFACE_Z - C.CHASSIS_PLATE_T
    out = []
    for (x, y) in _cyl_pads():
        head = (cq.Workplane("XY").workplane(offset=z_plate_bot - M5_HEAD_H)
                .circle(M5_HEAD_D / 2.0).extrude(M5_HEAD_H).translate((x, y, 0)))
        shank = (cq.Workplane("XY").workplane(offset=z_plate_bot)
                 .circle(shank_d / 2.0).extrude(C.CYL_SCREW_L).translate((x, y, 0)))
        out.append((head, shank))
    return out


def pads():
    it, ot = _wheel_xy("IT"), _wheel_xy("OT")
    mx, my = (it[0] + ot[0]) / 2.0, (it[1] + ot[1]) / 2.0
    yaw = _axle_yaw("trail")
    ux, uy = _dir(yaw)
    out = []
    for sgn in (-1.0, 1.0):
        out.append(cq.Workplane("XY").box(C.PAD_L, C.PAD_W, C.PAD_T)
                   .rotate((0, 0, 0), (0, 0, 1), yaw)
                   .translate((mx + sgn * C.PAD_S * ux, my + sgn * C.PAD_S * uy,
                               8.0 + C.PAD_T / 2.0)))
    return out


def rocker_tilt(wp: cq.Workplane, deg: float) -> cq.Workplane:
    """Rotate a rocker-attached solid about the pivot axis."""
    if abs(deg) < 1e-9:
        return wp
    it, ot = _wheel_xy("IT"), _wheel_xy("OT")
    mx, my = (it[0] + ot[0]) / 2.0, (it[1] + ot[1]) / 2.0
    px, py = _dir(_axle_yaw("trail") + 90.0)
    return wp.rotate((mx, my, C.PIVOT_Z), (mx + px, my + py, C.PIVOT_Z), deg)


def chassis_hardware(shank3=3.0, shank5=5.0):
    """Hardware that moves with the chassis (lead shafts, OL set screw,
    pivot screw, cup screws). List of (name, solid)."""
    out = [("shaft_IL", shaft("IL")), ("shaft_OL", shaft("OL"))]
    h, s = set_screw("OL", shank3)
    out += [("m3x6_head_OL", h), ("m3x6_shank_OL", s)]
    h, s = pivot_screw(shank3)
    out += [("m3x20_head", h), ("m3x20_shank", s)]
    for i, (h, s) in enumerate(cup_screws(shank5)):
        out += [(f"m5x16_head_{i}", h), (f"m5x16_shank_{i}", s)]
    return out


def rocker_hardware(shank3=3.0):
    out = [("shaft_IT", shaft("IT")), ("shaft_OT", shaft("OT"))]
    for lane in ("IT", "OT"):
        h, s = set_screw(lane, shank3)
        out += [(f"m3x6_head_{lane}", h), (f"m3x6_shank_{lane}", s)]
    out += [(f"pad_{i}", p) for i, p in enumerate(pads())]
    return out


SHAFT_CUTS = {lane: C.shaft_len(lane) for lane in ("IL", "IT", "OT", "OL")}
