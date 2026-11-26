"""Unit tests: recipes, planning, pump controller, safety."""
import threading
import time

import pytest

from cocktail.config import load_config, load_recipes, validate_recipes
from cocktail.db import Store
from cocktail.hw import SimPumpBank
from cocktail.machine import Machine, Unavailable
from cocktail.pumps import PourAborted, PumpController, PumpJob
from cocktail.qr import qr_png, wifi_payload


def test_recipes_valid_and_twelve():
    r = load_recipes()
    assert len(r["drinks"]) == 12
    validate_recipes(r)


def test_bad_recipe_rejected():
    with pytest.raises(ValueError):
        validate_recipes({"ingredients": {"a": {}}, "drinks": [{"id": "x", "ingredients": {"b": 10}}]})


def test_every_drink_makeable_with_default_bottles():
    cfg = load_config()
    loaded = {p["ingredient"] for p in cfg["pumps"]}
    for d in load_recipes()["drinks"]:
        assert set(d["ingredients"]) <= loaded, d["id"]


def test_pins_unique_and_safe():
    cfg = load_config()
    pins = [p["gpio"] for p in cfg["pumps"]]
    hw = cfg["hardware"]
    others = [hw["estop_gpio"], hw["stepper_enable_gpio"], hw["servo_gpio"],
              hw["scale"]["dout_gpio"], hw["scale"]["sck_gpio"],
              hw["ice_scale"]["dout_gpio"], hw["ice_scale"]["sck_gpio"], 2, 3]  # 2/3 = I2C to the MCP23017
    for ax in ("turntable", "stir_z"):
        others += [hw[ax]["step_gpio"], hw[ax]["dir_gpio"], hw[ax]["home_gpio"]]
    allp = pins + others
    assert len(set(allp)) == len(allp), sorted(allp)
    # BCM 0-8 default to pull-UP at boot -> a MOSFET or STEP line there could twitch at power-up
    assert all(p > 8 for p in pins)
    assert all(hw[ax]["step_gpio"] > 8 for ax in ("turntable", "stir_z"))
    # ...which is exactly what we want for the active-low stepper ENABLE: drivers stay OFF until we drive it
    assert hw["stepper_enable_gpio"] <= 8
    mcp = list(hw["mcp23017"]["pins"].values())
    assert len(set(mcp)) == len(mcp) and all(0 <= p <= 15 for p in mcp)


def test_recipe_v2_fields():
    for d in load_recipes()["drinks"]:
        assert d["method"] in ("build", "stir")
        assert 0 <= d["ice_g"] <= 400
        if d["method"] == "stir":
            assert 3 <= d["stir_s"] <= 30
    with pytest.raises(ValueError):
        validate_recipes({"ingredients": {"a": {}}, "drinks": [
            {"id": "x", "name": "X", "ingredients": {"a": 10}, "method": "shake"}]})


def test_controller_concurrency_and_volume():
    bank = SimPumpBank({1: 17, 2: 27, 3: 22})
    ctrl = PumpController(bank, concurrency=2, sim_speed=20)
    jobs = [PumpJob(1, "a", 30, 1.5), PumpJob(2, "b", 15, 1.5), PumpJob(3, "c", 15, 1.5)]
    peak = []
    t = threading.Thread(target=lambda: [peak.append(sum(bank._state.values())) or time.sleep(0.005) for _ in range(200)])
    t.start()
    out = ctrl.run(jobs)
    t.join()
    assert max(peak) <= 2
    for j in jobs:
        assert out[j.pump_id] == pytest.approx(j.ml, rel=0.05)
    assert not any(bank._state.values())
    ctrl.close()


def test_estop_aborts_and_all_off():
    bank = SimPumpBank({1: 17})
    flag = {"e": False}
    ctrl = PumpController(bank, sim_speed=1, estop=lambda: flag["e"])
    threading.Timer(0.3, lambda: flag.update(e=True)).start()
    with pytest.raises(PourAborted):
        ctrl.run([PumpJob(1, "a", 30, 1.5)])  # would take 20 s
    assert not bank.is_on(1)
    ctrl.close()


def test_watchdog_forces_pump_off():
    bank = SimPumpBank({1: 17})
    ctrl = PumpController(bank, max_pump_seconds=5, sim_speed=50)
    bank.on(1)  # simulate a bug leaving a pump on
    time.sleep(0.3)  # 0.3 s * 50 = 15 "seconds"
    assert not bank.is_on(1)
    ctrl.close()


def test_plan_and_availability(tmp_path):
    cfg = load_config()
    cfg["machine"]["sim_speed"] = 50
    cfg["machine"]["simulation"] = True
    store = Store(str(tmp_path / "m.db"))
    m = Machine(cfg, load_recipes(), store)
    marg = m.drinks["margarita"]
    jobs = m.plan(marg)
    assert {j.ingredient for j in jobs} == set(marg["ingredients"])
    store.update_pump(4, level_ml=10)  # tequila almost empty
    with pytest.raises(Unavailable):
        m.plan(marg)
    menu = {d["id"]: d for d in m.menu()}
    assert not menu["margarita"]["available"] and menu["daiquiri"]["available"]
    store.update_pump(4, ingredient=None)
    assert "not loaded" in {d["id"]: d for d in m.menu()}["margarita"]["reason"]
    m.stop()


def test_qr():
    assert qr_png("http://x/")[:8] == b"\x89PNG\r\n\x1a\n"
    assert wifi_payload("My;Net", "p:w") == "WIFI:T:WPA;S:My\\;Net;P:p\\:w;;"
