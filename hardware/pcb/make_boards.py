"""
Makes the two Desk Speaker circuit boards (KiCad 7/8 files), routes the copper, checks them and
writes the files PCBWay needs.

    python3 make_boards.py            # needs KiCad's Python module "pcbnew" (comes with KiCad)

Boards:
  keypad  : sits under the key deck. 3 mechanical keys, Back button, knob, 4 key lights, light sensor.
  main    : sits on the floor of the base. ESP32 DevKitC (on sockets, USB-C at the back), amp, clock chip,
            plugs for the screen, the keypad cable and power.

Coordinates below are the CASE's coordinates in mm (x = right, y = towards the back, same numbers
as case/case.py), so a board part and its hole in the case line up by construction.
KiCad's y points down, so to_k() flips it.
"""
import math, os, sys, json
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts as P
from router import Grid, simplify, FREE, BLOCKED

HERE = os.path.dirname(os.path.abspath(__file__))
OX, OY = 100.0, 100.0
SIGNAL_W, POWER_W, ROUTE_CLR = 0.25, 0.6, 0.25      # track widths and the gap the router keeps (DRC needs 0.2)
VIA_D, VIA_DRILL = 0.8, 0.4
EDGE_CLR = 0.6
PITCH = 0.254        # router grid: 1/10 of the 2.54 mm pin spacing, so tracks can pass between header pins

def to_k(x, y):
    return x + OX, OY - y

def mm(v):
    return pcbnew.FromMM(v)

def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


# ------------------------------------------------------------------ the two boards
DEVKIT_RIGHT = ["3V3", "EN", "IO36_VP", "IO39_VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14",
                "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"]          # DevKitC's left column, antenna end first
DEVKIT_LEFT = ["GND", "IO23", "IO22", "TX0", "RX0", "IO21", "GND", "IO19", "IO18", "IO5", "IO17", "IO16", "IO4",
               "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"]                   # DevKitC's right column
DEVKIT_NETS = {"3V3": "+3V3", "5V": "+5V", "GND": "GND", "IO36_VP": "BATT_SENSE", "IO39_VN": "LIGHT",
               "IO34": "ENC_CLK", "IO35": "ENC_DT", "IO32": "KEY_VOLDOWN", "IO33": "KEY_PLAY", "IO25": "I2S_LRC",
               "IO26": "I2S_BCLK", "IO27": "KEY_VOLUP", "IO14": "KEY_BACK", "IO13": "ENC_SW", "IO23": "SPI_MOSI",
               "IO22": "I2S_DIN", "IO21": "I2C_SDA", "IO19": "SPI_MISO", "IO18": "SPI_SCK", "IO5": "TFT_CS",
               "IO17": "TFT_RST", "IO16": "TFT_DC", "IO4": "KEY_LED", "IO2": "TFT_PWM", "IO15": "I2C_SCL"}

# the 12-wire cable between the boards (same pin numbers on both ends)
CABLE = ["GND", "+3V3", "+5V", "KEY_VOLDOWN", "KEY_PLAY", "KEY_VOLUP", "KEY_BACK", "ENC_CLK", "ENC_DT", "ENC_SW",
         "KEY_LED", "LIGHT"]
CABLE_SHORT = ["GND", "3V3", "5V", "VOL-", "PLAY", "VOL+", "BACK", "CLK", "DT", "SW", "LED", "LIGHT"]


def cable_pads(x1, y1, step_row, step_col):
    """2 x 6 pins. Pin n: row (n-1)//2 moves by step_row, column (n-1)%2 by step_col (case mm)."""
    pads = []
    for k in range(12):
        r, c = k // 2, k % 2
        cx = x1 + r * step_row[0] + c * step_col[0]
        cy = y1 + r * step_row[1] + c * step_col[1]
        pads.append((str(k + 1), cx, cy))
    return pads


