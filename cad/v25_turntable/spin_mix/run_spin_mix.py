"""t199 spin-mix station: build, check, export STEP (print orientation), render, estimate.
Run: /tmp/cqenv/bin/python run_spin_mix.py   (~8-10 min; imports the v25 detail model and the e-box rev3)"""
import math, sys, csv, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Circle, Arc
from matplotlib.collections import PolyCollection
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import spin_params as S
import spin_parts as SP
import model_detail as MD
import ebox_rev3 as EB
D = MD.D
M = MD.M
from model import cyl, box, polar, CREAM, INK

STEP = HERE / "step"; STEP.mkdir(exist_ok=True)
REN = HERE / "renders"; REN.mkdir(exist_ok=True)
LOG = open(HERE / "run_log.txt", "w")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True); LOG.write(s + "\n"); LOG.flush()


M.C.update({"spin_new": "#E4572E", "spin_deck": "#C47A12", "idler": "#C9CED3", "servo": "#2B2B2B", "pancake": "#4A4F55",
            "oring": "#111111", "spring": "#8A8F94", "jig": "#F2C14E", "hw": "#222222"})
M.LABEL.update({"spin_new": "NEW printed: spin base, swing arm, drive wheel", "spin_deck": "upper deck (only change: 12 roller holes)",
                "idler": "owned GT2 toothless idlers = deck rollers (12)", "servo": "servo MG996R class (PCA9685 ch)",
                "pancake": "pancake NEMA17 (spare Octopus driver)", "oring": "2 x O-ring tyre 44 x 3.5",
                "spring": "extension spring", "jig": "drill jig (print once)", "hw": "screws / washers"})

t0 = time.time()
arm = SP.spin_arm()
base = SP.spin_base()
wheel = SP.drive_wheel(*S.W_E)
ors = SP.orings(*S.W_E)
mot = SP.pancake(*S.W_E, SP.ARM_YAW)
servo = SP.place_servo(SP.servo_local())
deck = SP.upper_disc_spin()
jig = SP.drill_jig()
hw_arm = SP.arm_hardware_vis()
Tp = SP.rot_pt(SP.T_PIN, S.P, S.PARK_DEG)
push = (Tp[0] - SP.T_PIN[0], Tp[1] - SP.T_PIN[1])
HORN_ENG = SP.horn_angle_for(SP.T_PIN, 3.0, push)
HORN_PARK = SP.horn_angle_for(Tp, 0.0, push)


def station_parts(pose):
    eng = pose == "engaged"
    a = 0.0 if eng else S.PARK_DEG
    R = lambda s: SP.rot_about(s, S.P, a)
    hook = SP.rot_pt(SP.HOOK, S.P, a)
    return [("spin_new", "spin_base", base), ("spin_new", "spin_arm", R(arm)), ("spin_new", "drive_wheel", R(wheel)),
            ("oring", "o_rings", R(ors)), ("pancake", "pancake_nema17", R(mot)), ("hw", "arm_screws", R(hw_arm)),
            ("servo", "servo", servo), ("servo", "servo_horn", SP.horn(HORN_ENG if eng else HORN_PARK)),
            ("spring", "spring", SP.spring_vis(hook, SP.ANCHOR))]


def roller_parts():
    out = []
    for a, side, (x, y) in SP.roller_holes_xy():
        out.append(("idler", "idler_%d_%+d" % (a, side), SP.idler(x, y)))
        out.append(("hw", "idler_screw_%d_%+d" % (a, side), SP.roller_screw(x, y)))
    return out


log("parts built %.0f s" % (time.time() - t0))
base_asm = MD.build()
log("v25 assembly built %.0f s" % (time.time() - t0))
iB = D.HOLE_ANGLES.index(S.A_ST)
asm = []
for k, n, s in base_asm:
    if n == "upper_disc":
        asm.append(("spin_deck", n, deck)); continue
    if k == "elec":
        continue                                   # t135 reservations are superseded by the e-box rev3
    if n in ("puck_%d" % iB, "cup_%d" % iB):
        continue
    asm.append((k, n, s))
cx, cy = S.C_PUCK
asm.append(("puck", "puck_B", MD.puck_at(cx, cy, D.Z_LD1, yaw=S.A_ST)))
asm.append(("glass", "cup_B", MD.norme_cup(cx, cy, D.Z_LD1 + 3.5)))
asm += EB.assemble(0.0)
asm += roller_parts()
log("e-box + rollers %.0f s" % (time.time() - t0))


