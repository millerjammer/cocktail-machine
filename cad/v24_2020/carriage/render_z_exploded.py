"""Z-only exploded views of one v2.4 carriage. Geometry is not modified."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib import colors as mcolors
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import params as P
import cparams as C
from parts import (
    make_tire, make_bearing, make_cylinder, make_chassis, make_rocker,
    make_rocker_pad, _wheel_xy, _axle_yaw, _dir, _cyl_pads, grip_screw_pose,
)
import hardware as H
import render_carriage as RC

RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)

CREAM = RC.CREAM
INK = RC.INK
FONT = RC.FONT

# Distinct colours, one family per part type.
COL_CUP = "#E8ECE8"
COL_CUP_RIM = "#B23A3A"
COL_CYL = "#C47A12"
COL_CHASSIS = "#1B8A8C"
COL_ROCKER = "#3A5F7A"
COL_PAD = "#7A4E6E"
COL_BEARING = "#C5CAD0"
COL_STEEL = "#8E959C"       # generic screw (M3 / M5)
COL_HEAD = "#B4B9BE"        # socket heads
COL_SHOULDER = "#A9B0B7"    # Ø5 stainless shafts
COL_THREAD = "#4C545B"      # threaded portion, slightly darker
COL_TIRE = "#2A2A2E"
DASH = "#6A7278"
# Keep aliases so existing axle/pivot labels can share the steel colour.
COL_AXLE = COL_STEEL
COL_PIVOT = COL_STEEL


def shade_soft(tris, color, light=np.array([0.45, -0.35, 0.82]),
               ambient=0.42, gain=0.58):
    """Like RC.shade, but with tunable ambient for side elevations and ghosts."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    light = np.asarray(light, float)
    light = light / np.linalg.norm(light)
    ndotl = np.clip(n @ light, 0.0, 1.0)
    rgb = np.array(mcolors.to_rgb(color))
    shaded = rgb * (ambient + gain * ndotl)[:, None]
    return np.clip(shaded, 0, 1)

# Z offsets added to the assembled (use) pose. X/Y are unchanged.
DZ_CUP = 150.0
DZ_CYL = 60.0
DZ_CHASSIS = 24.0
DZ_ROCKER = -22.0
DZ_PADS = -52.0
DZ_BEARING = -74.0
DZ_TIRE = -128.0
# Screws explode along their insertion axes. The Ø5 shafts ride in the
# bearing layer (shaft through bearing, then into the fork). The M3×6
# set screws pull out along +n; the M3×20 pivot pulls off the
# clearance ear; the M5×16s hang below the chassis (they go in from
# below, into the cylinder bosses).
EXPLODE_SET_N = 16.0        # mm past the pad face
EXPLODE_PIVOT_S = 32.0      # mm past the clearance-ear face
Z_M5_HEAD = -5.0            # exploded z of the M5 head underside


def _setup_font():
    RC._setup_font()


def mid_xy():
    it, ot = _wheel_xy("IT"), _wheel_xy("OT")
    return ((it[0] + ot[0]) / 2.0, (it[1] + ot[1]) / 2.0)


def cup_z0():
    """Assembled z of the cup base (well floor, relief allowed for)."""
    return C.INTERFACE_Z + C.WELL_FLOOR_T - C.WELL_RELIEF


def make_cup_ghost() -> cq.Workplane:
    """Thin-wall taper of the Norme 9 oz, for a translucent ghost."""
    r0 = C.CUP_BASE_OD / 2.0
    r1 = C.CUP_RIM_OD / 2.0
    h = C.CUP_H
    wall = 0.9
    # Outer taper + a short rim bead.
    outer = (cq.Workplane("XZ")
             .polyline([(r0, 0.0), (r1, h), (r1 + 0.4, h),
                        (r1 + 0.4, h - 2.2), (r1 - wall, h - 2.2),
                        (r0 - wall, 0.0)]).close()
             .revolve(360))
    return outer


