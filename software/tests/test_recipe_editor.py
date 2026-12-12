"""Water on the menu + the Admin recipe editor (DB overlay: create / edit / delete / hide, persisted over the YAML)."""
from conftest import wait_for

from cocktail.recipes_user import apply_overlay, empty_overlay, load_overlay

ADMIN = {"X-Admin-Pin": "1234"}
OV = {"sim_speed": 50.0, "admin_pin": "1234", "glass_settle_s": 0.5}


def order_status(c, oid):
    return c.get(f"/api/orders/{oid}").json()["status"]


def menu(c):
    return {d["id"]: d for d in c.get("/api/menu").json()["drinks"]}


def admin_recipes(c):
    return c.get("/api/admin/recipes", headers=ADMIN).json()


def new_drink(**kw):
    body = {"name": "Moscow Mule", "emoji": "🫚", "description": "Vodka and lime", "glass": "Mug",
            "finish": "Lime wedge", "ingredients": {"vodka": 50, "lime_juice": 15}, "spin": False, "ice_g": 100}
    body.update(kw)
    return body


def client(db):
    from cocktail.app import create_app
    from fastapi.testclient import TestClient
    return TestClient(create_app(db_path=db, overrides=dict(OV)))


# ------------------------------------------------------------------ water
def test_water_ingredient_and_recipe_exist_in_every_menu():
    from cocktail.config import list_profiles, load_recipes
    for p in list_profiles():
        r = load_recipes(profile=p["id"])
        assert r["ingredients"]["water"]["name"] == "Water"
        w = {d["id"]: d for d in r["drinks"]}["water"]
        assert w["ingredients"] == {"water": 300.0} and w["method"] == "build" and w["emoji"] == "💧"


def test_water_unavailable_until_a_pump_holds_water_then_pours_300(app_client):
    c = app_client
    w = menu(c)["water"]
    assert w["available"] is False and w["total_ml"] == 300
    assert c.patch("/api/admin/pumps/8", headers=ADMIN, json={"ingredient": "water"}).status_code == 200
    assert menu(c)["water"]["available"] is True
    oid = c.post("/api/orders", json={"name": "Dee", "drink_id": "water"}).json()["id"]
    wait_for(lambda: order_status(c, oid) == "done", timeout=40)
    assert c.get(f"/api/orders/{oid}").json()["measured_g"] > 0.6 * 300


# ------------------------------------------------------------------ create / edit
def test_create_drink_shows_on_menu_and_is_orderable(app_client):
    c = app_client
    r = c.post("/api/admin/recipes", headers=ADMIN, json=new_drink())
    assert r.status_code == 200, r.text
    d = {x["id"]: x for x in r.json()["drinks"]}["moscow_mule"]
    assert d["source"] == "custom" and d["ingredients"] == {"vodka": 50, "lime_juice": 15} and d["emoji"] == "🫚"
    m = menu(c)["moscow_mule"]
    assert m["available"] and m["total_ml"] == 65 and m["method"] == "build" and m["ice_g"] == 100
    assert len(m["colors"]) == 2
    oid = c.post("/api/orders", json={"name": "Moe", "drink_id": "moscow_mule"}).json()["id"]
    wait_for(lambda: order_status(c, oid) == "done", timeout=40)
    # the same name again gets a new id instead of clobbering
    r2 = c.post("/api/admin/recipes", headers=ADMIN, json=new_drink())
    assert "moscow_mule_2" in {x["id"] for x in r2.json()["drinks"]}


