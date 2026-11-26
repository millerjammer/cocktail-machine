"""Raspberry Pi driver layer (gpiozero + lgpio + smbus2; Pi 4 and Pi 5).

Boot/fault safety
* Pump pins and stepper STEP pins default to pull-DOWN at boot; the shared TMC2209
  EN line (GPIO4) defaults to pull-UP = drivers disabled until the app enables them.
* MCP23017 powers up with every pin as an input (high-Z); the D4184 gate
  pull-downs and the DRV8871's internal input pull-downs keep motors off.
* The e-stop NC contact cuts the whole 12 V ACTUATOR rail (pumps, steppers,
  ice auger, stir motor, rinse pump) in hardware; GPIO19 only informs software.
"""
from __future__ import annotations

import logging
import threading
import time

from .base import (DigitalIn, DigitalOut, HBridge, Indicator, Inputs, PumpBank, Servo, StepperAxis,
                   trapezoid)

log = logging.getLogger("cocktail.gpio")

try:
    import lgpio  # type: ignore
    from gpiozero import AngularServo, Button, DigitalInputDevice, OutputDevice  # type: ignore
except ImportError as exc:  # pragma: no cover - Pi only
    raise ImportError("gpiozero/lgpio not available - install python3-gpiozero python3-lgpio "
                      "or run with COCKTAIL_SIM=1") from exc

from .hx711 import _open_chip


class GpioPumpBank(PumpBank):
    def __init__(self, pump_gpios: dict[int, int], active_high: bool = True):
        super().__init__(pump_gpios)
        self._dev = {pid: OutputDevice(pin, active_high=active_high, initial_value=False)
                     for pid, pin in pump_gpios.items()}

    def _write(self, pump_id: int, on: bool) -> None:
        dev = self._dev[pump_id]
        dev.on() if on else dev.off()

    def close(self) -> None:
        self.all_off()
        for d in self._dev.values():
            d.close()


class GpioOut(DigitalOut):
    def __init__(self, pin: int, active_high: bool = True):
        super().__init__()
        self._d = OutputDevice(pin, active_high=active_high, initial_value=False)

    def _write(self, on: bool) -> None:
        self._d.on() if on else self._d.off()


class GpioIn(DigitalIn):
    def __init__(self, pin: int, active_low: bool = True):
        self._d = DigitalInputDevice(pin, pull_up=active_low, bounce_time=None)

    def read(self) -> bool:
        return bool(self._d.value)


class Mcp23017:
    IODIRA, IODIRB, GPPUA, GPPUB, GPIOA, GPIOB, OLATA, OLATB = 0x00, 0x01, 0x0C, 0x0D, 0x12, 0x13, 0x14, 0x15

    def __init__(self, bus: int = 1, address: int = 0x20):
        from smbus2 import SMBus  # type: ignore
        self.bus, self.addr = SMBus(bus), address
        self.lock = threading.Lock()
        self.olat = [0, 0]
        self.iodir = [0xFF, 0xFF]
        self.gppu = [0, 0]
        for reg, val in ((self.OLATA, 0), (self.OLATB, 0)):
            self.bus.write_byte_data(self.addr, reg, val)

    def setup_output(self, pin: int) -> None:
        with self.lock:
            p, b = divmod(pin, 8)
            self.iodir[p] &= ~(1 << b)
            self.bus.write_byte_data(self.addr, self.OLATA + p, self.olat[p])
            self.bus.write_byte_data(self.addr, self.IODIRA + p, self.iodir[p])

    def setup_input(self, pin: int, pullup: bool = True) -> None:
        with self.lock:
            p, b = divmod(pin, 8)
            self.iodir[p] |= 1 << b
            if pullup:
                self.gppu[p] |= 1 << b
            self.bus.write_byte_data(self.addr, self.GPPUA + p, self.gppu[p])
            self.bus.write_byte_data(self.addr, self.IODIRA + p, self.iodir[p])

    def write(self, pin: int, val: bool) -> None:
        with self.lock:
            p, b = divmod(pin, 8)
            self.olat[p] = (self.olat[p] | (1 << b)) if val else (self.olat[p] & ~(1 << b))
            self.bus.write_byte_data(self.addr, self.OLATA + p, self.olat[p])

    def read(self, pin: int) -> bool:
        with self.lock:
            p, b = divmod(pin, 8)
            return bool(self.bus.read_byte_data(self.addr, self.GPIOA + p) & (1 << b))

    def all_outputs_low(self) -> None:
        with self.lock:
            self.olat = [0, 0]
            self.bus.write_byte_data(self.addr, self.OLATA, 0)
            self.bus.write_byte_data(self.addr, self.OLATB, 0)


class McpOut(DigitalOut):
    def __init__(self, mcp: Mcp23017, pin: int):
        super().__init__()
        self.mcp, self.pin = mcp, pin
        mcp.setup_output(pin)

    def _write(self, on: bool) -> None:
        self.mcp.write(self.pin, on)


class McpIn(DigitalIn):
    def __init__(self, mcp: Mcp23017, pin: int, active_low: bool = True):
        self.mcp, self.pin, self.active_low = mcp, pin, active_low
        mcp.setup_input(pin, pullup=True)

    def read(self) -> bool:
        v = self.mcp.read(self.pin)
        return (not v) if self.active_low else v


