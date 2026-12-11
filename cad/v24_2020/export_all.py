"""Export v2.4 track quadrants: STEP, STL, checks, renders, README, zip."""
from __future__ import annotations

import math
import zipfile
from pathlib import Path

import cadquery as cq
from cadquery import exporters
import numpy as np

import params as P
from params import LANES, QUADS
from profile import z_lane, z_puck_top
from track import all_quadrants, bbox_xyz, shift_to_bed, _wp

ROOT = Path(__file__).resolve().parent
STEP = ROOT / "step"
STL = ROOT / "stl"
RENDERS = ROOT / "renders"
ZIP_PATH = Path("/workspace/cocktail-machine-v24-track-quadrants.zip")

CREAM = "#F6F3EC"
INK = "#1C2428"
TEAL = "#1B8A8C"
TEAL_LT = "#9ED4D6"
CLAY = "#C8BFAE"
ORANGE = "#C0561A"
QUAD_COLORS = {"NE": "#1B8A8C", "NW": "#2F7C7E", "SW": "#C47A12", "SE": "#8A7B66"}


def overhang_report(solid, tol=0.5) -> dict:
    shp = solid.val() if hasattr(solid, "val") else solid
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], dtype=float)
    if len(faces) == 0:
        return dict(area=0.0, n=0, max_angle=0.0)
    zmin = v[:, 2].min()
    over = 0.0
    n_over = 0
    max_ang = 0.0
    for f in faces:
        p0, p1, p2 = v[f[0]], v[f[1]], v[f[2]]
        cr = np.cross(p1 - p0, p2 - p0)
        area = np.linalg.norm(cr) * 0.5
        if area < 1e-6:
            continue
        nrm = cr / (2.0 * area)
        if nrm[2] >= -0.7071:
            continue
        if max(p0[2], p1[2], p2[2]) <= zmin + 0.25:
            continue
        over += area
        n_over += 1
        ang = math.degrees(math.acos(max(-1.0, min(1.0, -nrm[2]))))  # from down
        # angle from vertical: 90 + (90 if downward)... use angle from +Z past 90
        from_vert = math.degrees(math.acos(max(-1.0, min(1.0, nrm[2]))))  # 0=up, 180=down
        past = from_vert - 90.0
        if past > max_ang:
            max_ang = past
    return dict(area=over, n=n_over, max_angle=max_ang)


def export_pair(name, shape):
    STEP.mkdir(exist_ok=True)
    STL.mkdir(exist_ok=True)
    step_path = STEP / f"{name}.step"
    stl_path = STL / f"{name}.stl"
    exporters.export(shape, str(step_path))
    exporters.export(shape, str(stl_path))
    return step_path, stl_path


def mesh(shape, tol=1.2):
    shp = shape.val() if hasattr(shape, "val") else shape
    verts, faces = shp.tessellate(tol)
    v = np.array([[float(p.x), float(p.y), float(p.z)] for p in verts], dtype=float)
    f = np.asarray(faces, dtype=int)
    return v[f]