def make_screw_parts(nom_d: float, length: float, thread_l: float,
                     head_d: float, head_h: float, socket_af: float):
    """Simple machine screw along +X.

    Head occupies x = -head_h .. 0 (socket on the -X face). Smooth
    shank then a slightly thinner, separately coloured thread to
    length. Returns (head_and_shank, thread) workplanes.
    """
    unthread = max(length - thread_l, 0.4)
    head = cq.Workplane("YZ").circle(head_d / 2.0).extrude(-head_h)
    # Shallow hex socket so a cap-screw reads as a cap-screw.
    try:
        sock = (cq.Workplane("YZ")
                .workplane(offset=-head_h)
                .polygon(6, socket_af)
                .extrude(min(1.4, head_h - 0.4)))
        head = head.cut(sock)
    except Exception:
        pass
    shank = cq.Workplane("YZ").circle(nom_d / 2.0).extrude(unthread)
    head_shank = head.union(shank)
    thread = (cq.Workplane("YZ")
              .circle(nom_d * 0.90 / 2.0)
              .extrude(thread_l)
              .translate((unthread, 0.0, 0.0)))
    # Small tip chamfer, still on the thread solid.
    tip_l = min(0.8, thread_l * 0.2)
    tip = (cq.Workplane("YZ")
           .circle(nom_d * 0.70 / 2.0)
           .extrude(tip_l)
           .translate((length - tip_l, 0.0, 0.0)))
    thread = thread.union(tip)
    return head_shank, thread


def make_m3_parts(length: float):
    """M3 socket cap, fully threaded look past a 1 mm neck."""
    return make_screw_parts(
        nom_d=3.0, length=length, thread_l=length - 1.0,
        head_d=P.SCREWS["M3"]["head"], head_h=3.0, socket_af=2.5,
    )


def make_m5_parts(length: float):
    return make_screw_parts(
        nom_d=5.0, length=length, thread_l=length - 1.0,
        head_d=C.M5_HEAD_D, head_h=C.M5_HEAD_H, socket_af=4.0,
    )


def _orient_wheel(solid, lane: str, z: float = 0.0) -> cq.Workplane:
    x, y = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    return (solid
            .rotate((0, 0, 0), (0, 1, 0), -90)
            .rotate((0, 0, 0), (0, 0, 1), yaw)
            .translate((x, y, z)))


def _place_along_axle(*solids, origin, yaw):
    """Rotate +X solids to `yaw` and move the head face to `origin`."""
    def xf(sol):
        return (sol
                .rotate((0, 0, 0), (0, 0, 1), yaw)
                .translate(origin))
    return tuple(xf(s) for s in solids)


def place_set_screw(lane: str, z: float, n_extra: float):
    """M3×6 seat at n = 2.5 + 6, pulled out along +n by n_extra."""
    x0, y0 = _wheel_xy(lane)
    yaw = _axle_yaw("lead" if lane in ("IL", "OL") else "trail")
    ux, uy = _dir(yaw)
    nx, ny = -uy, ux
    s_c = grip_screw_pose(lane)[4]
    n_seat = C.SHAFT_D / 2.0 + C.RETAIN_SCREW_L
    n_head = n_seat + n_extra
    origin = (x0 + s_c * ux + n_head * nx, y0 + s_c * uy + n_head * ny, z)
    hole = (x0 + s_c * ux + C.GRIP_PAD_N * nx, y0 + s_c * uy + C.GRIP_PAD_N * ny, z)
    sh, th = make_m3_parts(C.RETAIN_SCREW_L)
    sh, th = _place_along_axle(sh, th, origin=origin, yaw=yaw - 90.0)
    return sh, th, hole, origin


