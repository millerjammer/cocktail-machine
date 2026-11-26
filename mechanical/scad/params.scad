// ===================================================================
//  Cocktail machine - shared parameters (all mm).  MEASURE YOUR PARTS
//  and adjust here before printing; every part is parametric.
// ===================================================================
$fn = 64;
clr      = 0.3;      // general print clearance (K1 Max, PETG)

// --- 2020 extrusion frame --------------------------------------------
ext      = 20;       // profile size
slot_w   = 6.2;      // 2020 slot opening (B-type 6 mm slot)
m5_d     = 5.4;      // M5 clearance (2020 T-nuts are M5)
m5_head  = 9.8;      // M5 button/socket head clearance
// v2 frame: 10 x 500 mm + 4 x 450 mm extrusions, NO cutting:
//   4 uprights 500 + 4 X rails 500 (top/bottom, front/back) + 4 Y rails 450 (between X rails)
//   + 2 cross rails 500 lying ON the top Y rails (station bar, pump rail 2) + 1 drop rail 300
frame_w  = 500;      // X
frame_d  = 490;      // Y: 450 Y rails + 2 x 20
frame_h  = 540;      // Z: 500 uprights + 2 x 20
xbar_z   = frame_h;  // cross rails sit on top of the top Y rails: z 540..560
station_bar_y = 230; // front face of the station bar (ice + stir modules hang off its BACK face)
pump_rail2_y  = 380; // front face of pump rail 2
deck_t   = 6.35;     // 1/4" HDPE deck lying on the bottom rails
deck_z   = ext + deck_t;   // = 26.35, top of deck

// --- metric hardware --------------------------------------------------
m3_d     = 3.4;      // M3 clearance
m3_insert_d = 4.0;   // M3 heat-set insert hole (M3 x 5.7 x 4.6 OD inserts -> 4.0 hole)
m3_insert_h = 6;
m25_insert_d = 3.2;  // M2.5 heat-set insert (Raspberry Pi standoffs)
m4_d     = 4.4;

// --- silicone tubing --------------------------------------------------
tube_od  = 5.0;      // 3 mm ID x 5 mm OD food-grade silicone (match your pump!)
tube_hole = tube_od + 0.4;
// v2.2 high-flow lines (Kamoer KPHM400, B25 BPT 4.8 x 8 mm): pumps 1-4 and 8
tube_od_hf = 8.0;  tube_hole_hf = tube_od_hf + 0.4;
hf_pumps = [1, 2, 3, 4, 8];
function tube_hole_for(p) = len(search(p, hf_pumps)) > 0 ? tube_hole_hf : tube_hole;

// --- peristaltic pump (typical 12 V "dosing pump", measure yours) -----
pump_motor_d  = 28.0;   // motor can diameter
pump_hole_sp  = 41.0;   // centre distance of the 2 head mounting holes
pump_hole_adj = 4.0;    // +/- slot length to accommodate variants
pump_plate_w  = 64;
pump_plate_h  = 58;
// v2.2 Kamoer KPHM400 (68.6 W x 62.7 H head, brushed motor) - MEASURE: hole spacing differs by batch,
// so the HF bracket has long slots (hf_hole_sp_min..max) and a big motor hole
hf_plate_w = 76;  hf_plate_h = 74;  hf_motor_d = 36;  hf_hole_sp_min = 40;  hf_hole_sp_max = 66;

// --- bar load cell (5 kg, TAL220-style) --------------------------------
lc_len   = 80;  lc_w = 12.7;  lc_h = 12.7;
lc_hole_inset = 5;     // first hole centre from cell end
lc_hole_sp    = 15;    // spacing between the 2 holes at each end
lc_screw_d    = 4.4;   // M4 (if your cell has M5 at one end, use 5.4)

// --- v2 TURNTABLE (all MEASURE FIRST: lazy-susan + glasses) ------------
tt_cx = 250;  tt_cy = 250;   // turntable centre in frame coordinates
tt_n  = 6;                   // slots, 60 deg apart; position 0 = front (-Y), CCW seen from above
tt_rg = 130;                 // glass-centre radius
tt_ro = 185;                 // outer radius of the disc (overhangs the gutter inner wall)
tt_ri = 78;                  // inner radius of the sectors (they bolt onto the hub flange)
tt_z  = 94;                  // underside of the turntable sectors
tt_t_in = 10;                // sector thickness at the hub ...
tt_slope = 1.5;              // ... top slopes this many degrees outward -> water runs to the gutter
function tt_t(r) = tt_t_in - (r - tt_ri) * tan(tt_slope);
function tt_pos(p, r=tt_rg) = [tt_cx + r*cos(-90 + 360/tt_n*p), tt_cy + r*sin(-90 + 360/tt_n*p)];
st_load = 0; st_ice = 2; st_pour = 3; st_stir = 4;   // must match software config carousel.stations

