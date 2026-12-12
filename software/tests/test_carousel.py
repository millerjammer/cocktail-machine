"""v25 tests: interlocks, homing through Marlin, spin-mix (reversing agitation), the 6-puck cap, pipelining,
pour-to-weight vs timed fallback, configurable scales, e-stop."""
import sqlite3
import time

import pytest

from conftest import wait_for
from cocktail.carousel import InterlockError
from cocktail.config import load_config, load_recipes
from cocktail.db import Store
from cocktail.machine import Machine


def make(tmp_path, speed=40.0, start=False, profile="classic", **mcfg):
    cfg = load_config()
    cfg["machine"].update(simulation=True, sim_speed=speed, glass_settle_s=0.5, **mcfg)
    m = Machine(cfg, load_recipes(profile=profile), Store(str(tmp_path / "c.db")))
    if start:
        m.start()
    return m


def homed(tmp_path, **kw):
    m = make(tmp_path, **kw)
    m.home_all()
    return m


def test_rotation_requires_octopus_and_homing(tmp_path):
    m = make(tmp_path)
    with pytest.raises(InterlockError, match="Octopus not connected"):
        m.tt.advance(1)
    m.octopus_connect()
    with pytest.raises(InterlockError, match="not homed"):
        m.tt.advance(1)
    m.home_all()
    assert m.tt.homed and m.tt.index == 0 and m.mixer.arm == "parked" and m.il.station_blocker() is None
    fm = m.hw.fake_marlin
    assert any(c.startswith("G28 X") for c in fm.history)            # homes to the turntable hall sensor
    assert fm.table_deg() % 360 == pytest.approx(0, abs=0.01)
    m.tt.advance(1)
    assert m.tt.index == 1 and fm.table_deg() % 360 == pytest.approx(60, abs=0.01)
    assert m.hw.world.index == 1
    m.stop()


def test_octopus_gets_units_from_the_app(tmp_path):
    m = homed(tmp_path)
    h = m.hw.fake_marlin.history
    assert "M92 X53.3333" in h and any(c.startswith("M92 Y8.88") for c in h)   # 1 unit = 1 degree
    assert "M211 S0" in h and "M84 S0" in h
    m.turntable_settings(steps_per_deg=53.5)
    assert "M92 X53.5000" in m.hw.fake_marlin.history and not m.tt.homed     # new scale -> re-home
    assert m.store.get_setting("tt_steps_per_deg") == 53.5
    m.stop()


def test_moves_always_finish_ccw(tmp_path):
    m = homed(tmp_path)
    fm = m.hw.fake_marlin
    fm.history.clear()
    m.tt.jog_deg(-5)                                  # reverse jog: overshoot, then come back CCW
    g1 = [c for c in fm.history if c.startswith("G1 X")]
    assert len(g1) == 2 and float(g1[0][4:].split()[0]) < float(g1[1][4:].split()[0])
    assert not m.tt.aligned                           # between stops: no pouring here
    m.tt.goto(0)
    assert m.tt.aligned and fm.table_deg() % 360 == pytest.approx(0, abs=0.01)
    m.stop()


def test_per_stop_offset_saved_and_used(tmp_path):
    m = homed(tmp_path)
    m.tt.advance(2)
    m.tt.jog_deg(0.8)
    r = m.turntable_save_offset()
    assert r["index"] == 2 and r["offset_deg"] == pytest.approx(0.8, abs=1e-3)
    assert m.store.get_setting("tt_offsets_deg")[2] == pytest.approx(0.8, abs=1e-3)
    m.tt.goto(0); m.tt.goto(2)                       # swing out and back: the trimmed stop is reached again
    assert m.hw.fake_marlin.table_deg() % 360 == pytest.approx(120.8, abs=0.01)
    m.stop()