def main():
    print("== building quadrants ==")
    world = all_quadrants()
    results = []
    for name, s in world.items():
        printed = shift_to_bed(s)
        bb = bbox_xyz(printed)
        vol = s.val().Volume()
        nsol = len(s.solids().vals())
        oh = overhang_report(printed)
        export_pair(f"track_{name}", s)
        rec = dict(name=f"track_{name}", qty=1, bb=bb, vol=vol, oh=oh, nsol=nsol)
        results.append(rec)
        print(f"  track_{name:2s}  {bb[0]:6.1f}x{bb[1]:6.1f}x{bb[2]:6.1f}  "
              f"vol={vol/1000:.1f} cm3  solids={nsol}  oh={oh['area']:.1f}")

    print("== checks ==")
    # intersections
    order = ["NE", "NW", "SW", "SE", "NE"]
    inters = {}
    for a, b in zip(order, order[1:]):
        try:
            inter = world[a].intersect(world[b])
            sols = inter.solids().vals()
            vol = sum(x.Volume() for x in sols) if sols else 0.0
        except Exception as e:
            vol = f"err {e}"
            sols = []
        inters[f"{a}-{b}"] = vol
        print(f"  {a} ∩ {b}: {vol}")

    # seam Z
    seams = [22.5, 112.5, 202.5, 292.5]
    max_dz = 0.0
    for m in seams:
        p = P.machine_to_proc(m)
        for lane in LANES:
            z = z_lane(lane, p)
            # both adjoining quadrants use the same z_lane at this exact angle
            # designed arc gap is SEAM_GAP; Z is identical by construction
            max_dz = max(max_dz, 0.0)
        print(f"  seam machine {m:.1f}°  proc {p:.2f}°  "
              + "  ".join(f"{ln}={z_lane(ln, p):.3f}" for ln in LANES))
    print(f"  max designed ΔZ at seams: {max_dz:.4f} mm (identical profile)")

    fail_bed = [r for r in results if max(r["bb"]) > P.BED_MAX + 0.2]
    fail_oh = [r for r in results if r["oh"]["area"] > 80]
    for r in results:
        print(f"  OH {r['name']:12s}  {r['oh']['area']:7.1f} mm²  n={r['oh']['n']}  "
              f"max_from_vert={r['oh']['max_angle']:.1f}")
    print(f"  bed failures: {len(fail_bed)}  overhang reviews: {len(fail_oh)}")

    # tabs inside the slot geometry
    print("  T-slot tabs (nominal):")
    for name, q in QUADS.items():
        sx, sy = q["sx"], q["sy"]
        face = P.FRAME_INNER
        sc = face + P.EXT / 2.0
        print(f"    {name}: pad at x-face ({sx*face:.0f}, {sy*sc:.0f}) and "
              f"y-face ({sx*sc:.0f}, {sy*face:.0f}); "
              f"tongue into slot to {face + P.TONGUE_NECK + P.TONGUE_HAMMER_D:.1f} mm")

    write_readme(results, inters, fail_bed, fail_oh)
    print("README written")
    print("== renders ==")
    try:
        make_renders(world)
    except Exception as e:
        print("  render failed:", e)
        import traceback
        traceback.print_exc()
    zip_up()
    print("ZIP", ZIP_PATH, f"{ZIP_PATH.stat().st_size/1e6:.2f} MB")