def place_pivot_parts(z: float, s_extra: float = 0.0):
    mid_x, mid_y = mid_xy()
    piv_yaw = _axle_yaw("trail") + 90.0
    px, py = _dir(piv_yaw)
    s_hole = -(C.EAR_GAP / 2.0 + C.EAR_T_CLR)
    s_head = s_hole - s_extra
    origin = (mid_x + s_head * px, mid_y + s_head * py, z)
    hole = (mid_x + s_hole * px, mid_y + s_hole * py, z)
    tip = (mid_x + (s_head + C.PIVOT_SCREW_L) * px,
           mid_y + (s_head + C.PIVOT_SCREW_L) * py, z)
    sh, th = make_m3_parts(C.PIVOT_SCREW_L)
    sh, th = _place_along_axle(sh, th, origin=origin, yaw=piv_yaw)
    return sh, th, hole, origin, tip


def place_cyl_screw_parts(xy, z_head_bot: float):
    """M5×16 pointing up (+Z): head z_head_bot..+5, tip 16 above that."""
    sh, th = make_m5_parts(C.CYL_SCREW_L)
    hh = C.M5_HEAD_H

    def xf(sol):
        return (sol
                .rotate((0, 0, 0), (0, 1, 0), -90)
                .translate((xy[0], xy[1], z_head_bot + hh)))

    tip = (xy[0], xy[1], z_head_bot + hh + C.CYL_SCREW_L)
    head = (xy[0], xy[1], z_head_bot)
    return xf(sh), xf(th), tip, head


def place_pads(z_off: float):
    return [p.translate((0, 0, z_off)) for p in H.pads()]


def _seg(a, b):
    """A 3-D dashed-line segment as ((x,y,z), (x,y,z))."""
    return (tuple(float(v) for v in a), tuple(float(v) for v in b))


