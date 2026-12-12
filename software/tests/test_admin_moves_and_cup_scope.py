"""Admin turntable moves: no scale reads, park the arm only when needed, 5 degree jog buttons; cup checks only at S/N."""
import logging
import time

from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def idle(c):
    wait_for(lambda: not c.app.state.machine.maintenance and c.get("/healthz").json()["state"] in ("idle", "needs_home", "manual"))


def test_admin_moves_never_read_the_scales(app_client, monkeypatch):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    calls = []
    monkeypatch.setattr(m, "check_cup", lambda *a, **k: calls.append(("check_cup", a)) or {"present": True})
    for sc in m.hw.scales.values():
        orig = sc.read_raw
        monkeypatch.setattr(sc, "read_raw", lambda *a, _o=orig, **k: calls.append(("read_raw", a)) or _o(*a, **k))
    for path, body in (("/api/admin/turntable/jog", {"degrees": 5}), ("/api/admin/turntable/jog", {"degrees": -5}),
                       ("/api/admin/turntable/jog", {"steps": 160}), ("/api/admin/turntable/jog", {"indexes": 1}),
                       ("/api/admin/turntable/goto", {"index": 3}), ("/api/admin/home", {})):
        idle(c)
        assert c.post(path, headers=ADMIN, json=body).status_code == 200, path
        time.sleep(0.2)
        idle(c)
    assert calls == [], calls


def test_five_degree_jog_buttons_move_the_table(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    html = c.get("/admin").text
    js = c.get("/static/admin.js").text
    assert 'data-jog-d="5"' in html and 'data-jog-d="-5"' in html
    assert 'jog",{degrees:+b.dataset.jogD}' in js
    x0 = m.tt.x
    assert c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": 5}).status_code == 200
    wait_for(lambda: abs(m.tt.x - (x0 + 5)) < 0.01)
    idle(c)
    assert c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": -5}).status_code == 200
    wait_for(lambda: abs(m.tt.x - x0) < 0.01)


def test_jog_after_estop_parks_the_arm_instead_of_failing(app_client):
    """After an e-stop the arm is 'unknown'; a degree jog used to fail with 'spin arm not parked'."""
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.hw.inputs.estop = True
    wait_for(lambda: m.state == "estop")
    m.hw.inputs.estop = False
    c.post("/api/admin/estop", headers=ADMIN, json={"on": False})
    wait_for(lambda: m.state == "needs_home")
    assert m.mixer.arm != "parked"
    x0 = m.tt.x
    n_alerts = len(m.alerts)
    assert c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": 5}).status_code == 200
    wait_for(lambda: abs(m.tt.x - (x0 + 5)) < 0.01)
    idle(c)
    assert m.mixer.arm == "parked"
    assert not any("spin arm not parked" in a for a in m.alerts[n_alerts:])


def test_park_is_skipped_when_arm_already_parked(app_client, monkeypatch):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    assert m.mixer.arm == "parked"
    parks = []
    orig = m.mixer.park
    monkeypatch.setattr(m.mixer, "park", lambda: (parks.append(1), orig())[1])
    c.post("/api/admin/home", headers=ADMIN)
    time.sleep(0.2)
    idle(c)
    assert parks == []
    m.mixer.arm = "unknown"
    c.post("/api/admin/home", headers=ADMIN)
    time.sleep(0.2)
    idle(c)
    assert parks == [1] and m.mixer.arm == "parked" and m.tt.homed


def test_home_phase_timings_logged_when_debug_on(app_client, caplog):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.set_debug(True)
    with caplog.at_level(logging.DEBUG, logger="cocktail"):
        c.post("/api/admin/home", headers=ADMIN)
        time.sleep(0.2)
        idle(c)
    assert "HOME phase park spin arm (already parked, skipped)" in caplog.text
    assert "HOME phase G28 + move to station 1 took" in caplog.text
    assert "HOME phase total took" in caplog.text


def test_settled_cup_check_only_at_load_and_pour(app_client):
    from test_cup_wait_debug_home import use_fake
    m = app_client.app.state.machine
    for pos in (1, 2, 4, 5):
        fake = use_fake(m, pos, [200, 200, 200, 200])
        t0 = time.monotonic()
        r = m.check_cup(pos)
        assert r["present"] is None and fake.reads == 0 and time.monotonic() - t0 < 0.2
    fake = use_fake(m, 3, [123, 123, 123])
    assert m.check_cup("pour", "N")["present"] is True and fake.reads > 0
