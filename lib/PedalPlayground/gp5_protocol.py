# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
GP-5 protocol constants and message builders.

Port of ``GP5Protocol.cpp`` / ``GP5Protocol.h`` from the Chocotone firmware.
All SysEx preset-select messages come from the official GP-5 SysEx PDF.
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_PRESETS = 100

# BLE MIDI packet header bytes (timestamp)
_BLE_HDR = bytes([0x80, 0x80])

# Effect slot indices (used in SysEx payloads)
EFFECTS = {
    "NR":  0,
    "PRE": 1,
    "DST": 2,
    "AMP": 3,
    "CAB": 4,
    "EQ":  5,
    "MOD": 6,
    "DLY": 7,
    "RVB": 8,
}

# ---------------------------------------------------------------------------
# CRC-8 (polynomial 0x07, init 0x00)
# ---------------------------------------------------------------------------

def _crc8(sysex: bytes) -> int:
    """Calculate CRC-8 for a GP-5 SysEx message."""
    if len(sysex) < 5 or sysex[0] != 0xF0:
        return 0
    ptr = sysex[3:]
    data_len = 0
    while data_len < len(ptr) and ptr[data_len] != 0xF7:
        data_len += 1
    raw = bytearray()
    for i in range(data_len // 2):
        raw.append(((ptr[i * 2] & 0x0F) << 4) | (ptr[i * 2 + 1] & 0x0F))
    crc = 0
    for byte in raw:
        crc ^= byte
        for _ in range(8):
            crc = (((crc << 1) & 0xFF) ^ 0x07) if (crc & 0x80) else ((crc << 1) & 0xFF)
    return crc


def _enc(v):
    """Nibble-encode a byte → (high, low)."""
    return ((v >> 4) & 0x0F, v & 0x0F)


# ---------------------------------------------------------------------------
# FX state SysEx — from official GP-5 SysEx PDF
# ---------------------------------------------------------------------------

_FX_SYSEX = {
    ("NR",  True):  bytes.fromhex("F0010C00010000000A0101040900000000000000000001000000000000F7"),
    ("NR",  False): bytes.fromhex("F0000A00010000000A0101040900000000000000000000000000000000F7"),
    ("PRE", True):  bytes.fromhex("F0000F00010000000A0101040900010000000000000001000000000000F7"),
    ("PRE", False): bytes.fromhex("F0010900010000000A0101040900010000000000000000000000000000F7"),
    ("DST", True):  bytes.fromhex("F0030A00010000000A0101040900020000000000000001000000000000F7"),
    ("DST", False): bytes.fromhex("F0020C00010000000A0101040900020000000000000000000000000000F7"),
    ("AMP", True):  bytes.fromhex("F0020900010000000A0101040900030000000000000001000000000000F7"),
    ("AMP", False): bytes.fromhex("F0030F00010000000A0101040900030000000000000000000000000000F7"),
    ("CAB", True):  bytes.fromhex("F0050000010000000A0101040900040000000000000001000000000000F7"),
    ("CAB", False): bytes.fromhex("F0040600010000000A0101040900040000000000000000000000000000F7"),
    ("EQ",  True):  bytes.fromhex("F0040300010000000A0101040900050000000000000001000000000000F7"),
    ("EQ",  False): bytes.fromhex("F0050500010000000A0101040900050000000000000000000000000000F7"),
    ("MOD", True):  bytes.fromhex("F0070600010000000A0101040900060000000000000001000000000000F7"),
    ("MOD", False): bytes.fromhex("F0060000010000000A0101040900060000000000000000000000000000F7"),
    ("DLY", True):  bytes.fromhex("F0060500010000000A0101040900070000000000000001000000000000F7"),
    ("DLY", False): bytes.fromhex("F0070300010000000A0101040900070000000000000000000000000000F7"),
    ("RVB", True):  bytes.fromhex("F0080400010000000A0101040900080000000000000001000000000000F7"),
    ("RVB", False): bytes.fromhex("F0090200010000000A0101040900080000000000000000000000000000F7"),
}

# ---------------------------------------------------------------------------
# Preset SysEx — from official GP-5 SysEx PDF (all 100)
# ---------------------------------------------------------------------------

_PRESET_SYSEX = {
    0:  bytes.fromhex("F0060C000100000006010104030000000000000000F7"),
    1:  bytes.fromhex("F0070A000100000006010104030001000000000000F7"),
    2:  bytes.fromhex("F00400000100000006010104030002000000000000F7"),
    3:  bytes.fromhex("F00506000100000006010104030003000000000000F7"),
    4:  bytes.fromhex("F00304000100000006010104030004000000000000F7"),
    5:  bytes.fromhex("F00202000100000006010104030005000000000000F7"),
    6:  bytes.fromhex("F00108000100000006010104030006000000000000F7"),
    7:  bytes.fromhex("F0000E000100000006010104030007000000000000F7"),
    8:  bytes.fromhex("F00D0C000100000006010104030008000000000000F7"),
    9:  bytes.fromhex("F00C0A000100000006010104030009000000000000F7"),
    10: bytes.fromhex("F00F0000010000000601010403000A000000000000F7"),
    11: bytes.fromhex("F00E0600010000000601010403000B000000000000F7"),
    12: bytes.fromhex("F0080400010000000601010403000C000000000000F7"),
    13: bytes.fromhex("F0090200010000000601010403000D000000000000F7"),
    14: bytes.fromhex("F00A0800010000000601010403000E000000000000F7"),
    15: bytes.fromhex("F00B0E00010000000601010403000F000000000000F7"),
    16: bytes.fromhex("F0000B000100000006010104030100000000000000F7"),
    17: bytes.fromhex("F0010D000100000006010104030101000000000000F7"),
    18: bytes.fromhex("F00207000100000006010104030102000000000000F7"),
    19: bytes.fromhex("F00301000100000006010104030103000000000000F7"),
    20: bytes.fromhex("F00503000100000006010104030104000000000000F7"),
    21: bytes.fromhex("F00405000100000006010104030105000000000000F7"),
    22: bytes.fromhex("F0070F000100000006010104030106000000000000F7"),
    23: bytes.fromhex("F00609000100000006010104030107000000000000F7"),
    24: bytes.fromhex("F00B0B000100000006010104030108000000000000F7"),
    25: bytes.fromhex("F00A0D000100000006010104030109000000000000F7"),
    26: bytes.fromhex("F0090700010000000601010403010A000000000000F7"),
    27: bytes.fromhex("F0080100010000000601010403010B000000000000F7"),
    28: bytes.fromhex("F00E0300010000000601010403010C000000000000F7"),
    29: bytes.fromhex("F00F0500010000000601010403010D000000000000F7"),
    30: bytes.fromhex("F00C0F00010000000601010403010E000000000000F7"),
    31: bytes.fromhex("F00D0900010000000601010403010F000000000000F7"),
    32: bytes.fromhex("F00A02000100000006010104030200000000000000F7"),
    33: bytes.fromhex("F00B04000100000006010104030201000000000000F7"),
    34: bytes.fromhex("F0080E000100000006010104030202000000000000F7"),
    35: bytes.fromhex("F00908000100000006010104030203000000000000F7"),
    36: bytes.fromhex("F00F0A000100000006010104030204000000000000F7"),
    37: bytes.fromhex("F00E0C000100000006010104030205000000000000F7"),
    38: bytes.fromhex("F00D06000100000006010104030206000000000000F7"),
    39: bytes.fromhex("F00C00000100000006010104030207000000000000F7"),
    40: bytes.fromhex("F00102000100000006010104030208000000000000F7"),
    41: bytes.fromhex("F00004000100000006010104030209000000000000F7"),
    42: bytes.fromhex("F0030E00010000000601010403020A000000000000F7"),
    43: bytes.fromhex("F0020800010000000601010403020B000000000000F7"),
    44: bytes.fromhex("F0040A00010000000601010403020C000000000000F7"),
    45: bytes.fromhex("F0050C00010000000601010403020D000000000000F7"),
    46: bytes.fromhex("F0060600010000000601010403020E000000000000F7"),
    47: bytes.fromhex("F0070000010000000601010403020F000000000000F7"),
    48: bytes.fromhex("F00C05000100000006010104030300000000000000F7"),
    49: bytes.fromhex("F00D03000100000006010104030301000000000000F7"),
    50: bytes.fromhex("F00E09000100000006010104030302000000000000F7"),
    51: bytes.fromhex("F00F0F000100000006010104030303000000000000F7"),
    52: bytes.fromhex("F0090D000100000006010104030304000000000000F7"),
    53: bytes.fromhex("F0080B000100000006010104030305000000000000F7"),
    54: bytes.fromhex("F00B01000100000006010104030306000000000000F7"),
    55: bytes.fromhex("F00A07000100000006010104030307000000000000F7"),
    56: bytes.fromhex("F00705000100000006010104030308000000000000F7"),
    57: bytes.fromhex("F00603000100000006010104030309000000000000F7"),
    58: bytes.fromhex("F0050900010000000601010403030A000000000000F7"),
    59: bytes.fromhex("F0040F00010000000601010403030B000000000000F7"),
    60: bytes.fromhex("F0020D00010000000601010403030C000000000000F7"),
    61: bytes.fromhex("F0030B00010000000601010403030D000000000000F7"),
    62: bytes.fromhex("F0000100010000000601010403030E000000000000F7"),
    63: bytes.fromhex("F0010700010000000601010403030F000000000000F7"),
    64: bytes.fromhex("F00F07000100000006010104030400000000000000F7"),
    65: bytes.fromhex("F00E01000100000006010104030401000000000000F7"),
    66: bytes.fromhex("F00D0B000100000006010104030402000000000000F7"),
    67: bytes.fromhex("F00C0D000100000006010104030403000000000000F7"),
    68: bytes.fromhex("F00A0F000100000006010104030404000000000000F7"),
    69: bytes.fromhex("F00B09000100000006010104030405000000000000F7"),
    70: bytes.fromhex("F00803000100000006010104030406000000000000F7"),
    71: bytes.fromhex("F00905000100000006010104030407000000000000F7"),
    72: bytes.fromhex("F00407000100000006010104030408000000000000F7"),
    73: bytes.fromhex("F00501000100000006010104030409000000000000F7"),
    74: bytes.fromhex("F0060B00010000000601010403040A000000000000F7"),
    75: bytes.fromhex("F0070D00010000000601010403040B000000000000F7"),
    76: bytes.fromhex("F0010F00010000000601010403040C000000000000F7"),
    77: bytes.fromhex("F0000900010000000601010403040D000000000000F7"),
    78: bytes.fromhex("F0030300010000000601010403040E000000000000F7"),
    79: bytes.fromhex("F0020500010000000601010403040F000000000000F7"),
    80: bytes.fromhex("F00900000100000006010104030500000000000000F7"),
    81: bytes.fromhex("F00806000100000006010104030501000000000000F7"),
    82: bytes.fromhex("F00B0C000100000006010104030502000000000000F7"),
    83: bytes.fromhex("F00A0A000100000006010104030503000000000000F7"),
    84: bytes.fromhex("F00C08000100000006010104030504000000000000F7"),
    85: bytes.fromhex("F00D0E000100000006010104030505000000000000F7"),
    86: bytes.fromhex("F00E04000100000006010104030506000000000000F7"),
    87: bytes.fromhex("F00F02000100000006010104030507000000000000F7"),
    88: bytes.fromhex("F00200000100000006010104030508000000000000F7"),
    89: bytes.fromhex("F00306000100000006010104030509000000000000F7"),
    90: bytes.fromhex("F0000C00010000000601010403050A000000000000F7"),
    91: bytes.fromhex("F0010A00010000000601010403050B000000000000F7"),
    92: bytes.fromhex("F0070800010000000601010403050C000000000000F7"),
    93: bytes.fromhex("F0060E00010000000601010403050D000000000000F7"),
    94: bytes.fromhex("F0050400010000000601010403050E000000000000F7"),
    95: bytes.fromhex("F0040200010000000601010403050F000000000000F7"),
    96: bytes.fromhex("F00309000100000006010104030600000000000000F7"),
    97: bytes.fromhex("F0020F000100000006010104030601000000000000F7"),
    98: bytes.fromhex("F00105000100000006010104030602000000000000F7"),
    99: bytes.fromhex("F00003000100000006010104030603000000000000F7"),
}

# Request current preset state (init handshake)
CMD_REQUEST_PRESET = _BLE_HDR + bytes.fromhex(
    "F0000900010000000201020401F7"
)


# ---------------------------------------------------------------------------
# Public message builders
# ---------------------------------------------------------------------------

def make_select_preset_sysex(preset_num: int) -> bytes:
    """Return a BLE MIDI SysEx packet that selects *preset_num* (0-99).

    Uses the official GP-5 SysEx messages from the Valeton documentation.
    For presets not in the lookup table a CRC-computed fallback is used.
    """
    preset_num = max(0, min(MAX_PRESETS - 1, preset_num))
    raw = _PRESET_SYSEX.get(preset_num)
    if raw is not None:
        return _BLE_HDR + raw
    # Fallback: build from pattern
    high, low = _enc(preset_num)
    body = bytearray([
        0xF0, 0x00, 0x00,
        0x00, 0x01, 0x00, 0x00, 0x00,
        0x06, 0x01, 0x01, 0x04, 0x03,
        high, low,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0xF7,
    ])
    crc = _crc8(bytes(body))
    body[1], body[2] = _enc(crc)
    return _BLE_HDR + bytes(body)


def make_effect_sysex(effect: str, on: bool) -> bytes:
    """Return a BLE MIDI SysEx packet to turn *effect* on or off.

    *effect* must be one of: NR, PRE, DST, AMP, CAB, EQ, MOD, DLY, RVB.
    """
    key = (effect.upper(), bool(on))
    raw = _FX_SYSEX.get(key)
    if raw is None:
        raise ValueError("Unknown effect: " + repr(effect)
                         + "  (valid: " + ", ".join(sorted(EFFECTS)) + ")")
    return _BLE_HDR + raw
