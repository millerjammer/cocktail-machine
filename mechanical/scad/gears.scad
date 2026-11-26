// Involute spur gears (2D + extruded).  m = module, z = teeth, 20 deg pressure angle.
// bl = backlash (mm of tooth thickness removed at the pitch circle) - 0.15 suits PETG on a K1 Max.
function _inv(a) = tan(a) - a*PI/180;
module gear2d(m, z, pa=20, bl=0.15, steps=8) {
  rp = m*z/2; rb = rp*cos(pa); ra = rp + m; rf = rp - 1.25*m;
  r0 = max(rb, rf + 0.01);
  rs = [for (i=[0:steps]) r0 + (ra - r0)*i/steps];
  ha = [for (r=rs) (PI/(2*z) - bl/(2*rp) + _inv(pa) - _inv(acos(rb/r))) * 180/PI];
  union() {
    circle(r=rf + 0.05, $fn=z*4);
    for (k=[0:z-1]) rotate(k*360/z) polygon(concat(
      [[ (rf-0.5)*cos(-ha[0]), (rf-0.5)*sin(-ha[0]) ]],
      [for (i=[0:steps]) [rs[i]*cos(-ha[i]), rs[i]*sin(-ha[i])]],
      [for (i=[steps:-1:0]) [rs[i]*cos(ha[i]), rs[i]*sin(ha[i])]],
      [[ (rf-0.5)*cos(ha[0]), (rf-0.5)*sin(ha[0]) ]]));
  }
}
module spur(m, z, h, bl=0.15) { linear_extrude(h, convexity=4) gear2d(m, z, bl=bl); }
function gear_ra(m, z) = m*z/2 + m;