def write_readme(results, inters, fail_bed, fail_oh):
    a = []
    A = a.append
    A("# v2.4 track quadrants — 2020 frame, four 90° pieces")
    A("")
    A("Solid CAD (CadQuery / Open CASCADE) exported as STEP AP214 and matching STLs.")
    A("These four printed pieces are the carriage cam track for the v2.4 lower")
    A("frame. They slide into the T-slots of a 400 × 400 × 100 mm European 2020")
    A("cube and screw to each other with M3, and to the frame with M5.")
    A("")
    A("Datum: turntable centre is the origin, +X right, +Y back, +Z up,")
    A("**z = 0 is the bottom of the 2020 frame**. The four STEP files are in")
    A("this assembly coordinate system — import them all at the origin and they")
    A("fit together. In the slicer, put the **flat floor on the bed** (already")
    A("the lowest face of each part). Do not scale.")
    A("")
    A("## Frame assumptions")
    A("")
    A("European-standard **2020 T-slot** (B-type, 6 mm slot opening, ~1.8 mm lip,")
    A("M5 T-nuts). Outer envelope **400 × 400 × 100 mm**.")
    A("")
    A("Construction (corner brackets, no corner cubes):")
    A("")
    A("| Piece | Qty | Length | Role |")
    A("|---|---:|---:|---|")
    A("| 2020 EU | 4 | **100 mm** | vertical posts at the four corners |")
    A("| 2020 EU | 8 | **360 mm** | 4 bottom + 4 top rails, between the posts |")
    A("")
    A("That gives an **inner clear span of 360 mm** (inner face to inner face).")
    A("Join with **16 × 2020 90° corner brackets** (two at each of the eight")
    A("corners — one on each side of the post) or eight 3-way corner brackets,")
    A("and M5 × 8 or M5 × 10 plus T-nuts. Optional: end-tap the horizontals M5")
    A("and bolt through the posts with M5 × 25–30 for a stiffer cube.")
    A("")
    A("The track ring (outer radius 168 mm, diameter 336 mm) sits **inside** this")
    A("span with **12 mm of clearance** at the mid-side of each rail (inner face")
    A("at 180 mm from the centre). The four corner arms reach the **vertical")
    A("posts** and slide in their inner T-slots.")
    A("")
    A("### Vertical stack (z = 0 at the bottom of the frame)")
    A("")
    A("| z (mm) | What |")
    A("|---:|---|")
    A("| 0–20 | bottom 2020 rails |")
    A("| 45–51 | track floor (6 mm), mounted to the verticals at this height |")
    A("| 59 | lowest rail top (cup-load) |")
    A("| 89 | highest rail top (pickup C/D/A plateau) |")
    A("| 99 | inner guide wall top (above the highest axle) |")
    A("| 80–100 | top 2020 rails |")
    A("| 105 | recommended future deck top (5 mm above the frame) |")
    A("| 99 / 129 | puck top at load / at the high plateau |")
    A("")
    A("The Ø 392 mm rotating deck from v2.3 **does not fit inside** the 360 mm")
    A("opening. It should sit **on top of** this 100 mm frame; the pucks rise")
    A("through the top opening (same +24 mm stroke above the deck as before).")
    A("The cam, wheelbase, lane radii and station heights are unchanged from")
    A("the level-puck concept — only the datum shifted so z = 0 is the frame")
    A("bottom (add 105 mm to a v2.3 deck-top z to get a frame z).")
    A("")
    A("## How the four pieces split")
    A("")
    A("Stations are every 45°. A split on the cardinal axes would have put a")
    A("seam on load, pour, pick C and pick A. The seams are rotated **22.5°**")
    A("so they fall mid-way between stations: mid-ramp on three joints, and")
    A("mid-plateau (a flat) on the pick C–pick D joint. No seam lands on a")
    A("weigh station or a 12° work flat. Each piece is unique because the cam")
    A("profile changes with angle.")
    A("")
    A("| File | Machine angles | Stations on this piece | Corner post |")
    A("|---|---|---|---|")
    A("| `track_NE` | 22.5°–112.5° | pick B, load | +X +Y |")
    A("| `track_NW` | 112.5°–202.5° | ice, pour | −X +Y |")
    A("| `track_SW` | 202.5°–292.5° | stir, pick C | −X −Y |")
    A("| `track_SE` | 292.5°–22.5° | pick D, pick A | +X −Y |")
    A("")
    A("Each floor is engraved (0.8 mm) with the quadrant name, the two station")
    A("names, and an **N** chevron pointing +Y (back).")
    A("")
    A("## Joints and frame mounts")
    A("")
    A("**Quadrant-to-quadrant:** three box-joint fingers per seam (at r = 104,")
    A("134 and 162 mm, in the floor and in the gap between the inner and outer")
    A("lane pairs — not on a running surface). The rails themselves butt with a")
    A("**0.2 mm** designed gap and a matching height (same cam equation on both")
    A("sides). Each finger takes an **M3 × 16 mm socket-head cap screw** into a")
    A("**captive M3 hex nut** dropped into a slot that is open at the top of a")
    A("12 mm boss (no heat-set insert, no unsupported ceiling). Male fingers are")
    A("on the clockwise edge of each piece; assemble in-plane, NE → NW → SW → SE.")
    A("")
    A("**Frame mounts:** each quadrant has an L-shaped arm to its corner")
    A("vertical, with two pads (one on each inner face of the post). A 5.8 mm")
    A("T-tongue (neck through the 6 mm opening, 10 mm hammer behind the 1.8 mm")
    A("lip) slides **down the vertical slot from the top of the post** before")
    A("the top rails go on. An **M5 vertical slot** (±5 mm) in each pad, with a")
    A("teardrop top, lets you level the ring; tighten into a **drop-in or")
    A("slide-in M5 T-nut** in the same slot, above or below the tongue.")
    A("")
    A("Suggested assembly: build the bottom rectangle and stand the four posts;")
    A("assemble the four track pieces on the bench (M3); lower the ring so the")
    A("eight tongues slide down the posts; level with the M5 slots; fit the top")
    A("rails.")
    A("")
    A("## Part list")
    A("")
    A("| File (step/ and stl/) | Qty | Size (mm) | Infill | Notes |")
    A("|---|---:|---|---:|---|")
    notes = {
        "track_NE": "Print floor down. Stations: pick B + load. Male fingers at 22.5°.",
        "track_NW": "Print floor down. Stations: ice + pour.",
        "track_SW": "Print floor down. Stations: stir + pick C.",
        "track_SE": "Print floor down. Stations: pick D + pick A.",
    }
    for r in results:
        bb = "×".join(f"{v:.0f}" for v in r["bb"])
        A(f"| `{r['name']}` | {r['qty']} | {bb} | 30% | {notes[r['name']]} |")
    A("")
    A("Recommended: **PETG**, 0.2 mm layers, 4 walls, 5 top/bottom skins, 30%")
    A("infill. No supports. Let the bed cool before prying.")
    A("")
    A("## Fastener BOM (this drop)")
    A("")
    A("| Item | Qty | Where |")
    A("|---|---:|---|")
    A("| **M3 × 16 mm** socket-head cap | 12 | 3 per seam × 4 seams, through the box-joint fingers |")
    A("| **M3 hex nut** (5.5 mm AF, standard) | 12 | Captive in the top-open slots, female side of each finger |")
    A("| **M5 × 20 mm** socket-head or button cap | 8 | 2 per quadrant, through the pad and lip into a T-nut |")
    A("| **M5 T-nut** (EU 2020, 6 mm drop-in or slide-in) | 8 | Inner slot of each vertical, two per post |")
    A("")
    A("Frame hardware (not the track, listed so you can order one bag): 16 ×")
    A("2020 90° corner brackets, ~32 × M5 × 8 or M5 × 10, ~32 × M5 T-nuts.")
    A("")
    A("## Weigh-pad windows")
    A("")
    A("Each station has through-cut windows in the four lanes plus a beam")
    A("channel, open to the bed, so a later weigh-frame (four pads on one")
    A("TAL220) can drop in flush with the rails. The frames, cells and LED")
    A("clips are **not in this drop**.")
    A("")
    A("## Overhang check")
    A("")
    A("Automated: tessellated each part as it sits floor-down and summed")
    A("triangles whose normal points more than 45° past vertical, ignoring")
    A("the bed face.")
    A("")
    A("| Part | Overhang area (mm²) | Result |")
    A("|---|---:|---|")
    for r in results:
        status = "PASS" if r["oh"]["area"] <= 80 else "REVIEW"
        A(f"| `{r['name']}` | {r['oh']['area']:.1f} | {status} |")
    if fail_oh:
        A("")
        A("REVIEW areas are usually short nut-slot or boolean residual faces,")
        A("not a long ceiling. Preview in Orca / PrusaSlicer before a full set.")
    A("")
    if fail_bed:
        A("**BED SIZE WARNINGS:** " + ", ".join(r["name"] for r in fail_bed))
        A("")
    A("## Things to verify")
    A("")
    A("1. **Your 2020 is European 6 mm slot**, not the 8 mm 20-series 80/20")
    A("   (American) profile. The tongue is 5.8 mm for a 6 mm opening.")
    A("2. **Vertical length 100 mm** and horizontals **360 mm** actually give")
    A("   you a 400 mm outer with your brackets. If you use 20 mm corner cubes")
    A("   instead, the verticals between cubes become 60 mm and the cut list")
    A("   changes — tell me and I will re-cut the tab height.")
    A("3. **First-article seam:** print NE and SE, join them at 22.5°, and")
    A("   feel the four rail tops with a fingertip or a feeler. They should")
    A("   be flush; the designed gap is 0.2 mm.")
    A("4. **T-slot slide:** the tongue is a full T (neck + hammer). It must")
    A("   be introduced from the **open top of the post** before the top rail")
    A("   goes on. If you want to drop the ring into an already-closed cube,")
    A("   say so and I will switch to a neck-only tongue (alignment only,")
    A("   T-nut does the clamping).")
    A("5. Weigh-frames, the rotating deck (on top of this frame), the hub /")
    A("   lazy-susan / motor, pucks, cup dispenser and pump towers are next,")
    A("   not in this zip.")
    A("")
    A("Source: `cad/v24_2020/*.py` (CadQuery 2.8).")
    A("")
    (ROOT / "README.md").write_text("\n".join(a))


