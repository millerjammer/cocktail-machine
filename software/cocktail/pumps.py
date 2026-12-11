"""Pump controller: timed, concurrent, watchdog-protected dispensing."""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Callable

from .hw.base import PumpBank

log = logging.getLogger("cocktail.pumps")


class PourAborted(Exception):
    pass


@dataclass
class PumpJob:
    pump_id: int
    ingredient: str
    ml: float
    ml_per_sec: float                       # flow at fast (on/off pumps: the only flow)
    stage: str | None = None                # maintenance: force "fast" / "slow" for the whole run (no two-stage)

    @property
    def seconds(self) -> float:
        return self.ml / self.ml_per_sec


@dataclass
class PumpSpeed:
    """Speed profile of a PWM pump (Octopus fan output). Duties are M106 S values 0-255."""
    pwm: bool = False
    fast_duty: int = 255
    slow_duty: int = 140
    min_start_duty: int = 110
    fast_ml_s: float = 1.5
    slow_ml_s: float = 0.75
    slow_finish_ml: float = 2.0

    def duty(self, stage: str) -> int:
        if not self.pwm:
            return 255
        d = self.slow_duty if stage == "slow" else self.fast_duty
        return int(max(1, min(255, max(d, self.min_start_duty if stage == "slow" else d))))

    def flow(self, stage: str) -> float:
        if self.pwm and stage == "slow" and self.slow_ml_s > 0:
            return self.slow_ml_s
        return self.fast_ml_s


def split_stages(job: PumpJob, sp: PumpSpeed) -> list[tuple[str, float]]:
    """[(stage, ml)]: PWM pumps pour the bulk fast and the last slow_finish_ml slow; small doses go all-slow."""
    if not sp.pwm:
        return [("fast", job.ml)]
    if job.stage in ("fast", "slow"):
        return [(job.stage, job.ml)]
    slow = min(job.ml, max(0.0, sp.slow_finish_ml))
    fast = job.ml - slow
    out = []
    if fast > 1e-6:
        out.append(("fast", fast))
    if slow > 1e-6:
        out.append(("slow", slow))
    return out


