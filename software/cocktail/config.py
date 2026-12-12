"""Configuration loading (YAML) with environment overrides."""
from __future__ import annotations

import os
import pathlib
import socket
from typing import Any

import yaml

SOFTWARE_DIR = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = SOFTWARE_DIR / "config" / "config.yaml"
DEFAULT_RECIPES = SOFTWARE_DIR / "config" / "recipes.yaml"
def default_db() -> pathlib.Path:
    """SQLite file in a user-writable folder. Windows: %LOCALAPPDATA%\\cocktail-machine\\cocktail.db (so the repo
    folder can be read-only / synced); Linux/Pi: software/data/cocktail.db. Override with --db or COCKTAIL_DB."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(pathlib.Path.home() / "AppData" / "Local")
        return pathlib.Path(base) / "cocktail-machine" / "cocktail.db"
    return SOFTWARE_DIR / "data" / "cocktail.db"


DEFAULT_DB = default_db()


def _load_yaml(path: pathlib.Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def is_raspberry_pi() -> bool:
    try:
        with open("/proc/device-tree/model", "rb") as fh:
            return b"Raspberry Pi" in fh.read()
    except OSError:
        return False


PUMP_KINDS = ("mcp", "pcf", "exp", "gpio", "fan", "pca", "m42")


def check_pump_outputs(cfg: dict[str, Any]) -> None:
    """Fail early (at load) on a bad pump output spec, or a PCA9685 channel used twice / by pump AND servo."""
    seen: dict[int, int] = {}
    for p in cfg.get("pumps") or []:
        spec = p.get("out")
        if spec is None:
            continue
        kind, _, arg = str(spec).partition(":")
        kind = kind.strip().lower()
        if kind not in PUMP_KINDS or not arg.strip().lstrip("-").isdigit():
            raise ValueError(f"pump {p.get('id')}: bad output {spec!r} (mcp:N | pcf:N | gpio:N | fan:N | pca:N | m42:PIN)")
        if kind == "pca":
            ch = int(arg)
            if not 0 <= ch <= 15:
                raise ValueError(f"pump {p.get('id')}: {spec!r} - PCA9685 channels are 0-15")
            if ch in seen:
                raise ValueError(f"pumps {seen[ch]} and {p.get('id')} both use PCA9685 channel {ch}")
            seen[ch] = p.get("id")
    for name, s in ((cfg.get("hardware") or {}).get("servos") or {}).items():
        if str(s.get("controller", "pca9685")) == "pca9685" and int(s.get("channel", 0)) in seen:
            raise ValueError(f"servo {name!r} and pump {seen[int(s.get('channel', 0))]} both use PCA9685 "
                             f"channel {s.get('channel', 0)}")


def load_config(path: str | os.PathLike | None = None) -> dict[str, Any]:
    path = pathlib.Path(path or os.environ.get("COCKTAIL_CONFIG") or DEFAULT_CONFIG)
    cfg = _load_yaml(path)
    m = cfg.setdefault("machine", {})
    # environment overrides (handy for dev / tests / systemd drop-ins)
    if os.environ.get("COCKTAIL_SIM") is not None:
        m["simulation"] = os.environ["COCKTAIL_SIM"].lower() in ("1", "true", "yes")
    if os.environ.get("COCKTAIL_SIM_SPEED"):
        m["sim_speed"] = float(os.environ["COCKTAIL_SIM_SPEED"])
    ports = m.setdefault("ports", {})
    if not isinstance(ports, dict):
        ports = m["ports"] = {}
    for role, dflt in (("guest", 8000), ("admin", 8001), ("kiosk", 8002)):
        ports.setdefault(role, dflt)
        env = os.environ.get(f"COCKTAIL_{role.upper()}_PORT")
        if env:
            ports[role] = int(env)
    if os.environ.get("COCKTAIL_PORT"):          # v22 name: the guest port
        ports["guest"] = int(os.environ["COCKTAIL_PORT"])
    m["port"] = int(ports["guest"])
    if os.environ.get("COCKTAIL_ADMIN_PIN"):
        m["admin_pin"] = os.environ["COCKTAIL_ADMIN_PIN"]
    sim = m.get("simulation", "auto")
    if sim == "auto" or sim is None:
        sim = not is_raspberry_pi()
    m["simulation"] = bool(sim)
    m.setdefault("sim_speed", 1.0)
    m.setdefault("menu_profile", "classic")
    m.setdefault("seasonal_theme", "auto")   # auto (follow the menu profile) | on | off
    if os.environ.get("COCKTAIL_MENU"):
        m["menu_profile"] = os.environ["COCKTAIL_MENU"]
        m["menu_forced"] = True       # an explicit --menu / COCKTAIL_MENU beats the menu last picked in Admin
    hw = cfg.setdefault("hardware", {})
    hw.setdefault("scales", [])
    hw.setdefault("servos", {"spin_arm": {"controller": "pca9685", "channel": 15, "park_deg": 112, "engage_deg": 90}})
    hw.setdefault("expander", {"type": "mcp23017", "bus": 1, "address": 0x20})
    check_pump_outputs(cfg)
    cfg.setdefault("wifi", {})
    car = cfg.setdefault("carousel", {})
    for k, v in {"slots": 6, "labels": ["S", "D", "A", "N", "B", "C"], "stations": {"load": 0, "pour": 3, "mix": 4},
                 "motor_steps_per_rev": 200, "microsteps": 16, "gear_ratio": 6.0, "index_speed_deg_s": 45,
                 "accel_deg_s2": 120, "home_speed_deg_s": 15, "home_offset_deg": 0.0, "backlash_overshoot_deg": 2.0, "travel_margin_deg": 20.0,
                 "drip_delay_s": 2.0, "load_wait_s": 25}.items():
        car.setdefault(k, v)
    if int(car["slots"]) != 6:
        raise ValueError("v25 has exactly 6 pucks (carousel.slots must be 6)")
    for st in ("load", "pour"):
        if st not in car["stations"]:
            raise ValueError(f"carousel.stations needs '{st}'")
    cfg.setdefault("spin", {}).setdefault("enabled", True)
    cfg.setdefault("octopus", {})
    hyb = os.environ.get("COCKTAIL_OCTOPUS_PORT")
    if hyb:                                   # hybrid sim: this real Octopus port (e.g. COM5); the CLI --octopus wins
        cfg["octopus"]["hybrid_port"] = hyb
    return cfg


DEFAULT_DRINK_EMOJI = "🍹"


def drink_emoji(drink: dict[str, Any] | None) -> str:
    """Recipe emoji, or a generic cocktail glass if the recipe left it blank."""
    e = (drink or {}).get("emoji")
    if isinstance(e, str) and e.strip():
        return e.strip()
    return DEFAULT_DRINK_EMOJI


PROFILE_RE = __import__("re").compile(r"^[a-z0-9_]{1,32}$")


def profile_path(profile: str) -> pathlib.Path:
    """Menu profiles: 'classic' = config/recipes.yaml, anything else = config/recipes_<name>.yaml."""
    if not PROFILE_RE.match(profile or ""):
        raise ValueError(f"bad menu profile name {profile!r}")
    return DEFAULT_RECIPES if profile == "classic" else DEFAULT_RECIPES.with_name(f"recipes_{profile}.yaml")


def list_profiles() -> list[dict[str, Any]]:
    out = []
    names = ["classic"] + sorted(p.stem[len("recipes_"):] for p in DEFAULT_RECIPES.parent.glob("recipes_*.yaml"))
    for n in names:
        try:
            d = _load_yaml(profile_path(n))
        except (OSError, ValueError):
            continue
        out.append({"id": n, "name": d.get("title") or n.title(), "theme": d.get("theme") or "",
                    "drinks": len(d.get("drinks") or [])})
    return out


def load_recipes(path: str | os.PathLike | None = None, profile: str | None = None) -> dict[str, Any]:
    """Load + validate a recipe file. Precedence: explicit path, $COCKTAIL_RECIPES, named profile, classic."""
    if path or os.environ.get("COCKTAIL_RECIPES"):
        path, name = pathlib.Path(path or os.environ["COCKTAIL_RECIPES"]), "custom"
    else:
        name = profile or "classic"
        path = profile_path(name)
    data = _load_yaml(path)
    validate_recipes(data)
    data["profile"] = name
    return data


def validate_recipes(data: dict[str, Any]) -> None:
    ingredients = data.get("ingredients") or {}
    seen = set()
    for d in data.get("drinks") or []:
        if d["id"] in seen:
            raise ValueError(f"duplicate drink id {d['id']}")
        seen.add(d["id"])
        if not d.get("ingredients"):
            raise ValueError(f"drink {d['id']} has no ingredients")
        for ing, ml in d["ingredients"].items():
            if ing not in ingredients:
                raise ValueError(f"drink {d['id']}: unknown ingredient '{ing}'")
            if not (0 < float(ml) <= 500):
                raise ValueError(f"drink {d['id']}: bad volume for {ing}: {ml}")
        method = d.setdefault("method", "build")
        if method == "stir":                      # v22 recipes: "stir at station D" is now spin-mix at station B
            method = d["method"] = "mix"
        if method not in ("build", "mix"):
            raise ValueError(f"drink {d['id']}: method must be build or mix")
        d["ice_g"] = float(d.get("ice_g", 0) or 0)          # v25: ice is added BY HAND with the cup (guide only)
        if not (0 <= d["ice_g"] <= 400):
            raise ValueError(f"drink {d['id']}: ice_g out of range")
        # ice option: none (no ice) | always (the recipe is built with ice) | optional (guest chooses at order time)
        ice = str(d.get("ice") or ("always" if d["ice_g"] > 0 else "none")).lower()
        if ice not in ("none", "always", "optional"):
            raise ValueError(f"drink {d['id']}: ice must be none, always or optional")
        if ice == "none":
            d["ice_g"] = 0.0
        elif d["ice_g"] <= 0:
            d["ice_g"] = 120.0                       # grams of ice to put in the cup (guide shown to the guest)
        d["ice"] = ice
        d["ice_default"] = bool(d.get("ice_default", False))      # optional ice: pre-selected on the order screen?
        red = d.get("ice_reduction_pct")                          # None = use the global default (Admin / config)
        if red is not None:
            red = float(red)
            if not 0 <= red <= 80:
                raise ValueError(f"drink {d['id']}: ice_reduction_pct must be 0-80")
        d["ice_reduction_pct"] = red
        mix_s = d.pop("stir_s", None) if d.get("mix_s") is None else d.get("mix_s")
        d.pop("stir_s", None)
        d["mix_s"] = float(mix_s or (10 if method == "mix" else 0))
        if method == "mix" and not (3 <= d["mix_s"] <= 30):
            raise ValueError(f"drink {d['id']}: mix_s must be 3-30 s")
        d["emoji"] = drink_emoji(d)
        # hand-poured toppers (sparkling wine, soda, ginger beer): never pumped - carbonation dies in a peristaltic pump
        tops = d.setdefault("top", []) or []
        if not isinstance(tops, list):
            raise ValueError(f"drink {d['id']}: top must be a list")
        for t in tops:
            if not t.get("name") or not (0 < float(t.get("ml", 0)) <= 300):
                raise ValueError(f"drink {d['id']}: bad top {t}")
            t["ml"] = float(t["ml"]); t["abv"] = float(t.get("abv", 0) or 0)
    lo = data.get("loadout")
    if lo is not None:
        for pid, spec in lo.items():
            ing = spec.get("ingredient") if isinstance(spec, dict) else spec
            if ing and ing not in ingredients:
                raise ValueError(f"loadout pump {pid}: unknown ingredient '{ing}'")


def _ip_rank(ip: str) -> int:
    """Lower = more likely the address phones on the same Wi-Fi can reach."""
    if ip.startswith("192.168."):
        return 0
    if ip.startswith("10."):
        return 1
    if ip.startswith("172."):
        second = int(ip.split(".")[1])
        if 16 <= second <= 31:
            return 3 if second == 17 else 2          # 172.17.x is usually Docker's bridge
    if ip.startswith(("127.", "169.254.", "0.")):
        return 9
    return 5


def lan_ips() -> list[str]:
    """Every IPv4 address this computer has that isn't loopback, best first (no packets are sent)."""
    found: list[str] = []
    for probe in ("192.168.1.1", "10.255.255.255", "8.8.8.8"):     # UDP connect() only picks a route
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((probe, 1))
            found.append(s.getsockname()[0])
        except OSError:
            pass
        finally:
            s.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(str(info[4][0]))
    except OSError:
        pass
    out: list[str] = []
    for ip in found:
        if ip not in out and _ip_rank(ip) < 9:
            out.append(ip)
    return sorted(out, key=_ip_rank)


def local_ip() -> str:
    """Best-effort primary LAN IP. Override with COCKTAIL_HOST_IP (e.g. in Docker or with a VPN up)."""
    if os.environ.get("COCKTAIL_HOST_IP"):
        return os.environ["COCKTAIL_HOST_IP"].strip()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))          # the default route's interface
        primary = s.getsockname()[0]
    except OSError:
        primary = ""
    finally:
        s.close()
    ips = lan_ips()
    if primary and _ip_rank(primary) < 9 and (not ips or _ip_rank(primary) <= _ip_rank(ips[0])):
        return primary
    return ips[0] if ips else (primary or "127.0.0.1")


def public_url(cfg: dict[str, Any]) -> str:
    m = cfg["machine"]
    if os.environ.get("COCKTAIL_PUBLIC_URL"):
        return os.environ["COCKTAIL_PUBLIC_URL"].rstrip("/")
    if m.get("public_url"):
        return m["public_url"].rstrip("/")
    port = int((m.get("ports") or {}).get("guest", m.get("port", 80)))
    host = local_ip()
    return f"http://{host}" if port == 80 else f"http://{host}:{port}"
