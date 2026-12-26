# Better sound: bigger speaker, sealed box, bass and treble

## What changed from the first plan
| | First plan | Now |
|---|---|---|
| Speaker driver | 40 mm, 4 ohm, 3 W (฿30) | **52 mm (2"), 4 ohm, 5 W full range** (฿60, mikroelec, checked 24 Dec 2026) |
| Speaker box | about 150-250 ml | **about 345 ml** sealed box (the divider wall moved forward) |
| Bass helper | passive radiator | **2 passive radiators, 40 mm round, one in each side wall** (like JBL-style speakers), UNCHECKED ~฿80-160 the pair |
| Tone controls | none | **Bass and Treble, -6 to +6 dB**, on the screen and the web page |
| Rumble filter | none | everything under 70 Hz is removed, so the small cone doesn't rattle |

Link: https://www.mikroelec.com/product/2743/speaker-4ohm-5w-2inch-red

## Why these choices
- **Bigger cone = more bass.** A 52 mm driver has roughly 70% more cone area than a 40 mm one (comparing outside sizes), so it moves more air at the same travel.
- **Sealed box + passive radiator.** The back of the cone pushes the air in the box, and the air pushes the radiator
  (a weighted cone with no magnet) in and out. That adds deep notes that a small driver can't make alone.
  It only works if the box is airtight: hot glue the wire hole, and fit each radiator with foam tape all round.
  Why two, on the sides: they push in opposite directions, so the shaking cancels. More in `COMPONENTS.md`.
- **Mono is the right call here.** The case is 72 mm wide, so two speakers would sit only a few cm apart and you
  wouldn't hear left and right anyway. The MAX98357A mixes left + right into one channel for us (its SD pin is left open).
- **The amp stays the same.** On 5 V into 4 ohm the MAX98357A gives about 3 W, a safe amount for a 5 W driver,
  and the 5 W booster can still feed it.

## How bass and treble work (the code is in `firmware/desk_speaker/eq.cpp`)
The music arrives from the phone as numbers, 44,100 of them each second for each ear. Before they reach the amp,
each number goes through three small formulas called **biquad filters**:

1. **High-pass at 70 Hz**: removes rumble the speaker can't play.
2. **Low shelf at 200 Hz**: the Bass control. +6 dB makes everything below about 200 Hz twice as strong.
3. **High shelf at 4 kHz**: the Treble control.

A biquad remembers the last 2 inputs and the last 2 outputs, and mixes them with 5 numbers:

```
out = b0*in + b1*in_before + b2*in_2_before - a1*out_before - a2*out_2_before
```

Choosing those 5 numbers is the clever part. We use the standard recipe from the "Audio EQ Cookbook"
by Robert Bristow-Johnson. Boosting can push a number past the 16-bit limit (32767), which you hear as crackle,
so the code first turns the whole sound down by the biggest boost ("headroom"). With Bass +6 the music gets
a little quieter overall, but the bass stands out more.

The Sound page on the screen draws the curve live, from 50 Hz on the left to 16 kHz on the right,
so you can see what your settings do.

## Try it yourself
- `firmware/tests/test_eq.cpp` checks the maths on your computer (no ESP32 needed):
  ```
  cd firmware/tests
  g++ -std=c++17 -Wall -Wextra -I../desk_speaker test_eq.cpp ../desk_speaker/eq.cpp -o test_eq && ./test_eq
  ```
- **YOUR TURN 1:** add a third control, "Mid" (a peaking filter at 1 kHz). The cookbook has its formula.
- **YOUR TURN 2:** add presets (Flat, Bass boost, Voice) on the Sound page.
- **YOUR TURN 3:** "loudness": add more bass automatically when the volume is low, because ears hear less bass when it's quiet.

## Upgrade path if you want even more (over the ฿2,000 aim, so only if you like)
- A second MAX98357A and two drivers in a wider case (stereo). Set one amp's SD pin for Left and the other for Right:
  the SD voltage picks the channel (over 1.4 V = left, 0.77-1.4 V = right), per Adafruit's MAX98357 guide.
- A PCM5102A DAC + a TPA3116 amp for 10-20 W. Needs a bigger battery pack and a different case.
