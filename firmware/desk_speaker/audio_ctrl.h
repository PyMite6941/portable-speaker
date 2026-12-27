// ============================================================
//  audio_ctrl.h - Bluetooth speaker (A2DP) + phone controls (AVRCP)
//  + alarm sounds made in code.
// ============================================================
#pragma once
#include <Arduino.h>

namespace audio {

struct NowPlaying {
  char title[96];
  char artist[64];
  char album[64];
  uint32_t durationMs;     // song length from the phone (0 = unknown)
  uint32_t positionMs;     // last position the phone told us
  uint32_t positionAtMs;   // millis() when that position arrived
  bool playing;
  bool connected;          // a phone is connected for audio
  int volume;              // 0..127
};

void begin();
NowPlaying snapshot();       // safe copy (the Bluetooth task writes it in the background)
bool takeChanged();          // true once after something changed (song, play state, volume...)
uint32_t livePositionMs(const NowPlaying& n);   // position, moving forward while playing

void playPause();
void next();
void previous();
void changeVolume(int delta);

// Pairing lock: new phones can only find the speaker during pairing mode
// (or when no phone has ever been paired). Phones paired before still reconnect.
void startPairing();               // pairing mode for PAIRING_MINUTES
bool pairing();
uint32_t pairingLeftMs();

// Bass and treble, -6..+6 dB each (eq.h has the maths)
void setBassTreble(int bassDb, int trebleDb);

// Alarm / chime sounds (generated, no audio files). Pauses the phone's music first.
enum Tone { TONE_NONE, TONE_ALARM, TONE_CHIME };
void startTone(Tone t);
void stopTone();
bool toneActive();
void loop();                 // call often from loop(): feeds the tone to the amp

}  // namespace audio
