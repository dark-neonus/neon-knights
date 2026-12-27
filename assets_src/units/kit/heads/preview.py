"""Front, three-quarter and side of the heads, lit by one sun: blender -b -t 4 -P kit/heads/preview.py -- <out folder> [names]"""
import os, sys
import numpy as np
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
out, *names = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine, sc.cycles.samples, sc.cycles.device = "CYCLES", 16, "CPU"
sc.render.resolution_x = sc.render.resolution_y = 400
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.20, .21, .23, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3.0; sun.rotation_euler = (np.radians(50), 0, np.radians(35)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; sc.collection.objects.link(cam); sc.camera = cam
swap = lambda a: a[..., [0, 2, 1]] * (1, -1, 1)  # y up to Blender's z up
VIEWS = [tuple(map(float, x.split(":"))) for x in os.environ.get("VIEWS", "0:.08,38:.08,90:.08").split(",")]
for name in names or ["lion", "owl", "raven", "bear"]:
    d = np.load(f"{HERE}/{name}.npz")
    lod = int(os.environ.get("LOD", 0))
    v, f, uv, n = swap(d[f"v{lod}"]), d[f"f{lod}"], d[f"uv{lod}"], swap(d[f"n{lod}"])
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist())
    me.uv_layers.new(name="uv").data.foreach_set("uv", np.stack([uv[..., 0], 1 - uv[..., 1]], -1).astype("f4").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.normals_split_custom_set_from_vertices(n.tolist())
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{HERE}/{name}.png")
    t.image.alpha_mode = "CHANNEL_PACKED"
    px = np.array(t.image.pixels[:], "f4").reshape(-1, 4)
    k = np.clip((1 - px[:, 3]) / .8, 0, 1)[:, None]
    if k.max() > 0:  # team dye as the soldier shader does it, side A
        lin = lambda c: np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        rgb = lin(px[:, :3]); l = rgb @ np.array((.3, .59, .11), "f4")
        dyed = lin(np.array((.064, .116, .250)))[None] * (.30 + 1.9 * l)[:, None]
        g = (dyed @ np.array((.3, .59, .11)))[:, None] * np.array((1.15, 1.08, .95))
        dyed = dyed + (g - dyed) * (.18 + .25 * np.clip((l - .35) / .45, 0, 1))[:, None]
        rgb = rgb + (dyed - rgb) * k
        px[:, :3] = np.where(rgb < .0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 0) ** (1 / 2.4) - .055)
        px[:, 3] = 1
        t.image.pixels = px.ravel().tolist()
    b = m.node_tree.nodes["Principled BSDF"]; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .1
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    lo, hi = v.min(0), v.max(0); mid = Vector((lo + hi) / 2)
    cam.data.ortho_scale = float(max(hi - lo)) * 1.12
    for k, (yaw, up) in enumerate(VIEWS):
        a = np.radians(yaw)
        d_ = Vector((np.sin(a), -np.cos(a), up)).normalized()
        cam.location = mid + d_ * 2; cam.rotation_euler = (-d_).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{out}/{name}{k}.png"; bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
