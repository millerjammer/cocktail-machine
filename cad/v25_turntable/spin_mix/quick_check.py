import sys, math, time
t0 = time.time()
import spin_parts as SP
import spin_params as S
import model_detail as MD
D = MD.D
from model import cyl, polar, box
print("pts P", S.P, "W", S.W_E, "pin", SP.T_PIN, "hook", SP.HOOK, "anchor", SP.ANCHOR, "H", S.H, "armyaw", SP.ARM_YAW)
arm = SP.spin_arm(); base = SP.spin_base(); wh = SP.drive_wheel(*S.W_E); mot = SP.pancake(*S.W_E, SP.ARM_YAW)
sv = SP.place_servo(SP.servo_local())
jig = SP.drill_jig()
for n, s in (("arm", arm), ("base", base), ("wheel", wh), ("jig", jig)):
    print(n, "valid", s.val().isValid(), "vol", round(s.val().Volume()), "bb", [round(v,1) for v in (s.val().BoundingBox().xlen, s.val().BoundingBox().ylen, s.val().BoundingBox().zlen)])
ctx = []
for kind, name, stock, s in MD.frame_parts(): ctx.append((name, s))
for sx, yc, st in D.HX_PLACES: ctx.append(("hood_"+st, MD.hx711_hood(sx, yc)))
ctx.append(("lower_disc", MD.lower_disc()))
ctx.append(("upper_disc", SP.upper_disc_spin()))
import ebox_rev3 as EB
for ang in (0, 45, 90):
    for k, n, s in EB.assemble(ang):
        ctx.append(("ebox%d_%s" % (ang, n), s))
print("ctx built", time.time()-t0)
def ovl(a, b):
    try: return a.intersect(b).val().Volume()
    except Exception: return 0.0
pk_c = S.C_PUCK
puck = MD.puck_at(pk_c[0], pk_c[1], D.Z_LD1)
sweep = cyl(2*(D.R_ST+45.6+0.6), D.Z_LD1, 202.0).cut(cyl(2*(D.R_ST-45.6), D.Z_LD1-1, 203))
for pose in (0.0, S.PARK_DEG):
    new = [("arm", SP.rot_about(arm, S.P, pose)), ("wheel", SP.rot_about(wh.union(SP.orings(*S.W_E)), S.P, pose)),
           ("motor", SP.rot_about(mot, S.P, pose)), ("base", base), ("servo", sv),
           ("spring", SP.spring_vis(SP.rot_pt(SP.HOOK, S.P, pose), SP.ANCHOR))]
    print("== pose", pose)
    for n, s in new:
        for m, c in ctx:
            v = ovl(s, c)
            if v > 0.01: print("  HIT", n, m, round(v,2))
    for i in range(len(new)):
        for j in range(i+1, len(new)):
            v = ovl(new[i][1], new[j][1])
            if v > 0.01: print("  self", new[i][0], new[j][0], round(v,2))
    if pose == 0.0:
        for n, s in new:
            v = ovl(s, puck)
            if v > 0.01: print("  puck", n, round(v,2))
        print("  wheel-puck dist", SP.rot_about(wh.union(SP.orings(*S.W_E)), S.P, 0).val().distance(puck.val()))
    else:
        for n, s in new:
            v = ovl(s, sweep)
            print("  sweep", n, round(v,2), "dist", round(s.val().distance(sweep.val()),2))
# rollers vs deck/ribs
for a, side, (x, y) in SP.roller_holes_xy()[:2]:
    r = SP.idler(x, y)
    print("roller", round(x,2), round(y,2), "ovl deck", round(ovl(r, ctx[[n for n,_ in ctx].index("upper_disc")][1]),3),
          "gap to deck", round(r.val().distance(MD.upper_ribs(D.Z_UD1).val()),2))
print("done", time.time()-t0)
# horn
Tp = SP.rot_pt(SP.T_PIN, S.P, S.PARK_DEG)
push = (Tp[0]-SP.T_PIN[0], Tp[1]-SP.T_PIN[1])
he = SP.horn_angle_for(SP.T_PIN, 3.0, push); hp = SP.horn_angle_for(Tp, 0.0, push)
print("horn engaged", he, "parked", hp, "pin d", math.dist(SP.T_PIN, S.H), math.dist(Tp, S.H))
for ang, pose in ((he, 0.0), (hp, S.PARK_DEG)):
    hn = SP.horn(ang)
    a2 = SP.rot_about(arm, S.P, pose)
    print(" horn-arm", round(ovl(hn, a2),3), "dist", round(hn.val().distance(a2.val()),2), "horn-base", round(ovl(hn, base),2))
    for m, c in ctx:
        v = ovl(hn, c)
        if v > 0.01: print("  HIT horn", m, v)
w2 = SP.drive_wheel(*S.W_E); print("wheel vol", w2.val().Volume(), w2.val().isValid())
j = SP.drill_jig(); print("jig vol", j.val().Volume())
