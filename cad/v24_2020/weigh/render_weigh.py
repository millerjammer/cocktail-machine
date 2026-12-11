"""Renders for the v2.4 weigh stations."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
from cadquery import importers
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, FancyArrowPatch
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib import colors as mcolors
from matplotlib.collections import PolyCollection

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import params as P
import wparams as W
from parts import (
    make_cell, make_spacer, make_base, make_frame, make_hx711_clip,
    place_cell, place_base, place_spacer_fixed, place_spacer_loaded,
    station_origin, fix_world, load_world, make_screw,
)
from frame import make_frame as make_2020

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
PARENT_STEP = HERE.parent / "step"
PARENT_RENDERS = HERE.parent / "renders"

CREAM = "#F6F3EC"
INK = "#1C2428"
ALU = "#C4C8CC"
TEAL = "#1B8A8C"
ORANGE = "#C47A12"
AMBER = "#C0561A"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")


def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def mesh(shape, tol=0.6):
    shp = shape.val() if hasattr(shape, "val") else shape
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], float)
    f = np.asarray(faces, int)
    return v[f]


def shade(tris, color, light=np.array([0.45, -0.35, 0.82])):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    light = light / np.linalg.norm(light)
    ndotl = np.clip(n @ light, 0.0, 1.0)
    rgb = np.array(mcolors.to_rgb(color))
    shaded = rgb * (0.28 + 0.72 * ndotl)[:, None]
    return np.clip(shaded, 0, 1)


def add_mesh(ax, shape, color, tol=0.6, alpha=1.0):
    tris = mesh(shape, tol)
    if len(tris) == 0:
        return 0
    fc = shade(tris, color)
    ax.add_collection3d(Poly3DCollection(list(tris), facecolors=fc,
                                         edgecolors="none", linewidths=0,
                                         alpha=alpha))
    return len(tris)


def style_3d(ax, lims, elev=22, azim=-55):
    ax.set_facecolor(CREAM)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor((0.96, 0.95, 0.93, 1))
        pane.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.grid(False)
    ax.view_init(elev=elev, azim=azim)
    (x0, x1), (y0, y1), (z0, z1) = lims
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_zlim(z0, z1)
    try:
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
    except Exception:
        pass
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.tick_params(labelsize=7)


def load_tracks():
    out = {}
    for n in ("NE", "NW", "SW", "SE"):
        out[n] = importers.importStep(str(PARENT_STEP / f"track_{n}.step"))
    return out


# ---------------------------------------------------------------------------
# 1. Exploded one station (load)
# ---------------------------------------------------------------------------
_screw = make_screw


def render_exploded(name="load", fname="weigh_exploded.png", title=None):
    """Exploded view of one station. All eight are the same stack; `name`
    picks which station (and so which base, side or corner) is shown."""
    st = W.station_by_name(name)
    kind = "corner" if W.is_corner(name) else "side"
    gaps = {"screw_f": -30, "base": 0, "spacer_fixed": 18, "cell": 36,
            "spacer_loaded": 58, "frame": 80, "screw_l": 135}
    z_fix_seat = W.Z_SHELF_BOT + W.CB_H
    z_ld_seat = W.Z_BRIDGE_TOP - W.CB_H
    fig = plt.figure(figsize=(11.2, 9.2))
    fig.patch.set_facecolor(CREAM)
    ax = fig.add_subplot(111, projection="3d")
    parts = [
        (place_base(kind, st).translate((0, 0, gaps["base"])), TEAL),
        (place_spacer_fixed(st).translate((0, 0, gaps["spacer_fixed"])), "#C9A227"),
        (place_cell(st).translate((0, 0, gaps["cell"])), ALU),
        (place_spacer_loaded(st).translate((0, 0, gaps["spacer_loaded"])), "#C9A227"),
        (make_frame(st).translate((0, 0, gaps["frame"])), ORANGE),
    ]
    for x, y in fix_world(st):
        parts.append((_screw(x, y, z_fix_seat, True).translate((0, 0, gaps["screw_f"])), "#4B5358"))
    # loaded-end screws float above the tallest pad of the exploded frame
    frame_top = max(b.zmax for b in (p.val().BoundingBox() for p, _ in parts))
    g_l = frame_top + 14.0 - (z_ld_seat - 16.0)
    for x, y in load_world(st):
        parts.append((_screw(x, y, z_ld_seat, False).translate((0, 0, g_l)), "#4B5358"))
    n = 0
    for shp, col in parts:
        n += add_mesh(ax, shp, col, tol=0.45)
    print("  exploded tris", n, name)
    bbs = [p.val().BoundingBox() for p, _ in parts]
    x0 = min(b.xmin for b in bbs); x1 = max(b.xmax for b in bbs)
    y0 = min(b.ymin for b in bbs); y1 = max(b.ymax for b in bbs)
    z1 = max(b.zmax for b in bbs); z0 = min(b.zmin for b in bbs)
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    sz = max(x1 - x0, y1 - y0) / 2 + 10
    style_3d(ax, ((c[0] - sz, c[0] + sz), (c[1] - sz, c[1] + sz), (z0 - 5, z1 + 10)),
             elev=18, azim=-60)
    ax.set_title(title or f"v2.4  ·  weigh station, exploded  ·  {name} ({kind} base; same stack at all 8)",
                 color=INK, fontsize=13, pad=8)
    from matplotlib.patches import Patch
    fig.legend(handles=[
        Patch(facecolor="#4B5358", label="M4×16 button ×2 from below  —  base + spacer into the cell"),
        Patch(facecolor=TEAL, label=f"1  {kind} base  —  M5×10 into the 2020"),
        Patch(facecolor="#C9A227", label="2, 4  4 mm spacers (identical, Ø4.5 holes)"),
        Patch(facecolor=ALU, label="3  1 kg cell, 75 mm  —  4 × M4 threaded"),
        Patch(facecolor=ORANGE, label=f"5  weigh_frame_{name} + 4 pads"),
        Patch(facecolor="#4B5358", label="M4×16 button ×2 from above  —  plate + spacer into the cell"),
    ], loc="center right", frameon=False, fontsize=8, labelcolor=INK)
    fig.subplots_adjust(left=0.04, right=0.76, bottom=0.04, top=0.92)
    path = RENDERS / fname
    fig.savefig(path, dpi=155, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


# ---------------------------------------------------------------------------
# 2. Section through the load station (cell axis + pads)
# ---------------------------------------------------------------------------
def _half(wp, origin, normal):
    """Cut wp by a half-space: keep the side of plane through origin, +normal."""
    # A large box on the +normal side
    # Build a 400 mm box whose -X face is the plane, then rotate/translate.
    box = (cq.Workplane("XY")
           .box(400, 400, 400, centered=(False, True, True))  # x=0..400
           .translate((0, 0, 0)))
    nx, ny, nz = normal
    # rotate +X to normal
    # first yaw
    yaw = math.degrees(math.atan2(ny, nx))
    pitch = math.degrees(math.atan2(nz, math.hypot(nx, ny)))
    box = (box.rotate((0, 0, 0), (0, 1, 0), -pitch)
              .rotate((0, 0, 0), (0, 0, 1), yaw)
              .translate(origin))
    try:
        return wp.intersect(box)
    except Exception:
        return wp


def render_section():
    st = W.station_by_name("load")
    # Section plane is the vertical plane through the station radius? Better:
    # a plane through the cell axis (tangent = -X at load) so we see the
    # bar's length, the two spacers, the pads in the rails, and the stop.
    # At load the cell is along -X at y=134. A cut looking toward +Y
    # (plane Y=134, keep y<=134 or a thin slab) as a front elevation.
    # I'll take a 2 mm slab around y=134 and also draw a 2D schematic.
    fig = plt.figure(figsize=(12.0, 7.8))
    fig.patch.set_facecolor(CREAM)
    ax = fig.add_subplot(111)
    ax.set_facecolor(CREAM)

    # 2-D side elevation: X horizontal, Z vertical, looking +Y (from front
    # of the cell?). Cell along X at y=134. Draw the stack as rectangles.
    # Use actual bboxes projected, plus a clean schematic of the load path.
    z_rail = W.rail_z(st["proc"])
    # track floor and a rail rectangle
    ax.add_patch(Rectangle((-168, P.Z_FLOOR_BOT), 336, P.FLOOR_T,
                           facecolor="#B8B0A4", edgecolor=INK, lw=0.6, label="track floor"))
    # two rail stubs on either side of a pad, at IL? For a section through
    # y=134 we cut through r=134, which is between IT (124) and OL (144).
    # Better section: through y=122 (IT pad) or a composite diagram.
    # I'll draw a schematic section along the *radial* plane of the station
    # (the YZ plane at load, x=0): we see the four lane positions as a
    # cut across the track, the pads in the windows, the stem, the cell
    # end-on, the base, and the 2020.
    # At x=0 (station radial plane):
    # - 2020 at y=180-200, z=0-20
    # - cell is along X so at x=0 we see the cell's M4 end cross-section
    #   (12.7 x 12.7) at y=134, z=15-27.7
    # - pads at IL (y=112.5 at x=-18? they aren't on x=0)
    # The lead pads are off the x=0 plane.
    # A radial section at machine 90° (the Y axis) won't cut the pads cleanly.
    #
    # I'll draw TWO panels: (left) section along the cell (XZ at y=134)
    # showing the load path; (right) section across the track (YZ at the
    # lead-pad plane-ish) showing pads flush in the windows.

    ax.axis("off")
    # We'll use two axes instead
    plt.close(fig)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 6.6))
    fig.patch.set_facecolor(CREAM)
    for a in (ax1, ax2):
        a.set_facecolor(CREAM)

    # --- ax1: along the cell, X vs Z, y≈134 (load) ---
    # 2020 not really in this slice (it's at y=180). Show the base spine
    # under the cell, cell, spacers, frame plate, one stem? stems aren't
    # on y=134 exactly... the plate is. And the anvil is inward.
    # Draw from measured z stack, x from -80 to 20 (cell along -X).
    def rect(ax, x0, z0, w, h, fc, ec=INK, lw=0.6, alpha=1, zorder=2, **k):
        ax.add_patch(Rectangle((x0, z0), w, h, facecolor=fc, edgecolor=ec,
                               lw=lw, alpha=alpha, zorder=zorder, **k))

    # cell along X (tangent is -X at load): loaded tip at x=+10.5, fixed tip at x=-64.5
    xl = -W.T_LOADED_TIP
    rect(ax1, xl - W.CELL_L, W.Z_CELL_BOT, W.CELL_L, W.CELL_H, ALU, lw=0.8, zorder=3)
    ax1.text(xl - 37.5, W.Z_CELL_BOT + 6.3, "1 kg bar, 75 mm", ha="center", va="center",
             fontsize=8, color=INK, zorder=4)
    # spacers (24 mm), fixed one centred at t=54, loaded one at t=0
    rect(ax1, -54 - W.SPACER_L / 2, W.Z_SHELF_TOP, W.SPACER_L, W.SPACER_H, "#C9A227", zorder=3)
    rect(ax1, -W.SPACER_L / 2, W.Z_CELL_TOP, W.SPACER_L, W.SPACER_H, "#C9A227", zorder=3)
    # the four M4 screws (button heads in 3 mm pockets, 16 mm long)
    zf = W.Z_SHELF_BOT + W.CB_H
    zl = W.Z_BRIDGE_TOP - W.CB_H
    for t in W.T_FIX:
        rect(ax1, -t - 2, zf, 4, 16, "#4B5358", zorder=5)
        rect(ax1, -t - 3.8, zf - 2.2, 7.6, 2.2, "#4B5358", zorder=5)
    for t in W.T_LOAD:
        rect(ax1, -t - 2, zl - 16, 4, 16, "#4B5358", zorder=5)
        rect(ax1, -t - 3.8, zl, 7.6, 2.2, "#4B5358", zorder=5)
    # shelf under fixed end (and spine under the bar)
    rect(ax1, -70, W.Z_SHELF_BOT, 90, W.SHELF_T, TEAL, zorder=2)  # shelf (pockets not drawn)
    # anvil (offset inward, so it's behind this slice — still draw as a dashed ghost
    # actually anvil is at y=118, not in this slice). Skip.
    # bridge plate
    rect(ax1, -20, W.Z_BRIDGE_BOT, 50, W.BRIDGE_T, ORANGE, zorder=3)
    # a representative stem + pad (the plate extends; draw one stem at x=0)
    rect(ax1, -3.5, W.Z_BRIDGE_TOP, 7, z_rail - W.Z_BRIDGE_TOP, ORANGE, zorder=3)
    rect(ax1, -3.5, z_rail - 0.2, 7, 0.4, "#6B3B08", zorder=4)  # pad top
    # track floor + rails as dashed, not in this exact x but for context
    ax1.axhline(P.Z_FLOOR_BOT, color="#8A8378", ls="--", lw=0.6)
    ax1.axhline(P.Z_FLOOR_TOP, color="#8A8378", ls="--", lw=0.6)
    ax1.axhline(z_rail, color=AMBER, ls="-", lw=1.0, zorder=1)
    ax1.text(22, z_rail + 1.5, f"rail top  {z_rail:.0f} mm", fontsize=7, color=AMBER)
    ax1.text(22, P.Z_FLOOR_TOP - 2, "floor", fontsize=7, color="#8A8378")
    # load path arrows
    ax1.annotate("wheels sit here", xy=(0, z_rail), xytext=(0, z_rail + 14),
                 ha="center", fontsize=8, color=INK,
                 arrowprops=dict(arrowstyle="->", color=INK))
    ax1.annotate("", xy=(0, W.Z_CELL_BOT + 2), xytext=(0, z_rail - 1),
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.2))
    ax1.text(8, 45, "load path", fontsize=8, color=AMBER, rotation=90, va="center")
    # M5 / M4 notes
    ax1.text(-54, -7.5, "fixed end: 2 × M4×16 from below\n(cable end, toward the 2020)", ha="center", fontsize=7, color=INK)
    ax1.text(0, -7.5, "loaded end: 2 × M4×16 from above", ha="center", fontsize=7, color=INK)
    ax1.set_xlim(-90, 45)  # 10 mm holes; 44 mm between the inner pair
    ax1.set_ylim(-12, 80)
    ax1.set_aspect("equal")
    ax1.set_xlabel("X (mm)   along the cell")
    ax1.set_ylabel("Z (mm)")
    ax1.set_title("Section along the cell   (load station)", loc="left", fontsize=10, color=INK)

    # --- ax2: across the track, looking along the tangent, Y vs Z ---
    # 2020 at y=180-200, z=0-20
    rect(ax2, 180, 0, 20, 20, ALU, lw=0.8)
    ax2.plot([180, 180], [0, 20], color="#8E949A", lw=1.2)  # inner slot
    ax2.plot([190, 190], [0, 20], color="#8E949A", lw=0.8)
    # base ear against y=180
    rect(ax2, 180 - 8, 6, 8, 12, TEAL)
    # cell end-on at y=134
    rect(ax2, 134 - 6.35, W.Z_CELL_BOT, 12.7, W.CELL_H, ALU, zorder=3)
    # shelf / arm from under the cell out to the 2020 ear
    rect(ax2, 122, W.Z_SHELF_BOT, 180 - 8 - 122, W.SHELF_T, TEAL, zorder=2)
    # plate spans all four lanes
    rect(ax2, 106, W.Z_BRIDGE_BOT, 56, W.BRIDGE_T, ORANGE, zorder=3)
    # four pads at IL 114, IT 124, OL 144, OT 154
    for r, lab in ((114, "IL"), (124, "IT"), (144, "OL"), (154, "OT")):
        # window gap 10.4 mm, pad 7 mm
        rect(ax2, r - 5.2, P.Z_FLOOR_BOT - 1, 10.4, z_rail - (P.Z_FLOOR_BOT - 1) + 2,
             "#E8E2D6", ec="#8A8378", lw=0.5, alpha=0.9, zorder=1)
        rect(ax2, r - 3.5, W.Z_BRIDGE_TOP, 7, z_rail - W.Z_BRIDGE_TOP, ORANGE, zorder=4)
        ax2.text(r, z_rail + 4, lab, ha="center", fontsize=7, color=INK)
    # floor
    rect(ax2, 100, P.Z_FLOOR_BOT, 68, P.FLOOR_T, "#B8B0A4", alpha=0.55, zorder=2)
    # flush dimension
    ax2.annotate("", xy=(160, z_rail), xytext=(160, z_rail + 0.01),
                 arrowprops=dict(arrowstyle="-", color=AMBER))
    ax2.text(169, z_rail, "pads flush\nto 0.2 mm", fontsize=7, color=AMBER, va="center")
    # 1.2 mm gap callout
    ax2.annotate("", xy=(114 + 3.5, 70), xytext=(114 + 5.2, 70),
                 arrowprops=dict(arrowstyle="<->", color=INK, lw=0.6,
                                 mutation_scale=7))
    ax2.text(114 + 4.3, 72.5, "1.2", ha="center", fontsize=6, color=INK)
    ax2.set_xlim(95, 210)
    ax2.set_ylim(0, 85)
    ax2.set_aspect("equal")
    ax2.set_xlabel("Y (mm)   across the track, toward the 2020")
    ax2.set_ylabel("Z (mm)")
    ax2.set_title("Section across the four pads   (load station)", loc="left",
                  fontsize=10, color=INK)
    ax2.text(190, 24, "2020", ha="center", fontsize=7, color=INK)

    fig.suptitle("v2.4  ·  load path and pad flush  ·  load station, 59 mm rail top",
                 fontsize=13, color=INK)
    fig.tight_layout()
    path = RENDERS / "weigh_section.png"
    fig.savefig(path, dpi=155, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


# ---------------------------------------------------------------------------
# 3 + 4. All stations installed, above and below
# ---------------------------------------------------------------------------
def _all_station_parts():
    items = []
    for st in P.STATIONS:
        kind = "corner" if W.is_corner(st["name"]) else "side"
        items.append((place_base(kind, st), "#2C5F8A", 0.7))
        items.append((place_cell(st), ALU, 0.45))
        items.append((make_frame(st), ORANGE, 0.6))
    return items


def render_installed(tracks, frame_parts, view: str):
    fig = plt.figure(figsize=(11.0, 10.0))
    fig.patch.set_facecolor(CREAM)
    ax = fig.add_subplot(111, projection="3d")
    n = 0
    for name, p in frame_parts.items():
        col = "#9AA0A6" if name.startswith("bracket") else ALU
        n += add_mesh(ax, p, col, tol=0.5)
    tcol = {"NE": "#1B8A8C", "NW": "#2F7C7E", "SW": "#C47A12", "SE": "#8A7B66"}
    for name, t in tracks.items():
        n += add_mesh(ax, t, tcol[name], tol=1.0)
    for shp, col, tol in _all_station_parts():
        n += add_mesh(ax, shp, col, tol=tol)
    print(f"  installed {view} tris", n)
    if view == "above":
        style_3d(ax, ((-220, 220), (-220, 220), (0, 160)), elev=55, azim=-50)
        title = "v2.4  ·  eight weigh stations in the track, from above"
    else:
        style_3d(ax, ((-220, 220), (-220, 220), (0, 160)), elev=18, azim=-50)
        # look more from below
        ax.view_init(elev=-25, azim=-50)
        title = "v2.4  ·  eight weigh stations, from below  ·  bases on the 2020"
    ax.set_title(title, color=INK, fontsize=13, pad=8)
    from matplotlib.patches import Patch
    fig.legend(handles=[
        Patch(facecolor=ALU, label="2020 / cell"),
        Patch(facecolor="#2C5F8A", label="base"),
        Patch(facecolor=ORANGE, label="weigh frame"),
    ], loc="lower right", frameon=False, fontsize=8)
    fig.subplots_adjust(left=0.03, right=0.98, bottom=0.06, top=0.93)
    path = RENDERS / f"weigh_installed_{view}.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


# ---------------------------------------------------------------------------
# 5. Numbered assembly-steps sheet
# ---------------------------------------------------------------------------
def render_steps():
    fig = plt.figure(figsize=(12.0, 10.2))
    fig.patch.set_facecolor(CREAM)
    fig.suptitle("v2.4  ·  fitting a weigh station   (repeat at all 8 stops)",
                 fontsize=14, color=INK)
    texts = [
        ("1   Slide two M5 T-nuts into the inner slot of the bottom 2020, "
         "near the station (about 55 mm off the mid-side). Offer up the printed "
         "base (SIDE at load, pour, C and A; CORNER at ice, stir, D and B) so "
         "its ear sits against the inner face, and tighten two M5 × 10 button "
         "screws. The shelf should sit at z = 6–11 mm, clear of the floor."),
        ("2   Sit a 4 mm spacer on the two holes of the shelf. Place the "
         "load cell on the spacer with the cable end over those holes and "
         "the other end pointing at the station centre. The "
         "white silicone must not be pinched. Fit two M4 × 16 button screws "
         "from below, through the pockets, shelf and spacer, into the cell's "
         "threaded holes (10 mm of thread; the tips stay inside the bar)."),
        ("3   Sit a 4 mm spacer on the loaded end. Lower the named weigh "
         "frame from above so its four stems drop through the pad windows and "
         "the plate lands on the spacer. The pad tops should come up just "
         "level with the rails. Fit two M4 × 16 button screws from above, "
         "through the plate, into the cell."),
        ("4   Overload stop: nothing to fit. The underside of the plate sits "
         "0.5 mm above the anvil on the base, so a hand on a puck bottoms "
         "the plate on the anvil, not on the cell. Check the gap with a "
         "feeler or two business cards. Safe overload of a 1 kg bar is "
         "only 1.2 kg."),
        ("5   Flush: rest a straight-edge across each pad and the neighbouring "
         "rail. The step must be within 0.2 mm. Add a 0.2 / 0.4 / 1.0 mm printed "
         "shim (or brass stock) under the M4 spacer to raise all four pads "
         "together. The 1.2 mm isolation gap around each pad must stay open — "
         "nothing should touch the track. The four pads are coplanar by "
         "construction."),
        ("6   Route the 180 mm cable along the base arm to the 2020, then along "
         "the bottom rail to an HX711 clip. Extend the four leads if they will "
         "not reach. Red → E+, black → E−, green → A+, white → A−. Mount all "
         "eight HX711s on the frame. Shared SCK, one DT per cell (or a mux). "
         "Tare the empty frame + puck, then calibrate with a known weight "
         "on the pads (a 200 g or 500 g standard is ideal). At load, confirm "
         "a cup drop still reads ≥ 2 g."),
    ]
    for i, t in enumerate(texts):
        ax = fig.add_subplot(3, 2, i + 1)
        ax.set_facecolor(CREAM)
        ax.axis("off")
        n, _, body = t.partition("   ")
        ax.add_patch(FancyBboxPatch((0.02, 0.08), 0.96, 0.84,
                                    boxstyle="round,pad=0.02,rounding_size=0.04",
                                    facecolor="white", edgecolor=INK, lw=0.6,
                                    transform=ax.transAxes))
        ax.text(0.07, 0.82, n, transform=ax.transAxes, fontsize=16, color=AMBER,
                fontweight="medium", va="top")
        import textwrap
        ax.text(0.07, 0.68, textwrap.fill(body, 46), transform=ax.transAxes,
                fontsize=7.6, color=INK, va="top", linespacing=1.38)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    fig.tight_layout()
    path = RENDERS / "weigh_assembly_steps.png"
    fig.savefig(path, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  wrote", path)


def main():
    _setup_font()
    RENDERS.mkdir(exist_ok=True)
    print("== exploded ==")
    render_exploded()
    print("== exploded, Pick D (corner base) ==")
    render_exploded("pickD", "weigh_exploded_pickD.png",
                    "v2.4  ·  weigh station, exploded  ·  PICK D (corner base)")
    print("== section ==")
    render_section()
    print("== steps ==")
    render_steps()
    print("== installed (loading tracks + frame) ==")
    tracks = load_tracks()
    frame_parts = make_2020()
    render_installed(tracks, frame_parts, "above")
    render_installed(tracks, frame_parts, "below")
    print("done")


if __name__ == "__main__":
    main()
