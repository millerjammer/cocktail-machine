"""Cup detection (puck + cup weights) and the spin-station on/off switch."""
import time

from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def order_status(c, oid):
    return c.get(f"/api/orders/{oid}").json()["status"]


def idle(c):
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")


# ------------------------------------------------------------------ cup detection
def test_defaults_are_103g_puck_plus_10g_cup(app_client):
    m = app_client.app.state.machine
    assert m.puck_g == 103.0 and m.cup_min_g == 10.0
    assert m.glass_min_g == 113.0
    cup = app_client.get("/api/admin/status", headers=ADMIN).json()["cup"]
    assert cup["puck_g"] == 103.0 and cup["cup_min_g"] == 10.0 and cup["threshold_g"] == 113.0


def test_empty_puck_is_not_a_cup_but_a_20g_cup_is(app_client):
    """Jim's numbers: puck alone 103 g, puck + empty cup 123 g (cup = 20 g)."""
    c = app_client
    idle(c)
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.hw.world.GLASS_G = 20.0
    m.hw.world.remove_glass("load")
    assert abs(m.scale_at("load").grams() - 103.0) < 0.01
    assert m.glass_at("load") is False             # the empty puck must NOT count as a cup (old threshold: 8 g)
    m.hw.world.place_glass("load")
    assert abs(m.scale_at("load").grams() - 123.0) < 0.01
    assert m.glass_at("load") is True
    assert m.glass_at("pour") is False             # nothing at N: empty puck
    m.hw.world.place_glass("pour")
    assert m.glass_at("pour") is True


def test_drift_tolerance(app_client):
    m = app_client.app.state.machine
    sc = m.scale_at("load")
    m.hw.world.auto_glass = False
    idle(app_client)
    m.hw.world.remove_glass("load")
    sc.offset = 6.0                                 # +/-6 g drift: an empty puck (97..109 g) is still "empty"
    assert m.glass_at("load") is False
    sc.offset = -6.0
    assert m.glass_at("load") is False
    m.hw.world.GLASS_G = 20.0
    m.hw.world.place_glass("load")
    sc.offset = 6.0                                 # and a 20 g cup (117 g) is still seen
    assert m.glass_at("load") is True
    sc.offset = -6.0
    assert m.glass_at("load") is True


def test_cup_settings_api_persist_and_validate(app_client):
    c = app_client
    m = c.app.state.machine
    r = c.post("/api/admin/cup", headers=ADMIN, json={"puck_g": 110, "cup_min_g": 15})
    assert r.status_code == 200 and r.json()["threshold_g"] == 125.0
    assert m.glass_min_g == 125.0
    assert m.store.get_setting("puck_g") == 110 and m.store.get_setting("cup_min_g") == 15
    assert c.post("/api/admin/cup", headers=ADMIN, json={"puck_g": -1}).status_code == 422
    assert c.post("/api/admin/cup", headers=ADMIN, json={"cup_min_g": 0}).status_code == 422
    assert c.post("/api/admin/cup", json={"puck_g": 100}).status_code in (401, 403)


