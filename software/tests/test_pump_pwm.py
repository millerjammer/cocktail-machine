"""v25.1: small pumps 5-8 on Octopus PWM fan ports FAN0-FAN3 - PWM via (fake) serial, two-stage pours (timed + weighed),
e-stop stops the fan pumps, admin speed settings + persistence, hybrid mode (real Octopus port, simulated rest)."""
import time

import pytest

from conftest import wait_for
from cocktail.config import load_config, load_recipes
from cocktail.db import Store
from cocktail.machine import Machine
from cocktail.pumps import PumpController, PumpJob, PumpSpeed, split_stages


LEGACY_OUTS = {1: "mcp:0", 2: "mcp:1", 3: "mcp:2", 4: "mcp:3", 5: "fan:0", 6: "fan:1", 7: "fan:2", 8: "fan:3"}


def make(tmp_path, speed=40.0, db=None):
    """The v25.1 layout (big pumps on the MCP23017, small ones on Octopus fan ports) - the fan: code path."""
    cfg = load_config()
    for p in cfg["pumps"]:
        p["out"] = LEGACY_OUTS[int(p["id"])]
    cfg["machine"].update(simulation=True, sim_speed=speed, glass_settle_s=0.5)
    return Machine(cfg, load_recipes(profile="classic"), Store(str(db or tmp_path / "c.db")))


def test_pump_output_mapping_v252():
    outs = {int(p["id"]): p["out"] for p in load_config()["pumps"]}
    assert outs == {i: f"pca:{i - 1}" for i in range(1, 9)}


def test_split_stages():
    sp = PumpSpeed(pwm=True, slow_finish_ml=2.0)
    assert split_stages(PumpJob(5, "x", 20, 1.5), sp) == [("fast", 18.0), ("slow", 2.0)]
    assert split_stages(PumpJob(5, "x", 1.0, 1.5), sp) == [("slow", 1.0)]          # small dose: all slow
    assert split_stages(PumpJob(1, "x", 20, 5.5), PumpSpeed(pwm=False)) == [("fast", 20)]


def test_fan_pump_pwm_goes_over_serial(tmp_path):
    m = make(tmp_path)
    fake = m.hw.fake_marlin
    m.octopus_connect()
    assert m.fan_ports() == [0, 1, 2, 3]
    fake.fan_log.clear()
    m.bank.set_level(5, 200)
    m.bank.set_level(6, 140)
    m.bank.set_level(5, 0)
    wait_for(lambda: len(fake.fan_log) >= 3)
    log = [(p, d) for _, p, d in fake.fan_log][-3:]
    assert log == [(0, 200), (1, 140), (0, 0)]
    m.stop()


def test_timed_two_stage_pour_levels(tmp_path):
    m = make(tmp_path)
    m.octopus_connect()
    m.bank.level_events.clear()
    r = m.ctrl.run([PumpJob(5, "triple_sec", 10.0, 1.5)])
    seq = [(p, d) for _, p, d in m.bank.level_events if p == 5]
    seq = [x for i, x in enumerate(seq) if i == 0 or x != seq[i - 1]]   # collapse repeated offs
    assert seq == [(5, 255), (5, 140), (5, 0)]         # fast bulk, slow finish, off
    assert r[5] == pytest.approx(10.0, abs=0.2)
    flog = [(p, d) for _, p, d in m.hw.fake_marlin.fan_log]
    assert (0, 255) in flog and (0, 140) in flog and (0, 0) in flog[flog.index((0, 140)):]
    m.stop()


def test_weighed_two_stage_pour(tmp_path):
    m = make(tmp_path)
    m.home_all()
    w = m.hw.world
    m.tt.goto(0)
    w.place_glass("pour")
    stages = []
    orig = m.ctrl._drive

    def spy(pid, stage, sp):
        if sp.pwm and stage:
            stages.append(stage)
        return orig(pid, stage, sp)
    m.ctrl._drive = spy
    scale = m.scale_at("pour")
    base = scale.grams()
    got = m.ctrl.run_weighed([PumpJob(5, "triple_sec", 12.0, 1.5)], lambda: scale.grams(samples=1))
    assert got[5] == pytest.approx(12.0, abs=0.6)
    assert stages[0] == "fast" and "slow" in stages and stages[-1] == "slow"
    m.stop()


