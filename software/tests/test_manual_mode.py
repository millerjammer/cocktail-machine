"""Manual mode: while the host is adjusting the machine nothing automatic runs (no cup checks, no scale reads,
no order advancement), Admin moves never queue (409 busy), and leaving manual mode returns to a known position."""
import threading
import time

from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def _spy(m, monkeypatch):
    calls = []
    monkeypatch.setattr(m, "check_cup", lambda *a, **k: calls.append("check_cup") or {"present": True})
    for sc in m.hw.scales.values():
        orig = sc.read_raw
        monkeypatch.setattr(sc, "read_raw", lambda *a, _o=orig, **k: calls.append("read_raw") or _o(*a, **k))
    return calls


def _state(c):
    return c.get("/healthz").json()["state"]


def test_manual_mode_blocks_the_cycle_and_all_cup_logic(app_client, monkeypatch):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: _state(c) == "idle")
    calls = _spy(m, monkeypatch)
    r = c.post("/api/admin/manual", headers=ADMIN, json={"on": True})
    assert r.status_code == 200 and r.json()["manual"] is True
    wait_for(lambda: _state(c) == "manual")
    assert c.get("/api/state").json()["machine"]["manual"] is True
    # guests can still queue ...
    oid = c.post("/api/orders", json={"name": "Zed", "drink_id": "kamikaze"}).json()["id"]
    # ... and every endpoint the UI polls is quiet: no scale reads, no cup checks
    for _ in range(5):
        c.get("/api/state"); c.get("/api/admin/status", headers=ADMIN); c.get("/healthz")
        assert c.get("/api/admin/scales", headers=ADMIN).status_code == 200      # (live reads are refused in manual mode)
        time.sleep(0.2)
    assert m._cycle() is False                       # the cycle itself refuses to run
    assert c.get(f"/api/orders/{oid}").json()["status"] == "queued"      # nothing advanced
    assert calls == [], calls
    assert _state(c) == "manual"
    # leaving manual mode (table is homed and on a stop here) lets the queue run again
    monkeypatch.undo()                               # (the spies replaced check_cup; the real one is needed to run the order)
    assert c.post("/api/admin/manual", headers=ADMIN, json={"on": False}).status_code == 200
    wait_for(lambda: c.get(f"/api/orders/{oid}").json()["status"] == "done", timeout=40)
    assert m.manual is False


def test_every_admin_motion_enters_manual_and_reads_no_scales(app_client, monkeypatch):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: _state(c) == "idle")
    calls = _spy(m, monkeypatch)
    for path, body in (("/api/admin/turntable/jog", {"degrees": 5}), ("/api/admin/turntable/goto", {"index": 2}),
                       ("/api/admin/turntable/test", {}), ("/api/admin/home", {}),
                       ("/api/admin/turntable/set-home-here", {})):
        wait_for(lambda: not m.maintenance)
        if path.endswith("set-home-here"):
            m.tt.homed = True
        r = c.post(path, headers=ADMIN, json=body)
        assert r.status_code == 200, (path, r.text)
        assert m.manual is True, path
        wait_for(lambda: not m.maintenance and _state(c) == "manual")
    assert calls == [], calls
    # one deliberate Exit: table is off a stop / was jogged, so it re-homes and then resumes
    c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": 3})
    wait_for(lambda: not m.maintenance)
    assert not m.tt.on_stop
    assert c.post("/api/admin/manual", headers=ADMIN, json={"on": False}).status_code == 200
    wait_for(lambda: not m.manual and _state(c) == "idle", timeout=20)
    assert m.tt.homed and m.tt.on_stop and m.mixer.arm == "parked"


def test_second_jog_during_a_move_is_busy_not_queued(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: _state(c) == "idle")
    release = threading.Event()
    entered = threading.Event()
    real = m.home_all

    def slow_home():
        entered.set()
        release.wait(10)
        real()
    m.home_all = slow_home
    try:
        assert c.post("/api/admin/home", headers=ADMIN).status_code == 200
        assert entered.wait(5)
        t0 = time.time()
        for path, body in (("/api/admin/turntable/jog", {"degrees": 5}), ("/api/admin/turntable/jog", {"indexes": 1}),
                           ("/api/admin/turntable/goto", {"index": 1}), ("/api/admin/home", {}),
                           ("/api/admin/turntable/test", {}), ("/api/admin/turntable/set-home-here", {})):
            r = c.post(path, headers=ADMIN, json=body)
            assert r.status_code == 409 and "busy" in r.text.lower(), (path, r.status_code, r.text)
        assert time.time() - t0 < 2.0                 # refused immediately - nothing waited on a lock
        assert c.get("/api/state").json()["machine"]["state"] == "maintenance"
    finally:
        release.set()
        m.home_all = real
    wait_for(lambda: not m.maintenance)
    assert m.manual and _state(c) == "manual"
    x0 = m.tt.x
    assert c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": 5}).status_code == 200
    wait_for(lambda: abs(m.tt.x - (x0 + 5)) < 0.01)  # exactly one jog ran
    wait_for(lambda: not m.maintenance)
    assert abs(m.tt.x - (x0 + 5)) < 0.01


def test_admin_js_binds_once_and_disables_buttons_while_moving(app_client):
    js = app_client.get("/static/admin.js").text
    html = app_client.get("/admin").text
    assert js.count("function start(") == 1 and "if(started) return; started=true;" in js
    assert "const moveAct=" in js and "syncMoveButtons()" in js and "disabled" in js
    assert 'id="manual"' in html and 'id="manual2"' in html
    assert "/api/admin/manual" in js
