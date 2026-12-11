"""rev4 renders (run after ebox_rev4.py, which writes ebox_rev4_solids.pkl). Orthographic z-buffer renderer (ebox_ortho.py)."""
import sys, pickle
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np, cadquery as cq
import matplotlib.patches as mp
import ebox_rev4 as E
from ebox_ortho import Ortho
from ebox_annot import Fig, composite, INK, BG, SUGG, HINGE, PORT
REN = E.REN
E.M._setup_font()
C = dict(E.M.C)
C.update({"f400": "#C9A23A", "f300": "#C9A23A", "f2040": "#B0613A", "f80": "#8F979E", "pump": "#B5443A", "tube": "#9EC5D6",
          "print_fixed": "#2A8C82", "print_move": "#D9A441", "glass": "#BFD9E4", "puck": "#8E5BC2", "pad": "#D6336C", "plug": "#4FA3A0",
          "cell": "#3355AA", "board": "#2E9E5B", "motor": "#555555", "print_head": "#2A8C82", "stick": "#C9A23A", "spacer": "#777777", "gt2": "#888888", "belt": "#333333"})

def W_(s):
    return s if isinstance(s, cq.Workplane) else cq.Workplane("XY").newObject([s])

def tess(s, tol):
    v, f = W_(s).val().tessellate(tol, 0.35)
    v = np.array([[p.x, p.y, p.z] for p in v], float)
    return v[np.asarray(f, int)] if len(f) else np.zeros((0, 3, 3))

def col(k):
    return C.get(k, "#999999")

def draw(o, parts, tol=0.4, alpha=1.0):
    for k, n, s in parts:
        o.draw(tess(s, tol), col(k), alpha=alpha)

class View:
    def __init__(self, F, o, ox, oy):
        self.F, self.o, self.ox, self.oy = F, o, ox, oy
    def P(self, p3):
        p2, _ = self.o.project([p3]); return np.array([p2[0, 0] + self.ox, p2[0, 1] + self.oy])
    def call(self, p3, txt, dx, dy, color=INK, size=26, badge=None):
        p = self.P(p3); q = (p[0] + dx, p[1] + dy)
        self.F.ax.plot([p[0], q[0]], [p[1], q[1]], color="white", lw=6, zorder=4)
        self.F.ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=2.5, zorder=5)
        self.F.ax.add_patch(mp.Circle(p, 7, fc=color, ec="white", lw=2, zorder=7))
        if badge is not None:
            self.F.badge(q[0], q[1], badge, color, r=28, size=26)
            if txt:
                self.F.tag(q[0] + (40 if dx >= 0 else -40), q[1], txt, size=size, color=color, ha="left" if dx >= 0 else "right")
        else:
            self.F.tag(q[0], q[1], txt, size=size, color=color, ha="left" if dx >= 0 else "right")

def legend(F, x, y, items, size=24, w=1100):
    yy = y
    for b, c, t in items:
        F.badge(x + 26, yy + 18, b, c, r=24, size=22)
        F.text(x + 66, yy + 2, t, size, va="top")
        yy += size * 1.35 * (t.count("\n") + 1) + 16
    return yy

def frame_parts():
    S = pickle.load(open(HERE / "ebox_rev4_solids.pkl", "rb"))
    return [(k, n, s) for k, n, s in S["frame"]]

# -------------------------------------------------- 1 + 2: on the machine, closed and open
def machine_views():
    for tag, ang in (("closed", 0.0), ("open", 90.0)):
        parts = frame_parts() + E.assemble_machine(ang)
        if ang:
            parts = [t for t in parts if t[1] != "psu_cover"]
        o = Ortho(28, 58, 2.35, 2300, 1500, center=(0, 300, 150))
        draw(o, parts, 0.6)
        img = composite(o)
        F = Fig(2400, 1820); ox, oy = 50, 230
        F.paste(img, ox, oy); V = View(F, o, ox, oy)
        F.text(50, 36, "Electronics box rev4 on the back of the frame  ·  lid %s" % ("shut" if not ang else "open flat (bottles out)"), 40, weight="bold")
        F.text(50, 100, "Seen from behind the machine (bottle side). Box 276 × 217.5 × 120, back plate 8 mm behind the big-pump motors, bottom 40 mm above the table.\n"
               "Hung from the two 2040 uprights' rear faces by 2 printed L brackets (4 × M5 + drop-in T-nuts into the uprights, 4 × M5 self-tapped into the box).", 25, va="top")
        if not ang:
            V.call((0, 500, 150), "full-size lid (faces the bottles)", -300, 300)
            V.call((-135, 410, 232), "IEC inlet + switch + fuse\n(−x side, reachable)", 120, -400, PORT)
            V.call((160, 315, 100), "L bracket on the upright\n(2 × M5 + T-nut each)", -330, 360, PORT)
            V.call((0, 376, 200), "pump motors (8 mm to the box)", 330, -420)
            V.call((0, 120, 150), "turntable", -330, 40)
            V.call((-110, 501, 211), "turn-button latches (top edge)", -560, -250)
        else:
            V.call((0, 620, 46), "lid flat, boards face up", -380, 150)
            V.call((-80, 395, 110), "PSU behind its cover;\nconverters + fuses below it", -480, -120)
            V.call((0, 491, 43), "hinge (2 × M3×30 axles)\n+ open-stop lip", 380, 190)
            V.call((160, 315, 100), "L bracket", 300, -200, PORT)
        F.save(REN / ("ebox_rev4_iso_%s.png" % tag)); print("wrote iso", tag)

