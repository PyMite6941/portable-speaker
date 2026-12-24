#include "rtc_math.h"

namespace rtcmath {

// Howard Hinnant's well-known date algorithms ("chrono-Compatible Low-Level Date Algorithms").
int64_t daysFromCivil(int y, int m, int d) {
  y -= m <= 2;
  const int64_t era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = (unsigned)(y - era * 400);
  const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (int64_t)doe - 719468;
}

void civilFromDays(int64_t z, int& y, int& m, int& d) {
  z += 719468;
  const int64_t era = (z >= 0 ? z : z - 146096) / 146097;
  const unsigned doe = (unsigned)(z - era * 146097);
  const unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  const unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
  const unsigned mp = (5 * doy + 2) / 153;
  d = (int)(doy - (153 * mp + 2) / 5 + 1);
  m = (int)(mp < 10 ? mp + 3 : mp - 9);
  y = (int)(yoe + era * 400 + (m <= 2));
}

int64_t regsToUnix(const uint8_t r[7]) {
  int sec = fromBcd(r[0] & 0x7F), min = fromBcd(r[1] & 0x7F), hour = fromBcd(r[2] & 0x3F);
  int day = fromBcd(r[4] & 0x3F), month = fromBcd(r[5] & 0x1F), year = 2000 + fromBcd(r[6]);
  return daysFromCivil(year, month, day) * 86400 + hour * 3600 + min * 60 + sec;
}

void unixToRegs(int64_t t, uint8_t r[7]) {
  int64_t days = t / 86400;
  int64_t rest = t % 86400;
  int y, m, d;
  civilFromDays(days, y, m, d);
  r[0] = toBcd((int)(rest % 60));
  r[1] = toBcd((int)(rest / 60 % 60));
  r[2] = toBcd((int)(rest / 3600));                 // bit 6 = 0: 24-hour mode
  r[3] = toBcd((int)((days + 4) % 7) + 1);          // 1970-01-01 was a Thursday; 1 = Sunday
  r[4] = toBcd(d);
  r[5] = toBcd(m);                                  // century bit left 0: years 2000-2099
  r[6] = toBcd(y - 2000);
}

bool regsLookValid(const uint8_t r[7]) {
  int sec = fromBcd(r[0] & 0x7F), min = fromBcd(r[1] & 0x7F), hour = fromBcd(r[2] & 0x3F);
  int day = fromBcd(r[4] & 0x3F), month = fromBcd(r[5] & 0x1F), year = fromBcd(r[6]);
  return sec < 60 && min < 60 && hour < 24 && day >= 1 && day <= 31 && month >= 1 && month <= 12 &&
         year >= 25 && year <= 99;                  // 2025-2099: anything earlier means "never set"
}

}  // namespace rtcmath
