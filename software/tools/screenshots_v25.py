#!/usr/bin/env python3
"""v25 screenshots of the three listeners from a running sim (./run_sim.sh). Needs `pip install playwright` and Chrome.

    python tools/screenshots_v25.py [--host localhost] [--pin 2468] [--out ../docs/screens]
"""
import argparse
import asyncio
import pathlib

from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="localhost")
ap.add_argument("--guest", type=int, default=8000)
ap.add_argument("--admin", type=int, default=8001)
ap.add_argument("--kiosk", type=int, default=8002)
ap.add_argument("--pin", default="2468")
ap.add_argument("--chrome", default="/usr/bin/google-chrome")
ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parents[2] / "docs" / "screens"))
a = ap.parse_args()
OUT = pathlib.Path(a.out)
OUT.mkdir(parents=True, exist_ok=True)
H = a.host


async def admin_login(page, url):
    await page.goto(url)
    await page.fill("#pin", a.pin)
    await page.click("#loginform button")
    await page.wait_for_timeout(1800)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=a.chrome, args=["--no-sandbox"])
        # a few orders so the pucks / queue have something in them
        g = await b.new_page(viewport={"width": 400, "height": 860}, device_scale_factor=2, is_mobile=True, has_touch=True)
        for name, drink in (("Jim", "margarita"), ("Carol", "cosmopolitan"), ("Gabe", "daiquiri"), ("Elise", "gimlet")):
            await g.request.post(f"http://{H}:{a.guest}/api/orders", data={"name": name, "drink_id": drink})
        await g.goto(f"http://{H}:{a.guest}/?name=Jim")
        await g.wait_for_timeout(5000)
        await g.screenshot(path=str(OUT / "guest-phone.png"))
        # admin: iPad portrait (full page) and phone
        ad = await b.new_page(viewport={"width": 820, "height": 1180}, device_scale_factor=2, has_touch=True)
        await admin_login(ad, f"http://{H}:{a.admin}/")
        await ad.screenshot(path=str(OUT / "admin-ipad.png"), full_page=True)
        for sec in ("p-tt", "p-spin", "p-scales", "p-pumps", "p-octo"):
            el = ad.locator(f"#{sec}")
            await el.screenshot(path=str(OUT / f"admin-{sec[2:]}.png"))
        ph = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        await admin_login(ph, f"http://{H}:{a.admin}/")
        await ph.screenshot(path=str(OUT / "admin-phone.png"))
        await ph.locator("#p-tt").scroll_into_view_if_needed()
        await ph.screenshot(path=str(OUT / "admin-phone-turntable.png"))
        # kiosk: iPad landscape
        k = await b.new_page(viewport={"width": 1180, "height": 820}, device_scale_factor=2, has_touch=True)
        await k.goto(f"http://{H}:{a.kiosk}/")
        await k.wait_for_timeout(2500)
        await k.screenshot(path=str(OUT / "kiosk-ipad.png"))
        # simulator (admin port)
        s = await b.new_page(viewport={"width": 1400, "height": 900})
        await s.goto(f"http://{H}:{a.admin}/sim")
        await s.wait_for_timeout(2000)
        await s.screenshot(path=str(OUT / "sim.png"))
        await b.close()
    print("saved to", OUT)

asyncio.run(main())
