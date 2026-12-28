# Printing and assembly

Goal: a case that is cheap to print, strong, safe for the battery, and can be opened again for repairs.
Nothing here is test-printed yet, so print the small test pieces first.

## 1. Printing it cheaply on your own printer
The cheapest way is the printer you already have. All parts together are about **241 g of PLA**
(from `case/case.py`, solid-model weight; with normal infill it is less).
At an UNCHECKED ~฿450-600 per 1 kg spool, that is about **฿110-145 of filament**.

Ways to spend less:
- Print with **3 walls (perimeters) and 15% gyroid infill**. Walls give the strength; infill mostly adds weight.
- **Test pieces first** (cost a few baht each, see step 3) instead of reprinting a 122 g body.
- Use 0.24-0.28 mm layers for the base and lid (nobody sees inside), 0.16-0.2 mm for the body and keycaps (they show).
- Leftover filament ends are perfect for keycaps and the grille.

Why not a print service? JLC3DP or a Thai print shop would charge for every part plus shipping (UNCHECKED, likely
several hundred baht), which eats the budget the better screen and speaker need.

## 2. Print settings (PLA)
| Part | Colour | Orientation | Supports | Notes |
|---|---|---|---|---|
| body.stl | White | Upright, the open bottom on the bed | Only under the screen window top edge (or none: it is a short bridge) | 3 walls. Biggest part, about 5-7 h |
| base.stl | White | Floor on the bed | None | 3 walls. The screw-head recesses face down: fine without supports |
| lid.stl | Light grey | **Upside down** (top face on the bed) | None | Gives a smooth top. The posts and rim then point up |
| grille.stl | Light grey | Flat | None | 0.2 mm layers, 100% infill (it is only 1.2 mm) |
| keycap.stl x 3 | White | **Upside down** (top on the bed) | None | Slow outer wall, 0.12-0.16 mm layers for a tight stem fit |
| keycap_back.stl | Orange | Flange on the bed | None | |

PLA is fine indoors. Don't leave the speaker in a hot car: PLA softens at about 55-60 °C. PETG is the next step up
if it will live in the sun.

## 3. Test before the big prints
1. **Lid** (29 g, about 1.5 h): push one mechanical switch into a key hole. It should click in and hold.
   Check the knob shaft fits the 7.5 mm hole and the Back key slides freely.
2. **One keycap**: push it on a switch. Too tight? Scale the cross hole up 2% or shave it. Too loose? A drop of
   super glue on the stem and let it dry before trying again.
3. **A strip of the body wall with one corner post** (cut it in your slicer): melt one heat-set insert in (step 5).
4. Hold the real screen, driver and radiator against the drawings in `case/case.py` and measure.
   Change the numbers at the top of `case.py`, run `python3 case/case.py` and `python3 case/check_fit.py`.

## 4. Hardware you need
| Item | Qty | What it does | Price |
|---|---|---|---|
| M3 x 35 mm screw, round head, stainless | 4 | Go up from under the base, through base post + lid, into the body. One set of screws holds all 3 parts | ฿10 per 5, arduitronics, checked 24 Dec 2026 |
| M3 x 8 mm screw | 8 | The 2 radiator rings, 4 each | ~฿20 with the M3 x 6, UNCHECKED |
| M3 x 6 mm screw | 4 | The grille, which also clamps the speaker (an 8 mm one hits plastic under its insert) | see above |
| M3 heat-set insert, brass, M3 x 4 x 4.5 mm | 16 (+4 spare) | 4 in the body's corner posts, 4 under the grille, 8 round the radiators. Metal threads: you can open and close the case many times | ฿1.20 each, mikroelec, checked 27 Dec 2026 |
| M2 x 5 mm self-tapping screw | 6 | 2 hold the keypad board on the posts under the lid, 4 hold the main board on the floor posts (a 6 mm one nearly pokes through the lid) | ~฿15, UNCHECKED |
| Rubber feet, stick-on, 10 mm round | 4 | Grip on the desk, stop buzzing | ~฿20, UNCHECKED |
| Foam tape, 1 mm | a strip | Rings under the speaker rim and the 2 radiator frames: seals the box | ~฿20, UNCHECKED |
| Blu-tack or hot glue | | Seals the thin speaker lead where it leaves the box (peels off) | you probably have it |
| Kapton or electrical tape | | Insulates the battery holder and boards from each other | ~฿20, UNCHECKED |
| 12 female-female jumper wires, 10 cm | 1 set | Keypad board to main board (J1 to J1) | ~฿20, UNCHECKED |
| Heat-shrink tube | a few | Covers solder joints on the battery wires | ~฿20, UNCHECKED |

Brass standoffs and plastic screws are listed on cybertice's M3 page if you'd rather bolt the boards to posts.

## 5. Heat-set inserts (the strong way to hold screws in plastic)
Why: a screw cut straight into PLA wears out after a few openings. A brass insert gives real metal threads.
1. Heat your soldering iron to about **220 °C** (PLA). Use an old tip or a cheap insert tip.
2. Set the insert on the hole in a corner post (the hole is 4.0 mm, the insert is a bit bigger on purpose).
3. Press gently and straight down. Let the heat do the work: about 3-5 seconds. Stop when it is flush.
4. While it is still warm, put a flat piece of metal on top to keep it level. Wait 30 s.
No inserts yet? The 4.0 mm hole is too big for a screw on its own. Set `INSERT_D = 2.6` in `case.py` before printing
the body, and the M3 screws will cut their own thread into the plastic (fine for a few openings).

