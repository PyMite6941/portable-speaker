// Host test for the bass/treble maths.  Run:
//   g++ -std=c++17 -Wall -Wextra -I../desk_speaker test_eq.cpp ../desk_speaker/eq.cpp -o test_eq && ./test_eq
#include "eq.h"
#include <cmath>
#include <cstdio>
#include <vector>

static int fails = 0, checks = 0;
static void near(const char* what, float got, float want, float tol) {
  checks++;
  if (std::fabs(got - want) > tol) { fails++; printf("FAIL %s: got %.2f want %.2f\n", what, got, want); }
}
static void check(const char* what, bool ok) { checks++; if (!ok) { fails++; printf("FAIL %s\n", what); } }

int main() {
  eq::Equalizer e;
  e.setRate(44100);

  e.set(0, 0);                              // flat: middle and top untouched, rumble removed
  near("flat 1 kHz", e.responseDb(1000), 0, 0.3f);
  near("flat 10 kHz", e.responseDb(10000), 0, 0.3f);
  check("flat 30 Hz cut by the high-pass", e.responseDb(30) < -12);

  e.set(6, 0);                              // bass +6: low notes louder than the middle by ~6 dB
  float lowVsMid = e.responseDb(100) - e.responseDb(2000);
  check("bass +6 lifts 100 Hz over 2 kHz", lowVsMid > 3.5f && lowVsMid < 6.5f);
  check("bass +6 leaves room (never above 0 dB)", e.responseDb(120) < 0.5f);

  e.set(0, 6);
  near("treble +6 at 14 kHz vs 1 kHz", e.responseDb(14000) - e.responseDb(1000), 6, 1.0f);

  e.set(-6, -6);
  check("bass -6 cuts 100 Hz", e.responseDb(100) < -3);
  check("treble -6 cuts 12 kHz", e.responseDb(12000) < -4);

  e.set(20, -20);
  check("clamped to +6/-6", e.bass() == 6 && e.treble() == -6);

  // a full-scale 200 Hz wave with bass +6 must not wrap around (crackle)
  e.set(6, 6);
  std::vector<int16_t> buf(2 * 4410);
  for (size_t i = 0; i < buf.size() / 2; i++) {
    int16_t v = (int16_t)(32000 * std::sin(2 * M_PI * 200 * i / 44100.0));
    buf[2 * i] = v; buf[2 * i + 1] = v;
  }
  e.process(buf.data(), buf.size() / 2);
  int jumps = 0;
  for (size_t i = 2; i < buf.size(); i += 2)
    if (std::abs(buf[i] - buf[i - 2]) > 20000) jumps++;
  check("no wrap-around clicks", jumps == 0);

  // 48 kHz phones work too
  e.setRate(48000);
  e.set(0, 0);
  near("flat at 48 kHz", e.responseDb(1000), 0, 0.3f);

  if (fails) { printf("%d of %d checks failed\n", fails, checks); return 1; }
  printf("all %d checks passed\n", checks);
  return 0;
}
