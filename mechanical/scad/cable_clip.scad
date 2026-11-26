// Snap-in 2020 slot clips. part = "wire" (holds a 6 mm bundle / 2 tubes) | "tube" (holds 4 x 5 mm tubes)
// Print 20 wire + 12 tube. PETG (flexible enough to snap). No supports.
include <params.scad>
part = "wire";

module snap() {   // goes into the 6 mm slot, barbs catch behind the slot lips
  difference() {
    union() {
      translate([-slot_w/2 + 0.4, 0, 0]) cube([slot_w - 0.8, 8, 5]);
      for (s=[-1,1]) hull() { translate([s*(slot_w/2 - 0.4), 0, 4]) cylinder(d=1.6, h=0.01, $fn=12);
        translate([s*(slot_w/2 + 0.6), 0, 4.6]) cylinder(d=0.8, h=0.01, $fn=12); translate([s*(slot_w/2 - 0.4), 0, 5]) cylinder(d=1.6, h=0.01, $fn=12); }
    }
    translate([-0.8, -1, 1.5]) cube([1.6, 10, 10]);   // split -> spring
  }
}
module wire_clip() {
  rotate([-90,0,0]) {   // printed on its side for strength across the layers
    translate([0,0,-0]) mirror([0,0,1]) snap();
    difference() { translate([-8, 0, 0]) cube([16, 8, 2]); }
    translate([0, 0, 2 + 4]) rotate([-90,0,0]) difference() { cylinder(d=12, h=8); translate([0,0,-1]) cylinder(d=8, h=10); translate([-2.5, -8, -1]) cube([5, 6, 10]); }
  }
}
module tube_clip() {
  rotate([-90,0,0]) {
    mirror([0,0,1]) snap();
    difference() {
      translate([-14, 0, 0]) cube([28, 8, 8]);
      for (i=[0:3]) translate([-10.5 + i*7, -1, 2 + tube_od/2]) rotate([-90,0,0]) cylinder(d=tube_od + 0.2, h=10);
      for (i=[0:3]) translate([-10.5 + i*7 - tube_od*0.35, -1, 2 + tube_od/2]) cube([tube_od*0.7, 10, 10]);
    }
  }
}
if (part == "wire") wire_clip();
if (part == "tube") tube_clip();
