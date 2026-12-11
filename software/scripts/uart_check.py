#!/usr/bin/env python3
"""Smoke test for the Pi <-> Octopus UART link (TFT header USART1) or any serial port.

    python3 scripts/uart_check.py                  # uses octopus.port / baud from config/config.yaml (/dev/serial0)
    python3 scripts/uart_check.py /dev/serial0 250000

Opens the port, sends M115 and prints the reply. Stop the cocktail service first (it holds the port):
    sudo systemctl stop cocktail
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def main() -> int:
    port, baud = None, None
    if len(sys.argv) > 1:
        port = sys.argv[1]
    if len(sys.argv) > 2:
        baud = int(sys.argv[2])
    if port is None or baud is None:
        try:
            from cocktail.config import load_config
            oc = load_config().get("octopus") or {}
            port = port or str(oc.get("port", "/dev/serial0"))
            baud = baud or int(oc.get("baud", 250000))
        except Exception:
            port, baud = port or "/dev/serial0", baud or 250000
    if port == "auto":
        from cocktail.hw.marlin import find_port
        port = find_port("auto")
    try:
        import serial
    except ImportError:
        print("pyserial is missing: pip install pyserial")
        return 2
    print(f"Opening {port} at {baud} baud ...")
    try:
        s = serial.Serial(port, baud, timeout=0.5)
    except Exception as exc:
        print(f"Could not open {port}: {exc}")
        print("Check: serial hardware enabled (raspi-config), user in group dialout, service stopped.")
        return 2
    with s:
        time.sleep(2.0)                      # an STM32 over UART doesn't reset on open, but give it a moment
        s.reset_input_buffer()
        s.write(b"M115\n")
        s.flush()
        deadline = time.monotonic() + 4.0
        lines: list[str] = []
        while time.monotonic() < deadline:
            raw = s.readline()
            if not raw:
                continue
            line = raw.decode("utf-8", "replace").rstrip()
            lines.append(line)
            print("<", line)
            if line.startswith("ok"):
                break
    fw = next((l for l in lines if "FIRMWARE_NAME" in l), None)
    if fw:
        print("\nOK: the Octopus answered M115 on", port)
        return 0
    print("\nNo M115 reply. Check TX/RX are crossed (Octopus TX PA9 -> Pi RX pin 10, Octopus RX PA10 <- Pi TX pin 8), "
          "GND is connected, the UART firmware is flashed, and dtoverlay=disable-bt is set.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
