#!/usr/bin/env python3
"""v2 bring-up / pin test.  Run ON THE PI with the service stopped:

    sudo systemctl stop cocktail
    /opt/cocktail/venv/bin/python firmware/pin_test.py            # interactive menu
    /opt/cocktail/venv/bin/python firmware/pin_test.py inputs     # just watch inputs

Uses the same driver code as the server (cocktail.hw.gpio_driver) so a pass here
means the wiring matches config.yaml.  Keep a hand on the e-stop.
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "software"))
from cocktail.config import load_config  # noqa: E402
from cocktail.hw.gpio_driver import build_gpio_hardware  # noqa: E402

cfg = load_config()
pumps = {p["id"]: p["gpio"] for p in cfg["pumps"]}
hw = build_gpio_hardware(cfg, pumps)
car, stir = cfg["carousel"], cfg["stir"]
spi = int(car["motor_steps_per_rev"] * car["microsteps"] * car["gear_ratio"] / car["slots"])


def inputs(seconds: float = 20.0) -> None:
    print("Watching inputs (Ctrl-C to stop). Press buttons / wave a glass / turn the table by hand.")
    t0 = time.time()
    try:
        while time.time() - t0 < seconds:
            g = hw.scale.grams() if hw.scale else None
            ig = hw.ice_scale.grams() if hw.ice_scale else None
            print(f"\restop={int(hw.inputs.estop_pressed())} btn={int(hw.inputs.button_pressed())} "
                  f"ir A/B/D={int(hw.ir['load'].read())}{int(hw.ir['ice'].read())}{int(hw.ir['stir'].read())} "
                  f"tt_home={int(hw.tt_home.read())} z_home={int(hw.z_home.read())} "
                  f"pour={'-' if g is None else f'{g:7.1f}'}g ice={'-' if ig is None else f'{ig:7.1f}'}g   ",
                  end="", flush=True)
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    print()


def pumps_test() -> None:
    for pid in sorted(pumps):
        input(f"Pump {pid} (GPIO{pumps[pid]}) 1 s - Enter...")
        hw.pumps.on(pid); time.sleep(1); hw.pumps.off(pid)
    input("Rinse pump (MCP GPB2) 1 s - Enter..."); hw.rinse_pump.on(); time.sleep(1); hw.rinse_pump.off()


def outputs_test() -> None:
    input("POUR button LED blink - Enter...")
    for _ in range(3):
        hw.indicator.set_state("waiting_glass"); time.sleep(0.4); hw.indicator.set_state("idle"); time.sleep(0.4)
    input("Stir spin motor 1 s (spoon must be UP or in air) - Enter..."); hw.stir_motor.on(); time.sleep(1); hw.stir_motor.off()
    input("Ice auger FORWARD 1 s - Enter..."); hw.ice_motor.forward(); time.sleep(1); hw.ice_motor.stop()
    input("Ice auger REVERSE 1 s - Enter..."); hw.ice_motor.reverse(); time.sleep(1); hw.ice_motor.stop()
    input("Rinse-cup servo: in -> out -> in - Enter...")
    for a in (stir["servo_cup_in_deg"], stir["servo_cup_out_deg"], stir["servo_cup_in_deg"]):
        hw.servo.move(float(a)); time.sleep(0.8)
    hw.servo.detach()


def steppers_test() -> None:
    hw.stepper_enable.on()
    try:
        input(f"Turntable +1 index ({spi} steps, should turn 60 deg CCW from above) - Enter...")
        hw.turntable.move_steps(spi, car["home_speed_sps"] * 2, car["accel_sps2"], hw.inputs.estop_pressed)
        input("Turntable -1 index back - Enter...")
        hw.turntable.move_steps(-spi, car["home_speed_sps"] * 2, car["accel_sps2"], hw.inputs.estop_pressed)
        mm = 10
        input(f"Stir Z: UP {mm} mm (towards the switch) then back DOWN - make sure nothing is under the spoon. Enter...")
        sp = stir["home_speed_mm_s"] * stir["steps_per_mm"]
        hw.stir_z.move_steps(-int(mm * stir["steps_per_mm"]), sp, sp * 4, lambda: hw.inputs.estop_pressed() or hw.z_home.read())
        hw.stir_z.move_steps(int(mm * stir["steps_per_mm"]), sp, sp * 4, hw.inputs.estop_pressed)
    finally:
        hw.stepper_enable.off()


MENU = {"1": ("watch inputs", inputs), "2": ("pumps 1-9", pumps_test), "3": ("MCP outputs, ice, servo", outputs_test),
        "4": ("steppers (turntable, stir Z)", steppers_test)}
try:
    if len(sys.argv) > 1 and sys.argv[1] == "inputs":
        inputs(3600)
    else:
        while True:
            print("\n".join(f" {k}) {v[0]}" for k, v in MENU.items()) + "\n q) quit")
            c = input("> ").strip()
            if c == "q":
                break
            if c in MENU:
                MENU[c][1]()
finally:
    hw.close()
    print("all outputs off")