def test_spin_option_and_validation(app_client):
    c = app_client
    r = c.post("/api/admin/recipes", headers=ADMIN, json=new_drink(name="Shaken Sour", spin=True, mix_s=8))
    assert r.status_code == 200
    m = menu(c)["shaken_sour"]
    assert m["method"] == "mix" and m["mix_s"] == 8 and "mix" in m["stages"]
    assert c.post("/api/admin/spin/enable", headers=ADMIN, json={"enabled": False}).status_code == 200
    assert "mix" not in menu(c)["shaken_sour"]["stages"]
    bad = [new_drink(ingredients={}), new_drink(ingredients={"unobtainium": 10}), new_drink(ingredients={"vodka": 900}),
           new_drink(spin=True, mix_s=60), new_drink(ice_g=9999)]
    for b in bad:
        assert c.post("/api/admin/recipes", headers=ADMIN, json=b).status_code in (409, 422), b
    assert c.post("/api/admin/recipes", headers=ADMIN, json=new_drink(name="")).status_code == 422
    assert c.post("/api/admin/recipes", json=new_drink()).status_code in (401, 403)
    assert "moscow_mule" not in menu(c)           # nothing half-saved


def test_edit_builtin_and_revert(app_client):
    c = app_client
    before = menu(c)["margarita"]
    r = c.put("/api/admin/recipes/margarita", headers=ADMIN,
              json=new_drink(name="Big Margarita", ingredients={"tequila": 80, "triple_sec": 30, "lime_juice": 40}))
    assert r.status_code == 200, r.text
    after = menu(c)["margarita"]
    assert after["name"] == "Big Margarita" and after["total_ml"] == 150 and before["total_ml"] == 95
    assert {x["id"]: x for x in admin_recipes(c)["drinks"]}["margarita"]["source"] == "edited"
    assert c.put("/api/admin/recipes/nope", headers=ADMIN, json=new_drink()).status_code == 409
    assert c.post("/api/admin/recipes-restore", headers=ADMIN, json={"id": "margarita"}).status_code == 200
    assert menu(c)["margarita"]["name"] == "Margarita" and menu(c)["margarita"]["total_ml"] == 95


# ------------------------------------------------------------------ delete / hide / persistence
def test_delete_builtin_sticks_across_restart_and_can_be_restored(tmp_path):
    db = str(tmp_path / "d.db")
    with client(db) as c:
        assert "kamikaze" in menu(c)
        r = c.delete("/api/admin/recipes/kamikaze", headers=ADMIN)
        assert r.status_code == 200
        assert "kamikaze" not in menu(c)
        assert [x["id"] for x in r.json()["removed"]] == ["kamikaze"]
        assert c.delete("/api/admin/recipes/kamikaze", headers=ADMIN).status_code == 409     # already gone
        assert c.post("/api/orders", json={"name": "X", "drink_id": "kamikaze"}).status_code >= 400
    with client(db) as c:                                   # restart: still deleted
        assert "kamikaze" not in menu(c) and "margarita" in menu(c)
        assert admin_recipes(c)["removed"][0]["name"] == "Kamikaze"
        assert c.post("/api/admin/recipes-restore", headers=ADMIN, json={"id": "kamikaze"}).status_code == 200
        assert "kamikaze" in menu(c)
    with client(db) as c:
        assert "kamikaze" in menu(c) and admin_recipes(c)["removed"] == []


def test_custom_drinks_and_hidden_persist_across_restart(tmp_path):
    db = str(tmp_path / "p.db")
    with client(db) as c:
        assert c.post("/api/admin/recipes", headers=ADMIN, json=new_drink()).status_code == 200
        r = c.post("/api/admin/recipes/margarita/hidden", headers=ADMIN, json={"hidden": True})
        assert r.status_code == 200
        assert "margarita" not in menu(c) and "moscow_mule" in menu(c)
        assert {x["id"]: x for x in admin_recipes(c)["drinks"]}["margarita"]["hidden"] is True   # still editable
        assert c.post("/api/orders", json={"name": "X", "drink_id": "margarita"}).status_code >= 400
    with client(db) as c:
        assert "margarita" not in menu(c) and "moscow_mule" in menu(c)
        assert c.post("/api/admin/recipes/margarita/hidden", headers=ADMIN, json={"hidden": False}).status_code == 200
        assert "margarita" in menu(c)
        assert c.delete("/api/admin/recipes/moscow_mule", headers=ADMIN).status_code == 200
    with client(db) as c:
        assert "moscow_mule" not in menu(c) and "margarita" in menu(c)
        assert admin_recipes(c)["removed"] == []             # a custom drink leaves no tombstone


