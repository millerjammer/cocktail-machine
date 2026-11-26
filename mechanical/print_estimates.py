#!/usr/bin/env python3
"""Rough filament + print-time estimates for the K1 Max (PETG, 0.4 mm nozzle).

Model: extruded volume = solid volume x fill factor (walls+infill), at an average
effective flow (incl. travel/accel) of 6.5 mm^3/s for FINE parts (0.4 mm nozzle:
gears, auger, head, pad, clips) and 13 mm^3/s for BULK parts printed with a 0.6 mm
nozzle at 0.28-0.32 mm layers (sectors, gutter, riser, hopper, box, racks).
v2 needs the 0.6 mm nozzle to fit the 3-day plan (it's a 2-minute swap on the K1 Max).
Treat as +/-30 %; slice in Creality Print / OrcaSlicer for real numbers.
"""
import pathlib
from stl_report import stats

PETG_G_CM3 = 1.27
FLOW = 6.5        # mm^3/s effective, 0.4 mm nozzle
FLOW_BULK = 13.0  # mm^3/s effective, 0.6 mm nozzle
BULK = {"tt_riser", "tt_sector", "tt_sector_home", "tt_cap", "puck_dish", "puck_foot", "gutter", "gutter_drain",
        "ice_hopper", "ice_lid", "electronics_box", "electronics_lid", "front_panel", "bottle_rack", "tt_motor_mount",
        "pour_base", "stir_hanger", "stir_top_block", "stir_bottom_block", "head_rail_arm", "ice_yoke", "pump_bracket", "pump_bracket_hf"}