def test_estop_stops_fan_pumps(tmp_path):
    m = make(tmp_path)
    fake = m.hw.fake_marlin
    m.octopus_connect()
    m.bank.set_level(5, 255)
    m.bank.set_level(7, 255)
    wait_for(lambda: fake.fans.get(0) == 255 and fake.fans.get(2) == 255)
    m.soft_estop(True)
    wait_for(lambda: fake.fans.get(0) == 0 and fake.fans.get(2) == 0)
    m.stop()


def test_speed_settings_persist_and_validate(tmp_path):
    db = tmp_path / "c.db"
    m = make(tmp_path, db=db)
    sp = m.pump_speed_settings(5, slow_duty=150, min_start_duty=120, slow_ml_per_sec=0.8, slow_finish_ml=3)
    assert sp["slow_duty"] == 150 and sp["slow_finish_ml"] == 3
    with pytest.raises(ValueError):
        m.pump_speed_settings(5, slow_duty=256)
    with pytest.raises(ValueError):
        m.pump_speed_settings(5, slow_duty=200, fast_duty=180)
    with pytest.raises(ValueError, match="on/off"):
        m.pump_speed_settings(1, slow_duty=100)       # big pump on MCP: no speed control
    m.stop()
    m2 = make(tmp_path, db=db)
    assert m2.bank.speed[5]["slow_duty"] == 150 and m2.bank.speed[5]["slow_ml_per_sec"] == 0.8
    m2.stop()


def test_admin_speed_endpoints(app_client):
    c = app_client
    h = {"X-Admin-Pin": "1234"}
    st = c.get("/api/admin/status", headers=h).json()
    assert all(st["pump_speeds"][str(i)]["pwm"] is True for i in range(1, 9))     # all on pca: outputs
    r = c.post("/api/admin/pumps/5/speed", json={"slow_duty": 150, "fast_duty": 240}, headers=h)
    assert r.status_code == 200 and r.json()["slow_duty"] == 150
    assert c.post("/api/admin/pumps/99/speed", json={"slow_duty": 150}, headers=h).status_code == 400
    assert c.post("/api/admin/pumps/5/speed", json={"slow_duty": 150}).status_code == 401
    ports = c.get("/api/admin/octopus/ports", headers=h).json()
    assert ports["can_switch"] is True and ports["current"] == "simulated" and isinstance(ports["ports"], list)


def test_slow_calibration_sets_slow_ml_s(tmp_path):
    m = make(tmp_path)
    m._calib[5] = (10.0, "slow")
    m.calibrate_set(5, 8.0)
    assert m.bank.speed[5]["slow_ml_per_sec"] == pytest.approx(0.8)
    m.stop()


def test_hybrid_uses_real_serial_for_fan_pumps(tmp_path, monkeypatch):
    """Hybrid: sim world + a 'real' Octopus on a serial port (here: a second FakeMarlin standing in for the board)."""
    from cocktail.hw import build_sim
    from cocktail.hw import marlin
    board = marlin.FakeMarlin(sim_speed=40.0)
    monkeypatch.setattr("cocktail.hw.pyserial_opener", lambda port, baud: board.reopen)
    cfg = load_config()
    for p in cfg["pumps"]:
        p["out"] = LEGACY_OUTS[int(p["id"])]
    cfg["machine"].update(simulation=True, sim_speed=40.0)
    hw = build_sim(cfg, real_octopus_port="COM5")
    assert hw.extra["hybrid"] and hw.extra["octopus_port"] == "COM5"
    m = Machine(cfg, load_recipes(profile="classic"), Store(str(tmp_path / "c.db")), hardware=hw)
    m.octopus_connect()
    m.bank.set_level(6, 180)                         # small pump on FAN1 -> real board
    wait_for(lambda: board.fans.get(1) == 180)
    m.bank.set_level(2, 255)                         # big pump on MCP -> simulated only
    time.sleep(0.2)
    assert set(board.fans) <= {0, 1, 2, 3} and board.fans.get(1) == 180
    ports = m.octopus_ports()
    assert ports["hybrid"] and ports["current"] == "COM5"
    r = m.octopus_use_port("simulated")              # back to the simulated Marlin
    assert r["current"] == "simulated" and not r["hybrid"]
    assert hw.pumps.fan_sender is not None
    m.bank.set_level(6, 0)
    m.stop()
