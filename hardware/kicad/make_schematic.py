"""
Builds the KiCad 7 schematic for the Desk Speaker.

Run:   python3 make_schematic.py
Makes: speaker.kicad_sch      battery version (open it in KiCad 7 or newer)
       speaker_dc.kicad_sch   plug-in version (round DC jack, no battery)
       speaker.kicad_sym   (the custom module symbols, so you can reuse them)
       speaker.kicad_pro, sym-lib-table

Why a script? Every wire here is a "net label": two pins with the same label are
connected. Changing a pin = change one line in MODULES or PARTS below and re-run.
KiCad's own symbols (resistor, switch, ...) are copied from your KiCad install.

Check it:  kicad-cli sch erc speaker.kicad_sch
"""
import os, re, uuid, json

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_SYM_DIR = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
ROOT_UUID = "5b4c3e2a-0000-4000-8000-5be4cea0d001"   # fixed, so re-runs give the same file
G = 2.54                                               # KiCad grid (0.1 inch)

_n = 0
def uid():
    """Stable UUIDs: the same script always makes the same file (nice git diffs)."""
    global _n
    _n += 1
    return str(uuid.uuid5(uuid.UUID(ROOT_UUID), str(_n)))

def fnt(extra=""):
    return f'(effects (font (size 1.27 1.27)){extra})'

# ---------------------------------------------------------------- custom module symbols
# Each module is a box. Pins: (name, side) where side is "L" or "R".
# Pin numbers follow the list order. None = leave a gap.
MODULES = {
    "ESP32_DevKitC_38": dict(
        ref="U", value="ESP32-WROOM-32 DevKitC (38 pin)", width=22.86,
        left=["3V3", "EN", "IO36_VP", "IO39_VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26",
              "IO27", "IO14", "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"],
        right=["GND", "IO23", "IO22", "TX0", "RX0", "IO21", "GND", "IO19", "IO18", "IO5",
               "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"]),
    "TFT_ILI9341_2.8": dict(
        ref="DS", value="2.8in ILI9341 SPI screen", width=17.78,
        left=["VCC", "GND", "CS", "RESET", "DC", "SDI_MOSI", "SCK", "LED", "SDO_MISO",
              "T_CLK", "T_CS", "T_DIN", "T_DO", "T_IRQ"],
        right=["SD_CS", "SD_MOSI", "SD_MISO", "SD_SCK"]),
    "MAX98357A_module": dict(
        ref="U", value="MAX98357A I2S amp", width=15.24,
        left=["LRC", "BCLK", "DIN", "GAIN", "SD", "GND", "VIN"],
        right=["SPK+", "SPK-"]),
    "KY040_encoder": dict(
        ref="SW", value="KY-040 rotary encoder", width=15.24,
        left=["CLK", "DT", "SW", "+", "GND"], right=[]),
    "DS3231_module": dict(
        ref="U", value="DS3231 clock module (coin cell)", width=15.24,
        left=["VCC", "GND", "SDA", "SCL"], right=[]),
    "Buck_module": dict(
        ref="U", value="MP1584 step-down (set to 5.1 V)", width=17.78,
        left=["IN+", "IN-"], right=["OUT+", "OUT-"]),
    "Charger_Boost_module": dict(
        ref="U", value="TP4056 charger + 5V boost (USB-C)", width=17.78,
        left=["B+", "B-"], right=["OUT+", "OUT-"]),
}