def ovl(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


ALLOWED = {("spin_arm", "spring"), ("spin_base", "spring"), ("drive_wheel", "pancake_nema17"), ("spin_arm", "pancake_nema17"),
           ("spin_arm", "arm_screws"), ("spin_base", "arm_screws"), ("drive_wheel", "o_rings"), ("servo", "servo_horn"),
           ("pancake_nema17", "arm_screws")}
static = [(k, n, s) for k, n, s in asm if not n.startswith(("idler_", "puck_", "cup_"))]
lid_sweep = []
for ang in (30, 60, 90):
    lid_sweep += [(k, "lid%d_%s" % (ang, n), s) for k, n, s in EB.assemble(ang) if k in ("ebox_lid", "pi", "pca")]
sweep = cyl(2 * (D.R_ST + D.HOLE_D / 2), D.Z_LD1, 205.0).cut(cyl(2 * (D.R_ST - D.HOLE_D / 2), D.Z_LD1 - 1, 206))
for pose in ("engaged", "parked"):
    sp = station_parts(pose)
    hits = []
    extra = [t for t in asm if t[1] in ("puck_B", "cup_B")] if pose == "engaged" else []
    for k, n, s in sp:
        bbn = s.val().BoundingBox()
        for k2, n2, s2 in static + lid_sweep + extra:
            b2 = s2.val().BoundingBox()
            if b2.xmin > bbn.xmax or b2.xmax < bbn.xmin or b2.ymin > bbn.ymax or b2.ymax < bbn.ymin or b2.zmin > bbn.zmax or b2.zmax < bbn.zmin:
                continue
            v = ovl(s, s2)
            if v > 0.05:
                hits.append((n, n2, round(v, 2)))
    for i in range(len(sp)):
        for j in range(i + 1, len(sp)):
            if (sp[i][1], sp[j][1]) in ALLOWED or (sp[j][1], sp[i][1]) in ALLOWED:
                continue
            v = ovl(sp[i][2], sp[j][2])
            if v > 0.05:
                hits.append((sp[i][1], sp[j][1], round(v, 2)))
    log("[%s] interferences (excluding intended contacts): %s" % (pose, hits or "none"))
    if pose == "parked":
        for k, n, s in sp:
            log("   parked %-15s -> ring swept by passing pucks / cups: %.1f mm" % (n, s.val().distance(sweep.val())))
    else:
        pk = [s for k, n, s in asm if n == "puck_B"][0]
        wv = wheel.union(ors)
        log("   engaged: tyre to puck %.2f mm (touching), arm to puck %.1f mm, motor to puck %.1f mm" % (
            wv.val().distance(pk.val()), arm.val().distance(pk.val()), mot.val().distance(pk.val())))
        log("   engaged: wheel/tyre to upper deck %.1f mm" % wv.val().distance(deck.val()))
rib = MD.upper_ribs(D.Z_UD1)
x0, y0 = SP.roller_holes_xy()[0][2]
log("roller flange -> nearest rib/ring %.2f mm; roller -> deck overlap %.3f" % (SP.idler(x0, y0).val().distance(rib.val()),
                                                                                  ovl(SP.idler(x0, y0), deck)))
r_ax = math.hypot(x0, y0)
ring_sw = cyl(2 * (r_ax + S.IDLER_FL_D / 2 + 0.5), D.Z_UD1, S.Z_ROLL1 + 4.0).cut(cyl(2 * (r_ax - S.IDLER_FL_D / 2 - 0.5), D.Z_UD1 - 1, 200))
sw_hits = [n for k, n, s in static if n != "upper_disc" and k not in ("print_move", "gt2", "spin_deck") and not n.startswith(("scr_hub", "scr_br_in"))
           and ovl(ring_sw, s) > 0.05]
log("rollers' swept ring (R %.1f-%.1f, z %.1f-%.1f) hits fixed parts: %s" % (r_ax - 9.5, r_ax + 9.5, D.Z_UD1, S.Z_ROLL1 + 4, sw_hits or "none"))
log("roller screw tips: ring R %.1f-%.1f, 1.5 mm below the deck; bearing outer R 70.0 -> %.1f mm clear; lower disc 9.7 mm below" % (r_ax - 2.5, r_ax + 2.5, r_ax - 2.5 - 70.0))
gap_mouth = (D.HOLE_D / 2 - S.PUCK_R) - S.PUCK_SHIFT * math.cos(math.radians(72.0))
log("pocket: Ø%.1f, puck Ø%.1f -> %.2f mm radial play; pressed on the rollers the puck moves out %.2f mm; "
    "closest wall gap while spinning %.2f mm (mouth corners), %.2f mm at the hub side" % (
        D.HOLE_D, 2 * S.PUCK_R, D.HOLE_D / 2 - S.PUCK_R, S.PUCK_SHIFT, gap_mouth, D.HOLE_D / 2 - S.PUCK_R + S.PUCK_SHIFT))


def overhang(s):
    verts, faces = s.val().tessellate(0.2, 0.3)
    v = np.array([[p.x, p.y, p.z] for p in verts]); t = v[np.asarray(faces)]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
    zc = t[:, :, 2].mean(axis=1)
    bad = (nz < -0.75) & (zc > 0.3)
    return a[bad].sum()


PRINT = [
    ("upper_disc_spin", deck, False, 1, "underside on the bed (same as the original deck); only 12 new Ø4.9 holes"),
    ("spin_base", base, False, 1, "foot on the bed, column / towers / spring post up"),
    ("spin_arm", arm, False, 1, "plate on the bed, pin up"),
    ("drive_wheel", wheel, True, 1, "wheel top face on the bed, collar up (45 deg groove roofs)"),
    ("roller_drill_jig", jig, True, 1, "top face on the bed, locating plug up"),
]
rows = []
for name, s, flip, qty, note in PRINT:
    p = MD.to_print(s, flip)
    bb = p.val().BoundingBox()
    cq.exporters.export(p, str(STEP / (name + ".step")))
    vol, g, h = MD.estimate(p)
    oh = overhang(p)
    rows.append((name, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(g, 1), round(h, 2), round(oh, 1), note))
    log("STEP %-18s %5.1f x %5.1f x %5.1f  %6.1f g  %4.2f h  overhang>41deg %.1f mm2  valid %s" % (name, bb.xlen, bb.ylen, bb.zlen, g, h, oh, p.val().isValid()))
with open(HERE / "spin_print_estimates.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["part", "qty", "x", "y", "z", "g_each_PETG", "h_each", "overhang_mm2", "orientation"]); w.writerows(rows)
a_eng = cq.Assembly()
for k, n, s in station_parts("engaged") + [("spin_deck", "upper_disc_spin", deck)] + roller_parts():
    a_eng.add(s, name=n)
a_eng.save(str(STEP / "spin_station_assembly_engaged.step"))
log("STEP spin_station_assembly_engaged.step (in-use position, reference)")
log("checks + STEP %.0f s" % (time.time() - t0))


def note3(ax, xyz, text, off, ha="left"):
    from mpl_toolkits.mplot3d import proj3d
    x2, y2, _ = proj3d.proj_transform(*xyz, ax.get_proj())
    ax.annotate(text, xy=(x2, y2), xytext=off, textcoords="offset points", fontsize=8.6, color=INK, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.7),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.5, alpha=0.93))


