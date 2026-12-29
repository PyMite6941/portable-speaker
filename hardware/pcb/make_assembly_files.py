"""
Makes the files PCBWay's assembly (PCBA) quote form asks for, straight from the two .kicad_pcb boards:

  assembly/<board>_bom.csv   parts list (BOM): what goes where, how many, what kind
  assembly/<board>_cpl.csv   pick-and-place list (centroid): where each surface-mount part sits

Run it from anywhere:   python3 hardware/pcb/make_assembly_files.py
Check mode (CI):        python3 hardware/pcb/make_assembly_files.py --check
  --check fails if a board has a part this script doesn't know, or if the CSVs in the repo are out of date.

How it works, in short:
  1. Read every (footprint ...) block in the board file: its reference (R5, LED1...), position and pad types.
  2. Look the reference up in PARTS below, which says what real part goes there.
  3. Group identical parts into one BOM line ("R5, R7, R8 | 3 x 10k").
  4. For surface-mount parts (pads only on top copper), write the centre position. The CPL uses the usual
     maker convention: (0, 0) is the bottom-left corner of the board and Y points UP. KiCad's Y points
     DOWN, so the script flips it.
"""

import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assembly")
BOARDS = ["keypad", "main"]

# Columns in the order of PCBWay's sample BOM.
BOM_COLS = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
            "Package/Footprint", "Type", "Your Instructions / Notes"]
CPL_COLS = ["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation"]

