"""t174 / COC-23 rev2, rev3 (this file): the 24->12 V pump converter is now the HOMELYLIFE EA120-12V (24 V in, 12 V 10 A / 120 W out,
46 x 32 x 18 mm, screw-terminal module, no published mounting holes) held by its BODY in a rail cradle + one zip tie.

rev2 text: electronics box that opens like a book (bottom hinge), bolted to the FRONT faces of the
rear tie (z 90 slot) and the front pump-shelf beam (z 160 slot), i.e. on the vertical back frame, under the pumps.

Why front-of-back and why the lid is only the LOWER front:
  * behind the uprights there is only ~94 mm under the pump wall (z 96) before the little pump motors, and the
    bottles stand 87 mm behind the wall, so the 115 mm-tall PSU on edge cannot go there;
  * in front, a bottom-hinged lid sweeps a quarter circle toward the turntable. Any lid taller than ~96 mm hits the
    N load cell (z 103) / the lower disc (z 114) / the cups on the way down. So the box is a tall fixed body
    (PSU on edge in the top, behind a screwed cover) and a 96 mm book lid on the bottom that drops all the way
    flat (90 deg) under the disc rim, with every board reachable.
Run: /tmp/cqenv/bin/python ebox_rev2.py   (imports model_detail, ~2-3 min)
"""
import math, itertools, csv, sys
from pathlib import Path
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import model_detail as md
import dparams_v25 as D
M = md.M
box, cyl = md.box, md.cyl
STEP, REN = md.STEP, md.REN
CREAM, INK = md.CREAM, md.INK

# ------------------------------------------------------------------ parameters (mm, machine coords)
EX = D.EBOX_X              # 138: half width (276 wide); leaves a 6-12 mm lane each side for the little-pump tubes (rails at 150)
W = 3.0                    # wall
Y_FRONT = 150.0            # lid outer face / box front plane
Y_BACK = 270.0             # back face = front faces of the rear tie and shelf beam
BACK_T = 6.0               # back plate (M5 counterbores 3 deep)
Y_COVER = 208.0            # PSU cover front face (cover 4 thick, 208-212)
Z_BOT, Z_FLOOR = 1.0, 4.0  # box bottom 1 mm off the table, 3 mm floor
Z_SHELF0, Z_SHELF1 = 97.0, 100.0     # roof of the lower compartment = shelf under the PSU
Z_TOP = 218.5              # dispense arm bottom is z 221.6 (x +-34): 3.1 mm
HINGE_Y, HINGE_Z, KN_D = 155.5, 8.0, 11.0
LID_BOT = 2.5              # lid bottom edge (its corner swings down to z 0.6 at 45 deg)
HINGE_X = (-100.0, 100.0)
LID_X = EX - W - 0.5       # lid sits between the side walls
LID_T = 3.0
LID_TOP = Z_SHELF0 - 0.5
# PSU: BOSYTRO SJK-24V-480W, 215 x 115 x 50 (listing), on its long edge, AC end toward +x
PSU = (-126.0, 89.0, 213.0, 263.0, Z_SHELF1 + 0.5, Z_SHELF1 + 115.5)
# Jim's MOSFET board: 2.2 x 2.0 in, 2 holes 0.125 in (read as 0.125, not 1.25) 1.285 in c-c, 0.2 in from the short edge
MB_L, MB_W = 2.2 * 25.4, 2.0 * 25.4
MB_HC, MB_HE = 1.285 * 25.4, 0.2 * 25.4
MB_X = (24.0, 80.0)        # left edge x of the two boards (50.8 wide), on the back wall
MB_Z0 = 40.0
OCTO = (-133.0, 27.0, 163.0, 263.0)   # 160 x 100 on the floor, holes 150 x 90 (5 from edges)
OCTO_Z = Z_FLOOR + 10.0    # pcb bottom (10 mm bosses clear the hinge webs)
PI = (44.0, 129.0, 30.0, 86.0)        # on the lid: x span, z span when closed (85 x 56), microSD end at -x, USB-A at +x
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
LATCH_X = (-80.0, 80.0)
# t175: PCA9685 16-ch PWM/servo breakout (Adafruit 815 layout): 62.23 x 25.4, 4 x D2.5 holes on 55.88 x 19.05 (3.17 / 3.18 from the edges)
PCA = (-126.0, 62.0)      # lower-left corner on the lid (x, z closed); servo headers along the bottom long edge, V+ terminal top centre
PCA_L, PCA_W = 62.23, 25.4
PCA_HOLES = [(3.17, 3.18), (59.05, 3.18), (3.17, 22.23), (59.05, 22.23)]
# t175: USC02A = Pololu Micro Maestro 6-ch USB servo controller (PCB dev code usc02a): 21.6 x 31.2 x 4.2, 2 x D2.18 holes at (2.5, 28.7), (19.1, 13.3) (Pololu drawing)
MAE = (-55.0, 56.0)       # lower-left corner on the lid; mini-USB at the top edge, servo header rows at the bottom
MAE_L, MAE_W = 21.6, 31.2
MAE_HOLES = [(2.5, 28.7), (19.1, 13.3)]
# rev3: HOMELYLIFE EA120-12V pump converter, 32 (x) x 46 (y) x 18 (z) body, terminal ends toward +/-y, held by its body (no hole pattern published)
EA_CX, EA_X, EA_Y0, EA_Y1 = 69.0, 32.0, 206.0, 252.0     # centre x, body width, body y span (46 long)
EA_PAD, EA_RAIL_T, EA_RAIL_H = 3.0, 3.0, 14.0             # rest ribs 3 high (zip-tie tunnel under the body), rails 3 thick x 14 high from the floor
SERVO_BUCK = (95.0, 121.0, 108.0, 149.0)   # x, z: 24 -> 6 V servo regulator in the PSU-compartment end gap (e.g. Pololu D36V50F6, 25.4 x 40.6)
MOUNT = [(-120.0, 90.0), (120.0, 90.0), (-120.0, 160.0), (120.0, 160.0)]   # M5 into rear tie / shelf beam front slots
COVER_COLS = [(-131.0, 106.0), (131.0, 106.0), (-131.0, 209.0), (131.0, 160.0)]
IEC = (216.0, 263.5, 180.0, 207.5)    # +x side wall cutout (y, z): 47.5 x 27.5 snap-in 3-in-1 inlet (switch + fuse + C14)


def prism_yz(pts, x0, x1):
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def floor_boss(x, y, h, d=7.0, tap=2.9):
    """boss up from the floor; 45 deg gusset on its +y side (the print 'down' side: the box prints back-plate down)."""
    r = d / 2
    b = cyl(d, Z_FLOOR - 0.1, Z_FLOOR + h, x, y)
    g = prism_yz([(y, Z_FLOOR - 0.1), (y, Z_FLOOR + h), (y + r + h, Z_FLOOR - 0.1)], x - r, x + r)
    g = g.intersect(box(x - r - 1, x + r + 1, y - 1, Y_BACK - BACK_T + 0.1, 0, 50))
    return b.union(g), cyl(tap, Z_FLOOR + h - 8, Z_FLOOR + h + 1, x, y)


