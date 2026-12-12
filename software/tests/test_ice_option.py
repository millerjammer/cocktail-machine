"""Optional ice: per-recipe ice setting, volume reduction, stored on the order, and the load prompt."""
import sqlite3

from conftest import wait_for

ADMIN = {"X-Admin-Pin": "1234"}


def order_status(c, oid):
    return c.get(f"/api/orders/{oid}").json()["status"]


def menu(c):
    return {d["id"]: d for d in c.get("/api/menu").json()["drinks"]}


def water_on_pump(c):
    assert c.patch("/api/admin/pumps/8", headers=ADMIN, json={"ingredient": "water"}).status_code == 200


def pump_level(c, pid):
    return {p["id"]: p for p in c.get("/api/admin/status", headers=ADMIN).json()["pumps"]}[pid]["level_ml"]


def hold_at_load(c, drink, **kw):
    """Place an order but keep the table waiting at the load station (nobody puts a cup down)."""
    c.app.state.machine.hw.world.auto_glass = False
    o = c.post("/api/orders", json={"name": "Ivy", "drink_id": drink, **kw}).json()
    wait_for(lambda: order_status(c, o["id"]) == "waiting_glass")
    return o


# ------------------------------------------------------------------ recipe defaults
def test_shipped_ice_defaults():
    from cocktail.config import list_profiles, load_recipes
    for p in list_profiles():
        for d in load_recipes(profile=p["id"])["drinks"]:
            if d["id"] == "water":
                assert d["ice"] == "optional" and d["ice_default"] is False and d["ice_g"] == 100
            elif d["ice_g"] > 0:
                assert d["ice"] == "always", (p["id"], d["id"])            # existing ice recipes stay "always"
            else:
                assert d["ice"] == "none", (p["id"], d["id"])


def test_ice_field_normalisation():
    from cocktail.config import validate_recipes
    base = {"ingredients": {"a": {"name": "A", "abv": 0}}}

    def one(**kw):
        data = dict(base, drinks=[dict({"id": "x", "name": "X", "ingredients": {"a": 10}}, **kw)])
        validate_recipes(data)
        return data["drinks"][0]
    assert one()["ice"] == "none" and one(ice_g=50)["ice"] == "always"
    d = one(ice="optional")
    assert d["ice_g"] == 120.0 and d["ice_default"] is False and d["ice_reduction_pct"] is None
    assert one(ice="none", ice_g=80)["ice_g"] == 0
    for bad in ({"ice": "sometimes"}, {"ice": "optional", "ice_reduction_pct": 95}):
        try:
            one(**bad)
        except ValueError:
            continue
        raise AssertionError(bad)


# ------------------------------------------------------------------ guest menu
def test_menu_shows_ice_option_and_reduced_ml(app_client):
    m = menu(app_client)
    w = m["water"]
    assert w["ice"] == "optional" and w["ice_default"] is False and w["total_ml"] == 300
    assert w["ice_reduction_pct"] == 30 and w["ice_total_ml"] == 210
    assert w["ice_ingredients"] == [{"id": "water", "name": "Water", "ml": 210.0}]
    assert m["margarita"]["ice"] == "always" and "ice_total_ml" not in m["margarita"]
    assert m["cosmopolitan"]["ice"] in ("none", "always")


# ------------------------------------------------------------------ orders
def test_no_ice_order_pours_full_and_prompts_plain_cup(app_client):
    c = app_client
    water_on_pump(c)
    o = hold_at_load(c, "water", ice=False)
    assert o["ice"] is False and o["expected_ml"] == 300
    got = c.get(f"/api/orders/{o['id']}").json()
    assert got["message"] == "Place your cup at the load station" and got["ice"] == 0
    q = next(x for x in c.get("/api/state").json()["queue"] if x["id"] == o["id"])
    assert q["ice"] is False and q["message"] == "Place your cup at the load station"


def test_ice_order_reduces_volume_and_prompts_cup_with_ice(app_client):
    c = app_client
    water_on_pump(c)
    before = pump_level(c, 8)
    o = hold_at_load(c, "water", ice=True)
    assert o["ice"] is True and o["expected_ml"] == 210
    got = c.get(f"/api/orders/{o['id']}").json()
    assert got["message"] == "Place your cup with ice at the load station"
    assert got["ice"] == 1 and abs(got["vol_factor"] - 0.7) < 1e-6 and got["ice_g"] == 100
    q = next(x for x in c.get("/api/state").json()["queue"] if x["id"] == o["id"])
    assert q["ice"] is True and q["ice_g"] == 100 and q["expected_ml"] == 210
    assert q["message"] == "Place your cup with ice at the load station"
    # the cup goes down: the drink pours 210 ml (not 300) and finishes
    c.app.state.machine.hw.world.auto_glass = True
    wait_for(lambda: order_status(c, o["id"]) == "done", timeout=40)
    done = c.get(f"/api/orders/{o['id']}").json()
    assert 0.9 * 210 <= done["measured_g"] <= 1.1 * 210 + 5
    assert abs((before - pump_level(c, 8)) - 210) < 5


