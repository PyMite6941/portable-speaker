// ============================================================
//  schedule.h - alarms, reminders, events and messages.
//
//  Plain C++ on purpose: no Arduino code in here, so tests/test_schedule.cpp
//  can check it on a laptop (g++) or on GitHub, without an ESP32.
// ============================================================
#pragma once
#include <stdint.h>
#include <ctime>
#include <string>
#include <vector>

namespace sched {

// days: bit 0 = Sunday ... bit 6 = Saturday (same numbering as tm_wday).
// days == 0 means "once": it rings the next time that clock time comes, then turns itself off.
struct Alarm {
  uint8_t hour = 7, minute = 0;
  uint8_t days = 0x3E;          // Monday-Friday
  bool enabled = true;
  std::string label = "Alarm";
};

struct Reminder {               // "remind me at this moment"
  int64_t at = 0;               // unix time (seconds)
  std::string text;
  bool done = false;
};

struct Event {                  // "something happening on this day", shown as a countdown
  int64_t at = 0;
  std::string title;
};

struct Message {                // typed on the phone web page, shown on the screen
  int64_t at = 0;
  std::string text;
  bool read = false;
};

struct Schedule {
  std::vector<Alarm> alarms;
  std::vector<Reminder> reminders;
  std::vector<Event> events;
  std::vector<Message> messages;
};

const size_t MAX_ALARMS = 10, MAX_REMINDERS = 20, MAX_EVENTS = 20, MAX_MESSAGES = 10;
const size_t MAX_TEXT = 60;

bool alarmFiresAt(const Alarm& a, const std::tm& local);
int minutesUntilNextAlarm(const Schedule& s, const std::tm& now, int* indexOut);
std::vector<int> dueReminders(const Schedule& s, int64_t now);
int64_t localDay(int64_t t, int tzOffsetSec);
int daysUntil(int64_t at, int64_t now, int tzOffsetSec);
int nextEvent(const Schedule& s, int64_t now, int tzOffsetSec);
void addMessage(Schedule& s, int64_t at, const std::string& text);   // keeps the newest MAX_MESSAGES
int unreadMessages(const Schedule& s);
void dropOldEvents(Schedule& s, int64_t now, int tzOffsetSec);        // events from before today
std::string clean(const std::string& in);                            // strip | and newlines, cut to MAX_TEXT
std::string serialize(const Schedule& s);
bool parse(const std::string& text, Schedule& out);

}  // namespace sched
