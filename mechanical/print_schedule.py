#!/usr/bin/env python3
"""Print queue for the 3-day build: one K1 Max, plates swapped only while you're awake (07:00-23:00).
Prints the table used in BUILD_GUIDE.md."""
import print_estimates as pe
ORDER = [1, 2, 3, 12, 4, 5, 13, 14, 9, 10, 11, 6, 7, 8, 15, 16, 17]   # plate numbers
NEED = {1: "Day 1 AM: turntable drive", 2: "Day 1 AM: riser, rollers, home sensor", 3: "Day 1 PM: sectors",
        12: "Day 1 PM: pumps + head", 4: "Day 1 PM: sectors", 5: "Day 1 evening: sectors + cap", 13: "Day 2 AM: electronics box",
        14: "Day 2 AM: e-stop panel", 9: "Day 2 PM: ice", 10: "Day 2 PM: ice", 11: "Day 2 evening: stir",
        6: "Day 3 AM: gutter + IR mounts (+ ice plug/funnel)", 7: "Day 3 AM: gutter", 8: "Day 3 PM: gutter", 15: "Cosmetic", 16: "Cosmetic", 17: "Cosmetic"}
WAKE, SLEEP = 7, 23
def label(t):
    d = int(t // 24); h = t % 24
    return f"{({-1: 'P-2', 0: 'Day 0'}.get(d, f'Day {d}'))} {int(h):02d}:{int(round((h % 1) * 60)) % 60:02d}"
def main(start=-12.0):   # -12 h = 12:00 on P-2 (two days before Day 1; v2.2 adds ~6 h of stir-lift + HF-pump parts)
    plates = {int(t.split(" ")[0]): (t, d, sum(pe.est(p)[2] for p in parts) + 1 / 6) for t, d, parts in pe.PLATES}
    t, rows = start, ["| Plate | Contents | ≈Time | Start | Done | Needed for |", "|---|---|---|---|---|---|"]
    for n in ORDER:
        title, desc, h = plates[n]
        hh = t % 24
        if hh < WAKE: t += WAKE - hh
        elif hh >= SLEEP: t += 24 - hh + WAKE
        rows.append(f"| {title} | {desc} | {h:.1f} h | {label(t)} | {label(t + h)} | {NEED[n]} |"); t += h
    print("\n".join(rows))
if __name__ == "__main__":
    main()
