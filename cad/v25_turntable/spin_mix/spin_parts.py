"""Spin-mix station geometry (t199).  New printed parts + the drilled upper deck + bought-part visuals."""
import math
import sys
sys.path.insert(0, "/workspace/cocktail-machine/cad/v25_turntable/detail")
sys.path.insert(0, "/workspace/cocktail-machine/cad/v25_turntable")
import cadquery as cq
import model_detail as MD
from model import box, cyl, ring, polar
import dparams_v25 as D
import spin_params as S


def poly(pts, z0, z1):
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))


def bar(p0, p1, w, z0, z1, round_ends=True):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    a = math.degrees(math.atan2(dy, dx))
    s = MD.rbox(0.0, L, w, z0, z1, p0[0], p0[1], a)
    if round_ends:
        s = s.union(cyl(w, z0, z1, *p0)).union(cyl(w, z0, z1, *p1))
    return s


def rot_about(s, c, deg):
    return s.rotate((c[0], c[1], 0), (c[0], c[1], 1), deg) if deg else s


def rot_pt(p, c, deg):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def rsquare(side, r, z0, z1, x, y, yaw):
    s = cq.Workplane("XY").rect(side, side).extrude(z1 - z0).edges("|Z").fillet(r)
    return s.rotate((0, 0, 0), (0, 0, 1), yaw).translate((x, y, z0))


# ------------------------------------------------------------------ arm frame points (engaged)
ARM_YAW = math.degrees(math.atan2(S.W_E[1] - S.P[1], S.W_E[0] - S.P[0]))      # pivot -> wheel (240 deg)
T_PIN = S.add(S.P, S.vec(S.TAB_ANG), S.TAB_L)
W_SIDE = S.vec(S.TAB_ANG + 90.0)            # sideways from the tab, the spring pull direction (CCW = engage)
HOOK = S.add(T_PIN, W_SIDE, S.HOOK_OFF)
ANCHOR = S.add(HOOK, W_SIDE, S.SPRING_LEN)


# ------------------------------------------------------------------ 1. upper deck: 12 roller holes only
def roller_holes_xy():
    out = []
    for a in D.HOLE_ANGLES:
        for side in (-1, 1):
            out.append((a, side, S.roller_xy(a, side)))
    return out


def upper_disc_spin():
    d = MD.upper_disc()
    for _, _, (x, y) in roller_holes_xy():
        d = d.cut(cyl(S.DRILL_D, D.Z_UD0 - 1, D.Z_UD1 + 1, x, y))
    return d


# ------------------------------------------------------------------ owned idler (visual) + screw/washers
def idler(x, y):
    z0 = S.Z_ROLL0
    f = S.IDLER_FL_T
    s = cyl(S.IDLER_FL_D, z0, z0 + f, x, y).union(cyl(S.IDLER_BELT_D, z0, z0 + S.IDLER_W, x, y)) \
        .union(cyl(S.IDLER_FL_D, z0 + S.IDLER_W - f, z0 + S.IDLER_W, x, y))
    return s.cut(cyl(5.0, z0 - 1, z0 + S.IDLER_W + 1, x, y))


def roller_screw(x, y):
    """M5x16 button head + 2 washers: head on top, washer, idler, washer, 4 mm deck, ~1.5 mm tip below."""
    zt = S.Z_ROLL1 + S.WASHER_T
    return cyl(5.0, D.Z_UD0 - 1.5, zt, x, y).union(cyl(9.5, zt, zt + 2.75, x, y)) \
        .union(cyl(10.0, S.Z_ROLL1, zt, x, y)).union(cyl(10.0, D.Z_UD1, S.Z_ROLL0, x, y))


