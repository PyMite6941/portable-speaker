"""Render a picture of the assembled case: python3 preview.py -> case/preview.png"""
import os, numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import case as c

here = os.path.dirname(os.path.abspath(__file__))
def tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))

parts = [
    (c.make_base(), 0, "#d9d4cc"),
    (c.make_lid(), c.BASE_H, "#bdb6ab"),
    (c.make_body(), c.BASE_H + c.LID_T, "#ece8e1"),
]
for x in c.KEY_X:
    parts.append((c.make_keycap(c.KEY_CAP).translate((x, c.CONTROLS_Y, 0)), c.BASE_H - 1, "#f4f1ec"))
parts.append((c.make_keycap(c.BACK_CAP).translate((c.BACK_X, c.CONTROLS_Y, 0)), c.BASE_H - 1, "#e8743b"))

fig = plt.figure(figsize=(12, 6))
for k, (elev, azim, title) in enumerate([(20, -60, "front"), (20, 120, "back")]):
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    for m, z, col in parts:
        t = tm(m.translate((0, 0, z)))
        ax.add_collection3d(Poly3DCollection(t.vertices[t.faces], facecolors=col, edgecolors=col, linewidths=0, shade=True))
    ax.set_xlim(-60, 60); ax.set_ylim(-75, 45); ax.set_zlim(0, 140)
    ax.set_box_aspect((120, 120, 140)); ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title)
plt.tight_layout(); plt.savefig(os.path.join(here, "preview.png"), dpi=110)
print("saved")
