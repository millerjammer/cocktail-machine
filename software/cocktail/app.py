"""FastAPI applications: guest, admin and kiosk listeners sharing ONE machine.

v25 splits the web UI over three ports (one process, one Machine):
  guest  (default 8000): ordering pages + guest API. The QR code points here.
  admin  (default 8001): admin UI + /api/admin/* (PIN) + the simulator page. Admin routes exist ONLY on this app.
  kiosk  (default 8002): full-screen iPad page: menu, queue, the 6 pucks, order status, QR to the guest port.
``create_app(role="all")`` builds a single app with every route (tests / quick dev); ``create_apps()`` builds the three.
"""
from __future__ import annotations

import asyncio
import json
import zlib
import hmac
import logging
import os
import pathlib
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .config import default_db, load_config, load_recipes, public_url
from .db import Store
from .events import Broadcaster
from .machine import Machine
from .qr import qr_png, wifi_payload

log = logging.getLogger("cocktail.app")
STATIC = pathlib.Path(__file__).parent / "static"


class OrderIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    drink_id: str
    ice: bool | None = None                          # optional-ice drinks: True = cup comes with ice (None = recipe default)
    client: str = Field(default="", max_length=64)   # random per-device id from the guest page (per-guest limit)


class TokenIn(BaseModel):
    token: str


class PumpPatch(BaseModel):
    ingredient: str | None = None
    ml_per_sec: float | None = Field(default=None, gt=0, le=50)
    capacity_ml: float | None = Field(default=None, gt=0)
    level_ml: float | None = Field(default=None, ge=0)
    enabled: bool | None = None
    refill: bool = False


class SecondsIn(BaseModel):
    seconds: float = Field(default=6.0, gt=0, le=60)
    speed: str = Field(default="fast", pattern="^(fast|slow)$")
    duty: int | None = Field(default=None, ge=0, le=255)


class CalibSet(BaseModel):
    measured_ml: float = Field(gt=0, le=2000)
    seconds: float | None = None
    speed: str | None = Field(default=None, pattern="^(fast|slow)$")


class PumpSpeedIn(BaseModel):
    fast_duty: int | None = Field(default=None, ge=1, le=255)
    slow_duty: int | None = Field(default=None, ge=1, le=255)
    min_start_duty: int | None = Field(default=None, ge=1, le=255)
    slow_ml_per_sec: float | None = Field(default=None, gt=0, le=50)
    slow_finish_ml: float | None = Field(default=None, ge=0, le=50)


class GramsIn(BaseModel):
    grams: float = Field(gt=0, le=5000)


class JogIn(BaseModel):
    indexes: int = Field(default=0, ge=-6, le=6)
    degrees: float = Field(default=0.0, ge=-360, le=360)
    steps: int = Field(default=0, ge=-200000, le=200000)


class IndexIn(BaseModel):
    index: int = Field(ge=0, le=5)


class TTSettings(BaseModel):
    steps_per_deg: float | None = Field(default=None, gt=0, le=1000)
    home_offset_deg: float | None = Field(default=None, ge=-60, le=60)
    offsets_deg: list[float] | None = None
    speed_deg_s: float | None = Field(default=None, gt=0, le=120)
    accel_deg_s2: float | None = Field(default=None, gt=0, le=1000)
    backlash_overshoot_deg: float | None = Field(default=None, ge=0, le=10)


class SpinSettings(BaseModel):
    park_deg: float | None = Field(default=None, ge=0, le=180)
    engage_deg: float | None = Field(default=None, ge=0, le=180)
    wheel_rpm: float | None = Field(default=None, gt=0, le=400)
    reverse_s: float | None = Field(default=None, gt=0, le=5)
    accel_deg_s2: float | None = Field(default=None, gt=0, le=50000)


class SpinTest(BaseModel):
    seconds: float = Field(default=6.0, gt=0, le=30)
    wheel_rpm: float | None = Field(default=None, gt=0, le=400)
    reverse_s: float | None = Field(default=None, gt=0, le=5)
    engage: bool = True


class DegIn(BaseModel):
    deg: float = Field(ge=0, le=180)


class ServoRaw(BaseModel):
    controller: str = Field(pattern="^(pca9685|maestro)$")
    channel: int = Field(ge=0, le=15)
    us: float | None = Field(default=None, ge=400, le=2600)