# ------------------------------------------------------------------ 2. drill jig (print once, use 6 times)
def drill_jig(a_station=None):
    a = S.A_ST if a_station is None else a_station
    cx, cy = polar(D.R_ST, a)
    z0, z1 = D.Z_UD1, D.Z_UD1 + 5.0
    # wedge between the two neighbouring 6 mm ribs (faces offset 0.3), outside the Ø134 ring, inside r 62 of the pocket
    big = cyl(2 * 61.0, z0, z1, cx, cy)
    big = big.cut(cyl(2 * (67.0 + 0.4), z0 - 1, z1 + 1))
    big = big.intersect(cyl(2 * 141.0, z0, z1))
    for ra, sgn in ((a - 30.0, 1), (a + 30.0, -1)):
        # keep the side of the rib line that holds the station, 3.3 mm off the rib centre line
        n = S.vec(ra + sgn * 90.0)
        far = 400.0
        tdir = S.vec(ra)
        p0 = (n[0] * 3.3 - tdir[0] * far, n[1] * 3.3 - tdir[1] * far)
        p1 = (n[0] * 3.3 + tdir[0] * far, n[1] * 3.3 + tdir[1] * far)
        p2 = (p1[0] + n[0] * far, p1[1] + n[1] * far)
        p3 = (p0[0] + n[0] * far, p0[1] + n[1] * far)
        big = big.intersect(poly([p0, p1, p2, p3], z0 - 1, z1 + 1))
    plate = big
    # window so Jim can see the pocket edge (leave a 9 mm band near the holes)
    plate = plate.cut(cyl(2 * 41.0, z0 - 1, z1 + 1, cx, cy))
    # plug that drops into the pocket (Ø90.7 vs Ø91.2), 3.5 mm into the 4 mm deck, only under the plate band
    plug = cyl(D.HOLE_D - 0.5, D.Z_UD1 - 3.5, z0 + 0.01, cx, cy).cut(cyl(D.HOLE_D - 0.5 - 8.0, z0 - 5, z0 + 1, cx, cy))
    plug = plug.intersect(big.translate((0, 0, -3.5)).union(big))
    j = plate.union(plug)
    for side in (-1, 1):
        x, y = S.roller_xy(a, side)
        j = j.cut(cyl(5.0, z0 - 5, z1 + 1, x, y))
    return j


# ------------------------------------------------------------------ 3. drive wheel (printed) + O-rings (visual)
def drive_wheel(x=0.0, y=0.0, z0=None):
    z0 = S.Z_WHEEL0 if z0 is None else z0
    zc1 = z0 + S.COLLAR_H
    zt = zc1 + S.WHEEL_H
    w = cyl(S.COLLAR_D, z0, zc1 + 0.01).union(cyl(S.WHEEL_FL_D, zc1, zt))
    # two grooves: 45 deg flank on the collar side (it becomes the roof when the wheel prints top-down), flat flank on the far side
    for zc in (zc1 + 4.65, zc1 + 10.7):
        prof = (cq.Workplane("XZ").polyline([
            (S.GROOVE_ROOT_D / 2, zc - 1.4), (S.GROOVE_ROOT_D / 2, zc + 1.4),
            (S.WHEEL_FL_D / 2 + 1, zc + 1.4),
            (S.WHEEL_FL_D / 2 + 1, zc - 1.4 - (S.WHEEL_FL_D / 2 + 1 - S.GROOVE_ROOT_D / 2))]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))
        w = w.cut(prof)
    # D bore
    bore = cyl(S.SHAFT_D, z0 - 1, zt + 1).cut(box(S.SHAFT_FLAT - S.SHAFT_D / 2, 5, -5, 5, z0 - 2, zt + 2))
    w = w.cut(bore)
    # M3 set screw onto the flat, round horizontal hole (2.9 self-tap) in the collar
    w = w.cut(cq.Workplane("YZ").center(0, z0 + S.COLLAR_H / 2).circle(1.45).extrude(S.COLLAR_D))
    return w.translate((x, y, 0))


def orings(x, y):
    zc1 = S.Z_WHEEL0 + S.COLLAR_H
    o = None
    for zc in (zc1 + 4.65, zc1 + 10.7):
        t = cq.Workplane("XY").add(cq.Solid.makeTorus(S.GROOVE_ROOT_D / 2 + 1.72, 1.72,
                                                      pnt=cq.Vector(x, y, zc), dir=cq.Vector(0, 0, 1)))
        o = t if o is None else o.union(t)
    return o


def pancake(x, y, yaw):
    zf = S.Z_MOTOR_FACE
    b = rsquare(S.PAN_SIDE, 3.0, zf - S.PAN_H, zf - 0.01, x, y, yaw)
    b = b.union(cyl(S.PAN_PILOT_D, zf - 0.02, zf + S.PAN_PILOT_H, x, y))
    b = b.union(cyl(5.0, zf, zf + S.PAN_SHAFT_L, x, y))
    return b


def motor_holes_xy(x, y, yaw):
    h = S.PAN_HOLES / 2
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * h, sy * h
            a = math.radians(yaw)
            out.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)))
    return out