def wall_boss(x, z, h, d=7.0, tap=2.9):
    """standoff on the back wall's front face (y = 264), axis along -y (vertical in print)."""
    y0 = Y_BACK - BACK_T
    return md.hcyl_y(d, y0 - h, y0 + 0.1, x, z), md.hcyl_y(tap, y0 - h - 1, y0 + 4, x, z)


def ea120_cradle(p):
    """rev3: two side rails (run along y from the back plate, so they print as vertical walls), two 45-degree rest ribs under the
    body ends (leave a tunnel for a zip tie), two 45-degree back stops, tie windows in the rails, airflow slots in the floor and rails."""
    xi = EA_X / 2 + 0.25                                    # pocket half width 16.25 (32.5 wide)
    yb = Y_BACK - BACK_T
    zt = Z_FLOOR + EA_RAIL_H
    for sx in (-1, 1):
        xa, xb = sorted((EA_CX + sx * xi, EA_CX + sx * (xi + EA_RAIL_T)))
        p = p.union(box(xa, xb, EA_Y0 - 1.0, yb + 0.1, Z_FLOOR - 0.1, zt))
        # back stop wedge: module face flat at y = EA_Y1 + 0.3, 45 deg support on its +y side (nothing hangs in print)
        d = 4.0
        xr = EA_CX + sx * xi
        pts = [(xr + sx * 0.1, EA_Y1 + 0.3), (xr - sx * d, EA_Y1 + 0.3), (xr - sx * d, EA_Y1 + 1.3), (xr + sx * 0.1, EA_Y1 + 1.3 + d)]
        wdg = cq.Workplane("XY").polyline(pts).close().extrude(10.0).translate((0, 0, Z_FLOOR + 3.0))
        p = p.union(wdg)
    # rest ribs: 6 wide at the top, 12 at the base (45 deg both sides), spanning the pocket and fused into both rails
    for yc in (EA_Y0 + 4.0, EA_Y1 - 4.0):
        rib = prism_yz([(yc - 6.0, Z_FLOOR - 0.1), (yc - 3.0, Z_FLOOR + EA_PAD), (yc + 3.0, Z_FLOOR + EA_PAD), (yc + 6.0, Z_FLOOR - 0.1)],
                       EA_CX - xi - 1.0, EA_CX + xi + 1.0)
        p = p.union(rib)
    # cuts: tie windows (tunnel level, one zip tie around body + rails), rail airflow windows, floor airflow slots
    yt = (EA_Y0 + EA_Y1) / 2
    for sx in (-1, 1):
        xa, xb = sorted((EA_CX + sx * (xi - 1.0), EA_CX + sx * (xi + EA_RAIL_T + 1.0)))
        p = p.cut(box(xa, xb, yt - 2.5, yt + 2.5, Z_FLOOR - 0.05, Z_FLOOR + EA_PAD + 0.5))
        for y0_, y1_ in ((214.0, 224.0), (233.0, 243.0)):
            p = p.cut(box(xa, xb, y0_, y1_, Z_FLOOR + 6.0, Z_FLOOR + 11.0))
    for sx in (-1, 1):
        p = p.cut(box(EA_CX + sx * 8.0 - 3.0, EA_CX + sx * 8.0 + 3.0, 217.0, 241.0, Z_BOT - 1.0, Z_FLOOR + 0.5))
    return p


