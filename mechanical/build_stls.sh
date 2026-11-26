#!/usr/bin/env bash
# Export every v2.2 printable part to ../stl (needs OpenSCAD >= 2021.01). Runs in parallel.
set -euo pipefail
cd "$(dirname "$0")/scad"
mkdir -p ../stl ../renders
jobs=(
  "pump_bracket.stl:pump_bracket.scad:"
  "pump_bracket_hf.stl:pump_bracket.scad:variant=hf"
  "dispense_head.stl:dispense_head.scad:head"
  "head_rail_arm.stl:dispense_head.scad:rail_arm"
  "bottle_rack.stl:bottle_rack.scad:rack"
  "bottle_rack_key.stl:bottle_rack.scad:key"
  "bottle_stopper.stl:bottle_stopper.scad:"
  "bottle_stopper_hf.stl:bottle_stopper.scad:variant=hf"
  "electronics_box.stl:electronics_box.scad:box"
  "electronics_lid.stl:electronics_box.scad:lid"
  "front_panel.stl:front_panel.scad:panel"
  "qr_retainer.stl:front_panel.scad:retainer"
  "cable_clip_wire.stl:cable_clip.scad:wire"
  "tube_clip.stl:cable_clip.scad:tube"
  "tt_sector.stl:turntable.scad:sector"
  "tt_sector_home.stl:turntable.scad:sector_home"
  "tt_hub_gt2_270.stl:turntable.scad:hub"
  "tt_cap.stl:turntable.scad:cap"
  "tt_idler_post.stl:turntable.scad:idler_post"
  "tt_riser.stl:turntable.scad:riser"
  "tt_motor_mount.stl:turntable.scad:motor_mount"
  "tt_roller.stl:turntable.scad:roller"
  "puck_dish.stl:turntable.scad:puck_dish"
  "puck_foot.stl:turntable.scad:puck_foot"
  "gutter.stl:turntable.scad:gutter"
  "gutter_drain.stl:turntable.scad:gutter_drain"
  "hall_mount.stl:turntable.scad:hall_mount"
  "pour_pad.stl:turntable.scad:pour_pad"
  "pad_spacer.stl:turntable.scad:pad_spacer"
  "pour_base.stl:turntable.scad:pour_base"
  "ir_mount.stl:turntable.scad:ir_mount"
  "ice_hopper.stl:ice.scad:hopper"
  "ice_lid.stl:ice.scad:lid"
  "ice_lid_plug.stl:ice.scad:lid_plug"
  "ice_fill_funnel.stl:ice.scad:fill_funnel"
  "ice_barrel.stl:ice.scad:barrel"
  "ice_auger.stl:ice.scad:auger"
  "ice_yoke.stl:ice.scad:yoke"
  "ice_cell_bracket.stl:ice.scad:cell_bracket"
  "stir_hanger.stl:stir.scad:hanger"
  "stir_top_block.stl:stir.scad:top_block"
  "stir_bottom_block.stl:stir.scad:bottom_block"
  "stir_carriage.stl:stir.scad:carriage"
  "stir_servo_bracket.stl:stir.scad:servo_bracket"
  "rinse_cup.stl:stir.scad:cup"
  "rinse_cup_arm.stl:stir.scad:cup_arm"
)
for j in "${jobs[@]}"; do
  IFS=: read -r out src part <<< "$j"
  args=(-o "../stl/$out")
  if [[ "$part" == *=* ]]; then args+=(-D "${part%%=*}=\"${part#*=}\""); elif [[ -n "$part" ]]; then args+=(-D "part=\"$part\""); fi
  ( openscad "${args[@]}" "$src" > "../stl/${out%.stl}.log" 2>&1 && echo "ok   $out" || echo "FAIL $out" ) &
  while [[ $(jobs -r | wc -l) -ge 6 ]]; do sleep 0.2; done
done
wait