# part: (qty, material, layer, walls, infill, supports, fill_factor, notes, new_in_v2)
PARTS = {
 "tt_hub_gt2_270":   (1, "PETG", 0.12, 5, "40% gyroid", "No", 0.75, "v2.2: 270T GT2 ring - bottom plate on bed, 0.12 layers + 0.4 nozzle for crisp 2 mm-pitch teeth", True),
 "tt_idler_post":    (1, "PETG", 0.20, 4, "100%", "No", 1.00, "v2.2: spacer under the owned toothless idler", True),
 "tt_motor_mount":   (1, "PETG", 0.20, 4, "40% gyroid", "No", 0.70, "Exported plate-down", True),
 "tt_riser":         (1, "PETG", 0.24, 3, "20% grid", "No", 0.60, "", True),
 "tt_roller":        (3, "PETG", 0.20, 4, "40%", "No", 0.75, "", True),
 "tt_sector":        (5, "PETG", 0.20, 4, "25% gyroid", "No", 0.65, "Underside on bed (textured PEI gives grip for pucks)", True),
 "tt_sector_home":   (1, "PETG", 0.20, 4, "25% gyroid", "No", 0.65, "Has the 6x3 magnet pocket; print in a contrasting colour = slot 1", True),
 "tt_cap":           (1, "PETG", 0.20, 3, "15%", "No", 0.55, "Exported top-down", True),
 "puck_dish":        (6, "PETG", 0.20, 4, "30%", "No", 0.80, "Food-adjacent (glass sits on it)", True),
 "puck_foot":        (6, "PETG", 0.20, 4, "30%", "No", 0.75, "M3 x 5.7 inserts at the top", True),
 "gutter":           (5, "PETG", 0.24, 3, "15% grid", "No", 0.70, "Watertight: 3 walls, 5 top/bottom layers, seal laps with food-safe silicone", True),
 "gutter_drain":     (1, "PETG", 0.24, 3, "15% grid", "No", 0.72, "Hose-barb sector", True),
 "hall_mount":       (1, "PETG", 0.20, 3, "40%", "No", 0.75, "", True),
 "pour_pad":         (1, "PETG", 0.16, 4, "50%", "No", 0.85, "Ramps up; sand the top smooth", True),
 "pad_spacer":       (1, "PETG", 0.20, 3, "100%", "No", 1.00, "", True),
 "pour_base":        (1, "PETG", 0.20, 4, "40%", "No", 0.70, "", True),
 "ir_mount":         (3, "PETG", 0.20, 3, "40%", "No", 0.75, "", True),
 "ice_hopper":       (1, "PETG", 0.24, 4, "15% grid", "No", 0.70, "FOOD CONTACT: 4 walls, 5 top/bottom; vase-free", True),
 "ice_lid":          (1, "PETG", 0.20, 3, "20%", "No", 0.70, "Top face on bed; glue 6 mm foam in the pocket", True),
 "ice_lid_plug":     (1, "PETG", 0.20, 3, "20%", "No", 0.80, "v2.1: insulated plug for the lid top-up port; 5 mm foam in its pocket", True),
 "ice_fill_funnel":  (1, "PETG", 0.20, 3, "15%", "No", 0.80, "v2.1 optional: clip-in top-up funnel (nugget ice from a scoop)", True),
 "ice_barrel":       (1, "PETG", 0.20, 4, "30%", "Yes (buildplate only, under chute)", 0.75, "FOOD CONTACT", True),
 "ice_auger":        (1, "PETG", 0.16, 4, "50%", "No (2-start, 60 mm pitch)", 0.85, "FOOD CONTACT; print upright, slow outer walls", True),
 "ice_yoke":         (1, "PETG", 0.20, 4, "50%", "No", 0.80, "", True),
 "ice_cell_bracket": (1, "PETG", 0.20, 5, "60%", "No", 0.85, "", True),
 "stir_hanger":      (1, "PETG", 0.20, 5, "50%", "No", 0.80, "v2.2: hangs the 2020 spine off the station bar", True),
 "stir_top_block":   (1, "PETG", 0.28, 4, "40% gyroid", "No", 0.65, "v2.2: Iverntech NEMA17 + rod tops (0.6 nozzle; ream rod holes 8.0)", True),
 "stir_bottom_block": (1, "PETG", 0.28, 4, "40% gyroid", "No", 0.65, "v2.2: rod sockets + bronze bushing; exported top-down (0.6 nozzle)", True),
 "stir_carriage":    (1, "PETG", 0.16, 5, "60% gyroid", "No", 0.85, "v2.2: 4 x LM8UU press fit + T8 nut + spin-motor ring", True),
 "stir_servo_bracket": (1, "PETG", 0.20, 4, "40%", "No", 0.75, "Exported side-plate-down", True),
 "rinse_cup":        (1, "PETG", 0.20, 4, "100%", "No", 1.00, "Watertight", True),
 "rinse_cup_arm":    (1, "PETG", 0.20, 4, "100%", "No", 1.00, "", True),
 "head_rail_arm":    (1, "PETG", 0.20, 4, "40% gyroid", "No", 0.70, "", True),
 "pump_bracket":     (4, "PETG", 0.20, 4, "40% gyroid", "No", 0.70, "Foot on bed: pumps 5-7 + rinse", False),
 "pump_bracket_hf":  (5, "PETG", 0.20, 4, "40% gyroid", "No", 0.70, "v2.2: Kamoer KPHM400 high-flow pumps 1-4 + 8", True),
 "dispense_head":    (1, "PETG", 0.16, 5, "40% gyroid", "No", 0.75, "v2.2: wider nozzle, 5 x 8 mm + 3 x 5 mm tube channels (reprint)", True),
 "bottle_stopper":   (4, "PETG or TPU 95A", 0.16, 4, "30%", "No", 0.75, "Standard 5 mm tube lines", False),
 "bottle_stopper_hf": (5, "PETG or TPU 95A", 0.16, 4, "30%", "No", 0.75, "v2.2: 8 mm tube (high-flow pumps)", True),
 "electronics_box":  (1, "PETG (ABS ok)", 0.24, 3, "15% grid", "No (bridges <60 mm)", 0.55, "v2 is bigger: reprint", True),
 "electronics_lid":  (1, "PETG (ABS ok)", 0.24, 3, "20% grid", "No", 0.85, "v2 size", True),
 "front_panel":      (1, "PETG / PLA", 0.20, 4, "25% gyroid", "No", 0.70, "Same as v1", False),
 "qr_retainer":      (1, "PETG", 0.20, 3, "100%", "No", 0.95, "Same as v1", False),
 "bottle_rack":      (5, "PETG / PLA", 0.24, 3, "15% grid", "No", 0.60, "v1 had 4: print 1 more", False),
 "bottle_rack_key":  (4, "PETG", 0.20, 3, "100%", "No", 1.00, "Optional", False),
 "cable_clip_wire":  (30, "PETG", 0.16, 3, "100%", "No", 1.00, "", False),
 "tube_clip":        (16, "PETG", 0.16, 3, "100%", "No", 1.00, "", False),
}
PLATES = [
 ("1 - Drive (critical path)", "tt_hub_gt2_270, tt_motor_mount, tt_idler_post", ["tt_hub_gt2_270", "tt_motor_mount", "tt_idler_post"]),
 ("2 - Base + pour scale", "tt_riser, 3x tt_roller, hall_mount, pour_base, pour_pad, pad_spacer", ["tt_riser"] + ["tt_roller"]*3 + ["hall_mount", "pour_base", "pour_pad", "pad_spacer"]),
 ("3 - Sectors A", "tt_sector_home + tt_sector (nested head-to-tail), 2x puck_dish, 2x puck_foot", ["tt_sector_home", "tt_sector"] + ["puck_dish"]*2 + ["puck_foot"]*2),
 ("4 - Sectors B", "2x tt_sector, 2x puck_dish, 2x puck_foot", ["tt_sector"]*2 + ["puck_dish"]*2 + ["puck_foot"]*2),
 ("5 - Sectors C", "2x tt_sector, 2x puck_dish, 2x puck_foot, tt_cap", ["tt_sector"]*2 + ["puck_dish"]*2 + ["puck_foot"]*2 + ["tt_cap"]),
 ("6 - Gutter A + ice top-up", "gutter_drain, gutter, 3x ir_mount, ice_lid_plug, ice_fill_funnel", ["gutter_drain", "gutter"] + ["ir_mount"]*3 + ["ice_lid_plug", "ice_fill_funnel"]),
 ("7 - Gutter B", "2x gutter", ["gutter"]*2),
 ("8 - Gutter C", "2x gutter", ["gutter"]*2),
 ("9 - Ice hopper", "ice_hopper, ice_lid", ["ice_hopper", "ice_lid"]),
 ("10 - Ice drive", "ice_barrel, ice_auger, ice_yoke, ice_cell_bracket", ["ice_barrel", "ice_auger", "ice_yoke", "ice_cell_bracket"]),
 ("11 - Stir lift", "stir_hanger, stir_top_block, stir_bottom_block, stir_carriage, stir_servo_bracket, rinse_cup, rinse_cup_arm",
  ["stir_hanger", "stir_top_block", "stir_bottom_block", "stir_carriage", "stir_servo_bracket", "rinse_cup", "rinse_cup_arm"]),
 ("12 - Pumps + head + small parts", "4x pump_bracket, 5x pump_bracket_hf, dispense_head, head_rail_arm, 4x bottle_stopper, 5x bottle_stopper_hf, 30x wire clip, 16x tube clip",
  ["pump_bracket"]*4 + ["pump_bracket_hf"]*5 + ["dispense_head", "head_rail_arm"] + ["bottle_stopper"]*4 + ["bottle_stopper_hf"]*5 + ["cable_clip_wire"]*30 + ["tube_clip"]*16),
 ("13 - Electronics box", "electronics_box", ["electronics_box"]),
 ("14 - Lid + panel", "electronics_lid, front_panel, qr_retainer", ["electronics_lid", "front_panel", "qr_retainer"]),
 ("15 - Bottle racks A", "2x bottle_rack", ["bottle_rack"]*2),
 ("16 - Bottle racks B", "2x bottle_rack", ["bottle_rack"]*2),
 ("17 - Bottle rack C", "bottle_rack, 4x key", ["bottle_rack"] + ["bottle_rack_key"]*4),
]
def est(name):
    (x, y, z), cm3, _ = stats(pathlib.Path(__file__).parent / "stl" / f"{name}.stl")
    ff = PARTS[name][6]
    vol = cm3 * ff
    return (x, y, z), vol * PETG_G_CM3, vol * 1000 / (FLOW_BULK if name in BULK else FLOW) / 3600

