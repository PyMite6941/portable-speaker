# Desk Speaker
## Build and user manual

Version 0.3, 24 December 2026. Battery version and plug-in version.

![Desk Speaker case](../img/preview.png)

Not tested on real hardware yet: some steps may need changes once the parts arrive.
The latest version of this manual and all the files are at github.com/PyMite6941/portable-speaker.

---pagebreak---

# 1. What it is
A Bluetooth speaker with a 2.8 inch colour screen, three mechanical keys with lights, a knob and an orange Back key.
It shows a clock, the song playing on your phone, your alarms, reminders, events and messages you type on your phone.
You build it yourself from shop parts and a 3D-printed case.

There are two versions. Pick one before you buy parts:

| | Battery version | Plug-in version |
|---|---|---|
| Power | 18650 cell inside, charges by USB-C | 9-12 V wall adapter with a round plug |
| Best for | carrying around | a desk or bedside clock |
| Cost (estimate) | about ฿1,600 to ฿2,020 | about ฿1,500 to ฿1,920 |
| Loudest volume | 110 of 127 | 127 of 127 |

# 2. Safety first
- **Lithium cell (battery version):** buy a genuine cell from a real shop. Never solder onto the cell. Tape over the
  holder's metal ends. Don't charge it unattended the first few times. If anything gets hot, smells or swells,
  unplug it and take the cell out.
- **Adapter (plug-in version):** use an adapter with a Thai Industrial Standard (TIS) safety mark. Never open it. Check it says
  centre positive.
- **Set the power board first:** the booster (battery version) or step-down (plug-in version) must be set to 5.0-5.1 V
  with a multimeter before anything else is connected. A wrong setting can destroy the ESP32.
- **Programming:** turn the slide switch off before you plug a USB cable into the ESP32 board.
- **Soldering and inserts:** a soldering iron is about 220-350 °C. Work on a heat-proof mat and keep the iron in its stand.
- **Heat:** PLA softens at about 55-60 °C. Don't leave the speaker in a hot car or in direct sun.

# 3. Ratings

| Rating | Battery version | Plug-in version |
|---|---|---|
| Power input | USB-C 5 V DC, 1 A (charging) | 9-12 V DC, 1 A, centre positive, 5.5 x 2.1 mm |
| Battery | Li-ion 18650, 3.6 V, 3400 mAh, about 12 Wh | none |
| Charge time | about 4 hours (estimate) | not needed |
| Play time | about 5-7 hours at medium volume (estimate) | unlimited |
| Power use | about 2 W, up to about 5 W | about 2 W, up to about 6 W |
| Protection | charger protection chip + protected cell | 1.1 A resettable fuse + reverse-polarity diode |
| Sound output | about 3 W into 4 ohm, mono | about 3 W into 4 ohm, mono |
| Wireless | Bluetooth Classic audio (A2DP + AVRCP), Wi-Fi 2.4 GHz | same |

# 4. Parts
The full list with shop links and prices is in docs/PARTS.md (battery) and docs/POWER_OPTIONS.md (plug-in).

**Both versions:** ESP32-WROOM-32 DevKitC (38 pin), MAX98357A amp, 2.8 inch SPI screen (ILI9341 or the Waveshare
ST7789 capacitive), 52 mm 4 ohm 5 W speaker, 2 passive radiators (40 mm round, one per side), the two circuit boards
(docs/PCB.md, docs/ORDER_PCBWAY.md), EC11 knob (the knob cap is printed), 3 MX-style mechanical switches, one 6 x 6 mm tact switch
(9.5 mm tall), 4 WS2812B LEDs, DS3231 clock board, GL5528 light sensor, the small resistors and capacitors on the
boards, 1000 uF capacitor, headers and sockets, 12 jumper wires, slide switch.

**Battery version adds:** 18650 cell (protected), 18650 holder, TP4056 charger + 5 V booster board (USB-C),
2 x 100 kOhm resistors.

**Plug-in version adds:** DC-022 panel jack (5.5 x 2.1 mm), MP1584 step-down board, 1.1 A PTC fuse, SS34 diode,
100 uF 25 V capacitor, 12 V 1 A adapter.

**Hardware:** 4 x M3 x 35, 8 x M3 x 8 and 4 x M3 x 6 screws, 16 x M3 heat-set inserts, 6 x M2 x 5 self-tapping screws, 4 rubber feet, 1 mm foam tape, a JST-XH 2-pin plug,
heat-shrink, insulating tape.

**Tools:** 3D printer, soldering iron, multimeter, small screwdrivers, side cutters, hot glue gun, computer with
the Arduino IDE.

