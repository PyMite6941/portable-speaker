#include "input.h"
#include "config.h"

namespace input {

struct Key {
  int pin;
  Event shortEv, longEv;
  bool down;
  bool longSent;
  uint32_t changedAt;
};

static Key keys[] = {
  {PIN_KEY_VOLDOWN, VOLDOWN, VOLDOWN_LONG, false, false, 0},
  {PIN_KEY_VOLUP,   VOLUP,   VOLUP_LONG,   false, false, 0},
  {PIN_KEY_PLAY,    PLAY,    PLAY_LONG,    false, false, 0},
  {PIN_KEY_BACK,    BACK,    BACK_LONG,    false, false, 0},
  {PIN_ENC_SW,      KNOB_PRESS, KNOB_LONG, false, false, 0},
};
static const int NKEYS = sizeof(keys) / sizeof(keys[0]);

// Knob: counted in an interrupt, because turning fast can be quicker than loop()
static volatile int knobSteps = 0;
static volatile uint32_t lastKnobUs = 0;

static void IRAM_ATTR onKnob() {
  uint32_t now = micros();
  if (now - lastKnobUs < 1500) return;          // ignore contact bounce
  lastKnobUs = now;
  if (digitalRead(PIN_ENC_DT) != digitalRead(PIN_ENC_CLK)) knobSteps++; else knobSteps--;
}

void begin() {
  for (int i = 0; i < NKEYS; i++) pinMode(keys[i].pin, INPUT_PULLUP);
  pinMode(PIN_ENC_CLK, INPUT);   // 34/35 have no internal pull-up: the KY-040 board has them
  pinMode(PIN_ENC_DT, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_CLK), onKnob, FALLING);
}

Event poll() {
  // knob first
  noInterrupts();
  int steps = knobSteps;
  if (steps > 0) knobSteps--; else if (steps < 0) knobSteps++;
  interrupts();
  if (steps > 0) return KNOB_CW;
  if (steps < 0) return KNOB_CCW;

  uint32_t now = millis();
  for (int i = 0; i < NKEYS; i++) {
    Key& k = keys[i];
    bool down = digitalRead(k.pin) == LOW;
    if (down != k.down && now - k.changedAt > 25) {      // 25 ms debounce
      k.down = down;
      k.changedAt = now;
      if (down) { k.longSent = false; }
      else if (!k.longSent) return k.shortEv;            // released before the long-press time
    }
    if (k.down && !k.longSent && now - k.changedAt >= LONG_PRESS_MS) {
      k.longSent = true;
      return k.longEv;
    }
  }
  return NONE;
}

}  // namespace input
