"""v2.1: menu profiles (classic / christmas), bottle loadouts, hand-poured toppers, seasonal theme."""
from cocktail.config import list_profiles, load_config, load_recipes, profile_path

ADMIN = {"X-Admin-Pin": "1234"}


def test_profiles_listed_and_valid():
    ids = {p["id"]: p for p in list_profiles()}
    assert {"classic", "christmas"} <= set(ids)
    assert ids["christmas"]["theme"] == "christmas"
    assert profile_path("classic").name == "recipes.yaml"
    assert profile_path("christmas").name == "recipes_christmas.yaml"


def test_christmas_menu_loads():
    r = load_recipes(profile="christmas")
    assert r["profile"] == "christmas" and r["title"] == "Christmas"
    drinks = r["drinks"]
    assert 10 <= len(drinks) <= 12
    assert len({d["id"] for d in drinks}) == len(drinks)
    assert sum("mocktail" in (d.get("tags") or []) for d in drinks) >= 1
    assert sum("wine" in d.get("base", "") for d in drinks) >= 4
    for d in drinks:
        assert d.get("emoji") and d.get("description"), d["id"]
        assert d["method"] in ("build", "stir"), d["id"]          # no shaking, ever
        for t in d.get("top") or []:                                # fizz is hand-poured
            assert t["name"] and 0 < t["ml"] <= 300


def test_christmas_loadout_is_8_still_bottles_and_covers_every_drink():
    r = load_recipes(profile="christmas")
    lo = {int(k): v["ingredient"] for k, v in r["loadout"].items()}
    assert sorted(lo) == list(range(1, 9))
    fizz = ("prosecco", "champagne", "soda", "ginger_beer", "tonic", "cava")
    assert not any(f in ing for ing in lo.values() for f in fizz)
    for d in r["drinks"]:
        assert set(d["ingredients"]) <= set(lo.values()), d["id"]
    # mocktails must not contain alcohol
    for d in r["drinks"]:
        if "mocktail" in (d.get("tags") or []):
            assert all(r["ingredients"][i]["abv"] == 0 for i in d["ingredients"]), d["id"]


def test_classic_loadout_matches_default_config():
    cfg = load_config()
    lo = load_recipes()["loadout"]
    assert {int(k): v["ingredient"] for k, v in lo.items()} == {p["id"]: p["ingredient"] for p in cfg["pumps"]}


def test_switch_menu_apply_loadout_and_theme(app_client):
    c = app_client
    m = c.get("/api/admin/menu", headers=ADMIN).json()
    assert m["profile"] == "classic" and m["loadout_applied"] and m["theme"] == ""
    r = c.post("/api/admin/menu/profile", json={"profile": "christmas"}, headers=ADMIN)
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["profile"] == "christmas" and m["theme"] == "christmas" and not m["loadout_applied"]
    menu = c.get("/api/menu").json()["drinks"]
    poin = next(d for d in menu if d["id"] == "poinsettia")
    assert poin["top"][0]["name"] == "Prosecco" and poin["emoji"]
    assert poin["abv"] > 5                               # ABV includes the Prosecco top
    assert poin["available"]                             # cranberry + orange liqueur stay on pumps 8 / 5
    assert not next(d for d in menu if d["id"] == "frosty_mulled_wine")["available"]   # red wine not loaded yet
    assert c.post("/api/orders", json={"name": "Ann", "drink_id": "frosty_mulled_wine"}).status_code == 400
    assert c.post("/api/admin/menu/loadout", headers=ADMIN).json()["loadout_applied"]
    menu = {d["id"]: d for d in c.get("/api/menu").json()["drinks"]}
    assert all(d["available"] for d in menu.values())
    snap = c.get("/api/admin/status", headers=ADMIN).json()
    assert snap["machine"]["menu_profile"] == "christmas" and snap["machine"]["theme"] == "christmas"
    assert c.get("/api/info").json()["theme"] == "christmas"
    assert c.post("/api/admin/menu/theme", json={"mode": "off"}, headers=ADMIN).json()["theme"] == ""
    assert c.post("/api/admin/menu/theme", json={"mode": "on"}, headers=ADMIN).json()["theme"] == "christmas"
    assert c.post("/api/admin/menu/theme", json={"mode": "maybe"}, headers=ADMIN).status_code == 422
    assert c.post("/api/admin/menu/profile", json={"profile": "nope"}, headers=ADMIN).status_code == 400


def test_switch_refused_with_active_orders(app_client):
    c = app_client
    c.post("/api/admin/pause", headers=ADMIN)
    assert c.post("/api/orders", json={"name": "Bo", "drink_id": "daiquiri"}).status_code == 200
    r = c.post("/api/admin/menu/profile", json={"profile": "christmas"}, headers=ADMIN)
    assert r.status_code == 400 and "queue" in r.json()["detail"].lower()
    c.post("/api/admin/queue/clear", headers=ADMIN)
    assert c.post("/api/admin/menu/profile", json={"profile": "christmas"}, headers=ADMIN).status_code == 200
