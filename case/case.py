"""
Desk Speaker case, version 0.1 (first draft, NOT test-printed).

Run:  python3 case.py      -> writes the STL files into case/stl/
Needs: pip install manifold3d trimesh numpy

Every size is a variable at the top, in millimetres, so you can change it
after you measure your real parts. Axes: x = width (left/right),
y = depth (negative = front), z = height (up).

Parts:
  body.stl        upper shell: screen window, sealed speaker box, top grille, radiator window
  base.stl        bottom tray: battery, boards, USB-C and switch holes in the back
  lid.stl         plate between base and body: key holes, knob hole, screw holes
  keycap.stl      print 3 (Vol-, Play, Vol+)
  keycap_back.stl print 1 (Back)
"""
import os
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, JoinType, OpType

# ---------------- sizes you can change ----------------
WALL = 2.5            # side wall thickness
SEG = 64              # smoothness of circles

# Upper body
BODY_W, BODY_D, BODY_H, BODY_R = 72.0, 74.0, 104.0, 8.0
TOP_T = 3.0           # top plate thickness

# Screen board (2.8" ILI9341 red board: 86 x 50 mm per the shop page)
SCREEN_PCB_W, SCREEN_PCB_H = 50.0, 86.0
SCREEN_STACK = 5.0    # glass + PCB thickness, check with calipers
WINDOW_W, WINDOW_H = 47.0, 63.0   # visible window (active area listed as 46 x 65)
SCREEN_BOTTOM_Z = 0.5             # board rests just above the lid

# Sealed speaker box
DIVIDER_Y = -10.5     # front face of the wall that splits screen space from speaker box
DIVIDER_T = 2.5
CHAMBER_FLOOR_T = 3.0
DRIVER_D = 40.0       # speaker driver outside diameter
DRIVER_CENTER_Y = 13.0
GRILLE_HOLE_D, GRILLE_PITCH, GRILLE_AREA_R = 2.6, 4.5, 16.0
RADIATOR_W, RADIATOR_H, RADIATOR_CENTER_Z = 38.0, 58.0, 52.0   # set to your passive radiator

# Base tray
BASE_W, BASE_D, BASE_H, BASE_R = 86.0, 104.0, 30.0, 8.0
FLOOR_T = 2.5
USB_W, USB_H, USB_X, USB_Z = 10.0, 4.5, -15.0, 10.0
SWITCH_W, SWITCH_H, SWITCH_X, SWITCH_Z = 9.0, 4.5, 15.0, 10.0

# Lid / controls
LID_T = 3.0
KEY_CAP, KEY_GAP = 14.0, 0.6
KEY_X = [-30.0, -13.0, 4.0]       # Vol-, Play, Vol+
BACK_CAP, BACK_X = 9.0, 18.0
ENC_HOLE_D, ENC_X = 7.5, 30.0
CONTROLS_Y = -52.0
SCREW_HOLE_D, SCREW_PILOT_D, BOSS_D = 3.4, 2.6, 7.0
TACT_HEAD_D = 7.2     # round head of the 12 x 12 tact switch (check yours)
TACT_BODY_H = 3.5     # height of the switch body above its perfboard (check yours)
# Key perfboard: about 54 x 22 mm, from x -38 to +16 and y -63.5 to -41.5 (cut a 5x7 cm board to size)
BASE_FRONT_BOSS_Y = -41.0             # front screw posts sit just in front of the body, clear of the knob board

# ---------------- helpers ----------------
def rrect(w, d, r):
    """Rounded rectangle centred on (0, 0)."""
    return CrossSection.square((w - 2 * r, d - 2 * r), center=True).offset(r, JoinType.Round, quality=SEG)

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def cyl(x, y, z0, h, d):
    return Manifold.cylinder(h, d / 2, quality=SEG).translate((x, y, z0))

