// ============================================================
//  rtc.h - the DS3231 clock chip (I2C). It has its own coin cell, so the speaker
//  knows the time after a power cut or without Wi-Fi, and alarms still ring.
// ============================================================
#pragma once
#include <Arduino.h>

namespace rtc {
bool begin();                 // starts I2C; true if the chip answers
bool present();
bool restoreSystemTime();     // chip -> ESP32 clock (at power-on). False if the chip has no good time
void saveSystemTime();        // ESP32 clock -> chip (after the internet time arrives)
void loop();                  // writes the internet time to the chip when it arrives
}