# -------------------------------------------------- 3: lid with electronics + wire callouts (local frame, lid open flat)
def c2o(x, y, z):
    return (x, 155.5 - (z - 8.0), 8.0 + (y - 155.5))

BOARD_TAGS = {"octopus": ("BTT Octopus V1.1", "#1F5FAF"), "pi": ("Raspberry Pi 4 (raised 12)", "#2E9E5B"), "pca9685": ("PCA9685 16-ch", "#0B7A75"),
              "maestro": ("Maestro", "#0B7A75"), "mosfet_1": ("MOSFET 1", "#C4453A"), "mosfet_2": ("MOSFET 2", "#C4453A"), "hx711_jct": ("HX711 jct", "#6A1B9A")}


def board_centre(n):
    b = E.BOARDS[n]; L, Wd = b["size"]; x, z = b["map"](L / 2, Wd / 2)
    return (x, E.YI + b["so"] + 2, z)


def feat_centre(n, f):
    b = E.BOARDS[n]; fn, u0, u1, v0, v1, h, plug = f
    x, z = b["map"]((u0 + u1) / 2, (v0 + v1) / 2)
    return (x, E.YI + b["so"] + 1.6 + max(h, 0) + 0.5, z)


def open_lid_parts(with_plugs=True, plug_alpha=None, cables=True):
    parts = [("ebox_lid", "ebox_lid", E.rot_lid(E.lid(), 90))]
    plugs = []
    for k, n, s, ip in E.all_lid_boards():
        (plugs if ip else parts).append((k, n, E.rot_lid(s, 90)))
    cab = []
    if cables:
        for name, c, d, sol, on_lid, e in E.cable_solids():
            if on_lid:
                cab.append((name, c, E.rot_lid(sol, 90)))
    return parts, plugs, cab


def lid_topdown(scale, w, h, center=(0, 50, 20), cables=True, plugs=True):
    parts, pl, cab = open_lid_parts(cables=cables)
    knuck = E.fixed_box().intersect(E.box(-140, 140, 140, 175, -5, 20))
    o = Ortho(89.5, -90, scale, w, h, center=center)
    draw(o, parts, 0.15); draw(o, [("ebox", "hinge", knuck)], 0.2)
    if plugs:
        for k, n, s in pl:
            o.draw(tess(s, 0.3), "#F2C94C", alpha=0.45)
    for n, c, s in cab:
        o.draw(tess(s, 0.4), c)
    return o


