"""Portraits of the units and the key picture of the menu, from the game's own models.
Run: blender -b -P scenes.py -- <race> <out dir> [portraits [ids]] [key]
Portraits work for every race with game/assets/<race>/units/meta.json; the key picture for the three below."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np

RACE, OUT, *PARTS = sys.argv[sys.argv.index("--") + 1:]
A = f"{ROOT}/game/assets"
FOLDER = f"{RACE}/units"
META = json.load(open(f"{A}/{FOLDER}/meta.json"))["units"]
IDS = {m[2]: m[1] for m in (re.fullmatch(r"(\w+)-(U\d+)", k) for k in META) if m}     # U07: H
L = next(iter(IDS.values()))
# Colours of the known races; a new race gets neutral ones until it is listed here.
TEAM = {"human": (.010, .034, .135), "elf": (.012, .068, .030), "necropolis": (.065, .018, .13)}.get(RACE, (.14, .015, .01))  # deep dyes, as in the game
SUN = {"human": (1, .62, .32), "elf": (1, .88, .5), "necropolis": (.3, 1, .55)}.get(RACE, (1, .75, .5))
HAZE = {"human": (.34, .34, .44), "elf": (.2, .33, .24), "necropolis": (.014, .03, .032)}.get(RACE, (.3, .3, .34))
SUNDIR = Vector((.42, 1, {"human": .07, "elf": .34, "necropolis": .1}.get(RACE, .1))).normalized()    # towards the light


def image(name):
    """A texture of the race; newer models (kit.png) may come without some of them."""
    for f in (name, "kit.png"):
        if os.path.exists(f"{A}/{FOLDER}/{f}"):
            im = bpy.data.images.load(f"{A}/{FOLDER}/{f}", check_existing=True)
            im.alpha_mode = "CHANNEL_PACKED"
            return im
    im = bpy.data.images.new(name, 4, 4, alpha=True)
    im.generated_color = (.3, .3, .3, 1)
    return im


def soldier_mat(own_picture="beasts.png"):
    """The game's soldier colours: team tint from the second UV and the atlas alpha."""
    n = Nodes("soldier")
    t = n("TexImage", image=image("atlas.png"))
    # Heroes and beasts have a sheet of their own: their UVs lie below the atlas, see soldier.gdshader.
    uv = n("UVMap", uv_map="UVMap").outputs[0]
    b = n("TexImage", image=image(own_picture))
    n.t.links.new(n("VectorMath", {0: uv, 1: (1, .5, 1), 2: (0, 1, 0)}, operation="MULTIPLY_ADD").outputs[0], b.inputs[0])
    own = n.math("LESS_THAN", n("SeparateXYZ", {0: uv}).outputs[1], 0.0)
    rgb, alpha = n.mix(own, t.outputs["Color"], b.outputs["Color"]), n.math("ADD", n.math("MULTIPLY", t.outputs["Alpha"], n.math("SUBTRACT", 1.0, own)), n.math("MULTIPLY", b.outputs["Alpha"], own))
    marks = n("SeparateXYZ", {0: n("UVMap", uv_map="UVMap.001").outputs[0]}).outputs
    tint, glow = marks[0], n.math("SUBTRACT", 1.0, marks[1])
    k = n.math("MAXIMUM", tint, n.math("DIVIDE", n.math("SUBTRACT", 1.0, alpha), .8))
    hsv = n("SeparateColor", {"Color": rgb}, mode="HSV").outputs
    lum = n("RGBToBW", {0: rgb}).outputs[0]
    dyed = n.mix(1.0, (*TEAM,), n("CombineXYZ", {i: n.math("MULTIPLY_ADD", lum, 1.5) for i in range(3)}).outputs[0], "MULTIPLY")
    c = n.mix(k, rgb, dyed)
    met = n.math("MULTIPLY", n.ramp(hsv[1], .2, .1), n.math("SUBTRACT", 1.0, k))
    grime = n.noise(14, 7, .7)
    c = n.mix(n.math("MULTIPLY", n.ramp(grime, .5, .8), .5), c, (.03, .02, .012))
    if own_picture == "kit.png":  # pale cloth and enamel must not pass for metal
        met = n.math("MULTIPLY", met, .25)
    # Fire shines by itself and softly: lit by the lamps and pushed hard, the view of the render turns orange to pink.
    rgb_c = n("SeparateColor", {"Color": c}).outputs
    warm = n.math("MULTIPLY", n.math("GREATER_THAN", rgb_c[0], n.math("MULTIPLY", rgb_c[2], 2.5)), n.math("GREATER_THAN", glow, .3))
    return n.done(Base_Color=n.mix(warm, c, (0, 0, 0)), Specular_IOR_Level=n.math("SUBTRACT", .5, n.math("MULTIPLY", warm, .5)), Metallic=n.math("MULTIPLY", met, .85), Roughness=n.math("SUBTRACT", .8, n.math("MULTIPLY", met, .4)), Normal=n.bump(grime, .3, .01), Emission_Color=c, Emission_Strength=n.math("MULTIPLY", glow, n.math("SUBTRACT", 1.6, n.math("MULTIPLY", warm, .85)), False))


