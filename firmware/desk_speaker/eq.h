// ============================================================
//  eq.h - bass and treble controls (plain C++, no Arduino needed,
//  so the maths can be tested on a computer: see ../tests/test_eq.cpp)
//
//  How it works, in short:
//    * A "biquad" is a tiny formula that remembers the last 2 input and
//      output samples. With the right 5 numbers it boosts or cuts a part
//      of the sound. We use three of them per channel:
//        1. high-pass at 70 Hz   -> throws away rumble the small speaker can't play
//                                   (it only wastes battery and makes the cone rattle)
//        2. low shelf at 200 Hz  -> the BASS control
//        3. high shelf at 4 kHz  -> the TREBLE control
//    * Boosting can push a sample past the 16-bit limit and crackle, so the
//      whole sound is first turned down by the biggest boost ("headroom").
//  The 5 numbers come from the well-known "Audio EQ Cookbook" by R. Bristow-Johnson.
// ============================================================
#pragma once
#include <stdint.h>
#include <stddef.h>

namespace eq {

const int MIN_DB = -6;
const int MAX_DB = 6;

struct Biquad {
  float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
  float x1[2] = {0, 0}, x2[2] = {0, 0}, y1[2] = {0, 0}, y2[2] = {0, 0};   // memory per channel

  void lowShelf(float fs, float f0, float gainDb);
  void highShelf(float fs, float f0, float gainDb);
  void highPass(float fs, float f0);
  float run(float x, int ch);
  float responseDb(float fs, float f) const;   // how loud a tone at f comes out (for tests and the screen)
  void reset();
};

class Equalizer {
 public:
  void set(int bassDb, int trebleDb);      // -6..+6
  void setRate(float sampleRate);           // 44100 or 48000 (the phone decides)
  int bass() const { return bass_; }
  int treble() const { return treble_; }
  // samples: 16-bit stereo, left/right/left/right..., frames = number of L+R pairs
  void process(int16_t* samples, size_t frames);
  float responseDb(float f) const;          // whole chain, including the headroom
 private:
  void update();
  float fs_ = 44100;
  int bass_ = 0, treble_ = 0;
  float headroom_ = 1.0f;
  Biquad hp_, low_, high_;
};

}  // namespace eq