def module_symbol(name, m, libname="speaker"):
    """Return (lib symbol text, {pin name: (x, y, angle, number)}) in symbol coords (y up)."""
    rows = max(len(m["left"]), len(m["right"]))
    w = m["width"]
    top = G * ((rows + 2) // 2)          # keep every pin on the 2.54 mm grid
    bottom = top - (rows + 1) * G
    pins, out = {}, []
    num = 1
    for side, names in (("L", m["left"]), ("R", m["right"])):
        for i, pname in enumerate(names):
            y = top - G * (i + 1)
            if side == "L":
                x, ang = -w / 2 - G, 0
            else:
                x, ang = w / 2 + G, 180
            key = pname if pname not in pins else f"{pname}#{num}"
            pins[key] = (x, y, ang, str(num))
            out.append(f'(pin passive line (at {x:.2f} {y:.2f} {ang}) (length {G}) '
                       f'(name "{pname}" {fnt()}) (number "{num}" {fnt()}))')
            num += 1
    body = (f'(symbol "{name}_0_1" (rectangle (start {-w/2:.2f} {top:.2f}) (end {w/2:.2f} {bottom:.2f}) '
            f'(stroke (width 0.254) (type default)) (fill (type background))))')
    full = libname + ":" + name if libname else name
    text = (f'(symbol "{full}" (in_bom yes) (on_board yes)\n'
            f'  (property "Reference" "{m["ref"]}" (at 0 {top + 1.27:.2f} 0) {fnt()})\n'
            f'  (property "Value" "{m["value"]}" (at 0 {bottom - 1.27:.2f} 0) {fnt()})\n'
            f'  (property "Footprint" "" (at 0 0 0) {fnt(" hide")})\n'
            f'  (property "Datasheet" "" (at 0 0 0) {fnt(" hide")})\n'
            f'  {body}\n  (symbol "{name}_1_1" {" ".join(out)})\n)')
    return text, pins

# ---------------------------------------------------------------- KiCad library symbols
def lib_symbol(lib, name):
    t = open(os.path.join(KICAD_SYM_DIR, lib + ".kicad_sym")).read()
    i = t.find(f'(symbol "{name}"')
    if i < 0:
        raise SystemExit(f"{lib}:{name} not found in {KICAD_SYM_DIR}")
    d = 0
    for j in range(i, len(t)):
        if t[j] == "(":
            d += 1
        elif t[j] == ")":
            d -= 1
            if d == 0:
                break
    blk = t[i:j + 1].replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"', blk, re.S):
        pins[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)), m.group(4))
    return blk, pins

