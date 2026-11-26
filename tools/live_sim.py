"""Live end-to-end sim: start the server separately (python -m cocktail --sim --speed 3 --port PORT),
then: python tools/live_sim.py PORT [christmas]  -> places 3 orders (one through the real guest UI), logs the
pipeline timeline to docs/live_sim_log.txt and captures UI screenshots mid-pipeline."""
import asyncio, json, sys, time, urllib.request
from playwright.async_api import async_playwright

P = sys.argv[1]
BASE = f"http://localhost:{P}"
OUT = "/workspace/cocktail-machine/docs/"
XMAS = len(sys.argv) > 2 and sys.argv[2] == "christmas"
# christmas: start the server with COCKTAIL_MENU=christmas; this script applies the bottle loadout first
SHOTS = OUT + ("screenshots/christmas/" if XMAS else "screenshots/")
LOG = OUT + ("live_sim_log_christmas.txt" if XMAS else "live_sim_log.txt")
D1, D2, D3 = ("rudolphs_mule", "christmas_sangria", "frosty_mulled_wine") if XMAS else ("cosmopolitan", "margarita", "daiquiri")


def get(path):
    return json.load(urllib.request.urlopen(BASE + path))


def post(path, body, admin=False):
    h = {"Content-Type": "application/json", **({"X-Admin-Pin": "2468"} if admin else {})}
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers=h)
    return json.load(urllib.request.urlopen(req))


async def main():
    log, shots = [], {}
    import os; os.makedirs(SHOTS, exist_ok=True)
    if XMAS:
        post("/api/admin/menu/loadout", {}, admin=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        g = await b.new_page(viewport={"width": 400, "height": 860}, device_scale_factor=2, is_mobile=True, has_touch=True)
        await g.goto(f"{BASE}/?name=Jim"); await g.wait_for_timeout(1500)
        await g.screenshot(path=SHOTS + "guest-menu.png")
        await g.click(f'[data-id="{D1}"]'); await g.wait_for_timeout(600)
        await g.screenshot(path=SHOTS + "guest-drink-sheet.png")
        t0 = time.time()
        await g.click("#orderbtn"); await g.wait_for_timeout(300)
        post("/api/orders", {"name": "Bob", "drink_id": D2})
        post("/api/orders", {"name": "Cy", "drink_id": D3})
        k = await b.new_page(viewport={"width": 1280, "height": 720}); await k.goto(f"{BASE}/kiosk")
        a = await b.new_page(viewport={"width": 1200, "height": 900})
        await a.goto(f"{BASE}/admin"); await a.fill("#pin", "2468"); await a.click("#loginform button")
        await g.click('[data-tab="queue"]')
        last = None
        while time.time() - t0 < 600:
            s = get("/api/state")
            q = {x["guest"]: x for x in s["queue"]}
            line = (s["machine"]["state"], s["carousel"]["index"],
                    tuple((x["guest"], x["status"], x["station"]) for x in s["queue"]),
                    tuple(k_ for k_, v in s["carousel"]["busy"].items() if v))
            if line != last:
                log.append(f"{time.time()-t0:7.1f}s  idx={line[1]}  state={line[0]:<10} busy={','.join(line[3]) or '-':<14} "
                           + "  ".join(f"{gst}:{st}/{sta or '-'}" for gst, st, sta in line[2]))
                last = line
            busy = [k_ for k_, v in s["carousel"]["busy"].items() if v and k_ != "load"]
            if "pipeline" not in shots and len(busy) >= 2 and q.get("Jim", {}).get("status") == "in_progress":
                shots["pipeline"] = f"{time.time()-t0:.1f}s busy={busy}"
                await g.screenshot(path=SHOTS + "guest-queue-tracker.png")
                await k.screenshot(path=SHOTS + "kiosk.png")
                await a.screenshot(path=SHOTS + "admin.png", full_page=True)
                if XMAS:
                    await a.locator(".panel:has(#menutitle)").screenshot(path=SHOTS + "admin-menu-panel.png")
            if "ready" not in shots and q.get("Jim", {}).get("status") == "ready":
                shots["ready"] = f"{time.time()-t0:.1f}s"
                await g.screenshot(path=SHOTS + "guest-ready.png")
            if not s["queue"] and time.time() - t0 > 5:
                break
            await asyncio.sleep(0.25)
        await b.close()
    recent = get("/api/state")["recent"]
    with open(LOG, "w") as f:
        f.write(f"Live sim on port {P}, wall-clock seconds (server --speed applies)\n")
        f.write("\n".join(log) + "\n\nScreenshots: " + json.dumps(shots) + "\n\nResults:\n")
        for r in sorted(recent, key=lambda r: r["id"]):
            f.write(f"  #{r['id']} {r['guest']:<4} {r['drink']:<22} {r['status']:<6} {r['message']}\n")
    print(open(LOG).read())

asyncio.run(main())
