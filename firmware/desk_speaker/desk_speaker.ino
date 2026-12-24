// ============================================================
//  Desk Speaker starter firmware  (ESP32-WROOM-32, classic BT)
//
//  What this starter ALREADY does:
//    1. Shows up on your phone as a Bluetooth speaker ("DeskSpeaker")
//    2. Sends the music to the MAX98357A amp over I2S
//    3. Vol-, Play/Pause, Vol+ keys work (simple version)
//    4. Shows the song title, artist and volume on the 2.8" screen
//
//  What YOU write (look for "YOUR TURN" comments):
//    - the rotary knob (use interrupts, like your ESP32-C3 lessons)
//    - the Back key and a menu
//    - clock, weather, countdown, to-do and photo screens
//    - battery level
// ============================================================
#include "AudioTools.h"
#include "BluetoothA2DPSink.h"
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>

// ---------- Pins (must match WIRING.md) ----------
// Screen (hardware SPI: SCK=18, MOSI=23, MISO=19 are used automatically)
const int PIN_TFT_CS  = 5;
const int PIN_TFT_DC  = 16;
const int PIN_TFT_RST = 17;
// Amp (I2S)
const int PIN_I2S_BCLK = 26;
const int PIN_I2S_LRC  = 25;
const int PIN_I2S_DIN  = 22;
// Keys (other leg of each key goes to GND)
const int PIN_KEY_VOLDOWN = 32;
const int PIN_KEY_PLAY    = 33;
const int PIN_KEY_VOLUP   = 27;
const int PIN_KEY_BACK    = 14;   // YOUR TURN: use it for your menu
// Knob (KY-040) - YOUR TURN: read these
const int PIN_ENC_CLK = 34;       // input-only pin, the KY-040 board has its own pull-up
const int PIN_ENC_DT  = 35;       // input-only pin, same
const int PIN_ENC_SW  = 13;
// Battery sense through a 100k/100k divider - YOUR TURN
const int PIN_BATT    = 36;

// ---------- Objects ----------
I2SStream i2s;                       // the "pipe" to the amp
BluetoothA2DPSink a2dp(i2s);         // the Bluetooth speaker
Adafruit_ILI9341 tft(PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST);

// ---------- Key type ----------
// Defined near the top on purpose: the Arduino IDE writes function
// prototypes above your first function, so any type used by a function
// (like pressed(Key &k) below) must be declared before that point.
struct Key {
  int pin;
  bool lastDown;
  unsigned long lastChange;
};

// ---------- Shared data ----------
// The Bluetooth callbacks run in a different task (a different "thread").
// Drawing on the screen from there can crash, so the callbacks only copy
// the text and raise a flag. loop() does the drawing.
volatile bool screenNeedsUpdate = true;
char songTitle[64]  = "Waiting for music";
char songArtist[64] = "";
bool connected = false;

// Volume is 0..127 for the A2DP library.
// Cap it a little below max so the small battery booster does not brown out.
const int VOLUME_MAX  = 110;
const int VOLUME_STEP = 8;

// Called by the Bluetooth stack when the phone sends song info
void onMetadata(uint8_t id, const uint8_t *text) {
  if (id == ESP_AVRC_MD_ATTR_TITLE) {
    strncpy(songTitle, (const char *)text, sizeof(songTitle) - 1);
  } else if (id == ESP_AVRC_MD_ATTR_ARTIST) {
    strncpy(songArtist, (const char *)text, sizeof(songArtist) - 1);
  }
  screenNeedsUpdate = true;
}

// Called when a phone connects or disconnects
void onConnection(esp_a2d_connection_state_t state, void *) {
  connected = (state == ESP_A2D_CONNECTION_STATE_CONNECTED);
  screenNeedsUpdate = true;
}

// ---------- Simple key reading ----------
// Returns true once per press (on the moment the key goes down).
// This is "polling with a debounce time". Later you can rewrite it.
Key keyVolDown = {PIN_KEY_VOLDOWN, false, 0};
Key keyPlay    = {PIN_KEY_PLAY,    false, 0};
Key keyVolUp   = {PIN_KEY_VOLUP,   false, 0};

