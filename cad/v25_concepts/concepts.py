"""v2.5 whole-machine concepts (block models, not production CAD).

Three different carousel architectures on a 2020 frame built from uncut
400 mm sticks joined by bought 3-way corner cubes (outer 440 mm).
Run:  /tmp/cqenv/bin/python concepts.py   -> renders/*.png
"""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
RENDERS.mkdir(exist_ok=True)
CREAM = "#F6F3EC"; INK = "#1C2428"
FONT = ("/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
        "IBMPlexSans-VariableFont_wdth,wght.ttf")
C = {
    "frame": "#9AA1A8", "cube": "#5E666D", "printed": "#1B8A8C",
    "moving": "#C47A12", "bottle": "#7FA36B", "glass": "#A9D3E6",
    "motor": "#3A3330", "pump": "#B5473A", "cell": "#C9A227", "bearing": "#2F3A44",
}
LABEL = {
    "frame": "2020, 400 mm sticks (uncut)", "cube": "3-way corner cubes / brackets (bought)",
    "printed": "printed, fixed", "moving": "printed, moving", "bottle": "bottles",
    "glass": "glass", "motor": "NEMA17 / actuator", "pump": "peristaltic pumps",
    "cell": "load cell (owned)", "bearing": "TamBee bearing (owned)",
}
H = 440.0          # frame outer, corner cubes at the corners
R_IN = 200.0       # inner faces


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").center(x, y).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0))


def ring(od, idd, z0, z1, x=0.0, y=0.0):
    return cyl(od, z0, z1, x, y).cut(cyl(idd, z0 - 1, z1 + 1, x, y))


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def stick_x(y, z):   # 400 along X between the cubes (x -200..200), 20x20
    return box(-200, 200, y - 10, y + 10, z - 10, z + 10)


def stick_y(x, z):
    return box(x - 10, x + 10, -200, 200, z - 10, z + 10)


def post(x, y, z0=20.0):
    return box(x - 10, x + 10, y - 10, y + 10, z0, z0 + 400)


def cube_frame(parts, top=True):
    """12 x 400 sticks + 8 corner cubes: 440 x 440 x 440 outer."""
    for z in ((10.0, 430.0) if top else (10.0,)):
        parts += [("frame", stick_x(210, z)), ("frame", stick_x(-210, z)),
                  ("frame", stick_y(210, z)), ("frame", stick_y(-210, z))]
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(("cube", box(sx * 210 - 10, sx * 210 + 10, sy * 210 - 10,
                                          sy * 210 + 10, z - 10, z + 10)))
    if top:
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(("frame", post(sx * 210, sy * 210)))


def bottle_inverted(x, y, z_neck0):
    """Neck pointing down, neck starts at z_neck0 (on the plate top)."""
    return (cyl(30, z_neck0, z_neck0 + 60, x, y)
            .union(cq.Workplane("XY").center(x, y).circle(15).workplane(offset=35)
                   .circle(40).loft().translate((0, 0, z_neck0 + 60)))
            .union(cyl(80, z_neck0 + 95, z_neck0 + 300, x, y)))


def bottle_upright(x, y, z0=0.0):
    return (cyl(80, z0, z0 + 205, x, y)
            .union(cq.Workplane("XY").center(x, y).circle(40).workplane(offset=35)
                   .circle(15).loft().translate((0, 0, z0 + 205)))
            .union(cyl(30, z0 + 240, z0 + 300, x, y)))


def optic(x, y, z_top):
    """Bar optic (25 ml measure) under a bottle: body + push cup."""
    return cyl(44, z_top - 85, z_top, x, y).union(cyl(22, z_top - 110, z_top - 85, x, y))


def glass(x, y, z0, h=120.0, d=80.0):
    return ring(d, d - 6, z0 + 4, z0 + h, x, y).union(cyl(d, z0, z0 + 4, x, y))


def nema(x, y, z0, up=True):
    m = box(x - 21, x + 21, y - 21, y + 21, z0, z0 + 40)
    s = cyl(5, z0 + 40, z0 + 62, x, y) if up else cyl(5, z0 - 22, z0, x, y)
    return m.union(s)


def pump(x, y, z, along="x"):
    if along == "x":
        return box(x - 28, x + 28, y - 18, y + 18, z - 18, z + 18)
    return box(x - 18, x + 18, y - 28, y + 28, z - 18, z + 18)


