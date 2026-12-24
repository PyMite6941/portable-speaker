#include "ui.h"
#include "app.h"
#include "config.h"
#include "backgrounds.h"
#include "audio_ctrl.h"
#include "net.h"
#include "eq.h"
#include "rtc.h"
#include "backlight.h"
#include <math.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Fonts/FreeSansBold24pt7b.h>
#include <Fonts/FreeSansBold12pt7b.h>
#include <Fonts/FreeSans9pt7b.h>
#include <time.h>

#if defined(SCREEN_ST7789)
#include <Adafruit_ST7789.h>
static Adafruit_ST7789 screen(PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST);
#else
#include <Adafruit_ILI9341.h>
static Adafruit_ILI9341 screen(PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST);
#endif

namespace ui {

static Adafruit_SPITFT& tft = screen;
static const GFXfont* BIG = &FreeSansBold24pt7b;
static const GFXfont* MID = &FreeSansBold12pt7b;
static const GFXfont* SMALL = &FreeSans9pt7b;

enum Align { LEFT, CENTER, RIGHT };

// ---------------------------------------------------------------- drawing helpers
static void text(const String& s, int x, int y, const GFXfont* f, uint16_t c, Align a = LEFT) {
  tft.setFont(f);
  tft.setTextColor(c);                 // no background colour = drawn on top of the theme
  tft.setTextWrap(false);
  int16_t bx, by;
  uint16_t w, h;
  tft.getTextBounds(s, 0, 0, &bx, &by, &w, &h);
  int px = x;
  if (a == CENTER) px = x - w / 2 - bx;
  else if (a == RIGHT) px = x - w - bx;
  tft.setCursor(px, y);                // y is the baseline of the text
  tft.print(s);
}

// Cut text so it fits in maxW pixels, adding "..." at the end
static String fit(const String& s, const GFXfont* f, int maxW) {
  tft.setFont(f);
  int16_t bx, by;
  uint16_t w, h;
  tft.getTextBounds(s, 0, 0, &bx, &by, &w, &h);
  if (w <= maxW) return s;
  String t = s;
  while (t.length() > 1) {
    t.remove(t.length() - 1);
    tft.getTextBounds(t + "...", 0, 0, &bx, &by, &w, &h);
    if (w <= maxW) break;
  }
  return t + "...";
}

static uint16_t TXT() { return bg::textColor(app.theme); }
static uint16_t ACC() { return bg::accentColor(app.theme); }

static void card(int x, int y, int w, int h, uint8_t alpha = 140) {
  bool light = bg::isLight(app.theme);
  bg::card(tft, app.theme, x, y, w, h, bg::cardTint(app.theme), light ? 235 : alpha, 12);
  if (light) tft.drawRoundRect(x, y, w, h, 12, bg::rgb(200, 197, 192));   // thin grey edge, like the case
}

static String two(int v) { return (v < 10 ? "0" : "") + String(v); }

static bool localNow(struct tm& t) {
  if (!timeValid()) return false;
  time_t now = time(nullptr);
  localtime_r(&now, &t);
  return true;
}

static String mmss(uint32_t ms) {
  uint32_t s = ms / 1000;
  return String(s / 60) + ":" + two(s % 60);
}

static void progressBar(int x, int y, int w, int h, int value, int maxValue) {
  tft.fillRoundRect(x, y, w, h, h / 2, bg::isLight(app.theme) ? bg::rgb(214, 211, 206) : bg::rgb(90, 90, 90));
  int fill = maxValue > 0 ? (int)((int64_t)w * value / maxValue) : 0;
  if (fill > 0) tft.fillRoundRect(x, y, max(fill, h), h, h / 2, ACC());
}

static void pageDots() {          // little dots at the bottom: which page you are on
  int n = PAGE_COUNT, gap = 10, x0 = SCREEN_W / 2 - (n - 1) * gap / 2;
  for (int i = 0; i < n; i++) tft.fillCircle(x0 + i * gap, SCREEN_H - 6, i == app.page ? 3 : 2, i == app.page ? ACC() : bg::rgb(120, 120, 120));
}

// ---------------------------------------------------------------- pages
static void drawClockCard() {
  card(8, 8, 224, 112);
  struct tm t;
  if (localNow(t)) {
    text(two(t.tm_hour) + ":" + two(t.tm_min), 120, 72, BIG, TXT(), CENTER);
    char date[32];
    strftime(date, sizeof(date), "%A  %d %b", &t);
    text(date, 120, 104, SMALL, ACC(), CENTER);
  } else {
    text("--:--", 120, 72, BIG, TXT(), CENTER);
    text("Waiting for Wi-Fi time", 120, 104, SMALL, ACC(), CENTER);
  }
}

static void drawHome() {
  drawClockCard();
  struct tm t;
  bool tv = localNow(t);
  time_t now = time(nullptr);

  // next alarm
  card(8, 128, 108, 86);
  text("Next alarm", 16, 148, SMALL, ACC());
  int ai = -1;
  int mins = tv ? sched::minutesUntilNextAlarm(app.sched, t, &ai) : -1;
  if (ai >= 0) {
    const auto& a = app.sched.alarms[ai];
    text(two(a.hour) + ":" + two(a.minute), 16, 180, MID, TXT());
    text(fit(mins < 60 ? "in " + String(mins) + " min" : (mins < 1440 ? "in " + String(mins / 60) + " h" : String(a.label.c_str())), SMALL, 92), 16, 204, SMALL, TXT());
  } else text("None", 16, 180, MID, TXT());

  // next event
  card(124, 128, 108, 86);
  text("Countdown", 132, 148, SMALL, ACC());
  int ei = tv ? sched::nextEvent(app.sched, now, tzOffsetSeconds()) : -1;
  if (ei >= 0) {
    int d = sched::daysUntil(app.sched.events[ei].at, now, tzOffsetSeconds());
    text(d == 0 ? "Today" : String(d) + (d == 1 ? " day" : " days"), 132, 180, MID, TXT());
    text(fit(app.sched.events[ei].title.c_str(), SMALL, 92), 132, 204, SMALL, TXT());
  } else text("Nothing", 132, 180, MID, TXT());

  // bottom card: unread message > music > hint
  card(8, 222, 224, 84);
  int unread = sched::unreadMessages(app.sched);
  audio::NowPlaying n = audio::snapshot();
  if (unread > 0) {
    text(String(unread) + (unread == 1 ? " new message" : " new messages"), 16, 244, SMALL, ACC());
    text(fit(app.sched.messages[0].text.c_str(), SMALL, 208), 16, 268, SMALL, TXT());
    text("Back key: open messages", 16, 292, SMALL, TXT());
  } else if (n.connected && n.title[0]) {
    text(n.playing ? "Now playing" : "Paused", 16, 244, SMALL, ACC());
    text(fit(n.title, SMALL, 208), 16, 268, SMALL, TXT());
    text(fit(n.artist, SMALL, 208), 16, 292, SMALL, TXT());
  } else {
    text(n.connected ? "Phone connected" : "Bluetooth: pair with", 16, 244, SMALL, ACC());
    text(n.connected ? "Play some music" : BT_NAME, 16, 272, MID, TXT());
  }
  pageDots();
}

static void drawMusicProgress(const audio::NowPlaying& n) {
  card(8, 216, 224, 90);
  uint32_t pos = audio::livePositionMs(n);
  progressBar(20, 232, 200, 8, pos, n.durationMs);
  text(mmss(pos), 20, 260, SMALL, TXT());
  if (n.durationMs) text(mmss(n.durationMs), 220, 260, SMALL, TXT(), RIGHT);
  text("Vol", 20, 292, SMALL, ACC());
  progressBar(56, 282, 164, 8, n.volume, 127);
}

static void drawMusic() {
  audio::NowPlaying n = audio::snapshot();
  card(8, 8, 224, 200);
  if (!n.connected) {
    text("Bluetooth", 120, 60, MID, ACC(), CENTER);
    text("On your phone, pair with", 120, 100, SMALL, TXT(), CENTER);
    text(BT_NAME, 120, 136, MID, TXT(), CENTER);
    text("It reconnects by itself next time", 120, 176, SMALL, TXT(), CENTER);
  } else {
    text(n.playing ? "PLAYING" : "PAUSED", 20, 34, SMALL, ACC());
    text(fit(n.title[0] ? n.title : "Unknown song", MID, 200), 20, 80, MID, TXT());
    text(fit(n.artist, SMALL, 200), 20, 112, SMALL, TXT());
    text(fit(n.album, SMALL, 200), 20, 136, SMALL, TXT());
    text("- / + : volume   hold: skip", 20, 172, SMALL, ACC());
    text("Play key: play / pause", 20, 194, SMALL, ACC());
  }
  drawMusicProgress(n);
  pageDots();
}

static const char* DAYS = "SMTWTFS";

static void drawAlarms() {
  card(8, 8, 224, 30);
  text("Alarms", 18, 30, SMALL, ACC());
  text("knob: pick  press: on/off", 228, 30, SMALL, TXT(), RIGHT);
  int n = app.sched.alarms.size();
  if (n == 0) { card(8, 46, 224, 60); text("No alarms yet: add them", 18, 70, SMALL, TXT()); text("on the web page", 18, 92, SMALL, TXT()); }
  for (int i = 0; i < n && i < 6; i++) {
    const auto& a = app.sched.alarms[i];
    int y = 46 + i * 44;
    card(8, y, 224, 38, i == app.selected ? 200 : 120);
    text(two(a.hour) + ":" + two(a.minute), 18, y + 27, MID, a.enabled ? TXT() : bg::rgb(140, 140, 140));
    text(fit(a.label.c_str(), SMALL, 70), 92, y + 25, SMALL, TXT());
    String d;
    for (int k = 0; k < 7; k++) d += ((a.days >> k) & 1) ? DAYS[k] : '.';
    text(a.days == 0 ? "once" : d, 222, y + 25, SMALL, a.enabled ? ACC() : bg::rgb(140, 140, 140), RIGHT);
  }
  pageDots();
}

static void drawEvents() {
  card(8, 8, 224, 30);
  text("Events and reminders", 18, 30, SMALL, ACC());
  time_t now = time(nullptr);
  int tz = tzOffsetSeconds();
  int row = 0;
  for (size_t i = 0; i < app.sched.events.size() && row < 4; i++, row++) {
    const auto& e = app.sched.events[i];
    int y = 46 + row * 44;
    int d = sched::daysUntil(e.at, now, tz);
    card(8, y, 224, 38, 130);
    text(d < 0 ? "past" : (d == 0 ? "today" : String(d) + "d"), 18, y + 26, MID, ACC());
    text(fit(e.title.c_str(), SMALL, 140), 86, y + 25, SMALL, TXT());
  }
  for (size_t i = 0; i < app.sched.reminders.size() && row < 6; i++) {
    const auto& r = app.sched.reminders[i];
    if (r.done) continue;
    int y = 46 + row * 44;
    card(8, y, 224, 38, 130);
    time_t tt = (time_t)r.at;
    struct tm lt;
    localtime_r(&tt, &lt);
    text(two(lt.tm_hour) + ":" + two(lt.tm_min), 18, y + 26, MID, TXT());
    text(fit(r.text.c_str(), SMALL, 140), 86, y + 25, SMALL, TXT());
    row++;
  }
  if (row == 0) { card(8, 46, 224, 60); text("Nothing planned: add events", 18, 70, SMALL, TXT()); text("on the web page", 18, 92, SMALL, TXT()); }
  pageDots();
}

static void drawMessages() {
  card(8, 8, 224, 30);
  text("Messages", 18, 30, SMALL, ACC());
  text("type them on the web page", 228, 30, SMALL, TXT(), RIGHT);
  int n = app.sched.messages.size();
  if (n == 0) { card(8, 46, 224, 60); text("No messages", 18, 80, SMALL, TXT()); }
  for (int i = 0; i < n && i < 4; i++) {
    const auto& m = app.sched.messages[i];
    int y = 46 + i * 64;
    card(8, y, 224, 58, m.read ? 110 : 190);
    String t = m.text.c_str();
    // up to two lines of text
    String line1 = fit(t, SMALL, 204), line2;
    if (line1.endsWith("...")) {
      line1 = line1.substring(0, line1.length() - 3);
      int sp = line1.lastIndexOf(' ');
      if (sp > 10) line1 = line1.substring(0, sp);
      line2 = fit(t.substring(line1.length()), SMALL, 204);
      line2.trim();
    }
    text(line1, 18, y + 22, SMALL, TXT());
    text(line2, 18, y + 44, SMALL, TXT());
  }
  pageDots();
}

// A slider whose middle is 0 dB: orange grows left (cut) or right (boost) from the centre.
static void dbSlider(int x, int y, int w, int value) {
  int mid = x + w / 2;
  tft.fillRoundRect(x, y, w, 8, 4, bg::rgb(200, 197, 192));
  int px = mid + value * (w / 2) / eq::MAX_DB;
  tft.fillRect(min(mid, px), y + 1, abs(px - mid), 6, ACC());
  tft.fillRect(mid - 1, y - 3, 2, 14, TXT());            // the 0 dB mark
  tft.fillCircle(px, y + 4, 6, ACC());
}

static void drawSound() {
  card(8, 8, 224, 298);
  text("Sound and screen", 18, 32, SMALL, ACC());
  const char* names[] = {"Bass", "Treble", "Key lights", "Brightness"};
  int values[] = {app.bass, app.treble, app.keyLights, app.brightness};
  const int rowY[] = {42, 88, 134, 166};
  const int rowH[] = {42, 42, 28, 28};
  for (int i = 0; i < 4; i++) {
    int y = rowY[i];
    if (i == app.selected) tft.drawRoundRect(14, y, 212, rowH[i], 8, ACC());   // which row the knob changes
    text(names[i], 24, y + 19, SMALL, TXT());
    if (i < 2) {
      text((values[i] > 0 ? "+" : "") + String(values[i]) + " dB", 216, y + 19, SMALL, TXT(), RIGHT);
      dbSlider(30, y + 27, 180, values[i]);
    } else if (i == 2) {
      text(app.keyLights ? "On" : "Off", 216, y + 19, SMALL, TXT(), RIGHT);
    } else {
      text(app.brightness == 0 ? "Auto" : String(app.brightness) + "%", 216, y + 19, SMALL, TXT(), RIGHT);
    }
  }
  // The curve: how loud each pitch comes out, from 50 Hz (left) to 16 kHz (right)
  eq::Equalizer e;
  e.setRate(44100);
  e.set(app.bass, app.treble);
  int gx = 24, gy = 214, gw = 192, gh = 64;
  tft.drawFastHLine(gx, gy + gh / 2, gw, bg::rgb(200, 197, 192));      // 0 dB line
  int lastY = -1;
  for (int i = 0; i < gw; i++) {
    float f = 50.0f * powf(320.0f, (float)i / (gw - 1));              // log scale 50 Hz .. 16 kHz
    float db = e.responseDb(f);
    if (db < -12) db = -12;
    if (db > 12) db = 12;
    int y = gy + gh / 2 - (int)(db * (gh / 2) / 12);
    if (lastY >= 0) tft.drawLine(gx + i - 1, lastY, gx + i, y, ACC());
    lastY = y;
  }
  text("bass", gx, gy + gh + 16, SMALL, TXT());
  text("treble", gx + gw, gy + gh + 16, SMALL, TXT(), RIGHT);
  pageDots();
}

static void drawThemes() {
  card(30, 110, 180, 100, 160);
  text("Background", 120, 140, SMALL, ACC(), CENTER);
  text(bg::name(app.theme), 120, 172, MID, TXT(), CENTER);
  text("knob: change  press: keep", 120, 198, SMALL, TXT(), CENTER);
  pageDots();
}

static void drawInfo() {
  card(8, 8, 224, 298);
  text("Speaker info", 18, 32, SMALL, ACC());
  audio::NowPlaying n = audio::snapshot();
  text("Bluetooth " BT_NAME ": " + String(n.connected ? "connected" : "waiting"), 18, 56, SMALL, TXT());
  if (audio::pairing()) {
    uint32_t s = audio::pairingLeftMs() / 1000;
    text("Pairing on: " + String(s / 60) + ":" + two(s % 60) + " left", 18, 78, SMALL, ACC());
  } else {
    text("New phones: hidden (press knob)", 18, 78, SMALL, TXT());
  }
  String st = net::status();
  text(fit(st, SMALL, 204), 18, 104, SMALL, TXT());
  text("Web page:", 18, 130, SMALL, ACC());
  String addr = net::webAddress();
  int y = 152;
  while (addr.length() && y < 240) {           // wrap the address over a few lines
    String part = fit(addr, SMALL, 204);
    if (part.endsWith("...")) part = part.substring(0, part.length() - 3);
    text(part, 18, y, SMALL, TXT());
    addr = addr.substring(part.length());
    addr.trim();
    y += 22;
  }
  text(String(rtc::present() ? "Clock chip OK" : "No clock chip") + "  light " + String(backlight::lightPercent()) + "%" +
       (app.webPin.length() ? "  PIN on" : ""), 18, 260, SMALL, TXT());
  if (app.extender) text("Extender: " + String(net::extenderClients()) + " devices", 18, 282, SMALL, TXT());
#if defined(POWER_BATTERY)
  int mv = analogReadMilliVolts(PIN_BATT) * 2;           // 100k/100k divider halves the cell voltage
  int pct = constrain(map(mv, 3300, 4150, 0, 100), 0, 100);
  text("Battery " + String(pct) + "%", 222, 282, SMALL, pct < 15 ? bg::rgb(220, 60, 40) : TXT(), RIGHT);
#else
  text("Plug-in power", 222, 282, SMALL, TXT(), RIGHT);
#endif
  pageDots();
}

static void drawRinging() {
  bg::draw(tft, app.theme, 0, 0, SCREEN_W, SCREEN_H);
  card(16, 70, 208, 180, 200);
  const auto& a = app.sched.alarms[app.ringingAlarm];
  text("ALARM", 120, 104, MID, ACC(), CENTER);
  text(two(a.hour) + ":" + two(a.minute), 120, 160, BIG, TXT(), CENTER);
  text(fit(a.label.c_str(), SMALL, 190), 120, 190, SMALL, TXT(), CENTER);
  text("Any key: snooze " + String(SNOOZE_MINUTES) + " min", 120, 220, SMALL, TXT(), CENTER);
  text("Back: stop", 120, 240, SMALL, TXT(), CENTER);
}

static void drawPopup() {
  card(12, 110, 216, 100, 220);
  String t = app.popup;
  String l1 = fit(t, SMALL, 196), l2;
  if (l1.endsWith("...")) {
    l1 = l1.substring(0, l1.length() - 3);
    int sp = l1.lastIndexOf(' ');
    if (sp > 10) l1 = l1.substring(0, sp);
    l2 = fit(t.substring(l1.length()), SMALL, 196);
    l2.trim();
  }
  text(l1, 120, 150, SMALL, TXT(), CENTER);
  text(l2, 120, 176, SMALL, TXT(), CENTER);
  text("any key to close", 120, 200, SMALL, ACC(), CENTER);
}

// ---------------------------------------------------------------- refresh logic
static int lastMinute = -1;
static uint32_t lastSecondMs = 0;
static bool popupShown = false;
static bool ringShown = false;

void begin() {
#if defined(SCREEN_ST7789)
  screen.init(SCREEN_W, SCREEN_H);
#else
  screen.begin(40000000);              // 40 MHz SPI: faster drawing
#endif
  screen.setRotation(0);               // portrait, 240 wide x 320 tall
  screen.fillScreen(0);
}

void loop() {
  uint32_t now = millis();

  // Alarm screen has priority
  if (app.ringingAlarm >= 0) {
    if (!ringShown) { drawRinging(); ringShown = true; }
    return;
  }
  if (ringShown) { ringShown = false; app.redrawAll = true; }

  bool popupActive = app.popup.length() && now < app.popupUntilMs;
  if (!popupActive && popupShown) { popupShown = false; app.popup = ""; app.redrawAll = true; }

  struct tm t;
  int minute = localNow(t) ? t.tm_min : -2;
  bool audioChanged = audio::takeChanged();
  bool full = app.redrawAll || (app.redrawLists && app.page != PAGE_MUSIC) || minute != lastMinute ||
              (audioChanged && (app.page == PAGE_MUSIC || app.page == PAGE_HOME || app.page == PAGE_INFO));
  if (full) {
    app.redrawAll = false;
    app.redrawLists = false;
    lastMinute = minute;
    bg::draw(tft, app.theme, 0, 0, SCREEN_W, SCREEN_H);
    switch (app.page) {
      case PAGE_HOME: drawHome(); break;
      case PAGE_MUSIC: drawMusic(); break;
      case PAGE_SOUND: drawSound(); break;
      case PAGE_ALARMS: drawAlarms(); break;
      case PAGE_EVENTS: drawEvents(); break;
      case PAGE_MESSAGES: drawMessages(); break;
      case PAGE_THEMES: drawThemes(); break;
      default: drawInfo(); break;
    }
    if (popupActive) { drawPopup(); popupShown = true; }
    return;
  }
  if (popupActive && !popupShown) { drawPopup(); popupShown = true; return; }

  // once a second: move the song progress bar
  if (now - lastSecondMs >= 1000) {
    lastSecondMs = now;
    if (app.page == PAGE_INFO && audio::pairing() && !popupActive) app.redrawAll = true;   // countdown
    if (app.page == PAGE_MUSIC && !popupActive) {
      audio::NowPlaying n = audio::snapshot();
      if (n.connected) drawMusicProgress(n);
    }
  }
  if (!popupActive && app.page == PAGE_THEMES) bg::animate(tft, app.theme, now, 30, 110, 180, 100);
}

}  // namespace ui
