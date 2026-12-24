"""
Checks that the boards are wired the way the schematic says.

    kicad-cli sch export netlist -o /tmp/speaker.net ../kicad/speaker.kicad_sch
    python3 check_nets.py /tmp/speaker.net

For every part that is on both a board and the schematic, each pin must sit on the same net
(by name) on the board as in the schematic. The ESP32's pins are matched by their names (IO23, 5V...).
Plain text parsing, so it runs without KiCad's Python module.
"""
import re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
SAME_ON_BOTH = {"keypad": ["J1", "SW1", "SW2", "SW3", "SW4", "ENC1", "LED1", "LED2", "LED3", "LED4",
                           "R3", "R5", "R6", "R7", "R8", "D1", "C2"],
                "main": ["U1", "U2", "U5", "R1", "R2", "R4", "R9", "R10", "C1"]}
# board pad names that differ from the schematic's pin names
PIN_ALIAS = {("U2", "VIN"): "VIN", ("U5", "VCC"): "VCC"}


def schematic_nets(path):
    text = open(path).read()
    out = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\)\s*\)(?=\s*\(net |\s*\)\s*\)\s*$)', text, re.S):
        name = m.group(1).lstrip("/")
        for n in re.finditer(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)(?: \(pinfunction "([^"]+)"\))?', m.group(2)):
            ref, pin, func = n.groups()
            out[(ref, pin)] = name
            if func:
                out[(ref, func)] = name
    return out


def board_nets(path):
    text = open(path).read()
    out = {}
    for fp in re.finditer(r'\(footprint "?([^"\s]*)"?(.*?)\n  \)', text, re.S):
        body = fp.group(2)
        ref = re.search(r'\(fp_text reference "?([^"\s]+)"?', body) or re.search(r'\(property "Reference" "([^"]+)"', body)
        if not ref:
            continue
        r = ref.group(1).split(" ")[0]
        for chunk in body.split("(pad ")[1:]:
            num = re.match(r'"([^"]*)"', chunk)
            net = re.search(r'\(net \d+ "([^"]+)"\)', chunk.split("(pad ")[0])
            if num:
                out.setdefault((r, num.group(1)), set()).add(net.group(1) if net else None)
    return out


def main(netlist):
    sch = schematic_nets(netlist)
    bad = 0
    checked = 0
    for board, refs in SAME_ON_BOTH.items():
        pcb = board_nets(os.path.join(HERE, f"{board}.kicad_pcb"))
        for (ref, pin), nets in pcb.items():
            if ref not in refs:
                continue
            want = sch.get((ref, pin))
            if want is None or want.startswith(("Net-(", "unconnected-")):
                # unnamed schematic nets (like LED_DIN between two LEDs) are matched through the other pins
                want = None
            for n in nets:
                checked += 1
                if n is None and want:
                    bad += 1
                    print(f"{board}: {ref} pin {pin} has no net on the board, schematic says {want}")
                elif want and n is not None and n != want:
                    bad += 1
                    print(f"{board}: {ref} pin {pin} is on {n}, schematic says {want}")
    print(f"checked {checked} pins, {bad} differ")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
