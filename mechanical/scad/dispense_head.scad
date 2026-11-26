// Dispense head: 8 silicone tubes pass THROUGH the head and end flush at the
// nozzle face, so liquid only ever touches food-grade silicone - never the print.
// v2.2: pumps 1-4 + 8 are high-flow (8 mm OD BPT/silicone) -> per-pump hole sizes, wider nozzle.
// v2: the head hangs from a vertical 300 mm "drop rail" behind the pour station on a
// height-adjustable rail_arm (slide it up/down the rail to suit your tallest glass).
// part = "head" | "rail_arm" | "arm" (v1 top-rail arm, unused in v2) | "both"
include <params.scad>
part = "both";

n_tubes   = 8;
top_r     = 20;     // tube circle radius at the top
bot_r     = 12.5;   // tube circle radius at the nozzle face (v2.1: 6 with 8 x 5 mm tubes)
head_len  = 90;     // nozzle face ~84 mm below the arm (shorten to 60 for tall glasses)
head_d    = 56;
flange_d  = 66;
nose_d    = 2*(bot_r + tube_hole_hf/2 + 2);   // ~37 mm nozzle face
arm_len   = 110;    // from rail edge to head centre ~ 90 mm
arm_t     = 6;

module head() {
  difference() {
    union() {
      cylinder(d1=nose_d, d2=head_d, h=head_len - 6);                 // tapered nozzle body
      translate([0,0,head_len-6]) cylinder(d=flange_d, h=6);      // flange rests on arm
    }
    // angled tube channels
    for (i=[0:n_tubes-1]) {
      a = i*360/n_tubes;
      hull() {
        translate([bot_r*cos(a), bot_r*sin(a), -1]) cylinder(d=tube_hole_for(i+1), h=0.01);
        translate([top_r*cos(a), top_r*sin(a), head_len+1]) cylinder(d=tube_hole_for(i+1), h=0.01);
      }
    }
    // drip-edge groove so drops fall off the tip instead of running up
    translate([0,0,3]) difference() { cylinder(d=nose_d + 20, h=1.2); cylinder(d=nose_d - 2.4, h=1.2); }
    // pump numbers on the flange
    for (i=[0:n_tubes-1]) { a = i*360/n_tubes;
      translate([(top_r+9)*cos(a), (top_r+9)*sin(a), head_len-0.6]) linear_extrude(1)
        text(str(i+1), size=4, halign="center", valign="center"); }
    // anti-rotation key
    translate([flange_d/2-3, -2, head_len-6-1]) cube([4, 4, 8]);
  }
}

module arm() {
  w = 64;
  difference() {
    union() {
      translate([-w/2, 0, 0]) rbox([w, arm_len + flange_d/2 + 4, arm_t], r=4);
      // stiffening ribs along the arm
      for (x=[-w/2, w/2-5]) translate([x, 0, 0]) hull() {
        cube([5, arm_len + flange_d/2, arm_t]);
        translate([0, 0, 0]) cube([5, 30, arm_t + 18]);
      }
    }
    // 2 x M5 into top-front rail (rail along X under y = 0..20)
    for (x=[-18, 18]) translate([x, 10, 0]) { translate([0,0,-1]) cylinder(d=m5_d, h=40); translate([0,0,arm_t]) cylinder(d=m5_head, h=40); }
    // head socket
    translate([0, arm_len, -1]) cylinder(d=head_d + 1, h=arm_t + 2);
    // key slot
    translate([flange_d/2-3.5, arm_len - 2.5, -1]) cube([5, 5, arm_t + 2]);
    // tube guide holes in the ribs? -> tubes run over the arm, clipped with cable clips
  }
}

// v2 rail arm: clamps the FRONT face of the vertical drop rail with 2 x M5 T-nuts (30 mm apart, vertical),
// head socket centre `rail_reach` in front of the rail face.
rail_reach = 70;
module rail_arm() {
  w = 64; t = 6; ph = 52;
  difference() {
    union() {
      translate([-w/2, -rail_reach - flange_d/2 - 4, 0]) rbox([w, rail_reach + flange_d/2 + 4, t], r=4);   // arm (y<0 = towards the head)
      translate([-15, -6, 0]) cube([30, 6, ph]);                                                         // plate on the rail face
      for (x=[-w/2, w/2 - 5]) hull() { translate([x, -rail_reach + 10, 0]) cube([5, 1, t]); translate([x, -6, 0]) cube([5, 6, ph - 10]); }
    }
    for (z=[t + 12, t + 42]) translate([0, -7, z]) rotate([-90,0,0]) { cylinder(d=m5_d, h=20); translate([0,0,-10]) cylinder(d=m5_head, h=10.01); }
    translate([0, -rail_reach, -1]) cylinder(d=head_d + 1, h=t + 2);
    translate([flange_d/2 - 3.5, -rail_reach - 2.5, -1]) cube([5, 5, t + 2]);
  }
}
if (part == "rail_arm") rail_arm();
if (part == "head") rotate([180,0,0]) translate([0,0,-head_len]) head();   // print flange-down
if (part == "arm") arm();
if (part == "both") { arm(); translate([0, arm_len, -head_len + arm_t + 6]) head(); }
