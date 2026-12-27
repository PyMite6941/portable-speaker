#include "net.h"
#include "app.h"
#include "config.h"
#include "audio_ctrl.h"
#include "backgrounds.h"
#include "eq.h"
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <time.h>

namespace net {

static WebServer server(80);
static bool apSetup = false;
static uint32_t wifiStartMs = 0;
static bool timeStarted = false;

// ---------------------------------------------------------------- helpers
static String esc(const String& s) {          // make text safe to put inside HTML
  String o;
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '<') o += "&lt;"; else if (c == '>') o += "&gt;"; else if (c == '&') o += "&amp;";
    else if (c == '"') o += "&quot;"; else o += c;
  }
  return o;
}

static String two(int v) { return (v < 10 ? "0" : "") + String(v); }

static String fmtTime(int64_t t) {
  time_t tt = (time_t)t;
  struct tm lt;
  localtime_r(&tt, &lt);
  char buf[32];
  strftime(buf, sizeof(buf), "%a %d %b %H:%M", &lt);
  return buf;
}

// "2026-12-24T15:30" or "2026-12-24" (+ separate "15:30") -> unix time in local time zone
static int64_t parseLocal(const String& date, const String& timeOfDay) {
  struct tm t = {};
  if (sscanf(date.c_str(), "%d-%d-%d", &t.tm_year, &t.tm_mon, &t.tm_mday) != 3) return 0;
  t.tm_year -= 1900;
  t.tm_mon -= 1;
  int h = 9, m = 0;                                     // events without a time: 09:00
  String tod = timeOfDay;
  int tpos = date.indexOf('T');
  if (tpos > 0) tod = date.substring(tpos + 1);
  if (tod.length()) sscanf(tod.c_str(), "%d:%d", &h, &m);
  t.tm_hour = h; t.tm_min = m; t.tm_isdst = -1;
  return (int64_t)mktime(&t);
}

static std::string arg(const char* name) { return std::string(server.arg(name).c_str()); }

static void redirectHome() {
  server.sendHeader("Location", "/");
  server.send(303);
}

// ---------------------------------------------------------------- PIN lock
// With a PIN set, the page asks for it once and then remembers you with a cookie
// (a random "session" number made fresh at every power-on). Scripts can send pin=... instead.
// 5 wrong tries lock the page for a minute, so guessing all 10,000 four-digit PINs takes a week.
static String session;
static int badTries = 0;
static uint32_t lockedUntil = 0;

static bool pinMatches(const String& tried) {
  if (millis() < lockedUntil) return false;
  if (tried == app.webPin) { badTries = 0; return true; }
  if (++badTries >= PIN_TRIES) { badTries = 0; lockedUntil = millis() + 60000; }
  return false;
}

static bool authorized() {
  if (app.webPin.length() == 0) return true;
  if (server.header("Cookie").indexOf("spk=" + session) >= 0) return true;
  if (server.hasArg("pin")) return pinMatches(server.arg("pin"));
  return false;
}

static bool guard() {           // call first in every handler that changes something
  if (authorized()) return true;
  server.send(403, "text/plain", millis() < lockedUntil ? "Too many wrong PINs. Wait a minute." : "PIN needed.");
  return false;
}

static void sendLogin(const String& note) {
  server.send(200, "text/html",
              "<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>Desk Speaker</title>"
              "<body style='font-family:system-ui;background:#f6f4f0;max-width:360px;margin:40px auto'><h2>Desk Speaker</h2>"
              "<form method=post action=/login><input name=pin type=password inputmode=numeric maxlength=8 "
              "placeholder=PIN autofocus> <button style='background:#f06e1e;color:#fff;border:0;border-radius:8px;"
              "padding:7px 12px'>Open</button></form><p>" + note + "</p>"
              "<p><small>Forgot it? On the speaker, open the Info page and hold the knob.</small></p>");
}

static void handleLogin() {
  if (app.webPin.length() && pinMatches(server.arg("pin"))) {
    server.sendHeader("Set-Cookie", "spk=" + session + "; Path=/; HttpOnly; SameSite=Strict");
    redirectHome();
  } else {
    sendLogin(millis() < lockedUntil ? "Too many wrong PINs. Wait a minute." : "Wrong PIN.");
  }
}

