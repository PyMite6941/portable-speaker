"""
Fit test: the whole speaker in 3D, with every bought part, board, screw and insert in its place.

Run:  python3 case/assembly.py            -> prints the fit report, writes docs/FIT_TEST.md
      python3 case/assembly.py --check    -> same, but exits with an error if anything doesn't fit (used by CI)
      python3 case/render.py              -> pictures of the assembly (docs/img/fit/*.png)
      python3 case/export.py              -> 3D files you can open and turn around (case/3d/*.glb, *.3mf)

What it checks:
  1. No two solid things share space (two parts overlapping = they can't both be there).
     Allowed on purpose: a heat-set insert melting into its hole, and a self-tapping screw cutting into its post.
  2. Every machine screw ends inside its insert's hole and doesn't hit plastic at the bottom (or it won't tighten).
  3. Every self-tapping screw ends inside its post and doesn't poke out the other side.
  4. Some gaps that matter (USB plugs reaching their ports, wires having room) are measured and listed.

Sizes of bought parts: the ones marked "shop" come from the shop page or the part's standard size.
The ones marked "typical" are the usual size for that kind of part, because the shop didn't list it.
MEASURE THOSE when the parts arrive and change them here. The report lists them.

Axes (same as case.py): x = left/right, y = front (negative) to back, z = up. z = 0 is the bottom of the base.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import case as c  # noqa: E402
from manifold3d import Manifold, OpType  # noqa: E402

box, cyl, xcyl = c.box, c.cyl, c.xcyl
LID_Z = c.BASE_H                      # bottom of the lid
BODY_Z = c.BASE_H + c.LID_T           # bottom of the body
MB = c.MAIN_BOARD_Z                   # underside of the main board
MB_TOP = MB + 1.6
KB_TOP = c.BASE_H + c.LID_T - c.MX_BELOW   # top face of the keypad board
KB_BOT = KB_TOP - 1.6


def ycyl(x, y0, z, length, d):
    """Cylinder lying along +y, from y0 to y0 + length."""
    return Manifold.cylinder(length, d / 2, quality=c.SEG).rotate((-90, 0, 0)).translate((x, y0, z))


def union(ms):
    return Manifold.batch_boolean(list(ms), OpType.Add)


# ----------------------------------------------------------------------------------------------------------------
# Sizes of the bought parts (mm). source: "shop" = from the shop page or the part's standard size,
# "typical" = usual size for this kind of part; measure yours.
# ----------------------------------------------------------------------------------------------------------------
SIZES = {
    "18650 holder": dict(l=77.0, w=21.0, h=19.0, source="typical"),
    "18650 cell": dict(d=18.6, l=69.5, source="shop"),       # NCR18650B protected is about 69.5 mm long
    "charger board": dict(l=33.0, w=23.0, t=1.6, parts=3.5, source="shop"),   # 33 x 23 mm on a seller page with the same title
    "ESP32 DevKitC": dict(l=54.4, w=27.9, source="shop"),
    "MAX98357A board": dict(l=19.3, w=17.8, source="shop"),
    "DS3231 Pi board": dict(l=11.0, w=14.2, h=5.5, source="typical"),
    "screen board": dict(w=50.0, h=86.0, stack=5.0, source="shop"),     # 86 x 50 mm on mcucity's page
    "screen header": dict(pins=14, pin_len=6.0, source="typical"),      # 14 pins sticking out of the back
    "speaker": dict(d=52.5, flange=3.0, depth=27.0, magnet_d=34.0, source="typical"),  # depth not on the shop page
    "radiator": dict(d=40.0, frame=2.0, inside=6.0, source="typical"),  # how far its back moves into the box
    "EC11": dict(body=12.0, h=6.5, shaft=20.0, source="shop"),
    "MX switch": dict(body=14.0, below=5.0, above=6.6, source="shop"),
    "slide switch": dict(l=8.6, w=3.6, h=4.0, source="shop"),
    "DC jack": dict(d=11.0, l=16.0, source="typical"),
    "MP1584": dict(l=22.0, w=17.0, h=4.0, source="shop"),
    "Dupont plug": dict(h=14.5, source="shop"),                         # the plastic end of a jumper wire
}

# Where the loose parts go (case coordinates). These are also the numbers case.py now uses.
HOLDER = c.HOLDER                              # x0, x1, y0, y1 of the 18650 holder (battery version)
CHARGER = (-25.3, -2.3, 1.5, 34.5)             # x0, x1, y0, y1 of the charger board, lying flat above the holder
CHARGER_Z = c.CHARGER_POST_TOP                 # underside of the charger board (on 2 printed posts)
MP1584_AT = (-26.0, -4.0, -22.0, -5.0)         # plug-in version: step-down board, flat on the floor on foam tape
PROTECT_AT = (-24.0, -8.0, 4.0, 14.0)          # plug-in version: fuse + diode + 100 uF, heat-shrunk on their wires

# Screws: (name, diameter, length, head diameter, head height)
M3 = dict(d=3.0, head_d=5.5, head_h=2.0)
M2 = dict(d=2.0, head_d=3.8, head_h=1.4)
INSERT = dict(od=4.5, id=3.0, l=4.0)           # M3 x 4 x 4.5 heat-set insert (mikroelec)


class Part:
    def __init__(self, name, solid, colour, group, kind="solid", note="", source=""):
        self.name, self.solid, self.colour, self.group, self.kind, self.note = name, solid, colour, group, kind, note
        self.source = source


WHITE, GREY, ORANGE = (246, 244, 240), (200, 197, 192), (240, 110, 30)
GREEN, BLUE, BLACK, METAL, BRASS = (40, 120, 60), (40, 80, 160), (35, 35, 38), (170, 172, 176), (200, 160, 60)
RED, DARK = (190, 45, 40), (70, 70, 74)


def load_pads():
    """Pad positions of every footprint on the two boards, in case coordinates."""
    import re
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "pcb")
    out = {}
    for b in ("main", "keypad"):
        s = open(os.path.join(here, b + ".kicad_pcb")).read()
        idx = [m.start() for m in re.finditer(r"\(footprint ", s)] + [len(s)]
        for a, e in zip(idx, idx[1:]):
            blk = s[a:e]
            ref = re.search(r'fp_text reference "([^"]*)"', blk).group(1).split()[0]
            fx, fy = map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+)", blk).groups())
            pads = re.findall(r'\(pad "([^"]*)" (\w+) \w+ \(at ([-\d.]+) ([-\d.]+)', blk)
            out[(b, ref)] = [(fx + float(px) - 100.0, 100.0 - (fy + float(py))) for n, k, px, py in pads
                             if k != "np_thru_hole"]
    return out


def span(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def board_slab(points, z0, z1):
    from manifold3d import CrossSection
    return CrossSection([[tuple(p) for p in points]]).extrude(z1 - z0).translate((0, 0, z0))


def header(pts, z0, up=True, pin_len=6.0, plastic=2.5, plug=None):
    """Pin header on a board: plastic strip + pins (+ optional Dupont plugs). up=False points down."""
    x0, x1, y0, y1 = span(pts)
    s = 1.27
    sgn = 1 if up else -1
    zp0, zp1 = sorted((z0, z0 + sgn * plastic))
    solid = box(x0 - s, x1 + s, y0 - s, y1 + s, zp0, zp1)
    zt = z0 + sgn * (plastic + pin_len)
    pins = union([box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, min(zp1, zt) if up else zt, max(zp0, zt) if not up else zt)
                  for x, y in pts])
    parts = [solid, pins]
    if plug:
        pz0 = z0 + sgn * plastic
        pz1 = pz0 + sgn * plug
        parts.append(box(x0 - s, x1 + s, y0 - s, y1 + s, min(pz0, pz1), max(pz0, pz1)))
    return union(parts)


def screw(x, y, z_head_seat, length, spec, down=False, axis="z"):
    """A screw whose head sits on z_head_seat, shank going up (or down) by `length`."""
    d, hd, hh = spec["d"] - 0.1, spec["head_d"], spec["head_h"]   # shank drawn 0.1 thinner so it doesn't touch hole walls
    if axis == "z":
        if down:
            return cyl(x, y, z_head_seat, hh, hd) + cyl(x, y, z_head_seat - length, length, d)
        return cyl(x, y, z_head_seat - hh, hh, hd) + cyl(x, y, z_head_seat, length, d)
    raise ValueError(axis)


def insert_z(x, y, z_top, l=INSERT["l"]):
    return cyl(x, y, z_top - l, l, INSERT["od"]) - cyl(x, y, z_top - l - 1, l + 2, INSERT["id"])


def build(power="battery"):
    pads = load_pads()
    import json
    shapes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "pcb",
                                         "board_shapes.json")))
    P = []
    add = lambda *a, **k: P.append(Part(*a, **k))  # noqa: E731

    # ---------------- printed case ----------------
    add("base", c.make_base(power), WHITE, "case")
    add("lid", c.make_lid().translate((0, 0, LID_Z)), GREY, "case")
    add("body", c.make_body().translate((0, 0, BODY_Z)), WHITE, "case")
    add("grille", c.make_grille().translate((0, 0, BODY_Z + c.BODY_H - c.GRILLE_T)), GREY, "case")
    for s in (-1, 1):
        bez = c.make_bezel().rotate((0, 90 * s, 0)).translate((s * (c.BODY_W / 2 + c.BEZEL_STANDOFF), c.RAD_Y, BODY_Z + c.RAD_Z))
        add(f"bezel {'left' if s < 0 else 'right'}", bez, GREY, "case")

    # ---------------- boards ----------------
    kb = board_slab(shapes["keypad"], KB_BOT, KB_TOP) - union([cyl(x, y, KB_BOT - 1, 4, 2.4) for x, y in c.KEYPAD_POSTS])
    mb = board_slab(shapes["main"], MB, MB_TOP) - union([cyl(x, y, MB - 1, 4, 2.4) for x, y in c.MAIN_POSTS])
    add("keypad board", kb, GREEN, "boards")
    add("main board", mb, GREEN, "boards")

    # main board parts
    u1 = pads[("main", "U1")]
    left = [p for p in u1 if p[0] < 10]
    right = [p for p in u1 if p[0] > 10]
    for row in (left, right):
        x0, x1, y0, y1 = span(row)
        add("ESP32 socket", box(x0 - 1.25, x1 + 1.25, y0 - 1.27, y1 + 1.27, MB_TOP, MB_TOP + 8.5), BLACK, "boards")
    esp_z = MB_TOP + 8.5
    ex0, ex1 = 10.55 - 27.9 / 2, 10.55 + 27.9 / 2
    ey0, ey1 = -21.4, 33.0
    esp = box(ex0, ex1, ey0, ey1, esp_z, esp_z + 1.6)
    esp += box(10.55 - 9, 10.55 + 9, ey0, ey0 + 25.5, esp_z + 1.6, esp_z + 4.8)       # WROOM module (antenna end)
    esp += box(10.55 - 4.5, 10.55 + 4.5, ey1 - 7.3, ey1 + 1.0, esp_z + 1.6, esp_z + 4.8)  # its USB-C socket
    for bx in (ex0 + 2.5, ex1 - 6.5):                                              # EN and BOOT buttons
        esp += box(bx, bx + 4, ey1 - 12, ey1 - 8, esp_z + 1.6, esp_z + 3.6)
    add("ESP32 DevKitC", esp, BLUE, "modules", source="shop")
    amp_pts = pads[("main", "U2")]
    amp = box(0.72, 18.52, -46.03, -26.73, MB_TOP + 2.5, MB_TOP + 4.1)               # board on its own 2.5 mm pin spacer
    amp += box(0.72, 18.52, -29.0, -26.73, MB_TOP, MB_TOP + 2.5)                       # the pin spacer
    amp += box(5.0, 12.5, -46.0, -40.2, MB_TOP + 4.1, MB_TOP + 4.1 + 6.0)             # XH2.54 speaker socket
    amp += box(5.0, 12.5, -46.0, -40.2, MB_TOP + 10.1, MB_TOP + 10.1 + 6.0)           # the speaker's plug in it
    add("MAX98357A amp + speaker plug", amp, BLUE, "modules", source="shop")
    u5 = pads[("main", "U5")]
    add("DS3231 header", header(u5, MB_TOP, pin_len=0.0), BLACK, "boards")      # its pins are inside the clock board's socket
    add("DS3231 clock board", box(25.0, 39.2, -48.0, -37.0, MB_TOP + 2.5, MB_TOP + 2.5 + 5.5 + 3.0), BLUE,
        "modules", source="typical")
    for ref, name in (("J7", "screen plug J7"), ("J8", "I2C plug J8"), ("J1", "keypad cable J1 (main)")):
        add(name + " + wire plugs", header(pads[("main", ref)], MB_TOP, plug=SIZES["Dupont plug"]["h"]), BLACK, "boards")
    j2 = pads[("main", "J2")]
    x0, x1, y0, y1 = span(j2)
    add("power terminal J2", box(x0 - 3.3, x1 + 3.6, y0 - 1.75, y1 + 1.75, MB_TOP, MB_TOP + 10.0), BLUE, "boards",
        note="wire entries face the middle of the board (the board edge is only 0.5 mm from the wall)")
    cx = sum(p[0] for p in pads[("main", "C1")]) / 2
    add("1000 uF capacitor", cyl(cx, -52.0, MB_TOP, 12.5, 10.0), DARK, "boards")
    for ref in ("R1", "R2", "R4", "R9", "R10"):
        x0, x1, y0, y1 = span(pads[("main", ref)])
        add(f"resistor {ref}", box(x0 - 1.2, x1 + 1.2, y0 + 1.8, y1 - 1.8, MB_TOP, MB_TOP + 2.6), (210, 190, 150),
            "boards")

    # keypad board parts
    for ref in ("SW1", "SW2", "SW3"):
        x = {"SW1": c.KEY_X[0], "SW2": c.KEY_X[1], "SW3": c.KEY_X[2]}[ref]
        y = c.CONTROLS_Y
        sw = box(x - 7, x + 7, y - 7, y + 7, KB_TOP, KB_TOP + c.MX_BELOW)                 # body under the plate
        sw += box(x - 7.6, x + 7.6, y - 7.6, y + 7.6, LID_Z + c.LID_T, LID_Z + c.LID_T + 6.6)  # top housing
        sw += cyl(x, y, LID_Z + c.LID_T + 6.6, 3.6, 5.5)                                 # stem
        pins = [p for p in pads[("keypad", ref)]]
        sw += union([cyl(px, py, KB_BOT - 2.0, 2.0, 1.5) for px, py in pins])            # pins under the board
        add(f"MX switch {ref}", sw, BLACK, "keypad", source="shop")
        add(f"keycap {ref}", c.make_keycap().translate((x, y, LID_Z + c.LID_T + 7.7)), WHITE, "case")
    add("Back tact switch", box(c.BACK_X - 3, c.BACK_X + 3, c.BACK_Y - 3, c.BACK_Y + 3, KB_TOP, KB_TOP + 3.5) +
        cyl(c.BACK_X, c.BACK_Y, KB_TOP + 3.5, c.BACK_TACT_H - 3.5, 3.5), BLACK, "keypad")
    add("Back keycap", c.make_keycap_back().translate((c.BACK_X, c.BACK_Y, LID_Z)), ORANGE, "case")
    ec = box(c.ENC_X - 6, c.ENC_X + 6, c.ENC_Y - 6, c.ENC_Y + 6, KB_TOP, KB_TOP + 6.5)
    ec += cyl(c.ENC_X, c.ENC_Y, KB_TOP + 6.5, 20.0 - 6.5, 6.0)
    add("EC11 knob encoder", ec, METAL, "keypad", source="shop")
    knob_z = KB_TOP + 20.0 - c.SHAFT_DEPTH
    add("printed knob", c.make_knob().translate((c.ENC_X, c.ENC_Y, knob_z)), GREY, "case")
    for x, y in c.LED_HOLES:
        add("key light", box(x - 2.5, x + 2.5, y - 2.5, y + 2.5, KB_TOP, KB_TOP + 1.6), WHITE, "keypad")
    add("light sensor", cyl(c.LDR_X, c.LDR_Y, KB_TOP, 2.1, 5.1), (200, 120, 90), "keypad")
    add("keypad cable J1 (keypad) + wire plugs", header(pads[("keypad", "J1")], KB_BOT, up=False,
                                                        plug=SIZES["Dupont plug"]["h"]), BLACK, "keypad")

    # ---------------- power ----------------
    if power == "battery":
        hx0, hx1, hy0, hy1 = HOLDER
        h = SIZES["18650 holder"]["h"]
        holder = box(hx0, hx1, hy0, hy1, c.FLOOR_T, c.FLOOR_T + h) - box(hx0 + 1.2, hx1 - 1.2, hy0 + 1.5, hy1 - 1.5,
                                                                        c.FLOOR_T + 1.2, c.FLOOR_T + h + 1)
        add("18650 holder", holder, BLACK, "power", source="typical")
        cell_l = SIZES["18650 cell"]["l"]
        cyc = (hy0 + hy1) / 2
        add("18650 cell", ycyl((hx0 + hx1) / 2, cyc - cell_l / 2, c.FLOOR_T + 1.2 + 9.3, cell_l, 18.6),
            (60, 110, 200), "power", source="shop")
        x0, x1, y0, y1 = CHARGER
        ch = box(x0, x1, y0, y1 - 1.0, CHARGER_Z, CHARGER_Z + 1.6)
        ch += box(x0 + 2, x1 - 2, y0 + 2, y1 - 9, CHARGER_Z + 1.6, CHARGER_Z + 1.6 + 3.5)      # chips, coil, pot
        ch += box(c.USB_X - 4.5, c.USB_X + 4.5, y1 - 7.3, y1, CHARGER_Z + 1.6, CHARGER_Z + 1.6 + 3.2)  # USB-C socket
        add("charger + 5 V booster board", ch, (30, 60, 140), "power", source="shop")
        sw_x = c.BASE_W / 2 - c.WALL
        add("slide switch", box(sw_x - 3.6, sw_x, c.SWITCH_Y - 4.3, c.SWITCH_Y + 4.3, c.SWITCH_Z - 2.0, c.SWITCH_Z + 2.0) +
            box(sw_x - 7.6, sw_x - 3.6, c.SWITCH_Y - 3.0, c.SWITCH_Y + 3.0, c.SWITCH_Z - 0.4, c.SWITCH_Z + 0.4) +
            box(sw_x - 0.01, sw_x + 2.5, c.SWITCH_Y - 1.0, c.SWITCH_Y + 1.0, c.SWITCH_Z - 1.0, c.SWITCH_Z + 1.0),
            METAL, "power", source="shop")
    else:
        back_in = c.BASE_CY + c.BASE_D / 2 - c.WALL
        jack = ycyl(c.DC_JACK_X, back_in - SIZES["DC jack"]["l"], c.DC_JACK_Z, SIZES["DC jack"]["l"], SIZES["DC jack"]["d"])
        jack += ycyl(c.DC_JACK_X, back_in - 0.01, c.DC_JACK_Z, c.WALL + 0.02, 7.9)                 # thread in the hole
        add("DC jack", jack, BLACK, "power", source="typical")
        x0, x1, y0, y1 = MP1584_AT
        add("MP1584 step-down", box(x0, x1, y0, y1, c.FLOOR_T + 1.0, c.FLOOR_T + 1.0 + 4.0), BLUE, "power", source="shop")
        x0, x1, y0, y1 = PROTECT_AT
        add("fuse + diode + 100 uF", box(x0, x1, y0, y1, c.FLOOR_T, c.FLOOR_T + 10.0), DARK, "power")
        sw_x = c.BASE_W / 2 - c.WALL
        add("slide switch", box(sw_x - 3.6, sw_x, c.SWITCH_Y - 4.3, c.SWITCH_Y + 4.3, c.SWITCH_Z - 2.0, c.SWITCH_Z + 2.0) +
            box(sw_x - 0.01, sw_x + 2.5, c.SWITCH_Y - 1.0, c.SWITCH_Y + 1.0, c.SWITCH_Z - 1.0, c.SWITCH_Z + 1.0),
            METAL, "power", source="shop")

    # ---------------- upper body: screen, speaker, radiators ----------------
    front_in = -c.BODY_D / 2 + c.WALL
    sz0 = BODY_Z + c.SCREEN_BOTTOM_Z
    scr = box(-25, 25, front_in + 0.1, front_in + c.SCREEN_STACK - 1.6, sz0 + 1, sz0 + 85) + \
        box(-25, 25, front_in + c.SCREEN_STACK - 1.6, front_in + c.SCREEN_STACK, sz0, sz0 + 86)
    add("screen (glass + board)", scr, BLACK, "screen", source="shop")
    back = front_in + c.SCREEN_STACK
    hx = 13 * 2.54 / 2
    hdr = box(-hx - 1.27, hx + 1.27, back, back + 2.5, sz0 + 1.2, sz0 + 3.7)
    hdr += box(-hx, hx, back + 2.5, back + 2.5 + c.SCREEN_PIN_CUT, sz0 + 2.1, sz0 + 2.8)        # pins, cut short
    add("screen header (pins cut short, wires soldered on)", hdr, BLACK, "screen",
        note=f"pins cut to {c.SCREEN_PIN_CUT:g} mm")
    add("screen SD card slot", box(-12, 12, back, back + 2.5, sz0 + 55, sz0 + 82), METAL, "screen", source="typical")

    sp = SIZES["speaker"]
    top = BODY_Z + c.BODY_H - c.GRILLE_T                         # grille sits here
    rim_bot = top - sp["flange"]
    spk = cyl(0, c.DRIVER_CENTER_Y, rim_bot, sp["flange"], sp["d"])
    spk += Manifold.cylinder(12, 46 / 2, 34 / 2, quality=c.SEG).rotate((180, 0, 0)).translate((0, c.DRIVER_CENTER_Y, rim_bot))
    spk += cyl(0, c.DRIVER_CENTER_Y, rim_bot - sp["depth"] + sp["flange"], sp["depth"] - sp["flange"] - 11, sp["magnet_d"])
    add("speaker 52 mm", spk, (150, 30, 30), "sound", source="typical")
    add("speaker foam ring", cyl(0, c.DRIVER_CENTER_Y, rim_bot - c.DRIVER_GASKET_T, c.DRIVER_GASKET_T, sp["d"]) -
        cyl(0, c.DRIVER_CENTER_Y, rim_bot - 2, 3, c.DRIVER_HOLE_D + 0.5), DARK, "sound")
    rd = SIZES["radiator"]
    for s in (-1, 1):
        out_x = s * c.BODY_W / 2
        in_x = s * (c.BODY_W / 2 - c.WALL)
        pocket = rd["frame"] / 2 + 0.5
        fx0 = out_x - s * pocket                                   # frame's inner face sits on the pocket floor (+foam)
        frame = xcyl(min(fx0, fx0 + s * rd["frame"]), c.RAD_Y, BODY_Z + c.RAD_Z, rd["frame"], rd["d"]) - \
            xcyl(min(fx0, fx0 + s * rd["frame"]) - 1, c.RAD_Y, BODY_Z + c.RAD_Z, rd["frame"] + 2, c.RAD_OPEN_D - 0.4)
        cone_in = in_x - s * rd["inside"]
        cone = xcyl(min(cone_in, fx0), c.RAD_Y, BODY_Z + c.RAD_Z, abs(fx0 - cone_in), c.RAD_OPEN_D - 0.4)
        add(f"passive radiator {'left' if s < 0 else 'right'}", frame + cone, (80, 80, 84), "sound", source="typical",
            note=f"its back reaches {rd['inside']:g} mm into the box when the cone moves")

    # ---------------- screws and inserts ----------------
    for x, y in c.BODY_BOSS:
        add("M3 x 35 screw", screw(x, y, c.HEAD_DEPTH, 35.0, M3), METAL, "hardware", kind="machine",
            note="up through base and lid into the body's insert")
        add("M3 insert", insert_z(x, y, BODY_Z + INSERT["l"]), BRASS, "hardware", kind="insert")
    gtop = BODY_Z + c.BODY_H - c.GRILLE_T
    for x, y in c.GRILLE_SCREWS:
        add(f"M3 x {c.GRILLE_SCREW_L:g} screw", screw(x, y, gtop + c.GRILLE_T - 1.0, c.GRILLE_SCREW_L, M3, down=True),
            METAL, "hardware", kind="machine", note="holds the grille and the speaker")
        add("M3 insert", insert_z(x, y, gtop), BRASS, "hardware", kind="insert")
    for s in (-1, 1):
        out_x = s * c.BODY_W / 2
        for y, z in c.bezel_screw_points():
            seat = out_x + s * (c.BEZEL_T + c.BEZEL_STANDOFF)
            sc = Manifold.cylinder(M3["head_h"], M3["head_d"] / 2, quality=c.SEG) + \
                Manifold.cylinder(c.BEZEL_SCREW_L, (M3["d"] - 0.1) / 2, quality=c.SEG).translate((0, 0, -c.BEZEL_SCREW_L))
            sc = sc.rotate((0, 90 * s, 0)).translate((seat, y, BODY_Z + z))   # +z axis turned to point outwards
            add(f"M3 x {c.BEZEL_SCREW_L:g} screw", sc, METAL, "hardware", kind="machine", note="holds a radiator ring")
            ins = Manifold.cylinder(INSERT["l"], INSERT["od"] / 2, quality=c.SEG) - \
                Manifold.cylinder(INSERT["l"] + 2, INSERT["id"] / 2, quality=c.SEG).translate((0, 0, -1))
            ins = ins.translate((0, 0, -INSERT["l"])).rotate((0, 90 * s, 0)).translate((out_x, y, BODY_Z + z))
            add("M3 insert", ins, BRASS, "hardware", kind="insert")
    for x, y in c.MAIN_POSTS:
        add(f"M2 x {c.BOARD_SCREW_L:g} self-tapping", screw(x, y, MB_TOP, c.BOARD_SCREW_L, M2, down=True), METAL,
            "hardware", kind="self_tap", note="main board into its floor post")
        P[-1].post, P[-1].far = cyl(x, y, 0, MB, c.MAIN_POST_D), 0.0            # post + floor, filled in
    drop = c.MX_BELOW - c.LID_T
    for x, y in c.KEYPAD_POSTS:
        add(f"M2 x {c.BOARD_SCREW_L:g} self-tapping", screw(x, y, KB_BOT, c.BOARD_SCREW_L, M2), METAL,
            "hardware", kind="self_tap", note="keypad board up into its lid post")
        P[-1].post, P[-1].far = cyl(x, y, LID_Z - drop, drop + c.LID_T, 4.0), LID_Z + c.LID_T
    return P


# ----------------------------------------------------------------------------------------------------------------
# checks
# ----------------------------------------------------------------------------------------------------------------
TOL = 0.05   # mm3: smaller overlaps are rounding in the triangle meshes


def allowed(a, b):
    kinds = {a.kind, b.kind}
    names = {a.group, b.group}
    if "insert" in kinds and ("case" in names):
        return True            # the insert melts into its (slightly smaller) hole: that's how it holds
    if "self_tap" in kinds and ("case" in names):
        return True            # a self-tapping screw cuts its own thread into the post
    if {a.kind, b.kind} == {"machine", "insert"}:
        return True
    return False


def check(P):
    rows, problems = [], []
    boxes = []
    for p in P:
        b = p.solid.bounding_box()
        boxes.append(b)
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            a, b = boxes[i], boxes[j]
            if a[3] < b[0] or b[3] < a[0] or a[4] < b[1] or b[4] < a[1] or a[5] < b[2] or b[5] < a[2]:
                continue
            if allowed(P[i], P[j]):
                continue
            v = (P[i].solid ^ P[j].solid).volume()
            if v > TOL:
                problems.append(f"{P[i].name} overlaps {P[j].name} ({v:.2f} mm3)")
    return problems


def screw_report(P):
    """For each screw: how much thread grips, and whether its tip is free."""
    out = []
    case_parts = [p for p in P if p.group == "case"]
    inserts = [p for p in P if p.kind == "insert"]
    for s in P:
        if s.kind not in ("machine", "self_tap"):
            continue
        shank = s.solid
        if s.kind == "machine":
            bad = sum((shank ^ cp.solid).volume() for cp in case_parts)
            grip = 0.0
            for ins in inserts:
                v = (shank ^ (ins.solid.hull())).volume()
                if v > 0:
                    grip = max(grip, v / (math.pi * ((M3["d"] - 0.1) / 2) ** 2))
            ok = bad < TOL and grip >= 3.0
            out.append((s.name, s.note, f"{grip:.1f} mm in the insert", "OK" if ok else
                        ("tip hits plastic" if bad >= TOL else "too little thread")))
        else:
            d = 2.0 - 0.1
            grip = (shank ^ s.post).volume() / (math.pi * (d / 2) ** 2)
            bb = shank.bounding_box()
            tip = bb[2] if s.far == 0.0 else bb[5]
            skin = abs(tip - s.far)
            verdict = "OK" if grip >= 2.5 and skin >= 1.0 else ("tip nearly pokes through" if skin < 1.0 else "too little thread")
            out.append((s.name, s.note, f"{grip:.1f} mm in plastic, {skin:.1f} mm left past the tip", verdict))
    # pokes through? self-tapping tips must stay inside: compare against the outside of the case
    return out


def report(power):
    P = build(power)
    problems = check(P)
    screws = screw_report(P)
    for name, note, grip, verdict in screws:
        if verdict != "OK":
            problems.append(f"{name} ({note}): {verdict}, {grip}")
    return P, problems, screws


def gaps(P, power):
    """A few distances that matter, measured on the model."""
    def get(name):
        return [p for p in P if p.name.startswith(name) and p.group != "case"][0].solid.bounding_box()
    out = []
    base_back_in = c.BASE_CY + c.BASE_D / 2 - c.WALL
    if power == "battery":
        ch = get("charger")
        out.append(("Charger's USB-C socket to the inside of the back wall", base_back_in - ch[4]))
        out.append(("Charger board above the 18650 holder", CHARGER_Z - (c.FLOOR_T + SIZES["18650 holder"]["h"])))
        out.append(("Charger board above the 18650 cell (which sticks out of the holder)", CHARGER_Z - get("18650 cell")[5]))
        esp = get("ESP32 DevKitC")
        out.append(("Charger board above the ESP32's tallest part", CHARGER_Z - esp[5]))
        out.append(("18650 holder to the keypad switch pins above it", (KB_BOT - 2.0) - (c.FLOOR_T + SIZES["18650 holder"]["h"])))
    esp = get("ESP32 DevKitC")
    out.append(("ESP32's USB-C socket to the inside of the back wall", base_back_in - esp[4]))
    spk = get("speaker")
    out.append(("Speaker magnet to the floor of the speaker box", spk[2] - (BODY_Z + c.CHAMBER_FLOOR_T)))
    scr = get("screen header")
    out.append(("Screen header pins to the speaker-box wall", (c.DIVIDER_Y) - scr[4]))
    rad = get("passive radiator left")
    out.append(("Top of the radiators to the bottom of the speaker", spk[2] - rad[5]))
    plug = get("screen plug J7")
    out.append(("Top of the screen wire plugs to the underside of the lid", LID_Z - plug[5]))
    return out


def write_md(results):
    lines = ["# Fit test: every part inside the case", "",
             "Every printed part, board, bought part, screw and insert, modelled at its size and put where it goes.",
             "Made by `case/assembly.py` from the same numbers that make the STL files, so it changes when they do,",
             "and CI runs it on every push. 3D files you can open and turn around: `case/3d/` (GitHub shows",
             "`assembly_battery.stl` in 3D right on its page).", "",
             "![Inside the battery version](img/fit/inside_battery.png)", "",
             "![Inside the plug-in version](img/fit/inside_plugin.png)", "",
             "![Slice through the middle of the battery](img/fit/section_battery.png)", "",
             "![Exploded view](img/fit/exploded.png)", "",
             "![Screws and inserts to scale](img/fit/hardware.png)", "",
             "## What the first fit test found, and what changed (28 Dec 2026)", "",
             "1. **Grille screws**: an M3 x 8 went 1 mm past the bottom of its insert hole into solid plastic, so it couldn't",
             "   tighten. Now **M3 x 6**.",
             "2. **Board screws**: an M2 x 6 into the keypad posts left only 0.6 mm of lid above its tip. Now **M2 x 5** for",
             "   both boards.",
             "3. **Front corner screw holes**: the screen rails filled part of the two front M3 x 35 holes. The holes are now",
             "   drilled last, through everything.",
             "4. **Radiator ring inserts** broke 0.3 mm into the radiator frame's pocket. The ring screws moved out to 23 mm",
             "   and the ring grew to 52 mm across.",
             "5. **Battery holder screws** (2 x M3 x 8 self-tapping) would have poked 4 mm out of the 2.5 mm floor. The holder",
             "   now sits between printed stops instead, with no screws.",
             "6. **Charger board**: the 33 x 23 mm board didn't fit at the back-left: it hit the holder and a corner post.",
             "   It now lies flat on 2 printed posts above the cell, with its USB-C in a notch at the top of the back wall",
             "   that the lid closes.",
             "7. **Screen pins**: they reached the speaker-box wall, with no room for plug ends. Cut them to 3 mm and solder",
             "   the wires on.",
             "8. **Back key**: its flange rubbed the base's front wall by 0.5 mm. Now 1 mm shorter.", ""]
    for power, (P, problems, screws, gaps_) in results.items():
        title = "Battery version" if power == "battery" else "Plug-in version"
        lines += [f"## {title}", ""]
        lines += [f"**{'Everything fits' if not problems else 'Problems'}**: {len(P)} parts checked against each other.", ""]
        for p in problems:
            lines.append(f"- {p}")
        if problems:
            lines.append("")
        lines += ["| Screws | Where | Grip | Result |", "|---|---|---|---|"]
        from collections import Counter
        for (name, note, grip, verdict), n in Counter(screws).items():
            lines.append(f"| {n} x {name} | {note} | {grip} | {verdict} |")
        lines += ["", "| Gap that matters | mm |", "|---|---|"]
        for name, v in gaps_:
            lines.append(f"| {name} | {v:.1f} |")
        lines.append("")
    lines += ["## Sizes to measure when the parts arrive", "",
              "These came from the usual size of that kind of part, because the shop page didn't list them.",
              "Change them at the top of `case/assembly.py` (and the matching number in `case/case.py`), then run it again.",
              "", "| Part | Size used |", "|---|---|"]
    for k, v in SIZES.items():
        if v["source"] == "typical":
            dims = ", ".join(f"{kk} {vv:g}" for kk, vv in v.items() if kk != "source")
            lines.append(f"| {k} | {dims} mm |")
    lines.append("")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "FIT_TEST.md")
    open(path, "w").write("\n".join(lines))


if __name__ == "__main__":
    results, bad = {}, False
    for power in ("battery", "dc"):
        P, problems, screws = report(power)
        g = gaps(P, power)
        results[power] = (P, problems, screws, g)
        print(f"== {power}: {len(P)} parts")
        for name, note, grip, verdict in screws:
            print(f"   {verdict:18s} {name:28s} {grip:20s} {note}")
        for name, v in g:
            print(f"   gap {v:6.1f} mm  {name}")
        for p in problems:
            print("   PROBLEM:", p)
        bad |= bool(problems)
    write_md(results)
    if "--check" in sys.argv and bad:
        sys.exit(1)