class OctopusPortIn(BaseModel):
    port: str | None = Field(default=None, max_length=120)   # "COM5", "/dev/ttyACM0"; null / "simulated" = sim Marlin


class GcodeIn(BaseModel):
    line: str = Field(min_length=1, max_length=96)


class EstopIn(BaseModel):
    on: bool = True


class DebugIn(BaseModel):
    enabled: bool


class EnableIn(BaseModel):
    enabled: bool


class WeighCal(BaseModel):
    seconds: float = Field(default=10.0, gt=0, le=60)
    speed: str = Field(default="fast", pattern="^(fast|slow)$")


class CupIn(BaseModel):
    puck_g: float | None = Field(default=None, ge=0, le=5000)       # what an EMPTY puck reads
    cup_min_g: float | None = Field(default=None, ge=1, le=2000)    # extra grams above the puck that mean "cup present"
    learn_pos: int | None = Field(default=None, ge=0, le=5)         # take puck_g from the scale at this stop
    settle_s: float | None = Field(default=None, ge=0, le=10)       # wait after the table stops before reading
    timeout_s: float | None = Field(default=None, ge=0.5, le=30)    # keep polling this long before deciding "no cup"
    consecutive: int | None = Field(default=None, ge=1, le=20)      # readings in a row that must agree
    stable_g: float | None = Field(default=None, ge=0.1, le=100)    # max spread of those readings


class RecipeIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    emoji: str = Field(default="", max_length=8)
    description: str = Field(default="", max_length=200)
    glass: str = Field(default="", max_length=60)
    finish: str = Field(default="", max_length=120)
    garnish: str = Field(default="", max_length=120)
    ingredients: dict[str, float] = Field(default_factory=dict)      # ingredient id -> ml
    spin: bool = False                                              # spin-mix at B after the pour
    mix_s: float | None = Field(default=None, ge=0, le=60)
    ice_g: float = Field(default=0, ge=0, le=400)                   # ice added by hand with the cup (guide)
    ice: str | None = Field(default=None, pattern="^(none|always|optional)$")   # None = "always" if ice_g > 0, else none
    ice_default: bool = False                                       # optional ice: pre-selected "Ice"?
    ice_reduction_pct: float | None = Field(default=None, ge=0, le=80)     # blank = global default


class IceDefaultIn(BaseModel):
    reduction_pct: float = Field(ge=0, le=80)


class HiddenIn(BaseModel):
    hidden: bool


class RestoreIn(BaseModel):
    id: str | None = None