// ---------------------------------------------------------------- the page
static const char* CSS =
  "<style>body{font-family:system-ui,sans-serif;max-width:520px;margin:auto;padding:12px;background:#f6f4f0;color:#222}"
  "h1{font-size:22px}h2{font-size:17px;margin-top:22px;border-bottom:2px solid #f06e1e}"
  ".row{display:flex;justify-content:space-between;align-items:center;background:#fff;border-radius:10px;padding:8px 10px;margin:6px 0}"
  "form.inline{display:inline}input,select,button{font-size:15px;padding:6px;margin:3px 0}"
  "button{border:0;border-radius:8px;background:#f06e1e;color:#fff;padding:7px 12px}"
  "button.grey{background:#8a8783}input[type=range]{accent-color:#f06e1e;width:60%}textarea{width:100%;font-size:15px}</style>";

static String delButton(const char* path, int i, const char* label = "Delete", bool grey = true) {
  return "<form class=inline method=post action='" + String(path) + "'><input type=hidden name=i value=" + String(i) +
         "><button" + (grey ? " class=grey" : "") + ">" + label + "</button></form>";
}

static const char* DAYS[7] = {"Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"};

static void handleRoot() {
  if (!authorized()) { sendLogin(""); return; }
  String h = "<!doctype html><html><head><meta name=viewport content='width=device-width,initial-scale=1'>"
             "<title>Desk Speaker</title>" + String(CSS) + "</head><body><h1>Desk Speaker</h1>";
  if (apSetup && app.wifiSsid.length() == 0) {
    h += "<p>First, connect the speaker to your Wi-Fi.</p>";
  } else {
    audio::NowPlaying n = audio::snapshot();
    h += "<p>" + String(n.connected ? "Phone connected" : "No phone connected (pair with \"" BT_NAME "\")") +
         (n.title[0] ? " &middot; " + esc(n.title) : String("")) + "</p>";

    // ----- messages
    h += "<h2>Message to the screen</h2><form method=post action=/msg><textarea name=text maxlength=60 rows=2 "
         "placeholder='Type a message'></textarea><button>Send</button></form>";
    for (size_t i = 0; i < app.sched.messages.size(); i++)
      h += "<div class=row><span>" + esc(app.sched.messages[i].text.c_str()) + "<br><small>" +
           fmtTime(app.sched.messages[i].at) + "</small></span>" + delButton("/msg/del", i) + "</div>";

    // ----- alarms
    h += "<h2>Alarms</h2>";
    for (size_t i = 0; i < app.sched.alarms.size(); i++) {
      const auto& a = app.sched.alarms[i];
      String days = a.days == 0 ? "Once" : (a.days == 0x7F ? "Every day" : "");
      if (a.days != 0 && a.days != 0x7F) for (int d = 0; d < 7; d++) if ((a.days >> d) & 1) days += String(DAYS[d]) + " ";
      h += "<div class=row><span><b>" + two(a.hour) + ":" + two(a.minute) + "</b> " + esc(a.label.c_str()) +
           "<br><small>" + days + (a.enabled ? "" : " (off)") + "</small></span><span>" +
           delButton("/alarm/toggle", i, a.enabled ? "Turn off" : "Turn on", false) + delButton("/alarm/del", i) + "</span></div>";
    }
    h += "<form method=post action=/alarm/add><input type=time name=t required> <input name=label maxlength=30 placeholder='Label'><br>";
    for (int d = 0; d < 7; d++) h += "<label><input type=checkbox name=d" + String(d) + (d >= 1 && d <= 5 ? " checked" : "") + ">" + DAYS[d] + "</label> ";
    h += "<br><small>No day ticked = rings once.</small><br><button>Add alarm</button></form>";

    // ----- reminders
    h += "<h2>Reminders</h2>";
    for (size_t i = 0; i < app.sched.reminders.size(); i++) {
      const auto& r = app.sched.reminders[i];
      h += "<div class=row><span>" + esc(r.text.c_str()) + "<br><small>" + fmtTime(r.at) + (r.done ? " (done)" : "") +
           "</small></span>" + delButton("/rem/del", i) + "</div>";
    }
    h += "<form method=post action=/rem/add><input type=datetime-local name=at required> "
         "<input name=text maxlength=40 placeholder='Remind me to...' required><button>Add reminder</button></form>";

    // ----- events
    h += "<h2>Events and activities</h2>";
    for (size_t i = 0; i < app.sched.events.size(); i++) {
      const auto& e = app.sched.events[i];
      h += "<div class=row><span>" + esc(e.title.c_str()) + "<br><small>" + fmtTime(e.at) + "</small></span>" +
           delButton("/event/del", i) + "</div>";
    }
    h += "<form method=post action=/event/add><input type=date name=date required> <input type=time name=time> "
         "<input name=title maxlength=40 placeholder='Exam, trip, birthday...' required><button>Add event</button></form>";

    // ----- background
    h += "<h2>Background</h2><form method=post action=/theme><select name=theme>";
    for (int t = 0; t < bg::THEME_COUNT; t++)
      h += "<option value=" + String(t) + (t == app.theme ? " selected" : "") + ">" + bg::name(t) + "</option>";
    h += "</select><button>Use</button></form>";

    // ----- sound
    h += "<h2>Sound</h2><form method=post action=/sound>";
    const char* labels[] = {"Bass", "Treble"};
    int vals[] = {app.bass, app.treble};
    const char* keys[] = {"bass", "treble"};
    for (int k = 0; k < 2; k++) {
      h += String(labels[k]) + " <input type=range name=" + keys[k] + " min=" + String(eq::MIN_DB) +
           " max=" + String(eq::MAX_DB) + " value=" + String(vals[k]) + "><br>";
    }
    h += "<label><input type=checkbox name=lights" + String(app.keyLights ? " checked" : "") +
         "> Key lights</label><br>Screen brightness <select name=bright>";
    for (int b = 0; b <= 100; b += 10) {
      if (b == 0 || b >= 10)
        h += "<option value=" + String(b) + (b == app.brightness ? " selected" : "") + ">" +
             (b == 0 ? String("Auto (light sensor)") : String(b) + "%") + "</option>";
    }
    h += "</select><br><button>Save sound and screen</button></form>";
  }

  // ----- settings
  h += "<h2>Settings</h2><form method=post action=/settings>"
       "Wi-Fi name<br><input name=ssid value=\"" + esc(app.wifiSsid) + "\"><br>"
       "Wi-Fi password<br><input name=pass type=password placeholder='(unchanged)'><br>"
       "Time zone (POSIX)<br><input name=tz value=\"" + esc(app.tz) + "\"><br>"
       "<label><input type=checkbox name=ext" + String(app.extender ? " checked" : "") + "> Wi-Fi extender: share this Wi-Fi as \""
       EXT_AP_NAME "\"</label><br>Extender password (8+ characters)<br><input name=extpass type=password placeholder='(unchanged)'><br>"
       "Page PIN (4-8 digits)<br><input name=newpin type=password inputmode=numeric maxlength=8 placeholder='" +
       String(app.webPin.length() ? "(unchanged)" : "(none set)") + "'><br>"
       "<label><input type=checkbox name=clearpin> Remove the PIN</label><br>"
       "<button>Save and restart</button></form>";
  h += "<p><small>" + esc(status()) + "</small></p></body></html>";
  server.send(200, "text/html", h);
}

