# Power: where it comes from, where it goes, and how the speaker saves it

## How the speaker gets its power (both versions)
```
 Battery version:  18650 cell -> charger + 5 V booster --+
                                                         +--> main board J2 "5V" --+--> ESP32 (its own 3.3 V regulator)
 Plug-in version:  DC jack -> fuse -> diode -> step-down +                         +--> amp VIN --> speaker plug --> speaker
                                                                                   +--> screen, key lights, clock chip
```
- Everything inside runs from one **5 V rail** on the main board. The amp takes its power straight from that rail,
  and the music (as I2S numbers) from the ESP32.
- **The speaker connects to the amp, never straight to the 5 V rail.** The amp's two outputs (+ and -) both swing up
  and down ("bridge-tied"), so neither speaker wire is ground. Never join a speaker wire to GND.
- **Speaker plug:** solder the screw terminal that comes with the amp board (or a 2-pin JST-XH header) onto its + and -
  pads, and put the matching 2-pin plug on the speaker's wires. Then the body (with the speaker inside) lifts off the
  base after one unplug, and no wire has to be cut or desoldered.

## Where the power goes (estimates, not measured on a real build yet)
| Part | Full power | What the firmware does now |
|---|---|---|
| ESP32 with Bluetooth audio | about 0.45 W at 240 MHz | runs at **160 MHz**: about 0.35-0.4 W, still plenty for Bluetooth + bass/treble |
| Screen light | about 0.3 W | **dims to a quarter after 30 s**, **switches off after 2 min** when no music plays |
| Screen chip, clock chip, regulators | about 0.1 W | always on while the speaker is on |
| Key lights (4) | under 0.05 W at the default level | **off while the screen is off** |
| Amp + speaker | 0.1 W quiet, about 0.4 W medium, up to ~3 W on loud bass | can't be saved without making it quieter |
| Wi-Fi | about 0.1-0.3 W while connected | modem sleep (it was already on) |

Medium-volume listening now takes about **1 W** from the cell instead of about 1.5 W before.

## Battery version
| | Estimate |
|---|---|
| Music at medium volume | **about 8-10 hours** (12 Wh cell, about 1.1 W with booster losses) |
| Phone connected, paused, screen off | about 20 hours |
| **Auto-off (deep sleep)** after 20 min with no music, no phone and no key | about 6-9 days before the cell is empty: the DevKit's USB chip, the booster and the key lights still draw about 15-25 mA |
| Slide switch off | nothing: use this when you put it away |
| Peak draw from the cell | about 1.1 A on the loudest bass: fine for an NCR18650B (rated far higher) |
| Booster load | about 3.5 W peak out of 5 W, so the volume cap of 110/127 still leaves room |

**Auto-off rules** (`power_logic.cpp`, tested in `firmware/tests/test_power.cpp`):
- It sleeps only when nothing plays, no phone is connected, no alarm is ringing or snoozed, and no key was pressed
  for 20 minutes (`AUTO_OFF_MIN` in `config.h`, 0 = never).
- It **never sleeps through an alarm**: it sets a timer to wake 1 minute before the next alarm or reminder,
  reads the time back from the clock chip, and rings as usual.
- **Press Play** to wake it. It starts up like after a power-on, and your phone reconnects by itself.
- When the cell drops to **3.5 V** (about 10% left) a pop-up says so. At **3.3 V** it goes to sleep even mid-song,
  to protect the cell. Charge it and press Play.

## Plug-in version
| | Estimate |
|---|---|
| Music at medium volume | about 1.2 W (the step-down loses about 15%) = **0.1 A at 12 V** |
| Idle, screen off | about 0.6 W |
| Loudest bass | about 4.5 W = 0.4 A at 12 V, so even a **12 V 0.5 A** adapter is enough (the parts list's 1 A has room to spare) |
| Running cost if it sits on the desk all year | 0.6 W x 24 h x 365 days ≈ 5 kWh, roughly ฿20-30 a year at Thai home rates (my estimate) |

The plug-in version never auto-offs (it's a clock), but the screen still dims and switches off.

## YOUR TURN
1. Measure it: put a USB power meter (about ฿100-200) between the charger and the speaker, or a multimeter in series
   with the 5 V wire. Write your numbers into the tables above.
2. Change `SCREEN_OFF_AFTER_S` to 30 and see how much longer the battery lasts.
3. Harder: the DevKit board wastes power in deep sleep. Look up which chip on it is the USB-serial chip and why it
   draws current even when the ESP32 sleeps. (That's one reason real products put the bare ESP32 module on their
   own board.)