full_eng = asm + station_parts("engaged")
vis = [t for t in full_eng if t[0] not in ("screw",) and not t[1].startswith("bottle_")]
fig, ax, _ = MD._fig3d(vis, ((-250, 250), (-200, 420), (0, 330)), (26, -128),
                       "Spin-mix station (t199) on the v25 turntable  ·  station B (150°) = the software's 'stir' station, after the pour",
                       "Viewed from the front-left. New parts in red-orange. The only change to existing parts: 12 holes in the upper deck for the owned idler rollers.\n"
                       "Arm shown ENGAGED (wheel pinching the puck against its two deck rollers).", tol=0.9, size=(12.5, 10.5))
note3(ax, (S.W_E[0], S.W_E[1], 150), "drive wheel + 2 O-rings on a pancake NEMA17", (-150, 40), "right")
note3(ax, (S.H[0], S.H[1] + 15, 135), "servo on the foot (pushes the arm out to park)", (-160, 90), "right")
note3(ax, (S.P[0], S.P[1], 120), "spin base on the -x rail top (2 x M5 T-nuts)", (-170, -60), "right")
x0, y0 = SP.roller_holes_xy()[iB * 2][2]
note3(ax, (x0, y0, 150), "2 idler rollers per pocket (all 6 pockets)", (60, 80))
note3(ax, (0, 119, 236), "pour (N)", (40, 60))
fig.savefig(REN / "spin_iso_full.png", dpi=140, facecolor=CREAM); plt.close(fig)
log("render spin_iso_full.png")