def keypad():
    b = dict(name="keypad", title="Desk Speaker keypad v0.4", power={"+5V", "GND", "LED_VDD"}, power_w=0.5)
    b["outline"] = [(-40, -64, 5), (40, -64, 5), (40, -38, 1), (-40, -38, 1)]
    keys = [("SW1", "Vol-", -31, "KEY_VOLDOWN"), ("SW2", "Play", -13, "KEY_PLAY"), ("SW3", "Vol+", 5, "KEY_VOLUP")]
    pl = []
    for ref, val, x, net in keys:
        pl.append(dict(ref=ref, value=val + " (MX key)", fp=P.mx_switch(), at=(x, -52), nets={"1": net, "2": "GND"},
                       box=(14, 14)))
    pl.append(dict(ref="SW4", value="Back (6x6 tact, 9.5 mm)", fp=P.tact_6x6(), at=(18.5, -57),
                   nets={"1": "KEY_BACK", "2": "GND"}, box=(6, 6)))
    pl.append(dict(ref="ENC1", value="EC11 knob", fp=P.ec11(), at=(32, -48),
                   nets={"A": "ENC_CLK", "B": "ENC_DT", "C": "GND", "S1": "ENC_SW", "S2": "GND"}, box=(12, 12)))
    leds = [(-31, -42.5), (-13, -42.5), (5, -42.5), (18.5, -45.5)]
    for i, (x, y) in enumerate(leds):
        n = i + 1
        pl.append(dict(ref=f"LED{n}", value="WS2812B", fp=P.ws2812b(), at=(x, y),
                       nets={"1": "LED_VDD", "2": f"LED_DIN{n + 1}" if n < 4 else None, "3": "GND", "4": f"LED_DIN{n}"},
                       box=(5, 5), pin1_mark=True))
    smd = [("R5", "10k", -32, "LIGHT", "GND"), ("R8", "10k", -24, "ENC_DT", "+3V3"), ("R7", "10k", -16, "ENC_CLK", "+3V3"),
           ("C2", "10uF", -8, "LED_VDD", "GND"), ("R3", "330", 8, "KEY_LED", "LED_DIN1")]
    for ref, val, x, n1, n2 in smd:
        pl.append(dict(ref=ref, value=val, fp=P.smd_1206(), at=(x, -61.5), nets={"1": n1, "2": n2}, box=(3.2, 1.6)))
    pl.append(dict(ref="D1", value="1N4148W diode", fp=P.sod123(), at=(0, -61.5), nets={"1": "LED_VDD", "2": "+5V"},
                   box=(2.7, 1.6), cathode_mark=True))
    pl.append(dict(ref="R6", value="LDR GL5528", fp=P.ldr_5mm(), at=(-37.5, -41.2), rot=90,
                   nets={"1": "+3V3", "2": "LIGHT"}, circle=2.55))
    # cable plug, soldered in from the BOTTOM so it points down into the base
    jp = cable_pads(24.5, -59.2, (2.54, 0), (0, -2.54))
    pl.append(dict(ref="J1", value="To main board (2x6, fit from below)", custom=jp, nets={p[0]: CABLE[int(p[0]) - 1] for p in jp},
                   bottom=True, labels={p[0]: CABLE_SHORT[int(p[0]) - 1] for p in jp}))
    for i, (x, y) in enumerate([(-22, -42.5), (12.5, -42.5)]):
        pl.append(dict(ref=f"H{i + 1}", value="M2", fp=P.mounting_hole(2.4), at=(x, y), keepout=2.0))
    b["legends"] = [("J1 from below: 1 GND 2 3V3 3 5V 4 VOL- 5 PLAY 6 VOL+", (-8, -60.6), 0.8, "B", True),
                    ("7 BACK 8 CLK 9 DT 10 SW 11 LED 12 LIGHT (odd row = back)", (-8, -62.2), 0.8, "B", True)]
    b["parts"] = pl
    return b


def main_board():
    b = dict(name="main", title="Desk Speaker main board v0.4", power={"+5V", "GND", "BAT_P"}, power_w=0.6,
             grid_anchor=(-1.0, -15.79))
    b["outline"] = [(-3.6, -58, 2), (40, -58, 2), (40, -35.25, 0), (24.75, -35.25, 0), (24.75, -24.75, 0),
                    (40, -24.75, 0), (40, 24.75, 0), (24.75, 24.75, 0), (24.75, 34.0, 1), (-3.6, 34.0, 1)]
    pl = []
    u1 = []
    for k in range(19):
        y = -17.06 + 2.54 * k
        u1.append((DEVKIT_RIGHT[k], 23.25, y))
        u1.append((DEVKIT_LEFT[k], -2.15, y))
    nets = {name: DEVKIT_NETS.get(name) for name, _, _ in u1}
    pl.append(dict(ref="U1", value="ESP32 DevKitC 38-pin (2 x 19 sockets, rows 25.4 mm apart)", custom=u1, nets=nets,
                   socket=True, outline_box=(-3.4, -21.4, 24.5, 33.0)))
    amp = ["LRC", "BCLK", "DIN", "GAIN", "SD", "GND", "VIN"]
    pl.append(dict(ref="U2", value="MAX98357A amp", custom=[(n, 2.048 + 2.54 * i, -27.982) for i, n in enumerate(amp)],
                   nets={"LRC": "I2S_LRC", "BCLK": "I2S_BCLK", "DIN": "I2S_DIN", "GND": "GND", "VIN": "+5V"},
                   labels={n: n for n in amp}, outline_box=(0.72, -46.03, 18.52, -26.73)))
    scr = [("VCC", "+5V"), ("GND", "GND"), ("CS", "TFT_CS"), ("RST", "TFT_RST"), ("DC", "TFT_DC"),
           ("SDI", "SPI_MOSI"), ("SCK", "SPI_SCK"), ("LED", "TFT_LED"), ("SDO", "SPI_MISO")]
    pl.append(dict(ref="J7", value="Screen", custom=[(n, -1.0 + 2.54 * i, -24.172) for i, (n, _) in enumerate(scr)],
                   nets=dict(scr), labels={n: n for n, _ in scr}, label_side=-1))
    i2c = [("3V3", "+3V3"), ("GND", "GND"), ("SDA", "I2C_SDA"), ("SCL", "I2C_SCL")]
    pl.append(dict(ref="J8", value="I2C / touch", custom=[(n, 26.94, -22.902 + 2.54 * i) for i, (n, _) in enumerate(i2c)],
                   nets=dict(i2c), labels={n: n for n, _ in i2c}))
    jp = cable_pads(34.56, -22.902, (0, 2.54), (2.54, 0))
    pl.append(dict(ref="J1", value="To keypad (2x6)", custom=jp, nets={p[0]: CABLE[int(p[0]) - 1] for p in jp},
                   labels={p[0]: CABLE_SHORT[int(p[0]) - 1] for p in jp}))
    rtc = [("VCC", "+3V3"), ("SDA", "I2C_SDA"), ("SCL", "I2C_SCL"), ("NC", None), ("GND", "GND")]
    pl.append(dict(ref="U5", value="DS3231 clock (Pi mini type)", custom=[(n, 26.94 + 2.54 * i, -37.126) for i, (n, _) in enumerate(rtc)],
                   nets=dict(rtc), labels={n: n for n, _ in rtc}, outline_box=(25.0, -48.0, 39.2, -37.0)))
    pl.append(dict(ref="J2", value="Power in", fp=P.screw_terminal(3), at=(36, 13.0), rot=90,
                   nets={"1": "+5V", "2": "GND", "3": "BAT_P"}, labels={"1": "5V", "2": "GND", "3": "BAT+"}))
    pl.append(dict(ref="C1", value="1000uF 10V (max 12.5 mm tall)", fp=P.radial_cap(5.0), at=(17.5, -52), nets={"1": "+5V", "2": "GND"},
                   circle_at=(20, -52, 5)))
    for ref, val, x, y, n1, n2 in [("R9", "4k7", 2.5, 2.0, "I2C_SDA", "+3V3"), ("R10", "4k7", 2.5, 14.5, "I2C_SCL", "+3V3"),
                                   ("R4", "100", 7.5, 4.0, "TFT_PWM", "TFT_LED"), ("R1", "100k", 19.0, -14.0, "BAT_P", "BATT_SENSE"),
                                   ("R2", "100k", 19.0, 4.0, "BATT_SENSE", "GND")]:
        pl.append(dict(ref=ref, value=val, fp=P.axial(), at=(x, y), rot=90, nets={"1": n1, "2": n2}))
    for i, (x, y) in enumerate([(10.5, 31.5), (28.5, 22.0), (-1.0, -54.0), (36.0, -53.0)]):
        pl.append(dict(ref=f"H{i + 1}", value="M2", fp=P.mounting_hole(2.4), at=(x, y), keepout=2.2))
    b["legends"] = [("J1 keypad cable", (33.0, -0.3), 0.8, "F", False)] + \
        [(t, (33.0, -1.5 - 1.0 * i), 0.6, "F", False) for i, t in enumerate(
            ["1 GND   2 3V3", "3 5V    4 VOL-", "5 PLAY  6 VOL+", "7 BACK  8 CLK", "9 DT   10 SW", "11 LED 12 LIGHT"])]
    b["parts"] = pl
    return b


