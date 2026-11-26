// v2.2 STIR STATION - DIY lift from Jim's own parts (replaces the v2.1 bought 200 mm linear module):
//   * vertical 2020 spine (owned 400 mm, CUT to 360) behind the station bar, on a printed hanger plate
//   * 2 x owned 8 x 300 mm rods + 4 x owned LM8UU in a printed carriage
//   * owned Iverntech NEMA17 with integrated 310 mm T8 lead screw (8 mm/rev) on a printed top block,
//     screw end in an owned 8x12x15 bronze bushing in the printed bottom block; T8 brass nut on the carriage
//   * JGA25-370 spin motor clamped in a ring that is part of the carriage; owned 5 mm 304 rod as the spoon
//     in an owned 5 mm rigid coupler (4 mm motor shaft -> 5 mm OD brass sleeve, see BOM)
//   * rinse cup on an MG996R servo swing arm; the servo now hangs off the bottom block
// part = hanger | top_block | bottom_block | carriage | servo_bracket | cup | cup_arm | all
include <params.scad>
part = "all";

stir_x = tt_pos(st_stir)[0];  stir_y = tt_pos(st_stir)[1];
spine_y0 = station_bar_y + ext + 6;          // spine back face (6 mm hanger plate on the bar's back face) = 256
spine_y1 = spine_y0 + ext;                   // spine front face = 276 (local y = 0 for blocks/carriage)
spine_len = 360;  spine_z0 = 260;            // owned 2020 x 400 cut to 360: z 260..620 (stays above the glass sweep)
rod_dx = 21;  rod_ly = 12;                   // rods at stir_x +/- 21, y = spine front + 12 (= 288); screw between them
rod_len = 300;
spoon_ly = stir_y - spine_y1;                // spoon / spin-motor axis, local y (= 39)
spoon_top_up = spoon_up_tip_z + spoon_len;   // 505
gb_z0 = spoon_top_up + 25;                   // gearbox face (5 mm rigid coupler ~25 mm)
car_h = 50;  car_hw = 31.5;                  // carriage height / half width
car_z_up = gb_z0 - 4;                        // carriage bottom when parked (526) ... lowest = car_z_up - stir_depth (336)
bot_z0 = 310;  blk_h = 20;                   // bottom block z 310..330 (above the rinse cup arm at 308..312)
top_z0 = spine_z0 + spine_len - blk_h;       // top block z 600..620, motor on top
blk_hw = 33;  blk_y0 = -26;  blk_y1 = 33;    // block footprint (local x +/-33, y -26..33; spine passes through)
lead_len = 310;                              // Iverntech integrated screw, from the motor face down
servo_x = stir_x + 55;                       // servo output axis (cup arm length 55)
ze = 341;                                    // servo arm plate z (servo body 347..383 above it, shaft down)