def test_learn_empty_puck_from_scale_and_tare_with_puck(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.hw.world.GLASS_G = 20.0
    m.hw.world.remove_glass("load")
    # Jim tares scale S with the puck on it -> empty puck now reads ~0 and the default 103 g would hide every cup
    assert c.post("/api/admin/scales/0/tare", headers=ADMIN).status_code == 200
    m.hw.world.place_glass("load")
    assert m.glass_at("load") is False
    m.hw.world.remove_glass("load")
    r = c.post("/api/admin/cup", headers=ADMIN, json={"learn_pos": 0})     # "Use as empty puck"
    assert r.status_code == 200 and r.json()["by_pos"] == {"0": 0.0}
    assert m.store.get_setting("puck_g_by_pos") == {"0": 0.0}
    assert m.glass_at("load") is False
    m.hw.world.place_glass("load")
    assert m.glass_at("load") is True
    info = {s["pos"]: s for s in c.get("/api/admin/scales", headers=ADMIN).json()}
    assert info[0]["cup"] is True and info[0]["puck_g"] == 0.0
    # learning on a disabled scale is refused
    assert c.post("/api/admin/cup", headers=ADMIN, json={"learn_pos": 1}).status_code == 400


def test_failure_message_states_measured_vs_expected(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.hw.world.remove_glass("pour")
    st: dict = {}
    m._pour(987654, m.drinks["vodka_sour"], st)
    msg = m.stage[987654]["failed"]
    assert msg.startswith("No cup on the pour station")
    assert "reads 103 g" in msg and "at least 113 g" in msg and "empty puck 103 g" in msg and "cup 10 g" in msg
    # a reading below an empty puck gets the extra hint (scale tared with the puck on it)
    assert "tared with the puck" in m.cup_problem(0.0, "pour", "N")
    assert "no reading" in m.cup_problem(None, "pour", "N")


def test_drink_completes_with_20g_cup(app_client):
    """End to end with Jim's weights: puck 103 g + 20 g cup passes load detection AND the pour-station check."""
    c = app_client
    idle(c)
    c.app.state.machine.hw.world.GLASS_G = 20.0
    oid = c.post("/api/orders", json={"name": "Jim", "drink_id": "margarita"}).json()["id"]
    wait_for(lambda: order_status(c, oid) == "done", timeout=30)
    o = c.get(f"/api/orders/{oid}").json()
    assert not o.get("message", "").startswith("No cup")


def test_old_glass_message_shows_grams(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.hw.world.GLASS_G = 20.0
    m.hw.world.place_glass("load")                  # someone left a cup in the front holder
    oid = c.post("/api/orders", json={"name": "Al", "drink_id": "vodka_sour"}).json()["id"]
    wait_for(lambda: "scale S reads 123 g" in (c.get(f"/api/orders/{oid}").json().get("message") or ""))
    m.hw.world.remove_glass("load")                 # guest clears it; a fresh cup placed afterwards starts the drink
    time.sleep(0.2)
    m.hw.world.place_glass("load")
    wait_for(lambda: order_status(c, oid) in ("in_progress", "ready", "done"), timeout=20)


# ------------------------------------------------------------------ spin station switch
def test_spin_enabled_by_default_and_toggle_persists(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    assert c.get("/api/state").json()["mix"]["enabled"] is True
    assert "mix" in m.stages_for(m.drinks["vodka_sour"])
    r = c.post("/api/admin/spin/enable", headers=ADMIN, json={"enabled": False})
    assert r.status_code == 200 and r.json()["enabled"] is False
    assert c.get("/api/state").json()["mix"]["enabled"] is False
    assert c.get("/api/admin/status", headers=ADMIN).json()["spin"]["enabled"] is False
    assert m.store.get_setting("spin_enabled") is False
    assert "mix" not in m.stages_for(m.drinks["vodka_sour"])
    assert m.mixer.arm == "parked"
    r = c.post("/api/admin/spin/enable", headers=ADMIN, json={"enabled": True})
    assert r.status_code == 200 and m.mixer.enabled and m.store.get_setting("spin_enabled") is True
    assert c.post("/api/admin/spin/enable", json={"enabled": False}).status_code in (401, 403)


def test_setting_survives_restart(tmp_path):
    from cocktail.app import create_app
    from fastapi.testclient import TestClient
    db = str(tmp_path / "persist.db")
    ov = {"sim_speed": 50.0, "admin_pin": "1234"}
    with TestClient(create_app(db_path=db, overrides=ov)) as c:
        assert c.post("/api/admin/spin/enable", headers=ADMIN, json={"enabled": False}).status_code == 200
        assert c.post("/api/admin/cup", headers=ADMIN, json={"puck_g": 99, "cup_min_g": 12}).status_code == 200
    with TestClient(create_app(db_path=db, overrides=ov)) as c:
        m = c.app.state.machine
        assert m.mixer.enabled is False
        assert m.puck_g == 99 and m.cup_min_g == 12


def test_mix_recipe_completes_without_spinning_when_disabled(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    assert c.post("/api/admin/spin/enable", headers=ADMIN, json={"enabled": False}).status_code == 200
    calls = []
    orig = m.mixer.mix
    m.mixer.mix = lambda *a, **k: calls.append(a) or orig(*a, **k)
    oid = c.post("/api/orders", json={"name": "Sam", "drink_id": "vodka_sour"}).json()["id"]
    wait_for(lambda: order_status(c, oid) in ("ready", "done"), timeout=40)
    o = c.get(f"/api/orders/{oid}").json()
    assert "mix" not in o["stages_done"] and "pour" in o["stages_done"]
    wait_for(lambda: order_status(c, oid) == "done", timeout=20)
    assert calls == [] and not m.mixer.spinning


def test_already_planned_mix_stage_is_skipped_when_disabled(app_client):
    c = app_client
    idle(c)
    m = c.app.state.machine
    m.mixer.enabled = False
    st: dict = {}
    m.stage[4242] = st
    m._run_station("mix", 4242) if m.store.get_order(4242) else None     # no such order: guard is a no-op
    oid = c.post("/api/orders", json={"name": "Zed", "drink_id": "margarita"}).json()["id"]
    o = m.store.get_order(oid)
    m.stage[oid] = st
    m._run_station("mix", oid)
    assert st["mix"] is True and "switched off" in m.store.get_order(oid)["message"]
