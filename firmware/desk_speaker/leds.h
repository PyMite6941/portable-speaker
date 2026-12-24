// ============================================================
//  leds.h - the glow under the keys (4 x WS2812B on the keypad board)
//    normal:   soft orange glow
//    key press: that key flashes white for a moment
//    alarm:    all keys pulse orange
//    lights off (Sound page / web page): dark, except the alarm pulse
// ============================================================
#pragma once
#include <Arduino.h>

namespace leds {
void begin();
void flash(int key);        // 0 = Vol-, 1 = Play, 2 = Vol+, 3 = Back
void loop();                // call often
}
