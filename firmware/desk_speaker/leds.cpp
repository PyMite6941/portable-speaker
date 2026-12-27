#include "leds.h"
#include "config.h"
#include "app.h"
#include "power.h"
#include <Adafruit_NeoPixel.h>

namespace leds {

static Adafruit_NeoPixel strip(KEY_LED_COUNT, PIN_KEY_LEDS, NEO_GRB + NEO_KHZ800);
static uint32_t flashUntil[KEY_LED_COUNT] = {0};
static uint32_t lastShow = 0;

void begin() {
  strip.begin();
  strip.setBrightness(KEY_LED_BRIGHT);
  strip.clear();
  strip.show();
}

void flash(int key) {
  if (key >= 0 && key < KEY_LED_COUNT) flashUntil[key] = millis() + 120;
}

void loop() {
  uint32_t now = millis();
  if (now - lastShow < 30) return;          // about 33 updates a second is plenty
  lastShow = now;
  for (int i = 0; i < KEY_LED_COUNT; i++) {
    uint32_t c = 0;
    if (app.ringingAlarm >= 0) {
      int wave = (now / 4) % 512;           // 0..511, up then down
      int level = wave < 256 ? wave : 511 - wave;
      c = strip.Color(level, level * 110 / 255, level * 30 / 255);   // pulsing orange
    } else if (app.keyLights && !power::screenIsOff()) {
      c = (int32_t)(flashUntil[i] - now) > 0 ? strip.Color(255, 255, 255)
                                             : strip.Color(240, 110, 30);   // house orange
    }
    strip.setPixelColor(i, c);
  }
  strip.show();
}

}  // namespace leds
