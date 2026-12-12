"""Out-of-order serving: a guest who isn't at the machine never blocks the guests behind them."""
import time

from conftest import wait_for
from test_carousel import make

ADMIN = {"X-Admin-Pin": "1234"}


def status(m, oid):
    return m.store.get_order(oid)["status"]


def order(m, name, drink="kamikaze"):
    o = m.place_order(name, drink)
    return o["id"], o["token"]


def test_a_no_show_head_does_not_block_a_guest_who_is_here(tmp_path, monkeypatch):
    m = make(tmp_path, speed=40.0, start=True, glass_wait_timeout_s=100000)
    try:
        wait_for(lambda: m.state == "idle", timeout=15)
        m.hw.world.auto_glass = False                       # nobody places a cup by themselves
        checks = []
        orig = m.check_cup
        monkeypatch.setattr(m, "check_cup", lambda st, *a, **k: (checks.append(st), orig(st, *a, **k))[1])
        a, ta = order(m, "Ann")                             # head of the line - never turns up
        b, tb = order(m, "Bob")
        wait_for(lambda: status(m, a) == "waiting_glass", timeout=10)
        assert status(m, b) == "queued"
        assert m.guest_go(b, tb)                            # Bob taps "I'm here"
        wait_for(lambda: status(m, b) == "waiting_glass", timeout=10)
        assert status(m, a) == "queued"                     # Ann keeps her place (she is not missed)
        assert "serving a guest who is ready" in m.store.get_order(a)["message"].lower()
        time.sleep(1.5)                                     # (the machine first checks the holder is empty)
        m.hw.world.place_glass("load")                      # Bob puts his cup down
        wait_for(lambda: status(m, b) in ("in_progress", "ready", "done"), timeout=15)
        wait_for(lambda: status(m, b) == "ready", timeout=40)       # Bob served while Ann is still away
        assert status(m, a) in ("queued", "waiting_glass")
        m.hw.world.remove_glass("load")                     # Bob takes his drink
        wait_for(lambda: status(m, b) == "done", timeout=30)
        # Ann shows up later and is served, in her turn
        wait_for(lambda: status(m, a) == "waiting_glass", timeout=20)
        time.sleep(1.5)
        m.hw.world.place_glass("load")
        wait_for(lambda: status(m, a) in ("ready", "done"), timeout=60)
        assert set(checks) <= {"load", "pour"}, checks      # cup checks only at load / pour (pickup uses the load scale)
    finally:
        m.stop()


def test_nobody_ready_means_line_order_and_no_show_is_missed_after_the_timeout(tmp_path):
    m = make(tmp_path, speed=40.0, start=True, glass_wait_timeout_s=40)
    try:
        wait_for(lambda: m.state == "idle", timeout=15)
        m.hw.world.auto_glass = False
        a, _ = order(m, "Ann")
        b, _ = order(m, "Bob")
        wait_for(lambda: status(m, a) == "waiting_glass", timeout=10)
        assert status(m, b) == "queued"                     # nobody is ready: strict line order, Ann is first
        wait_for(lambda: status(m, a) == "missed", timeout=15)       # the existing timeout still applies
        wait_for(lambda: status(m, b) == "waiting_glass", timeout=10)
    finally:
        m.stop()


def test_ready_guests_are_listed_first_and_nothing_runs_while_closed_or_manual(tmp_path):
    m = make(tmp_path, speed=40.0, start=True)
    try:
        wait_for(lambda: m.state == "idle", timeout=15)
        m.hw.world.auto_glass = False
        m.set_paused(True)                                  # closed bar
        wait_for(lambda: m.state == "paused", timeout=5)
        a, _ = order(m, "Ann"); b, tb = order(m, "Bob"); c, tc = order(m, "Cy")
        assert m.guest_go(c, tc)                            # Cy and Bob tap "I'm here" (Cy first)
        assert m.guest_go(b, tb)
        q = {x["id"]: x for x in m.snapshot()["queue"]}
        assert [x["id"] for x in m.snapshot()["queue"]] == [c, b, a] or [x["id"] for x in m.snapshot()["queue"]] == [b, c, a]
        assert q[a]["position"] == 3 and q[a]["here"] is False and q[b]["here"] and q[c]["here"]
        assert {q[b]["position"], q[c]["position"]} == {1, 2}
        time.sleep(1.0)
        assert all(status(m, i) == "queued" for i in (a, b, c))      # closed: nothing was prompted or started
        m.set_paused(False)
        m.set_manual(True)                                  # manual mode: still nothing runs
        time.sleep(1.0)
        assert all(status(m, i) == "queued" for i in (a, b, c))
        m.exit_manual()
        wait_for(lambda: status(m, b) == "waiting_glass", timeout=15)     # the first ready guest in line goes first (Bob < Cy)
        assert status(m, a) == "queued"
    finally:
        m.stop()


def test_go_on_a_queued_order_over_http(app_client):
    c = app_client
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.set_paused(True)
    wait_for(lambda: c.get("/healthz").json()["state"] == "paused")
    o1 = c.post("/api/orders", json={"name": "Ann", "drink_id": "kamikaze"}).json()
    o2 = c.post("/api/orders", json={"name": "Bob", "drink_id": "kamikaze"}).json()
    assert c.post(f"/api/orders/{o2['id']}/go", json={"token": "wrong"}).status_code == 409
    assert c.post(f"/api/orders/{o2['id']}/go", json={"token": o2["token"]}).status_code == 200
    q = c.get("/api/state").json()["queue"]
    assert [x["id"] for x in q] == [o2["id"], o1["id"]] and q[0]["here"] and not q[1]["here"] and q[0]["position"] == 1
    assert c.post(f"/api/orders/{o2['id']}/cancel", json={"token": o2["token"]}).status_code == 200
    assert m.pick_next()["id"] == o1["id"]                # a cancelled guest's tap is forgotten
