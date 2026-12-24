# Build plan

## Stage 1: test on a breadboard (before the case)
1. Set the booster to 5.0 V with a multimeter. Nothing else connected.
2. ESP32 alone: upload Blink to check the board.
3. Add the amp + speaker. Upload the starter firmware (firmware/). Pair your phone with "DeskSpeaker" and play music.
4. Add the screen. Song title and volume bar should show.
5. Add the keypad board (3 mechanical keys, Back, knob, 4 key lights). Every key, the knob and the lights should work.
6. Join the DeskSpeaker-Setup Wi-Fi and set your home Wi-Fi on the web page (`docs/FEATURES.md`).
7. Run it from the 18650 at full volume for 10 minutes. If it resets on loud bass, lower VOLUME_MAX or get the 2 A booster.

## Stage 2: case
Measure the real parts, change `case/case.py`, print the test pieces, then the rest. Full steps, settings, screws
and battery safety: `docs/ASSEMBLY.md`. Colours: `docs/STYLE.md`.

## Stage 3: firmware
Already written (v0.3, see `docs/FEATURES.md`): Bluetooth speaker with phone controls, all 8 screen pages, knob,
alarms, reminders, events, messages from a phone web page, 7 backgrounds, bass/treble, key lights, internet time,
Wi-Fi extender. Features 1, 2, 4, 6, 7 and 8 below are done in that firmware: read it, change it, break it, fix it.
The rest are yours to write. Rough order, easiest first:

| # | Feature | What you learn |
|---|---|---|
| 1 | Knob changes volume (attachInterrupt on CLK, read DT for direction) | interrupts, volatile, debouncing |
| 2 | Back key + menu (Now playing / Clock / Weather / Timer / Photo / Games) | state machines (enum + switch) |
| 3 | Battery icon (analogReadMilliVolts(36) x 2, map 3300-4200 mV to 0-100%) | ADC, voltage dividers |
| 4 | Clock: Wi-Fi + NTP time, several clock faces you design | Wi-Fi, time.h, drawing |
| 5 | Weather from Open-Meteo (free, no key) | HTTP + JSON (ArduinoJson) |
| 6 | Settings saved across power-off (volume, Wi-Fi, which face) | Preferences (flash storage) |
| 7 | Small web page served by the speaker to edit the to-do list, countdowns and alarms from your phone | WebServer, HTML forms |
| 8 | Alarms (knob press = snooze) and a Pomodoro timer | millis() timing without delay() |
| 9 | White noise / rain sound made in code (no audio files) | random numbers as audio, I2S |
| 10 | Music visualizer bars from the live audio (A2DP stream reader + FFT) | signal processing |
| 11 | Photo frame: upload a JPEG through the web page, show it from SPIFFS or the SD slot | files, JPEG decoding |
| 12 | Synced lyrics: look up the song title/artist on a free lyrics API and scroll them | APIs, text layout |
| 13 | Games with the knob and keys: Snake, Pong, a reaction-time game | game loops |
| 14 | Touch: tap widgets (the screen has a touch layer, XPT2046 chip) | SPI devices sharing a bus |

Things to know:
- Bluetooth Classic audio and Wi-Fi share one radio. Fetch weather/time in short bursts (every 30 min),
  not all the time, or the music may stutter. If it does, add a "speaker only" mode that turns Wi-Fi off.
- Use "Huge APP" partition in Arduino IDE (Tools > Partition Scheme), because Bluetooth + Wi-Fi + graphics is a big program.
- Never draw on the screen inside a Bluetooth callback. Set a flag and draw in loop(). The starter shows how.

## Starter firmware
firmware/desk_speaker/ (desk_speaker.ino + one file per job). Libraries: ESP32-A2DP and arduino-audio-tools (both by
pschatzmann, from GitHub), Adafruit ILI9341, Adafruit ST7735 and ST7789, Adafruit GFX, Adafruit NeoPixel.
Board: ESP32 Dev Module, Partition Scheme "Huge APP".
The GitHub Actions "build" workflow compiles it on every push, so a red X there means a compile error to fix.

## Stage 4: order parts once you say yes
