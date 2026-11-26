"""Carousel stations: turntable (indexing), ice dispenser, stirrer, and the interlocks
that tie them together.  All motion is blocking and must be called from worker threads."""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

from .hw import Hardware

log = logging.getLogger("cocktail.carousel")


class InterlockError(RuntimeError):
    pass


class Interlocks:
    """Single place that decides what may move.  Checked before every motion AND
    continuously by the pump watchdog (pumps drop if the table starts moving)."""

    def __init__(self, hw: Hardware):
        self.hw = hw
        self.turntable: Turntable | None = None
        self.stirrer: Stirrer | None = None

    def estop(self) -> bool:
        return self.hw.inputs.estop_pressed()

    def rotation_blockers(self, homing: bool = False) -> list[str]:
        b = []
        if self.estop():
            b.append("e-stop pressed")
        if not homing and self.turntable and not self.turntable.homed:
            b.append("turntable not homed")
        clear = self.stirrer.clear_of_table if self.stirrer else not self.hw.stir_motor.value
        if self.stirrer and not clear:
            b.append("stir spoon not up")
        if self.hw.pumps.any_on():
            b.append("pump running")
        if self.hw.ice_motor.state != "stop":
            b.append("ice auger running")
        if self.hw.stir_motor.value and not clear:
            b.append("stir motor spinning")     # (spinning in the rinse cup above the glasses is fine)
        return b

    def check_rotation(self, homing: bool = False) -> None:
        b = self.rotation_blockers(homing)
        if b:
            raise InterlockError("rotation blocked: " + ", ".join(b))

    def station_blocker(self) -> str | None:
        """Why dispensing / lowering must not happen right now (None = OK)."""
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


