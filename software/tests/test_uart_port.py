"""Pi <-> Octopus over the GPIO UART: a named port such as /dev/serial0 is used as given (no USB auto search)."""
import pytest

from cocktail.config import load_config
from cocktail.hw import marlin


def test_config_uses_pi_uart():
    oc = load_config()["octopus"]
    assert oc["port"] == "/dev/serial0" and int(oc["baud"]) == 250000


def test_find_port_returns_named_port_unchanged(monkeypatch):
    monkeypatch.setattr(marlin.glob, "glob", lambda pat: pytest.fail(f"auto search ran for a named port: {pat}"))
    assert marlin.find_port("/dev/serial0") == "/dev/serial0"
    assert marlin.find_port("COM5") == "COM5"


def test_pyserial_opener_opens_named_port(monkeypatch):
    import serial
    seen = {}

    def fake_serial(port, baud, **kw):
        seen.update(port=port, baud=baud)
        return object()
    monkeypatch.setattr(serial, "Serial", fake_serial)
    marlin.pyserial_opener("/dev/serial0", 250000)()
    assert seen == {"port": "/dev/serial0", "baud": 250000}