// lazy-susan bearing (6" square, ~8 mm thick). MEASURE hole positions of YOURS.
ls_size = 152;  ls_h = 8;  ls_hole_sq_top = 105;  ls_hole_sq_bot = 128;
riser_h  = 36;               // printed riser under the bearing
hub_z0   = deck_z + riser_h + ls_h;      // ~70.4 bottom of hub
// v2.2 BELT DRIVE: printed 270-tooth GT2 ring on the hub, Jim's 20T GT2 pulley (5 mm bore) on the NEMA17,
// 6 mm GT2 closed loop 600 mm (300T).  13.5:1 -> 200 x 8 (1/8 step) x 13.5 = 21600 steps/rev = 3600 per 60 deg.
gt2_ring_t = 270;  gt2_pul_t = 20;  belt_loop = 600;  belt_w = 6;
gt2_pld   = 0.254;                                   // pitch line offset (belt pitch line -> pulley tip)
gt2_ring_rp = gt2_ring_t * 2 / (2*PI);               // 85.94 pitch radius
gt2_ring_ro = gt2_ring_rp - gt2_pld;                 // 85.69 tooth tip radius
gt2_pul_rp  = gt2_pul_t * 2 / (2*PI);                // 6.37
gt2_extra = 0.15;                                    // groove widening for printing (K1 Max PETG)
belt_zc  = tt_z - 14;          // belt centre plane z 80 (band 77..83); pulley top 85, idler + bolt head < 88.5 (puck feet at 90)
function belt_cd(L, D, d) = let(b = L - PI*(D + d)/2) (b + sqrt(b*b - 2*(D - d)*(D - d))) / 4;
g_cd = belt_cd(belt_loop, 2*gt2_ring_rp, 2*gt2_pul_rp);   // 130.8 motor centre distance (slots +/-4 mm)
hub_ro = 90;                   // hub flange (upper belt guide) = largest rotating radius under the table rim
motor_ang = -120;              // where the NEMA17 sits (deg, frame polar around tt centre)
// owned toothless GT2 idler (20T size, flanged, bearing inside): MEASURE yours
idler_od = 18;  idler_run_d = 12.2;  idler_w = 9;  idler_bore = 5;   // bore 3 -> set 3 (M3 axle) for 3 mm idlers
// anti-tip rim rollers = 3 more of the same idlers on M5 axles (v2.1 used 608 bearings)
roller_r = 168;  roller_angs = [30, 150, 270];   // v2.2: 168 so the roller clears the gutter wall (178) and the puck feet
hall_ang = -75;  hall_r = 168;                   // home sensor (30 deg off a slot, away from puck feet)

// puck (one per slot): dish carries the glass, foot drops through the turntable
puck_d = 100;  puck_foot_d = 60;  puck_foot_drop = 4;   // foot protrudes 4 mm below tt_z
boss_d = 72;   boss_h = 2;   // raised collar round each puck hole: water flows round it, not into it
glass_max_h = 145;  glass_max_d = 90;   // tallest / widest glass the stations clear
function tt_top(r) = tt_z + tt_t(r);
puck_seat_z = tt_top(tt_rg - boss_d/2) + boss_h;   // flat boss top = puck shoulder
glass_z = puck_seat_z + 4;                          // glass base (dish floor)
sweep_top = glass_z + glass_max_h;                  // ~250: everything above the table must clear this
// pour-station lift pad: foot rides up ramps onto a pad on the load cell, lifting the puck 1.5 mm
pad_lift = 1.5;

// gutter ring (stationary, 6 sectors, food-safe silicone at the laps) = drain reservoir
gut_ri = 178;  gut_ro = 215;  gut_wall = 3;
gut_top_in  = tt_z - 3;      // inner wall stays under the disc
gut_top_out = tt_z + 14;     // outer wall rises above the disc rim (splash guard)

// stations above the table
nozzle_z = sweep_top + 14;   // dispense nozzle face & ice chute exit
spoon_len = 190;  spoon_up_tip_z = 315;  stir_depth = 190;   // = config stir.stir_depth_mm -> tip ~15 mm above the glass floor
cup_z0 = 266;  cup_h = 38;  cup_d = 50;                      // rinse cup (servo swing arm)

// --- bottles ----------------------------------------------------------
bottle_d   = 92;      // inner diameter of bottle cradle (most 750 ml: 75-90)
neck_min   = 15.5;    // dip-tube stopper cone: small end
neck_max   = 25;      // large end

// --- Raspberry Pi 4/5 --------------------------------------------------
pi_hole_x  = 58;  pi_hole_y = 49;

// helpers -------------------------------------------------------------
module rbox(size, r=3, center=false) {          // rounded-corner box (XY radius)
  translate(center ? -size/2 : [0,0,0])
  hull() for (x=[r, size[0]-r], y=[r, size[1]-r]) translate([x,y,0]) cylinder(r=r, h=size[2]);
}
module slot(len, d, h) {                         // stadium slot along X, centred
  hull() for (x=[-len/2, len/2]) translate([x,0,0]) cylinder(d=d, h=h);
}
module m5_tnut_holes(h=20, sp=0) {               // 1 or 2 M5 holes for 2020 T-nuts
  for (x = sp==0 ? [0] : [-sp/2, sp/2]) translate([x,0,-1]) cylinder(d=m5_d, h=h+2);
}
module label(txt, size=6, depth=0.6) {
  linear_extrude(depth) text(txt, size=size, font="Liberation Sans:style=Bold", halign="center", valign="center");
}