def fixed_box():
    yb = Y_BACK - BACK_T
    p = box(-EX, EX, yb, Y_BACK, Z_BOT, Z_TOP)                                   # back plate
    p = p.union(box(-EX, EX, 164.0, yb + 0.1, Z_BOT, Z_FLOOR))                   # floor
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - W), sx * EX))
        p = p.union(box(xa, xb, Y_FRONT, Y_BACK, Z_BOT, Z_SHELF1))               # lower side walls
        p = p.union(box(xa, xb, Y_COVER + 4, Y_BACK, Z_SHELF1 - 0.1, Z_TOP))     # upper side walls
    p = p.union(box(-EX, EX, Y_FRONT, yb + 0.1, Z_SHELF0, Z_SHELF1))             # roof / PSU shelf
    p = p.union(box(-EX, EX, Y_COVER + 4, Y_BACK, Z_TOP - W, Z_TOP))             # top wall
    # hinge: fixed knuckles A (clearance) and B (self-tap) either side of each lid knuckle
    for s in HINGE_X:
        for xa, xb, dh in ((s - 16, s - 6, 3.4), (s + 6, s + 16, 2.9)):
            k = md.hcyl_x(KN_D, xa, xb, HINGE_Y, HINGE_Z)
            zt_ = HINGE_Z + KN_D / 2
            web = prism_yz([(HINGE_Y, Z_BOT), (HINGE_Y, zt_), (HINGE_Y + 2, zt_), (HINGE_Y + 2 + zt_ - Z_FLOOR, Z_FLOOR),
                            (HINGE_Y + 2 + zt_ - Z_FLOOR + 0.5, Z_FLOOR), (HINGE_Y + 2 + zt_ - Z_FLOOR + 0.5, Z_BOT)], xa, xb)
            p = p.union(k).union(web)
            p = p.cut(md.hcyl_x(dh, xa - 1, xb + 1, HINGE_Y, HINGE_Z))
    holes = []
    # Octopus bosses (10 high) on the floor
    x0, x1, y0, y1 = OCTO
    for hx, hy in ((x0 + 5, y0 + 5), (x1 - 5, y0 + 5), (x0 + 5, y1 - 5), (x1 - 5, y1 - 5)):
        b, h = floor_boss(hx, hy, 10.0); p = p.union(b); holes.append(h)
    # 24->12 V HOMELYLIFE EA120-12V (body cradle, see ea120_cradle), 24->5 V buck (27 x 63, 2 holes), bus strip (2 holes)
    p = ea120_cradle(p)
    for hx, hy in ((121, 205), (121, 258)):
        b, h = floor_boss(hx, hy, 3.0); p = p.union(b); holes.append(h)
    for hx, hy in ((40, 181), (129, 181)):
        b, h = floor_boss(hx, hy, 3.0); p = p.union(b); holes.append(h)
    # MOSFET boards on the back wall: 2 holes on the bottom short edge + one rest pad near the top edge
    for xl in MB_X:
        cx = xl + MB_W / 2
        for hx in (cx - MB_HC / 2, cx + MB_HC / 2):
            b, h = wall_boss(hx, MB_Z0 + MB_HE, 5.0); p = p.union(b); holes.append(h)
        p = p.union(md.hcyl_y(8.0, yb - 5.0, yb + 0.1, cx, MB_Z0 + MB_L - 6))
    # HX711 junction board (70 x 35, holes ASSUMED 62 apart) and 4-way blade fuse block (holes ASSUMED 65 apart)
    for hx, hz in ((-129, 73.5), (-67, 73.5), (-53, 74.0), (12, 74.0)):
        b, h = wall_boss(hx, hz, 5.0); p = p.union(b); holes.append(h)
    # PSU: end stops on the shelf, rear spacer ribs
    for xs in (PSU[0] - 3, PSU[1]):
        p = p.union(box(xs, xs + 3, PSU[2], yb + 0.1, Z_SHELF1 - 0.1, Z_SHELF1 + 12))
    for xs in (-80, 0, 80):
        p = p.union(box(xs - 4, xs + 4, PSU[3], yb + 0.1, Z_SHELF1 - 0.1, PSU[5]))
    # cover screw columns (along y, vertical in print)
    for cx_, cz in COVER_COLS:
        p = p.union(md.hcyl_y(9.0, Y_COVER + 4, yb + 0.1, cx_, cz))
        holes.append(md.hcyl_y(2.9, Y_COVER + 3, Y_COVER + 4 + 14, cx_, cz))
    # latch blocks on the roof front (45 deg back slope), M3 pivot along y
    for lx in LATCH_X:
        p = p.union(prism_yz([(146.0, Z_SHELF0 + 1), (146.0, 112.0), (150.0, 112.0), (162.0, Z_SHELF1 - 0.1),
                              (162.0, Z_SHELF0 + 1)], lx - 8, lx + 8))
        holes.append(md.hcyl_y(2.9, 145.0, 157.0, lx, 106.0))
    x0s, x1s, z0s, z1s = SERVO_BUCK
    for xr in (x0s - 2.5, x1s + 0.5):
        p = p.union(box(xr, xr + 2.0, yb - 8.0, yb + 0.1, z0s, z1s))
    p = p.union(box(x0s - 0.5, x1s + 0.5, yb - 4.0, yb + 0.1, z0s - 2.5, z0s))
    for h in holes:
        p = p.cut(h)
    for zs in (z0s + 10, z1s - 10):
        for xs in (x0s - 6, x1s + 3):
            p = p.cut(box(xs, xs + 3, yb - 1, Y_BACK + 1, zs - 2, zs + 2))      # zip-tie slots over the module
    # M5 mount holes, button-head counterbore from inside
    for mx, mz in MOUNT:
        p = p.cut(md.hcyl_y(5.5, yb - 1, Y_BACK + 1, mx, mz)).cut(md.hcyl_y(10.4, yb - 1, yb + 3.0, mx, mz))
    # vents: back plate (PSU zone between / above the beams; lower zone behind the Octopus), top wall, -x side (PSU)
    for vx in np.arange(-100, 101, 12.5):
        for z0, z1 in ((106.0, 145.0), (175.0, 212.0)):
            if abs(vx) < 92 or z0 > 170:
                p = p.cut(box(vx - 2, vx + 2, yb - 1, Y_BACK + 1, z0, z1))
        p = p.cut(box(vx - 2, vx + 2, Y_COVER + 10, Y_BACK - 10, Z_TOP - W - 1, Z_TOP + 1))
    for vx in np.arange(-122, 18, 12.5):
        p = p.cut(box(vx - 2, vx + 2, yb - 1, Y_BACK + 1, 8.0, 48.0))
    for vz in np.arange(110, 211, 12.5):
        p = p.cut(box(-EX - 1, -EX + W + 1, 222.0, 256.0, vz - 2, vz + 2))
    # +x side: IEC inlet (snap-in 47.5 x 27.5), Pi USB-A windows (lid closed), cable grommet slots low at the back
    p = p.cut(box(EX - W - 1, EX + 1, IEC[0], IEC[1], IEC[2], IEC[3]))
    for za, zb in ((36.0, 57.0), (60.0, 81.0)):
        p = p.cut(box(EX - W - 1, EX + 1, 157.0, 178.0, za, zb))
    # -x side: Octopus USB-C / SD window (if your ports are on the short edge) and grommet slots
    p = p.cut(box(-EX - 1, -EX + W + 1, 166.0, 236.0, OCTO_Z + 1, OCTO_Z + 25))
    for sx in (-1, 1):
        xa, xb = sorted((sx * (EX - W - 1), sx * (EX + 1)))
        p = p.cut(box(xa, xb, 240.0, 260.0, 8.0, 20.0))
    p = p.cut(box(34.0, 124.0, yb - 1, Y_BACK + 1, 12.0, 24.0))     # pump-wire slot behind the bucks, z 12-24
    # shelf pass-through for the 24 V leads (left of the PSU) and the AC leads (right end)
    p = p.cut(box(92.0, 112.0, 216.0, 258.0, Z_SHELF0 - 1, Z_SHELF1 + 1))
    return p


def lid():
    p = box(-LID_X, LID_X, Y_FRONT, Y_FRONT + LID_T, LID_BOT, LID_TOP)
    for s in HINGE_X:
        p = p.cut(box(s - 16.5, s - 5.5, Y_FRONT - 1, Y_FRONT + LID_T + 1, Z_BOT - 1, 14.0))
        p = p.cut(box(s + 5.5, s + 16.5, Y_FRONT - 1, Y_FRONT + LID_T + 1, Z_BOT - 1, 14.0))
        p = p.union(md.hcyl_x(KN_D, s - 5.5, s + 5.5, HINGE_Y, HINGE_Z))
        p = p.union(box(s - 5.5, s + 5.5, Y_FRONT, HINGE_Y, LID_BOT, HINGE_Z + KN_D / 2))
        p = p.cut(md.hcyl_x(3.4, s - 7, s + 7, HINGE_Y, HINGE_Z))
    yi = Y_FRONT + LID_T
    # Pi: 5 mm standoffs + 2.4 mm pegs through the Pi's 2.7 mm holes (no M2.5 screws)
    for hx, hz in PI_HOLES:
        x, z = PI[0] + hx, PI[2] + hz
        p = p.union(md.hcyl_y(6.0, yi - 0.1, yi + 5.0, x, z)).union(md.hcyl_y(2.4, yi + 4.9, yi + 9.0, x, z))
    # spare-board pad with a 10 mm grid of blind M3 self-tap holes (future boards / 16-ch IO board if not a HAT)
    p = p.union(box(-130.0, 16.0, yi - 0.1, yi + 3.0, 52.0, 93.0))
    for gx in np.arange(-24, 11, 10):
        for gz in np.arange(57, 90, 10):
            p = p.cut(md.hcyl_y(2.9, yi - 1.0, yi + 3.1, gx, gz))
    yp = yi + 3.0
    for (bx, bz), holes, pd in ((PCA, PCA_HOLES, 2.2), (MAE, MAE_HOLES, 1.9)):
        for hx, hz in holes:
            x, z = bx + hx, bz + hz
            p = p.union(md.hcyl_y(5.0, yp - 0.1, yp + 3.0, x, z)).union(md.hcyl_y(pd, yp + 2.9, yp + 6.5, x, z))
    # zip-tie slots for the hinge service loop, finger recess at the top
    for zx in (-40.0, -25.0, 25.0, 40.0):
        p = p.cut(box(zx - 1.5, zx + 1.5, Y_FRONT - 1, yi + 1, 16.0, 20.0))
    p = p.cut(box(-15, 15, Y_FRONT - 1, Y_FRONT + LID_T + 1, 88.0, LID_TOP + 1))   # finger notch (through, no bridge)
    return p


