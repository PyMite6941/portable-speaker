"""
Footprints for the Desk Speaker boards, written by hand so the boards need no KiCad library.

Every footprint is a list of pads in KiCad's own local coordinates (millimetres, y points DOWN,
so "north" = towards the back of the speaker once placed). make_boards.py places them.

Pad tuple: (number, x, y, kind, shape, w, h, drill)
  kind  : "pth" (through hole, both layers), "smd" (top copper only), "npth" (bare hole, no copper)
  shape : "circle", "rect", "oval", "roundrect"
  drill : hole size, or (w, h) for a slot, or 0 for smd
"""

def header_1xN(n, pitch=2.54, drill=1.0, pad=1.7):
    """Straight row of pins along +x. Pin 1 is square so you can find it."""
    return [(str(i + 1), i * pitch, 0, "pth", "rect" if i == 0 else "circle", pad, pad, drill) for i in range(n)]


def header_2xN(n, pitch=2.54, drill=1.0, pad=1.7):
    """Two rows. Pin 1 (0,0), pin 2 (2.54,0), pin 3 (0,2.54)... like a ribbon-cable plug."""
    pads = []
    for k in range(2 * n):
        col, row = k % 2, k // 2
        pads.append((str(k + 1), col * pitch, row * pitch, "pth", "rect" if k == 0 else "circle", pad, pad, drill))
    return pads


def screw_terminal(n, pitch=3.5):
    return [(str(i + 1), i * pitch, 0, "pth", "rect" if i == 0 else "circle", 2.4, 2.4, 1.3) for i in range(n)]


def axial(pitch=10.16, drill=0.8, pad=1.6):
    """Resistor lying flat (1/4 W)."""
    return [("1", 0, 0, "pth", "circle", pad, pad, drill), ("2", pitch, 0, "pth", "circle", pad, pad, drill)]


def radial_cap(pitch=5.0, drill=1.0, pad=1.8):
    """Electrolytic capacitor standing up. Pad 1 (square) is +."""
    return [("1", 0, 0, "pth", "rect", pad, pad, drill), ("2", pitch, 0, "pth", "circle", pad, pad, drill)]


def mx_switch():
    """MX-style key switch (Gateron/Cherry/Outemu, 3-pin or 5-pin). Origin = centre of the switch."""
    return [
        ("", 0, 0, "npth", "circle", 4.0, 4.0, 4.0),        # middle post
        ("", -5.08, 0, "npth", "circle", 1.75, 1.75, 1.75),  # side pegs of 5-pin switches
        ("", 5.08, 0, "npth", "circle", 1.75, 1.75, 1.75),
        ("1", -3.81, -2.54, "pth", "circle", 2.1, 2.1, 1.5),
        ("2", 2.54, -5.08, "pth", "circle", 2.1, 2.1, 1.5),
    ]


def tact_6x6():
    """6 x 6 mm push button. The two legs along the 6.5 mm side are joined inside, so both '1' pads are one contact."""
    return [("1", -3.25, -2.25, "pth", "circle", 2.0, 2.0, 1.0), ("1", 3.25, -2.25, "pth", "circle", 2.0, 2.0, 1.0),
            ("2", -3.25, 2.25, "pth", "circle", 2.0, 2.0, 1.0), ("2", 3.25, 2.25, "pth", "circle", 2.0, 2.0, 1.0)]


def ec11():
    """EC11 rotary encoder with push switch (the bare part a KY-040 board is built around).
    A, C, B face the front (+y), the two switch pins face the back, mounting tabs left and right."""
    return [("A", -2.5, 7.5, "pth", "circle", 1.8, 1.8, 1.0), ("C", 0, 7.5, "pth", "circle", 1.8, 1.8, 1.0),
            ("B", 2.5, 7.5, "pth", "circle", 1.8, 1.8, 1.0),
            ("S1", -2.5, -7.0, "pth", "circle", 1.8, 1.8, 1.0), ("S2", 2.5, -7.0, "pth", "circle", 1.8, 1.8, 1.0),
            ("MP", -5.7, 0, "pth", "oval", 2.2, 3.6, (1.4, 2.8)), ("MP", 5.7, 0, "pth", "oval", 2.2, 3.6, (1.4, 2.8))]


def ws2812b():
    """WS2812B 5050 LED, pads made longer than usual so a normal soldering iron reaches them.
    1 VDD, 2 DOUT, 3 VSS (GND), 4 DIN. Pin 1 is the corner with the cut mark."""
    return [("1", -2.65, -1.6, "smd", "roundrect", 2.0, 1.0, 0), ("2", -2.65, 1.6, "smd", "roundrect", 2.0, 1.0, 0),
            ("3", 2.65, 1.6, "smd", "roundrect", 2.0, 1.0, 0), ("4", 2.65, -1.6, "smd", "roundrect", 2.0, 1.0, 0)]


def smd_1206():
    """1206 resistor or capacitor, hand-solder pads."""
    return [("1", -1.6, 0, "smd", "roundrect", 1.4, 1.8, 0), ("2", 1.6, 0, "smd", "roundrect", 1.4, 1.8, 0)]


def sod123():
    """1N4148W diode. Pad 1 = cathode (the end with the stripe)."""
    return [("1", -1.75, 0, "smd", "roundrect", 1.3, 1.2, 0), ("2", 1.75, 0, "smd", "roundrect", 1.3, 1.2, 0)]


def ldr_5mm():
    """GL5528 light sensor, legs 3.4 mm apart."""
    return [("1", -1.7, 0, "pth", "circle", 1.6, 1.6, 0.8), ("2", 1.7, 0, "pth", "circle", 1.6, 1.6, 0.8)]


def mounting_hole(d=2.4):
    return [("", 0, 0, "npth", "circle", d, d, d)]


def mp1584_module():
    """MP1584 mini step-down board (about 22 x 17 mm). Its 4 corner pads sit over these holes;
    if yours differ, solder short pieces of wire from its pads into these holes."""
    return [("IN+", -9.5, -6.0, "pth", "rect", 2.2, 2.2, 1.2), ("IN-", -9.5, 6.0, "pth", "circle", 2.2, 2.2, 1.2),
            ("OUT+", 9.5, -6.0, "pth", "rect", 2.2, 2.2, 1.2), ("OUT-", 9.5, 6.0, "pth", "circle", 2.2, 2.2, 1.2)]


def polyfuse_radial():
    return [("1", 0, 0, "pth", "circle", 1.8, 1.8, 0.9), ("2", 5.08, 0, "pth", "circle", 1.8, 1.8, 0.9)]


def diode_do201(pitch=15.24):
    """1N5822 (3 A Schottky) lying flat. Pad 1 (square) = cathode, the end with the stripe."""
    return [("1", 0, 0, "pth", "rect", 2.4, 2.4, 1.4), ("2", pitch, 0, "pth", "circle", 2.4, 2.4, 1.4)]
