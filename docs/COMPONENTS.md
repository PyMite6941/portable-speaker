# Every component, and where it comes from

The goal: buy as little as possible. Anything that can be made by **PCBWay (circuit boards)** or **your 3D printer**
is made that way. What's left to buy is the stuff a printer or a board factory can't make: the speaker itself,
the battery, the screen glass, switches, chips and screws.

Prices and shops are in `PARTS.md`. Nothing is ordered until you say so, and you place every order yourself.

## 1. Made on your 3D printer (white, light grey, a little orange)
| Part | File | Count | Colour |
|---|---|---|---|
| Upper body: screen window, sealed speaker box, top grille, **2 side radiator holes** | `case/stl/body.stl` | 1 | white |
| Base tray (battery version) or `base_dc.stl` (plug-in version) | `case/stl/base.stl` | 1 | white |
| Key deck (lid) | `case/stl/lid.stl` | 1 | light grey |
| Grille cover on top | `case/stl/grille.stl` | 1 | light grey |
| Keycaps for the 3 mechanical keys | `case/stl/keycap.stl` | 3 | white |
| Back key | `case/stl/keycap_back.stl` | 1 | orange |
| **Knob** (new: replaces the bought metal cap) | `case/stl/knob.stl` | 1 | light grey |

About 227 g of PLA in total.

## 2. Made by PCBWay (2 circuit boards)
| Board | Size | What sits on it | Files |
|---|---|---|---|
| Keypad board | 80.1 x 26.1 mm | 3 mechanical switches, Back key, knob, 4 key lights, light sensor, 6 tiny parts | `hardware/pcb/gerbers/keypad*`, `keypad_gerbers.zip` |
| Main board | 92.1 x 43.7 mm | sockets for the ESP32, amp, screen, clock; power terminal; pull-up resistors; big capacitor | `hardware/pcb/gerbers/main*`, `main_gerbers.zip` |

Order steps: `ORDER_PCBWAY.md`.

## 3. Bought (can't be printed or made on a bare board)
### Sound: the speaker is the one part that has to be bought
| Part | Count | Why it can't be printed |
|---|---|---|
| **Speaker driver, 2" (52 mm), 4 ohm, 5 W, full range** | 1 | needs a magnet, a copper voice coil and a paper or plastic cone glued with a rubber edge |
| **Passive radiator, 40 mm round** (one per side wall, like JBL-style speakers) | 2 | a weighted cone with a rubber edge that bends a few mm thousands of times a second; printed plastic would crack or buzz |

### The speaker to use
**mikroelec "Speaker 4 ohm 5 W 2 inch (52 mm), red"**, ฿60, listed as ready to ship on 26 Dec 2026:
https://www.mikroelec.com/product/2743/speaker-4ohm-5w-2inch-red
- 4 ohm suits the amp: the MAX98357A gives about 3 W into 4 ohm at 5 V (only 1.8 W into 8 ohm).
- 5 W rating is above the 3 W the amp can give, so it never gets pushed past its limit.
- Its metal frame is round, 52 mm. The shop doesn't list its depth or the frame's thickness, so measure them when it
  arrives and set `DRIVER_D` and `DRIVER_FLANGE_T` in `case/case.py`.

**How it goes in (no glue):** take the grille off the top (4 screws), drop the speaker into the round pocket face up
on a 1 mm foam ring, plug its 2-pin lead through the floor hole, and screw the grille back on. The grille presses the
frame onto the foam, which seals the box. To swap the speaker, undo 4 screws and unplug one plug.

### Brain, sound chip, power
| Part | Count | Notes |
|---|---|---|
| ESP32-WROOM-32 DevKitC, 38 pins | 1 | plugs into the main board's sockets |
| MAX98357A I2S amplifier board | 1 | plugs into the main board |
| 2.8" screen, 240 x 320 (ILI9341, or ST7789 touch) | 1 | glass and backlight can't be printed |
| DS3231 clock board (mini 5-pin) + coin cell | 1 | keeps the time when the power is off |
| **Battery version:** 18650 cell 3400 mAh, cell holder, USB-C charger + 5 V booster board | 1 each | |
| **Plug-in version:** round DC jack, 12 V 1 A adapter, 5 V step-down board, fuse, diode, capacitor | 1 each | see `POWER_OPTIONS.md` |
| Slide switch | 1 | on/off |