class PumpController:
    """Runs PumpJobs in parallel (max `concurrency` pumps at once), longest first.

    Timing comes from calibration (ml/s per pump). Linux scheduling jitter of a few ms is ~0.01 ml at 1.5 ml/s.
    v25: when the pour station has a load cell, ``run_weighed`` pours one pump at a time to a target weight instead.
    """

    def __init__(self, bank: PumpBank, concurrency: int = 4, max_pump_seconds: float = 150.0,
                 sim_speed: float = 1.0, estop: Callable[[], bool] | None = None,
                 interlock: Callable[[], str | None] | None = None):
        self.bank = bank
        self.concurrency = max(1, int(concurrency))
        self.max_pump_seconds = float(max_pump_seconds)
        self.sim_speed = max(0.001, float(sim_speed))
        self.estop = estop or (lambda: False)
        # returns a reason string when pumps must not run (e.g. turntable moving)
        self.interlock = interlock or (lambda: None)
        self.abort_event = threading.Event()
        self._busy = threading.Lock()
        self._wd_stop = threading.Event()
        self._wd = threading.Thread(target=self._watchdog, name="pump-watchdog", daemon=True)
        self._wd.start()

    # ---------------------------------------------------------------- safety
    def _watchdog(self) -> None:
        while not self._wd_stop.wait(0.05):
            if self.estop():
                if any(self.bank.is_on(p) for p in self.bank.pump_gpios):
                    log.error("E-STOP active: all pumps off")
                self.abort_event.set()
                self.bank.all_off()
                continue
            if self.bank.any_on():
                why = self.interlock()
                if why:
                    log.error("INTERLOCK (%s): all pumps off", why)
                    self.abort_event.set()
                    self.bank.all_off()
                    continue
            for pid, secs in self.bank.running().items():
                # wall-clock limit is scaled in simulation so fast tests still exercise it
                if secs * self.sim_speed > self.max_pump_seconds:
                    log.error("WATCHDOG: pump %s on for %.1fs > limit, forcing off", pid, secs)
                    self.bank.off(pid)

    def stop_all(self) -> None:
        self.abort_event.set()
        self.bank.all_off()

    def close(self) -> None:
        self._wd_stop.set()
        self.bank.all_off()

    @property
    def busy(self) -> bool:
        return self._busy.locked()

    # ------------------------------------------------------------------ pour
    # ------------------------------------------------------------- speeds
    def speed_of(self, job: PumpJob) -> PumpSpeed:
        sp = dict(self.bank.speed.get(job.pump_id) or {})
        pwm = bool(sp.get("pwm"))
        fast = float(job.ml_per_sec)
        slow = float(sp.get("slow_ml_per_sec") or 0.0) or fast * 0.5
        return PumpSpeed(pwm=pwm, fast_duty=int(sp.get("fast_duty", 255)), slow_duty=int(sp.get("slow_duty", 140)),
                         min_start_duty=int(sp.get("min_start_duty", 0)), fast_ml_s=fast, slow_ml_s=slow,
                         slow_finish_ml=float(sp.get("slow_finish_ml", 2.0)))

    def _drive(self, pump_id: int, stage: str | None, sp: PumpSpeed) -> None:
        """stage None = off."""
        if stage is None:
            self.bank.set_level(pump_id, 0)
        elif sp.pwm:
            self.bank.set_level(pump_id, sp.duty(stage))
        else:
            self.bank.on(pump_id)

    # ------------------------------------------------------------------ pour
    def run(self, jobs: list[PumpJob], progress: Callable[[float, dict[int, float]], None] | None = None) -> dict[int, float]:
        """Blocking, TIMED pour. Returns ml dispensed per pump (estimated from on-time).
        PWM pumps: bulk at fast duty, last slow_finish_ml at slow duty (per-speed ml/s).
        Raises PourAborted if stopped / e-stopped part way."""
        if not jobs:
            return {}
        if self.estop():
            raise PourAborted("E-stop is pressed")
        why = self.interlock()
        if why:
            raise PourAborted(f"interlock: {why}")
        if not self._busy.acquire(blocking=False):
            raise RuntimeError("pumps busy")
        self.abort_event.clear()
        sem = threading.Semaphore(self.concurrency)
        dispensed: dict[int, float] = {j.pump_id: 0.0 for j in jobs}
        lock = threading.Lock()
        total_ml = sum(j.ml for j in jobs) or 1.0
        errors: list[BaseException] = []

        def worker(job: PumpJob) -> None:
            with sem:
                if self.abort_event.is_set():
                    return
                sp = self.speed_of(job)
                stages = split_stages(job, sp)
                done = 0.0
                try:
                    for stage, ml in stages:
                        if self.abort_event.is_set():
                            break
                        rate = sp.flow(stage)
                        duration = min(ml / rate, self.max_pump_seconds) / self.sim_speed
                        self._drive(job.pump_id, stage, sp)
                        t0 = time.monotonic()
                        while True:
                            elapsed = time.monotonic() - t0
                            if elapsed >= duration or self.abort_event.is_set():
                                break
                            with lock:
                                dispensed[job.pump_id] = min(job.ml, done + elapsed * self.sim_speed * rate)
                            self.abort_event.wait(min(0.02, max(0.0, duration - elapsed)))
                        elapsed = time.monotonic() - t0
                        done = min(job.ml, done + elapsed * self.sim_speed * rate)
                        with lock:
                            dispensed[job.pump_id] = done
                except BaseException as exc:  # pragma: no cover
                    errors.append(exc)
                finally:
                    self._drive(job.pump_id, None, sp)

        try:
            def est(j: PumpJob) -> float:
                sp = self.speed_of(j)
                return sum(ml / sp.flow(st) for st, ml in split_stages(j, sp))
            threads = [threading.Thread(target=worker, args=(j,), daemon=True, name=f"pump-{j.pump_id}")
                       for j in sorted(jobs, key=lambda j: -est(j))]
            for t in threads:
                t.start()
            while any(t.is_alive() for t in threads):
                for t in threads:
                    t.join(timeout=0.1)
                if progress:
                    with lock:
                        snap = dict(dispensed)
                    progress(min(1.0, sum(snap.values()) / total_ml), snap)
        finally:
            self.bank.all_off()
            self._busy.release()
        if errors:
            raise errors[0]
        if self.abort_event.is_set():
            raise PourAborted("E-stop" if self.estop() else (self.interlock() or "stopped"))
        return dispensed

    def run_weighed(self, jobs: list[PumpJob], grams: Callable[[], float | None],
                    progress: Callable[[float, dict[int, float]], None] | None = None,
                    density: Callable[[str], float] = lambda ing: 1.0, lead_s: float = 0.12,
                    timeout_factor: float = 2.0, no_flow_s: float = 4.0) -> dict[int, float]:
        """Blocking, one pump at a time: each pump runs until the scale has gained its target grams (ml x density),
        stopping ``lead_s`` x flow early for what is still in the tube. Falls back to the timed volume for a pump whose
        reading stops changing (scale fault) and raises PourAborted('no flow ...') when the weight doesn't move at all
        (empty bottle / air lock). Returns ml dispensed per pump (measured)."""
        if not jobs:
            return {}
        if self.estop():
            raise PourAborted("E-stop is pressed")
        why = self.interlock()
        if why:
            raise PourAborted(f"interlock: {why}")
        if not self._busy.acquire(blocking=False):
            raise RuntimeError("pumps busy")
        self.abort_event.clear()
        total_g = sum(j.ml * density(j.ingredient) for j in jobs) or 1.0
        dispensed: dict[int, float] = {j.pump_id: 0.0 for j in jobs}
        done_g = 0.0
        try:
            for job in jobs:
                rho = density(job.ingredient)
                target = job.ml * rho
                base = grams()
                if base is None:
                    raise PourAborted("scale not responding")
                sp = self.speed_of(job)
                slow_g = sp.slow_finish_ml * rho if sp.pwm else 0.0
                if job.stage in ("fast", "slow"):
                    slow_g = 0.0 if job.stage == "fast" else target + 1.0
                stage = "fast" if (not sp.pwm or target > slow_g) else "slow"
                lead = sp.flow(stage) * rho * lead_s
                est_s = sum(ml / sp.flow(st) for st, ml in split_stages(job, sp))
                limit = min(est_s * timeout_factor + 2.0, self.max_pump_seconds) / self.sim_speed
                t0 = time.monotonic()
                got = 0.0
                last_change, last_g = t0, 0.0
                self._drive(job.pump_id, stage, sp)
                try:
                    while True:
                        if self.abort_event.is_set():
                            break
                        g = grams()
                        now = time.monotonic()
                        if g is not None:
                            got = g - base
                            if got > last_g + 0.5:
                                last_change, last_g = now, got
                        if stage == "fast" and got >= target - slow_g:
                            stage = "slow"                       # bulk done: finish slowly for accuracy
                            lead = sp.flow(stage) * rho * lead_s
                            self._drive(job.pump_id, stage, sp)
                        if got >= target - lead:
                            break
                        if (now - last_change) * self.sim_speed > no_flow_s:
                            self.bank.off(job.pump_id)
                            dispensed[job.pump_id] = max(0.0, got) / rho
                            raise PourAborted(f"no flow from pump {job.pump_id} ({job.ingredient}) - bottle empty?")
                        if now - t0 > limit:
                            log.warning("pump %s hit its time limit at %.1f of %.1f g", job.pump_id, got, target)
                            break
                        if progress:
                            progress(min(1.0, (done_g + max(0.0, got)) / total_g), dict(dispensed))
                        self.abort_event.wait(max(0.002, 0.02 / max(1.0, self.sim_speed)))  # ~12 ms HX711 @80 SPS
                finally:
                    self.bank.off(job.pump_id)
                time.sleep(0.15 / self.sim_speed)               # let the drip land before the next baseline
                g = grams()
                if g is not None:
                    got = g - base
                dispensed[job.pump_id] = max(0.0, got) / rho
                done_g += max(0.0, got)
                if self.abort_event.is_set():
                    break
        finally:
            self.bank.all_off()
            self._busy.release()
        if self.abort_event.is_set():
            raise PourAborted("E-stop" if self.estop() else (self.interlock() or "stopped"))
        if progress:
            progress(1.0, dict(dispensed))
        return dispensed

    def run_single(self, pump_id: int, seconds: float, ml_per_sec: float = 1.0, stage: str | None = None) -> float:
        """Run one pump for a fixed time (prime / calibrate / clean). PWM pumps: at `stage` ("fast" default | "slow"),
        constant for the whole run."""
        job = PumpJob(pump_id, "maintenance", ml=seconds * ml_per_sec, ml_per_sec=ml_per_sec, stage=stage or "fast")
        return self.run([job]).get(pump_id, 0.0)
