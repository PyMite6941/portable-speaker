// ============================================================
//  Desk Speaker firmware  (ESP32-WROOM-32, classic Bluetooth)
//
//  Files in this folder:
//    config.h        pins and settings
//    audio_ctrl.*    Bluetooth speaker, phone controls, alarm sounds
//    input.*         keys + knob -> events
//    schedule.*      alarms, reminders, events, messages (plain C++, tested in ../tests)
//    storage.cpp     saves everything in flash
//    net.*           Wi-Fi, internet time, the phone web page, Wi-Fi extender
//    backgrounds.*   the 6 background themes
//    ui.*            the screen pages
//    eq.*            bass and treble (plain C++, tested in ../tests)
//    leds.*          the glow under the keys
//    rtc.*           DS3231 clock chip (rtc_math.* has the date maths, tested in ../tests)
//    backlight.*     screen brightness, auto with the light sensor
//    power.*         dims/switches off the screen, battery level, auto-off (power_logic.* is tested in ../tests)
//
//  Controls:
//    Vol- / Vol+       volume      (hold: previous / next song)
//    Play              play/pause  (hold: open the Info page)
//    Info page         knob press = pairing mode for new phones, hold knob = remove the web page PIN
//    Knob turn         volume on Home/Music, choose a row on lists, change the theme,
//                      change bass / treble / key lights on the Sound page
//    Knob press        play/pause, alarm on/off, mark reminder done, keep theme,
//                      next row on the Sound page        (hold: Backgrounds page)
//    Back              next page   (hold: Home)
//    While an alarm rings: any key = snooze, Back = stop
// ============================================================
#include "config.h"
#include "app.h"
#include "audio_ctrl.h"
#include "input.h"
#include "net.h"
#include "ui.h"
#include "leds.h"
#include "rtc.h"
#include "backlight.h"
#include "backgrounds.h"
#include "eq.h"
#include "power.h"
#include <time.h>

AppState app;

void showPopup(const String& text, uint32_t ms) {
  app.popup = text;
  app.popupUntilMs = millis() + ms;
}

// ---------------------------------------------------------------- alarms and reminders
static int lastCheckedMinute = -1;

static void startRinging(int index) {
  app.ringingAlarm = index;
  app.ringStartMs = millis();
  audio::startTone(audio::TONE_ALARM);
}

static void stopRinging(bool snooze) {
  if (app.ringingAlarm < 0) return;
  if (snooze) {
    app.snoozedAlarm = app.ringingAlarm;
    app.snoozeUntilMs = millis() + SNOOZE_MINUTES * 60UL * 1000UL;
  } else {
    app.snoozedAlarm = -1;
    if (app.sched.alarms[app.ringingAlarm].days == 0) {    // "once" alarms switch themselves off
      app.sched.alarms[app.ringingAlarm].enabled = false;
      saveSchedule();
    }
  }
  app.ringingAlarm = -1;
  audio::stopTone();
}

static void checkSchedule() {
  if (!timeValid()) return;
  time_t now = time(nullptr);
  struct tm t;
  localtime_r(&now, &t);

  if (t.tm_min != lastCheckedMinute) {               // once per minute
    lastCheckedMinute = t.tm_min;
    for (size_t i = 0; i < app.sched.alarms.size(); i++)
      if (app.ringingAlarm < 0 && sched::alarmFiresAt(app.sched.alarms[i], t)) startRinging(i);
    sched::dropOldEvents(app.sched, now - 86400, tzOffsetSeconds());   // keep yesterday, drop older
  }

  // snooze over?
  if (app.snoozedAlarm >= 0 && app.ringingAlarm < 0 && (int32_t)(millis() - app.snoozeUntilMs) >= 0) {
    int a = app.snoozedAlarm;
    app.snoozedAlarm = -1;
    if (a < (int)app.sched.alarms.size()) startRinging(a);
  }

  // ringing too long?
  if (app.ringingAlarm >= 0 && millis() - app.ringStartMs > RING_TIMEOUT_MS) stopRinging(false);

  // reminders
  auto due = sched::dueReminders(app.sched, now);
  for (int i : due) {
    app.sched.reminders[i].done = true;
    showPopup(String("Reminder: ") + app.sched.reminders[i].text.c_str(), 30000);
    if (app.ringingAlarm < 0) audio::startTone(audio::TONE_CHIME);
  }
  if (!due.empty()) saveSchedule();
}

// ---------------------------------------------------------------- keys and knob
static int listLength() {
  switch (app.page) {
    case PAGE_ALARMS: return app.sched.alarms.size();
    case PAGE_EVENTS: return app.sched.reminders.size();
    default: return 0;
  }
}

static void goPage(int p) {
  app.page = (Page)((p + PAGE_COUNT) % PAGE_COUNT);
  app.selected = 0;
  app.redrawAll = true;
  if (app.page == PAGE_MESSAGES) {                    // opening the page marks messages read
    bool any = false;
    for (auto& m : app.sched.messages) if (!m.read) { m.read = true; any = true; }
    if (any) saveSchedule();
  }
}

static int keyOf(input::Event e) {             // which key light to flash
  using namespace input;
  switch (e) {
    case VOLDOWN: case VOLDOWN_LONG: return 0;
    case PLAY: case PLAY_LONG: return 1;
    case VOLUP: case VOLUP_LONG: return 2;
    case BACK: case BACK_LONG: return 3;
    default: return -1;
  }
}

