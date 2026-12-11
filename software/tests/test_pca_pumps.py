"""v25.2: pumps on the PCA9685 16-channel PWM board ("pca:N" outputs, channels 0-7), servo on channel 15.
One shared PCA9685 driver for pumps and servo; PWM pumps behave like fan: pumps (fast/slow pours, admin speeds)."""
import pathlib
import runpy
import sys
import types

import pytest

from conftest import wait_for
from cocktail.config import check_pump_outputs, load_config, load_recipes
from cocktail.db import Store
from cocktail.hw import build_pi, pca_channels
from cocktail.hw.pi_io import output_writer
from cocktail.hw.servo import PCA9685, ServoBus, SimServoController
from cocktail.machine import Machine
from cocktail.pumps import PumpJob


class FakeSMBus:
    """Records every I2C block/byte write: instances[i].writes = [(addr, reg, [bytes])]."""
    instances: list = []

    def __init__(self, bus=1):
        self.writes = []
        FakeSMBus.instances.append(self)

    def write_byte_data(self, addr, reg, val):
        self.writes.append((addr, reg, [val]))

    def write_i2c_block_data(self, addr, reg, data):
        self.writes.append((addr, reg, list(data)))

    def read_byte_data(self, addr, reg):
        return 0

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def fake_i2c(monkeypatch):
    FakeSMBus.instances = []
    mod = types.ModuleType("smbus2")
    mod.SMBus = FakeSMBus
    monkeypatch.setitem(sys.modules, "smbus2", mod)
    return FakeSMBus


