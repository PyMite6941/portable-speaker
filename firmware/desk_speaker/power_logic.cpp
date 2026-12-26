#include "power_logic.h"

namespace power {

Screen screenState(const Inputs& in, const Settings& s) {
  if (in.ringing || in.popup) return SCREEN_ON;            // alarms and reminders must be seen
  if (s.screenOffAfterMs && !in.playing && in.idleMs >= s.screenOffAfterMs) return SCREEN_OFF;
  if (s.dimAfterMs && in.idleMs >= s.dimAfterMs) return SCREEN_DIM;
  return SCREEN_ON;
}

int screenPercent(Screen st) {
  switch (st) {
    case SCREEN_ON: return 100;
    case SCREEN_DIM: return 25;
    default: return 0;
  }
}

bool batteryLow(int mv, const Settings& s) { return mv > 0 && mv < s.lowBatteryMv; }

bool shouldSleep(const Inputs& in, const Settings& s) {
  if (!in.battery) return false;                            // plug-in version never sleeps by itself
  if (in.batteryMv > 0 && in.batteryMv < s.emptyBatteryMv) return true;   // protect the cell, even mid-song
  if (!s.autoOffAfterMs) return false;
  if (in.ringing || in.popup || in.snoozed || in.playing || in.connected) return false;
  if (in.secondsToWake >= 0 && in.secondsToWake < 120) return false;      // an alarm is about to ring
  return in.idleMs >= s.autoOffAfterMs;
}

int batteryPercent(int mv) {
  // A Li-ion cell's voltage drops slowly in the middle and fast at both ends, so a straight line lies.
  // This table is typical for an 18650 at a small load (from common discharge curves, not measured here).
  static const int table[][2] = {{4200, 100}, {4100, 90}, {4000, 78}, {3900, 64}, {3800, 50},
                                 {3700, 33}, {3600, 18}, {3500, 9}, {3400, 4}, {3300, 0}};
  const int n = sizeof(table) / sizeof(table[0]);
  if (mv <= 0) return 0;
  if (mv >= table[0][0]) return 100;
  for (int i = 1; i < n; i++) {
    if (mv >= table[i][0]) {      // between row i-1 and row i: draw a straight line between them
      int v0 = table[i][0], p0 = table[i][1], v1 = table[i - 1][0], p1 = table[i - 1][1];
      return p0 + (mv - v0) * (p1 - p0) / (v1 - v0);
    }
  }
  return 0;
}

uint64_t wakeTimerSeconds(int secondsToWake) {
  if (secondsToWake < 0) return 0;
  int s = secondsToWake - 60;
  return s < 30 ? 30 : (uint64_t)s;
}

}  // namespace power
