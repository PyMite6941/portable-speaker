# Which screen? (the "nicest screen module" question)

## What makes the shop speaker's screen look so good
From your photos: a bright, almost square colour panel behind smooth glass, with sharp text and colours that stay
the same when you look from the side. That points to three things:
1. **IPS panel** (colours don't fade or flip when you look from an angle). Cheap red TFT boards are usually **TN** panels.
2. **Glass front with capacitive touch** (like a phone), not a resistive touch film, which looks a little hazy.
3. **Enough pixels for the size**: 240 x 320 on 2.8" is about 143 pixels per inch, which looks sharp at desk distance.

## The limit we must respect
Bluetooth music (A2DP) needs the **classic ESP32**. The ESP32-S3 boards with big square 480 x 480 screens have no
Bluetooth Classic, so they can't be a Bluetooth speaker without adding a separate Bluetooth audio chip. So the screen
must be an **SPI** screen the classic ESP32 can drive.

## Options
| # | Screen | Panel / touch | Driver | Price | Verdict |
|---|---|---|---|---|---|
| 1 | 2.8" red board, 240 x 320, board 86 x 50 mm (mcucity) | probably TN (shop page doesn't say) / resistive | ILI9341 | ฿260, checked 24 Dec 2026 | **Cheapest. The current default.** Fits the case as drawn |
| 2 | Waveshare 2.8" Capacitive Touch LCD, 240 x 320, outline 50.5 x 73.1 mm | Waveshare's page says TFT, not IPS / **capacitive, 5-point (CST328)** | ST7789 | US$16.99 on Waveshare's page (stored copy from 21 Dec 2026); shipping to Thailand UNCHECKED | **Recommended upgrade.** Glass touch like the shop speaker, smaller board, same 240 x 320 so the firmware is ready |
| 3 | 4.0" SPI screen, 480 x 320 (cybertice) | IPS not stated / resistive | ST7796 | ฿670, checked earlier today | Too big for this case, needs a different screen library |
| 4 | ESP32 boards with a 2.8" screen built in (mcucity ESP32-2432S028R, ฿310; ortech ZP001-2.8, ฿570 sale) | TN-type / resistive | ILI9341 | checked earlier today | Classic ESP32, so Bluetooth works, but too few free pins for 3 keys + knob + amp + key lights |
| 5 | ESP32-S3 square 480 x 480 boards | IPS / capacitive | RGB panel | various | No Bluetooth Classic: can't play music from your phone |

## My pick
**Option 2 (Waveshare 2.8" capacitive)** is the nicest that still works with Bluetooth music, and it keeps the
same size as the store speaker's screen. If the shipping makes it cost too much, option 1 still looks good with the
Studio theme, and you can swap the screen later without changing any wiring except the touch pins.

Before buying option 2, check on the shop page: (a) that it ships to Thailand and the total with shipping,
(b) the pin list (it should be SPI: SCK, MOSI, CS, DC, RST, BL + I2C for touch: SDA, SCL, INT, RST).

## Switching the firmware to the ST7789 screen
In `firmware/desk_speaker/config.h`, comment out `#define SCREEN_ILI9341` and un-comment `#define SCREEN_ST7789`.
GitHub Actions builds both versions on every push, so both are known to compile.

## Case changes for option 2
The Waveshare board is smaller (50.5 x 73.1 mm instead of 50 x 86 mm). In `case/case.py` set
`SCREEN_PCB_H = 73.1` and check where the visible area sits on the board, then re-run `python3 case/case.py`
and `python3 case/check_fit.py`.

## Touch: YOUR TURN
The capacitive touch chip talks I2C. Free pins on our ESP32: **GPIO 21 (SDA) and 15 (SCL)**, plus GPIO 39 for the
touch interrupt (input only, fine for INT). Ideas: tap an alarm to switch it on/off, swipe between pages,
a touch-to-type keyboard for short messages.