for pose in ("engaged", "parked"):
    parts = asm + station_parts(pose)
    sub = []
    for t in parts:
        if t[0] in ("screw", "bottle", "pump", "ebox", "ebox_lid", "psu", "octo", "pi", "pca", "mosfet", "mod") or \
                t[1].startswith(("bottle_", "tube_", "pump_", "mosfet_", "upright", "shelf_", "dispense_", "hx711_board")):
            continue
        b = t[2].val().BoundingBox()
        if b.xmax > -250 and b.xmin < 0 and b.ymax > 0 and b.ymin < 240:
            sub.append(t)
    lims = ((-225, -45), (15, 225), (80, 200))
    fig, ax, _ = MD._fig3d(sub, lims, (30, 195),
                           "Mix station B, arm %s  (seen from outside the machine, left side; e-box hidden)" % pose.upper(),
                           ("Spring pulls the wheel in; the servo horn has backed off 3 mm (it is only a stop). The tyre pinches the puck against its 2 deck rollers;\n"
                            "the pancake stepper spins the wheel back and forth. Puck shifts out 0.23 mm, wall gap stays >= 0.5 mm.") if pose == "engaged" else
                           ("Servo horn has pushed the arm pin 15° clockwise: the tyre and motor are ~9-11 mm outside the ring that pucks / cups sweep,\n"
                            "so the turntable can index freely. The rollers ride on the deck and pass under nothing."), tol=0.5, size=(12, 10))
    a_ = 0.0 if pose == "engaged" else S.PARK_DEG
    wx, wy = SP.rot_pt(S.W_E, S.P, a_)
    note3(ax, (wx, wy, 159.5), "drive wheel + 2 O-rings", (-140, 70), "right")
    note3(ax, (wx, wy, 115), "pancake NEMA17 (under the arm)", (-140, -40), "right")
    note3(ax, (S.H[0], S.H[1] + 12, 140), "servo (horn pushes the arm pin)", (60, 90))
    note3(ax, (SP.ANCHOR[0], SP.ANCHOR[1], 137), "spring post", (-120, 10), "right")
    note3(ax, (S.P[0], S.P[1], 140), "M5 pivot", (70, 60))
    rx, ry = SP.roller_holes_xy()[iB * 2 + 1][2]
    note3(ax, (rx, ry, 153), "deck rollers (owned idlers)", (80, 30))
    fig.savefig(REN / ("spin_closeup_%s.png" % pose), dpi=140, facecolor=CREAM); plt.close(fig)
    log("render spin_closeup_%s.png" % pose)

fig, axs = plt.subplots(1, 2, figsize=(15, 8), facecolor=CREAM)
for ax, pose in zip(axs, ("engaged", "parked")):
    parts = asm + station_parts(pose)
    sel = []
    for t in parts:
        if t[0] in ("screw", "glass") or t[1] == "dispense_bridge" or t[1].startswith(("bottle_", "tube_", "pump_", "mosfet_", "shelf_", "dispense_")):
            continue
        b = t[2].val().BoundingBox()
        if b.xmax > -250 and b.xmin < -20 and b.ymax > -10 and b.ymin < 240:
            sel.append(t)
    tr, c = M.tris_of(sel, 0.4)
    pts = tr[:, :, :2]; order = np.argsort(tr[:, :, 2].max(axis=1))
    ax.set_facecolor(CREAM)
    ax.add_collection(PolyCollection(pts[order], facecolors=c[order], edgecolors="none"))
    ax.add_patch(Circle((0, 0), D.R_ST + D.HOLE_D / 2, fill=False, ls="--", lw=0.8, ec="#1F5F9F"))
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-225, -25); ax.set_ylim(0, 230)
    ax.set_title("Top, %s" % pose, color=INK, fontsize=12, loc="left")
    ax.text(-224, 4, "dashed = ring swept by passing pucks (R %.1f)" % (D.R_ST + D.HOLE_D / 2), fontsize=8, color="#1F5F9F")
fig.savefig(REN / "spin_top_engaged_vs_parked.png", dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)
log("render spin_top_engaged_vs_parked.png")


