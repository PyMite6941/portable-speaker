"""
Pictures of the fit test: python3 case/render.py  ->  docs/img/fit/*.png

Same tiny software renderer as preview.py (no 3D card needed): each triangle is projected onto the picture,
a depth buffer keeps the nearest one per pixel, light from one direction shades it, and an outline is drawn
wherever the depth jumps, so parts stand apart. Labels are drawn with leader lines to a point on each part.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A  # noqa: E402
import case as c  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "img", "fit")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


class Camera:
    def __init__(self, view_dir, centre, scale, size):
        v = np.array(view_dir, float)
        self.view = v / np.linalg.norm(v)
        up = np.array([0, 0, 1.0]) if abs(self.view[2]) < 0.95 else np.array([0, 1.0, 0])
        self.right = np.cross(self.view, up)
        self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.right, self.view)
        self.centre, self.scale, self.size = np.array(centre, float), scale, size

    def project(self, p):
        p = np.asarray(p, float) - self.centre
        w, h = self.size
        return p @ self.right * self.scale + w / 2, -(p @ self.up) * self.scale + h / 2, p @ self.view


def rasterise(items, cam, ss=2):
    """items: list of (Manifold, colour). Returns an RGB image (supersampled ss times, then shrunk)."""
    w, h = cam.size[0] * ss, cam.size[1] * ss
    big = Camera(cam.view, cam.centre, cam.scale * ss, (w, h))
    img = np.full((h, w, 3), 255, np.float32)
    zbuf = np.full((h, w), np.inf)
    ids = np.full((h, w), -1, np.int32)
    light = -cam.view + np.array([0, 0, 0.8]) + 0.45 * cam.right
    light /= np.linalg.norm(light)
    for pid, (m, col) in enumerate(items):
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        f = np.asarray(mesh.tri_verts)
        if len(f) == 0:
            continue
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        keep = ln > 1e-12
        tri, n = tri[keep], n[keep] / ln[keep, None]
        facing = n @ big.view < 0
        tri, n = tri[facing], n[facing]
        shade = 0.42 + 0.58 * np.clip(n @ light, 0, 1)
        sx, sy, depth = big.project(tri.reshape(-1, 3))
        sx, sy, depth = sx.reshape(-1, 3), sy.reshape(-1, 3), depth.reshape(-1, 3)
        colour = np.array(col, np.float32)
        for k in range(len(tri)):
            x, y, d = sx[k], sy[k], depth[k]
            x0, x1 = int(max(0, np.floor(x.min()))), int(min(w - 1, np.ceil(x.max())))
            y0, y1 = int(max(0, np.floor(y.min()))), int(min(h - 1, np.ceil(y.max())))
            if x0 > x1 or y0 > y1:
                continue
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-12:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / den
            b = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / den
            g = 1 - a - b
            inside = (a >= -1e-6) & (b >= -1e-6) & (g >= -1e-6)
            if not inside.any():
                continue
            dd = a * d[0] + b * d[1] + g * d[2]
            zb = zbuf[y0:y1 + 1, x0:x1 + 1]
            win = inside & (dd < zb)
            zb[win] = dd[win]
            img[y0:y1 + 1, x0:x1 + 1][win] = colour * shade[k]
            ids[y0:y1 + 1, x0:x1 + 1][win] = pid
    # outlines: where the part changes, or the depth jumps
    edge = np.zeros((h, w), bool)
    edge[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    edge[1:, :] |= ids[1:, :] != ids[:-1, :]
    zf = np.where(np.isinf(zbuf), 1e6, zbuf)
    edge[:, 1:] |= np.abs(zf[:, 1:] - zf[:, :-1]) > 2.5
    edge[1:, :] |= np.abs(zf[1:, :] - zf[:-1, :]) > 2.5
    img[edge] *= 0.35
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize(cam.size, Image.LANCZOS)


def draw_labels(img, cam, labels, title=None, subtitle=None):
    """labels: list of (text, 3D point, (dx, dy) offset of the text from the point in pixels)."""
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 15)
    for text, p, (dx, dy) in labels:
        x, y, _ = cam.project(p)
        tx, ty = x + dx, y + dy
        d.line([(x, y), (tx, ty)], fill=(200, 80, 20), width=2)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 80, 20))
        bb = d.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        bx = tx - tw - 6 if dx < 0 else tx + 4
        bx = min(max(bx, 8), img.width - tw - 10)          # keep the label inside the picture
        by = min(max(ty - th / 2 - 3, 70), img.height - th - 12)
        d.rectangle([bx - 3, by - 2, bx + tw + 3, by + th + 5], fill=(255, 255, 255), outline=(200, 80, 20))
        d.text((bx, by), text, fill=(30, 30, 30), font=f)
    if title:
        d.text((18, 14), title, fill=(20, 20, 20), font=ImageFont.truetype(FONT_B, 22))
    if subtitle:
        d.text((18, 44), subtitle, fill=(90, 90, 90), font=ImageFont.truetype(FONT, 15))
    return img


def clip(m, keep):
    """Keep the part of a solid inside the box keep = (x0, x1, y0, y1, z0, z1)."""
    return m ^ c.box(*keep)


def items_for(P, skip=(), only=None, keep=None, move=None):
    out = []
    for p in P:
        if any(p.name.startswith(s) for s in skip):
            continue
        if only and not any(p.name.startswith(s) for s in only):
            continue
        m = p.solid
        if keep is not None:
            m = clip(m, keep)
            if m.is_empty():
                continue
        if move:
            m = m.translate(move(p))
        out.append((m, p.colour))
    return out


BIG = 1e4


def view_inside(power):
    P = A.build(power)
    hide = ("body", "grille", "bezel", "lid", "keycap", "Back keycap", "printed knob", "screen", "speaker",
            "passive radiator", "M3 x 6", "M3 x 8", "keypad board", "MX switch", "Back tact", "EC11", "key light",
            "light sensor", "keypad cable J1 (keypad)")
    items = [(p.solid, p.colour) for p in P
             if not any(p.name.startswith(h) for h in hide)
             and p.kind != "insert" and not (p.kind == "self_tap" and p.note.startswith("keypad"))]
    cam = Camera((0.35, 0.55, -0.76), (0, -15, 12), 6.0, (1200, 900))
    img = rasterise(items, cam)
    if power == "battery":
        labels = [
            ("18650 cell in its holder", (-14.5, -40, 21), (-200, -40)),
            ("printed stops hold the holder (no screws)", (-26.6, -10, 9.5), (-80, 160)),
            ("charger + 5 V booster on 2 posts", (-14, 10, 28), (-200, -90)),
            ("charger's USB-C, in the back wall", (c.USB_X, 34, c.USB_Z), (-120, -130)),
            ("ESP32 DevKitC on its sockets", (10.5, 0, 22), (230, -200)),
            ("ESP32's USB-C (for firmware)", (c.ESP_USB_X, 33, c.ESP_USB_Z), (110, -150)),
            ("main board: 4 posts, M2 x 5 screws", (30, -12, A.MB_TOP), (180, 120)),
            ("amp + speaker plug", (9, -43, 22), (200, 60)),
            ("power switch", (39, 6, 12), (200, -20)),
            ("1000 uF capacitor", (20, -52, 19.6), (170, 110)),
            ("post for an M3 x 35 screw", (29.5, -30.5, 30), (170, -20)),
        ]
        title = "Battery version: inside the base"
    else:
        labels = [
            ("DC jack in the back wall", (c.DC_JACK_X, 26, c.DC_JACK_Z + 5), (-140, -140)),
            ("MP1584 step-down (foam tape)", (-15, -13, 7.5), (-160, 80)),
            ("fuse + diode + 100 uF", (-16, 9, 12.5), (-190, -40)),
            ("ESP32 DevKitC on its sockets", (10.5, 0, 22), (160, -150)),
            ("main board on 4 posts, M2 x 5 screws", (30, -12, A.MB_TOP), (180, 120)),
            ("power switch", (39, 6, 12), (110, -40)),
            ("free space for air", (-20, -45, 3), (-140, 90)),
        ]
        title = "Plug-in version: inside the base"
    return draw_labels(img, cam, labels, title, "Lid, keypad and upper body taken off. Everything drawn at its real size.")


def view_section(power="battery"):
    """Slice through the whole speaker at x = -14 (the middle of the battery), seen from the left."""
    P = A.build(power)
    keep = (-14.5, BIG, -BIG, BIG, -BIG, BIG)
    items = items_for(P, keep=keep)
    cam = Camera((1.0, 0.18, -0.12), (0, -15, 66), 4.6, (1150, 1050))
    img = rasterise(items, cam)
    z0 = A.BODY_Z
    labels = [
        ("grille: 4 x M3 x 6 into inserts", (-14.5, 30, z0 + 103), (-160, -50)),
        ("52 mm speaker, drops in from the top", (-14.5, 8, z0 + 88), (-190, -20)),
        ("sealed speaker box, about 330 ml", (-14.5, 22, z0 + 45), (-200, 0)),
        ("speaker-box wall", (-14.5, c.DIVIDER_Y + 1, z0 + 20), (190, 0)),
        ("screen (glass + board) in its rails", (-14.5, -32, z0 + 55), (130, -40)),
        ("keys and knob on the lid", (-14.5, -52, c.BASE_H + 4), (130, -70)),
        ("keypad board", (-14.5, -45, A.KB_TOP - 0.8), (170, 30)),
        ("18650 cell", (-14.5, -30, 12), (60, 100)),
        ("charger board above the cell", (-14.5, 15, c.CHARGER_POST_TOP + 1), (-200, 60)),
        ("USB-C notch, closed by the lid", (-14.5, 34.5, c.USB_Z), (-170, 120)),
    ]
    return draw_labels(img, cam, labels, "Slice through the middle of the battery",
                       "Cut at 14 mm left of centre, seen from the left side.")


def view_exploded(power="battery"):
    P = A.build(power)
    lift = {"base": 0, "boards": 0, "modules": 0, "power": 0, "lid": 45, "keypad": 45, "body": 95, "screen": 95,
            "sound": 95, "grille": 175, "bezel": 95}

    def move(p):
        g = p.group
        if p.name == "lid" or p.group == "keypad" or p.name.startswith(("keycap", "Back keycap", "printed knob")):
            dz = 45
        elif p.name in ("body",) or p.group in ("screen", "sound"):
            dz = 95
        elif p.name == "grille":
            dz = 150
        elif p.name.startswith("bezel"):
            return (np.sign(p.solid.bounding_box()[0] + 1) * 40, 0, 95)
        elif g == "hardware":
            n = p.note
            if "base and lid" in n:
                return (0, 0, -30)
            if "grille" in n:
                return (0, 0, 175)
            if "radiator" in n:
                bb = p.solid.bounding_box()
                return (np.sign(bb[0] + bb[3]) * 60, 0, 95)
            if "keypad" in n:
                return (0, 0, 45)
            if p.kind == "insert":
                bb = p.solid.bounding_box()
                if bb[2] > A.BODY_Z + 60 and abs(bb[0] + bb[3]) < 1:
                    return (0, 0, 120)
                if abs(bb[0] + bb[3]) > 50:
                    return (np.sign(bb[0] + bb[3]) * 22, 0, 95)
                return (0, 0, 95)
            dz = 0
        else:
            dz = 0
        return (0, 0, dz)
    items = items_for(P, move=move)
    cam = Camera((0.62, 0.62, -0.47), (0, -10, 105), 2.55, (1100, 1300))
    img = rasterise(items, cam)
    labels = [
        ("4 x M3 x 35 from underneath", (29.5, -30.5, -22), (140, 20)),
        ("base", (43, -20, 20), (150, 40)),
        ("lid + keypad board (2 x M2 x 5)", (43, -40, 45 + 31), (120, 10)),
        ("body: screen rails + speaker box", (36, 20, 95 + 70), (110, 0)),
        ("4 M3 inserts under the body", (29.5, -30.5, 95 + 33), (120, 30)),
        ("grille + 4 x M3 x 6", (27, 28, 150 + 137), (110, -10)),
        ("radiator ring + 4 x M3 x 8 (each side)", (76, 4, 95 + 83), (40, -60)),
    ]
    return draw_labels(img, cam, labels, "Exploded view: how it goes together",
                       "Every screw drawn where it goes. All screws come out with a screwdriver.")


def hardware_sheet():
    """Every screw, insert and printed fixing, drawn to scale with its count."""
    from manifold3d import Manifold
    rows = [
        ("M3 x 35|round head", 4, 35, A.M3, "base + lid + body, from underneath"),
        (f"M3 x {c.BEZEL_SCREW_L:g}", 8, c.BEZEL_SCREW_L, A.M3, "2 radiator rings (4 each)"),
        (f"M3 x {c.GRILLE_SCREW_L:g}", 4, c.GRILLE_SCREW_L, A.M3, "grille, also clamps the speaker"),
        (f"M2 x {c.BOARD_SCREW_L:g}|self-tapping", 6, c.BOARD_SCREW_L, A.M2, "main board (4), keypad board (2)"),
        ("M3 heat-set insert|4 long x 4.5 wide", 16, None, None, "4 body corners, 4 grille, 8 radiator rings"),
    ]
    items, labels = [], []
    spacing = 26
    for i, (name, n, L, spec, use) in enumerate(rows):
        x = i * spacing
        if L:
            m = Manifold.cylinder(spec["head_h"], spec["head_d"] / 2, quality=48).translate((0, 0, L)) + \
                Manifold.cylinder(L, spec["d"] / 2, quality=48)
        else:
            m = Manifold.cylinder(A.INSERT["l"], A.INSERT["od"] / 2, quality=48) - \
                Manifold.cylinder(A.INSERT["l"] + 2, A.INSERT["id"] / 2, quality=48).translate((0, 0, -1))
            m = m.translate((0, 0, 4))
        items.append((m.translate((x, 0, 0)), A.BRASS if not L else A.METAL))
    items.append((c.box(-10, spacing * (len(rows) - 1) + 10, -10, 10, -1.0, 0), (235, 235, 235)))
    cam = Camera((0.0, 1.0, -0.25), (spacing * 2, 0, 16), 8.6, (1150, 720))
    img = rasterise(items, cam)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 15)
    fb = ImageFont.truetype(FONT_B, 16)
    for i, (name, n, L, spec, use) in enumerate(rows):
        x, y, _ = cam.project((i * spacing, 0, -2))
        bold = [f"{n} x"] + name.split("|")
        lines = bold + use.split(", ")
        for k, t in enumerate(lines):
            ft = fb if k < len(bold) else f
            tw = d.textlength(t, font=ft)
            d.text((x - tw / 2, y + 12 + 20 * k), t, fill=(30, 30, 30), font=ft)
    x0, y0, _ = cam.project((-8, 0, 0))
    x1, y1, _ = cam.project((-8, 0, 10))
    d.line([(x0, y0), (x1, y1)], fill=(200, 80, 20), width=3)
    d.text((x1 - 20, y1 - 24), "10 mm", fill=(200, 80, 20), font=f)
    d.text((18, 14), "Screws and inserts, drawn to scale", fill=(20, 20, 20), font=ImageFont.truetype(FONT_B, 22))
    d.text((18, 44), "All of them are in the 3D files, in their places. No glue anywhere.", fill=(90, 90, 90), font=f)
    return img


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    jobs = {
        "inside_battery.png": lambda: view_inside("battery"),
        "inside_plugin.png": lambda: view_inside("dc"),
        "section_battery.png": lambda: view_section("battery"),
        "exploded.png": lambda: view_exploded("battery"),
        "hardware.png": hardware_sheet,
    }
    only = [a for a in sys.argv[1:] if a.endswith(".png")]
    for name, fn in jobs.items():
        if only and name not in only:
            continue
        fn().save(os.path.join(OUT, name))
        print("saved docs/img/fit/" + name)