def ghost_mat():
    """What game/shaders/ghost.gdshader does, for the cards: pale light, bright along the outline, thin in the middle, fading towards
    the hem; faces (glow mark .1) nearly solid. Used for every unit with "ghost" in meta.json."""
    n = Nodes("ghost")
    t = n("TexImage", image=image("atlas.png"))
    marks = n("SeparateXYZ", {0: n("UVMap", uv_map="UVMap.001").outputs[0]}).outputs
    glow = n.math("SUBTRACT", 1.0, marks[1])
    mul = lambda a, b: n.math("MULTIPLY", a, b)
    add = lambda a, b: n.math("ADD", a, b)
    lum = n("RGBToBW", {0: t.outputs["Color"]}).outputs[0]
    facing = n("LayerWeight", {"Blend": .5}).outputs["Facing"]
    rim = mul(facing, facing)
    high = n("SeparateXYZ", {0: n("NewGeometry").outputs["Position"]}).outputs[2]
    hem = n("MapRange", {"Value": high, "From Min": .05, "From Max": .95}).outputs[0]
    black = n.math("LESS_THAN", lum, .02)
    solid = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", glow, .1, False)), .02)
    pale = (.62, .90, .84)
    tone = lambda k: n("CombineXYZ", {i: mul(k, pale[i]) for i in range(3)}).outputs[0]
    cloth = tone(add(add(.10, mul(lum, .55)), mul(rim, .75)))
    cloth = n.mix(black, cloth, tone(add(.015, mul(rim, .30))))
    face = n("CombineXYZ", {i: add(mul(lum, k), mul(rim, .15)) for i, k in enumerate((1.25, 1.75, 1.3))}).outputs[0]
    colour = n.mix(solid, cloth, face)
    colour = n.mix(n.math("GREATER_THAN", glow, .3), colour, mul_colour(n, t.outputs["Color"], 1.6))
    dark = n.math("LESS_THAN", lum, .06)
    alpha = mul(add(add(.28, mul(rim, .60)), add(mul(dark, .45), mul(black, .12))), hem)
    alpha = n.math("MINIMUM", alpha, .94)
    alpha = n.math("MAXIMUM", alpha, mul(solid, .95))
    alpha = n.math("MAXIMUM", alpha, mul(n.math("GREATER_THAN", glow, .9), .9))
    mix = n("MixShader", {"Fac": alpha})
    n.t.links.new(n("BsdfTransparent").outputs[0], mix.inputs[1])
    n.t.links.new(n("Emission", {"Color": colour, "Strength": 1.0}).outputs[0], mix.inputs[2])
    n.t.links.new(mix.outputs[0], n.out.inputs[0])
    return n.m


