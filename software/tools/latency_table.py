#!/usr/bin/env python3
"""Single-drink latency for every drink on a menu (simulation, empty queue).

Order placed -> glass placed by the simulated guest (sim_glass_place_s) -> ... -> "ready" at the front.
Times are MACHINE seconds (wall x sim speed), i.e. real-world numbers.

    python tools/latency_table.py [--menu christmas] [--speed 20] [--place-s 3] [--md out.md]
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.environ["COCKTAIL_SIM"] = "1"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--menu", default="christmas")
    ap.add_argument("--speed", type=float, default=20)
    ap.add_argument("--place-s", type=float, default=3.0)
    ap.add_argument("--md")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    os.environ["COCKTAIL_MENU"] = a.menu
    from fastapi.testclient import TestClient
    from cocktail.app import create_app
    app = create_app(db_path=tempfile.mktemp(suffix=".db"),
                     overrides={"sim_speed": a.speed, "admin_pin": "1", "sim_glass_place_s": a.place_s,
                                "sim_pickup_s": 4.0, "max_active_orders_per_guest": 0})
    rows = []
    with TestClient(app) as c:
        m = app.state.machine
        t0 = time.time()
        while not m.tt.homed and time.time() - t0 < 30:
            time.sleep(0.1)
        time.sleep(0.5)
        drinks = [d for d in c.get("/api/menu").json()["drinks"] if d["available"]]
        for d in drinks:
            if a.only and d["id"] not in a.only:
                continue
            dd = m.drinks[d["id"]]
            cost = m.drink_cost_s(dd)
            if m.hw.world is not None:        # start every drink from an idle machine with a full ice hopper
                m.hw.world.hopper_g = float(m.cfg["ice"].get("capacity_g", 1000))
            m.stirrer.wait_rinse()
            time.sleep(0.2)
            ts = time.time()
            oid = c.post("/api/orders", json={"name": "Lat", "drink_id": d["id"], "client": "lat"}).json()["id"]
            ready = None
            while time.time() - ts < 600 / a.speed + 60:
                o = c.get(f"/api/orders/{oid}").json()
                if o["status"] in ("ready", "done") and ready is None:
                    ready = time.time()
                if o["status"] in ("done", "failed", "missed", "cancelled"):
                    break
                time.sleep(0.02)
            lat = (ready - ts) * a.speed if ready else None
            pour = m.estimate_seconds(m.plan(dd))
            rows.append({"id": d["id"], "name": d["name"], "stages": "+".join(m.stages_for(dd)[1:]),
                         "ice_g": dd.get("ice_g", 0), "pour_s": round(pour), "stir_s": dd.get("stir_s", 0) if "stir" in m.stages_for(dd) else 0,
                         "measured_s": round(lat) if lat else None, "model_s": round(cost["latency"]), "cost_s": round(cost["cost"])})
            print(f"{d['name']:<26} {rows[-1]['stages']:<16} pour {rows[-1]['pour_s']:>3}s  latency {rows[-1]['measured_s']}s"
                  f"  (model {rows[-1]['model_s']}s, line cost {rows[-1]['cost_s']}s)", flush=True)
            time.sleep(0.3)
        tp = m.throughput()
    lats = [r["measured_s"] for r in rows if r["measured_s"]]
    print(f"max {max(lats)} s, mean {sum(lats)/len(lats):.0f} s; model throughput {tp['menu_drinks_per_hour']} drinks/h")
    if a.md:
        md = ["| Drink | Stations | Ice g | Pour s | Stir s | Order -> ready, measured (s) | Model (s) | Line cost s |",
              "|---|---|---|---|---|---|---|---|"]
        md += [f"| {r['name']} | {r['stages'] or '(pour only)'} | {r['ice_g']} | {r['pour_s']} | {r['stir_s']} | **{r['measured_s']}** | {r['model_s']} | {r['cost_s']} |" for r in rows]
        pathlib.Path(a.md).write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
