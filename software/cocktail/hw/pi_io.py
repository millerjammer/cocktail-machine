"""Raspberry Pi side I/O for v25: I2C 16-bit expander -> MOSFET boards, HX711s, optional e-stop sense.

Motion (turntable + spin wheel) lives on the Octopus (see marlin.py); servos on the PCA9685 / Maestro (servo.py).

Boot/fault safety
* MCP23017 / PCF8575 power up with every pin as an input (MCP) or weak-high (PCF). The MOSFET boards need their own
  IN pull-downs for the MCP; for a PCF8575 set ``active_high: false`` only if the boards switch on LOW (see WIRING.md).
* ``scripts/all_off.py`` (systemd ExecStopPost) drives every expander output to OFF and sends M410/M18 to Marlin.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable

from .base import DigitalIn, DigitalOut, Indicator, Inputs, PumpBank

log = logging.getLogger("cocktail.pi")


class Mcp23017:
    IODIRA, IODIRB, GPPUA, GPPUB, GPIOA, GPIOB, OLATA, OLATB = 0x00, 0x01, 0x0C, 0x0D, 0x12, 0x13, 0x14, 0x15

    def __init__(self, bus: int = 1, address: int = 0x20, bus_obj: Any = None):
        if bus_obj is None:
            from smbus2 import SMBus  # type: ignore
            bus_obj = SMBus(bus)
        self.bus, self.addr = bus_obj, address
        self.lock = threading.Lock()
        self.olat = [0, 0]
        self.iodir = [0xFF, 0xFF]
        self.gppu = [0, 0]
        for reg, val in ((self.OLATA, 0), (self.OLATB, 0)):
            self.bus.write_byte_data(self.addr, reg, val)

    def setup_output(self, pin: int, initial: bool = False) -> None:
        with self.lock:
            p, b = divmod(pin, 8)
            self.olat[p] = (self.olat[p] | (1 << b)) if initial else (self.olat[p] & ~(1 << b))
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


class Pcf8575:
    """Quasi-bidirectional 16-bit expander: write 1 = weak high / input, 0 = strong low. Two bytes per write."""

    def __init__(self, bus: int = 1, address: int = 0x20, bus_obj: Any = None):
        if bus_obj is None:
            from smbus2 import SMBus  # type: ignore
            bus_obj = SMBus(bus)
        self.bus, self.addr = bus_obj, address
        self.lock = threading.Lock()
        self.state = 0xFFFF
        self._flush()

    def _flush(self) -> None:
        self.bus.write_byte_data(self.addr, self.state & 0xFF, (self.state >> 8) & 0xFF)

    def setup_output(self, pin: int, initial: bool = False) -> None:
        self.write(pin, initial)

    def setup_input(self, pin: int, pullup: bool = True) -> None:
        self.write(pin, True)

    def write(self, pin: int, val: bool) -> None:
        with self.lock:
            self.state = (self.state | (1 << pin)) if val else (self.state & ~(1 << pin))
            self._flush()

    def read(self, pin: int) -> bool:
        from smbus2 import i2c_msg  # type: ignore
        with self.lock:
            msg = i2c_msg.read(self.addr, 2)          # one transaction: P0-P7 then P10-P17
            self.bus.i2c_rdwr(msg)
            lo, hi = list(msg)
            return bool(((hi << 8) | lo) & (1 << pin))


def make_expander(cfg: dict[str, Any], bus_obj: Any = None):
    kind = (cfg.get("type") or "mcp23017").lower()
    if kind == "none":
        return None
    cls = {"mcp23017": Mcp23017, "pcf8575": Pcf8575}.get(kind)
    if cls is None:
        raise ValueError(f"unknown expander type {kind!r}")
    return cls(int(cfg.get("bus", 1)), int(cfg.get("address", 0x20)), bus_obj=bus_obj)


class ExpanderOut(DigitalOut):
    def __init__(self, exp, pin: int, active_high: bool = True):
        super().__init__()
        self.exp, self.pin, self.ah = exp, pin, active_high
        exp.setup_output(pin, initial=not active_high)

    def _write(self, on: bool) -> None:
        self.exp.write(self.pin, on if self.ah else not on)


class ExpanderIn(DigitalIn):
    def __init__(self, exp, pin: int, active_low: bool = True):
        self.exp, self.pin, self.active_low = exp, pin, active_low
        exp.setup_input(pin, pullup=True)

    def read(self) -> bool:
        v = self.exp.read(self.pin)
        return (not v) if self.active_low else v


def output_writer(spec: str, *, expander=None, active_high: bool = True,
                  octopus: Callable[[str], Any] | None = None, gpio_factory: Callable[[int, bool], Any] | None = None,
                  pca_factory: Callable[[], Any] | None = None, pca_kickstart_s: float = 0.0
                  ) -> Callable[[bool], None]:
    """Turn an output spec ("mcp:3", "pcf:3", "gpio:17", "fan:2", "pca:4", "m42:<pin>") into an on/off callable.
    "fan:" (Octopus) and "pca:" (PCA9685 channel on the shared I2C PWM chip) callables also take a 0-255 level."""
    kind, _, arg = str(spec).partition(":")
    kind = kind.strip().lower()
    if kind in ("mcp", "pcf", "exp"):
        if expander is None:
            raise RuntimeError(f"{spec}: no I/O expander configured")
        out = ExpanderOut(expander, int(arg), active_high)
        return out.set
    if kind == "gpio":
        if gpio_factory is None:
            raise RuntimeError(f"{spec}: Pi GPIO not available")
        dev = gpio_factory(int(arg), active_high)
        return lambda on: dev.on() if on else dev.off()
    if kind == "fan":
        if octopus is None:
            raise RuntimeError(f"{spec}: Octopus not available")
        p = int(arg)

        def fan(on: bool, level: int | None = None) -> None:
            duty = (255 if level is None else max(0, min(255, int(level)))) if on else 0
            octopus(f"M106 P{p} S{duty}" if duty > 0 else f"M107 P{p}")
        fan.pwm = True                     # type: ignore[attr-defined]   # accepts a 0-255 level
        return fan
    if kind == "pca":
        ch = int(arg)
        if not 0 <= ch <= 15:
            raise ValueError(f"{spec}: PCA9685 channels are 0-15")
        if pca_factory is None:
            raise RuntimeError(f"{spec}: PCA9685 not available")
        chip = pca_factory()                   # the ONE shared PCA9685 (same object the servo uses)
        running = {"on": False}

        def pca(on: bool, level: int | None = None) -> None:
            duty = (255 if level is None else max(0, min(255, int(level)))) if on else 0
            if duty <= 0:
                chip.set_duty(ch, 0.0)         # steady OFF
                running["on"] = False
                return
            if pca_kickstart_s > 0 and not running["on"] and duty < 255:
                chip.set_duty(ch, 1.0)         # short full-power kick so a slow duty still starts the motor
                time.sleep(pca_kickstart_s)
            chip.set_duty(ch, duty / 255.0)    # 255 = steady ON (no switching)
            running["on"] = True
        pca.pwm = True                         # type: ignore[attr-defined]   # accepts a 0-255 level
        return pca
    if kind == "m42":
        if octopus is None:
            raise RuntimeError(f"{spec}: Octopus not available")
        # I = ignore Marlin's pin protection (the heater outputs are "protected" pins even with no hotend)
        return lambda on: octopus(f"M42 P{arg} S{255 if on else 0} I")
    raise ValueError(f"bad pump output spec {spec!r} (mcp:N | pcf:N | gpio:N | fan:N | pca:N | m42:PIN)")


class OutputPumpBank(PumpBank):
    def __init__(self, outputs: dict[int, str], writers: dict[int, Callable[[bool], None]]):
        super().__init__(outputs)
        self.writers = writers
        for w in writers.values():
            try:
                w(False)
            except Exception as exc:
                log.warning("pump output init: %s", exc)

    def _write(self, pump_id: int, on: bool) -> None:
        self.writers[pump_id](on)

    def _write_level(self, pump_id: int, level: int) -> None:
        w = self.writers[pump_id]
        if getattr(w, "pwm", False):
            w(level > 0, level)
        else:
            w(level > 0)


class PiInputs(Inputs):
    def __init__(self, estop_gpio: int | None, button: DigitalIn | None):
        self._estop = None
        if estop_gpio is not None:
            from gpiozero import Button  # type: ignore
            self._estop = Button(int(estop_gpio), pull_up=True, bounce_time=0.02)
        self._button = button
        self._last = False
        self.soft_estop = False

    def estop_pressed(self) -> bool:
        return self.soft_estop or bool(self._estop is not None and self._estop.is_pressed)

    def button_pressed(self) -> bool:
        if self._button is None:
            return False
        try:
            v = self._button.read()
        except Exception:
            return False
        edge = v and not self._last
        self._last = v
        return edge

    def close(self) -> None:
        if self._estop is not None:
            self._estop.close()


class LedIndicator(Indicator):
    def __init__(self, led: DigitalOut | None):
        self.led = led
        self._blink = threading.Event()

    def _blinker(self) -> None:
        import time
        while self._blink.is_set():
            self.led.set(not self.led.value)
            time.sleep(0.4)

    def set_state(self, state: str, progress: float = 0.0) -> None:
        if not self.led:
            return
        if state == "waiting_glass":
            if not self._blink.is_set():
                self._blink.set()
                threading.Thread(target=self._blinker, daemon=True).start()
        else:
            self._blink.clear()
            self.led.set(state in ("idle", "running"))
