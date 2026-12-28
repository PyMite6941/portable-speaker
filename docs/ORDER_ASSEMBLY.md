# Asking PCBWay to solder the boards (assembly quote)

PCBWay replied on 28 Dec 2026: they quote assembly only after you **register on pcbway.com** and **upload the files
online as an assembly (PCBA) inquiry**. A sales rep then checks the design and the quote comes by email, usually
1-2 days later. PCBWay is closed 1-3 Jan 2027.

You register and upload yourself. Nothing is ordered or paid until you accept a quote.

## The files, per board
Upload each board as its own item.

| Board | Gerbers | Parts list (BOM) | Pick-and-place (CPL) |
|---|---|---|---|
| Keypad | `hardware/pcb/keypad_gerbers.zip` | `hardware/pcb/assembly/keypad_bom.csv` | `hardware/pcb/assembly/keypad_cpl.csv` |
| Main | `hardware/pcb/main_gerbers.zip` | `hardware/pcb/assembly/main_bom.csv` | none needed (no surface-mount parts) |

What each file is:
- **Gerbers**: the drawings of each copper, mask and silkscreen layer, plus the drill holes. The keypad zip now also
  has the **solder paste** layer (`F_Paste`), which the factory uses to make the stencil for the tiny parts.
- **BOM** (bill of materials): one line per kind of part: which spots it goes in (R5, R7, R8), how many, what it is,
  its size, and whether it is SMD (sits on top) or THT (legs go through holes).
- **CPL** (component placement list, also called centroid or XY file): where the centre of every surface-mount part
  sits, measured in mm from the board's bottom-left corner, and which way it is turned. The pick-and-place machine
  reads it. Through-hole parts are soldered by hand or by wave, so they are not in it.

## What the boards carry
- **Keypad**: 10 tiny surface-mount parts (4 WS2812B LEDs, 4 resistors, a capacitor, a diode) and 4 through-hole
  parts (EC11 knob, Back button, light sensor, 12-pin plug soldered from the bottom). The 3 MX key switches are
  marked **do not place**: you fit them through the lid so they line up with the key holes (`ASSEMBLY.md`, step 2).
- **Main**: all through-hole: the two 19-pin ESP32 sockets, pin headers, screw terminal, 5 resistors, the 1000 uF
  capacitor and the MAX98357A amp board. The ESP32 and the clock board are listed as plug-in modules at the end.

## Turnkey or kitted
- **Turnkey**: PCBWay buys every part. Easiest. The BOM leaves most makers as "Any" so they can pick a common one.
- **Kitted** (consigned): you post them the parts. Only worth it if you already have them.

## Text for the notes box
Copy this into the inquiry's notes (edit it if you like):

```
Open source desk speaker, two boards. Please quote turnkey assembly for both: 5 of each board,
assemble 2 of each. Keypad SW1-SW3 (MX switches) do not place. Main board: please also plug the
ESP32 DevKitC and DS3231 board into their sockets if you can source them.
I would also like a price for the full box build later: 3D printed case (STL files), speaker,
screen and power parts, for a battery version and a 12 V plug-in version. Full parts list:
docs/PARTS.md, build steps: docs/ASSEMBLY.md in https://github.com/PyMite6941/portable-speaker
```

## If you change a board
The BOM and CPL are made from the board files by a script, so they never drift:

```
python3 hardware/pcb/make_assembly_files.py
```

CI runs it with `--check` on every push and fails if a board has a part the script doesn't know or the CSVs are
out of date.