# 5. Print the case
About 241 g of PLA, roughly ฿110-145 of filament. Print with 3 walls and 15% gyroid infill.

| Part | Colour | How to place it on the bed |
|---|---|---|
| body.stl | white | upright, open bottom down |
| base.stl (battery) or base_dc.stl (plug-in) | white | floor down |
| lid.stl | light grey | upside down (top face on the bed) |
| grille.stl | light grey | flat, 100% infill |
| keycap.stl x 3 | white | upside down |
| keycap_back.stl | orange | flange down |

**Print the lid first** and test: a switch should click into a key hole, the knob shaft should fit, the Back key
should slide freely. Then print one keycap and test it on a switch. Change sizes in case/case.py if needed,
then run python3 case/case.py and python3 case/check_fit.py.

# 6. Build the electronics
Build it on a breadboard or loose wires first, and test, before anything goes in the case.

1. **Power board.** Connect only the power board. Battery version: put the cell in the holder, connect the holder to
   the charger board's B+ and B-. Plug-in version: jack, fuse, diode (stripe towards the step-down), capacitor,
   step-down, as in the plug-in schematic. **Turn the small screw until the output reads 5.0 V (booster) or 5.1 V
   (step-down).**
2. **ESP32.** Power output to the slide switch, then to the ESP32's 5V pin. Upload a Blink sketch to check the board.
3. **Amp and speaker.** MAX98357A: LRC to GPIO 25, BCLK to GPIO 26, DIN to GPIO 22, VIN to 5 V, GND to GND,
   speaker to + and -. Put the 1000 uF capacitor across 5 V and GND close to the amp.
4. **Screen.** CS 5, DC 16, RESET 17, SCK 18, MOSI 23, MISO 19, VCC 5 V, LED 3.3 V, GND.
5. **The two boards.** The keypad board (keys, knob, key lights, light sensor) and the main board (ESP32 sockets,
   amp, clock chip, plugs) carry all the wiring above, so most of the work is soldering parts into labelled holes.
   12 jumper wires join J1 to J1. Soldering order and the pin table are in docs/PCB.md.
6. **Battery sense (battery version only).** 100 kOhm from the cell's + to GPIO 36, and 100 kOhm from GPIO 36 to GND.

---pagebreak---

![Battery version schematic, turned sideways](../img/schematic.png)

---pagebreak---

![Plug-in version schematic, turned sideways](../img/schematic_dc.png)

---pagebreak---

# 7. Put the firmware on
1. Install the Arduino IDE and the ESP32 boards (Boards Manager, "esp32" by Espressif).
2. Libraries: ESP32-A2DP and arduino-audio-tools (by pschatzmann, add as ZIP from GitHub), Adafruit ILI9341,
   Adafruit ST7735 and ST7789, Adafruit GFX, Adafruit NeoPixel.
3. Open firmware/desk_speaker/desk_speaker.ino. In config.h, pick your screen (SCREEN_ILI9341 or SCREEN_ST7789)
   and, for the plug-in version, un-comment #define POWER_DC.
4. Board: ESP32 Dev Module. Tools > Partition Scheme > Huge APP. Upload.

# 8. Assemble
1. Melt the 16 M3 heat-set inserts in with the soldering iron at about 220 °C: 4 in the body's corner posts, 4 round
   the grille recess and 4 round each radiator hole.
2. Push the 3 switches into the lid, then solder the keypad board onto their pins so they line up. Screw the
   board to the two posts with M2 screws. Push the printed knob onto the knob shaft.
3. Speaker: foam ring in the top pocket, lead down through the box and out of the floor hole,
   speaker face up on the foam, grille on top with 4 x M3 x 6 screws. Radiators: foam ring, radiator, grey bezel ring
   with 4 x M3 x 8 screws on each side. Nothing is glued, so every part comes out again.
   The box must be airtight or the bass is lost.
4. Cut the screen's header pins to 3 mm and solder its 9 wires straight on (no room for plugs behind it). Slide it up
   into its rails from below, glass towards the window, header at the bottom. The grille is already on (step 3).
5. In the base: main board on its 4 posts (M2 screws), ESP32 in its sockets with USB-C at the back hole. Battery
   version: holder between its printed stops left of the main board, charger flat on its 2 posts above the cell with
   its port in the notch at the top of the back wall. Slide switch in the
   right side wall. Power wires to J2, screen to J7, jumper wires J1 to J1.

![Inside the battery version: every part at its real size](../img/fit/inside_battery.png)

