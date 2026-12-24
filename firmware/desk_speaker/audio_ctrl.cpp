#include "audio_ctrl.h"
#include "config.h"
#include "AudioTools.h"
#include "BluetoothA2DPSink.h"
#include "eq.h"
#include "esp_gap_bt_api.h"

namespace audio {

static I2SStream i2s;                    // the "pipe" to the MAX98357A

// EqStream sits between Bluetooth and the amp:  phone -> a2dp -> EqStream -> i2s -> MAX98357A
// The Bluetooth library writes the music into it, it changes bass/treble, then passes it on.
class EqStream : public AudioStream {
 public:
  explicit EqStream(AudioStream& out) : out_(out) {}
  void request(int bass, int treble) { wantBass_ = bass; wantTreble_ = treble; pending_ = true; }

  size_t write(const uint8_t* data, size_t len) override {
    if (pending_) { pending_ = false; eq_.set(wantBass_, wantTreble_); }   // change settings between blocks, not mid-way
    size_t done = 0;
    while (done < len) {
      size_t n = len - done;
      if (n > sizeof(buf_)) n = sizeof(buf_);
      n &= ~(size_t)3;                     // whole frames only: 2 bytes x 2 channels
      if (n == 0) break;
      memcpy(buf_, data + done, n);
      eq_.process((int16_t*)buf_, n / 4);
      out_.write(buf_, n);
      done += n;
    }
    return len;
  }
  size_t readBytes(uint8_t*, size_t) override { return 0; }
  int available() override { return 0; }
  int availableForWrite() override { return out_.availableForWrite(); }
  void setAudioInfo(AudioInfo info) override {      // the phone picked 44.1 or 48 kHz
    AudioStream::setAudioInfo(info);
    out_.setAudioInfo(info);
    eq_.setRate(info.sample_rate);
  }

