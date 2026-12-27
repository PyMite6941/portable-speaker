# Two versions: battery or plug-in

Both versions use the same screen, keypad, speaker, firmware and case body. Only the power parts and the base tray differ.

| | **Battery version** | **Plug-in version** |
|---|---|---|
| Power comes from | 1 x 18650 lithium cell, charged by USB-C | A wall adapter with a round DC plug |
| Schematic | `hardware/kicad/speaker.kicad_sch` | `hardware/kicad/speaker_dc.kicad_sch` |
| Base tray to print | `case/stl/base.stl` | `case/stl/base_dc.stl` (round jack hole instead of USB-C) |
| Firmware setting | default | un-comment `#define POWER_DC` in `config.h` |

## Ratings (what goes on the label under the base)

### Battery version
| Rating | Value | Why |
|---|---|---|
| Battery | Li-ion 18650, 3.6 V nominal, 3400 mAh, about 12 Wh | Panasonic NCR18650B (protected) |
| Charging input | **USB-C, 5 V ⎓ 1 A** | the TP4056 charger charges at 1 A; any phone charger works |
| Charge time | about 4 hours from empty (estimate) | 3.4 Ah at 1 A, plus the slow top-off at the end |
| Internal power | 5 V, up to 1 A (5 W booster) | that's why the firmware caps the volume at 110 of 127 |
| Play time | about 8-10 hours at medium volume, less with Wi-Fi extender on (estimate, not measured) | about 1.1 W average draw from a 12 Wh cell, with the power saving in `POWER.md` |
| Auto-off | deep sleep after 20 min unused; Play key or the next alarm wakes it | `POWER.md` |
| Sound | up to about 3 W into 4 ohm | MAX98357A at 5 V |

### Plug-in version
| Rating | Value | Why |
|---|---|---|
| Input | **9-12 V ⎓ 1 A, centre positive, 5.5 x 2.1 mm plug** | the most common round plug in Thailand (routers, CCTV, LED strips) |
| Works with | 7.5 V to 24 V adapters | the MP1584 step-down takes up to 28 V; below about 7.5 V it can't make a steady 5 V |
| Power use | about 1.2 W normally, about 0.6 W idle with the screen off, up to about 4.5 W on loud bass | at 12 V that is about 0.1 A normal, 0.4 A peak, so a 12 V 0.5 A adapter is enough and a 1 A one has room to spare (`POWER.md`) |
| Protection | 1.1 A resettable fuse (PTC) + reverse-polarity diode (SS34) | a short or a wrong-way adapter can't damage anything |
| Internal power | 5.1 V, up to 3 A (step-down) | strong enough for full volume, so `VOLUME_MAX` is 127 |
| Sound | up to about 3 W into 4 ohm | same amp |

**Why not a 5 V plug-in?** 5 V and 12 V adapters often use the same round plug. If the speaker only took 5 V, plugging
in a 12 V adapter by mistake would destroy the ESP32. With the step-down, any 7.5-24 V adapter is safe, and the
diode blocks an adapter that is wired the other way round.

## How they rate against each other (my scores, 5 = best)
| | Battery | Plug-in | Note |
|---|---|---|---|
| Cost | 4 | **5** | plug-in is about ฿100 cheaper, even with the adapter |
| Portable | **5** | 1 | the whole point of the battery |
| Loudest volume | 4 | **5** | plug-in has power to spare, so full volume is allowed |
| Never runs out | 3 | **5** | |
| Safety | 4 | **5** | no lithium cell inside; still treat the mains adapter with care |
| Easy to build | 4 | **5** | fewer parts, no cell to handle |
| Works as an alarm clock | 4 | **5** | the alarm still rings after a long night; battery must be charged |
| **Total** | **28** | **31** | |

**My pick:** if it lives on your desk as a clock and speaker, build the **plug-in version**. If you want to carry it
around, build the **battery version**. You can build the plug-in one first: switching later means reprinting only the
base tray (62 g) and swapping the power parts.

## Plug-in parts (prices read 24 Dec 2026 unless UNCHECKED)
| Part | Shop | Price |
|---|---|---|
| DC-022 panel jack, 5.5 x 2.1 mm | arduitronics (in stock) | ฿9 |
| MP1584EN step-down, 4.5-28 V in, adjustable, 3 A | cybertice (in stock) | ฿30 |
| Adapter 12 V 1 A, centre positive, 5.5 x 2.5 mm plug with 2.1 mm insert included | arduitronics (in stock) | ฿75 |
| PTC resettable fuse 1.1 A, SS34 diode, 100 uF 25 V capacitor | any shop | ~฿15, UNCHECKED |

Not needed in the plug-in version: 18650 cell (฿200), holder (฿8), charger/booster (฿20), 2 x 100 kOhm.
That makes the plug-in version **about ฿1,500 with screen A, about ฿1,920 with screen B** (my estimate, see `PARTS.md`).

Links:
https://www.arduitronics.com/product/2438/dc-022-power-outlet-dc-block-5-5-x-2-1mm-power-female-socket
https://www.cybertice.com/product/748/mp1584en-mini-dc-step-down-0-8-20v-3a-%E0%B9%82%E0%B8%A1%E0%B8%94%E0%B8%B9%E0%B8%A5%E0%B9%81%E0%B8%9B%E0%B8%A5%E0%B8%87%E0%B9%84%E0%B8%9F%E0%B8%88%E0%B8%B2%E0%B8%81-4-5-28v-%E0%B9%80%E0%B8%9B%E0%B9%87%E0%B8%99-0-8-20v-%E0%B9%81%E0%B8%9A%E0%B8%9A%E0%B8%9B%E0%B8%A3%E0%B8%B1%E0%B8%9A%E0%B8%84%E0%B9%88%E0%B8%B2%E0%B9%84%E0%B8%94%E0%B9%89
https://www.arduitronics.com/product/1145/power-adapter-12v-1a

## Plug-in wiring
```
12 V adapter -> DC jack (centre = +)
  + -> F1 PTC fuse -> D2 SS34 (stripe towards the step-down) -> C3 100 uF -> step-down IN+
  - -> GND                                                              step-down IN- -> GND
step-down OUT+ (set to 5.1 V with a multimeter BEFORE connecting anything) -> slide switch -> 5V rail
5V rail -> ESP32 5V pin, amp VIN, screen VCC, keypad cable wire 3, 1000 uF capacitor (same as the battery version)
```
The ESP32's GPIO 36 (battery sense) is left unused, and the Info page shows "Plug-in power" instead of a battery level.

## Safety for the plug-in version
- Use an adapter with a safety mark (TIS/มอก. in Thailand) from a real shop. Never open the adapter.
- Check the polarity symbol on the adapter: centre positive looks like `-(•+` with the + on the dot.
- The step-down gets warm at full volume: leave a little air around it, don't wrap it in tape.
- Set the step-down to 5.1 V before you connect it. A new MP1584 can come set to any voltage.