# ---------------------------------------------------------------------------
# A: rotating bottle carousel over a fixed glass
# ---------------------------------------------------------------------------
def concept_a():
    p = []
    cube_frame(p)
    p.append(("frame", stick_y(0, 10.0)))                       # base crossbar 400
    p.append(("frame", box(-10, 10, -10, 10, 20, 420)))         # centre column 400
    p.append(("cube", box(-30, 30, -30, 30, 20, 28)))           # column foot bracket
    p.append(("printed", cyl(110, 420, 425)))                   # column cap / bearing seat
    p.append(("bearing", ring(140, 89, 425, 435)))
    plate = cyl(280, 436, 444)
    for k in range(6):
        x, y = polar(95, -90 + 60 * k)
        plate = plate.cut(cyl(32, 430, 450, x, y))
    plate = plate.union(ring(150, 120, 444, 452))               # GT2 drive rim (printed teeth)
    p.append(("moving", plate))
    for k in range(6):
        x, y = polar(95, -90 + 60 * k)
        p.append(("bottle", bottle_inverted(x, y, 444)))
        p.append(("moving", optic(x, y, 436)))
    p.append(("motor", nema(55, 40, 452, up=False).translate((0, 0, 0))))
    p.append(("printed", box(30, 80, -10, 65, 448, 452)))       # motor plate on column cap
    # dispense station at -90 deg (front): fork on a linear actuator pushes the optic up
    gx, gy = polar(95, -90)
    p.append(("motor", box(-15, 15, -50, -20, 190, 310)))       # 12 V linear actuator, 50 mm
    p.append(("printed", box(-12, 12, -20, -10, 180, 320)))     # actuator clamp on the column
    fork = box(-30, 30, -130, -40, 310, 318).cut(cyl(30, 300, 330, gx, gy))
    p.append(("printed", fork))
    p.append(("printed", box(-26, -14, -118, -106, 300, 318)))  # mixer nozzle block (4 tubes)
    for i, z in enumerate((80, 130, 180, 230)):                  # 4 mixer pumps on the left post
        p.append(("pump", pump(-180, -175, z, "y")))
    # glass on the scale, fixed
    p.append(("printed", box(-30, 30, -140, -40, 20, 28)))      # scale base on the crossbar
    p.append(("cell", box(-6.35, 6.35, -130, -55, 28, 40.7)))
    p.append(("printed", cyl(96, 44, 50, gx, gy)))              # glass pad
    p.append(("glass", glass(gx, gy, 50, 150)))
    return p


# ---------------------------------------------------------------------------
# B: glass turntable under fixed stations (ice, pour, stir)
# ---------------------------------------------------------------------------
B_SLOTS = [-90 + 72 * k for k in range(5)]   # serve, ice, pour, stir, spare


def concept_b():
    p = []
    cube_frame(p, top=False)
    p.append(("frame", stick_y(0, 10.0)))                       # base crossbar 400
    for sx in (-1, 1):                                          # 2 posts inside the side rails
        p.append(("frame", box(sx * 190 - 10, sx * 190 + 10, -10, 10, 0, 400)))
        p.append(("cube", box(sx * 190 - 12, sx * 190 + 12, -12, 12, 0, 6)))
    p.append(("frame", box(-200, 200, -10, 10, 400, 420)))      # top bar 400 on the posts
    p.append(("printed", box(-60, 60, -30, 30, 20, 26)))        # hub mount on the crossbar
    p.append(("cell", box(-37.5, 37.5, -6.35, 6.35, 26, 38.7)))  # 1 cell under the hub
    p.append(("printed", cyl(110, 38.7, 44)))
    p.append(("bearing", ring(140, 89, 44, 54)))
    tt = cyl(280, 55, 63).union(ring(150, 120, 47, 55))
    for a in B_SLOTS:
        x, y = polar(85, a)
        tt = tt.cut(cyl(86, 60, 64, x, y))                      # glass pockets
    p.append(("moving", tt))
    p.append(("motor", nema(-115, 0, 0, up=True)))
    for k, a in enumerate(B_SLOTS):
        x, y = polar(85, a)
        p.append(("glass", glass(x, y, 60, 120)))
    # fixed head plate hung under the top bar, carries the three station heads
    head = cyl(280, 330, 338)
    for a in B_SLOTS[1:4]:
        x, y = polar(85, a)
        head = head.cut(cyl(30, 320, 340, x, y))
    p.append(("printed", head))
    p.append(("printed", box(-15, 15, -15, 15, 338, 400)))      # hanger to the top bar
    # ice hopper + auger over slot 1, chute down
    xi, yi = polar(85, B_SLOTS[1])
    p.append(("printed", box(xi - 55, xi + 55, yi - 55, yi + 55, 338, 470)
              .cut(box(xi - 50, xi + 50, yi - 50, yi + 50, 343, 480))))
    p.append(("printed", cyl(36, 200, 330, xi, yi).cut(cyl(28, 190, 340, xi, yi))))
    p.append(("motor", box(xi + 55, xi + 85, yi - 15, yi + 15, 380, 420)))
    # pour nozzle manifold over slot 2 (8 tubes)
    xp, yp = polar(85, B_SLOTS[2])
    p.append(("printed", cyl(34, 250, 330, xp, yp)))
    # stir: motor on a small lift over slot 3
    xs, ys = polar(85, B_SLOTS[3])
    p.append(("motor", box(xs - 15, xs + 15, ys - 15, ys + 15, 338, 380)))
    p.append(("moving", cyl(6, 200, 338, xs, ys)))
    # 8 pumps, 4 per post
    for sx in (-1, 1):
        for i, z in enumerate((120, 175, 230, 285)):
            p.append(("pump", pump(sx * 160, -35, z, "x")))
    # bottles stand on the counter behind the frame (no carousel load)
    for k in range(6):
        p.append(("bottle", bottle_upright(-200 + 80 * k, 285)))
    return p


