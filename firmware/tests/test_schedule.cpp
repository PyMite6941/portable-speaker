// Tests for schedule.cpp. Run on any computer:
//   g++ -std=c++17 -Wall -I../desk_speaker test_schedule.cpp ../desk_speaker/schedule.cpp -o t && ./t
#include <cassert>
#include <cstdio>
#include "schedule.h"
using namespace sched;

static std::tm at(int wday, int h, int m) { std::tm t{}; t.tm_wday = wday; t.tm_hour = h; t.tm_min = m; return t; }
static int checks = 0;
#define CHECK(x) do { checks++; if (!(x)) { printf("FAIL line %d: %s\n", __LINE__, #x); return 1; } } while (0)

int main() {
  const int BKK = 7 * 3600;
  // --- alarms ---
  Alarm a; a.hour = 7; a.minute = 30; a.days = 0x3E;                  // weekdays
  CHECK(alarmFiresAt(a, at(1, 7, 30)));                               // Monday 07:30
  CHECK(!alarmFiresAt(a, at(0, 7, 30)));                              // Sunday: no
  CHECK(!alarmFiresAt(a, at(1, 7, 31)));
  a.enabled = false; CHECK(!alarmFiresAt(a, at(1, 7, 30))); a.enabled = true;
  Alarm once; once.hour = 6; once.minute = 0; once.days = 0;
  CHECK(alarmFiresAt(once, at(6, 6, 0)));                             // "once" rings any day

  Schedule s; s.alarms.push_back(a);
  int idx = -2;
  CHECK(minutesUntilNextAlarm(s, at(1, 7, 0), &idx) == 30 && idx == 0);   // Monday 07:00 -> 30 min
  CHECK(minutesUntilNextAlarm(s, at(5, 8, 0), &idx) == 3 * 1440 - 30);    // Friday 08:00 -> Monday 07:30
  CHECK(minutesUntilNextAlarm(s, at(1, 7, 30), &idx) == 1440);            // exactly now -> tomorrow
  Schedule none; CHECK(minutesUntilNextAlarm(none, at(1, 7, 0), &idx) == -1 && idx == -1);

  // --- days and events (Bangkok, UTC+7) ---
  int64_t now = 1798070400;              // 2026-12-24 00:00 UTC = 07:00 Bangkok
  CHECK(daysUntil(now + 3600, now, BKK) == 0);
  CHECK(daysUntil(now + 17 * 3600 + 1, now, BKK) == 1);                    // after Bangkok midnight
  CHECK(daysUntil(now - 8 * 3600, now, BKK) == -1);
  s.events.push_back({now + 8 * 86400, "Exam"});
  s.events.push_back({now - 2 * 86400, "Old"});
  s.events.push_back({now + 2 * 86400, "Party"});
  CHECK(nextEvent(s, now, BKK) == 2);
  dropOldEvents(s, now, BKK);
  CHECK(s.events.size() == 2);

  // --- reminders ---
  s.reminders.push_back({now - 10, "Water plants", false});
  s.reminders.push_back({now + 100, "Later", false});
  s.reminders.push_back({now - 99, "Done one", true});
  auto due = dueReminders(s, now);
  CHECK(due.size() == 1 && due[0] == 0);

  // --- messages ---
  for (int i = 0; i < 15; i++) addMessage(s, now + i, "msg " + std::to_string(i));
  CHECK(s.messages.size() == MAX_MESSAGES && s.messages[0].text == "msg 14");
  CHECK(unreadMessages(s) == (int)MAX_MESSAGES);
  addMessage(s, now, "   ");                                              // empty after cleaning: ignored
  CHECK(s.messages[0].text == "msg 14");

  // --- cleaning text ---
  CHECK(clean("  a|b\nc  ") == "a b c");
  CHECK(clean(std::string(200, 'x')).size() == MAX_TEXT);

  // --- save and load round trip ---
  s.alarms[0].label = "Wake | up";
  std::string text = serialize(s);
  Schedule back;
  CHECK(parse(text, back));
  CHECK(back.alarms.size() == 1 && back.alarms[0].label == "Wake   up" && back.alarms[0].days == 0x3E);
  CHECK(back.events.size() == 2 && back.reminders.size() == 3 && back.messages.size() == MAX_MESSAGES);
  CHECK(serialize(back) == serialize(back));
  Schedule bad;
  CHECK(!parse("A|99|0|1|1|x\nE|notanumber|y\nE|5|ok\n", bad));           // bad lines skipped
  CHECK(bad.events.size() == 1 && bad.alarms.empty());

  printf("all %d checks passed\n", checks);
  return 0;
}