# ---------------------------------------------------------------- what is on the sheet
# Each part: ref, lib id, position (mm, top-left of sheet = 0,0), and what each pin connects to.
#   "NET"     -> net label
#   "@GND" / "@+5V" / "@+3V3" -> power symbol
#   None      -> no-connect flag (pin left unused on purpose)
NC = None
PARTS = [
    ("U1", "speaker:ESP32_DevKitC_38", (180.34, 101.6), {
        "3V3": "@+3V3", "EN": NC, "IO36_VP": "BATT_SENSE", "IO39_VN": "LIGHT", "IO34": "ENC_CLK",
        "IO35": "ENC_DT", "IO32": "KEY_VOLDOWN", "IO33": "KEY_PLAY", "IO25": "I2S_LRC",
        "IO26": "I2S_BCLK", "IO27": "KEY_VOLUP", "IO14": "KEY_BACK", "IO12": NC, "GND": "@GND",
        "IO13": "ENC_SW", "SD2": NC, "SD3": NC, "CMD": NC, "5V": "@+5V",
        "GND#20": "@GND", "IO23": "SPI_MOSI", "IO22": "I2S_DIN", "TX0": NC, "RX0": NC, "IO21": "I2C_SDA",
        "GND#26": "@GND", "IO19": "SPI_MISO", "IO18": "SPI_SCK", "IO5": "TFT_CS", "IO17": "TFT_RST",
        "IO16": "TFT_DC", "IO4": "KEY_LED", "IO0": NC, "IO2": "TFT_PWM", "IO15": "I2C_SCL", "SD1": NC, "SD0": NC, "CLK": NC}),
    ("DS1", "speaker:TFT_ILI9341_2.8", (73.66, 81.28), {
        "VCC": "@+5V", "GND": "@GND", "CS": "TFT_CS", "RESET": "TFT_RST", "DC": "TFT_DC",
        "SDI_MOSI": "SPI_MOSI", "SCK": "SPI_SCK", "LED": "TFT_LED", "SDO_MISO": "SPI_MISO",
        "T_CLK": NC, "T_CS": NC, "T_DIN": NC, "T_DO": NC, "T_IRQ": NC,
        "SD_CS": NC, "SD_MOSI": NC, "SD_MISO": NC, "SD_SCK": NC}),
    ("U2", "speaker:MAX98357A_module", (299.72, 66.04), {
        "LRC": "I2S_LRC", "BCLK": "I2S_BCLK", "DIN": "I2S_DIN", "GAIN": NC, "SD": NC,
        "GND": "@GND", "VIN": "@+5V", "SPK+": "SPK_P", "SPK-": "SPK_N"}),
    ("LS1", "Device:Speaker", (347.98, 63.5), {"1": "SPK_P", "2": "SPK_N"}),
    # ---------- clock chip, screen brightness, light sensor ----------
    ("U5", "speaker:DS3231_module", (106.68, 149.86), {
        "VCC": "@+3V3", "GND": "@GND", "SDA": "I2C_SDA", "SCL": "I2C_SCL"}),
    ("R4", "Device:R", (45.72, 149.86), {"1": "TFT_PWM", "2": "TFT_LED"}),
    ("R6", "Device:R_Photo", (147.32, 137.16), {"1": "@+3V3", "2": "LIGHT"}),
    ("R5", "Device:R", (147.32, 172.72), {"1": "LIGHT", "2": "@GND"}),
    ("R9", "Device:R", (127.0, 137.16), {"1": "I2C_SDA", "2": "@+3V3"}),
    ("R10", "Device:R", (127.0, 172.72), {"1": "I2C_SCL", "2": "@+3V3"}),
    # ---------- keypad board (perfboard under the lid, 11-wire cable to the main board) ----------
    ("J1", "Connector_Generic:Conn_01x12", (248.92, 157.48), {
        "1": "@GND", "2": "@+3V3", "3": "@+5V", "4": "KEY_VOLDOWN", "5": "KEY_PLAY", "6": "KEY_VOLUP",
        "7": "KEY_BACK", "8": "ENC_CLK", "9": "ENC_DT", "10": "ENC_SW", "11": "KEY_LED", "12": "LIGHT"}),
    ("R3", "Device:R", (337.82, 132.08), {"1": "KEY_LED", "2": "LED_DIN1"}),
    ("D1", "Device:D", (363.22, 132.08), {"1": "LED_VDD", "2": "@+5V"}),
    ("C2", "Device:C", (388.62, 132.08), {"1": "LED_VDD", "2": "@GND"}),
    ("LED1", "LED:WS2812B", (330.2, 175.26), {"1": "LED_VDD", "2": "LED_DIN2", "3": "@GND", "4": "LED_DIN1"}),
    ("LED2", "LED:WS2812B", (330.2, 213.36), {"1": "LED_VDD", "2": "LED_DIN3", "3": "@GND", "4": "LED_DIN2"}),
    ("LED3", "LED:WS2812B", (378.46, 175.26), {"1": "LED_VDD", "2": "LED_DIN4", "3": "@GND", "4": "LED_DIN3"}),
    ("LED4", "LED:WS2812B", (378.46, 213.36), {"1": "LED_VDD", "2": NC, "3": "@GND", "4": "LED_DIN4"}),
    ("ENC1", "Device:RotaryEncoder_Switch", (309.88, 134.62), {
        "A": "ENC_CLK", "B": "ENC_DT", "C": "@GND", "S1": "ENC_SW", "S2": "@GND"}),
    ("R7", "Device:R", (266.7, 137.16), {"1": "ENC_CLK", "2": "@+3V3"}),
    ("R8", "Device:R", (279.4, 137.16), {"1": "ENC_DT", "2": "@+3V3"}),
    ("SW1", "Switch:SW_Push", (276.86, 175.26), {"1": "KEY_VOLDOWN", "2": "@GND"}),
    ("SW2", "Switch:SW_Push", (276.86, 193.04), {"1": "KEY_PLAY", "2": "@GND"}),
    ("SW3", "Switch:SW_Push", (276.86, 210.82), {"1": "KEY_VOLUP", "2": "@GND"}),
    ("SW4", "Switch:SW_Push", (276.86, 228.6), {"1": "KEY_BACK", "2": "@GND"}),
    ("BT1", "Device:Battery_Cell", (50.8, 205.74), {"1": "BAT_P", "2": "BAT_N"}),
    ("U3", "speaker:Charger_Boost_module", (101.6, 205.74), {
        "B+": "BAT_P", "B-": "BAT_N", "OUT+": "VBOOST", "OUT-": "@GND"}),
    ("SW6", "Switch:SW_SPST", (152.4, 203.2), {"1": "VBOOST", "2": "@+5V"}),
    ("C1", "Device:C_Polarized", (190.5, 205.74), {"1": "@+5V", "2": "@GND"}),
    ("R1", "Device:R", (101.6, 228.6), {"1": "BAT_P", "2": "BATT_SENSE"}),
    ("R2", "Device:R", (101.6, 274.32), {"1": "BATT_SENSE", "2": "@GND"}),
]
# ---------- plug-in version: these replace the battery parts ----------
BATTERY_ONLY = {"BT1", "U3", "R1", "R2", "SW6"}
DC_PARTS = [
    ("J2", "Connector:Barrel_Jack", (45.72, 205.74), {"1": "VIN_RAW", "2": "@GND"}),
    ("F1", "Device:Polyfuse", (73.66, 205.74), {"1": "VIN_RAW", "2": "VIN_FUSED"}),
    ("D2", "Device:D_Schottky", (73.66, 236.22), {"1": "VIN_PROT", "2": "VIN_FUSED"}),
    ("C3", "Device:C_Polarized", (73.66, 264.16), {"1": "VIN_PROT", "2": "@GND"}),
    ("U4", "speaker:Buck_module", (111.76, 205.74), {
        "IN+": "VIN_PROT", "IN-": "@GND", "OUT+": "VBUCK", "OUT-": "@GND"}),
    ("SW6", "Switch:SW_SPST", (152.4, 203.2), {"1": "VBUCK", "2": "@+5V"}),
]
DC_VALUES = {"J2": "DC jack 9-12V", "F1": "PTC 1.1A",
             "D2": "SS34 (3 A, 40 V)", "C3": "100uF 25V", "SW6": "Power (slide)"}

