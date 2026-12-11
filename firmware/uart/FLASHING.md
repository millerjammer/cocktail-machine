# Cocktail v25.1 firmware with UART link (Marlin 2.1.2.10, BTT Octopus V1.1)

`firmware.bin`: 83,716 bytes, env `STM32F446ZE_btt`.
SHA-256 `eb01f9ea408a3d7ad480843aabdc34457d5aa7451d330a0e9818ecbc95023d77`

This is the v25 / v25.1 cocktail firmware (A4988 drivers, hall-sensor homing on X-STOP, EMERGENCY_PARSER, small pumps on
FAN0–FAN3) plus a second serial port for the Raspberry Pi UART:

| Setting | Value | Meaning |
|---|---|---|
| `SERIAL_PORT` | `-1` | USB-C (native USB CDC) stays enabled, for USB debug / a PC |
| `SERIAL_PORT_2` | `1` | USART1 = TX **PA9**, RX **PA10**, the **TFT header** |
| `BAUDRATE` | `250000` | used by USART1 (USB CDC ignores baud) |

Marlin answers each command on the port it came from. Keepalives ("busy") and unsolicited reports go to all ports.
EMERGENCY_PARSER (M112 / M410 / M108) is hooked on both the USB and the UART receive path.

## Flash from microSD
1. Format a microSD card as **FAT32**.
2. Copy `firmware.bin` to the **root** of the card. Keep the name exactly `firmware.bin`.
3. Put the card in the Octopus and power-cycle the board (or press RESET).
4. Wait about 10 s. When the file has been renamed to **`FIRMWARE.CUR`**, flashing is done.
5. Remove the card (optional) and power-cycle again.

## Check the link
With the Pi wired to the TFT header (Octopus TX PA9 → Pi RX GPIO15 pin 10, Octopus RX PA10 ← Pi TX GPIO14 pin 8, GND ↔ GND),
and the Pi serial set up (see `software/README.md`, "Pi ↔ Octopus over UART"):

    cd software && sudo systemctl stop cocktail
    .venv/bin/python scripts/uart_check.py          # opens /dev/serial0 @ 250000, sends M115

Expect a `FIRMWARE_NAME:Marlin 2.1.2.10 ... MACHINE_TYPE:Cocktail v25` line followed by `ok`.

The built configuration is in `Configuration.h` / `Configuration_adv.h` next to this file
(build tree: `/workspace/marlin-octopus/uart-v25`).
