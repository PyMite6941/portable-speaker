# Parts list (aim: under ฿2,000 with good parts)

For where each part comes from (buy, PCBWay or your printer), see `COMPONENTS.md`. The knob is now printed (`case/stl/knob.stl`), so there is no knob cap to buy.

This is the **battery version**. For the plug-in version (round DC jack, no battery), see `POWER_OPTIONS.md`:
it swaps 5 parts and comes out about ฿100 cheaper.

Prices were read from each shop's own page on 24 Dec 2026, or on **27 Dec 2026** where the line says so, unless the line says UNCHECKED.
Check stock and the total with shipping before you pay. Nothing is ordered until you say so, and you place every order yourself.

## Core electronics (checked)
| Part | Why | Shop | Price |
|---|---|---|---|
| ESP32-WROOM-32D DevKitC 38-pin, Type-C | Brain. Classic ESP32 = Bluetooth Classic audio (A2DP) | mcucity M4680-38TC | ฿195 |
| MAX98357A I2S amp, 3 W | Digital music -> speaker power | mcucity | ฿96 |
| Charger + 5 V booster, TP4056 + protection + MT3608 style, USB-C, 5 W | Charges the cell, makes 5 V | mcucity | ฿20 |
| Single 18650 holder | Holds the cell | mcucity | ฿8 |
| EC11 rotary encoder with push switch, 20 mm grooved ("plum") shaft, bare part | The knob (the printed knob fits this shaft) | mikroelec, ready to ship 27 Dec | ฿20 |
| **Speaker driver 2" (52 mm), 4 ohm, 5 W** | Bigger cone, more bass (docs/SOUND.md) | mikroelec | ฿60 |
| **4 x WS2812B 5050 LED (bare LEDs, not on round boards)** | Key lights, soldered on the keypad board | mcucity ฿1.25 each, ready to ship 27 Dec (the page doesn't say "bare" in words; it describes the SMD package) | ฿5 |
| **Panasonic NCR18650B 3400 mAh, protected** | Genuine cell with its own protection | mcucity (out of stock on 24 Dec) | ฿200 |
| **Subtotal** | | | **฿604** |

## Screen (pick one, docs/SCREEN_OPTIONS.md)
| Screen | Price |
|---|---|
| A. 2.8" ILI9341, 240 x 320, resistive touch (mcucity) | ฿260, checked |
| B. Waveshare 2.8" capacitive touch, ST7789, 240 x 320 (recommended) | US$16.99 on Waveshare's page (stored copy 21 Dec 2026), about ฿580 at my rough exchange estimate; shipping UNCHECKED |

## Keypad (mechanical keys)
| Part | Where | Price |
|---|---|---|
| MX-style switches, 10-pack (you use 3; spares for repairs) | Gateron 5-pin 10-pack ฿85 at Mercular, still out of stock on 27 Dec; the 4 electronics shops don't sell them, so Lazada/Shopee | ~฿85, UNCHECKED |
| 6 x 6 mm tact switch, 9.5 mm tall, 4 pins (Back key) | arduitronics, ready to ship 27 Dec | ฿2 |
| GL5528 light sensor | mcucity, ready to ship 27 Dec | ฿1.50 |
| Keypad board small parts, 1206 size: 330 ohm, 3 x 10k, 10 uF; 1N4148W diode (SOD-123) | any shop | ~฿20, UNCHECKED |

## Sound and power extras
| Part | Where | Price |
|---|---|---|
| **2 x passive radiator, 40 mm round** (one in each side wall, `COMPONENTS.md`) | none of the 4 electronics shops sells them; search Lazada/Shopee for "พาสซีฟ 40mm" (their pages can't be read from here). One overseas shop listed a 40 mm pair at €20.69 on 27 Dec, which is far more than they usually cost | ~฿80-160 for the pair, UNCHECKED |
| Slide switch, 3 pins (SS12F15) | mikroelec, ready to ship 27 Dec | ฿3 |
| 2 x 20-pin female header (cut each to 19 for the ESP32 sockets) | cybertice ฿8 each, ready to ship 27 Dec | ฿16 |
| Female-female jumper wires 10 cm, pack of 40 (you use 12 for the keypad cable) | cybertice, ready to ship 27 Dec | ฿22 |
| Other main board parts: pin headers (1x5, 1x9, 1x4, 2 x 2x6), 3-pin 3.5 mm screw terminal, 2 x 100k, 2 x 4.7k, 100 ohm, 1000 uF 10-16 V (12.5 mm tall max; mikroelec's ฿4 one was out of stock on 27 Dec), 22 AWG wire | any shop | ~฿50, UNCHECKED |
| DS3231 clock board, "for Raspberry Pi" mini type | mcucity "DS3231SN Real Time Clock Module for Raspberry Pi", ready to ship 27 Dec. The page doesn't say whether the coin cell is included or list the pin order: check both when it arrives | ฿70 |
| The 2 circuit boards (5 of each), see `ORDER_PCBWAY.md` | PCBWay | see the quote there |

## Assembly hardware (docs/ASSEMBLY.md)
| Part | Where | Price |
|---|---|---|
| 4 x M3 x 35 mm stainless round-head screws | arduitronics, 5 for ฿10 | ฿10, checked |
| 20 x M3 brass heat-set inserts, M3 x 4 x 4.5 mm (the build uses 16; 4 spares) | mikroelec ฿1.20 each, ready to ship 27 Dec | ฿24 |
| 8 x M3 x 8 mm screws (the 2 radiator rings) and 4 x M3 x 6 mm (grille + speaker; an 8 mm one hits plastic under its insert, `FIT_TEST.md`) | any shop | ~฿20, UNCHECKED |
| XH2.54 2-pin plug with 30 cm wires (speaker lead) | cybertice, ready to ship 27 Dec | ฿5 |
| Matching XH2.54 2-pin PCB header (solder on the amp) | any shop | ~฿2, UNCHECKED |
| 6 x M2 x 5 self-tapping screws (4 main board, 2 keypad; a 6 mm one nearly pokes through the lid), 4 rubber feet, 1 mm foam tape (speaker + radiator seals), tape, heat-shrink | any shop | ~฿100, UNCHECKED |
| Filament, about 241 g PLA (white, light grey, a little orange) | your printer | ~฿110-145, UNCHECKED |
| Shipping, about 3 orders | | ~฿120, UNCHECKED |

## Totals (my estimates add up the UNCHECKED lines)
| Build | Checked | Unchecked | Total |
|---|---|---|---|
| **With screen A** (cheapest good build) | about ฿1,018 | about ฿580-690 | **about ฿1,600-1,700** |
| **With screen B** (nicest screen) | about ฿758 | about ฿1,260-1,370 (incl. ~฿580 screen + ~฿100 extra shipping) | **about ฿2,020-2,130**, depending on Waveshare's shipping |

Checked on 27 Dec: 11 more parts, about ฿170 together. The biggest unknowns left are the 2 radiators,
the MX switches, filament and shipping. The PCBWay boards are not in these totals (`ORDER_PCBWAY.md`).

Screen A stays well under ฿2,000. Screen B lands right at the line, so it depends on the real shipping price.
To bring B under ฿2,000: use a genuine unprotected cell instead (the charger board already has protection; about
฿65-100, saves ฿100-135), or buy 3 single switches instead of a 10-pack. Or start with screen A and upgrade later:
no rewiring except the touch pins.

Links:
https://www.mikroelec.com/product/2908/ec11-20-pulse-plum-shaft-encoder
https://www.mcucity.com/product/2837/ws2812b-light-emitting-diode-5050rgb-magic-color-led-lamp-beads-built-in-driver-ic-programmable-patc
https://www.mcucity.com/product/2741/ds3231sn-real-time-clock-module-for-raspberry-pi
https://www.mcucity.com/product/520/ldr-5528-gl5528-photoresistor-%E0%B8%95%E0%B8%B1%E0%B8%A7%E0%B8%95%E0%B9%89%E0%B8%B2%E0%B8%99%E0%B8%97%E0%B8%B2%E0%B8%99%E0%B8%9B%E0%B8%A3%E0%B8%B1%E0%B8%9A%E0%B8%84%E0%B9%88%E0%B8%B2%E0%B8%95%E0%B8%B2%E0%B8%A1%E0%B9%81%E0%B8%AA%E0%B8%87
https://www.cybertice.com/product/533/pin-header-1x20pin-2-54mm-20p-female-connector-%E0%B8%AA%E0%B8%B5%E0%B8%94%E0%B8%B3
https://www.cybertice.com/product/2548/xh2-54-cable-connector-2-54mm-2p-%E0%B8%82%E0%B8%B1%E0%B9%89%E0%B8%A7%E0%B8%95%E0%B9%88%E0%B8%AD%E0%B8%84%E0%B8%AD%E0%B8%99%E0%B9%80%E0%B8%99%E0%B9%87%E0%B8%81%E0%B9%80%E0%B8%95%E0%B8%AD%E0%B8%A3%E0%B9%8C-%E0%B8%95%E0%B8%B1%E0%B8%A7%E0%B8%9C%E0%B8%B9%E0%B9%89%E0%B8%9E%E0%B8%A3%E0%B9%89%E0%B8%AD%E0%B8%A1%E0%B8%AA%E0%B8%B2%E0%B8%A2%E0%B9%84%E0%B8%9F%E0%B8%A2%E0%B8%B2%E0%B8%A7-30cm
https://cybertice.com/product/928/%E0%B8%AA%E0%B8%B2%E0%B8%A2%E0%B9%84%E0%B8%9F-%E0%B8%88%E0%B8%B1%E0%B8%A1%E0%B9%80%E0%B8%9B%E0%B8%AD%E0%B8%A3%E0%B9%8C-%E0%B9%80%E0%B8%A1%E0%B8%B5%E0%B8%A2-%E0%B9%80%E0%B8%A1%E0%B8%B5%E0%B8%A2-%E0%B8%A2%E0%B8%B2%E0%B8%A710cm-%E0%B8%88%E0%B8%B3%E0%B8%99%E0%B8%A7%E0%B8%99-40-%E0%B9%80%E0%B8%AA%E0%B9%89%E0%B8%99-jumper-wire
https://www.arduitronics.com/product/4772/tact-switch-6x6x9-5mm-%E0%B9%84%E0%B8%A1%E0%B9%82%E0%B8%84%E0%B8%A3%E0%B8%AA%E0%B8%A7%E0%B8%B4%E0%B8%95%E0%B8%8A%E0%B9%8C-%E0%B8%81%E0%B8%94%E0%B8%95%E0%B8%B4%E0%B8%94%E0%B8%9B%E0%B8%A5%E0%B9%88%E0%B8%AD%E0%B8%A2%E0%B8%94%E0%B8%B1%E0%B8%9A-%E0%B8%AB%E0%B8%B1%E0%B8%A7%E0%B8%81%E0%B8%A5%E0%B8%A1
https://www.mikroelec.com/product/395/%E0%B8%AA%E0%B8%A7%E0%B8%B4%E0%B8%95%E0%B8%8A%E0%B9%8C%E0%B8%AA%E0%B9%84%E0%B8%A5%E0%B8%94%E0%B9%8C-%E0%B8%AA%E0%B8%A7%E0%B8%B4%E0%B8%95%E0%B8%8A%E0%B9%8C%E0%B9%80%E0%B8%A5%E0%B8%B7%E0%B9%88%E0%B8%AD%E0%B8%99-2-%E0%B8%97%E0%B8%B2%E0%B8%87-3%E0%B8%82%E0%B8%B2-%E0%B8%AA%E0%B8%A7%E0%B8%B4%E0%B8%95%E0%B8%8A%E0%B9%8C%E0%B9%80%E0%B8%9B%E0%B8%B4%E0%B8%94%E0%B8%9B%E0%B8%B4%E0%B8%94-%E0%B8%84%E0%B8%B1%E0%B8%99%E0%B9%82%E0%B8%A2%E0%B8%81%E0%B8%A2%E0%B8%B2%E0%B8%A76mm-3pin-1p2t-ss12f15vg6-slide-switch-2-po-2
https://www.mikroelec.com/product/1880/%E0%B8%99%E0%B9%87%E0%B8%AD%E0%B8%95%E0%B8%9D%E0%B8%B1%E0%B8%87-m344-5-mm-brass-hot-melt-insert-nuts-%E0%B8%AB%E0%B8%B1%E0%B8%A7%E0%B8%99%E0%B9%87%E0%B8%AD%E0%B8%95%E0%B9%81%E0%B8%9A%E0%B8%9A%E0%B8%9D%E0%B8%B1%E0%B8%87-m3x4x4-5mm-%E0%B8%97%E0%B8%AD%E0%B8%87%E0%B9%80%E0%B8%AB%E0%B8%A5%E0%B8%B7%E0%B8%AD%E0%B8%87
https://www.mcucity.com/product/3434/38pin-esp32-devkitc-core-board-wifi-bluetooth-development-board
https://www.mcucity.com/product/3793/max98357-max98357a-i2s-3w-class-d-amplifier-breakout-interface-i2s-dac-decoder-audio
https://www.mcucity.com/product/2949/2-8-spi-tft-lcd-module-display-touch-panel-screen-ili9341
https://www.mcucity.com/product/4426/lithium-li-ion-18650-mt3608-3-7v-4-2v-battery-charger-board-dc-dc-step-up-boost-module-tp4056bmsry22
https://www.mcucity.com/product/733
https://www.ortech-online.com/product/26
https://www.mikroelec.com/product/2743/speaker-4ohm-5w-2inch-red
https://www.mcucity.com/product/3268/4-pin-ws2812b-1%E0%B8%8A%E0%B8%B4%E0%B9%89%E0%B8%99-lamp-bead-with-solder-plate-5v-5050-rgb-ws2811-built-in-ic-full-color-smd-led
https://www.mcucity.com/product/928/%E0%B8%82%E0%B8%AD%E0%B8%87%E0%B9%81%E0%B8%97%E0%B9%89-panasonic-ncr18650b-protected-3400mah-3-7v-18650-lithium-battery-%E0%B8%9E%E0%B8%A3%E0%B9%89%E0%B8%AD%E0%B8%A1%E0%B8%A7%E0%B8%87%E0%B8%88%E0%B8%A3%E0%B8%9B%E0%B9%89%E0%B8%AD%E0%B8%87%E0%B8%81%E0%B8%B1%E0%B8%991%E0%B8%8A%E0%B8%B4%E0%B9%89%E0%B8%99-%E0%B8%81%E0%B9%89%E0%B8%AD%E0%B8%99
https://www.mercular.com/gateron-switch-5-pin-10-pieces
https://www.arduitronics.com/product/2743/%E0%B8%AA%E0%B8%81%E0%B8%A3%E0%B8%B9-%E0%B8%AB%E0%B8%B1%E0%B8%A7%E0%B8%81%E0%B8%A5%E0%B8%A1-%E0%B9%80%E0%B8%81%E0%B8%A5%E0%B8%B5%E0%B8%A2%E0%B8%A7-%E0%B9%81%E0%B8%89%E0%B8%81-stainless-steel-cross-head-screw-m3-35mm-5-%E0%B8%95%E0%B8%B1%E0%B8%A7

## Power check
- Booster is rated 5 W. The amp can pull up to about 3 W at full volume, the ESP32 + screen about 1-1.5 W,
  and the 4 key lights at the default low brightness well under 0.1 W. The firmware caps the volume a little below max.
  If it still cuts out on loud bass, swap to cybertice's 2 A charger/booster (฿40, micro-USB): https://www.cybertice.com/product/1636
- Playtime estimate (mine, not measured): 3400 mAh cell, about 5-8 hours at medium volume. Charging about 3.5 hours at 1 A.
