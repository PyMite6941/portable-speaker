#include "backgrounds.h"
#include "config.h"
#include <math.h>

namespace bg {

static const char* NAMES[THEME_COUNT] = {"Studio", "Sunset", "Night sky", "Retro grid", "Ocean", "Paper", "Aurora"};
const char* name(int t) { return (t >= 0 && t < THEME_COUNT) ? NAMES[t] : "?"; }

// Mix two colours given as r,g,b (0..255). k = 0..255
static inline uint8_t mix(uint8_t a, uint8_t b, int k) { return a + ((b - a) * k) / 255; }

// Cheap repeatable "random" number from a position (same input = same output)
static inline uint32_t hash(int x, int y) {
  uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
  h = (h ^ (h >> 13)) * 1274126177u;
  return h ^ (h >> 16);
}

// House style. Colours are kept here in one place so the screen matches the printed case:
//   white   246,244,240   (case: white PLA)
//   grey    200,197,192   (case: light grey PLA for the grille and key tray)
//   dark     34, 34, 34   (text)
//   orange  240,110, 30   (Back key, knob ring, highlights)
static void studio(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  r = 246; g = 244; b = 240;
  if (x % 16 == 8 && y % 16 == 8) { r = 214; g = 211; b = 206; }     // soft dot grid
  if (y >= SCREEN_H - 14) { r = 228; g = 225; b = 220; }              // grey strip under the page dots
  if (y < 4 && x < 64) { r = 240; g = 110; b = 30; }                  // small orange tab, top left
}

static void sunset(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  int k = y * 255 / SCREEN_H;                                   // purple at top -> orange at bottom
  r = mix(40, 255, k); g = mix(10, 120, k); b = mix(90, 60, k);
  // sun: circle near the bottom, cut by stripes like an 80s poster
  int dx = x - SCREEN_W / 2, dy = y - (SCREEN_H - 70);
  if (dx * dx + dy * dy < 60 * 60 && !(y > SCREEN_H - 90 && (y / 6) % 2 == 0)) {
    r = 255; g = mix(220, 80, (y - (SCREEN_H - 130)) * 255 / 120); b = 90;
  }
}

static void nightSky(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  int k = y * 255 / SCREEN_H;
  r = mix(5, 20, k); g = mix(8, 30, k); b = mix(30, 80, k);
  uint32_t h = hash(x, y);
  if (h % 500 == 0) { uint8_t s = 120 + (h >> 24) % 136; r = g = b = s; }   // stars
}

static void retroGrid(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  const int horizon = SCREEN_H * 55 / 100;
  if (y < horizon) {                                            // sky
    int k = y * 255 / horizon;
    r = mix(10, 120, k); g = mix(0, 20, k); b = mix(40, 110, k);
    return;
  }
  float d = (float)(y - horizon) + 1.0f;                        // distance below the horizon
  r = 20; g = 0; b = 40;
  float z = 800.0f / d;                                         // depth
  bool hLine = fmodf(z, 24.0f) < 1.6f;                          // lines across
  float xs = (x - SCREEN_W / 2) * z / 200.0f;                   // lines towards the middle
  bool vLine = fabsf(fmodf(xs + 1000.0f, 24.0f)) < 1.2f;
  if (hLine || vLine) { r = 255; g = 40; b = 200; }
}

static void ocean(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  int k = y * 255 / SCREEN_H;
  r = mix(120, 0, k); g = mix(200, 60, k); b = mix(255, 120, k);
  float wave = sinf(x * 0.05f + y * 0.02f) * 6 + sinf(x * 0.013f) * 10;
  if (fmodf(y + wave + 400, 38.0f) < 3.0f) { r = mix(r, 255, 120); g = mix(g, 255, 120); b = mix(b, 255, 120); }
}

static void paper(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  r = 244; g = 238; b = 226;                                    // warm notebook paper
  if (x % 12 == 6 && y % 12 == 6) { r = 205; g = 196; b = 180; }   // dot grid
  if (x > 14 && x < 17) { r = 230; g = 150; b = 150; }          // red margin line
}

static void aurora(int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  int k = y * 255 / SCREEN_H;
  r = mix(2, 10, k); g = mix(10, 20, k); b = mix(25, 40, k);
  float band = sinf(x * 0.03f) * 30 + 110;                      // wavy curtain of light
  float dist = fabsf(y - band);
  if (dist < 60) {
    int a = (int)(255 * (1.0f - dist / 60.0f)) * ((hash(x, 0) % 4) + 6) / 9;
    r = mix(r, 60, a); g = mix(g, 255, a); b = mix(b, 170, a);
  }
}

static void rgbAt(int t, int x, int y, uint8_t& r, uint8_t& g, uint8_t& b) {
  switch (t) {
    case STUDIO: studio(x, y, r, g, b); break;
    case SUNSET: sunset(x, y, r, g, b); break;
    case NIGHT_SKY: nightSky(x, y, r, g, b); break;
    case RETRO_GRID: retroGrid(x, y, r, g, b); break;
    case OCEAN: ocean(x, y, r, g, b); break;
    case PAPER: paper(x, y, r, g, b); break;
    default: aurora(x, y, r, g, b); break;
  }
}

uint16_t color(int t, int x, int y) {
  uint8_t r, g, b;
  rgbAt(t, x, y, r, g, b);
  return rgb(r, g, b);
}

// Shared drawing loop: one row at a time, pushed to the screen in one go (fast).
static void drawBlend(Adafruit_SPITFT& tft, int t, int x0, int y0, int w, int h,
                      uint16_t tint, uint8_t alpha, int radius) {
  if (x0 < 0) { w += x0; x0 = 0; }
  if (y0 < 0) { h += y0; y0 = 0; }
  if (x0 + w > SCREEN_W) w = SCREEN_W - x0;
  if (y0 + h > SCREEN_H) h = SCREEN_H - y0;
  if (w <= 0 || h <= 0) return;
  uint8_t tr = (tint >> 8) & 0xF8, tg = (tint >> 3) & 0xFC, tb = (tint << 3) & 0xF8;
  static uint16_t line[SCREEN_W];
  tft.startWrite();
  tft.setAddrWindow(x0, y0, w, h);
  for (int y = y0; y < y0 + h; y++) {
    for (int x = x0; x < x0 + w; x++) {
      uint8_t r, g, b;
      rgbAt(t, x, y, r, g, b);
      bool inside = true;
      if (radius > 0) {                       // round the card's corners
        int cx = (x < x0 + radius) ? x0 + radius : (x >= x0 + w - radius ? x0 + w - radius - 1 : x);
        int cy = (y < y0 + radius) ? y0 + radius : (y >= y0 + h - radius ? y0 + h - radius - 1 : y);
        int dx = x - cx, dy = y - cy;
        inside = dx * dx + dy * dy <= radius * radius;
      }
      if (alpha && inside) { r = mix(r, tr, alpha); g = mix(g, tg, alpha); b = mix(b, tb, alpha); }
      line[x - x0] = rgb(r, g, b);
    }
    tft.writePixels(line, w);
  }
  tft.endWrite();
}

void draw(Adafruit_SPITFT& tft, int t, int x, int y, int w, int h) { drawBlend(tft, t, x, y, w, h, 0, 0, 0); }

void card(Adafruit_SPITFT& tft, int t, int x, int y, int w, int h, uint16_t tint, uint8_t alpha, int radius) {
  drawBlend(tft, t, x, y, w, h, tint, alpha, radius);
}

void animate(Adafruit_SPITFT& tft, int t, uint32_t ms, int sx, int sy, int sw, int sh) {
  if (t == NIGHT_SKY) {                        // a few stars change brightness
    for (int i = 0; i < 6; i++) {
      int x = random(SCREEN_W), y = random(SCREEN_H);
      if (x >= sx && x < sx + sw && y >= sy && y < sy + sh) continue;   // don't draw on the card
      if (hash(x, y) % 500 == 0) tft.drawPixel(x, y, (ms / 100 + i) % 2 ? 0xFFFF : rgb(90, 90, 120));
    }
  }
  // YOUR TURN: add a shooting star, rain on the ocean, or a scrolling grid for RETRO_GRID.
  // Only animate areas that are not under a card, or redraw the card text afterwards.
}

bool isLight(int t) { return t == PAPER || t == STUDIO; }
uint16_t textColor(int t) { return isLight(t) ? rgb(34, 34, 34) : 0xFFFF; }
uint16_t accentColor(int t) {
  switch (t) {
    case STUDIO: return rgb(240, 110, 30);
    case SUNSET: return rgb(255, 170, 60);
    case NIGHT_SKY: return rgb(150, 190, 255);
    case RETRO_GRID: return rgb(255, 60, 210);
    case OCEAN: return rgb(120, 255, 240);
    case PAPER: return rgb(230, 110, 40);
    default: return rgb(90, 255, 180);
  }
}
uint16_t cardTint(int t) { return isLight(t) ? 0xFFFF : 0x0000; }

}  // namespace bg
