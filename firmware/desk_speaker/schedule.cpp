#include "schedule.h"
#include <algorithm>
#include <cstdlib>
#include <sstream>

namespace sched {

bool alarmFiresAt(const Alarm& a, const std::tm& local) {
  if (!a.enabled) return false;
  if (local.tm_hour != a.hour || local.tm_min != a.minute) return false;
  if (a.days == 0) return true;                       // "once"
  return (a.days >> local.tm_wday) & 1;
}

int minutesUntilNextAlarm(const Schedule& s, const std::tm& now, int* indexOut) {
  int best = -1, bestIndex = -1;
  int nowMin = now.tm_hour * 60 + now.tm_min;
  for (size_t i = 0; i < s.alarms.size(); i++) {
    const Alarm& a = s.alarms[i];
    if (!a.enabled) continue;
    int alarmMin = a.hour * 60 + a.minute;
    for (int d = 0; d <= 7; d++) {
      int wday = (now.tm_wday + d) % 7;
      bool dayOk = (a.days == 0) || ((a.days >> wday) & 1);
      int minutes = d * 1440 + alarmMin - nowMin;
      if (dayOk && minutes > 0) {
        if (best < 0 || minutes < best) { best = minutes; bestIndex = (int)i; }
        break;
      }
    }
  }
  if (indexOut) *indexOut = bestIndex;
  return best;
}

std::vector<int> dueReminders(const Schedule& s, int64_t now) {
  std::vector<int> out;
  for (size_t i = 0; i < s.reminders.size(); i++)
    if (!s.reminders[i].done && s.reminders[i].at <= now) out.push_back((int)i);
  return out;
}

int64_t localDay(int64_t t, int tzOffsetSec) {
  int64_t x = t + tzOffsetSec;
  return (x >= 0) ? x / 86400 : (x - 86399) / 86400;   // floor, also for negative numbers
}

int daysUntil(int64_t at, int64_t now, int tzOffsetSec) {
  return (int)(localDay(at, tzOffsetSec) - localDay(now, tzOffsetSec));
}

int nextEvent(const Schedule& s, int64_t now, int tzOffsetSec) {
  int best = -1;
  for (size_t i = 0; i < s.events.size(); i++) {
    if (daysUntil(s.events[i].at, now, tzOffsetSec) < 0) continue;   // already over
    if (best < 0 || s.events[i].at < s.events[best].at) best = (int)i;
  }
  return best;
}

void addMessage(Schedule& s, int64_t at, const std::string& text) {
  Message m;
  m.at = at;
  m.text = clean(text);
  if (m.text.empty()) return;
  s.messages.insert(s.messages.begin(), m);            // newest first
  if (s.messages.size() > MAX_MESSAGES) s.messages.resize(MAX_MESSAGES);
}

int unreadMessages(const Schedule& s) {
  int n = 0;
  for (const auto& m : s.messages) n += m.read ? 0 : 1;
  return n;
}

void dropOldEvents(Schedule& s, int64_t now, int tzOffsetSec) {
  s.events.erase(std::remove_if(s.events.begin(), s.events.end(),
                                [&](const Event& e) { return daysUntil(e.at, now, tzOffsetSec) < 0; }),
                 s.events.end());
}

std::string clean(const std::string& in) {
  std::string out;
  for (char c : in) {
    if (c == '|' || c == '\n' || c == '\r') c = ' ';
    out += c;
    if (out.size() >= MAX_TEXT) break;
  }
  size_t a = out.find_first_not_of(' ');
  size_t b = out.find_last_not_of(' ');
  return (a == std::string::npos) ? "" : out.substr(a, b - a + 1);
}

// One line per item, fields split by |. The text field is always last.
//   A|hour|minute|days|enabled|label
//   R|at|done|text
//   E|at|title
//   M|at|read|text
std::string serialize(const Schedule& s) {
  std::ostringstream o;
  for (const auto& a : s.alarms)
    o << "A|" << (int)a.hour << "|" << (int)a.minute << "|" << (int)a.days << "|" << (a.enabled ? 1 : 0) << "|" << clean(a.label) << "\n";
  for (const auto& r : s.reminders) o << "R|" << r.at << "|" << (r.done ? 1 : 0) << "|" << clean(r.text) << "\n";
  for (const auto& e : s.events) o << "E|" << e.at << "|" << clean(e.title) << "\n";
  for (const auto& m : s.messages) o << "M|" << m.at << "|" << (m.read ? 1 : 0) << "|" << clean(m.text) << "\n";
  return o.str();
}

static std::vector<std::string> split(const std::string& line, size_t maxParts) {
  std::vector<std::string> parts;
  size_t start = 0;
  while (parts.size() + 1 < maxParts) {
    size_t bar = line.find('|', start);
    if (bar == std::string::npos) break;
    parts.push_back(line.substr(start, bar - start));
    start = bar + 1;
  }
  parts.push_back(line.substr(start));
  return parts;
}

static bool toInt(const std::string& s, long long& out) {
  if (s.empty()) return false;
  char* end = nullptr;
  out = strtoll(s.c_str(), &end, 10);
  return end && *end == '\0';
}

bool parse(const std::string& text, Schedule& out) {
  Schedule s;
  std::istringstream in(text);
  std::string line;
  bool ok = true;
  while (std::getline(in, line)) {
    if (line.empty()) continue;
    long long v1, v2, v3, v4;
    if (line[0] == 'A') {
      auto p = split(line, 6);
      if (p.size() == 6 && toInt(p[1], v1) && toInt(p[2], v2) && toInt(p[3], v3) && toInt(p[4], v4) &&
          v1 >= 0 && v1 < 24 && v2 >= 0 && v2 < 60 && v3 >= 0 && v3 < 128 && s.alarms.size() < MAX_ALARMS) {
        Alarm a; a.hour = (uint8_t)v1; a.minute = (uint8_t)v2; a.days = (uint8_t)v3; a.enabled = v4 != 0; a.label = clean(p[5]);
        s.alarms.push_back(a);
      } else ok = false;
    } else if (line[0] == 'R') {
      auto p = split(line, 4);
      if (p.size() == 4 && toInt(p[1], v1) && toInt(p[2], v2) && s.reminders.size() < MAX_REMINDERS) {
        Reminder r; r.at = v1; r.done = v2 != 0; r.text = clean(p[3]);
        s.reminders.push_back(r);
      } else ok = false;
    } else if (line[0] == 'E') {
      auto p = split(line, 3);
      if (p.size() == 3 && toInt(p[1], v1) && s.events.size() < MAX_EVENTS) {
        Event e; e.at = v1; e.title = clean(p[2]);
        s.events.push_back(e);
      } else ok = false;
    } else if (line[0] == 'M') {
      auto p = split(line, 4);
      if (p.size() == 4 && toInt(p[1], v1) && toInt(p[2], v2) && s.messages.size() < MAX_MESSAGES) {
        Message m; m.at = v1; m.read = v2 != 0; m.text = clean(p[3]);
        s.messages.push_back(m);
      } else ok = false;
    } else ok = false;
  }
  out = s;
  return ok;   // false = some lines were skipped (the good ones are still loaded)
}

}  // namespace sched