class Turntable:
    def __init__(self, hw: Hardware, cfg: dict[str, Any], interlocks: Interlocks):
        c = cfg["carousel"]
        self.hw, self.il = hw, interlocks
        self.n = int(c["slots"])
        spr = float(c["motor_steps_per_rev"]) * float(c["microsteps"]) * float(c["gear_ratio"])
        if abs(spr / self.n - round(spr / self.n)) > 1e-9:
            raise ValueError("steps per revolution must divide evenly by the slot count")
        self.steps_per_rev = int(round(spr))
        self.steps_per_index = int(round(spr / self.n))
        self.speed = float(c["index_speed_sps"])
        self.accel = float(c["accel_sps2"])
        self.home_speed = float(c["home_speed_sps"])
        self.home_offset = int(c.get("home_offset_steps", 0))
        self.stations: dict[str, int] = dict(c["stations"])
        self.homed = False
        self.index = 0
        self.lock = threading.Lock()
        interlocks.turntable = self

    @property
    def moving(self) -> bool:
        return self.hw.turntable.moving

    @property
    def aligned(self) -> bool:
        return self.homed and not self.moving and self.hw.turntable.position % self.steps_per_index == 0

    def slot_at(self, station: str) -> int:
        return (self.stations[station] - self.index) % self.n

    def station_of(self, slot: int) -> int:
        """Position index (0..n-1) where `slot` currently sits."""
        return (slot + self.index) % self.n

    def home(self) -> None:
        with self.lock:
            self.il.check_rotation(homing=True)
            self.homed = False
            self.hw.stepper_enable.on()
            ax, stop = self.hw.turntable, self.il.estop
            chunk = max(8, self.steps_per_index // 80)
            if self.hw.tt_home.read():  # already on the magnet: back off first
                for _ in range(self.steps_per_index // chunk + 2):
                    ax.move_steps(-chunk, self.home_speed, self.home_speed * 4, stop)
                    if not self.hw.tt_home.read():
                        break
            moved = 0
            while not self.hw.tt_home.read():
                if stop():
                    raise InterlockError("e-stop during homing")
                if moved > self.steps_per_rev * 1.1:
                    raise RuntimeError("turntable home sensor not found (check magnet/hall sensor)")
                moved += ax.move_steps(chunk, self.home_speed, self.home_speed * 4, stop)
            if self.home_offset:
                ax.move_steps(self.home_offset, self.home_speed, self.home_speed * 4, stop)
            ax.position = 0
            self.index = 0
            if self.hw.world:
                self.hw.world.index = 0
            self.homed = True
            log.info("turntable homed")

    def move_time(self, k: int = 1) -> float:
        """Seconds a k-index move takes with the configured speed / accel ramp (ETA model)."""
        if k <= 0:
            return 0.0
        from .hw.base import trapezoid
        return sum(n / f for f, n in trapezoid(k * self.steps_per_index, self.speed, self.accel)) + 0.1

    def advance(self, k: int = 1) -> None:
        with self.lock:
            self.il.check_rotation()
            steps = k * self.steps_per_index
            moved = self.hw.turntable.move_steps(steps, self.speed, self.accel, self.il.estop)
            if moved != steps:
                self.homed = False
                raise InterlockError("rotation interrupted - re-home required")
            self.index = (self.index + k) % self.n
            if self.hw.world:
                self.hw.world.index = self.index

    def jog(self, steps: int) -> None:
        """Admin jog. Anything that is not a whole number of indexes un-homes the table."""
        with self.lock:
            self.il.check_rotation(homing=True)
            self.hw.stepper_enable.on()
            moved = self.hw.turntable.move_steps(steps, self.home_speed, self.home_speed * 4, self.il.estop)
            if self.homed and moved % self.steps_per_index == 0:
                self.index = (self.index + moved // self.steps_per_index) % self.n
                if self.hw.world:
                    self.hw.world.index = self.index
            else:
                self.homed = False


class IceStation:
    def __init__(self, hw: Hardware, cfg: dict[str, Any], interlocks: Interlocks, sim_speed: float = 1.0):
        self.hw, self.il, self.c = hw, interlocks, cfg["ice"]
        self.enabled = bool(self.c.get("enabled", True))
        self.speed = sim_speed
        self.running = False
        self.fault: str | None = None
        self.jams = 0
        self.lock = threading.Lock()

    def _sleep(self, s: float) -> None:
        time.sleep(s / self.speed)

    def level_g(self) -> float | None:
        sc = self.hw.ice_scale
        if sc is None:
            return None
        g = sc.grams()
        return None if g is None else max(0.0, g)

    def _run(self, direction: str, seconds: float) -> None:
        m = self.hw.ice_motor
        try:
            m.forward() if direction == "fwd" else m.reverse()
            self._sleep(seconds)
        finally:
            m.stop()

    def dispense(self, target_g: float, abort: Callable[[], bool] = lambda: False) -> tuple[float, str]:
        """Meter `target_g` of ice into the glass under station B.
        Returns (grams delivered, message).  Message is '' on success."""
        if not self.enabled:
            return 0.0, "ice station disabled"
        c = self.c
        with self.lock:
            self.il.check_station()
            self.running = True
            try:
                if self.hw.ice_scale is None:  # time-based fallback
                    self._run("fwd", min(float(c["max_s"]), target_g / float(c["rate_g_s"])))
                    return target_g, ""
                settle, pulse_s = float(c["settle_s"]), float(c["pulse_s"])
                start = prev = self.level_g() or 0.0
                got, run_t, no_prog, retries = 0.0, 0.0, 0, 0
                goal = max(0.0, target_g - float(c.get("overshoot_g", 0)))
                while got < goal:
                    if abort() or self.il.estop():
                        return got, "ice stopped"
                    if self.il.station_blocker():
                        return got, "ice stopped: " + str(self.il.station_blocker())
                    if run_t >= float(c["max_s"]):
                        return got, "ice timeout"
                    if prev < 30:
                        self.fault = "out of ice"
                        return got, "out of ice"
                    p = min(pulse_s, (goal - got) / float(c["rate_g_s"]) * 1.25 + 0.1)
                    self._run("fwd", p)
                    run_t += p
                    self._sleep(settle)
                    now = self.level_g() or prev
                    delta, prev = prev - now, now
                    got = start - now
                    no_prog = no_prog + 1 if delta < float(c["jam_min_g"]) else 0
                    if no_prog >= int(c["jam_pulses"]):
                        if retries >= int(c["retries"]):
                            self.fault = "ice jam"
                            log.error("ice auger jammed - giving up after %d retries", retries)
                            return got, "ice jam"
                        retries += 1
                        self.jams += 1
                        log.warning("ice jam detected - reversing (retry %d)", retries)
                        self._run("rev", float(c["reverse_s"]))
                        self._sleep(settle)
                        prev = self.level_g() or prev
                        start = prev + got  # reversing may pull a cube back up: re-baseline
                        no_prog = 0
                self.fault = None
                return got, ""
            finally:
                self.hw.ice_motor.stop()
                self.running = False


class Stirrer:
    def __init__(self, hw: Hardware, cfg: dict[str, Any], interlocks: Interlocks, sim_speed: float = 1.0):
        self.hw, self.il, self.c = hw, interlocks, cfg["stir"]
        self.enabled = bool(self.c.get("enabled", True))
        self.speed = sim_speed
        self.spm = float(self.c["steps_per_mm"])
        self.z_homed = False
        self.busy = False
        self.lock = threading.Lock()
        self._rinse_thread: threading.Thread | None = None
        interlocks.stirrer = self

    @property
    def z_mm(self) -> float:
        return self.hw.stir_z.position / self.spm

    @property
    def clear_of_table(self) -> bool:
        """Spoon tip is above every glass (parked, or dipping in the rinse cup): the table may turn."""
        if not self.enabled:
            return True
        return self.z_homed and self.hw.stir_z.position <= int((float(self.c["rinse_depth_mm"]) + 1) * self.spm)

    @property
    def is_up(self) -> bool:
        if not self.enabled:
            return True
        return self.z_homed and not self.hw.stir_z.moving and self.hw.stir_z.position <= int(0.5 * self.spm)

    def _sleep(self, s: float, abort: Callable[[], bool] = lambda: False) -> bool:
        end = time.monotonic() + s / self.speed
        while time.monotonic() < end:
            if abort() or self.il.estop():
                return False
            time.sleep(0.01)
        return True

    def home(self) -> None:
        if not self.enabled:
            return
        with self.lock:
            if self.il.estop():
                raise InterlockError("e-stop pressed")
            self.hw.stepper_enable.on()
            self.hw.stir_motor.off()
            ax = self.hw.stir_z
            hs = float(self.c["home_speed_mm_s"]) * self.spm
            chunk = int(2 * self.spm)
            limit = (float(self.c["stroke_mm"]) + 30) * self.spm
            moved = 0
            while not self.hw.z_home.read():
                if self.il.estop():
                    raise InterlockError("e-stop during Z homing")
                if moved > limit:
                    raise RuntimeError("stir Z home switch not found")
                moved += abs(ax.move_steps(-chunk, hs, hs * 4, self.il.estop))
            ax.position = 0
            self.z_homed = True
            if self.hw.world:
                self.hw.world.z_down = False
            self.hw.servo.move(float(self.c["servo_cup_in_deg"]))
            log.info("stir Z homed")

    def _move_to(self, mm: float) -> None:
        target = int(round(mm * self.spm))
        steps = target - self.hw.stir_z.position
        if steps > 0 and mm > float(self.c["rinse_depth_mm"]) + 1:
            self.il.check_station()  # never lower while the table moves / is misaligned
        sp = float(self.c["speed_mm_s"]) * self.spm
        moved = self.hw.stir_z.move_steps(steps, sp, sp * 3, self.il.estop)
        if self.hw.world:
            self.hw.world.z_down = self.hw.stir_z.position > 0
        if moved != steps:
            self.z_homed = False
            raise InterlockError("stir Z move interrupted - re-home required")

    def wait_rinse(self, timeout: float = 60.0) -> None:
        t = self._rinse_thread
        if t is not None and t.is_alive():
            t.join(timeout)

    def _rinse_bg(self) -> None:
        with self.lock:
            self.busy = True
            try:
                self.rinse()
            except InterlockError as exc:
                log.warning("rinse interrupted: %s", exc)
            finally:
                self.hw.stir_motor.off()
                self.hw.rinse_pump.off()
                self.busy = False

    def stir(self, seconds: float, abort: Callable[[], bool] = lambda: False) -> str:
        """Lower, spin `seconds`, raise, rinse. Returns '' or an error message.
        v2.2: with `rinse_async` the rinse runs in the background once the spoon is up - the drink (and the
        table) move on immediately; the next stir simply waits for the rinse to finish."""
        if not self.enabled:
            return "stir station disabled"
        self.wait_rinse()
        with self.lock:
            if not self.z_homed:
                return "stir Z not homed"
            self.il.check_station()
            self.busy = True
            c = self.c
            try:
                self.hw.servo.move(float(c["servo_cup_out_deg"]))
                self._move_to(float(c["stir_depth_mm"]))
                self.hw.stir_motor.on()
                ok = self._sleep(seconds, abort)
                self.hw.stir_motor.off()
                self._move_to(0)
                self.hw.servo.move(float(c["servo_cup_in_deg"]))
                if not ok:
                    return "stir stopped"
                if c.get("rinse_async", True):
                    self._rinse_thread = threading.Thread(target=self._rinse_bg, name="stir-rinse", daemon=True)
                    self._rinse_thread.start()
                else:
                    self.rinse()
                return ""
            finally:
                self.hw.stir_motor.off()
                self.busy = False

    def rinse(self) -> None:
        """Spoon is up and the cup is under it: refill cup, dip + spin, lift, spin dry."""
        c = self.c
        self.hw.rinse_pump.on()
        self._sleep(float(c["rinse_fill_s"]))
        self.hw.rinse_pump.off()
        self._move_to(float(c["rinse_depth_mm"]))
        self.hw.stir_motor.on()
        self._sleep(float(c["spin_rinse_s"]))
        self.hw.stir_motor.off()
        self._move_to(0)
        self.hw.stir_motor.on()
        self._sleep(float(c["spin_dry_s"]))
        self.hw.stir_motor.off()

    def stop(self) -> None:
        self.hw.stir_motor.off()
        self.hw.rinse_pump.off()