def mul_colour(n, colour, k):
    return n("VectorMath", {0: colour, "Scale": k}, operation="SCALE").outputs[0]


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def posed(unit, clip, at, m):
    """Mesh of a unit frozen at a part (0..1) of a clip."""
    if META[f"{L}-{unit}"].get("kit"):  # built from the kit of its race: kit.png in the place of the beasts' picture
        if "kit" not in posed.__dict__:
            posed.kit = soldier_mat("kit.png")
        m = posed.kit
    if META[f"{L}-{unit}"].get("ghost"):
        if "ghost" not in posed.__dict__:
            posed.ghost = ghost_mat()
        m = posed.ghost
    if "clips" not in posed.__dict__:
        clips = f"{A}/{FOLDER}/clips.glb"
        posed.clips = load(clips) if os.path.exists(clips) else []
    obs = load(f"{A}/{FOLDER}/{L}-{unit}.glb")
    arm = next(o for o in obs if o.type == "ARMATURE")
    meshes = [o for o in obs if o.type == "MESH"]
    body = next((o for o in meshes if o.name.startswith("LOD0")), max(meshes, key=lambda o: len(o.data.vertices)))
    states = META[f"{L}-{unit}"].get("states") or META[f"{L}-{unit}"].get("clips") or ["idle"]
    act = None
    for c in (f"{unit.lower()}_{clip}", clip, states[0], "idle"):    # the unit's own version of the clip first
        act = act or next((x for x in bpy.data.actions if c and (x.name == c or x.name.startswith(c + "_Arm") or x.name.startswith(c + "."))), None)
    arm.animation_data_create().action = act
    if act and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    a, b = act.frame_range if act else (0, 0)
    bpy.context.scene.frame_set(round(a + (b - a) * at))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    me.transform(ev.matrix_world)
    if "UVMap.001" not in me.uv_layers:     # no marks: nothing is team coloured, nothing glows
        for d in me.uv_layers.new(name="UVMap.001").data:
            d.uv = (0, 1)
    me.materials.clear()
    me.materials.append(m)
    for o in obs:
        bpy.data.objects.remove(o)
    return me


def place(me, x, y, z=0, turn=0, size=1):
    ob = link(bpy.data.objects.new("i", me))
    ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, turn), (size,) * 3
    return ob


def camera(at, to, lens):
    cam = bpy.data.cameras.new("c")
    cam.lens = lens
    ob = link(bpy.data.objects.new("c", cam))
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def area(at, to, size, power, color):
    li = bpy.data.lights.new("a", "AREA")
    li.size, li.energy, li.color = size, power, color
    ob = link(bpy.data.objects.new("a", li))
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def shot(name, w, h):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)


CLIP = {"U01": ("idle", .3), "U02": ("spear_idle", .3), "U03": ("bow_idle", .3), "U05": ("sword_idle", .6), "U12": ("sword_idle", .3),
        "U04": ("xbow_run", .3), "U06": ("great_idle", .3), "U07": ("great_idle", .3), "U08": ("ride_idle", .1), "U09": ("staff_idle", .3), "U10": ("staff_idle", .3), "U11": ("giant_idle", .1),
        "U13": ("sword_idle", .3), "U14": ("fly_idle", .2), "U15": ("idle", .3), "U16": ("idle", .3), "U17": ("pike_idle", .3)}
if RACE == "elf": CLIP["U06"], CLIP["U12"] = ("fist_idle", .3), ("staff_idle", .3)
if RACE == "human": CLIP["U12"] = ("count_idle", .3)
if RACE == "necropolis": CLIP["U10"], CLIP["U12"] = ("ghost_scream", .4), ("count_idle", .3)
KNOWN = RACE in ("human", "elf", "necropolis")      # the tables here are fitted by hand to these
if not KNOWN:
    CLIP = {}