# ------------------------------------------------------------------ geometry helpers
def outline_points(outline, arc_steps=8):
    """Polygon (case coords) with rounded corners turned into short segments."""
    pts = []
    n = len(outline)
    for i, (x, y, r) in enumerate(outline):
        if r <= 0:
            pts.append((x, y))
            continue
        px, py, _ = outline[i - 1]
        nx, ny, _ = outline[(i + 1) % n]
        a = math.atan2(py - y, px - x)
        c = math.atan2(ny - y, nx - x)
        p1 = (x + r * math.cos(a), y + r * math.sin(a))
        p2 = (x + r * math.cos(c), y + r * math.sin(c))
        # centre of the fillet circle
        bis = math.atan2(math.sin(a) + math.sin(c), math.cos(a) + math.cos(c))
        cx, cy = x + r * math.sqrt(2) * math.cos(bis), y + r * math.sqrt(2) * math.sin(bis)
        a1 = math.atan2(p1[1] - cy, p1[0] - cx)
        a2 = math.atan2(p2[1] - cy, p2[0] - cx)
        d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        for s in range(arc_steps + 1):
            t = a1 + d * s / arc_steps
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def point_in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def dist_to_poly(x, y, pts):
    best = 1e9
    for i in range(len(pts)):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = 0 if L2 == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L2))
        best = min(best, math.hypot(x - ax - t * vx, y - ay - t * vy))
    return best


# ------------------------------------------------------------------ build one board
def place_pads(part):
    """Absolute pad list in CASE coords: (number, x, y, kind, shape, w, h, drill)."""
    if "custom" in part:
        out = []
        for i, (num, x, y) in enumerate(part["custom"]):
            sq = (i == 0)
            out.append((num, x, y, "pth", "rect" if sq else "circle", 1.7, 1.7, 1.0))
        return out
    ox, oy = part["at"]
    rot = part.get("rot", 0)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for num, lx, ly, kind, shape, w, h, drill in part["fp"]:
        x, y = lx, -ly                         # KiCad local (y down) -> case local (y up)
        rx, ry = x * c - y * s, x * s + y * c
        if rot % 180 == 90:
            w, h = h, w
            if isinstance(drill, tuple):
                drill = (drill[1], drill[0])
        out.append((num, ox + rx, oy + ry, kind, shape, w, h, drill))
    return out