## 6. Assembly order
1. **Set the booster to 5.0 V** with a multimeter before it touches anything (see `WIRING.md`).
2. **Keypad board** (`PCB.md`): solder the small parts, the LEDs, the light sensor, the Back button and the EC11
   knob first, then the 12-pin plug from the BOTTOM. Push the 3 mechanical switches through the lid's key holes, lay
   the board on their pins and solder them, so they line up perfectly. Screw the board to the two lid posts (M2).
3. **Knob**: the knob's body pokes up through the square hole; push the printed knob (`knob.stl`) onto the shaft.
4. **Inserts**: melt the 16 M3 inserts in (section 5): 4 in the body's bottom corner posts, 4 in the top around the
   grille recess, 4 in each side wall around the radiator holes.
5. **Speaker (from the top, no glue)**: stick a 1 mm foam ring in the round pocket on top, feed the speaker's 2-pin
   lead down through the box and out of the floor hole, and set the speaker face up on the foam. Lay the grey grille
   on top and screw it down with 4 x M3 x 6. Seal the floor hole round the thin lead with a little blu-tack or hot glue
   (it peels off). The plug stays outside the box, so the body can be lifted off later.
6. **Radiators (from the outside)**: foam ring in each side wall's round pocket, radiator frame on it, cone facing
   out, then a grey bezel ring on top with 4 x M3 x 8. Tighten in a cross pattern so the frame sits flat.
7. **Screen**: there's only about 6 mm behind the screen board, so there is no room for jumper-wire plugs on its pins.
   Cut the 9 header pins you use to 3 mm, solder the 9 wires straight on, cover each joint with heat-shrink and bend
   the wires down. Then slide the board up into its rails from below, glass towards the window, header at the bottom.
8. **Base**: main board on its 4 floor posts (M2 screws), ESP32 plugged into its sockets with the USB-C at the back
   hole. Battery version: holder on the left of the main board, running front to back, dropped between its printed
   stops (no screws: the main board's edge, the stops, the keys and the charger above keep it in place). The
   charger/booster lies flat on its 2 posts ABOVE the cell, components up, with its USB-C in the notch at the top of
   the back wall (the lid closes the notch). A strip of 1 mm foam tape on the posts holds it still. Slide switch in the right side wall. Wires to the main board's
   J2 (5V, GND, BAT+), the screen to J7, the speaker plug onto the amp's 2-pin header, the 12 jumper wires from J1 to
   the keypad's J1. J2's screw terminal: wire entries face the middle of the board (its edge is next to the wall).
9. **Test everything with the case open**: Bluetooth music, every key, knob, key lights, screen, charging.
10. **Close it**: lid on the base (its rim drops inside the base walls), body on the lid, then the 4 M3 x 35 screws
   from underneath into the inserts. Tighten until snug: over-tightening cracks PLA.
11. Rubber feet in the 4 round seats under the base.

Everything above comes apart with a screwdriver. The only things not screwed are the screen (it slides in its rails
and the lid holds it), the keycaps and knob (push-on), and the charger or step-down board, which sit on foam tape
until you measure yours (tell me its size and a screw clip can be added).

## Plug-in version differences
- Print `base_dc.stl` instead of `base.stl`. The DC jack screws into the round hole in the back (8.2 mm; check your
  jack's thread and change `DC_JACK_HOLE_D` in `case.py` if needed).
- Power board: step-down set to **5.1 V** before connecting anything, plus the fuse, diode and 100 uF capacitor
  (`POWER_OPTIONS.md`). No battery holder, so the middle of the base is free: give the step-down some air there.
- In `config.h`, un-comment `#define POWER_DC`.

## 7. Battery safety (please read)
A lithium cell stores a lot of energy. These rules keep it boring:
- **Buy a genuine cell from a real shop** (for example the Panasonic NCR18650B protected cell, ฿200 at mcucity,
  checked 24 Dec 2026, out of stock that day). Avoid "9900 mAh" cells: those numbers are fake.
  A protected cell is about 70 mm long; check it fits your holder (standard holders are made for 65-70 mm).
- The charger board already has a protection chip (stops over-charge, over-discharge and short circuits).
  A protected cell adds a second guard. Two guards is the safe choice.
- **Never solder directly onto the cell.** Use the holder.
- Put **tape over the holder's metal ends** and between boards, so nothing can touch if the case is dropped.
- Battery wires: at least 22 AWG (thicker than jumper wires), red = +, black = -, heat-shrink every joint.
- Leave a little air around the charger/booster: it gets warm while charging.
- **Don't charge it unattended for the first few times.** If anything gets hot, smells or swells, unplug it and take
  the cell out.
- Keep the slide switch off when you plug USB into the ESP32 for programming (two power sources fighting).

## 8. Strength notes (why the case is built this way)
- **One screw set through all three parts** clamps base, lid and body together like a sandwich. A load on the body
  goes down the screw into the base posts, not into thin plastic.
- **Corner posts are 8 mm wide** with the insert in the middle: 2 mm of plastic around the insert.
- **Walls are 2.5 mm** and the speaker box walls don't buzz at that thickness (with 3 perimeters).
- **The lid has a rim** that drops 3 mm inside the base walls: the lid can't slide, and the deck stays flat when you
  press keys.
- **Keys push down onto the keypad board, and the board sits on posts and hangs from the switches**, so pressing hard doesn't bend the lid.
- **The screen sits in rails** and is pressed against the window by the lips, so no screws go through the screen board.
