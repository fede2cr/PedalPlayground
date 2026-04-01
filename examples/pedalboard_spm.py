# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
PedalPlayground example - Footswitch pedalboard controller for the Sonicake
Pocket Master (SPM / Smart Box BLE).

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

from PedalPlayground import SPM

# ---------------------------------------------------------------------------
# Visual boot indicator — NeoPixel colors show progress on cold boot
# ---------------------------------------------------------------------------
_px = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.3,
                         pixel_order=neopixel.GRB)

def _status(color, msg=""):
    """Set NeoPixel color and optionally print a message."""
    _px.fill(color)
    if msg:
        print(msg)

_status((0, 0, 80), "[pedalboard-spm] booting...")   # blue = starting

# ---------------------------------------------------------------------------
# Pin configuration
# ---------------------------------------------------------------------------

PIN_UP = board.A0          # momentary switch – next preset
PIN_DOWN = board.A1        # momentary switch – previous preset
PIN_FX1_MUTE = board.A2    # latching switch – mute effect 1
PIN_FX2_MUTE = board.A3    # latching switch – mute effect 2

# ---------------------------------------------------------------------------
# SPM connection
# ---------------------------------------------------------------------------

#SPM_ADDRESS = "cd:ad:81:12:34:56"   # set to pedal MAC for faster pairing 
SPM_ADDRESS = None                  # set to None to connect to any SPM

# ---------------------------------------------------------------------------
# Preset list
#
# Each entry is (preset_number, effect_1, effect_2).
# effect_1 / effect_2 are any valid SPM effect name:
#   NR, FX1, DRV, AMP, IR, EQ, FX2, DLY, RVB
# ---------------------------------------------------------------------------

PRESETS = [
    # (preset, fx1,  fx2)
    (3,       "DRV", "DLY"),
    (7,       "FX1", "RVB"),
    (12,      "DRV", "RVB"),
    (25,      "EQ",  "FX2"),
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
    spm = SPM(address=SPM_ADDRESS, debug=True)
    _status((0, 80, 80), "[pedalboard-spm] BLE init OK")  # cyan
except Exception as e:
    _status((80, 0, 0), "[pedalboard-spm] BLE init FAILED: " + str(e))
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
    print("[pedalboard-spm] Preset", preset_num,
          " FX1:", fx1_name, "= ON",
          " FX2:", fx2_name, "= ON")
    spm.select_preset(preset_num)
    spm.set_effect(fx1_name, on=True)
    spm.set_effect(fx2_name, on=True)


while True:
    # --- Connect / reconnect ---
    try:
        _status((80, 80, 0), "[pedalboard-spm] connecting...")  # yellow
        spm.connect()
        _status((0, 80, 0))  # green = connected
        apply_preset()

        # --- Main loop ---
        while spm.connected:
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
                spm.set_effect(fx1_name, on=False)
                print("[pedalboard-spm]", fx1_name, "-> OFF")
            elif not cur_fx1 and fx1_muted:
                fx1_muted = False
                _, fx1_name, _ = PRESETS[index]
                spm.set_effect(fx1_name, on=True)
                print("[pedalboard-spm]", fx1_name, "-> ON")

            cur_fx2 = pressed(sw_fx2)
            if cur_fx2 and not fx2_muted:
                fx2_muted = True
                _, _, fx2_name = PRESETS[index]
                spm.set_effect(fx2_name, on=False)
                print("[pedalboard-spm]", fx2_name, "-> OFF")
            elif not cur_fx2 and fx2_muted:
                fx2_muted = False
                _, _, fx2_name = PRESETS[index]
                spm.set_effect(fx2_name, on=True)
                print("[pedalboard-spm]", fx2_name, "-> ON")

            time.sleep(0.02)  # poll interval

    except Exception as e:
        _status((80, 0, 0), "[pedalboard-spm] Error: " + str(e))

    spm.disconnect()
    _status((80, 40, 0), "[pedalboard-spm] Reconnecting in 8s...")
    time.sleep(8)
