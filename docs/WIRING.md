# Wiring plan

This page is the **battery version**. The plug-in version only changes the power chain: see `POWER_OPTIONS.md`
and `hardware/kicad/speaker_dc.kicad_sch`. Everything from the 5V rail onwards is the same.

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
| Screen | LED | GPIO 2 through R4 (100 ohm) | dimming by PWM (the screen board has its own transistor) |
| Screen | VCC / GND | 5V rail / GND | |
| Amp | BCLK | GPIO 26 | I2S bit clock |
| Amp | LRC | GPIO 25 | I2S left/right clock |
| Amp | DIN | GPIO 22 | I2S data |
| Amp | GAIN | not connected | 9 dB default |
| Amp | SD | not connected | amp stays on |
| Amp | VIN / GND | 5V rail / GND | |
| Amp | + / - | speaker driver (52 mm, 4 ohm) | |
| Keypad cable | 12 wires | see below | from the main board's J1 to the keypad board's J1 |
| Key Vol- | one leg | GPIO 32 | other leg to GND, INPUT_PULLUP |
| Key Play | one leg | GPIO 33 | same |
| Key Vol+ | one leg | GPIO 27 | same |
| Key Back | one leg | GPIO 14 | same |
| Knob EC11 | A (CLK) | GPIO 34 | input-only pin; R7 (10k) on the keypad board pulls it up to 3.3 V |
| Knob EC11 | B (DT) | GPIO 35 | input-only pin; R8 (10k) pulls it up |
| Knob EC11 | switch | GPIO 13 | INPUT_PULLUP; other switch pin and C to GND |
| Light sensor | GL5528 + R5 10k | GPIO 39 | on the keypad board, looks up through a hole in the lid |
| Clock chip DS3231 | SDA / SCL | GPIO 21 / 15 | R9, R10 (4.7k) pull-ups on the main board; VCC 3.3 V |
| Key lights (4 x WS2812B) | DIN of LED1, through R3 330 ohm | GPIO 4 | LED1 DOUT -> LED2 DIN -> LED3 -> LED4. Power: +5V through D1 (1N4148) = about 4.3 V, plus C2 10 uF |
| Battery sense | middle of 100k/100k divider | GPIO 36 (VP) | divider from cell + to GND. ADC1 pin, so it still works with Wi-Fi on |

Pins kept free on purpose: GPIO 0 and 12 (boot-strap pins), 6-11 (flash), 1 and 3 (USB serial).
GPIO 2 is a boot-strap pin too, but it only drives the screen light through 100 ohm, so uploading still works.
Capacitive touch later can share the I2C wires (J8 on the main board).

## Keypad cable (J1 on both boards)
| Pin | Signal | | Pin | Signal |
|---|---|---|---|---|
| 1 | GND | | 2 | +3V3 |
| 3 | +5V (key lights) | | 4 | KEY_VOLDOWN (GPIO 32) |
| 5 | KEY_PLAY (GPIO 33) | | 6 | KEY_VOLUP (GPIO 27) |
| 7 | KEY_BACK (GPIO 14) | | 8 | ENC_CLK (GPIO 34) |
| 9 | ENC_DT (GPIO 35) | | 10 | ENC_SW (GPIO 13) |
| 11 | KEY_LED (GPIO 4) | | 12 | LIGHT (GPIO 39) |

The boards themselves are described in `PCB.md`.

Why the diode on the light power? The WS2812B wants its data "high" to be at least 0.7 x its supply. At 5 V that is
3.5 V, more than the ESP32's 3.3 V. Through a 1N4148 the LEDs get about 4.3 V, so "high" only needs about 3.0 V.

## Programming safety
The slide switch is now in the right side wall, and the ESP32's own USB-C is reachable through the back of the base.
Turn the slide switch OFF before you plug USB into the ESP32 board, so the booster and your laptop
do not both feed the 5V rail. Charge through the charger board's USB-C port (that one is the case's charging port).
