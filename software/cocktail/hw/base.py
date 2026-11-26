"""Abstract hardware interfaces."""
from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import Callable


class PumpBank(ABC):
    """A set of on/off pump outputs keyed by pump id."""

    def __init__(self, pump_gpios: dict[int, int]):
        self.pump_gpios = dict(pump_gpios)
        self._state = {pid: False for pid in pump_gpios}
        self._on_since: dict[int, float] = {}
        self._lock = threading.RLock()
        self.last_off = 0.0

    @abstractmethod
    def _write(self, pump_id: int, on: bool) -> None: ...

    def set(self, pump_id: int, on: bool) -> None:
        with self._lock:
            was = self._state.get(pump_id)
            self._write(pump_id, on)
            self._state[pump_id] = on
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
    def read_raw(self) -> float | None: ...

    def grams(self) -> float | None:
        raw = self.read_raw()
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
    """Single on/off output (MOSFET channel, driver enable, H-bridge input)."""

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


class Servo(ABC):
    angle: float | None = None

    @abstractmethod
    def move(self, angle: float) -> None: ...

    def detach(self) -> None:
        pass


class HBridge:
    """DC motor on a 2-input driver (DRV8871): fwd / rev / coast."""

    def __init__(self, in1: DigitalOut, in2: DigitalOut):
        self.in1, self.in2 = in1, in2
        self.state = "stop"

    def forward(self) -> None:
        self.in2.off(); self.in1.on(); self.state = "fwd"

    def reverse(self) -> None:
        self.in1.off(); self.in2.on(); self.state = "rev"

    def stop(self) -> None:
        self.in1.off(); self.in2.off(); self.state = "stop"


class StepperAxis(ABC):
    """STEP/DIR axis. Positions are in (micro)steps; motion is blocking."""

    def __init__(self) -> None:
        self.position = 0
        self.moving = False

    @abstractmethod
    def move_steps(self, steps: int, speed: float, accel: float,
                   stop: Callable[[], bool] | None = None) -> int:
        """Move `steps` (signed). Returns steps actually moved (less if stopped)."""

    def close(self) -> None:
        pass


def trapezoid(steps: int, speed: float, accel: float, chunk: int = 32) -> list[tuple[float, int]]:
    """Split a move into (frequency, n_steps) segments with linear accel/decel."""
    steps = abs(int(steps))
    if steps == 0:
        return []
    out: list[tuple[float, int]] = []
    v0 = min(speed, max(200.0, accel * 0.05))
    done = 0
    while done < steps:
        n = min(chunk, steps - done)
        # distance to go after this chunk & distance needed to decelerate from current speed
        remaining = steps - done
        s_acc = done
        v_up = (v0 * v0 + 2 * accel * s_acc) ** 0.5
        v_down = (v0 * v0 + 2 * accel * max(0, remaining - n)) ** 0.5
        v = max(v0, min(speed, v_up, v_down))
        out.append((v, n))
        done += n
    return out