// ---------------------------------------------------------------- form handlers
static void handleMsg() {
  if (!guard()) return;
  std::string text = arg("text");
  time_t now = time(nullptr);
  sched::addMessage(app.sched, now, text);
  if (!sched::clean(text).empty()) {
    saveSchedule();
    showPopup(String("New message: ") + sched::clean(text).c_str(), 10000);
    audio::startTone(audio::TONE_CHIME);
  }
  if (server.hasArg("api")) server.send(200, "text/plain", "ok\n"); else redirectHome();
}

static int idx() { return server.arg("i").toInt(); }

static void handleMsgDel() {
  if (!guard()) return;
  int i = idx();
  if (i >= 0 && i < (int)app.sched.messages.size()) { app.sched.messages.erase(app.sched.messages.begin() + i); saveSchedule(); }
  redirectHome();
}

static void handleAlarmAdd() {
  if (!guard()) return;
  if (app.sched.alarms.size() >= sched::MAX_ALARMS) { server.send(400, "text/plain", "Too many alarms (max 10)"); return; }
  sched::Alarm a;
  int h = 7, m = 0;
  sscanf(server.arg("t").c_str(), "%d:%d", &h, &m);
  a.hour = constrain(h, 0, 23);
  a.minute = constrain(m, 0, 59);
  a.days = 0;
  for (int d = 0; d < 7; d++) if (server.hasArg(("d" + String(d)).c_str())) a.days |= (1 << d);
  a.label = sched::clean(arg("label"));
  if (a.label.empty()) a.label = "Alarm";
  app.sched.alarms.push_back(a);
  saveSchedule();
  redirectHome();
}

