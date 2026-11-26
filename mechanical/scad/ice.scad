// v2 ICE STATION: hopper (~2.0 L brim / ~1.5 L to MAX ICE: ~1.1 kg cubes or ~0.75 kg nugget) + horizontal 2-start auger in a 50 mm barrel + chute.
// The whole module HANGS from a 10 kg bar load cell, so ice is metered by hopper weight loss
// (pulse auger -> settle -> weigh). Driven by a 12 V 60 rpm JGB37-520 gearmotor via a DRV8871.
// Local origin = barrel axis at the OUTLET end; +X runs towards the motor.
// part = hopper | lid | lid_plug | fill_funnel | barrel | auger | yoke | cell_bracket | all
// v2.1: sized for NUGGET ice (GE Opal / Silonn etc., see docs/ICE_OPTIONS.md): steeper funnel (anti-bridging),
//       6 mm melt drain, and a top-up port in the lid (insulated plug + optional clip-in fill funnel) so the
//       hopper can be refilled from a scoop without sliding the lid out from under the load cell.
// FOOD CONTACT: print hopper, barrel, auger in PETG, 100% solid outer walls (4+ perimeters), and wash.
include <params.scad>
part = "all";

b_id = 50; b_wall = 3; b_od = b_id + 2*b_wall; b_len = 95;
out_x0 = 4;  out_len = 40;          // outlet opening (bottom) from x = 4 .. 44
in_x0 = 47;  in_len = 44;  in_w = 44;   // inlet (top) x = 47 .. 91
ice_axis_z = nozzle_z + 30;         // world z of the barrel axis -> chute exit at nozzle_z
chute_h = ice_axis_z - nozzle_z;    // chute length below the axis
// JGB37-520 (MEASURE YOURS): gearbox d37, 6 mm D shaft offset 7 mm from gearbox centre, M3 holes
jgb_d = 37; jgb_off = 7; jgb_pcd = 31; jgb_len = 58;
hop_x = 120; hop_y = 130; hop_h = 176; hop_wall = 3;
funnel_h = 75;    // v2.1: 60 -> 75: funnel walls 65/62 deg from horizontal (nugget ice is sticky and bridges below ~60 deg)
drain_d = 6;      // v2.1: 4 -> 6 mm: nugget ice sheds more melt water (and fines) than cubes
// lid top-up port (hopper-local, right-front quadrant: clear of the load cell + bracket at x < +20 and the yoke at y > -10)
port_x = [22, 54]; port_y = [-56, -16];