# Riders and giants: size, point to look at (ahead, above the ground), turn.
BIG = {"U14": (.27, .6, 2.6, 40) if RACE == "elf" else (.62, .25, 1.75, 24), "U08": (.46, .45, 2.25, 38), "U11": {"elf": (.083, 3.15, 8.0, 40), "necropolis": (.052, 0, 8.2, 24)}.get(RACE, (.083, 3.15, 8.0, 40)), **({"U11": (.066, 1.6, 6.6, 55)} if RACE == "human" else {})} if KNOWN else {}  # the human elephant: its side basket shows
reset(); setup(96); world(strength=.35)
bpy.context.scene.render.film_transparent = False
m = soldier_mat()
ONLY = [p for p in PARTS if p in IDS]
for u in (ONLY or sorted(IDS)) if "portraits" in PARTS else ():
    clip, at = CLIP.get(u, (None, .3))
    for o in [o for o in bpy.data.objects if o.name.startswith("i") and o.type == "MESH" or o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    me = posed(u, clip, at, m)
    if u in BIG:
        k, ahead, up, turn = BIG[u]
        a, top = math.radians(turn), 1.85
        place(me, -k * ahead * math.sin(a), k * ahead * math.cos(a), top - .33 - k * up, a, k)
    elif not KNOWN and (np.percentile([v.co.z for v in me.vertices], 98) > 2.6 or np.ptp([v.co.y for v in me.vertices]) > 2):
        # Riders and giants: the whole body, seen from the side a little.
        co = np.array([v.co for v in me.vertices])
        lo, hi = np.percentile(co, 1, 0), np.percentile(co, 99, 0)
        a, k, top = math.radians(38), .95 / max(hi - lo), 1.85
        x, y, z = (lo + hi) / 2 * k
        place(me, -x * math.cos(a) + y * math.sin(a), -x * math.sin(a) - y * math.cos(a), top - .33 - z, a, k)
    else:
        place(me, 0, 0, 0, math.radians(58 if u == "U17" else (24 if RACE == "necropolis" else 14) if u == "U07" and RACE != "human" else 18))  # clubs must not hide the face
        top = max((v.co.z for v in me.vertices if abs(v.co.x) < .16 and abs(v.co.y) < .3), default=1.85)
        if RACE == "human" and u == "U13":
            top = min(top, 1.8)  # the pole of his banner is no head
        if u in ("U04", "U06", "U07", "U09", "U10"):
            top = min(top, 1.95)  # tall hats and plumes may leave the picture
    # Painted dark ground behind the bust.
    back = Nodes("back")
    c = back.mix(back.ramp(back.noise(1.3, 7, .7), .38, .66), tuple(x * .05 + .003 for x in HAZE), tuple(x * .22 + .05 * y for x, y in zip(HAZE, SUN)))
    em = back("Emission", {"Color": c, "Strength": 1.0})
    back.t.links.new(em.outputs[0], back.out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 3, 1), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.name = "i_back"
    bpy.context.object.data.materials.append(back.m)
    look = (0, 0, top - .33)
    # a key from lower and more in front where hair or a wide brim would throw a hard shadow over the face
    low = (RACE, u) in (("necropolis", "U12"), ("elf", "U16"))
    area((-.7, -2.4, top) if low else (-1.6, -2.0, top + 1.1), look, 1.8 if low else .8, 95, (1, .9, .78))
    area((1.7, 1.4, top + .6), look, .6, 130, SUN)
    area((1.5, -2, top - .8), look, 2, 14, (.55, .7, 1))
    if u == "U17":
        look = (.06, 0, top - .33)  # the edge of the tall shield belongs to him
    camera((-.25, -3.4, top - (.85 if (RACE, u) == ("elf", "U16") else .12)), look, 122)  # hers looks up under the hat
    shot(f"unit_{u}", 400, 490)

# ---------- key picture ----------
if "key" not in PARTS:
    sys.exit()
for o in list(bpy.data.objects):
    if o not in getattr(posed, "clips", []):
        bpy.data.objects.remove(o)
hills = lambda x, y: (6 * noise.fractal(Vector((x * .012, y * .012, 3)), 1, 2, 5) + 1.2 * noise.noise(Vector((x * .06, y * .06, 9)))) * min(1, max(0, (y - 14) / 60)) + 26 * max(0, (y - 170) / 260) ** 1.3 * (.6 + noise.noise(Vector((x * .008, y * .004, 5))))
ridge = lambda x, y: 0 if y < 14 else -9 * min(1, (y - 14) / 22)       # we stand on a rise, the plain lies below


def fogged(mat, k=.0062):
    """Mixes the haze in by distance, warmer towards the light."""
    t = mat.node_tree
    out = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
    if not out.inputs[0].links or mat.get("fog"):
        return
    mat["fog"] = 1
    src = out.inputs[0].links[0].from_socket
    n = Nodes.__new__(Nodes)
    n.m, n.t = mat, t
    dist = n("CameraData").outputs["View Distance"]
    geo = n("NewGeometry")
    away = n("VectorMath", {0: geo.outputs["Incoming"], 1: (-SUNDIR.x, -SUNDIR.y, -SUNDIR.z)}, operation="DOT_PRODUCT").outputs["Value"]
    warm = n.math("POWER", n.math("MAXIMUM", away, 0.0), 7.0)
    low = n.ramp(n("SeparateXYZ", {0: geo.outputs["Position"]}).outputs[2], 16, -9, .55, 1.5)
    f = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", dist, -k, False), low, False)))
    col = n.mix(warm, HAZE, tuple(a * .75 + b * .3 for a, b in zip(SUN, HAZE)))
    mx = n("MixShader", {0: f})
    t.links.new(src, mx.inputs[1])
    t.links.new(n("Emission", {"Color": col, "Strength": 1.0}).outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])


