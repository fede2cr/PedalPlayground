# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
PedalPlayground – CircuitPython library for guitar pedals over BLE MIDI.

Supports:
  - **GP5** – Valeton GP-5 (SysEx protocol)
  - **SPM** – Sonicake Pocket Master / Smart Box BLE (CC protocol)

Typical usage::

    from PedalPlayground import GP5

    gp5 = GP5()
    gp5.connect()
    gp5.select_preset(3)
    gp5.set_effect("DST", on=True)
    gp5.disconnect()

    # --- or ---

    from PedalPlayground import SPM

    spm = SPM()
    spm.connect()
    spm.select_preset(3)
    spm.set_effect("DRV", on=True)
    spm.disconnect()
"""

from .gp5 import GP5
from .spm import SPM
from .gp5_protocol import (
    EFFECTS as GP5_EFFECTS,
    MAX_PRESETS as GP5_MAX_PRESETS,
    make_select_preset_sysex,
    make_effect_sysex,
)
from .spm_protocol import (
    EFFECTS as SPM_EFFECTS,
    MAX_PRESETS as SPM_MAX_PRESETS,
    make_select_preset,
    make_effect_cc,
)

__version__ = "0.2.0"
