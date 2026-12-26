# What the firmware does now (v0.4)

Compiled by GitHub Actions for both screens (ILI9341 and ST7789). **Not run on real hardware yet**: when the parts
arrive, expect some fixing. The alarm and bass/treble maths are tested on a computer (`firmware/tests/`).

## Screen pages (Back key = next page, hold Back = Home)
| Page | What it shows | Knob |
|---|---|---|
| Home | Big clock + date, next alarm, countdown to the next event, latest message or the song playing | volume |
| Music | Title, artist, album, a progress bar that moves every second, volume | volume |
| Sound and screen | Bass, Treble, Key lights, Brightness (Auto or 10-100%), and a live curve of the sound | press = next row, turn = change |
| Alarms | Up to 10 alarms (time, days, label) | turn = choose, press = on/off |
| Events | Coming events with "in 3 days" countdowns, plus reminders | turn = choose, press = mark reminder done |
| Messages | Notes you typed on the phone web page (newest first). Opening the page marks them read | |
| Backgrounds | 7 themes drawn by maths: **Studio** (white/orange/grey, default), Sunset, Night sky, Retro grid, Ocean, Paper, Aurora | turn = change, press = keep |
| Info | Bluetooth status (and whether new phones can find it), Wi-Fi status, the web page address, extender devices, battery % (or "Plug-in power"), clock chip, light level, PIN on/off | press = pairing mode for 2 minutes, hold = clear the web PIN |

## Keys
| Key | Press | Hold |
|---|---|---|
| Vol- | volume down | previous song |
| Play | play / pause | open Info |
| Vol+ | volume up | next song |
| Back | next page (from Home with unread messages: opens Messages) | Home |
| Knob press | see the table above | open Backgrounds |
| Any key while an alarm rings | snooze 9 minutes | (Back = stop) |

The 4 key lights glow orange, flash white when you press a key and pulse when an alarm rings.

## Music from your phone (Bluetooth)
- Pair with **DeskSpeaker**. It reconnects to the last phone by itself when switched on.
- Play/pause/next/previous and volume go back to the phone (AVRCP), and the phone's volume buttons move the bar.
- Song title, artist, album and position come from the phone. Thai letters and emoji show as "?" for now
  (the fonts only have English letters: **YOUR TURN**, make a Thai font with Adafruit's fontconvert tool).

## Alarms, reminders and events
- Set them on the speaker's web page (below) or toggle alarms with the knob.
- Alarms: a time, which days (none ticked = once, then it switches off), a label. The tone gets louder over 30 s
  and stops by itself after 5 minutes.
- Reminders: a date and time, plus text. When due: a pop-up and a soft chime.
- Events: a date (time optional) and a title. Home shows a countdown to the next one, like "Exam in 8 days".

## The phone web page (typing messages and editing everything)
1. First start: the speaker makes a Wi-Fi called **DeskSpeaker-Setup** (password `deskspeaker`).
   Join it and open **http://192.168.4.1**, then type your home Wi-Fi name and password in Settings.
2. After that, open **http://deskspeaker.local** (or the address on the Info page) on any phone or laptop on your Wi-Fi.
3. The page has: a message box (send a note to the screen), alarms, reminders, events, background, sound, settings.

For scripts: `curl -d "api=1" -d "text=Dinner at 7" http://deskspeaker.local/msg` posts a message and answers `ok`.

**Web page PIN:** in Settings, set a 4-8 digit PIN. After that the page asks for it, and every change needs it
(scripts add `-d "pin=1234"`). After 5 wrong tries it locks for 60 s. Forgot it? On the speaker, go to the Info page
and hold the knob: the PIN is cleared.

## Clock chip (DS3231)
The speaker keeps the time with its own coin cell, so alarms work with no Wi-Fi and after the power is cut.
When Wi-Fi time (NTP) arrives, the clock chip is set from it. The date maths is tested on a computer
(`firmware/tests/test_rtc.cpp`, years 2025-2099).

## Night dimming
The screen light runs from GPIO 2 (PWM), and a light sensor behind the keys reads the room (GPIO 39).
In Auto, the screen gets dimmer in a dark room and brighter in daylight (it follows the light smoothly, not jumping).
It goes to full brightness when an alarm rings. Pick a fixed level on the Sound and screen page or the web page.

## Power saving (`POWER.md`)
- Screen light drops to a quarter after 30 s without a key, and switches off after 2 minutes when no music plays.
  Volume and Play work straight away with the screen off; the knob and Back first just wake the screen.
- Key lights go off with the screen. The CPU runs at 160 MHz instead of 240.
- Battery version: a pop-up at about 10% left, and deep sleep after 20 minutes unused (no music, no phone, no key).
  Press Play to wake it. It wakes itself 1 minute before the next alarm or reminder.
- All the times are in `config.h` (`SCREEN_DIM_AFTER_S`, `SCREEN_OFF_AFTER_S`, `AUTO_OFF_MIN`).

## Bluetooth pairing lock
New phones can only find the speaker in pairing mode: press the knob on the Info page (2 minutes, with a countdown).
A phone that paired before reconnects any time. With no phone paired yet, it stays findable so you can set it up.

## Wi-Fi extender
Tick "Wi-Fi extender" in Settings and give it a password (8+ characters). After a restart the speaker makes a second
Wi-Fi, **DeskSpeaker-Extender**, and passes its traffic on to your router (NAT, the same trick a phone hotspot uses).
Honest limits:
- The ESP32 has one radio shared by Bluetooth music, the Wi-Fi link to your router and the extender.
  Expect a few Mb/s at best, fine for chat and web pages, not for video. **Music may stutter while it's busy.**
- It uses more battery. Leave it off unless you need it.

## A "computer to type on"
The phone web page is the typing system: you type on your phone, the note appears on the speaker.
A real typing computer (keyboard + editor + apps) needs much more than an ESP32 can do with Bluetooth audio running.
If you want that later, the cleanest route is a separate **Raspberry Pi Zero 2 W** project (like your CyberDeck)
that sends notes to the speaker with the `curl` line above.

## Things to try next (YOUR TURN)
- Weather on Home (Open-Meteo, free, no key).
- A Pomodoro timer page.
- A visualizer: bars that dance with the music (the EqStream in `audio_ctrl.cpp` already sees every sample).
- A PIN for the web page.
- Touch, if you get the capacitive screen (`docs/SCREEN_OPTIONS.md`).
