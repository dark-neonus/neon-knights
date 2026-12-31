"""Slims CC0 pack models and builds generated props. Run in Blender: -P assets_src/props/build_props.py -- <out dir>"""
import glob, json, os, sys
import bmesh
import bpy
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
# id: (name, pack, source model, triangles LOD0, texture size)
N, V, F = "stylized-nature-megakit", "medieval-village-megakit", "fantasy-props-megakit"
PROPS = {
    "X-P01": ("Oak", N, "CommonTree_1", 1500, 512), "X-P02": ("Broad oak", N, "CommonTree_3", 1500, 512), "X-P03": ("Pine", N, "Pine_1", 1300, 512),
    "X-P04": ("Tall pine", N, "Pine_3", 1300, 512), "X-P05": ("Dead tree", N, "DeadTree_1", 900, 512), "X-P06": ("Bush", N, "Bush_Common", 500, 512),
    "X-P07": ("Boulder", N, "Rock_Medium_1", 300, 512), "X-P08": ("Flat rock", N, "Rock_Medium_2", 300, 512), "X-P09": ("Fern", N, "Fern_1", 200, 512),
    "X-P10": ("Grass", N, "Grass_Common_Short", 120, 256), "X-P11": ("Barrel", F, "Barrel", 500, 512), "X-P12": ("Wooden crate", F, "Crate_Wooden", 500, 512),
    "X-P13": ("Weapon stand", F, "WeaponStand", 700, 512), "X-P14": ("Wagon", V, "Prop_Wagon", 1500, 512), "X-P15": ("Healing potion", F, "Potion_1", 400, 256),
    "X-P16": ("Anvil", F, "Anvil_Log", 500, 256), "X-P17": ("Training dummy", F, "Dummy", 900, 512), "X-P18": ("Banner", F, "Banner_1", 700, 512),
}
# copies made by scripts/new_object.sh
COPIES = json.load(open(f"{HERE}/objects.json")) if os.path.exists(f"{HERE}/objects.json") else {}
PROPS |= {i: (c["name"], *PROPS[c["from"]][1:]) for i, c in COPIES.items() if c["from"] in PROPS}
meta = {}
for pid, (name, pack, model, budget, size) in PROPS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = [f for f in glob.glob(f"{HERE}/packs/{pack}/x/**/{model}.gltf", recursive=True)][0]
    bpy.ops.import_scene.gltf(filepath=src)
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    count = lambda: sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    before = count()
    if before > budget:
        for o in obs:
            bpy.context.view_layer.objects.active = o
            bm = bmesh.new()  # weld texture seams first, otherwise the surface tears along them
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(o.data)
            bm.free()
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = budget / before
            bpy.ops.object.modifier_apply(modifier="d")
    for im in list(bpy.data.images):
        if im.size[0] > size:
            im.scale(size, max(1, size * im.size[1] // im.size[0]))
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{pid}.glb", export_format="GLB", export_image_format="WEBP", export_animations=False)
    meta[pid] = {"name": name, "race": "Shared", "tris": [count()], "source": f"Quaternius, {pack.replace('-', ' ')} (CC0): {model}"}
    print(pid, name, before, "->", count(), os.path.getsize(f"{OUT}/{pid}.glb") // 1024, "KB", flush=True)
json.dump(meta, open(OUT + "/meta.json", "w"), indent=1)
