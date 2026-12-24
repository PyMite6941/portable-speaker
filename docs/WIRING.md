# Wiring plan

The full schematic is `hardware/kicad/speaker.kicad_sch` (open in KiCad 7 or newer; a PDF is next to it,
and a picture is `hardware/schematic.png`). Wires with the same label are connected.
The pin numbers in the schematic follow the Espressif DevKitC layout: go by the pin NAMES printed on your board.

Same idea as your ESP32-C3 power chain, just with a booster in the middle:

```
18650 cell -> charger/booster board (B+ / B-)
             booster OUT+ (set to 5.0 V with a screwdriver BEFORE you connect anything)
               -> slide switch -> "5V rail"
5V rail -> ESP32 "5V" (VIN) pin
        -> MAX98357A VIN
        -> screen VCC (the red screen board has its own 3.3 V regulator)
        -> 1000 uF capacitor across 5V and GND, close to the amp (stops the voltage dipping on bass hits)
All GNDs connected together.
```

Set the booster to 5.0 V with a multimeter first. A booster left at a higher setting can kill the ESP32.

## Pins (ESP32-WROOM-32 DevKitC)
| Part | Part pin | ESP32 pin | Notes |
|---|---|---|---|
| Screen | SCK | GPIO 18 | hardware SPI |
| Screen | SDI (MOSI) | GPIO 23 | hardware SPI |
| Screen | SDO (MISO) | GPIO 19 | only needed for touch/SD later |
| Screen | CS | GPIO 5 | |
| Screen | DC | GPIO 16 | |
| Screen | RESET | GPIO 17 | |
| Screen | LED | 3.3 V | always on for now. Later: through a transistor on a PWM pin to dim it |
| Screen | VCC / GND | 5V rail / GND | |
| Amp | BCLK | GPIO 26 | I2S bit clock |
| Amp | LRC | GPIO 25 | I2S left/right clock |
| Amp | DIN | GPIO 22 | I2S data |
| Amp | GAIN | not connected | 9 dB default |
| Amp | SD | not connected | amp stays on |
| Amp | VIN / GND | 5V rail / GND | |
| Amp | + / - | speaker driver | |
| Key Vol- | one leg | GPIO 32 | other leg to GND, INPUT_PULLUP |
| Key Play | one leg | GPIO 33 | same |
| Key Vol+ | one leg | GPIO 27 | same |
| Key Back | one leg | GPIO 14 | same |
| Knob KY-040 | CLK | GPIO 34 | input-only pin; the KY-040 board has its own pull-ups |
| Knob KY-040 | DT | GPIO 35 | input-only pin |
| Knob KY-040 | SW | GPIO 13 | INPUT_PULLUP |
| Knob KY-040 | + / GND | 3.3 V / GND | 3.3 V so the pull-ups give 3.3 V signals |
| Battery sense | middle of 100k/100k divider | GPIO 36 (VP) | divider from cell + to GND. ADC1 pin, so it still works with Wi-Fi on |

Pins kept free on purpose: GPIO 0, 2, 12, 15 (boot-strap pins), 6-11 (flash), 1 and 3 (USB serial).
Free for later: GPIO 4, 21, 39 (input only).

## Programming safety
Turn the slide switch OFF before you plug USB into the ESP32 board, so the booster and your laptop
do not both feed the 5V rail. Charge through the charger board's USB-C port (that one is the case's charging port).