# What real part goes on each footprint. "type" is SMD, THT (through hole) or Module (a ready-made board).
# "mfr"/"mpn" are left generic on purpose: these are common parts, and PCBWay can pick an equivalent.
_R1206 = dict(pkg="1206", type="SMD", mfr="Any", mpn="1206 resistor, 1%, 1/4 W")
_AXIAL = dict(pkg="Axial, 10.16 mm (0.4 in) lead spacing", type="THT", mfr="Any", mpn="Metal film resistor, 1%, 1/4 W")
PARTS = {
    "keypad": {
        "LED1": dict(desc="WS2812B RGB LED with built-in driver (key light)", pkg="5050, 4 pins", type="SMD",
                     mfr="Worldsemi", mpn="WS2812B (4-pin)",
                     note="Pin 1 = VDD. Match the cut corner to the pin 1 mark on the silkscreen."),
        "D1": dict(desc="Switching diode 1N4148W", pkg="SOD-123", type="SMD", mfr="Any", mpn="1N4148W",
                   note="Stripe (cathode) on pad 1, the pad marked on the silkscreen."),
        "R3": dict(desc="330 ohm", **_R1206),
        "R5": dict(desc="10k ohm", **_R1206),
        "C2": dict(desc="10 uF ceramic capacitor, 16 V or more, X5R or X7R", pkg="1206", type="SMD", mfr="Any",
                   mpn="1206 MLCC 10 uF 16 V"),
        "R6": dict(desc="Light sensor (photoresistor) GL5528", pkg="5 mm, leads 3.4 mm apart", type="THT", mfr="Any",
                   mpn="GL5528", note="Stand it about 3 mm above the board."),
        "SW4": dict(desc="Tact switch 6 x 6 mm, 9.5 mm tall, 4 pins (Back key)", pkg="6 x 6 mm THT", type="THT",
                    mfr="Any", mpn="Tact 6x6x9.5"),
        "ENC1": dict(desc="Rotary encoder EC11 with push switch, 20 mm grooved (plum) shaft, 20 pulses",
                     pkg="EC11, 5 pins + 2 tabs", type="THT", mfr="Any", mpn="EC11 20 mm plum shaft"),
        "SW1": dict(desc="MX-style key switch, 5 pins (Vol-, Play, Vol+)", pkg="MX footprint, PCB-mount 5 pin", type="THT",
                    mfr="Gateron or similar", mpn="MX-compatible 5-pin switch",
                    note="Please leave these 3 OFF the board (do not place). The owner fits them through the lid "
                         "so they line up with the key holes."),
        "J1": dict(desc="Pin header 2 x 6, 2.54 mm, straight (cable to the main board)", pkg="2x6 2.54 mm",
                   type="THT", mfr="Any", mpn="2x6 male pin header 2.54 mm",
                   note="Fit from the BOTTOM side, pins pointing down, solder on the top."),
    },
    "main": {
        "U1": dict(desc="Female socket 1 x 19, 2.54 mm, for the ESP32 DevKitC (2 rows, 25.4 mm apart)",
                   pkg="2 x 1x19 female header 2.54 mm", type="THT", mfr="Any", mpn="1x19 female header 2.54 mm",
                   qty_each=2, note="2 pieces (one per row). The ESP32 board plugs in afterwards; see the module lines."),
        "U2": dict(desc="MAX98357A I2S amplifier breakout board, 7 pins", pkg="Module, 1x7 2.54 mm", type="Module",
                   mfr="Any", mpn="MAX98357A breakout",
                   note="Solder flat, components up, pins straight into the row marked LRC...VIN."),
        "U5": dict(desc="Pin header 1 x 5, 2.54 mm (for the small DS3231 clock board)", pkg="1x5 male 2.54 mm",
                   type="THT", mfr="Any", mpn="1x5 male pin header 2.54 mm"),
        "J7": dict(desc="Pin header 1 x 9, 2.54 mm (screen plug)", pkg="1x9 male 2.54 mm", type="THT",
                   mfr="Any", mpn="1x9 male pin header 2.54 mm"),
        "J8": dict(desc="Pin header 1 x 4, 2.54 mm (I2C / touch plug)", pkg="1x4 male 2.54 mm", type="THT",
                   mfr="Any", mpn="1x4 male pin header 2.54 mm"),
        "J1": dict(desc="Pin header 2 x 6, 2.54 mm, straight (cable to the keypad)", pkg="2x6 2.54 mm",
                   type="THT", mfr="Any", mpn="2x6 male pin header 2.54 mm"),
        "J2": dict(desc="Screw terminal, 3 pins, 3.5 mm pitch (power in: 5V, GND, BAT+)", pkg="3 pin 3.5 mm",
                   type="THT", mfr="Any", mpn="3-pin 3.5 mm PCB screw terminal",
                   note="Wire entries facing the middle of the board: the board edge is next to the case wall."),
        "C1": dict(desc="1000 uF electrolytic capacitor, 10 V or more, 105 C", pkg="Radial, 5 mm lead spacing, "
                   "max 10 mm wide, max 12.5 mm tall", type="THT", mfr="Any", mpn="1000 uF 16 V 10 x 12.5 mm",
                   note="Polarised: + lead into the square pad. Must be 12.5 mm tall or less to fit the case."),
        "R1": dict(desc="100k ohm", **_AXIAL),
        "R9": dict(desc="4.7k ohm", **_AXIAL),
        "R4": dict(desc="100 ohm", **_AXIAL),
    },
}
# Parts that share a line with the first one listed.
SAME_AS = {"keypad": {"LED2": "LED1", "LED3": "LED1", "LED4": "LED1", "R7": "R5", "R8": "R5",
                      "SW2": "SW1", "SW3": "SW1"},
           "main": {"R2": "R1", "R10": "R9"}}

# Ready-made boards that plug or wire in. Not soldered to these PCBs, but needed for a full build.
MODULES = {
    "main": [
        ("U1 (module)", 1, "ESP32-WROOM-32 DevKitC, 38 pins, rows 25.4 mm apart", "Module",
         "Plugs into the U1 sockets, USB-C towards the back edge."),
        ("U5 (module)", 1, "DS3231 clock board, small Raspberry Pi type (3V3, SDA, SCL, NC, GND)", "Module",
         "Plugs onto the U5 header."),
    ],
}


