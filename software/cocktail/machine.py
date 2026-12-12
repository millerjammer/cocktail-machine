"""The machine (v25 flat turntable): owns the hardware and runs the pipelined scheduler.

Turntable positions (0 = front, counter-clockwise seen from above; letters = CAD station names):
    0 S  load / pickup (scale)    3 N  pour (fixed nozzle, scale)    4 B  spin-mix
    1 D, 2 A, 5 C  waiting / drip-off
There are exactly 6 cup pucks, one per position, so at most 6 drinks are ever on the table. Everything else waits in
the queue until a puck comes back empty to S. Each cycle: every station works on the cup currently under it
*concurrently*, then - when the interlocks allow - the table indexes (one or more 60 deg steps).
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

from .config import drink_emoji, list_profiles, load_recipes
from . import debuglog
from .debuglog import dbg
from .recipes_user import (OVERLAY_KEY, apply_overlay, build_drink, build_ingredient, load_overlay, slugify,
                           unique_id)
from .carousel import InterlockError, Interlocks, SpinMixer, Turntable
from .db import Store
from .events import Broadcaster
from .hw import Hardware, build_hardware, list_serial_ports, pump_outputs
from .hw.marlin import MarlinError, pyserial_opener
from .pumps import PourAborted, PumpController, PumpJob

log = logging.getLogger("cocktail.machine")

STOP_OVERHEAD_S = 1.2     # per station visit: sensor checks, scale settle, scheduler hand-off (measured in the sim)
SPIN_ARM_S = 0.6          # arm engage + park (ETA only)
LOAD_S = 2.0             # glass placed + IR settle when the guest is already standing at A


class Unavailable(Exception):
    pass


class Machine:
    STATIONS = ("load", "pour", "mix")

    def __init__(self, cfg: dict[str, Any], recipes: dict[str, Any], store: Store,
                 broadcaster: Broadcaster | None = None, hardware: Hardware | None = None):
        self.cfg, self.recipes, self.store = cfg, recipes, store
        self.mcfg = cfg["machine"]
        self.events = broadcaster or Broadcaster()
        self.sim = bool(self.mcfg["simulation"])
        self.sim_speed = float(self.mcfg.get("sim_speed", 1.0)) if self.sim else 1.0
        store.seed_pumps(cfg.get("pumps", []))
        self.hw = hardware or build_hardware(cfg)
        self.bank, self.inputs, self.indicator = self.hw.pumps, self.hw.inputs, self.hw.indicator
        self._install_debug_hooks()
        self.pump_cfg = {int(p["id"]): dict(p) for p in cfg.get("pumps", [])}
        self._load_pump_speeds()
        self.car = cfg["carousel"]
        self._migrate_scale_wiring_swap(store)
        sd = cfg["hardware"].get("scale_defaults") or {}
        # cup detection: the load cells read the WHOLE puck+cup weight, so a cup is present when the reading is at
        # least (empty-puck reading + cup_min_g). Both are Admin-editable (Admin -> Load cells) and persisted.
        self.puck_g = float(store.get_setting("puck_g", sd.get("puck_g", 103.0)))
        self.cup_min_g = float(store.get_setting("cup_min_g", sd.get("cup_min_g", 10.0)))
        # per-stop empty-puck readings learned in Admin ("Use as empty puck"); they override puck_g for that scale
        self.puck_by_pos: dict[int, float] = {int(k): float(v) for k, v in
                                              (store.get_setting("puck_g_by_pos", {}) or {}).items()}
        # cup check timing: settle after the move, then poll until N consecutive readings are >= threshold and stable
        self.cup_settle_s = float(store.get_setting("cup_settle_s", sd.get("cup_settle_s", 1.0)))
        self.cup_timeout_s = float(store.get_setting("cup_timeout_s", sd.get("cup_timeout_s", 4.0)))
        self.cup_consecutive = int(store.get_setting("cup_consecutive", sd.get("cup_consecutive", 3)))
        self.cup_stable_g = float(store.get_setting("cup_stable_g", sd.get("cup_stable_g", 3.0)))
        self.debug_on = bool(store.get_setting("debug_logging", (cfg.get("logging") or {}).get("debug", True)))
        debuglog.set_debug(self.debug_on)
        store.trace = self._trace_order
        self.scale_specs = {int(x["pos"]): dict(x) for x in (cfg["hardware"].get("scales") or [])}
        for pos, spec in self.scale_specs.items():                 # Admin on/off beats config
            spec["enabled"] = bool(store.get_setting(f"scale{pos}_enabled", spec.get("enabled", False)))
            if spec["enabled"]:
                self.hw.scale_factory(pos)
        for pos, sc in list(self.hw.scales.items()):
            if not self.scale_specs.get(pos, {}).get("enabled", True):
                continue
            sc.scale_factor = float(store.get_setting(f"scale{pos}_factor", sc.scale_factor))
            sc.offset = float(store.get_setting(f"scale{pos}_offset", sc.offset))
        settings = {k: store.get_setting(k) for k in ("tt_steps_per_deg", "tt_home_offset_deg", "tt_offsets_deg",
                                                      "tt_speed_deg_s", "tt_accel_deg_s2", "tt_backlash_overshoot_deg", "spin_park_deg",
                                                      "spin_engage_deg", "spin_rpm", "spin_reverse_s", "spin_accel")}
        self.il = Interlocks(self.hw)
        self.tt = Turntable(self.hw, cfg, self.il, settings)
        self.mixer = SpinMixer(self.hw, cfg, self.il, self.sim_speed, settings)
        self.mixer.enabled = bool(store.get_setting("spin_enabled", self.mixer.enabled))    # Admin on/off beats config
        self.octo_error = ""
        if self.hw.world is not None and self.hw.extra.get("hybrid"):
            # hybrid (real Octopus): no simulated physics - the sim view follows the app's commanded table angle
            self.hw.world.angle_fn = lambda: self.tt.x
        self.ctrl = PumpController(self.bank, concurrency=self.mcfg.get("pour_concurrency", 4),
                                   max_pump_seconds=self.mcfg.get("max_pump_seconds", 150),
                                   sim_speed=self.sim_speed, estop=self.inputs.estop_pressed,
                                   interlock=lambda: "turntable moving" if self.tt.moving else None)

        self.overlay = load_overlay(store.get_setting(OVERLAY_KEY))      # Admin recipe edits (DB, survive git pull)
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
        # On boot the bar is CLOSED: it stays paused until the admin presses Resume bar / opens it (never restored
        # from the last session). Guests can still queue, exactly as when the host pauses the bar.
        self.paused = True
        store.set_setting("paused", True)
        self.position_assumed = False        # True while the table position is only assumed (boot), not really homed
        self._boot_pending = True
        self.alerts: list[str] = []
        self.hw_lock = threading.Lock()
        self.manual = False                       # Admin manual mode: the bar loop does nothing (no cup checks, no orders)
        self._move_gate = threading.Lock()        # one Admin move at a time; a second request is refused (409 busy), never queued
        self._scale_lock = threading.Lock()       # one live scale read for the Admin display at a time
        self._scales_last: list[dict[str, Any]] | None = None
        self._go: set[int] = set()            # guests who tapped "my glass is in place - Go!" (tier 2)
        self._here: set[int] = set()          # queued guests who tapped "I'm here" (tier 1): they are served before no-shows
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._last_publish = 0.0
        self._calib: dict[int, float] = {}
        self._calib_result: dict[int, dict[str, float]] = {}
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
        self._assume_home_on_boot()
        self._thread = threading.Thread(target=self._loop, name="scheduler", daemon=True)
        self._thread.start()
        log.info("Machine started (simulation=%s)", self.sim)

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        self.ctrl.stop_all()
        if self._thread:
            self._thread.join(timeout=10)
        self.ctrl.close()
        self.hw.close()

    def _assume_home_on_boot(self) -> None:
        """Boot: do NOT home. Assume the table is sitting at stop 0 (station 1) and tell Marlin so (G92), so jogs, go-to
        and Resume work without pressing Home. The Admin Home button still does a real G28 whenever Jim wants it."""
        self._boot_pending = False
        if self.mcfg.get("auto_home", False):
            return                                   # legacy option: the loop homes for real instead
        if self.inputs.estop_pressed():
            return                                   # e-stop held: stays 'needs home' until released and Home is pressed
        tt = self.tt
        try:
            self.octopus_connect()                   # pushes M92 / limits etc.
            x0 = tt.stop_angle(0)
            self.hw.octopus.command(f"G92 {tt.ax}{x0:.3f}")
        except MarlinError as exc:
            self._home_error = f"Octopus not reachable at start-up ({exc}) - press Home"
            log.warning("boot: %s", self._home_error)
            return
        tt.x, tt.index, tt.on_stop, tt.homed = x0, 0, True, True
        if self.mixer.arm == "unknown":
            self.mixer.arm = "parked"                # assumed parked (no servo move on boot)
        self.position_assumed = True
        log.info("Boot: bar closed; turntable position ASSUMED at stop 0 (X=%.3f), not homed", x0)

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
        self.mixer.speed = speed
        self.ctrl.sim_speed = speed
        hw = self.hw
        if hw.world is not None:
            hw.world.sim_speed = speed
        if hw.fake_marlin is not None:
            hw.fake_marlin.sim_speed = speed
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
        stages = self.stages_for(d)
        mix = 0.0
        if "mix" in stages:
            n, stroke, feed = self.mixer.plan(self.mix_seconds(d))
            from .hw.base import move_time
            mix = n * move_time(stroke, feed / 60.0, self.mixer.accel) + 2 * self.mixer.settle_s + SPIN_ARM_S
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
        idx, moves = self.tt.index, 0.0           # the table swings out and back (never wraps), so price the real distances
        for k in legs:
            new = (idx + k) % self.tt.n
            moves += self.tt.move_time_between(idx, new)
            idx = new
        latency = load + settle + pour + mix + (drip if pour else 0.0) + moves + STOP_OVERHEAD_S * len(legs if express else stages + ["load"])
        # throughput: when saturated every glass advances one index per cycle and the slowest station sets the pace;
        # the drink coming round is collected at A before the next glass goes in
        cost = max(pour, mix, load + pickup + settle) + drip + self.tt.move_time(1) + STOP_OVERHEAD_S
        # 6 pucks: a drink can't come back round faster than the table can hold cups - when every puck is busy,
        # the line moves one drink per (latency / 6) at best
        cost = max(cost, latency / self.tt.n)
        return {"pour": pour, "mix": mix, "load": load + pickup, "cost": cost, "latency": latency}

    def mix_seconds(self, d: dict[str, Any]) -> float:
        return float(d.get("mix_s") or self.cfg.get("spin", {}).get("default_mix_s", 10))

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
        quick = sorted((c["cost"], did) for did, c in costs.items() if not self.drinks[did].get("hidden"))[:3]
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
        self.base_recipes = recipes                          # the YAML as loaded
        recipes = apply_overlay(recipes, self.overlay)       # + Admin edits / deletions / hidden drinks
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

    # ----------------------------------------------------------- Admin recipe editor (DB overlay)
    def _save_overlay(self) -> None:
        self.store.set_setting(OVERLAY_KEY, self.overlay)
        self._apply_recipes(self.base_recipes)
        self.publish(force=True)

    def _drinks_in_queue(self, drink_id: str) -> int:
        return sum(1 for o in self.store.orders_with_status("queued", "waiting_glass", "in_progress", "ready")
                   if o["drink_id"] == drink_id)

    def recipes_admin(self) -> dict[str, Any]:
        """Everything the Admin recipe editor shows: all drinks (hidden too), the ingredient catalog, removed built-ins."""
        committed = self._committed_ml()
        pumps = self.store.list_pumps()
        drinks = []
        for d in self.drinks.values():
            try:
                self.plan(d, committed)
                avail, reason = True, ""
            except Unavailable as exc:
                avail, reason = False, str(exc)
            drinks.append({"id": d["id"], "name": d["name"], "emoji": drink_emoji(d), "description": d.get("description") or "",
                           "glass": d.get("glass") or "", "finish": d.get("finish") or "", "garnish": d.get("garnish") or "",
                           "ingredients": dict(d["ingredients"]), "spin": d.get("method") == "mix",
                           "mix_s": d.get("mix_s") or 0, "ice_g": d.get("ice_g") or 0, "colors": d.get("colors"),
                           "ice": d.get("ice", "none"), "ice_default": bool(d.get("ice_default")),
                           "ice_reduction_pct": d.get("ice_reduction_pct"),
                           "hidden": bool(d.get("hidden")), "source": d.get("source", "built-in"),
                           "total_ml": sum(float(v) for v in d["ingredients"].values()),
                           "available": avail, "reason": reason, "queued": self._drinks_in_queue(d["id"])})
        used: dict[str, int] = {}
        for d in self.drinks.values():
            for i in d["ingredients"]:
                used[i] = used.get(i, 0) + 1
        ings = [{"id": k, "name": v.get("name", k), "abv": v.get("abv", 0), "color": v.get("color", ""),
                 "density": v.get("density", 1.0), "custom": k in self.overlay["ingredients"], "used_by": used.get(k, 0),
                 "pumps": [p["id"] for p in pumps if p["ingredient"] == k]} for k, v in self.ingredients.items()]
        base_names = {d["id"]: d["name"] for d in self.base_recipes.get("drinks") or []}
        removed = [{"id": i, "name": base_names[i]} for i in self.overlay["deleted"] if i in base_names]
        return {"drinks": drinks, "ingredients": ings, "removed": removed, "spin_enabled": self.mixer.enabled,
                "ice_reduction_default": self.ice_reduction_default()}

    def set_ice_reduction(self, pct: float) -> dict[str, Any]:
        """Admin: default % of liquid removed when an optional-ice drink is ordered with ice."""
        pct = float(pct)
        if not 0 <= pct <= 80:
            raise ValueError("Ice volume reduction must be 0-80 %")
        self.store.set_setting("ice_reduction_pct", pct)
        self.publish(force=True)
        return self.recipes_admin()

    def recipe_save(self, raw: dict[str, Any], drink_id: str | None = None) -> dict[str, Any]:
        """Create a drink (drink_id None) or edit one. Persisted in the DB overlay."""
        if drink_id is not None:
            existing = self.drinks.get(drink_id)
            if not existing:
                raise ValueError("No such drink")
        else:
            existing = None
            taken = set(self.drinks) | {d["id"] for d in self.base_recipes.get("drinks") or []} | set(self.overlay["drinks"])
            drink_id = unique_id(slugify(str(raw.get("name") or "")), taken)
        d = build_drink(raw, self.ingredients, drink_id, existing)
        self.overlay["drinks"][drink_id] = d
        self._save_overlay()
        return self.recipes_admin()

    def recipe_delete(self, drink_id: str) -> dict[str, Any]:
        """Delete a drink. A built-in (YAML) drink is recorded as deleted so it stays gone across restarts and pulls."""
        if drink_id not in self.drinks:
            raise ValueError("No such drink")
        n = self._drinks_in_queue(drink_id)
        if n:
            raise ValueError(f"{n} order(s) for this drink are still in the queue - wait for them or cancel them first")
        self.overlay["drinks"].pop(drink_id, None)
        if drink_id in {d["id"] for d in self.base_recipes.get("drinks") or []} and drink_id not in self.overlay["deleted"]:
            self.overlay["deleted"].append(drink_id)
        if drink_id in self.overlay["hidden"]:
            self.overlay["hidden"].remove(drink_id)
        self._save_overlay()
        return self.recipes_admin()

    def recipe_hide(self, drink_id: str, hidden: bool) -> dict[str, Any]:
        if drink_id not in self.drinks:
            raise ValueError("No such drink")
        hid = self.overlay["hidden"]
        if hidden and drink_id not in hid:
            hid.append(drink_id)
        elif not hidden and drink_id in hid:
            hid.remove(drink_id)
        self._save_overlay()
        return self.recipes_admin()

    def recipe_restore(self, drink_id: str | None = None) -> dict[str, Any]:
        """Bring back a deleted built-in drink (drink_id) or, with no id, undo every delete AND edit of built-ins."""
        base_ids = {d["id"] for d in self.base_recipes.get("drinks") or []}
        if drink_id is None:
            self.overlay["deleted"] = []
            self.overlay["drinks"] = {k: v for k, v in self.overlay["drinks"].items() if k not in base_ids}
        else:
            if drink_id in self.overlay["deleted"]:
                self.overlay["deleted"].remove(drink_id)
            elif drink_id in base_ids and drink_id in self.overlay["drinks"]:
                del self.overlay["drinks"][drink_id]          # revert an edited built-in to the YAML version
            else:
                raise ValueError("That drink isn't a removed or edited built-in")
        self._save_overlay()
        return self.recipes_admin()

    def ingredient_save(self, raw: dict[str, Any]) -> dict[str, Any]:
        iid, spec = build_ingredient(raw)
        if iid in self.ingredients:
            raise ValueError(f"An ingredient called '{spec['name']}' already exists")
        self.overlay["ingredients"][iid] = spec
        self._save_overlay()
        return self.recipes_admin()

    def ingredient_delete(self, ing_id: str) -> dict[str, Any]:
        if ing_id not in self.overlay["ingredients"]:
            raise ValueError("Only ingredients you added can be removed")
        if any(ing_id in d["ingredients"] for d in self.drinks.values()):
            raise ValueError("A drink still uses this ingredient")
        if any(p["ingredient"] == ing_id for p in self.store.list_pumps()):
            raise ValueError("A pump is still assigned to this ingredient - choose another bottle for it first")
        del self.overlay["ingredients"][ing_id]
        self._save_overlay()
        return self.recipes_admin()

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

    # ----------------------------------------------------------- ice option
    def ice_reduction_default(self) -> float:
        """Global 'liquid reduction when ice is included' in % (Admin setting beats config)."""
        return float(self.store.get_setting("ice_reduction_pct", self.mcfg.get("ice_volume_reduction_pct", 30)))

    def ice_reduction_for(self, d: dict[str, Any]) -> float:
        v = d.get("ice_reduction_pct")
        return float(v) if v is not None else self.ice_reduction_default()

    def ice_plan(self, d: dict[str, Any], want: bool | None = None) -> tuple[bool, float]:
        """(ice included?, liquid scale factor) for a drink. 'always' recipes are written with the ice in mind (no
        reduction); 'optional' ones lose ice_reduction_pct % of every ingredient when the guest takes ice."""
        mode = d.get("ice", "none")
        if mode == "none":
            return False, 1.0
        if mode == "always":
            return True, 1.0
        ice = bool(d.get("ice_default")) if want is None else bool(want)
        return ice, (round(1.0 - self.ice_reduction_for(d) / 100.0, 4) if ice else 1.0)

    @staticmethod
    def scaled_drink(d: dict[str, Any], factor: float) -> dict[str, Any]:
        if abs(factor - 1.0) < 1e-9:
            return d
        out = dict(d)
        out["ingredients"] = {i: max(0.1, round(float(ml) * factor, 1)) for i, ml in d["ingredients"].items()}
        return out

    def order_drink(self, o: dict[str, Any]) -> dict[str, Any] | None:
        """The recipe as THIS order needs it (ingredients scaled when ice displaces liquid)."""
        d = self.drinks.get(o["drink_id"])
        return None if d is None else self.scaled_drink(d, float(o.get("vol_factor") or 1.0))

    def load_prompt(self, o: dict[str, Any]) -> str:
        """What the guest is told at the load step (order page + kiosk read this from the order message)."""
        return ("Place your cup with ice at the load station" if o.get("ice")
                else "Place your cup at the load station")

    def _committed_ml(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for o in self.store.orders_with_status("queued", "waiting_glass", "in_progress"):
            st = self.stage.get(o["id"], {})
            if st.get("pour"):
                continue
            for ing, ml in ((self.order_drink(o) or {}).get("ingredients", {})).items():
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
        # heavy (syrupy) ingredients first: they sink, the lighter pours land on top and the spin-mix blends them
        jobs.sort(key=lambda j: -float(self.ingredients.get(j.ingredient, {}).get("density", 1.0)))
        return jobs

    def estimate_seconds(self, jobs: list[PumpJob]) -> float:
        if not jobs:
            return 0.0
        lanes = [0.0] * self.ctrl.concurrency
        for s in sorted((j.seconds for j in jobs), reverse=True):
            lanes[lanes.index(min(lanes))] += s
        return max(lanes)

    def stages_for(self, d: dict[str, Any]) -> list[str]:
        st = ["load", "pour"]
        if d.get("method") == "mix" and self.mixer.enabled:
            st.append("mix")
        return st

    def menu(self) -> list[dict[str, Any]]:
        committed = self._committed_ml()
        out = []
        for d in self.drinks.values():
            if d.get("hidden"):
                continue                      # hidden in Admin: kept, but not on the guest menu
            item = {k: d.get(k) for k in ("id", "name", "description", "colors", "glass", "finish", "tags",
                                           "method", "ice_g", "mix_s", "emoji", "garnish", "top", "base")}
            item["ingredients"] = [{"id": i, "name": self.ingredients.get(i, {}).get("name", i), "ml": ml}
                                   for i, ml in d["ingredients"].items()]
            item["total_ml"] = sum(float(v) for v in d["ingredients"].values())
            abv = sum(float(ml) * self.ingredients.get(i, {}).get("abv", 0) for i, ml in d["ingredients"].items())
            tops = d.get("top") or []
            abv += sum(t["ml"] * t.get("abv", 0) for t in tops)
            vol = item["total_ml"] + sum(t["ml"] for t in tops)
            item["abv"] = round(abv / vol, 1) if vol else 0
            item["stages"] = self.stages_for(d)
            mode = d.get("ice", "none")
            item["ice"], item["ice_default"] = mode, bool(d.get("ice_default"))
            if mode == "optional":
                red = self.ice_reduction_for(d)
                f = round(1.0 - red / 100.0, 4)
                sd = self.scaled_drink(d, f)
                item["ice_reduction_pct"] = red
                item["ice_ingredients"] = [{"id": i, "name": self.ingredients.get(i, {}).get("name", i), "ml": ml}
                                           for i, ml in sd["ingredients"].items()]
                item["ice_total_ml"] = round(sum(float(v) for v in sd["ingredients"].values()), 1)
            try:
                jobs = self.plan(d, committed)
                item["available"], item["reason"] = True, ""
                item["pour_seconds"] = round(self.estimate_seconds(jobs))
            except Unavailable as exc:
                item["available"], item["reason"], item["pour_seconds"] = False, str(exc), None
            out.append(item)
        return out

    # ------------------------------------------------------------ ordering
    def place_order(self, guest: str, drink_id: str, client: str = "", ice: bool | None = None) -> dict[str, Any]:
        guest = " ".join(guest.split())[:24]
        if not guest:
            raise ValueError("Please enter your name")
        drink = self.drinks.get(drink_id)
        if not drink or drink.get("hidden"):
            raise ValueError("Unknown drink")
        if self.store.count_active() >= int(self.mcfg.get("max_queue", 30)):
            raise ValueError("The queue is full - try again in a few minutes")
        limit = int(self.mcfg.get("max_active_orders_per_guest", 2))
        if limit > 0 and self.store.count_active(guest, client[:64]) >= limit:
            raise ValueError("You already have " + ("a drink" if limit == 1 else f"{limit} drinks")
                             + " in the queue - enjoy those first!")
        use_ice, factor = self.ice_plan(drink, ice)
        made = self.scaled_drink(drink, factor)                  # the amounts this order will actually pour
        try:
            self.plan(made, self._committed_ml())
        except Unavailable as exc:
            raise ValueError(f"Sorry, {drink['name']} is unavailable: {exc}") from exc
        order = self.store.add_order(guest, drink_id, drink["name"],
                                     sum(float(v) for v in made["ingredients"].values()), client=client[:64],
                                     ice=use_ice, vol_factor=factor, ice_g=drink.get("ice_g") if use_ice else None)
        log.info("Order #%s %s for %s%s", order["id"], drink["name"], guest, " (with ice)" if use_ice else "")
        self._wake.set()
        self.publish(force=True)
        return order

    def guest_go(self, order_id: int, token: str) -> bool:
        """Guest tap. While their turn is on (waiting_glass) it means "my glass is in place". While still queued it means
        "I'm here": they are served ahead of guests who haven't shown up (nobody is ever blocked by a no-show)."""
        o = self.store.get_order(order_id)
        if not o or o["token"] != token or o["status"] not in ("queued", "waiting_glass"):
            return False
        if o["status"] == "waiting_glass":
            self._go.add(order_id)
        else:
            self._here.add(order_id)
            if self.store.get_order(order_id)["status"] == "queued":
                self.store.update_order(order_id, message="You're here - you'll be served as soon as the machine is free")
        self._wake.set()
        self.publish(force=True)
        return True

    # ------------------------------------------------- who is served next (out of order)
    def _tier(self, oid: int) -> int:
        """2 = glass placed / Go tapped, 1 = tapped "I'm here", 0 = hasn't shown up (yet)."""
        return 2 if oid in self._go else 1 if oid in self._here else 0

    def _service_order(self, orders: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Ready guests first (by place in line), then everybody else in line order. A no-show keeps their place."""
        return sorted(orders, key=lambda o: (-self._tier(o["id"]), o["id"]))

    def pick_next(self) -> dict[str, Any] | None:
        queued = self.store.orders_with_status("queued", "waiting_glass")
        live = {o["id"] for o in queued}
        self._go &= live
        self._here &= live
        rows = [o for o in queued if o["status"] == "queued"]
        return self._service_order(rows)[0] if rows else None

    def _outranked(self, oid: int) -> bool:
        """True when somebody else in line is ready and the guest we are waiting for is not."""
        mine = self._tier(oid)
        return any(o["id"] != oid and self._tier(o["id"]) > mine for o in self.store.orders_with_status("queued"))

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
        waiting = [o for o in active if o["status"] == "queued"]
        if waiting:                                # ready guests are listed (and priced) first; no-shows keep their place behind
            active = [o for o in active if o["status"] != "queued"] + self._service_order(waiting)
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
                          "position": pos, "slot": o["slot"], "here": self._tier(o["id"]) > 0,
                          "ice": bool(o.get("ice")), "ice_g": o.get("ice_g") if o.get("ice") else None,
                          "expected_ml": o.get("expected_ml"),
                          "stages": self.stages_for(d) if d else [],
                          "stages_done": [k for k, v in self.stage.get(o["id"], {}).items() if v is True],
                          "eta_s": round(eta / self.sim_speed) if o["status"] == "queued" else 0,
                          "eta_machine_s": round(eta) if o["status"] == "queued" else 0, "message": o["message"]})
        recent = [{"id": o["id"], "guest": o["guest"], "drink": o["drink_name"],
                   "emoji": drink_emoji(self.drinks.get(o["drink_id"])),
                   "status": o["status"], "ice": bool(o.get("ice")),
                   "message": o["message"], "finished": o["finished"]} for o in self.store.recent_orders(8)]
        by_id = {o["id"]: o for o in active}
        slots = []
        for s, oid in enumerate(self.slots):
            o = by_id.get(oid) if oid else None
            pos = self.tt.station_of(s)
            slots.append({"slot": s, "position": pos, "label": self.tt.labels[pos], "order_id": oid,
                          "guest": o["guest"] if o else None, "drink": o["drink_name"] if o else None,
                          "emoji": drink_emoji(self.drinks.get(o["drink_id"])) if o else None,
                          "status": o["status"] if o else None})
        return {
            "type": "snapshot",
            "machine": {"name": self.mcfg.get("name", "Cocktail Machine"), "state": self.state,
                        "message": self.message, "paused": self.paused, "maintenance": self.maintenance,
                        "manual": self.manual,
                        "estop": self.inputs.estop_pressed(), "simulation": self.sim,
                        "menu_profile": self.profile, "theme": self.theme(), "sim_speed": self.sim_speed},
            "carousel": {"index": self.tt.index, "homed": self.tt.homed, "position_assumed": self.position_assumed, "moving": self.tt.moving,
                         "aligned": self.tt.aligned, "slots": slots, "labels": self.tt.labels,
                         "stations": dict(self.car["stations"]), "busy": dict(self.station_busy),
                         "pucks": self.tt.n, "pucks_used": sum(1 for x in self.slots if x is not None),
                         "scales": sorted(p for p, sp in self.scale_specs.items() if sp.get("enabled"))},
            "mix": {"enabled": self.mixer.enabled, "arm": self.mixer.arm, "spinning": self.mixer.spinning,
                    "busy": self.mixer.busy, "strokes": self.mixer.strokes},
            "octopus": {"connected": self.hw.octopus.connected, "killed": self.hw.octopus.killed,
                        "error": self.hw.octopus.last_error or self.octo_error},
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
    def octopus_connect(self, force: bool = False) -> None:
        """(Re)connect to Marlin and push our units/limits. Safe to call repeatedly."""
        oc = self.hw.octopus
        if oc.connected and not force:
            return
        try:
            oc.connect()
            self.tt.configure_octopus()
            self.mixer.configure_octopus()
            oc.command("M84 S0")                 # never auto-disable: the table must keep holding while spinning
            for f in self.fan_ports():           # a pump left running by a Pi crash must not restart with the app
                oc.command(f"M107 P{f}")
            self.octo_error = ""
        except MarlinError as exc:
            self.octo_error = str(exc)
            raise

    def home_all(self) -> None:
        """Park the spin arm first (it must never touch a moving puck), then home the turntable."""
        t0 = time.monotonic()
        if self.inputs.estop_pressed():
            raise InterlockError("release the e-stop first")
        was_connected = self.hw.octopus.connected
        self.octopus_connect()
        self._home_phase("Octopus connect" + ("" if was_connected else " (reconnected + config)"), t0)
        t1 = time.monotonic()
        self.hw.octopus.command("M17")
        self._home_phase("M17 enable steppers", t1)
        t1 = time.monotonic()
        parked = self._park_arm_if_needed()
        self._home_phase("park spin arm" + ("" if parked else " (already parked, skipped)"), t1)
        t1 = time.monotonic()
        self.tt.home()
        self._home_phase("G28 + move to station 1", t1)
        self._home_phase("total", t0)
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
        self.position_assumed = False

    def _home_phase(self, name: str, t0: float) -> None:
        """Timing of one homing / Admin-move phase (debug logging, `journalctl -u cocktail -f`)."""
        dbg(log, "HOME phase %s took %.2f s", name, time.monotonic() - t0)

    def _park_arm_if_needed(self) -> bool:
        """Make sure the spin arm is clear of the table before it rotates. Parks it (and waits for the servo)
        only when it is not already known to be parked. Returns True if a park move was made."""
        mx = self.mixer
        if not mx.enabled or mx.servo is None or mx.arm == "parked":
            if not mx.enabled or mx.servo is None:
                mx.arm = "parked"
            return False
        mx.park()
        return True

    def _admin_prepare_move(self, what: str) -> None:
        """Shared start of every Admin turntable move (jog, go to stop, test lap): connect only if needed, park the
        arm only if it is not parked, and never read the scales (the 'no drinks' guard is the order/slot state)."""
        t0 = time.monotonic()
        if self.inputs.estop_pressed():
            raise InterlockError("release the e-stop first")
        was_connected = self.hw.octopus.connected
        self.octopus_connect()
        self._home_phase(f"{what}: Octopus connect" + ("" if was_connected else " (reconnected + config)"), t0)
        t1 = time.monotonic()
        parked = self._park_arm_if_needed()
        if parked:
            self._home_phase(f"{what}: park spin arm", t1)

    # ------------------------------------------------------------ manual mode
    MANUAL_MSG = "Manual mode - the bar is stopped (no cup checks, no orders). Press Exit manual to resume"

    def _enter_manual(self, why: str = "") -> None:
        """Stop the bar loop. Every Admin move / home / set-station-1 calls this; an in-flight cycle finishes, and a
        guest waiting for a cup at S goes back to the queue."""
        if self.manual:
            return
        self.manual = True
        log.info("MANUAL mode ON (%s)", why or "admin")
        if not self.maintenance:
            self._set_state("manual", self.MANUAL_MSG)
        self._wake.set()
        self.publish(force=True)

    def set_manual(self, on: bool) -> dict[str, Any]:
        if on:
            if self.maintenance:
                raise RuntimeError("busy")
            self._enter_manual("Admin toggle")
        else:
            self.exit_manual()
        return {"manual": self.manual}

    def exit_manual(self) -> None:
        """Leave manual mode. Safest: only resume at a known position - if the table isn't homed and sitting on a stop
        with the arm parked (any jog / offset change leaves it between stops), re-home first, then resume."""
        if not self.manual:
            return
        if not self._move_gate.acquire(blocking=False):
            raise RuntimeError("busy")
        try:
            known = (self.tt.homed and self.tt.on_stop and self.mixer.arm == "parked" and self.hw.octopus.connected
                     and not self.inputs.estop_pressed())
            if known:
                self.manual = False
                log.info("MANUAL mode OFF (table homed and on a stop)")
                self._set_state("idle")
                self._wake.set()
                self.publish(force=True)
                self._move_gate.release()
                return
            self._maint("Re-homing, then leaving manual mode", self._leave_manual_job, _gate=self._move_gate, _wait=2.0)
        except BaseException:
            if self._move_gate.locked():
                try:
                    self._move_gate.release()
                except RuntimeError:
                    pass
            raise

    def _leave_manual_job(self) -> None:
        self.home_all()
        self.manual = False
        log.info("MANUAL mode OFF (re-homed)")

    def _maint_move(self, name: str, fn: Callable, *args: Any) -> None:
        """An Admin table move: enters manual mode, refuses ("busy", HTTP 409) while another move is running - requests
        never queue behind each other - and the job (always ends with M400) releases the gate only when Marlin is done."""
        if self.maintenance or not self._move_gate.acquire(blocking=False):
            raise RuntimeError("busy")
        try:
            self._enter_manual(name)
            self._maint(name, fn, *args, _gate=self._move_gate, _wait=2.0)
        except BaseException:
            try:
                self._move_gate.release()
            except RuntimeError:
                pass
            raise

    # --------------------------------------------------------------- worker
    def _in_flight(self) -> bool:
        return any(o is not None for o in self.slots)

    def _on_estop(self) -> None:
        if not self._estop_handled:
            self._estop_handled = True
            self._estop_latched = True
            self.ctrl.stop_all()
            self.pwm_pumps_off()
            self.mixer.spinning = False
            try:
                self.hw.octopus.emergency("M410")          # Marlin quick-stop (EMERGENCY_PARSER), then drivers off
                self.octopus_pumps_off()                   # M410 does NOT stop the fan outputs: stop Octopus pumps
                if self.hw.octopus.connected:
                    self.hw.octopus.command("M18", timeout=2.0)
            except Exception as exc:
                log.warning("e-stop: Octopus: %s", exc)
            self.tt.homed = False          # positions are no longer trusted
            self.mixer.arm = "unknown"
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
                if not self.hw.octopus.connected and self.tt.homed:
                    self.tt.homed = False             # USB dropped / board reset: position is unknown
                    self._alert("Octopus disconnected - reconnecting and re-homing")
                if self.maintenance:
                    time.sleep(0.05)
                    continue
                if self.manual:
                    # Manual mode: nothing runs - no auto-home, no load / pickup / pour, no cup checks, no scale reads
                    self._set_state("manual", self.MANUAL_MSG)
                    self._wake.wait(0.3)
                    self._wake.clear()
                    continue
                if not self.tt.homed or self.mixer.arm != "parked":
                    if self.mcfg.get("auto_home", False) and not self._estop_latched and not self._home_error:
                        self._set_state("homing", "Parking the spin arm and homing the turntable...")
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
                self.mixer.stop()
                time.sleep(0.5)

    def _needs(self, oid: int, station: str) -> bool:
        o = self.store.get_order(oid)
        if not o or o["status"] != "in_progress":
            return False
        d = self.drinks.get(o["drink_id"], {})
        st = self.stage.setdefault(oid, {})
        if station == "pour":
            return not st.get("pour")
        if station == "mix":
            return "mix" in self.stages_for(d) and bool(st.get("pour")) and not st.get("mix")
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
        if self.manual:
            return False
        at = {st: self.tt.slot_at(st) for st in self.STATIONS}
        a_slot = at["load"]
        # ---- pickup at A
        ready_here = self._try_pickup(a_slot)
        # ---- work list
        tasks: list[tuple[str, Callable[[], None]]] = []
        for st in ("pour", "mix"):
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
        if self.inputs.estop_pressed() or self._stop.is_set() or self.manual:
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
        dbg(log, "TURNTABLE move %d station(s) from index %d (X=%.3f)", k, self.tt.index, self.tt.x)
        self.tt.advance(k)
        dbg(log, "TURNTABLE arrived index %d (X=%.3f, on_stop=%s)", self.tt.index, self.tt.x, self.tt.on_stop)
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
        station its recipe doesn't use (a built drink skips the spin-mix station) and the finished
        drink goes straight back to S.  k = smallest distance any glass has to its next stop; an empty slot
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
                elif here in ("pour", "mix") and self._needs(oid, here):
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
        present = self.glass_at("load")
        if present is not None:
            return not present
        # no scale at S: assume the guest took it once the hold time is over
        arrived = self._arrived.get(oid, 0.0) if oid else 0.0
        return (time.monotonic() - arrived) * self.sim_speed >= float(self.mcfg.get("pickup_hold_s", 60))

    # ------------------------------------------------------------ scales
    def scale_at(self, station: str | int):
        pos = self.car["stations"][station] if isinstance(station, str) else int(station)
        if not self.scale_specs.get(pos, {}).get("enabled"):
            return None
        return self.hw.scales.get(pos)

    def _station_pos(self, station: str | int) -> int:
        return self.car["stations"][station] if isinstance(station, str) else int(station)

    def puck_for(self, pos: int) -> float:
        """What an EMPTY puck reads on the scale at this stop."""
        return self.puck_by_pos.get(int(pos), self.puck_g)

    def cup_threshold_g(self, pos: int | None = None) -> float:
        """Reading (g, puck included) at or above which a cup counts as present."""
        return (self.puck_g if pos is None else self.puck_for(pos)) + self.cup_min_g

    @property
    def glass_min_g(self) -> float:
        return self.cup_threshold_g()

    def cup_problem(self, grams: float | None, station: str | int = "pour", label: str = "") -> str:
        """Plain-words explanation of a failed cup check: measured grams vs what a cup should read."""
        pos = self._station_pos(station)
        puck, need = self.puck_for(pos), self.cup_threshold_g(pos)
        where = f"scale {label} " if label else "scale "
        if grams is None:
            return f"{where}gives no reading"
        msg = (f"{where}reads {grams:.0f} g but a cup needs at least {need:.0f} g "
               f"(empty puck {puck:.0f} g + cup {self.cup_min_g:.0f} g)")
        if grams < puck - self.cup_min_g:
            msg += " - that is below an empty puck: is the puck missing, or was the scale tared with the puck on it?"
        return msg


    # ------------------------------------------------------------ debug logging
    def _install_debug_hooks(self) -> None:
        """Log pump on/off (channel, duty, run time) and Octopus commands / replies while debug logging is on."""
        bank = self.bank
        orig_level = bank.set_level

        def set_level(pump_id: int, level: int, _orig=orig_level, _bank=bank) -> None:
            was_on = _bank.is_on(pump_id)
            since = _bank._on_since.get(pump_id)
            _orig(pump_id, level)
            if not debuglog.ENABLED:
                return
            now_on = _bank.is_on(pump_id)
            out = _bank.outputs.get(pump_id, "?")
            if now_on and (not was_on or _bank.level(pump_id) != level):
                dbg(log, "PUMP %s (%s) ON duty %s", pump_id, out, _bank.level(pump_id))
            elif was_on and not now_on:
                ran = time.monotonic() - since if since else 0.0
                dbg(log, "PUMP %s (%s) OFF after %.2f s", pump_id, out, ran)

        bank.set_level = set_level  # type: ignore[method-assign]
        oc = getattr(self.hw, "octopus", None)
        if oc is not None and hasattr(oc, "command"):
            orig_cmd = oc.command

            def command(cmd: str, timeout: float | None = None, _orig=orig_cmd):
                if not debuglog.ENABLED:
                    return _orig(cmd, timeout)
                t0 = time.monotonic()
                try:
                    rep = _orig(cmd, timeout)
                except Exception as exc:
                    dbg(log, "OCTOPUS >> %s  !! %s: %s", cmd, type(exc).__name__, exc)
                    raise
                if not str(cmd).startswith(("M105", "M114")) or debuglog.ENABLED:
                    dbg(log, "OCTOPUS >> %s  << %s  (%.2f s)", cmd, " | ".join(str(x) for x in rep) or "ok",
                        time.monotonic() - t0)
                return rep

            oc.command = command  # type: ignore[method-assign]

    def _trace_order(self, oid: int, fields: dict[str, Any], prev: dict[str, Any] | None) -> None:
        if not debuglog.ENABLED or prev is None:
            return
        if "status" in fields and fields["status"] != prev.get("status"):
            dbg(log, "ORDER #%s %s: %s -> %s%s", oid, prev.get("drink_name", ""), prev.get("status"), fields["status"],
                f" ({fields['message']})" if fields.get("message") else "")
        elif "station" in fields and fields["station"] != prev.get("station"):
            dbg(log, "ORDER #%s station %s -> %s", oid, prev.get("station"), fields["station"])

    def set_debug(self, on: bool) -> dict[str, Any]:
        self.debug_on = bool(on)
        self.store.set_setting("debug_logging", self.debug_on)
        debuglog.set_debug(self.debug_on)
        log.info("Debug logging %s", "ON" if self.debug_on else "OFF")
        return {"debug": self.debug_on}

    # ------------------------------------------------------------ settled cup check
    def _read_scale(self, sc) -> tuple[float | None, float | None]:
        """(raw, grams) from a fresh read (the HX711 driver keeps no cache: every call waits for new conversions)."""
        raw = sc.read_raw()
        if raw is None:
            return None, None
        return raw, (raw - sc.offset) / sc.scale_factor

    def check_cup(self, station: str | int, label: str = "", settle: bool = True,
                  empty_ok: bool = False, abort_on_manual: bool = False) -> dict[str, Any]:
        """Has a cup arrived at this station?  Waits cup_settle_s (table vibration / HX711 averaging), then polls
        for up to cup_timeout_s and passes as soon as cup_consecutive readings in a row are >= threshold AND stable
        (spread <= cup_stable_g). Fails only when the timeout runs out. Returns present (True/False/None = no scale),
        last/max grams, readings, seconds."""
        res: dict[str, Any] = {"present": None, "last": None, "max": None, "readings": 0, "seconds": 0.0}
        pos = self._station_pos(station)
        if pos not in (self._station_pos("load"), self._station_pos("pour")):
            return res                      # settled cup checks only at load/pickup (S) and pour (N)
        sc = self.scale_at(station)
        if sc is None:
            return res
        pos = self._station_pos(station)
        need = self.cup_threshold_g(pos)
        label = label or self.tt.labels[pos]
        sp = self.sim_speed if self.sim else 1.0
        t0 = time.monotonic()
        if settle and self.cup_settle_s > 0:
            end = time.monotonic() + self.cup_settle_s / sp
            while time.monotonic() < end:
                if abort_on_manual and self.manual:
                    return res
                time.sleep(min(0.05, max(0.0, end - time.monotonic())))
        window: list[float] = []
        none_reads = 0
        while True:
            if abort_on_manual and self.manual:
                return res
            raw, g = self._read_scale(sc)
            res["readings"] += 1
            if g is None:
                none_reads += 1
                window.clear()
            else:
                res["last"] = g
                res["max"] = g if res["max"] is None else max(res["max"], g)
                window.append(g)
                window = window[-self.cup_consecutive:]
                ok = (len(window) >= self.cup_consecutive and all(v >= need for v in window)
                      and max(window) - min(window) <= self.cup_stable_g)
                dbg(log, "CUP CHECK %s: raw %s = %.1f g, threshold %.1f g -> %s (run of %d/%d, t=%.2f s)", label,
                    f"{raw:.0f}" if raw is not None else "-", g, need, "above" if g >= need else "below",
                    sum(1 for v in window if v >= need) if ok or g >= need else 0, self.cup_consecutive,
                    (time.monotonic() - t0) * sp)
                if ok:
                    res["present"] = True
                    break
                if empty_ok and (len(window) >= self.cup_consecutive and all(v < need for v in window)
                                 and max(window) - min(window) <= self.cup_stable_g):
                    res["present"] = False          # confidently empty: no need to wait out the timeout
                    break
            el = (time.monotonic() - t0) * sp
            if el >= (self.cup_settle_s if settle else 0.0) + self.cup_timeout_s or self._stop.is_set():
                res["present"] = None if (res["last"] is None and none_reads) else False
                break
            if self.inputs.estop_pressed():
                res["present"] = False if res["last"] is not None else None
                break
            time.sleep(0.1 / sp)
        res["seconds"] = (time.monotonic() - t0) * sp
        log_fn = dbg if debuglog.ENABLED else (lambda *a: None)
        log_fn(log, "CUP CHECK %s decision: %s after %.2f s, %d readings, last %s g, max %s g, threshold %.1f g",
               label, {True: "CUP PRESENT", False: "NO CUP", None: "no reading"}[res["present"]], res["seconds"],
               res["readings"], f"{res['last']:.1f}" if res["last"] is not None else "-",
               f"{res['max']:.1f}" if res["max"] is not None else "-", need)
        return res

    def cup_fail_text(self, res: dict[str, Any], station: str | int, label: str) -> str:
        if res["last"] is None:
            return f"scale {label} gives no reading"
        txt = self.cup_problem(res["last"], station, label)
        if res["max"] is not None:
            txt += f"; last {res['last']:.0f} g, max {res['max']:.0f} g over {res['seconds']:.1f} s"
        return txt

    def glass_at(self, station: str | int) -> bool | None:
        """True/False from the load cell at that position, None when it isn't weighed."""
        sc = self.scale_at(station)
        if sc is None:
            return None
        g = sc.grams()
        return None if g is None else g >= self.cup_threshold_g(self._station_pos(station))

    def cup_settings(self, puck_g: float | None = None, cup_min_g: float | None = None,
                     learn_pos: int | None = None, settle_s: float | None = None, timeout_s: float | None = None,
                     consecutive: int | None = None, stable_g: float | None = None) -> dict[str, Any]:
        """Admin: set the default empty-puck reading / minimum cup weight. learn_pos = take THAT scale's empty-puck
        reading from the scale itself (put an EMPTY puck, no cup, on it first)."""
        if learn_pos is not None:
            sc = self._scale(learn_pos)
            g = sc.grams()
            if g is None:
                raise ValueError("scale is not responding")
            self.puck_by_pos[int(learn_pos)] = round(g, 1)
            self.store.set_setting("puck_g_by_pos", {str(k): v for k, v in self.puck_by_pos.items()})
        if puck_g is not None:
            if not 0 <= float(puck_g) <= 5000:
                raise ValueError("empty-puck weight must be 0-5000 g")
            self.puck_g = float(puck_g)
            self.store.set_setting("puck_g", self.puck_g)
            self.puck_by_pos.clear()              # typing a weight means "this applies to every scale"
            self.store.set_setting("puck_g_by_pos", {})
        if cup_min_g is not None:
            if not 1 <= float(cup_min_g) <= 2000:
                raise ValueError("minimum cup weight must be 1-2000 g")
            self.cup_min_g = float(cup_min_g)
            self.store.set_setting("cup_min_g", self.cup_min_g)
        if settle_s is not None:
            if not 0 <= float(settle_s) <= 10:
                raise ValueError("settle delay must be 0-10 s")
            self.cup_settle_s = float(settle_s)
            self.store.set_setting("cup_settle_s", self.cup_settle_s)
        if timeout_s is not None:
            if not 0.5 <= float(timeout_s) <= 30:
                raise ValueError("cup check timeout must be 0.5-30 s")
            self.cup_timeout_s = float(timeout_s)
            self.store.set_setting("cup_timeout_s", self.cup_timeout_s)
        if consecutive is not None:
            if not 1 <= int(consecutive) <= 20:
                raise ValueError("consecutive readings must be 1-20")
            self.cup_consecutive = int(consecutive)
            self.store.set_setting("cup_consecutive", self.cup_consecutive)
        if stable_g is not None:
            if not 0.1 <= float(stable_g) <= 100:
                raise ValueError("stability band must be 0.1-100 g")
            self.cup_stable_g = float(stable_g)
            self.store.set_setting("cup_stable_g", self.cup_stable_g)
        self.publish(force=True)
        return self.cup_info()

    def cup_info(self) -> dict[str, Any]:
        return {"puck_g": self.puck_g, "cup_min_g": self.cup_min_g, "threshold_g": self.cup_threshold_g(),
                "by_pos": {str(k): v for k, v in self.puck_by_pos.items()},
                "settle_s": self.cup_settle_s, "timeout_s": self.cup_timeout_s, "consecutive": self.cup_consecutive,
                "stable_g": self.cup_stable_g, "debug": self.debug_on}

    # ------------------------------------------------------------ stations
    def _load(self, slot: int, others_done: threading.Event) -> None:
        order = self.pick_next()
        if not order:
            return
        oid = order["id"]
        d = self.drinks.get(order["drink_id"])
        try:
            if not d:
                raise Unavailable("recipe removed")
            self.plan(self.order_drink(order))
        except Unavailable as exc:
            self.store.update_order(oid, status="failed", message=str(exc), finished=time.time())
            return
        self.station_busy["load"] = order["guest"]
        self.store.update_order(oid, status="waiting_glass", station="load", message=self.load_prompt(order))
        self.publish(force=True)
        try:
            self.indicator.set_state("waiting_glass")
        except Exception:
            pass
        t0 = time.monotonic()
        result = self._wait_for_glass(order, others_done, must_move=self._must_move())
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
        elif result == "preempt":
            # someone behind is ready and this guest isn't here: they keep their place in line (and their remaining wait)
            if waited >= float(self.mcfg.get("glass_wait_timeout_s", 180)):
                self.store.update_order(oid, status="missed", message="No glass placed in time",
                                        finished=time.time(), wait_s=waited, station="")
            else:
                self.store.update_order(oid, status="queued", station="", wait_s=waited,
                                        message="Serving a guest who is ready - you keep your place; tap I'm here when you arrive")
        elif result == "estop":
            self.store.update_order(oid, status="queued", station="", message="Paused by e-stop")
        elif result == "manual":
            self.store.update_order(oid, status="queued", station="", message="Paused - the host is adjusting the machine")
        cur = self.store.get_order(oid)
        if not cur or cur["status"] not in ("queued", "waiting_glass"):      # served / missed / cancelled: the taps are used up
            self._go.discard(oid)
            self._here.discard(oid)
        self.publish(force=True)

    def _wait_for_glass(self, order: dict[str, Any], others_done: threading.Event, must_move: bool) -> str:
        mode = self.mcfg.get("glass_detect", "auto")
        if mode == "none":
            return "go"
        sp = self.sim_speed if self.sim else 1
        total = float(self.mcfg.get("glass_wait_timeout_s", 180)) - float(order.get("wait_s") or 0)
        settle = float(self.mcfg.get("glass_settle_s", 1.0)) / sp
        load_wait = float(self.car.get("load_wait_s", 25)) / sp
        world = self.hw.world
        t0 = time.monotonic()

        def ir_read() -> bool:
            v = self.glass_at("load")
            return bool(v)
        has_sensor = self.glass_at("load") is not None
        if has_sensor and self.scale_at("load") is not None:
            # the table just moved: let it settle and take a stable reading before deciding "old cup left behind"
            first = self.check_cup("load", "S", empty_ok=True, abort_on_manual=True)["present"]
            seen_empty = not bool(first)
        else:
            seen_empty = not ir_read()
        present_since = None
        if not seen_empty:
            if world and world.auto_glass:
                world.remove_glass("load")      # simulated host clears a leftover glass
            else:
                g_now = self.scale_at("load").grams() if self.scale_at("load") is not None else None
                empty_g = self.puck_for(self._station_pos("load"))
                seen = (f" (scale S reads {g_now:.0f} g, an empty puck reads {empty_g:.0f} g)"
                        if g_now is not None else "")
                self.store.update_order(order["id"], message="Please remove the old glass from the front holder, "
                                                             "then " + self.load_prompt(order).lower() + seen)
                self.publish(force=True)
        self.inputs.button_pressed()
        t0 = time.monotonic()          # the settle check above doesn't count against the guest's placement time
        while not self._stop.is_set():
            if self.inputs.estop_pressed():
                return "estop"
            if self.manual:
                return "manual"
            cur = self.store.get_order(order["id"])
            if not cur or cur["status"] != "waiting_glass":
                return "cancelled"
            if mode != "none" and self._outranked(order["id"]):
                return "preempt"                  # a guest behind is ready (cup placed / tapped) and this one isn't here
            el = time.monotonic() - t0
            if world and world.auto_glass and el > world.place_delay_s / sp and not world.glass[world.slot_at("load")]:
                world.place_glass("load")
            if order["id"] in self._go and mode in ("auto", "phone"):
                return "go"
            if self.inputs.button_pressed() and mode in ("auto", "button"):
                return "go"
            if mode == "auto" and has_sensor:
                present = ir_read()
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
        d = self.order_drink(o)
        self.station_busy[station] = o["guest"]
        self.store.update_order(oid, station=station)
        self.publish(force=True)
        st = self.stage.setdefault(oid, {})
        stop = lambda: self.inputs.estop_pressed() or self._stop.is_set()  # noqa: E731
        if station == "pour":
            self._pour(oid, d, st)
        elif station == "mix":
            if not self.mixer.enabled:            # spin station switched off in Admin: the drink is simply done
                st["mix"] = True
                self._note(oid, "Spin-mix is switched off - skipped mixing")
                return
            # No scale check at the spin station: the cup was checked at load (S) and pour (N), and the slot's
            # order state says a drink is here. (Admin maintenance moves never read the scales either.)
            msg = self.mixer.mix(self.mix_seconds(d), stop)
            if stop():
                return
            st["mix"] = True
            if msg:
                self._note(oid, f"Mix: {msg}")
                self._alert(f"Spin-mix: {msg}")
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
        scale = self.scale_at("pour")
        if scale is not None:
            chk = self.check_cup("pour", "N")             # settle, then poll: passes early, fails only after the timeout
            g = chk["last"] if chk["last"] is not None else scale.grams()
            if chk["present"] is False:
                self._fail_slot(oid, "No cup on the pour station: " + self.cup_fail_text(chk, "pour", "N"))
                return
            baseline = g

        def on_progress(p: float, _d: dict[int, float]) -> None:
            st["pour_frac"] = p
            self.publish()

        mode = str(self.mcfg.get("pour_mode", "auto"))
        weighed = scale is not None and baseline is not None and mode in ("auto", "weight")
        st["pour_mode"] = "weight" if weighed else "timed"
        try:
            if weighed:
                dens = lambda ing: float(self.ingredients.get(ing, {}).get("density", 1.0))  # noqa: E731
                dispensed = self.ctrl.run_weighed(jobs, lambda: scale.grams(samples=1), progress=on_progress,
                                                  density=dens, lead_s=float(self.mcfg.get("weight_lead_s", 0.12)))
            else:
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
        if scale is not None and baseline is not None:
            time.sleep(0.3 / self.sim_speed)
            g = scale.grams()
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
        for k in ("pour", "mix"):
            st[k] = True
        st["failed"] = msg
        self._alert(msg)

    # ---------------------------------------------------------- maintenance
    def _maint(self, name: str, fn, *args, _gate: threading.Lock | None = None, _wait: float = 0.5) -> None:
        if not self.hw_lock.acquire(timeout=_wait):
            raise RuntimeError("Machine is busy - pause the bar and wait for the turntable to clear")
        self.maintenance = name                 # set before returning to the caller: the very next status shows it
        self._set_state("maintenance", name)

        def run() -> None:
            try:
                fn(*args)
            except PourAborted as exc:
                log.warning("%s aborted: %s", name, exc)
            except Exception as exc:
                log.exception("maintenance %s failed", name)
                self._alert(f"{name} failed: {exc}")
            finally:
                self.maintenance = None
                self.hw_lock.release()
                self._set_state("manual" if self.manual else "idle", self.MANUAL_MSG if self.manual else "")
                if _gate is not None:
                    try:
                        _gate.release()
                    except RuntimeError:
                        pass
                self._wake.set()

        threading.Thread(target=run, daemon=True, name=f"maint-{name}").start()

    def pwm_pumps_off(self) -> None:
        """Emergency path: hard-off every PCA9685 pump channel directly (does not depend on the pump bank's state)."""
        self.hw.servos.pwm_off()

    def fan_ports(self) -> list[int]:
        return sorted(int(o.split(":")[1]) for o in pump_outputs(self.cfg).values() if o.lower().startswith("fan:"))

    def octopus_pumps_off(self) -> None:
        """Emergency path: unnumbered M106 P<n> S0 for every Octopus fan-port pump (works while a command is pending)."""
        for f in self.fan_ports():
            self.hw.octopus.emergency(f"M106 P{f} S0")

    # ------------------------------------------------------- pump speeds (PWM)
    PWM_KINDS = ("fan", "pca")      # output kinds with a 0-255 duty: Octopus fan ports, PCA9685 channels
    SPEED_KEYS = ("fast_duty", "slow_duty", "min_start_duty", "slow_ml_per_sec", "slow_finish_ml")
    SPEED_DEFAULTS = {"fast_duty": 255, "slow_duty": 140, "min_start_duty": 110, "slow_ml_per_sec": None,
                      "slow_finish_ml": 2.0}

    def _load_pump_speeds(self) -> None:
        """Pump output specs (config) + speed settings (config seed, DB override) -> bank.speed."""
        outs = pump_outputs(self.cfg)
        for pid, spec in outs.items():
            pc = self.pump_cfg.get(pid, {})
            sp = {"pwm": spec.split(":")[0].strip().lower() in self.PWM_KINDS, "out": spec}
            for k in self.SPEED_KEYS:
                v = self.store.get_setting(f"pump{pid}_{k}", pc.get(k, self.SPEED_DEFAULTS[k]))
                sp[k] = v
            if sp["slow_ml_per_sec"] is None:
                p = self.store.get_pump(pid) or {}
                sp["slow_ml_per_sec"] = round(float(p.get("ml_per_sec") or pc.get("ml_per_sec") or 1.5) * 0.5, 3)
            self.bank.speed[pid] = sp
            if pid in self.bank.outputs and not sp["pwm"]:   # on/off pumps are full-speed or off
                self.bank.speed[pid]["pwm"] = False
            fl = getattr(self.bank, "flow_ml_s", None)
            if fl is not None:                     # sim: physical flow of this pump = its calibrated (fast) ml/s
                p = self.store.get_pump(pid) or {}
                fl[pid] = float(p.get("ml_per_sec") or pc.get("ml_per_sec") or 1.5)

    def pump_speed_info(self) -> dict[int, dict[str, Any]]:
        return {pid: dict(sp) for pid, sp in self.bank.speed.items()}

    def pump_speed_settings(self, pump_id: int, **kw: Any) -> dict[str, Any]:
        sp = self.bank.speed.get(int(pump_id))
        if sp is None:
            raise ValueError("no such pump")
        if not sp.get("pwm"):
            raise ValueError(f"pump {pump_id} is on/off ({sp.get('out')}) - speed control needs a PWM output (fan:N or pca:N)")
        new = dict(sp)
        for k, v in kw.items():
            if v is None or k not in self.SPEED_KEYS:
                continue
            if k.endswith("duty") or k == "min_start_duty":
                v = int(round(float(v)))
                if not 1 <= v <= 255:
                    raise ValueError(f"{k} must be 1-255")
            else:
                v = float(v)
                if v < 0:
                    raise ValueError(f"{k} must be >= 0")
            new[k] = v
        if new["slow_duty"] > new["fast_duty"]:
            raise ValueError("slow duty must be <= fast duty")
        if new["min_start_duty"] > new["slow_duty"]:
            raise ValueError("minimum start duty must be <= slow duty")
        for k in self.SPEED_KEYS:
            self.store.set_setting(f"pump{pump_id}_{k}", new[k])
        self.bank.speed[int(pump_id)] = new
        self.publish(force=True)
        return dict(new)

    def _pump(self, pump_id: int) -> dict[str, Any]:
        p = self.store.get_pump(pump_id)
        if not p:
            raise ValueError(f"No pump {pump_id}")
        return p

    def prime(self, pump_id: int, seconds: float = 6.0) -> None:
        p = self._pump(pump_id)
        seconds = max(0.2, min(float(seconds), 30.0))
        self._maint(f"Priming pump {pump_id}", self.ctrl.run_single, pump_id, seconds, p["ml_per_sec"])

    def calibrate_run(self, pump_id: int, seconds: float = 20.0, speed: str = "fast") -> None:
        self._pump(pump_id)
        seconds = max(2.0, min(float(seconds), 60.0))
        self._calib[pump_id] = (seconds, speed)
        self._maint(f"Calibrating pump {pump_id} ({seconds:.0f}s, {speed})", self.ctrl.run_single, pump_id, seconds,
                    1.0, speed)

    def calibrate_set(self, pump_id: int, measured_ml: float, seconds: float | None = None,
                      speed: str | None = None) -> dict[str, Any]:
        prev = self._calib.get(pump_id)
        if isinstance(prev, tuple):
            prev_s, prev_speed = prev
        else:
            prev_s, prev_speed = prev, "fast"
        seconds = seconds or prev_s
        speed = speed or prev_speed
        if not seconds:
            raise ValueError("Run the calibration pour first (or pass seconds)")
        if measured_ml <= 0:
            raise ValueError("measured_ml must be > 0")
        rate = round(float(measured_ml) / float(seconds), 4)
        if speed == "slow":
            self.pump_speed_settings(pump_id, slow_ml_per_sec=rate)
            return self._pump(pump_id) | {"slow_ml_per_sec": rate}
        r = self.store.update_pump(pump_id, ml_per_sec=rate)
        self._load_pump_speeds()
        return r

    def clean(self, seconds: float = 20.0) -> None:
        seconds = max(1.0, min(float(seconds), 60.0))
        jobs = [PumpJob(p["id"], "clean", seconds * p["ml_per_sec"], p["ml_per_sec"]) for p in self.store.list_pumps()]
        self._maint("Cleaning cycle", self.ctrl.run, jobs)

    def admin_home(self) -> None:
        if self.maintenance:
            raise RuntimeError("busy")
        self._home_error = ""
        self._maint_move("Homing", self.home_all)

    def _no_cups(self, what: str) -> None:
        if self._in_flight():
            raise RuntimeError(f"Cups are on the turntable - finish or clear them before {what}")

    def admin_jog(self, indexes: int = 0, degrees: float = 0.0, steps: int = 0) -> None:
        """Jog by whole stops (keeps the pipeline mapping), by degrees, or by motor (micro)steps."""
        if indexes:
            self._no_cups("jogging")
            if not self.tt.homed:
                raise RuntimeError("Home the turntable first")
            self._maint_move(f"Jog {indexes} stop(s)", self._jog_index, int(indexes))
            return
        deg = float(degrees) or (int(steps) / self.tt.steps_per_deg if steps else 0.0)
        if not deg:
            return
        self._no_cups("jogging")
        self._maint_move(f"Jog {deg:+.2f} deg", self._jog_deg, deg)

    def _jog_index(self, k: int) -> None:
        self._admin_prepare_move("jog")
        new = self.tt.index + k
        if not 0 <= new < self.tt.n:        # the table swings out and back - it never wraps around to the other end
            raise RuntimeError(f"end of travel: there is no stop {new} (stops 0-{self.tt.n - 1}) - jog the other way")
        self.tt.goto(new)
        self._sync_world()

    def _jog_deg(self, deg: float) -> None:
        self._admin_prepare_move("jog")
        self.tt.jog_deg(deg)
        self._sync_world()

    def _sync_world(self) -> None:
        if self.hw.world is not None:
            self.hw.world.sync()

    def turntable_goto(self, index: int) -> None:
        self._no_cups("moving the table")
        self._maint_move(f"Turntable to stop {index}", lambda: (self._admin_prepare_move("go to stop"), self.tt.goto(int(index))))

    def turntable_test(self, pause_s: float = 1.0) -> None:
        """Test lap: out through stops 0..5 and back down to 0, pausing at each (check alignment by eye). It swings out
        and back like the bar does - it never makes a full circle."""
        self._no_cups("a test lap")

        def run() -> None:
            self._admin_prepare_move("test lap")
            if not self.tt.homed:
                self.home_all()
            n = self.tt.n
            for i in list(range(n)) + list(range(n - 2, -1, -1)):
                self.tt.goto(i)
                self._sync_world()
                self.publish(force=True)
                self._sleep(pause_s)
        self._maint_move("Turntable test lap", run)

    def turntable_set_home_here(self) -> dict[str, Any]:
        """Admin: 'the table is exactly at station 1 (S) right now' -> home offset = current angle - switch trigger (X=0).
        Station 1 is index 0, so home_offset = X - offset_of_stop_0, wrapped to (-180, 180] (Marlin's X is re-based by the
        same whole turns, so the table's range stays [home_offset, home_offset + 300]). Stays homed."""
        tt = self.tt
        if self.maintenance:
            raise RuntimeError("busy")
        if not tt.homed:
            raise RuntimeError("Home the turntable first")
        self._enter_manual("set station 1")
        raw = tt.x - tt.offsets[0]
        off = (raw + 180.0) % 360.0 - 180.0
        if off <= -180.0:
            off += 360.0
        shift = off - raw
        if abs(shift) > 1e-6:
            self.hw.octopus.command(f"G92 {tt.ax}{tt.x + shift:.3f}")      # same spot, X re-based by whole turns
            tt.x += shift
        tt.home_offset = round(off, 3)
        self.store.set_setting("tt_home_offset_deg", tt.home_offset)
        tt.index = 0
        tt.on_stop = True
        log.info("Home offset set from current position: %.3f deg (X=%.3f)", tt.home_offset, tt.x)
        self.publish(force=True)
        return tt.settings() | {"x": round(tt.x, 3)}

    def turntable_save_offset(self) -> dict[str, Any]:
        if self.maintenance:
            raise RuntimeError("busy")
        self._enter_manual("save stop offset")
        r = self.tt.save_offset_here()
        self.store.set_setting("tt_offsets_deg", self.tt.offsets)
        return r | self.tt.settings()

    def turntable_settings(self, **kw: Any) -> dict[str, Any]:
        """Persist steps/deg, home offset, per-stop offsets, speed, accel. steps/deg is pushed to Marlin (M92)."""
        self._enter_manual("turntable settings")
        if kw.get("steps_per_deg") is not None:
            v = float(kw["steps_per_deg"])
            if not 1 <= v <= 1000:
                raise ValueError("steps per degree must be 1-1000")
            self.tt.steps_per_deg = v
            self.store.set_setting("tt_steps_per_deg", v)
            self.tt.homed = False          # the old position no longer means the same angle
        if kw.get("home_offset_deg") is not None:
            self.tt.home_offset = float(kw["home_offset_deg"])
            self.store.set_setting("tt_home_offset_deg", self.tt.home_offset)
            self.tt.homed = False
        if kw.get("offsets_deg") is not None:
            v = [float(x) for x in kw["offsets_deg"]]
            if len(v) != self.tt.n or any(abs(x) > 15 for x in v):
                raise ValueError(f"need {self.tt.n} offsets within +/-15 deg")
            self.tt.offsets = v
            self.store.set_setting("tt_offsets_deg", v)
        if kw.get("speed_deg_s") is not None:
            self.tt.speed = max(5.0, min(float(kw["speed_deg_s"]), 120.0))
            self.store.set_setting("tt_speed_deg_s", self.tt.speed)
        if kw.get("accel_deg_s2") is not None:
            self.tt.accel = max(10.0, min(float(kw["accel_deg_s2"]), 1000.0))
            self.store.set_setting("tt_accel_deg_s2", self.tt.accel)
        if kw.get("backlash_overshoot_deg") is not None:
            self.tt.overshoot = max(0.0, min(float(kw["backlash_overshoot_deg"]), 10.0))
            self.store.set_setting("tt_backlash_overshoot_deg", self.tt.overshoot)
        if self.hw.octopus.connected:
            try:
                self.tt.configure_octopus()
            except MarlinError as exc:
                raise ValueError(f"saved, but Octopus refused: {exc}") from exc
        self.publish(force=True)
        return self.tt.settings()

    # spin-mix ------------------------------------------------------------
    def spin_settings(self, **kw: Any) -> dict[str, Any]:
        m = self.mixer
        lim = {"park_deg": (0, 180), "engage_deg": (0, 180), "wheel_rpm": (20, 400), "reverse_s": (0.3, 5.0),
               "accel_deg_s2": (500, 50000)}
        keys = {"park_deg": ("park_deg", "spin_park_deg"), "engage_deg": ("engage_deg", "spin_engage_deg"),
                "wheel_rpm": ("rpm", "spin_rpm"), "reverse_s": ("reverse_s", "spin_reverse_s"),
                "accel_deg_s2": ("accel", "spin_accel")}
        for k, (attr, skey) in keys.items():
            if kw.get(k) is not None:
                lo, hi = lim[k]
                v = float(kw[k])
                if not lo <= v <= hi:
                    raise ValueError(f"{k} must be {lo}-{hi}")
                setattr(m, attr, v)
                self.store.set_setting(skey, v)
        if self.hw.octopus.connected and (kw.get("wheel_rpm") is not None or kw.get("accel_deg_s2") is not None):
            try:
                m.configure_octopus()
            except MarlinError:
                pass
        return m.settings()

    def spin_enable(self, enabled: bool) -> dict[str, Any]:
        """Admin: switch the spin-mix station on / off (persisted). Off = recipes skip mixing, the arm is parked."""
        m = self.mixer
        enabled = bool(enabled)
        if m.busy:
            raise RuntimeError("spin-mix is running - wait for it to finish")
        if not enabled and m.enabled and m.servo is not None and m.arm != "parked":
            if not self.hw_lock.acquire(timeout=0.5):
                raise RuntimeError("Machine is busy - the spin arm is not parked; pause the bar first")
            try:
                m.park()                          # park while still 'enabled' so the servo really moves
            finally:
                self.hw_lock.release()
        m.enabled = enabled
        self.store.set_setting("spin_enabled", enabled)
        self.publish(force=True)
        return m.settings()

    def spin_servo(self, deg: float) -> dict[str, Any]:
        """Live slider: move the arm servo now (refused while the table moves or the bar is busy)."""
        if self.mixer.busy:
            raise RuntimeError("spin-mix is running")
        if not self.hw_lock.acquire(timeout=0.5):
            raise RuntimeError("Machine is busy - pause the bar first")
        try:
            self.mixer.servo_test(float(deg))
        finally:
            self.hw_lock.release()
        self.publish(force=True)
        return {"arm": self.mixer.arm, "deg": deg}

    def spin_park(self) -> None:
        self._maint("Park spin arm", self.mixer.park)

    def spin_test(self, seconds: float = 6.0, rpm: float | None = None, reverse_s: float | None = None,
                  engage: bool = True) -> None:
        """Mix test at the station: with engage=False the wheel reverses in free air (arm stays parked)."""
        seconds = max(1.0, min(float(seconds), 30.0))

        def run() -> None:
            self.octopus_connect()
            if engage:
                if not self.tt.homed:
                    raise RuntimeError("home the turntable first (the arm only engages at a station)")
                self.mixer.mix(seconds, rpm=rpm, reverse_s=reverse_s)
            else:
                m = self.mixer
                n, stroke, feed = m.plan(seconds, rpm, reverse_s)
                oc = self.hw.octopus
                oc.command("G91")
                m.spinning = True
                try:
                    for i in range(n):
                        oc.command(f"G1 {m.ax}{(1 if i % 2 == 0 else -1) * stroke:.1f} F{feed:.0f}")
                    oc.wait_moves(timeout=60)
                finally:
                    m.spinning = False
                    oc.command("G90")
        self._maint(f"Spin-mix test {seconds:.0f} s", run)

    # servos (any channel) --------------------------------------------------
    def servo_raw(self, controller: str, channel: int, us: float | None) -> dict[str, Any]:
        self.hw.servos.raw(controller, int(channel), us)
        if self.mixer.servo and self.mixer.servo.spec.get("controller") == controller and \
                int(self.mixer.servo.spec.get("channel", -1)) == int(channel):
            self.mixer.arm = "manual"           # the arm moved behind the mixer's back: re-park before indexing
        return self.hw.servos.status()

    # Octopus ---------------------------------------------------------------
    def octopus_status(self) -> dict[str, Any]:
        st = self.hw.octopus.status()
        st["error"] = st["error"] or self.octo_error
        st["position"] = None
        st["endstops"] = None
        return st

    def octopus_query(self) -> dict[str, Any]:
        st = self.octopus_status()
        if self.hw.octopus.connected and self.hw_lock.acquire(timeout=0.3):
            try:
                st["position"] = self.hw.octopus.position()
                st["endstops"] = self.hw.octopus.endstops()
            except MarlinError as exc:
                st["error"] = str(exc)
            finally:
                self.hw_lock.release()
        return st

    def octopus_send(self, line: str) -> dict[str, Any]:
        """Admin console: one G-code line. Motion commands are refused while drinks are in flight."""
        line = line.strip()
        if not line or len(line) > 96 or "\n" in line:
            raise ValueError("one G-code line, max 96 characters")
        code = line.split()[0].upper()
        if code in ("M112", "M410", "M108"):
            self.hw.octopus.emergency(code)
            if code == "M112":
                self.tt.homed = False
                self.mixer.arm = "unknown"
            return {"reply": [], "status": self.octopus_status()}
        if code[:2] in ("G0", "G1", "G2", "G3") or code in ("G28", "G92"):
            self._no_cups("sending motion G-code")
            self._enter_manual("G-code console")
            self.tt.homed = False if code in ("G28", "G92") or code[:2] in ("G0", "G1") else self.tt.homed
        if not self.hw_lock.acquire(timeout=0.5):
            raise RuntimeError("Machine is busy - pause the bar first")
        try:
            self.octopus_connect()
            reply = self.hw.octopus.command(line, timeout=30.0)
        except MarlinError as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            self.hw_lock.release()
        return {"reply": reply, "status": self.octopus_status()}

    # ------------------------------------------------ Octopus link choice (sim / real COM port = hybrid)
    def _sim_capable(self) -> bool:
        return bool(self.hw.extra.get("sim_capable"))

    def octopus_ports(self) -> dict[str, Any]:
        """Serial ports on this computer + which Octopus link is in use (Admin -> Octopus)."""
        return {"ports": list_serial_ports(), "can_switch": self._sim_capable(),
                "current": self.hw.extra.get("octopus_port") or (self.cfg.get("octopus") or {}).get("port"),
                "hybrid": bool(self.hw.extra.get("hybrid")), "connected": self.hw.octopus.connected}

    def octopus_use_port(self, port: str | None) -> dict[str, Any]:
        """Simulation / hybrid only: ``port`` = a real serial port (COM5, /dev/ttyACM0) -> hybrid (real Octopus,
        simulated MCP23017 pumps, scales, servo); ``port`` None/"simulated" -> back to the simulated Marlin."""
        if not self._sim_capable():
            raise ValueError("this machine runs on the real Pi hardware - change octopus.port in config.yaml instead")
        if self._in_flight():
            raise RuntimeError("drinks are on the table - wait until they are picked up")
        port = (port or "").strip()
        real = bool(port) and port.lower() != "simulated"
        fake = self.hw.fake_marlin
        if not self.hw_lock.acquire(timeout=2.0):
            raise RuntimeError("Machine is busy - pause the bar first")
        try:
            oc = self.hw.octopus
            try:
                if oc.connected:
                    for f in self.fan_ports():
                        oc.command(f"M107 P{f}", timeout=1.0)
                    oc.command("M400", timeout=5.0)
            except Exception:
                pass
            oc.close()
            baud = int((self.cfg.get("octopus") or {}).get("baud", 250000))
            oc.opener = pyserial_opener(port, baud) if real else fake.reopen
            self.hw.extra["hybrid"] = real
            self.hw.extra["octopus_port"] = port if real else "simulated"
            def oct_cmd(line: str) -> None:      # fan-port pumps follow whichever Octopus link is active
                oc.command(line, timeout=2.0)
            oct_cmd.connected = lambda: oc.connected   # type: ignore[attr-defined]
            self.hw.pumps.fan_sender = oct_cmd
            self.hw.world.angle_fn = (lambda: self.tt.x) if real else fake.table_deg
            self.tt.homed = False
            self.mixer.arm = "unknown"
            try:
                self.octopus_connect(force=True)
            except MarlinError as exc:
                raise RuntimeError(str(exc)) from exc
        finally:
            self.hw_lock.release()
        self.publish(force=True)
        return self.octopus_ports()

    def octopus_reconnect(self) -> dict[str, Any]:
        if not self.hw_lock.acquire(timeout=2.0):
            raise RuntimeError("Machine is busy - pause the bar first")
        try:
            self.tt.homed = False
            self.mixer.arm = "unknown"
            try:
                self.octopus_connect(force=True)
            except MarlinError as exc:
                raise RuntimeError(str(exc)) from exc
        finally:
            self.hw_lock.release()
        self._home_error = ""
        self._wake.set()
        return self.octopus_status()

    # e-stop ----------------------------------------------------------------
    def soft_estop(self, on: bool = True) -> None:
        """Admin e-stop: latches like the physical button (pumps off, M410 + M18, re-home needed)."""
        if on:
            self.inputs.soft_estop = True
            self.ctrl.stop_all()
            self.pwm_pumps_off()
            self.mixer.stop()
            try:
                self.hw.octopus.emergency("M410")
                self.octopus_pumps_off()
            except Exception:
                pass
        else:
            self.inputs.soft_estop = False
        self._wake.set()
        self.publish(force=True)

    def stop_maintenance(self) -> None:
        self.ctrl.stop_all()
        self.mixer.stop()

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

    # scales (one per station possible) -------------------------------------
    def _reading_allowed(self) -> bool:
        """Live scale reads for the Admin display are skipped in manual mode and while a move / job is running, so they
        never contend with the table (and nothing 'measures cups' while Jim is adjusting)."""
        return not self.manual and not self.maintenance

    def scales_info(self, live: bool = True) -> list[dict[str, Any]]:
        """Per-position scale rows for Admin. live=True reads the enabled scales (one reader at a time, never in manual
        mode / during a move); live=False (the status poll) never touches the hardware and returns the last live rows."""
        if self._reading_allowed():
            if live and self._scale_lock.acquire(blocking=False):
                try:
                    rows = self._scale_rows(read=True)
                    self._scales_last = rows
                    return rows
                finally:
                    self._scale_lock.release()
            if self._scales_last is not None:
                return self._scales_last
        return self._scale_rows(read=False)

    def _scale_rows(self, read: bool) -> list[dict[str, Any]]:
        out = []
        for pos in range(self.tt.n):
            spec = self.scale_specs.get(pos, {})
            sc = self.hw.scales.get(pos)
            on = bool(spec.get("enabled"))
            g = raw = None
            if read and on and sc is not None:
                try:
                    raw = sc.read_raw()
                    g = None if raw is None else round((raw - sc.offset) / sc.scale_factor, 1)
                except Exception:
                    raw = None
            role = {v: k for k, v in self.car["stations"].items()}.get(pos, "")
            out.append({"pos": pos, "label": self.tt.labels[pos], "role": role, "configured": bool(spec),
                        "enabled": on, "present": sc is not None, "grams": g, "raw": raw, "live": bool(read),
                        "cup": None if g is None else g >= self.cup_threshold_g(pos), "puck_g": self.puck_for(pos),
                        "scale_factor": sc.scale_factor if sc else None, "offset": sc.offset if sc else None,
                        "pins": {"dout": spec.get("dout_gpio"), "sck": spec.get("sck_gpio")}})
        return out

    @staticmethod
    def _migrate_scale_wiring_swap(store: Any, a: int = 0, b: int = 3) -> None:
        """One-time (Dec 2026): the HX711 wired to GPIO 5/6 turned out to sit under N (position 3) and the one on GPIO 20/21
        under S (position 0), so config.yaml now lists the pins swapped. Calibration, tare and the empty-puck weight belong
        to the load cell, not the table position - and Admin stored them per POSITION - so move them with the cell."""
        if store.get_setting("scale_wiring_swapped_s_n"):
            return
        for kind in ("factor", "offset"):
            ka, kb = f"scale{a}_{kind}", f"scale{b}_{kind}"
            va, vb = store.get_setting(ka), store.get_setting(kb)
            for key, val in ((ka, vb), (kb, va)):
                if val is None:
                    store.del_setting(key)
                else:
                    store.set_setting(key, val)
        by_pos = dict(store.get_setting("puck_g_by_pos", {}) or {})
        pa, pb = by_pos.pop(str(a), None), by_pos.pop(str(b), None)
        if pb is not None:
            by_pos[str(a)] = pb
        if pa is not None:
            by_pos[str(b)] = pa
        store.set_setting("puck_g_by_pos", by_pos)
        store.set_setting("scale_wiring_swapped_s_n", True)
        log.info("scale wiring swap: S and N HX711 calibration / tare / empty-puck weights exchanged")

    def _scale(self, pos: int):
        pos = int(pos)
        if not self.scale_specs.get(pos, {}).get("enabled"):
            raise ValueError(f"no enabled scale at position {pos}")
        sc = self.hw.scales.get(pos)
        if sc is None:
            raise ValueError(f"scale at position {pos} is not responding")
        return sc

    def scale_enable(self, pos: int, enabled: bool) -> list[dict[str, Any]]:
        pos = int(pos)
        if pos not in self.scale_specs:
            if not 0 <= pos < self.tt.n:
                raise ValueError("bad position")
            self.scale_specs[pos] = {"pos": pos}
        self.scale_specs[pos]["enabled"] = bool(enabled)
        self.store.set_setting(f"scale{pos}_enabled", bool(enabled))
        if enabled:
            sc = self.hw.scale_factory(pos)
            if sc is None:
                raise ValueError(f"enabled, but the HX711 at position {pos} isn't answering (check DOUT/SCK pins)")
            sc.scale_factor = float(self.store.get_setting(f"scale{pos}_factor", sc.scale_factor))
            sc.offset = float(self.store.get_setting(f"scale{pos}_offset", sc.offset))
        self.publish(force=True)
        return self.scales_info()

    def scale_tare_pos(self, pos: int) -> list[dict[str, Any]]:
        sc = self._scale(pos)
        sc.tare()
        self.store.set_setting(f"scale{int(pos)}_offset", sc.offset)
        return self.scales_info()

    def scale_calibrate_pos(self, pos: int, known_g: float) -> list[dict[str, Any]]:
        sc = self._scale(pos)
        try:
            sc.calibrate(known_g)
        except RuntimeError as exc:
            raise ValueError(str(exc)) from exc
        self.store.set_setting(f"scale{int(pos)}_factor", sc.scale_factor)
        return self.scales_info()

    # v22-compatible single "pour scale" helpers
    def scale_read(self, live: bool = True) -> dict[str, Any]:
        sc = self.scale_at("pour")
        if sc is None:
            return {"enabled": False}
        out = {"enabled": True, "grams": None, "raw": None, "scale_factor": sc.scale_factor, "offset": sc.offset,
               "live": False}
        if live and self._reading_allowed():
            raw = sc.read_raw()                       # one read (it used to read twice)
            out.update(raw=raw, grams=None if raw is None else (raw - sc.offset) / sc.scale_factor, live=True)
        return out

    def scale_tare(self) -> dict[str, Any]:
        self.scale_tare_pos(self.car["stations"]["pour"])
        return self.scale_read()

    def scale_calibrate(self, known_g: float) -> dict[str, Any]:
        self.scale_calibrate_pos(self.car["stations"]["pour"], known_g)
        return self.scale_read()

    # pumps: measure flow on a scale -------------------------------------------
    def calibrate_weigh(self, pump_id: int, seconds: float = 10.0, pos: int | None = None,
                        speed: str = "fast") -> None:
        """Run a pump for `seconds` into the cup on the pour-station scale and set ml/s from the weight gained."""
        self._pump(pump_id)
        seconds = max(2.0, min(float(seconds), 60.0))
        pos = self.car["stations"]["pour"] if pos is None else int(pos)
        sc = self._scale(pos)

        def run() -> None:
            g0 = sc.grams()
            if g0 is None:
                raise RuntimeError("scale not responding")
            if g0 < self.glass_min_g and self.hw.world is not None:
                self.hw.world.place_glass(pos)       # sim: the host puts a cup under the nozzle
                g0 = sc.grams() or 0.0
            self.ctrl.run_single(pump_id, seconds, self._pump(pump_id)["ml_per_sec"], speed)
            self._sleep(0.8)
            g1 = sc.grams()
            if g1 is None:
                raise RuntimeError("scale not responding")
            p = self._pump(pump_id)
            dens = float(self.ingredients.get(p["ingredient"] or "", {}).get("density", 1.0))
            ml = (g1 - g0) / dens
            if ml <= 0.5:
                raise RuntimeError(f"pump {pump_id}: no weight gained ({g1 - g0:.1f} g) - is it primed?")
            if speed == "slow":
                self.pump_speed_settings(pump_id, slow_ml_per_sec=round(ml / seconds, 4))
            else:
                self.store.update_pump(pump_id, ml_per_sec=round(ml / seconds, 4))
            self._calib_result[pump_id] = {"grams": round(g1 - g0, 1), "ml": round(ml, 1), "seconds": seconds,
                                           "ml_per_sec": round(ml / seconds, 4), "speed": speed}
            self._alert(f"Pump {pump_id} ({speed}): {ml:.1f} ml in {seconds:.0f} s -> {ml / seconds:.3f} ml/s saved")
        self._maint(f"Weigh-calibrating pump {pump_id}", run)

    def run_pump(self, pump_id: int, seconds: float, speed: str = "fast", duty: int | None = None) -> None:
        """Run a pump N s. PWM pumps: at fast/slow, or at an arbitrary duty (min-start-duty test)."""
        p = self._pump(pump_id)
        seconds = max(0.1, min(float(seconds), 60.0))
        if duty is not None:
            self._maint(f"Pump {pump_id} for {seconds:.1f} s at duty {duty}", self._run_duty, pump_id, seconds, duty)
            return
        self._maint(f"Pump {pump_id} for {seconds:.1f} s ({speed})", self.ctrl.run_single, pump_id, seconds,
                    p["ml_per_sec"], speed)

    def _run_duty(self, pump_id: int, seconds: float, duty: int) -> None:
        try:
            self.bank.set_level(pump_id, int(duty))
            end = time.monotonic() + seconds / self.sim_speed
            while time.monotonic() < end and not self.inputs.estop_pressed():
                time.sleep(0.02)
        finally:
            self.bank.set_level(pump_id, 0)
