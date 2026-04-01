# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
High-level driver for the Valeton GP-5 guitar pedal over BLE MIDI.

Example::

    from PedalPlayground import GP5

    gp5 = GP5()                             # or GP5(address="d2:ec:80:98:b5:ab")
    gp5.connect()
    gp5.select_preset(3)
    gp5.set_effect("DST", on=True)
    gp5.set_effect("RVB", on=False)
    gp5.disconnect()
"""

import time
import _bleio

from adafruit_ble import BLERadio
from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
from adafruit_ble.services import Service
from adafruit_ble.uuid import VendorUUID

from .gp5_protocol import (
    make_select_preset_sysex,
    make_effect_sysex,
    CMD_REQUEST_PRESET,
    EFFECTS,
    MAX_PRESETS,
)

# ---------------------------------------------------------------------------
# BLE MIDI UUIDs (standard, not GP-5 specific)
# ---------------------------------------------------------------------------

MIDI_SERVICE_UUID = VendorUUID(
    b"\x00\xc7\xc4\x4e\xe3\x6c\x51\xa7"
    b"\x33\x4b\xe8\xed\x5a\x0e\xb8\x03"
)
MIDI_CHAR_UUID = VendorUUID(
    b"\xf3\x6b\x10\x9d\x66\xf2\xa9\xa1"
    b"\x12\x41\x68\x38\xdb\xe5\x72\x77"
)


class _BLEMIDIService(Service):
    """Minimal BLE MIDI service stub for scanning."""
    uuid = MIDI_SERVICE_UUID


# ---------------------------------------------------------------------------
# GP5 driver
# ---------------------------------------------------------------------------

class GP5:
    """Driver for the Valeton GP-5 pedal over BLE MIDI.

    Parameters
    ----------
    address : str or None
        BLE address of the GP-5 (e.g. ``"d2:ec:80:98:b5:ab"``).
        If *None*, connects to the first BLE MIDI device found.
    scan_timeout : float
        Seconds to scan before giving up (default 10).
    connect_timeout : float
        Seconds to wait for BLE connection (default 10).
    write_delay : float
        Seconds to wait after each BLE MIDI write (default 0.15).
    debug : bool
        Print diagnostic messages when *True*.
    """

    def __init__(
        self,
        address=None,
        scan_timeout=10.0,
        connect_timeout=10.0,
        write_delay=0.15,
        debug=False,
    ):
        self._address = address.lower() if address else None
        self._scan_timeout = scan_timeout
        self._connect_timeout = connect_timeout
        self._write_delay = write_delay
        self._debug = debug

        self._ble = BLERadio()
        # Clear stale BLE bonding keys from NVS.  NVS survives firmware
        # reflashes, so keys from a previous session may cause NimBLE to
        # attempt LTK re-encryption instead of fresh pairing.  If the
        # peer has since forgotten the bond the connection becomes
        # unusable.
        _bleio.adapter.erase_bonding()
        self._ble.name = "PedalPlayground"
        self._conn = None       # raw _bleio.Connection
        self._midi_char = None  # raw _bleio.Characteristic

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def connected(self) -> bool:
        """True when connected to the GP-5."""
        return self._conn is not None and self._conn.connected

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def connect(self):
        """Scan for the GP-5 and establish a BLE MIDI connection.

        Raises ``RuntimeError`` if the pedal is not found or the
        connection fails.
        """
        self._log("Scanning for GP-5...")
        adv = self._scan()
        if adv is None:
            raise RuntimeError("GP-5 not found during scan")

        self._log("Connecting...")
        raw = _bleio.adapter.connect(adv.address, timeout=self._connect_timeout)
        if not raw.connected:
            raise RuntimeError("Connection dropped immediately")
        self._conn = raw

        # Wait briefly for the C-level auto-pair to proceed
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if raw.paired or not raw.connected:
                break
            time.sleep(0.05)

        self._log("Discovering MIDI service...")
        self._midi_char = self._discover()

        # Enable CCCD notifications (required by GP-5)
        self._midi_char.set_cccd(notify=True)
        time.sleep(0.1)

        # Init handshake
        self._write(CMD_REQUEST_PRESET)
        time.sleep(0.1)

        self._log("Connected" + (" + paired" if raw.paired else ""))

    def disconnect(self):
        """Disconnect from the GP-5."""
        if self._conn is not None and self._conn.connected:
            self._conn.disconnect()
        self._conn = None
        self._midi_char = None

    # ------------------------------------------------------------------
    # Preset selection
    # ------------------------------------------------------------------

    def select_preset(self, preset_num: int):
        """Switch the GP-5 to preset *preset_num* (0-99).

        Parameters
        ----------
        preset_num : int
            Preset number between 0 and 99.

        Raises ``RuntimeError`` if not connected.
        """
        self._check_connected()
        if preset_num < 0 or preset_num >= MAX_PRESETS:
            raise ValueError("preset_num must be 0-99, got " + str(preset_num))
        pkt = make_select_preset_sysex(preset_num)
        self._write(pkt)
        self._log("Preset -> " + str(preset_num))

    # ------------------------------------------------------------------
    # Effect toggle
    # ------------------------------------------------------------------

    def set_effect(self, effect: str, on: bool):
        """Turn an effect block on or off.

        Parameters
        ----------
        effect : str
            One of: ``NR``, ``PRE``, ``DST``, ``AMP``, ``CAB``,
            ``EQ``, ``MOD``, ``DLY``, ``RVB``.
        on : bool
            ``True`` to enable, ``False`` to bypass.

        Raises ``RuntimeError`` if not connected.
        """
        self._check_connected()
        pkt = make_effect_sysex(effect, on)
        self._write(pkt)
        self._log(effect.upper() + " -> " + ("ON" if on else "OFF"))

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _scan(self):
        """Scan for a BLE MIDI device, optionally filtered by address."""
        for adv in self._ble.start_scan(
            ProvideServicesAdvertisement, timeout=self._scan_timeout
        ):
            if _BLEMIDIService not in adv.services:
                continue
            addr = self._addr_str(adv.address)
            self._log("  Found: " + (adv.complete_name or "?") +
                      "  addr=" + addr + "  RSSI=" + str(adv.rssi))
            if self._address and addr != self._address:
                continue
            self._ble.stop_scan()
            return adv
        self._ble.stop_scan()
        return None

    def _discover(self):
        """Discover the BLE MIDI characteristic."""
        services = self._conn.discover_remote_services(
            (MIDI_SERVICE_UUID.bleio_uuid,)
        )
        if not services:
            raise RuntimeError("MIDI service not found on device")
        target = MIDI_CHAR_UUID.bleio_uuid
        for char in services[0].characteristics:
            if char.uuid == target:
                return char
        raise RuntimeError("MIDI characteristic not found")

    def _write(self, data: bytes):
        """Write a BLE MIDI packet."""
        self._midi_char.value = data
        time.sleep(self._write_delay)

    def _check_connected(self):
        if not self.connected:
            raise RuntimeError("Not connected to GP-5")

    def _log(self, msg):
        if self._debug:
            print("[GP5] " + str(msg))

    @staticmethod
    def _addr_str(address):
        b = address.address_bytes
        return "{:02x}:{:02x}:{:02x}:{:02x}:{:02x}:{:02x}".format(
            b[5], b[4], b[3], b[2], b[1], b[0]
        )
