"""v25 stations: turntable indexing (Octopus X axis), spin-mix (servo arm + Octopus Y axis), and the interlocks.
All motion is blocking and must be called from worker threads.

Units: the Octopus is configured so 1 X unit = 1 degree of turntable and 1 Y unit = 1 degree of the spin wheel.
Feedrates are sent in units/min (Marlin's F)."""
from __future__ import annotations

import logging
import math
import threading
import time
from typing import Any, Callable

from .hw import Hardware
from .hw.base import move_time
from .hw.marlin import MarlinError

log = logging.getLogger("cocktail.carousel")


class InterlockError(RuntimeError):
    pass


class Interlocks:
    """Single place that decides what may move. Checked before every motion AND continuously by the pump
    watchdog (pumps drop if the table starts moving)."""

    def __init__(self, hw: Hardware):
        self.hw = hw
        self.turntable: Turntable | None = None
        self.mixer: SpinMixer | None = None

    def estop(self) -> bool:
        return self.hw.inputs.estop_pressed()

    def rotation_blockers(self, homing: bool = False) -> list[str]:
        b = []
        if self.estop():
            b.append("e-stop pressed")
        if not self.hw.octopus.connected:
            b.append("Octopus not connected")
        if not homing and self.turntable and not self.turntable.homed:
            b.append("turntable not homed")
        if self.mixer and self.mixer.enabled and self.mixer.arm != "parked":
            b.append("spin arm not parked")
        if self.mixer and self.mixer.spinning:
            b.append("spin wheel turning")
        if self.hw.pumps.any_on():
            b.append("pump running")
        return b

    def check_rotation(self, homing: bool = False) -> None:
        b = self.rotation_blockers(homing)
        if b:
            raise InterlockError("rotation blocked: " + ", ".join(b))

    def station_blocker(self) -> str | None:
        """Why dispensing / engaging the arm must not happen right now (None = OK)."""
        if self.estop():
            return "e-stop pressed"
        tt = self.turntable
        if tt is not None:
            if tt.moving:
                return "turntable moving"
            if not tt.aligned:
                return "turntable not aligned"
        return None

    def check_station(self) -> None:
        why = self.station_blocker()
        if why:
            raise InterlockError(why)


def default_steps_per_deg(c: dict[str, Any]) -> float:
    return float(c.get("motor_steps_per_rev", 200)) * float(c.get("microsteps", 16)) * float(c.get("gear_ratio", 7.5)) / 360.0