def build_exploded():
    """Return (items, lines, anchors). Items are (name, shape, color, alpha, tol)."""
    items = []
    mid_x, mid_y = mid_xy()

    # --- cup ---
    cup = make_cup_ghost().translate((0, 0, cup_z0() + DZ_CUP))
    items.append(("cup", cup, COL_CUP, 0.28, 0.22))

    # --- cylinder ---
    cyl = make_cylinder().translate((0, 0, C.INTERFACE_Z + DZ_CYL))
    items.append(("cyl", cyl, COL_CYL, 1.0, 0.35))

    # --- chassis ---
    ch = make_chassis().translate((0, 0, DZ_CHASSIS))
    items.append(("chassis", ch, COL_CHASSIS, 1.0, 0.4))

    # --- M5×16 cup-holder screws, hanging below the chassis (they go in
    # from below through the plate into the cylinder bosses) ---
    m5_heads, m5_tips = [], []
    for i, xy in enumerate(_cyl_pads()):
        sh, th, tip, head = place_cyl_screw_parts(xy, Z_M5_HEAD)
        items.append((f"m5_{i}", sh, COL_HEAD, 1.0, 0.30))
        items.append((f"m5t_{i}", th, COL_THREAD, 1.0, 0.30))
        m5_heads.append(head)
        m5_tips.append(tip)

    # --- rocker ---
    rk = make_rocker().translate((0, 0, DZ_ROCKER))
    items.append(("rocker", rk, COL_ROCKER, 1.0, 0.55))

    # --- M3×20 pivot, exploded out the clearance-ear side ---
    pv_sh, pv_th, pv_hole, pv_head, pv_tip = place_pivot_parts(
        C.PIVOT_Z + DZ_ROCKER, EXPLODE_PIVOT_S,
    )
    items.append(("pivot", pv_sh, COL_HEAD, 1.0, 0.30))
    items.append(("pivott", pv_th, COL_THREAD, 1.0, 0.30))

    # --- M3×6 set screws (OL on the chassis, IT/OT on the rocker) ---
    set_meta = {}
    for lane in ("OL", "IT", "OT"):
        z_fork = DZ_CHASSIS if lane == "OL" else DZ_ROCKER
        sh, th, hole, head = place_set_screw(lane, z_fork, EXPLODE_SET_N)
        items.append((f"set_{lane}", sh, COL_HEAD, 1.0, 0.25))
        items.append((f"sett_{lane}", th, COL_THREAD, 1.0, 0.25))
        set_meta[lane] = dict(hole=hole, head=head)

    # --- pads ---
    for i, pad in enumerate(place_pads(DZ_PADS)):
        items.append((f"pad_{i}", pad, COL_PAD, 1.0, 0.35))

    # --- bearings + Ø5 shafts (shaft through bearing, then into the fork) ---
    for lane in ("IL", "OL", "IT", "OT"):
        brg = _orient_wheel(make_bearing(), lane, DZ_BEARING)
        items.append((f"brg_{lane}", brg, COL_BEARING, 1.0, 0.35))
        items.append((f"shaft_{lane}", H.shaft(lane).translate((0, 0, DZ_BEARING)),
                      COL_SHOULDER, 1.0, 0.25))

    # --- tires ---
    for lane in ("IL", "OL", "IT", "OT"):
        tire = _orient_wheel(
            make_tire().translate((0, 0, -C.TIRE_W / 2.0)), lane, DZ_TIRE
        )
        items.append((f"tire_{lane}", tire, COL_TIRE, 1.0, 0.4))

    # Dashed assembly lines.
    lines = []
    z_cyl_bot = C.INTERFACE_Z + DZ_CYL
    z_ch_top = C.INTERFACE_Z + DZ_CHASSIS
    lines.append(_seg((0.0, 0.0, z_ch_top), (0.0, 0.0, z_cyl_bot)))

    z_rk_piv = C.PIVOT_Z + DZ_ROCKER
    z_rk_top = 8.0 + DZ_ROCKER
    z_ch_ear = C.TIE_Z0 + DZ_CHASSIS
    z_pad_top = 8.0 + C.PAD_T + DZ_PADS
    lines.append(_seg((mid_x, mid_y, z_rk_top + C.PAD_T), (mid_x, mid_y, z_ch_ear)))
    lines.append(_seg((mid_x, mid_y, z_pad_top), (mid_x, mid_y, z_rk_piv - 6.0)))

    for lane in ("IL", "OL", "IT", "OT"):
        x, y = _wheel_xy(lane)
        z_fork = DZ_CHASSIS if lane in ("IL", "OL") else DZ_ROCKER
        lines.append(_seg((x, y, DZ_TIRE), (x, y, DZ_BEARING)))
        lines.append(_seg((x, y, DZ_BEARING), (x, y, z_fork)))
    for lane, m in set_meta.items():
        lines.append(_seg(m["head"], m["hole"]))
    lines.append(_seg(pv_tip, pv_hole))
    # M5s: tip up to the plate underside hole.
    z_plate_bot = C.INTERFACE_Z - C.CHASSIS_PLATE_T + DZ_CHASSIS
    for tip in m5_tips:
        lines.append(_seg(tip, (tip[0], tip[1], z_plate_bot)))

    ol = _wheel_xy("OL")
    ot = _wheel_xy("OT")
    m5_anchor = max(m5_heads, key=lambda p: p[1])
    anchors = [
        ("Norme 9 oz cup",
         (0.0, 0.0, cup_z0() + C.CUP_H * 0.55 + DZ_CUP), COL_CUP_RIM, "R"),
        ("Ø90 mm cylinder  (PETG)",
         (0.0, 8.0, C.INTERFACE_Z + C.CYL_H * 0.55 + DZ_CYL), COL_CYL, "R"),
        ("chassis  (PETG)",
         (8.0, 10.0, 18.0 + DZ_CHASSIS), COL_CHASSIS, "R"),
        ("M5×16  ×4  (up from below)",
         m5_anchor, COL_STEEL, "L"),
        ("M3×6 set screw  ×3",
         set_meta["OL"]["head"], COL_STEEL, "L"),
        ("trail rocker  (PETG)",
         (mid_x, mid_y - 6.0, 8.0 + DZ_ROCKER), COL_ROCKER, "L"),
        ("M3×20 pivot",
         pv_head, COL_STEEL, "L"),
        ("TPU rocker pads  ×2",
         (mid_x, mid_y, 8.5 + DZ_PADS), COL_PAD, "L"),
        ("MR105 bearings  ×4",
         (ol[0], ol[1], DZ_BEARING), COL_BEARING, "R"),
        ("Ø5 stainless shaft  ×4\n(3 × 13.7, 1 × 10.5 mm)",
         (_wheel_xy("IT")[0], _wheel_xy("IT")[1], DZ_BEARING), COL_SHOULDER, "L"),
        ("TPU 95A tires  ×4",
         (ot[0], ot[1], DZ_TIRE), COL_TIRE, "R"),
    ]
    return items, lines, anchors


