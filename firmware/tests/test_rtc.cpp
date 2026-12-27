// Host test for the clock chip maths.  Run:
//   g++ -std=c++17 -Wall -Wextra -I../desk_speaker test_rtc.cpp ../desk_speaker/rtc_math.cpp -o test_rtc && ./test_rtc
#include "rtc_math.h"
#include <cstdio>
#include <ctime>

static int fails = 0, checks = 0;
static void check(const char* what, bool ok) { checks++; if (!ok) { fails++; printf("FAIL %s\n", what); } }

int main() {
  using namespace rtcmath;
  check("bcd 59", toBcd(59) == 0x59 && fromBcd(0x59) == 59);
  check("1970-01-01 is day 0", daysFromCivil(1970, 1, 1) == 0);
  check("2026-12-24", daysFromCivil(2026, 12, 24) * 86400 == 1798070400);
  check("leap day 2028-02-29", daysFromCivil(2028, 3, 1) - daysFromCivil(2028, 2, 28) == 2);

  // round trip every 6 hours and a bit for 75 years, compared with the C library
  bool ok = true;
  for (int64_t t = 1735689600; t < 4102444800LL && ok; t += 21601) {
    uint8_t r[7];
    unixToRegs(t, r);
    if (regsToUnix(r) != t || !regsLookValid(r)) ok = false;
    time_t tt = (time_t)t;
    struct tm g;
    gmtime_r(&tt, &g);
    if (fromBcd(r[4]) != g.tm_mday || fromBcd(r[5]) != g.tm_mon + 1 || fromBcd(r[3]) != g.tm_wday + 1) ok = false;
  }
  check("round trip 2025-2099 matches gmtime", ok);

  uint8_t junk[7] = {0x00, 0x00, 0x00, 0x01, 0x01, 0x01, 0x00};   // 2000-01-01: chip never set
  check("never-set chip is rejected", !regsLookValid(junk));

  if (fails) { printf("%d of %d checks failed\n", fails, checks); return 1; }
  printf("all %d checks passed\n", checks);
  return 0;
}