class Turntable:
    """Indexes the 6-pocket table through Marlin. Every move finishes CCW (+X) to take up gear backlash."""

    def __init__(self, hw: Hardware, cfg: dict[str, Any], interlocks: Interlocks, settings: dict[str, Any] | None = None):
        c = cfg["carousel"]
        self.cfg = cfg
        self.hw, self.il = hw, interlocks
        self.n = int(c["slots"])
        self.labels = list(c.get("labels") or [chr(65 + i) for i in range(self.n)])
        self.stations: dict[str, int] = dict(c["stations"])
        self.step_deg = 360.0 / self.n
        self.steps_per_deg = float(c.get("steps_per_deg") or default_steps_per_deg(c))
        self.speed = float(c.get("index_speed_deg_s", 45))
        self.accel = float(c.get("accel_deg_s2", 120))
        self.home_speed = float(c.get("home_speed_deg_s", 15))
        self.home_offset = float(c.get("home_offset_deg", 0.0))
        offs = list(c.get("position_offsets_deg") or [])
        self.offsets = [float(offs[i]) if i < len(offs) else 0.0 for i in range(self.n)]
        self.approach = float(c.get("approach_deg", 2.0))
        o = cfg.get("octopus") or {}
        self.ax = str(o.get("turntable_axis", "X")).upper()
        self.move_timeout = float(o.get("move_timeout_s", 60))
        self.apply_settings(settings or {})
        self.homed = False
        self.index = 0
        self.x = 0.0                 # last commanded logical X (deg)
        self.on_stop = True          # False after a degree jog: not at a station stop
        self._moving = False
        self.lock = threading.Lock()
        interlocks.turntable = self

    # ------------------------------------------------------------ settings
    def apply_settings(self, s: dict[str, Any]) -> None:
        if s.get("tt_steps_per_deg"):
            self.steps_per_deg = float(s["tt_steps_per_deg"])
        if s.get("tt_home_offset_deg") is not None:
            self.home_offset = float(s["tt_home_offset_deg"])
        if s.get("tt_offsets_deg"):
            v = list(s["tt_offsets_deg"])
            self.offsets = [float(v[i]) if i < len(v) else 0.0 for i in range(self.n)]
        if s.get("tt_speed_deg_s"):
            self.speed = float(s["tt_speed_deg_s"])
        if s.get("tt_accel_deg_s2"):
            self.accel = float(s["tt_accel_deg_s2"])

    def settings(self) -> dict[str, Any]:
        return {"steps_per_deg": round(self.steps_per_deg, 4), "default_steps_per_deg": round(default_steps_per_deg(self.cfg["carousel"]), 4),
                "home_offset_deg": self.home_offset, "offsets_deg": list(self.offsets),
                "speed_deg_s": self.speed, "accel_deg_s2": self.accel, "labels": self.labels,
                "stations": dict(self.stations)}

    def configure_octopus(self) -> None:
        """Push units / limits to Marlin after every (re)connect - the app, not EEPROM, is the source of truth."""
        m = self.hw.octopus
        m.command(f"M92 {self.ax}{self.steps_per_deg:.4f}")
        m.command(f"M203 {self.ax}{max(self.speed, self.home_speed) * 1.5:.1f}")
        m.command(f"M201 {self.ax}{self.accel:.0f}")
        m.command("M211 S0")             # no software endstops: the table turns forever
        m.command("G90")

    # ------------------------------------------------------------- state
    @property
    def moving(self) -> bool:
        return self._moving

    @property
    def aligned(self) -> bool:
        return self.homed and self.on_stop and not self._moving

    def slot_at(self, station: str | int) -> int:
        pos = self.stations[station] if isinstance(station, str) else int(station)
        return (pos - self.index) % self.n

    def station_of(self, slot: int) -> int:
        """Position index (0..n-1) where `slot` currently sits."""
        return (slot + self.index) % self.n

    def stop_angle(self, index: int) -> float:
        """Nominal X of table stop `index` within the first turn after homing."""
        return index * self.step_deg + self.home_offset + self.offsets[index % self.n]

    # ------------------------------------------------------------ motion
    def _go(self, target: float, speed: float) -> None:
        m = self.hw.octopus
        f = speed * 60.0
        self._moving = True
        try:
            if target < self.x - 1e-6:                         # reverse: overshoot, then come back CCW
                m.command(f"G1 {self.ax}{target - self.approach:.3f} F{f:.0f}")
            m.command(f"G1 {self.ax}{target:.3f} F{f:.0f}")
            m.wait_moves(timeout=self.move_timeout)
            self.x = target
        except MarlinError:
            self.homed = False
            raise
        finally:
            self._moving = False
        if self.il.estop():
            self.homed = False
            raise InterlockError("e-stop during move - re-home required")
        if abs(self.x) > 3600:                                 # keep Marlin's float coordinate small
            wrap = 360.0 * math.floor(self.x / 360.0)
            m.command(f"G92 {self.ax}{self.x - wrap:.3f}")
            self.x -= wrap

    def home(self) -> None:
        with self.lock:
            self.il.check_rotation(homing=True)
            self.homed = False
            m = self.hw.octopus
            self._moving = True
            try:
                m.command(f"G28 {self.ax}", timeout=self.move_timeout)
                rep = m.position()
            finally:
                self._moving = False
            self.x = float(rep.get(self.ax, 0.0))
            self._go(self.stop_angle(0), self.home_speed)
            self.index = 0
            self.on_stop = True
            self.homed = True
            log.info("turntable homed (stop 0 at X=%.2f)", self.x)

    def move_time(self, k: int = 1) -> float:
        """Seconds a k-index move takes with the configured speed / accel (ETA model)."""
        if k <= 0:
            return 0.0
        return move_time(k * self.step_deg, self.speed, self.accel) + 0.15

    def _target_for(self, new_index: int) -> float:
        base = 360.0 * math.floor((self.x - self.home_offset + 1.0) / 360.0)
        t = base + self.stop_angle(new_index)
        while t <= self.x + 0.5:
            t += 360.0
        while t - 360.0 > self.x + 0.5:
            t -= 360.0
        return t

    def advance(self, k: int = 1) -> None:
        with self.lock:
            self.il.check_rotation()
            k = int(k) % self.n or (self.n if k else 0)
            if k == 0:
                return
            new = (self.index + k) % self.n
            self._go(self._target_for(new), self.speed)
            self.index = new
            self.on_stop = True

    def goto(self, index: int) -> None:
        index = int(index) % self.n
        if self.on_stop:
            k = (index - self.index) % self.n
            if k:
                self.advance(k)
            return
        with self.lock:                     # between stops after a jog: go to the nearest copy of that stop
            self.il.check_rotation()
            sa = self.stop_angle(index)
            t = sa + 360.0 * round((self.x - sa) / 360.0)
            self._go(t, self.home_speed)
            self.index = index
            self.on_stop = True

    def jog_deg(self, deg: float) -> None:
        """Admin jog by degrees (stays homed; the table is 'between stops' until the next index or save)."""
        with self.lock:
            self.il.check_rotation(homing=True)
            target = self.x + float(deg)
            self._go(target, self.home_speed)
            if self.homed:
                nominal = self.x - self.home_offset
                self.index = int(round(nominal / self.step_deg)) % self.n
                self.on_stop = abs(self.x - self._nearest_stop_x()) < 1e-3

    def _nearest_stop_x(self) -> float:
        nominal = self.x - self.home_offset
        k = round(nominal / self.step_deg)
        return k * self.step_deg + self.home_offset + self.offsets[int(k) % self.n]

    def save_offset_here(self) -> dict[str, Any]:
        """Admin: 'this is exactly where stop <index> should be' -> per-stop trim (degrees)."""
        if not self.homed:
            raise InterlockError("home first")
        nominal = self.x - self.home_offset
        k = round(nominal / self.step_deg)
        idx = int(k) % self.n
        self.offsets[idx] = round(nominal - k * self.step_deg, 3)
        self.index = idx
        self.on_stop = True
        return {"index": idx, "offset_deg": self.offsets[idx]}

    def disable(self) -> None:
        try:
            self.hw.octopus.command(f"M18 {self.ax}", timeout=2.0)
        except Exception:
            pass
        self.homed = False