# ---------------------------------------------------------------------------
# 2-D projection (painter's algorithm) — clean labels, correct occlusion
# ---------------------------------------------------------------------------

def view_matrix(elev_deg: float, azim_deg: float):
    """World -> camera. Camera looks along -Z_cam; +Y_cam is up, +X_cam right."""
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    # Match matplotlib Axes3D: azim is the azimuth of the eye in the XY
    # plane (0° looks from +X toward the origin? mpl default azim=-60).
    # Empirical matplotlib-compatible transform:
    # First rotate the world around Z by -(azim-90) so the view direction
    # in XY points toward -Y, then around X by -elev? We'll use a
    # standard look-at from spherical coordinates.
    # Eye at (cos(el)*cos(az), cos(el)*sin(az), sin(el)), looking at origin,
    # up = +Z.
    eye = np.array([
        math.cos(el) * math.cos(az),
        math.cos(el) * math.sin(az),
        math.sin(el),
    ])
    up = np.array([0.0, 0.0, 1.0])
    fwd = -eye / np.linalg.norm(eye)          # toward origin from the eye
    # matplotlib's azim is the azimuth of the *view* (the direction the
    # camera points?). We'll just pick a consistent 3/4. Right = up × (-fwd)
    # wait: right = fwd × up?  Standard camera: z_cam = -fwd (from eye to
    # target is -z? Camera looks down -Z, so z_cam axis points at the
    # scene? Convention: camera looks along -Z_cam, so Z_cam = eye (from
    # origin to eye), X_cam = normalize(up × Z_cam), Y_cam = Z_cam × X_cam.
    z_c = eye / np.linalg.norm(eye)
    x_c = np.cross(up, z_c)
    n = np.linalg.norm(x_c)
    if n < 1e-9:
        x_c = np.array([1.0, 0.0, 0.0])
    else:
        x_c = x_c / n
    y_c = np.cross(z_c, x_c)
    M = np.stack([x_c, y_c, z_c], axis=0)  # 3x3, rows are camera axes
    return M


def project_pts(pts, M):
    """pts (N,3) -> (x2d, y2d, depth). Larger depth is farther from camera."""
    cam = pts @ M.T
    return cam[:, 0], cam[:, 1], cam[:, 2]


def mesh_tris(shape, tol):
    return RC.mesh(shape, tol)


def draw_solid_2d(ax, tris, color, M, light, alpha=1.0, zorder=1,
                  ambient=0.42, gain=0.58):
    if len(tris) == 0:
        return
    flat = tris.reshape(-1, 3)
    x, y, d = project_pts(flat, M)
    p2 = np.column_stack([x, y]).reshape(-1, 3, 2)
    depth = d.reshape(-1, 3).mean(axis=1)
    fc = shade_soft(tris, color, light=light, ambient=ambient, gain=gain)
    # z_cam points from the origin toward the eye, so smaller z_cam is
    # farther. Draw far first.
    order = np.argsort(depth)
    p2 = p2[order]
    fc = fc[order]
    col = PolyCollection(
        p2, facecolors=fc, edgecolors="none", linewidths=0,
        alpha=alpha, zorder=zorder,
    )
    ax.add_collection(col)


