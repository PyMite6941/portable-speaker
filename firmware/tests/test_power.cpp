// Tests for power_logic.cpp. Run on your computer:
//   g++ -std=c++17 -Wall -Wextra -I../desk_speaker test_power.cpp ../desk_speaker/power_logic.cpp -o test_power && ./test_power
#include "power_logic.h"
#include <cstdio>

static int fails = 0, passes = 0;
#define CHECK(cond) do { if (cond) passes++; else { fails++; std::printf("FAIL line %d: %s\n", __LINE__, #cond); } } while (0)

int main() {
  using namespace power;
  Settings s;
  Inputs in;

  // screen: on, then dim, then off when nothing plays
  in.idleMs = 1000;            CHECK(screenState(in, s) == SCREEN_ON);
  in.idleMs = 31000;           CHECK(screenState(in, s) == SCREEN_DIM);
  in.idleMs = 121000;          CHECK(screenState(in, s) == SCREEN_OFF);
  in.playing = true;           CHECK(screenState(in, s) == SCREEN_DIM);    // music: dim but never dark
  in.playing = false; in.ringing = true;  CHECK(screenState(in, s) == SCREEN_ON);
  in.ringing = false; in.popup = true;    CHECK(screenState(in, s) == SCREEN_ON);
  in.popup = false;
  CHECK(screenPercent(SCREEN_ON) == 100 && screenPercent(SCREEN_DIM) == 25 && screenPercent(SCREEN_OFF) == 0);

  // auto-off (battery version)
  Inputs b; b.battery = true; b.batteryMv = 3900;
  b.idleMs = 19 * 60000;       CHECK(!shouldSleep(b, s));
  b.idleMs = 21 * 60000;       CHECK(shouldSleep(b, s));
  b.connected = true;          CHECK(!shouldSleep(b, s));                   // phone connected: stay on
  b.connected = false; b.playing = true;  CHECK(!shouldSleep(b, s));
  b.playing = false; b.snoozed = true;    CHECK(!shouldSleep(b, s));
  b.snoozed = false; b.secondsToWake = 90; CHECK(!shouldSleep(b, s));       // alarm in 90 s
  b.secondsToWake = 3600;      CHECK(shouldSleep(b, s));
  b.idleMs = 5000; b.playing = true; b.batteryMv = 3250; CHECK(shouldSleep(b, s));   // empty cell: always
  Settings never = s; never.autoOffAfterMs = 0;
  b.batteryMv = 3900; b.playing = false; b.idleMs = 99 * 60000; CHECK(!shouldSleep(b, never));

  // plug-in version never sleeps by itself
  Inputs d; d.battery = false; d.idleMs = 99 * 60000; CHECK(!shouldSleep(d, s));

  // battery level
  CHECK(batteryPercent(4250) == 100);
  CHECK(batteryPercent(4200) == 100);
  CHECK(batteryPercent(3800) == 50);
  CHECK(batteryPercent(3850) == 57);    // halfway between 50 and 64
  CHECK(batteryPercent(3300) == 0);
  CHECK(batteryPercent(3000) == 0);
  CHECK(batteryPercent(0) == 0);
  CHECK(batteryLow(3450, s) && !batteryLow(3600, s) && !batteryLow(0, s));

  // wake timer
  CHECK(wakeTimerSeconds(-1) == 0);
  CHECK(wakeTimerSeconds(3600) == 3540);
  CHECK(wakeTimerSeconds(70) == 30);

  std::printf("%d passed, %d failed\n", passes, fails);
  return fails ? 1 : 0;
}