6. **Test everything with the case open.**
7. Lid on the base (its rim drops inside), body on the lid, then the 4 M3 x 35 screws from underneath into the inserts.
   Snug, not tight. Stick the rubber feet into the 4 round seats.

# 9. First start
1. Switch it on. The screen shows the clock page.
2. On your phone, open Bluetooth and pair with **DeskSpeaker**. Play music.
3. Wi-Fi: the speaker makes a Wi-Fi called **DeskSpeaker-Setup** (password deskspeaker). Join it and open
   http://192.168.4.1. Under Settings, type your home Wi-Fi name and password, then Save. The speaker restarts.
4. After that, open **http://deskspeaker.local** (or the address on the Info page) from your phone on the same Wi-Fi.

# 10. Using it
| Key | Press | Hold |
|---|---|---|
| Vol- | volume down | previous song |
| Play | play / pause | Info page |
| Vol+ | volume up | next song |
| Back | next page | Home |
| Knob turn | volume, or change the chosen row on a list page | |
| Knob press | play/pause, alarm on/off, next row on the Sound page | Backgrounds page |
| Any key while an alarm rings | snooze 9 minutes (Back stops it) | |

**Pages:** Home (clock, next alarm, countdown, latest message), Music, Sound (bass, treble, key lights), Alarms,
Events and reminders, Messages, Backgrounds (7 themes, Studio is the default), Info.

**Phone web page:** type a message to the screen, add alarms (time, days, label), reminders (date, time, text) and
events (date, title), pick a background, set bass and treble, change Wi-Fi settings and the Wi-Fi extender.

**Saving power:** the screen dims after 30 seconds and goes dark after 2 minutes when no music plays. Volume and Play
still work; the knob or Back wakes the screen. The battery version switches itself off after 20 minutes unused:
press Play to wake it. Alarms still ring, because it wakes itself a minute before.

**Pairing a new phone:** go to the Info page and press the knob. For 2 minutes new phones can find DeskSpeaker.

**Web page PIN:** set a 4-8 digit PIN in Settings. Forgot it? On the Info page, hold the knob to clear it.

**Screen brightness:** Auto (follows the room light) or a fixed level, on the Sound and screen page.

**Wi-Fi extender:** in Settings, tick Wi-Fi extender and give it a password of 8 or more characters. The speaker makes
a second Wi-Fi called DeskSpeaker-Extender. Expect a few Mb/s, and music may stutter while it is busy.

# 11. Charging and power
- **Battery version:** charge from any USB-C phone charger (5 V). The charger board's light shows charging and full.
  The Info page shows the battery level. Below 15% it turns red.
- **Plug-in version:** plug in a 9-12 V adapter (centre positive). The Info page shows "Plug-in power".
  A wrong-way adapter does nothing, thanks to the diode. If it switches off after a short, unplug it for a minute:
  the fuse resets when it cools.

# 12. Troubleshooting
| Problem | Try this |
|---|---|
| Screen stays white | check CS, DC and RESET wires; check SCREEN_ILI9341 / SCREEN_ST7789 matches your screen |
| No sound | check the 3 amp wires (25, 26, 22), the speaker plug on the amp, and that the phone is connected; turn the volume up on both |
| Screen dark, speaker seems off | press Play: it was in auto-off or the battery was empty (charge it) |
| Buzz or rattle on bass | tighten the grille and the radiator ring screws a little, in a cross pattern |
| Crackle on loud bass | lower the Bass on the Sound page; battery version: charge it, or lower VOLUME_MAX |
| Speaker restarts on loud songs | the power board can't keep up: battery version, charge it; check the 1000 uF capacitor |
| Keys do nothing | check the key wires and the shared GND on the keypad board |
| Knob turns the wrong way | swap the CLK and DT wires |
| Key lights off or wrong colour | check the diode direction and that GPIO 4 goes to the FIRST LED's DIN |
| Clock shows --:-- | the clock chip's coin cell is flat or missing, and there is no Wi-Fi yet: see First start, step 3 |
| A new phone can't find it | press the knob on the Info page (pairing mode) |
| deskspeaker.local doesn't open | use the IP address on the Info page instead |
| Music stutters | turn off the Wi-Fi extender |

# 13. Make it yours
The firmware is split into small files, one per job, so you can change one thing at a time:
eq.cpp (bass/treble maths), backgrounds.cpp (themes), ui.cpp (pages), net.cpp (web page), schedule.cpp (alarms).
Ideas: a weather card, a Pomodoro timer, a music visualizer, a Mid tone control, touch support
for the capacitive screen, a Thai font. The tests in firmware/tests show how to check code on your computer first.