def psu_cover():
    p = box(-EX, EX, Y_COVER, Y_COVER + 4, Z_SHELF1, Z_TOP)
    for vx in np.arange(-100, 101, 10):
        for z0, z1 in ((150.0, 178.0), (184.0, 210.0)):
            p = p.cut(box(vx - 2, vx + 2, Y_COVER - 1, Y_COVER + 5, z0, z1))
    for cx_, cz in COVER_COLS:
        p = p.cut(md.hcyl_y(3.4, Y_COVER - 1, Y_COVER + 5, cx_, cz))
    return p


def latch_lever(lx, closed=True):
    """turn-button: 4 mm plate pivoting on an M3x16 button in the roof-front block; tab presses the lid top."""
    p = box(lx - 6, lx + 6, 142.0, 146.0, 84.0, 112.0).union(box(lx - 6, lx + 6, 145.9, 149.8, 86.0, 95.0))
    p = p.cut(md.hcyl_y(3.4, 141.0, 147.0, lx, 106.0))
    if not closed:
        p = p.rotate((lx, 0, 106.0), (lx, 1, 106.0), 90)
    return p


# --------------------------------------------------------------- visual parts (not printed)
def vis_parts():
    v = []
    v.append(("psu", "psu_24v_480w", box(*PSU)))
    v.append(("mod", "iec_inlet_switch_fuse", box(105.0, EX - W, IEC[0] + 1, IEC[1] - 1, IEC[2] + 1, IEC[3] - 1)
              .union(box(EX, EX + 3, IEC[0] - 1.5, IEC[1] + 1.5, IEC[2] - 1.5, IEC[3] + 1.5))))
    x0, x1, y0, y1 = OCTO
    v.append(("octo", "octopus_v11", box(x0, x1, y0, y1, OCTO_Z, OCTO_Z + 1.6)
              .union(box(x0 + 8, x1 - 8, y0 + 18, y1 - 6, OCTO_Z + 1.6, OCTO_Z + 32))
              .union(box(x0 + 2, x0 + 40, y0, y0 + 9, OCTO_Z + 1.6, OCTO_Z + 9))))     # USB-C / USB-A / SD edge (assumed front)
    for i, xl in enumerate(MB_X):
        y0b = Y_BACK - BACK_T - 5.0
        v.append(("mosfet", "mosfet_board_%d" % (i + 1), box(xl, xl + MB_W, y0b - 1.6, y0b, MB_Z0, MB_Z0 + MB_L)
                  .union(box(xl + 3, xl + MB_W - 3, y0b - 16, y0b - 1.6, MB_Z0 + 12, MB_Z0 + MB_L - 2))))
    v.append(("mod", "homelylife_ea120_12v_10a", box(EA_CX - EA_X / 2, EA_CX + EA_X / 2, EA_Y0, EA_Y1, Z_FLOOR + EA_PAD + 0.1, Z_FLOOR + EA_PAD + 18.1)))
    v.append(("mod", "buck_24_5v_5a", box(108.0, 134.0, 200.0, 263.0, Z_FLOOR + 3, Z_FLOOR + 23)))
    v.append(("mod", "dc_bus_terminals", box(36.0, 133.0, 168.0, 194.0, Z_FLOOR + 3, Z_FLOOR + 16)))
    v.append(("mod", "hx711_junction", box(-133.0, -63.0, 236.0, 259.0, 56.0, 91.0)))
    x0s, x1s, z0s, z1s = SERVO_BUCK
    v.append(("mod", "servo_buck_6v", box(x0s, x1s, Y_BACK - BACK_T - 12.0, Y_BACK - BACK_T - 0.5, z0s, z1s)))
    v.append(("mod", "fuse_block_4way", box(-58.0, 17.0, 229.0, 259.0, 54.0, 94.0)))
    return v


def lid_vis():
    yi = Y_FRONT + LID_T + 5.0
    x0, x1, z0, z1 = PI
    pi = box(x0, x1, yi, yi + 1.6, z0, z1)
    for hx, hz in PI_HOLES:
        pi = pi.cut(md.hcyl_y(2.7, yi - 1, yi + 3, x0 + hx, z0 + hz))
    pi = pi.union(box(x1 - 18, x1 + 3, yi + 1.6, yi + 17.6, z0 + 3, z1 - 3))          # USB-A / RJ45 block (+x end)
    yb = Y_FRONT + LID_T + 3.0 + 3.0           # board back face on the 3 mm pad standoffs
    bx, bz = PCA
    pca = box(bx, bx + PCA_L, yb, yb + 1.6, bz, bz + PCA_W)
    for hx, hz in PCA_HOLES:
        pca = pca.cut(md.hcyl_y(2.5, yb - 1, yb + 3, bx + hx, bz + hz))
    pca = pca.union(box(bx + 7.5, bx + PCA_L - 7.5, yb + 1.6, yb + 11.6, bz, bz + 8.0))           # 16 x 3 servo header row
    pca = pca.union(box(bx + PCA_L / 2 - 5, bx + PCA_L / 2 + 5, yb + 1.6, yb + 10.6, bz + PCA_W - 8, bz + PCA_W))  # V+ terminal
    mx, mz = MAE
    mae = box(mx, mx + MAE_L, yb, yb + 1.6, mz, mz + MAE_W)
    for hx, hz in MAE_HOLES:
        mae = mae.cut(md.hcyl_y(2.18, yb - 1, yb + 3, mx + hx, mz + hz))
    mae = mae.union(box(mx + 6, mx + 14, yb + 1.6, yb + 5.6, mz + MAE_W - 8, mz + MAE_W + 1))   # mini-USB (top)
    mae = mae.union(box(mx + 1, mx + MAE_L - 1, yb + 1.6, yb + 10.0, mz, mz + 8.0))           # servo header rows
    return [("pi", "pi_4_5", pi), ("pca", "pca9685_16ch", pca), ("pca", "usc02a_micro_maestro", mae)]


def rot_lid(s, ang):
    return s.rotate((0, HINGE_Y, HINGE_Z), (1, HINGE_Y, HINGE_Z), ang)