def lid_view():
    o = lid_topdown(6.0, 1900, 1500)
    img = composite(o)
    F = Fig(3150, 1830); ox, oy = 20, 260
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(40, 30, "Electronics box rev4  ·  LID with the boards, real connectors and the wire runs", 40, weight="bold")
    F.text(40, 96, "Lid dropped flat, looking straight down. Hinge at the top of the picture, latch edge nearest you, IEC side on the right. Yellow = plug / finger keep-outs.\n"
           "All power converters now sit in the fixed half with the PSU. Boards screw into printed self-tap bosses through their own holes. Wires leave the lid in two tied\n"
           "bundles over the hinge: L (left channel, outboard of the −x knuckles) and C (between the knuckle pairs).", 23, va="top")
    for n, (t, c) in BOARD_TAGS.items():
        p = V.P(E_c2o(board_centre(n)))
        F.ax.text(p[0], p[1], t, fontsize=19 if n != "maestro" else 15, color="white", ha="center", va="center", zorder=8,
                  bbox=dict(boxstyle="round,pad=0.22", fc=c, ec="white", lw=2))
    items = []
    for i, (name, c, d, lp, fp) in enumerate(E.CABLES):
        if lp is None:
            continue
        P = E.sample_path(lp, d)
        mid = P[min(len(P) - 1, max(3, int(0.22 * len(P))))]
        p = V.P(E_c2o(tuple(mid)))
        F.badge(p[0], p[1], str(len(items) + 1), c, r=21, size=19)
        rmin, L = E.BEND_LOG.get(name, (0, 0))
        items.append((str(len(items) + 1), c, "%s  (Ø%.0f, %d mm on the lid)" % (name, d, round(L))))
    for nm, x in (("L", E.LID_TIE_L[0]), ("C", E.LID_TIE_C[0])):
        p = V.P(E_c2o((x, 153.5, 0)))
        F.badge(p[0], p[1] - 40, nm, HINGE, r=26, size=24)
    items += [("L", HINGE, "bundle L Ø15 over the hinge: pumps, steppers, Octopus 24 V,\nservos, +6/+12 V → floor tie → holes A (pumps) B (steppers) C (servos)"),
              ("C", HINGE, "bundle C Ø11: load cells → hole E; Pi +5 V from the buck")]
    legend(F, 1930, 250, items, size=22)
    F.save(REN / "ebox_rev4_lid_wiring_callouts.png"); print("wrote lid")


def E_c2o(p):
    return c2o(*p)


def connectors_view():
    """Close-up of the lid: every modelled connector numbered."""
    o = lid_topdown(8.0, 2350, 1950, cables=False)
    img = composite(o)
    F = Fig(3750, 2250); ox, oy = 20, 250
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(40, 30, "Electronics box rev4  ·  LID CONNECTOR CLOSE-UP (lid flat, from above; hinge at top)", 40, weight="bold")
    F.text(40, 96, "Dark blocks = connectors at their real height; yellow = where the mating plug and your fingers go. Numbers match the list.\n"
           "Octopus, Pi 4, PCA9685 and Maestro positions from the makers' drawings; MOSFET-board and HX711-junction layouts are assumed (see README).", 23, va="top")
    items = []
    k = 0
    for n, b in E.BOARDS.items():
        t, c = BOARD_TAGS[n]
        rows = []
        for f in b["feats"]:
            if f[0].startswith("driver") and f[0] != "driver0":
                continue
            k += 1
            p = V.P(E_c2o(feat_centre(n, f)))
            F.badge(p[0], p[1], str(k), c, r=21, size=18)
            lab = f[0].replace(" [open]", "").replace("driver0", "driver sockets 0-7 (20 tall)")
            if f[0].startswith("MOTOR"):
                if f[0] != "MOTOR0":
                    rows[-1] = "%s, %d" % (rows[-1], k) if False else rows[-1]
                    continue
                lab = "MOTOR0…MOTOR7 XH-4 (badges 1–8)"
            rows.append("%d %s" % (k, lab))
        items.append((t, c, rows))
    # MOTOR badges: number all eight with the same value as MOTOR0 label above - simple pass
    x0, y = 2410, 180
    for t, c, rows in items:
        F.ax.text(x0, y, t, fontsize=25, color="white", ha="left", va="top", weight="bold", zorder=8,
                  bbox=dict(boxstyle="round,pad=0.25", fc=c, ec="white", lw=2))
        y += 50
        for r in rows:
            F.text(x0 + 10, y, r, 22, va="top"); y += 33
        y += 14
    F.save(REN / "ebox_rev4_lid_connectors_closeup.png"); print("wrote connectors")