### Small parts that solder onto the two boards
| Part | Count | Board |
|---|---|---|
| MX-style mechanical switches | 3 | keypad |
| 6 x 6 mm tact switch, 9.5 mm tall | 1 | keypad |
| EC11 rotary encoder with push (6 mm grooved shaft; set SHAFT_TYPE = "D" in case.py for a D-shaft) | 1 | keypad |
| WS2812B 5050 LEDs | 4 | keypad |
| 1206 resistors 330 ohm, 3 x 10k; 10 uF capacitor; 1N4148W diode; GL5528 light sensor | 1 set | keypad |
| 2 x 19-pin female header, pin headers (1x5, 1x9, 1x4, 2x 2x6), 3-pin screw terminal | 1 set | main |
| 2 x 100k, 2 x 4.7k, 100 ohm resistors, 1000 uF 10 V capacitor | 1 set | main |

### Holding it together
| Part | Count |
|---|---|
| M3 x 35 mm screws (base + lid + body, into the body's corner posts) | 4 |
| M3 x 8 mm screws (4 for the grille, which also holds the speaker; 8 for the 2 radiator rings) | 12 |
| M3 heat-set inserts (4 corner posts, 4 grille, 8 radiator rings) | 16 |
| M2 x 6 self-tapping screws (main board 4, keypad board 2) | 6 |
| M3 x 8 self-tapping screws through the battery holder's own holes into the floor | 2 |
| JST-XH 2-pin plug + header (speaker plug on the amp) | 1 pair |
| Rubber feet | 4 |
| 12 female-female jumper wires (keypad cable), some 22 AWG wire, heat-shrink | 1 set |
| 1 mm foam tape: a ring under the speaker's rim and under each radiator frame (seals the box) | 1 strip |

## 4. Could move from "bought" onto the circuit board later
PCBWay can also **solder parts onto the boards for you** (their "PCB Assembly" service). With that, the ESP32 module,
the amplifier chip, the charger chips, the clock chip and all the tiny parts would come already soldered on one
main board, and the buy list would shrink to: speaker, 2 radiators, battery, screen, switches, screws.

| Now (module you plug in) | Later (chip soldered by PCBWay) |
|---|---|
| ESP32 DevKitC | ESP32-WROOM-32E module + USB-C port + USB chip on the board |
| MAX98357A board | MAX98357A chip |
| Charger + booster board | charger chip + booster chip + coil |
| DS3231 board | DS3231 chip + coin cell holder |

This costs more for one speaker (assembly setup, a solder stencil and the chips are paid per order), and the board
must be redesigned with the chips on it. It gets cheaper per speaker the more you make, so it suits a batch, like
the side hustle. I haven't checked PCBWay's assembly prices yet.

## Why not make your own speaker driver?
You can, and it's a good physics lesson, but it won't sound as good as a ฿60 bought one:
- A speaker is a **coil of wire in a magnet's field**. Music is a changing current; the current makes the coil push
  and pull against the magnet (the same force as an electric motor), and the coil moves the cone, which moves air.
- People do print a cone and frame and wind their own coil around a paper tube with thin enamelled wire, then glue in
  a neodymium magnet. The hard part is the **suspension**: the cone must move freely in and out but never sideways,
  or the coil rubs on the magnet and buzzes.
- A "PCB speaker" draws the coil as a copper spiral on a circuit board with magnets behind it. It works, but it is
  quiet and makes almost no bass, which is the opposite of what we want.
So the plan buys the driver and spends the effort on the box and the radiators, which is where the bass comes from.

## How the side radiators make bass (the JBL trick)
- The driver fires up through the top grille. Its back pushes on the ~345 ml of air sealed inside the speaker box.
- That air pressure pushes the two radiators on the left and right walls out and in. A radiator is like a speaker
  with no magnet: just a cone with a weight. The weight and the springiness of the air make it bounce best at one
  low note (the **tuning**), so it adds deep bass that the small driver can't make alone.
- Two radiators facing opposite ways push in opposite directions, so their shaking cancels and the speaker
  doesn't walk across the desk on loud bass.
- Rule of thumb: the radiators together should have at least the same cone area as the driver. Two 40 mm radiators
  give about 2 x 12.6 = 25 cm2 against about 21 cm2 for a 52 mm driver (outside sizes, a rough check).
- It only works if the box is **airtight**. Foam tape all round each radiator frame, hot glue on the wire hole.
- **YOUR TURN:** stick a small coin or a dab of blu-tack in the middle of one radiator and listen. More weight
  = lower bass note, but weaker. Both radiators should get the same weight.

The case has a round 34 mm hole in each side wall and a ring inside that centres the radiator's 40 mm frame.
If your radiators are a different size, change `RAD_D` and `RAD_OPEN_D` at the top of `case/case.py`.