M.C.update({"pca": "#0B7A75", "ebox": "#3E7C8C", "ebox_lid": "#E2A23B", "psu": "#9AA3AB", "octo": "#1F5FAF", "pi": "#2E9E5B",
            "mosfet": "#C4453A", "mod": "#7A5BA6"})
M.LABEL.update({"pca": "PCA9685 16-ch + USC02A Micro Maestro (servo)", "ebox": "e-box body + PSU cover (printed, fixed)", "ebox_lid": "book lid + latches (printed, drops down)",
                "psu": "BOSYTRO 24 V 480 W PSU (on edge)", "octo": "BTT Octopus V1.1", "pi": "Raspberry Pi 4/5",
                "mosfet": "MOSFET boards (Jim's, 2.2 x 2.0 in)", "mod": "bucks / fuses / terminals / IEC inlet (types)"})


def assemble(open_deg=0.0):
    fx = [("ebox", "ebox_body", fixed_box()), ("ebox", "psu_cover", psu_cover())]
    lidp = [("ebox_lid", "ebox_lid", lid())] + lid_vis()
    lidp = [(k, n, rot_lid(s, open_deg) if open_deg else s) for k, n, s in lidp]
    lev = [("ebox_lid", "latch_%+d" % lx, latch_lever(lx, closed=(open_deg == 0))) for lx in LATCH_X]
    return fx + vis_parts() + lidp + lev


