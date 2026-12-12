"""Hardware abstraction layer (v25).

* Raspberry Pi: app, I2C 16-bit expander -> 2 four-channel MOSFET boards (8 pumps), HX711 load cells (one per
  weighed station), optional e-stop sense.
* BTT Octopus V1.1 (Marlin, USB serial G-code): turntable stepper (X) and spin-mix wheel stepper (Y).
* PCA9685 (I2C) and/or Pololu Micro Maestro (USB): servos (spin-arm park/engage). The PCA9685 also drives the
  pumps whose output is "pca:N" (MOSFET boards on channels 0-7); servo and pumps share ONE chip object / one PWM freq.
Every part has a simulated twin, and the sim drives a simulated Marlin through the same serial driver.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from .base import DigitalIn, DigitalOut, Indicator, Inputs, PumpBank, ScaleBase
from .marlin import FakeMarlin, MarlinSerial, pyserial_opener
from .servo import ServoBus
from .sim import SimIndicator, SimInputs, SimPumpBank, SimSlotScale, SimWorld

log = logging.getLogger("cocktail.hw")

__all__ = ["Hardware", "build_hardware", "SimWorld", "PumpBank", "ScaleBase", "pump_outputs"]


def pump_outputs(cfg: dict) -> dict[int, str]:
    out = {}
    for p in cfg.get("pumps", []):
        spec = p.get("out")
        if spec is None:                       # v22 configs: gpio: 17
            spec = f"gpio:{p['gpio']}" if "gpio" in p else f"mcp:{int(p['id']) - 1}"
        out[int(p["id"])] = str(spec)
    return out


def pca_channels(cfg: dict) -> set[int]:
    """PCA9685 channels owned by pumps ("pca:N" outputs)."""
    return {int(o.split(":")[1]) for o in pump_outputs(cfg).values() if o.strip().lower().startswith("pca:")}


@dataclass
class Hardware:
    pumps: PumpBank
    inputs: Inputs
    scales: dict[int, ScaleBase]                 # table position -> load cell (only the ones built/enabled)
    scale_factory: Callable[[int], ScaleBase | None]
    indicator: Indicator
    octopus: MarlinSerial
    servos: ServoBus
    world: SimWorld | None = None
    fake_marlin: FakeMarlin | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def close(self) -> None:
        for part in (self.pumps, self.inputs, self.indicator, *self.scales.values()):
            try:
                part and part.close()
            except Exception:
                pass
        try:
            self.servos.close()
        except Exception:
            pass
        try:
            if self.octopus.connected:
                self.octopus.emergency("M410")
                for f in range(6):                       # Octopus fan-port pumps: M410 does not switch fans off
                    self.octopus.emergency(f"M106 P{f} S0")
                self.octopus.command("M18", timeout=1.0)
        except Exception:
            pass
        self.octopus.close()


def _scale_specs(cfg: dict) -> dict[int, dict]:
    return {int(s["pos"]): s for s in (cfg["hardware"].get("scales") or [])}


def octopus_client(cfg: dict, opener) -> MarlinSerial:
    o = cfg.get("octopus") or {}
    return MarlinSerial(opener, command_timeout=float(o.get("command_timeout_s", 5)),
                        connect_timeout=float(o.get("connect_timeout_s", 8)),
                        line_numbers=bool(o.get("line_numbers", True)))


def list_serial_ports() -> list[dict[str, str]]:
    """Serial ports on this computer (Windows COM3.., Linux /dev/ttyACM*, macOS /dev/cu.*)."""
    try:
        from serial.tools import list_ports  # type: ignore
    except Exception:
        return []
    out = []
    for p in list_ports.comports():
        out.append({"device": p.device, "description": p.description or "", "hwid": p.hwid or ""})
    return out


def build_sim(cfg: dict, real_octopus_port: str | None = None) -> Hardware:
    """Simulation. With ``real_octopus_port`` (hybrid mode): the Octopus is the REAL board over USB serial (turntable,
    spin wheel, and the small pumps on its fan ports); MCP23017 pumps, scales and the servo stay simulated."""
    car = cfg["carousel"]
    speed = float(cfg["machine"].get("sim_speed", 1.0))
    world = SimWorld(int(car["slots"]), dict(car["stations"]), speed)
    # The simulated Marlin is always built: in hybrid mode it is the fallback when the real board is disconnected.
    fake = FakeMarlin(sim_speed=speed, start_x=0.0)    # power-up: the table is assumed to be at station 1 (boot no longer homes)

    def on_motion(ax: str, moving: bool) -> None:
        with world.lock:
            if ax == "X":
                world.moving = moving
                if not moving:
                    world.sync()
            elif ax == "Y":
                world.spinning = moving

    o = cfg.get("octopus") or {}
    fake.on_motion.append(on_motion)
    world.angle_fn = fake.table_deg
    if not real_octopus_port:
        octopus = octopus_client(cfg, fake.reopen)
    else:
        octopus = octopus_client(cfg, pyserial_opener(str(real_octopus_port), int(o.get("baud", 250000))))
    pumps = SimPumpBank(pump_outputs(cfg), world)
    def oct_cmd(line: str) -> None:            # fan-port pumps (5-8): M106/M107 to the Octopus link (fake or real)
        octopus.command(line, timeout=2.0)
    oct_cmd.connected = lambda: octopus.connected   # type: ignore[attr-defined]
    pumps.fan_sender = oct_cmd
    specs = _scale_specs(cfg)
    scales: dict[int, ScaleBase] = {}

    def factory(pos: int) -> ScaleBase | None:
        if pos not in scales and 0 <= pos < world.n:
            scales[pos] = SimSlotScale(world, pumps, pos)
        return scales.get(pos)

    for pos, s in specs.items():
        if s.get("enabled"):
            factory(pos)
    return Hardware(pumps=pumps, inputs=SimInputs(), scales=scales, scale_factory=factory,
                    indicator=SimIndicator(), octopus=octopus,
                    servos=ServoBus(cfg["hardware"], sim=True, reserved={"pca9685": pca_channels(cfg)}), world=world, fake_marlin=fake,
                    extra={"sim_capable": True, "hybrid": bool(real_octopus_port),
                                                               "octopus_port": real_octopus_port or "simulated"})


def build_pi(cfg: dict) -> Hardware:
    from .pi_io import ExpanderIn, ExpanderOut, LedIndicator, OutputPumpBank, PiInputs, make_expander, output_writer
    hw = cfg["hardware"]
    ecfg = hw.get("expander") or {}
    expander = None
    needs_exp = any(o.split(":")[0].strip().lower() in ("mcp", "pcf", "exp") for o in pump_outputs(cfg).values())
    try:
        expander = make_expander(ecfg)
    except Exception as exc:                  # the expander is optional now that the pumps are on the PCA9685
        (log.error if needs_exp else log.warning)("I/O expander not responding (%s) - outputs on it are disabled", exc)
    servos = ServoBus(hw, sim=False, reserved={"pca9685": pca_channels(cfg)})
    pca_kick = float((hw.get("pca9685") or {}).get("kickstart_ms", 150)) / 1000.0
    o = cfg.get("octopus") or {}
    octopus = octopus_client(cfg, pyserial_opener(str(o.get("port", "auto")), int(o.get("baud", 250000))))

    def oct_cmd(line: str) -> None:
        octopus.command(line, timeout=2.0)

    def gpio_factory(pin: int, active_high: bool):
        from gpiozero import OutputDevice  # type: ignore
        return OutputDevice(pin, active_high=active_high, initial_value=False)

    outs = pump_outputs(cfg)
    writers = {}
    for pid, spec in outs.items():
        try:
            writers[pid] = output_writer(spec, expander=expander, active_high=bool(ecfg.get("active_high", True)),
                                         octopus=oct_cmd, gpio_factory=gpio_factory,
                                         pca_factory=lambda: servos.controller("pca9685"), pca_kickstart_s=pca_kick)
        except Exception as exc:
            log.error("pump %s output %s unavailable: %s", pid, spec, exc)

            def dead(on: bool, pid=pid, exc=exc) -> None:
                if on:
                    raise RuntimeError(f"pump {pid} output unavailable: {exc}")
            writers[pid] = dead
    button = led = None
    if expander is not None:
        if ecfg.get("button_pin") is not None:
            button = ExpanderIn(expander, int(ecfg["button_pin"]))
        if ecfg.get("led_pin") is not None:
            led = ExpanderOut(expander, int(ecfg["led_pin"]))
    specs = _scale_specs(cfg)
    dflt = hw.get("scale_defaults") or {}
    scales: dict[int, ScaleBase] = {}

    def factory(pos: int) -> ScaleBase | None:
        if pos in scales:
            return scales[pos]
        s = specs.get(pos)
        if not s:
            return None
        from .hx711 import HX711Scale
        try:
            scales[pos] = HX711Scale(int(s["dout_gpio"]), int(s["sck_gpio"]),
                                     float(s.get("scale_factor", dflt.get("scale_factor", 420.0))),
                                     float(s.get("offset", 0)))
        except Exception as exc:
            log.warning("scale at position %s unavailable: %s", pos, exc)
            return None
        return scales[pos]

    for pos, s in specs.items():
        if s.get("enabled"):
            factory(pos)
    return Hardware(pumps=OutputPumpBank(outs, writers), inputs=PiInputs(hw.get("estop_gpio"), button),
                    scales=scales, scale_factory=factory, indicator=LedIndicator(led), octopus=octopus,
                    servos=servos, extra={"expander": expander})


def build_hardware(cfg: dict) -> Hardware:
    if cfg["machine"]["simulation"]:
        port = (cfg.get("octopus") or {}).get("hybrid_port")
        return build_sim(cfg, real_octopus_port=port or None)
    return build_pi(cfg)
