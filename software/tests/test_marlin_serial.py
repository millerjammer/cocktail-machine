"""Serial driver (Pi <-> Octopus/Marlin) against fake serial ports: framing, ok handling, Resend, busy keepalive,
timeouts, M114 parsing, emergency bypass, M112 + reconnect."""
import queue
import threading
import time

import pytest

from cocktail.hw.marlin import (FakeMarlin, MarlinError, MarlinKilled, MarlinSerial, MarlinTimeout, checksum)


class ScriptedPort:
    """Bare transport: records writes, replies via a user function (line -> list of reply lines)."""

    def __init__(self, reply):
        self.reply, self.rx, self.written = reply, queue.Queue(), []

    def write(self, data):
        for line in data.decode().splitlines():
            self.written.append(line)
            for r in self.reply(line) or []:
                self.rx.put((r + "\n").encode())
        return len(data)

    def readline(self):
        try:
            return self.rx.get(timeout=0.05)
        except queue.Empty:
            return b""

    def close(self):
        pass


def ok_all(line):
    return ["ok"]


def test_checksum_matches_marlin_reference():
    # reprap wiki example: "N123 G1 X10" -> XOR of all bytes
    line = "N123 G1 X10"
    cs = 0
    for b in line.encode():
        cs ^= b
    assert checksum(line) == cs


def test_line_numbers_and_checksums_on_the_wire():
    port = ScriptedPort(ok_all)
    m = MarlinSerial(lambda: port, connect_timeout=2)
    m.connect()
    m.command("G91")
    m.command("G1 X10 F600")
    sent = [w for w in port.written if w.startswith("N")]
    assert sent[-2].startswith("N") and "G91" in sent[-2]
    for w in sent:
        body, cs = w.rsplit("*", 1)
        assert checksum(body) == int(cs)
    nums = [int(w.split()[0][1:]) for w in sent]
    assert nums == list(range(1, len(nums) + 1))          # strictly consecutive after the M110 N0 reset
    assert "M110 N0" in port.written[0]


def test_resend_is_handled_and_reply_lines_returned():
    f = FakeMarlin(sim_speed=50)
    m = MarlinSerial(f.reopen)
    m.connect()
    f.corrupt_next = True
    rep = m.command("M114")
    assert any(r.startswith("X:") for r in rep)          # the Error/Resend/ok trio was absorbed, M114 re-sent
    assert m.position()["X"] == pytest.approx(300.0)


def test_busy_keepalive_extends_timeout():
    state = {"n": 0}

    def reply(line):
        if "G4" in line:
            def later():
                for _ in range(4):
                    time.sleep(0.15)
                    port.rx.put(b"echo:busy: processing\n")
                port.rx.put(b"ok\n")
            threading.Thread(target=later, daemon=True).start()
            return []
        return ["ok"]
    port = ScriptedPort(reply)
    m = MarlinSerial(lambda: port, command_timeout=0.3)
    m.connect()
    m.command("G4 S1", timeout=0.3)       # 0.6 s of busy keepalives beats a 0.3 s timeout


def test_timeout_raises():
    def reply(line):
        return ["ok"] if "M110" in line or "M115" in line else []
    port = ScriptedPort(reply)
    m = MarlinSerial(lambda: port)
    m.connect()
    with pytest.raises(MarlinTimeout):
        m.command("M400", timeout=0.3)


def test_no_reply_at_connect_is_a_clear_error():
    port = ScriptedPort(lambda line: [])
    m = MarlinSerial(lambda: port, connect_timeout=0.5)
    with pytest.raises(MarlinTimeout):
        m.connect()
    assert not m.connected and "no reply" in m.last_error


def test_open_failure_reported():
    def boom():
        raise OSError("No such file /dev/ttyACM0")
    m = MarlinSerial(boom)
    with pytest.raises(MarlinError, match="open failed"):
        m.connect()


def test_m400_really_waits_for_motion():
    f = FakeMarlin(sim_speed=10)
    m = MarlinSerial(f.reopen)
    m.connect()
    m.command("G28 X", timeout=20)
    m.command("G1 X60 F2700")             # 60 deg at 45 deg/s = 1.33 s machine = 0.13 s wall at 10x
    t0 = time.time()
    m.wait_moves()
    assert time.time() - t0 > 0.08 and f.table_deg() % 360 == pytest.approx(60, abs=0.01)


def test_emergency_m410_bypasses_queue_and_m112_needs_reconnect():
    f = FakeMarlin(sim_speed=1)
    m = MarlinSerial(f.reopen)
    m.connect()
    m.command("G1 X3000 F600")            # long slow move
    time.sleep(0.1)
    t0 = time.time()
    m.emergency("M410")                   # not numbered, not queued
    m.wait_moves(timeout=3)
    assert time.time() - t0 < 1.0
    assert "M410" in m.log[-3] or any(x == "> M410" for x in m.log)
    m.emergency("M112")
    assert m.killed
    with pytest.raises(MarlinKilled):
        m.command("M114")
    m.connect()                           # board reset (sim) + reconnect
    assert m.connected and not m.killed
    assert "X" in m.position()


def test_halt_message_marks_killed():
    def reply(line):
        if "G28" in line:
            return ["Error:Printer halted. kill() called!"]
        return ["ok"]
    port = ScriptedPort(reply)
    m = MarlinSerial(lambda: port)
    m.connect()
    with pytest.raises(MarlinError):
        m.command("G28 X", timeout=1.0)
    assert m.killed and not m.connected
