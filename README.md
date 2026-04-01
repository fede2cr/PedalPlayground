# PedalPlayground

Use circuitpython and bluetooth to control mini-pedalboards like Valeton GP-5 and Sonicake Smart Box.

The project was lightly based on proprietary hardware as well as the Chocotone (arduino-based) project.

*Note*: Currently, it requires a patch for CircuitPython. For this reason, you might want to wait until this patch is reviewed and integrated into circuitpython-nightly, or wait a bit more for a Circuitpython release that includes the patch. See [PR#10915](https://github.com/adafruit/circuitpython/pull/10915).

## What does it do?

It connects to "mini pedalboards" pedals like the Valeton GP-5 and Sonicake Smart Box, which are tiny pedals that have the features of a complete pedalboard for guitar or other instruments, but it lacks the nice metal buttons that allow you to switch effects or change presets. With PedalPlayground, you can control this pedals over BLE.

For the supported pedals, you can select any of the presets and toggle individual effect blocks (NR, PRE, DST, AMP, CAB, EQ, MOD, DLY, RVB).

## Circuitpython Hardware

- CircuitPython BLE boards (test on QT Py ESP32-S3 (no PSRAM)

### Compatible pedals

- Valeton GP-5
- Sonicake Smart Box

Please send patches or confirmation that it works with other models from this vendors.

## Quick start

```python
from PedalPlayground import GP5

gp5 = GP5(address="d2:ec:80:98:b5:ab")
gp5.connect()

gp5.select_preset(3)
gp5.set_effect("DST", on=True)

gp5.disconnect()
```

## Examples

In ``examples/pedalboard_MODEL.py`` the code reads from 4 buttons which can be integrated into temporary switches or rotary switches, where two of the buttons are configured as an up<->down to cycle between certain patches from a pedalboard that you find useful. The other two buttons are configured, per patch, to toggle two effects. So let's say that you like patch 42, and this patch is heavy on distortion and echo, you can use the first two buttons to cycle to patch 42, and then use the other two buttons to turn on and off distortion and echo for this patch. The effects to be toggled are specific for each patch. 

For the library author (fede2cr), I have these 4 buttons integrated into a guitar that already had the switches installed into it, but I have also configured the buttons to metal buttons on a pedal on the floor.

Please share with this project how you use this library, and what is useful to you.

## Future work

- Changing effect parameters: Since these devices are not pure BLE-MIDI, there isn't good documentation on how to make these changes. If you know a SysEx that would be nice to support, please add an issue in GitHub and I'll supported.
- Tunner or looper access: Same argument as above.
- "usb" mode: BLE might not have the range for anything other than a small studio, small stage or small practice room. Having larger range protocols like WiFi and LoRa should be enough for Iron Maiden or Steve Vai to run over a large (multi-km!) stage.

