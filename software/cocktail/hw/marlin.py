"""Pi <-> BTT Octopus V1.1 (Marlin) G-code link over USB serial, plus a simulated Marlin for the sim and tests.

MarlinSerial is deliberately simple and strict ("ping-pong"): one command in flight, each sent as
``N<line> <cmd>*<checksum>`` and acknowledged with ``ok``. ``Resend: <n>`` re-sends from a small history,
``echo:busy: processing`` (HOST_KEEPALIVE_FEATURE) extends the timeout, ``Error:`` lines are collected and
``!!`` / ``Error:Printer halted`` mark the board as killed. Emergency commands (M112, M410, M108) bypass the queue
and line numbering - Marlin's EMERGENCY_PARSER acts on them the moment the bytes arrive, even mid-move.

Units on this machine (see firmware/README.md): X = turntable degrees, Y = spin-wheel degrees, F in units/min.
"""
from __future__ import annotations

import collections
import glob
import logging
import math
import queue
import re
import threading
import time
from typing import Any, Callable, Protocol

log = logging.getLogger("cocktail.marlin")


class MarlinError(RuntimeError):
    pass


class MarlinTimeout(MarlinError):
    pass


class MarlinKilled(MarlinError):
    pass


class Transport(Protocol):
    def write(self, data: bytes) -> int: ...
    def readline(self) -> bytes: ...     # returns b"" on timeout
    def close(self) -> None: ...


def checksum(line: str) -> int:
    cs = 0
    for ch in line.encode():
        cs ^= ch
    return cs & 0xFF