def draw_lines_2d(ax, lines, M, zorder=8):
    segs = []
    for a, b in lines:
        a = np.array(a, float)
        b = np.array(b, float)
        x2, y2, _ = project_pts(np.stack([a, b]), M)
        segs.append([(x2[0], y2[0]), (x2[1], y2[1])])
    lc = LineCollection(
        segs, colors=DASH, linewidths=0.7, linestyles=(0, (1.6, 1.4)),
        alpha=0.85, zorder=zorder,
    )
    ax.add_collection(lc)


def _label_box(ax, text, xy, color, ha, va="center", zorder=20):
    """Text with a small cream chip so it stays readable over the mesh."""
    t = ax.text(
        xy[0], xy[1], text, color=color, fontsize=8.5, ha=ha, va=va,
        zorder=zorder + 1,
        bbox=dict(boxstyle="round,pad=0.28", facecolor=CREAM,
                  edgecolor="none", alpha=0.92),
    )
    return t


def place_labels(ax, anchors, M, side_pad=1.0, min_gap=0.0):
    """Put labels in left/right columns with non-crossing elbow leaders.

    Labels stay close to their anchor's projected Y and are only nudged
    enough to keep a minimum gap, so leaders stay short.
    """
    rows = []
    for name, xyz, color, side in anchors:
        x2, y2, _ = project_pts(np.array(xyz, float)[None, :], M)
        rows.append(dict(name=name, ax=float(x2[0]), ay=float(y2[0]),
                         color=color, side=side))

    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    xr = xlim[1] - xlim[0]
    yr = ylim[1] - ylim[0]
    xL = xlim[0] + 0.035 * xr
    xR = xlim[1] - 0.035 * xr
    # ~ one line of 8.5 pt text plus padding, in data units.
    gap = max(min_gap, 0.048 * yr)
    y_top = ylim[1] - 0.06 * yr
    y_bot = ylim[0] + 0.08 * yr

    def layout(side):
        group = [r for r in rows if r["side"] == side]
        group.sort(key=lambda r: -r["ay"])
        n = len(group)
        if n == 0:
            return group
        ys = [min(y_top, max(y_bot, g["ay"])) for g in group]
        for i in range(1, n):
            ys[i] = min(ys[i], ys[i - 1] - gap)
        if ys[-1] < y_bot:
            ys[-1] = y_bot
            for i in range(n - 2, -1, -1):
                ys[i] = max(ys[i], ys[i + 1] + gap)
            if ys[0] > y_top:
                # Uniformly compress into the column.
                span = gap * (n - 1)
                top = min(y_top, y_bot + span)
                bot = top - span
                if n == 1:
                    ys = [(y_top + y_bot) / 2.0]
                else:
                    ys = [top - i * (top - bot) / (n - 1) for i in range(n)]
        for g, y in zip(group, ys):
            g["ly"] = y
            g["lx"] = xR if side == "R" else xL
        return group

    placed = layout("L") + layout("R")
    for g in placed:
        ha = "left" if g["side"] == "R" else "right"
        _label_box(ax, g["name"], (g["lx"], g["ly"]), g["color"], ha=ha)
        inward = 0.028 * xr
        kx = g["lx"] + (inward if g["side"] == "L" else -inward)
        ky = g["ly"]
        ax.plot(
            [g["lx"], kx, g["ax"]], [g["ly"], ky, g["ay"]],
            color=g["color"], lw=0.8, solid_capstyle="round",
            zorder=19, alpha=0.95,
        )
        ax.scatter([g["ax"]], [g["ay"]], s=9, color=g["color"],
                   zorder=19, linewidths=0)


def _style_2d(ax, title=None):
    ax.set_facecolor(CREAM)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, color=INK, fontsize=14, loc="left", pad=10)


