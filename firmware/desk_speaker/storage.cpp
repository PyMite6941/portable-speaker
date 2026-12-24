// storage.cpp - keeps alarms, events, messages and settings in the ESP32's flash
// (the "Preferences" library: survives power-off).
#include "app.h"
#include "config.h"
#include "backgrounds.h"
#include <Preferences.h>

static Preferences prefs;

void loadAll() {
  prefs.begin("speaker", true);                  // true = read only
  String text = prefs.getString("sched", "");
  app.theme = prefs.getInt("theme", 0);
  app.tz = prefs.getString("tz", DEFAULT_TZ);
  app.wifiSsid = prefs.getString("ssid", "");
  app.wifiPass = prefs.getString("pass", "");
  app.extender = prefs.getBool("ext", false);
  app.extenderPass = prefs.getString("extpass", "");
  app.bass = prefs.getInt("bass", 2);
  app.treble = prefs.getInt("treble", 0);
  app.keyLights = prefs.getBool("lights", true);
  app.brightness = prefs.getInt("bright", 0);
  app.webPin = prefs.getString("pin", "");
  prefs.end();
  sched::parse(std::string(text.c_str()), app.sched);
  if (app.theme < 0 || app.theme >= bg::THEME_COUNT) app.theme = bg::STUDIO;
}

void saveSchedule() {
  std::string text = sched::serialize(app.sched);
  prefs.begin("speaker", false);
  prefs.putString("sched", text.c_str());        // NVS strings hold up to about 4000 bytes
  prefs.end();
  app.redrawLists = true;
}

void saveSettings() {
  prefs.begin("speaker", false);
  prefs.putInt("theme", app.theme);
  prefs.putString("tz", app.tz);
  prefs.putString("ssid", app.wifiSsid);
  prefs.putString("pass", app.wifiPass);
  prefs.putBool("ext", app.extender);
  prefs.putString("extpass", app.extenderPass);
  prefs.putInt("bass", app.bass);
  prefs.putInt("treble", app.treble);
  prefs.putBool("lights", app.keyLights);
  prefs.putInt("bright", app.brightness);
  prefs.putString("pin", app.webPin);
  prefs.end();
}