static void handleAlarmToggle() {
  if (!guard()) return;
  int i = idx();
  if (i >= 0 && i < (int)app.sched.alarms.size()) { app.sched.alarms[i].enabled = !app.sched.alarms[i].enabled; saveSchedule(); }
  redirectHome();
}

static void handleAlarmDel() {
  if (!guard()) return;
  int i = idx();
  if (i >= 0 && i < (int)app.sched.alarms.size()) { app.sched.alarms.erase(app.sched.alarms.begin() + i); saveSchedule(); }
  redirectHome();
}

static void handleRemAdd() {
  if (!guard()) return;
  if (app.sched.reminders.size() >= sched::MAX_REMINDERS) { server.send(400, "text/plain", "Too many reminders (max 20)"); return; }
  sched::Reminder r;
  r.at = parseLocal(server.arg("at"), "");
  r.text = sched::clean(arg("text"));
  if (r.at > 0 && !r.text.empty()) { app.sched.reminders.push_back(r); saveSchedule(); }
  redirectHome();
}

static void handleRemDel() {
  if (!guard()) return;
  int i = idx();
  if (i >= 0 && i < (int)app.sched.reminders.size()) { app.sched.reminders.erase(app.sched.reminders.begin() + i); saveSchedule(); }
  redirectHome();
}

static void handleEventAdd() {
  if (!guard()) return;
  if (app.sched.events.size() >= sched::MAX_EVENTS) { server.send(400, "text/plain", "Too many events (max 20)"); return; }
  sched::Event e;
  e.at = parseLocal(server.arg("date"), server.arg("time"));
  e.title = sched::clean(arg("title"));
  if (e.at > 0 && !e.title.empty()) { app.sched.events.push_back(e); saveSchedule(); }
  redirectHome();
}

static void handleEventDel() {
  if (!guard()) return;
  int i = idx();
  if (i >= 0 && i < (int)app.sched.events.size()) { app.sched.events.erase(app.sched.events.begin() + i); saveSchedule(); }
  redirectHome();
}

static void handleTheme() {
  if (!guard()) return;
  int t = server.arg("theme").toInt();
  if (t >= 0 && t < bg::THEME_COUNT) { app.theme = t; saveSettings(); app.redrawAll = true; }
  redirectHome();
}

static void handleSound() {
  if (!guard()) return;
  app.bass = constrain((int)server.arg("bass").toInt(), eq::MIN_DB, eq::MAX_DB);
  app.treble = constrain((int)server.arg("treble").toInt(), eq::MIN_DB, eq::MAX_DB);
  app.keyLights = server.hasArg("lights");
  int b = server.arg("bright").toInt();
  app.brightness = (b >= 10 && b <= 100) ? b : 0;
  audio::setBassTreble(app.bass, app.treble);
  saveSettings();
  app.redrawAll = true;
  redirectHome();
}

static void handleSettings() {
  if (!guard()) return;
  app.wifiSsid = server.arg("ssid");
  if (server.arg("pass").length()) app.wifiPass = server.arg("pass");
  if (server.arg("tz").length()) app.tz = server.arg("tz");
  app.extender = server.hasArg("ext");
  if (server.arg("extpass").length() >= 8) app.extenderPass = server.arg("extpass");
  String newPin = server.arg("newpin");
  bool digits = newPin.length() >= 4 && newPin.length() <= 8;
  for (char c : newPin) digits = digits && isDigit(c);
  if (digits) app.webPin = newPin;
  if (server.hasArg("clearpin")) app.webPin = "";
  if (app.extender && app.extenderPass.length() < 8) {
    app.extender = false;
    saveSettings();
    server.send(400, "text/plain", "Extender needs a password of 8 or more characters. Other settings were saved.");
    return;
  }
  saveSettings();
  server.send(200, "text/html", "<p>Saved. The speaker restarts now; reopen this page in 20 seconds.</p>");
  delay(500);
  ESP.restart();
}

// ---------------------------------------------------------------- Wi-Fi
static int clients = 0;

