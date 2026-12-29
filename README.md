# portable-speaker

A DIY Bluetooth speaker with a 2.8" colour screen, three mechanical keys with lights, a metal knob and an orange
Back key, in a white, grey and orange case you print yourself. Two versions: **battery** (18650, USB-C charging) or
**plug-in** (round 9-12 V DC jack). Built from Thai shop parts for about ฿1,500-1,920 (plug-in) or ฿1,600-2,020
(battery), depending on the screen. Prices read 24 Dec 2026, some are estimates: see `docs/PARTS.md` and
`docs/POWER_OPTIONS.md`.

**Manual:** [docs/DeskSpeaker_Manual.pdf](docs/DeskSpeaker_Manual.pdf) (build, use, safety; rebuild with
`python3 docs/manual/build_manual.py`). The `docs/` folder is also a GitHub Pages website.
It is an original design inspired by retro desk speakers; most features come from software.

![Case preview](case/preview.png)

## Features (firmware v0.3)
Bluetooth music with phone controls and song info, bass and treble, alarms, reminders, events with countdowns,
messages typed on your phone, 7 backgrounds drawn by maths, glowing keys, internet time and a Wi-Fi extender mode.
Details and controls: `docs/FEATURES.md`.

## What's in here
| Folder / file | What |
|---|---|
| `docs/DeskSpeaker_Manual.pdf` | The printable manual (source: `docs/manual/MANUAL.md`) |
| `docs/POWER_OPTIONS.md` | Battery or plug-in: ratings, scores, plug-in parts and wiring |
| `docs/POWER.md` | How power reaches the speaker, power use, battery life, auto-off |
| `docs/COMPONENTS.md` | Every component and where it comes from: buy, PCBWay or your 3D printer |
| `docs/PARTS.md` | Parts list with Thai shop links and prices |
| `docs/WIRING.md` | Pin table, power chain, keypad cable |
| `docs/PCB.md` | The two circuit boards: what is on them, soldering order, how the router program works |
| `docs/ORDER_PCBWAY.md` | How to order the boards (and, if you want, the printed case) from PCBWay, with the quote |
| `docs/FIT_TEST.md` | Fit test: every part, board and screw inside the case, with pictures and 3D files (`case/3d/`) |
| `docs/ORDER_ASSEMBLY.md` | Parts list (BOM) and pick-and-place files for a PCBWay assembly quote |
| `hardware/pcb/` | Board files (KiCad), Gerber zips for the factory, and the Python that designs and routes them |
| `docs/SCREEN_OPTIONS.md` | Which screen is nicest and why |
| `docs/SOUND.md` | Speaker box, passive radiator, how the bass/treble maths works |
| `docs/STYLE.md` | House colours for screen, case and web page |
| `docs/ASSEMBLY.md` | Cheap printing, print settings, screws and inserts, assembly order, battery safety |
| `docs/FEATURES.md` | Every page, key and the phone web page |
| `docs/CASE.md` | Case idea and what to measure before printing |
| `docs/BUILD_PLAN.md` | Build stages and features to write yourself |
| `hardware/kicad/` | KiCad 7+ schematics: `speaker.kicad_sch` (battery) and `speaker_dc.kicad_sch` (plug-in). Rebuild both: `python3 hardware/kicad/make_schematic.py` |
| `hardware/schematic.png`, `schematic_dc.png` | Pictures of the two schematics |
| `case/` | Parametric case (`case.py`), fit check, colour preview, STL files in `case/stl/` |
| `firmware/desk_speaker/` | Firmware, one file per job (Arduino IDE or PlatformIO) |
| `firmware/tests/` | Computer tests for the alarm logic and the bass/treble maths |

## Status
- Parts: not ordered yet.
- Case: version 0.3, not test-printed. Print the test pieces in `docs/ASSEMBLY.md` first.
- Firmware: compiles on GitHub for both screens, logic tests pass. Not run on hardware yet.
  GitHub Actions also runs KiCad's electrical rules check and checks that the case parts fit together.

## Hardware in one line
ESP32-WROOM-32 (classic Bluetooth audio) → I2S → equalizer in code → MAX98357A → 52 mm driver + 2 side passive radiators
in a sealed 330 ml box. 2.8" SPI screen, keypad board (3 MX switches, Back, EC11 knob, 4 WS2812B lights, light sensor),
18650 cell with a USB-C charger + 5 V booster.

![Schematic](hardware/schematic.png)
