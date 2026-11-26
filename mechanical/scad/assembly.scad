// v2 full assembly preview (not for printing).  See ../render.sh for the camera presets.
//   view = "iso" | "front" | "back" | "top" | "under" (v2.2 belt drive close-up, table sectors hidden)
include <params.scad>
use <pump_bracket.scad>
use <dispense_head.scad>
use <bottle_rack.scad>
use <bottle_stopper.scad>
use <electronics_box.scad>
use <front_panel.scad>
use <turntable.scad>
use <ice.scad>
use <stir.scad>

view = "iso";
tt_index = 0;        // turntable index (slot 0 sits at position tt_index)
stir_z = 0;          // spoon lowered by this many mm (0 = parked)
cup_in = true;
show_glasses = true;

alu = [0.75,0.77,0.80]; petg = [0.15,0.15,0.17]; accent = [0.91,0.77,0.42]; hdpe = [0.93,0.93,0.9];

// ------------------------------------------------------------------ frame (2020)
module rail(l, axis) { color(alu) if (axis=="x") cube([l, ext, ext]); else if (axis=="y") cube([ext, l, ext]); else cube([ext, ext, l]); }
module frame() {
  for (z=[0, frame_h - ext]) {
    for (y=[0, frame_d - ext]) translate([0, y, z]) rail(frame_w, "x");
    for (x=[0, frame_w - ext]) translate([x, ext, z]) rail(frame_d - 2*ext, "y");
  }
  for (x=[0, frame_w - ext], y=[0, frame_d - ext]) translate([x, y, ext]) rail(frame_h - 2*ext, "z");
  translate([0, station_bar_y, xbar_z]) rail(frame_w, "x");          // station bar (ice + stir)
  translate([0, pump_rail2_y, xbar_z]) rail(frame_w, "x");           // pump rail 2
  translate([tt_cx - ext/2, frame_d - 2*ext, frame_h - ext - 300]) rail(300, "z");   // drop rail for the head (v2.2: owned 400 cut to 300)
}
module deck() {
  color(hdpe) difference() {
    translate([0, 0, ext]) cube([frame_w, frame_d, deck_t]);
    for (x=[0, frame_w - ext], y=[0, frame_d - ext]) translate([x - 0.5, y - 0.5, ext - 1]) cube([ext + 1, ext + 1, deck_t + 2]);
    translate([tt_cx + g_cd*cos(motor_ang), tt_cy + g_cd*sin(motor_ang), 0]) rotate(motor_ang) translate([-27, -23, ext - 1]) cube([54, 46, deck_t + 2]);   // v2.2: +/-4 mm belt-tension travel
  }
}
// ------------------------------------------------------------------ pumps (6 on the back rail, 3 on rail 2)
module pump_dummy() {
  color([0.2,0.2,0.22]) translate([-16, -24, -16]) cube([32, 24, 32]);
  color([0.6,0.6,0.62]) rotate([-90,0,0]) cylinder(d=pump_motor_d, h=55);
}
module pump_dummy_hf() {   // Kamoer KPHM400: ~68.6 x 62.7 head, ~33 mm brushed motor
  color([0.2,0.2,0.22]) translate([-34.3, -30, -31.35]) cube([68.6, 30, 62.7]);
  color([0.6,0.6,0.62]) rotate([-90,0,0]) cylinder(d=33, h=60);
}
module pump_on_rail(hf=false) {
  if (hf) translate([-hf_plate_w/2, -20.5, 0]) { color(petg) pump_bracket_hf();
    translate([hf_plate_w/2, 0, 5 + hf_plate_h/2 + 2]) pump_dummy_hf(); }
  else translate([-pump_plate_w/2, -20.5, 0]) { color(petg) pump_bracket();
    translate([pump_plate_w/2, 0, 5 + pump_plate_h/2 + 2]) pump_dummy(); } }
back_pump_x = [50, 130, 210, 290, 370, 450];
rail2_pump_x = [250, 330, 410];
function back_pump_out(i) = [back_pump_x[i], frame_d - ext/2 + 20.5 + 24, frame_h + 5 + pump_plate_h/2 + 2];
function rail2_pump_out(i) = [rail2_pump_x[i], pump_rail2_y + ext/2 - 20.5 - 24, xbar_z + ext + 5 + pump_plate_h/2 + 2];
module pumps() {
  for (i=[0:5]) translate([back_pump_x[i], frame_d - ext/2, frame_h]) rotate([0,0,180]) pump_on_rail(hf = i < 4);   // pumps 1-5 + rinse
  for (i=[0:2]) translate([rail2_pump_x[i], pump_rail2_y + ext/2, xbar_z + ext]) pump_on_rail(hf = i == 2);         // pumps 6, 7, 8
}
// ------------------------------------------------------------------ bottles (rear rack, behind the frame)
rack_y0 = frame_d + 50;
rack_rows = [[[-50, rack_y0], [150, rack_y0], [350, rack_y0]], [[50, rack_y0 + 132], [250, rack_y0 + 132]]];
function bottle_pos(i) = let(rk = i < 6 ? rack_rows[0][floor(i/2)] : rack_rows[1][floor((i-6)/2)])
  [rk[0] + 50 + (i % 2)*100, rk[1] + (bottle_d + 20)/2];
