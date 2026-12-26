"""
Desk Speaker case, version 0.4 (NOT test-printed yet). Made to fit the two circuit boards in hardware/pcb/.

Run:  python3 case.py      -> writes the STL files into case/stl/
Needs: pip install manifold3d trimesh numpy

Every size is a variable at the top, in millimetres, so you can change it
after you measure your real parts. Axes: x = width (left/right),
y = depth (negative = front), z = height (up).

Parts:
  body.stl        upper shell: screen window, sealed speaker box, top grille, 2 side radiator holes
  base.stl        bottom tray: battery, boards, USB-C and switch holes in the back
  base_dc.stl     same tray for the plug-in version: round DC jack hole instead of USB-C
  lid.stl         key deck between base and body: 3 mechanical-key holes, Back key, knob, screw holes
  grille.stl      thin grey cover glued into the recess on top (holes line up with the body's holes)
  keycap.stl      print 3 (Vol-, Play, Vol+): fits MX-style mechanical switches
  keycap_back.stl print 1 (Back): sits on a 6 x 6 mm tact switch
  knob.stl        print 1: push-on knob for the encoder's 6 mm D-shaft (replaces a bought metal cap)

House colours (see docs/STYLE.md): white body/base/keycaps, light grey lid and grille, orange Back key.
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
DIVIDER_Y = -21.0     # front face of the wall that splits screen space from speaker box
DIVIDER_T = 2.5
CHAMBER_FLOOR_T = 3.0
DRIVER_D = 52.5       # 2" (52 mm) full-range driver, outside of the frame. 40.0 for the small one
DRIVER_CENTER_Y = 8.0
GRILLE_HOLE_D, GRILLE_PITCH, GRILLE_AREA_R = 2.6, 4.5, 22.0
GRILLE_INSET, GRILLE_T, GRILLE_GAP = 4.0, 1.2, 0.2    # grey cover: 4 mm white rim around it
# Passive bass radiators: one on EACH side wall, facing left and right (the way JBL-style portable speakers do it).
# Two facing opposite ways push against each other, so the case doesn't walk across the desk on loud bass.
# Sized for a common 40 mm round radiator (frame outside). Measure yours and change RAD_D / RAD_OPEN_D.
RAD_D = 40.0          # radiator frame, outside diameter
RAD_OPEN_D = 34.0     # hole through the wall (the moving cone shows through it)
RAD_Y, RAD_Z = 5.25, 50.0   # centre: middle of the flat side wall behind the screen divider, halfway up the box

# Base tray
BASE_W, BASE_D, BASE_H, BASE_R = 86.0, 104.0, 30.0, 8.0
FLOOR_T = 2.5
# Charger board's USB-C (battery version). Big enough for the cable's plastic plug end to go in, so the plug reaches the port.
USB_W, USB_H, USB_X, USB_Z = 13.0, 7.5, -15.0, 6.5
DC_JACK_Z = 12.0
# ESP32's own USB-C (for uploading new firmware), lined up with the DevKitC on the main board's sockets
ESP_USB_W, ESP_USB_H, ESP_USB_X, ESP_USB_Z = 13.5, 8.0, 10.55, 18.8
# Power switch now in the RIGHT side wall (the main board fills the back)
SWITCH_W, SWITCH_H, SWITCH_Y, SWITCH_Z = 9.0, 4.5, 6.0, 12.0
# Main board: sits on 5 short posts on the floor (M2 x 6 self-tapping screws). Same points as hardware/pcb/make_boards.py
MAIN_POSTS = [(10.5, 31.5), (28.5, 22.0), (-1.0, -54.0), (36.0, -53.0)]
MAIN_POST_H, MAIN_POST_D, MAIN_POST_PILOT = 3.0, 5.0, 1.8
MAIN_BOARD_Z = FLOOR_T + MAIN_POST_H          # underside of the main board
DC_JACK_HOLE_D = 8.2   # plug-in version: round hole for a panel DC-022B jack (thread ~8 mm, check yours), where USB-C was

# Lid / controls
LID_T = 3.0
# Mechanical keys (MX-style switches, e.g. Gateron/Outemu): they clip into a 14 x 14 mm hole
# in a 1.5 mm plate. The lid is 3 mm, so it is thinned to 1.5 mm from below around the keys.
MX_HOLE, MX_PLATE_T = 14.0, 1.5
MX_BELOW = 5.0                     # switch body below the plate's top face, down to the keypad board
KEY_CAP, KEY_PITCH = 17.0, 18.0
KEY_X = [-31.0, -13.0, 5.0]        # Vol-, Play, Vol+
CONTROLS_Y = -52.0
# Back key: small orange pill on a 6 x 6 mm tact switch with a tall plunger (9.5 mm total height)
BACK_W, BACK_L, BACK_X, BACK_Y = 9.0, 13.0, 18.5, -57.0
BACK_TACT_H = 9.5                  # board to top of plunger
BACK_GAP = 0.6
# Knob: a bare EC11 encoder soldered on the keypad board. Its 12 x 12 mm body pokes 1.5 mm up through a square hole,
# the knob cap covers it.
ENC_HOLE, ENC_X, ENC_Y = 13.0, 32.0, -48.0
# Key lights shine up through small holes behind each key; the light sensor looks up through its own hole
LED_HOLES = [(-31.0, -42.5), (-13.0, -42.5), (5.0, -42.5), (18.5, -45.5)]
LED_HOLE_D = 3.0
LDR_X, LDR_Y, LDR_HOLE_D = -37.5, -41.2, 5.4
# Keypad board (hardware/pcb): 80 x 26 mm, x -40..40, y -64..-38, top face MX_BELOW under the lid's top
KEYPAD_POSTS = [(-22.0, -42.5), (12.5, -42.5)]
KEY_GAP = 0.6
# How the case holds together (docs/ASSEMBLY.md):
#   4 x M3 x 35 screws go up from under the base, through a post in the base, through the lid,
#   into brass heat-set inserts in the body's corner posts. One set of screws clamps all 3 parts.
SCREW_HOLE_D, SCREW_PILOT_D, BOSS_D = 3.4, 2.6, 8.0
INSERT_D, INSERT_DEPTH = 4.0, 6.0      # hole for an M3 x 5 heat-set insert (outside ~4.6 mm, melts in)
HEAD_D, HEAD_DEPTH = 6.5, 3.5          # recess under the base for the screw head
FOOT_D, FOOT_DEPTH = 10.5, 1.0         # shallow round seats for 10 mm stick-on rubber feet
LID_RIM_H, LID_RIM_T = 3.0, 1.2        # rim under the lid that drops inside the base walls (keeps it square)
TACT_BODY = 6.0       # 6 x 6 mm tact switch body
TACT_BODY_H = 3.5     # body height (the plunger sticks up above it)
TACT_PLUNGER_D = 3.5  # round plunger (check yours)

# ---------------- helpers ----------------
def rrect(w, d, r):
    """Rounded rectangle centred on (0, 0)."""
    return CrossSection.square((w - 2 * r, d - 2 * r), center=True).offset(r, JoinType.Round, quality=SEG)

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def cyl(x, y, z0, h, d):
    return Manifold.cylinder(h, d / 2, quality=SEG).translate((x, y, z0))

def slot_y(x, wall_y, z, w, h):
    """Rounded opening through the back wall (y = wall_y outside face), centred at x, z."""
    r = min(w, h) / 2 - 0.01
    s = rrect(w, h, r).extrude(WALL + 2)          # in x/y, extruded along z
    return s.rotate((90, 0, 0)).translate((x, wall_y + 1, z))

# Where the body sits on the base: body back edge = base back edge
BASE_CY = BODY_D / 2 - BASE_D / 2            # base centre y
BODY_BOSS = [(sx * (BODY_W / 2 - WALL - 4), sy * (BODY_D / 2 - WALL - 4)) for sx in (-1, 1) for sy in (-1, 1)]
BASE_BOSS = BODY_BOSS          # base posts sit right under the body posts: one long screw through both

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
    body -= grille_holes(BODY_H - TOP_T - 1, TOP_T + 2)
    # recess for the grey grille cover
    gw, gd = BODY_W - 2 * GRILLE_INSET, BODY_D - 2 * GRILLE_INSET
    body -= rrect(gw, gd, BODY_R - GRILLE_INSET / 2).extrude(GRILLE_T + 1).translate((0, 0, BODY_H - GRILLE_T))

    # passive radiators: a round hole in each side wall + a ring inside that centres the radiator's frame
    for s in (-1, 1):
        wall_in = s * (BODY_W / 2 - WALL)
        hole = Manifold.cylinder(WALL + 2, RAD_OPEN_D / 2, quality=SEG).rotate((0, 90, 0))
        body -= hole.translate((s * (BODY_W / 2 + 1) - (WALL + 2 if s > 0 else 0), RAD_Y, RAD_Z))
        ring = (Manifold.cylinder(2.0, RAD_D / 2 + 1.8, quality=SEG) - Manifold.cylinder(4.0, RAD_D / 2 + 0.3, quality=SEG).translate((0, 0, -1)))
        ring = ring.rotate((0, 90, 0))      # now along +x, from x=0 to x=2
        body += ring.translate((wall_in - (2.0 if s > 0 else 0), RAD_Y, RAD_Z)) ^ inside

    # screw bosses in the four corners (M3 screws come up through the lid)
    for x, y in BODY_BOSS:
        body += (cyl(x, y, 0, 12, BOSS_D) ^ inside) - cyl(x, y, -1, INSERT_DEPTH + 1, INSERT_D)
    return body

def grille_holes(z0, h):
    n = int(GRILLE_AREA_R // GRILLE_PITCH)
    holes = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * GRILLE_PITCH, j * GRILLE_PITCH
            if x * x + y * y <= GRILLE_AREA_R ** 2:
                holes.append(cyl(x, DRIVER_CENTER_Y + y, z0, h, GRILLE_HOLE_D))
    return Manifold.batch_boolean(holes, OpType.Add)

# ---------------- grille cover (grey) ----------------
def make_grille():
    gw, gd = BODY_W - 2 * GRILLE_INSET - 2 * GRILLE_GAP, BODY_D - 2 * GRILLE_INSET - 2 * GRILLE_GAP
    plate = rrect(gw, gd, BODY_R - GRILLE_INSET / 2 - GRILLE_GAP).extrude(GRILLE_T)
    return plate - grille_holes(-1, GRILLE_T + 2)

# ---------------- base ----------------
def make_base(power="battery"):
    outer = rrect(BASE_W, BASE_D, BASE_R).extrude(BASE_H)
    cavity = rrect(BASE_W - 2 * WALL, BASE_D - 2 * WALL, BASE_R - WALL).extrude(BASE_H).translate((0, 0, FLOOR_T))
    base = (outer - cavity).translate((0, BASE_CY, 0))
    inside = cavity.translate((0, BASE_CY, 0))
    back = BASE_CY + BASE_D / 2
    if power == "dc":     # round DC jack instead of the USB-C charge port
        base -= Manifold.cylinder(WALL + 2, DC_JACK_HOLE_D / 2, quality=SEG).rotate((-90, 0, 0)).translate((USB_X, back - WALL - 1, DC_JACK_Z))
    else:
        base -= slot_y(USB_X, back, USB_Z, USB_W, USB_H)
    base -= slot_y(ESP_USB_X, back, ESP_USB_Z, ESP_USB_W, ESP_USB_H)       # ESP32's USB-C, for firmware updates
    right = BASE_W / 2
    base -= box(right - WALL - 1, right + 1, SWITCH_Y - SWITCH_W / 2, SWITCH_Y + SWITCH_W / 2,
                SWITCH_Z - SWITCH_H / 2, SWITCH_Z + SWITCH_H / 2)
    for x, y in MAIN_POSTS:                                       # posts the main board screws onto
        base += cyl(x, y, FLOOR_T - 0.5, MAIN_POST_H + 0.5, MAIN_POST_D) - cyl(x, y, FLOOR_T - 0.6, MAIN_POST_H + 1, MAIN_POST_PILOT)
    for x, y in BASE_BOSS:
        base += cyl(x, y, 0, BASE_H, BOSS_D) ^ inside
        base -= cyl(x, y, -1, BASE_H + 2, SCREW_HOLE_D)          # screw passes straight through
        base -= cyl(x, y, -1, HEAD_DEPTH + 1, HEAD_D)            # head sits flush under the base
    for sx in (-1, 1):                                            # rubber feet seats
        for y in (BASE_CY - BASE_D / 2 + 9, 20.0):                 # back pair clear of the screw heads
            base -= cyl(sx * (BASE_W / 2 - 9), y, -1, FOOT_DEPTH + 1, FOOT_D)
    return base

# ---------------- lid ----------------
def make_lid():
    lid = rrect(BASE_W, BASE_D, BASE_R).extrude(LID_T).translate((0, BASE_CY, 0))
    # mechanical keys: 14 mm square holes, plate thinned to 1.5 mm from below (switch clips need that)
    pocket_x0, pocket_x1 = KEY_X[0] - KEY_PITCH / 2, KEY_X[-1] + KEY_PITCH / 2 - 0.5
    lid -= box(pocket_x0, pocket_x1, CONTROLS_Y - 8.5, CONTROLS_Y + 8.5, -1, LID_T - MX_PLATE_T)
    for x in KEY_X:
        lid -= box(x - MX_HOLE / 2, x + MX_HOLE / 2, CONTROLS_Y - MX_HOLE / 2, CONTROLS_Y + MX_HOLE / 2, -1, LID_T + 1)
    # Back key: pill-shaped hole
    lid -= rrect(BACK_W + BACK_GAP, BACK_L + BACK_GAP, (BACK_W + BACK_GAP) / 2 - 0.01).extrude(LID_T + 2).translate((BACK_X, BACK_Y, -1))
    lid -= box(ENC_X - ENC_HOLE / 2, ENC_X + ENC_HOLE / 2, ENC_Y - ENC_HOLE / 2, ENC_Y + ENC_HOLE / 2, -1, LID_T + 1)
    for x, y in LED_HOLES:
        lid -= cyl(x, y, -1, LID_T + 2, LED_HOLE_D)
    lid -= cyl(LDR_X, LDR_Y, -1, LID_T + 2, LDR_HOLE_D)
    for x, y in BODY_BOSS:
        lid -= cyl(x, y, -1, LID_T + 2, SCREW_HOLE_D)
    # rim that drops inside the base walls, so lid and base line up and can't slide
    iw, idp = BASE_W - 2 * WALL - 0.6, BASE_D - 2 * WALL - 0.6
    rr = BASE_R - WALL - 0.3
    rim = rrect(iw, idp, rr) - rrect(iw - 2 * LID_RIM_T, idp - 2 * LID_RIM_T, rr - LID_RIM_T)
    rim = rim.extrude(LID_RIM_H).translate((0, BASE_CY, -LID_RIM_H))
    for x, y in BASE_BOSS:                                      # make room for the base's screw posts
        rim -= cyl(x, y, -LID_RIM_H - 1, LID_RIM_H + 2, BOSS_D + 0.6)
    rim -= box(-BASE_W, BASE_W, -BASE_D, -37.5, -LID_RIM_H - 1, 1)  # no rim over the keypad board (it runs wall to wall)
    lid += rim
    # wire openings: under the screen space, and under the speaker box wire hole
    lid -= box(-20, 20, -BODY_D / 2 + WALL + 2, DIVIDER_Y - 1, -1, LID_T + 1)
    lid -= cyl(0, 10, -1, LID_T + 2, 8)
    # Two posts under the lid hold the keypad board (M2 x 6 screws from below). Its top face sits MX_BELOW under
    # the lid's top, which is what MX switches need. The switches clip into the lid too, so it is a firm sandwich.
    drop = MX_BELOW - LID_T
    for x, y in KEYPAD_POSTS:
        lid += cyl(x, y, -drop, drop, 4) - cyl(x, y, -drop - 1, drop + 0.5, 1.8)   # M2 screw pilot
    return lid

# ---------------- keycaps ----------------
def make_keycap(size=KEY_CAP):
    """Cap for an MX-style switch. Print it upside down (top on the bed)."""
    h, top = 8.5, 1.6
    cap = rrect(size, size, 2.5).extrude(h)
    cap -= rrect(size - 2.4, size - 2.4, 1.5).extrude(h - top).translate((0, 0, -0.01))  # hollow: clears the switch
    stem_len = 3.8
    socket = cyl(0, 0, h - top - stem_len, stem_len, 5.6)
    cross = box(-2.075, 2.075, -0.675, 0.675, h - top - stem_len - 1, h - top) + \
            box(-0.675, 0.675, -2.075, 2.075, h - top - stem_len - 1, h - top)       # + shaped hole, 4.15 x 1.35
    return cap + (socket - cross)

def make_keycap_back():
    """Orange pill for the Back key. A flange under the lid keeps it from falling out."""
    board_top = LID_T - MX_BELOW                     # keypad board top, in lid coordinates
    plunger_top = board_top + BACK_TACT_H
    z0 = -1.2                                        # flange sits just under the lid
    z1 = plunger_top + 1.5                           # cap top
    pill = rrect(BACK_W, BACK_L, BACK_W / 2 - 0.01).extrude(z1 - z0).translate((BACK_X, BACK_Y, z0))
    flange = rrect(BACK_W + 3, BACK_L + 3, BACK_W / 2 + 1.49).extrude(1.2).translate((BACK_X, BACK_Y, z0))
    body_room = box(BACK_X - TACT_BODY / 2 - 0.3, BACK_X + TACT_BODY / 2 + 0.3, BACK_Y - TACT_BODY / 2 - 0.3,
                    BACK_Y + TACT_BODY / 2 + 0.3, z0 - 1, board_top + TACT_BODY_H + 0.3)
    socket = cyl(BACK_X, BACK_Y, z0 - 1, plunger_top - z0 + 1, TACT_PLUNGER_D + 0.3)
    return (pill + flange - body_room - socket).translate((-BACK_X, -BACK_Y, 0))

# ---------------- knob (printed, so you don't have to buy a metal cap) ----------------
KNOB_D, KNOB_H = 15.0, 12.0
SHAFT_D, SHAFT_FLAT, SHAFT_DEPTH = 6.2, 4.7, 9.0   # EC11 D-shaft: 6 mm round with a flat at 4.5 mm (+0.2 to fit)

def make_knob():
    """Knob with grip ridges and a D-shaped hole underneath. Print it upside down (flat top on the bed), no supports."""
    knob = cyl(0, 0, 0, KNOB_H, KNOB_D)
    ridges = [cyl((KNOB_D / 2) * np.cos(a), (KNOB_D / 2) * np.sin(a), 1.5, KNOB_H, 1.6)
              for a in np.linspace(0, 2 * np.pi, 18, endpoint=False)]
    knob -= Manifold.batch_boolean(ridges, OpType.Add)
    d_hole = cyl(0, 0, -1, SHAFT_DEPTH + 1, SHAFT_D) - box(-5, 5, SHAFT_FLAT - SHAFT_D / 2, 5, -2, SHAFT_DEPTH + 2)
    knob -= d_hole
    knob -= cyl(0, 0, KNOB_H - 0.6, 1, 2.0)        # small dot on top shows where the knob points
    return knob

# ---------------- export ----------------
def save(m, path):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)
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
    save(make_base("dc"), os.path.join(out, "base_dc.stl"))          # plug-in version: print this one instead
    total += save(make_lid(), os.path.join(out, "lid.stl"))
    total += save(make_grille(), os.path.join(out, "grille.stl"))
    total += 3 * save(make_keycap(), os.path.join(out, "keycap.stl"))
    total += save(make_keycap_back(), os.path.join(out, "keycap_back.stl"))
    total += save(make_knob(), os.path.join(out, "knob.stl"))
    print(f"Total plastic, roughly: {total:.0f} g")
