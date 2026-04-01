# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
PedalPlayground example - Footswitch pedalboard controller for the Valeton GP-5.

Four switches control presets and per-preset effects:

  A0  (momentary) - navigate UP through the preset list
  A1  (momentary) - navigate DOWN through the preset list
  A2  (latching)  - hold to mute effect 1 for the current preset
  A3  (latching)  - hold to mute effect 2 for the current preset

Copy this file to ``code.py`` on the CIRCUITPY drive.

Requirements:
  - adafruit_ble (in /lib)
  - PedalPlayground    (in /lib)
  - Patched CircuitPython firmware (see patches/ folder)
"""

import time
import board
import digitalio
import neopixel

from PedalPlayground import GP5

# ---------------------------------------------------------------------------
# Visual boot indicator — NeoPixel colors show progress on cold boot
# (serial output is invisible until USB enumerates).
#
#   blue    = code.py started
#   cyan    = BLE adapter enabled (GP5 init OK)
#   yellow  = scanning for GP-5
#   green   = connected + working
#   red     = error (stays red, check serial after auto-reload)
# ---------------------------------------------------------------------------
_px = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.3,
                         pixel_order=neopixel.GRB)

def _status(color, msg=""):
    """Set NeoPixel color and optionally print a message."""
    _px.fill(color)
    if msg:
        print(msg)

_status((0, 0, 80), "[pedalboard] booting...")   # blue = starting

# ---------------------------------------------------------------------------
# Pin configuration
# ---------------------------------------------------------------------------

PIN_UP = board.A0          # momentary switch – next preset
PIN_DOWN = board.A1        # momentary switch – previous preset
PIN_FX1_MUTE = board.A2    # latching switch – mute effect 1
PIN_FX2_MUTE = board.A3    # latching switch – mute effect 2

# ---------------------------------------------------------------------------
# GP-5 connection
# ---------------------------------------------------------------------------

#GP5_ADDRESS = "d2:ec:80:12:34:56"   # set to pedal MAC for faster pairing
GP5_ADDRESS = None                  # set to None to connect to any GP-5

# ---------------------------------------------------------------------------
# Preset list
#
# Each entry is (preset_number, effect_1, effect_2).
# effect_1 / effect_2 are any valid GP-5 effect name:
#   NR, PRE, DST, AMP, CAB, EQ, MOD, DLY, RVB
# ---------------------------------------------------------------------------

PRESETS = [
    # (preset, fx1,  fx2)
    (3,       "DST", "DLY"),
    (7,       "MOD", "RVB"),
    (12,      "DST", "RVB"),
    (25,      "EQ",  "MOD"),
    (42,      "AMP", "DLY"),
]

# ---------------------------------------------------------------------------
# Debounce time (seconds)
# ---------------------------------------------------------------------------

DEBOUNCE = 0.20

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_switch(pin):
    """Create a digital input with internal pull-up."""
    sw = digitalio.DigitalInOut(pin)
    sw.direction = digitalio.Direction.INPUT
    sw.pull = digitalio.Pull.UP
    return sw


def pressed(sw):
    """Return True when the switch is pressed (active-low)."""
    return not sw.value

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

sw_up = make_switch(PIN_UP)
sw_down = make_switch(PIN_DOWN)
sw_fx1 = make_switch(PIN_FX1_MUTE)
sw_fx2 = make_switch(PIN_FX2_MUTE)

try:
    gp5 = GP5(address=GP5_ADDRESS, debug=True)
    _status((0, 80, 80), "[pedalboard] BLE init OK")  # cyan
except Exception as e:
    _status((80, 0, 0), "[pedalboard] BLE init FAILED: " + str(e))  # red
    # Stay red forever so user can see it on cold boot
    while True:
        time.sleep(1)

# Previous switch readings for edge detection (momentary only).
prev_up = False
prev_down = False

# Track mute state so we only send BLE commands on edges.
fx1_muted = False
fx2_muted = False

index = 0  # current position in PRESETS


def apply_preset():
    """Send the current preset with both effects ON."""
    global fx1_muted, fx2_muted
    preset_num, fx1_name, fx2_name = PRESETS[index]
    fx1_muted = False
    fx2_muted = False
    print("[pedalboard] Preset", preset_num,
          " FX1:", fx1_name, "= ON",
          " FX2:", fx2_name, "= ON")
    gp5.select_preset(preset_num)
    gp5.set_effect(fx1_name, on=True)
    gp5.set_effect(fx2_name, on=True)


while True:
    # --- Connect / reconnect ---
    try:
        _status((80, 80, 0), "[pedalboard] connecting...")  # yellow = scanning
        gp5.connect()
        _status((0, 80, 0))  # green = connected
        apply_preset()

        # --- Main loop ---
        while gp5.connected:
            cur_up = pressed(sw_up)
            cur_down = pressed(sw_down)

            # A0 / A1: momentary — act on press edge
            if cur_up and not prev_up:
                index = (index + 1) % len(PRESETS)
                apply_preset()
                time.sleep(DEBOUNCE)

            if cur_down and not prev_down:
                index = (index - 1) % len(PRESETS)
                apply_preset()
                time.sleep(DEBOUNCE)

            prev_up = cur_up
            prev_down = cur_down

            # A2 / A3: latching — effect OFF while switch is on
            cur_fx1 = pressed(sw_fx1)
            if cur_fx1 and not fx1_muted:
                fx1_muted = True
                _, fx1_name, _ = PRESETS[index]
                gp5.set_effect(fx1_name, on=False)
                print("[pedalboard]", fx1_name, "-> OFF")
            elif not cur_fx1 and fx1_muted:
                fx1_muted = False
                _, fx1_name, _ = PRESETS[index]
                gp5.set_effect(fx1_name, on=True)
                print("[pedalboard]", fx1_name, "-> ON")

            cur_fx2 = pressed(sw_fx2)
            if cur_fx2 and not fx2_muted:
                fx2_muted = True
                _, _, fx2_name = PRESETS[index]
                gp5.set_effect(fx2_name, on=False)
                print("[pedalboard]", fx2_name, "-> OFF")
            elif not cur_fx2 and fx2_muted:
                fx2_muted = False
                _, _, fx2_name = PRESETS[index]
                gp5.set_effect(fx2_name, on=True)
                print("[pedalboard]", fx2_name, "-> ON")

            time.sleep(0.02)  # poll interval

    except Exception as e:
        _status((80, 0, 0), "[pedalboard] Error: " + str(e))  # red

    gp5.disconnect()
    _status((80, 40, 0), "[pedalboard] Reconnecting in 8s...")  # orange
    time.sleep(8)
