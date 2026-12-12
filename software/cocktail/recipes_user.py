"""User recipe edits made in Admin: stored in the database (settings key `recipe_overlay`), layered over the YAML menu.

A `git pull` only changes the YAML; the overlay lives in data/cocktail.db (never tracked, never overwritten by deploy).
Overlay shape::

    {"drinks": {id: full drink dict},      # new drinks, and edited copies of built-in ones (replace the YAML entry)
     "deleted": [id, ...],                 # built-in (YAML) drinks removed in Admin - stays removed across restarts/pulls
     "hidden": [id, ...],                  # drinks kept but not shown to guests
     "ingredients": {id: {name, abv, color, density}}}   # extra catalog ingredients (e.g. tonic) for pumps / recipes
"""
from __future__ import annotations

import logging
import re
from typing import Any

from .config import drink_emoji, validate_recipes

log = logging.getLogger("cocktail.recipes")

OVERLAY_KEY = "recipe_overlay"
ID_RE = re.compile(r"^[a-z0-9_]{1,40}$")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
DEFAULT_COLORS = ["#9ad0f5", "#4a90d9"]


def empty_overlay() -> dict[str, Any]:
    return {"drinks": {}, "deleted": [], "hidden": [], "ingredients": {}}


def load_overlay(raw: Any) -> dict[str, Any]:
    ov = empty_overlay()
    if isinstance(raw, dict):
        if isinstance(raw.get("drinks"), dict):
            ov["drinks"] = {str(k): v for k, v in raw["drinks"].items() if isinstance(v, dict)}
        for k in ("deleted", "hidden"):
            if isinstance(raw.get(k), list):
                ov[k] = [str(x) for x in raw[k]]
        if isinstance(raw.get("ingredients"), dict):
            ov["ingredients"] = {str(k): v for k, v in raw["ingredients"].items() if isinstance(v, dict)}
    return ov


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")[:32].strip("_")
    return s or "drink"


def unique_id(base: str, taken: set[str]) -> str:
    if base not in taken:
        return base
    n = 2
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def apply_overlay(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    """Merge the overlay into a freshly loaded recipe file. Returns a new dict; `base` is not modified."""
    out = dict(base)
    ings = {**(base.get("ingredients") or {}), **overlay["ingredients"]}
    deleted, hidden = set(overlay["deleted"]), set(overlay["hidden"])
    base_ids = {d["id"] for d in base.get("drinks") or []}
    drinks: list[dict[str, Any]] = []

    def add(d: dict[str, Any], source: str) -> None:
        missing = [i for i in d.get("ingredients", {}) if i not in ings]
        if missing:
            log.warning("recipe %s skipped: unknown ingredient(s) %s", d.get("id"), ", ".join(missing))
            return
        d = dict(d)
        d["hidden"] = d["id"] in hidden
        d["source"] = source
        drinks.append(d)

    for d in base.get("drinks") or []:
        if d["id"] in deleted:
            continue
        if d["id"] in overlay["drinks"]:
            add(overlay["drinks"][d["id"]], "edited")
        else:
            add(d, "built-in")
    for did, d in overlay["drinks"].items():
        if did not in base_ids:
            add(d, "custom")
    out["ingredients"] = ings
    out["drinks"] = drinks
    return out


def _text(raw: dict[str, Any], key: str, limit: int) -> str:
    v = raw.get(key)
    return " ".join(str(v).split())[:limit] if v is not None else ""


def build_drink(raw: dict[str, Any], ingredients: dict[str, Any], drink_id: str,
                existing: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate Admin form data into a normalised drink dict (raises ValueError with a readable message).
    `existing` keeps fields the form doesn't edit (tags, toppers, base...) when editing a drink."""
    d = {k: v for k, v in (existing or {}).items() if k not in ("hidden", "source")}
    d["id"] = drink_id
    name = _text(raw, "name", 40)
    if not name:
        raise ValueError("Give the drink a name")
    d["name"] = name
    d["emoji"] = _text(raw, "emoji", 8)
    for key, lim in (("description", 200), ("glass", 60), ("finish", 120), ("garnish", 120)):
        if key in raw:
            d[key] = _text(raw, key, lim)
    ings: dict[str, float] = {}
    for ing, ml in (raw.get("ingredients") or {}).items():
        try:
            ml = float(ml)
        except (TypeError, ValueError):
            raise ValueError(f"Amount for {ing} must be a number") from None
        if ml <= 0:
            continue                                    # blank / 0 rows are ignored
        if ing not in ingredients:
            raise ValueError(f"Unknown ingredient '{ing}'")
        ings[ing] = round(ml, 1)
    if not ings:
        raise ValueError("Add at least one ingredient with an amount in ml")
    d["ingredients"] = ings
    d["method"] = "mix" if raw.get("spin") else "build"
    mix_s = raw.get("mix_s")
    d["mix_s"] = float(mix_s) if mix_s not in (None, "") else (float(d.get("mix_s") or 10) if d["method"] == "mix" else 0)
    if d["method"] == "mix" and d["mix_s"] == 0:
        d["mix_s"] = 10.0
    d["ice_g"] = float(raw.get("ice_g") or 0)
    d["ice"] = str(raw.get("ice") or ("always" if d["ice_g"] > 0 else "none")).lower()
    d["ice_default"] = bool(raw.get("ice_default"))
    red = raw.get("ice_reduction_pct")
    d["ice_reduction_pct"] = None if red in (None, "") else float(red)
    cols = raw.get("colors")
    if isinstance(cols, list) and len(cols) == 2 and all(isinstance(c, str) and HEX_RE.match(c) for c in cols):
        d["colors"] = list(cols)
    elif not d.get("colors"):
        picks = [ingredients[i].get("color") for i in ings if HEX_RE.match(str(ingredients[i].get("color") or ""))]
        d["colors"] = (picks + picks)[:2] if len(picks) == 1 else picks[:2] if picks else list(DEFAULT_COLORS)
    data = {"ingredients": ingredients, "drinks": [d]}
    validate_recipes(data)
    d = data["drinks"][0]
    d["emoji"] = drink_emoji(d)
    return d


def build_ingredient(raw: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = _text(raw, "name", 32)
    if not name:
        raise ValueError("Give the ingredient a name")
    try:
        abv = float(raw.get("abv") or 0)
        density = float(raw.get("density") or 1.0)
    except (TypeError, ValueError):
        raise ValueError("ABV and density must be numbers") from None
    if not 0 <= abv <= 100:
        raise ValueError("ABV must be 0-100 %")
    if not 0.3 <= density <= 3.0:
        raise ValueError("Density must be 0.3-3 g/ml")
    color = str(raw.get("color") or "#9ad0f5")
    if not HEX_RE.match(color):
        raise ValueError("Colour must look like #aabbcc")
    spec: dict[str, Any] = {"name": name, "abv": abv, "color": color}
    if density != 1.0:
        spec["density"] = density
    return slugify(name), spec
