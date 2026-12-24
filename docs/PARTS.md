# Parts list (target: under ฿1,200 total)

Prices were read from each shop's own page on 24 Dec 2026 unless the line says UNCHECKED.
Check stock before you pay. Nothing is ordered until you say so, and you place every order yourself.

## Checked prices (read from the shop page, 24 Dec 2026)
| Part | Why | Shop | Price |
|---|---|---|---|
| ESP32-WROOM-32D DevKitC 38-pin, Type-C | Brain. Classic ESP32 has Bluetooth Classic audio (A2DP); your ESP32-C3 does not | mcucity, item M4680-38TC | ฿195 |
| MAX98357A I2S amp, 3 W | Turns the digital music into speaker power | mcucity | ฿96 |
| 2.8" SPI colour screen, ILI9341, 240x320, touch + SD slot, board 86 x 50 mm | The screen. Touch and SD are extras you can use later | mcucity | ฿260 |
| Charger + 5 V booster board, TP4056 + protection + MT3608 style, USB-C, 5 W | Charges the cell and makes 5 V | mcucity | ฿20 |
| Single 18650 holder | Holds the cell | mcucity | ฿8 |
| Speaker driver 40 mm, 4 ohm, 3 W | Makes the sound | cybertice | ฿30 |
| Rotary encoder KY-040 (knob with push) | The knob | O.R. Technology (ortech-online) | ฿35 (flash sale) |
| 4 x tact switch 12 x 12 mm | 3 keys + Back (printed keycaps go on top) | arduitronics (most shops have them) | ฿20 |
| **Subtotal (checked)** | | | **฿664** |

Links:
https://www.mcucity.com/product/3434/38pin-esp32-devkitc-core-board-wifi-bluetooth-development-board
https://www.mcucity.com/product/3793/max98357-max98357a-i2s-3w-class-d-amplifier-breakout-interface-i2s-dac-decoder-audio
https://www.mcucity.com/product/2949/2-8-spi-tft-lcd-module-display-touch-panel-screen-ili9341
https://www.mcucity.com/product/4426/lithium-li-ion-18650-mt3608-3-7v-4-2v-battery-charger-board-dc-dc-step-up-boost-module-tp4056bmsry22
https://www.mcucity.com/product/733
https://www.cybertice.com/product/1688
https://www.ortech-online.com/product/26
https://www.arduitronics.com/product/2641

## UNCHECKED prices (my estimates)
| Part | Where to look | Estimate |
|---|---|---|
| 18650 cell, 2600 mAh | O.R. Technology lists 65-215 baht for its 18650 range; the single 2600 mAh price didn't show | ~฿65 |
| Passive radiator, about 40 x 60 mm or 58 x 70 mm | Lazada/Shopee ("passive radiator") | ~฿60 |
| Metal knob cap for the encoder shaft (6 mm D-shaft) | Lazada/Shopee | ~฿30 |
| Small slide switch (power) | any shop | ~฿5 |
| Perfboard, jumper wire, pin headers, 2 x 100 kOhm resistors, 1000 uF 10 V capacitor | any shop | ~฿60 |
| Shipping, if you split it over 2 orders (mcucity + Lazada) | | ~฿80 |
| **Subtotal (unchecked)** | | **~฿300** |

## Total
Checked ฿664 + unchecked ~฿300 = **about ฿964 before the case.**
That leaves about ฿230 for the case.

## Case: Matt prints it himself (decided 24 Dec 2026)
Filament for about 150-200 g of PLA, roughly ฿80-100 (UNCHECKED). **Total: about ฿1,050-1,060, under ฿1,200.**

## Other case options (for reference)
- Printed on a printer you can use (home, school, a friend): about 150-200 g of PLA, roughly ฿80-100 of filament (UNCHECKED). Total about ฿1,060. Under budget.
- A local Thai print shop: UNCHECKED; must come in under ~฿230 to stay under budget.
- JLC3DP (what you used for the watch): a box this size plus shipping is likely well over ฿230 (UNCHECKED, no quote yet). That would put the total over ฿1,200.

## Ways to save more if needed
- Buy the speaker, encoder and switches at mcucity too, so it is one shop and one shipping fee (mcucity prices not checked for those).
- Skip the passive radiator (-฿60): less bass, but it still works.
- Use the 1.3" screen from the watch list (cybertice ~฿180, -฿80): much smaller than you want, so not recommended.

## Power check
- Booster is rated 5 W. The amp can pull up to about 3 W at full volume, and the ESP32 + screen about 1-1.5 W.
  That is close to the limit, so the firmware caps the volume a little below max. If it still cuts out on loud bass,
  swap to cybertice's 2 A charger/booster (฿40, micro-USB, 69 x 32 mm): https://www.cybertice.com/product/1636
- Playtime estimate (mine, not measured): 2600 mAh cell, about 4-6 hours at medium volume. Charging about 3 hours at 1 A.