class SpinMixer:
    """Station B: servo swings the sprung arm in (engage) / out (park); the arm's stepper (Octopus Y) turns the
    drive wheel against the puck. Mixing = back-and-forth: `reverse_s` one way, then the other, repeated."""

    def __init__(self, hw: Hardware, cfg: dict[str, Any], interlocks: Interlocks, sim_speed: float = 1.0,
                 settings: dict[str, Any] | None = None):
        self.cfg = cfg
        self.c = dict(cfg.get("spin") or {})
        self.hw, self.il = hw, interlocks
        self.enabled = bool(self.c.get("enabled", True))
        self.speed = sim_speed
        name = self.c.get("servo", "spin_arm")
        self.servo = hw.servos.get(name) if name in hw.servos.servos else None
        spec = self.servo.spec if self.servo else {}
        self.park_deg = float(spec.get("park_deg", 112))
        self.engage_deg = float(spec.get("engage_deg", 90))
        self.rpm = float(self.c.get("wheel_rpm", 170))
        self.reverse_s = float(self.c.get("reverse_s", 1.0))
        self.accel = float(self.c.get("accel_deg_s2", 6000))
        self.settle_s = float(self.c.get("settle_s", 0.3))
        o = cfg.get("octopus") or {}
        self.ax = str(o.get("spin_axis", "Y")).upper()
        self.steps_per_deg = float(o.get("spin_steps_per_deg") or 200 * 16 / 360.0)
        self.apply_settings(settings or {})
        self.arm = "unknown"           # unknown | parked | engaged
        self.spinning = False
        self.busy = False
        self.strokes = 0               # reversals done in the current / last mix
        self.lock = threading.Lock()
        interlocks.mixer = self

    def apply_settings(self, s: dict[str, Any]) -> None:
        for key, attr in (("spin_park_deg", "park_deg"), ("spin_engage_deg", "engage_deg"), ("spin_rpm", "rpm"),
                          ("spin_reverse_s", "reverse_s"), ("spin_accel", "accel")):
            if s.get(key) is not None:
                setattr(self, attr, float(s[key]))

    def settings(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "park_deg": self.park_deg, "engage_deg": self.engage_deg, "wheel_rpm": self.rpm,
                "puck_rpm": round(self.rpm * 52.4 / 90.0), "reverse_s": self.reverse_s, "accel_deg_s2": self.accel,
                "servo": self.servo.name if self.servo else None,
                "controller": self.servo.spec.get("controller") if self.servo else None,
                "channel": self.servo.spec.get("channel") if self.servo else None}

    def configure_octopus(self) -> None:
        m = self.hw.octopus
        m.command(f"M92 {self.ax}{self.steps_per_deg:.4f}")
        m.command(f"M203 {self.ax}{max(self.rpm * 6 * 1.5, 600):.0f}")
        m.command(f"M201 {self.ax}{self.accel:.0f}")
        # G1 without E uses the TRAVEL acceleration; per-axis M201 limits still cap the slow turntable (X)
        m.command(f"M204 P{self.accel:.0f} T{self.accel:.0f}")

    def _sleep(self, s: float) -> None:
        time.sleep(s / self.speed)

    def _servo(self, deg: float) -> None:
        if self.servo is None:
            raise RuntimeError("no spin-arm servo configured")
        self.servo.move(deg)
        if self.hw.world is not None:
            self.hw.world.arm_engaged = abs(deg - self.engage_deg) < abs(deg - self.park_deg)

    def park(self) -> None:
        if not self.enabled or self.servo is None:
            self.arm = "parked"
            return
        self._servo(self.park_deg)
        self._sleep(self.settle_s)
        self.arm = "parked"

    def engage(self) -> None:
        self.il.check_station()
        self._servo(self.engage_deg)
        self.arm = "engaged"
        self._sleep(self.settle_s)

    def servo_test(self, deg: float) -> None:
        """Admin live slider. Moving toward 'engage' with the table between stops is refused."""
        if self.servo is None:
            raise RuntimeError("no spin-arm servo configured")
        if self.il.turntable and self.il.turntable.moving:
            raise InterlockError("turntable moving")
        self._servo(float(deg))
        self.arm = "parked" if abs(deg - self.park_deg) < 0.5 else "manual"

    def plan(self, seconds: float, rpm: float | None = None, reverse_s: float | None = None) -> tuple[int, float, float]:
        """(number of strokes, degrees per stroke, feed deg/min). Strokes are even so the wheel ends where it began."""
        rpm = float(rpm or self.rpm)
        rs = float(reverse_s or self.reverse_s)
        v = rpm * 6.0                                   # deg/s
        stroke = max(30.0, v * rs)
        n = max(2, int(round(seconds / max(0.2, rs))))
        n += n % 2
        return n, stroke, v * 60.0

    def mix(self, seconds: float, abort: Callable[[], bool] = lambda: False, rpm: float | None = None,
            reverse_s: float | None = None) -> str:
        """Engage, agitate back and forth for ~`seconds`, park. Returns '' or an error message."""
        if not self.enabled:
            return "spin-mix disabled"
        m = self.hw.octopus
        with self.lock:
            self.il.check_station()
            self.busy = True
            n, stroke, feed = self.plan(seconds, rpm, reverse_s)
            self.strokes = 0
            ok = True
            try:
                self.engage()
                m.command("G91")
                self.spinning = True
                per = move_time(stroke, feed / 60.0, self.accel)
                for i in range(n):
                    if abort() or self.il.estop():
                        ok = False
                        break
                    sign = 1 if i % 2 == 0 else -1
                    m.command(f"G1 {self.ax}{sign * stroke:.1f} F{feed:.0f}")
                    self.strokes += 1
                    # pace the queue (<= 2 strokes ahead) so an abort reacts within ~one stroke
                    if i >= 1:
                        self._sleep(per * 0.9)
                if not ok:
                    m.emergency("M410")
                m.wait_moves(timeout=max(10.0, per * 4))
                if self.hw.world is not None:
                    w = self.hw.world
                    with w.lock:
                        s = w.slot_at("mix")
                        w.mixed_s[s] += n * per
            except MarlinError as exc:
                ok = False
                log.error("spin-mix: %s", exc)
                return f"Octopus: {exc}"
            finally:
                self.spinning = False
                try:
                    m.command("G90")
                except Exception:
                    pass
                try:
                    self.park()
                except Exception as exc:          # pragma: no cover
                    log.error("spin arm park failed: %s", exc)
                self.busy = False
            return "" if ok else "mix stopped"

    def stop(self) -> None:
        if self.spinning:
            self.hw.octopus.emergency("M410")