class GpioInputs(Inputs):
    def __init__(self, estop_gpio: int, button: DigitalIn | None):
        self._estop = Button(estop_gpio, pull_up=True, bounce_time=0.02)
        self._button = button
        self._last = False

    def estop_pressed(self) -> bool:
        return bool(self._estop.is_pressed)

    def button_pressed(self) -> bool:  # edge-detect the polled MCP input
        if self._button is None:
            return False
        v = self._button.read()
        edge = v and not self._last
        self._last = v
        return edge

    def close(self) -> None:
        self._estop.close()


class GpioStepper(StepperAxis):
    """STEP/DIR via lgpio hardware-timed pulse trains (tx_pulse) in short ramp segments.
    Each segment emits an exact pulse count, so position stays exact; stop() is honoured
    between segments (<= ~15 ms)."""

    def __init__(self, step: int, dir_: int, invert_dir: bool = False):
        super().__init__()
        self.h = _open_chip()
        self.step, self.dir, self.invert = step, dir_, invert_dir
        lgpio.gpio_claim_output(self.h, step, 0)
        lgpio.gpio_claim_output(self.h, dir_, 0)

    def move_steps(self, steps: int, speed: float, accel: float, stop=None) -> int:
        sign = 1 if steps >= 0 else -1
        lgpio.gpio_write(self.h, self.dir, int((sign > 0) ^ self.invert))
        time.sleep(0.0005)
        done = 0
        self.moving = True
        try:
            for f, n in trapezoid(steps, speed, accel):
                if stop and stop():
                    break
                period = int(1_000_000 / f)
                lgpio.tx_pulse(self.h, self.step, max(3, period // 2), period - max(3, period // 2), 0, n)
                while lgpio.tx_busy(self.h, self.step, lgpio.TX_PWM):
                    time.sleep(0.001)
                done += n
                self.position += sign * n
        finally:
            lgpio.tx_pulse(self.h, self.step, 0, 0, 0, 0)
            lgpio.gpio_write(self.h, self.step, 0)
            self.moving = False
        return sign * done

    def close(self) -> None:
        try:
            lgpio.gpiochip_close(self.h)
        except Exception:
            pass


class GpioServo(Servo):
    def __init__(self, pin: int):
        self._s = AngularServo(pin, min_angle=0, max_angle=180, min_pulse_width=0.5e-3,
                               max_pulse_width=2.5e-3, initial_angle=None)

    def move(self, angle: float) -> None:
        self._s.angle = angle
        self.angle = angle
        time.sleep(0.5)
        self._s.detach()  # stop the jitter/buzz once in place


class McpIndicator(Indicator):
    def __init__(self, led: DigitalOut | None):
        self.led = led
        self._blink = threading.Event()
        self._t: threading.Thread | None = None

    def _blinker(self) -> None:
        while self._blink.is_set():
            self.led.set(not self.led.value)
            time.sleep(0.4)

    def set_state(self, state: str, progress: float = 0.0) -> None:
        if not self.led:
            return
        if state == "waiting_glass":
            if not self._blink.is_set():
                self._blink.set()
                self._t = threading.Thread(target=self._blinker, daemon=True)
                self._t.start()
        else:
            self._blink.clear()
            self.led.set(state in ("idle", "running"))


def build_gpio_hardware(cfg: dict, pump_gpios: dict[int, int]):
    from . import Hardware
    hw = cfg["hardware"]
    mcfg = hw["mcp23017"]
    mcp = Mcp23017(int(mcfg.get("bus", 1)), int(mcfg.get("address", 0x20)))
    pins = mcfg["pins"]
    button = McpIn(mcp, pins["button"])
    led = McpOut(mcp, pins["pour_led"])
    scale = ice_scale = None
    from .hx711 import HX711Scale
    for key in ("scale", "ice_scale"):
        sc = hw.get(key) or {}
        if sc.get("enabled"):
            try:
                s = HX711Scale(sc["dout_gpio"], sc["sck_gpio"], float(sc.get("scale_factor", 420.0)),
                               float(sc.get("offset", 0)))
                if key == "scale":
                    scale = s
                else:
                    ice_scale = s
            except Exception as exc:
                log.warning("%s disabled: %s", key, exc)
    tt, sz = hw["turntable"], hw["stir_z"]
    return Hardware(
        pumps=GpioPumpBank(pump_gpios, hw.get("pump_active_high", True)),
        inputs=GpioInputs(hw["estop_gpio"], button),
        scale=scale, ice_scale=ice_scale,
        indicator=McpIndicator(led),
        turntable=GpioStepper(tt["step_gpio"], tt["dir_gpio"], tt.get("invert_dir", False)),
        tt_home=GpioIn(tt["home_gpio"], active_low=True),
        stir_z=GpioStepper(sz["step_gpio"], sz["dir_gpio"], sz.get("invert_dir", False)),
        z_home=GpioIn(sz["home_gpio"], active_low=True),
        stepper_enable=GpioOut(hw["stepper_enable_gpio"], active_high=False),  # TMC2209 EN is active-LOW
        ir={k: McpIn(mcp, pins[f"ir_{k}"]) for k in ("load", "ice", "stir")},
        stir_motor=McpOut(mcp, pins["stir_motor"]),
        rinse_pump=McpOut(mcp, pins["rinse_pump"]),
        ice_motor=HBridge(McpOut(mcp, pins["ice_in1"]), McpOut(mcp, pins["ice_in2"])),
        servo=GpioServo(hw["servo_gpio"]),
        extra={"mcp": mcp})