class IngredientIn(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    abv: float = Field(default=0, ge=0, le=100)
    color: str = "#9ad0f5"
    density: float = Field(default=1.0, ge=0.3, le=3.0)


class ProfileIn(BaseModel):
    profile: str = Field(min_length=1, max_length=32)


class ThemeIn(BaseModel):
    mode: str = Field(pattern="^(auto|on|off)$")


class Runtime:
    """Config + one Store + one Machine shared by every listener. Started by the first app's lifespan,
    stopped by the last (ref-counted), so three uvicorn servers in one event loop share the same hardware."""

    def __init__(self, config_path: str | None = None, db_path: str | None = None,
                 overrides: dict[str, Any] | None = None, hardware: Any = None):
        self.cfg = load_config(config_path)
        for k, v in (overrides or {}).items():
            self.cfg["machine"][k] = v
        self.recipes = load_recipes(profile=self.cfg["machine"].get("menu_profile") or "classic")
        self.db_file = pathlib.Path(db_path or os.environ.get("COCKTAIL_DB") or default_db())
        self.db_file.parent.mkdir(parents=True, exist_ok=True)
        self.hardware = hardware
        self.machine: Machine | None = None
        self.store: Store | None = None
        self._refs = 0

    def acquire(self) -> None:
        if self._refs == 0:
            self.store = Store(str(self.db_file))
            self.machine = Machine(self.cfg, self.recipes, self.store, Broadcaster(), hardware=self.hardware)
            self.machine.start()
            log.info("Serving %s at %s", self.cfg["machine"].get("name"), public_url(self.cfg))
        self._refs += 1

    def release(self) -> None:
        self._refs -= 1
        if self._refs == 0 and self.machine is not None:
            self.machine.stop()
            self.store.close()
            self.machine = None

    def urls(self) -> dict[str, str]:
        base = public_url(self.cfg)
        host = base.rsplit(":", 1)[0] if base.count(":") >= 2 else base
        ports = self.cfg["machine"]["ports"]
        return {"guest": base + "/", "admin": f"{host}:{ports['admin']}/", "kiosk": f"{host}:{ports['kiosk']}/"}


ROLES = ("guest", "admin", "kiosk", "all")


def create_apps(config_path: str | None = None, db_path: str | None = None,
                overrides: dict[str, Any] | None = None, hardware: Any = None) -> dict[str, FastAPI]:
    rt = Runtime(config_path, db_path, overrides, hardware)
    return {r: create_app(role=r, runtime=rt) for r in ("guest", "admin", "kiosk")}


def create_app(config_path: str | None = None, db_path: str | None = None,
               overrides: dict[str, Any] | None = None, hardware: Any = None,
               role: str = "all", runtime: Runtime | None = None) -> FastAPI:
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}")
    rt = runtime or Runtime(config_path, db_path, overrides, hardware)
    cfg = rt.cfg

    def on(*roles: str) -> bool:
        return role == "all" or role in roles

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        rt.acquire()
        app.state.machine = rt.machine
        try:
            yield
        finally:
            rt.release()

    app = FastAPI(title=f"Cocktail Machine ({role})", version=__version__, lifespan=lifespan,
                  docs_url="/docs" if on("admin") else None, redoc_url=None,
                  openapi_url="/openapi.json" if on("admin") else None)
    app.state.role = role
    app.state.runtime = rt
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    def M() -> Machine:
        return rt.machine

    def require_admin(x_admin_pin: str | None = Header(default=None)) -> None:
        pin = str(cfg["machine"].get("admin_pin", ""))
        if not pin or not x_admin_pin or not hmac.compare_digest(x_admin_pin, pin):
            raise HTTPException(401, "Admin PIN required")

    def bad(exc: Exception) -> HTTPException:
        return HTTPException(400, str(exc))

    # ----------------------------------------------------------------- pages
    def page(name: str) -> FileResponse:
        return FileResponse(STATIC / name, headers={"Cache-Control": "no-cache"})

    home = {"guest": "guest.html", "admin": "admin.html", "kiosk": "kiosk.html", "all": "guest.html"}[role]

    @app.get("/", response_class=HTMLResponse)
    def root_page():
        return page(home)

    if on("admin"):
        @app.get("/admin", response_class=HTMLResponse)
        def admin_page():
            return page("admin.html")

        @app.get("/qr-card", response_class=HTMLResponse)
        def qr_card_page():
            return page("qrcard.html")

        @app.get("/sim", response_class=HTMLResponse)
        def sim_page():
            return page("sim.html")

    if on("kiosk"):
        @app.get("/kiosk", response_class=HTMLResponse)
        def kiosk_page():
            return page("kiosk.html")

        @app.get("/manifest.webmanifest")
        def manifest():
            return JSONResponse({"name": cfg["machine"].get("name", "Cocktail Machine"), "short_name": "Bar",
                                 "start_url": "/", "display": "fullscreen", "orientation": "landscape",
                                 "background_color": "#14101f", "theme_color": "#14101f",
                                 "icons": [{"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"}]},
                                media_type="application/manifest+json")

    @app.get("/healthz")
    def healthz():
        m = M()
        return {"ok": True, "version": __version__, "simulation": m.sim, "state": m.state, "role": role,
                "clients": m.events.count}

    # ------------------------------------------------------------------- QR
    @app.get("/qr.png")
    def qr_order(size: int = 12):
        # always the GUEST port (never an arbitrary URL, never the admin port)
        return Response(qr_png(public_url(cfg) + "/", box_size=max(4, min(size, 40))),
                        media_type="image/png", headers={"Cache-Control": "no-cache"})

    @app.get("/qr-wifi.png")
    def qr_wifi(size: int = 12):
        w = cfg.get("wifi") or {}
        if not w.get("ssid"):
            raise HTTPException(404, "wifi not configured")
        return Response(qr_png(wifi_payload(w["ssid"], w.get("password", ""), w.get("security", "WPA")),
                               box_size=max(4, min(size, 40))), media_type="image/png")

    @app.get("/api/info")
    def info():
        w = cfg.get("wifi") or {}
        out = {"name": cfg["machine"].get("name"), "url": public_url(cfg) + "/",
               "wifi_ssid": w.get("ssid") or None, "simulation": M().sim, "version": __version__, "role": role,
               "menu_profile": M().profile, "menu_title": M().recipes.get("title") or "", "theme": M().theme(),
               "pucks": M().tt.n}
        if on("admin"):
            out["urls"] = rt.urls()
        return out

    # ------------------------------------------------------- shared read-only
    @app.get("/api/menu")
    def menu():
        return {"drinks": M().menu()}

    @app.get("/api/state")
    def get_state():
        return M().snapshot()

    @app.get("/api/wait")
    def wait():
        return M().wait_info()

    @app.get("/api/throughput")
    def throughput():
        return M().throughput()

    @app.get("/api/orders/{order_id}")
    def get_order(order_id: int):
        o = M().store.get_order(order_id)
        if not o:
            raise HTTPException(404, "not found")
        o.pop("token", None)
        snap = M().snapshot()
        q = next((q for q in snap["queue"] if q["id"] == order_id), None)
        o["position"] = q["position"] if q else None
        for k in ("progress", "stages", "stages_done", "eta_s"):
            o[k] = q[k] if q else None
        if not q:
            o["progress"] = 1.0 if o["status"] == "done" else 0.0
        return o

    @app.get("/api/events")
    async def events(request: Request):
        m = M()
        q = m.events.subscribe()
        # gzip the stream (sync-flushed per message): consecutive snapshots are ~95% identical
        gz = bool(cfg["machine"].get("sse_gzip", True)) and "gzip" in request.headers.get("accept-encoding", "")
        z = zlib.compressobj(6, zlib.DEFLATED, 31) if gz else None

        def enc(text: str):
            return z.compress(text.encode()) + z.flush(zlib.Z_SYNC_FLUSH) if z else text

        async def gen():
            try:
                yield enc("retry: 2000\n\n")
                yield enc(f"data: {json.dumps(m.snapshot(), default=str)}\n\n")
                gap = float(cfg["machine"].get("sse_min_interval_s", 0.5))
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        data = await asyncio.wait_for(q.get(), timeout=15)
                    except asyncio.TimeoutError:
                        yield enc(": keepalive\n\n")
                        continue
                    while not q.empty():          # coalesce: a phone only needs the newest snapshot
                        data = q.get_nowait()
                    yield enc(f"data: {data}\n\n")
                    if gap > 0:
                        await asyncio.sleep(gap)
            finally:
                m.events.unsubscribe(q)

        headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        if gz:
            headers["Content-Encoding"] = "gzip"
            headers["Vary"] = "Accept-Encoding"
        return StreamingResponse(gen(), media_type="text/event-stream", headers=headers)

    # ----------------------------------------------------------------- guest
    if on("guest"):
        @app.post("/api/orders")
        def create_order(body: OrderIn):
            try:
                o = M().place_order(body.name, body.drink_id, body.client, body.ice)
            except ValueError as exc:
                raise bad(exc)
            q = next((x for x in M().snapshot()["queue"] if x["id"] == o["id"]), None)
            return {"id": o["id"], "token": o["token"], "guest": o["guest"], "drink": o["drink_name"],
                    "status": o["status"], "position": q["position"] if q else None, "eta_s": q["eta_s"] if q else None,
                    "ice": bool(o["ice"]), "expected_ml": o["expected_ml"]}

        @app.post("/api/orders/{order_id}/go")
        def order_go(order_id: int, body: TokenIn):
            if not M().guest_go(order_id, body.token):
                raise HTTPException(409, "Not your turn yet")
            return {"ok": True}

        @app.post("/api/orders/{order_id}/cancel")
        def order_cancel(order_id: int, body: TokenIn):
            if not M().guest_cancel(order_id, body.token):
                raise HTTPException(409, "Can't cancel - it may already be pouring")
            return {"ok": True}

    if on("admin"):
        _admin_routes(app, M, require_admin, bad, cfg, rt)
        from .simapi import register_sim
        register_sim(app, M, require_admin)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):  # pragma: no cover
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse({"detail": "internal error"}, status_code=500)

    return app


