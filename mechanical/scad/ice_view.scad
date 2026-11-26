// v2.1 render helper: ice station close-up with the clip-in fill funnel fitted (render.sh -> renders/ice_station_fill.png)
include <params.scad>
use <assembly.scad>
use <ice.scad>
frame();
ice_module_world(with_ice=true, with_funnel=true);
ice_cell_world();