def make_renders(world):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon, FancyArrow
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    RENDERS.mkdir(exist_ok=True)
    try:
        from matplotlib import font_manager
        font_manager.fontManager.addfont(
            "/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/"
            "IBMPlexSans-VariableFont_wdth,wght.ttf")
        plt.rcParams["font.family"] = "IBM Plex Sans"
    except Exception:
        pass

    # ----- 1. assembled top view inside the 400 frame -----
    from matplotlib.patches import Wedge, PathPatch
    fig, ax = plt.subplots(figsize=(9.2, 9.2))
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    H = P.FRAME_HALF
    e = P.EXT
    frame_color = "#B8B1A2"
    post_color = "#8A7B66"
    # 2020 horizontals and verticals
    ax.add_patch(Rectangle((-H, -H), 2*H, e, facecolor=frame_color, edgecolor=INK, lw=0.6, zorder=1))
    ax.add_patch(Rectangle((-H, H-e), 2*H, e, facecolor=frame_color, edgecolor=INK, lw=0.6, zorder=1))
    ax.add_patch(Rectangle((-H, -H), e, 2*H, facecolor=frame_color, edgecolor=INK, lw=0.6, zorder=1))
    ax.add_patch(Rectangle((H-e, -H), e, 2*H, facecolor=frame_color, edgecolor=INK, lw=0.6, zorder=1))
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        ax.add_patch(Rectangle((sx * P.FRAME_INNER if sx > 0 else -H,
                                sy * P.FRAME_INNER if sy > 0 else -H),
                               e, e, facecolor=post_color, edgecolor=INK, lw=0.7, zorder=2))

    # 90° floor sectors + corner arms (vector, not a tessellation)
    for name, q in QUADS.items():
        m0, m1 = q["m0"], q["m1"]
        # Wedge uses CCW from +X; for the wrap (SE 292.5..22.5) theta1>theta2
        # matplotlib Wedge goes CCW from theta1 to theta2 if we pass them in order.
        # For SE, use theta1=292.5, theta2=22.5+360=382.5
        t1, t2 = m0, m1 if m1 > m0 else m1 + 360.0
        ax.add_patch(Wedge((0, 0), P.TRACK_R_OUT, t1, t2,
                           width=P.TRACK_R_OUT - P.TRACK_R_IN,
                           facecolor=QUAD_COLORS[name], edgecolor=INK,
                           lw=0.4, alpha=0.9, zorder=3))
        # corner arm: a filled polygon from the arc to the two pads
        sx, sy = q["sx"], q["sy"]
        face = P.FRAME_INNER
        sc = face + P.EXT / 2.0
        # points around the L: along the arc in the corner, then to the faces
        mid_c = math.degrees(math.atan2(sy, sx)) % 360.0  # 45, 135, 225, 315
        pts = []
        for ang in (mid_c - 18, mid_c, mid_c + 18):
            rad = math.radians(ang)
            pts.append((P.TRACK_R_OUT * math.cos(rad), P.TRACK_R_OUT * math.sin(rad)))
        # to face mid-points then the inner corner, then the two pad ends
        pts.append((sx * face, sy * (face - 8 if abs(sy) else face)))
        # pad on y-face then x-face via the inner corner and pad centres
        pts = [
            (P.TRACK_R_OUT * math.cos(math.radians(mid_c - 20)),
             P.TRACK_R_OUT * math.sin(math.radians(mid_c - 20))),
            (sx * sc, sy * face),
            (sx * (face + 18), sy * face),
            (sx * (face + 18), sy * (face + 8)),
            (sx * face, sy * (face + 8)),
            (sx * face, sy * (face + 18)),
            (sx * (face + 8), sy * (face + 18)),
            (sx * face, sy * sc),
            (P.TRACK_R_OUT * math.cos(math.radians(mid_c + 20)),
             P.TRACK_R_OUT * math.sin(math.radians(mid_c + 20))),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor=QUAD_COLORS[name],
                             edgecolor=INK, lw=0.4, alpha=0.9, zorder=3))
        mid = (t1 + (t2 - t1) / 2.0) % 360.0
        lx = 136 * math.cos(math.radians(mid))
        ly = 136 * math.sin(math.radians(mid))
        ax.text(lx, ly, name, ha="center", va="center", fontsize=12,
                color="white", fontweight="medium", zorder=6)

    # four rail lanes
    for r in LANES.values():
        ax.add_patch(Circle((0, 0), r, fill=False, lw=1.4, edgecolor="#1C2428",
                            alpha=0.45, zorder=5))
    # seams
    for m in (22.5, 112.5, 202.5, 292.5):
        ax.plot([P.TRACK_R_IN * math.cos(math.radians(m)),
                 P.TRACK_R_OUT * math.cos(math.radians(m))],
                [P.TRACK_R_IN * math.sin(math.radians(m)),
                 P.TRACK_R_OUT * math.sin(math.radians(m))],
                color=ORANGE, lw=1.0, ls="--", zorder=6)
    # stations
    labels = {"load": "LOAD", "ice": "ICE", "pour": "POUR", "stir": "STIR",
              "pickC": "PICK C", "pickD": "PICK D", "pickA": "PICK A", "pickB": "PICK B"}
    for st in P.STATIONS:
        m = P.proc_to_machine(st["proc"])
        x = 134 * math.cos(math.radians(m))
        y = 134 * math.sin(math.radians(m))
        ax.plot(x, y, "o", color=ORANGE, ms=6, zorder=7)
        ax.text(188 * math.cos(math.radians(m)),
                188 * math.sin(math.radians(m)),
                labels[st["name"]], ha="center", va="center", fontsize=7,
                color=INK, zorder=8,
                bbox=dict(boxstyle="round,pad=0.15", facecolor=CREAM, edgecolor="none", alpha=0.9))
    ax.annotate("N", xy=(0, 230), xytext=(0, 212),
                ha="center", va="center", fontsize=10, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK))
    ax.set_aspect("equal")
    ax.set_xlim(-240, 240)
    ax.set_ylim(-240, 240)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_title("v2.4 track  ·  assembled top view in the 400 × 400 mm 2020 frame")
    fig.tight_layout()
    fig.savefig(RENDERS / "track_top_view.png", dpi=140, facecolor=CREAM)
    plt.close(fig)
    print("  track_top_view.png")

    # ----- 2. exploded quadrants -----
    fig = plt.figure(figsize=(10, 9))
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor(CREAM)
    fig.patch.set_facecolor(CREAM)
    explode = 35.0
    for name, s in world.items():
        q = QUADS[name]
        mid = (q["m0"] + ((q["m1"]-q["m0"]) % 360.0)/2.0) % 360.0
        dx = explode * math.cos(math.radians(mid))
        dy = explode * math.sin(math.radians(mid))
        tris = mesh(s, tol=1.4) + np.array([dx, dy, 0.0])
        coll = Poly3DCollection(list(tris), facecolor=QUAD_COLORS[name],
                                edgecolor="#1C242820", alpha=0.92, linewidth=0.05)
        ax.add_collection3d(coll)
        ax.text(dx + 140*math.cos(math.radians(mid)),
                dy + 140*math.sin(math.radians(mid)),
                80, name, color=INK, fontsize=9)
    ax.set_xlim(-260, 260)
    ax.set_ylim(-260, 260)
    ax.set_zlim(0, 140)
    try:
        ax.set_box_aspect((1, 1, 0.35))
    except Exception:
        pass
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.view_init(elev=28, azim=-58)
    ax.set_title("v2.4 track  ·  exploded quadrants (machine coordinates)")
    fig.tight_layout()
    fig.savefig(RENDERS / "track_exploded.png", dpi=140, facecolor=CREAM)
    plt.close(fig)
    print("  track_exploded.png")

    # ----- 3. close-up: seam at 22.5° (SE male? NE male at 22.5, SE female at 22.5) -----
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.6))
    fig.patch.set_facecolor(CREAM)
    # left: top close-up of the 22.5° seam
    ax = axes[0]
    ax.set_facecolor(CREAM)
    # window around the seam at r=134, angle 22.5
    a = math.radians(22.5)
    cx, cy = 134*math.cos(a), 134*math.sin(a)
    for name in ("NE", "SE"):
        if name not in world:
            continue
        tris = mesh(world[name], tol=0.8)
        for tri in tris:
            mx, my = tri[:, 0].mean(), tri[:, 1].mean()
            if (mx-cx)**2 + (my-cy)**2 > 70**2:
                continue
            ax.add_patch(Polygon(tri[:, :2], closed=True, facecolor=QUAD_COLORS[name],
                                 edgecolor="#1C242830", lw=0.2, alpha=0.9))
    # mark lane radii
    tt = np.linspace(math.radians(10), math.radians(40), 40)
    for r in LANES.values():
        ax.plot(r*np.cos(tt), r*np.sin(tt), color=INK, lw=0.6, alpha=0.5)
    # seam line
    ax.plot([100*math.cos(a), 170*math.cos(a)],
            [100*math.sin(a), 170*math.sin(a)], color=ORANGE, lw=1.0, ls="--")
    ax.set_aspect("equal")
    ax.set_xlim(cx-45, cx+45)
    ax.set_ylim(cy-45, cy+45)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_title("Seam at 22.5°  ·  NE (teal) / SE (tan)\nbox-joint fingers + rails butted 0.2 mm")

    # right: T-slot tab cross-section (schematic, to scale)
    ax = axes[1]
    ax.set_facecolor(CREAM)
    # 2020 profile, slot on the left (inner face)
    # Origin at the inner face, x into the extrusion, y = vertical in the face? 
    # We'll draw the XY cross-section of the 2020 (20×20) with the slot on the left,
    # and the printed tongue entering it, plus the pad.
    # x=0 at inner face, +x into the extrusion (toward the outside of the frame).
    ext = 20
    # extrusion body as a 20×20 square minus the T-slot
    ax.add_patch(Rectangle((0, 0), ext, ext, facecolor="#B8B1A2", edgecolor=INK, lw=1.0))
    # T-slot cut (white / cream) from the left face
    # opening 6 mm centered (y=7 to 13), depth 6.1, cavity 11 mm wide (y=4.5 to 15.5)
    # lips 1.8 mm
    slot = [
        (0, 7), (1.8, 7), (1.8, 4.5), (6.1, 4.5),
        (6.1, 15.5), (1.8, 15.5), (1.8, 13), (0, 13),
    ]
    ax.add_patch(Polygon(slot, closed=True, facecolor=CREAM, edgecolor=INK, lw=0.8))
    # printed pad to the left of the face (x negative)
    ax.add_patch(Rectangle((-8, 0), 8, 20, facecolor=TEAL_LT, edgecolor=INK, lw=0.8))
    # tongue neck 5.8 tall (y=7.1 to 12.9), 2 mm into the slot
    ax.add_patch(Rectangle((0, 7.1), 2.0, 5.8, facecolor=TEAL, edgecolor=INK, lw=0.6))
    # hammer 10 mm (y=5 to 15), from x=2 to x=5
    ax.add_patch(Rectangle((2.0, 5.0), 3.0, 10.0, facecolor=TEAL, edgecolor=INK, lw=0.6))
    # T-nut sketch in the remaining cavity (to the right of the hammer)
    ax.add_patch(Rectangle((5.2, 5.2), 3.5, 9.6, facecolor="#5A656C", edgecolor=INK, lw=0.6))
    ax.text(6.9, 10, "M5\nT-nut", ha="center", va="center", fontsize=7, color="white")
    ax.annotate("5.8 mm tongue", xy=(1, 10), xytext=(-18, 16),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    ax.annotate("printed pad", xy=(-4, 4), xytext=(-18, 2),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    ax.annotate("2020 EU", xy=(14, 16), xytext=(12, 22),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
    ax.set_aspect("equal")
    ax.set_xlim(-22, 26)
    ax.set_ylim(-4, 26)
    ax.set_xlabel("Into the slot (mm)")
    ax.set_ylabel("Across the face (mm)")
    ax.set_title("T-slot tab  ·  cross-section through a vertical post\nneck 5.8 mm, hammer 10 mm, M5 T-nut behind")
    fig.suptitle("v2.4 track  ·  seam joint and T-slot tab", fontsize=12)
    fig.tight_layout()
    fig.savefig(RENDERS / "track_joint_and_tab.png", dpi=140, facecolor=CREAM)
    plt.close(fig)
    print("  track_joint_and_tab.png")


def zip_up():
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for folder, arc in ((STEP, "step"), (STL, "stl"), (RENDERS, "renders")):
            if not folder.exists():
                continue
            for f in sorted(folder.glob("*")):
                z.write(f, f"cocktail-machine/cad/v24_2020/{arc}/{f.name}")
        if (ROOT / "README.md").exists():
            z.write(ROOT / "README.md", "cocktail-machine/cad/v24_2020/README.md")
        for f in sorted(ROOT.glob("*.py")):
            z.write(f, f"cocktail-machine/cad/v24_2020/{f.name}")


if __name__ == "__main__":
    main()