def test_optional_ice_uses_recipe_default_when_guest_does_not_choose(app_client):
    c = app_client
    water_on_pump(c)
    c.app.state.machine.hw.world.auto_glass = False
    assert c.put("/api/admin/recipes/water", headers=ADMIN, json={
        "name": "Water", "ingredients": {"water": 300}, "ice": "optional", "ice_default": True, "ice_g": 100}).status_code == 200
    assert menu(c)["water"]["ice_default"] is True
    o = c.post("/api/orders", json={"name": "Ned", "drink_id": "water"}).json()
    assert o["ice"] is True and o["expected_ml"] == 210
    o2 = c.post("/api/orders", json={"name": "Ned", "drink_id": "water", "ice": False}).json()
    assert o2["ice"] is False and o2["expected_ml"] == 300


def test_always_and_none_drinks_ignore_the_guest_flag(app_client):
    c = app_client
    c.app.state.machine.hw.world.auto_glass = False
    o = c.post("/api/orders", json={"name": "Al", "drink_id": "margarita", "ice": False}).json()
    assert o["ice"] is True and o["expected_ml"] == 95                       # always: ice, recipe volume untouched
    c.post("/api/admin/pause", headers=ADMIN)
    r = c.post("/api/admin/recipes", headers=ADMIN, json={"name": "Neat Vodka", "ingredients": {"vodka": 45}, "ice": "none"})
    assert r.status_code == 200
    o = c.post("/api/orders", json={"name": "Bo", "drink_id": "neat_vodka", "ice": True}).json()
    assert o["ice"] is False and o["expected_ml"] == 45


def test_load_prompt_is_the_same_message_path_for_old_glass(app_client):
    c = app_client
    water_on_pump(c)
    m = c.app.state.machine
    m.hw.world.auto_glass = False
    m.hw.world.place_glass("load")                     # a cup is still in the front holder
    o = c.post("/api/orders", json={"name": "Eli", "drink_id": "water", "ice": True}).json()
    wait_for(lambda: "remove the old glass" in (c.get(f"/api/orders/{o['id']}").json()["message"] or ""))
    assert "cup with ice at the load station" in c.get(f"/api/orders/{o['id']}").json()["message"]
    assert "remove the old glass" in c.get(f"/api/orders/{o['id']}").json()["message"]
    assert m.load_prompt({"ice": 1}) == "Place your cup with ice at the load station"
    assert m.load_prompt({"ice": 0}) == "Place your cup at the load station"


# ------------------------------------------------------------------ admin
def test_admin_editor_ice_fields_and_global_default(app_client):
    c = app_client
    water_on_pump(c)
    r = c.get("/api/admin/recipes", headers=ADMIN).json()
    w = {d["id"]: d for d in r["drinks"]}["water"]
    assert w["ice"] == "optional" and w["ice_default"] is False and w["ice_reduction_pct"] is None
    assert r["ice_reduction_default"] == 30
    r = c.post("/api/admin/recipes-ice", headers=ADMIN, json={"reduction_pct": 50})
    assert r.status_code == 200 and r.json()["ice_reduction_default"] == 50
    assert menu(c)["water"]["ice_total_ml"] == 150
    assert c.post("/api/admin/recipes-ice", headers=ADMIN, json={"reduction_pct": 95}).status_code == 422
    assert c.put("/api/admin/recipes/water", headers=ADMIN, json={          # per-recipe override beats the default
        "name": "Water", "ingredients": {"water": 300}, "ice": "optional", "ice_g": 100,
        "ice_reduction_pct": 10}).status_code == 200
    assert menu(c)["water"]["ice_total_ml"] == 270 and menu(c)["water"]["ice_reduction_pct"] == 10
    assert c.put("/api/admin/recipes/water", headers=ADMIN, json={
        "name": "Water", "ingredients": {"water": 300}, "ice": "optional", "ice_reduction_pct": 99}).status_code == 422
    assert c.put("/api/admin/recipes/water", headers=ADMIN, json={
        "name": "Water", "ingredients": {"water": 300}, "ice": "bogus"}).status_code == 422
    assert c.post("/api/admin/recipes-ice", json={"reduction_pct": 20}).status_code in (401, 403)
    # switching a drink to "no ice" zeroes the ice grams
    c.put("/api/admin/recipes/water", headers=ADMIN, json={"name": "Water", "ingredients": {"water": 300}, "ice": "none", "ice_g": 80})
    d = {x["id"]: x for x in c.get("/api/admin/recipes", headers=ADMIN).json()["drinks"]}["water"]
    assert d["ice"] == "none" and d["ice_g"] == 0 and menu(c)["water"]["ice"] == "none"


def test_old_database_gets_the_new_order_columns(tmp_path):
    from cocktail.db import Store
    p = str(tmp_path / "old.db")
    con = sqlite3.connect(p)
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL, guest TEXT NOT NULL, "
                "drink_id TEXT NOT NULL, drink_name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', "
                "progress REAL NOT NULL DEFAULT 0, message TEXT NOT NULL DEFAULT '', expected_ml REAL NOT NULL DEFAULT 0, "
                "measured_g REAL, created REAL NOT NULL, started REAL, finished REAL)")
    con.execute("INSERT INTO orders(token,guest,drink_id,drink_name,created) VALUES('t','g','margarita','Margarita',1)")
    con.commit()
    con.close()
    s = Store(p)
    o = s.get_order(1)
    assert o["ice"] == 0 and o["vol_factor"] == 1.0
    n = s.add_order("g2", "water", "Water", 210, ice=True, vol_factor=0.7, ice_g=100)
    assert n["ice"] == 1 and n["vol_factor"] == 0.7 and n["ice_g"] == 100
