"""The machine (v2 carousel): owns the hardware and runs the pipelined scheduler.

Turntable positions (0 = front, counter-clockwise seen from above):
    0 A  load / pickup     2 B  ice      3 C  pour (8 lines + load cell)     4 D  stir
    1, 5 transit / drip-off
Each cycle: every station works on the glass currently under it *concurrently*,
then - when the interlocks allow - the table indexes one position (60 deg).
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

from .config import drink_emoji, list_profiles, load_recipes
from .carousel import IceStation, InterlockError, Interlocks, Stirrer, Turntable
from .db import Store
from .events import Broadcaster
from .hw import Hardware, build_hardware
from .pumps import PourAborted, PumpController, PumpJob

log = logging.getLogger("cocktail.machine")

STOP_OVERHEAD_S = 1.2     # per station visit: sensor checks, scale settle, scheduler hand-off (measured in the sim)
STIR_SERVO_S = 0.6        # rinse-cup swing out + back (ETA only)
LOAD_S = 2.0             # glass placed + IR settle when the guest is already standing at A


class Unavailable(Exception):
    pass


class Machine:
    STATIONS = ("load", "ice", "pour", "stir")

    def __init__(self, cfg: dict[str, Any], recipes: dict[str, Any], store: Store,
                 broadcaster: Broadcaster | None = None, hardware: Hardware | None = None):
        self.cfg, self.recipes, self.store = cfg, recipes, store
        self.mcfg = cfg["machine"]
        self.events = broadcaster or Broadcaster()
        self.sim = bool(self.mcfg["simulation"])
        self.sim_speed = float(self.mcfg.get("sim_speed", 1.0)) if self.sim else 1.0
        store.seed_pumps(cfg.get("pumps", []))
        gpios = {p["id"]: p["gpio"] for p in store.list_pumps()}
        self.hw = hardware or build_hardware(cfg, gpios)
        self.bank, self.inputs, self.scale, self.indicator = (self.hw.pumps, self.hw.inputs, self.hw.scale,
                                                              self.hw.indicator)
        sc = cfg["hardware"].get("scale") or {}
        for key, scale in (("scale", self.scale), ("ice_scale", self.hw.ice_scale)):
            if scale is not None:
                scale.scale_factor = float(store.get_setting(f"{key}_factor", scale.scale_factor))
                scale.offset = float(store.get_setting(f"{key}_offset", scale.offset))
        if self.sim and self.hw.ice_scale is not None and store.get_setting("ice_scale_offset") is None:
            self.hw.ice_scale.offset = getattr(self.hw.ice_scale, "module_g", 0.0)  # sim: pre-tared hopper
        self.glass_min_g = float(sc.get("glass_min_g", 60))
        self.car = cfg["carousel"]

        self.il = Interlocks(self.hw)
        self.tt = Turntable(self.hw, cfg, self.il)
        self.ice = IceStation(self.hw, cfg, self.il, self.sim_speed)
        self.stirrer = Stirrer(self.hw, cfg, self.il, self.sim_speed)
        self.ctrl = PumpController(self.bank, concurrency=self.mcfg.get("pour_concurrency", 4),
                                   max_pump_seconds=self.mcfg.get("max_pump_seconds", 150),
                                   sim_speed=self.sim_speed, estop=self.inputs.estop_pressed,
                                   interlock=lambda: "turntable moving" if self.tt.moving else None)

        self._apply_recipes(recipes)
        saved = store.get_setting("menu_profile")
        if self.mcfg.get("menu_forced"):
            store.set_setting("menu_profile", self.profile)
        elif saved and saved != self.profile and recipes.get("profile") != "custom":
            try:
                self._apply_recipes(load_recipes(profile=saved))
            except (OSError, ValueError) as exc:
                log.warning("saved menu profile %r not loadable: %s", saved, exc)
        self.slots: list[int | None] = [None] * self.tt.n
        self.stage: dict[int, dict[str, Any]] = {}       # order id -> stage flags
        self.station_busy: dict[str, str] = {s: "" for s in self.STATIONS}
        self.state, self.message = "starting", ""
        self.maintenance: str | None = None
        self.paused = bool(store.get_setting("paused", False))
        self.alerts: list[str] = []
        self.hw_lock = threading.Lock()
        self._go: set[int] = set()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._last_publish = 0.0
        self._calib: dict[int, float] = {}
        self._estop_latched = False
        self._estop_handled = False
        self._home_error = ""
        self._arrived: dict[int, float] = {}
        self._thread: threading.Thread | None = None
        self._last_ready: float | None = None        # machine-time of the previous "ready" (throughput tracking)
        self._cycle_samples: list[float] = []         # machine-seconds between drinks while the queue was saturated
        self._pred_samples: list[float] = []          # what the model predicted for those same drinks
        self._clock = 0.0                             # machine-time clock (wall time x sim speed)
        self._clock_wall = time.monotonic()
        if self.sim and self.hw.world is not None:
            self.hw.world.place_delay_s = float(self.mcfg.get("sim_glass_place_s", 0.5))
        if self.sim and self.mcfg.get("sim_auto_loadout", True) and self.recipes.get("loadout"):
            if not self.menu_info()["loadout_applied"] and not self._busy_orders():
                self.apply_loadout()   # PC prototype: start with the bottles this menu needs

    # ------------------------------------------------------------- lifecycle
    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="scheduler", daemon=True)
        self._thread.start()
        log.info("Machine started (simulation=%s)", self.sim)

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        self.ctrl.stop_all()
        if self._thread:
            self._thread.join(timeout=10)
        self.stirrer.wait_rinse(timeout=10)      # let a background spoon rinse finish before the drivers go off
        self.ctrl.close()
        self.hw.close()

    def _sleep(self, s: float) -> None:
        time.sleep(s / self.sim_speed)

    # ------------------------------------------------------ simulation speed
    def machine_time(self) -> float:
        """Monotonic clock in MACHINE seconds (wall seconds x sim speed), robust to speed changes."""
        now = time.monotonic()
        self._clock += (now - self._clock_wall) * self.sim_speed
        self._clock_wall = now
        return self._clock

    def set_sim_speed(self, speed: float) -> float:
        if not self.sim:
            raise ValueError("speed control only exists in simulation")
        speed = max(0.25, min(float(speed), 50.0))
        self.machine_time()           # bank elapsed time at the old speed
        self.sim_speed = speed
        self.ice.speed = self.stirrer.speed = speed
        self.ctrl.sim_speed = speed
        hw = self.hw
        if hw.world is not None:
            hw.world.sim_speed = speed
        for ax in (hw.turntable, hw.stir_z):
            if hasattr(ax, "sim_speed"):
                ax.sim_speed = speed
        self.mcfg["sim_speed"] = speed
        log.info("Simulation speed -> %sx", speed)
        self.publish(force=True)
        return speed

    # ------------------------------------------------------------- ETA model
    def drink_cost_s(self, d: dict[str, Any], pumps: list[dict[str, Any]] | None = None) -> dict[str, float]:
        """Machine-seconds each station spends on this drink, and the pipeline 'cost' (the slowest station
        + drip + index) = how long this drink holds up the line when the bar is saturated."""
        try:
            pour = self.estimate_seconds(self.plan(d, pumps=pumps)) + 0.5
        except Unavailable:
            pour = 0.0
        ic = self.cfg.get("ice", {})
        ice = 0.0
        if "ice" in self.stages_for(d):
            rate = float(ic.get("rate_g_s", 18))
            duty = float(ic.get("pulse_s", 0.8)) / (float(ic.get("pulse_s", 0.8)) + float(ic.get("settle_s", 0.3)))
            ice = float(d.get("ice_g", 0)) / max(1e-3, rate * duty) + 1.0
        stages = self.stages_for(d)
        sc = self.cfg.get("stir", {})
        stir = stir_station = 0.0
        if "stir" in stages:
            zs = float(sc.get("speed_mm_s", 40))
            # plunge + lift (+ accel ramps) + cup swing; the rinse runs after the spoon is up
            stir = float(d.get("stir_s", 12)) + 2 * float(sc.get("stir_depth_mm", 190)) / zs + 0.6 + STIR_SERVO_S
            rinse = (float(sc.get("rinse_fill_s", 2)) + float(sc.get("spin_rinse_s", 2)) + float(sc.get("spin_dry_s", 1))
                     + 2 * float(sc.get("rinse_depth_mm", 35)) / zs + 0.4)
            stir_station = stir + rinse          # what the stir station is busy for (throughput)
            if not sc.get("rinse_async", True):
                stir = stir_station
        load = float(self.mcfg.get("sim_glass_place_s", LOAD_S)) if self.sim else LOAD_S
        settle = float(self.mcfg.get("glass_settle_s", 1.0))
        pickup = float(self.mcfg.get("sim_pickup_s", 4.0)) if self.sim else float(self.mcfg.get("pickup_est_s", 6.0))
        drip = float(self.car.get("drip_delay_s", 2.0))
        express = bool(self.car.get("express_moves", True))
        # latency: glass in at A -> each needed station in turn -> back at A.  With express moves the
        # table skips stations the drink doesn't need (one multi-index move per leg)
        legs, pos = [], self.car["stations"]["load"]
        for st in stages + ["load"]:
            k = (self.car["stations"][st] - pos) % self.tt.n
            pos = self.car["stations"][st]
            if express:
                legs.append(k)
            else:
                legs += [1] * k
        moves = sum(self.tt.move_time(k) for k in legs)
        latency = load + settle + ice + pour + stir + (drip if pour else 0.0) + moves + STOP_OVERHEAD_S * len(legs if express else stages + ["load"])
        # throughput: when saturated every glass advances one index per cycle and the slowest station sets the pace;
        # the drink coming round is collected at A before the next glass goes in
        cost = max(pour, ice, stir_station, load + pickup + settle) + drip + self.tt.move_time(1) + STOP_OVERHEAD_S
        return {"pour": pour, "ice": ice, "stir": stir, "load": load + pickup, "cost": cost, "latency": latency}

    def _calibration(self) -> float:
        """Observed / predicted seconds-per-drink while saturated (1.0 until we have data)."""
        if len(self._cycle_samples) < 3:
            return 1.0
        obs = sum(self._cycle_samples[-12:]) / len(self._cycle_samples[-12:])
        pred = sum(self._pred_samples[-12:]) / len(self._pred_samples[-12:])
        return max(0.6, min(2.0, obs / pred)) if pred > 0 else 1.0

    def _note_ready(self, oid: int) -> None:
        t = self.machine_time()
        saturated = self.store.next_queued() is not None
        if self._last_ready is not None and saturated:
            o = self.store.get_order(oid)
            d = self.drinks.get(o["drink_id"]) if o else None
            if d:
                self._cycle_samples.append(t - self._last_ready)
                self._pred_samples.append(self.drink_cost_s(d)["cost"])
                self._cycle_samples, self._pred_samples = self._cycle_samples[-50:], self._pred_samples[-50:]
        self._last_ready = t

    def throughput(self) -> dict[str, Any]:
        """Predicted / observed drinks per hour at 1x (machine time)."""
        pumps = self.store.list_pumps()
        costs = [self.drink_cost_s(d, pumps)["cost"] for d in self.drinks.values()]
        mean = sum(costs) / len(costs) if costs else 0
        obs = (sum(self._cycle_samples[-12:]) / len(self._cycle_samples[-12:])) if self._cycle_samples else None
        return {"menu_mean_s_per_drink": round(mean, 1),
                "menu_drinks_per_hour": round(3600 / mean, 1) if mean else None,
                "observed_s_per_drink": round(obs, 1) if obs else None,
                "observed_drinks_per_hour": round(3600 / obs, 1) if obs else None,
                "samples": len(self._cycle_samples), "calibration": round(self._calibration(), 2)}

    def wait_info(self, snap_queue: list[dict[str, Any]] | None = None,
                  pumps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """What a guest about to order should know: estimated wait, queue length, quick picks, batch hint."""
        q = snap_queue if snap_queue is not None else self.snapshot()["queue"]
        queued = [x for x in q if x["status"] == "queued"]
        pumps = pumps if pumps is not None else self.store.list_pumps()
        cal = self._calibration()
        tail = 0.0
        if q:
            last = q[-1]
            tail = last.get("eta_machine_s") or 0.0
        costs = {d["id"]: self.drink_cost_s(d, pumps) for d in self.drinks.values()}
        mean_cost = sum(c["cost"] for c in costs.values()) / max(1, len(costs))
        mean_lat = sum(c["latency"] for c in costs.values()) / max(1, len(costs))
        if queued:
            new_eta = tail + mean_cost * cal
        elif q:     # only drinks already on the table: you're loaded next, then one lap
            new_eta = mean_cost * cal + mean_lat - mean_cost
        else:
            new_eta = mean_lat - mean_cost
        busy_after = float(self.mcfg.get("batch_hint_wait_s", 900))
        counts: dict[str, int] = {}
        for x in queued:
            counts[x["drink"]] = counts.get(x["drink"], 0) + 1
        batch = sorted(((n, name) for name, n in counts.items() if n >= int(self.mcfg.get("batch_hint_min", 4))),
                       reverse=True)
        quick = sorted((c["cost"], did) for did, c in costs.items())[:3]
        return {"queue_len": len(queued), "in_flight": len(q) - len(queued),
                "eta_s": round(new_eta / self.sim_speed), "eta_machine_s": round(new_eta),
                "busy": new_eta >= busy_after,
                "quick": [{"id": did, "name": self.drinks[did]["name"], "cost_s": round(c)} for c, did in quick],
                "batch_hint": [f"{n}x {name} queued - pre-batch a jug of it by hand to clear the line"
                               for n, name in batch],
                "max_active_per_guest": int(self.mcfg.get("max_active_orders_per_guest", 2)),
                "sim_speed": self.sim_speed}

    # ----------------------------------------------------------- recipes / menu profiles
    def _apply_recipes(self, recipes: dict[str, Any]) -> None:
        self.recipes = recipes
        self.profile = recipes.get("profile", "classic")
        self.drinks = {d["id"]: d for d in recipes.get("drinks", [])}
        self.ingredients = recipes.get("ingredients", {})

    def theme(self) -> str:
        mode = self.store.get_setting("seasonal_theme", self.mcfg.get("seasonal_theme", "auto"))
        if mode == "off":
            return ""
        if mode == "on":
            return self.recipes.get("theme") or "christmas"
        return self.recipes.get("theme") or ""

    def loadout(self) -> list[dict[str, Any]]:
        out = []
        for pid, spec in sorted((self.recipes.get("loadout") or {}).items(), key=lambda kv: int(kv[0])):
            spec = spec if isinstance(spec, dict) else {"ingredient": spec}
            ing = spec.get("ingredient")
            out.append({"pump": int(pid), "ingredient": ing,
                        "name": self.ingredients.get(ing, {}).get("name", ing) if ing else "— empty —",
                        "capacity_ml": float(spec.get("capacity_ml", 750)), "note": spec.get("note", "")})
        return out

    def menu_info(self) -> dict[str, Any]:
        pumps = {p["id"]: p for p in self.store.list_pumps()}
        lo = self.loadout()
        return {"profile": self.profile, "title": self.recipes.get("title") or self.profile.title(),
                "profiles": list_profiles(), "theme": self.theme(),
                "theme_mode": self.store.get_setting("seasonal_theme", self.mcfg.get("seasonal_theme", "auto")),
                "loadout": lo, "hand_toppers": self.recipes.get("hand_toppers", []),
                "drinks": [{"id": d["id"], "name": d["name"], "emoji": drink_emoji(d),
                            "description": d.get("description") or "",
                            "tags": d.get("tags") or []} for d in self.recipes.get("drinks") or []],
                "loadout_applied": bool(lo) and all(pumps.get(x["pump"], {}).get("ingredient") == x["ingredient"] for x in lo)}

    def _busy_orders(self) -> int:
        return len(self.store.orders_with_status("queued", "waiting_glass", "in_progress", "ready"))

    def set_menu_profile(self, profile: str) -> dict[str, Any]:
        if self._busy_orders():
            raise ValueError("Finish or clear the queue before switching menus")
        self._apply_recipes(load_recipes(profile=profile))
        self.store.set_setting("menu_profile", self.profile)
        log.info("Menu profile -> %s (%d drinks)", self.profile, len(self.drinks))
        self.publish(force=True)
        return self.menu_info()

    def apply_loadout(self) -> dict[str, Any]:
        """Map pumps to the profile's bottle loadout and mark them full (call after physically swapping bottles)."""
        if self._busy_orders():
            raise ValueError("Finish or clear the queue before swapping bottles")
        lo = self.loadout()
        if not lo:
            raise ValueError("This menu has no bottle loadout")
        for x in lo:
            self.store.update_pump(x["pump"], ingredient=x["ingredient"], capacity_ml=x["capacity_ml"],
                                   level_ml=x["capacity_ml"] if x["ingredient"] else 0)
        self.publish(force=True)
        return self.menu_info()

    def set_theme_mode(self, mode: str) -> dict[str, Any]:
        if mode not in ("auto", "on", "off"):
            raise ValueError("theme must be auto, on or off")
        self.store.set_setting("seasonal_theme", mode)
        self.publish(force=True)
        return self.menu_info()

    def _committed_ml(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for o in self.store.orders_with_status("queued", "waiting_glass", "in_progress"):
            st = self.stage.get(o["id"], {})
            if st.get("pour"):
                continue
            for ing, ml in self.drinks.get(o["drink_id"], {}).get("ingredients", {}).items():
                out[ing] = out.get(ing, 0.0) + float(ml)
        return out

    def plan(self, drink: dict[str, Any], committed: dict[str, float] | None = None,
             pumps: list[dict[str, Any]] | None = None) -> list[PumpJob]:
        pumps = [p for p in (pumps if pumps is not None else self.store.list_pumps()) if p["enabled"]]
        committed = committed or {}
        jobs: list[PumpJob] = []
        for ing, ml in drink["ingredients"].items():
            ml = float(ml)
            cands = sorted([p for p in pumps if p["ingredient"] == ing], key=lambda p: -p["level_ml"])
            name = self.ingredients.get(ing, {}).get("name", ing)
            if not cands:
                raise Unavailable(f"{name} not loaded")
            if sum(p["level_ml"] for p in cands) - committed.get(ing, 0.0) < ml:
                raise Unavailable(f"Out of {name}")
            remaining = ml
            for p in cands:
                take = min(remaining, max(0.0, p["level_ml"]))
                if take <= 0:
                    continue
                jobs.append(PumpJob(p["id"], ing, take, float(p["ml_per_sec"])))
                remaining -= take
                if remaining <= 1e-6:
                    break
        return jobs

    def estimate_seconds(self, jobs: list[PumpJob]) -> float:
        if not jobs:
            return 0.0
        lanes = [0.0] * self.ctrl.concurrency
        for s in sorted((j.seconds for j in jobs), reverse=True):
            lanes[lanes.index(min(lanes))] += s
        return max(lanes)

    def stages_for(self, d: dict[str, Any]) -> list[str]:
        st = ["load"]
        if d.get("ice_g", 0) > 0 and self.ice.enabled:
            st.append("ice")
        st.append("pour")
        if d.get("method") == "stir" and self.stirrer.enabled:
            st.append("stir")
        return st

    def menu(self) -> list[dict[str, Any]]:
        committed = self._committed_ml()
        ice_level = self.ice.level_g()
        out = []
        for d in self.drinks.values():
            item = {k: d.get(k) for k in ("id", "name", "description", "colors", "glass", "finish", "tags",
                                           "method", "ice_g", "stir_s", "emoji", "garnish", "top", "base")}
            item["ingredients"] = [{"id": i, "name": self.ingredients.get(i, {}).get("name", i), "ml": ml}
                                   for i, ml in d["ingredients"].items()]
            item["total_ml"] = sum(float(v) for v in d["ingredients"].values())
            abv = sum(float(ml) * self.ingredients.get(i, {}).get("abv", 0) for i, ml in d["ingredients"].items())
            tops = d.get("top") or []
            abv += sum(t["ml"] * t.get("abv", 0) for t in tops)
            vol = item["total_ml"] + sum(t["ml"] for t in tops)
            item["abv"] = round(abv / vol, 1) if vol else 0
            item["stages"] = self.stages_for(d)
            item["no_ice"] = bool(d.get("ice_g")) and (not self.ice.enabled or self.ice.fault is not None
                                                        or (ice_level is not None and ice_level < d["ice_g"]))
            try:
                jobs = self.plan(d, committed)
                item["available"], item["reason"] = True, ""
                item["pour_seconds"] = round(self.estimate_seconds(jobs))
            except Unavailable as exc:
                item["available"], item["reason"], item["pour_seconds"] = False, str(exc), None
            out.append(item)
        return out

    # ------------------------------------------------------------ ordering
    def place_order(self, guest: str, drink_id: str, client: str = "") -> dict[str, Any]:
        guest = " ".join(guest.split())[:24]
        if not guest:
            raise ValueError("Please enter your name")
        drink = self.drinks.get(drink_id)
        if not drink:
            raise ValueError("Unknown drink")
        if self.store.count_active() >= int(self.mcfg.get("max_queue", 30)):
            raise ValueError("The queue is full - try again in a few minutes")
        limit = int(self.mcfg.get("max_active_orders_per_guest", 2))
        if limit > 0 and self.store.count_active(guest, client[:64]) >= limit:
            raise ValueError("You already have " + ("a drink" if limit == 1 else f"{limit} drinks")
                             + " in the queue - enjoy those first!")
        try:
            self.plan(drink, self._committed_ml())
        except Unavailable as exc:
            raise ValueError(f"Sorry, {drink['name']} is unavailable: {exc}") from exc
        order = self.store.add_order(guest, drink_id, drink["name"],
                                     sum(float(v) for v in drink["ingredients"].values()), client=client[:64])
        log.info("Order #%s %s for %s", order["id"], drink["name"], guest)
        self._wake.set()
        self.publish(force=True)
        return order

    def guest_go(self, order_id: int, token: str) -> bool:
        o = self.store.get_order(order_id)
        if not o or o["token"] != token or o["status"] != "waiting_glass":
            return False
        self._go.add(order_id)
        return True

    def guest_cancel(self, order_id: int, token: str) -> bool:
        o = self.store.get_order(order_id)
        if not o or o["token"] != token:
            return False
        ok = self.store.cancel(order_id, "cancelled by guest")
        self.publish(force=True)
        return ok

    # ------------------------------------------------------------- snapshot
    def _progress(self, o: dict[str, Any]) -> float:
        d = self.drinks.get(o["drink_id"], {})
        if o["status"] in ("ready", "done"):
            return 1.0
        if o["status"] != "in_progress" or not d:
            return 0.0
        stages = self.stages_for(d)
        st = self.stage.get(o["id"], {})
        done = sum(1 for s in stages if st.get(s)) + (st.get("pour_frac", 0.0) if not st.get("pour") else 0.0)
        return round(min(0.97, done / (len(stages) + 1)), 3)

    def snapshot(self) -> dict[str, Any]:
        active = self.store.active_orders()
        queue, eta, n = [], 0.0, 0
        pumps = self.store.list_pumps()            # one query per snapshot, not one per order
        cal = self._calibration()
        # drinks already on the table / at A drain first: ~one pipeline cost each, at most 3 in parallel stations
        ahead = 0.0
        cost_cache: dict[str, dict[str, float]] = {}
        for o in active:
            d = self.drinks.get(o["drink_id"])
            if d and o["drink_id"] not in cost_cache:
                cost_cache[o["drink_id"]] = self.drink_cost_s(d, pumps)
            c = cost_cache.get(o["drink_id"], {"cost": 30.0, "latency": 60.0})
            if o["status"] == "queued":
                n += 1
                ahead += c["cost"] * cal
                # loaded after everything ahead of it, then rides once round the table
                eta = ahead + c["latency"] - c["cost"]
            elif o["status"] == "waiting_glass":
                ahead += c["cost"] * cal
            pos = n if o["status"] == "queued" else 0
            queue.append({"id": o["id"], "guest": o["guest"], "drink": o["drink_name"], "drink_id": o["drink_id"],
                          "emoji": drink_emoji(d),
                          "status": o["status"], "station": o["station"], "progress": self._progress(o),
                          "position": pos, "slot": o["slot"],
                          "stages": self.stages_for(d) if d else [],
                          "stages_done": [k for k, v in self.stage.get(o["id"], {}).items() if v is True],
                          "eta_s": round(eta / self.sim_speed) if o["status"] == "queued" else 0,
                          "eta_machine_s": round(eta) if o["status"] == "queued" else 0, "message": o["message"]})
        recent = [{"id": o["id"], "guest": o["guest"], "drink": o["drink_name"],
                   "emoji": drink_emoji(self.drinks.get(o["drink_id"])),
                   "status": o["status"],
                   "message": o["message"], "finished": o["finished"]} for o in self.store.recent_orders(8)]
        by_id = {o["id"]: o for o in active}
        slots = []
        for s, oid in enumerate(self.slots):
            o = by_id.get(oid) if oid else None
            slots.append({"slot": s, "position": self.tt.station_of(s), "order_id": oid,
                          "guest": o["guest"] if o else None, "drink": o["drink_name"] if o else None,
                          "emoji": drink_emoji(self.drinks.get(o["drink_id"])) if o else None,
                          "status": o["status"] if o else None})
        return {
            "type": "snapshot",
            "machine": {"name": self.mcfg.get("name", "Cocktail Machine"), "state": self.state,
                        "message": self.message, "paused": self.paused, "maintenance": self.maintenance,
                        "estop": self.inputs.estop_pressed(), "simulation": self.sim,
                        "menu_profile": self.profile, "theme": self.theme(), "sim_speed": self.sim_speed},
            "carousel": {"index": self.tt.index, "homed": self.tt.homed, "moving": self.tt.moving,
                         "slots": slots, "stations": dict(self.car["stations"]), "busy": dict(self.station_busy)},
            "ice": {"level_g": None if self.ice.level_g() is None else round(self.ice.level_g()),
                    "capacity_g": self.cfg["ice"].get("capacity_g", 1100), "fault": self.ice.fault,
                    "jams": self.ice.jams, "enabled": self.ice.enabled},
            "stir": {"homed": self.stirrer.z_homed, "up": self.stirrer.is_up, "z_mm": round(self.stirrer.z_mm, 1),
                     "busy": self.stirrer.busy, "enabled": self.stirrer.enabled},
            "interlocks": self.il.rotation_blockers(),
            "alerts": self.alerts[-5:],
            "queue": queue,
            "wait": self.wait_info(queue, pumps),
            "recent": recent,
            "served": self.store.stats()["served"],
            "ts": time.time(),
        }

    def publish(self, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last_publish < 0.2:
            return
        self._last_publish = now
        try:
            self.events.publish(self.snapshot())
        except Exception:  # pragma: no cover
            log.exception("publish failed")

    def _set_state(self, state: str, message: str = "") -> None:
        changed = (state, message) != (self.state, self.message)
        self.state, self.message = state, message
        try:
            self.indicator.set_state(state)
        except Exception:
            pass
        if changed:
            self.publish(force=True)

    def _alert(self, msg: str) -> None:
        log.warning("ALERT: %s", msg)
        self.alerts.append(f"{time.strftime('%H:%M:%S')} {msg}")
        self.alerts = self.alerts[-20:]

    # --------------------------------------------------------------- homing
    def home_all(self) -> None:
        """Stir Z up first (so the spoon can't hit a glass), then the turntable."""
        if self.inputs.estop_pressed():
            raise InterlockError("release the e-stop first")
        self.hw.stepper_enable.on()
        self.stirrer.home()
        self.tt.home()
        # the physical slot <-> order mapping is unknown after a (re)home
        for s, oid in enumerate(self.slots):
            if oid is not None:
                o = self.store.get_order(oid)
                if o and o["status"] == "in_progress":
                    self.store.update_order(oid, status="failed", message="re-homed mid-drink - see the host",
                                            finished=time.time(), station="")
                elif o and o["status"] == "ready":
                    self.store.update_order(oid, status="done", message="collected", finished=time.time())
            self.slots[s] = None
        self.stage.clear()
        self._estop_latched = False
        self._home_error = ""

    # --------------------------------------------------------------- worker
    def _in_flight(self) -> bool:
        return any(o is not None for o in self.slots)

    def _on_estop(self) -> None:
        if not self._estop_handled:
            self._estop_handled = True
            self._estop_latched = True
            self.ctrl.stop_all()
            self.hw.ice_motor.stop()
            self.stirrer.stop()
            self.hw.stepper_enable.off()
            self.tt.homed = False          # 12 V actuator rail is cut: positions are no longer trusted
            self.stirrer.z_homed = False
            for o in self.store.orders_with_status("waiting_glass"):
                self.store.update_order(o["id"], status="queued", message="Paused by e-stop", station="")
            for s, oid in enumerate(self.slots):
                if oid is None:
                    continue
                o = self.store.get_order(oid)
                if o and o["status"] == "in_progress":
                    self.store.update_order(oid, status="failed", station="", finished=time.time(),
                                            message="Stopped by e-stop - the host will sort out your drink")
                elif o and o["status"] == "ready":
                    self.store.update_order(oid, status="done", finished=time.time(),
                                            message="Collect your drink from the turntable")
                self.slots[s] = None
            self.stage.clear()
            self._alert("E-STOP pressed - all actuators off; re-home required")
        self._set_state("estop", "Emergency stop pressed - release, then Home in Admin")

    def _loop(self) -> None:
        self.bank.all_off()
        while not self._stop.is_set():
            try:
                if self.inputs.estop_pressed():
                    self._on_estop()
                    time.sleep(0.05)
                    continue
                self._estop_handled = False
                if self.maintenance:
                    time.sleep(0.05)
                    continue
                if not (self.tt.homed and self.stirrer.clear_of_table):
                    if self.mcfg.get("auto_home", True) and not self._estop_latched and not self._home_error:
                        self._set_state("homing", "Homing stir spoon and turntable...")
                        with self.hw_lock:
                            try:
                                self.home_all()
                            except Exception as exc:
                                self._home_error = str(exc)
                                self._alert(f"homing failed: {exc}")
                        continue
                    self._set_state("needs_home", self._home_error or "Press Home in Admin to start")
                    self._wake.wait(0.3)
                    self._wake.clear()
                    continue
                if self.paused and not self._in_flight():
                    self._set_state("paused", "Bar is paused")
                    self._wake.wait(0.3)
                    self._wake.clear()
                    continue
                with self.hw_lock:
                    worked = self._cycle()
                if not worked:
                    self._set_state("idle")
                    self._wake.wait(0.2)
                    self._wake.clear()
            except InterlockError as exc:
                log.warning("interlock: %s", exc)
                time.sleep(0.1)
            except Exception:
                log.exception("scheduler error")
                self.bank.all_off()
                self.hw.ice_motor.stop()
                self.stirrer.stop()
                time.sleep(0.5)

    def _needs(self, oid: int, station: str) -> bool:
        o = self.store.get_order(oid)
        if not o or o["status"] != "in_progress":
            return False
        d = self.drinks.get(o["drink_id"], {})
        st = self.stage.setdefault(oid, {})
        if station == "ice":
            return "ice" in self.stages_for(d) and not st.get("ice")
        if station == "pour":
            return not st.get("pour") and (st.get("ice") or "ice" not in self.stages_for(d))
        if station == "stir":
            return "stir" in self.stages_for(d) and st.get("pour") and not st.get("stir")
        return False

    def _complete(self, oid: int) -> bool:
        o = self.store.get_order(oid)
        d = self.drinks.get(o["drink_id"], {}) if o else {}
        st = self.stage.get(oid, {})
        return bool(o) and all(st.get(s) for s in self.stages_for(d))

    def _must_move(self, loading_slot: int | None = None) -> bool:
        a = self.tt.slot_at("load")
        for s, oid in enumerate(self.slots):
            if oid is None:
                continue
            o = self.store.get_order(oid)
            if o and o["status"] == "in_progress":
                return True
            if o and o["status"] == "ready" and s != a:
                return True
        return loading_slot is not None

    def _cycle(self) -> bool:
        at = {st: self.tt.slot_at(st) for st in self.STATIONS}
        a_slot = at["load"]
        # ---- pickup at A
        ready_here = self._try_pickup(a_slot)
        # ---- work list
        tasks: list[tuple[str, Callable[[], None]]] = []
        for st in ("ice", "pour", "stir"):
            soid = self.slots[at[st]]
            if soid is not None and self._needs(soid, st):
                tasks.append((st, lambda st=st, soid=soid: self._run_station(st, soid)))
        load_ok = (self.slots[a_slot] is None and not self.paused and self.store.next_queued() is not None)
        must_move = self._must_move()
        if ready_here is not None and not tasks and not load_ok:
            held = time.monotonic() - self._arrived.get(ready_here["id"], 0)
            if held * self.sim_speed < float(self.mcfg.get("pickup_hold_s", 60)) or not must_move:
                self._set_state("pickup", f"{ready_here['guest']}: your {ready_here['drink_name']} is ready!")
                self._wake.wait(0.1)
                return True
        if not tasks and not load_ok and not must_move:
            return False
        self._set_state("running", "")
        others_done = threading.Event()
        threads = [threading.Thread(target=self._guard(name, fn), name=f"st-{name}", daemon=True)
                   for name, fn in tasks]
        load_thread = None
        if load_ok:
            load_thread = threading.Thread(target=self._guard("load", lambda: self._load(a_slot, others_done)),
                                           name="st-load", daemon=True)
            load_thread.start()
        elif (ready_here is not None and tasks and not self.paused and self.store.next_queued() is not None):
            # swap at A: while the other stations work, the guest takes their drink and the next guest puts a
            # glass in the same holder - otherwise every returning drink costs the bar a whole empty lap
            load_thread = threading.Thread(target=self._guard("load", lambda: self._swap_load(a_slot, others_done)),
                                           name="st-swap", daemon=True)
            load_thread.start()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        others_done.set()
        if load_thread:
            load_thread.join()
        if self.inputs.estop_pressed() or self._stop.is_set():
            return True
        # ---- rotate?
        if not self._must_move():
            return True
        if ready_here is not None:
            ready_here = self._try_pickup(a_slot)
        if ready_here is not None:
            held = time.monotonic() - self._arrived.get(ready_here["id"], 0)
            if held * self.sim_speed < float(self.mcfg.get("pickup_hold_s", 60)):
                return True   # don't whisk a finished drink away from a guest reaching for it
        drip = float(self.car.get("drip_delay_s", 2.0))
        while (time.monotonic() - self.bank.last_off) * self.sim_speed < drip:
            time.sleep(0.02)
        k = self._express_k()
        self._set_state("moving", "Turntable moving" if k == 1 else f"Turntable moving {k} stations")
        self.tt.advance(k)
        self._after_move()
        return True

    def _next_station(self, oid: int) -> str:
        """Where this glass needs to go next: the first unfinished station of its recipe, else A (pickup)."""
        o = self.store.get_order(oid)
        if not o or o["status"] != "in_progress":
            return "load"
        d = self.drinks.get(o["drink_id"], {})
        st = self.stage.get(oid, {})
        for name in self.stages_for(d):
            if not st.get(name):
                return name
        return "load"

    def _express_k(self) -> int:
        """v2.2 express moves: turn as many indexes as possible in one move, so a glass never stops at a
        station its recipe doesn't use (wine skips ice/stir, a shaken-style build skips stir) and the finished
        drink goes straight back to A.  k = smallest distance any glass has to its next stop; an empty slot
        counts as wanting A when guests are queued.  With a full table this is 1 (normal pipelining)."""
        n = self.tt.n
        if not self.car.get("express_moves", True):
            return 1
        stations = self.car["stations"]
        want_load = not self.paused and self.store.next_queued() is not None
        best = n
        for s, oid in enumerate(self.slots):
            pos = self.tt.station_of(s)
            if oid is None:
                if not want_load:
                    continue
                target = stations["load"]
            else:
                target = stations[self._next_station(oid)]
            k = (target - pos) % n
            if k:
                best = min(best, k)
        return 1 if best >= n else best

    def _swap_load(self, a_slot: int, others_done: threading.Event) -> None:
        while not others_done.is_set() and not self._stop.is_set():
            if self._try_pickup(a_slot) is None and self.slots[a_slot] is None:
                self._load(a_slot, others_done)
                return
            others_done.wait(0.05)

    def _try_pickup(self, a_slot: int) -> dict[str, Any] | None:
        """Handle the slot at A. Returns the ready order still waiting there, else None."""
        oid = self.slots[a_slot]
        if oid is None:
            return None
        o = self.store.get_order(oid)
        if o is None or o["status"] in ("cancelled", "failed", "done"):
            self.slots[a_slot] = None
            return None
        if o["status"] != "ready":
            return None
        if self._picked_up(oid):
            failed = self.stage.get(oid, {}).get("failed")
            self.store.update_order(oid, status="failed" if failed else "done",
                                    message=failed or "Enjoy!", finished=time.time(), station="")
            self.slots[a_slot] = None
            self.stage.pop(oid, None)
            self._arrived.pop(oid, None)
            self.publish(force=True)
            return None
        return o

    def _guard(self, name: str, fn: Callable[[], None]) -> Callable[[], None]:
        def run() -> None:
            try:
                fn()
            except InterlockError as exc:
                log.warning("%s station: %s", name, exc)
            except Exception:
                log.exception("%s station failed", name)
            finally:
                self.station_busy[name] = ""
        return run

    def _after_move(self) -> None:
        names = {v: k for k, v in self.car["stations"].items()}
        for s, oid in enumerate(self.slots):
            if oid is None:
                continue
            o = self.store.get_order(oid)
            if not o:
                continue
            pos = self.tt.station_of(s)
            here = names.get(pos, "transit")
            if o["status"] == "in_progress":
                if here == "load" and self._complete(oid):
                    self.store.update_order(oid, status="ready", station="pickup",
                                            message="Ready! Take your drink from the front of the turntable")
                    self._arrived[oid] = time.monotonic()
                    self._note_ready(oid)
                elif self._complete(oid):
                    self.store.update_order(oid, station="to_pickup", message="On its way to pickup")
                elif here in ("ice", "pour", "stir") and self._needs(oid, here):
                    self.store.update_order(oid, station=here)
                else:
                    self.store.update_order(oid, station="transit")
            elif o["status"] == "ready" and here == "load":
                self._arrived[oid] = time.monotonic()
        self.publish(force=True)

    def _picked_up(self, oid: int | None = None) -> bool:
        if self.sim and self.hw.world and self.hw.world.auto_glass:
            # simulated guest grabs the drink a few (sim) seconds after it arrives
            arrived = self._arrived.get(oid, 0.0) if oid else 0.0
            if (time.monotonic() - arrived) * self.sim_speed < float(self.mcfg.get("sim_pickup_s", 4.0)):
                return False
            self.hw.world.remove_glass("load")
            return True
        return not self.hw.ir["load"].read()

    # ------------------------------------------------------------ stations
    def _load(self, slot: int, others_done: threading.Event) -> None:
        order = self.store.next_queued()
        if not order:
            return
        oid = order["id"]
        d = self.drinks.get(order["drink_id"])
        try:
            if not d:
                raise Unavailable("recipe removed")
            self.plan(d)
        except Unavailable as exc:
            self.store.update_order(oid, status="failed", message=str(exc), finished=time.time())
            return
        self.station_busy["load"] = order["guest"]
        self.store.update_order(oid, status="waiting_glass", station="load",
                                message="Place your glass in the holder at the front of the turntable")
        self.publish(force=True)
        try:
            self.indicator.set_state("waiting_glass")
        except Exception:
            pass
        t0 = time.monotonic()
        result = self._wait_for_glass(order, others_done, must_move=self._must_move())
        self._go.discard(oid)
        waited = (time.monotonic() - t0) * self.sim_speed + float(order.get("wait_s") or 0)
        if result == "go":
            self.slots[slot] = oid
            self.stage[oid] = {"load": True}
            self.store.update_order(oid, status="in_progress", station="loaded", slot=slot, started=time.time(),
                                    message="Glass loaded - here we go!", wait_s=waited)
        elif result == "yield":
            if waited >= float(self.mcfg.get("glass_wait_timeout_s", 180)):
                self.store.update_order(oid, status="missed", message="No glass placed in time",
                                        finished=time.time(), wait_s=waited, station="")
            else:
                self.store.update_order(oid, status="queued", station="", wait_s=waited,
                                        message="Turntable is moving other drinks - you're next, hang on")
        elif result == "timeout":
            self.store.update_order(oid, status="missed", message="No glass placed in time",
                                    finished=time.time(), wait_s=waited, station="")
        elif result == "estop":
            self.store.update_order(oid, status="queued", station="", message="Paused by e-stop")
        self.publish(force=True)

    def _wait_for_glass(self, order: dict[str, Any], others_done: threading.Event, must_move: bool) -> str:
        mode = self.mcfg.get("glass_detect", "auto")
        if mode == "none":
            return "go"
        sp = self.sim_speed if self.sim else 1
        total = float(self.mcfg.get("glass_wait_timeout_s", 180)) - float(order.get("wait_s") or 0)
        settle = float(self.mcfg.get("glass_settle_s", 1.0)) / sp
        load_wait = float(self.car.get("load_wait_s", 25)) / sp
        ir = self.hw.ir["load"]
        world = self.hw.world
        t0 = time.monotonic()
        seen_empty = not ir.read()
        present_since = None
        if not seen_empty:
            if world and world.auto_glass:
                world.remove_glass("load")      # simulated host clears a leftover glass
            else:
                self.store.update_order(order["id"], message="Please remove the old glass from the front holder, "
                                                             "then place yours")
                self.publish(force=True)
        self.inputs.button_pressed()
        while not self._stop.is_set():
            if self.inputs.estop_pressed():
                return "estop"
            cur = self.store.get_order(order["id"])
            if not cur or cur["status"] != "waiting_glass":
                return "cancelled"
            el = time.monotonic() - t0
            if world and world.auto_glass and el > world.place_delay_s / sp and not world.glass[world.slot_at("load")]:
                world.place_glass("load")
            if order["id"] in self._go and mode in ("auto", "phone"):
                return "go"
            if self.inputs.button_pressed() and mode in ("auto", "button"):
                return "go"
            if mode == "auto":
                present = ir.read()
                if not present:
                    seen_empty, present_since = True, None
                elif seen_empty:
                    present_since = present_since or time.monotonic()
                    if time.monotonic() - present_since >= settle:
                        return "go"
            if el > total / sp:
                return "timeout"
            if must_move and others_done.is_set() and el > load_wait:
                return "yield"
            time.sleep(0.02)
        return "cancelled"

    def _run_station(self, station: str, oid: int) -> None:
        o = self.store.get_order(oid)
        if not o:
            return
        d = self.drinks[o["drink_id"]]
        self.station_busy[station] = o["guest"]
        self.store.update_order(oid, station=station)
        self.publish(force=True)
        st = self.stage.setdefault(oid, {})
        stop = lambda: self.inputs.estop_pressed() or self._stop.is_set()  # noqa: E731
        if station == "ice":
            if not self.hw.ir["ice"].read():
                time.sleep(0.5 / self.sim_speed)
            if not self.hw.ir["ice"].read():
                st["ice"] = True
                self._note(oid, "No glass seen at the ice station - skipped ice")
                return
            got, msg = self.ice.dispense(float(d["ice_g"]), stop)
            if stop():
                return
            st["ice"] = True
            self.store.update_order(oid, ice_g=round(got))
            if msg:
                self._note(oid, f"Less ice than planned ({round(got)} g): {msg}")
                self._alert(f"Ice station: {msg}")
        elif station == "pour":
            self._pour(oid, d, st)
        elif station == "stir":
            if not self.hw.ir["stir"].read():
                st["stir"] = True
                self._note(oid, "No glass seen at the stir station - skipped stir")
                return
            msg = self.stirrer.stir(float(d.get("stir_s", 12)), stop)
            if stop():
                return
            st["stir"] = True
            if msg:
                self._note(oid, f"Stir: {msg}")
        self.publish(force=True)

    def _note(self, oid: int, msg: str) -> None:
        log.info("Order #%s: %s", oid, msg)
        self.store.update_order(oid, message=msg)

    def _pour(self, oid: int, d: dict[str, Any], st: dict[str, Any]) -> None:
        try:
            jobs = self.plan(d)
        except Unavailable as exc:
            self._fail_slot(oid, str(exc))
            return
        self.il.check_station()
        baseline = None
        if self.scale is not None:
            g = self.scale.grams()
            if g is not None and g < self.glass_min_g:
                time.sleep(0.5 / self.sim_speed)
                g = self.scale.grams()
                if g is not None and g < self.glass_min_g:
                    self._fail_slot(oid, "No glass on the pour station")
                    return
            baseline = g

        def on_progress(p: float, _d: dict[int, float]) -> None:
            st["pour_frac"] = p
            self.publish()

        try:
            dispensed = self.ctrl.run(jobs, progress=on_progress)
        except PourAborted as exc:
            self._fail_slot(oid, f"Pour stopped ({exc}) - see the host")
            return
        for pid, ml in dispensed.items():
            if ml > 0:
                self.store.consume(pid, ml)
        st["pour"] = True
        st["pour_frac"] = 1.0
        measured = None
        if self.scale is not None and baseline is not None:
            time.sleep(0.3 / self.sim_speed)
            g = self.scale.grams()
            if g is not None:
                measured = round(g - baseline, 1)
                expected = sum(j.ml for j in jobs)
                if measured < expected * float(self.mcfg.get("verify_tolerance", 0.6)):
                    self._note(oid, f"Short pour ({measured:.0f} g of ~{expected:.0f} ml) - a bottle may be empty")
                    self._alert(f"Short pour on order #{oid}")
        self.store.update_order(oid, measured_g=measured)

    def _fail_slot(self, oid: int, msg: str) -> None:
        """Mark failed but keep the glass on its slot; it rides back to A for removal."""
        self.store.update_order(oid, status="ready", station="to_pickup", message=msg)
        st = self.stage.setdefault(oid, {})
        for k in ("ice", "pour", "stir"):
            st[k] = True
        st["failed"] = msg
        self._alert(msg)

    # ---------------------------------------------------------- maintenance
    def _maint(self, name: str, fn, *args) -> None:
        if not self.hw_lock.acquire(timeout=0.5):
            raise RuntimeError("Machine is busy - pause the bar and wait for the turntable to clear")

        def run() -> None:
            try:
                self.maintenance = name
                self._set_state("maintenance", name)
                fn(*args)
            except PourAborted as exc:
                log.warning("%s aborted: %s", name, exc)
            except Exception as exc:
                log.exception("maintenance %s failed", name)
                self._alert(f"{name} failed: {exc}")
            finally:
                self.maintenance = None
                self.hw_lock.release()
                self._set_state("idle")
                self._wake.set()

        threading.Thread(target=run, daemon=True, name=f"maint-{name}").start()

    def _pump(self, pump_id: int) -> dict[str, Any]:
        p = self.store.get_pump(pump_id)
        if not p:
            raise ValueError(f"No pump {pump_id}")
        return p

    def prime(self, pump_id: int, seconds: float = 6.0) -> None:
        p = self._pump(pump_id)
        seconds = max(0.2, min(float(seconds), 30.0))
        self._maint(f"Priming pump {pump_id}", self.ctrl.run_single, pump_id, seconds, p["ml_per_sec"])

    def calibrate_run(self, pump_id: int, seconds: float = 20.0) -> None:
        self._pump(pump_id)
        seconds = max(2.0, min(float(seconds), 60.0))
        self._calib[pump_id] = seconds
        self._maint(f"Calibrating pump {pump_id} ({seconds:.0f}s)", self.ctrl.run_single, pump_id, seconds, 1.0)

    def calibrate_set(self, pump_id: int, measured_ml: float, seconds: float | None = None) -> dict[str, Any]:
        seconds = seconds or self._calib.get(pump_id)
        if not seconds:
            raise ValueError("Run the calibration pour first (or pass seconds)")
        if measured_ml <= 0:
            raise ValueError("measured_ml must be > 0")
        return self.store.update_pump(pump_id, ml_per_sec=round(float(measured_ml) / float(seconds), 4))

    def clean(self, seconds: float = 20.0) -> None:
        seconds = max(1.0, min(float(seconds), 60.0))
        jobs = [PumpJob(p["id"], "clean", seconds * p["ml_per_sec"], p["ml_per_sec"]) for p in self.store.list_pumps()]
        self._maint("Cleaning cycle", self.ctrl.run, jobs)

    def admin_home(self) -> None:
        self._home_error = ""
        self._maint("Homing", self.home_all)

    def admin_jog(self, indexes: int = 0, degrees: float = 0.0) -> None:
        if indexes and self._in_flight():
            raise RuntimeError("Glasses are on the turntable - finish or clear them before jogging")
        steps = int(indexes) * self.tt.steps_per_index or int(round(degrees / 360.0 * self.tt.steps_per_rev))
        if steps == 0:
            return
        if indexes and self.tt.homed:
            self._maint(f"Jog {indexes} index", self.tt.advance, int(indexes))
        else:
            self._maint(f"Jog {degrees:.1f} deg", self.tt.jog, steps)

    def ice_test(self, grams: float) -> None:
        self._maint(f"Ice test {grams:.0f} g", lambda: self.ice.dispense(float(grams)))

    def ice_reverse(self, seconds: float = 1.0) -> None:
        self._maint("Ice auger reverse", self.ice._run, "rev", max(0.1, min(float(seconds), 5.0)))

    def ice_clear_fault(self) -> None:
        self.ice.fault = None

    def ice_tare(self) -> dict[str, Any]:
        if self.hw.ice_scale is None:
            raise ValueError("No hopper load cell")
        self.hw.ice_scale.tare()
        self.store.set_setting("ice_scale_offset", self.hw.ice_scale.offset)
        return {"level_g": self.ice.level_g()}

    def ice_calibrate(self, known_g: float) -> dict[str, Any]:
        """Known weight in the (tared, empty) hopper -> hopper cell scale factor."""
        if self.hw.ice_scale is None:
            raise ValueError("No hopper load cell")
        try:
            self.hw.ice_scale.calibrate(known_g)
        except RuntimeError as exc:
            raise ValueError(str(exc)) from exc
        self.store.set_setting("ice_scale_factor", self.hw.ice_scale.scale_factor)
        return {"level_g": self.ice.level_g(), "scale_factor": self.hw.ice_scale.scale_factor}

    def stir_test(self, seconds: float = 5.0) -> None:
        self._maint("Stir test", self.stirrer.stir, max(1.0, min(float(seconds), 30.0)))

    def stir_rinse(self) -> None:
        self._maint("Rinse spoon", self.stirrer.rinse)

    def stop_maintenance(self) -> None:
        self.ctrl.stop_all()
        self.hw.ice_motor.stop()
        self.stirrer.stop()

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self.store.set_setting("paused", paused)
        self._wake.set()
        self.publish(force=True)

    def admin_cancel(self, order_id: int) -> bool:
        o = self.store.get_order(order_id)
        if not o:
            return False
        if o["status"] == "queued":
            ok = self.store.cancel(order_id, "cancelled by host")
        elif o["status"] == "waiting_glass":
            self.store.update_order(order_id, status="cancelled", message="cancelled by host", finished=time.time())
            ok = True
        elif o["status"] == "in_progress":
            if self.stage.get(order_id, {}).get("pour") is not True and self.station_busy.get("pour") == o["guest"]:
                self.ctrl.stop_all()
            self._fail_slot(order_id, "cancelled by host - glass returns to the front")
            ok = True
        else:
            ok = False
        self.publish(force=True)
        return ok

    # scale
    def scale_read(self) -> dict[str, Any]:
        if self.scale is None:
            return {"enabled": False}
        return {"enabled": True, "grams": self.scale.grams(), "raw": self.scale.read_raw(),
                "scale_factor": self.scale.scale_factor, "offset": self.scale.offset}

    def scale_tare(self) -> dict[str, Any]:
        if self.scale is None:
            raise ValueError("No scale")
        self.scale.tare()
        self.store.set_setting("scale_offset", self.scale.offset)
        return self.scale_read()

    def scale_calibrate(self, known_g: float) -> dict[str, Any]:
        if self.scale is None:
            raise ValueError("No scale")
        try:
            self.scale.calibrate(known_g)
        except RuntimeError as exc:
            raise ValueError(str(exc)) from exc
        self.store.set_setting("scale_factor", self.scale.scale_factor)
        return self.scale_read()
