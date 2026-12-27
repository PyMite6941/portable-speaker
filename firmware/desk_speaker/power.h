// ============================================================
//  power.h - saves power: dims and switches off the screen, turns the key lights off with it,
//  runs the CPU slower, reads the battery, and (battery version) goes to deep sleep when unused.
//  The decisions are in power_logic.* (tested on your computer).
// ============================================================
#pragma once
#include <Arduino.h>
#include "power_logic.h"

namespace power {
void begin();
void loop();                 // call often from loop()
void noteActivity();         // a key or the knob was used
bool screenIsOff();          // true while the screen is dark (the first knob/Back press only wakes it)
int screenLevel();           // 100, 25 or 0: backlight.cpp multiplies its brightness by this
int batteryMv();             // 0 on the plug-in version
int batteryPct();
}
