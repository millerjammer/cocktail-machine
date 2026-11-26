#!/usr/bin/env python3
"""Run every OpenSCAD clearance check (scad/check.scad) and report PASS (empty intersection) / FAIL."""
import concurrent.futures as cf, pathlib, subprocess, sys, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent
CHECKS = ["bottles_frame", "glass_sweep", "table_sweep", "foot_sweep", "hub_sweep",
          "ice_vs_rest", "ice_fill_access", "stir_vs_rest", "stir_cup_vs_glass", "spoon_down_vs_puck", "belt_vs_static", "drive_vs_feet", "under_vs_gutter"]

def run(name):
    out = pathlib.Path(tempfile.gettempdir()) / f"check_{name}.stl"
    out.unlink(missing_ok=True)
    t0 = time.time()
    p = subprocess.run(["openscad", "-o", str(out), "-D", f'check="{name}"', str(HERE / "scad" / "check.scad")],
                       capture_output=True, text=True, timeout=3600)
    log = p.stdout + p.stderr
    empty = "Current top level object is empty" in log or (out.exists() and out.stat().st_size < 200)
    vol, status = "", "PASS"
    if not empty and out.exists():
        sys.path.insert(0, str(HERE)); from stl_report import stats
        (x, y, z), cm3, _ = stats(out)
        mm3 = cm3 * 1000
        vol = f"overlap bbox {x:.1f}x{y:.1f}x{z:.1f} mm, {mm3:.0f} mm^3"
        # bolted-together faces (bracket on rail, hub on bearing) give zero-volume contact: that's fine
        status = "PASS (face contact only: " + vol + ")" if mm3 < 1.0 else "FAIL " + vol
    elif not empty:
        status = "FAIL (no output: see log)"
    return name, status, time.time() - t0, log

if __name__ == "__main__":
    names = sys.argv[1:] or CHECKS
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        res = list(ex.map(run, names))
    for name, status, dt, log in res:
        print(f"{status[:4]}  {name:<20} {dt:6.1f}s  {status[4:].strip()}")
    sys.exit(0 if all(r[1].startswith("PASS") for r in res) else 1)
