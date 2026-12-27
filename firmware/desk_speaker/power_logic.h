// ============================================================
//  power_logic.h - the decisions that save power, in plain C++ so they can be
//  tested on your computer (../tests/test_power.cpp). power.cpp does the ESP32 parts.
//
//  Where the power goes (estimates, see docs/POWER.md):
//    screen light   ~60-80 mA  -> dim it after 30 s, switch it off after 2 min when no music plays
//    ESP32 radio    ~100 mA    -> run the CPU at 160 MHz instead of 240, Wi-Fi in modem sleep
//    amp + speaker  depends on volume: nothing we can save without making it quieter
//    key lights     a few mA   -> off while the screen is off
//  Battery version only: with nothing playing, no phone connected and no key pressed for
//  20 minutes, the speaker goes to deep sleep. The Play key wakes it, and so does the next alarm.
// ============================================================
#pragma once
#include <cstdint>

namespace power {

enum Screen { SCREEN_ON, SCREEN_DIM, SCREEN_OFF };

struct Settings {
  uint32_t dimAfterMs = 30000;          // 0 = never dim
  uint32_t screenOffAfterMs = 120000;   // 0 = never switch off (only when no music is playing)
  uint32_t autoOffAfterMs = 20 * 60000; // 0 = never (the plug-in version uses 0)
  int lowBatteryMv = 3500;              // warn: about 10% left
  int emptyBatteryMv = 3300;            // switch off to protect the cell
};

struct Inputs {
  uint32_t idleMs = 0;      // time since the last key or knob
  bool playing = false;     // music playing from a phone
  bool connected = false;   // a phone is connected
  bool ringing = false;     // an alarm or a chime is sounding
  bool popup = false;       // a pop-up (reminder, message) is on the screen
  bool snoozed = false;     // an alarm is snoozed and will ring again soon
  bool battery = true;      // battery version?
  int batteryMv = 0;        // cell voltage, 0 = unknown
  int secondsToWake = -1;   // next alarm or reminder, -1 = none
};

Screen screenState(const Inputs& in, const Settings& s);
int screenPercent(Screen st);              // how much of the normal brightness: 100, 25 or 0
bool shouldSleep(const Inputs& in, const Settings& s);
bool batteryLow(int mv, const Settings& s);
int batteryPercent(int mv);                // Li-ion voltage -> rough percent (0 when unknown)
// Deep sleep timer: wake 60 s before the next alarm/reminder. 0 = no timer (only the Play key wakes it).
uint64_t wakeTimerSeconds(int secondsToWake);

}  // namespace power
