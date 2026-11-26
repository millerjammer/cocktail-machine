"""Hardware abstraction layer.

The Raspberry Pi drives everything directly (GPIO + an MCP23017 I2C expander +
two STEP/DIR stepper drivers); see firmware/README.md for the rationale.
Every class has a simulated twin so the full stack runs on a laptop / in CI.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from .base import (DigitalIn, DigitalOut, HBridge, Indicator, Inputs, PumpBank, ScaleBase, Servo,
                   StepperAxis)
from .sim import (SimFuncIn, SimHopperScale, SimIceMotor, SimIndicator, SimInputs, SimPin, SimPumpBank,
                  SimServo, SimSlotScale, SimStepper, SimWorld)

log = logging.getLogger("cocktail.hw")

__all__ = ["Hardware", "build_hardware", "SimWorld", "PumpBank", "ScaleBase"]


@dataclass
class Hardware:
    pumps: PumpBank
    inputs: Inputs
    scale: ScaleBase | None            # pour-station load cell
    ice_scale: ScaleBase | None        # hopper load cell
    indicator: Indicator
    turntable: StepperAxis
    tt_home: DigitalIn
    stir_z: StepperAxis
    z_home: DigitalIn
    stepper_enable: DigitalOut         # True = drivers enabled (polarity handled by driver)
    ir: dict[str, DigitalIn]           # load / ice / stir glass sensors
    stir_motor: DigitalOut
    rinse_pump: DigitalOut
    ice_motor: HBridge
    servo: Servo
    world: SimWorld | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def close(self) -> None:
        for part in (self.pumps, self.inputs, self.scale, self.ice_scale, self.indicator, self.turntable, self.stir_z):
            try:
                part and part.close()
            except Exception:
                pass
        for out in (self.stir_motor, self.rinse_pump):
            try:
                out.off()
            except Exception:
                pass
        try:
            self.ice_motor.stop()
            self.stepper_enable.off()
        except Exception:
            pass


def build_sim(cfg: dict, pump_gpios: dict[int, int]) -> Hardware:
    car = cfg["carousel"]
    speed = float(cfg["machine"].get("sim_speed", 1.0))
    world = SimWorld(int(car["slots"]), dict(car["stations"]), speed)
    pumps = SimPumpBank(pump_gpios, world)
    enable = SimPin("enable")
    spr = car["motor_steps_per_rev"] * car["microsteps"] * car["gear_ratio"]
    steps_per_index = spr / car["slots"]

    def tt_moving(m: bool) -> None:
        with world.lock:
            world.moving = m

    tt = SimStepper("turntable", speed, on_move=tt_moving, enabled=lambda: enable.value)
    world_ref = world

    def tt_home() -> bool:  # magnet at slot-0-at-A, window ~ 1/40 of an index
        pos = tt.position % int(spr)
        return pos < max(1, steps_per_index / 40)

    def tt_sync() -> None:  # keep world.index in step with the stepper
        world_ref.index = int(round(tt.position / steps_per_index)) % world_ref.n
    tt.on_move = lambda m: (tt_moving(m), tt_sync())

    tt.position = int(spr) - 300  # power-up: just short of the home magnet
    z = SimStepper("stir_z", speed, enabled=lambda: enable.value)
    z.position = int(20 * cfg["stir"].get("steps_per_mm", 200))  # power-up: somewhere below home
    world.z_down = True

    ir = {st: SimFuncIn(lambda st=st: (not world.moving) and world.glass[world.slot_at(st)])
          for st in ("load", "ice", "stir")}
    hw = Hardware(
        pumps=pumps, inputs=SimInputs(),
        scale=SimSlotScale(world, pumps), ice_scale=SimHopperScale(world),
        indicator=SimIndicator(), turntable=tt, tt_home=SimFuncIn(tt_home),
        stir_z=z, z_home=SimFuncIn(lambda: z.position <= 0),
        stepper_enable=enable, ir=ir, stir_motor=SimPin("stir"), rinse_pump=SimPin("rinse"),
        ice_motor=SimIceMotor(world, float(cfg["ice"].get("rate_g_s", 18))), servo=SimServo(), world=world)
    return hw


def build_hardware(cfg: dict, pump_gpios: dict[int, int]) -> Hardware:
    if cfg["machine"]["simulation"]:
        return build_sim(cfg, pump_gpios)
    from .gpio_driver import build_gpio_hardware  # Pi only
    return build_gpio_hardware(cfg, pump_gpios)
