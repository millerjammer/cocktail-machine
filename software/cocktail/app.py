"""FastAPI application: guest API, admin API, SSE stream, pages, QR codes."""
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
from .config import DEFAULT_DB, load_config, load_recipes, public_url
from .db import Store
from .events import Broadcaster
from .machine import Machine
from .qr import qr_png, wifi_payload

log = logging.getLogger("cocktail.app")
STATIC = pathlib.Path(__file__).parent / "static"


class OrderIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    drink_id: str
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


class CalibSet(BaseModel):
    measured_ml: float = Field(gt=0, le=2000)
    seconds: float | None = None


class GramsIn(BaseModel):
    grams: float = Field(gt=0, le=5000)


class JogIn(BaseModel):
    indexes: int = Field(default=0, ge=-6, le=6)
    degrees: float = Field(default=0.0, ge=-360, le=360)


class ProfileIn(BaseModel):
    profile: str = Field(min_length=1, max_length=32)


class ThemeIn(BaseModel):
    mode: str = Field(pattern="^(auto|on|off)$")


class IceIn(BaseModel):
    grams: float = Field(default=50, gt=0, le=400)


def create_app(config_path: str | None = None, db_path: str | None = None,
               overrides: dict[str, Any] | None = None, hardware: Any = None) -> FastAPI:
    cfg = load_config(config_path)
    for k, v in (overrides or {}).items():
        cfg["machine"][k] = v
    recipes = load_recipes(profile=cfg["machine"].get("menu_profile") or "classic")
    db_file = pathlib.Path(db_path or os.environ.get("COCKTAIL_DB") or DEFAULT_DB)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    state: dict[str, Any] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        store = Store(str(db_file))
        machine = Machine(cfg, recipes, store, Broadcaster(), hardware=hardware)
        machine.start()
        state["machine"], state["store"] = machine, store
        app.state.machine = machine
        log.info("Serving %s at %s", cfg["machine"].get("name"), public_url(cfg))
        try:
            yield
        finally:
            machine.stop()
            store.close()

    app = FastAPI(title="Cocktail Machine", version=__version__, lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    def M() -> Machine:
        return state["machine"]

    def require_admin(x_admin_pin: str | None = Header(default=None)) -> None:
        pin = str(cfg["machine"].get("admin_pin", ""))
        if not pin or not x_admin_pin or not hmac.compare_digest(x_admin_pin, pin):
            raise HTTPException(401, "Admin PIN required")

    def bad(exc: Exception) -> HTTPException:
        return HTTPException(400, str(exc))

    # ----------------------------------------------------------------- pages
    def page(name: str) -> FileResponse:
        return FileResponse(STATIC / name, headers={"Cache-Control": "no-cache"})

    @app.get("/", response_class=HTMLResponse)
    def guest_page():
        return page("guest.html")

    @app.get("/admin", response_class=HTMLResponse)
    def admin_page():
        return page("admin.html")

    @app.get("/kiosk", response_class=HTMLResponse)
    def kiosk_page():
        return page("kiosk.html")

    @app.get("/qr-card", response_class=HTMLResponse)
    def qr_card_page():
        return page("qrcard.html")

    @app.get("/sim", response_class=HTMLResponse)
    def sim_page():
        return page("sim.html")

    @app.get("/healthz")
    def healthz():
        m = M()
        return {"ok": True, "version": __version__, "simulation": m.sim, "state": m.state,
                "clients": m.events.count}

    # ------------------------------------------------------------------- QR
    @app.get("/qr.png")
    def qr_order(size: int = 12, url: str | None = None):
        return Response(qr_png(url or public_url(cfg) + "/", box_size=max(4, min(size, 40))),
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
        return {"name": cfg["machine"].get("name"), "url": public_url(cfg) + "/",
                "wifi_ssid": w.get("ssid") or None, "simulation": M().sim, "version": __version__,
                "menu_profile": M().profile, "menu_title": M().recipes.get("title") or "", "theme": M().theme()}

    # ----------------------------------------------------------------- guest
    @app.get("/api/menu")
    def menu():
        return {"drinks": M().menu()}

    @app.get("/api/state")
    def get_state():
        return M().snapshot()

    @app.post("/api/orders")
    def create_order(body: OrderIn):
        try:
            o = M().place_order(body.name, body.drink_id, body.client)
        except ValueError as exc:
            raise bad(exc)
        q = next((x for x in M().snapshot()["queue"] if x["id"] == o["id"]), None)
        return {"id": o["id"], "token": o["token"], "guest": o["guest"], "drink": o["drink_name"], "status": o["status"],
                "position": q["position"] if q else None, "eta_s": q["eta_s"] if q else None}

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

    @app.get("/api/events")
    async def events(request: Request):
        m = M()
        q = m.events.subscribe()
        # gzip the stream (sync-flushed per message): consecutive snapshots are ~95% identical, so a 16 KB
        # snapshot of a 50-drink queue costs well under 1 KB on the Wi-Fi. Every browser's EventSource decodes it.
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
                    if gap > 0:                   # at most ~2 updates/s per phone (50 phones x 16 KB adds up on Wi-Fi)
                        await asyncio.sleep(gap)
            finally:
                m.events.unsubscribe(q)

        headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        if gz:
            headers["Content-Encoding"] = "gzip"
            headers["Vary"] = "Accept-Encoding"
        return StreamingResponse(gen(), media_type="text/event-stream", headers=headers)

    # ----------------------------------------------------------------- admin
    admin = [Depends(require_admin)]

    @app.post("/api/admin/login", dependencies=admin)
    def admin_login():
        return {"ok": True}

    @app.get("/api/admin/status", dependencies=admin)
    def admin_status():
        m = M()
        snap = m.snapshot()
        snap["pumps"] = m.store.list_pumps()
        snap["ingredients"] = m.ingredients
        snap["menu"] = m.menu_info()
        snap["scale"] = m.scale_read()
        snap["stats"] = m.store.stats()
        snap["throughput"] = m.throughput()
        snap["wait"] = m.wait_info(snap["queue"])
        snap["low_level_ml"] = cfg["machine"].get("low_level_warn_ml", 120)
        snap["url"] = public_url(cfg) + "/"
        return snap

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
        m.publish(force=True)
        return p

    @app.post("/api/admin/pumps/reset", dependencies=admin)
    def reset_pumps():
        m = M()
        m.store.seed_pumps(cfg.get("pumps", []), force=True)
        return m.store.list_pumps()

    def maint(fn, *args):
        try:
            fn(*args)
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(409, str(exc))
        return {"ok": True}

    @app.post("/api/admin/pumps/{pump_id}/prime", dependencies=admin)
    def prime(pump_id: int, body: SecondsIn):
        return maint(M().prime, pump_id, body.seconds)

    @app.post("/api/admin/pumps/{pump_id}/calibrate/run", dependencies=admin)
    def calib_run(pump_id: int, body: SecondsIn):
        return maint(M().calibrate_run, pump_id, body.seconds)

    @app.post("/api/admin/pumps/{pump_id}/calibrate/set", dependencies=admin)
    def calib_set(pump_id: int, body: CalibSet):
        try:
            return M().calibrate_set(pump_id, body.measured_ml, body.seconds)
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/clean", dependencies=admin)
    def clean(body: SecondsIn):
        return maint(M().clean, body.seconds)

    @app.post("/api/admin/stop", dependencies=admin)
    def stop():
        M().stop_maintenance()
        return {"ok": True}

    @app.post("/api/admin/pause", dependencies=admin)
    def pause():
        M().set_paused(True)
        return {"ok": True}

    @app.post("/api/admin/resume", dependencies=admin)
    def resume():
        M().set_paused(False)
        return {"ok": True}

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

    @app.get("/api/admin/scale", dependencies=admin)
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

    # ------------------------------------------------- v2: carousel / ice / stir
    @app.post("/api/admin/home", dependencies=admin)
    def home():
        return maint(M().admin_home)

    @app.post("/api/admin/turntable/jog", dependencies=admin)
    def jog(body: JogIn):
        return maint(M().admin_jog, body.indexes, body.degrees)

    @app.get("/api/admin/interlocks", dependencies=admin)
    def interlocks():
        m = M()
        return {"rotation": m.il.rotation_blockers(), "station": m.il.station_blocker(),
                "homed": m.tt.homed, "stir_up": m.stirrer.is_up}

    @app.post("/api/admin/ice/test", dependencies=admin)
    def ice_test(body: IceIn):
        return maint(M().ice_test, body.grams)

    @app.post("/api/admin/ice/reverse", dependencies=admin)
    def ice_reverse(body: SecondsIn):
        return maint(M().ice_reverse, body.seconds)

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

    @app.post("/api/admin/ice/calibrate", dependencies=admin)
    def ice_calibrate(body: GramsIn):
        try:
            return M().ice_calibrate(body.grams)
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/ice/tare", dependencies=admin)
    def ice_tare():
        try:
            return M().ice_tare()
        except ValueError as exc:
            raise bad(exc)

    @app.post("/api/admin/ice/clear-fault", dependencies=admin)
    def ice_clear():
        M().ice_clear_fault()
        M().publish(force=True)
        return {"ok": True}

    @app.post("/api/admin/stir/test", dependencies=admin)
    def stir_test(body: SecondsIn):
        return maint(M().stir_test, body.seconds)

    @app.post("/api/admin/stir/rinse", dependencies=admin)
    def stir_rinse():
        return maint(M().stir_rinse)

    from .simapi import register_sim
    register_sim(app, M, require_admin)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):  # pragma: no cover
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse({"detail": "internal error"}, status_code=500)

    return app
