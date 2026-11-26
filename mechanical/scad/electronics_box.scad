// v2 electronics enclosure: Raspberry Pi 4/5 + 11 x D4184 MOSFET modules (8 pumps, rinse pump,
// stir motor, POUR LED) + 2 x HX711 + a 70 x 50 perma-proto area (2 x TMC2209, MCP23017, DRV8871)
// + Wago 221 distribution + 12V->5V USB-C buck. Lid is vented.
// Stands on the bench against the OUTSIDE of the right-hand bottom rail; 2 x M5 through the left
// wall into T-nuts in that rail's outer slot (z = 10).
// part = "box" | "lid"
include <params.scad>
part = "box";

in_x = 255; in_y = 175; in_z = 62; wall = 2.4; fl = 3;
out_x = in_x + 2*wall; out_y = in_y + 2*wall; out_z = in_z + fl;
corner = 6;

module pi_mount() {                     // 4 standoffs, M2.5 inserts, 6 mm tall
  for (x=[0, pi_hole_x], y=[0, pi_hole_y]) translate([x, y, 0]) difference() {
    cylinder(d=6.5, h=6); cylinder(d=m25_insert_d, h=7);
  }
}
module mosfet_pocket() {                // D4184 module ~34 x 17 mm, held by 4 corner fences + glue dot
  difference() { translate([-2,-2,0]) cube([38, 21, 4]); translate([0,0,1]) cube([34.4, 17.4, 5]);
    translate([-3, 5, 1]) cube([42, 7.4, 5]); }   // open ends for screw terminals / wires
}
module box() {
  difference() {
    rbox([out_x, out_y, out_z], r=corner);
    translate([wall, wall, fl]) rbox([in_x, in_y, in_z + 1], r=corner - wall);
    // rear wall (y = out_y): DC jack 12 mm, pump-harness slot, load-cell gland
    translate([30, out_y - wall - 1, fl + 20]) rotate([-90,0,0]) cylinder(d=12.2, h=wall + 2);
    translate([out_x/2, out_y - wall/2, fl + 34]) cube([150, wall + 2, 18], center=true);
    // front wall: e-stop / button / LED harness + Ethernet & USB access for the Pi
    translate([out_x - 50, -1, fl + 26]) rotate([-90,0,0]) cylinder(d=10, h=wall + 2);
    translate([wall + 6 + 2, -1, fl + 8]) cube([58, wall + 2, 18]);          // Pi USB/Ethernet window (Pi turned 90 deg)
    // side vents
    for (y=[25:8:out_y-25]) for (x=[-1, out_x - wall - 1]) translate([x, y, fl + 12]) cube([wall + 2, 4, 30]);
    // lid insert holes (M3 heat-set) in corner bosses
    for (x=[wall + 4, out_x - wall - 4], y=[wall + 4, out_y - wall - 4]) translate([x, y, out_z - m3_insert_h]) cylinder(d=m3_insert_d, h=m3_insert_h + 1);
    for (y=[out_y/2 - 50, out_y/2 + 50]) translate([-1, y, 10]) rotate([0,90,0]) cylinder(d=m5_d, h=wall + 8);
  }
  // corner bosses for lid screws
  for (x=[wall + 4, out_x - wall - 4], y=[wall + 4, out_y - wall - 4]) translate([x, y, 0]) difference() {
    cylinder(d=9, h=out_z); translate([0,0,out_z - m3_insert_h]) cylinder(d=m3_insert_d, h=m3_insert_h + 1); }
  // Pi (rotated so USB/Ethernet faces the front wall)
  translate([wall + 12 + pi_hole_y, wall + 16, fl]) rotate([0,0,90]) pi_mount();
  // 12 MOSFET pockets (11 used): 3 rows x 4
  for (r=[0:2], c=[0:3]) translate([wall + 82 + c*42, wall + 8 + r*25, fl]) mosfet_pocket();
  // 2 x HX711 pockets (~34 x 21): pour cell + ice-hopper cell
  for (i=[0,1]) translate([wall + 82 + i*42, wall + 88, fl]) difference() { translate([-2,-2,0]) cube([38, 25, 4]); translate([0,0,1]) cube([34.4, 21.4, 5]); translate([-3, 6, 1]) cube([42, 9.4, 5]); }
  // perma-proto (70 x 50, 4 x M2.5 inserts): TMC2209 x2 + 100 uF caps, MCP23017, DRV8871
  for (x=[0, 64], y=[0, 44]) translate([wall + 82 + 88 + x, wall + 88 + y + 30, fl]) difference() { cylinder(d=6.5, h=6); cylinder(d=m25_insert_d, h=7); }
  // Wago 221 holder strip (5 x 221-415 side by side ~ 5 x 13 mm)
  translate([wall + 82, wall + 120, fl]) difference() { cube([72, 24, 10]); translate([2, 2, 1]) cube([68, 20.4, 10]); }
  // zip-tie anchors for the USB-C buck converter + harness strain relief
  for (p=[[wall + 20, wall + 100], [wall + 50, wall + 100], [wall + 20, out_y - wall - 14], [out_x/2 + 40, out_y - wall - 14]])
    translate([p[0], p[1], fl]) difference() { cube([10, 8, 7]); translate([-1, 2.5, 2]) cube([12, 3, 3]); }
  // side mount: 2 bosses inside the left wall, M5 through into the rail's outer slot (z = 10)
  for (y=[out_y/2 - 50, out_y/2 + 50]) translate([0, y, 0]) difference() {
    translate([wall - 0.01, -9, 0]) cube([6, 18, 20]);
    translate([-1, 0, 10]) rotate([0,90,0]) cylinder(d=m5_d, h=20);
  }
}
module lid() {
  t = 2.4;
  difference() {
    union() {
      rbox([out_x, out_y, t], r=corner);
      translate([wall + 0.4, wall + 0.4, t]) difference() {     // locating lip
        rbox([in_x - 0.8, in_y - 0.8, 3], r=corner - wall); translate([1.6, 1.6, -1]) rbox([in_x - 4, in_y - 4, 5], r=2);
      }
    }
    for (x=[wall + 4, out_x - wall - 4], y=[wall + 4, out_y - wall - 4]) translate([x, y, -1]) { cylinder(d=m3_d, h=10); cylinder(d=6.2, h=1 + 1.6); }
    // vent grille over the MOSFETs and Pi
    for (x=[30:7:out_x - 30]) translate([x, 30, -1]) cube([3.5, out_y - 60, t + 2]);
    translate([out_x/2, out_y - 14, t - 0.6]) linear_extrude(1) text("12 V  -  NO LIQUIDS", size=6, halign="center", valign="center");
    // corner boss clearance
    for (x=[wall + 4, out_x - wall - 4], y=[wall + 4, out_y - wall - 4]) translate([x, y, t - 0.01]) cylinder(d=9.8, h=4);
  }
}
if (part == "box") box();
if (part == "lid") lid();