module barrel() {
  difference() {
    union() {
      translate([-4, 0, 0]) rotate([0,90,0]) cylinder(d=b_od, h=b_len + 4);
      // chute: square tube from the barrel bottom down to the exit
      translate([out_x0 - b_wall, -(in_w/2 + b_wall), -chute_h]) cube([out_len + 2*b_wall, in_w + 2*b_wall, chute_h]);
      // inlet flange on top (hopper outlet bolts on, 4 x M3 inserts)
      translate([in_x0 - 8, -in_w/2 - 8, b_od/2 - 6]) cube([in_len + 16, in_w + 16, 9]);
      // motor flange
      translate([b_len, 0, 0]) rotate([0,90,0]) cylinder(d=62, h=5);
    }
    translate([0, 0, 0]) rotate([0,90,0]) cylinder(d=b_id, h=b_len + 1);                     // bore
    translate([out_x0, -in_w/2, -chute_h - 1]) cube([out_len, in_w, chute_h + 1]);             // outlet + chute
    translate([in_x0, -in_w/2, 0]) cube([in_len, in_w, b_od]);                                 // inlet
    for (x=[in_x0 - 4, in_x0 + in_len + 4], y=[-in_w/2 - 4, in_w/2 + 4]) translate([x, y, b_od/2 - 6]) cylinder(d=m3_insert_d, h=10);
    // motor: shaft hole + gearbox pilot + 3 x M3 on the PCD (around the GEARBOX centre, offset from the shaft)
    translate([b_len - 1, 0, 0]) rotate([0,90,0]) cylinder(d=12, h=10);
    for (a=[0:120:359]) translate([b_len - 1, jgb_off + jgb_pcd/2*cos(a), jgb_pcd/2*sin(a)]) rotate([0,90,0]) cylinder(d=m3_d, h=10);
    // melt-water drain at the low point near the motor end (drips into the gutter, r ~ 190)
    translate([90, 0, -b_od]) cylinder(d=drain_d, h=b_od/2);
  }
}
module auger() {   // 2-start, pitch 60, 4 mm thick flights, D-bore for the 6 mm shaft. Print upright.
  L = b_len - out_x0 - 2;  pitch = 60;  fa = 24;   // flight wedge angle -> 4 mm axial thickness
  difference() {
    union() {
      cylinder(d=14, h=L);
      linear_extrude(height=L, twist=-360*L/pitch, slices=120, convexity=6)
        for (k=[0,1]) rotate(k*180) polygon(concat([for (a=[fa:-4:0]) [5*cos(a), 5*sin(a)]], [for (a=[0:4:fa]) [(b_id/2 - 1.5)*cos(a), (b_id/2 - 1.5)*sin(a)]]));
    }
    translate([0,0,L - 20]) difference() { cylinder(d=6.3, h=21); translate([2.6, -5, 0]) cube([10, 10, 30]); }   // D shaft
    translate([0,0,L - 10]) rotate([0,90,0]) cylinder(d=2.6, h=10);   // M3 grub
  }
}
module hopper() {   // local: outlet flange centred at origin (bottom), z up
  difference() {
    union() {
      hull() {
        translate([-in_len/2 - hop_wall, -in_w/2 - hop_wall, 0]) cube([in_len + 2*hop_wall, in_w + 2*hop_wall, 1]);
        translate([-hop_x/2, -hop_y/2, funnel_h]) rbox([hop_x, hop_y, 1], r=8);
      }
      translate([-hop_x/2, -hop_y/2, funnel_h]) rbox([hop_x, hop_y, hop_h - funnel_h], r=8);
      translate([-in_len/2 - 8, -in_w/2 - 8, 0]) cube([in_len + 16, in_w + 16, 4]);   // outlet flange
      for (s=[-1,1]) translate([s*(hop_x/2 + 6) - 6, -10, hop_h - 22]) cube([12, 20, 22]);  // yoke lugs
    }
    hull() {
      translate([-in_len/2, -in_w/2, -1]) cube([in_len, in_w, 1]);
      translate([-hop_x/2 + hop_wall, -hop_y/2 + hop_wall, funnel_h]) rbox([hop_x - 2*hop_wall, hop_y - 2*hop_wall, 1], r=6);
    }
    translate([-hop_x/2 + hop_wall, -hop_y/2 + hop_wall, funnel_h]) rbox([hop_x - 2*hop_wall, hop_y - 2*hop_wall, hop_h], r=6);
    for (x=[-in_len/2 - 4, in_len/2 + 4], y=[-in_w/2 - 4, in_w/2 + 4]) translate([x, y, -1]) cylinder(d=m3_d, h=10);
    translate([-hop_x/2 - 30, 0, hop_h - 10]) rotate([0,90,0]) cylinder(d=m5_d, h=hop_x + 60);   // lug bolt (M5 along X, nyloc)
    // fill line
    translate([0, -hop_y/2 - 0.01, hop_h - 30]) rotate([90,0,0]) linear_extrude(0.6) text("MAX ICE", size=6, halign="center");
  }
}
module hopper_lid() {   // slides out towards the front (the yoke stays put); pocket for 6 mm closed-cell foam
  difference() {
    union() { translate([-hop_x/2 - 2, -hop_y/2 - 2, 0]) rbox([hop_x + 4, hop_y + 4, 3], r=9);
      translate([-hop_x/2 + hop_wall + 0.5, -hop_y/2 + hop_wall + 0.5, -6]) rbox([hop_x - 2*hop_wall - 1, hop_y - 2*hop_wall - 1, 6.01], r=5); }
    translate([-hop_x/2 + hop_wall + 2.5, -hop_y/2 + hop_wall + 2.5, -7]) rbox([hop_x - 2*hop_wall - 5, hop_y - 2*hop_wall - 5, 6], r=4);
    translate([-24, -hop_y/2 + 14, 2.4]) label("ICE", size=10);
    translate([port_x[0], port_y[0], -10]) rbox([port_x[1] - port_x[0], port_y[1] - port_y[0], 20], r=4);   // top-up port
  }
  translate([0, -hop_y/2 - 2, 0]) difference() { translate([-25, -14, 0]) rbox([50, 16, 3], r=4); translate([-12, -10, -1]) rbox([24, 7, 5], r=3); }   // flat pull tab (front)
}
module lid_plug() {   // insulated plug for the top-up port: 3 mm cap + 8 mm boss with a 5 mm foam pocket, finger tab
  w = port_x[1] - port_x[0]; d = port_y[1] - port_y[0];
  translate([port_x[0], port_y[0], 0]) difference() {
    union() {
      translate([-4, -4, 3]) rbox([w + 8, d + 8, 3], r=6);                      // cap sits on the lid top
      translate([clr, clr, -6]) rbox([w - 2*clr, d - 2*clr, 9.01], r=3.6);       // boss through the 3 mm lid + 6 mm skirt
      translate([w/2 - 8, d/2 - 2, 6]) cube([16, 4, 10]);                        // finger tab
    }
    translate([2, 2, -7]) rbox([w - 4, d - 4, 8], r=2);                          // foam pocket (from below)
  }
}
module fill_funnel() {   // clip-in top-up funnel: neck drops into the port, mouth flares right/front, top <= lid + 30
  fh = 30; neck = 10; m = [[23, 71], [-63, -14]];   // mouth x / y range (hopper-local), clear of cell bracket + yoke
  difference() {
    union() {
      translate([port_x[0] + clr, port_y[0] + clr, -neck]) rbox([port_x[1] - port_x[0] - 2*clr, port_y[1] - port_y[0] - 2*clr, neck + 3], r=3.6);
      hull() {
        translate([port_x[0] - 3, port_y[0] - 3, 3]) rbox([port_x[1] - port_x[0] + 6, port_y[1] - port_y[0] + 6, 1], r=5);
        translate([m[0][0], m[1][0], fh]) rbox([m[0][1] - m[0][0], m[1][1] - m[1][0], 1], r=6);
      }
    }
    translate([port_x[0] + clr + 2, port_y[0] + clr + 2, -neck - 1]) rbox([port_x[1] - port_x[0] - 2*clr - 4, port_y[1] - port_y[0] - 2*clr - 4, neck + 5], r=2);
    hull() {
      translate([port_x[0] + clr + 2, port_y[0] + clr + 2, 3]) rbox([port_x[1] - port_x[0] - 2*clr - 4, port_y[1] - port_y[0] - 2*clr - 4, 1], r=2);
      translate([m[0][0] + 2, m[1][0] + 2, fh + 0.01]) rbox([m[0][1] - m[0][0] - 4, m[1][1] - m[1][0] - 4, 1], r=4);
    }
  }
}
yoke_z = 4;    // yoke bar height above the hopper top
cell_y0 = station_bar_y + 20 + 7;   // world y of the cell's fixed end (just behind the station bar)
cell_hole_dy = [cell_y0 + lc_len - 20, cell_y0 + lc_len - 5];   // free-end holes (world y)
module yoke() {   // hangs the hopper from the load-cell free end: bar across X, legs outside the lugs
  dy = [for (y=cell_hole_dy) y - tt_pos(st_ice)[1]];   // free-end hole offsets from the hopper centre
  difference() {
    union() {
      translate([-hop_x/2 - 19, -10, hop_h + yoke_z]) cube([hop_x + 38, 34, 8]);
      for (s=[-1,1]) translate([s*(hop_x/2 + 15.5) - 3, -10, hop_h - 22]) cube([6, 20, yoke_z + 30]);
    }
    translate([-hop_x/2 - 30, 0, hop_h - 10]) rotate([0,90,0]) cylinder(d=m5_d, h=hop_x + 60);
    for (y=dy) translate([0, y, hop_h + yoke_z - 1]) cylinder(d=m4_d, h=12);    // to the cell free end
  }
}
module cell_bracket() {   // local: x centred on the cell, y = 0 at the station bar's BACK face, z = 0 at the cell TOP
  bz = xbar_z - (0);      // (world z of the bar bottom is xbar_z)
  difference() {
    union() {
      translate([-20, 0, -2]) cube([40, 6, 30]);       // plate on the bar back face
      translate([-20, 0, 0]) cube([40, 40, 8]);        // shelf; the cell's fixed end hangs underneath
    }
    for (x=[-10, 10]) translate([x, -1, 16]) rotate([-90,0,0]) cylinder(d=m5_d, h=10);   // M5 T-nuts into the bar slot
    for (y=[cell_y0 - station_bar_y - 20 + 5, cell_y0 - station_bar_y - 20 + 20]) translate([0, y, -1]) cylinder(d=m4_d, h=30);
  }
}
// ----- world placement helpers (used by assembly / checks)
ice_x0 = tt_pos(st_ice)[0] - (out_x0 + out_len/2);   // barrel origin world x (chute centred on station B)
ice_y0 = tt_pos(st_ice)[1];
hop_z0 = ice_axis_z + b_od/2 + 3;                    // hopper outlet flange bottom
module ice_module_world(with_ice=true, with_funnel=false) {
  translate([ice_x0, ice_y0, ice_axis_z]) {
    color([0.92,0.92,0.95]) barrel();
    color([0.2,0.5,0.9]) translate([out_x0, 0, 0]) rotate([0,90,0]) auger();
    color([0.15,0.15,0.17]) translate([b_len + 5, jgb_off, 0]) rotate([0,90,0]) cylinder(d=jgb_d, h=jgb_len);
    translate([in_x0 + in_len/2, 0, b_od/2 + 3]) {
      color([0.92,0.92,0.95,0.9]) hopper();
      color([0.3,0.7,0.9]) translate([0,0,hop_h]) hopper_lid();
      if (with_funnel) color([0.95,0.3,0.3]) translate([0,0,hop_h]) fill_funnel();
      else color([0.95,0.3,0.3]) translate([0,0,hop_h]) lid_plug();
      color([0.25,0.25,0.28]) yoke();
      if (with_ice) color([0.85,0.95,1,0.6]) translate([-hop_x/2 + 6, -hop_y/2 + 6, funnel_h]) cube([hop_x - 12, hop_y - 12, 70]);
    }
  }
}
ice_cell_x = ice_x0 + in_x0 + in_len/2;
// v2.1 check helper: the funnel + a vertical "scoop column" above its mouth (to z 760) must hit nothing
module ice_fill_access_world() {
  translate([ice_cell_x, ice_y0, hop_z0 + hop_h]) { fill_funnel(); translate([25, -61, 30]) cube([44, 45, 760 - (hop_z0 + hop_h + 30)]); }
}
cell_top_z = hop_z0 + hop_h + yoke_z + 8 + lc_h;
module ice_cell_world() {
  color([0.7,0.7,0.72]) translate([ice_cell_x - lc_w/2, cell_y0, cell_top_z - lc_h]) cube([lc_w, lc_len, lc_h]);
  color([0.25,0.25,0.28]) translate([ice_cell_x, station_bar_y + 20, cell_top_z]) cell_bracket();
}
if (part == "barrel") rotate([0,-90,0]) translate([-b_len - 5, 0, 0]) barrel();
if (part == "auger") auger();
if (part == "hopper") hopper();
if (part == "lid") rotate([180,0,0]) hopper_lid();
if (part == "lid_plug") rotate([180,0,0]) lid_plug();
if (part == "fill_funnel") rotate([180,0,0]) fill_funnel();
if (part == "yoke") rotate([90,0,0]) translate([0,0,-hop_h]) yoke();
if (part == "cell_bracket") cell_bracket();
if (part == "all") ice_module_world();