module bottles() {
  for (row=rack_rows, p=row) translate([p[0], p[1], 0]) color(petg) rack();
  cols = [[0.9,0.9,0.95],[0.85,0.85,0.9],[0.95,0.95,0.97],[0.8,0.7,0.4],[0.95,0.6,0.2],[0.6,0.85,0.3],[0.95,0.95,0.8],[0.75,0.1,0.15],[0.7,0.85,1]];
  for (i=[0:8]) translate([bottle_pos(i)[0], bottle_pos(i)[1], 2]) {
    color([cols[i][0], cols[i][1], cols[i][2], 0.75]) { cylinder(d=82, h=220); translate([0,0,220]) cylinder(d1=82, d2=30, h=50); translate([0,0,270]) cylinder(d=30, h=40); }
    color(accent) translate([0,0,310]) cylinder(d=26, h=8);
  }
}
// ------------------------------------------------------------------ turntable (rotating)
module turntable_rot(idx=0) {
  translate([tt_cx, tt_cy, 0]) {
    for (k=[0:tt_n-1]) rotate(-90 + 360/tt_n*(k + idx)) {
      color(k == 0 ? [0.85,0.35,0.25] : [0.18,0.18,0.2]) translate([0,0,tt_z]) sector(k == 0);
      color(accent) translate([tt_rg, 0, puck_seat_z]) puck();
    }
    rotate(-90 + 360/tt_n*idx) { color([0.3,0.3,0.33]) translate([0,0,hub_z0]) hub(); color(accent) translate([0,0,tt_z]) cap(); }
  }
}
module glasses(idx=0) {   // demo: glasses on 4 of the 6 slots, as in a 3-drink pipeline + one loading
  fills = [[0.85,0.1,0.3], [0.95,0.85,0.4], [0.9,0.95,0.6], [0.85,0.1,0.3]];
  translate([tt_cx, tt_cy, 0]) for (k=[0:3]) rotate(-90 + 360/tt_n*(k + idx)) translate([tt_rg, 0, glass_z]) {
    color([0.8,0.9,1,0.3]) difference() { cylinder(d=80, h=120); translate([0,0,5]) cylinder(d=74, h=120); }
    if (k > 0) color([fills[k][0], fills[k][1], fills[k][2], 0.8]) translate([0,0,5]) cylinder(d=73.5, h=k == 1 ? 25 : 60);
  }
}
// ------------------------------------------------------------------ static under-table parts
module lazy_susan() { color([0.6,0.6,0.62]) translate([tt_cx - ls_size/2, tt_cy - ls_size/2, deck_z + riser_h]) {
  cube([ls_size, ls_size, 1.5]); translate([0,0,ls_h - 1.5]) cube([ls_size, ls_size, 1.5]);
  translate([ls_size/2, ls_size/2, 0]) difference() { cylinder(d=135, h=ls_h); translate([0,0,-1]) cylinder(d=120, h=ls_h+2); } } }
module under_static(with_pad=true, with_belt=true) {
  translate([tt_cx, tt_cy, 0]) {
    color(petg) translate([0,0,deck_z]) riser();
    rotate(motor_ang) translate([g_cd, 0, 0]) {
      color(petg) translate([0,0,deck_z]) motor_mount();
      color([0.15,0.15,0.17]) translate([-21, -21, 21]) cube([42, 42, 40]);
      color([0.75,0.75,0.78]) translate([0,0,belt_zc - 11]) pulley_vis();                    // owned 20T GT2 pulley
      let(ip = idler_pos()) translate([ip[0], ip[1], 66]) { color(petg) idler_post();
        color([0.75,0.75,0.78]) translate([0,0,belt_zc - idler_w/2 - 66]) idler_vis(); }    // owned toothless idler
      if (with_belt) color([0.12,0.12,0.12]) translate([0,0,belt_zc]) belt_loop_vis();      // 600 mm GT2 loop
    }
    for (a=roller_angs) rotate(a) translate([roller_r, 0, deck_z]) { color(petg) roller();
      color([0.7,0.7,0.72]) translate([0,0,tt_z - 0.5 - idler_od/2 - deck_z]) rotate([0,90,0]) translate([0,0,-idler_w/2]) idler_vis(); }
    color(petg) rotate(hall_ang) translate([hall_r, 0, deck_z]) hall_mount();
    rotate(-90 + 360/tt_n*st_pour) {
      if (with_pad) color([0.85,0.35,0.25]) pour_pad();
      color(petg) translate([0,0,deck_z]) pour_base();
      if (with_pad) color([0.7,0.7,0.72]) translate([tt_rg - lc_w/2, -67.5, tt_z - puck_foot_drop + pad_lift - 6 - 4 - lc_h]) cube([lc_w, lc_len, lc_h]);
    }
  }
  lazy_susan();
}
module gutters() { translate([tt_cx, tt_cy, deck_z]) for (k=[0:tt_n-1]) rotate(k*60) color([0.25,0.45,0.7]) gutter(drain = (k == 1)); }
// ------------------------------------------------------------------ IR glass sensors (A, B, D)
ir_a_mount_ang = -62;
function ir_yaw_a() = let(m = [tt_cx + gut_ro*cos(ir_a_mount_ang), tt_cy + gut_ro*sin(ir_a_mount_ang)], t = tt_pos(st_load),
                          d = atan2(t[1] - m[1], t[0] - m[0])) d - (ir_a_mount_ang + 180);
