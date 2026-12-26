// ============================================================
//  backlight.h - screen brightness. The screen's LED pin is driven by PWM
//  (switching on and off 5000 times a second; the longer it's on, the brighter).
//  Auto mode reads a light sensor (LDR) so the screen dims in a dark bedroom.
// ============================================================
#pragma once
#include <Arduino.h>

namespace backlight {
void begin();
void loop();               // call often
int lightPercent();        // what the light sensor sees, 0 (dark) .. 100 (bright)
int dutyPercent();         // how bright the screen is right now
}
