"""Settled cup check at the pour station, debug logging, and 'set current position as station 1'."""
import logging
import time

from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


class SeqScale:
    """A fake load cell that returns a scripted sequence of gram readings (last value repeats)."""
    scale_factor = 1.0
    offset = 0.0

    def __init__(self, seq):
        self.seq = list(seq)
        self.reads = 0

    def read_raw(self, samples: int = 5):
        self.reads += 1
        return float(self.seq.pop(0) if len(self.seq) > 1 else self.seq[0])

    def grams(self, samples=None):
        return self.read_raw()


def use_fake(m, station_pos, seq):
    fake = SeqScale(seq)
    m.hw.scales[station_pos] = fake
    m.scale_specs.setdefault(station_pos, {"pos": station_pos})["enabled"] = True
    m.cup_settle_s, m.cup_timeout_s, m.cup_consecutive, m.cup_stable_g = 0.0, 1.0, 3, 3.0
    m.sim_speed = 1.0
    return fake


def test_defaults(app_client):
    m = app_client.app.state.machine
    assert (m.cup_settle_s, m.cup_timeout_s, m.cup_consecutive) == (1.0, 4.0, 3)
    assert m.debug_on is True
    cup = app_client.get("/api/admin/status", headers=ADMIN).json()["cup"]
    assert cup["settle_s"] == 1.0 and cup["timeout_s"] == 4.0 and cup["consecutive"] == 3 and cup["debug"] is True


def test_late_cup_is_detected_instead_of_failing_on_first_reading(app_client):
    """Reading is low right after the move (still settling) and rises to the cup weight a moment later."""
    m = app_client.app.state.machine
    use_fake(m, 3, [104, 106, 108, 122, 123, 123, 123, 123])
    r = m.check_cup("pour", "N")
    assert r["present"] is True and r["last"] == 123


def test_unstable_readings_do_not_pass_until_stable(app_client):
    m = app_client.app.state.machine
    use_fake(m, 3, [120, 140, 118, 123, 123, 123, 123])
    r = m.check_cup("pour", "N")
    assert r["present"] is True and r["readings"] >= 6


def test_empty_puck_fails_only_after_timeout_and_reports_last_and_max(app_client):
    m = app_client.app.state.machine
    use_fake(m, 3, [103, 104, 103, 102, 103])
    t0 = time.monotonic()
    r = m.check_cup("pour", "N")
    assert r["present"] is False and time.monotonic() - t0 >= 0.9
    txt = m.cup_fail_text(r, "pour", "N")
    assert "last" in txt and "max" in txt and "103 g" in txt and "113 g" in txt


def test_confidently_empty_returns_early_when_allowed(app_client):
    m = app_client.app.state.machine
    use_fake(m, 0, [103, 103, 103, 103])
    t0 = time.monotonic()
    r = m.check_cup("load", "S", empty_ok=True)
    assert r["present"] is False and time.monotonic() - t0 < 0.8


def test_no_scale_means_unknown(app_client):
    m = app_client.app.state.machine
    assert m.check_cup("mix", "B")["present"] is None


