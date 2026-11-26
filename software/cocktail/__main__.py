"""Run the server:  python -m cocktail [--sim] [--port 8000] [--menu christmas] [--speed 3]"""
from __future__ import annotations

import argparse
import logging
import os
import sys

import uvicorn


def banner(cfg: dict, port: int) -> str:
    from .config import lan_ips, public_url
    url = public_url(cfg)
    m = cfg["machine"]
    ips = lan_ips()
    others = [f"http://{ip}:{port}/" for ip in ips if ip not in url][:3]
    lines = [
        "",
        "=" * 64,
        f"  {m.get('name', 'Cocktail Machine')}  -  " + ("SIMULATION (no hardware)" if m["simulation"] else "LIVE HARDWARE"),
        "=" * 64,
        f"  Guests (phones on the same Wi-Fi): {url}/",
        f"  Kiosk + QR code:                   {url}/kiosk",
        f"  Machine simulator:                 http://localhost:{port}/sim" if m["simulation"] else "",
        f"  Admin:                             http://localhost:{port}/admin",
        f"  Admin PIN:                         {m.get('admin_pin')}",
        f"  Menu: {m.get('menu_profile')}   Speed: {m.get('sim_speed')}x" if m["simulation"] else f"  Menu: {m.get('menu_profile')}",
        ("  Other addresses of this computer: " + "  ".join(others)) if others else "",
        "  Phones can't connect? Allow Python through the firewall (Windows: tick 'Private networks'",
        "  in the prompt; macOS: click Allow) - see README_PC.md. Wrong IP? set COCKTAIL_HOST_IP.",
        "=" * 64,
        "",
    ]
    return "\n".join(x for x in lines if x != "")


def main() -> None:
    ap = argparse.ArgumentParser(description="Cocktail machine server")
    ap.add_argument("--sim", action="store_true", help="force simulation mode (no GPIO)")
    ap.add_argument("--speed", type=float, default=None, help="simulation speed multiplier (1, 3, 10)")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--db", default=None)
    ap.add_argument("--menu", default=None, help="menu profile: classic | christmas | <name>")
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
    from .config import load_config
    cfg = load_config()
    port = args.port or (8000 if cfg["machine"]["simulation"] else int(cfg["machine"].get("port", 80)))
    os.environ["COCKTAIL_PORT"] = str(port)
    cfg["machine"]["port"] = port
    import socket
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":      # like uvicorn: ignore TIME_WAIT leftovers of a server we just stopped
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind((args.host, port))
    except OSError:
        sys.exit(f"\nPort {port} is already in use (another copy running?). "
                 f"Pick another one: PORT=8080 ./run.sh  |  set PORT=8080 & run.bat  |  --port 8080\n")
    finally:
        probe.close()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    print(banner(cfg, port), flush=True)
    from .app import create_app
    try:
        uvicorn.run(create_app(), host=args.host, port=port, log_level="warning")
    except OSError as exc:  # pragma: no cover
        sys.exit(f"Could not start on port {port}: {exc}. Try another port, e.g. --port 8080")


if __name__ == "__main__":
    main()
