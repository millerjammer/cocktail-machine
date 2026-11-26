"""v2 tests: interlocks, homing, ice metering / jam recovery, stir, pipelining scheduler, e-stop."""
import sqlite3
import threading
import time

import pytest

from conftest import wait_for
from cocktail.carousel import InterlockError
from cocktail.config import load_config, load_recipes
from cocktail.db import Store
from cocktail.machine import Machine
from cocktail.pumps import PourAborted, PumpJob


def make(tmp_path, speed=40.0, start=False, **mcfg):
    cfg = load_config()
    cfg["machine"].update(simulation=True, sim_speed=speed, glass_settle_s=0.5, **mcfg)
    m = Machine(cfg, load_recipes(), Store(str(tmp_path / "c.db")))
    if start:
        m.start()
    return m


def test_rotation_requires_homing(tmp_path):
    m = make(tmp_path)
    with pytest.raises(InterlockError, match="not homed"):
        m.tt.advance(1)
    assert m.il.station_blocker() == "turntable not aligned"
    m.home_all()
    assert m.tt.homed and m.stirrer.is_up and m.tt.index == 0 and m.il.station_blocker() is None
    m.tt.advance(1)
    assert m.tt.index == 1 and m.hw.turntable.position == m.tt.steps_per_index
    m.stop()


def test_no_rotation_while_stirrer_down_or_pump_on(tmp_path):
    m = make(tmp_path)
    m.home_all()
    m.stirrer._move_to(120)                         # spoon in a glass
    with pytest.raises(InterlockError, match="stir spoon"):
        m.tt.advance(1)
    m.stirrer._move_to(0)
    m.bank.on(3)                                    # pump pouring
    with pytest.raises(InterlockError, match="pump running"):
        m.tt.advance(1)
    m.bank.all_off()
    m.hw.ice_motor.forward()                        # auger running
    with pytest.raises(InterlockError, match="ice auger"):
        m.tt.advance(1)
    m.hw.ice_motor.stop()
    m.stirrer._move_to(120)
    m.hw.stir_motor.on()                            # spinning with the spoon in a glass
    with pytest.raises(InterlockError, match="stir motor"):
        m.tt.advance(1)
    m.hw.stir_motor.off()
    m.stirrer._move_to(0)
    m.tt.advance(1)                                 # all clear -> moves
    assert m.tt.index == 1
    # v2.2: the spoon rinsing in the cup (above every glass) does not hold the table
    m.stirrer._move_to(float(m.cfg["stir"]["rinse_depth_mm"]))
    m.hw.stir_motor.on()
    assert m.stirrer.clear_of_table
    m.tt.advance(1)
    assert m.tt.index == 2
    m.hw.stir_motor.off()
    m.stirrer._move_to(0)
    m.stop()


def test_no_lowering_or_pouring_while_turntable_moves(tmp_path):
    m = make(tmp_path, speed=1.0)                   # real-time: one index takes ~1.6 s
    m.home_all()
    t = threading.Thread(target=m.tt.advance, args=(1,))
    t.start()
    wait_for(lambda: m.tt.moving, timeout=2, step=0.005)
    with pytest.raises(InterlockError, match="moving"):
        m.stirrer._move_to(150)
    with pytest.raises(PourAborted):
        m.ctrl.run([PumpJob(1, "x", 5, 1.5)])
    with pytest.raises(InterlockError):
        m.ice.dispense(50)
    assert not m.bank.any_on() and m.stirrer.is_up
    t.join()
    assert m.tt.aligned
    m.stop()


def test_ice_meters_by_weight(tmp_path):
    m = make(tmp_path)
    m.home_all()
    w = m.hw.world
    w.place_glass("ice")
    got, msg = m.ice.dispense(100)
    assert msg == "" and 85 <= got <= 110, got
    assert w.grams[w.slot_at("ice")] == pytest.approx(got, abs=6)
    assert m.hw.ice_motor.state == "stop"
    m.stop()


def test_ice_jam_reverse_and_retry_recovers(tmp_path):
    m = make(tmp_path)
    m.home_all()
    m.hw.world.place_glass("ice")
    m.hw.world.ice_jam_pulses = 2                   # first 2 forward pulses move nothing
    got, msg = m.ice.dispense(80)
    assert msg == "" and got >= 65, (got, msg)
    assert m.ice.jams == 1 and m.ice.fault is None
    m.stop()


def test_ice_persistent_jam_faults_safely(tmp_path):
    m = make(tmp_path)
    m.home_all()
    m.hw.world.place_glass("ice")
    m.hw.world.ice_jam_pulses = 999
    got, msg = m.ice.dispense(80)
    assert msg == "ice jam" and m.ice.fault == "ice jam" and got < 5
    assert m.ice.jams == int(m.cfg["ice"]["retries"])
    assert m.hw.ice_motor.state == "stop"
    m.stop()


def test_out_of_ice(tmp_path):
    m = make(tmp_path)
    m.home_all()
    m.hw.world.place_glass("ice")
    m.hw.world.hopper_g = 20
    got, msg = m.ice.dispense(80)
    assert msg == "out of ice" and m.ice.fault == "out of ice"
    m.stop()


