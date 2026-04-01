# SPDX-FileCopyrightText: 2024 Chocotone Project
# SPDX-License-Identifier: MIT

"""
High-level driver for the Sonicake Pocket Master (SPM) over BLE MIDI.

The SPM advertises as "Smart Box BLE" and requires explicit pairing
(Just Works) before exposing the MIDI characteristic.  It uses BLE MIDI
Indicate (not Notify) for the CCCD, though indications are only sent
when physical buttons are pressed on the pedal — command responses are
fire-and-forget.

Example::

    from PedalPlayground import SPM

    spm = SPM()                              # or SPM(address="cd:ad:81:61:64:e0")
    spm.connect()
    spm.select_preset(3)
    spm.set_effect("DRV", on=True)
    spm.set_effect("DLY", on=False)
    spm.disconnect()
"""

import time
import _bleio

from adafruit_ble import BLERadio
from adafruit_ble.advertising import Advertisement
from adafruit_ble.uuid import VendorUUID

from .spm_protocol import (
    make_select_preset,
    make_effect_cc,
    EFFECTS,
    MAX_PRESETS,
    NAME_HINTS,
)

# ---------------------------------------------------------------------------
# BLE MIDI UUIDs (standard, not device-specific)
# ---------------------------------------------------------------------------

MIDI_SERVICE_UUID = VendorUUID(
    b"\x00\xc7\xc4\x4e\xe3\x6c\x51\xa7"
    b"\x33\x4b\xe8\xed\x5a\x0e\xb8\x03"
)
MIDI_CHAR_UUID = VendorUUID(
    b"\xf3\x6b\x10\x9d\x66\xf2\xa9\xa1"
    b"\x12\x41\x68\x38\xdb\xe5\x72\x77"
)


# ---------------------------------------------------------------------------
# SPM driver
# ---------------------------------------------------------------------------

class SPM:
    """Driver for the Sonicake Pocket Master pedal over BLE MIDI.

    Parameters
    ----------
    address : str or None
        BLE address of the pedal (e.g. ``"cd:ad:81:61:64:e0"``).
        If *None*, connects to the first device whose name contains
        one of the known SPM name hints.
    scan_timeout : float
        Seconds to scan before giving up (default 15).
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
        scan_timeout=15.0,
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
        _bleio.adapter.erase_bonding()
        self._ble.name = "PedalPlayground"
        self._conn = None       # raw _bleio.Connection
        self._midi_char = None  # raw _bleio.Characteristic

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def connected(self):
        """True when connected to the SPM."""
        return self._conn is not None and self._conn.connected

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def connect(self):
        """Scan for the SPM and establish a BLE MIDI connection.

        The SPM requires explicit pairing before it exposes the MIDI
        characteristic, so this method handles pairing automatically.

        Raises ``RuntimeError`` if the pedal is not found or the
        connection / pairing fails.
        """
        self._log("Scanning for SPM...")
        adv = self._scan()
        if adv is None:
            raise RuntimeError("SPM not found during scan")

        self._log("Connecting...")
        raw = _bleio.adapter.connect(adv.address, timeout=self._connect_timeout)
        if not raw.connected:
            raise RuntimeError("Connection dropped immediately")
        self._conn = raw

        # Wait briefly for auto-pair
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if raw.paired or not raw.connected:
                break
            time.sleep(0.05)

        # The SPM requires explicit pairing before exposing characteristics
        if not raw.paired:
            self._log("Requesting explicit pair()...")
            raw.pair()
            time.sleep(0.5)
        if not raw.paired:
            raise RuntimeError("Pairing failed — pedal may need bond reset")

        self._log("Discovering MIDI service...")
        self._midi_char = self._discover()

        # Enable CCCD — SPM uses Indicate
        has_indicate = bool(self._midi_char.properties & 0x20)
        has_notify = bool(self._midi_char.properties & 0x10)
        if has_indicate:
            self._midi_char.set_cccd(indicate=True)
        elif has_notify:
            self._midi_char.set_cccd(notify=True)
        time.sleep(0.1)

        self._log("Connected + paired")

    def disconnect(self):
        """Disconnect from the SPM."""
        if self._conn is not None and self._conn.connected:
            self._conn.disconnect()
        self._conn = None
        self._midi_char = None

    # ------------------------------------------------------------------
    # Preset selection
    # ------------------------------------------------------------------

    def select_preset(self, preset_num):
        """Switch the SPM to preset *preset_num* (0-99).

        Parameters
        ----------
        preset_num : int
            Preset number between 0 and 99.

        Raises ``RuntimeError`` if not connected.
        """
        self._check_connected()
        if preset_num < 0 or preset_num >= MAX_PRESETS:
            raise ValueError("preset_num must be 0-99, got " + str(preset_num))
        pkt = make_select_preset(preset_num)
        self._write(pkt)
        self._log("Preset -> " + str(preset_num))

    # ------------------------------------------------------------------
    # Effect toggle
    # ------------------------------------------------------------------

    def set_effect(self, effect, on):
        """Turn an effect block on or off.

        Parameters
        ----------
        effect : str
            One of: ``NR``, ``FX1``, ``DRV``, ``AMP``, ``IR``,
            ``EQ``, ``FX2``, ``DLY``, ``RVB``.
        on : bool
            ``True`` to enable, ``False`` to bypass.

        Raises ``RuntimeError`` if not connected.
        """
        self._check_connected()
        pkt = make_effect_cc(effect, on)
        self._write(pkt)
        self._log(effect.upper() + " -> " + ("ON" if on else "OFF"))

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _scan(self):
        """Scan for a BLE device matching the SPM by address or name hints.

        The SPM advertises as "Smart Box BLE" and does not include the
        MIDI service UUID in its advertisement data, so we use an
        unfiltered scan with name matching.
        """
        for adv in self._ble.start_scan(
            Advertisement,
            timeout=self._scan_timeout,
            minimum_rssi=-95,
            active=True,
        ):
            addr = self._addr_str(adv.address)

            # Match by address if provided
            if self._address and addr == self._address:
                self._log("  Target: " + (adv.complete_name or "?")
                          + "  addr=" + addr)
                self._ble.stop_scan()
                return adv

            # Match by name hints
            if not self._address:
                name = (adv.complete_name or "").lower()
                if name and any(h in name for h in NAME_HINTS):
                    self._log("  Found: " + adv.complete_name
                              + "  addr=" + addr
                              + "  RSSI=" + str(adv.rssi))
                    self._ble.stop_scan()
                    return adv

        self._ble.stop_scan()
        return None

    def _discover(self):
        """Discover the BLE MIDI characteristic on the connected device."""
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

    def _write(self, data):
        """Write a BLE MIDI packet."""
        self._midi_char.value = data
        time.sleep(self._write_delay)

    def _check_connected(self):
        if not self.connected:
            raise RuntimeError("Not connected to SPM")

    def _log(self, msg):
        if self._debug:
            print("[SPM] " + str(msg))

    @staticmethod
    def _addr_str(address):
        b = address.address_bytes
        return "{:02x}:{:02x}:{:02x}:{:02x}:{:02x}:{:02x}".format(
            b[5], b[4], b[3], b[2], b[1], b[0]
        )