def test_no_rotation_while_arm_engaged_or_pump_on(tmp_path):
    m = homed(tmp_path)
    m.mixer.engage()
    with pytest.raises(InterlockError, match="spin arm"):
        m.tt.advance(1)
    m.mixer.park()
    m.bank.on(1)
    with pytest.raises(InterlockError, match="pump"):
        m.tt.advance(1)
    m.bank.off(1)
    m.mixer.servo_test(100)                           # slider left the arm somewhere else
    with pytest.raises(InterlockError, match="spin arm"):
        m.tt.advance(1)
    m.mixer.park()
    m.tt.advance(1)
    m.stop()


def test_no_pour_or_engage_while_turntable_moves(tmp_path):
    m = homed(tmp_path, speed=2.0)
    import threading
    t = threading.Thread(target=m.tt.advance, args=(3,))
    t.start()
    wait_for(lambda: m.tt.moving, timeout=5, step=0.005)
    with pytest.raises(InterlockError, match="moving"):
        m.mixer.engage()
    from cocktail.pumps import PourAborted, PumpJob
    with pytest.raises(PourAborted):
        m.ctrl.run([PumpJob(1, "vodka", 10, 5)])
    t.join()
    assert not m.bank.any_on() and m.mixer.arm == "parked"
    m.stop()


def test_spin_mix_sequence_reverses(tmp_path):
    """Engage -> alternating +/- wheel strokes (agitation, never one direction) -> park, table held still."""
    m = homed(tmp_path, speed=40.0)
    servo = m.mixer.servo
    seen = []
    orig = servo.move
    servo.move = lambda deg: (seen.append(deg), orig(deg))[1]
    fm = m.hw.fake_marlin
    fm.spin_log.clear()
    x_before = fm.table_deg()
    assert m.mixer.mix(6.0) == ""
    assert seen == [m.mixer.engage_deg, m.mixer.park_deg]
    strokes = fm.spin_log
    n, stroke, _ = m.mixer.plan(6.0)
    assert len(strokes) == n and n % 2 == 0 and n >= 4
    assert all(a * b < 0 for a, b in zip(strokes, strokes[1:]))     # every stroke reverses the last one
    assert sum(strokes) == pytest.approx(0, abs=1e-6)                  # wheel ends where it started
    assert abs(strokes[0]) == pytest.approx(m.mixer.rpm * 6 * m.mixer.reverse_s, rel=1e-3)
    assert fm.table_deg() == pytest.approx(x_before) and m.mixer.arm == "parked" and not m.mixer.spinning
    m.stop()


def test_spin_mix_abort_quick_stops(tmp_path):
    m = homed(tmp_path, speed=5.0)
    t0 = time.time()
    msg = m.mixer.mix(20.0, abort=lambda: time.time() - t0 > 0.3)
    assert msg == "mix stopped" and m.mixer.arm == "parked" and not m.mixer.spinning
    assert time.time() - t0 < 2.0
    m.stop()


