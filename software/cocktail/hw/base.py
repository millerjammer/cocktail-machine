"""Abstract hardware interfaces."""
from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import Callable


class PumpBank(ABC):
    """A set of on/off pump outputs keyed by pump id (``outputs`` maps id -> output spec, e.g. "mcp:3")."""

    def __init__(self, outputs: dict[int, str]):
        self.outputs = dict(outputs)
        self.pump_gpios = self.outputs          # (v22 name, kept for the watchdog / callers)
        self._state = {pid: False for pid in outputs}
        self._on_since: dict[int, float] = {}
        self._lock = threading.RLock()
        self.last_off = 0.0
        self._level = {pid: 0 for pid in outputs}       # 0-255 PWM duty (on/off outputs: 0 or 255)
        # per-pump speed settings for PWM outputs (set by the Machine from config + DB):
        #   {"pwm": bool, "fast_duty", "slow_duty", "min_start_duty", "slow_ml_per_sec", "slow_finish_ml"}
        self.speed: dict[int, dict] = {}

    @abstractmethod
    def _write(self, pump_id: int, on: bool) -> None: ...

    def _write_level(self, pump_id: int, level: int) -> None:
        self._write(pump_id, level > 0)

    def set_level(self, pump_id: int, level: int) -> None:
        """Set a PWM duty 0-255 (0 = off). On/off outputs treat any level > 0 as on."""
        level = max(0, min(255, int(round(level))))
        with self._lock:
            was = self._state.get(pump_id)
            self._write_level(pump_id, level)
            self._level[pump_id] = level
            self._state[pump_id] = level > 0
            if level > 0:
                self._on_since.setdefault(pump_id, time.monotonic())
            else:
                self._on_since.pop(pump_id, None)
                if was:
                    self.last_off = time.monotonic()

    def level(self, pump_id: int) -> int:
        return self._level.get(pump_id, 0)

    def is_pwm(self, pump_id: int) -> bool:
        return bool(self.speed.get(pump_id, {}).get("pwm"))

    def set(self, pump_id: int, on: bool) -> None:
        """On = the pump's FAST duty for PWM outputs (255 otherwise); off = 0."""
        if on and self.is_pwm(pump_id):
            self.set_level(pump_id, int(self.speed[pump_id].get("fast_duty", 255)))
            return
        if not on:
            self.set_level(pump_id, 0)
            return
        with self._lock:
            was = self._state.get(pump_id)
            self._write(pump_id, on)
            self._state[pump_id] = on
            self._level[pump_id] = 255
            if on:
                self._on_since.setdefault(pump_id, time.monotonic())
            else:
                self._on_since.pop(pump_id, None)
                if was:
                    self.last_off = time.monotonic()

    def on(self, pump_id: int) -> None:
        self.set(pump_id, True)

    def off(self, pump_id: int) -> None:
        self.set(pump_id, False)

    def all_off(self) -> None:
        with self._lock:
            for pid in list(self._state):
                try:
                    self.set(pid, False)
                except Exception:
                    pass

    def is_on(self, pump_id: int) -> bool:
        return self._state.get(pump_id, False)

    def any_on(self) -> bool:
        return any(self._state.values())

    def running(self) -> dict[int, float]:
        now = time.monotonic()
        with self._lock:
            return {pid: now - t for pid, t in self._on_since.items()}

    def close(self) -> None:
        self.all_off()


class Inputs(ABC):
    @abstractmethod
    def estop_pressed(self) -> bool: ...

    @abstractmethod
    def button_pressed(self) -> bool: ...

    def close(self) -> None:
        pass


class ScaleBase(ABC):
    scale_factor: float = 1.0
    offset: float = 0.0

    @abstractmethod
    def read_raw(self, samples: int = 5) -> float | None: ...

    def grams(self, samples: int | None = None) -> float | None:
        raw = self.read_raw() if samples is None else self.read_raw(samples=samples)
        if raw is None:
            return None
        return (raw - self.offset) / self.scale_factor

    def tare(self) -> None:
        raw = self.read_raw()
        if raw is not None:
            self.offset = raw

    def calibrate(self, known_grams: float) -> float:
        raw = self.read_raw()
        if raw is None or known_grams <= 0:
            raise RuntimeError("scale not responding")
        if abs(raw - self.offset) < 1e-3 * max(1.0, abs(self.scale_factor)):
            raise RuntimeError("no weight on the scale since the last tare - put the known weight on first")
        self.scale_factor = (raw - self.offset) / known_grams
        return self.scale_factor

    def close(self) -> None:
        pass


class Indicator:
    def set_state(self, state: str, progress: float = 0.0) -> None:
        pass

    def close(self) -> None:
        pass


class DigitalOut(ABC):
    """Single on/off output (expander pin, LED)."""

    def __init__(self) -> None:
        self.value = False

    @abstractmethod
    def _write(self, on: bool) -> None: ...

    def set(self, on: bool) -> None:
        self._write(bool(on))
        self.value = bool(on)

    def on(self) -> None:
        self.set(True)

    def off(self) -> None:
        self.set(False)


class DigitalIn(ABC):
    @abstractmethod
    def read(self) -> bool:
        """True = active (glass seen / switch triggered), already polarity-corrected."""


def move_time(dist: float, v: float, a: float) -> float:
    """Seconds for a rest-to-rest trapezoidal move (Marlin planner, ignoring jerk / junction deviation)."""
    d = abs(dist)
    if d <= 0:
        return 0.0
    if d >= v * v / a:
        return d / v + v / a
    return 2.0 * (d / a) ** 0.5
