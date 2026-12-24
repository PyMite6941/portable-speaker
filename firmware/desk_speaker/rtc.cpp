#include "rtc.h"
#include "rtc_math.h"
#include "config.h"
#include <Wire.h>
#include <sys/time.h>
#include <esp_sntp.h>

namespace rtc {

static const uint8_t ADDR = 0x68;
static bool found = false;
static volatile bool ntpArrived = false;

static void onNtpSync(struct timeval*) { ntpArrived = true; }   // runs in the network task: just set a flag

bool begin() {
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.beginTransmission(ADDR);
  found = (Wire.endTransmission() == 0);
  sntp_set_time_sync_notification_cb(onNtpSync);
  return found;
}

bool present() { return found; }

static bool readRegs(uint8_t r[7], uint8_t& status) {
  Wire.beginTransmission(ADDR);
  Wire.write(0x00);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(ADDR, (uint8_t)7) != 7) return false;
  for (int i = 0; i < 7; i++) r[i] = Wire.read();
  Wire.beginTransmission(ADDR);
  Wire.write(0x0F);                              // status register: bit 7 = "oscillator stopped" (lost power)
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(ADDR, (uint8_t)1) != 1) return false;
  status = Wire.read();
  return true;
}

bool restoreSystemTime() {
  if (!found) return false;
  uint8_t r[7], status;
  if (!readRegs(r, status)) return false;
  if ((status & 0x80) || !rtcmath::regsLookValid(r)) return false;   // coin cell flat or never set
  struct timeval tv = {(time_t)rtcmath::regsToUnix(r), 0};
  settimeofday(&tv, nullptr);
  return true;
}

void saveSystemTime() {
  if (!found) return;
  uint8_t r[7];
  rtcmath::unixToRegs((int64_t)time(nullptr), r);
  Wire.beginTransmission(ADDR);
  Wire.write(0x00);
  Wire.write(r, 7);
  Wire.endTransmission();
  Wire.beginTransmission(ADDR);                  // clear "oscillator stopped": the time is good now
  Wire.write(0x0F);
  Wire.write(0x00);
  Wire.endTransmission();
}

void loop() {
  if (ntpArrived) {
    ntpArrived = false;
    saveSystemTime();
  }
}

}  // namespace rtc