VALUES = {"LS1": "52mm 4ohm 5W full range", "SW1": "Vol- (MX key)", "SW2": "Play/Pause (MX key)",
          "SW3": "Vol+ (MX key)", "SW4": "Back (6x6 tact, orange cap)", "J1": "Cable to main board (2x6, 12 wires)", "ENC1": "EC11 knob", "R7": "10k", "R8": "10k", "R9": "4k7", "R10": "4k7",
          "R3": "330", "D1": "1N4148", "C2": "10uF", "LED1": "WS2812B under Vol-", "LED2": "WS2812B under Play",
          "LED3": "WS2812B under Vol+", "LED4": "WS2812B under Back",
          "BT1": "18650 3.7V 2600mAh", "SW6": "Power (slide)", "C1": "1000uF 10V",
          "R1": "100k", "R2": "100k", "R4": "100", "R5": "10k", "R6": "LDR GL5528"}
FLAGS = ["+5V", "GND", "+3V3", "LED_VDD"]   # PWR_FLAG on these nets (they come from modules or a diode)
POWER_NETS = {"+5V", "GND", "+3V3"}          # nets drawn with KiCad power symbols; others get a label

# Where to put the reference and value text of tall parts: ref -> ((dx, dy, justify), (dx, dy, justify))
TEXT_POS = {"J1": ((0, -17.78, ""), (0, -21.59, "")),
            **{f"LED{i}": ((7.62, -8.89, " (justify left)"), (0, 10.16, "")) for i in range(1, 5)}}