def test_scheduler_pipelines_and_mixes(tmp_path):
    m = make(tmp_path, speed=30.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    orders = [m.place_order(g, d)["id"] for g, d in
              (("Ann", "cosmopolitan"), ("Bob", "margarita"), ("Cy", "daiquiri"))]
    max_busy, rotations_while_busy = 0, 0
    seen_station = {i: set() for i in orders}
    t0 = time.time()
    while time.time() - t0 < 60:
        busy = [s for s in ("pour", "mix") if m.station_busy[s]]
        max_busy = max(max_busy, len(busy))
        if m.tt.moving and (m.bank.any_on() or m.mixer.arm != "parked" or m.mixer.spinning):
            rotations_while_busy += 1
        for q in m.snapshot()["queue"]:
            if q["id"] in seen_station:
                seen_station[q["id"]].add(q["station"])
        if all(m.store.get_order(i)["status"] == "done" for i in orders):
            break
        time.sleep(0.01)
    final = [m.store.get_order(i) for i in orders]
    m.stop()
    assert [o["status"] for o in final] == ["done"] * 3, [(o["status"], o["message"]) for o in final]
    assert max_busy >= 2, "pour and spin-mix never worked on two cups at once"
    assert rotations_while_busy == 0
    assert {"pour", "mix"} <= seen_station[orders[0]]                   # cosmo: spin-mixed
    assert "mix" not in seen_station[orders[1]]                         # margarita: built
    assert all(o["measured_g"] and o["measured_g"] > 60 for o in final)
    assert final[0]["finished"] <= final[1]["finished"] <= final[2]["finished"]  # FIFO out


def test_six_pucks_cap_in_flight(tmp_path):
    """Only 6 cups fit on the table: with guests slow to collect, the 7th+ drinks wait in the queue."""
    m = make(tmp_path, speed=40.0, start=True, sim_pickup_s=1e9, pickup_hold_s=1e9,
             max_active_orders_per_guest=0)
    wait_for(lambda: m.state == "idle", timeout=10)
    ids = [m.place_order(f"G{i}", "margarita")["id"] for i in range(9)]
    peak = 0
    t0 = time.time()
    while time.time() - t0 < 25:
        on_table = sum(1 for x in m.slots if x is not None)
        assert on_table <= 6
        statuses = [m.store.get_order(i)["status"] for i in ids]
        active = sum(s in ("waiting_glass", "in_progress", "ready") for s in statuses)
        assert active <= 6 + 1                       # + the one being loaded into the free puck at S
        peak = max(peak, on_table)
        snap = m.snapshot()
        assert snap["carousel"]["pucks"] == 6 and snap["carousel"]["pucks_used"] <= 6
        if statuses.count("ready") >= 1 and statuses.count("queued") >= 3:
            break
        time.sleep(0.02)
    snap = m.snapshot()
    m.stop()
    assert peak >= 2
    queued = [q for q in snap["queue"] if q["status"] == "queued"]
    assert len(queued) >= 3 and all(q["eta_s"] > 0 for q in queued)


def test_wait_model_respects_six_pucks(tmp_path):
    m = make(tmp_path)
    for d in m.drinks.values():
        c = m.drink_cost_s(d)
        assert c["cost"] >= c["latency"] / 6 - 1e-6
    m.stop()


def test_pour_by_weight_when_scale_present_else_timed(tmp_path):
    m = homed(tmp_path, speed=40.0)
    calls = []
    orig_w, orig_t = m.ctrl.run_weighed, m.ctrl.run
    m.ctrl.run_weighed = lambda *a, **k: (calls.append("weight"), orig_w(*a, **k))[1]
    m.ctrl.run = lambda *a, **k: (calls.append("timed"), orig_t(*a, **k))[1]
    w = m.hw.world
    m.tt.goto(0)
    w.place_glass("pour")
    st = {}
    oid = m.store.add_order("T", "margarita", "Margarita", 95)["id"]
    m._pour(oid, m.drinks["margarita"], st)
    assert calls[-1] == "weight" and st["pour_mode"] == "weight"
    assert w.grams[w.slot_at("pour")] == pytest.approx(95, abs=4)
    # the scale at N switched off in Admin -> timed ml/s pour
    m.scale_enable(3, False)
    w.remove_glass("pour")
    w.place_glass("pour")
    st2 = {}
    m._pour(oid, m.drinks["margarita"], st2)
    assert calls[-1] == "timed" and st2["pour_mode"] == "timed"
    assert w.grams[w.slot_at("pour")] == pytest.approx(95, abs=4)
    m.stop()


def test_weighed_pour_detects_empty_bottle(tmp_path):
    from cocktail.pumps import PourAborted, PumpJob
    m = homed(tmp_path, speed=40.0)
    w = m.hw.world
    w.place_glass("pour")
    sc = m.scale_at("pour")
    m.hw.pumps.flow_ml_s[1] = 0.0
    m.hw.pumps.integrate()
    orig = m.hw.pumps.integrate

    def dry():                                       # pump 1 runs dry: no weight gain at all
        with m.hw.pumps._ilock:
            m.hw.pumps._t = time.monotonic()
    m.hw.pumps.integrate = dry
    with pytest.raises(PourAborted, match="no flow"):
        m.ctrl.run_weighed([PumpJob(1, "vodka", 30, 5.5)], lambda: sc.grams(samples=1))
    m.hw.pumps.integrate = orig
    assert not m.bank.any_on()
    m.stop()


def test_scales_configurable_default_two(tmp_path):
    m = make(tmp_path)
    info = m.scales_info()
    assert [s["pos"] for s in info if s["enabled"]] == [0, 3]               # S (load) and N (pour)
    assert [s["label"] for s in info if s["enabled"]] == ["S", "N"]
    assert m.glass_at("load") is False and m.glass_at("mix") is None        # B isn't weighed
    m.scale_enable(4, True)                                                 # add a cell at B later
    assert m.glass_at("mix") is False
    m.stop()
    m2 = make(tmp_path)                                                     # persisted in the DB
    assert [s["pos"] for s in m2.scales_info() if s["enabled"]] == [0, 3, 4]
    m2.hw.world.place_glass(4)
    m2.scale_tare_pos(4)
    m2.hw.world.grams[m2.hw.world.slot_at(4)] = 100.0
    m2.scale_calibrate_pos(4, 50.0)                                         # pretend 100 sim-g = 50 g
    assert m2.scales_info()[4]["grams"] == pytest.approx(50.0, abs=0.1)
    m2.stop()


def test_estop_cuts_all_motion_and_needs_home(tmp_path):
    m = make(tmp_path, speed=10.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    oid = m.place_order("Ann", "gimlet")["id"]
    wait_for(lambda: m.mixer.spinning, timeout=60, step=0.005)
    m.inputs.estop = True
    wait_for(lambda: m.state == "estop", timeout=5)
    time.sleep(0.2)
    assert not m.bank.any_on() and not m.mixer.spinning and not m.tt.homed
    assert any("M410" in x for x in m.hw.octopus.log)                       # quick-stop went out (emergency path)
    assert m.store.get_order(oid)["status"] == "failed"
    with pytest.raises(InterlockError):
        m.tt.advance(1)
    m.inputs.estop = False
    wait_for(lambda: m.state == "needs_home", timeout=5)
    m.admin_home()
    wait_for(lambda: m.state == "manual" and m.tt.homed and m.mixer.arm == "parked", timeout=15)
    m.exit_manual()
    wait_for(lambda: m.state == "idle" and not m.manual, timeout=15)
    oid2 = m.place_order("Ann", "kamikaze")["id"]
    wait_for(lambda: m.store.get_order(oid2)["status"] == "done", timeout=40)
    m.stop()


def test_admin_soft_estop_and_hard_kill_reconnect(tmp_path):
    m = make(tmp_path, speed=20.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    m.soft_estop(True)
    wait_for(lambda: m.state == "estop", timeout=5)
    m.soft_estop(False)
    wait_for(lambda: m.state == "needs_home", timeout=5)
    m.octopus_send("M112")                               # hard kill: Marlin halts until reset
    assert m.hw.octopus.killed and not m.hw.octopus.connected
    m.octopus_reconnect()                                # (sim: reconnect == pressing the Octopus reset button)
    assert m.hw.octopus.connected and not m.hw.octopus.killed
    m.admin_home()
    wait_for(lambda: m.state == "manual" and m.tt.homed, timeout=15)
    r = m.octopus_send("M114")
    assert any("X:" in x for x in r["reply"])
    m.stop()


def test_db_migrates_v1_schema(tmp_path):
    path = str(tmp_path / "v1.db")
    Store(path).close()
    con = sqlite3.connect(path)
    for col in ("station", "slot", "ice_g", "wait_s"):
        con.execute(f"ALTER TABLE orders DROP COLUMN {col}")
    con.execute("INSERT INTO orders (guest, drink_id, drink_name, status, token, expected_ml, created) "
                "VALUES ('Old','gimlet','Gimlet','pouring','t',90,0)")
    con.commit()
    con.close()
    s = Store(path)
    o = s.get_order(1)
    assert o["status"] == "queued" and o["station"] == "" and "ice_g" in o
    s.close()
