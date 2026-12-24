// ============================================================
//  input.h - the 4 keys and the knob, turned into simple events.
// ============================================================
#pragma once
#include <Arduino.h>

namespace input {
enum Event {
  NONE,
  VOLDOWN, VOLUP, PLAY, BACK,                         // short presses
  VOLDOWN_LONG, VOLUP_LONG, PLAY_LONG, BACK_LONG,     // held for LONG_PRESS_MS
  KNOB_CW, KNOB_CCW, KNOB_PRESS, KNOB_LONG
};
void begin();
Event poll();   // returns one event per call, NONE when nothing happened
}