def build(spec):
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    nets = {}
    def net(name):
        if name not in nets:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            nets[name] = ni
        return nets[name]

    # board edge
    pts = outline_points(spec["outline"])
    kpts = [to_k(x, y) for x, y in pts]
    for i in range(len(kpts)):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(V(*kpts[i - 1]))
        seg.SetEnd(V(*kpts[i]))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    minx, maxx, miny, maxy = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    ax, ay = spec.get("grid_anchor", (minx, miny))          # line the grid up with the pin rows
    minx -= (minx - ax) % PITCH
    miny -= (miny - ay) % PITCH
    grid = Grid(maxx - minx, maxy - miny, PITCH)
    grid.classes([SIGNAL_W, spec.get("power_w", POWER_W), VIA_D], ROUTE_CLR)
    grid.via_class = VIA_D
    gx = lambda x: x - minx
    gy = lambda y: y - miny
    grid.block_outside(lambda X, Y, reach: point_in_poly(X + minx, Y + miny, pts) and
                       dist_to_poly(X + minx, Y + miny, pts) >= EDGE_CLR + reach - (ROUTE_CLR), 0)

    net_ids = {}
    def nid(name):
        if name not in net_ids:
            net_ids[name] = len(net_ids)
        return net_ids[name]
    dummy = [1000]
    pad_cells = {}      # net -> list of (pad cells set)
    pins = {}           # net -> list of pad access cell lists

    for part in spec["parts"]:
        fp = pcbnew.FOOTPRINT(board)
        fp.SetReference(part["ref"])
        fp.SetValue(part["value"])
        anchor = part.get("at") or part["custom"][0][1:]
        kx, ky = to_k(*anchor)
        fp.SetPosition(V(kx, ky))
        board.Add(fp)
        bottom = part.get("bottom", False)
        silk = pcbnew.B_SilkS if bottom else pcbnew.F_SilkS
        pads = place_pads(part)
        for num, x, y, kind, shape, w, h, drill in pads:
            pad = pcbnew.PAD(fp)
            fp.Add(pad)
            pad.SetNumber(num)
            pad.SetShape({"circle": pcbnew.PAD_SHAPE_CIRCLE, "rect": pcbnew.PAD_SHAPE_RECT,
                          "oval": pcbnew.PAD_SHAPE_OVAL, "roundrect": pcbnew.PAD_SHAPE_ROUNDRECT}[shape])
            if shape == "roundrect":
                pad.SetRoundRectRadiusRatio(0.25)
            pad.SetSize(V(w, h))
            if kind == "pth":
                pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
                pad.SetLayerSet(pad.PTHMask())
            elif kind == "smd":
                pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                pad.SetLayerSet(pad.SMDMask())
            else:
                pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
                pad.SetLayerSet(pad.UnplatedHoleMask())
            if drill:
                if isinstance(drill, tuple):
                    pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
                    pad.SetDrillSize(V(*drill))
                else:
                    pad.SetDrillSize(V(drill, drill))
            px, py = to_k(x, y)
            pad.SetPosition(V(px, py))
            pad.SetPos0(V(px - kx, py - ky))
            netname = part.get("nets", {}).get(num) if kind != "npth" else None
            if netname:
                pad.SetNet(net(netname))
            # router: who owns the copper around this pad
            layers = [0] if kind == "smd" else [0, 1]
            if kind == "npth":
                o = dummy[0]; dummy[0] += 1
                grid.add_circle([0, 1], o, gx(x), gy(y), w / 2 + 0.25 - ROUTE_CLR)
                continue
            o = nid(netname) if netname else dummy[0]
            if not netname:
                dummy[0] += 1
            if shape in ("circle",) or (shape == "oval" and False):
                grid.add_circle(layers, o, gx(x), gy(y), w / 2)
            else:
                grid.add_rect(layers, o, gx(x), gy(y), w / 2, h / 2)
            if netname:
                cells = []
                for L in layers:
                    for j in range(int((gy(y) - h) / PITCH), int((gy(y) + h) / PITCH) + 2):
                        for i in range(int((gx(x) - w) / PITCH), int((gx(x) + w) / PITCH) + 2):
                            cx, cy = i * PITCH, j * PITCH
                            if abs(cx - gx(x)) <= w / 2 - 0.1 and abs(cy - gy(y)) <= h / 2 - 0.1 and \
                               (shape != "circle" or math.hypot(cx - gx(x), cy - gy(y)) <= w / 2 - 0.1):
                                cells.append((L, i, j))
                if not cells:
                    i, j = grid.cell(gx(x), gy(y))
                    cells = [(L, i, j) for L in layers]
                pins.setdefault(netname, []).append(cells)
        if part.get("keepout"):
            x, y = part["at"]
            o = dummy[0]; dummy[0] += 1
            grid.add_circle([0, 1], o, gx(x), gy(y), part["keepout"] - ROUTE_CLR)
        draw_silk(board, fp, part, pads, silk, kx, ky, bottom)

    # ---- route
    tracks, vias, failed = route_all(spec, grid, pins, nid, gx, gy, minx, miny)
    for netname, L, (x1, y1), (x2, y2), w in tracks:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*to_k(x1, y1)))
        t.SetEnd(V(*to_k(x2, y2)))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu if L == 0 else pcbnew.B_Cu)
        t.SetNet(net(netname))
        board.Add(t)
    for netname, (x, y) in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(*to_k(x, y)))
        v.SetWidth(mm(VIA_D))
        v.SetDrill(mm(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(net(netname))
        board.Add(v)

    # ---- legends that would not fit next to the pins
    for text, (x, y), size, layer, mirror in spec.get("legends", []):
        k = to_k(x, y)
        add_text(board, text, k[0], k[1], size, pcbnew.B_SilkS if layer == "B" else pcbnew.F_SilkS, mirror)

    # ---- title text
    tx, ty = to_k((minx + maxx) / 2, miny + 3.5) if spec["name"] == "keypad" else to_k(13, 2)
    add_text(board, spec["title"], tx, ty, 1.0, pcbnew.B_SilkS, mirror=True)
    return board, failed, len(tracks), len(vias)


def add_text(board, s, x, y, size, layer, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetTextSize(V(size, size))
    t.SetTextThickness(mm(size * 0.15))
    t.SetLayer(layer)
    t.SetMirrored(mirror)
    board.Add(t)


def fp_line(fp, layer, x1, y1, x2, y2, kx, ky, w=0.15):
    s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    s.SetStart0(V(x1 - kx, y1 - ky))
    s.SetEnd0(V(x2 - kx, y2 - ky))
    s.SetDrawCoord()
    fp.Add(s)


def fp_circle(fp, layer, cx, cy, r, kx, ky, w=0.15):
    s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    s.SetStart0(V(cx - kx, cy - ky))
    s.SetEnd0(V(cx - kx + r, cy - ky))
    s.SetDrawCoord()
    fp.Add(s)


def fp_text(fp, layer, text, x, y, kx, ky, size=0.8, mirror=False):
    t = pcbnew.FP_TEXT(fp)
    t.SetText(text)
    t.SetLayer(layer)
    t.SetTextSize(V(size, size))
    t.SetTextThickness(mm(size * 0.15))
    t.SetPos0(V(x - kx, y - ky))
    t.SetDrawCoord()
    t.SetMirrored(mirror)
    fp.Add(t)


def draw_silk(board, fp, part, pads, silk, kx, ky, bottom):
    """Outline, reference and pin names. Silk is kept off the pads (KiCad clips it anyway)."""
    fab = pcbnew.F_Fab
    ref = fp.Reference()
    val = fp.Value()
    val.SetLayer(fab)
    val.SetTextSize(V(0.8, 0.8))
    xs = [p[1] for p in pads]; ys = [p[2] for p in pads]
    if "box" in part:
        x, y = part["at"]; w, h = part["box"]
        k1, k2 = to_k(x - w / 2, y + h / 2), to_k(x + w / 2, y - h / 2)
        for a, bb in [((k1[0], k1[1]), (k2[0], k1[1])), ((k2[0], k1[1]), (k2[0], k2[1])),
                      ((k2[0], k2[1]), (k1[0], k2[1])), ((k1[0], k2[1]), (k1[0], k1[1]))]:
            fp_line(fp, fab, a[0], a[1], bb[0], bb[1], kx, ky, 0.1)
    if "outline_box" in part:
        x0, y0, x1, y1 = part["outline_box"]
        k1, k2 = to_k(x0, y1), to_k(x1, y0)
        for a, bb in [((k1[0], k1[1]), (k2[0], k1[1])), ((k2[0], k1[1]), (k2[0], k2[1])),
                      ((k2[0], k2[1]), (k1[0], k2[1])), ((k1[0], k2[1]), (k1[0], k1[1]))]:
            fp_line(fp, pcbnew.F_SilkS, a[0], a[1], bb[0], bb[1], kx, ky, 0.12)
    if "circle_at" in part:
        cx, cy, r = part["circle_at"]
        k = to_k(cx, cy)
        fp_circle(fp, pcbnew.F_SilkS, k[0], k[1], r, kx, ky)
        p = to_k(cx - 2.5, cy + 2.8)
        fp_text(fp, pcbnew.F_SilkS, "+", p[0], p[1], kx, ky, 1.2)
    # reference text: just outside the pads, above (towards the back)
    rx = (min(xs) + max(xs)) / 2
    ry = max(ys) + 1.6
    if part["ref"].startswith("H"):
        ref.SetVisible(False)
    if part["ref"] in ("SW1", "SW2", "SW3"):
        ry = part["at"][1] - 4.0
    if part["ref"] == "U1":
        rx, ry = 12.5, -6.0
        ref.SetText("U1")
        p = to_k(12.5, -8.0)
        fp_text(fp, pcbnew.F_SilkS, "ESP32 DevKitC", p[0], p[1], kx, ky, 1.0)
        p = to_k(10.5, 30.0 - 0.5)
        fp_text(fp, pcbnew.F_SilkS, "USB this way", p[0], p[1] + 0.0, kx, ky, 0.8)
    if part["ref"].startswith(("R", "C", "D")) and len(part["ref"]) <= 3 and part.get("fp") in (None,) :
        pass
    k = to_k(rx, ry)
    ref.SetLayer(silk)
    ref.SetTextSize(V(0.9, 0.9))
    ref.SetTextThickness(mm(0.14))
    ref.SetPos0(V(k[0] - kx, k[1] - ky))
    ref.SetDrawCoord()
    ref.SetMirrored(bottom)
    if part["ref"].startswith(("R", "C1", "C2")) and "fp" in part and part["ref"] not in ("R6",):
        # small parts: show the value next to the reference so nobody needs the parts list at the bench
        ref.SetText(part["ref"] + " " + part["value"].split(" ")[0])
    if part.get("rot") == 90 and part["ref"].startswith("R") and part["ref"] != "R6":
        x, y = part["at"]
        k = to_k(x + 1.5, y + 5.08)
        ref.SetPos0(V(k[0] - kx, k[1] - ky))
        ref.SetDrawCoord()
        ref.SetTextAngle(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        ref.SetTextSize(V(0.8, 0.8))
    # pin names
    labels = part.get("labels", {})
    for num, x, y, *_ in pads:
        if num in labels:
            if part["ref"] in ("J7",):
                lx, ly = x, y + 1.9
            elif part["ref"] == "U2":
                lx, ly = x, y - 2.0
            elif part["ref"] == "U5":
                lx, ly = x, y + 2.0
            elif part["ref"] == "J8":
                lx, ly = x + 2.2, y
            elif part["ref"] == "J2":
                lx, ly = x - 4.2, y
            elif part["ref"] == "J1" and bottom:
                lx, ly = x, y + (2.0 if int(num) % 2 == 1 else -2.0)
            elif part["ref"] == "J1":
                if int(num) % 2 == 0:
                    continue          # even pins: listed in the legend next to the plug (no room at the board edge)
                lx, ly = x - 3.0, y
            else:
                lx, ly = x, y + 2
            k = to_k(lx, ly)
            fp_text(fp, silk, labels[num], k[0], k[1], kx, ky, 0.6 if part['ref'] in ('J7', 'J8', 'J1') else 0.7, mirror=bottom)
    if part.get("pin1_mark"):
        x, y = part["at"]
        k = to_k(x - 3.9, y + 2.4)
        fp_circle(fp, silk, k[0], k[1], 0.3, kx, ky, 0.3)
    if part.get("cathode_mark"):
        x, y = part["at"]
        a, bb = to_k(x - 0.6, y + 1.2), to_k(x - 0.6, y - 1.2)
        fp_line(fp, silk, a[0], a[1], bb[0], bb[1], kx, ky, 0.3)
    if part.get("circle"):
        x, y = part["at"]
        k = to_k(x, y)
        fp_circle(fp, silk, k[0], k[1], part["circle"], kx, ky)


# ------------------------------------------------------------------ routing
def route_all(spec, grid, pins, nid, gx, gy, minx, miny, outer=10):
    """Try a few starting orders; each one uses rip-up-and-retry. Keep the best result."""
    import copy, random
    base = copy.deepcopy(grid.owner)
    rnd = random.Random(7)
    best = None
    for k in range(outer):
        grid.owner = copy.deepcopy(base)
        res = route_once(spec, grid, pins, nid, minx, miny, rnd if k else None)
        if best is None or len(res[2]) < len(best[2]):
            best = res
        if not res[2]:
            break
    return best


def route_once(spec, grid, pins, nid, minx, miny, rnd, max_rounds=200):
    """Route every net: power first (wide), then short nets before long ones, ground last.
    When a net cannot get through, find the path it WOULD take if it could cross other nets' tracks,
    rip those nets up, route this one, and put the ripped ones back in the queue ("rip up and retry").
    Ground may stay partly unrouted: the ground pour on both sides joins the rest (the check confirms it)."""
    import copy
    names = [n for n in pins if len(pins[n]) >= 2]
    def span(n):
        cs = [c[0] for c in pins[n]]
        return max(c[1] for c in cs) - min(c[1] for c in cs) + max(c[2] for c in cs) - min(c[2] for c in cs)
    order = sorted(names, key=lambda n: (n == "GND", n not in spec["power"], span(n)))
    if rnd:
        sig = [n for n in order if n not in spec["power"] and n != "GND"]
        rnd.shuffle(sig)
        order = [n for n in order if n in spec["power"] and n != "GND"] + sig + (["GND"] if "GND" in order else [])
    base = copy.deepcopy(grid.owner)
    grid.base = base
    routes = {}

    def width(n):
        return spec.get("power_w", POWER_W) if n in spec["power"] else SIGNAL_W

    def mark(n, tr, vi):
        for _, L, a, b, w in tr:
            grid.add_segment(L, nid(n), a[0] - minx, a[1] - miny, b[0] - minx, b[1] - miny, w)
        for _, a in vi:
            grid.add_circle([0, 1], nid(n), a[0] - minx, a[1] - miny, VIA_D / 2)

    def rebuild():
        grid.owner = copy.deepcopy(base)
        for n, (tr, vi) in routes.items():
            mark(n, tr, vi)

    def attempt(n, soft=False):
        tr, vi = [], []
        ok, crossed = route_net(grid, n, nid(n), width(n), pins[n], tr, vi, minx, miny,
                                soft=base[width(n)] if soft else None)
        return ok, tr, vi, crossed

    def route_partial(n):
        tr, vi = [], []
        for cs in pins[n][1:]:
            t2, v2 = [], []
            ok, _ = route_net(grid, n, nid(n), width(n), [pins[n][0]] + [cs], t2, v2, minx, miny)
            tr += t2; vi += v2
        routes[n] = (tr, vi)

    def who_is_at(cells, w, me):
        hit = set()
        for (L, i, j) in cells:
            x, y = i * grid.pitch + minx, j * grid.pitch + miny
            for n, (tr, vi) in routes.items():
                if n == me or n in hit:
                    continue
                for _, TL, a, b, tw in tr:
                    if TL != L:
                        continue
                    vx, vy = b[0] - a[0], b[1] - a[1]
                    L2 = vx * vx + vy * vy
                    t = 0 if L2 == 0 else max(0, min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / L2))
                    if math.hypot(x - a[0] - t * vx, y - a[1] - t * vy) < tw / 2 + w / 2 + ROUTE_CLR + 0.01:
                        hit.add(n); break
                if n in hit:
                    continue
                for _, a in vi:
                    if math.hypot(x - a[0], y - a[1]) < VIA_D / 2 + w / 2 + ROUTE_CLR + 0.01:
                        hit.add(n); break
        return hit

    queue = list(order)
    failed_count = {}
    rounds = 0
    while queue and rounds < max_rounds:
        n = queue.pop(0)
        ok, tr, vi, _ = attempt(n)
        if ok:
            routes[n] = (tr, vi)
            continue
        rebuild()
        rounds += 1
        failed_count[n] = failed_count.get(n, 0) + 1
        if failed_count[n] > (4 if n == "GND" else 12):
            continue               # give up on this one (reported below)
        ok, tr, vi, cells = attempt(n, soft=True)
        rebuild()
        if not cells:
            continue
        victims = who_is_at(cells, width(n), n)
        for v in victims:
            routes.pop(v, None)
        rebuild()
        ok, tr, vi, _ = attempt(n)
        if ok:
            routes[n] = (tr, vi)
        else:
            rebuild()
            queue.append(n)
        for v in victims:
            if v not in queue:
                queue.insert(0 if v != "GND" else len(queue), v)
    if "GND" in names and "GND" not in routes:
        ok, tr, vi, _ = attempt("GND")          # keep whatever ground pieces fit; the pour does the rest
        routes["GND"] = (tr, vi)
        if not ok:
            routes.pop("GND")
            rebuild()
            grid_partial = route_partial("GND")
    failed = [n for n in names if n not in routes and n != "GND"]
    if "GND" in names and "GND" not in routes:
        print("  ground: left to the ground pour")
    print(f"  {spec['name']}: {rounds} rip-up rounds, not finished: {failed or 'none'}")
    tracks = [t for tr, vi in routes.values() for t in tr]
    vias = [v for tr, vi in routes.values() for v in vi]
    return tracks, vias, failed


def route_net(grid, name, net_id, width, pin_cells, tracks, vias, minx, miny, soft=None):
    """Join all pins of one net. Returns (finished, cells of the soft path that cross other nets)."""
    pitch = grid.pitch
    centers = [(sum(c[1] for c in cs) / len(cs), sum(c[2] for c in cs) / len(cs)) for cs in pin_cells]
    todo = list(range(len(pin_cells)))
    first = todo.pop(0)
    tree = set(pin_cells[first])
    tree_pts = [centers[first]]
    ok = True
    crossing = []
    while todo:
        k = min(todo, key=lambda t: min(math.hypot(centers[t][0] - a, centers[t][1] - b) for a, b in tree_pts))
        todo.remove(k)
        targets = pin_cells[k]
        g = grid.owner[width]
        check = soft if soft is not None else g
        src = [c for c in tree if check[c[0]][c[2]][c[1]] in (FREE, net_id)]
        tgt = [c for c in targets if check[c[0]][c[2]][c[1]] in (FREE, net_id)]
        path = grid.route(net_id, width, tgt, src, soft=soft) if src and tgt else None
        if not path:
            ok = False
            continue
        if soft is not None:
            crossing += [c for c in path if g[c[0]][c[2]][c[1]] not in (FREE, net_id)]
            tree.update(path); tree.update(targets); tree_pts.append(centers[k])
            continue
        pts = simplify(path)
        prev = pts[0]
        for p in pts[1:]:
            a = (prev[1] * pitch + minx, prev[2] * pitch + miny)
            bb = (p[1] * pitch + minx, p[2] * pitch + miny)
            if prev[0] != p[0]:
                vias.append((name, a))
                grid.add_circle([0, 1], net_id, a[0] - minx, a[1] - miny, VIA_D / 2)
            else:
                tracks.append((name, p[0], a, bb, width))
                grid.add_segment(p[0], net_id, a[0] - minx, a[1] - miny, bb[0] - minx, bb[1] - miny, width)
            prev = p
        tree.update(path)
        tree.update(targets)
        tree_pts.append(centers[k])
    return ok, crossing


# ------------------------------------------------------------------ project file, checks, fab files
PROJECT_RULES = {
    "board": {"design_settings": {
        "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "silk_line_width": 0.15,
                     "silk_text_size_h": 0.8, "silk_text_size_v": 0.8, "silk_text_thickness": 0.12},
        "rules": {"min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.6, "min_via_annular_width": 0.13,
                  "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25,
                  "min_copper_edge_clearance": 0.3, "min_resolved_spokes": 1, "min_silk_clearance": 0.0, "min_text_height": 0.6,
                  "min_text_thickness": 0.1, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1},
        "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                            "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore",
                            "footprint_type_mismatch": "ignore", "missing_courtyard": "ignore",
                            "text_height": "warning", "text_thickness": "warning"},
    }},
    "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.3, "via_diameter": 0.8,
                                  "via_drill": 0.4, "diff_pair_gap": 0.25, "diff_pair_width": 0.2,
                                  "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12,
                                  "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
                                  "schematic_color": "rgba(0, 0, 0, 0.000)"}],
                     "meta": {"version": 3}},
    "meta": {"filename": "", "version": 1},
}


