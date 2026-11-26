# Capture UI screenshots from a running server: python tools/screenshots.py <port>  (needs playwright + Chrome)
import asyncio, sys
from playwright.async_api import async_playwright
P=sys.argv[1]; out="/workspace/cocktail-machine/docs/screenshots/"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        m = await b.new_page(viewport={"width":400,"height":860}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await m.goto(f"http://localhost:{P}/?name=Jim"); await m.wait_for_timeout(1500)
        await m.screenshot(path=out+"guest-menu.png")
        await m.click('[data-id="cranberry_margarita"]'); await m.wait_for_timeout(600)
        await m.screenshot(path=out+"guest-drink-sheet.png")
        await m.click('#orderbtn'); await m.wait_for_timeout(1200)
        await m.click('[data-tab="queue"]'); await m.wait_for_timeout(500)
        await m.screenshot(path=out+"guest-queue-tracker.png")
        k = await b.new_page(viewport={"width":1280,"height":720})
        await k.goto(f"http://localhost:{P}/kiosk"); await k.wait_for_timeout(1500)
        await k.screenshot(path=out+"kiosk.png")
        a = await b.new_page(viewport={"width":1200,"height":900})
        await a.goto(f"http://localhost:{P}/admin"); await a.fill("#pin","2468"); await a.click("#loginform button"); await a.wait_for_timeout(1500)
        await a.screenshot(path=out+"admin.png", full_page=True)
        await b.close()
asyncio.run(main())