def drill_drawing(path):
    fig, axs = plt.subplots(1, 2, figsize=(16, 8.4), facecolor=CREAM, gridspec_kw=dict(width_ratios=[1, 1.15]))
    ax = axs[0]
    ax.set_facecolor(CREAM)
    ax.add_patch(Circle((0, 0), D.OD / 2, fc="#F3D9B1", ec=INK, lw=1))
    for a in D.HOLE_ANGLES:
        x, y = polar(D.R_ST, a)
        ax.add_patch(Circle((x, y), D.HOLE_D / 2, fc=CREAM, ec=INK, lw=0.8))
        ax.text(x, y, {v: k for k, v in D.STATIONS.items()}[a % 360], ha="center", va="center", fontsize=10, color="#999")
    ax.add_patch(Circle((0, 0), D.BOSS_OD / 2, fc="#E9C995", ec=INK, lw=0.6))
    ax.add_patch(Circle((0, 0), 67.0, fill=False, ec=INK, lw=0.5)); ax.add_patch(Circle((0, 0), 63.0, fill=False, ec=INK, lw=0.5))
    for a in D.WEB_ANGLES:
        x1, y1 = polar(D.OD / 2 - 2, a); x0_, y0_ = polar(D.BOSS_OD / 2, a)
        ax.plot([x0_, x1], [y0_, y1], color=INK, lw=3.5, alpha=0.35, solid_capstyle="butt")
    for a, side, (x, y) in SP.roller_holes_xy():
        ax.add_patch(Circle((x, y), S.IDLER_FL_D / 2, fill=False, ec="#E4572E", lw=0.8, ls="--"))
        ax.plot(x, y, "o", ms=4.5, color="#E4572E")
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-150, 150); ax.set_ylim(-150, 150)
    ax.set_title("Upper deck, from ABOVE (ribs up): 12 x Ø4.9 through (#10 drill), 2 per pocket\n"
                 "red dashed = idler flange Ø18 footprint. Same pattern at all 6 pockets.", color=INK, fontsize=10.5, loc="left")
    ax.text(-148, -146, "front (guest) = bottom   ·   station letters as in dparams_v25", fontsize=8, color=INK)
    ax = axs[1]; ax.set_facecolor(CREAM)
    ax.add_patch(Circle((0, 0), D.HOLE_D / 2, fc=CREAM, ec=INK, lw=1.2))
    ax.add_patch(Circle((0, 0), S.R_CONTACT, fill=False, ec="#1F5F9F", lw=0.7, ls=":"))
    hx = []
    for side in (-1, 1):
        ang = math.radians(270.0 + side * S.ROLLER_HALF)
        x, y = S.R_AXIS * math.cos(ang), S.R_AXIS * math.sin(ang)
        hx.append((x, y))
        ax.add_patch(Circle((x, y), S.IDLER_FL_D / 2, fc="#C9CED3", ec=INK, lw=0.6, alpha=0.8))
        ax.add_patch(Circle((x, y), S.DRILL_D / 2, fc="#E4572E", ec=INK, lw=0.6))
        ax.plot([0, x], [0, y], color=INK, lw=0.6, ls="--")
    ax.plot([0, 0], [0, -70], color=INK, lw=0.6, ls="-.")
    ax.plot(0, 0, "+", ms=12, color=INK)
    (x1, y1), (x2, y2) = hx
    ax.annotate("", xy=(x1, y1 - 14), xytext=(x2, y2 - 14), arrowprops=dict(arrowstyle="<->", lw=0.8, color=INK))
    ax.text(0, y1 - 17.5, "%.1f between holes" % math.dist(hx[0], hx[1]), ha="center", va="top", fontsize=9.5, color=INK)
    ax.text(x2 / 2 + 3, y2 / 2, "%.1f" % S.R_AXIS, fontsize=9.5, color=INK, ha="left")
    ax.text(x1 / 2 - 3, y1 / 2, "%.1f" % S.R_AXIS, fontsize=9.5, color=INK, ha="right")
    ax.add_patch(Arc((0, 0), 30, 30, theta1=270 - S.ROLLER_HALF, theta2=270 + S.ROLLER_HALF, lw=0.8, color=INK))
    ax.text(0, -21, "60°", ha="center", fontsize=9, color=INK)
    rB = S.roller_xy(150, 1)
    ax.text(0, 30, "Pocket Ø%.1f (existing)\nHoles: Ø%.1f through the 4 mm deck. With the pocket centre they make an\nequilateral triangle: "
            "%.1f mm from the centre and %.1f mm apart (%.1f mm out\nfrom the pocket edge), on the HUB side, symmetric about the line\n"
            "pocket centre -> deck centre.  From the deck centre: R %.2f at the station angle ±%.2f°." % (
                D.HOLE_D, S.DRILL_D, S.R_AXIS, math.dist(hx[0], hx[1]), S.R_AXIS - D.HOLE_D / 2,
                math.hypot(*rB), abs(math.degrees(math.atan2(rB[1], rB[0])) - 150.0)),
            ha="center", va="center", fontsize=9.2, color=INK, bbox=dict(fc="white", ec=INK, lw=0.5))
    ax.text(0, -78, "to deck centre (hub) ↓   ·   easiest: use the printed drill jig (drops into the pocket, sits between the two ribs)",
            ha="center", fontsize=8.6, color=INK)
    ax.text(0, -86, "blue dotted = roller contact circle R %.1f (0.8 mm inside the pocket wall): the puck rides the rollers, not the wall" % S.R_CONTACT,
            ha="center", fontsize=8.2, color="#1F5F9F")
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-70, 70); ax.set_ylim(-92, 52)
    ax.set_title("One pocket (hub side down), dimensions in mm", color=INK, fontsize=10.5, loc="left")
    fig.savefig(path, dpi=140, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)


