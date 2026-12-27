#include "backlight.h"
#include "config.h"
#include "app.h"
#include "power.h"

namespace backlight {

static float light = 50;          // smoothed light level, percent
static int duty = 255;
static uint32_t lastMs = 0;

void begin() {
  ledcAttach(PIN_TFT_LED, 5000, 8);      // 5 kHz, 8-bit (0..255): too fast to see flicker
  ledcWrite(PIN_TFT_LED, 255);
}

void loop() {
  uint32_t now = millis();
  if (now - lastMs < 100) return;
  lastMs = now;

  // LDR from 3.3 V to the pin, 10k from the pin to GND: more light = higher voltage
  float raw = analogRead(PIN_LIGHT) * 100.0f / 4095.0f;
  light += (raw - light) * 0.05f;        // smooth it, so a passing hand doesn't flash the screen

  int target;
  if (app.ringingAlarm >= 0) {
    target = 255;                        // alarm: full brightness so you can see it
  } else if (app.brightness == 0) {      // auto
    float level = light / 100.0f;
    target = 10 + (int)(245 * level * level);   // squared: our eyes notice changes in the dark more
  } else {
    target = app.brightness * 255 / 100;
  }
  if (app.ringingAlarm < 0) target = target * power::screenLevel() / 100;   // dim or off when nobody uses it
  duty += (target - duty) / 4;            // fade gently instead of jumping
  if (abs(target - duty) < 4) duty = target;
  ledcWrite(PIN_TFT_LED, duty);
}

int lightPercent() { return (int)light; }
int dutyPercent() { return duty * 100 / 255; }

}  // namespace backlight