bool pressed(Key &k) {
  bool down = (digitalRead(k.pin) == LOW);   // LOW = pressed (pull-up)
  unsigned long now = millis();
  if (down != k.lastDown && now - k.lastChange > 30) {   // 30 ms debounce
    k.lastDown = down;
    k.lastChange = now;
    return down;
  }
  return false;
}

void changeVolume(int delta) {
  int v = a2dp.get_volume() + delta;
  if (v < 0) v = 0;
  if (v > VOLUME_MAX) v = VOLUME_MAX;
  a2dp.set_volume(v);
  screenNeedsUpdate = true;
}

// ---------- Screen ----------
void drawNowPlaying() {
  tft.fillScreen(ILI9341_BLACK);
  tft.setTextWrap(true);

  tft.setTextColor(ILI9341_ORANGE);
  tft.setTextSize(2);
  tft.setCursor(10, 10);
  tft.print(connected ? "Connected" : "Not connected");

  tft.setTextColor(ILI9341_WHITE);
  tft.setTextSize(3);
  tft.setCursor(10, 60);
  tft.print(songTitle);

  tft.setTextColor(ILI9341_LIGHTGREY);
  tft.setTextSize(2);
  tft.setCursor(10, 180);
  tft.print(songArtist);

  // Volume bar
  int vol = a2dp.get_volume();
  int barWidth = map(vol, 0, VOLUME_MAX, 0, 220);
  tft.drawRect(10, 280, 220, 20, ILI9341_WHITE);
  tft.fillRect(10, 280, barWidth, 20, ILI9341_ORANGE);
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_KEY_VOLDOWN, INPUT_PULLUP);
  pinMode(PIN_KEY_PLAY,    INPUT_PULLUP);
  pinMode(PIN_KEY_VOLUP,   INPUT_PULLUP);
  pinMode(PIN_KEY_BACK,    INPUT_PULLUP);
  pinMode(PIN_ENC_SW,      INPUT_PULLUP);
  pinMode(PIN_ENC_CLK,     INPUT);   // no internal pull-up on 34/35
  pinMode(PIN_ENC_DT,      INPUT);

  tft.begin();
  tft.setRotation(0);                // 0 = portrait, 240 wide x 320 tall

  // Tell the I2S pipe which pins the amp is on
  auto cfg = i2s.defaultConfig();
  cfg.pin_bck  = PIN_I2S_BCLK;
  cfg.pin_ws   = PIN_I2S_LRC;
  cfg.pin_data = PIN_I2S_DIN;
  i2s.begin(cfg);

  a2dp.set_avrc_metadata_attribute_mask(ESP_AVRC_MD_ATTR_TITLE | ESP_AVRC_MD_ATTR_ARTIST);
  a2dp.set_avrc_metadata_callback(onMetadata);
  a2dp.set_on_connection_state_changed(onConnection);
  a2dp.start("DeskSpeaker");         // the name your phone will see
  a2dp.set_volume(60);
}

void loop() {
  if (pressed(keyVolDown)) changeVolume(-VOLUME_STEP);
  if (pressed(keyVolUp))   changeVolume(+VOLUME_STEP);
  if (pressed(keyPlay)) {
    if (a2dp.get_audio_state() == ESP_A2D_AUDIO_STATE_STARTED) a2dp.pause();
    else a2dp.play();
  }

  // YOUR TURN 1: read the knob (PIN_ENC_CLK / PIN_ENC_DT) with attachInterrupt
  //              and call changeVolume(+1) / changeVolume(-1).
  // YOUR TURN 2: Back key opens a menu: Now playing / Clock / Weather / Photo / To-do
  // YOUR TURN 3: analogReadMilliVolts(PIN_BATT) * 2 = battery millivolts

  if (screenNeedsUpdate) {
    screenNeedsUpdate = false;
    drawNowPlaying();
  }
  delay(5);
}