def access_view():
    """Lid open flat: reach the Pi USB-A, Octopus USB-C and both microSD cards without removing a board."""
    parts, pl, cab = open_lid_parts()
    body = E.fixed_box()
    fx = [("ebox", "ebox_body", body)] + E.vis_fixed()
    o = Ortho(60, -72, 5.0, 2300, 1550, center=(10, 95, 30))
    draw(o, fx, 0.4); draw(o, [("ebox", "psu_cover", E.psu_cover())], 0.4)
    draw(o, parts, 0.2)
    for n, c, s in cab:
        o.draw(tess(s, 0.5), c)
    HI = {"pi:USB-A 2.0 x2 plug": "#E53935", "pi:USB-A 3.0 x2 plug": "#E53935", "octopus:USB-C plug": "#E53935",
          "octopus:microSD (TF) plug": "#FB8C00", "pi:microSD (underside) [open] plug": "#FB8C00"}
    for k, n, s in pl:
        if n in HI:
            o.draw(tess(s, 0.3), HI[n], alpha=0.75)
    img = composite(o)
    F = Fig(2950, 1900); ox, oy = 60, 300
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(40, 30, "Electronics box rev4  ·  SERVICE ACCESS with the lid open flat (bottles removed)", 40, weight="bold")
    F.text(40, 96, "Red = USB plug zones, orange = microSD finger zones; all four sit on free board edges, so nothing has to be unscrewed.\n"
           "The Pi stands on 12 mm bosses, so its microSD (under the board at the +x end) clears the lid with a fingertip of room and the USB-A\n"
           "plugs clear the MOSFET boards. Octopus USB-C and TF card face +x into the open strip beside the HX711 junction.", 23, va="top")
    def P(n, f):
        return V.P(E_c2o(feat_centre(n, [q for q in E.BOARDS[n]["feats"] if q[0] == f][0])))
    for (n, f), t, side, qy, c in ((("octopus", "USB-C"), "Octopus USB-C\n(90° plug, from +x)", 1, 620, "#E53935"),
                                   (("octopus", "microSD (TF)"), "Octopus TF card\n(from +x)", 1, 800, "#FB8C00"),
                                   (("pi", "USB-A 3.0 x2"), "Pi USB-A ×4\n(plugs in from −x)", 1, 1040, "#E53935"),
                                   (("pi", "microSD (underside) [open]"), "Pi microSD: under the\n+x end, 12 mm gap", 1, 1300, "#FB8C00")):
        p = P(n, f); q = (2440, qy)
        F.ax.plot([p[0], q[0]], [p[1], q[1]], color="white", lw=6, zorder=4)
        F.ax.plot([p[0], q[0]], [p[1], q[1]], color=c, lw=2.5, zorder=5)
        F.ax.add_patch(mp.Circle(p, 8, fc=c, ec="white", lw=2, zorder=7))
        F.tag(q[0], q[1], t, size=25, color=c, ha="left" if side > 0 else "right")
    F.save(REN / "ebox_rev4_open_access.png"); print("wrote access")