def ground():
    n = Nodes("ground")
    a, b = {"human": ((.035, .05, .012), (.16, .14, .045)), "elf": ((.018, .045, .01), (.07, .13, .025)), "necropolis": ((.008, .008, .01), (.035, .033, .038))}[RACE]
    f = n.noise(.35, 9, .7)
    c = n.mix(n.ramp(f, .3, .7), a, b)
    mat = n.done(Base_Color=c, Roughness=.95, Normal=n.bump(n.noise(3, 9, .75), 1.0, .25))
    vs, fs, nx, ny = [], [], 220, 260
    for j in range(ny + 1):
        y = -8 + 520 * (j / ny) ** 2
        for i in range(nx + 1):
            x = (i / nx - .5) * (60 + y * 2.6)
            vs.append((x, y, hills(x, y) + ridge(x, y) + .12 * noise.noise(Vector((x * .8, y * .8, 0)))))
    for j in range(ny):
        for i in range(nx):
            p = j * (nx + 1) + i
            fs.append((p, p + 1, p + nx + 2, p + nx + 1))
    me = bpy.data.meshes.new("g")
    me.from_pydata(vs, [], fs)
    link(bpy.data.objects.new("i_g", me), mat, True)
    # Grass or dead stalks on the rise.
    vs, fs = [], []
    for _ in range(22000):
        x, y, a, k = random.uniform(-17, 17), random.uniform(-3.5, 15), random.uniform(0, 6.3), random.uniform(.35, .95) * (.45 if RACE == "necropolis" else 1)
        c, s = math.cos(a), math.sin(a)
        i = len(vs)
        vs += [(x + k * (p * c - q * s), y + k * (p * s + q * c), r * k) for p, q, r in ((-.02, 0, 0), (.02, 0, 0), (.012, .03, .22), (0, .1, .42))]
        fs += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    me = bpy.data.meshes.new("b")
    me.from_pydata(vs, [], fs)
    link(bpy.data.objects.new("i", me), plain(tuple(x * 1.3 for x in b), .8))


height = lambda x, y: hills(x, y) + ridge(x, y)
built = {}


