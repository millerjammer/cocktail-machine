"""PC-prototype simulator API: live view of the simulated machine + "what if" buttons.

Only registered when the machine runs in simulation. Reading is open (the /sim page shows it on a laptop);
every action needs the admin PIN, so guests on the same Wi-Fi can't press the e-stop for fun.
"""
from __future__ import annotations

import random
from typing import Any, Callable

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from .config import drink_emoji

NAMES = ["Ava", "Ben", "Cleo", "Dan", "Eve", "Finn", "Gus", "Hana", "Ivy", "Jack", "Kai", "Lea", "Max", "Nia",
         "Oli", "Pia", "Quin", "Rae", "Sam", "Tia", "Uma", "Vic", "Wes", "Xia", "Yan", "Zoe"]


class SimAction(BaseModel):
    action: str = Field(pattern="^(speed|auto_guests|place_glass|remove_glass|estop|home|octopus_unplug|"
                                "empty_bottle|refill_bottles|random_orders|pause|resume)$")
    value: float | None = None
    pump: int | None = None
    on: bool | None = None


def sim_state(m) -> dict[str, Any]:
    hw, w = m.hw, m.hw.world
    tt = m.tt
    pos = w.table_pos()                      # continuous index from the simulated Marlin's physical angle
    by_id = {o["id"]: o for o in m.store.active_orders()}
    slots = []
    for s in range(tt.n):
        oid = m.slots[s]
        o = by_id.get(oid) if oid else None
        d = m.drinks.get(o["drink_id"]) if o else None
        with w.lock:
            glass, grams, mixed = w.glass[s], w.grams[s], w.mixed_s[s]
        slots.append({"slot": s, "glass": glass, "grams": round(grams, 1), "mixed_s": round(mixed, 1),
                      "order_id": oid,
                      "guest": o["guest"] if o else None, "drink": o["drink_name"] if o else None,
                      "emoji": drink_emoji(d), "colors": (d or {}).get("colors"),
                      "status": o["status"] if o else None,
                      "stages_done": [k for k, v in m.stage.get(oid, {}).items() if v is True] if oid else []})
    pumps = []
    for p in m.store.list_pumps():
        ing = m.ingredients.get(p["ingredient"] or "", {})
        pumps.append({"id": p["id"], "ingredient": p["ingredient"], "name": ing.get("name", p["ingredient"] or "-"),
                      "color": ing.get("color", "#888"), "level_ml": round(p["level_ml"]),
                      "capacity_ml": p["capacity_ml"], "on": bool(hw.pumps._state.get(p["id"], False)),
                      "enabled": bool(p["enabled"])})
    scales = {}
    for sc in m.scales_info():
        if sc["enabled"]:
            scales[sc["pos"]] = sc["grams"]
    fm = hw.fake_marlin
    return {
        "speed": m.sim_speed, "auto_guests": w.auto_glass, "estop": hw.inputs.estop_pressed(),
        "state": m.state, "message": m.message, "paused": m.paused,
        "turntable": {"pos": round(pos, 4), "index": tt.index, "moving": bool(w.moving), "homed": tt.homed,
                      "n": tt.n, "stations": dict(m.car["stations"]), "labels": tt.labels,
                      "angle_deg": round(fm.table_deg() % 360.0, 2) if fm else None},
        "slots": slots, "pumps": pumps, "scales": scales,
        "mix": {"arm": m.mixer.arm, "engaged": bool(w.arm_engaged), "spinning": bool(w.spinning),
                "busy": m.mixer.busy, "strokes": m.mixer.strokes},
        "octopus": {"connected": hw.octopus.connected, "killed": hw.octopus.killed,
                    "last": list(hw.octopus.log)[-6:]},
        "busy": dict(m.station_busy),
        "throughput": m.throughput(),
        "wait": m.wait_info(),
    }


def register_sim(app: FastAPI, M: Callable[[], Any], require_admin: Callable) -> None:
    @app.get("/api/sim/state")
    def get_sim_state():
        m = M()
        if not m.sim or m.hw.world is None:
            raise HTTPException(404, "not running in simulation")
        return sim_state(m)

    @app.post("/api/sim/action", dependencies=[Depends(require_admin)])
    def sim_action(body: SimAction):
        m = M()
        if not m.sim or m.hw.world is None:
            raise HTTPException(404, "not running in simulation")
        w, a = m.hw.world, body.action
        if a == "speed":
            m.set_sim_speed(body.value or 1.0)
        elif a == "auto_guests":
            w.auto_glass = bool(body.on)
        elif a == "place_glass":
            with w.lock:
                if w.moving:
                    raise HTTPException(409, "turntable is moving")
                if w.glass[w.slot_at("load")]:
                    raise HTTPException(409, "there's already a glass at the front")
            w.place_glass("load")
        elif a == "remove_glass":
            with w.lock:
                if not w.glass[w.slot_at("load")]:
                    raise HTTPException(409, "no glass at the front")
            w.remove_glass("load")
        elif a == "estop":
            m.hw.inputs.estop = bool(body.on)
        elif a == "home":
            if m.hw.inputs.estop:
                raise HTTPException(409, "release the e-stop first")
            try:
                m.admin_home()
            except RuntimeError as exc:
                raise HTTPException(409, str(exc))
        elif a == "octopus_unplug":
            m.hw.octopus.close()                         # like pulling the USB cable: Admin -> Reconnect brings it back
        elif a == "empty_bottle":
            if body.pump is None or not m.store.get_pump(body.pump):
                raise HTTPException(400, "which pump?")
            m.store.update_pump(body.pump, level_ml=0)
        elif a == "refill_bottles":
            for p in m.store.list_pumps():
                m.store.update_pump(p["id"], level_ml=p["capacity_ml"])
        elif a == "random_orders":
            n = max(1, min(int(body.value or 5), 60))
            avail = [d["id"] for d in m.menu() if d["available"]]
            made = 0
            for i in range(n):
                try:
                    m.place_order(f"{random.choice(NAMES)} {random.randint(10, 99)}", random.choice(avail),
                                  client=f"sim-{random.random()}")
                    made += 1
                except ValueError:
                    break
            m.publish(force=True)
            return {"ok": True, "placed": made}
        elif a in ("pause", "resume"):
            m.set_paused(a == "pause")
        m.publish(force=True)
        return {"ok": True}