def routing_view():
    """Wire routing: side elevation of the hinge loop through the swing + iso of all the runs (lid open)."""
    F = Fig(3000, 1900)
    F.text(40, 30, "Electronics box rev4  ·  WIRE-ROUTING TEST: plug exits → channels → hinge service loop → floor → 1\" holes", 40, weight="bold")
    F.text(40, 96, "Left: section through bundle L (x = %.1f) looking along the hinge, lid at 0 / 45 / 92°; the free loop length is %d mm between the lid tie and the floor tie.\n"
           "Right: lid open, every modelled cable (tube = bundle diameter, corners rounded to ≥ the bend radius in the README)." % (E.LID_TIE_L[0], E.LOOP_LEN), 23, va="top")
    # left: section
    o = Ortho(0, 0, 11.0, 1300, 1450, center=(-121, 178, 45))
    body = E.fixed_box().intersect(E.box(-130, -113, 140, 280, -20, 230))
    draw(o, [("ebox", "body", body)], 0.3)
    draw(o, [("psu", "psu", E.box(*E.PSU).intersect(E.box(-130, -113, 0, 400, -50, 300)))], 0.4)
    lidsec = E.lid().intersect(E.box(-130, -113, 100, 200, -20, 230))
    for ang, al in ((0, 1.0), (45, 0.35), (92, 0.6)):
        o.draw(tess(E.rot_lid(lidsec, ang), 0.3), C["ebox_lid"], alpha=al)
    img = composite(o)
    F.paste(img, 20, 280); V = View(F, o, 20, 280)
    for ang, colr, dx, dy in ((0, "#311B92", 200, -80), (45, "#7E57C2", -260, -200), (92, "#5E35B1", -200, 170)):
        pts, L = E.loop_path(ang, E.LID_TIE_L, E.FLOOR_TIE_L)
        P = E.sample_path(pts, E.BUNDLE_L_D, 1.0)
        Q = np.array([V.P(tuple(p)) for p in P])
        F.ax.plot(Q[:, 0], Q[:, 1], color=colr, lw=E.BUNDLE_L_D * 11.0 * 0.72, alpha=0.45, solid_capstyle="round", zorder=3)
        F.ax.plot(Q[:, 0], Q[:, 1], color=colr, lw=2.5, zorder=3)
        V.call(tuple(P[len(P) // 2]), "Ø15 loop, lid %d°" % ang, dx, dy, colr)
    V.call((-121, E.HINGE_Y, E.HINGE_Z), "hinge axis", -120, 200, HINGE)
    V.call(E.FLOOR_TIE_L, "floor tie slots", 260, 120, INK)
    V.call(E.LID_TIE_L, "lid tie (closed)", 200, -160, INK)
    V.call((-121, 200, 2.5), "floor (holes A–C beyond)", 120, 230, "#2E7D32")
    # right: iso of the runs
    parts, pl, cab = open_lid_parts()
    fx = [("ebox", "ebox_body", E.fixed_box())] + E.vis_fixed()
    o2 = Ortho(42, -118, 3.9, 1650, 1500, center=(0, 150, 50))
    draw(o2, fx, 0.4); draw(o2, parts, 0.25)
    for n, c, s in cab:
        o2.draw(tess(s, 0.5), c)
    for name, c, d, sol, on_lid, e in E.cable_solids():
        if not on_lid:
            o2.draw(tess(sol, 0.5), c)
    for tl, tf, d in ((E.LID_TIE_L, E.FLOOR_TIE_L, E.BUNDLE_L_D), (E.LID_TIE_C, E.FLOOR_TIE_C, E.BUNDLE_C_D)):
        pts, L = E.loop_path(90, tl, tf)
        o2.draw(tess(E.tube(pts, d), 0.4), "#333333")
    img2 = composite(o2)
    F.paste(img2, 1340, 300); V2 = View(F, o2, 1340, 300)
    V2.call(E.FLOOR_TIE_L, "bundle L loop", -260, 260, HINGE)
    V2.call(E.FLOOR_TIE_C, "bundle C loop", 220, 300, HINGE)
    V2.call((20, 242, 38), "EA120 / bucks → +V runs", 260, -260, "#00796B")
    V2.call((-110, E.HOLES_Y, 4), "hole A (bundle L → A/B/C)", -300, 200, "#2E7D32")
    V2.call((70, E.HOLES_Y, 4), "hole E", 200, -200, "#2E7D32")
    F.save(REN / "ebox_rev4_wire_routing.png"); print("wrote routing")


# -------------------------------------------------- 4: fixed half (PSU + holes) with callouts, 5: bottom view
def fixed_view():
    body = E.fixed_box()
    parts = [("ebox", "ebox_body", body)] + E.vis_fixed()
    o = Ortho(46, -106, 5.0, 2000, 1380, center=(0, 205, 95))
    draw(o, parts, 0.2)
    for name, c, d, lp, fp in E.CABLES:
        if fp:
            o.draw(tess(E.tube(fp, d), 0.4), c)
    for tl, tf, d in ((E.LID_TIE_L, E.FLOOR_TIE_L, E.BUNDLE_L_D), (E.LID_TIE_C, E.FLOOR_TIE_C, E.BUNDLE_C_D)):
        pts, L = E.loop_path(0, tl, tf)
        o.draw(tess(E.tube(pts, d), 0.4), "#333333")
    draw(o, [("ebox", "psu_cover", E.psu_cover())], 0.3, alpha=0.35)
    img = composite(o)
    F = Fig(2500, 2260); ox, oy = 40, 190
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(50, 36, "Electronics box rev4  ·  FIXED HALF: PSU, power converters, fuses  ·  wire callouts", 40, weight="bold")
    F.text(50, 100, "Lid removed for the picture; PSU cover see-through. The converters and fuses moved off the lid into the bay under the PSU shelf, on the back plate:\n"
           "body-held cradles with one zip tie each (rev3 style), fuse block on 2 × M3 self-tap bosses. Bundles L and C are shown tied at the floor.", 24, va="top")
    V.call((118, 240, 194), "", 300, -60, PORT, badge=1)
    V.call((21, 248, 63), "", 120, -420, "#7A5BA6", badge=2)
    V.call((-38, 250, 75), "", -330, -250, "#7A5BA6", badge=3)
    V.call((-50, 252, 40), "", -380, -60, "#7A5BA6", badge=4)
    V.call((82, 238, 80), "", 330, -160, "#C62828", badge=5)
    V.call((80, 255, 40), "", 360, 30, "#EF6C00", badge=6)
    for i, hx in enumerate(E.HOLES_X):
        V.call((hx, E.HOLES_Y, 4), "", -30, 330 + (i % 2) * 70, "#2E7D32", badge="ABCDE"[i])
    V.call((-121.5, 182, 4), "", -300, 100, HINGE, badge="H")
    V.call((0, 152, 210), "", -120, -150, INK, badge="L")
    V.call((124, 238, 35), "", 260, 120, "#5C6F7A", badge="M")
    V.call((40, 162, 4), "", 330, 150, "#795548", badge="S")
    items = [(1, PORT, "AC mains in: 3-in-1 IEC (C14 + switch + fuse) in the +x wall = the machine's −x side, reachable from the side"),
             (2, "#7A5BA6", "EA120-12V (24 → 12 V, MOSFET/pump rail): body-held rails + ledge + one zip tie, vents behind"),
             (3, "#7A5BA6", "24 → 5 V buck for the Pi (USB-C lead up bundle C): pocket + zip tie"),
             (4, "#7A5BA6", "24 → 6 V servo regulator (PCA9685 V+ and Maestro): pocket + zip tie"),
             (5, "#C62828", "4-way blade fuse block (2 × M3 × 10 self-tap): PSU +24 V in through the shelf pass-through;\nF1 Octopus 24 V, F2 EA120, F3 5 V buck, F4 6 V reg"),
             (6, "#EF6C00", "10 A inline fuse on the +12 V lead to the MOSFET boards (tie-saddle on the back plate)"),
             ("A", "#2E7D32", "1\" holes A–E, 45 mm pitch under the PSU: A 8 pump leads, B 2 steppers (turntable, spin-mix),\nC servos, D spare, E 6 load-cell leads"),
             ("H", HINGE, "service loop: bundles L and C zip-tied to floor slots and lid-edge slots"),
             ("L", INK, "turn-button latch blocks (M3×16 pivots) in the lid's top-edge notches"),
             ("M", "#5C6F7A", "M5 self-tap bosses (2 per side) for the frame brackets"),
             ("S", "#795548", "open-stop lip: the lid's bottom edge lands on it when the lid is flat (~92°)")]
    legend(F, 60, 1590, items, size=23)
    F.save(REN / "ebox_rev4_fixed_wiring_callouts.png"); print("wrote fixed")
    # bottom view
    o = Ortho(-89.9, -90, 6.5, 2000, 1000, center=(0, 210, 0))
    draw(o, [("ebox", "ebox_body", body.intersect(E.box(-150, 150, 140, 280, -5, 6.0)))], 0.2)
    draw(o, [("psu", "psu", E.box(*E.PSU))], 0.5)
    img = composite(o)
    F = Fig(2200, 1400); ox, oy = 100, 230
    F.paste(img, ox, oy); V = View(F, o, ox, oy)
    F.text(50, 36, "Electronics box rev4  ·  BOTTOM VIEW: five 1\" (25.4 mm) wire holes under the PSU", 40, weight="bold")
    F.text(50, 100, "Looking up at the floor: hinge / lid edge at the top, back plate (toward the pump motors) at the bottom; PSU (grey) seen through the holes.\n"
           "Holes on 45 mm centres (19.6 mm webs), 13 mm in front of the back plate; the floor is 40 mm above the table, so cables have room to turn.", 24, va="top")
    for i, hx in enumerate(E.HOLES_X):
        p = V.P((hx, E.HOLES_Y, 0.5))
        F.badge(p[0], p[1], "ABCDE"[i], "#2E7D32", r=30, size=28)
    a = V.P((E.HOLES_X[0], E.HOLES_Y - 22, 0)); b = V.P((E.HOLES_X[1], E.HOLES_Y - 22, 0))
    F.ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<->", color=INK, lw=2.5))
    F.text((a[0] + b[0]) / 2, a[1] + 10, "45", 26, ha="center")
    V.call((0, 176, 0.5), "floor zip-tie slots (service loop)", 300, 140, HINGE)
    V.call((-100, 160, 6), "hinge knuckles", -150, 160, INK)
    V.call((40, 162.7, 1), "open-stop lip", 330, 60, "#795548")
    F.save(REN / "ebox_rev4_bottom_holes.png"); print("wrote bottom")

if __name__ == "__main__":
    which = sys.argv[1:] or ["lid", "conn", "access", "routing", "fixed", "machine"]
    if "lid" in which: lid_view()
    if "conn" in which: connectors_view()
    if "access" in which: access_view()
    if "routing" in which: routing_view()
    if "fixed" in which: fixed_view()
    if "machine" in which: machine_views()
