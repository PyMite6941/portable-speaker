// ============================================================
//  rtc_math.h - turning the DS3231 clock chip's registers into unix time and back.
//  Plain C++ (no Arduino), tested on a computer in ../tests/test_rtc.cpp.
//
//  The chip stores the time as 7 bytes in "BCD": each half of a byte is one decimal digit,
//  so 0x59 means 59 seconds. We keep the chip in UTC and let the ESP32 add the time zone.
// ============================================================
#pragma once
#include <stdint.h>

namespace rtcmath {

inline uint8_t toBcd(int v) { return (uint8_t)(((v / 10) << 4) | (v % 10)); }
inline int fromBcd(uint8_t b) { return (b >> 4) * 10 + (b & 0x0F); }

// Days since 1970-01-01 for a date (works for any year after 1970).
int64_t daysFromCivil(int y, int m, int d);
void civilFromDays(int64_t days, int& y, int& m, int& d);

// regs[0..6] = seconds, minutes, hours, weekday, date, month, year (as the chip has them)
int64_t regsToUnix(const uint8_t regs[7]);
void unixToRegs(int64_t t, uint8_t regs[7]);
bool regsLookValid(const uint8_t regs[7]);   // rejects junk from a chip that lost power

}  // namespace rtcmath
