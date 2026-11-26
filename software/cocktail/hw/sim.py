"""Simulated hardware: a tiny physics model of the carousel used off-Pi and in tests.

SimWorld tracks what sits in each turntable slot (glass, grams of ice/liquid).
Sensors read from it, actuators write to it.  Time is scaled by sim_speed.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable

from .base import (DigitalIn, DigitalOut, HBridge, Indicator, Inputs, PumpBank, ScaleBase,
                   Servo, StepperAxis, trapezoid)

log = logging.getLogger("cocktail.sim")


class SimWorld:
    GLASS_G = 250.0

    def __init__(self, slots: int, stations: dict[str, int], sim_speed: float = 1.0):
        self.n = slots
        self.stations = stations
        self.sim_speed = sim_speed
        self.index = 0                      # turntable index (slot s sits at position (s + index) % n)
        self.moving = False
        self.glass = [False] * slots
        self.grams = [0.0] * slots          # contents (ice + liquid)
        self.auto_glass = True              # simulated guests place / pick up glasses
        self.place_delay_s = 0.5            # (machine) seconds a simulated guest takes to put the glass down
        self.hopper_g = 1000.0              # ice in the hopper (v2.1 hopper: ~1100 g cubes / ~750 g nugget to MAX)
        self.ice_jam_pulses = 0             # >0: auger makes no progress for this many forward pulses
        self.z_down = False
        self.lock = threading.RLock()

    def slot_at(self, station: str) -> int:
        return (self.stations[station] - self.index) % self.n

    def place_glass(self, station: str = "load") -> None:
        with self.lock:
            s = self.slot_at(station)
            self.glass[s], self.grams[s] = True, 0.0

    def remove_glass(self, station: str = "load") -> None:
        with self.lock:
            s = self.slot_at(station)
            self.glass[s], self.grams[s] = False, 0.0

    def add(self, station: str, grams: float) -> None:
        with self.lock:
            if self.moving:
                return
            s = self.slot_at(station)
            if self.glass[s]:
                self.grams[s] += grams


class SimPumpBank(PumpBank):
    def __init__(self, pump_gpios: dict[int, int], world: SimWorld | None = None):
        super().__init__(pump_gpios)
        self.events: list[tuple[float, int, bool]] = []
        self.flow_ml_s: dict[int, float] = {}
        self.listeners: list[Callable[[], None]] = []

    def _write(self, pump_id: int, on: bool) -> None:
        if pump_id not in self.pump_gpios:
            raise KeyError(pump_id)
        for fn in self.listeners:
            fn()
        self.events.append((time.monotonic(), pump_id, on))


class SimInputs(Inputs):
    def __init__(self) -> None:
        self.estop = False
        self.button = False

    def estop_pressed(self) -> bool:
        return self.estop

    def button_pressed(self) -> bool:
        if self.button:
            self.button = False
            return True
        return False


class SimSlotScale(ScaleBase):
    """Pour-station load cell: reads the puck that is lifted onto the pad, and
    integrates simulated pump flow into it."""

    def __init__(self, world: SimWorld, pumps: SimPumpBank, station: str = "pour"):
        self.world, self.pumps, self.station = world, pumps, station
        self.scale_factor, self.offset = 1.0, 0.0
        self._last = time.monotonic()
        self._lock = threading.Lock()
        pumps.listeners.append(self._integrate)

    def _integrate(self) -> None:
        with self._lock:
            now = time.monotonic()
            dt = (now - self._last) * self.world.sim_speed
            self._last = now
            for pid, on in self.pumps._state.items():
                if on:
                    self.world.add(self.station, self.pumps.flow_ml_s.get(pid, 1.5) * dt)

    def read_raw(self) -> float | None:
        self._integrate()
        w = self.world
        with w.lock:
            if w.moving:
                return 0.0
            s = w.slot_at(self.station)
            return (w.GLASS_G + w.grams[s]) if w.glass[s] else 0.0


class SimHopperScale(ScaleBase):
    def __init__(self, world: SimWorld):
        self.world = world
        self.scale_factor, self.offset = 1.0, 0.0
        self.module_g = 1800.0  # empty hopper + auger + motor

    def read_raw(self) -> float | None:
        return self.module_g + self.world.hopper_g


class SimIceMotor(HBridge):
    """Auger: forward moves ice from hopper into the glass at the ice station."""

    def __init__(self, world: SimWorld, rate_g_s: float = 18.0):
        self.world, self.rate = world, rate_g_s
        self._t = time.monotonic()
        self._lock = threading.Lock()
        self._fwd_started_jammed = False

        class _Pin(DigitalOut):
            def _write(self, on: bool) -> None:
                pass
        super().__init__(_Pin(), _Pin())

    def _integrate(self) -> None:
        with self._lock:
            now = time.monotonic()
            dt = (now - self._t) * self.world.sim_speed
            self._t = now
            if self.state == "fwd" and not self._fwd_started_jammed:
                g = min(self.world.hopper_g, self.rate * dt)
                self.world.hopper_g -= g
                self.world.add("ice", g)

    def forward(self) -> None:
        self._integrate()
        self._fwd_started_jammed = self.world.ice_jam_pulses > 0
        if self._fwd_started_jammed:
            self.world.ice_jam_pulses -= 1
        super().forward()

    def reverse(self) -> None:
        self._integrate()
        super().reverse()

    def stop(self) -> None:
        self._integrate()
        super().stop()


class SimStepper(StepperAxis):
    def __init__(self, name: str, sim_speed: float = 1.0, on_move: Callable[[bool], None] | None = None,
                 enabled: Callable[[], bool] | None = None):
        super().__init__()
        self.name, self.sim_speed = name, sim_speed
        self.on_move = on_move
        self.enabled = enabled or (lambda: True)

    def move_steps(self, steps: int, speed: float, accel: float, stop=None) -> int:
        if not self.enabled():
            raise RuntimeError(f"{self.name}: drivers disabled")
        sign = 1 if steps >= 0 else -1
        done = 0
        self.moving = True
        if self.on_move:
            self.on_move(True)
        try:
            for f, n in trapezoid(steps, speed, accel):
                if stop and stop():
                    break
                time.sleep(n / f / self.sim_speed)
                done += n
                self.position += sign * n
        finally:
            self.moving = False
            if self.on_move:
                self.on_move(False)
        return sign * done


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


class SimServo(Servo):
    def move(self, angle: float) -> None:
        self.angle = angle


class SimIndicator(Indicator):
    def __init__(self) -> None:
        self.state = "idle"

    def set_state(self, state: str, progress: float = 0.0) -> None:
        self.state = state
