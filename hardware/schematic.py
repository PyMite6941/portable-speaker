"""
Desk Speaker wiring schematic.
Run:  python3 schematic.py   -> writes schematic.svg and schematic.png next to this file
Needs: pip install schemdraw matplotlib

How to read it: wires with the SAME label are connected (like net labels in KiCad).
"""
import os
import schemdraw
import schemdraw.elements as elm

here = os.path.dirname(os.path.abspath(__file__))
schemdraw.config(fontsize=11)

def module(d, name, left=(), right=(), at=(0, 0), w=4.5):
    """A box with labelled pins. left/right: list of (pin name, net label)."""
    pins = [elm.IcPin(name=p, side="left", slot=f"{i+1}/{len(left)}") for i, (p, _) in enumerate(left)]
    pins += [elm.IcPin(name=p, side="right", slot=f"{i+1}/{len(right)}") for i, (p, _) in enumerate(right)]
    n = max(len(left), len(right), 1)
    ic = elm.Ic(pins=pins, size=(w, 0.75 * n + 0.75), pinspacing=0.75, edgepadW=0.5, lofst=0.15).right().at(at).label(name, "top", fontsize=13)
    d += ic
    for p, net in left:
        if net:
            d += elm.Line().left(1.2).at(getattr(ic, p))
            d += elm.Label().label(net, "left", fontsize=10)
    for p, net in right:
        if net:
            d += elm.Line().right(1.2).at(getattr(ic, p))
            d += elm.Label().label(net, "right", fontsize=10)
    return ic

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2)
    # ---- ESP32 ----
    module(d, "ESP32-WROOM-32 DevKitC", at=(0, 0), w=6,
           left=[("5V", "+5V"), ("3V3", "+3V3"), ("GND", "GND"),
                 ("GPIO18", "SPI_SCK"), ("GPIO23", "SPI_MOSI"), ("GPIO19", "SPI_MISO"),
                 ("GPIO5", "TFT_CS"), ("GPIO16", "TFT_DC"), ("GPIO17", "TFT_RST")],
           right=[("GPIO26", "I2S_BCLK"), ("GPIO25", "I2S_LRC"), ("GPIO22", "I2S_DIN"),
                  ("GPIO32", "KEY_VOLDOWN"), ("GPIO33", "KEY_PLAY"), ("GPIO27", "KEY_VOLUP"),
                  ("GPIO14", "KEY_BACK"), ("GPIO34", "ENC_CLK"), ("GPIO35", "ENC_DT"),
                  ("GPIO13", "ENC_SW"), ("GPIO36", "BATT_SENSE")])

    # ---- Screen ----
    module(d, '2.8" ILI9341 screen (SPI)', at=(-12, 2), w=4,
           right=[("VCC", "+5V"), ("GND", "GND"), ("CS", "TFT_CS"), ("RESET", "TFT_RST"),
                  ("DC", "TFT_DC"), ("SDI", "SPI_MOSI"), ("SCK", "SPI_SCK"), ("LED", "+3V3"), ("SDO", "SPI_MISO")])

    # ---- Amp ----
    amp = module(d, "MAX98357A amp (I2S)", at=(14, 4), w=4,
                 left=[("LRC", "I2S_LRC"), ("BCLK", "I2S_BCLK"), ("DIN", "I2S_DIN"),
                       ("GAIN", ""), ("SD", ""), ("GND", "GND"), ("VIN", "+5V")],
                 right=[("OUT+", ""), ("OUT-", "")])
    d += elm.Line().right(1).at(amp["OUT+"])
    spk = elm.Speaker().right().anchor("in1").label("40 mm 4 Ω 3 W", "right")
    d += spk
    d += elm.Wire("-|").at(amp["OUT-"]).to(spk.in2)

    # ---- Keys ----
    y = -5
    for i, net in enumerate(["KEY_VOLDOWN", "KEY_PLAY", "KEY_VOLUP", "KEY_BACK"]):
        x = 12 + i * 3
        d += elm.Label().at((x, y)).label(net, "top", fontsize=10)
        d += elm.Button().down().at((x, y)).length(1.5)
        d += elm.Ground()
    d += elm.Label().at((18, -8.5)).label("Keys: INPUT_PULLUP, pressed = LOW", "bottom", fontsize=10)

    # ---- Encoder ----
    module(d, "KY-040 knob", at=(25, -1), w=3,
           left=[("CLK", "ENC_CLK"), ("DT", "ENC_DT"), ("SW", "ENC_SW"), ("+", "+3V3"), ("GND", "GND")])

    # ---- Power ----
    # Cell: + at the top. B- is NOT ground: the charger's protection sits between B- and OUT-.
    bat = elm.Battery().up().at((-16, -12)).label("18650 3.7 V\n2600 mAh", "bottom")
    d += bat
    chg = module(d, "Charger + 5 V booster\n(set OUT to 5.0 V first!)", at=(-8, -11), w=5,
                 left=[("B-", ""), ("B+", "")], right=[("OUT-", ""), ("OUT+", "")])
    d += elm.Wire("|-").at(bat.end).to(chg["B+"])
    # B- wire: down from the cell bottom, across, then up into B- (keeps it apart from the B+ wire)
    bx, by = bat.start
    d += elm.Line().at((bx, by)).down(0.75)
    d += elm.Line().right(4)
    d += elm.Wire("|-").to(chg["B-"])
    d += elm.Line().right(1).at(chg["OUT+"])
    d += elm.Switch().right().label("slide switch", "top")
    d += elm.Line().right(1)
    d += elm.Label().label("+5V", "right", fontsize=10)
    d += elm.Line().right(1).at(chg["OUT-"])
    d += elm.Ground()
    # bulk capacitor on the 5 V rail
    d += elm.Label().at((8, -9)).label("+5V", "top", fontsize=10)
    d += elm.Capacitor(polar=True).down().at((8, -9)).label("1000 µF 10 V, close to the amp", loc="bottom")
    d += elm.Ground()
    # battery voltage divider -> GPIO36
    d += elm.Label().at((0, -15)).label("cell + (B+)", "top", fontsize=10)
    d += elm.Resistor().down().at((0, -15)).label("100 kΩ", loc="bottom")
    d += elm.Dot()
    tap = d.here
    d += elm.Resistor().down().label("100 kΩ", loc="bottom")
    d += elm.Ground()
    d += elm.Line().left(1.5).at(tap)
    d += elm.Label().label("BATT_SENSE", "left", fontsize=10)

    d.save(os.path.join(here, "schematic.svg"))
    d.save(os.path.join(here, "schematic.png"), dpi=130)
print("saved")