def test_pour_failure_message_has_last_and_max(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.hw.world.auto_glass = False
    m.hw.world.remove_glass("pour")
    m.cup_settle_s, m.cup_timeout_s = 0.0, 0.5
    st: dict = {}
    m._pour(555, m.drinks["margarita"], st)
    msg = m.stage[555]["failed"]
    assert msg.startswith("No cup on the pour station") and "last" in msg and "max" in msg


def test_cup_timing_settings_api_and_persistence(tmp_path):
    from cocktail.app import create_app
    from fastapi.testclient import TestClient
    db = str(tmp_path / "c.db")
    ov = {"sim_speed": 50.0, "admin_pin": "1234"}
    with TestClient(create_app(db_path=db, overrides=ov)) as c:
        r = c.post("/api/admin/cup", headers=ADMIN, json={"settle_s": 1.5, "timeout_s": 6, "consecutive": 4, "stable_g": 2})
        assert r.status_code == 200 and r.json()["settle_s"] == 1.5 and r.json()["consecutive"] == 4
        assert c.post("/api/admin/cup", headers=ADMIN, json={"timeout_s": 0.1}).status_code == 422
        assert c.post("/api/admin/cup", headers=ADMIN, json={"consecutive": 0}).status_code == 422
        assert c.post("/api/admin/debug", headers=ADMIN, json={"enabled": False}).status_code == 200
        assert c.post("/api/admin/debug", json={"enabled": True}).status_code in (401, 403)
    with TestClient(create_app(db_path=db, overrides=ov)) as c:
        m = c.app.state.machine
        assert (m.cup_settle_s, m.cup_timeout_s, m.cup_consecutive, m.cup_stable_g) == (1.5, 6.0, 4, 2.0)
        assert m.debug_on is False
        assert c.get("/api/admin/status", headers=ADMIN).json()["debug"] is False


def test_debug_logging_reaches_stdout_and_toggles(app_client, capsys, caplog):
    c = app_client
    m = c.app.state.machine
    assert c.post("/api/admin/debug", headers=ADMIN, json={"enabled": True}).json() == {"debug": True}
    with caplog.at_level(logging.DEBUG, logger="cocktail"):
        use_fake(m, 3, [123, 123, 123])
        m.check_cup("pour", "N")
        oid = m.place_order("Dbg", "margarita")["id"]
        m.store.update_order(oid, status="cancelled")
    text = caplog.text
    assert "CUP CHECK N" in text and "threshold" in text and "decision: CUP PRESENT" in text
    assert "ORDER #%s" % oid in text and "-> cancelled" in text
    c.post("/api/admin/debug", headers=ADMIN, json={"enabled": False})
    caplog.clear()
    with caplog.at_level(logging.DEBUG, logger="cocktail"):
        m.check_cup("pour", "N")
    assert "CUP CHECK" not in caplog.text
    assert logging.getLogger("cocktail").level == logging.INFO
    c.post("/api/admin/debug", headers=ADMIN, json={"enabled": True})


def test_pump_and_octopus_hooks_log(app_client, caplog):
    m = app_client.app.state.machine
    m.set_debug(True)
    with caplog.at_level(logging.DEBUG, logger="cocktail"):
        try:
            m.hw.octopus.command("M114")
        except Exception:
            pass
        m.bank.set_level(1, 200)
        m.bank.set_level(1, 0)
    assert "OCTOPUS >> M114" in caplog.text
    assert "PUMP 1" in caplog.text and "ON duty 200" in caplog.text and "OFF after" in caplog.text


# ------------------------------------------------------------------ home offset
def test_set_current_position_as_station_1(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    assert m.tt.homed
    assert c.post("/api/admin/turntable/jog", headers=ADMIN, json={"degrees": 5}).status_code == 200
    wait_for(lambda: c.get("/healthz").json()["state"] in ("idle", "needs_home", "manual"))
    x = m.tt.x
    r = c.post("/api/admin/turntable/set-home-here", headers=ADMIN)
    assert r.status_code == 200, r.text
    assert abs(m.tt.home_offset - x) < 0.01 and abs(m.tt.home_offset - 5) < 0.2
    assert m.store.get_setting("tt_home_offset_deg") == m.tt.home_offset
    assert m.tt.homed and m.tt.index == 0 and m.tt.on_stop
    assert abs(m.tt.stop_angle(0) - m.tt.x) < 0.01


def test_home_offset_is_applied_after_homing(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.tt.home_offset = 7.0
    assert c.post("/api/admin/home", headers=ADMIN).status_code == 200
    wait_for(lambda: m.tt.homed and c.get("/healthz").json()["state"] == "manual", timeout=20)
    assert abs(m.tt.x - 7.0) < 0.01                 # after G28 the table moves on to X = home offset
    assert m.tt.index == 0


def test_set_home_here_requires_homing(app_client):
    c = app_client
    m = c.app.state.machine
    wait_for(lambda: c.get("/healthz").json()["state"] == "idle")
    m.tt.homed = False
    try:
        assert c.post("/api/admin/turntable/set-home-here", headers=ADMIN).status_code == 409
    finally:
        m.tt.homed = True