# ---------------------------------------------------------------------------
# C: fixed bottle crown, glass rides a rotating arm with a lift
# ---------------------------------------------------------------------------
C_BOTTLES = [-90 + 60 * k for k in range(6)]


def concept_c():
    p = []
    cube_frame(p)
    p.append(("frame", stick_y(0, 10.0)))                       # base crossbar
    p.append(("frame", stick_x(0, 430.0)))                      # top crossbar (along X)
    # bottom: bearing + rotating arm
    p.append(("printed", cyl(110, 20, 26)))
    p.append(("bearing", ring(140, 89, 26, 36)))
    arm = cyl(150, 37, 45).union(box(-45, 45, -165, 0, 37, 52))
    p.append(("moving", arm))
    p.append(("motor", nema(-110, 40, 0, up=True)))
    # lift on the arm end at r=95, angle -90 (arm drawn pointing to the front)
    lx, ly = 0.0, -95.0
    # lift sits behind the glass (outboard, r ~ 150) so the rods clear it
    for dx in (-32, 32):
        p.append(("frame", cyl(8, 52, 300, lx + dx, ly - 55)))  # 8 mm rods (bought)
    p.append(("frame", cyl(8, 52, 300, lx, ly - 55)))           # T8 lead screw
    p.append(("motor", nema(lx, ly - 55, 309.0, up=False)))   # lift motor on the top tie
    p.append(("moving", box(lx - 45, lx + 45, ly - 68, ly + 45, 150, 160)))   # carriage
    p.append(("cell", box(lx - 6.35, lx + 6.35, ly - 50, ly + 25, 160, 172.7)))
    p.append(("moving", cyl(90, 173, 178, lx, ly)))
    p.append(("glass", glass(lx, ly, 178, 140)))
    p.append(("printed", box(lx - 45, lx + 45, ly - 66, ly - 44, 300, 308)))  # rod top tie
    # fixed crown on the top crossbar, optics hang below, bottles above
    crown = cyl(280, 440, 448)
    for a in C_BOTTLES:
        x, y = polar(95, a)
        crown = crown.cut(cyl(32, 430, 450, x, y))
    p.append(("printed", crown))
    for i, a in enumerate(C_BOTTLES):
        x, y = polar(95, a)
        if i == 0:
            p.append(("printed", cyl(40, 340, 440, x, y)))      # mixer nozzle head (4 pumps)
            continue
        p.append(("printed", optic(x, y, 440)))
        p.append(("bottle", bottle_inverted(x, y, 448)))
    for i, z in enumerate((360, 400)):
        for sy in (-1, 1):
            p.append(("pump", pump(-175, sy * 120, z, "y")))
    return p


# ---------------------------------------------------------------------------
def _setup_font():
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(FONT)
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass


def tris_of(parts, tol=1.2):
    allt, allc = [], []
    light = np.array([0.45, -0.35, 0.82]); light /= np.linalg.norm(light)
    for kind, wp in parts:
        verts, faces = wp.val().tessellate(tol, 0.5)
        v = np.array([[p.x, p.y, p.z] for p in verts], float)
        t = v[np.asarray(faces, int)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        nd = np.clip((n / ln) @ light, 0, 1)
        rgb = np.array(mcolors.to_rgb(C[kind]))
        col = np.clip(rgb * (0.30 + 0.70 * nd)[:, None], 0, 1)
        a = 0.45 if kind == "glass" else 1.0
        allt.append(t); allc.append(np.hstack([col, np.full((len(col), 1), a)]))
    return np.vstack(allt), np.vstack(allc)


def draw(ax, parts, title, azim=-58, elev=20, zmax=780):
    t, c = tris_of(parts)
    ax.add_collection3d(Poly3DCollection(list(t), facecolors=c, edgecolors="none"))
    ax.set_xlim(-260, 260); ax.set_ylim(-260, 330 if title.startswith("B") else 260)
    ax.set_zlim(0, zmax)
    ax.set_box_aspect((520, 590 if title.startswith("B") else 520, zmax))
    ax.view_init(elev=elev, azim=azim)
    ax.set_facecolor(CREAM)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor((0.96, 0.95, 0.93, 1))
        pane.pane.set_edgecolor((0.75, 0.74, 0.72, 0.4))
    ax.tick_params(labelsize=6)
    ax.set_title(title, color=INK, fontsize=11, pad=4)


CONCEPTS = [
    ("A", "A  ·  Bottle carousel", concept_a, "concept_A_bottle_carousel.png",
     ["6 bottles hang upside down in bar optics on one rotating plate.",
      "The plate turns the chosen bottle over the glass; a linear actuator",
      "pushes the optic up for each 25 ml shot. Glass stands still on a scale.",
      "Mixers: 4 pumps into a nozzle beside the optic. Ice: by hand."]),
    ("B", "B  ·  Glass turntable", concept_b, "concept_B_glass_turntable.png",
     ["5 glasses ride a turntable under 3 fixed stations: ice, pour, stir.",
      "8 peristaltic pumps feed one pour nozzle from bottles behind the frame.",
      "One stepper turns the table; a load cell under the hub checks every pour.",
      "Up to 5 drinks in progress at once (a real queue)."]),
    ("C", "C  ·  Bottle crown + glass lift", concept_c, "concept_C_crown_lift.png",
     ["5 bottles hang still in a fixed crown of optics; 1 slot is a mixer nozzle.",
      "The glass rides a rotating arm under the crown, then a lead-screw lift",
      "raises it so the rim pushes the optic, exactly like a bartender.",
      "Arm turns ±170° (no slip ring). Load cell under the glass."]),
]


STATS = {
    "A": "14 sticks, 0 cuts · ~7 printed parts · largest Ø280 plate\n1 rotary + 1 linear actuator · ~$180 · no ice / stir",
    "B": "8 sticks, 0 cuts · ~14 printed parts · largest Ø280 plate\n1 rotary + ice auger + stir · 8 pumps · ~$250 · 5-glass queue",
    "C": "14 sticks, 0 cuts · ~8 printed parts · largest Ø280 crown\n1 rotary + 1 lift · ~$190 · no ice / stir",
}


def legend_handles(kinds):
    return [Patch(facecolor=C[k], label=LABEL[k]) for k in C if k in kinds]


def main():
    _setup_font()
    built = {}
    for key, title, fn, fname, desc in CONCEPTS:
        parts = fn()
        for k, w in parts:
            assert w.val().isValid(), (key, k)
        built[key] = parts
        fig = plt.figure(figsize=(10.5, 9.4), facecolor=CREAM)
        ax = fig.add_subplot(111, projection="3d")
        draw(ax, parts, "")
        fig.suptitle(f"v2.5 concept {title}", color=INK, fontsize=15, x=0.04, ha="left", y=0.97)
        fig.text(0.04, 0.905, "\n".join(desc), color=INK, fontsize=9.5, va="top", linespacing=1.4)
        fig.legend(handles=legend_handles({k for k, _ in parts}), loc="lower left",
                   frameon=False, fontsize=8, ncol=2, labelcolor=INK)
        fig.subplots_adjust(left=0.0, right=1.0, bottom=0.10, top=0.84)
        fig.savefig(RENDERS / fname, dpi=140, facecolor=CREAM)
        plt.close(fig)
        print("wrote", RENDERS / fname, len(parts), "solids")
    fig = plt.figure(figsize=(19, 8.8), facecolor=CREAM)
    for i, (key, title, fn, fname, desc) in enumerate(CONCEPTS):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        draw(ax, built[key], title)
        ax.text2D(0.5, -0.02, STATS[key], transform=ax.transAxes, ha="center", va="top",
                  fontsize=9, color=INK, linespacing=1.4)
    fig.suptitle("v2.5 concepts, side by side  ·  every frame is uncut 400 mm 2020 (zero saw cuts)",
                 color=INK, fontsize=14, y=0.98)
    allk = set(k for parts in built.values() for k, _ in parts)
    fig.legend(handles=legend_handles(allk), loc="lower center", ncol=5, frameon=False,
               fontsize=9, labelcolor=INK)
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.15, top=0.92, wspace=0.0)
    fig.savefig(RENDERS / "concepts_side_by_side.png", dpi=120, facecolor=CREAM)
    print("wrote side by side")


if __name__ == "__main__":
    main()