static void changeSound(int row, int dir) {    // Sound page: knob turn
  if (row == 0) app.bass = constrain(app.bass + dir, eq::MIN_DB, eq::MAX_DB);
  else if (row == 1) app.treble = constrain(app.treble + dir, eq::MIN_DB, eq::MAX_DB);
  else if (row == 2) app.keyLights = !app.keyLights;
  else {                                        // brightness: Auto, 10%, 20% ... 100%, Auto
    int steps = app.brightness / 10 + dir;     // Auto = 0
    if (steps < 0) steps = 10;
    if (steps > 10) steps = 0;
    app.brightness = steps * 10;
  }
  audio::setBassTreble(app.bass, app.treble);
  saveSettings();
  app.redrawAll = true;
}

static void handle(input::Event e) {
  using namespace input;
  if (e == NONE) return;
  bool wasDark = power::screenIsOff();
  power::noteActivity();
  // Screen was off: the knob and Back only wake it (so you don't change something you can't see).
  // Volume and Play still work straight away, like on any speaker.
  if (wasDark && app.ringingAlarm < 0 &&
      (e == KNOB_CW || e == KNOB_CCW || e == KNOB_PRESS || e == KNOB_LONG || e == BACK || e == BACK_LONG)) return;
  leds::flash(keyOf(e));

  if (app.ringingAlarm >= 0) {                        // alarm ringing: every key stops it
    stopRinging(e != BACK && e != BACK_LONG);
    return;
  }
  if (app.popup.length() && millis() < app.popupUntilMs) {   // any key closes a pop-up
    app.popupUntilMs = 0;
    audio::stopTone();
    return;
  }

  switch (e) {
    case VOLDOWN: audio::changeVolume(-VOLUME_STEP); break;
    case VOLUP: audio::changeVolume(+VOLUME_STEP); break;
    case VOLDOWN_LONG: audio::previous(); break;
    case VOLUP_LONG: audio::next(); break;
    case PLAY: audio::playPause(); break;
    case PLAY_LONG: goPage(PAGE_INFO); break;
    case BACK:
      if (app.page == PAGE_HOME && sched::unreadMessages(app.sched) > 0) goPage(PAGE_MESSAGES);
      else goPage(app.page + 1);
      break;
    case BACK_LONG: goPage(PAGE_HOME); break;
    case KNOB_CW:
    case KNOB_CCW: {
      int dir = (e == KNOB_CW) ? 1 : -1;
      if (app.page == PAGE_SOUND) {
        changeSound(app.selected, dir);
      } else if (app.page == PAGE_THEMES) {
        app.theme = (app.theme + dir + bg::THEME_COUNT) % bg::THEME_COUNT;
        app.redrawAll = true;
      } else if (listLength() > 0) {
        app.selected = constrain(app.selected + dir, 0, listLength() - 1);
        app.redrawAll = true;
      } else {
        audio::changeVolume(dir * 2);
      }
      break;
    }
    case KNOB_PRESS:
      if (app.page == PAGE_ALARMS && app.selected < (int)app.sched.alarms.size()) {
        app.sched.alarms[app.selected].enabled = !app.sched.alarms[app.selected].enabled;
        saveSchedule();
      } else if (app.page == PAGE_EVENTS && app.selected < (int)app.sched.reminders.size()) {
        app.sched.reminders[app.selected].done = true;
        saveSchedule();
      } else if (app.page == PAGE_SOUND) {
        app.selected = (app.selected + 1) % 4;          // next row: bass -> treble -> lights -> brightness
        app.redrawAll = true;
      } else if (app.page == PAGE_INFO) {
        audio::startPairing();                           // new phones can find the speaker for 2 minutes
        showPopup("Pairing on: pick " BT_NAME " on your phone", 4000);
      } else if (app.page == PAGE_THEMES) {
        saveSettings();
        showPopup(String("Background saved"), 1500);
      } else {
        audio::playPause();
      }
      break;
    case KNOB_LONG:
      if (app.page == PAGE_INFO && app.webPin.length()) {   // forgot the web PIN: clear it here
        app.webPin = "";
        saveSettings();
        showPopup("Web page PIN removed", 3000);
      } else {
        goPage(PAGE_THEMES);
      }
      break;
    default: break;
  }
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  Serial.begin(115200);
  power::begin();                            // slower CPU, battery reading
  loadAll();
  setenv("TZ", app.tz.c_str(), 1);           // time zone first, so the clock chip's UTC shows as local time
  tzset();
  rtc::begin();
  rtc::restoreSystemTime();                  // alarms work even with no Wi-Fi
  backlight::begin();
  ui::begin();
  input::begin();
  leds::begin();
  audio::begin();          // Bluetooth first: it needs a big block of memory
  audio::setBassTreble(app.bass, app.treble);
  net::begin();
  Serial.println("Desk Speaker ready");
}

void loop() {
  handle(input::poll());
  audio::loop();
  leds::loop();
  backlight::loop();
  rtc::loop();
  net::loop();
  checkSchedule();
  power::loop();
  ui::loop();
  delay(2);
}
