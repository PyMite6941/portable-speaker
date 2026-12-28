# Fit test: every part inside the case

Every printed part, board, bought part, screw and insert, modelled at its size and put where it goes.
Made by `case/assembly.py` from the same numbers that make the STL files, so it changes when they do,
and CI runs it on every push. 3D files you can open and turn around: `case/3d/` (GitHub shows
`assembly_battery.stl` in 3D right on its page).

![Inside the battery version](img/fit/inside_battery.png)

![Inside the plug-in version](img/fit/inside_plugin.png)

![Slice through the middle of the battery](img/fit/section_battery.png)

![Exploded view](img/fit/exploded.png)

![Screws and inserts to scale](img/fit/hardware.png)

## What the first fit test found, and what changed (28 Dec 2026)

1. **Grille screws**: an M3 x 8 went 1 mm past the bottom of its insert hole into solid plastic, so it couldn't
   tighten. Now **M3 x 6**.
2. **Board screws**: an M2 x 6 into the keypad posts left only 0.6 mm of lid above its tip. Now **M2 x 5** for
   both boards.
3. **Front corner screw holes**: the screen rails filled part of the two front M3 x 35 holes. The holes are now
   drilled last, through everything.
4. **Radiator ring inserts** broke 0.3 mm into the radiator frame's pocket. The ring screws moved out to 23 mm
   and the ring grew to 52 mm across.
5. **Battery holder screws** (2 x M3 x 8 self-tapping) would have poked 4 mm out of the 2.5 mm floor. The holder
   now sits between printed stops instead, with no screws.
6. **Charger board**: the 33 x 23 mm board didn't fit at the back-left: it hit the holder and a corner post.
   It now lies flat on 2 printed posts above the cell, with its USB-C in a notch at the top of the back wall
   that the lid closes.
7. **Screen pins**: they reached the speaker-box wall, with no room for plug ends. Cut them to 3 mm and solder
   the wires on.
8. **Back key**: its flange rubbed the base's front wall by 0.5 mm. Now 1 mm shorter.

## Battery version

**Everything fits**: 89 parts checked against each other.

| Screws | Where | Grip | Result |
|---|---|---|---|
| 4 x M3 x 35 screw | up through base and lid into the body's insert | 4.0 mm in the insert | OK |
| 4 x M3 x 6 screw | holds the grille and the speaker | 4.0 mm in the insert | OK |
| 8 x M3 x 8 screw | holds a radiator ring | 4.0 mm in the insert | OK |
| 4 x M2 x 5 self-tapping | main board into its floor post | 3.4 mm in plastic, 2.1 mm left past the tip | OK |
| 2 x M2 x 5 self-tapping | keypad board up into its lid post | 3.4 mm in plastic, 1.6 mm left past the tip | OK |

| Gap that matters | mm |
|---|---|
| Charger's USB-C socket to the inside of the back wall | 0.0 |
| Charger board above the 18650 holder | 1.5 |
| Charger board above the 18650 cell (which sticks out of the holder) | 0.7 |
| Charger board above the ESP32's tallest part | 2.6 |
| 18650 holder to the keypad switch pins above it | 2.9 |
| ESP32's USB-C socket to the inside of the back wall | 0.5 |
| Speaker magnet to the floor of the speaker box | 72.0 |
| Screen header pins to the speaker-box wall | 3.0 |
| Top of the radiators to the bottom of the speaker | 5.0 |
| Top of the screen wire plugs to the underside of the lid | 5.9 |

## Plug-in version

**Everything fits**: 89 parts checked against each other.

| Screws | Where | Grip | Result |
|---|---|---|---|
| 4 x M3 x 35 screw | up through base and lid into the body's insert | 4.0 mm in the insert | OK |
| 4 x M3 x 6 screw | holds the grille and the speaker | 4.0 mm in the insert | OK |
| 8 x M3 x 8 screw | holds a radiator ring | 4.0 mm in the insert | OK |
| 4 x M2 x 5 self-tapping | main board into its floor post | 3.4 mm in plastic, 2.1 mm left past the tip | OK |
| 2 x M2 x 5 self-tapping | keypad board up into its lid post | 3.4 mm in plastic, 1.6 mm left past the tip | OK |

| Gap that matters | mm |
|---|---|
| ESP32's USB-C socket to the inside of the back wall | 0.5 |
| Speaker magnet to the floor of the speaker box | 72.0 |
| Screen header pins to the speaker-box wall | 3.0 |
| Top of the radiators to the bottom of the speaker | 5.0 |
| Top of the screen wire plugs to the underside of the lid | 5.9 |

## Sizes to measure when the parts arrive

These came from the usual size of that kind of part, because the shop page didn't list them.
Change them at the top of `case/assembly.py` (and the matching number in `case/case.py`), then run it again.

| Part | Size used |
|---|---|
| 18650 holder | l 77, w 21, h 19 mm |
| DS3231 Pi board | l 11, w 14.2, h 5.5 mm |
| screen header | pins 14, pin_len 6 mm |
| speaker | d 52.5, flange 3, depth 27, magnet_d 34 mm |
| radiator | d 40, frame 2, inside 6 mm |
| DC jack | d 11, l 16 mm |
