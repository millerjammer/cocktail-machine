"""Servos behind one interface: Adafruit-style PCA9685 (I2C) or Pololu Micro Maestro (USB serial, compact protocol).

ServoBus.get(name) returns a NamedServo bound to the controller/channel in config (hardware.servos.<name>).
Angles are 0-180 deg mapped linearly onto min_us..max_us; Admin can also send raw microseconds.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any

log = logging.getLogger("cocktail.servo")


class ServoController:
    name = "base"
    channels = 16

    def set_us(self, channel: int, us: float | None) -> None:   # None = output off (servo limp)
        raise NotImplementedError

    def close(self) -> None:
        pass


class SimServoController(ServoController):
    def __init__(self, name: str = "sim", channels: int = 16):
        self.name, self.channels = name, channels
        self.us: dict[int, float | None] = {}

    def set_us(self, channel: int, us: float | None) -> None:
        self.us[channel] = us


class PCA9685(ServoController):
    """16-channel 12-bit PWM at 50 Hz. MODE1/prescale per the NXP datasheet (25 MHz internal oscillator)."""
    name, channels = "pca9685", 16
    MODE1, MODE2, PRESCALE, LED0_ON_L, ALL_LED_OFF_H = 0x00, 0x01, 0xFE, 0x06, 0xFD

    def __init__(self, bus: int = 1, address: int = 0x40, freq_hz: float = 50.0):
        from smbus2 import SMBus  # type: ignore
        self.bus, self.addr, self.freq = SMBus(bus), address, freq_hz
        self.lock = threading.Lock()
        prescale = int(round(25_000_000 / (4096 * freq_hz))) - 1
        b = self.bus
        b.write_byte_data(self.addr, self.MODE1, 0x10)          # sleep
        b.write_byte_data(self.addr, self.PRESCALE, prescale)
        b.write_byte_data(self.addr, self.MODE2, 0x04)          # totem-pole outputs
        b.write_byte_data(self.addr, self.MODE1, 0x20)          # wake, auto-increment
        time.sleep(0.005)
        b.write_byte_data(self.addr, self.MODE1, 0xA0)          # restart
        b.write_byte_data(self.addr, self.ALL_LED_OFF_H, 0x10)  # every output off until commanded

    def set_us(self, channel: int, us: float | None) -> None:
        with self.lock:
            reg = self.LED0_ON_L + 4 * int(channel)
            if us is None:
                self.bus.write_i2c_block_data(self.addr, reg, [0, 0, 0, 0x10])   # full OFF
                return
            ticks = int(round(us * self.freq * 4096 / 1_000_000))
            ticks = max(0, min(4095, ticks))
            self.bus.write_i2c_block_data(self.addr, reg, [0, 0, ticks & 0xFF, ticks >> 8])

    def close(self) -> None:
        try:
            self.bus.write_byte_data(self.addr, self.ALL_LED_OFF_H, 0x10)
            self.bus.close()
        except Exception:
            pass


class Maestro(ServoController):
    """Pololu Micro Maestro 6-ch on its USB Command Port. Compact protocol: 0x84 ch lo7 hi7, target in 1/4 us.
    Target 0 = stop sending pulses. Set the Maestro's serial mode to 'USB Dual Port' in Maestro Control Center."""
    name, channels = "maestro", 6

    def __init__(self, port: str = "auto", device: int = 12):
        import serial  # type: ignore
        if port == "auto":
            import glob
            hits = sorted(glob.glob("/dev/serial/by-id/*Pololu*Maestro*if00*")) or \
                sorted(glob.glob("/dev/serial/by-id/*Pololu*if00*"))
            if not hits:
                raise RuntimeError("Maestro not found (/dev/serial/by-id/*Pololu*if00*)")
            port = hits[0]
        self.ser = serial.Serial(port, 9600, timeout=0.2)
        self.lock = threading.Lock()

    def set_us(self, channel: int, us: float | None) -> None:
        q = 0 if us is None else int(round(us * 4))
        with self.lock:
            self.ser.write(bytes([0x84, int(channel) & 0x7F, q & 0x7F, (q >> 7) & 0x7F]))

    def errors(self) -> int:
        with self.lock:
            self.ser.write(bytes([0xA1]))
            r = self.ser.read(2)
        return (r[0] | (r[1] << 8)) if len(r) == 2 else -1

    def close(self) -> None:
        try:
            self.ser.close()
        except Exception:
            pass


class NamedServo:
    def __init__(self, bus: "ServoBus", name: str, spec: dict[str, Any]):
        self.bus, self.name, self.spec = bus, name, spec
        self.angle: float | None = None
        self.us: float | None = None

    @property
    def controller(self) -> ServoController:
        return self.bus.controller(self.spec.get("controller", "pca9685"))

    def angle_to_us(self, angle: float) -> float:
        lo, hi = float(self.spec.get("min_us", 500)), float(self.spec.get("max_us", 2500))
        a = max(0.0, min(180.0, float(angle)))
        return lo + (hi - lo) * a / 180.0

    def move(self, angle: float) -> None:
        self.us = self.angle_to_us(angle)
        self.controller.set_us(int(self.spec.get("channel", 0)), self.us)
        self.angle = float(angle)

    def detach(self) -> None:
        self.controller.set_us(int(self.spec.get("channel", 0)), None)
        self.us = None


class ServoBus:
    def __init__(self, hw_cfg: dict[str, Any], sim: bool = False):
        self.cfg = hw_cfg
        self.sim = sim
        self._ctrl: dict[str, ServoController] = {}
        self.errors: dict[str, str] = {}
        self.servos = {n: NamedServo(self, n, dict(s)) for n, s in (hw_cfg.get("servos") or {}).items()}

    def controller(self, kind: str) -> ServoController:
        if kind not in ("pca9685", "maestro"):
            raise ValueError(f"unknown servo controller {kind!r} (pca9685 | maestro)")
        c = self._ctrl.get(kind)
        if c is None:
            if self.sim:
                c = SimServoController(kind, 16 if kind == "pca9685" else 6)
            else:
                try:
                    if kind == "pca9685":
                        p = self.cfg.get("pca9685") or {}
                        c = PCA9685(int(p.get("bus", 1)), int(p.get("address", 0x40)), float(p.get("freq_hz", 50)))
                    else:
                        p = self.cfg.get("maestro") or {}
                        c = Maestro(str(p.get("port", "auto")), int(p.get("device", 12)))
                except Exception as exc:
                    self.errors[kind] = str(exc)
                    raise RuntimeError(f"{kind}: {exc}") from exc
            self._ctrl[kind] = c
        return c

    def get(self, name: str) -> NamedServo:
        if name not in self.servos:
            raise KeyError(f"no servo {name!r} in hardware.servos")
        return self.servos[name]

    def raw(self, kind: str, channel: int, us: float | None) -> None:
        c = self.controller(kind)
        if not 0 <= int(channel) < c.channels:
            raise ValueError(f"{kind} has channels 0-{c.channels - 1}")
        if us is not None and not 400 <= float(us) <= 2600:
            raise ValueError("pulse must be 400-2600 us")
        c.set_us(int(channel), us)

    def status(self) -> dict[str, Any]:
        return {"servos": {n: {"controller": s.spec.get("controller"), "channel": s.spec.get("channel"),
                               "angle": s.angle, "us": s.us} for n, s in self.servos.items()},
                "controllers": {k: "ok" for k in self._ctrl} | {k: f"error: {v}" for k, v in self.errors.items()}}

    def close(self) -> None:
        for s in self.servos.values():
            try:
                s.detach()
            except Exception:
                pass
        for c in self._ctrl.values():
            c.close()
