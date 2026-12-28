"""
3D files of the whole speaker, every part in its place: python3 case/export.py  ->  case/3d/

  assembly_battery.glb   battery version, in colour, each part named (open in any 3D viewer, Blender, or
                         drag it into https://gltf-viewer.donmccurdy.com on your phone or laptop)
  assembly_plugin.glb    plug-in version
  assembly_battery.stl   battery version as one STL: GitHub shows STL files in 3D, so you can turn it
                         around right on the repo page
  hardware.glb           only the bought parts, boards, screws and inserts (no printed case), to see what's inside
"""
import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "3d")


def mesh_of(m, colour):
    me = m.to_mesh()
    t = trimesh.Trimesh(vertices=np.asarray(me.vert_properties)[:, :3], faces=np.asarray(me.tri_verts), process=False)
    # one plain colour per part, as a material (works in every glTF viewer)
    mat = trimesh.visual.material.PBRMaterial(baseColorFactor=[v / 255 for v in colour] + [1.0],
                                              metallicFactor=0.0, roughnessFactor=0.7)
    t.visual = trimesh.visual.TextureVisuals(material=mat)
    return t


def scene(parts):
    s = trimesh.Scene()
    seen = {}
    for p in parts:
        k = seen.get(p.name, 0)
        seen[p.name] = k + 1
        s.add_geometry(mesh_of(p.solid, p.colour), node_name=p.name if k == 0 else f"{p.name} {k + 1}",
                       geom_name=f"{p.name} {k + 1}")
    return s


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for power, tag in (("battery", "battery"), ("dc", "plugin")):
        P = A.build(power)
        scene(P).export(os.path.join(OUT, f"assembly_{tag}.glb"))
        if power == "battery":
            parts = []
            for p in P:
                me = p.solid.to_mesh()
                parts.append(trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False))
            trimesh.util.concatenate(parts).export(os.path.join(OUT, "assembly_battery.stl"))
            scene([p for p in P if p.group != "case"]).export(os.path.join(OUT, "hardware.glb"))
    for f in sorted(os.listdir(OUT)):
        print(f"case/3d/{f}: {os.path.getsize(os.path.join(OUT, f)) / 1e6:.1f} MB")