def pca_writes(bus, ch=None):
    """(channel, [on_l, on_h, off_l, off_h]) for every PCA9685 (0x40) channel-register write."""
    out = [((reg - 0x06) // 4, d) for a, reg, d in bus.writes if a == 0x40 and reg >= 0x06 and len(d) == 4]
    return [x for x in out if ch is None or x[0] == ch]


FULL_OFF, FULL_ON = [0, 0, 0, 0x10], [0, 0x10, 0, 0]


def test_config_pumps_on_pca_servo_on_15():
    cfg = load_config()
    assert [p["out"] for p in cfg["pumps"]] == [f"pca:{i}" for i in range(8)]
    assert cfg["hardware"]["servos"]["spin_arm"]["channel"] == 15
    assert cfg["hardware"]["pca9685"]["freq_hz"] == 50
    assert pca_channels(cfg) == set(range(8))
    for p in cfg["pumps"]:                                  # every pump has the speed fields
        assert {"fast_duty", "slow_duty", "min_start_duty"} <= set(p)


@pytest.mark.parametrize("pumps,servos,msg", [
    ([{"id": 1, "out": "pca:16"}], {}, "0-15"),
    ([{"id": 1, "out": "pca:2"}, {"id": 2, "out": "pca:2"}], {}, "both use PCA9685 channel 2"),
    ([{"id": 1, "out": "pca:15"}], {"spin_arm": {"controller": "pca9685", "channel": 15}}, "servo"),
    ([{"id": 1, "out": "pcx:1"}], {}, "bad output"),
    ([{"id": 1, "out": "pca:"}], {}, "bad output"),
])
def test_config_validation(pumps, servos, msg):
    with pytest.raises(ValueError, match=msg):
        check_pump_outputs({"pumps": pumps, "hardware": {"servos": servos}})


class Chip:
    def __init__(self):
        self.calls = []

    def set_duty(self, ch, duty):
        self.calls.append((ch, round(duty, 4)))


def test_output_writer_pca_levels():
    chip = Chip()
    w = output_writer("pca:3", pca_factory=lambda: chip)
    assert w.pwm is True
    w(True)
    w(True, 255)
    w(True, 128)
    w(True, 0)
    w(False)
    assert chip.calls == [(3, 1.0), (3, 1.0), (3, round(128 / 255, 4)), (3, 0.0), (3, 0.0)]


def test_output_writer_pca_kickstart_and_errors(monkeypatch):
    chip = Chip()
    slept = []
    monkeypatch.setattr("cocktail.hw.pi_io.time.sleep", slept.append)
    w = output_writer("pca:0", pca_factory=lambda: chip, pca_kickstart_s=0.15)
    w(True, 140)                                  # start from off below full: kick first
    w(True, 150)                                  # already running: no kick
    w(False)
    w(True, 255)                                  # full on needs no kick
    assert slept == [0.15]
    assert chip.calls[:2] == [(0, 1.0), (0, round(140 / 255, 4))]
    with pytest.raises(ValueError, match="0-15"):
        output_writer("pca:16", pca_factory=lambda: chip)
    with pytest.raises(RuntimeError, match="PCA9685 not available"):
        output_writer("pca:1")
    with pytest.raises(ValueError, match="pca:N"):
        output_writer("zzz:1")


def test_pca9685_registers(fake_i2c):
    p = PCA9685(1, 0x40, 50)
    bus = p.bus
    prescale = [d[0] for a, reg, d in bus.writes if reg == 0xFE]
    assert prescale == [121]                                    # 50 Hz
    bus.writes.clear()
    p.set_duty(2, 0.0)
    p.set_duty(2, 1.0)
    p.set_duty(2, 0.5)
    p.set_us(15, 1500)
    assert pca_writes(bus) == [(2, FULL_OFF), (2, FULL_ON), (2, [0, 0, 0x00, 0x08]), (15, [0, 0, 0x33, 0x01])]


def test_servo_and_pumps_share_one_pca_driver(fake_i2c):
    cfg = load_config()
    cfg["machine"]["simulation"] = False
    hw = build_pi(cfg)
    pcas = [b for b in fake_i2c.instances if any(a == 0x40 for a, _, _ in b.writes)]
    assert len(pcas) == 1, "exactly one PCA9685 driver / SMBus object on 0x40"
    bus = pcas[0]
    assert {c for c, d in pca_writes(bus) if d == FULL_OFF} >= set(range(8))   # every pump channel OFF at startup
    bus.writes.clear()
    hw.pumps.set_level(1, 255)                                  # pump 1 full on -> ch0
    hw.pumps.set_level(2, 100)                                  # pump 2 PWM    -> ch1 (kick + duty)
    hw.servos.get("spin_arm").move(90)                          # servo         -> ch15, SAME bus object
    w = pca_writes(bus)
    assert (0, FULL_ON) in w
    assert (1, [0, 0, 0x46, 0x06]) in w                         # round(100/255*4096) = 1606 = 0x646
    assert any(c == 15 for c, _ in w) and not any(c in range(2, 8) for c, _ in w)
    assert hw.servos.controller("pca9685") is hw.servos._ctrl["pca9685"]
    bus.writes.clear()
    hw.servos.pwm_off()                                         # e-stop path
    assert {c for c, d in pca_writes(bus) if d == FULL_OFF} == set(range(8))
    assert not any(c == 15 for c, _ in pca_writes(bus))         # the servo channel is not touched
    bus.writes.clear()
    hw.close()                                                  # shutdown: pumps off
    assert {c for c, d in pca_writes(bus) if d == FULL_OFF} >= set(range(8))


def test_pca_failure_leaves_dead_writer_not_crash(monkeypatch):
    def boom(*a, **k):
        raise OSError("no I2C")
    mod = types.ModuleType("smbus2")
    mod.SMBus = boom
    monkeypatch.setitem(sys.modules, "smbus2", mod)
    cfg = load_config()
    cfg["machine"]["simulation"] = False
    hw = build_pi(cfg)
    hw.pumps.set(1, False)
    with pytest.raises(RuntimeError, match="unavailable"):
        hw.pumps.set_level(1, 200)


def test_servo_raw_refuses_pump_channels():
    bus = ServoBus(load_config()["hardware"], sim=True, reserved={"pca9685": {0, 1}})
    bus.raw("pca9685", 15, 1500)
    with pytest.raises(ValueError, match="drives a pump"):
        bus.raw("pca9685", 1, 1500)


def test_sim_servo_controller_duty():
    c = SimServoController("pca9685")
    c.set_duty(3, 2.0)
    c.set_duty(4, -1)
    assert c.duty == {3: 1.0, 4: 0.0}


def make(tmp_path, db=None):
    cfg = load_config()
    cfg["machine"].update(simulation=True, sim_speed=40.0, glass_settle_s=0.5)
    return Machine(cfg, load_recipes(profile="classic"), Store(str(db or tmp_path / "c.db")))


def test_pca_pumps_are_pwm_with_speed_settings(tmp_path):
    m = make(tmp_path)
    assert all(m.bank.is_pwm(i) for i in range(1, 9))
    assert m.bank.speed[1]["slow_duty"] == 170 and m.bank.speed[1]["min_start_duty"] == 120
    assert m.fan_ports() == []                                  # no Octopus fan pumps any more
    sp = m.pump_speed_settings(1, slow_duty=150)
    assert sp["slow_duty"] == 150
    m.stop()


def test_pca_two_stage_pour(tmp_path):
    m = make(tmp_path)
    m.bank.level_events.clear()
    r = m.ctrl.run([PumpJob(1, "vodka", 20.0, 5.5)])
    seq = [(p, d) for _, p, d in m.bank.level_events if p == 1]
    seq = [x for i, x in enumerate(seq) if i == 0 or x != seq[i - 1]]
    assert seq == [(1, 255), (1, 170), (1, 0)]                  # fast bulk, slow finish, off
    assert r[1] == pytest.approx(20.0, abs=0.5)
    m.stop()


def test_estop_hard_offs_pca_channels(tmp_path):
    m = make(tmp_path)
    ctrl = m.hw.servos.controller("pca9685")                    # sim PCA
    m.bank.set_level(3, 255)
    m.soft_estop(True)
    wait_for(lambda: not m.bank.any_on())
    assert all(ctrl.duty.get(ch) == 0.0 for ch in range(8))
    m.stop()


def test_all_off_script_writes_pca_channels(fake_i2c, monkeypatch):
    cfg = load_config()
    cfg["machine"]["simulation"] = False
    monkeypatch.setattr("cocktail.config.load_config", lambda *a, **k: cfg)
    fake_serial = types.ModuleType("serial")
    fake_serial.Serial = lambda *a, **k: (_ for _ in ()).throw(OSError("no port"))
    monkeypatch.setitem(sys.modules, "serial", fake_serial)
    script = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "all_off.py"
    runpy.run_path(str(script), run_name="__main__")
    writes = [(c, d) for b in fake_i2c.instances for c, d in pca_writes(b)]
    assert sorted(c for c, d in writes if d == FULL_OFF) == list(range(8))   # channels 0-7 only: servo ch15 untouched

