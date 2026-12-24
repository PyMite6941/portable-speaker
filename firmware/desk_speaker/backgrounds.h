// ============================================================
//  backgrounds.h - "cool display backgrounds", drawn by maths, not pictures.
//
//  Each theme is a function colour = f(x, y). Because of that, any small
//  rectangle can be redrawn exactly (for example behind the clock digits
//  when they change), and "glass cards" can be blended on top of it.
// ============================================================
#pragma once
#include <Adafruit_GFX.h>
#include <Adafruit_SPITFT.h>

namespace bg {

// STUDIO is the house style: warm white, grey details, orange highlights (matches the case).
enum Theme { STUDIO, SUNSET, NIGHT_SKY, RETRO_GRID, OCEAN, PAPER, AURORA, THEME_COUNT };

const char* name(int theme);
uint16_t color(int theme, int x, int y);                     // RGB565 colour of one pixel
void draw(Adafruit_SPITFT& tft, int theme, int x, int y, int w, int h);
// Draw a rounded "glass card": the background blended with `tint` (alpha 0..255).
void card(Adafruit_SPITFT& tft, int theme, int x, int y, int w, int h, uint16_t tint, uint8_t alpha, int radius = 10);
// Small animation step (twinkling stars, moving aurora). Cheap: a few pixels per call.
void animate(Adafruit_SPITFT& tft, int theme, uint32_t ms, int skipX, int skipY, int skipW, int skipH);
// Text colour that reads well on this theme's cards
uint16_t textColor(int theme);
uint16_t accentColor(int theme);
uint16_t cardTint(int theme);
bool isLight(int theme);                                      // light themes get an outline on cards

inline uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3);
}

}  // namespace bg