def test_cannot_delete_a_drink_with_orders_in_the_queue(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    oid = c.post("/api/orders", json={"name": "Q", "drink_id": "daiquiri"}).json()["id"]
    r = c.delete("/api/admin/recipes/daiquiri", headers=ADMIN)
    assert r.status_code == 409 and "queue" in r.json()["detail"]
    assert oid and "daiquiri" in menu(c)                      # still on the menu after the refused delete


# ------------------------------------------------------------------ ingredients
def test_add_and_remove_custom_ingredient(app_client):
    c = app_client
    r = c.post("/api/admin/ingredients", headers=ADMIN, json={"name": "Tonic Water", "abv": 0})
    assert r.status_code == 200
    ing = {i["id"]: i for i in r.json()["ingredients"]}["tonic_water"]
    assert ing["custom"] and ing["name"] == "Tonic Water"
    assert c.post("/api/admin/ingredients", headers=ADMIN, json={"name": "Tonic Water"}).status_code == 409   # duplicate
    assert c.post("/api/admin/ingredients", headers=ADMIN, json={"name": "Water"}).status_code == 409         # built-in id
    assert c.patch("/api/admin/pumps/8", headers=ADMIN, json={"ingredient": "tonic_water"}).status_code == 200
    assert c.delete("/api/admin/ingredients/tonic_water", headers=ADMIN).status_code == 409    # a pump holds it
    assert c.delete("/api/admin/ingredients/vodka", headers=ADMIN).status_code == 409          # built-in
    c.patch("/api/admin/pumps/8", headers=ADMIN, json={"ingredient": "cranberry_juice"})
    assert c.post("/api/admin/recipes", headers=ADMIN, json=new_drink(name="Vodka Tonic",
                  ingredients={"vodka": 50, "tonic_water": 100})).status_code == 200
    assert c.delete("/api/admin/ingredients/tonic_water", headers=ADMIN).status_code == 409    # a drink uses it
    c.delete("/api/admin/recipes/vodka_tonic", headers=ADMIN)
    assert c.delete("/api/admin/ingredients/tonic_water", headers=ADMIN).status_code == 200
    assert "tonic_water" not in {i["id"] for i in admin_recipes(c)["ingredients"]}


# ------------------------------------------------------------------ overlay vs. a changed YAML (git pull)
def test_overlay_survives_yaml_changes():
    base = {"ingredients": {"a": {"name": "A"}}, "drinks": [
        {"id": "x", "name": "X", "ingredients": {"a": 10}}, {"id": "y", "name": "Y", "ingredients": {"a": 20}}]}
    ov = load_overlay({"deleted": ["x"], "hidden": ["y"], "drinks": {
        "mine": {"id": "mine", "name": "Mine", "ingredients": {"a": 5}},
        "ghost": {"id": "ghost", "name": "Ghost", "ingredients": {"gone": 5}}}})
    out = apply_overlay(base, ov)
    assert [d["id"] for d in out["drinks"]] == ["y", "mine"]            # x stays deleted, ghost (unknown ingredient) skipped
    assert out["drinks"][0]["hidden"] and not out["drinks"][1]["hidden"]
    base["drinks"].append({"id": "z", "name": "Z", "ingredients": {"a": 1}})    # a pull adds a new built-in
    base["drinks"][1]["name"] = "Y2"                                          # ...and changes another
    out = apply_overlay(base, ov)
    assert [d["id"] for d in out["drinks"]] == ["y", "z", "mine"] and out["drinks"][0]["name"] == "Y2"
    assert empty_overlay() == load_overlay(None) == load_overlay("junk")
    assert base["drinks"][0]["id"] == "x" and "hidden" not in base["drinks"][0]      # base not mutated
