// v2 TURNTABLE: 6 printed sectors on a printed hub riding a 6" lazy-susan bearing.
// v2.2: belt drive - the hub carries a printed 270-tooth GT2 ring; a 6 mm GT2 600 mm closed loop runs to
// Jim's 20T GT2 pulley on the NEMA17 (13.5:1), tensioned by sliding the motor + an owned toothless idler.  Pucks carry the glasses; their feet ride onto
// the pour-station lift pad.  A stationary gutter ring under the overhanging rim collects all drips.
// Local origin = turntable centre on the bench (z = 0 is the bench top, same as the frame).
// part = sector | sector_home | hub | cap | riser | motor_mount | idler_post | roller | puck_dish | puck_foot | pad_spacer |
//        gutter | gutter_drain | hall_mount | pour_pad | pour_base | ir_mount | all
include <params.scad>
part = "all";

lap = 5;          // lap-joint overlap (deg)
lap_h = 3.5;      // lap thickness (half of the rim thickness)
// ---------------------------------------------------------------- sector
module wedge(r0, r1, a0, a1, z0, z1) {        // annular sector solid
  rotate(a0) rotate_extrude(angle=a1-a0, $fn=180) translate([r0, z0]) square([r1-r0, z1-z0]);
}
module sector_body() {
  rotate(-30) rotate_extrude(angle=60, $fn=240)
    polygon([[tt_ri, 0], [tt_ro, 0], [tt_ro, tt_t(tt_ro)], [tt_ri, tt_t_in]]);
}
module sector(home=false) {
  // local: z = 0 is the sector underside (world tt_z); slot centre on +X at r = tt_rg
  bz = tt_t(tt_rg - boss_d/2) + boss_h;          // boss top (flat, horizontal)
  difference() {
    union() {
      sector_body();
      wedge(tt_ri + 4, tt_ro - 3, 30, 30 + lap, 0, lap_h - 0.15);       // CCW tongue (bottom half)
      translate([tt_rg, 0, 0]) cylinder(d=boss_d, h=bz);              // puck collar
    }
    wedge(tt_ri + 4 - 0.4, tt_ro - 3 + 0.4, -30 - 0.01, -30 + lap + 0.3, -1, lap_h);   // CW rebate
    translate([tt_rg, 0, -1]) cylinder(d=puck_foot_d + 1.0, h=40);   // puck foot hole
    // hub bolts: 2 x M4 countersunk at r = 84
    for (a=[-15, 15]) rotate(a) translate([84, 0, 0]) {
      translate([0,0,-1]) cylinder(d=m4_d, h=30);
      translate([0,0,tt_t(84) - 2.4]) cylinder(d1=m4_d, d2=8.6, h=2.41);
    }
    // lap screws: countersunk M3 through the CW (upper) lap ...
    for (r=[110, 165]) rotate(-30 + lap/2) translate([r, 0, 0]) {
      translate([0,0,-1]) cylinder(d=m3_d, h=30);
      translate([0,0,tt_t(r) - 1.8]) cylinder(d1=m3_d, d2=6.6, h=1.81);
    }
    // ... into M3 x 3 heat-set inserts in the CCW tongue (blind from the top, underside stays flush)
    for (r=[110, 165]) rotate(30 + lap/2) translate([r, 0, lap_h - 0.15 - 3]) cylinder(d=m3_insert_d, h=4);
    // drip groove under the rim so water can't creep back under the table
    translate([0,0,-0.01]) wedge(tt_ro - 5, tt_ro - 3.5, -31, 36, 0, 1);
    if (home) rotate(hall_ang - (-90)) translate([hall_r, 0, -0.01]) cylinder(d=6.4, h=3.2);   // 6x3 magnet, glued
  }
}
// ---------------------------------------------------------------- hub (270T GT2 ring)
hub_h = tt_z - hub_z0;
module gt2_ring2d(z=gt2_ring_t, ro=gt2_ring_ro) {   // GT2 2 mm "pulley" outline: tips at ro, 0.76 mm deep round grooves
  difference() {
    circle(r=ro, $fn=z*2);
    for (k=[0:z-1]) rotate(k*360/z) hull() {
      translate([ro - 0.16, 0]) circle(r=0.555 + gt2_extra/2, $fn=12);
      translate([ro + 0.3, 0]) square([0.6, 1.40 + gt2_extra], center=true);
    }
  }
}
module hub() {
  bz0 = belt_zc - 4 - hub_z0;          // toothed band (8 mm for the 6 mm belt), local z
  difference() {
    union() {
      difference() { cylinder(r=80, h=4, $fn=160); translate([0,0,-1]) cylinder(r=40, h=6); }      // bottom plate
      difference() { cylinder(r=80, h=bz0, $fn=160); translate([0,0,-1]) cylinder(r=72, h=bz0+2, $fn=160); }
      difference() { cylinder(r1=80, r2=86.6, h=bz0, $fn=180); translate([0,0,-1]) cylinder(r=72, h=bz0+2, $fn=160); }   // lower belt lip (printable cone)
      translate([0,0,bz0 - 0.01]) difference() { linear_extrude(8.02, convexity=6) gt2_ring2d(); translate([0,0,-1]) cylinder(r=72, h=11, $fn=160); }
      translate([0,0,bz0 + 8]) difference() { cylinder(r=hub_ro, h=hub_h - bz0 - 8, $fn=180); translate([0,0,-1]) cylinder(r=60, h=20, $fn=120); }   // upper flange / belt guide
      for (a=[0:60:359]) rotate(a + 30) translate([40, -4, 0]) cube([34, 8, hub_h - 0.01]);         // ribs
    }
    // 4 x M5 to the bearing top plate (MEASURE: ls_hole_sq_top)
    for (x=[-1,1], y=[-1,1]) translate([x*ls_hole_sq_top/2, y*ls_hole_sq_top/2, -1]) cylinder(d=m5_d, h=40);
    // 12 x M4 heat-set inserts for the sector bolts
    for (k=[0:5], a=[-15, 15]) rotate(k*60 + a) translate([84, 0, hub_h - 8]) cylinder(d=5.6, h=9);
  }
}
module cap() {   // centre cover, sits on the hub flange inside the sectors, top flush & sloped
  difference() {
    union() { cylinder(r1=tt_ri - 0.4, r2=tt_ri - 0.4, h=tt_t_in - 0.6, $fn=160);
      translate([0,0,tt_t_in - 0.6]) cylinder(r1=tt_ri - 0.4, r2=20, h=2, $fn=160); }
    translate([0,0,-1]) cylinder(r=tt_ri - 3.4, h=tt_t_in - 3, $fn=160);
    translate([0,0,tt_t_in + 0.8]) label("MILLER", size=9, depth=1);
  }
}
// ---------------------------------------------------------------- drive (belt)
// motor-local frame: origin = motor axis, +x = radially OUT from the table centre, ring centre at (-g_cd, 0)
function _beta() = asin((gt2_ring_rp - gt2_pul_rp) / g_cd);
function idler_pos(t=0.25, push=3) = let(a = 90 - _beta(), n = [cos(a), sin(a)],
    p0 = gt2_pul_rp * n, p1 = [-g_cd, 0] + gt2_ring_rp * n, p = p0 + t * (p1 - p0))
    p + (1.13 + idler_run_d/2 - push) * n;        // idler centre: on the belt BACK, pushing the slack span in by `push`
