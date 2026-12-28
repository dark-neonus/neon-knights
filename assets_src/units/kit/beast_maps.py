"""Baked maps of a great beast for its near model, a pass of its own over <X>-U11-rig.glb; run it after the unit was built:
tools/blender/blender -b -t 4 --python-exit-code 1 -P assets_src/units/kit/beast_maps.py -- human|elf|necropolis
It gives the mesh a third UV (TEXCOORD_2) and writes <X>-U11-maps.png: R how open the spot lies (Cycles), G height of the
surface's relief, B colour factor / 2, A roughness. What a face is made of is read from its cell on the race's kit.png."""
import importlib, json, os, struct, subprocess, sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
THREADS = 4
SIZE, RELIEF = 2048, .04  # pixels; model units (15 m in the game) that the whole range of G stands for
TYPE = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    data = b[28 + n:]

    def get(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = WIDE[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        assert v.get("byteStride") in (None, k * np.dtype(TYPE[a["componentType"]]).itemsize)
        return np.frombuffer(data, TYPE[a["componentType"]], a["count"] * k, start).reshape(-1, k).copy()
    return j, get


def write_glb(path, j, arrays):
    """arrays: one for every accessor, in their order."""
    blob, views = bytearray(), []
    for a, x in zip(j["accessors"], arrays):
        raw = x.astype(TYPE[a["componentType"]]).tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw)})
        a.update(bufferView=len(views) - 1, count=len(x))
        a.pop("byteOffset", None)
        blob += raw + b"\0" * (-len(raw) % 4)
    j["bufferViews"], j["buffers"] = views, [{"byteLength": len(blob)}]
    text = json.dumps(j, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


# --- unwrap and occlusion ------------------------------------------------------------------------------------------------
def mesh_object(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    assert len(me.polygons) == len(f)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    return ob


def unwrap(v, f):
    ob = mesh_object("u", v, f)
    ob.data.uv_layers.new(name="uv")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=.0015, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=.0015, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(ob.data.loops) * 2)
    ob.data.uv_layers[0].data.foreach_get("uv", uv)
    bpy.data.objects.remove(ob)
    return uv.reshape(-1, 3, 2)


def occlusion(v, f, uv, nor, reaches):
    ob = mesh_object("beast", v, f)
    me = ob.data
    me.uv_layers.new(name="uv").data.foreach_set("uv", uv.astype("f4").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set(nor.reshape(-1, 3).tolist())
    im, m = bpy.data.images.new("ao", SIZE, SIZE, float_buffer=True), bpy.data.materials.new("ao")
    m.use_nodes = True
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image, m.node_tree.nodes.active = im, n
    me.materials.append(m)
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.device = "CYCLES", 8, "CPU"
    sc.render.threads_mode, sc.render.threads = "FIXED", THREADS
    sc.world = sc.world or bpy.data.worlds.new("w")
    out = []
    for reach in reaches:
        sc.world.light_settings.distance = reach
        bpy.ops.object.bake(type="AO", margin=6, margin_type="EXTEND")
        a = np.empty(SIZE * SIZE * 4, "f4")
        im.pixels.foreach_get(a)
        a = a.reshape(SIZE, SIZE, 4)[::-1, :, 0]
        out.append(sum(np.roll(a, k, x) for k in (-1, 0, 1) for x in (0, 1)) / 6)  # take the grain off
    bpy.data.objects.remove(ob)
    return out


# --- relief by material ----------------------------------------------------------------------------------------------------
def noise(p, seed=0):
    """Value noise, 0..1, at points (n, 3)."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for c in range(8):
        d = np.array((c & 1, c >> 1 & 1, c >> 2 & 1))
        q = i + d
        h = (q[:, 0] * 73856093 ^ q[:, 1] * 19349663 ^ q[:, 2] * 83492791 ^ seed * 2654435761) & 0xffffff
        h = (h * 2654435761 >> 8 & 0xffff) / 65535.0
        out = out + h * np.prod(np.where(d, f, 1 - f), 1)
    return out


def crease(x, width):
    """1 on the line x = 0 of a noise or wave, falling to 0."""
    return np.clip(1 - np.abs(x) / width, 0, 1) ** 2


KINDS = (("skin", ("hide",)), ("fur", ("fur", "pelt", "bearhead")), ("plates", ("chitin", "membrane")), ("stone", ("stone", "cross_st", "iron_s")),
         ("wood", ("wood", "trunk", "bark", "muzzle")), ("metal", ("gold", "steel", "iron", "silver", "bronze", "plate")),
         ("cloth", ("cloth", "linen", "wool", "velvet", "lion_w")), ("leaf", ("moss", "crown", "leaf")))
ROUGH = {"skin": .84, "fur": .93, "plates": .38, "stone": .92, "wood": .80, "metal": .34, "cloth": .95, "leaf": .90, "plain": .75}


def kind_of(cell):
    return next((k for k, keys in KINDS if any(q in cell for q in keys)), "plain")


def relief(kind, p, ring, leg, ear):
    """Height in model units. p (n, 3) places on the beast; ring, leg, ear: how much a spot belongs to trunk, leg, ear."""
    x, y, z = p.T
    s = lambda fx, fy, fz, seed=0: noise(p * (fx, fy, fz), seed) - .5
    if kind == "skin":
        h = -.0055 * crease(s(13, 30, 13, 1), .07) - .0028 * crease(s(38, 60, 38, 2), .08) + .004 * s(9, 9, 9, 3)
        h -= .0075 * ring * crease(np.sin((y + .3 * z + .012 * s(20, 20, 20, 4)) * np.pi / .042), .45)  # rings of the trunk
        knee = np.exp(-((y - .50) / .11) ** 2) + np.exp(-((y - .17) / .06) ** 2)
        h -= .0085 * leg * np.minimum(knee, 1) * crease(np.sin((y + .03 * s(14, 14, 14, 5)) * np.pi / .045), .5)  # folds at the joints
        return h + .005 * ear * crease(s(16, 11, 16, 6), .05)  # veins of the ears
    if kind == "fur":
        down = leg[:, None] > .5
        q = np.where(down, p * (62, 13, 62), p * (55, 42, 13))
        tuft = np.where(down, p * (20, 7, 20), p * (18, 15, 7))
        return .0055 * (noise(q, 7) - .5) * 2 + .011 * (noise(tuft, 8) - .5)
    if kind == "plates":
        edge = crease(s(9, 9, 9, 9), .045)
        return -.007 * edge + .004 * s(17, 17, 17, 10) - .002 * np.clip(noise(p * 55, 11) * 3 - 2, 0, 1) + .005 * np.clip(noise(p * (95, 35, 95), 12) * 4 - 3, 0, 1)
    if kind == "stone":
        row = y / .055
        col = (x + z) / .11 + .5 * np.floor(row)
        joint = np.minimum(np.abs(row - np.round(row)) * .055, np.abs(col - np.round(col)) * .11)
        return -.007 * np.clip(1 - joint / .008, 0, 1) + .004 * s(30, 30, 30, 13)
    if kind == "wood":
        across = x / .055
        gap = np.clip(1 - np.abs(across - np.round(across)) * .055 / .005, 0, 1)
        return -.005 * gap + .0022 * s(80, 80, 7, 14)
    if kind == "metal":
        return .0024 * s(42, 42, 42, 15)
    if kind == "cloth":
        return .0009 * np.sin(x * 700) * np.sin(y * 700) + .006 * s(17, 5, 17, 16)
    if kind == "leaf":
        return .009 * s(30, 30, 30, 17)
    return .0015 * s(30, 30, 30, 18)


def colour(kind, p, h):
    """Factor on the picture: folds darker, ridges worn lighter, mud on the feet, stains and moss on stone."""
    deep = {"skin": .50, "fur": .48, "plates": .45}.get(kind, .22)  # hide, fur and shell must be seen from a man's height
    c = 1 + np.clip(h / .006, -1, 1) * deep + (noise(p * 5.5, 19) - .5) * .30 + (noise(p * 17, 22) - .5) * .14
    if kind == "stone":
        c *= 1 - .28 * np.clip((noise(p * 9, 20) - .55) * 6, 0, 1)
    mud = np.clip((.24 - p[:, 1] + .05 * (noise(p * 25, 21) - .5)) / .12, 0, 1)
    return c * (1 - .26 * mud)


def raster(uv):
    """For every picture spot inside a face: its index, the face and its weights for the three corners."""
    for i, t in enumerate(uv * (SIZE, -SIZE) + (0, SIZE)):
        lo, hi = np.maximum(np.floor(t.min(0) - 1), 0).astype(int), np.minimum(np.ceil(t.max(0) + 1), SIZE).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        (ax, ay), (bx, by), (cx, cy) = t
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        w0 = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d
        w1 = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d
        w = np.stack([w0, w1, 1 - w0 - w1], -1)
        on = w.min(-1) > -.02
        if on.any():
            yield i, (y[on] - .5).astype(int) * SIZE + (x[on] - .5).astype(int), w[on]


def main(race):
    letter = race[0].upper()
    folder = f"{ROOT}/game/assets/{race}/units"
    path = f"{folder}/{letter}-U11-rig.glb"
    j, get = read_glb(path)
    arrays = [get(i) for i in range(len(j["accessors"]))]
    mesh = next(m for m in j["meshes"] if m["name"] == "body_mesh")
    prim = mesh["primitives"][0]
    at = prim["attributes"]
    at.pop("TEXCOORD_2", None)
    used = sorted(set(at.values()) | {prim["indices"]} | {s["inverseBindMatrices"] for s in j["skins"]})
    idx = arrays[prim["indices"]].reshape(-1, 3).astype(int)
    vert = {k: arrays[i] for k, i in at.items()}
    pos = vert["POSITION"].astype(float)

    # weld by place for the unwrap; faces without area or twice stay out of it and out of the bake
    _, first, weld = np.unique(np.round(pos, 5), axis=0, return_index=True, return_inverse=True)
    v, f = pos[first], weld.ravel()[idx]
    good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    good &= np.isin(np.arange(len(f)), np.unique(np.sort(f, 1), axis=0, return_index=True)[1])
    uv = np.zeros((len(idx), 3, 2))
    uv[good] = unwrap(v, f[good])
    nor = vert["NORMAL"][idx]
    wide, fine = occlusion(v, f[good], uv[good], nor[good], (.55, .06))

    # what every face is made of
    layout = importlib.import_module(f"kit.{race}_names").LAYOUT
    c0 = vert["TEXCOORD_0"][idx].mean(1)
    px, py = c0[:, 0] * layout.size[0], (c0[:, 1] - 1) / 2 * layout.size[1]
    kinds = np.full(len(idx), "plain", object)
    for name, (rx, ry, rw, rh) in layout.rect.items():
        kinds[(c0[:, 1] > 1) & (px >= rx) & (px < rx + rw) & (py >= ry) & (py < ry + rh)] = kind_of(name)
    kinds[vert["TEXCOORD_1"][idx][:, :, 1].mean(1) > .5] = "plain"
    names = [j["nodes"][n]["name"] for n in j["skins"][0]["joints"]]
    part = lambda test: (vert["WEIGHTS_0"] * np.array([test(n) for n in names], float)[vert["JOINTS_0"].astype(int)]).sum(1)[idx]
    ring = part(lambda n: n in ("t1", "t2", "t3", "t4"))
    leg = part(lambda n: len(n) == 4 and n[2] == "_" or n[:1] in "ud" and "_" in n and len(n) == 4 or len(n) > 1 and n[1] == "_" or n.startswith("leg"))
    ear = part(lambda n: n.startswith("ear"))

    high, tone, rough = np.zeros(SIZE * SIZE), np.ones(SIZE * SIZE), np.full(SIZE * SIZE, .75)
    done = np.zeros(SIZE * SIZE, bool)
    where = {}
    for i, spots, w in raster(uv):
        if good[i]:
            where.setdefault(kinds[i], []).append((spots, w @ pos[idx[i]], w @ ring[i], w @ leg[i], w @ ear[i]))
    for kind, parts in where.items():
        spots, p, r, l, e = (np.concatenate(q) for q in zip(*parts))
        h = relief(kind, p, r, l, e)
        high[spots], tone[spots], rough[spots], done[spots] = h, colour(kind, p, h), ROUGH[kind], True
        print(kind, len(spots), flush=True)
    for _ in range(6):  # grow the islands so that no seam shows from far away
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            d2 = done.reshape(SIZE, SIZE)
            take = (~d2 & np.roll(d2, shift, axis)).ravel()
            for a in (high, tone, rough):
                a[take] = np.roll(a.reshape(SIZE, SIZE), shift, axis).ravel()[take]
            done |= take
    ao = (.30 + .70 * np.clip(wide, 0, 1) ** 1.1) * (.62 + .38 * np.clip(fine, 0, 1))
    img = np.stack([ao, np.clip(.5 + high.reshape(SIZE, SIZE) / RELIEF, 0, 1), np.clip(tone.reshape(SIZE, SIZE) / 2, 0, 1), rough.reshape(SIZE, SIZE)], -1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-i", "-", f"{folder}/{letter}-U11-maps.png"],
                   input=(img * 255 + .5).astype("u1").tobytes(), check=True)

    # the mesh again, its corners split where the new UV has a seam
    gltf_uv = np.c_[uv.reshape(-1, 2)[:, 0], 1 - uv.reshape(-1, 2)[:, 1]]
    key = np.c_[idx.ravel(), np.round(gltf_uv, 5)]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    for k, i in list(at.items()):
        arrays[i] = vert[k][idx.ravel()[first]]
    low, hi_ = arrays[at["POSITION"]].min(0), arrays[at["POSITION"]].max(0)
    j["accessors"][at["POSITION"]].update(min=low.tolist(), max=hi_.tolist())
    arrays[prim["indices"]] = inv.reshape(-1, 1)
    j["accessors"][prim["indices"]]["componentType"] = 5125
    third = len(j["accessors"])
    j["accessors"].append({"componentType": 5126, "type": "VEC2"})
    arrays.append(gltf_uv[first].astype("f4"))
    at["TEXCOORD_2"] = third
    used.append(third)
    # only what is still pointed at is written
    new = {old: n for n, old in enumerate(used)}
    j["accessors"] = [j["accessors"][i] for i in used]
    for m in j["meshes"]:
        for p in m["primitives"]:
            p["attributes"] = {k: new[i] for k, i in p["attributes"].items()}
            p["indices"] = new[p["indices"]]
    for s in j["skins"]:
        s["inverseBindMatrices"] = new[s["inverseBindMatrices"]]
    write_glb(path, j, [arrays[i] for i in used])
    print("maps", race, len(idx), "triangles", len(first), "corners")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
