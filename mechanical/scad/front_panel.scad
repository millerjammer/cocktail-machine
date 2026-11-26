// Front panel: QR-code window (90 x 90 mm card behind 100 x 100 mm clear acrylic),
// 22 mm e-stop, 16 mm illuminated POUR button. Bolts to the front face of the
// front-left upright with 3 x M5 T-nuts.  part = "panel" | "retainer"
include <params.scad>
part = "panel";

pw = 130; ph = 280; t = 4;
qr_win = 84; qr_pocket = 101; qr_depth = 2 + 1 + 0.4;   // 2 mm acrylic + card + clearance
qr_cy = ph - 80;

module panel() {
  difference() {
    union() {
      rbox([pw, ph, t], r=8);
      // back ribs for stiffness (panel cantilevers 110 mm past the upright)
      for (y=[10, ph/2, ph - 14]) translate([8, y, t]) cube([pw - 28, 4, 6]);
      // back frame around the QR pocket
      translate([pw/2 - 10 - qr_pocket/2 - 6, qr_cy - qr_pocket/2 - 6, t]) difference() {
        cube([qr_pocket + 12, qr_pocket + 12, qr_depth]); translate([6, 6, -1]) cube([qr_pocket, qr_pocket, qr_depth + 2]); }
    }
    // M5 to upright. Panel x is mirrored when mounted (front face on the bed),
    // so the edge at x = pw is the one that sits on the front-LEFT upright.
    for (y=[30, ph/2, ph - 30]) translate([pw - 10, y, -1]) { cylinder(d=m5_d, h=t + 10); translate([0,0,0]) cylinder(d=m5_head, h=1 + 2); }
    // QR window + pocket (pocket opens toward the back)
    translate([pw/2 - 10, qr_cy, 0]) {
      translate([-qr_win/2, -qr_win/2, -1]) rbox([qr_win, qr_win, t + 2], r=3);
      translate([-qr_pocket/2, -qr_pocket/2, t - 1.2]) cube([qr_pocket, qr_pocket, qr_depth + 2]);
    }
    // retainer screw pilots at the pocket corners
    for (dx=[-1,1], dy=[-1,1]) translate([pw/2 - 10 + dx*(qr_pocket/2 + 3), qr_cy + dy*(qr_pocket/2 + 3), 1.0]) cylinder(d=2.6, h=20);   // M3x8 self-tapping pilot (1 mm front skin)
    // e-stop (22.5) and POUR button (16.2)
    translate([pw/2 - 10, 85, -1]) cylinder(d=22.5, h=t + 10);
    translate([pw/2 - 10, 38, -1]) cylinder(d=16.2, h=t + 10);
    // engraved labels (front face, mirrored text because front is on the bed)
    translate([pw/2 - 10, qr_cy + qr_win/2 + 9, -0.01]) mirror([1,0,0]) label("SCAN TO ORDER", 7);
    translate([pw/2 - 10, 85 + 21, -0.01]) mirror([1,0,0]) label("STOP", 6);
    translate([pw/2 - 10, 38 - 15, -0.01]) mirror([1,0,0]) label("POUR", 6);
  }
}
module retainer() {   // clamps acrylic + card into the pocket
  difference() {
    rbox([qr_pocket + 12, qr_pocket + 12, 2], r=3);
    translate([12, 12, -1]) cube([qr_pocket - 12, qr_pocket - 12, 4]);
    for (dx=[0,1], dy=[0,1]) translate([3 + dx*(qr_pocket + 6), 3 + dy*(qr_pocket + 6), -1]) cylinder(d=m3_d, h=4);
  }
}
if (part == "panel") panel();
if (part == "retainer") retainer();