# ------------------------------------------------------------------ 4. swing arm (printed), engaged pose
def spin_arm():
    z0, z1 = S.Z_ARM0, S.Z_ARM1
    W = S.W_E
    a = rsquare(S.PAN_SIDE, 4.0, z0, z1, W[0], W[1], ARM_YAW)
    a = a.union(bar(S.P, W, 18.0, z0, z1))
    a = a.union(bar(S.P, T_PIN, 15.0, z0, z1))
    a = a.union(bar(T_PIN, HOOK, 10.0, z0, z1))
    a = a.union(cyl(18.0, z0, z1, *S.P))
    a = a.union(cyl(S.PIN_D, z1 - 0.01, S.PIN_Z1, *T_PIN))          # horn pushes this pin (prints up)
    a = a.cut(cyl(S.SLEEVE_D + 0.4, z0 - 1, z1 + 1, *S.P))            # turns on the base's Ø9 pivot sleeve
    a = a.cut(cyl(S.PAN_PILOT_D + 0.4, z0 - 1, z1 + 1, *W))           # motor pilot + shaft
    for hx, hy in motor_holes_xy(W[0], W[1], ARM_YAW):
        a = a.cut(cyl(3.4, z0 - 1, z1 + 1, hx, hy))
    a = a.cut(cyl(3.6, z0 - 1, z1 + 1, *HOOK))                        # spring hook hole
    return a


def arm_hardware_vis():
    """pivot screw head + washers, motor screw heads (engaged pose)."""
    zs = S.Z_ARM1 + S.SLEEVE_PROUD
    v = cyl(10.0, zs, zs + 1.0, *S.P).union(cyl(8.5, zs + 1.0, zs + 6.0, *S.P))
    for hx, hy in motor_holes_xy(S.W_E[0], S.W_E[1], ARM_YAW):
        v = v.union(cyl(5.7, S.Z_ARM1, S.Z_ARM1 + 1.65, hx, hy))
    return v


# ------------------------------------------------------------------ servo (MG996R class, visual) + horn
def servo_local():
    """shaft at (0,0); body runs along +y; z from 0 (body bottom)."""
    L0 = -S.SV_SHAFT_FROM_END
    b = box(-S.SV_W / 2, S.SV_W / 2, L0, L0 + S.SV_L, 0, S.SV_H)
    fl0 = L0 + S.SV_L / 2 - S.SV_FL_L / 2
    b = b.union(box(-S.SV_W / 2, S.SV_W / 2, fl0, fl0 + S.SV_FL_L, S.SV_FL_Z, S.SV_FL_Z + S.SV_FL_T))
    b = b.union(cyl(13.0, S.SV_H - 0.01, S.SV_H + 3.0)).union(cyl(6.0, S.SV_H + 3.0, 41.0))
    return b


def servo_hole_local():
    yc = -S.SV_SHAFT_FROM_END + S.SV_L / 2
    return [(sx * S.SV_HOLE_SP_W / 2, yc + sy * S.SV_HOLE_SP_L / 2) for sx in (-1, 1) for sy in (-1, 1)]


def place_servo(s):
    return s.rotate((0, 0, 0), (0, 0, 1), S.SERVO_YAW - 90.0).translate((S.H[0], S.H[1], S.Z_SV0))


def local_to_xy(p):
    a = math.radians(S.SERVO_YAW - 90.0)
    return (S.H[0] + p[0] * math.cos(a) - p[1] * math.sin(a), S.H[1] + p[0] * math.sin(a) + p[1] * math.cos(a))


def horn(angle_deg):
    """single-arm horn, 31 mm long, 7 -> 5 wide, z Z_HORN0..1; angle = direction of the arm from the shaft."""
    hub = cyl(10.0, S.Z_HORN0, S.Z_HORN1, *S.H)
    arm = MD.rbox(0.0, 31.0, 6.0, S.Z_HORN0, S.Z_HORN1, S.H[0], S.H[1], angle_deg)
    return hub.union(arm).union(cyl(5.0, S.Z_HORN0, S.Z_HORN1, *S.add(S.H, S.vec(angle_deg), 31.0)))


def horn_angle_for(pin_xy, gap, push_dir):
    """horn centre line passes (PIN_D/2 + 3 + gap) from the pin centre, on the side opposite to push_dir."""
    dx, dy = pin_xy[0] - S.H[0], pin_xy[1] - S.H[1]
    d = math.hypot(dx, dy)
    beta = math.atan2(dy, dx)
    off = math.asin((S.PIN_D / 2 + 3.0 + gap) / d)
    best = None
    for sgn in (-1, 1):
        psi = beta - sgn * off
        nl = (-math.sin(psi), math.cos(psi))          # left normal of the horn line
        side = sgn                                     # pin is on the left if sgn>0
        if (push_dir[0] * nl[0] + push_dir[1] * nl[1]) * side > 0:
            best = math.degrees(psi)
    return best


def spring_vis(hook_xy, anchor_xy):
    return bar(hook_xy, anchor_xy, 6.5, S.Z_SPRING - 3.25, S.Z_SPRING + 3.25, round_ends=False)


