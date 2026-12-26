// ============================================================
//  config.h - every pin and setting in one place.
//  Pins must match docs/WIRING.md and hardware/kicad/speaker.kicad_sch
// ============================================================
#pragma once

// ---------- Which screen is fitted? (uncomment exactly ONE) ----------
#define SCREEN_ILI9341      // 2.8" red board from mcucity (the parts list default)
// #define SCREEN_ST7789    // 2.8" ST7789 screens (Waveshare / IPS boards), see docs/SCREEN_OPTIONS.md

// ---------- Which power version? ----------
// Battery version (default): 18650 + USB-C charger + 5 V booster.
// Plug-in version: round 5.5 x 2.1 mm DC jack, 9-12 V adapter, step-down to 5 V, no battery.
// #define POWER_DC         // un-comment for the plug-in version
#if !defined(POWER_DC)
#define POWER_BATTERY
#endif

#define SCREEN_W 240
#define SCREEN_H 320

// ---------- Screen (hardware SPI: SCK=18, MOSI=23, MISO=19) ----------
#define PIN_TFT_CS   5
#define PIN_TFT_DC   16
#define PIN_TFT_RST  17

// ---------- Amp (I2S) ----------
#define PIN_I2S_BCLK 26
#define PIN_I2S_LRC  25
#define PIN_I2S_DIN  22

// ---------- Keys (other leg to GND) ----------
#define PIN_KEY_VOLDOWN 32
#define PIN_KEY_PLAY    33
#define PIN_KEY_VOLUP   27
#define PIN_KEY_BACK    14

// ---------- Knob (KY-040) ----------
#define PIN_ENC_CLK 34   // input-only pin, the KY-040 board has its own pull-ups
#define PIN_ENC_DT  35
#define PIN_ENC_SW  13

// ---------- Key lights: 4 WS2812B LEDs under the keys (keypad board) ----------
#define PIN_KEY_LEDS   4
#define KEY_LED_COUNT  4
#define KEY_LED_BRIGHT 40    // 0..255. Low = soft glow and long battery life. Off while the screen is off

// ---------- Clock chip (DS3231) and later the touch chip share one I2C bus ----------
#define PIN_I2C_SDA 21
#define PIN_I2C_SCL 15

// ---------- Screen brightness and light sensor ----------
#define PIN_TFT_LED 2      // PWM to the screen's LED pin through 100 ohm (GPIO 2 is low at boot: screen dark until ready)
#define PIN_LIGHT   39     // LDR to 3.3 V, 10k to GND. Input-only pin, ADC1 (works with Wi-Fi on)

// ---------- Battery sense (100k / 100k divider) ----------
#define PIN_BATT 36

// ---------- Names ----------
#define BT_NAME        "DeskSpeaker"          // what your phone sees in Bluetooth
#define MDNS_NAME      "deskspeaker"          // web page at http://deskspeaker.local
#define SETUP_AP_NAME  "DeskSpeaker-Setup"    // Wi-Fi made by the speaker when it has no Wi-Fi saved
#define SETUP_AP_PASS  "deskspeaker"          // 8+ characters (WPA2 rule)
#define EXT_AP_NAME    "DeskSpeaker-Extender" // Wi-Fi made in extender mode

// ---------- Behaviour ----------
#define DEFAULT_TZ      "ICT-7"   // Bangkok. POSIX TZ string, change on the web page
#if defined(POWER_DC)
#define VOLUME_MAX      127       // the 12 V adapter + 3 A step-down has power to spare
#else
#define VOLUME_MAX      110       // 0..127. A bit below max so the 5 W booster doesn't brown out
#endif
#define VOLUME_STEP     6
#define SNOOZE_MINUTES  9
#define RING_TIMEOUT_MS (5UL * 60UL * 1000UL)   // an alarm stops by itself after 5 minutes
#define LONG_PRESS_MS   600
#define PAIRING_MINUTES 2         // new phones can find the speaker for this long after you turn pairing on
#define PIN_TRIES       5         // wrong web PINs before a 1-minute lock

// ---------- Saving power (docs/POWER.md) ----------
#define SCREEN_DIM_AFTER_S 30     // no key for 30 s: screen light down to a quarter. 0 = never
#define SCREEN_OFF_AFTER_S 120    // no key for 2 min and no music: screen off (any key wakes it). 0 = never
#define AUTO_OFF_MIN       20     // battery version: nothing playing, no phone, no key for 20 min -> deep sleep.
                                  // Play key wakes it; it also wakes itself 1 min before the next alarm. 0 = never
