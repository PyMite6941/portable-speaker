"""Render a picture of the assembled case in the house colours: python3 preview.py -> case/preview.png

A tiny software renderer (no 3D card needed): every triangle is projected to the picture,
a depth buffer keeps the nearest one per pixel, and light from one direction shades it.
"""
import os, numpy as np
from PIL import Image
import case as c

here = os.path.dirname(os.path.abspath(__file__))

# House colours (docs/STYLE.md): white, light grey, orange
WHITE, GREY, ORANGE, METAL, GLASS = (246, 244, 240), (200, 197, 192), (240, 110, 30), (165, 165, 168), (30, 32, 36)

def parts():
    p = [
        (c.make_base(), 0, WHITE),
        (c.make_lid(), c.BASE_H, GREY),
        (c.make_body(), c.BASE_H + c.LID_T, WHITE),
        (c.make_grille(), c.BASE_H + c.LID_T + c.BODY_H - c.GRILLE_T, GREY),
        # the screen glass, so the window doesn't look empty
        (c.box(-c.WINDOW_W / 2, c.WINDOW_W / 2, -c.BODY_D / 2 + c.WALL, -c.BODY_D / 2 + c.WALL + 1,
               c.SCREEN_BOTTOM_Z + 8, c.SCREEN_BOTTOM_Z + 80), c.BASE_H + c.LID_T, GLASS),
        # the two passive radiators (bought parts) behind their grey screwed-on bezels
        (c.Manifold.cylinder(1.0, c.RAD_OPEN_D / 2, quality=c.SEG).rotate((0, 90, 0))
           .translate((-c.BODY_W / 2 + 1.0, c.RAD_Y, c.RAD_Z)), c.BASE_H + c.LID_T, (90, 90, 94)),
        (c.Manifold.cylinder(1.0, c.RAD_OPEN_D / 2, quality=c.SEG).rotate((0, 90, 0))
           .translate((c.BODY_W / 2 - 2.0, c.RAD_Y, c.RAD_Z)), c.BASE_H + c.LID_T, (90, 90, 94)),
        (c.make_bezel().rotate((0, -90, 0)).translate((-c.BODY_W / 2, c.RAD_Y, c.RAD_Z)), c.BASE_H + c.LID_T, GREY),
        (c.make_bezel().rotate((0, 90, 0)).translate((c.BODY_W / 2, c.RAD_Y, c.RAD_Z)), c.BASE_H + c.LID_T, GREY),
        (c.make_knob().translate((c.ENC_X, c.ENC_Y, 0)), c.BASE_H + c.LID_T + 1, GREY),     # printed knob
        (c.make_keycap_back().translate((c.BACK_X, c.BACK_Y, 0)), c.BASE_H, ORANGE),
    ]
    for x in c.KEY_X:   # MX keycaps sit about 8 mm above the lid when not pressed
        p.append((c.make_keycap().translate((x, c.CONTROLS_Y, 0)), c.BASE_H + c.LID_T + 7.7, WHITE))
        p.append((c.box(x - 7, x + 7, c.CONTROLS_Y - 7, c.CONTROLS_Y + 7, 0, 6), c.BASE_H + c.LID_T, (60, 60, 64)))
    return p

def render(view_dir, size=700, scale=2.9):
    view = np.array(view_dir, float); view /= np.linalg.norm(view)
    up = np.array([0, 0, 1.0])
    right = np.cross(view, up); right /= np.linalg.norm(right)
    up2 = np.cross(right, view)
    centre = np.array([0, -15, 62.0])
    light = -view + np.array([0, 0, 0.9]) + 0.5 * right; light /= np.linalg.norm(light)   # light from behind the camera
    img = np.full((size, size, 3), 255, np.float32)
    zbuf = np.full((size, size), np.inf)
    for m, z, col in parts():
        mesh = m.translate((0, 0, z)).to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        f = np.asarray(mesh.tri_verts)
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1); keep = ln > 1e-9
        tri, n = tri[keep], n[keep] / ln[keep, None]
        facing = n @ view < 0                     # only faces that look at the camera
        tri, n = tri[facing], n[facing]
        shade = 0.45 + 0.55 * np.clip(n @ light, 0, 1)
        sx = (tri - centre) @ right * scale + size / 2
        sy = -((tri - centre) @ up2) * scale + size / 2
        depth = tri @ view
        for k in range(len(tri)):
            x, y, d = sx[k], sy[k], depth[k]
            x0, x1 = int(max(0, np.floor(x.min()))), int(min(size - 1, np.ceil(x.max())))
            y0, y1 = int(max(0, np.floor(y.min()))), int(min(size - 1, np.ceil(y.max())))
            if x0 > x1 or y0 > y1:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-12:
                continue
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
            img[y0:y1 + 1, x0:x1 + 1][win] = np.array(col, np.float32) * shade[k]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    front = render((0.55, 0.75, -0.42))     # camera looks from front-left, a bit from above
    back = render((-0.55, -0.75, -0.42))
    out = Image.new("RGB", (front.width * 2, front.height), "white")
    out.paste(front, (0, 0)); out.paste(back, (front.width, 0))
    out.save(os.path.join(here, "preview.png"))
    print("saved case/preview.png")