def building(i, x, y, turn=0, size=1, sink=0):
    if i not in built:
        obs = load(f"{A}/{RACE}/buildings/{L}-B{i:02d}.glb")
        whole = next(o for o in obs if o.name.startswith("intact"))
        built[i] = (whole.data, whole.matrix_world.copy())
        for o in obs:
            bpy.data.objects.remove(o)
    ob = link(bpy.data.objects.new("i", built[i][0]))
    from mathutils import Matrix
    ob.matrix_world = Matrix.Translation((x, y, height(x, y) - sink)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(size, 4) @ built[i][1]


def tree_mesh(k):
    """Plain tree: conifer for Humans, broad crown for Elves, bare trunk for the dead."""
    rng = random.Random(k)
    before = set(bpy.data.objects)
    bark, leaves = wood(moss=.6), leafy()
    if RACE == "human":
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=.25, depth=2, location=(0, 0, 1)); bpy.context.object.data.materials.append(bark)
        for i in range(5):
            bpy.ops.mesh.primitive_cone_add(vertices=11, radius1=2.1 - i * .36, depth=2.5, location=(rng.uniform(-.1, .1), 0, 2.2 + i * 1.35)); bpy.context.object.data.materials.append(leafy((.008, .022, .008), (.03, .06, .018)))
    else:
        def limb(p, d, r, depth):
            q = p + d
            tube([(v.x * U, -v.y * U, v.z * U) for v in (p, p + d * .5 + Vector((rng.uniform(-.2, .2), 0, .1)), q)], bark if RACE == "elf" else stone(), r * U, [1, .8, .6], smooth=False)
            if depth:
                for _ in range(3):
                    limb(q, Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.25, .9))).normalized() * d.length * .68, r * .58, depth - 1)
            elif RACE == "elf":
                for _ in range(2):
                    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(.8, 1.5), location=q + Vector((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(-.2, .6))))
                    o = bpy.context.object
                    for v in o.data.vertices:
                        v.co *= 1 + .5 * noise.noise(v.co * 2.3 + Vector((k, 0, 0)))
                    o.data.materials.append(leaves)
        limb(Vector((0, 0, -.3)), Vector((.2, 0, 3.4)), .34, 3)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for o in new:
        o.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    ob = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    bpy.data.objects.remove(ob)
    return me


random.seed(4)
# Castle on its hill, to the right and far away.
cx, cy = 62, 165
hill0 = hills
hills = lambda x, y: hill0(x, y) + 20 * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 1500)
ground()
building(9, cx, cy, .3, 1.35, 1)
for a, k in ((-2.6, 7), (-1.75, 8), (-.9, 7), (.2, 8), (1.4, 7), (2.4, 8)):
    building(k, cx + 27 * math.cos(a), cy + 24 * math.sin(a), a, 1.15, 2)
building(5, cx - 2, cy - 27, .05, 1.2, 1)
for i in range(22):
    a = i / 22 * math.tau
    building(1, cx + 25 * math.cos(a), cy + 22 * math.sin(a), a + math.pi / 2, 1.5, 2)
for _ in range(7):
    building(random.choice([11, 12, 13]), random.uniform(-10, 40), random.uniform(80, 120), random.uniform(0, 6), 1)
trees = [tree_mesh(k) for k in range(3)]
for _ in range({"human": 420, "elf": 520, "necropolis": 150}[RACE]):
    y = random.uniform(34, 260)
    x = random.uniform(-.75, .75) * y
    if (x - cx) ** 2 + (y - cy) ** 2 > 36 ** 2:
        place(random.choice(trees), x, y, height(x, y), random.uniform(0, 6), random.uniform(.8, 1.5))
if RACE != "human":
    for x, y, k in ((-8.5, 9, 1.5), (9.5, 7, 1.7), (13, 13, 1.6), (-13, 14, 1.8)):
        place(random.choice(trees), x, y, -.2, random.uniform(0, 6), k)
# The host on the rise looks towards the castle; its nearest men stand to the right, away from the title.
kinds = [posed("U01", "sword_idle", .2, m), posed("U01", "idle", .5, m), posed("U02", "spear_idle", .3, m), posed("U02", "spear_idle", .7, m), posed("U03", "bow_idle", .4, m), posed("U05", "sword_idle", .5, m), posed("U05", "idle", .3, m)]
for x, y, k in ((1.3, 2.4, 6), (2.7, 3.1, 2), (3.9, 2.7, 0), (.2, 4.0, 4), (5.4, 3.6, 5), (2.0, 5.0, 3), (3.4, 5.3, 1), (4.8, 5.6, 2), (6.4, 5.4, 4), (.9, 6.4, 0), (7.6, 4.6, 3), (6.0, 7.5, 6)):
    place(kinds[k], x, y, 0, math.pi + random.uniform(-.35, .35))
