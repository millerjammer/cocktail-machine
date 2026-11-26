// Clearance checks: each `check` renders the INTERSECTION of two groups of parts.
// An EMPTY result = no collision.  Run all of them with ../check_clearance.py
include <params.scad>
use <assembly.scad>
use <turntable.scad>
use <ice.scad>
use <stir.scad>
check = "bottles_frame";

module ring(r0, r1, z0, z1) { translate([tt_cx, tt_cy, z0]) rotate_extrude($fn=180) translate([r0, 0]) square([r1 - r0, z1 - z0]); }
module glass_sweep() {   // every glass (max 90 x 145) + puck dish, all the way round
  ring(tt_rg - glass_max_d/2, tt_rg + glass_max_d/2, glass_z, sweep_top);
  ring(tt_rg - puck_d/2, tt_rg + puck_d/2, puck_seat_z, glass_z);
}
module table_sweep() { ring(0.01, tt_ro + 0.5, tt_z, tt_z + tt_t_in + boss_h + 0.5); }
module foot_sweep()  { ring(tt_rg - puck_foot_d/2 - 0.5, tt_rg + puck_foot_d/2 + 0.5, tt_z - puck_foot_drop - 0.3, tt_z); }
module hub_sweep()   { ring(0.01, hub_ro + 0.5, hub_z0, tt_z); }
module stir_all_positions() { stir_world(0, true); stir_world(95, false); stir_world(stir_depth, false); }
module above_static() { head_assy(); ice_module_world(); ice_cell_world(); stir_world(0, true); stir_world(0, false); ir_sensors(); frame(); pumps(); }

if (check == "bottles_frame")    intersection() { bottles(); union() { frame(); pumps(); deck(); ebox(); } }
if (check == "glass_sweep")      intersection() { glass_sweep(); above_static(); }
if (check == "table_sweep")      intersection() { table_sweep(); union() { gutters(); ir_sensors(); under_static(); head_assy(); ice_module_world(); stir_world(0, true); } }
if (check == "foot_sweep")       intersection() { foot_sweep(); union() { under_static(with_pad=false); gutters(); } }
if (check == "hub_sweep")        intersection() { hub_sweep(); under_static(with_belt=false); }
if (check == "belt_vs_static")   intersection() { translate([tt_cx, tt_cy, 0]) rotate(motor_ang) translate([g_cd, 0, belt_zc]) belt_loop_vis();
                                                  union() { translate([tt_cx, tt_cy, deck_z]) riser(); lazy_susan(); gutters(); ir_sensors(); } }
if (check == "under_vs_gutter")  intersection() { under_static(); gutters(); }
if (check == "drive_vs_feet")    intersection() { foot_sweep(); under_static(with_pad=false); }
if (check == "ice_vs_rest")      intersection() { union() { ice_module_world(); ice_cell_world(); }
                                                  union() { stir_all_positions(); head_assy(); pumps(); gutters(); turntable_rot(0); ir_sensors(); frame(); } }
if (check == "ice_fill_access")  intersection() { ice_fill_access_world();
                                                  union() { ice_cell_world(); translate([ice_cell_x, ice_y0, hop_z0]) yoke(); stir_all_positions(); head_assy(); pumps(); frame(); } }
if (check == "stir_vs_rest")     intersection() { stir_all_positions(); union() { head_assy(); pumps(); gutters(); turntable_rot(0); ir_sensors(); frame(); } }
if (check == "stir_cup_vs_glass") intersection() { union() { stir_world(0, true); stir_world(0, false); } glass_sweep(); }
if (check == "spoon_down_vs_puck") intersection() { stir_world(stir_depth, false); turntable_rot(0); }
