"""Run the server:  python -m cocktail [--sim] [--menu christmas] [--speed 3]
                                      [--guest-port 8000 --admin-port 8001 --kiosk-port 8002] [--single-port 8000]

One process, one Machine, three listeners (uvicorn servers in one asyncio loop):
  guest  -> ordering (the QR code points here)      admin -> admin UI + admin API (PIN)      kiosk -> iPad page
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
import socket
import sys

import uvicorn


def banner(cfg: dict, ports: dict[str, int], single: bool) -> str:
    from .config import lan_ips, public_url
    url = public_url(cfg)
    host = url.rsplit(":", 1)[0] if url.count(":") >= 2 else url
    m = cfg["machine"]
    ips = lan_ips()
    others = [f"http://{ip}:{ports['guest']}/" for ip in ips if ip not in url][:3]
    adm = f"{host}:{ports['admin']}/" if not single else f"{url}/admin"
    kio = f"{host}:{ports['kiosk']}/" if not single else f"{url}/kiosk"
    lines = [
        "",
        "=" * 70,
        f"  {m.get('name', 'Cocktail Machine')}  -  " + ("SIMULATION (no hardware)" if m["simulation"] else "LIVE HARDWARE"),
        "=" * 70,
        f"  Guests (QR code, phones on the Wi-Fi):  {url}/",
        f"  Kiosk (iPad on the bar):                {kio}",
        f"  {'Admin (PIN ' + str(m.get('admin_pin')) + '):':<40}{adm}",
        f"  Machine simulator:                      {adm.rstrip('/').replace('/admin', '')}/sim" if m["simulation"] else "",
        f"  Menu: {m.get('menu_profile')}   Speed: {m.get('sim_speed')}x" if m["simulation"] else f"  Menu: {m.get('menu_profile')}",
        ("  Other addresses of this computer: " + "  ".join(others)) if others else "",
        "  Phones can't connect? Allow Python through the firewall; wrong IP? set COCKTAIL_HOST_IP.",
        "=" * 70,
        "",
    ]
    return "\n".join(x for x in lines if x != "")


def _check_free(host: str, port: int) -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind((host, port))
    except OSError:
        sys.exit(f"\nPort {port} is already in use (another copy running?). Pick other ports, e.g. "
                 f"--guest-port 9000 --admin-port 9001 --kiosk-port 9002\n")
    finally:
        probe.close()


async def serve_all(apps: dict, host: str, ports: dict[str, int]) -> None:
    servers = [uvicorn.Server(uvicorn.Config(app, host=host, port=ports[role], log_level="warning",
                                             lifespan="on"))
               for role, app in apps.items()]
    for s in servers[1:]:                     # only one server installs the Ctrl-C handlers
        s.install_signal_handlers = lambda: None   # type: ignore[method-assign]

    async def run(s: uvicorn.Server) -> None:
        await s.serve()
        for other in servers:                 # one stops (Ctrl-C / crash) -> stop them all
            other.should_exit = True
    await asyncio.gather(*(run(s) for s in servers))


def main() -> None:
    ap = argparse.ArgumentParser(description="Cocktail machine server (v25)")
    ap.add_argument("--sim", action="store_true", help="force simulation mode (no hardware)")
    ap.add_argument("--speed", type=float, default=None, help="simulation speed multiplier (1, 3, 10)")
    ap.add_argument("--host", default=None)
    ap.add_argument("--guest-port", type=int, default=None)
    ap.add_argument("--admin-port", type=int, default=None)
    ap.add_argument("--kiosk-port", type=int, default=None)
    ap.add_argument("--port", type=int, default=None, help="(v22) same as --guest-port")
    ap.add_argument("--single-port", type=int, default=None,
                    help="dev only: everything (guest + admin + kiosk) on ONE port, like v22")
    ap.add_argument("--config", default=None)
    ap.add_argument("--db", default=None)
    ap.add_argument("--menu", default=None, help="menu profile: classic | christmas | <name>")
    ap.add_argument("--octopus", default=None, metavar="PORT",
                    help="hybrid sim: real Octopus board on this serial port (e.g. COM5 or /dev/ttyACM0); "
                         "pumps on the MCP23017, scales and servo stay simulated (env COCKTAIL_OCTOPUS_PORT)")
    ap.add_argument("--no-browser", action="store_true", help="don't open the admin page in the browser at start")
    ap.add_argument("--open-browser", action="store_true", help="open the admin page in the default browser at start")
    ap.add_argument("--host-ip", default=None, help="LAN IP to put in the QR code (default: auto-detect)")
    args = ap.parse_args()
    if args.sim:
        os.environ["COCKTAIL_SIM"] = "1"
    if args.speed:
        os.environ["COCKTAIL_SIM_SPEED"] = str(args.speed)
    if args.config:
        os.environ["COCKTAIL_CONFIG"] = args.config
    if args.db:
        os.environ["COCKTAIL_DB"] = args.db
    if args.menu:
        os.environ["COCKTAIL_MENU"] = args.menu
    if args.host_ip:
        os.environ["COCKTAIL_HOST_IP"] = args.host_ip
    if args.octopus:
        os.environ["COCKTAIL_OCTOPUS_PORT"] = args.octopus
        os.environ["COCKTAIL_SIM"] = "1"       # hybrid = simulation everywhere except the Octopus link
    for role in ("guest", "admin", "kiosk"):
        v = getattr(args, f"{role}_port") or (args.port if role == "guest" else None)
        if v:
            os.environ[f"COCKTAIL_{role.upper()}_PORT"] = str(v)
    if args.single_port:
        os.environ["COCKTAIL_GUEST_PORT"] = str(args.single_port)
    from .config import load_config
    cfg = load_config()
    hyb = cfg["octopus"].get("hybrid_port")
    if hyb and cfg["machine"]["simulation"]:
        print(f"\n  HYBRID: real Octopus on {hyb} (turntable, spin wheel, small pumps FAN0-FAN3); "
              f"MCP23017 pumps, scales, servo simulated.", flush=True)
    host = args.host or cfg["machine"].get("bind", "0.0.0.0")
    ports = {k: int(v) for k, v in cfg["machine"]["ports"].items()}
    single = bool(args.single_port)
    if single:
        _check_free(host, ports["guest"])
    else:
        if len(set(ports.values())) != 3:
            sys.exit(f"guest/admin/kiosk ports must differ: {ports}")
        for p in ports.values():
            _check_free(host, p)
    from .debuglog import setup_logging
    setup_logging()          # stdout -> systemd journal; level is set by the debug flag (config logging.debug / Admin)
    print(banner(cfg, ports, single), flush=True)
    open_browser = args.open_browser or (os.environ.get("COCKTAIL_OPEN_BROWSER") == "1" and not args.no_browser)
    if open_browser:
        import threading
        import webbrowser
        admin_local = f"http://127.0.0.1:{ports['admin']}/" + ("admin" if single else "")
        threading.Timer(2.5, lambda: webbrowser.open(admin_local)).start()
    from .app import create_app, create_apps
    try:
        if single:
            uvicorn.run(create_app(role="all"), host=host, port=ports["guest"], log_level="warning")
        else:
            asyncio.run(serve_all(create_apps(), host, ports))
    except KeyboardInterrupt:  # pragma: no cover
        pass


if __name__ == "__main__":
    main()
