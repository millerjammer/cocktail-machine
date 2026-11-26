// Dip-tube stopper: sits in the bottle neck, guides the silicone tube to the
// bottom of the bottle and has a vent so the bottle doesn't vacuum-lock.
// Print 4 standard + 5 x variant="hf" (8 mm OD tube of the high-flow pumps 1-4, 8). PETG, or TPU 95A for a
// snug fit. Upside-down (flange on bed).
include <params.scad>
variant = "std";
flange_d = 36; flange_t = 3; cone_h = 28;
th = variant == "hf" ? tube_hole_hf : tube_hole;

difference() {
  union() {
    cylinder(d=flange_d, h=flange_t);
    translate([0,0,flange_t]) cylinder(d1=neck_max, d2=neck_min, h=cone_h);
    // grip ribs on the cone so it centres in irregular necks
    for (a=[0:60:359]) rotate([0,0,a]) translate([neck_min/2 - 0.5, -0.6, flange_t]) cube([ (neck_max-neck_min)/2, 1.2, cone_h*0.8]);
  }
  translate([0,0,-1]) cylinder(d=th - 0.2, h=cone_h + 10);   // snug tube grip
  translate([6.5,0,-1]) cylinder(d=2.2, h=cone_h + 10);              // vent
  translate([0,0,-0.01]) cylinder(d1=th + 2, d2=th - 0.2, h=1.5); // lead-in chamfer
}
