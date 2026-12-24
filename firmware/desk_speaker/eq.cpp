#include "eq.h"
#include <math.h>

namespace eq {

static const float PI_F = 3.14159265f;

void Biquad::lowShelf(float fs, float f0, float gainDb) {
  float A = powf(10.0f, gainDb / 40.0f);
  float w = 2 * PI_F * f0 / fs, c = cosf(w), s = sinf(w);
  float alpha = s / 2 * sqrtf(2.0f);         // shelf slope S = 1
  float sq = 2 * sqrtf(A) * alpha;
  float a0 = (A + 1) + (A - 1) * c + sq;
  b0 = A * ((A + 1) - (A - 1) * c + sq) / a0;
  b1 = 2 * A * ((A - 1) - (A + 1) * c) / a0;
  b2 = A * ((A + 1) - (A - 1) * c - sq) / a0;
  a1 = -2 * ((A - 1) + (A + 1) * c) / a0;
  a2 = ((A + 1) + (A - 1) * c - sq) / a0;
}

void Biquad::highShelf(float fs, float f0, float gainDb) {
  float A = powf(10.0f, gainDb / 40.0f);
  float w = 2 * PI_F * f0 / fs, c = cosf(w), s = sinf(w);
  float alpha = s / 2 * sqrtf(2.0f);
  float sq = 2 * sqrtf(A) * alpha;
  float a0 = (A + 1) - (A - 1) * c + sq;
  b0 = A * ((A + 1) + (A - 1) * c + sq) / a0;
  b1 = -2 * A * ((A - 1) + (A + 1) * c) / a0;
  b2 = A * ((A + 1) + (A - 1) * c - sq) / a0;
  a1 = 2 * ((A - 1) - (A + 1) * c) / a0;
  a2 = ((A + 1) - (A - 1) * c - sq) / a0;
}

void Biquad::highPass(float fs, float f0) {
  float w = 2 * PI_F * f0 / fs, c = cosf(w), s = sinf(w);
  float alpha = s / (2 * 0.7071f);           // Q = 0.707: smooth, no bump
  float a0 = 1 + alpha;
  b0 = (1 + c) / 2 / a0;
  b1 = -(1 + c) / a0;
  b2 = (1 + c) / 2 / a0;
  a1 = -2 * c / a0;
  a2 = (1 - alpha) / a0;
}

float Biquad::run(float x, int ch) {
  float y = b0 * x + b1 * x1[ch] + b2 * x2[ch] - a1 * y1[ch] - a2 * y2[ch];
  x2[ch] = x1[ch]; x1[ch] = x;
  y2[ch] = y1[ch]; y1[ch] = y;
  return y;
}

void Biquad::reset() {
  for (int i = 0; i < 2; i++) x1[i] = x2[i] = y1[i] = y2[i] = 0;
}

float Biquad::responseDb(float fs, float f) const {
  // Put e^{-jw} into the formula and take the size of the answer.
  float w = 2 * PI_F * f / fs;
  float cr1 = cosf(w), ci1 = -sinf(w), cr2 = cosf(2 * w), ci2 = -sinf(2 * w);
  float nr = b0 + b1 * cr1 + b2 * cr2, ni = b1 * ci1 + b2 * ci2;
  float dr = 1 + a1 * cr1 + a2 * cr2, di = a1 * ci1 + a2 * ci2;
  float mag = sqrtf((nr * nr + ni * ni) / (dr * dr + di * di));
  return 20 * log10f(mag);
}

static int clampDb(int v) { return v < MIN_DB ? MIN_DB : (v > MAX_DB ? MAX_DB : v); }

void Equalizer::set(int bassDb, int trebleDb) {
  bass_ = clampDb(bassDb);
  treble_ = clampDb(trebleDb);
  update();
}

void Equalizer::setRate(float sampleRate) {
  if (sampleRate > 8000) fs_ = sampleRate;
  update();
}

void Equalizer::update() {
  hp_.highPass(fs_, 70);
  low_.lowShelf(fs_, 200, (float)bass_);
  high_.highShelf(fs_, 4000, (float)treble_);
  int boost = bass_ > treble_ ? bass_ : treble_;
  if (boost < 0) boost = 0;
  headroom_ = powf(10.0f, -boost / 20.0f);
}

void Equalizer::process(int16_t* s, size_t frames) {
  for (size_t i = 0; i < frames * 2; i++) {
    int ch = i & 1;
    float x = s[i] * headroom_;
    x = hp_.run(x, ch);
    if (bass_) x = low_.run(x, ch);
    if (treble_) x = high_.run(x, ch);
    if (x > 32767.0f) x = 32767.0f;          // last safety net against crackle
    if (x < -32768.0f) x = -32768.0f;
    s[i] = (int16_t)x;
  }
}

float Equalizer::responseDb(float f) const {
  float db = 20 * log10f(headroom_) + hp_.responseDb(fs_, f);
  if (bass_) db += low_.responseDb(fs_, f);
  if (treble_) db += high_.responseDb(fs_, f);
  return db;
}

}  // namespace eq