static void onWiFiEvent(arduino_event_id_t event, arduino_event_info_t) {
  switch (event) {
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      if (app.extender) WiFi.AP.enableNAPT(true);    // start passing traffic from the extender to the router
      break;
    case ARDUINO_EVENT_WIFI_STA_LOST_IP:
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      if (app.extender) WiFi.AP.enableNAPT(false);
      break;
    case ARDUINO_EVENT_WIFI_AP_STACONNECTED: clients++; break;
    case ARDUINO_EVENT_WIFI_AP_STADISCONNECTED: if (clients > 0) clients--; break;
    default: break;
  }
}

static void startSetupAP() {
  if (apSetup) return;
  apSetup = true;
  WiFi.softAP(SETUP_AP_NAME, SETUP_AP_PASS);
}

void begin() {
  WiFi.onEvent(onWiFiEvent);
  WiFi.setSleep(true);                              // modem sleep: needed when Bluetooth audio runs too
  if (app.wifiSsid.length() == 0) {
    WiFi.mode(WIFI_AP);
    startSetupAP();
  } else {
    WiFi.mode(app.extender ? WIFI_AP_STA : WIFI_STA);
    if (app.extender) WiFi.softAP(EXT_AP_NAME, app.extenderPass.c_str());
    WiFi.begin(app.wifiSsid.c_str(), app.wifiPass.c_str());
    wifiStartMs = millis();
  }

  server.on("/", HTTP_GET, handleRoot);
  server.on("/msg", HTTP_POST, handleMsg);
  server.on("/msg/del", HTTP_POST, handleMsgDel);
  server.on("/alarm/add", HTTP_POST, handleAlarmAdd);
  server.on("/alarm/toggle", HTTP_POST, handleAlarmToggle);
  server.on("/alarm/del", HTTP_POST, handleAlarmDel);
  server.on("/rem/add", HTTP_POST, handleRemAdd);
  server.on("/rem/del", HTTP_POST, handleRemDel);
  server.on("/event/add", HTTP_POST, handleEventAdd);
  server.on("/event/del", HTTP_POST, handleEventDel);
  server.on("/theme", HTTP_POST, handleTheme);
  server.on("/sound", HTTP_POST, handleSound);
  server.on("/settings", HTTP_POST, handleSettings);
  server.onNotFound([]() { server.send(404, "text/plain", "Not found"); });
  server.begin();
  session = String(esp_random(), HEX) + String(esp_random(), HEX);   // new cookie value at every power-on
  static const char* headers[] = {"Cookie"};
  server.collectHeaders(headers, 1);
  server.on("/login", HTTP_POST, handleLogin);
}

void loop() {
  server.handleClient();

  // Saved Wi-Fi doesn't connect within 20 s? Also open the setup Wi-Fi so it can be fixed.
  if (!apSetup && app.wifiSsid.length() && WiFi.status() != WL_CONNECTED && millis() - wifiStartMs > 20000) {
    WiFi.mode(WIFI_AP_STA);
    startSetupAP();
  }

  if (WiFi.status() == WL_CONNECTED && !timeStarted) {
    timeStarted = true;
    configTzTime(app.tz.c_str(), "pool.ntp.org", "time.google.com");
    MDNS.begin(MDNS_NAME);
    MDNS.addService("http", "tcp", 80);
  }
}

String status() {
  String s;
  if (WiFi.status() == WL_CONNECTED) s = "Wi-Fi " + WiFi.SSID() + "  " + WiFi.localIP().toString();
  else if (app.wifiSsid.length()) s = "Wi-Fi connecting to " + app.wifiSsid;
  else s = "No Wi-Fi saved";
  if (apSetup) s += "  | setup Wi-Fi: " SETUP_AP_NAME;
  if (app.extender) s += "  | extender on, " + String(clients) + " connected";
  return s;
}

String webAddress() {
  if (WiFi.status() == WL_CONNECTED) return "http://" MDNS_NAME ".local  or  http://" + WiFi.localIP().toString();
  if (apSetup) return "Join Wi-Fi " SETUP_AP_NAME " (password " SETUP_AP_PASS "), open http://192.168.4.1";
  return "";
}

bool setupMode() { return apSetup; }
int extenderClients() { return clients; }

}  // namespace net

// ---------------------------------------------------------------- time helpers used by the app
int tzOffsetSeconds() {
  time_t now = time(nullptr);
  struct tm g;
  gmtime_r(&now, &g);
  g.tm_isdst = -1;
  return (int)(now - mktime(&g));      // mktime reads g as local time, so the gap is the offset
}

bool timeValid() { return time(nullptr) > 1700000000; }