 private:
  AudioStream& out_;
  eq::Equalizer eq_;
  uint8_t buf_[1024];
  volatile bool pending_ = false;
  volatile int wantBass_ = 0, wantTreble_ = 0;
};

static EqStream eqOut(i2s);
static BluetoothA2DPSink a2dp(eqOut);    // the Bluetooth speaker
static NowPlaying np;
static volatile bool changed = true;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

// ---------- callbacks: these run in the Bluetooth task, so keep them short ----------
static void copyText(char* dst, size_t n, const uint8_t* src) {
  // The small screen fonts only have plain ASCII letters: anything else becomes '?'
  size_t j = 0;
  for (size_t i = 0; src[i] && j + 1 < n; i++) {
    uint8_t c = src[i];
    if (c >= 0x80) {                     // start of a UTF-8 letter (Thai, emoji...)
      while ((src[i + 1] & 0xC0) == 0x80) i++;   // skip its follow-up bytes
      c = '?';
    }
    dst[j++] = (char)c;
  }
  dst[j] = 0;
}

static void onMetadata(uint8_t id, const uint8_t* text) {
  portENTER_CRITICAL(&lock);
  if (id == ESP_AVRC_MD_ATTR_TITLE) copyText(np.title, sizeof(np.title), text);
  else if (id == ESP_AVRC_MD_ATTR_ARTIST) copyText(np.artist, sizeof(np.artist), text);
  else if (id == ESP_AVRC_MD_ATTR_ALBUM) copyText(np.album, sizeof(np.album), text);
  else if (id == ESP_AVRC_MD_ATTR_PLAYING_TIME) np.durationMs = strtoul((const char*)text, nullptr, 10);
  portEXIT_CRITICAL(&lock);
  changed = true;
}

static void onConnection(esp_a2d_connection_state_t state, void*) {
  portENTER_CRITICAL(&lock);
  np.connected = (state == ESP_A2D_CONNECTION_STATE_CONNECTED);
  if (!np.connected) { np.title[0] = 0; np.artist[0] = 0; np.album[0] = 0; np.playing = false; }
  portEXIT_CRITICAL(&lock);
  changed = true;
}

static void onPlayStatus(esp_avrc_playback_stat_t st) {
  portENTER_CRITICAL(&lock);
  np.playing = (st == ESP_AVRC_PLAYBACK_PLAYING);
  np.positionAtMs = millis();
  portEXIT_CRITICAL(&lock);
  changed = true;
}

static void onPlayPos(uint32_t pos) {
  portENTER_CRITICAL(&lock);
  np.positionMs = pos;
  np.positionAtMs = millis();
  portEXIT_CRITICAL(&lock);
}

static void onAudioState(esp_a2d_audio_state_t st, void*) {
  portENTER_CRITICAL(&lock);
  np.playing = (st == ESP_A2D_AUDIO_STATE_STARTED);
  portEXIT_CRITICAL(&lock);
  changed = true;
}

static void onRemoteVolume(int v) {      // the phone's volume buttons
  portENTER_CRITICAL(&lock);
  np.volume = v;
  portEXIT_CRITICAL(&lock);
  changed = true;
}

void begin() {
  memset(&np, 0, sizeof(np));
  auto cfg = i2s.defaultConfig(TX_MODE);
  cfg.pin_bck = PIN_I2S_BCLK;
  cfg.pin_ws = PIN_I2S_LRC;
  cfg.pin_data = PIN_I2S_DIN;
  i2s.begin(cfg);

  a2dp.set_avrc_metadata_attribute_mask(ESP_AVRC_MD_ATTR_TITLE | ESP_AVRC_MD_ATTR_ARTIST |
                                         ESP_AVRC_MD_ATTR_ALBUM | ESP_AVRC_MD_ATTR_PLAYING_TIME);
  a2dp.set_avrc_metadata_callback(onMetadata);
  a2dp.set_avrc_rn_playstatus_callback(onPlayStatus);
  a2dp.set_avrc_rn_play_pos_callback(onPlayPos, 1);     // position every second
  a2dp.set_avrc_rn_volumechange(onRemoteVolume);
  a2dp.set_on_connection_state_changed(onConnection);
  a2dp.set_on_audio_state_changed(onAudioState);
  a2dp.set_auto_reconnect(true);                        // reconnects to the last phone after power-on
  a2dp.start(BT_NAME);
  a2dp.set_volume(60);
  np.volume = 60;
}

NowPlaying snapshot() {
  NowPlaying copy;
  portENTER_CRITICAL(&lock);
  copy = np;
  portEXIT_CRITICAL(&lock);
  return copy;
}

bool takeChanged() {
  bool c = changed;
  changed = false;
  return c;
}

uint32_t livePositionMs(const NowPlaying& n) {
  uint32_t p = n.positionMs;
  if (n.playing) p += millis() - n.positionAtMs;
  if (n.durationMs && p > n.durationMs) p = n.durationMs;
  return p;
}

void playPause() {
  if (snapshot().playing) a2dp.pause(); else a2dp.play();
}
void next() { a2dp.next(); }
void previous() { a2dp.previous(); }

void changeVolume(int delta) {
  int v = a2dp.get_volume() + delta;
  v = constrain(v, 0, VOLUME_MAX);
  a2dp.set_volume(v);
  portENTER_CRITICAL(&lock);
  np.volume = v;
  portEXIT_CRITICAL(&lock);
  changed = true;
}

void setBassTreble(int bassDb, int trebleDb) { eqOut.request(bassDb, trebleDb); }

// ---------- pairing lock ----------
static uint32_t pairingUntil = 0;
static uint32_t lastScanModeMs = 0;
static bool wasConnected = false;

void startPairing() { pairingUntil = millis() + PAIRING_MINUTES * 60000UL; lastScanModeMs = 0; }
bool pairing() { return pairingUntil && (int32_t)(pairingUntil - millis()) > 0; }
uint32_t pairingLeftMs() { return pairing() ? pairingUntil - millis() : 0; }

static void applyScanMode() {
  // Every few seconds, tell the Bluetooth radio whether strangers may see it.
  // "Connectable" stays on so phones paired before can always reconnect.
  bool connected = snapshot().connected;
  if (connected && !wasConnected && pairing()) pairingUntil = 0;   // a phone paired: hide again
  wasConnected = connected;
  bool firstTime = esp_bt_gap_get_bond_device_num() == 0;          // never paired: stay findable
  esp_bt_gap_set_scan_mode(ESP_BT_CONNECTABLE,
                           (pairing() || firstTime) && !connected ? ESP_BT_GENERAL_DISCOVERABLE : ESP_BT_NON_DISCOVERABLE);
}

// ---------- tones ----------
// We write our own samples into the same I2S pipe while the phone's music is paused.
static Tone tone = TONE_NONE;
static uint32_t toneStartMs = 0;
static uint32_t phase = 0;

void startTone(Tone t) {
  if (snapshot().playing) a2dp.pause();
  tone = t;
  toneStartMs = millis();
  phase = 0;
}
void stopTone() { tone = TONE_NONE; }
bool toneActive() { return tone != TONE_NONE; }

void loop() {
  if (millis() - lastScanModeMs > 3000) { lastScanModeMs = millis(); applyScanMode(); }
  if (tone == TONE_NONE) return;
  uint32_t t = millis() - toneStartMs;
  float freq = 0;
  if (tone == TONE_ALARM) {
    // beep-beep-beep ... pause, repeating every 2 s, getting louder for the first 30 s
    uint32_t inCycle = t % 2000;
    bool on = (inCycle < 600) && ((inCycle / 100) % 2 == 0);
    freq = on ? 1760.0f : 0;
  } else {  // TONE_CHIME: two soft notes, then stop
    if (t < 250) freq = 988.0f; else if (t < 600) freq = 1319.0f; else { tone = TONE_NONE; return; }
  }
  float loud = (tone == TONE_ALARM) ? min(1.0f, 0.25f + t / 40000.0f) : 0.35f;
  const int FRAMES = 256;
  int16_t buf[FRAMES * 2];
  for (int i = 0; i < FRAMES; i++) {
    int16_t s = 0;
    if (freq > 0) {
      phase += (uint32_t)(freq * 65536.0f / 44100.0f);
      s = ((phase >> 15) & 1) ? (int16_t)(6000 * loud) : (int16_t)(-6000 * loud);   // square wave
    }
    buf[i * 2] = s;
    buf[i * 2 + 1] = s;
  }
  i2s.write((const uint8_t*)buf, sizeof(buf));
}

}  // namespace audio
