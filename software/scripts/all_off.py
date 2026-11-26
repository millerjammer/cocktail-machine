#!/usr/bin/env python3
"""Force every actuator off: pump GPIOs low, stepper drivers disabled (EN high), MCP23017 outputs low.
Run by systemd ExecStopPost and safe to run by hand."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from cocktail.config import load_config  # noqa: E402

cfg = load_config()
if cfg["machine"]["simulation"]:
    print("simulation mode - nothing to do")
    sys.exit(0)
hw = cfg["hardware"]
try:
    import lgpio
    from cocktail.hw.hx711 import _open_chip
    h = _open_chip()
    active_high = hw.get("pump_active_high", True)
    for p in cfg.get("pumps", []):
        lgpio.gpio_claim_output(h, int(p["gpio"]), 0 if active_high else 1)
        lgpio.gpio_free(h, int(p["gpio"]))
    en = hw.get("stepper_enable_gpio")
    if en is not None:
        lgpio.gpio_claim_output(h, int(en), 1)   # TMC2209 EN is active-low: high = disabled
        lgpio.gpio_free(h, int(en))
    for ax in ("turntable", "stir_z"):
        if hw.get(ax):
            lgpio.gpio_claim_output(h, int(hw[ax]["step_gpio"]), 0)
            lgpio.gpio_free(h, int(hw[ax]["step_gpio"]))
    print("pumps off, stepper drivers disabled")
except Exception as exc:  # never fail the stop sequence
    print(f"all_off (gpio): {exc}")
try:
    from smbus2 import SMBus
    m = hw.get("mcp23017") or {}
    with SMBus(int(m.get("bus", 1))) as bus:
        addr = int(m.get("address", 0x20))
        bus.write_byte_data(addr, 0x14, 0x00)    # OLATA low
        bus.write_byte_data(addr, 0x15, 0x00)    # OLATB low (LED, stir motor, rinse pump, ice IN1/IN2)
    print("MCP23017 outputs off")
except Exception as exc:
    print(f"all_off (mcp): {exc}")