for row in range(7):
    for i in range(26):
        x, y = -14 + i * 1.15 + random.uniform(-.25, .25), 24 + row * 1.7 + random.uniform(-.3, .3)
        place(kinds[random.randrange(7)], x, y, height(x, y), math.pi + random.uniform(-.2, .2))
# Banners.
pole, dye = wood(), cloth(tuple(c * .8 for c in TEAM), .5, .3)
for x, y, h in ((4.5, 3.9, 4.3), (-3.5, 9.5, 4.2)) + tuple((-12 + i * 5.2, 26 + (i % 2) * 6, 5.5) for i in range(6)):
    z = height(x, y)
    tube([(x * U, -y * U, z * U), (x * U, -y * U, (z + h) * U)], pole, 3.2, smooth=False)
    vs, fs = [], []
    for j in range(17):
        for i in range(25):
            v = j / 16
            u = i / 24 * (1 - .28 * (1 - abs(2 * v - 1)))
            vs.append((x + u * 1.7, y + .16 * math.sin(u * 7 + v * 1.4 + x) * u, z + h - .1 - v * 1.05 - .22 * u * u + (.0 if u < .95 or abs(v - .5) > .3 else 0)))
    for j in range(16):
        for i in range(24):
            p = j * 25 + i
            fs.append((p, p + 1, p + 26, p + 25))
    me = bpy.data.meshes.new("f")
    me.from_pydata(vs, [], fs)
    link(bpy.data.objects.new("i", me), dye, True)
for mat in bpy.data.materials:
    if mat.use_nodes and mat.users:
        fogged(mat)
# Sky.
w = bpy.data.worlds.new("sky")
bpy.context.scene.world = w
w.use_nodes = True
n = Nodes.__new__(Nodes)
n.m, n.t = None, w.node_tree
n.t.nodes.clear()
d = n("TexCoord").outputs["Generated"]
up = n("SeparateXYZ", {0: d}).outputs[2]
near = n.math("MAXIMUM", n("VectorMath", {0: d, 1: tuple(SUNDIR)}, operation="DOT_PRODUCT").outputs["Value"], 0.0)
zen = {"human": (.05, .09, .22), "elf": (.1, .22, .2), "necropolis": (.004, .007, .012)}[RACE]
sky = n.mix(n.ramp(up, .0, .38), HAZE, zen)
sky = n.mix(n.math("MULTIPLY", n.math("POWER", near, 5.0), .85), sky, tuple(a * .85 for a in SUN))
flat = n("Mapping", {"Vector": d, "Scale": (1.6, 1.6, 6.5)}).outputs[0]
cl = n.ramp(n("TexNoise", {"Vector": flat, "Scale": 2.1, "Detail": 9.0, "Roughness": .6, "Distortion": .5}).outputs["Fac"], .47, .68)
shade = n.mix(n.math("POWER", near, 3.0), tuple(x * .55 for x in HAZE), tuple(min(1.2, a * 1.25) for a in SUN))
sky = n.mix(n.math("MULTIPLY", cl, .8), sky, shade)
sky = n.mix(n.ramp(near, .9965, .9995), sky, tuple(a * {"human": 9, "elf": 5, "necropolis": 1.6}[RACE] for a in SUN))
bg = n("Background", {"Color": sky, "Strength": 1.0})
n.t.links.new(bg.outputs[0], n("OutputWorld").inputs[0])
sun({"human": 5, "elf": 4, "necropolis": 1.6}[RACE], 3, (SUNDIR.x, -SUNDIR.y, 0), SUN)
li = next(o for o in bpy.data.objects if o.type == "LIGHT")
li.rotation_euler = (-Vector((SUNDIR.x, SUNDIR.y, SUNDIR.z + .16))).to_track_quat("-Z", "Y").to_euler()
area((-7, -5, 7), (3, 4, 1), 6, 260, (.6, .72, 1) if RACE != "necropolis" else (.35, .3, .7))
camera((-.6, -3.6, 2.15), (1.3, 12, 2.35), 27)
bpy.context.scene.cycles.samples = 90
shot("key", 1920, 1080)
