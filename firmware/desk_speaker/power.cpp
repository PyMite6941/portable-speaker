#include "power.h"
#include "config.h"
#include "app.h"
#include "audio_ctrl.h"
#include "schedule.h"
#include <esp_sleep.h>
#include <driver/rtc_io.h>
#include <time.h>

namespace power {

static Settings settings;
static uint32_t lastActivityMs = 0;
static uint32_t lastCheckMs = 0;
static Screen state = SCREEN_ON;
static int mvSmooth = 0;
static bool warned = false;

static int readBatteryMv() {
#if defined(POWER_BATTERY)
  int mv = analogReadMilliVolts(PIN_BATT) * 2;      // 100k / 100k divider halves the cell voltage
  return mv;
#else
  return 0;
#endif
}

static int secondsToNextWake() {                    // next alarm or reminder, -1 = none
  if (!timeValid()) return -1;
  time_t now = time(nullptr);
  struct tm t;
  localtime_r(&now, &t);
  int best = -1;
  int minutes = sched::minutesUntilNextAlarm(app.sched, t, nullptr);
  if (minutes >= 0) best = minutes * 60 - t.tm_sec;
  for (const auto& r : app.sched.reminders) {
    if (r.done || r.at <= now) continue;
    int s = (int)(r.at - now);
    if (best < 0 || s < best) best = s;
  }
  return best;
}

static Inputs gather() {
  Inputs in;
  audio::NowPlaying np = audio::snapshot();
  in.idleMs = millis() - lastActivityMs;
  in.playing = np.playing;
  in.connected = np.connected;
  in.ringing = app.ringingAlarm >= 0 || audio::toneActive();
  in.popup = app.popup.length() && (int32_t)(app.popupUntilMs - millis()) > 0;
  in.snoozed = app.snoozedAlarm >= 0;
#if defined(POWER_BATTERY)
  in.battery = true;
#else
  in.battery = false;
#endif
  in.batteryMv = mvSmooth;
  in.secondsToWake = secondsToNextWake();
  return in;
}

static void sleepNow(const Inputs& in) {
  Serial.println("power: going to deep sleep");
  ledcWrite(PIN_TFT_LED, 0);                         // screen dark
  // Play key (GPIO 33, an RTC pin) wakes it: the key pulls the pin to GND
  rtc_gpio_pullup_en((gpio_num_t)PIN_KEY_PLAY);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_KEY_PLAY);
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_KEY_PLAY, 0);
  uint64_t s = wakeTimerSeconds(in.secondsToWake);
  bool empty = in.batteryMv > 0 && in.batteryMv < settings.emptyBatteryMv;
  if (s && !empty) esp_sleep_enable_timer_wakeup(s * 1000000ULL);   // wake for the next alarm
  delay(50);
  esp_deep_sleep_start();                            // the ESP32 restarts from setup() when it wakes
}

void begin() {
  setCpuFrequencyMhz(160);                           // 240 -> 160 MHz: plenty for Bluetooth audio + EQ
  settings.dimAfterMs = SCREEN_DIM_AFTER_S * 1000UL;
  settings.screenOffAfterMs = SCREEN_OFF_AFTER_S * 1000UL;
#if defined(POWER_BATTERY)
  settings.autoOffAfterMs = AUTO_OFF_MIN * 60000UL;
#else
  settings.autoOffAfterMs = 0;
#endif
  lastActivityMs = millis();
  mvSmooth = readBatteryMv();
}

void noteActivity() {
  lastActivityMs = millis();
  if (state == SCREEN_OFF) app.redrawAll = true;    // repaint once the light comes back
  state = SCREEN_ON;
}

bool screenIsOff() { return state == SCREEN_OFF; }
int screenLevel() { return screenPercent(state); }
int batteryMv() { return mvSmooth; }
int batteryPct() { return batteryPercent(mvSmooth); }

void loop() {
  uint32_t now = millis();
  if (now - lastCheckMs < 1000) return;              // once a second is enough
  lastCheckMs = now;
#if defined(POWER_BATTERY)
  int mv = readBatteryMv();
  mvSmooth = mvSmooth ? (mvSmooth * 7 + mv) / 8 : mv;   // smooth: loud bass makes the voltage dip
#endif
  Inputs in = gather();
  Screen next = screenState(in, settings);
  if (next != state && next == SCREEN_ON) app.redrawAll = true;
  state = next;
  if (batteryLow(mvSmooth, settings) && !warned) {
    warned = true;
    showPopup("Battery low: plug in the charger", 10000);
  }
  if (mvSmooth > settings.lowBatteryMv + 100) warned = false;   // charged again
  if (shouldSleep(in, settings)) sleepNow(in);
}

}  // namespace power