def frame_limits(items, lines, M, pad_frac=0.08, extra_left=0.28, extra_right=0.28,
                 extra_top=0.10, extra_bot=0.10):
    xs, ys = [], []
    for name, shape, color, alpha, tol in items:
        tris = mesh_tris(shape, tol)
        if len(tris) == 0:
            continue
        x, y, _ = project_pts(tris.reshape(-1, 3), M)
        xs.append(x); ys.append(y)
    for a, b in lines:
        pts = np.array([a, b], float)
        x2, y2, _ = project_pts(pts, M)
        xs.append(x2); ys.append(y2)
    xs = np.concatenate(xs)
    ys = np.concatenate(ys)
    xmin, xmax = float(xs.min()), float(xs.max())
    ymin, ymax = float(ys.min()), float(ys.max())
    dx, dy = xmax - xmin, ymax - ymin
    xmin -= extra_left * dx
    xmax += extra_right * dx
    ymin -= extra_bot * dy
    ymax += extra_top * dy
    # Equal aspect will expand one axis later; leave as is.
    return xmin, xmax, ymin, ymax


def render_iso(items, lines, anchors):
    _setup_font()
    # 3/4 view from the outboard / slightly aft-of-lead quarter.
    # azim is the eye's azimuth in the XY plane (from +X toward +Y).
    elev, azim = 16.0, -48.0
    M = view_matrix(elev, azim)
    light = np.array([0.45, -0.35, 0.82])

    fig, ax = plt.subplots(figsize=(11.4, 14.2), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    xmin, xmax, ymin, ymax = frame_limits(
        items, lines, M, extra_left=0.42, extra_right=0.48,
        extra_top=0.12, extra_bot=0.14,
    )
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    # Draw opaque solids first (global painter), then dashed lines,
    # then the translucent cup on top so it reads as a ghost.
    opaque = [(n, s, c, a, t) for (n, s, c, a, t) in items if a >= 0.99]
    ghosts = [(n, s, c, a, t) for (n, s, c, a, t) in items if a < 0.99]

    # Merge opaque triangles for a single sort.
    all_tris = []
    all_cols = []
    all_color = []
    for name, shape, color, alpha, tol in opaque:
        tris = mesh_tris(shape, tol)
        if len(tris) == 0:
            continue
        all_tris.append(tris)
        all_cols.append(np.repeat(color, len(tris)))
        # we'll shade per batch instead
        draw_solid_2d(ax, tris, color, M, light, alpha=1.0, zorder=2)

    draw_lines_2d(ax, lines, M, zorder=6)

    for name, shape, color, alpha, tol in ghosts:
        tris = mesh_tris(shape, tol)
        draw_solid_2d(ax, tris, color, M, light, alpha=alpha, zorder=7,
                      ambient=0.72, gain=0.28)
        # Rim as a darker edge band: draw a few circles at the rim.
        # Approximate by overlaying a slightly darker, thinner-alpha mesh
        # is enough; add a projected rim polyline.
        z_rim = cup_z0() + C.CUP_H + DZ_CUP
        r = C.CUP_RIM_OD / 2.0 + 0.4
        th = np.linspace(0, 2 * math.pi, 80)
        pts = np.column_stack([r * np.cos(th), r * np.sin(th),
                               np.full_like(th, z_rim)])
        x2, y2, _ = project_pts(pts, M)
        ax.plot(x2, y2, color=COL_CUP_RIM, lw=1.3, alpha=0.9, zorder=8)

    place_labels(ax, anchors, M)
    _style_2d(ax)
    fig.text(0.07, 0.965, "v2.4 carriage  —  Z-exploded",
             color=INK, fontsize=15, ha="left")
    fig.text(
        0.07, 0.025,
        "Printed parts and the cup are pulled apart along Z.  "
        "Screws are pulled out along their own insertion axes.  "
        "The cylinder is the keel — the deck hole drives it around the ring.",
        color=INK, fontsize=8, alpha=0.85,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.98))
    path = RENDERS / "carriage_z_exploded.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")
    return path



