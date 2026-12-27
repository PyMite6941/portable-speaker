# The two circuit boards

The speaker now has two real circuit boards instead of perfboard. Both are 2-layer boards that any PCB maker
(PCBWay, JLCPCB...) can make. Everything is through-hole except 10 small parts on the keypad board, which are
the big hand-solder size (1206 resistors, an SOD-123 diode and 5050 LEDs).

| Board | Size | Sits | What is on it |
|---|---|---|---|
| **Keypad** (`hardware/pcb/keypad.kicad_pcb`) | 80.1 x 26.1 mm | Under the key deck, held by the switches and 2 screws | 3 MX keys, Back button, EC11 knob, 4 key lights, light sensor, 12-pin plug (fitted from below) |
| **Main** (`hardware/pcb/main.kicad_pcb`) | 92.1 x 43.7 mm | On 4 posts on the floor of the base | Sockets for the ESP32 DevKitC (USB-C at the back), MAX98357A amp, DS3231 clock, screen plug, I2C plug, keypad plug, power terminal, 1000 uF capacitor |

![Keypad board](img/keypad.png)

![Main board](img/main.png)

Red is copper on the top side, blue is the bottom side, and the big red and blue areas are ground (GND). Every hole
lines up with the case: the boards and `case/case.py` use the same numbers, and `case/check_fit.py` checks that the
boards, the ESP32, the amp, the clock, the cap, the battery holder and the cable plugs don't hit the case or each other.

## How the files are made (a little program does the board design)

`hardware/pcb/make_boards.py` builds both boards from scratch, so you can read exactly where every part goes and why.

1. **Parts** (`parts.py`): every footprint is written by hand as a list of pads (number, position, size, hole). For
   example an MX switch is a 4 mm middle hole, two 1.75 mm side pegs and two 1.5 mm pins.
2. **Placement** (`keypad()` and `main_board()` in `make_boards.py`): each part has a position in the case's own
   millimetres, and each pin has a net name (the same names as the schematic, like `KEY_PLAY` or `I2S_BCLK`).
3. **Routing** (`router.py`): my own auto-router draws the copper.
   - The board is cut into a grid of 0.254 mm squares, one grid per copper layer. 0.254 mm is a tenth of the pin
     spacing, so a track can squeeze between two header pins.
   - Every pad "owns" the squares near it. A track may only use squares that are free or owned by its own net.
   - A* search (the same idea a map app uses to find a road) finds the cheapest path. Switching layers costs extra
     (that becomes a via, a small plated hole).
   - When a net can't get through, the router looks at which other tracks are in the way, rips them up, routes the
     stuck net, then puts the others back ("rip up and retry"). Power nets get 0.5-0.6 mm tracks, signals 0.25 mm.
4. **Checks**: KiCad's design rules check (DRC) runs on both boards (0 errors), `check_nets.py` compares every pin
   with the schematic (119 pins, 0 differences), and CI runs both again with KiCad 8 on every push.
5. **Fab files**: Gerbers and drill files are written to `hardware/pcb/gerbers/` and zipped as
   `keypad_gerbers.zip` and `main_gerbers.zip`. Those zips are what you upload to the PCB maker.

Run it yourself (needs KiCad 7's Python module, `pcbnew`):

```
cd hardware/pcb
python3 make_boards.py
```

It takes a few minutes, because the router tries a few orders and keeps the best.

## Keypad board

- **Keys**: MX-style switches (3-pin or 5-pin both fit). Push them into the lid first, then lay the board on their
  pins and solder, so the keys line up with the holes.
- **Knob**: a bare EC11 encoder with push switch (the part a KY-040 board is built around), soldered straight onto
  the board. Its 12 x 12 mm body pokes 1.5 mm up through a square hole in the lid, and the knob cap covers it.
  R7 and R8 (10k) pull its two pins up to 3.3 V, because GPIO 34 and 35 have no pull-ups inside the ESP32.
- **Key lights**: 4 WS2812B LEDs sit just behind the keys (behind Vol-, Play, Vol+ and the Back button) and shine up
  through 3 mm holes in the lid. D1 drops their power to about 4.3 V so the ESP32's 3.3 V data is a clear "high".
- **Light sensor**: the GL5528 at the back-left corner looks up through a 5.4 mm hole. With R5 it makes a voltage
  divider on GPIO 39 for auto brightness.
- **J1 (12 pins)** is soldered in from the **bottom**, so the pins point down into the base. Pin names are printed
  on the bottom side.

Soldering order: the small surface parts first (R3, R5, R7, R8, C2, D1, then the 4 LEDs; the corner dot on each LED
goes by the dot on the board), then the light sensor, the Back button and the knob, then J1 from below, and the 3
keys last (through the lid).

## Main board

- **U1, ESP32 DevKitC 38-pin**: two 19-pin female sockets, 25.4 mm (1 inch) apart. Measure your board first:
  most 38-pin DevKitC boards are 25.4 mm between the pin rows, but some are narrower. USB-C points to the back
  ("USB this way" on the board) and lines up with the 13.5 x 8 mm hole in the back of the base.
- **U2, MAX98357A**: lay the amp flat, components up, its 7 pins soldered straight into the row marked LRC...VIN.
  The speaker wires go to the amp's own screw terminal.
- **U5, DS3231 clock**: made for the small "DS3231 for Raspberry Pi" board (5 pins: 3V3, SDA, SCL, NC, GND), plugged
  onto a 5-pin header. Any other DS3231 board (like the bigger ZS-042) can use the 4-pin J8 plug instead.
  R9 and R10 (4.7k) are its I2C pull-ups.
- **J7, screen**: 9 pins in the red ILI9341 board's order (VCC, GND, CS, RST, DC, SDI, SCK, LED, SDO).
  R4 (100 ohm) feeds the screen light from GPIO 2 for dimming.
- **J8, I2C / touch**: 3V3, GND, SDA, SCL, for a touch screen later or another clock board.
- **J1, keypad cable**: 12 pins, the same numbers as the keypad's J1. A legend on the board lists them.
- **J2, power in**: 5V, GND, BAT+. Battery version: booster output through the slide switch to 5V, and the cell's +
  to BAT+ (that is only for the battery % reading). Plug-in version: the step-down's output through the switch to
  5V, and leave BAT+ empty.
- **C1, 1000 uF 10 V**: 12.5 mm tall or shorter (it sits under the keypad).
- **R1, R2 (100k)**: battery voltage divider for GPIO 36.

## The 12-wire cable

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | 3V3 |
| 3 | 5V | 4 | VOL- (GPIO 32) |
| 5 | PLAY (GPIO 33) | 6 | VOL+ (GPIO 27) |
| 7 | BACK (GPIO 14) | 8 | CLK, knob A (GPIO 34) |
| 9 | DT, knob B (GPIO 35) | 10 | SW, knob press (GPIO 13) |
| 11 | LED data (GPIO 4) | 12 | LIGHT sensor (GPIO 39) |

Use 12 female-to-female jumper wires, 10 cm. Connect pin n to pin n. On the main board odd pins are the left row;
on the keypad board (seen from below) odd pins are the row nearest the keys.

## What I could not check without the real parts

- The ESP32 board's row spacing and where its USB-C sits (measure yours).
- The EC11 encoder's mounting tab positions (the board has slots, which allow for some difference).
- The DS3231 board's pin order: the "for Raspberry Pi" type normally goes 3V3, SDA, SCL, NC, GND.
- How tall your 1000 uF capacitor is.