module belt_loop_vis() {   // the closed loop (visual only), motor-local, z = 0 belt centre plane
  a = 90 - _beta();
  translate([0,0,-belt_w/2]) linear_extrude(belt_w) difference() {
    hull() { translate([-g_cd, 0]) circle(r=gt2_ring_rp + 1.1, $fn=180); circle(r=gt2_pul_rp + 1.1, $fn=40); }
    hull() { translate([-g_cd, 0]) circle(r=gt2_ring_rp - 0.3, $fn=180); circle(r=gt2_pul_rp - 0.3, $fn=40); }
  }
}
module pulley_vis() { // owned 20T GT2 pulley (hub down), z = 0 = pulley bottom (world belt_zc - 11)
  cylinder(d=16, h=7); translate([0,0,7]) cylinder(d=12.2, h=8); translate([0,0,7]) cylinder(d=16, h=1); translate([0,0,15]) cylinder(d=16, h=1); }
module idler_vis() { cylinder(d=idler_od, h=1); cylinder(d=idler_run_d, h=idler_w); translate([0,0,idler_w - 1]) cylinder(d=idler_od, h=1); }
module idler_post() {   // printed spacer: motor plate top (z 66) -> idler bottom; M5 x 30 + nut under the plate
  h = belt_zc - idler_w/2 - 66;
  difference() { union() { cylinder(d=12, h=h); cylinder(d=16, h=2); } translate([0,0,-1]) cylinder(d=idler_bore + 0.4, h=h + 2); }
}
module riser() {   // square tube under the lazy susan
  s = ls_size + 8;
  difference() {
    union() {
      translate([-s/2, -s/2, 0]) rbox([s, s, riser_h], r=6);
      translate([-s/2 - 12, -s/2 - 12, 0]) rbox([s + 24, s + 24, 4], r=8);          // deck flange
    }
    translate([-s/2 + 5, -s/2 + 5, -1]) rbox([s - 10, s - 10, riser_h + 2], r=3);
    for (x=[-1,1], y=[-1,1]) translate([x*(s/2 + 5), y*(s/2 + 5), -1]) cylinder(d=m4_d, h=10);  // to deck
  }
  // corner bosses with M5 inserts for the bearing's bottom plate (MEASURE: ls_hole_sq_bot)
  for (x=[-1,1], y=[-1,1]) translate([x*ls_hole_sq_bot/2, y*ls_hole_sq_bot/2, 0]) difference() {
    cylinder(d=16, h=riser_h); translate([0,0,riser_h - 10]) cylinder(d=6.4, h=11); }
  for (x=[-1,1], y=[-1,1]) hull() { translate([x*ls_hole_sq_bot/2, y*ls_hole_sq_bot/2, 0]) cylinder(d=6, h=riser_h);
    translate([x*(s/2 - 3), y*(s/2 - 3), 0]) cylinder(d=6, h=riser_h); }
}
module motor_mount() {   // local origin = motor axis; z = 0 deck top. Motor hangs under the plate, through the deck.
  pz = 61 - deck_z;  w = 70;  ip = idler_pos();
  ia = 90 - _beta();          // idler slot runs along the span normal (push the belt in/out +/-3 mm)
  difference() {
    union() {
      translate([-w/2, -w/2, pz]) rbox([w, w, 5], r=5);
      for (x=[-1,1], y=[-1,1]) translate([x*(w/2 - 6) - 6, y*(w/2 - 6) - 6, 0]) rbox([12, 12, pz + 1], r=3);
      for (x=[-1,1], y=[-1,1]) translate([tab_x(x, w), y*(w/2 + 2), 0]) cylinder(d=14, h=4);
    }
    // NEMA17: 22 mm boss, 4 x M3 on 31 mm, slotted RADIALLY +/-4 mm = belt tension (600 mm loop -> C = 130.8)
    translate([0,0,pz - 1]) hull() for (dx=[-4, 4]) translate([dx,0,0]) cylinder(d=23, h=8);
    for (x=[-1,1], y=[-1,1]) translate([x*15.5, y*15.5, pz - 1]) hull() for (dx=[-4, 4]) translate([dx,0,0]) cylinder(d=m3_d, h=8);
    // idler slot (M5) - the idler moves with the motor plate, so it keeps its place on the slack span
    translate([ip[0], ip[1], pz - 1]) hull() for (s=[-3, 3]) translate([s*cos(ia), s*sin(ia), 0]) cylinder(d=m5_d, h=8);
    for (x=[-1,1], y=[-1,1]) translate([tab_x(x, w), y*(w/2 + 2), -1]) cylinder(d=m4_d, h=6);
    translate([-21.5, -21.5, -1]) cube([43, 43, pz - 0.99]);        // motor body clearance
  }
}
function tab_x(x, w) = x < 0 ? -(w/2 + 2) : w/2 - 8;   // v2.2: outer deck tabs pulled in to clear the gutter wall (r 178)
module roller() {   // local: x radial, z = 0 deck. v2.2: owned toothless GT2 idler (flanged, bearing inside) on an M5 axle
  az = tt_z - 0.5 - idler_od/2 - deck_z;          // flange top 0.5 mm under the table (anti-tip, normally not touching)
  g = idler_w + 2;                                  // cheek gap: idler + 2 thin M5 washers
  ch = az + idler_bore/2 + 2.2;                     // cheek top stays under the puck-foot sweep (z < 89.7)
  difference() {
    union() {
      translate([-24, -22, 0]) rbox([32, 44, 5], r=4);          // r 144..176: clear of the gutter wall (178)
      for (s=[-1,1]) translate([s*(g/2 + 2) - 2, -12, 0]) cube([4, 24, ch]);
      for (s=[-1,1]) translate([s*(g/2 + 2) - 2, -12, 0]) hull() { cube([4, 24, 5]); translate([-s*5, 0, 0]) cube([4, 24, 1]); }
    }
    translate([-30, 0, az]) rotate([0,90,0]) cylinder(d=idler_bore + 0.4, h=60);
    for (x=[-18, 3], y=[-1,1]) translate([x, y*16, -1]) cylinder(d=m4_d, h=10);
  }
}
// ---------------------------------------------------------------- puck
foot_len = puck_seat_z - (tt_z - puck_foot_drop);
module puck_dish() {   // prints flat-side down; z = 0 = underside (rests on the boss top)
  difference() {
    union() { cylinder(d=puck_d, h=4);
      difference() { cylinder(d=puck_d, h=7); translate([0,0,3.99]) cylinder(d=glass_max_d + 4, h=5); } }   // locating rim
    translate([0,0,-0.01]) cylinder(d=puck_foot_d + 0.4, h=3);                                               // foot spigot recess
    for (a=[0:120:359]) rotate(a) translate([27, 0, -1]) { cylinder(d=m3_d, h=10); translate([0,0,4 - 1.8 + 1]) cylinder(d1=m3_d, d2=6.6, h=1.81); }
    for (a=[0:45:359]) rotate(a) translate([glass_max_d/2 + 1, -3, 4]) cube([10, 6, 4]);                   // drain notches
  }
}
module puck_foot() {   // z = 0 = foot bottom; top spigot goes 3 mm into the dish
  L = foot_len + 3;
  difference() {
    cylinder(d=puck_foot_d, h=L);
    translate([0,0,-1]) difference() { cylinder(d=puck_foot_d + 2, h=3); cylinder(d1=puck_foot_d - 4, d2=puck_foot_d + 2, h=3); }  // ramp lead-in
    translate([0,0,3]) cylinder(d=puck_foot_d - 12, h=L);
    for (a=[0:120:359]) rotate(a) translate([27, 0, L - 6]) cylinder(d=m3_insert_d, h=7);
  }
}
module puck() { puck_dish(); translate([0,0,-foot_len]) puck_foot(); }
// ---------------------------------------------------------------- gutter
module gutter_profile(off=0) {
  hi = gut_top_in - deck_z; ho = gut_top_out - deck_z;
  difference() {
    polygon([[gut_ri + off, off], [gut_ro - off, off], [gut_ro - off, ho], [gut_ro - gut_wall + off, ho],
             [gut_ro - gut_wall + off, 3 + off], [gut_ri + gut_wall - off, 3 + off], [gut_ri + gut_wall - off, hi], [gut_ri + off, hi]]);
  }
}
module gutter(drain=false) {
  difference() {
    union() {
      rotate_extrude(angle=60, $fn=240) gutter_profile();
      rotate(60 - 0.01) rotate_extrude(angle=4, $fn=240) offset(delta=-0.01) translate([0,0]) intersection() {   // lap tongue (inner)
        translate([0, 0]) offset(delta=0) gutter_inner_tongue(); }
      rotate(30) translate([gut_ro - 1, -8, 0]) cube([14, 16, 4]);                                     // deck screw tab
      if (drain) rotate(30) translate([gut_ro - 1, 0, 8]) rotate([0,90,0]) {
        cylinder(d=10, h=6); translate([0,0,6]) cylinder(d1=8.5, d2=6.5, h=7); translate([0,0,13]) cylinder(d1=8.5, d2=6.5, h=7); }
    }
    rotate(30) translate([gut_ro + 7, 0, -1]) cylinder(d=m4_d, h=10);
    if (drain) rotate(30) translate([gut_ro - gut_wall - 2, 0, 8]) rotate([0,90,0]) cylinder(d=4.5, h=40);
  }
}
module gutter_inner_tongue() {   // U that slides inside the neighbour, bedded in food-safe silicone
  hi = gut_top_in - deck_z - 8; ho = gut_top_out - deck_z - 8;
  w = 1.6;
  polygon([[gut_ri + gut_wall + 0.3, 3.3], [gut_ro - gut_wall - 0.3, 3.3], [gut_ro - gut_wall - 0.3, ho], [gut_ro - gut_wall - 0.3 - w, ho],
           [gut_ro - gut_wall - 0.3 - w, 3.3 + w], [gut_ri + gut_wall + 0.3 + w, 3.3 + w], [gut_ri + gut_wall + 0.3 + w, hi], [gut_ri + gut_wall + 0.3, hi]]);
}
// ---------------------------------------------------------------- sensors / scale
module hall_mount() {   // local x radial, z = 0 deck. A3144 face-up 2.5 mm under the table.
  top = tt_z - 2.5 - deck_z;
  difference() {
    union() { translate([-16, -15, 0]) rbox([24, 30, 4], r=3); translate([-5, -7, 0]) cube([10, 14, top]); }   // v2.2: plate ends at r 176 (gutter wall 178)
    translate([-2.1, -1.6, top - 1.6]) cube([4.2, 3.2, 2]);                 // TO-92 body pocket
    translate([-1.5, -3, -1]) cube([3, 1.6, top]);                           // lead channel
    for (y=[-1,1]) translate([-4, y*11, -1]) cylinder(d=m3_d, h=6);
  }
}
pad_a_flat = 10;  pad_a_ramp = 22;
module pour_pad() {   // local: polar around the turntable centre, pad centred on +X; z = world
  top = tt_z - puck_foot_drop + pad_lift;   // 91.5
  r0 = tt_rg - 23; r1 = tt_rg + 23; th = 6;
  difference() {
    union() {
      wedge(r0, r1, -pad_a_flat, pad_a_flat, top - th, top);
      for (s=[-1,1]) hull() {
        rotate(s*pad_a_flat) wedge(r0, r1, -0.05, 0.05, top - th, top);
        rotate(s*pad_a_ramp) wedge(r0, r1, -0.05, 0.05, top - th, top - 4);
      }
    }
    for (x=[-7.5, 7.5]) translate([tt_rg, x, 0]) cylinder(d=m4_d, h=200);        // to the cell (free end)
    for (x=[-7.5, 7.5]) translate([tt_rg, x, top - 3]) cylinder(d=8.5, h=10);
  }
}
cell_z = tt_z - puck_foot_drop + pad_lift - 6 - 4 - lc_h;   // world z of the cell bottom
module pad_spacer() { difference() { translate([-12, -9, 0]) cube([24, 18, 4]); for (x=[-7.5, 7.5]) translate([0, x, -1]) cylinder(d=m4_d, h=6); } }
module pour_base() {   // fixed end of the bar cell. Cell runs tangentially (local Y) from y=-67.5 to +12.5;
  h = cell_z - deck_z;  // free-end holes (y = +/-7.5) carry the pad, fixed-end holes (y = -62.5, -47.5) sit on this block
  translate([tt_rg, 0, 0]) difference() {
    union() { translate([-18, -74, 0]) rbox([36, 34, h], r=3);
      translate([-32, -84, 0]) rbox([56, 52, 4], r=5); }   // v2.2: trimmed to clear the gutter wall
    for (y=[-62.5, -47.5]) translate([0, y, -1]) { cylinder(d=m4_d, h=h + 2); cylinder(d=8.2, h=5, $fn=6); }   // M4 + nut trap
    for (x=[-25, 14]) translate([x, -58, -1]) cylinder(d=m4_d, h=10);
  }
}
// ---------------------------------------------------------------- IR glass sensor mount
ir_z = glass_z + 35;   // beam height
module ir_mount(yaw=0) {   // local: x radial outward from the gutter outer wall top; clamps over the wall
  wt = gut_top_out - deck_z;
  difference() {
    union() {
      translate([-gut_wall - 4, -10, wt - 16]) cube([gut_wall + 8, 20, 16 + 3]);       // U clip over the wall
      translate([0, -10, wt]) cube([16, 20, ir_z - gut_top_out - 3]);                    // post
      translate([8, 0, ir_z - deck_z]) rotate(yaw) rotate([0,90,0]) cylinder(d=26, h=14, center=true);
    }
    translate([-gut_wall - 0.25, -11, wt - 17]) cube([gut_wall + 0.5, 22, 17]);
    translate([8, 0, ir_z - deck_z]) rotate(yaw) rotate([0,90,0]) cylinder(d=18.4, h=30, center=true);
    translate([8, 0, ir_z - deck_z]) rotate(yaw) translate([-8, -0.8, 0]) cube([16, 1.6, 20]);  // pinch slot
    translate([2, -20, wt - 8]) rotate([-90,0,0]) cylinder(d=m3_d, h=40);                      // M3 set screw into wall
  }
}
// ---------------------------------------------------------------- parts for export (print orientation)
if (part == "sector") sector();
if (part == "sector_home") sector(home=true);
if (part == "hub") hub();
if (part == "cap") rotate([180,0,0]) cap();
if (part == "idler_post") idler_post();
if (part == "riser") riser();
if (part == "motor_mount") rotate([180,0,0]) motor_mount();
if (part == "roller") roller();
if (part == "puck_dish") puck_dish();
if (part == "puck_foot") puck_foot();
if (part == "pad_spacer") pad_spacer();
if (part == "gutter") gutter();
if (part == "gutter_drain") gutter(drain=true);
if (part == "hall_mount") hall_mount();
if (part == "pour_pad") translate([-tt_rg, 0, -(tt_z - puck_foot_drop + pad_lift - 6)]) pour_pad();
if (part == "pour_base") translate([-tt_rg, 0, 0]) pour_base();
if (part == "ir_mount") ir_mount();
if (part == "all") { for (k=[0:5]) rotate(k*60) translate([0,0,tt_z]) sector(k==0); }
