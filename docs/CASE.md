# Case idea (3D print)

Original shape, not a copy: a small upright "terminal" with a slanted control deck.

```
        top: round-hole speaker grille (driver fires up)
     ________________________
    |  ____________________  |
    | |                    | |   upper body: 70 W x 100 H x 72 D mm
    | |   2.8" screen      | |   screen in portrait, 4 mm bezel
    | |   (240 x 320)      | |
    | |                    | |   both sides: a round passive radiator
    | |____________________| |   (40 mm, one left + one right, JBL-style)
    |________________________|
   /  [ - ] [ > ] [ + ]  (O) \    deck: 82 W x 32 D, slanted 15 degrees
  /_________________[back]___\    base: 82 W x 30 H x 80 D, USB-C charge port + switch at the back
```

Approximate outside size: 82 W x 130 H x 80 D mm (bigger than the store one, because our screen board is 86 x 50 mm
and the 18650 is 65 mm long). Estimate, not measured on real parts yet.

## Inside
- Upper back: a SEALED speaker box (about 150-250 ml of air) holding the 40 mm driver (top) and the passive radiator (back).
  The radiator only adds bass if this box is airtight: seal the joins with hot glue or foam tape, and pass wires through a glued hole.
- Upper front: screen board on 4 screw posts (M2.5), behind a window.
- Base: 18650 holder lying flat between printed stops, charger/booster board flat on 2 posts above it with its USB-C in a notch at the top of the back wall, slide switch in the right wall,
  ESP32 + amp on a perfboard.
- Deck: the 4 tact switches on a small perfboard; printed keycaps (14 x 14 mm, any shape you like) sit on top.
  The KY-040 knob pokes through a 7 mm hole on the right.

## Print notes
- Print in 3 parts: upper body, base, deck plate. Joined with M3 screws into heat-set inserts or printed bosses.
- PLA, 3 walls, 15% infill. About 150-200 g total (estimate).
- Walls of the speaker box at least 2.5 mm, so the plastic does not buzz.

## The 3D model (version 0.1, not test-printed)
- `case/case.py` builds every part from the sizes at the top of the file. Change a number, run
  `python3 case/case.py`, and new STL files appear in `case/stl/`.
- `case/preview.py` draws `case/preview.png` (rough picture, the shading is not perfect).
- Parts: `body.stl`, `base.stl`, `lid.stl`, `keycap.stl` (print 3), `keycap_back.stl` (print 1, orange looks good).
- Model weight is about 220 g of plastic if solid; with normal infill expect a bit less.

Measure these on your real parts first and change them in `case.py` before printing:
1. Screen board size, glass + PCB thickness (`SCREEN_STACK`), and where the visible area sits on the board.
2. Passive radiator size (`RAD_D` frame, `RAD_OPEN_D` hole). The model uses 40 mm round radiators, one per side wall.
3. Tact switch head size (`TACT_HEAD_D`) and how tall the switches stand, so the keycaps poke out the right amount.
4. KY-040 board size: check it clears the base's corner screw post at the front right.
5. 18650 holder length (the base inside is 81 mm wide).

## Inside the lid (v0.2)
- Two M2 screw posts behind the keys and a rib in front hold a small perfboard (about 54 x 22 mm, cut from a 5 x 7 cm board)
  with the 4 tact switches. The posts set the gap so a keycap flange (1.2 mm) + switch body (`TACT_BODY_H`, 3.5 mm) fit
  between the lid and the board. Measure your switches and change `TACT_BODY_H` if needed.
- The knob board (KY-040) bolts to the lid with the nut on its shaft through the 7.5 mm hole.
- The two front screw posts of the base moved back to y = -41 mm so they don't hit the knob board.
- After changing any size, run `python3 case/check_fit.py`. It fails if parts overlap when stacked together.

Print a small test first: just the lid, to check key and knob holes, before printing the 125 g body.

## Version 0.4 (fits the circuit boards)
- Lid: square 13 mm hole for the EC11 knob body, 3 mm light holes behind each key, a 5.4 mm hole for the light
  sensor, two keypad posts at x = -22 and 12.5 mm. No rim over the keypad board (the board runs wall to wall there).
- Base: 4 posts for the main board (3 mm tall, for M2 screws), a 13.5 x 8 mm hole in the back for the ESP32's
  USB-C, a bigger hole for the charger's USB-C so the cable's plug end fits in, and the slide switch moved to the
  right side wall.
- `check_fit.py` now also checks the boards and the big modules against the case.

## Version 0.3 (this update)
- **Mechanical keys**: 3 MX-style switches clip into 14 x 14 mm holes. The lid is thinned to 1.5 mm from below around
  them (the switch clips need a 1.5 mm plate). Keycaps (`keycap.stl`) have a + shaped hole for the switch stem.
- **Back key**: a small orange pill on a 6 x 6 mm tact switch (9.5 mm tall), with a flange so it can't fall out.
- **Knob** moved to the top right of the deck, Back just below-left of it.
- **Speaker**: 52 mm driver ring, bigger grille, and the divider wall moved forward: the sealed box is now about 330 ml.
- **Grey grille cover** (`grille.stl`) glued into a recess on top, with a 4 mm white rim.
- **Stronger joins**: 4 long M3 x 35 screws go up from under the base, through base posts and the lid, into heat-set
  inserts in the body's corner posts. The old deck screws are gone, so the deck is clean.
- **Lid rim**: drops 3 mm inside the base walls so the lid can't slide.
- **Feet**: 4 round seats under the base for 10 mm rubber feet.
- `case/preview.png` is now drawn in the house colours (`docs/STYLE.md`).

Measure before printing, in addition to the list above: your switch's fit in the lid test print, the 52 mm driver's
real frame size (`DRIVER_D`), the radiator size, and the protected 18650's length in its holder.
Printing and assembly steps: `docs/ASSEMBLY.md`.

## Version 0.5 (screws everywhere, side radiators)
- **Speaker drops in from the top**: round pocket (`DRIVER_D`, `DRIVER_FLANGE_T`, `DRIVER_GASKET_T`) and a 48 mm hole for
  its magnet. The grey grille (now 2 mm) screws down with 4 x M3 x 6 into inserts and clamps the speaker. No glue.
  (Before this, the speaker had to go inside a box that was closed on all sides, which couldn't be assembled.)
- **Two passive radiators**, one per side wall, fitted from outside: 34 mm hole, shallow pocket for the 40 mm frame,
  a grey bezel ring (`bezel.stl`, print 2, now 52 mm across) with 4 x M3 x 8 each into inserts in thick pads inside the wall.
- **Knob** is printed (`knob.stl`).
- Speaker box is about 330 ml of air.
