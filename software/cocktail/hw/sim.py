"""Simulated v25 hardware: a small physics model of the 6-pocket turntable used off-Pi and in tests.

SimWorld tracks what sits in each pocket (cup, grams of liquid). The table angle comes from the simulated
Marlin (FakeMarlin) so the app drives the sim through exactly the same G-code path as the real Octopus.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

from .base import DigitalIn, DigitalOut, Indicator, Inputs, PumpBank, ScaleBase

log = logging.getLogger("cocktail.sim")


class SimWorld:
    PUCK_G = 103.0                          # an empty puck on the pad (the real scales read puck + cup)
    GLASS_G = 30.0                          # plastic cup + hand-added ice (what the load cell sees)

    def __init__(self, slots: int, stations: dict[str, int], sim_speed: float = 1.0):
        self.n = slots
        self.stations = stations
        self.sim_speed = sim_speed
        self.index = 0                      # turntable index (slot s sits at position (s + index) % n)
        self.moving = False
        self.spinning = False               # spin-mix wheel turning
        self.arm_engaged = False
        self.glass = [False] * slots
        self.grams = [0.0] * slots
        self.mixed_s = [0.0] * slots        # seconds of agitation each cup got (sim view)
        self.auto_glass = True              # simulated guests place / pick up cups
        self.place_delay_s = 0.5
        self.lock = threading.RLock()
        self.angle_fn: Callable[[], float] | None = None    # physical table angle (deg, hall at 0)

    def table_pos(self) -> float:
        """Continuous index (0..n) from the physical angle."""
        if self.angle_fn is None:
            return float(self.index)
        return (self.angle_fn() % 360.0) / (360.0 / self.n)

    def sync(self) -> None:
        self.index = int(round(self.table_pos())) % self.n

    def slot_at(self, station: str | int) -> int:
        pos = self.stations[station] if isinstance(station, str) else int(station)
        return (pos - self.index) % self.n

    def place_glass(self, station: str | int = "load") -> None:
        with self.lock:
            s = self.slot_at(station)
            self.glass[s], self.grams[s], self.mixed_s[s] = True, 0.0, 0.0

    def remove_glass(self, station: str | int = "load") -> None:
        with self.lock:
            s = self.slot_at(station)
            self.glass[s], self.grams[s], self.mixed_s[s] = False, 0.0, 0.0

    def add(self, station: str | int, grams: float) -> None:
        with self.lock:
            if self.moving:
                return                       # liquid onto the deck (interlocks should make this impossible)
            s = self.slot_at(station)
            if self.glass[s]:
                self.grams[s] += grams


class SimPumpBank(PumpBank):
    """Pumps pour into whatever cup is under the nozzle (the pour station)."""

    def __init__(self, outputs: dict[int, str], world: SimWorld | None = None):
        super().__init__(outputs)
        self.world = world
        self.events: list[tuple[float, int, bool]] = []
        self.fan_sender: Callable[[str], Any] | None = None   # Octopus link (simulated Marlin, or the real board in hybrid)
        self.flow_ml_s: dict[int, float] = {}
        self.level_events: list[tuple[float, int, int]] = []
        self._t = time.monotonic()
        self._ilock = threading.Lock()

    def integrate(self) -> None:
        with self._ilock:
            now = time.monotonic()
            if self.world is None:
                self._t = now
                return
            dt = (now - self._t) * self.world.sim_speed
            self._t = now
            for pid, on in self._state.items():
                if on:
                    self.world.add("pour", self.flow_of(pid) * dt)

    def flow_of(self, pid: int) -> float:
        """Flow now: full ml/s for on/off pumps; for PWM pumps interpolate between the slow- and fast-duty flows."""
        full = self.flow_ml_s.get(pid, 1.5)
        sp = self.speed.get(pid) or {}
        if not sp.get("pwm"):
            return full
        lvl = self.level(pid)
        fd, sd = int(sp.get("fast_duty", 255)), int(sp.get("slow_duty", 140))
        slow = float(sp.get("slow_ml_per_sec") or full * 0.5)
        if lvl <= 0:
            return 0.0
        if fd == sd:
            return full
        f = (lvl - sd) / (fd - sd)
        return max(0.0, slow + (full - slow) * f)

    def _forward_fan(self, pump_id: int, level: int) -> None:
        spec = str(self.outputs.get(pump_id, ""))
        if self.fan_sender is not None and spec.lower().startswith("fan:") and \
                getattr(self.fan_sender, "connected", lambda: True)():
            port = spec.split(":")[1]
            try:
                self.fan_sender(f"M106 P{port} S{level}" if level > 0 else f"M107 P{port}")
            except Exception as exc:
                log.warning("hybrid: Octopus pump %s: %s", pump_id, exc)

    def _write(self, pump_id: int, on: bool) -> None:      # (on/off path; level path below is used by set_level)
        if pump_id not in self.outputs:
            raise KeyError(pump_id)
        self.integrate()
        self.events.append((time.monotonic(), pump_id, on))

    def _write_level(self, pump_id: int, level: int) -> None:
        if pump_id not in self.outputs:
            raise KeyError(pump_id)
        self.integrate()
        self.level_events.append((time.monotonic(), pump_id, level))
        self._forward_fan(pump_id, level)


class SimInputs(Inputs):
    def __init__(self) -> None:
        self.estop = False          # simulated physical e-stop button
        self.soft_estop = False     # Admin e-stop latch
        self.button = False

    def estop_pressed(self) -> bool:
        return self.estop or self.soft_estop

    def button_pressed(self) -> bool:
        if self.button:
            self.button = False
            return True
        return False


class SimSlotScale(ScaleBase):
    """Load cell under the weigh pad at table position ``pos``: reads the cup in whichever pocket is there."""

    def __init__(self, world: SimWorld, pumps: SimPumpBank, pos: int):
        self.world, self.pumps, self.pos = world, pumps, pos
        self.scale_factor, self.offset = 1.0, 0.0

    def read_raw(self, samples: int = 5) -> float | None:
        self.pumps.integrate()
        w = self.world
        with w.lock:
            if w.moving:
                return 0.0
            s = w.slot_at(self.pos)
            return w.PUCK_G + ((w.GLASS_G + w.grams[s]) if w.glass[s] else 0.0)


class SimPin(DigitalOut):
    def __init__(self, name: str = "") -> None:
        super().__init__()
        self.name = name

    def _write(self, on: bool) -> None:
        pass


class SimFuncIn(DigitalIn):
    def __init__(self, fn: Callable[[], bool]):
        self.fn = fn

    def read(self) -> bool:
        return bool(self.fn())


class SimIndicator(Indicator):
    def __init__(self) -> None:
        self.state = "idle"

    def set_state(self, state: str, progress: float = 0.0) -> None:
        self.state = state
