#!/usr/bin/env python3
"""v25 bring-up / pin test.  Run ON THE PI with the service stopped:

    sudo systemctl stop cocktail
    /opt/cocktail/venv/bin/python firmware/pin_test.py            # interactive menu
    /opt/cocktail/venv/bin/python firmware/pin_test.py scales     # just watch the load cells
    /opt/cocktail/venv/bin/python firmware/pin_test.py octopus    # M115 / M119 / G28 X / one lap

Uses the same driver code as the server (cocktail.hw.build_pi), so a pass here means the wiring matches config.yaml:
MCP23017 pump outputs, HX711s, PCA9685 / Maestro servo, and the Octopus (Marlin) over USB. Keep a hand on the e-stop.
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "software"))
from cocktail.config import load_config  # noqa: E402
from cocktail.hw import build_pi, pump_outputs  # noqa: E402

cfg = load_config()
cfg["machine"]["simulation"] = False
hw = build_pi(cfg)
specs = {int(s["pos"]): s for s in cfg["hardware"].get("scales", [])}
labels = cfg["carousel"].get("labels", ["S", "D", "A", "N", "B", "C"])


def scales(seconds: float = 30.0) -> None:
    print("Load cells (raw counts and grams with the config factor). Press on each pad. Ctrl-C to stop.")
    cells = {p: hw.scale_factory(p) for p in specs}
    cells = {p: c for p, c in cells.items() if c is not None}
    if not cells:
        print("no scales configured")
        return
    t0 = time.time()
    try:
        while time.time() - t0 < seconds:
            parts = []
            for p, c in cells.items():
                try:
                    raw = c.read_raw(3)
                    parts.append(f"{labels[p]}: {raw:>10.0f}")
                except Exception as exc:
                    parts.append(f"{labels[p]}: ERR {exc}")
            btn = hw.inputs.button_pressed() if hw.inputs else False
            print("  ".join(parts) + f"   button={'DOWN' if btn else 'up'}", end="\r", flush=True)
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    print()


def pumps() -> None:
    outs = pump_outputs(cfg)
    for pid, spec in outs.items():
        input(f"Pump {pid} ({spec}): tube in water? Enter = run 2 s ")
        hw.pumps.on(pid)
        time.sleep(2.0)
        hw.pumps.off(pid)
    hw.pumps.all_off()
    print("all pumps off")


def servo() -> None:
    sp = cfg["hardware"]["servos"]["spin_arm"]
    s = hw.servos.get("spin_arm")
    print(f"spin arm on {sp['controller']} ch {sp['channel']}: park {sp['park_deg']}°, engage {sp['engage_deg']}°")
    for deg in (sp["park_deg"], sp["engage_deg"], sp["park_deg"]):
        input(f"Enter = move to {deg}° ")
        s.move(deg)
    s.detach()


def octopus() -> None:
    oc = hw.octopus
    oc.connect()
    print("firmware:", oc.firmware)
    print("M119:", oc.endstops())
    if input("Home the turntable (G28 X)? [y/N] ").lower() != "y":
        return
    oc.command("M17")
    oc.command("G28 X", timeout=60)
    print("homed; M114:", oc.position())
    if input("Run one lap, pausing at each stop? [y/N] ").lower() == "y":
        oc.command("G90")
        for i in range(1, 7):
            oc.command(f"G1 X{i * 60} F2700")
            oc.wait_moves()
            input(f"  at stop {labels[i % 6]} ({i * 60}°) - Enter for next ")
        oc.command("G92 X0")
    if input("Spin the mix wheel 2 s back and forth (Y)? [y/N] ").lower() == "y":
        oc.command("G91")
        for k in range(4):
            oc.command(f"G1 Y{(-1) ** k * 360:.0f} F61200")
        oc.wait_moves()
        oc.command("G90")
    oc.command("M18")


MENU = {"1": ("load cells + button", scales), "2": ("pumps one by one", pumps), "3": ("spin-arm servo", servo),
        "4": ("Octopus / turntable / spin wheel", octopus)}
NAMED = {"scales": scales, "pumps": pumps, "servo": servo, "octopus": octopus}

try:
    if len(sys.argv) > 1:
        NAMED[sys.argv[1]]()
    else:
        while True:
            for k, (n, _) in MENU.items():
                print(f"  {k}. {n}")
            c = input("choice (q to quit): ").strip()
            if c == "q":
                break
            if c in MENU:
                MENU[c][1]()
finally:
    try:
        hw.pumps.all_off()
    except Exception:
        pass
    hw.close()
