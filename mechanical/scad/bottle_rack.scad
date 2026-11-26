// Bottle rack module: holds 2 bottles upright behind the machine.
// Print 4 -> 2 x 2 arrangement (400 x 230 mm) for 8 bottles.  Modules link
// with printed dovetail keys (part="key", print 4) - or just stand side by side.
// part = "rack" | "key"
include <params.scad>
part = "rack";

pitch = 200/2;            // bottle centre spacing (2 per 200 mm module)
mod_w = 200; mod_d = bottle_d + 20; base_t = 4; ring_h = 28; wall = 3;

module dovetail(h) { linear_extrude(h) polygon([[-4,0],[4,0],[6,6],[-6,6]]); }

module rack() {
  difference() {
    union() {
      rbox([mod_w, mod_d, base_t], r=6);
      for (i=[0,1]) translate([pitch/2 + i*pitch, mod_d/2, 0]) {
        cylinder(d=bottle_d + 2*wall, h=ring_h);
      }
      // label tabs at the front
      for (i=[0,1]) translate([pitch/2 + i*pitch - 15, -8, 0]) rbox([30, 12, base_t], r=3);
    }
    for (i=[0,1]) translate([pitch/2 + i*pitch, mod_d/2, 0]) {
      translate([0,0,2]) cylinder(d=bottle_d, h=ring_h);            // bottle seat (2 mm floor)
      translate([0,0,-1]) cylinder(d=bottle_d - 30, h=5);           // drain / weight saving
      // tube exit notch at the back of each ring
      translate([0, bottle_d/2 - 2, ring_h - 10]) cube([10, 10, 20], center=false);
      // finger notches to lift bottles out
      for (s=[-1,1]) translate([s*(bottle_d/2), 0, ring_h]) rotate([0,90,0]) cylinder(d=24, h=10, center=true);
    }
    // engrave slot numbers on the tabs (write 1-8 with a marker too)
    for (i=[0,1]) translate([pitch/2 + i*pitch, -2, base_t - 0.6]) linear_extrude(1) text("#", size=6, halign="center", valign="center");
    // dovetail sockets on both short ends
    for (y=[mod_d*0.25, mod_d*0.75]) {
      translate([-0.01, y, -1]) rotate([0,0,-90]) dovetail(base_t + 2);
      translate([mod_w + 0.01, y, -1]) rotate([0,0,90]) dovetail(base_t + 2);
    }
  }
}
module key() { // double dovetail, slightly undersized
  linear_extrude(base_t - 0.4) offset(delta=-0.2) union() {
    polygon([[-4,0],[4,0],[6,6],[-6,6]]); mirror([0,1]) polygon([[-4,0],[4,0],[6,6],[-6,6]]);
  }
}
if (part == "rack") rack();
if (part == "key") key();