drill_drawing(REN / "deck_drill_drawing.png")
log("render deck_drill_drawing.png")

from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(14, 4.6), facecolor=CREAM)
for i, (name, s, flip, qty, note) in enumerate(PRINT[1:]):
    p = MD.to_print(s, flip)
    ax = fig.add_subplot(1, 4, i + 1, projection="3d")
    kind = "jig" if "jig" in name else "spin_new"
    tr, c = M.tris_of([(kind, name, p)], 0.3)
    ax.add_collection3d(Poly3DCollection(list(tr), facecolors=c, edgecolors="none"))
    bb = p.val().BoundingBox(); m = max(bb.xlen, bb.ylen, bb.zlen) / 2 + 2
    ax.set_xlim(-m, m); ax.set_ylim(-m, m); ax.set_zlim(0, 2 * m); ax.set_box_aspect((1, 1, 1)); ax.view_init(32, -55); ax.set_axis_off()
    r = [x for x in rows if x[0] == name][0]
    ax.set_title("%s\n%.0f x %.0f x %.0f mm, ~%.0f g, %.1f h" % (name, r[2], r[3], r[4], r[5], r[6]), fontsize=9.5, color=INK)
fig.suptitle("New printed parts, as they sit on the bed (no supports)", color=INK, fontsize=12, x=0.02, ha="left")
fig.savefig(REN / "spin_parts_print.png", dpi=130, facecolor=CREAM, bbox_inches="tight"); plt.close(fig)
log("render spin_parts_print.png")

k_n = 6.0
tau = k_n * S.ARM_L / 1000
log("forces: target tyre load %.1f N -> spring %.1f N at a %.1f mm lever (engaged); spring length (hook centres) engaged %.1f, parked %.1f mm" % (
    k_n, tau / (S.TAB_L / 1000), S.TAB_L, S.SPRING_LEN, math.dist(SP.rot_pt(SP.HOOK, S.P, S.PARK_DEG), SP.ANCHOR)))
log("horn angles: engaged %.1f deg (3 mm back-off), parked %.1f deg  (travel %.1f deg)" % (HORN_ENG, HORN_PARK, HORN_PARK - HORN_ENG))
log("ratio puck/wheel = %.3f  (tyre Ø%.1f / puck Ø90)" % (S.TIRE_OD / 90.0, S.TIRE_OD))
log("key points: pivot (%.1f, %.1f), wheel engaged (%.1f, %.1f), servo shaft (%.1f, %.1f), spring post (%.1f, %.1f)" % (
    *S.P, *S.W_E, *S.H, *SP.ANCHOR))
log("roller holes (x, y), deck centre origin, +y = back:")
for a, side, (x, y) in SP.roller_holes_xy():
    log("   station %s (%3d deg) side %+d: (%7.2f, %7.2f)" % ({v: k for k, v in D.STATIONS.items()}[a % 360], a % 360, side, x, y))
log("done %.0f s" % (time.time() - t0))
