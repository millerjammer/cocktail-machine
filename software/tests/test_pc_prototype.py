"""PC-prototype features: simulator API, queue policies, wait estimates, LAN-IP detection."""
import pytest
from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def sim(c, action, **kw):
    r = c.post("/api/sim/action", json={"action": action, **kw}, headers=ADMIN)
    assert r.status_code == 200, r.text
    return r.json()


def test_sim_page_and_state(app_client):
    c = app_client
    r = c.get("/sim")
    assert r.status_code == 200 and "sim.js" in r.text
    assert c.get("/static/sim.js").status_code == 200
    s = c.get("/api/sim/state").json()
    assert s["turntable"]["n"] == 6 and len(s["slots"]) == 6
    assert s["turntable"]["stations"] == {"load": 0, "pour": 3, "mix": 4}
    assert s["turntable"]["labels"] == ["S", "D", "A", "N", "B", "C"]
    assert s["pumps"] and {"level_ml", "capacity_ml", "on"} <= set(s["pumps"][0])
    assert set(s["scales"]) == {0, 3} or set(s["scales"]) == {"0", "3"}       # 2 weighed stations by default
    assert s["mix"]["arm"] in ("unknown", "parked") and "throughput" in s and "wait" in s


def test_sim_actions_need_pin(app_client):
    c = app_client
    assert c.post("/api/sim/action", json={"action": "estop", "on": True}).status_code == 401
    assert c.post("/api/sim/action", json={"action": "estop", "on": True},
                  headers={"X-Admin-Pin": "0000"}).status_code == 401
    assert c.post("/api/sim/action", json={"action": "selfdestruct"}, headers=ADMIN).status_code == 422


def test_sim_speed_control(app_client):
    c = app_client
    sim(c, "speed", value=3)
    assert c.get("/api/sim/state").json()["speed"] == 3
    sim(c, "speed", value=1000)                    # clamped
    assert c.get("/api/sim/state").json()["speed"] <= 50


def test_manual_glass_place_and_remove(app_client):
    c = app_client
    sim(c, "auto_guests", on=False)
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")

    def front_glass():
        s = c.get("/api/sim/state").json()
        front = [x for x in s["slots"] if (x["slot"] + s["turntable"]["index"]) % 6 == 0]
        return front[0]["glass"]
    if front_glass():
        sim(c, "remove_glass")
    sim(c, "place_glass")
    assert front_glass()
    assert c.post("/api/sim/action", json={"action": "place_glass"}, headers=ADMIN).status_code == 409
    sim(c, "remove_glass")
    assert not front_glass()


def test_estop_and_octopus_unplug_recovery(app_client):
    c = app_client
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    sim(c, "estop", on=True)
    wait_for(lambda: c.get("/api/sim/state").json()["estop"])
    wait_for(lambda: c.get("/healthz").json()["state"] == "estop")
    sim(c, "estop", on=False)
    wait_for(lambda: not c.get("/api/sim/state").json()["estop"])
    sim(c, "home")
    wait_for(lambda: c.get("/healthz").json()["state"] == "manual", timeout=20)
    assert c.post("/api/admin/manual", headers=ADMIN, json={"on": False}).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle", timeout=20)
    sim(c, "octopus_unplug")                       # USB pulled: the loop notices; nothing re-homes by itself any more
    wait_for(lambda: c.get("/healthz").json()["state"] == "needs_home", timeout=20)
    assert not c.get("/api/state").json()["octopus"]["connected"]
    assert c.post("/api/admin/home", headers=ADMIN).status_code == 200      # the admin presses Home: reconnect + G28
    wait_for(lambda: c.get("/api/state").json()["octopus"]["connected"]
             and c.get("/healthz").json()["state"] == "manual", timeout=20)


def test_empty_bottle_makes_drink_unavailable(app_client):
    c = app_client
    menu = c.get("/api/menu").json()["drinks"]
    pumps = c.get("/api/sim/state").json()["pumps"]
    assert c.post("/api/sim/action", json={"action": "empty_bottle"}, headers=ADMIN).status_code == 400
    for p in pumps:
        sim(c, "empty_bottle", pump=p["id"])
    after = c.get("/api/menu").json()["drinks"]
    assert sum(d["available"] for d in after) < sum(d["available"] for d in menu)
    sim(c, "refill_bottles")
    assert sum(d["available"] for d in c.get("/api/menu").json()["drinks"]) == sum(d["available"] for d in menu)


def test_random_orders_and_pause(app_client):
    c = app_client
    sim(c, "pause")
    out = sim(c, "random_orders", value=5)
    assert out["placed"] == 5
    assert len(c.get("/api/state").json()["queue"]) == 5
    sim(c, "resume")