# ------------------------------------------------------------------ 5. base (printed): foot on the -x rail top
def spin_base():
    z0, z1 = S.Z_FOOT0, S.Z_FOOT1
    xr0, xr1 = -D.Y_RAIL_X[1], -D.Y_RAIL_X[0]          # -170, -150
    sv_pts = [local_to_xy(p) for p in ((-S.SV_W / 2 - 3, -S.SV_SHAFT_FROM_END - 9.5),
                                         (S.SV_W / 2 + 3, -S.SV_SHAFT_FROM_END - 9.5),
                                         (S.SV_W / 2 + 3, -S.SV_SHAFT_FROM_END + S.SV_L + 9.5),
                                         (-S.SV_W / 2 - 3, -S.SV_SHAFT_FROM_END + S.SV_L + 9.5))]
    y_lo = S.M5_TNUT_Y[0] - 8.0
    y_hi = S.M5_TNUT_Y[1] + 8.0
    f = box(xr0, xr1, y_lo, y_hi, z0, z1)
    f = f.union(poly(sv_pts, z0, z1))
    f = f.union(bar((xr1 - 4.0, S.P[1]), S.P, 26.0, z0, z1))          # tongue in to the pivot column
    f = f.union(bar((xr0 + 4.0, ANCHOR[1] + 2.0), ANCHOR, 16.0, z0, z1))  # tongue out to the spring post
    # pivot column + web
    f = f.union(cyl(16.0, z1 - 0.01, S.Z_COL1, *S.P))
    f = f.union(cyl(S.SLEEVE_D, S.Z_COL1 - 0.01, S.Z_ARM1 + S.SLEEVE_PROUD, *S.P))   # pivot sleeve
    f = f.union(cyl(24.0, z1 - 0.01, z1 + 4.0, *S.P))                # foot boss ring around the column
    # spring anchor post with a 45 deg-flanked neck for the hook at Z_SPRING
    post = cyl(10.0, z1 - 0.01, S.Z_SPRING + 4.0, *ANCHOR)
    f = f.union(post).union(cyl(16.0, z1 - 0.01, z1 + 4.0, *ANCHOR))
    neck = (cq.Workplane("XZ").polyline([(3.0, S.Z_SPRING - 1.5), (3.0, S.Z_SPRING + 1.5), (6.0, S.Z_SPRING + 4.5),
                                         (6.0, S.Z_SPRING - 4.5)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
            .translate((ANCHOR[0], ANCHOR[1], 0)))
    f = f.cut(neck)
    # servo towers under both flange ends, with M4 self-tap holes
    L0 = -S.SV_SHAFT_FROM_END
    fl0 = L0 + S.SV_L / 2 - S.SV_FL_L / 2
    z_fl = S.Z_SV0 + S.SV_FL_Z
    for ya, yb in ((fl0 - 0.0, L0 - 0.4), (L0 + S.SV_L + 0.4, fl0 + S.SV_FL_L)):
        pts = [local_to_xy(p) for p in ((-S.SV_W / 2 - 1, ya), (S.SV_W / 2 + 1, ya), (S.SV_W / 2 + 1, yb), (-S.SV_W / 2 - 1, yb))]
        f = f.union(poly(pts, z1 - 0.01, z_fl))
    for hp in servo_hole_local():
        hx, hy = local_to_xy(hp)
        f = f.cut(cyl(3.9, z_fl - 14.0, z_fl + 1, hx, hy))
    # servo body pocket (1 mm floor) so the flange sits below the arm plate
    pk = [local_to_xy(p) for p in ((-S.SV_W / 2 - 0.4, L0 - 0.4), (S.SV_W / 2 + 0.4, L0 - 0.4),
                                    (S.SV_W / 2 + 0.4, L0 + S.SV_L + 0.4), (-S.SV_W / 2 - 0.4, L0 + S.SV_L + 0.4))]
    f = f.cut(poly(pk, S.Z_SV0, z1 + 30))
    # M5 pivot tap
    f = f.cut(cyl(4.9, S.Z_COL1 - 20.0, S.Z_ARM1 + 2, *S.P))
    # 2 x M5 button into rail-top T-nuts, 3 mm counterbores
    for y in S.M5_TNUT_Y:
        f = f.cut(cyl(5.5, z0 - 1, z1 + 1, S.RAIL_XC, y)).cut(cyl(10.4, z1 - 3.0, z1 + 40, S.RAIL_XC, y))
    # cable slot for the servo lead (back end of the pocket) is open already; done
    return f


def stepper_screws_vis():
    return None
