# portable-speaker

A DIY Bluetooth speaker with a 2.8" colour screen, three keys, a metal knob and a Back key,
built for under ฿1,200 from Thai shops (about ฿1,060 with a self-printed case, prices read 24 Dec 2026).
It is an original design inspired by retro desk speakers; the extra features come from software you write.

![Case preview](case/preview.png)

## What's in here
| Folder | What |
|---|---|
| `docs/PARTS.md` | Parts list with Thai shop links and prices |
| `docs/WIRING.md` | Pin table and power chain |
| `hardware/kicad/` | KiCad 7+ schematic (`speaker.kicad_sch`, PDF, custom symbols). Rebuild with `python3 hardware/kicad/make_schematic.py` |
| `hardware/schematic.png` | Picture of the schematic |
| `case/` | Parametric 3D case (`case.py`), fit check (`check_fit.py`) and ready STL files in `case/stl/` |
| `docs/CASE.md` | Case idea and what to measure before printing |
| `firmware/desk_speaker/` | Starter firmware (Arduino IDE or PlatformIO) |
| `docs/BUILD_PLAN.md` | Build steps and the 14 software features to write yourself |

## Status
- Parts: not ordered yet.
- Case: version 0.1, not test-printed. Measure real parts first (see `docs/CASE.md`).
- Firmware: starter only. Bluetooth audio, 3 keys and a now-playing screen. Not run on hardware yet.
  GitHub Actions compiles it on every push, runs KiCad's electrical rules check on the schematic,
  and checks that the case parts fit together.

## Hardware in one line
ESP32-WROOM-32 (classic Bluetooth audio) → I2S → MAX98357A amp → 40 mm speaker + passive radiator,
ILI9341 2.8" SPI screen, KY-040 knob, 4 tact keys, 18650 cell with a USB-C charger + 5 V booster.

![Schematic](hardware/schematic.png)