# Dashed boxes that group parts: (x1, y1, x2, y2, title)
BOXES = [(223.52, 116.84, 411.48, 243.84, "KEYPAD BOARD (hardware/pcb): 3 MX keys, Back key, EC11 knob, 4 key lights. R5 + R6 also sit on it")]

DC_NOTES = [
    ((20.32, 15.24), "Desk Speaker v0.4, PLUG-IN version. Same label = same wire. Modules are breakout boards, pins named as printed on them."),
    ((20.32, 20.32), "Input rating: 9-12 V DC, 1 A, centre positive, 5.5 x 2.1 mm plug. Set the step-down to 5.1 V with a multimeter BEFORE connecting anything."),
    ((20.32, 25.4), "F1 opens if something shorts (it resets when cool). D2 blocks a wrong-way adapter. The step-down takes up to 28 V, so a 12 V or 19 V plug can't hurt the ESP32."),
    ((20.32, 30.48), "Turn SW6 off before plugging USB into the ESP32 board, so the step-down and the laptop don't both feed +5V."),
    ((20.32, 35.56), "Key lights: D1 drops LED_VDD to about 4.3 V, so the ESP32's 3.3 V data counts as a clear 'high' for the WS2812B."),
    ((20.32, 40.64), "R3 sits next to LED1 on the keypad board (it calms the data line). U2 SD and GAIN left open: mono mix, 9 dB gain. IO36 unused (no battery)."),
    ((20.32, 45.72), "U5 keeps the time with its coin cell (no Wi-Fi needed for alarms). R4: screen brightness by PWM on GPIO 2. R6 + R5: light sensor for auto brightness."),
]

NOTES = [
    ((20.32, 15.24), "Desk Speaker v0.4. Same label = same wire. Modules are breakout boards, pins named as printed on them."),
    ((20.32, 20.32), "Set the booster output to 5.0 V with a multimeter BEFORE connecting anything. BAT_N is not GND (protection IC between)."),
    ((20.32, 25.4), "GPIO34/35 have no internal pull-up: R7/R8 on the keypad board do that job. R9/R10 pull up the clock chip's I2C wires. Keys use INPUT_PULLUP."),
    ((20.32, 30.48), "Turn SW6 off before plugging USB into the ESP32 board, so the booster and the laptop don't both feed +5V."),
    ((20.32, 35.56), "Key lights: D1 drops LED_VDD to about 4.3 V, so the ESP32's 3.3 V data counts as a clear 'high' for the WS2812B."),
    ((20.32, 40.64), "R3 sits next to LED1 on the keypad board (it calms the data line). U2 SD and GAIN left open: mono mix, 9 dB gain."),
    ((20.32, 45.72), "U5 keeps the time with its coin cell (no Wi-Fi needed for alarms). R4: screen brightness by PWM on GPIO 2. R6 + R5: light sensor for auto brightness."),
]

