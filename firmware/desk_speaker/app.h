// ============================================================
//  app.h - the state that the screen, the keys and the web page share.
// ============================================================
#pragma once
#include <Arduino.h>
#include "schedule.h"

enum Page { PAGE_HOME, PAGE_MUSIC, PAGE_SOUND, PAGE_ALARMS, PAGE_EVENTS, PAGE_MESSAGES, PAGE_THEMES, PAGE_INFO, PAGE_COUNT };

struct AppState {
  sched::Schedule sched;
  int theme = 0;
  String tz = "ICT-7";
  String wifiSsid, wifiPass;
  bool extender = false;          // share the Wi-Fi as "DeskSpeaker-Extender"
  String extenderPass = "";       // 8+ characters, set on the web page

  // sound and key lights
  int bass = 2;                   // -6..+6 dB (a little extra bass suits a small speaker)
  int treble = 0;                 // -6..+6 dB
  bool keyLights = true;          // glow under the keys
  int brightness = 0;             // 0 = auto (light sensor), else 10..100 percent
  String webPin = "";             // 4-8 digits; empty = no PIN on the phone page

  // what the screen shows right now
  Page page = PAGE_HOME;
  int selected = 0;               // highlighted row on list pages
  bool redrawAll = true;          // set true to repaint the whole screen
  bool redrawLists = false;       // set true when alarms/events/messages changed

  // alarm ringing
  int ringingAlarm = -1;          // index, or -1
  uint32_t ringStartMs = 0;
  uint32_t snoozeUntilMs = 0;
  int snoozedAlarm = -1;

  // pop-up (reminder due, new message...)
  String popup;
  uint32_t popupUntilMs = 0;
};

extern AppState app;

void saveSchedule();              // storage.cpp
void saveSettings();
void loadAll();
int tzOffsetSeconds();            // net.cpp: current offset of local time from UTC
bool timeValid();                 // net.cpp: true once the clock is set from the internet
void showPopup(const String& text, uint32_t ms = 8000);
