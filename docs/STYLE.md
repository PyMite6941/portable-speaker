# House style: white, orange and grey

One look for the screen, the case, the web page and the key lights, so the speaker feels like one product.
It is our own style (colours and shapes), not a copy of any shop speaker.

## Colours
| Name | RGB | Hex | Where it is used |
|---|---|---|---|
| White | 246, 244, 240 | `#f6f4f0` | Case body, base and keycaps. Screen background (Studio theme). Web page background |
| Light grey | 200, 197, 192 | `#c8c5c0` | Key deck (lid), grille cover, passive radiator surround, card edges, slider tracks |
| Dark grey | 34, 34, 34 | `#222222` | Text on the screen and web page |
| Orange | 240, 110, 30 | `#f06e1e` | Back key, highlights on screen, web page buttons, key light glow |
| Light grey | printed | | Knob (`knob.stl`, pushes onto the encoder shaft) |

The firmware keeps these numbers in one place: `firmware/desk_speaker/backgrounds.cpp` (the `studio()` theme)
and `leds.cpp` (key glow). The case preview uses the same values in `case/preview.py`.

## Which part gets which filament
| Part | File | Colour | About |
|---|---|---|---|
| Upper body | `case/stl/body.stl` | White | 122 g |
| Base tray | `case/stl/base.stl` | White | 62 g |
| Key deck | `case/stl/lid.stl` | Light grey | 29 g |
| Grille cover | `case/stl/grille.stl` | Light grey | 6 g |
| Keycaps x 3 | `case/stl/keycap.stl` | White | 1 g each |
| Back key | `case/stl/keycap_back.stl` | Orange | 1 g |

No grey or orange filament? Two cheap tricks:
- Print the lid and grille in white and paint them with grey spray primer (it is matte, which looks good).
- For the small orange Back key, ask a friend with orange filament, or paint it with orange acrylic and a clear coat.

## Shapes
- Rounded corners everywhere (8 mm on the outside), so the case looks soft and is nice to hold.
- The grey grille cover sits in a recess with a 4 mm white rim around it.
- Keys: 3 square white mechanical keys in a grey tray, a small orange pill-shaped Back key, a metal knob.
- On screen: white cards with a thin grey edge and 12 px round corners, orange for the one thing that matters on each card
  (the date, the progress bar, the chosen row).

## Screen theme "Studio"
It is the first background and the default. You can still pick the others (Sunset, Night sky, Retro grid, Ocean,
Paper, Aurora) with the knob on the Backgrounds page or on the web page.