module spine_hole() { translate([-ext/2 - 0.25, -ext - 0.25, -1]) cube([ext + 0.5, ext + 0.5, 200]); }
module hanger() {   // local: x centred on stir_x, y = 0 at the station bar FRONT face, z = 0 at the bar bottom
  difference() {
    union() {
      translate([-30, ext, -40]) cube([60, 6, 40 + ext + 6 + 34]);   // plate between the bar back face and the spine
      translate([-30, -3, ext]) cube([60, ext + 9, 6]);               // hook over the bar top
      translate([-30, -3, ext - 10]) cube([60, 3, 16]);               // front lip
    }
    for (x=[-20, 20]) translate([x, ext - 1, ext/2]) rotate([-90,0,0]) cylinder(d=m5_d, h=10);   // M5 T-nuts in the bar back slot
    for (z=[-25, ext + 6 + 20]) translate([0, ext - 1, z]) rotate([-90,0,0]) cylinder(d=m5_d, h=10);   // M5 T-nuts in the spine back slot
  }
}
module block_base(h) {   // common footprint: wraps the spine, M5 side bolts into its side slots
  difference() {
    translate([-blk_hw, blk_y0, 0]) rbox([2*blk_hw, blk_y1 - blk_y0, h], r=4);
    translate([0, 0, -50]) spine_hole();
    for (sx=[-1,1]) translate([sx*blk_hw + sx*1, -ext/2, h/2]) rotate([0, sx*-90, 0]) { cylinder(d=m5_d, h=blk_hw); cylinder(d=m5_head, h=blk_hw - ext/2 - 4); }
  }
}
module top_block() {   // z = 0 = block bottom (world top_z0); NEMA17 bolts on top, screw goes down through
  difference() {
    block_base(blk_h);
    for (sx=[-1,1]) translate([sx*rod_dx, rod_ly, -1]) cylinder(d=8.15, h=18 + 1);          // rods, 18 deep from below
    translate([0, rod_ly, -1]) cylinder(d=12, h=blk_h + 2);                                 // screw clearance
    translate([0, rod_ly, blk_h - 2.5]) cylinder(d=22.6, h=3);                              // NEMA17 boss
    for (x=[-1,1], y=[-1,1]) translate([x*15.5, rod_ly + y*15.5, -1]) { cylinder(d=m3_d, h=blk_h + 2); cylinder(d=6.0, h=blk_h - 6); }  // M3 x 10 from below
    translate([0, 0, blk_h - 0.01]) translate([-ext/2 - 0.25, -ext - 0.25, -50]) cube([ext + 0.5, ext + 0.5, 60]);
  }
}
module bottom_block() {   // z = 0 = block bottom (world bot_z0); bushing for the screw end, rod sockets from the top
  difference() {
    block_base(blk_h);
    for (sx=[-1,1]) translate([sx*rod_dx, rod_ly, blk_h - 12]) cylinder(d=8.15, h=13);       // rods, 12 deep from above
    translate([0, rod_ly, blk_h - 15]) cylinder(d=12.1, h=16);                              // 8x12x15 bronze bushing (press)
    translate([0, rod_ly, -1]) cylinder(d=9, h=blk_h);                                      // screw end may poke through
    for (z=[6, 14]) translate([blk_hw - 8, 0, z]) rotate([0,90,0]) cylinder(d=m4_insert_d(), h=9);   // servo bracket: 2 x M4 inserts
  }
}
function m4_insert_d() = 5.6;
module carriage() {   // z = 0 = carriage bottom; local y = 0 at the spine front face
  rz = gb_z0 + 2 - car_z_up;   // gearbox ring bottom (local)
  difference() {
    union() {
      translate([-car_hw, 2, 0]) rbox([2*car_hw, rod_ly + 9.6 - 2, car_h], r=4);
      hull() { translate([-14, rod_ly, rz]) cube([28, 10, 22]); translate([0, spoon_ly, rz]) cylinder(d=33, h=22); }
    }
    for (sx=[-1,1]) translate([sx*rod_dx, rod_ly, -1]) cylinder(d=15.2, h=car_h + 2);          // 2 x LM8UU per rod (press, + zip ties)
    for (sx=[-1,1], z=[12, 37]) translate([sx*rod_dx, rod_ly, z]) difference() { cylinder(d=24, h=4); cylinder(d=19.5, h=4); }   // zip-tie grooves
    translate([0, rod_ly, -1]) cylinder(d=10.6, h=car_h + 2);                                   // T8 nut body
    translate([0, rod_ly, car_h - 3.6]) cylinder(d=22.6, h=4);                                  // nut flange (on top)
    for (a=[0:90:359]) rotate([0,0,0]) translate([0, rod_ly, 0]) rotate(a + 45) translate([8, 0, car_h - 14]) cylinder(d=2.8, h=15);   // M3 into the print
    translate([0, spoon_ly, rz - 1]) cylinder(d=25.3, h=24);                                    // JGA25 gearbox
    translate([-0.8, spoon_ly, rz - 1]) cube([1.6, 30, 24]);                                    // pinch slot
    translate([-10, spoon_ly + 14, rz + 11]) rotate([0,90,0]) cylinder(d=m3_d, h=20);           // pinch screw
  }
}
module servo_bracket() {   // bolts to the +X side of the bottom block; plate carries the MG996R (ears on top, shaft down)
  sx = servo_x - stir_x;  pz = ze - bot_z0;
  difference() {
    union() {
      translate([blk_hw, -6, 0]) cube([6, 28, pz + 6]);                                             // upright beside the block
      translate([blk_hw, -6, pz]) cube([sx + 36 - blk_hw, spoon_ly + 16, 6]);                       // arm
    }
    for (z=[6, 14]) translate([blk_hw - 1, 0, z]) rotate([0,90,0]) cylinder(d=m4_d, h=10);
    translate([sx - 10, spoon_ly - 10.1, pz - 1]) cube([40.9, 20.2, 8]);                             // MG996R body 40.7 x 19.7
    for (x=[sx - 10 - 5, sx - 10 + 40.7 + 5], y=[-5, 5]) translate([x, spoon_ly + y, pz - 1]) cylinder(d=3.2, h=8);
  }
}
module cup() {   // rinse cup, overflow spout drains to the gutter via 6 mm tube
  difference() {
    union() { cylinder(d=cup_d, h=cup_h); translate([cup_d/2 - 3, -5, cup_h - 10]) rotate([0, 0, 0]) cube([14, 10, 8]); }
    translate([0,0,2]) cylinder(d=cup_d - 4, h=cup_h);
    translate([cup_d/2 - 4, -2.5, cup_h - 8]) cube([20, 5, 4]);                 // overflow channel
  }
  translate([cup_d/2 - 1, -4, cup_h - 2]) cube([8, 8, 8]);                     // stem up to the arm
}
module cup_arm() {   // servo horn (centre hole + 2 x M2 on 14 mm) -> cup stem
  difference() {
    hull() { cylinder(d=16, h=4); translate([-(servo_x - stir_x) + cup_d/2 + 3, 0, 0]) cylinder(d=10, h=4); }
    cylinder(d=3.2, h=10, center=true);
    for (x=[-7, 7]) translate([x, 0, -1]) cylinder(d=1.8, h=6);
    translate([-(servo_x - stir_x) + cup_d/2 + 3, 0, -1]) cylinder(d=m3_d, h=6);
  }
}
// ------------------------------------------------------------- world placement
module stir_world(z_mm=0, cup_in=true) {   // z_mm = how far the spoon is lowered (0 = parked)
  color([0.25,0.25,0.28]) translate([stir_x, station_bar_y, xbar_z]) hanger();
  color([0.75,0.77,0.80]) translate([stir_x - ext/2, spine_y0, spine_z0]) cube([ext, ext, spine_len]);          // 2020 spine
  translate([stir_x, spine_y1, 0]) {
    color([0.25,0.25,0.28]) translate([0, 0, top_z0]) top_block();
    color([0.25,0.25,0.28]) translate([0, 0, bot_z0]) bottom_block();
    color([0.85,0.86,0.9]) for (sx=[-1,1]) translate([sx*rod_dx, rod_ly, bot_z0 + 8]) cylinder(d=8, h=rod_len);  // 8 mm rods
    color([0.15,0.15,0.17]) translate([-21, rod_ly - 21, top_z0 + blk_h]) cube([42, 42, 40]);                    // Iverntech NEMA17
    color([0.7,0.6,0.3]) translate([0, rod_ly, top_z0 + blk_h - lead_len]) cylinder(d=8, h=lead_len);           // T8 screw
    color([0.25,0.25,0.28]) translate([0, 0, bot_z0]) servo_bracket();
  }
  translate([0, 0, -z_mm]) {
    color([0.25,0.25,0.28]) translate([stir_x, spine_y1, car_z_up]) carriage();
    color([0.75,0.6,0.2]) translate([stir_x, stir_y, gb_z0]) cylinder(d=25, h=21);          // gearbox
    color([0.7,0.7,0.72]) translate([stir_x, stir_y, gb_z0 + 21]) cylinder(d=24.4, h=31);  // motor
    color([0.6,0.6,0.62]) translate([stir_x, stir_y, spoon_top_up]) cylinder(d=14, h=25);  // 5 mm rigid coupler
    color([0.85,0.86,0.9]) translate([stir_x, stir_y, spoon_up_tip_z]) cylinder(d=5, h=spoon_len);   // 5 mm 304 rod
    color([0.85,0.86,0.9]) translate([stir_x, stir_y, spoon_up_tip_z]) cylinder(d=11, h=4);          // stirring disc
  }
  color([0.1,0.1,0.12]) translate([servo_x - 10, stir_y - 10, ze + 6]) cube([40.7, 19.7, 36]);     // MG996R (upside down)
  translate([servo_x, stir_y, 0]) rotate(cup_in ? 0 : -90) translate([-servo_x, -stir_y, 0]) {
    color([0.2,0.5,0.9]) translate([servo_x, stir_y, cup_z0 + cup_h + 4]) cup_arm();
    color([0.2,0.5,0.9]) translate([stir_x, stir_y, cup_z0]) cup();
  }
}
if (part == "hanger") rotate([-90,0,0]) hanger();
if (part == "top_block") top_block();
if (part == "bottom_block") rotate([180,0,0]) bottom_block();
if (part == "carriage") carriage();
if (part == "servo_bracket") rotate([0,90,0]) servo_bracket();
if (part == "cup") cup();
if (part == "cup_arm") cup_arm();
if (part == "all") stir_world();
