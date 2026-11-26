#!/usr/bin/env bash
# Render the v2 assembly views + parts overview to ../renders (OpenSCAD >= 2021.01, headless OK).
set -euo pipefail
cd "$(dirname "$0")"
S=1600,1200
openscad -o renders/assembly.png       --imgsize=$S --camera=330,380,300,62,0,35,2700  -D 'tt_index=0' scad/assembly.scad &
openscad -o renders/assembly_front.png --imgsize=$S --camera=330,380,330,88,0,0,2300   scad/assembly.scad &
openscad -o renders/assembly_back.png  --imgsize=$S --camera=330,400,330,80,0,180,2500 scad/assembly.scad &
openscad -o renders/assembly_top.png   --imgsize=$S --camera=330,420,0,0,0,0,2600      scad/assembly.scad &
openscad -o renders/assembly_stir_down.png --imgsize=$S --camera=200,300,300,70,0,-35,1500 -D 'stir_z=190' -D 'cup_in=false' scad/assembly.scad &
openscad -o renders/v22_stir_lift.png  --imgsize=$S --camera=140,300,450,70,0,-35,800 scad/assembly.scad &
openscad -o renders/v22_belt_drive.png --imgsize=$S --camera=215,180,80,50,0,-100,450 -D 'view="under"' scad/assembly.scad &
openscad -o renders/v22_gt2_ring_closeup.png --imgsize=$S --camera=112,-10,0,86,0,10 -D 'part="hub"' scad/turntable.scad &
openscad -o renders/ice_station_fill.png --imgsize=$S --camera=410,300,460,58,0,-30,900 scad/ice_view.scad &
wait
python3 make_parts_plate.py && openscad -o renders/parts_plate.png --imgsize=$S --camera=0,0,0,35,0,0,1 --viewall --autocenter scad/parts_plate.scad || true
