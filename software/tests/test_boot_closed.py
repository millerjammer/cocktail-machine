"""Boot: the bar is CLOSED, nothing homes by itself, and the table position is ASSUMED to be stop 0 until the admin
opens the bar and/or presses Home."""
import time

import pytest

from conftest import wait_for
from cocktail.config import load_config, load_recipes
from cocktail.db import Store
from cocktail.machine import Machine

pytestmark = pytest.mark.boot_closed
ADMIN = {"X-Admin-Pin": "1234"}


def make(tmp_path, **mcfg):
    cfg = load_config()
    cfg["machine"].update(simulation=True, sim_speed=40.0, glass_settle_s=0.5, **mcfg)
    return Machine(cfg, load_recipes(profile="classic"), Store(str(tmp_path / "c.db")))


def g28s(m):
    return [c for c in m.hw.fake_marlin.history if c.startswith("G28")]


def test_config_default_is_no_auto_home():
    assert load_config()["machine"]["auto_home"] is False


def test_boot_is_closed_assumed_home_and_no_g28(tmp_path):
    m = make(tmp_path)
    m.start()
    try:
        wait_for(lambda: m.state == "paused", timeout=10)
        assert m.paused is True
        assert m.tt.homed and m.tt.index == 0 and m.tt.on_stop
        assert m.tt.x == pytest.approx(m.tt.stop_angle(0))
        assert m.position_assumed is True
        assert m.mixer.arm == "parked"
        assert m.snapshot()["carousel"]["position_assumed"] is True
        time.sleep(1.0)
        assert g28s(m) == []                                   # nothing homed by itself
        assert m.state == "paused"
        h = m.hw.fake_marlin.history
        assert any(c.startswith("G92 X") for c in h)            # Marlin told where we assume it is
        assert any(c.startswith("M92 X") for c in h)            # units still configured on connect
        oid = m.place_order("Ann", "gimlet")["id"]             # guests can still queue while closed
        time.sleep(1.5)
        assert m.store.get_order(oid)["status"] == "queued"
    finally:
        m.stop()


def test_resume_runs_an_order_without_homing(tmp_path):
    m = make(tmp_path)
    m.start()
    try:
        wait_for(lambda: m.state == "paused", timeout=10)
        oid = m.place_order("Ann", "gimlet")["id"]
        m.set_paused(False)                                    # admin presses Resume bar: no homing
        wait_for(lambda: m.store.get_order(oid)["status"] == "done", timeout=60)
        assert g28s(m) == []
        assert m.position_assumed is True                      # still only assumed until Home is pressed
        m.admin_home()                                         # optional real home
        wait_for(lambda: not m.maintenance and not m.position_assumed, timeout=20)
        assert len(g28s(m)) == 1
    finally:
        m.stop()


def test_boot_is_closed_even_if_the_last_session_left_it_open(tmp_path):
    m = make(tmp_path)
    m.store.set_setting("paused", False)
    m.start()
    try:
        wait_for(lambda: m.state == "paused", timeout=10)
        assert m.paused
    finally:
        m.stop()


def test_jog_works_after_boot_without_homing(tmp_path):
    m = make(tmp_path)
    m.start()
    try:
        wait_for(lambda: m.state == "paused", timeout=10)
        x0 = m.tt.x
        m.admin_jog(degrees=5)
        wait_for(lambda: abs(m.tt.x - (x0 + 5)) < 0.01, timeout=10)
        assert g28s(m) == []
    finally:
        m.stop()


def test_estop_still_requires_home(tmp_path):
    m = make(tmp_path)
    m.start()
    try:
        wait_for(lambda: m.state == "paused", timeout=10)
        m.inputs.estop = True
        wait_for(lambda: m.state == "estop", timeout=5)
        m.inputs.estop = False
        wait_for(lambda: m.state == "needs_home", timeout=5)
        assert not m.tt.homed
    finally:
        m.stop()
