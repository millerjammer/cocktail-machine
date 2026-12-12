"""End-to-end tests through the HTTP API in simulation mode."""
from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def order_status(c, oid):
    return c.get(f"/api/orders/{oid}").json()["status"]


def test_pages_and_health(app_client):
    c = app_client
    assert c.get("/healthz").json()["simulation"] is True
    for p in ("/", "/admin", "/kiosk", "/qr-card", "/sim"):
        r = c.get(p)
        assert r.status_code == 200 and "<html" in r.text
    assert c.get("/qr.png").content[:4] == b"\x89PNG"
    assert len(c.get("/api/menu").json()["drinks"]) == 13


def test_drink_pours_through_queue(app_client):
    c = app_client
    r = c.post("/api/orders", json={"name": "Jim", "drink_id": "margarita"})
    assert r.status_code == 200, r.text
    oid = r.json()["id"]
    wait_for(lambda: order_status(c, oid) == "done", timeout=20)
    o = c.get(f"/api/orders/{oid}").json()
    assert o["progress"] == 1.0
    assert o["measured_g"] is not None and o["measured_g"] > 0.6 * 95  # sim scale saw the liquid
    pumps = {p["id"]: p for p in c.get("/api/admin/status", headers=ADMIN).json()["pumps"]}
    assert pumps[4]["level_ml"] < 750 and pumps[5]["level_ml"] < 750  # tequila & triple sec consumed
    assert c.get("/api/state").json()["served"] == 1


def test_fifo_order_and_positions(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    ids = [c.post("/api/orders", json={"name": n, "drink_id": "daiquiri"}).json()["id"] for n in ("A", "B", "C")]
    q = c.get("/api/state").json()["queue"]
    assert [x["id"] for x in q] == ids and [x["position"] for x in q] == [1, 2, 3]
    c.post("/api/admin/resume", headers=ADMIN)
    wait_for(lambda: all(order_status(c, i) == "done" for i in ids), timeout=30)
    done = [c.get(f"/api/orders/{i}").json() for i in ids]
    assert done[0]["finished"] <= done[1]["finished"] <= done[2]["finished"]


def test_guest_limits_and_validation(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    assert c.post("/api/orders", json={"name": "Sam", "drink_id": "nope"}).status_code == 400
    assert c.post("/api/orders", json={"name": "   ", "drink_id": "gimlet"}).status_code == 400
    a = c.post("/api/orders", json={"name": "Sam", "drink_id": "gimlet"}).json()
    c.post("/api/orders", json={"name": "Sam", "drink_id": "gimlet"})
    r = c.post("/api/orders", json={"name": "sam", "drink_id": "gimlet"})
    assert r.status_code == 400 and "already" in r.json()["detail"]
    # guest cancel needs the right token
    assert c.post(f"/api/orders/{a['id']}/cancel", json={"token": "wrong"}).status_code == 409
    assert c.post(f"/api/orders/{a['id']}/cancel", json={"token": a["token"]}).status_code == 200
    assert order_status(c, a["id"]) == "cancelled"


def test_admin_auth_and_pump_ops(app_client):
    c = app_client
    assert c.get("/api/admin/status").status_code == 401
    assert c.get("/api/admin/status", headers={"X-Admin-Pin": "bad"}).status_code == 401
    # remap + calibrate pump 1
    r = c.patch("/api/admin/pumps/1", headers=ADMIN, json={"level_ml": 100})
    assert r.json()["level_ml"] == 100
    r = c.patch("/api/admin/pumps/1", headers=ADMIN, json={"refill": True})
    assert r.json()["level_ml"] == 750
    assert c.post("/api/admin/pumps/1/calibrate/run", headers=ADMIN, json={"seconds": 20}).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    r = c.post("/api/admin/pumps/1/calibrate/set", headers=ADMIN, json={"measured_ml": 33})
    assert abs(r.json()["ml_per_sec"] - 1.65) < 1e-6
    assert c.post("/api/admin/pumps/2/prime", headers=ADMIN, json={"seconds": 3}).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    assert c.post("/api/admin/clean", headers=ADMIN, json={"seconds": 5}).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    assert c.patch("/api/admin/pumps/3", headers=ADMIN, json={"ingredient": "unobtainium"}).status_code == 400
    s = c.post("/api/admin/scale/tare", headers=ADMIN).json()
    assert s["enabled"] is True


def test_estop_requeues_waiting_order(app_client):
    c = app_client
    m = c.app.state.machine
    m.hw.world.auto_glass = False          # nobody places a glass
    oid = c.post("/api/orders", json={"name": "Eve", "drink_id": "kamikaze"}).json()["id"]
    wait_for(lambda: order_status(c, oid) == "waiting_glass")
    m.inputs.estop = True
    wait_for(lambda: c.get("/healthz").json()["state"] == "estop")
    assert order_status(c, oid) == "queued"          # kept its place in line
    m.inputs.estop = False
    # after an e-stop the machine must NOT move on its own: it waits for a deliberate Home
    wait_for(lambda: c.get("/healthz").json()["state"] == "needs_home")
    assert order_status(c, oid) == "queued"
    assert c.post("/api/admin/home", headers=ADMIN).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] == "manual")      # Admin motion = manual mode: nothing runs
    assert order_status(c, oid) == "queued"
    assert c.post("/api/admin/manual", headers=ADMIN, json={"on": False}).status_code == 200
    m.hw.world.auto_glass = True
    wait_for(lambda: order_status(c, oid) == "done", timeout=30)


