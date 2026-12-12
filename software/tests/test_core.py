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
    assert len(r["drinks"]) == 13
    validate_recipes(r)


def test_bad_recipe_rejected():
    with pytest.raises(ValueError):
        validate_recipes({"ingredients": {"a": {}}, "drinks": [{"id": "x", "ingredients": {"b": 10}}]})


def test_every_drink_makeable_with_default_bottles():
    cfg = load_config()
    loaded = {p["ingredient"] for p in cfg["pumps"]}
    for d in load_recipes()["drinks"]:
        if d.get("optional_bottle"):          # Water: loaded on demand (Admin -> Pumps), not part of the default bottles
            continue
        assert set(d["ingredients"]) <= loaded, d["id"]


def test_pins_unique_and_safe():
    """v25.2: pumps on PCA9685 channels / expander pins (unique, 0-15); HX711 Pi pins unique and clear of I2C (2/3) and the e-stop."""
    from cocktail.hw import pump_outputs
    cfg = load_config()
    outs = pump_outputs(cfg)
    assert len(outs) == 8 and len(set(outs.values())) == 8
    for spec in outs.values():
        kind, _, arg = spec.partition(":")
        assert kind in ("mcp", "pcf", "gpio", "fan", "pca", "m42"), spec
        if kind in ("mcp", "pcf", "pca"):
            assert 0 <= int(arg) <= 15
    hw = cfg["hardware"]
    exp = hw["expander"]
    exp_pins = [int(o.split(":")[1]) for o in outs.values() if o.startswith("mcp:")]
    exp_pins += [exp[k] for k in ("button_pin", "led_pin") if exp.get(k) is not None]
    assert len(set(exp_pins)) == len(exp_pins)
    pca = [int(o.split(":")[1]) for o in outs.values() if o.startswith("pca:")]
    srv = [s["channel"] for s in hw["servos"].values() if s.get("controller") == "pca9685"]
    assert len(set(pca + srv)) == len(pca + srv), "PCA9685 channel used twice"
    pi = [2, 3] + ([hw["estop_gpio"]] if hw.get("estop_gpio") is not None else [])
    for sc in hw["scales"]:
        pi += [sc["dout_gpio"], sc["sck_gpio"]]
    assert len(set(pi)) == len(pi), sorted(pi)
    assert {s["pos"] for s in hw["scales"]} == set(range(6))


def test_recipe_v2_fields():
    for d in load_recipes()["drinks"]:
        assert d["method"] in ("build", "mix")
        assert 0 <= d["ice_g"] <= 400
        if d["method"] == "mix":
            assert 3 <= d["mix_s"] <= 30
    # v22 recipes still load: "stir" -> spin-mix, stir_s -> mix_s
    old = {"ingredients": {"a": {}}, "drinks": [{"id": "x", "name": "X", "ingredients": {"a": 10},
                                                "method": "stir", "stir_s": 8}]}
    validate_recipes(old)
    assert old["drinks"][0]["method"] == "mix" and old["drinks"][0]["mix_s"] == 8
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
