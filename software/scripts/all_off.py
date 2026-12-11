#!/usr/bin/env python3
"""v25: force every actuator off. Run by systemd ExecStopPost (the app has exited, so the ports are free) and safe
to run by hand:
  * I2C expander (MCP23017 / PCF8575): every pump output to its OFF level
  * PCA9685 pump channels ("pca:N"): steady OFF (only those channels - the servo channel is left alone)
  * Pi GPIO pump outputs (if any "gpio:N" pumps are configured): low
  * Octopus (Marlin over USB): M410 quick-stop, fan/M42 pump outputs off, M18 steppers off
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from cocktail.config import load_config  # noqa: E402
from cocktail.hw import pump_outputs  # noqa: E402

cfg = load_config()
if cfg["machine"]["simulation"]:
    print("simulation mode - nothing to do")
    sys.exit(0)
hw = cfg["hardware"]
outs = pump_outputs(cfg)
exp = hw.get("expander") or {}
ah = bool(exp.get("active_high", True))

try:                                                   # 1. expander outputs
    from smbus2 import SMBus
    kind = (exp.get("type") or "mcp23017").lower()
    if kind != "none":
        pins = [int(o.split(":")[1]) for o in outs.values() if o.split(":")[0] in ("mcp", "pcf", "exp")]
        with SMBus(int(exp.get("bus", 1))) as bus:
            addr = int(exp.get("address", 0x20))
            if kind == "mcp23017":
                olat = [bus.read_byte_data(addr, 0x14), bus.read_byte_data(addr, 0x15)]
                for p in pins:
                    bank, bit = divmod(p, 8)
                    olat[bank] = (olat[bank] | (1 << bit)) if not ah else (olat[bank] & ~(1 << bit))
                bus.write_byte_data(addr, 0x14, olat[0])
                bus.write_byte_data(addr, 0x15, olat[1])
            else:                                       # PCF8575: quasi-bidirectional, write both bytes
                word = 0xFFFF
                for p in pins:
                    word = (word & ~(1 << p)) if ah else word
                bus.write_i2c_block_data(addr, word & 0xFF, [word >> 8])
        print(f"expander pump outputs off ({len(pins)})")
except Exception as exc:  # never fail the stop sequence
    print(f"all_off (expander): {exc}")

pc = [int(o.split(":")[1]) for o in outs.values() if o.startswith("pca:")]
if pc:                                                 # 1b. PCA9685 pump channels: LEDn_OFF_H full-off bit
    try:
        from smbus2 import SMBus
        p9 = hw.get("pca9685") or {}
        with SMBus(int(p9.get("bus", 1))) as bus:
            for ch in pc:
                bus.write_i2c_block_data(int(p9.get("address", 0x40)), 0x06 + 4 * ch, [0, 0, 0, 0x10])
        print(f"PCA9685 pump outputs off ({len(pc)})")
    except Exception as exc:
        print(f"all_off (pca9685): {exc}")

gp = [int(o.split(":")[1]) for o in outs.values() if o.startswith("gpio:")]
if gp:
    try:
        import lgpio
        from cocktail.hw.hx711 import _open_chip
        h = _open_chip()
        for p in gp:
            lgpio.gpio_claim_output(h, p, 0 if ah else 1)
            lgpio.gpio_free(h, p)
        print(f"GPIO pump outputs off ({len(gp)})")
    except Exception as exc:
        print(f"all_off (gpio): {exc}")

try:                                                   # 3. Octopus
    import serial
    from cocktail.hw.marlin import find_port
    oc = cfg.get("octopus") or {}
    with serial.Serial(find_port(oc.get("port", "auto")), int(oc.get("baud", 250000)), timeout=0.3) as s:
        lines = ["M410", "M107"] + [f"M107 P{o.split(':')[1]}" for o in outs.values() if o.startswith("fan:")] + \
                [f"M42 P{o.split(':')[1]} S0" for o in outs.values() if o.startswith("m42:")] + ["M18"]
        for ln in lines:
            s.write((ln + "\n").encode())
            time.sleep(0.05)
    print("Octopus: M410 + outputs off + M18")
except Exception as exc:
    print(f"all_off (octopus): {exc}")