def find_port(pref: str = "auto") -> str:
    if pref and pref != "auto":
        return pref
    for pat in ("/dev/serial/by-id/*Marlin*", "/dev/serial/by-id/*Octopus*", "/dev/serial/by-id/*STM32*",
                "/dev/serial/by-id/*BIGTREE*"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    for dev in ("/dev/ttyACM0", "/dev/ttyACM1", "/dev/ttyUSB0"):
        if glob.glob(dev):
            return dev
    raise MarlinError("Octopus not found on USB (no /dev/serial/by-id/*Marlin* or /dev/ttyACM*)")


POS_RE = re.compile(r"([XYZE]):(-?\d+(?:\.\d+)?)")


class MarlinSerial:
    """Thread-safe G-code client. ``opener`` returns a Transport (pyserial on the Pi, FakeMarlin in the sim)."""

    def __init__(self, opener: Callable[[], Transport], *, command_timeout: float = 5.0,
                 connect_timeout: float = 8.0, line_numbers: bool = True, history: int = 64):
        self.opener = opener
        self.command_timeout = command_timeout
        self.connect_timeout = connect_timeout
        self.line_numbers = line_numbers
        self.t: Transport | None = None
        self.connected = False
        self.killed = False
        self.firmware = ""
        self.last_error = ""
        self.log: collections.deque[str] = collections.deque(maxlen=200)    # console (both directions)
        self._lines: queue.Queue[str] = queue.Queue()
        self._reader: threading.Thread | None = None
        self._stop = threading.Event()
        self._cmd_lock = threading.RLock()
        self._wlock = threading.Lock()
        self._n = 0
        self._sent: dict[int, str] = {}
        self._hist = history
        self._saw_start = threading.Event()

    # ------------------------------------------------------------------ link
    def connect(self) -> None:
        self.close()
        self._stop.clear()
        self.killed = False
        self._saw_start.clear()
        try:
            self.t = self.opener()
        except Exception as exc:
            self.last_error = f"open failed: {exc}"
            raise MarlinError(self.last_error) from exc
        self._lines = queue.Queue()
        self._reader = threading.Thread(target=self._read_loop, name="marlin-rx", daemon=True)
        self._reader.start()
        # A board that just reset prints "start"; an STM32 over USB CDC usually does NOT reset on open, so a short
        # wait is enough, then we sync line numbers ourselves.
        self._saw_start.wait(min(2.0, self.connect_timeout))
        deadline = time.monotonic() + self.connect_timeout
        while True:
            try:
                self._n = 0
                self._sent.clear()
                self._raw_write("M110 N0")              # reset Marlin's line counter (sent unnumbered)
                self._wait_ok(timeout=2.0)
                break
            except MarlinTimeout:
                if time.monotonic() > deadline:
                    self.close()
                    self.last_error = "no reply from Marlin (wrong port? board still booting?)"
                    raise MarlinTimeout(self.last_error)
        self.connected = True
        try:
            rep = self.command("M115", timeout=3.0)
            fw = next((r for r in rep if "FIRMWARE_NAME" in r), "")
            self.firmware = fw.split("FIRMWARE_NAME:")[-1].split(" SOURCE_CODE_URL")[0].strip() if fw else "Marlin"
        except MarlinError:
            self.firmware = "Marlin"
        self.last_error = ""
        log.info("Octopus connected: %s", self.firmware)

    def close(self) -> None:
        self.connected = False
        self._stop.set()
        if self.t is not None:
            try:
                self.t.close()
            except Exception:
                pass
        if self._reader is not None and self._reader.is_alive() and self._reader is not threading.current_thread():
            self._reader.join(timeout=1.0)
        self.t = None

    def _read_loop(self) -> None:
        t = self.t
        while not self._stop.is_set() and t is not None:
            try:
                raw = t.readline()
            except Exception as exc:          # USB unplugged / board reset
                self.connected = False
                self.last_error = f"serial read failed: {exc}"
                self._lines.put("\x00disconnected")
                return
            if not raw:
                continue
            line = raw.decode(errors="replace").strip()
            if not line:
                continue
            self.log.append("< " + line)
            if line == "start" or line.startswith("start"):
                self._saw_start.set()
            if line.startswith("!!") or "Printer halted" in line or "kill()" in line:
                self.killed = True
                self.connected = False
                self.last_error = line
            self._lines.put(line)

    def _raw_write(self, text: str) -> None:
        if self.t is None:
            raise MarlinError("not connected")
        with self._wlock:
            self.t.write((text + "\n").encode())
        self.log.append("> " + text)

    def _frame(self, cmd: str) -> str:
        if not self.line_numbers:
            return cmd
        self._n += 1
        body = f"N{self._n} {cmd}"
        line = f"{body}*{checksum(body)}"
        self._sent[self._n] = line
        if len(self._sent) > self._hist:
            self._sent.pop(min(self._sent))
        return line

    def _wait_ok(self, timeout: float) -> list[str]:
        reply: list[str] = []
        skip_ok = 0
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise MarlinTimeout(f"timeout waiting for ok (got {reply[-3:]})")
            try:
                line = self._lines.get(timeout=min(left, 0.25))
            except queue.Empty:
                if self.killed:
                    raise MarlinKilled(self.last_error or "Marlin halted")
                continue
            if line == "\x00disconnected":
                raise MarlinError(self.last_error or "serial disconnected")
            if line.startswith("ok"):
                if skip_ok:
                    skip_ok -= 1          # the ok that follows an Error/Resend pair belongs to the rejected line
                    continue
                return reply
            if line.startswith("echo:busy") or line.startswith("busy:"):
                deadline = time.monotonic() + max(timeout, 3.0)     # keepalive: still working
                continue
            if line.lower().startswith("resend:") or line.lower().startswith("rs"):
                m = re.search(r"(\d+)", line)
                n = int(m.group(1)) if m else self._n
                again = sorted(k for k in self._sent if k >= n)
                if not again:                     # Marlin wants a line we never sent: counters out of sync
                    self.last_error = f"line-number desync (Marlin wants N{n}, last sent N{self._n})"
                    self.connected = False
                    raise MarlinError(self.last_error)
                for k in again:
                    self._raw_write(self._sent[k])
                skip_ok += 1
                continue
            if line.startswith("Error:"):
                if "Last Line" in line or "checksum" in line.lower() or "Line Number" in line:
                    continue                                       # followed by Resend:
                self.last_error = line
                if self.killed:
                    raise MarlinKilled(line)
            if self.killed:
                raise MarlinKilled(self.last_error or line)
            reply.append(line)

    def command(self, cmd: str, timeout: float | None = None) -> list[str]:
        """Send one G-code line, wait for its ok. Returns the reply lines before the ok."""
        cmd = cmd.split(";")[0].strip()
        if not cmd:
            return []
        if self.killed:
            raise MarlinKilled(self.last_error or "Marlin halted (M112) - reset the Octopus, then reconnect")
        if not self.connected or self.t is None:
            raise MarlinError("Octopus not connected")
        with self._cmd_lock:
            while not self._lines.empty():          # drop unsolicited chatter (temperature reports, echo:)
                try:
                    self._lines.get_nowait()
                except queue.Empty:
                    break
            self._raw_write(self._frame(cmd))
            return self._wait_ok(timeout or self.command_timeout)

    def emergency(self, cmd: str = "M410") -> None:
        """Bypass the command queue (EMERGENCY_PARSER): M410 quick-stop, M112 kill, M108 break a wait."""
        try:
            self._raw_write(cmd)
        except Exception as exc:
            log.error("emergency %s not sent: %s", cmd, exc)
        if cmd.startswith("M112"):
            self.killed = True
            self.connected = False
            self.last_error = "M112 sent - Octopus halted; press its reset button (or power-cycle), then Reconnect"

    # ------------------------------------------------------------- helpers
    def wait_moves(self, timeout: float = 60.0) -> None:
        self.command("M400", timeout=timeout)

    def position(self) -> dict[str, float]:
        for line in self.command("M114"):
            if "X:" in line:
                head = line.split("Count")[0]
                return {k: float(v) for k, v in POS_RE.findall(head)}
        return {}

    def endstops(self) -> dict[str, str]:
        out = {}
        for line in self.command("M119"):
            if ":" in line and not line.startswith("Reporting"):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
        return out

    def status(self) -> dict[str, Any]:
        return {"connected": self.connected, "killed": self.killed, "firmware": self.firmware,
                "error": self.last_error, "log": list(self.log)[-40:]}


def pyserial_opener(port: str, baud: int) -> Callable[[], Transport]:
    def open_() -> Transport:
        import serial  # type: ignore  (pyserial)
        return serial.Serial(find_port(port), baud, timeout=0.2, write_timeout=2)
    return open_


# ====================================================================== simulation
class FakeMarlin:
    """A small Marlin twin speaking the same protocol over an in-memory 'serial port'.

    Understands what the app uses: G0/G1 (abs/rel, X/Y, F), G90/G91, G92, G28 X, M400, M114, M119, M17/M18/M84,
    M92, M201, M203, M204, M211, M110, M115, M106/M107, M42, M410, M112, M500/M501/M503. Moves take real time
    (divided by ``sim_speed``) and run in a background 'planner' thread, so M400 actually blocks.
    Fault injection for tests: ``drop_next_ok``, ``corrupt_next`` (forces a Resend), ``busy_on_m400``.
    """

    def __init__(self, sim_speed: float = 1.0, home_window_deg: float = 1.0, start_x: float = 300.0):
        self.sim_speed = sim_speed
        self.rx: queue.Queue[bytes] = queue.Queue()
        self.pos = {"X": start_x, "Y": 0.0, "Z": 0.0, "E": 0.0}
        self.true_x = start_x            # physical table angle (unbounded); hall at 0 mod 360
        self.home_window = home_window_deg
        self.relative = False
        self.feed = 1200.0
        self.enabled = {"X": False, "Y": False}
        self.steps = {"X": 66.6667, "Y": 8.889}
        self.max_feed = {"X": 60.0, "Y": 2000.0}
        self.moves: queue.Queue[tuple[str, float, float]] = queue.Queue()
        self.moving = False
        self.motion: list[str] = []       # axis names currently moving
        self.on_motion: list[Callable[[str, bool], None]] = []
        self.fans: dict[int, int] = {}
        self.fan_log: list[tuple[float, int, int]] = []   # (t, fan port, duty) every change, incl. emergency
        self.pins: dict[int, int] = {}
        self.expected = 0
        self.killed = False
        self.closed = False
        self.drop_next_ok = False
        self.corrupt_next = False
        self.busy_on_m400 = False
        self.history: list[str] = []      # every accepted command (tests)
        self.spin_log: list[float] = []   # signed Y moves (tests: reversing agitation)
        self._abort = threading.Event()
        self._sync: dict[str, float] | None = None
        self._idle = threading.Event()
        self._idle.set()
        self._lock = threading.RLock()
        self._planner = threading.Thread(target=self._plan_loop, name="fake-marlin", daemon=True)
        self._planner.start()
        self._inq: queue.Queue[str] = queue.Queue()
        threading.Thread(target=self._parse_loop, name="fake-marlin-rx", daemon=True).start()
        self._out("start")
        self._out("echo:Marlin bugfix-2.1.x (simulated)")

    # transport ---------------------------------------------------------
    def _out(self, s: str) -> None:
        self.rx.put((s + "\n").encode())

    def readline(self) -> bytes:
        try:
            return self.rx.get(timeout=0.1)
        except queue.Empty:
            return b""

    def close(self) -> None:
        self.closed = True

    def reopen(self) -> "FakeMarlin":
        """Opener for MarlinSerial: a reconnect after M112 behaves like pressing the Octopus reset button."""
        if self.killed:
            self.killed = False
            self.expected = 0
            self.enabled = {"X": False, "Y": False}
            self._out("start")
        self.closed = False
        return self

    def write(self, data: bytes) -> int:
        for raw in data.decode().splitlines():
            raw = raw.strip()
            bare = re.sub(r"^N\d+\s+", "", raw.split("*")[0]).strip()
            if bare.startswith(("M112", "M410", "M108")):
                self._line(raw)                 # emergency parser: handled on arrival, never queued
            else:
                self._inq.put(raw)
        return len(data)

    def _parse_loop(self) -> None:
        while True:
            line = self._inq.get()
            try:
                self._line(line)
            except Exception as exc:  # pragma: no cover
                self._out(f"Error:{exc}")
                self._out("ok")

    # parser --------------------------------------------------------------
    def _line(self, line: str) -> None:
        if not line:
            return
        # emergency parser: acts immediately, numbered or not
        bare = line.split("*")[0]
        bare = re.sub(r"^N\d+\s+", "", bare).strip()
        if bare.startswith("M112"):
            self._abort.set()
            self.killed = True
            self._out("Error:Printer halted. kill() called!")
            return
        if bare.startswith("M410"):
            self._abort.set()
            return
        m_fan = re.match(r"M10([67])\b(.*)", bare)      # fan / Octopus-pump outputs: handled on arrival, so an
        if m_fan and not line.startswith("N"):           # emergency stop reaches them even while M400 is pending
            w = self._words("X " + m_fan.group(2))
            p_ = int(w.get("P", 0))
            self.fans[p_] = int(w.get("S", 255)) if m_fan.group(1) == "6" else 0
            self.fan_log.append((time.monotonic(), p_, self.fans[p_]))
            self._out("ok")
            return
        if self.killed:
            return
        if line.startswith("N"):
            m = re.match(r"N(\d+)\s+(.*)\*(\d+)$", line)
            if not m:
                self._out("Error:No Checksum with line number, Last Line: %d" % self.expected)
                self._out(f"Resend: {self.expected + 1}")
                self._out("ok")
                return
            n, body, cs = int(m.group(1)), m.group(2), int(m.group(3))
            if self.corrupt_next:
                self.corrupt_next = False
                cs ^= 0x55
            if checksum(f"N{n} {body}") != cs:
                self._out(f"Error:checksum mismatch, Last Line: {self.expected}")
                self._out(f"Resend: {self.expected + 1}")
                self._out("ok")
                return
            if n != self.expected + 1 and not body.startswith("M110"):
                self._out(f"Error:Line Number is not Last Line Number+1, Last Line: {self.expected}")
                self._out(f"Resend: {self.expected + 1}")
                self._out("ok")
                return
            self.expected = n
            line = body
            if body.startswith("M110"):
                w = self._words(body)
                if "N" in w:
                    self.expected = int(w["N"])
        elif bare.startswith("M110"):
            self.expected = int(self._words(bare).get("N", 0))     # unnumbered "M110 N0" resets the counter
        self._exec(line)

    def _words(self, line: str) -> dict[str, float]:
        out = {}
        for w in line.split()[1:]:
            try:
                out[w[0].upper()] = float(w[1:]) if len(w) > 1 else 0.0
            except ValueError:
                pass
        return out

    def _ok(self) -> None:
        if self.drop_next_ok:
            self.drop_next_ok = False
            return
        self._out("ok")

    def _exec(self, line: str) -> None:
        self.history.append(line)
        code = line.split()[0].upper()
        w = self._words(line)
        if code in ("G0", "G1"):
            if "F" in w:
                self.feed = w["F"]
            for ax in ("X", "Y"):
                if ax in w:
                    target = (self.pos[ax] + w[ax]) if self.relative else w[ax]
                    self.moves.put((ax, target, self.feed))
                    self._idle.clear()
                    if ax == "Y":
                        self.spin_log.append(target - self.pos[ax])
                    self.pos[ax] = target       # planner position (Marlin reports the planned end in M114 too)
            self._ok()
        elif code == "G90":
            self.relative = False; self._ok()
        elif code == "G91":
            self.relative = True; self._ok()
        elif code == "G92":
            self._wait_idle()
            for ax in ("X", "Y"):
                if ax in w:
                    self.pos[ax] = w[ax]
            self._sync = dict(self.pos)
            self._ok()
        elif code == "G28":
            self._wait_idle()
            if "Y" in line and "X" not in line:
                self.pos["Y"] = 0.0
                self._ok()
                return
            self.enabled["X"] = True
            # seek forward (CCW) at the homing feed until the hall window, like Marlin's X_HOME_DIR with bump
            seek = (math.ceil(self.true_x / 360.0) * 360.0) - self.true_x
            if seek < 0.01:
                seek = 360.0 if (self.true_x % 360.0) > self.home_window else 0.0
            if not self._timed_move("X", seek, 15.0 * 60):
                self._out("Error:Homing Failed")
                self._ok()
                return
            self.true_x = round(self.true_x / 360.0) * 360.0
            self.pos["X"] = 0.0
            self._sync = dict(self.pos)
            self._ok()
        elif code == "M400":
            if self.busy_on_m400:
                self.busy_on_m400 = False
                self._out("echo:busy: processing")
            self._wait_idle()
            self._ok()
        elif code == "M114":
            self._out("X:%.2f Y:%.2f Z:%.2f E:%.2f Count X:%d Y:%d Z:0" % (
                self.pos["X"], self.pos["Y"], 0, 0, int(self.pos["X"] * self.steps["X"]),
                int(self.pos["Y"] * self.steps["Y"])))
            self._ok()
        elif code == "M119":
            self._out("Reporting endstop status")
            self._out("x_min: " + ("TRIGGERED" if self.hall() else "open"))
            self._ok()
        elif code == "M17":
            for ax in ("X", "Y"):
                if ax in line or len(line.split()) == 1:
                    self.enabled[ax] = True
            self._ok()
        elif code in ("M18", "M84"):
            if "S" in w and len(w) == 1:
                self._ok()
                return
            for ax in ("X", "Y"):
                if ax in w or not any(a in w for a in ("X", "Y")):
                    self.enabled[ax] = False
            self._ok()
        elif code == "M92":
            for ax in ("X", "Y"):
                if ax in w:
                    self.steps[ax] = w[ax]
            self._ok()
        elif code == "M203":
            for ax in ("X", "Y"):
                if ax in w:
                    self.max_feed[ax] = w[ax]
            self._ok()
        elif code == "M115":
            self._out("FIRMWARE_NAME:Marlin bugfix-2.1.x (sim) SOURCE_CODE_URL:github.com/MarlinFirmware/Marlin "
                      "MACHINE_TYPE:Cocktail v25 EXTRUDER_COUNT:0")
            self._ok()
        elif code == "M106":
            self.fans[int(w.get("P", 0))] = int(w.get("S", 255))
            self.fan_log.append((time.monotonic(), int(w.get("P", 0)), self.fans[int(w.get("P", 0))])); self._ok()
        elif code == "M107":
            self.fans[int(w.get("P", 0))] = 0
            self.fan_log.append((time.monotonic(), int(w.get("P", 0)), 0)); self._ok()
        elif code == "M42":
            self.pins[int(w.get("P", -1))] = int(w.get("S", 0)); self._ok()
        elif code in ("M110", "M201", "M204", "M205", "M211", "M500", "M501", "M502", "M503", "M108", "M999", "M120",
                      "M121", "M220"):
            self._ok()
        else:
            self._out(f'echo:Unknown command: "{line}"')
            self._ok()

    # motion --------------------------------------------------------------
    def hall(self) -> bool:
        a = self.true_x % 360.0
        return a < self.home_window or a > 360.0 - 0.01

    def _wait_idle(self) -> None:
        while not self.moves.empty() or not self._idle.is_set():
            if self.closed or self.killed:
                break
            time.sleep(0.002)

    def _timed_move(self, ax: str, dist: float, feed_per_min: float) -> bool:
        v = max(0.1, min(feed_per_min / 60.0, self.max_feed.get(ax, 1e9)))
        dur = abs(dist) / v / max(1e-3, self.sim_speed)
        self.moving = True
        if ax not in self.motion:
            self.motion.append(ax)
        for fn in self.on_motion:
            fn(ax, True)
        t0 = time.monotonic()
        start_true = self.true_x
        ok = True
        try:
            while True:
                el = time.monotonic() - t0
                frac = 1.0 if dur <= 0 else min(1.0, el / dur)
                if ax == "X":
                    self.true_x = start_true + dist * frac
                if frac >= 1.0:
                    break
                if self._abort.is_set():
                    ok = False
                    break
                time.sleep(min(0.005, dur))
        finally:
            if ax in self.motion:
                self.motion.remove(ax)
            self.moving = bool(self.motion)
            for fn in self.on_motion:
                fn(ax, False)
        return ok

    def _plan_loop(self) -> None:
        cur = {"X": self.pos["X"], "Y": 0.0}
        while True:
            try:
                ax, target, feed = self.moves.get(timeout=0.02)
            except queue.Empty:
                if self.moves.empty():
                    self._idle.set()
                if self._abort.is_set() and self.moves.empty():
                    self._abort.clear()
                continue
            if self._sync:
                cur = {"X": self._sync["X"], "Y": self._sync["Y"]}
                self._sync = None
            if self._abort.is_set():
                with self.moves.mutex:          # M410: flush the planner, keep the real position
                    self.moves.queue.clear()
                self.pos["X"], self.pos["Y"] = cur["X"], cur["Y"]
                continue
            self.enabled[ax] = True             # Marlin enables a stepper when it is asked to move
            start_true = self.true_x
            ok = self._timed_move(ax, target - cur[ax], feed)
            if ok:
                cur[ax] = target
            else:
                if ax == "X":
                    cur["X"] += self.true_x - start_true
                with self.moves.mutex:
                    self.moves.queue.clear()
                self.pos["X"], self.pos["Y"] = cur["X"], cur["Y"]

    def table_deg(self) -> float:
        """Physical table angle relative to the hall (what the world model shows)."""
        return self.true_x