def main():
    out = ["| Part (STL) | Qty | Size mm (X x Y x Z) | Material | Layer | Walls | Infill | Supports | g each | h each | Notes |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    tg = th = 0.0
    for name, (qty, mat, layer, walls, infill, sup, ff, notes, _new) in PARTS.items():
        (x, y, z), g, h = est(name)
        tg += g * qty; th += h * qty
        out.append(f"| `{name}.stl` | {qty} | {x:.0f} x {y:.0f} x {z:.0f} | {mat} | {layer} | {walls} | {infill} | {sup} | {g:.0f} | {h:.2f} | {notes} |")
    out.append(f"| **Total** | | | | | | | | **{tg:.0f} g** | **{th:.1f} h** | ~{tg/1000:.1f} kg filament |")
    out += ["", "**Plate plan (K1 Max, 300 x 300 mm)** - plate time includes ~10 min heat/level/purge each.", "",
            "| Plate | Contents | Est. time |", "|---|---|---|"]
    tp = 0.0
    for title, desc, parts in PLATES:
        h = sum(est(p)[2] for p in parts) + 1 / 6
        tp += h
        out.append(f"| {title} | {desc} | {h:.1f} h |")
    out.append(f"| **All plates** | | **{tp:.1f} h** |")
    # upgrading an existing v1 build: only the v2-new parts plus the extra pump bracket / stopper / rack
    extra = {"bottle_rack": 1, "cable_clip_wire": 10, "tube_clip": 4}   # v1's 8 brackets/stoppers cover the 4 standard lines
    ug = ugh = 0.0
    for name, spec in PARTS.items():
        q = spec[0] if spec[8] else extra.get(name, 0)
        _, g, h = est(name); ug += g*q; ugh += h*q
    out.append("")
    out.append(f"**Upgrading an existing v1 machine** (reuse 4 of the v1 pump brackets and stoppers, the 4 racks and the panel; "
               "v2.2 reprints the dispense head and adds 5 high-flow brackets/stoppers): "
               f"~{ug:.0f} g, ~{ugh:.1f} h of printing (+ ~10 min per plate).")
    print("\n".join(out))
    return tg, th, tp

if __name__ == "__main__":
    main()