# ---------------------------------------------------------------- build
def main(variant="battery"):
    global _n
    _n = 0                                         # same numbering for every file
    dc = variant == "dc"
    parts = [p for p in PARTS if not (dc and p[0] in BATTERY_ONLY)] + (DC_PARTS if dc else [])
    if dc:                                         # no battery to measure
        ref, lib, pos, conns = parts[0]
        parts[0] = (ref, lib, pos, dict(conns, IO36_VP=NC))
    values = dict(VALUES, **DC_VALUES) if dc else VALUES
    notes = DC_NOTES if dc else NOTES
    lib_text, pinmap = {}, {}
    for name, m in MODULES.items():
        lib_text["speaker:" + name], pinmap["speaker:" + name] = module_symbol(name, m)
    for lib, name in [("Device", "Speaker"), ("Device", "Battery_Cell"), ("Device", "R"),
                      ("Device", "C_Polarized"), ("Switch", "SW_Push"), ("Switch", "SW_SPST"),
                      ("power", "GND"), ("power", "+5V"), ("power", "+3V3"), ("power", "PWR_FLAG"),
                      ("Device", "D"), ("Device", "C"), ("LED", "WS2812B"), ("Connector_Generic", "Conn_01x12"), ("Device", "RotaryEncoder_Switch"),
                      ("Connector", "Barrel_Jack"), ("Device", "Polyfuse"), ("Device", "D_Schottky"),
                      ("Device", "R_Photo")]:
        lib_text[f"{lib}:{name}"], pinmap[f"{lib}:{name}"] = lib_symbol(lib, name)

    items, pwr_n = [], [0]

    def power_angle(net, d):
        """Turn the power symbol so it points away from the part (no text on top of labels)."""
        base = (0, 1) if net == "GND" else (0, -1)       # GND points down, supplies point up
        for ang in (0, 90, 180, 270):                    # KiCad turns symbols counter-clockwise
            bx, by = base
            for _ in range(ang // 90):
                bx, by = by, -bx                         # 90 deg CCW on a y-down sheet
            if (bx, by) == d:
                return ang
        return 0

    def power(net, x, y, angle=0):
        pwr_n[0] += 1
        ref = f"#PWR{pwr_n[0]:02d}" if net != "PWR_FLAG" else f"#FLG{pwr_n[0]:02d}"
        lib = f"power:{net}"
        items.append(placed(lib, ref, net, x, y, angle, hide_ref=True, power_dir=angle))

    def placed(lib, ref, value, x, y, angle=0, hide_ref=False, power_dir=None):
        pins = pinmap[lib]
        pin_uuids = " ".join(f'(pin "{p[3]}" (uuid {uid()}))' for p in pins.values())
        hr = " hide" if hide_ref else ""
        vx, vy, vang, vjust = x, y + 3.81, 0, ""
        rx, ry, rjust = x, y - 3.81, ""
        if ref in TEXT_POS:
            (rdx, rdy, rjust), (vdx, vdy, vjust) = TEXT_POS[ref]
            rx, ry, vx, vy = x + rdx, y + rdy, x + vdx, y + vdy
        if power_dir is not None:
            # put the net name just past the tip of the power symbol, always readable (horizontal)
            base = (0, 1) if value == "GND" else (0, -1)
            bx, by = base
            for _ in range(power_dir // 90):
                bx, by = by, -bx
            vx, vy = x + bx * 5.08, y + by * 5.08
            vang = angle
            vjust = {(-1, 0): " (justify left)", (1, 0): " (justify right)"}.get((bx, by), "")
        return (f'(symbol (lib_id "{lib}") (at {x:.2f} {y:.2f} {angle}) (unit 1) (in_bom yes) (on_board yes) (dnp no)\n'
                f'  (uuid {uid()})\n'
                f'  (property "Reference" "{ref}" (at {rx:.2f} {ry:.2f} 0) {fnt(hr + rjust)})\n'
                f'  (property "Value" "{value}" (at {vx:.2f} {vy:.2f} {vang}) {fnt((" hide" if lib.startswith("speaker:") else "") + vjust)})\n'
                f'  (property "Footprint" "" (at {x:.2f} {y:.2f} 0) {fnt(" hide")})\n'
                f'  (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {fnt(" hide")})\n'
                f'  {pin_uuids}\n'
                f'  (instances (project "speaker" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n)')

    for ref, lib, (X, Y), conns in parts:
        pins = pinmap[lib]
        m = MODULES.get(lib.split(":")[1])
        value = m["value"] if m else values.get(ref, lib.split(":")[1])
        items.append(placed(lib, ref, value, X, Y))
        for pname, (px, py, ang, num) in pins.items():
            key = pname if lib.startswith("speaker:") else num
            if key not in conns:
                raise SystemExit(f"{ref}: pin {key} has no entry in PARTS")
            target = conns[key]
            sx, sy = X + px, Y - py                      # symbol y is up, sheet y is down
            if target is None:
                items.append(f'(no_connect (at {sx:.2f} {sy:.2f}) (uuid {uid()}))')
                continue
            # wire outward from the pin, 2 grid steps
            d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
            ex, ey = sx + d[0] * 2 * G, sy + d[1] * 2 * G
            items.append(f'(wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {ey:.2f})) '
                         f'(stroke (width 0) (type default)) (uuid {uid()}))')
            if target.startswith("@"):
                net = target[1:]
                power(net, ex, ey, power_angle(net, d))
            else:
                langle, just = {(-1, 0): (180, "right"), (1, 0): (0, "left"),
                                (0, 1): (270, "right"), (0, -1): (90, "left")}[d]
                items.append(f'(label "{target}" (at {ex:.2f} {ey:.2f} {langle}) (fields_autoplaced) '
                             f'{fnt(f" (justify {just} bottom)")} (uuid {uid()}))')

    # PWR_FLAGs: each sits on its own short wire with the matching power symbol
    for i, net in enumerate(FLAGS):
        x, y = 309.88 + i * 15.24, 264.16
        items.append(f'(wire (pts (xy {x:.2f} {y:.2f}) (xy {x:.2f} {y + 2 * G:.2f})) '
                     f'(stroke (width 0) (type default)) (uuid {uid()}))')
        power("PWR_FLAG", x, y, 0)
        if net in POWER_NETS:
            power(net, x, y + 2 * G, 0)
        else:
            items.append(f'(label "{net}" (at {x:.2f} {y + 2 * G:.2f} 270) (fields_autoplaced) '
                         f'{fnt(" (justify right bottom)")} (uuid {uid()}))')

    for x1, y1, x2, y2, title in BOXES:
        pts = f"(xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}) (xy {x1:.2f} {y2:.2f}) (xy {x1:.2f} {y1:.2f})"
        items.append(f'(polyline (pts {pts}) (stroke (width 0.3) (type dash)) (uuid {uid()}))')
        items.append(f'(text "{title}" (at {x1 + 2.54:.2f} {y1 + 3.81:.2f} 0) '
                     f'(effects (font (size 2 2) bold) (justify left bottom)) (uuid {uid()}))')

    for (x, y), txt in notes:
        items.append(f'(text "{txt}" (at {x:.2f} {y:.2f} 0) {fnt(" (justify left bottom)")} (uuid {uid()}))')

    sch = (f'(kicad_sch (version 20230121) (generator eeschema)\n'
           f'(uuid {ROOT_UUID})\n(paper "A3")\n'
           f'(title_block (title "Desk Speaker (portable-speaker), {"plug-in" if dc else "battery"} version") (date "2026-12-24") (rev "0.4")\n'
           f'  (comment 1 "ESP32 A2DP speaker, 2.8in screen, keypad board with lights, 52mm driver, {"9-12 V DC jack" if dc else "18650"}")\n'
           f'  (comment 2 "Generated by hardware/kicad/make_schematic.py"))\n'
           f'(lib_symbols\n' + "\n".join(lib_text.values()) + '\n)\n' +
           "\n".join(items) +
           f'\n(sheet_instances (path "/" (page "1")))\n)\n')
    outname = "speaker_dc.kicad_sch" if dc else "speaker.kicad_sch"
    open(os.path.join(HERE, outname), "w").write(sch)

    lib = '(kicad_symbol_lib (version 20220914) (generator make_schematic)\n'
    for name, m in MODULES.items():
        lib += module_symbol(name, m, libname="")[0] + "\n"
    open(os.path.join(HERE, "speaker.kicad_sym"), "w").write(lib + ")\n")
    open(os.path.join(HERE, "sym-lib-table"), "w").write(
        '(sym_lib_table\n  (lib (name "speaker")(type "KiCad")(uri "${KIPRJMOD}/speaker.kicad_sym")(options "")(descr "Desk Speaker modules"))\n)\n')
    pro = os.path.join(HERE, "speaker.kicad_pro")
    if not os.path.exists(pro):
        json.dump({"meta": {"filename": "speaker.kicad_pro", "version": 1}}, open(pro, "w"), indent=2)
    print(f"wrote {outname}, speaker.kicad_sym, sym-lib-table, speaker.kicad_pro")

if __name__ == "__main__":
    main("battery")
    main("dc")
