"""Contact sheet. Run: scripts/turn.sh tools/blender/blender -b -P assets_src/units/sheet.py -- <asset dir> <out.png> <size> <colour> <unit,..> <clip@time@yaw@lod,..> [camera height]
"unit/clip@time@yaw@lod" shows another unit in that column, so one row can be a lineup.
Each unit is a row, each clip pose a column. A pose without a clip name uses the unit's own state: s0..s5."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
import bpy
from gltf import Gltf
from mathutils import Vector

folder, out, size, team, units, poses, *rest = sys.argv[sys.argv.index("--") + 1:]
height = float(rest[0]) if rest else 2.3
units, poses = units.split(","), poses.split(",")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

nt_mat = {}


def material(folder):
    if folder in nt_mat:
        return nt_mat[folder]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    img = n.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.abspath(folder) + "/atlas.png")
    img.image.alpha_mode = "CHANNEL_PACKED"
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "mask"
    sep = n.new("ShaderNodeSeparateColor")
    l.new(at.outputs["Color"], sep.inputs[0])

    def math(op, a, b):
        q = n.new("ShaderNodeMath")
        q.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                l.new(v, q.inputs[i])
        return q.outputs[0]
    k = math("MAXIMUM", sep.outputs[0], math("DIVIDE", math("SUBTRACT", 1, img.outputs["Alpha"]), .8))
    bw = n.new("ShaderNodeRGBToBW")
    l.new(img.outputs["Color"], bw.inputs[0])
    sc_ = n.new("ShaderNodeVectorMath")
    sc_.operation = "SCALE"
    sc_.inputs[0].default_value = [((int(team[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)]
    l.new(math("ADD", math("MULTIPLY", bw.outputs[0], 1.5), .35), sc_.inputs["Scale"])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    l.new(k, mix.inputs[0]); l.new(img.outputs["Color"], mix.inputs[6]); l.new(sc_.outputs[0], mix.inputs[7])
    dim = n.new("ShaderNodeVectorMath")  # baked shade
    dim.operation = "SCALE"
    l.new(mix.outputs[2], dim.inputs[0]); l.new(math("ADD", .30, math("MULTIPLY", sep.outputs[2], .70)), dim.inputs[3])
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = .8
    l.new(dim.outputs[0], b.inputs["Base Color"]); l.new(mix.outputs[2], b.inputs["Emission Color"]); l.new(math("MULTIPLY", sep.outputs[1], 2.0), b.inputs["Emission Strength"])
    m.use_backface_culling = True
    m.cycles.emission_sampling = "NONE"
    nt_mat[folder] = m
    return m


def load(folder):
    return json.load(open(folder + "/meta.json")), np.fromfile(folder + "/clips.bin", "<f4").reshape(-1, 23, 3, 4)


def add(folder, meta, clips, uid, pose, at):
    c, t, yaw, lod = (pose.split("@") + ["0", "0", "0"])[:4]
    if c[0] == "s" and c[1:].isdigit():
        c = (meta["units"][uid].get("states") or meta["units"][uid]["clips"])[int(c[1:])]
    g = Gltf(f"{folder}/{uid}.glb")
    node = next(n for n in g.j["nodes"] if n.get("name") == "LOD" + (lod or "0"))
    p = g.j["meshes"][node["mesh"]]["primitives"][0]
    a = {k: g.acc(i) for k, i in p["attributes"].items()}
    v, nor, uv, uv1 = a["POSITION"].astype(float), a["NORMAL"].astype(float), a["TEXCOORD_0"], a["TEXCOORD_1"]
    if c != "bind":
        info = meta["clips"][c]
        m = clips[info["start"] + min(int(float(t or 0) * 30), info["frames"] - 1)]
        s = np.einsum("vk,vkij->vij", a["WEIGHTS_0"].astype(float), m[a["JOINTS_0"]])
        v, nor = np.einsum("vij,vj->vi", s[:, :, :3], v) + s[:, :, 3], np.einsum("vij,vj->vi", s[:, :, :3], nor)
    q = np.radians(float(yaw or 0))
    r = np.array([[np.cos(q), 0, np.sin(q)], [0, 1, 0], [-np.sin(q), 0, np.cos(q)]])
    v, nor = v @ r.T, nor @ r.T
    conv = lambda x: np.stack([x[:, 0], -x[:, 2], x[:, 1]], 1)  # Y up to Z up
    f = g.acc(p["indices"]).reshape(-1, 3)
    me = bpy.data.meshes.new(uid)
    me.from_pydata((conv(v) + at).tolist(), [], f.tolist())
    ly = me.uv_layers.new(name="uv")
    ly.data.foreach_set("uv", (uv[f.ravel()] * [1, -1] + [0, 1]).ravel())
    col = me.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.c_[uv1, a["COLOR_0"][:, 0] if "COLOR_0" in a else np.ones(len(v)), np.ones(len(v))].ravel())
    me.normals_split_custom_set_from_vertices((conv(nor) / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)).tolist())
    me.materials.append(material(folder))
    sc.collection.objects.link(bpy.data.objects.new(uid, me))


pw, ph = [int(x) for x in size.split("x")]  # size of one cell in pixels
aspect = pw / ph
cell = height * aspect
data = load(folder)
for r, u in enumerate(units):
    f, d = (folder, data)
    if u[0] == "H":
        f = os.path.dirname(os.path.dirname(os.path.abspath(folder))) + "/human/units"
        d = load(f)
    for k, p in enumerate(poses):
        if "/" in p:
            u, p = p.split("/")
            f, d = (folder, data) if u[0] != "H" else (os.path.dirname(os.path.dirname(os.path.abspath(folder))) + "/human/units",) * 2
            d = load(f)
        add(f, *d, u, p, np.array([k * cell, 0, -r * height]))
        pl = bpy.data.meshes.new("floor")
        x0, z0 = k * cell, -r * height
        pl.from_pydata([(x0 - cell / 2, -.65 * height, z0), (x0 + cell / 2, -.65 * height, z0), (x0 + cell / 2, .65 * height, z0), (x0 - cell / 2, .65 * height, z0)], [], [(0, 1, 2, 3)])
        fm = bpy.data.materials.get("floor") or bpy.data.materials.new("floor")
        fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.12, .13, .10, 1)
        pl.materials.append(fm)
        fl = bpy.data.objects.new("floor", pl)
        fl.visible_shadow = fl.visible_diffuse = False  # rows must not shade each other
        sc.collection.objects.link(fl)
W, H = cell * len(poses), height * len(units)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.data.ortho_scale = "ORTHO", max(W, H)
tilt, far = .20, max(12, 4 * height)
cam.data.clip_end = 3 * far
mid = Vector((W / 2 - cell / 2, 0, -H / 2 + height * .90))
cam.location = mid + Vector((0, -far * np.cos(tilt), far * np.sin(tilt)))
cam.rotation_euler = (np.pi / 2 - tilt, 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
for rot, e in (((.75, .1, .6), 3.6), ((1.1, 0, -1.2), 1.0)):
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.rotation_euler = e, rot
    sc.collection.objects.link(s)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .42, .52, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .8
sc.view_settings.view_transform = "Standard"
sc.render.engine = "CYCLES"
sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 12, False
sc.cycles.max_bounces = 2
sc.render.threads_mode, sc.render.threads = "FIXED", 3
sc.render.resolution_x, sc.render.resolution_y = pw * len(poses), ph * len(units)
sc.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