def _admin_routes(app: FastAPI, M, require_admin, bad, cfg: dict[str, Any], rt: Runtime) -> None:
    admin = [Depends(require_admin)]

    def maint(fn, *args, **kw):
        try:
            r = fn(*args, **kw)
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(409, str(exc))
        return r if isinstance(r, (dict, list)) else {"ok": True}

    @app.post("/api/admin/login", dependencies=admin)
    def admin_login():
        return {"ok": True}

    @app.get("/api/admin/status", dependencies=admin)
    def admin_status():
        m = M()
        snap = m.snapshot()
        snap["pumps"] = m.store.list_pumps()
        snap["pump_outputs"] = {str(k): v for k, v in m.bank.outputs.items()}
        snap["pump_speeds"] = {str(k): v for k, v in m.pump_speed_info().items()}
        snap["pump_levels"] = {str(k): m.bank.level(k) for k in m.bank.outputs}
        snap["pump_calibration"] = {str(k): v for k, v in m._calib_result.items()}
        snap["ingredients"] = m.ingredients
        snap["menu"] = m.menu_info()
        snap["recipes"] = m.recipes_admin()
        snap["scale"] = m.scale_read(live=False)          # the status poll never touches the load cells
        snap["scales"] = m.scales_info(live=False)        # (the Scales panel polls /api/admin/scales)
        snap["turntable"] = m.tt.settings() | {"x": round(m.tt.x, 3), "on_stop": m.tt.on_stop}
        snap["spin"] = m.mixer.settings()
        snap["servos"] = m.hw.servos.status()
        snap["octopus_status"] = m.octopus_status()
        snap["stats"] = m.store.stats()
        snap["throughput"] = m.throughput()
        snap["wait"] = m.wait_info(snap["queue"])
        snap["low_level_ml"] = cfg["machine"].get("low_level_warn_ml", 120)
        snap["url"] = public_url(cfg) + "/"
        snap["urls"] = rt.urls()
        snap["glass_min_g"] = m.glass_min_g
        snap["cup"] = m.cup_info()
        snap["debug"] = m.debug_on
        return snap

    # ---------------------------------------------------------------- pumps
    @app.patch("/api/admin/pumps/{pump_id}", dependencies=admin)
    def patch_pump(pump_id: int, body: PumpPatch):
        m = M()
        p = m.store.get_pump(pump_id)
        if not p:
            raise HTTPException(404, "no such pump")
        if body.ingredient is not None and body.ingredient not in m.ingredients and body.ingredient != "":
            raise HTTPException(400, "unknown ingredient")
        fields = body.model_dump(exclude={"refill"}, exclude_none=True)
        if body.ingredient == "":
            fields["ingredient"] = None
        if body.refill:
            fields["level_ml"] = fields.get("capacity_ml", p["capacity_ml"])
        p = m.store.update_pump(pump_id, **fields)
        m._load_pump_speeds()
        m.publish(force=True)
        return p

    @app.post("/api/admin/pumps/reset", dependencies=admin)
    def reset_pumps():
        m = M()
        m.store.seed_pumps(cfg.get("pumps", []), force=True)
        return m.store.list_pumps()

    @app.post("/api/admin/pumps/{pump_id}/prime", dependencies=admin)
    def prime(pump_id: int, body: SecondsIn):
        return maint(M().prime, pump_id, body.seconds)

    @app.post("/api/admin/pumps/{pump_id}/run", dependencies=admin)
    def run_pump(pump_id: int, body: SecondsIn):
        return maint(M().run_pump, pump_id, body.seconds, body.speed, body.duty)

    @app.post("/api/admin/pumps/{pump_id}/calibrate/run", dependencies=admin)
    def calib_run(pump_id: int, body: SecondsIn):
        return maint(M().calibrate_run, pump_id, body.seconds, body.speed)

    @app.post("/api/admin/pumps/{pump_id}/speed", dependencies=admin)
    def pump_speed(pump_id: int, body: PumpSpeedIn):
        try:
            return M().pump_speed_settings(pump_id, **body.model_dump(exclude_none=True))
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/pumps/{pump_id}/calibrate/set", dependencies=admin)
    def calib_set(pump_id: int, body: CalibSet):
        try:
            return M().calibrate_set(pump_id, body.measured_ml, body.seconds, body.speed)
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/pumps/{pump_id}/calibrate/weigh", dependencies=admin)
    def calib_weigh(pump_id: int, body: WeighCal):
        return maint(M().calibrate_weigh, pump_id, body.seconds, speed=body.speed)

    @app.post("/api/admin/clean", dependencies=admin)
    def clean(body: SecondsIn):
        return maint(M().clean, body.seconds)

    # ----------------------------------------------------------- bar control
    @app.post("/api/admin/stop", dependencies=admin)
    def stop():
        M().stop_maintenance()
        return {"ok": True}

    @app.post("/api/admin/estop", dependencies=admin)
    def estop(body: EstopIn):
        M().soft_estop(body.on)
        return {"ok": True, "estop": M().inputs.estop_pressed()}

    @app.post("/api/admin/pause", dependencies=admin)
    def pause():
        M().set_paused(True)
        return {"ok": True}

    @app.post("/api/admin/resume", dependencies=admin)
    def resume():
        m = M()
        if m.manual:
            maint(m.exit_manual)                  # re-homes first if the table isn't on a known stop
        m.set_paused(False)
        return {"ok": True}

    @app.post("/api/admin/manual", dependencies=admin)
    def manual(body: EstopIn):
        return maint(M().set_manual, body.on)

    @app.post("/api/admin/orders/{order_id}/cancel", dependencies=admin)
    def admin_cancel(order_id: int):
        if not M().admin_cancel(order_id):
            raise HTTPException(409, "cannot cancel")
        return {"ok": True}

    @app.post("/api/admin/orders/{order_id}/go", dependencies=admin)
    def admin_go(order_id: int):
        m = M()
        o = m.store.get_order(order_id)
        if not o or not m.guest_go(order_id, o["token"]):
            raise HTTPException(409, "order is not waiting for a glass")
        return {"ok": True}

    @app.post("/api/admin/queue/clear", dependencies=admin)
    def clear_queue():
        n = M().store.clear_queue()
        M().publish(force=True)
        return {"cleared": n}

    # --------------------------------------------------------------- scales
    @app.get("/api/admin/scales", dependencies=admin)
    def scales():
        return M().scales_info()

    @app.post("/api/admin/cup", dependencies=admin)
    def cup_settings(body: CupIn):
        try:
            return M().cup_settings(**body.model_dump())
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/scales/{pos}/enable", dependencies=admin)
    def scale_enable(pos: int, body: EnableIn):
        try:
            return M().scale_enable(pos, body.enabled)
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/scales/{pos}/tare", dependencies=admin)
    def scale_tare_pos(pos: int):
        try:
            return M().scale_tare_pos(pos)
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/scales/{pos}/calibrate", dependencies=admin)
    def scale_cal_pos(pos: int, body: GramsIn):
        try:
            return M().scale_calibrate_pos(pos, body.grams)
        except ValueError as exc:
            raise bad(exc)

    @app.get("/api/admin/scale", dependencies=admin)          # v22: the pour-station cell
    def scale():
        return M().scale_read()

    @app.post("/api/admin/scale/tare", dependencies=admin)
    def scale_tare():
        try:
            return M().scale_tare()
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/scale/calibrate", dependencies=admin)
    def scale_cal(body: GramsIn):
        try:
            return M().scale_calibrate(body.grams)
        except (ValueError, RuntimeError) as exc:
            raise bad(exc)

    # ------------------------------------------------------------ turntable
    @app.post("/api/admin/home", dependencies=admin)
    def home():
        return maint(M().admin_home)

    @app.post("/api/admin/turntable/jog", dependencies=admin)
    def jog(body: JogIn):
        return maint(M().admin_jog, body.indexes, body.degrees, body.steps)

    @app.post("/api/admin/turntable/goto", dependencies=admin)
    def tt_goto(body: IndexIn):
        return maint(M().turntable_goto, body.index)

    @app.post("/api/admin/turntable/test", dependencies=admin)
    def tt_test():
        return maint(M().turntable_test)

    @app.post("/api/admin/turntable/set-home-here", dependencies=admin)
    def tt_set_home_here():
        return maint(M().turntable_set_home_here)

    @app.post("/api/admin/debug", dependencies=admin)
    def set_debug(body: DebugIn):
        return M().set_debug(body.enabled)

    @app.post("/api/admin/turntable/save-offset", dependencies=admin)
    def tt_save_offset():
        return maint(M().turntable_save_offset)

    @app.post("/api/admin/turntable/settings", dependencies=admin)
    def tt_settings(body: TTSettings):
        return maint(M().turntable_settings, **body.model_dump(exclude_none=True))

    @app.get("/api/admin/interlocks", dependencies=admin)
    def interlocks():
        m = M()
        return {"rotation": m.il.rotation_blockers(), "station": m.il.station_blocker(),
                "homed": m.tt.homed, "arm": m.mixer.arm, "octopus": m.hw.octopus.connected}

    # ------------------------------------------------------------- spin-mix
    @app.post("/api/admin/spin/settings", dependencies=admin)
    def spin_settings(body: SpinSettings):
        return maint(M().spin_settings, **body.model_dump(exclude_none=True))

    @app.post("/api/admin/spin/enable", dependencies=admin)
    def spin_enable(body: EnableIn):
        return maint(M().spin_enable, body.enabled)

    @app.post("/api/admin/spin/servo", dependencies=admin)
    def spin_servo(body: DegIn):
        return maint(M().spin_servo, body.deg)

    @app.post("/api/admin/spin/park", dependencies=admin)
    def spin_park():
        return maint(M().spin_park)

    @app.post("/api/admin/spin/test", dependencies=admin)
    def spin_test(body: SpinTest):
        return maint(M().spin_test, body.seconds, body.wheel_rpm, body.reverse_s, body.engage)

    @app.post("/api/admin/servo", dependencies=admin)
    def servo_raw(body: ServoRaw):
        return maint(M().servo_raw, body.controller, body.channel, body.us)

    # -------------------------------------------------------------- Octopus
    @app.get("/api/admin/octopus", dependencies=admin)
    def octopus():
        return M().octopus_query()

    @app.post("/api/admin/octopus/send", dependencies=admin)
    def octopus_send(body: GcodeIn):
        return maint(M().octopus_send, body.line)

    @app.post("/api/admin/octopus/reconnect", dependencies=admin)
    def octopus_reconnect():
        return maint(M().octopus_reconnect)

    @app.get("/api/admin/octopus/ports", dependencies=admin)
    def octopus_ports():
        return M().octopus_ports()

    @app.post("/api/admin/octopus/port", dependencies=admin)
    def octopus_port(body: OctopusPortIn):
        try:
            return M().octopus_use_port(body.port)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
        except RuntimeError as exc:
            raise HTTPException(409, str(exc))

    # ---------------------------------------------------------------- menus
    # ------------------------------------------------------- recipe editor (stored in the DB, not the YAML)
    @app.get("/api/admin/recipes", dependencies=admin)
    def admin_recipes():
        return M().recipes_admin()

    @app.post("/api/admin/recipes", dependencies=admin)
    def recipe_create(body: RecipeIn):
        return maint(M().recipe_save, body.model_dump())

    @app.put("/api/admin/recipes/{drink_id}", dependencies=admin)
    def recipe_edit(drink_id: str, body: RecipeIn):
        return maint(M().recipe_save, body.model_dump(), drink_id)

    @app.delete("/api/admin/recipes/{drink_id}", dependencies=admin)
    def recipe_delete(drink_id: str):
        return maint(M().recipe_delete, drink_id)

    @app.post("/api/admin/recipes/{drink_id}/hidden", dependencies=admin)
    def recipe_hide(drink_id: str, body: HiddenIn):
        return maint(M().recipe_hide, drink_id, body.hidden)

    @app.post("/api/admin/recipes-ice", dependencies=admin)
    def recipe_ice_default(body: IceDefaultIn):
        return maint(M().set_ice_reduction, body.reduction_pct)

    @app.post("/api/admin/recipes-restore", dependencies=admin)
    def recipe_restore(body: RestoreIn):
        return maint(M().recipe_restore, body.id)

    @app.post("/api/admin/ingredients", dependencies=admin)
    def ingredient_create(body: IngredientIn):
        return maint(M().ingredient_save, body.model_dump())

    @app.delete("/api/admin/ingredients/{ing_id}", dependencies=admin)
    def ingredient_remove(ing_id: str):
        return maint(M().ingredient_delete, ing_id)

    @app.get("/api/admin/menu", dependencies=admin)
    def admin_menu():
        return M().menu_info()

    @app.post("/api/admin/menu/profile", dependencies=admin)
    def admin_menu_profile(body: ProfileIn):
        try:
            return M().set_menu_profile(body.profile)
        except (ValueError, OSError) as exc:
            raise bad(exc)

    @app.post("/api/admin/menu/loadout", dependencies=admin)
    def admin_menu_loadout():
        try:
            return M().apply_loadout()
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/menu/theme", dependencies=admin)
    def admin_menu_theme(body: ThemeIn):
        return M().set_theme_mode(body.mode)
