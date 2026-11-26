"""v2.2: every Christmas drink <= 90 s from order to ready (single drink, empty queue), express moves."""
import time

import pytest

from conftest import wait_for
from cocktail.config import load_config, load_recipes
from cocktail.db import Store
from cocktail.machine import Machine

TARGET_S = 90.0


def make(tmp_path, speed=30.0, start=True):
    cfg = load_config()
    cfg["machine"].update(simulation=True, sim_speed=speed, sim_glass_place_s=3.0, sim_pickup_s=4.0,
                          max_active_orders_per_guest=0)
    m = Machine(cfg, load_recipes(profile="christmas"), Store(str(tmp_path / "c.db")))
    if start:
        m.start()
    return m


def test_config_is_v22_drive():
    car = load_config()["carousel"]
    spi = car["motor_steps_per_rev"] * car["microsteps"] * car["gear_ratio"] / car["slots"]
    assert car["gear_ratio"] == 13.5 and spi == 3600          # 270T GT2 ring / 20T pulley, 1/8 step
    assert car["index_speed_sps"] <= 8000                     # lgpio tx_pulse comfort zone
    stir = load_config()["stir"]
    assert stir["speed_mm_s"] * stir["steps_per_mm"] <= 8000


def test_model_latency_every_christmas_drink_under_90s(tmp_path):
    m = make(tmp_path, start=False)
    lat = {d["id"]: m.drink_cost_s(d)["latency"] for d in m.recipes["drinks"]}
    assert len(lat) >= 15
    slow = {k: round(v) for k, v in lat.items() if v > TARGET_S - 10}      # keep a 10 s margin in the model
    assert not slow, slow
    m.stop()


def test_express_move_skips_unused_stations(tmp_path):
    m = make(tmp_path)
    wait_for(lambda: m.state == "idle", timeout=15)
    moves = []
    orig = m.tt.advance
    m.tt.advance = lambda k=1: (moves.append(k), orig(k))[1]
    oid = m.place_order("Ann", "poinsettia")["id"]           # wine + pom, no ice, no stir
    wait_for(lambda: m.store.get_order(oid)["status"] in ("ready", "done"), timeout=30)
    m.stop()
    assert moves == [3, 3], moves                            # A -> pour (skips ice), pour -> A (skips stir)


@pytest.mark.parametrize("drink", ["frosty_mulled_wine", "yule_log_old_fashioned"])
def test_sim_latency_slowest_drinks_under_90s(tmp_path, drink):
    m = make(tmp_path)
    wait_for(lambda: m.state == "idle", timeout=15)
    t0 = time.time()
    oid = m.place_order("Ann", drink)["id"]
    wait_for(lambda: m.store.get_order(oid)["status"] in ("ready", "done"), timeout=TARGET_S / m.sim_speed + 20, step=0.01)
    machine_s = (time.time() - t0) * m.sim_speed
    m.stop()
    assert machine_s <= TARGET_S, machine_s