# Where the body sits on the base: body back edge = base back edge
BASE_CY = BODY_D / 2 - BASE_D / 2            # base centre y
BODY_BOSS = [(sx * (BODY_W / 2 - WALL - 4), sy * (BODY_D / 2 - WALL - 4)) for sx in (-1, 1) for sy in (-1, 1)]
BASE_BOSS = [(sx * (BASE_W / 2 - WALL - 4), y) for sx in (-1, 1)
             for y in (BASE_FRONT_BOSS_Y, BASE_CY + BASE_D / 2 - WALL - 4)]

# ---------------- body ----------------
def make_body():
    inner_w, inner_d = BODY_W - 2 * WALL, BODY_D - 2 * WALL
    outer = rrect(BODY_W, BODY_D, BODY_R).extrude(BODY_H)
    cavity = rrect(inner_w, inner_d, BODY_R - WALL).extrude(BODY_H - TOP_T)
    inside = cavity  # used to clip inner parts to the walls
    body = outer - cavity

    front_in = -BODY_D / 2 + WALL
    back_out = BODY_D / 2

    # screen window
    win_cz = SCREEN_BOTTOM_Z + SCREEN_PCB_H / 2
    body -= box(-WINDOW_W / 2, WINDOW_W / 2, -BODY_D / 2 - 1, front_in + 1, win_cz - WINDOW_H / 2, win_cz + WINDOW_H / 2)

    # screen rails (board slides in from below) + lips that hold the PCB back
    z0, z1 = SCREEN_BOTTOM_Z, SCREEN_BOTTOM_Z + SCREEN_PCB_H
    for s in (-1, 1):
        edge = s * (SCREEN_PCB_W / 2 + 0.3)
        rail = box(min(edge, edge + s * 2), max(edge, edge + s * 2), front_in, front_in + SCREEN_STACK + 2, z0, z1)
        lip = box(min(edge - s * 2.5, edge + s * 2), max(edge - s * 2.5, edge + s * 2),
                  front_in + SCREEN_STACK, front_in + SCREEN_STACK + 2, z0, z1)
        body += (rail + lip) ^ inside

    # divider wall + chamber floor = sealed speaker box
    body += box(-BODY_W, BODY_W, DIVIDER_Y, DIVIDER_Y + DIVIDER_T, 0, BODY_H) ^ inside
    floor = box(-BODY_W, BODY_W, DIVIDER_Y, BODY_D, 0, CHAMBER_FLOOR_T) ^ inside
    floor -= cyl(0, 10, -1, CHAMBER_FLOOR_T + 2, 6)          # one wire hole: seal it with hot glue
    body += floor

    # driver locating ring under the top + grille holes
    ring_z = BODY_H - TOP_T - 3
    body += (cyl(0, DRIVER_CENTER_Y, ring_z, 3, DRIVER_D + 3) - cyl(0, DRIVER_CENTER_Y, ring_z - 1, 5, DRIVER_D + 0.4)) ^ inside
    n = int(GRILLE_AREA_R // GRILLE_PITCH)
    holes = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * GRILLE_PITCH, j * GRILLE_PITCH
            if x * x + y * y <= GRILLE_AREA_R ** 2:
                holes.append(cyl(x, DRIVER_CENTER_Y + y, BODY_H - TOP_T - 1, TOP_T + 2, GRILLE_HOLE_D))
    body -= Manifold.batch_boolean(holes, OpType.Add)

    # passive radiator window in the back
    body -= box(-RADIATOR_W / 2, RADIATOR_W / 2, back_out - WALL - 1, back_out + 1,
                RADIATOR_CENTER_Z - RADIATOR_H / 2, RADIATOR_CENTER_Z + RADIATOR_H / 2)

    # screw bosses in the four corners (M3 screws come up through the lid)
    for x, y in BODY_BOSS:
        body += (cyl(x, y, 0, 10, BOSS_D) ^ inside) - cyl(x, y, -1, 12, SCREW_PILOT_D)
    return body

# ---------------- base ----------------
def make_base():
    outer = rrect(BASE_W, BASE_D, BASE_R).extrude(BASE_H)
    cavity = rrect(BASE_W - 2 * WALL, BASE_D - 2 * WALL, BASE_R - WALL).extrude(BASE_H).translate((0, 0, FLOOR_T))
    base = (outer - cavity).translate((0, BASE_CY, 0))
    inside = cavity.translate((0, BASE_CY, 0))
    back = BASE_CY + BASE_D / 2
    base -= box(USB_X - USB_W / 2, USB_X + USB_W / 2, back - WALL - 1, back + 1, USB_Z - USB_H / 2, USB_Z + USB_H / 2)
    base -= box(SWITCH_X - SWITCH_W / 2, SWITCH_X + SWITCH_W / 2, back - WALL - 1, back + 1,
                SWITCH_Z - SWITCH_H / 2, SWITCH_Z + SWITCH_H / 2)
    for x, y in BASE_BOSS:
        base += (cyl(x, y, 0, BASE_H, BOSS_D) ^ inside) - cyl(x, y, FLOOR_T, BASE_H, SCREW_PILOT_D)
    return base

# ---------------- lid ----------------
def make_lid():
    lid = rrect(BASE_W, BASE_D, BASE_R).extrude(LID_T).translate((0, BASE_CY, 0))
    hole = KEY_CAP + KEY_GAP
    for x in KEY_X:
        lid -= box(x - hole / 2, x + hole / 2, CONTROLS_Y - hole / 2, CONTROLS_Y + hole / 2, -1, LID_T + 1)
    bh = BACK_CAP + KEY_GAP
    lid -= box(BACK_X - bh / 2, BACK_X + bh / 2, CONTROLS_Y - bh / 2, CONTROLS_Y + bh / 2, -1, LID_T + 1)
    lid -= cyl(ENC_X, CONTROLS_Y, -1, LID_T + 2, ENC_HOLE_D)
    for x, y in BODY_BOSS + BASE_BOSS:
        lid -= cyl(x, y, -1, LID_T + 2, SCREW_HOLE_D)
    # wire openings: under the screen space, and under the speaker box wire hole
    lid -= box(-20, 20, -BODY_D / 2 + WALL + 2, DIVIDER_Y - 1, -1, LID_T + 1)
    lid -= cyl(0, 10, -1, LID_T + 2, 8)
    # Supports under the lid that hold the key perfboard at the right height:
    # keycap flange (1.2) + switch body (TACT_BODY_H) between the lid and the board.
    # Two screw posts behind the keys + one rib in front (no room for front posts).
    drop = 1.2 + TACT_BODY_H
    for x in (-27.0, 10.0):
        y = -41.5
        lid += cyl(x, y, -drop, drop, 5) - cyl(x, y, -drop - 1, drop + 0.5, 1.8)   # M2 screw pilot
    lid += box(-34.0, 16.0, -64.0, -62.5, -drop, 0)
    return lid

# ---------------- keycaps (put in from below, the flange stops them) ----------------
def make_keycap(size):
    h = 9.0
    cap = rrect(size, size, 2.0).extrude(h)
    flange = rrect(size + 3, size + 3, 2.0).extrude(1.2)
    socket = cyl(0, 0, -1, 5, TACT_HEAD_D + 0.3)
    return cap + flange - socket

# ---------------- export ----------------
def save(m, path):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts))
    tm.export(path)
    grams = abs(tm.volume) / 1000 * 1.24   # PLA ~1.24 g/cm3, walls are thin so near solid
    print(f"{os.path.basename(path):18s} watertight={tm.is_watertight}  size={np.round(tm.extents, 1)} mm  ~{grams:.0f} g")
    return grams

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
    os.makedirs(out, exist_ok=True)
    total = 0
    total += save(make_body(), os.path.join(out, "body.stl"))
    total += save(make_base(), os.path.join(out, "base.stl"))
    total += save(make_lid(), os.path.join(out, "lid.stl"))
    total += 3 * save(make_keycap(KEY_CAP), os.path.join(out, "keycap.stl"))
    total += save(make_keycap(BACK_CAP), os.path.join(out, "keycap_back.stl"))
    print(f"Total plastic, roughly: {total:.0f} g")
