# What the firmware does now (v0.3)

Compiled by GitHub Actions for both screens (ILI9341 and ST7789). **Not run on real hardware yet**: when the parts
arrive, expect some fixing. The alarm and bass/treble maths are tested on a computer (`firmware/tests/`).

## Screen pages (Back key = next page, hold Back = Home)
| Page | What it shows | Knob |
|---|---|---|
| Home | Big clock + date, next alarm, countdown to the next event, latest message or the song playing | volume |
| Music | Title, artist, album, a progress bar that moves every second, volume | volume |
| Sound | Bass, Treble, Key lights, and a live curve of what they do | press = next row, turn = change |
| Alarms | Up to 10 alarms (time, days, label) | turn = choose, press = on/off |
| Events | Coming events with "in 3 days" countdowns, plus reminders | turn = choose, press = mark reminder done |
| Messages | Notes you typed on the phone web page (newest first). Opening the page marks them read | |
| Backgrounds | 7 themes drawn by maths: **Studio** (white/orange/grey, default), Sunset, Night sky, Retro grid, Ocean, Paper, Aurora | turn = change, press = keep |
| Info | Bluetooth status, Wi-Fi status, the web page address, extender devices, battery % (or "Plug-in power") | |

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

**Security, YOUR TURN:** anyone on your Wi-Fi can open the page. Add a PIN (a form field checked on every POST)
before you take it to school or share the Wi-Fi.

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
