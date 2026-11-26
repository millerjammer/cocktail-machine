// Pump bracket: bolts on top of a 2020 rail with 2 x M5 T-nuts; pump motor
// passes through the upright plate, pump head screws to it (M3 into slots).
// Print 4 standard (pumps 5, 6, 7 + rinse) and 5 x variant="hf" (Kamoer KPHM400 on pumps 1-4 + 8).
// Orientation: as modelled (foot flat on bed). No supports.
include <params.scad>
variant = "std";

foot_l = pump_plate_w; foot_w = 34; t = 5;

module pump_bracket() {
  difference() {
    union() {
      rbox([foot_l, foot_w, t], r=3);                               // foot on top of rail
      translate([0, 0, 0]) rbox([foot_l, t, pump_plate_h], r=2);     // upright plate
      for (x = [3, foot_l-3-t]) translate([x, 0, 0])                // gussets
        hull() { cube([t, t, pump_plate_h*0.6]); cube([t, foot_w-2, t]); }
    }
    // M5 holes into the rail slot (rail runs along X, slot centred at foot_w/2+...)
    for (x = [foot_l/2-18, foot_l/2+18]) translate([x, t + (foot_w-t)/2 + 1, 0]) {
      translate([0,0,-1]) cylinder(d=m5_d, h=t+2);
      translate([0,0,t]) cylinder(d=m5_head, h=40);
    }
    // motor clearance
    translate([foot_l/2, -1, t + pump_plate_h/2 + 2]) rotate([-90,0,0]) cylinder(d=pump_motor_d+1, h=t+2);
    // pump head mounting slots (M3), horizontal line through motor centre
    for (s=[-1,1]) translate([foot_l/2 + s*pump_hole_sp/2, -1, t + pump_plate_h/2 + 2])
      rotate([-90,0,0]) hull() for (dx=[-pump_hole_adj/2, pump_hole_adj/2]) translate([dx,0,0]) cylinder(d=m3_d, h=t+2);
    // tube pass-through notch at the top
    translate([foot_l/2, -1, t + pump_plate_h - 4]) rotate([-90,0,0]) cylinder(d=10, h=t+2);
    // number pocket on foot (fill with marker)
    translate([foot_l/2, foot_w-5, t-0.6]) linear_extrude(1) text("PUMP", size=4, halign="center", valign="center");
  }
}
// v2.2 high-flow variant: wider/taller plate, 37 mm motor hole, long slots (MEASURE your KPHM400's holes)
module pump_bracket_hf() {
  fl = hf_plate_w;  fw = 38;  ph = hf_plate_h;
  difference() {
    union() {
      rbox([fl, fw, t], r=3);
      rbox([fl, t, ph], r=2);
      for (x = [3, fl-3-t]) translate([x, 0, 0]) hull() { cube([t, t, ph*0.6]); cube([t, fw-2, t]); }
    }
    for (x = [fl/2-18, fl/2+18]) translate([x, t + (fw-t)/2 + 1, 0]) {
      translate([0,0,-1]) cylinder(d=m5_d, h=t+2);
      translate([0,0,t]) cylinder(d=m5_head, h=40);
    }
    translate([fl/2, -1, t + ph/2 + 2]) rotate([-90,0,0]) cylinder(d=hf_motor_d + 1, h=t+2);
    for (s=[-1,1]) translate([fl/2, -1, t + ph/2 + 2]) rotate([-90,0,0])
      hull() for (dx=[hf_hole_sp_min/2, hf_hole_sp_max/2]) translate([s*dx, 0, 0]) cylinder(d=m4_d, h=t+2);
    for (s=[-1,1]) translate([fl/2, -1, t + ph/2 + 2]) rotate([-90,0,0])           // vertical slot pair too
      hull() for (dy=[hf_hole_sp_min/2, min(hf_hole_sp_max/2, ph/2 - 4)]) translate([0, s*dy, 0]) cylinder(d=m4_d, h=t+2);
    translate([fl/2, -1, t + ph - 5]) rotate([-90,0,0]) cylinder(d=12, h=t+2);
    translate([fl/2, fw-5, t-0.6]) linear_extrude(1) text("HF", size=5, halign="center", valign="center");
  }
}
if (variant == "hf") pump_bracket_hf(); else pump_bracket();