def footprints(text):
    """Yield one dict per (footprint ...) block in a .kicad_pcb file."""
    starts = [m.start() for m in re.finditer(r"\(footprint ", text)] + [len(text)]
    for a, b in zip(starts, starts[1:]):
        blk = text[a:b]
        ref = re.search(r'\(property "Reference" "([^"]*)"', blk) or re.search(r'fp_text reference "([^"]*)"', blk)
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", blk)
        layer = re.search(r'\(layer "([^"]*)"', blk).group(1)
        kinds = set(re.findall(r'\(pad "[^"]*" (\w+)', blk))
        yield dict(ref=ref.group(1).split()[0],  # the silkscreen text can be "R3 330"
                   x=float(at.group(1)), y=float(at.group(2)),
                   rot=float(at.group(3) or 0), layer=layer, kinds=kinds)


def board_box(text):
    """Bounding box of the Edge.Cuts outline: (min x, min y, max x, max y) in KiCad coordinates."""
    xs, ys = [], []
    # A board line keeps start/end on its first line and the layer on the next, so read lines in pairs.
    lines = text.splitlines()
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line.lstrip().startswith(("(gr_line", "(gr_arc")) and "Edge.Cuts" in line + nxt:
            for x, y in re.findall(r"\((?:start|end|mid) ([-\d.]+) ([-\d.]+)\)", line):
                xs.append(float(x))
                ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def build(board):
    text = open(os.path.join(HERE, board + ".kicad_pcb")).read()
    fps = [f for f in footprints(text) if f["kinds"] != {"np_thru_hole"}]  # skip bare screw holes
    known, same = PARTS[board], SAME_AS[board]
    unknown = [f["ref"] for f in fps if f["ref"] not in known and f["ref"] not in same]
    if unknown:
        raise SystemExit(f"{board}: no part listed for {', '.join(unknown)} - add it to PARTS in this script")

    groups = {}
    for f in fps:
        key = same.get(f["ref"], f["ref"])
        groups.setdefault(key, []).append(f["ref"])

    bom = []
    for key in sorted(groups, key=lambda k: (known[k]["type"] != "SMD", natural(k))):
        p, refs = known[key], sorted(groups[key], key=natural)
        qty = len(refs) * p.get("qty_each", 1)
        bom.append([", ".join(refs), qty, p["mfr"], p["mpn"], p["desc"], p["pkg"], p["type"], p.get("note", "")])
    for des, qty, desc, typ, note in MODULES.get(board, []):
        bom.append([des, qty, "Any", "", desc, "Module", typ, note])
    bom = [[i + 1] + row for i, row in enumerate(bom)]

    x0, _, _, y1 = board_box(text)
    cpl = []
    for f in sorted(fps, key=lambda f: natural(f["ref"])):
        if f["kinds"] == {"smd"}:
            side = "Top" if f["layer"] == "F.Cu" else "Bottom"
            cpl.append([f["ref"], f"{f['x'] - x0:.2f}", f"{y1 - f['y']:.2f}", side, f"{f['rot']:g}"])
    return bom, cpl


def to_csv(cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    w.writerows(rows)
    return buf.getvalue()


def main():
    check = "--check" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    stale = []
    for board in BOARDS:
        bom, cpl = build(board)
        files = {f"{board}_bom.csv": to_csv(BOM_COLS, bom)}
        if cpl:  # the main board is all through-hole, so it has no pick-and-place list
            files[f"{board}_cpl.csv"] = to_csv(CPL_COLS, cpl)
        for name, body in files.items():
            path = os.path.join(OUT, name)
            if check:
                old = open(path).read() if os.path.exists(path) else None
                if old != body:
                    stale.append(name)
            else:
                open(path, "w").write(body)
        smd = sum(int(r[2]) for r in bom if r[7] == "SMD")
        tht = sum(int(r[2]) for r in bom if r[7] == "THT")
        print(f"{board}: {len(bom)} BOM lines, {smd} SMD parts, {tht} through-hole parts, {len(cpl)} in the CPL")
    if stale:
        raise SystemExit("Out of date, run make_assembly_files.py and commit: " + ", ".join(stale))


if __name__ == "__main__":
    main()