def draw_cup_side_ghost(ax, M):
    """Translucent trapezoid of the Norme cup in the side elevation."""
    z0 = cup_z0() + DZ_CUP
    z1 = z0 + C.CUP_H
    r0 = C.CUP_BASE_OD / 2.0
    r1 = C.CUP_RIM_OD / 2.0 + 0.4
    # Four corners in world XY=0, then the silhouette at +/- radius on Y.
    corners = np.array([
        [0.0, -r0, z0],
        [0.0,  r0, z0],
        [0.0,  r1, z1],
        [0.0, -r1, z1],
    ])
    x2, y2, _ = project_pts(corners, M)
    poly = np.column_stack([x2, y2])
    ax.add_patch(plt.Polygon(
        poly, closed=True, facecolor=COL_CUP, edgecolor="#8A908C",
        linewidth=0.8, alpha=0.40, zorder=7,
    ))
    # Rim (top edge) in the cup accent colour.
    ax.plot([x2[2], x2[3]], [y2[2], y2[3]],
            color=COL_CUP_RIM, lw=1.6, solid_capstyle="butt", zorder=8)
    # Light generators (the two sides) and the base.
    ax.plot([x2[3], x2[0], x2[1], x2[2]], [y2[3], y2[0], y2[1], y2[2]],
            color="#7A807C", lw=0.7, alpha=0.85, zorder=8)


def render_side(items, lines, anchors):
    """Orthographic side elevation: looking along +X (from the machine centre)."""
    _setup_font()
    # Camera on -X (machine centre), looking toward +X (outboard).
    # x2d = Y (lead to the right), y2d = Z, depth = -X so outboard is far.
    M = np.array([
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [-1.0, 0.0, 0.0],
    ])
    # Light from the camera side (inboard) and slightly above.
    light = np.array([-0.70, 0.18, 0.69])

    fig, ax = plt.subplots(figsize=(11.6, 14.2), facecolor=CREAM)
    ax.set_facecolor(CREAM)
    xmin, xmax, ymin, ymax = frame_limits(
        items, lines, M, extra_left=0.22, extra_right=0.55,
        extra_top=0.12, extra_bot=0.12,
    )
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    opaque = [(n, s, c, a, t) for (n, s, c, a, t) in items if a >= 0.99]
    ghosts = [(n, s, c, a, t) for (n, s, c, a, t) in items if a < 0.99]
    for name, shape, color, alpha, tol in opaque:
        tris = mesh_tris(shape, tol)
        draw_solid_2d(ax, tris, color, M, light, alpha=1.0, zorder=2,
                      ambient=0.58, gain=0.42)
    draw_lines_2d(ax, lines, M, zorder=6)
    # Cup as a clean 2-D ghost outline (the meshed wall stripes in
    # orthographic side view). Fill + generators + red rim.
    draw_cup_side_ghost(ax, M)

    # On the side view, put every label on the right so leaders don't
    # cross the stack. Override the side flag.
    side_anchors = [(n, xyz, c, "R") for (n, xyz, c, _) in anchors]
    place_labels(ax, side_anchors, M)

    _style_2d(ax)
    fig.text(0.07, 0.965, "v2.4 carriage  —  Z-exploded, side elevation",
             color=INK, fontsize=15, ha="left")
    # Small 'trail / lead' cues at the bottom of the parts cloud.
    fig.text(
        0.07, 0.025,
        "Orthographic side view, looking out from the machine centre.  "
        "Trail (rear) is to the left, lead (front) to the right.  "
        "Screws are pulled out along their insertion axes.",
        color=INK, fontsize=8, alpha=0.85,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.98))
    path = RENDERS / "carriage_z_exploded_side.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close()
    print(f"  wrote {path}")
    return path


if __name__ == "__main__":
    print("Building exploded carriage (geometry unchanged) ...", flush=True)
    items, lines, anchors = build_exploded()
    print(f"  {len(items)} solids, {len(lines)} assembly lines", flush=True)
    render_iso(items, lines, anchors)
    render_side(items, lines, anchors)
    print("done.")
