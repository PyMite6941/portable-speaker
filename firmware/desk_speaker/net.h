// ============================================================
//  net.h - Wi-Fi, internet time, the phone web page, and extender mode.
// ============================================================
#pragma once
#include <Arduino.h>

namespace net {
void begin();
void loop();
String status();       // one line for the screen, e.g. "Wi-Fi OK  192.168.1.40"
String webAddress();   // where to open the web page
bool setupMode();      // true while the speaker runs its own "DeskSpeaker-Setup" Wi-Fi
int extenderClients(); // phones/laptops using the extender
}