def test_phone_go_button_when_ir_misses_glass(app_client):
    c = app_client
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.mcfg["glass_detect"] = "phone"     # e.g. clear glass the IR sensor can't see
    o = c.post("/api/orders", json={"name": "Pat", "drink_id": "vodka_sour"}).json()
    wait_for(lambda: order_status(c, o["id"]) == "waiting_glass")
    m.hw.world.place_glass("load")
    assert c.post(f"/api/orders/{o['id']}/go", json={"token": "x"}).status_code == 409
    assert c.post(f"/api/orders/{o['id']}/go", json={"token": o["token"]}).status_code == 200
    wait_for(lambda: order_status(c, o["id"]) == "ready", timeout=30)
    st = c.get(f"/api/orders/{o['id']}").json()
    assert st["station"] == "pickup" and "mix" in st["stages_done"]
    m.hw.world.remove_glass("load")      # guest takes it
    wait_for(lambda: order_status(c, o["id"]) == "done", timeout=10)


def test_admin_carousel_endpoints(app_client):
    c = app_client
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    il = c.get("/api/admin/interlocks", headers=ADMIN).json()
    assert il["homed"] and il["arm"] == "parked" and il["octopus"] and il["rotation"] == []
    for path, body in (("/api/admin/turntable/jog", {"indexes": 1}), ("/api/admin/spin/test", {"seconds": 2}),
                       ("/api/admin/spin/test", {"seconds": 2, "engage": False}),
                       ("/api/admin/turntable/jog", {"degrees": 10}), ("/api/admin/turntable/jog", {"steps": -533}),
                       ("/api/admin/turntable/goto", {"index": 0}), ("/api/admin/home", None)):
        def call():   # a 409 "busy" right after the previous motion settles is a benign race: retry briefly
            r = c.post(path, headers=ADMIN, json=body) if body else c.post(path, headers=ADMIN)
            return r if r.status_code != 409 else None
        r = wait_for(call, timeout=5, step=0.1)
        assert r.status_code == 200, (path, r.text)
        wait_for(lambda: c.get("/healthz").json()["state"] in ("idle", "needs_home", "manual"))
    snap = c.get("/api/state").json()
    assert snap["carousel"]["homed"] and snap["carousel"]["aligned"] and snap["mix"]["arm"] == "parked"
    assert snap["carousel"]["pucks"] == 6 and len(snap["carousel"]["slots"]) == 6
    # the pour-station cell (position 3 = N): tare, then calibrating with nothing added is refused (no divide by 0)
    assert c.post("/api/admin/scales/3/tare", headers=ADMIN).status_code == 200
    assert c.post("/api/admin/scales/3/calibrate", headers=ADMIN, json={"grams": 500}).status_code == 400
