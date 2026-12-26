"""
Fit check for the case: python3 case/check_fit.py
Fails (exit 1) if parts overlap when assembled or a part is not a closed solid.
Run it after you change any size in case.py.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import case as c

body = c.make_body().translate((0, 0, c.BASE_H + c.LID_T))
lid = c.make_lid().translate((0, 0, c.BASE_H))
base = c.make_base()

problems = []
for name, a, b in [("lid vs base", lid, base), ("body vs lid", body, lid), ("body vs base", body, base)]:
    v = (a ^ b).volume()
    print(f"{name:14s} overlap {v:8.3f} mm3")
    if v > 0.01:
        problems.append(name)
# ---- the circuit boards and the big modules on them must not hit the case either
import json
from manifold3d import CrossSection, Manifold
shapes_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "pcb", "board_shapes.json")
if os.path.exists(shapes_path):
    shapes = json.load(open(shapes_path))
    KB_TOP = c.BASE_H + c.LID_T - c.MX_BELOW            # keypad board top face
    MB = c.MAIN_BOARD_Z                                  # main board underside
    def slab(pts, z0, z1):
        return CrossSection([[tuple(p) for p in pts]]).extrude(z1 - z0).translate((0, 0, z0))
    parts = [
        ("keypad board", slab(shapes["keypad"], KB_TOP - 1.6, KB_TOP)),
        ("main board", slab(shapes["main"], MB, MB + 1.6)),
        ("ESP32 DevKitC", c.box(-3.4, 24.5, -21.4, 33.0, MB + 1.6 + 8.5, MB + 1.6 + 8.5 + 4.8)),
        ("ESP32 USB-C plug socket", c.box(c.ESP_USB_X - 4.5, c.ESP_USB_X + 4.5, 32.0, 34.4, c.ESP_USB_Z - 1.6, c.ESP_USB_Z + 1.6)),
        ("DevKit sockets", c.box(-3.4, -0.9, -18.4, 30.0, MB + 1.6, MB + 10.1) + c.box(22.0, 24.5, -18.4, 30.0, MB + 1.6, MB + 10.1)),
        ("amp module", c.box(0.72, 18.52, -46.03, -26.73, MB + 4.1, MB + 13.5)),
        ("1000uF cap", c.cyl(20, -52, MB + 1.6, 12.5, 10)),
        ("clock module", c.box(25.0, 39.2, -48.0, -37.0, MB + 9, MB + 14.5)),
        ("keypad cable plugs", c.box(23.0, 38.0, -63.0, -57.5, MB + 4.5, KB_TOP - 1.6)),
        ("knob body", c.box(26.0, 38.0, -54.0, -42.0, KB_TOP, KB_TOP + 6.5)),
        ("Back button", c.box(15.5, 21.5, -60.0, -54.0, KB_TOP, KB_TOP + 3.5)),
        ("key lights", Manifold.batch_boolean([c.box(x - 2.5, x + 2.5, y - 2.5, y + 2.5, KB_TOP, KB_TOP + 1.6) for x, y in c.LED_HOLES], c.OpType.Add)),
        ("light sensor", c.cyl(c.LDR_X, c.LDR_Y, KB_TOP, 2.1, 5.1)),
        ("18650 holder (battery version)", c.box(-25.0, -4.0, -58.0, 19.0, c.FLOOR_T, c.FLOOR_T + 19.0)),
    ]
    for pname, solid in parts:
        for cname, case_part in [("base", base), ("lid", lid), ("body", body)]:
            v = (solid ^ case_part).volume()
            if v > 0.01:
                print(f"{pname:30s} hits the {cname}: {v:.2f} mm3")
                problems.append(f"{pname} vs {cname}")
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            v = (parts[i][1] ^ parts[j][1]).volume()
            if v > 0.01 and {parts[i][0], parts[j][0]} not in ({"ESP32 DevKitC", "ESP32 USB-C plug socket"},):
                print(f"{parts[i][0]} hits {parts[j][0]}: {v:.2f} mm3")
                problems.append(f"{parts[i][0]} vs {parts[j][0]}")
    print(f"boards and modules checked: {len(parts)} pieces")

for name, m in [("body", body), ("lid", lid), ("base", base)]:
    if m.status().name != "NoError" or m.genus() < 0:
        problems.append(f"{name} is not a valid solid")

if problems:
    print("FAIL:", ", ".join(problems))
    sys.exit(1)
print("OK: parts fit together")
