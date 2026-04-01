# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
SPM (Sonicake Pocket Master) protocol constants and message builders.

The SPM uses standard BLE MIDI CC messages for preset selection and
effect toggling, unlike the GP-5 which uses vendor SysEx.

CC mappings derived from the Chocotone v1.5.0_beta firmware
(DeviceProfiles.cpp).
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_PRESETS = 100

# BLE MIDI packet header bytes (timestamp)
_BLE_HDR = bytes([0x80, 0x80])

# Preset selection: CC 1 on channel 1, value 1-100 (1-indexed)
PRESET_CC = 1

# Effect toggle CCs on channel 1 (value 127 = ON, 0 = OFF)
EFFECTS = {
    "NR":  43,
    "FX1": 44,
    "DRV": 45,
    "AMP": 46,
    "IR":  47,
    "EQ":  48,
    "FX2": 49,
    "DLY": 50,
    "RVB": 51,
}

# Name hints used to identify the device during BLE scanning
NAME_HINTS = ("smart box", "pocket master", "sonicake", "spm")

# ---------------------------------------------------------------------------
# Public message builders
# ---------------------------------------------------------------------------


def make_select_preset(preset_num):
    """Return a BLE MIDI CC packet that selects *preset_num* (0-99).

    The SPM uses CC 1 with values 1-100 (1-indexed internally).
    """
    preset_num = max(0, min(MAX_PRESETS - 1, preset_num))
    return _BLE_HDR + bytes([0xB0, PRESET_CC, preset_num + 1])


def make_effect_cc(effect, on):
    """Return a BLE MIDI CC packet to turn *effect* on or off.

    *effect* must be one of: NR, FX1, DRV, AMP, IR, EQ, FX2, DLY, RVB.
    """
    cc = EFFECTS.get(effect.upper())
    if cc is None:
        raise ValueError(
            "Unknown SPM effect: " + repr(effect)
            + "  (valid: " + ", ".join(sorted(EFFECTS)) + ")"
        )
    return _BLE_HDR + bytes([0xB0, cc, 127 if on else 0])