def main():
    M._setup_font()
    base = [t for t in md.build() if not t[1].startswith("keepout_")]
    box_parts = assemble(0.0)
    names_box = {n for _, n, _ in box_parts}
    allp = base + box_parts
    print("solids:", len(allp))
    raw = M.pair_check([p for p in allp if p[0] != "tube"])
    hits = [(a, b, v) for a, b, v in raw if a in names_box or b in names_box]
    print("box-related overlaps:", hits if hits else "none")
    P = {n: s for _, n, s in allp}
    def d(a, b):
        return P[a].val().distance(P[b].val())
    others = [n for k, n, s in base]
    body = "ebox_body"
    near = sorted(((d(body, n), n) for n in others if P[n].val().BoundingBox().zmax > 0), key=lambda t: t[0])[:12]
    rows = []
    rows.append(("body vs rear tie (abut = bolted, z 90 slot)", d(body, "tie_rear"), "0"))
    rows.append(("body vs front shelf beam (abut = bolted, z 160 slot)", d(body, "shelf_beam_f"), "0"))
    rows.append(("body vs side rails", min(d(body, r) for r in ("rail_Y-1", "rail_Y+1")), ">=5"))
    rows.append(("body vs uprights / rear legs", min(d(body, r) for r in ("upright_-1", "upright_+1", "leg_r-1", "leg_r+1")), ">=5"))
    rows.append(("body vs dispense arm (top z 218.5, arm 221.6)", d(body, "dispense_arm"), ">=3"))
    cups = [n for n in others if n.startswith("cup_")]
    rows.append(("body vs nearest cup", min(d(body, c) for c in cups), ">=10"))
    rows.append(("body vs lower / upper disc", min(d(body, "lower_disc"), d(body, "upper_disc")), ">=8"))
    cells = [n for n in others if n.startswith("cell_") or n.startswith("pad_")]
    rows.append(("body vs cells / pads", min(d(body, c) for c in cells), ">=15"))
    pumps = [n for n in others if n.startswith("pump_")]
    rows.append(("body vs pumps + pump wall", min(d(body, pm) for pm in pumps), ">=5"))
    tubes = [n for n in others if n.startswith("tube_")]
    rows.append(("body vs outlet tubes (little tubes now climb in the -x lane)", min(d(body, t) for t in tubes), ">=2"))
    sm_t = [t for t in tubes if "_sm_" in t]
    own = {"tube_sm_%g" % xc: "pump_sm_%d" % i for i, xc in enumerate(D.SM_XC)}     # each tube starts ON its own barb
    rows.append(("little tubes vs other pumps / pump wall (own barb excluded)",
                 min(d(t, pm) for t in sm_t for pm in pumps if pm != own.get(t)), ">=0.5"))
    rows.append(("little tubes vs rear tie / shelf beams / uprights / rails / arm / bridge",
                 min(d(t, n) for t in sm_t for n in ("tie_rear", "shelf_beam_f", "shelf_beam_r", "upright_-1", "upright_+1",
                                                       "rail_Y-1", "rail_Y+1", "dispense_bridge")), ">=0.5"))   # arm excluded: the tubes end on its ear
    rows.append(("little tubes vs each other", min(d(a, b) for a, b in itertools.combinations(sm_t, 2)), ">=0"))
    rows.append(("body vs HX711 hoods", min(d(body, n) for n in others if n.startswith("hx711_hood")), ">=5"))
    # lid sweep 0..90 deg: lid + lid-mounted boards vs everything that is not the box
    movers = [("ebox_lid", "ebox_lid", lid())] + lid_vis()
    static = [n for n in others if P[n].val().BoundingBox().zmin < 140] + ["ebox_body", "psu_cover"] + \
             [n for k, n, s in vis_parts()]
    sweep = []
    for ang in range(0, 91, 5):
        mv = [rot_lid(s, ang) for _, _, s in movers]
        best = (1e9, "")
        for m in mv:
            mb = m.val()
            for n in static:
                if n in ("ebox_body", "psu_cover"):
                    continue
                dd = mb.distance(P[n].val()) if n in P else 1e9
                if dd < best[0]:
                    best = (dd, n)
        if ang > 0:
            gb = min(m.val().distance(P["ebox_body"].val()) for m in mv)
            best = best if best[0] < gb else (gb, "ebox_body")
        zmin = min(m.val().BoundingBox().zmin for m in mv)
        sweep.append((ang, best[0], best[1], zmin))
    print("\nlid sweep (deg, nearest gap mm, to what, lowest z):")
    for a, g, n, z in sweep:
        print("  %3d  %6.2f  %-22s  zmin %.1f" % (a, g, n, z))
    lid_moving = [s for s in sweep if s[0] > 0]
    worst = min(lid_moving, key=lambda t: t[1])
    rows.append(("lid sweep 5-90 deg: tightest gap (incl. the box itself at the hinge)", worst[1], ">=0.5 (%s @ %d deg)" % (worst[2], worst[0])))
    rows.append(("lid fully open (90 deg): lowest point above the table", sweep[-1][3], ">=0"))
    print("\nclearances (mm):")
    for nm, v, t in rows:
        print("  %-66s %7.2f   target %s" % (nm, v, t))
    print("nearest frame/machine parts to the body:", [(n, round(g, 1)) for g, n in near])
    # print orientation, STEP, estimates
    printed = [("ebox_body", fixed_box(), "y-", 1, "back plate on the bed, open front up; knuckle holes print horizontal (3.4 / 2.9)"),
               ("ebox_lid", lid(), "y", 1, "outer face on the bed, standoffs / pegs / knuckles up"),
               ("ebox_psu_cover", psu_cover(), "y", 1, "flat, vents through"),
               ("ebox_latch", latch_lever(0.0), "y", 2, "flat, tab up")]
    est = []
    print("\nprint (PETG, 3 walls, 15% gyroid, 0.2 layer):")
    for fname, s, flip, qty, note in printed:
        sp = md.to_print(s, flip)
        fl, st, bb = M.overhang(sp)
        cq.exporters.export(sp, str(STEP / (fname + ".step")))
        vol, g, h = md.estimate(sp)
        est.append((fname, qty, round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1), round(fl, 1), round(st, 1), round(vol, 1), round(g), round(h, 1), note))
        print("  %-15s x%d %6.1f x %6.1f x %5.1f  flat %6.1f  steep %6.1f  %6.1f cm3  %4.0f g  %4.1f h  (%s)"
              % (fname, qty, bb.xlen, bb.ylen, bb.zlen, fl, st, vol, g, h, note))
    with open(HERE / "ebox_print_estimates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "x", "y", "z", "flat_roof_mm2", "steep_mm2", "solid_cm3", "g_each", "h_each", "orientation"])
        w.writerows(est)
    print("  TOTAL: %.0f g, %.1f h" % (sum(r[1] * r[8] for r in est), sum(r[1] * r[9] for r in est)))
    renders(base)
    wiring_diagram(REN / "ebox_wiring_diagram.png")
    print("done")


# --------------------------------------------------------------------------- renders
def renders(base):
    keep_frame = ("rail_Y", "tie_", "upright_", "shelf_beam", "leg_", "cross_stick", "dispense_bridge", "dispense_arm")
    frame = [t for t in base if t[1].startswith(keep_frame)]
    turn = [t for t in base if t[1].startswith(("lower_disc", "upper_disc", "cup_", "pump_", "puck_", "pad_", "plug_", "cell_", "hx711_"))
            and t[0] != "screw"]
    closed = assemble(0.0)
    opened = assemble(90.0)
    # 1 mounted on the frame (closed)
    fig, ax, note = md._fig3d(frame + turn + closed, ((-230, 230), (-160, 400), (0, 330)), (20, -55),
                              "t174 electronics box rev3  ·  mounted on the back frame, under the pumps (closed)",
                              "Bolted to the FRONT faces of the rear tie (z 90 slot) and the front pump-shelf beam (z 160 slot): 4 × M5×12 button + T-nuts. "
                              "276 wide × 217.5 tall × 120 deep (128 over the latch buttons).\n"
                              "Behind the uprights there is only ~94 mm under the pump wall, too low for the 115 mm PSU on edge, so the box sits in front of the back frame, behind the turntable.",
                              tol=0.9, size=(13, 10))
    note((0, 150, 60), "book lid (hinge at the bottom)", (-200, -60), "right")
    note((144, 240, 194), "AC inlet + switch + fuse (side)", (120, 60))
    note((0, 208, 190), "PSU cover (vents)", (-60, 110), "right")
    fig.savefig(REN / "ebox_on_frame.png", dpi=140, facecolor=CREAM); plt.close(fig)
    # 2 iso closed, box only
    fig, ax, note = md._fig3d(closed, ((-170, 170), (130, 290), (0, 230)), (22, -50),
                              "t174 electronics box rev3  ·  closed",
                              "Fixed body (PSU on edge in the top, AC inlet / switch / fuse in the +x side), 96 mm book lid on the bottom with 2 turn-button latches. "
                              "Pi USB-A windows in the +x side, Octopus window in the −x side.", tol=0.5, size=(13, 9.5))
    note((80, 146, 100), "turn-button latch (M3 pivot)", (110, 70))
    note((144, 168, 58), "Pi USB-A windows (reach with the lid shut)", (110, -60))
    note((144, 240, 194), "IEC C14 inlet + rocker + fuse", (100, 40))
    note((100, 155, 7), "hinge: 2 × M3×30 axle screws", (-120, -80), "right")
    fig.savefig(REN / "ebox_iso_closed.png", dpi=140, facecolor=CREAM); plt.close(fig)
    # 3 iso open
    vis_open = [t for t in opened if t[1] != "psu_cover"]
    fig, ax, note = md._fig3d(vis_open, ((-170, 170), (40, 290), (0, 230)), (30, -58),
                              "t174 electronics box rev3  ·  lid down (90°), PSU cover off",
                              "Lid drops flat under the turntable rim (sweep clears the cells, disc and sticks). Everything faces you:\nOctopus on the floor (USB-C / SD edge at the front), "
                              "MOSFETs, bucks, fuses, terminals and HX711 junction in the fixed half; Pi, PCA9685 and USC02A Micro Maestro on the lid.", tol=0.5, size=(13, 10))
    note((-60, 213, 47), "BTT Octopus V1.1 (USB-C / SD toward you)", (-150, 80), "right")
    note((55, 255, 68), "2 × MOSFET boards", (120, 90))
    note((69, 229, 28), "HOMELYLIFE EA120-12V\n24→12 V 10 A (in a rail cradle)", (140, 40))
    note((126, 230, 27), "24→5 V 5 A buck", (150, 0))
    note((85, 181, 18), "24 V / 12 V / GND bus", (150, -40))
    note((-100, 247, 74), "HX711 junction (6 × 4-pin)", (-140, 60), "right")
    note((-26, 244, 74), "4-way blade fuses", (-60, 120), "right")
    note((86, 110, 22), "Pi 4/5", (120, -90))
    note((-95, 100, 12), "PCA9685 16-ch PWM (I²C)", (-150, -60), "right")
    note((-45, 90, 12), "USC02A Micro Maestro", (-70, -110), "right")
    note((-5, 85, 12), "spare grid (M3)", (30, -110))
    note((108, 255, 128), "24→6 V servo regulator", (130, 120))
    note((0, 238, 158), "PSU on edge", (-30, 140), "right")
    fig.savefig(REN / "ebox_iso_open.png", dpi=140, facecolor=CREAM); plt.close(fig)
    # 4 front view (open), ports
    fig, ax, note = md._fig3d(vis_open, ((-165, 165), (40, 290), (0, 225)), (12, -90),
                              "t174 electronics box rev3  ·  front, lid down: where the ports are",
                              "Octopus: USB-C, USB-A and microSD edge at the front of the floor (assumed; −x side window if yours are on the short edge).\n"
                              "Pi: USB-A at the +x end of the lid (also through the +x side windows when shut), microSD at its −x end (20 mm free).\n"
                              "PCA9685 and USC02A Micro Maestro on the lid's left half: servo headers, V+ terminal and the Maestro mini-USB all face you with the lid down.",
                              tol=0.5, size=(13, 9.5))
    note((-120, 165, 22), "Octopus USB-C / USB-A / SD", (-60, -80), "right")
    note((137, 95, 12), "Pi USB-A ×4", (60, -70))
    note((44, 115, 8), "Pi microSD", (-20, -100), "right")
    note((-95, 92, 10), "PCA9685: servo headers + V+ terminal", (-60, 70), "right")
    note((-45, 64, 10), "Maestro mini-USB", (-20, 90), "right")
    note((144, 240, 194), "AC in / switch / fuse", (40, 40))
    fig.savefig(REN / "ebox_front_ports.png", dpi=140, facecolor=CREAM); plt.close(fig)


# --------------------------------------------------------------------------- wiring diagram
def wiring_diagram(path):
    fig, ax = plt.subplots(figsize=(20, 11.2), facecolor=CREAM)
    ax.set_facecolor(CREAM); ax.set_xlim(0, 200); ax.set_ylim(-3, 110); ax.axis("off")
    def blk(x, y, w, h, title, sub="", fc="#FFFFFF", ec=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=9.5, weight="bold", color=INK)
        if sub:
            ax.text(x + w / 2, y + h - 5.6, sub, ha="center", va="top", fontsize=7.3, color=INK, linespacing=1.25)
    def wire(pts, c, lw=2.0, ls="-", label=None, lx=None, ly=None):
        xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="round", zorder=1)
        if label:
            ax.text(lx if lx is not None else xs[0], ly if ly is not None else ys[0] + 0.8, label, fontsize=6.8, color=c, weight="bold")
    RED, ORG, MAG, BLK, BRN, BLU, GRN, PUR, TEAL = "#C62828", "#EF6C00", "#AD1457", "#222222", "#6D4C41", "#1565C0", "#2E7D32", "#6A1B9A", "#00838F"
    ax.text(2, 107, "t174 electronics box rev3  ·  wiring diagram (internals)", fontsize=15, color=INK, weight="bold", va="top")
    ax.text(2, 103.2, "Suggested part TYPES only, nothing bought. Fuse values assume ≤ 1.5 A per big pump and 0.4 A per small pump; check your pump labels. "
                      "GPIO numbers are BCM.", fontsize=8.6, color=INK, va="top")
    # AC
    blk(2, 78, 22, 16, "AC INLET (box +x side)", "IEC C14 + rocker switch\n+ fuse T6.3 A (3-in-1 module)", fc="#FDF1E6")
    blk(32, 74, 30, 22, "PSU 24 V 20 A 480 W", "BOSYTRO SJK-24V-480W\nset selector to 115 V\nL  N  FG   |   +V  −V", fc="#ECEFF1")
    wire([(24, 90), (32, 90)], BRN, label="L (brown/black)", lx=24.3, ly=91)
    wire([(24, 86), (32, 86)], BLU, label="N (blue/white)", lx=24.3, ly=87)
    wire([(24, 82), (32, 82)], GRN, label="PE (green)", lx=24.3, ly=83)
    blk(2, 60, 22, 12, "FRAME EARTH", "ring lug under a box\nM5 / T-nut (rear tie)", fc="#E8F5E9")
    wire([(13, 78), (13, 72)], GRN, lw=2.2)
    wire([(28, 82), (28, 76), (35, 76)], GRN, lw=1.6, label="PE → PSU FG", lx=25, ly=74.5)
    # fuse block
    blk(70, 72, 26, 26, "4-WAY BLADE FUSE BLOCK", "24 V in, neg. bus\nF1 10 A  Octopus\nF2 7.5 A  EA120 in\nF3 3 A   5 V buck\nF4 3 A   6 V servo reg.", fc="#FFF8E1")
    wire([(62, 88), (70, 88)], RED, lw=3, label="+24 V (14 AWG)", lx=62.3, ly=89)
    wire([(62, 80), (70, 80)], BLK, lw=3, label="−V / GND (14 AWG)", lx=62.3, ly=81)
    # Octopus
    blk(104, 80, 30, 18, "BTT OCTOPUS V1.1", "POWER + MOTOR POWER in (24 V)\nMOTOR0 → turntable NEMA17\nUSB-C ← Pi USB-A", fc="#E3F2FD")
    wire([(96, 92), (104, 92)], RED, lw=2.4, label="F1 +24 V", lx=96.4, ly=93)
    wire([(96, 84), (104, 84)], BLK, lw=2.4, label="GND", lx=96.4, ly=85)
    blk(142, 82, 26, 14, "TURNTABLE MOTOR", "17HS4401 on MOTOR0\n(4 wires, out the −x\nside grommet)", fc="#FFFFFF")
    wire([(134, 89), (142, 89)], TEAL, lw=2.2, label="A+ A− B+ B−", lx=134.3, ly=90)
    # 24 -> 12 V pump converter (HOMELYLIFE EA120-12V) and 5 V buck
    blk(70, 48, 26, 16, "HOMELYLIFE EA120-12V", "24 V (18-32 V) in → 12 V 10 A / 120 W\n46 × 32 × 18 mm, screw terminals\nheld by its body: rail cradle + zip tie\n8 pumps ≈ 7.6 A all on (hold ≈ 7.5 A)", fc="#FFF3E0")
    blk(70, 28, 26, 14, "BUCK 24 → 5 V, 5 A", "USB-C or screw out\n(Pi 5 needs 5 A)", fc="#FCE4EC")
    wire([(79, 72), (79, 64)], RED, lw=2.4, label="F2", lx=79.6, ly=67)
    wire([(87, 72), (87, 42)], RED, lw=1.8, label="F3", lx=87.6, ly=66)
    # 12 V bus to MOSFETs to pumps
    blk(104, 52, 30, 14, "MOSFET BOARD 1  (Jim's)", "VIN 12 V · IN1-4 ← Pi GPIO\nopto GND ← Pi GND\nOUT1-4 → big pumps 1-4", fc="#FFEBEE")
    blk(104, 34, 30, 14, "MOSFET BOARD 2  (Jim's)", "VIN 12 V · IN1-4 ← Pi GPIO\nopto GND ← Pi GND\nOUT1-4 → small pumps 5-8", fc="#FFEBEE")
    wire([(96, 58), (104, 58)], ORG, lw=2.6, label="+12 V", lx=96.4, ly=59.2)
    ax.add_patch(plt.Rectangle((98.4, 57.2), 3.2, 1.6, fc="#FFE082", ec=INK, lw=1.0, zorder=3))
    ax.text(96.4, 55.4, "10 A inline\nblade fuse", fontsize=6.4, color=ORG, weight="bold", va="top")
    wire([(100, 58), (100, 40), (104, 40)], ORG, lw=2.6)
    blk(142, 52, 26, 14, "4 BIG PUMPS (12 V)", "INTLLAB 170-460 mL/min\n6 × 10 tubing", fc="#FFFFFF")
    blk(142, 34, 26, 14, "4 SMALL PUMPS (12 V)", "INTLLAB 3 × 5 tubing\n0.4 A each", fc="#FFFFFF")
    wire([(134, 59), (142, 59)], ORG, lw=2.2, label="4 × (+/−)", lx=134.3, ly=60)
    wire([(134, 41), (142, 41)], ORG, lw=2.2, label="4 × (+/−)", lx=134.3, ly=42)
    ax.text(143, 31, "pump wires leave through the back-plate slot (z 12-24)\nand run up the upright to the pump wall", fontsize=6.8, color=INK, va="top")
    # Pi
    blk(30, 22, 32, 24, "RASPBERRY PI 4 / 5  (on the lid)", "5 V in (USB-C or pins 2/4)\nI²C GPIO2/3 → PCA9685 (0x40)\nUSB-A #1 → Octopus USB-C\nUSB-A #2 → Maestro mini-USB", fc="#E8F5E9")
    # t175 servo side: 6 V regulator, PCA9685, USC02A Micro Maestro
    blk(172, 72, 26, 22, "SERVO REG. 24 → 6 V", "e.g. Pololu D36V50F6\n(6 V 5.5 A) or a 24→6 V\n10 A buck if servos are big\n(PSU-end gap, fixed half)", fc="#E0F2F1")
    wire([(96, 76), (172, 76)], RED, lw=1.8, label="F4 +24 V / GND", lx=140, ly=76.8)
    blk(172, 42, 26, 24, "PCA9685 16-CH PWM", "Adafruit 815 layout (lid)\nVCC 3.3 V · GND · SDA · SCL\nV+ terminal ← 6 V servo\nCH0-15 → servos (3-pin)\nOE → GND (default)", fc="#E0F2F1")
    blk(172, 10, 26, 26, "USC02A MICRO MAESTRO", "Pololu 6-ch USB servo (lid)\nmini-USB ← Pi USB-A #2\nservo pwr pins ← 6 V\n(VSRV=VIN jumper: logic\nruns on 6 V, 5-16 V ok)\nCH0-5 → servos (3-pin)", fc="#E0F2F1")
    wire([(190, 72), (190, 66)], "#00695C", lw=2.4, label="+6 V / GND (18 AWG)", lx=190.6, ly=68.5)
    wire([(194, 72), (194, 70), (199, 70), (199, 36), (194, 36)], "#00695C", lw=2.0)
    wire([(46, 22), (46, -1), (170, -1), (170, 54), (172, 54)], "#5D4037", lw=1.6, label="I²C SDA GPIO2 · SCL GPIO3 · 3.3 V · GND", lx=110, ly=-2.7)
    wire([(54, 22), (54, 0.8), (168, 0.8), (168, 22), (172, 22)], TEAL, lw=1.6, ls="--")
    ax.text(110, 1.6, "USB-A → mini-USB (Maestro, serial over USB)", fontsize=6.8, color=TEAL, weight="bold")
    wire([(70, 34), (62, 34)], MAG, lw=2.4, label="+5 V / GND", lx=62.4, ly=35)
    wire([(62, 26), (66, 26), (66, 12), (104, 12)], PUR, lw=1.6)
    wire([(46, 46), (46, 70), (100, 70), (100, 99), (119, 99), (119, 98)], TEAL, lw=1.6, ls="--")
    ax.text(48, 70.8, "USB-A → USB-C (Pi talks to Marlin, 250000 baud)", fontsize=6.8, color=TEAL, weight="bold")
    # GPIO table
    blk(2, 2, 26, 50, "PI GPIO MAP (BCM)", "", fc="#FFFFFF")
    lines = ["MOSFET 1  IN1..IN4", "  GPIO 17, 27, 22, 23", "MOSFET 2  IN1..IN4", "  GPIO 24, 25, 5, 6", "MOSFET GND → Pi GND",
             "", "HX711 ×6 (rail hoods)", "  VCC → 3.3 V (pin 1/17)", "  GND → GND", "  SCK → GPIO 21 (shared)",
             "  DT  N  → GPIO 12", "  DT  S  → GPIO 13", "  DT  A  → GPIO 16", "  DT  B  → GPIO 19", "  DT  C  → GPIO 20", "  DT  D  → GPIO 26",
             "", "PCA9685: SDA GPIO2 (pin 3)", "  SCL GPIO3 (pin 5)", "  VCC 3.3 V, GND", "(free: 4, 7-11, 14, 15, 18)"]
    for i, t in enumerate(lines):
        ax.text(4, 45.5 - i * 2.05, t, fontsize=7.4, color=INK, family="monospace")
    # HX711 junction
    blk(104, 2, 30, 26, "HX711 JUNCTION (fixed half)", "6 × 4-pin in (VCC GND DT SCK)\nfrom the 6 rail hoods\n→ one 10-wire ribbon to the Pi\n(crosses the hinge in the\nservice loop)", fc="#F3E5F5")
    blk(142, 6, 26, 18, "6 × HX711 + load cells", "on the rail hoods\ncell: red E+, black E−,\ngreen A+, white A−", fc="#FFFFFF")
    wire([(142, 15), (134, 15)], PUR, lw=2.0, label="6 × 4 wires", lx=134.4, ly=16)
    ax.text(68, 12.8, "3.3 V · GND · SCK · DT×6", fontsize=6.8, color=PUR, weight="bold")
    # GPIO to MOSFET signal lines
    wire([(62, 40), (66, 40), (66, 46), (101, 46), (101, 50), (104, 50)], BLU, lw=1.4)
    wire([(101, 46), (101, 36), (104, 36)], BLU, lw=1.4)
    ax.text(67, 46.8, "8 GPIO + GND (signal, 24 AWG)", fontsize=6.8, color=BLU, weight="bold")
    # legend
    leg = [(BRN, "AC line"), (BLU, "AC neutral / signals"), (GRN, "earth"), (RED, "+24 V"), (ORG, "+12 V"), (MAG, "+5 V"),
           (BLK, "GND / −V"), (PUR, "HX711 lines"), (TEAL, "USB / motor"), ("#00695C", "+6 V servo"), ("#5D4037", "I²C")]
    for i, (c, t) in enumerate(leg):
        ax.plot([32 + i * 14, 35 + i * 14], [100, 100], color=c, lw=3)
        ax.text(36 + i * 14, 100, t, fontsize=7.2, va="center", color=INK)
    ax.text(30, 18.5, "Hinge service loop: Pi power, GPIO/I²C ribbons, the HX711 ribbon,\nthe USB cables and the 6 V servo pair cross the bottom hinge between\nthe knuckle pairs, tied to the lid and floor slots.\nAll 24 V / 12 V stays in the fixed half.",
            fontsize=7, color=INK, va="top")
    fig.savefig(path, dpi=150, facecolor=CREAM); plt.close(fig)
    print("wrote", path)


if __name__ == "__main__":
    main()