module ir_sensor_at(a, yaw=0) {
  translate([tt_cx, tt_cy, deck_z]) rotate(a) translate([gut_ro, 0, 0]) {
    color(petg) ir_mount(yaw);
    color([0.1,0.1,0.1]) translate([8, 0, glass_z + 35 - deck_z]) rotate(yaw + 180) translate([-30, 0, 0]) rotate([0,90,0]) cylinder(d=18, h=45);
  }
}
module ir_sensors() {
  ir_sensor_at(ir_a_mount_ang, ir_yaw_a());
  for (p=[st_ice, st_stir]) ir_sensor_at(-90 + 360/tt_n*p);
}
// ------------------------------------------------------------------ dispense head on the drop rail
module head_assy() {
  hz = nozzle_z + 84;   // arm top = flange bottom
  translate([tt_cx, frame_d - 2*ext, hz - 6]) color(petg) rail_arm();
  translate(concat(tt_pos(st_pour), [nozzle_z])) color(accent) head();
}
module tubes() {   // outlet tubes pump -> head (equal length, slack loops not drawn), inlets bottle -> pump
  hz = nozzle_z + 90;  h = tt_pos(st_pour);
  outs = concat([for (i=[0:4]) back_pump_out(i)], [for (i=[0:2]) rail2_pump_out(i)]);
  color([0.95,0.95,0.9]) for (i=[0:7]) let(o = outs[i], a = i*45, t = [h[0] + 15*cos(a), h[1] + 15*sin(a), hz]) {
    hull() { translate(o) sphere(d=5, $fn=8); translate([o[0], o[1], o[2] + 30]) sphere(d=5, $fn=8); }
    hull() { translate([o[0], o[1], o[2] + 30]) sphere(d=5, $fn=8); translate([t[0], t[1], t[2] + 60]) sphere(d=5, $fn=8); }
    hull() { translate([t[0], t[1], t[2] + 60]) sphere(d=5, $fn=8); translate(t) sphere(d=5, $fn=8); }
  }
  color([0.95,0.95,0.9,0.8]) for (i=[0:5]) let(o = back_pump_out(i), b = bottle_pos(i < 5 ? i : 8)) {
    hull() { translate(o) sphere(d=5, $fn=8); translate([b[0], b[1], 330]) sphere(d=5, $fn=8); } }
}
// ------------------------------------------------------------------ electronics + panel
module ebox() { translate([frame_w, 155, 0]) { color(petg) box(); translate([0,0,65.01]) color([0.25,0.25,0.28]) lid(); } }
module panel_assy() {
  translate([0, -4, 30]) multmatrix([[-1,0,0,130],[0,0,1,0],[0,1,0,0],[0,0,0,1]]) color(accent) panel();
  color([0.9,0.1,0.1]) translate([130 - 55, -4, 30 + 85]) rotate([90,0,0]) cylinder(d=40, h=20);
  color([0.1,0.6,0.3]) translate([130 - 55, -4, 30 + 38]) rotate([90,0,0]) cylinder(d=18, h=6);
}
// ------------------------------------------------------------------ scene
module machine() {
  frame(); deck(); pumps(); under_static(); gutters(); turntable_rot(tt_index);
  if (show_glasses) glasses(tt_index);
  ir_sensors(); head_assy(); tubes();
  ice_module_world(); ice_cell_world();
  stir_world(stir_z, cup_in);
  ebox(); panel_assy(); bottles();
}
module under_view() {   // v2.2 belt drive close-up: table sectors + pucks hidden, hub + belt + rollers visible
  deck(); under_static(); gutters();
  translate([tt_cx, tt_cy, 0]) color([0.3,0.3,0.33]) translate([0,0,hub_z0]) hub();
  // pucks and table sectors omitted so the belt, pulley, idler and rollers are visible
}
if (view == "under") under_view();
else if (view != "none") machine();