def write_project(path):
    d = json.loads(json.dumps(PROJECT_RULES))
    d["meta"]["filename"] = os.path.basename(path)
    with open(path, "w") as f:
        json.dump(d, f, indent=2)


def add_ground_pour(board, spec):
    """Fill the empty copper on both sides with GND (less noise for the amp, stronger board)."""
    gnd = board.FindNet("GND")
    pts = outline_points(spec["outline"])
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.4))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            kx, ky = to_k(x, y)
            ol.Append(mm(kx), mm(ky))
        board.Add(z)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())


def plot_gerbers(board, outdir, name):
    os.makedirs(outdir, exist_ok=True)
    pc = pcbnew.PLOT_CONTROLLER(board)
    po = pc.GetPlotOptions()
    po.SetOutputDirectory(outdir)
    po.SetPlotFrameRef(False)
    po.SetUseGerberProtelExtensions(True)
    po.SetCreateGerberJobFile(False)
    po.SetSubtractMaskFromSilk(True)
    po.SetUseAuxOrigin(False)
    po.SetDrillMarksType(pcbnew.DRILL_MARKS_NO_DRILL_SHAPE)
    po.SetPlotValue(False)
    po.SetPlotReference(True)
    files = []
    for layer, suffix in [(pcbnew.F_Cu, "F_Cu"), (pcbnew.B_Cu, "B_Cu"), (pcbnew.F_SilkS, "F_Silkscreen"),
                          (pcbnew.B_SilkS, "B_Silkscreen"), (pcbnew.F_Mask, "F_Mask"), (pcbnew.B_Mask, "B_Mask"),
                          (pcbnew.Edge_Cuts, "Edge_Cuts")]:
        pc.SetLayer(layer)
        pc.OpenPlotfile(suffix, pcbnew.PLOT_FORMAT_GERBER, suffix)
        pc.PlotLayer()
        files.append(pc.GetPlotFileName())
    pc.ClosePlot()
    dw = pcbnew.EXCELLON_WRITER(board)
    dw.SetOptions(False, False, board.GetDesignSettings().GetAuxOrigin(), False)
    dw.SetFormat(True)
    dw.CreateDrillandMapFilesSet(outdir, True, False)
    return files