def test_per_guest_limit_by_name_and_device(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    ok = lambda n, cl: c.post("/api/orders", json={"name": n, "drink_id": "daiquiri", "client": cl})
    assert ok("Ann", "dev-a").status_code == 200
    assert ok("Ann", "dev-a").status_code == 200
    r = ok("Ann", "dev-a")
    assert r.status_code in (400, 409, 429) and "already" in r.text
    assert ok("ANN", "dev-z").status_code != 200        # same name, other phone
    assert ok("Annie", "dev-a").status_code != 200      # renamed, same phone
    assert ok("Bob", "dev-b").status_code == 200


def test_order_response_and_wait_estimates(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    etas = []
    for i, n in enumerate("ABCD"):
        r = c.post("/api/orders", json={"name": n, "drink_id": "daiquiri", "client": n}).json()
        assert r["position"] == i + 1 and r["eta_s"] >= 0
        etas.append(r["eta_s"])
    assert etas == sorted(etas) and etas[-1] > etas[0]
    w = c.get("/api/wait").json()
    assert w["queue_len"] == 4 and w["eta_s"] >= etas[-1] * 0.5
    assert len(w["quick"]) == 3 and w["max_active_per_guest"] == 2
    assert {"busy", "batch_hint", "eta_machine_s", "sim_speed"} <= set(w)
    q = c.get("/api/state").json()["queue"]
    assert all("eta_s" in x for x in q)
    t = c.get("/api/throughput").json()
    assert 20 < t["menu_drinks_per_hour"] < 300
    assert "throughput" in c.get("/api/admin/status", headers=ADMIN).json()


def test_batch_hint_when_many_same_drink(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    for i in range(5):
        c.post("/api/orders", json={"name": f"G{i}", "drink_id": "margarita", "client": f"c{i}"})
    hints = c.get("/api/wait").json()["batch_hint"]
    assert any(h.startswith("5x") and "margarita" in h.lower() for h in hints), hints


def test_lan_ip_detection(monkeypatch):
    from cocktail import config
    ips = config.lan_ips()
    assert all(not ip.startswith("127.") for ip in ips)
    monkeypatch.setenv("COCKTAIL_HOST_IP", "192.168.50.7")
    assert config.local_ip() == "192.168.50.7"
    cfg = {"machine": {"port": 8000}}
    assert config.public_url(cfg) == "http://192.168.50.7:8000"
    monkeypatch.setenv("COCKTAIL_PUBLIC_URL", "http://bar.local/")
    assert config.public_url(cfg) == "http://bar.local"
    assert config._ip_rank("192.168.1.5") < config._ip_rank("172.17.0.1") < config._ip_rank("127.0.0.1")


def test_menu_env_forces_profile(monkeypatch, tmp_path):
    monkeypatch.setenv("COCKTAIL_MENU", "christmas")
    from cocktail.config import load_config
    m = load_config()["machine"]
    assert m["menu_profile"] == "christmas" and m["menu_forced"] is True


def test_live_stream_gzip_and_coalesced(tmp_path):
    """Real server: the SSE stream is gzip-compressed and still parses as Server-Sent Events."""
    import json, os, socket, subprocess, sys, time, pathlib
    import httpx
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    root = pathlib.Path(__file__).resolve().parent.parent
    p = subprocess.Popen([sys.executable, "-m", "cocktail", "--sim", "--speed", "20", "--single-port", str(port),
                          "--db", str(tmp_path / "s.db"), "--host", "127.0.0.1"], cwd=root,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f"http://127.0.0.1:{port}"
        wait_for(lambda: _ok(base + "/healthz"), timeout=20)
        httpx.post(base + "/api/admin/resume", headers={"X-Admin-Pin": "2468"})   # the bar boots closed
        with httpx.Client(base_url=base, timeout=10) as c:
            with c.stream("GET", "/api/events", headers={"Accept-Encoding": "gzip"}) as r:
                assert r.headers.get("content-encoding") == "gzip"
                got = []
                for line in r.iter_lines():
                    if line.startswith("data:"):
                        got.append(json.loads(line[5:]))
                        if len(got) == 1:
                            c.post("/api/orders", json={"name": "Zed", "drink_id": "margarita"})
                        if len(got) >= 3:
                            break
                assert got[0]["type"] == "snapshot" and "wait" in got[0]
                assert r.num_bytes_downloaded < sum(len(json.dumps(g)) for g in got)   # compressed on the wire
            assert c.get("/healthz").json()["clients"] >= 0
    finally:
        p.terminate(); p.wait(10)


def _ok(url):
    import httpx
    try:
        return httpx.get(url, timeout=1).status_code == 200
    except httpx.HTTPError:
        return False