def test_stir_cycle_lowers_spins_raises_rinses(tmp_path):
    m = make(tmp_path)
    m.home_all()
    seen = {"max_z": 0.0, "spun_down": False, "rinsed": False}
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            seen["max_z"] = max(seen["max_z"], m.stirrer.z_mm)
            if m.hw.stir_motor.value and m.stirrer.z_mm > 150:
                seen["spun_down"] = True
            if m.hw.rinse_pump.value:
                seen["rinsed"] = True
            time.sleep(0.001)
    t = threading.Thread(target=watch)
    t.start()
    assert m.stirrer.stir(12) == ""
    assert m.stirrer.clear_of_table               # v2.2: returns as soon as the spoon is up; rinse runs on
    m.stirrer.wait_rinse()
    stop.set()
    t.join()
    assert seen["max_z"] == pytest.approx(m.cfg["stir"]["stir_depth_mm"], abs=0.5) and seen["spun_down"]
    assert m.stirrer.is_up and not m.hw.stir_motor.value and not m.hw.rinse_pump.value and seen["rinsed"]
    m.stop()


def test_scheduler_pipelines_three_drinks(tmp_path):
    m = make(tmp_path, speed=30.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    orders = [m.place_order(g, d)["id"] for g, d in
              (("Ann", "cosmopolitan"), ("Bob", "margarita"), ("Cy", "daiquiri"))]
    max_busy, max_inflight, rotations_while_busy = 0, 0, 0
    seen_station = {i: set() for i in orders}
    t0 = time.time()
    while time.time() - t0 < 60:
        busy = [s for s in ("ice", "pour", "stir") if m.station_busy[s]]
        max_busy = max(max_busy, len(busy))
        if m.tt.moving and (m.bank.any_on() or not m.stirrer.clear_of_table or m.hw.ice_motor.state != "stop"):
            rotations_while_busy += 1
        snap = m.snapshot()
        inflight = [q for q in snap["queue"] if q["status"] == "in_progress"]
        max_inflight = max(max_inflight, len(inflight))
        for q in snap["queue"]:
            if q["id"] in seen_station:
                seen_station[q["id"]].add(q["station"])
        if all(m.store.get_order(i)["status"] == "done" for i in orders):
            break
        time.sleep(0.01)
    final = [m.store.get_order(i) for i in orders]
    m.stop()
    assert [o["status"] for o in final] == ["done"] * 3, [(o["status"], o["message"]) for o in final]
    assert max_busy >= 2, "stations never worked on two glasses at once"
    assert max_inflight == 3
    assert rotations_while_busy == 0
    assert {"ice", "pour", "stir"} <= seen_station[orders[0]]         # cosmo: stirred
    assert "stir" not in seen_station[orders[1]]                       # margarita: built
    assert all(o["ice_g"] and o["ice_g"] > 70 for o in final)
    assert all(o["measured_g"] and o["measured_g"] > 60 for o in final)
    assert final[0]["finished"] <= final[1]["finished"] <= final[2]["finished"]  # FIFO out


def test_estop_cuts_all_motion_and_needs_home(tmp_path):
    m = make(tmp_path, speed=10.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    oid = m.place_order("Ann", "gimlet")["id"]
    wait_for(lambda: m.station_busy["stir"] and m.stirrer.z_mm > 100, timeout=40, step=0.005)
    m.inputs.estop = True
    wait_for(lambda: m.state == "estop", timeout=5)
    time.sleep(0.2)
    assert not m.hw.stir_motor.value and not m.bank.any_on() and m.hw.ice_motor.state == "stop"
    assert not m.hw.stepper_enable.value and not m.tt.homed and not m.stirrer.z_homed
    assert m.store.get_order(oid)["status"] == "failed"
    with pytest.raises(InterlockError):
        m.tt.advance(1)
    m.inputs.estop = False
    wait_for(lambda: m.state == "needs_home", timeout=5)
    m.admin_home()
    wait_for(lambda: m.state == "idle" and m.tt.homed and m.stirrer.is_up, timeout=10)
    oid2 = m.place_order("Ann", "kamikaze")["id"]
    wait_for(lambda: m.store.get_order(oid2)["status"] == "done", timeout=40)
    m.stop()


def test_ice_jam_during_service_still_serves_drink(tmp_path):
    m = make(tmp_path, speed=30.0, start=True)
    wait_for(lambda: m.state == "idle", timeout=10)
    m.hw.world.ice_jam_pulses = 999
    oid = m.place_order("Dee", "kamikaze")["id"]
    wait_for(lambda: m.store.get_order(oid)["status"] == "done", timeout=40)
    o = m.store.get_order(oid)
    assert o["measured_g"] > 60 and (o["ice_g"] or 0) < 10
    assert any("Ice station" in a for a in m.alerts)
    assert {d["id"]: d for d in m.menu()}["kamikaze"]["no_ice"] is True   # menu warns: no ice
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