IGNORE = ("lib_footprint", "silk_", "text_height", "text_thickness", "footprint_type", "missing_courtyard")

def drc_errors(path):
    """Error lines from KiCad's report, leaving out the silkscreen and library notes that do not matter for making the board."""
    out = []
    lines = open(path).read().splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("[") and "Severity: error" in (lines[i + 1] if i + 1 < len(lines) else ""):
            if not any(k in ln for k in IGNORE):
                detail = " | ".join(l.strip() for l in lines[i + 2:i + 4])
                out.append(ln + " :: " + detail)
    return out


def main():
    import zipfile
    out = os.path.join(HERE)
    summary = {}
    for spec in (keypad(), main_board()):
        name = spec["name"]
        print(f"Building {name} ...")
        board, failed, nt, nv = build(spec)
        pcb_path = os.path.join(out, f"{name}.kicad_pcb")
        write_project(os.path.join(out, f"{name}.kicad_pro"))
        board.Save(pcb_path)
        # KiCad's zone filler needs a board that was loaded with its project, so reload it first
        board = pcbnew.LoadBoard(pcb_path)
        ds = board.GetDesignSettings()
        ds.m_CopperEdgeClearance = mm(0.3)
        ds.m_HoleClearance = mm(0.25)
        ds.m_MinClearance = mm(0.2)
        ds.m_HoleToHoleMin = mm(0.25)
        ds.m_MinResolvedSpokes = 1
        if not failed:
            add_ground_pour(board, spec)
        board.Save(pcb_path)
        rpt = os.path.join(out, f"{name}_drc.txt")
        pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
        errors = drc_errors(rpt)
        print(f"  {name}: design check errors: {len(errors)}")
        for e in errors[:15]:
            print("    " + e)
        gdir = os.path.join(out, "gerbers", name)
        for f in os.listdir(gdir) if os.path.isdir(gdir) else []:
            os.remove(os.path.join(gdir, f))
        plot_gerbers(board, gdir, name)
        zpath = os.path.join(out, f"{name}_gerbers.zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(os.listdir(gdir)):
                z.write(os.path.join(gdir, f), f)
        bb = board.GetBoardEdgesBoundingBox()
        size = (round(pcbnew.ToMM(bb.GetWidth()), 1), round(pcbnew.ToMM(bb.GetHeight()), 1))
        summary[name] = dict(size_mm=size, tracks=nt, vias=nv, unrouted=failed, drc_errors=len(errors))
        print(f"  {name}: {size[0]} x {size[1]} mm, {nt} track pieces, {nv} vias, unrouted: {failed or 'none'}")
    shapes = {s["name"]: [list(p) for p in outline_points(s["outline"])] for s in (keypad(), main_board())}
    with open(os.path.join(out, "board_shapes.json"), "w") as f:
        json.dump(shapes, f)
    with open(os.path.join(out, "boards.json"), "w") as f:
        json.dump(summary, f, indent=2)
    if any(v["unrouted"] or v["drc_errors"] for v in summary.values()):
        sys.exit("Some nets are not routed")


if __name__ == "__main__":
    main()
