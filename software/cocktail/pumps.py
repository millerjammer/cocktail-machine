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
    ml_per_sec: float

    @property
    def seconds(self) -> float:
        return self.ml / self.ml_per_sec


class PumpController:
    """Runs PumpJobs in parallel (max `concurrency` pumps at once), longest first.

    Timing comes from calibration (ml/s per pump).  Linux scheduling jitter of a
    few ms is ~0.01 ml at 1.5 ml/s, i.e. irrelevant for cocktails, which is why
    the Pi drives the MOSFETs directly instead of via a microcontroller.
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
    def run(self, jobs: list[PumpJob], progress: Callable[[float, dict[int, float]], None] | None = None) -> dict[int, float]:
        """Blocking. Returns ml dispensed per pump (estimated from on-time).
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
        flow = getattr(self.bank, "flow_ml_s", None)

        def worker(job: PumpJob) -> None:
            with sem:
                if self.abort_event.is_set():
                    return
                duration = min(job.seconds, self.max_pump_seconds) / self.sim_speed
                if flow is not None:
                    flow[job.pump_id] = job.ml_per_sec
                t0 = time.monotonic()
                try:
                    self.bank.on(job.pump_id)
                    while True:
                        elapsed = time.monotonic() - t0
                        if elapsed >= duration or self.abort_event.is_set():
                            break
                        with lock:
                            dispensed[job.pump_id] = min(job.ml, elapsed * self.sim_speed * job.ml_per_sec)
                        self.abort_event.wait(min(0.02, duration - elapsed))
                except BaseException as exc:  # pragma: no cover
                    errors.append(exc)
                finally:
                    self.bank.off(job.pump_id)
                    elapsed = time.monotonic() - t0
                    with lock:
                        dispensed[job.pump_id] = min(job.ml, elapsed * self.sim_speed * job.ml_per_sec)

        try:
            threads = [threading.Thread(target=worker, args=(j,), daemon=True, name=f"pump-{j.pump_id}")
                       for j in sorted(jobs, key=lambda j: -j.seconds)]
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

    def run_single(self, pump_id: int, seconds: float, ml_per_sec: float = 1.0) -> float:
        """Run one pump for a fixed time (prime / calibrate / clean)."""
        job = PumpJob(pump_id, "maintenance", ml=seconds * ml_per_sec, ml_per_sec=ml_per_sec)
        return self.run([job]).get(pump_id, 0.0)
