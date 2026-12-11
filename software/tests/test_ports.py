"""v25: three listeners (guest / admin / kiosk) sharing ONE machine; admin routes only on the admin app."""
from fastapi.testclient import TestClient

from conftest import wait_for
from cocktail.app import create_app, create_apps

ADMIN = {"X-Admin-Pin": "1234"}


def apps(tmp_path):
    return create_apps(db_path=str(tmp_path / "p.db"), overrides={"sim_speed": 50.0, "admin_pin": "1234",
                                                                   "glass_settle_s": 0.5})


def test_admin_routes_not_on_guest_or_kiosk(tmp_path):
    a = apps(tmp_path)
    with TestClient(a["guest"]) as g, TestClient(a["admin"]) as ad, TestClient(a["kiosk"]) as k:
        for c in (g, k):
            for path in ("/api/admin/status", "/api/admin/scales", "/api/admin/octopus"):
                assert c.get(path, headers=ADMIN).status_code == 404
            for path in ("/api/admin/home", "/api/admin/estop", "/api/admin/octopus/send", "/api/sim/action"):
                assert c.post(path, headers=ADMIN, json={}).status_code in (404, 405)
            assert c.get("/admin").status_code == 404 and c.get("/sim").status_code == 404
            assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
        assert ad.get("/api/admin/status", headers=ADMIN).status_code == 200
        assert ad.get("/api/admin/status").status_code == 401                  # PIN still applies
        # kiosk can't place orders, guest can
        assert k.post("/api/orders", json={"name": "K", "drink_id": "margarita"}).status_code in (404, 405)
        assert ad.post("/api/orders", json={"name": "A", "drink_id": "margarita"}).status_code in (404, 405)
        r = g.post("/api/orders", json={"name": "Gus", "drink_id": "margarita"})
        assert r.status_code == 200


def test_each_port_serves_its_own_home_page(tmp_path):
    a = apps(tmp_path)
    with TestClient(a["guest"]) as g, TestClient(a["admin"]) as ad, TestClient(a["kiosk"]) as k:
        assert "guest.js" in g.get("/").text
        assert "admin.js" in ad.get("/").text
        kt = k.get("/").text
        assert "apple-mobile-web-app-capable" in kt and "manifest.webmanifest" in kt
        assert k.get("/manifest.webmanifest").json()["display"] == "fullscreen"
        for c in (g, ad, k):
            assert c.get("/api/state").status_code == 200 and c.get("/qr.png").content[:4] == b"\x89PNG"


def test_one_shared_machine(tmp_path):
    a = apps(tmp_path)
    with TestClient(a["guest"]) as g, TestClient(a["admin"]) as ad, TestClient(a["kiosk"]) as k:
        mg, ma, mk = (x.app.state.runtime.machine for x in (g, ad, k))
        assert mg is ma is mk
        oid = g.post("/api/orders", json={"name": "Gus", "drink_id": "margarita"}).json()["id"]
        assert any(q["id"] == oid for q in k.get("/api/state").json()["queue"])
        st = ad.get("/api/admin/status", headers=ADMIN).json()
        assert any(q["id"] == oid for q in st["queue"])
        assert st["urls"]["guest"].endswith(":8000/") and st["urls"]["kiosk"].endswith(":8002/")
        wait_for(lambda: g.get(f"/api/orders/{oid}").json()["status"] == "done", timeout=30)
    assert a["guest"].state.runtime.machine is None          # last listener out stopped the machine


def test_qr_points_at_guest_port(tmp_path, monkeypatch):
    monkeypatch.setenv("COCKTAIL_HOST_IP", "192.168.1.50")
    a = apps(tmp_path)
    with TestClient(a["kiosk"]) as k:
        assert k.get("/api/info").json()["url"] == "http://192.168.1.50:8000/"
        assert "urls" not in k.get("/api/info").json()       # kiosk doesn't advertise the admin URL


def test_ports_configurable_by_env(monkeypatch):
    from cocktail.config import load_config, public_url
    monkeypatch.setenv("COCKTAIL_GUEST_PORT", "9000")
    monkeypatch.setenv("COCKTAIL_ADMIN_PORT", "9001")
    monkeypatch.setenv("COCKTAIL_KIOSK_PORT", "9002")
    monkeypatch.setenv("COCKTAIL_HOST_IP", "10.0.0.5")
    cfg = load_config()
    assert cfg["machine"]["ports"] == {"guest": 9000, "admin": 9001, "kiosk": 9002}
    assert public_url(cfg) == "http://10.0.0.5:9000"


def test_bad_role_rejected():
    import pytest
    with pytest.raises(ValueError):
        create_app(role="root")
