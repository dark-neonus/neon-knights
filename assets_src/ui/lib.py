"""Modelling and rendering of interface pieces in Blender. Lengths are screen pixels at 1920x1080, x right, y down, z towards the viewer."""
import math, os, random, sys
import bpy
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UI = ROOT + "/game/ui"
sys.path.append(ROOT + "/assets_src/base")
from places import folder, place
U = 100.0   # pixels per Blender unit
_mats = {}


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for x in list(c):
            c.remove(x)


# ---------- materials ----------
class Nodes:
    """Short way to write shader graphs: n("ShaderNodeX", {"Input": value or socket}, attr=value) returns the node."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")
        self.co = self("TexCoord").outputs["Object"]

    def __call__(self, kind, inputs=None, **attrs):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            s = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                if isinstance(v, tuple) and len(v) == 3 and s.type == "RGBA":
                    v = (*v, 1)
                s.default_value = v
        return n

    def math(self, op, a, b=0.0, clamp=True):
        return self("Math", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]

    def ramp(self, fac, lo, hi, a=0.0, b=1.0):
        return self("MapRange", {"Value": fac, "From Min": lo, "From Max": hi, "To Min": a, "To Max": b}, interpolation_type="SMOOTHSTEP").outputs[0]

    def noise(self, scale, detail=4, rough=0.55, vec=None, distort=0.0):
        return self("TexNoise", {"Vector": vec or self.co, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distort}).outputs["Fac"]

    def scaled(self, x, y, z):
        return self("Mapping", {"Vector": self.co, "Scale": (x, y, z)}).outputs[0]

    def mix(self, f, a, b, blend="MIX"):
        n = self("Mix", {0: f}, data_type="RGBA", blend_type=blend)
        for s, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = (*v, 1) if len(v) == 3 else v
        return n.outputs[2]

    def edge(self, radius=0.03, amount=1.0):
        """1 on convex edges: difference between the rounded and the real normal, only where the surface is open."""
        b = self("Bevel", {"Radius": radius}, samples=6).outputs[0]
        g = self("NewGeometry").outputs["Normal"]
        d = self("VectorMath", {0: b, 1: g}, operation="DOT_PRODUCT").outputs["Value"]
        return self.ramp(self.math("SUBTRACT", 1.0, d), 0.01, 0.16 / amount)

    def dirt(self, distance=0.12):
        a = self("AmbientOcclusion", {"Distance": distance}, samples=8).outputs["AO"]
        return self.ramp(a, 0.95, 0.35)

    def bump(self, height, strength, dist=0.02, normal=None):
        i = {"Height": height, "Strength": strength, "Distance": dist}
        if normal:
            i["Normal"] = normal
        return self("Bump", i).outputs[0]

    def done(self, **i):
        b = self("BsdfPrincipled", {k.replace("_", " "): v for k, v in i.items()})
        self.t.links.new(b.outputs[0], self.out.inputs[0])
        return self.m


def material(f):
    """Caches materials by function and arguments."""
    def get(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in _mats:
            _mats[key] = f(Nodes(f.__name__), *a, **k)
        return _mats[key]
    return get


@material
def metal(n, dark=(.05, .052, .058), light=(.42, .42, .43), dirt=(.035, .018, .009), rough=.5, hammer=.35, rust=.5, wear=1.0):
    spots = n.noise(7, 8, .65)
    fine = n.noise(60, 4, .6)
    dents = n("TexVoronoi", {"Vector": n.co, "Scale": 4.5, "Smoothness": .8}, feature="SMOOTH_F1").outputs["Distance"]
    edge = n.math("MULTIPLY", n.edge(.035, wear), n.ramp(n.noise(11, 6, .7), .32, .55))
    c = n.mix(n.ramp(spots, .35, .7), dark, tuple(x * 1.9 for x in dark))
    c = n.mix(edge, c, light)
    cavity = n.dirt(.14)
    rusty = n.math("MULTIPLY", n.ramp(n.noise(3.2, 9, .72), .52, .68), rust)
    c = n.mix(rusty, c, (.17, .062, .022))
    c = n.mix(n.math("MULTIPLY", cavity, .85), c, dirt)
    scr = n.noise(30, 3, .5, n("Mapping", {"Vector": n.co, "Rotation": (0, 0, .6), "Scale": (.12, 5, 1)}).outputs[0])
    r = n.math("ADD", n.ramp(spots, .2, .8, rough - .14, rough + .16), n.math("MULTIPLY", rusty, .35))
    b = n.bump(dents, hammer, .05)
    b = n.bump(spots, .3, .02, b)
    b = n.bump(fine, .1, .01, b)
    b = n.bump(n.ramp(scr, .6, .72), .16, .006, b)
    return n.done(Base_Color=c, Metallic=n.math("SUBTRACT", 1.0, n.math("MAXIMUM", rusty, n.math("MULTIPLY", cavity, .6))), Roughness=r, Normal=b)


@material
def wood(n, a=(.055, .024, .011), b=(.21, .105, .047), along="x", moss=0.0, gloss=.55, worn=(.42, .27, .15)):
    s = {"x": (.5, 6, 6), "y": (6, .5, 6)}[along]
    warp = n.noise(1.4, 3)
    v = n("VectorMath", {0: n.scaled(*s), 1: n("CombineXYZ", {0: n.math("MULTIPLY", warp, 1.2), 1: n.math("MULTIPLY", warp, 1.2)}).outputs[0]}, operation="ADD").outputs[0]
    grain = n.noise(3, 9, .7, v, .6)
    fibre = n.noise(16, 4, .7, v)
    c = n.mix(n.ramp(grain, .33, .68), a, b)
    c = n.mix(n.math("MULTIPLY", n.ramp(fibre, .55, .3), .6), c, tuple(x * .35 for x in a))
    cracks = n.ramp(n.noise(2.2, 5, .6, v, 1.5), .415, .375)
    c = n.mix(cracks, c, (.008, .004, .002))
    c = n.mix(n.math("MULTIPLY", n.edge(.05), n.ramp(n.noise(6, 6, .7), .4, .6)), c, worn)
    c = n.mix(n.math("MULTIPLY", n.dirt(.25), .8), c, (.012, .007, .004))
    if moss:
        m = n.math("MULTIPLY", n.ramp(n.noise(3.4, 9, .75), .6 - moss * .2, .72 - moss * .2), 1.0)
        c = n.mix(m, c, n.mix(n.noise(40, 3), (.03, .06, .01), (.16, .24, .045)))
    h = n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", grain, .6), n.math("MULTIPLY", fibre, .3)), n.math("MULTIPLY", cracks, .6), False)
    nor = n.bump(h, .55, .04)
    if moss:
        nor = n.bump(n.math("MULTIPLY", m, n.noise(45, 3, .7)), .8, .05, nor)
    return n.done(Base_Color=c, Roughness=n.ramp(grain, .2, .8, gloss, gloss + .25), Normal=nor)


@material
def cloth(n, color=(.5, .5, .5), stain=.5, weave=1.0, thread=.01):
    wx = n("TexWave", {"Vector": n.co, "Scale": 9 * weave, "Distortion": .5}, bands_direction="X").outputs["Fac"]
    wy = n("TexWave", {"Vector": n.co, "Scale": 9 * weave, "Distortion": .5}, bands_direction="Y").outputs["Fac"]
    w = n.math("MULTIPLY", wx, wy)
    blot = n.noise(2.6, 8, .65)
    c = n.mix(n.math("MULTIPLY", n.ramp(blot, .45, .75), stain), color, tuple(x * .45 for x in color))
    c = n.mix(n.math("MULTIPLY", n.ramp(w, .5, .0), .22), c, tuple(x * .5 for x in color))
    c = n.mix(n.math("MULTIPLY", n.dirt(.3), .6), c, tuple(x * .2 for x in color))
    return n.done(Base_Color=c, Roughness=.95, Sheen_Weight=.25, Normal=n.bump(n.noise(5, 5), .25, .05, n.bump(w, .2, thread)))


@material
def parchment(n, color=(.6, .4, .18), dark=(.16, .07, .02)):
    big, small = n.noise(1.6, 8, .62), n.noise(14, 6, .7)
    c = n.mix(n.ramp(big, .4, .72), color, tuple(p * .55 + q * .45 for p, q in zip(color, dark)))
    c = n.mix(n.math("MULTIPLY", n.ramp(small, .5, .75), .4), c, dark)
    c = n.mix(n.math("MULTIPLY", n.edge(.16), .95), c, dark)
    return n.done(Base_Color=c, Roughness=.8, Normal=n.bump(small, .25, .02, n.bump(big, .6, .08)))


@material
def plain(n, color=(.5, .5, .5), rough=.5, metallic=0.0, emit=0.0):
    i = dict(Base_Color=color, Roughness=rough, Metallic=metallic, Normal=n.bump(n.noise(22, 5), .15, .02))
    if emit:
        i.update(Emission_Color=color, Emission_Strength=emit)
    return n.done(**i)


@material
def enamel(n, color=(.012, .05, .32)):
    chip = n.math("MULTIPLY", n.ramp(n.noise(5, 9, .75), .62, .66), 1.0)
    c = n.mix(n.ramp(n.noise(2.5, 5), .3, .7), color, tuple(x * .45 for x in color))
    c = n.mix(chip, c, (.09, .085, .08))
    c = n.mix(n.math("MULTIPLY", n.dirt(.1), .8), c, (.01, .008, .006))
    return n.done(Base_Color=c, Roughness=n.math("ADD", .28, n.math("MULTIPLY", chip, .3)), Normal=n.bump(chip, -.6, .02, n.bump(n.noise(9, 4), .12, .02)))


# ---------- shapes ----------
def link(ob, m=None, smooth=None):
    bpy.context.collection.objects.link(ob)
    if m:
        ob.data.materials.append(m)
    if smooth and ob.type == "MESH":
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def rough(points, amp=1.0, step=14, seed=0, closed=True):
    """Splits long edges and shakes the points a little, so no edge is ruled."""
    out = []
    pairs = zip(points, points[1:] + points[:1]) if closed else zip(points, points[1:])
    for a, b in pairs:
        k = max(1, int(math.dist(a, b) / step))
        for i in range(k):
            x, y = (a[j] + (b[j] - a[j]) * i / k for j in (0, 1))
            d = noise.noise_vector(Vector((x * .05 + seed * 7.3, y * .05, seed))) * 1.6
            out.append((x + d.x * amp, y + d.y * amp))
    return out if closed else out + [points[-1]]


def rect(x0, y0, x1, y1, cut=0):
    if not cut:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1), (x0, y1 - cut), (x0, y0 + cut)]


def oval(x, y, rx, ry=None, k=40, a0=0.0, a1=360.0):
    ry = ry or rx
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * i / k)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k)]


def turned(points, left):
    """The outline running to the left or to the right: openings must run against the outer edge, or their bevel grows outwards."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    return points if (area > 0) == left else points[::-1]


def plate(outlines, m, z=0.0, thick=8.0, bevel=2.5, round_=False):
    """Flat piece from one outline, or from an outline and its holes."""
    if isinstance(outlines[0][0], (int, float)):
        outlines = [outlines]
    if len(outlines) > 1:
        outlines = [turned(list(o), k == 0) for k, o in enumerate(outlines)]
    cu = bpy.data.curves.new("p", "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.bevel_depth, cu.bevel_resolution = bevel / U, 3
    cu.offset = -bevel / U
    cu.extrude = max(0.01, thick / 2 - bevel) / U
    for pts in outlines:
        s = cu.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, (x, y) in zip(s.points, pts):
            p.co = (x / U, -y / U, 0, 1)
        s.use_cyclic_u = True
    ob = link(bpy.data.objects.new("p", cu), m)
    ob.location.z = (z + thick / 2) / U
    return ob


def tube(points, m, radius=4.0, taper=None, closed=False, res=6, smooth=True):
    """Round bar through (x, y, z) points; taper gives a radius factor per point."""
    cu = bpy.data.curves.new("t", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius / U, res, True
    s = cu.splines.new("NURBS" if smooth else "POLY")
    s.points.add(len(points) - 1)
    for i, (p, q) in enumerate(zip(s.points, points)):
        p.co = (q[0] / U, -q[1] / U, (q[2] if len(q) > 2 else radius) / U, 1)
        p.radius = taper[i] if taper else 1
    if smooth:
        s.use_endpoint_u, s.order_u, s.resolution_u = True, 4, 5
    s.use_cyclic_u = closed
    return link(bpy.data.objects.new("t", cu), m)


def ball(x, y, z, r, m, flat=1.0, squash=(1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r / U, location=(x / U, -y / U, z / U))
    ob = bpy.context.object
    ob.scale = (squash[0], squash[1], flat)
    ob.data.materials.append(m)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def rivet(x, y, z, r, m):
    r *= random.uniform(.92, 1.08)
    return ball(x + random.uniform(-.6, .6), y + random.uniform(-.6, .6), z, r, m, .62)


def ring(x, y, z, r, w, m, k=64, squash=.8):
    ob = tube([(px, py, z) for px, py in oval(x, y, r, k=k)], m, w, closed=True)
    ob.data.splines[0].use_endpoint_u = False
    return ob


def sheet(x0, y0, x1, y1, m, height, outline=None, nx=90, ny=40, z=2.0, thick=1.2):
    """Cloth or paper: a fine grid lifted by height(u, v) in pixels, corners kept where outline(u, v) is true."""
    vs, idx, fs = [], {}, []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            if outline and not outline(u, v):
                continue
            idx[i, j] = len(vs)
            vs.append(((x0 + (x1 - x0) * u) / U, -(y0 + (y1 - y0) * v) / U, (z + height(u, v)) / U))
    for j in range(ny):
        for i in range(nx):
            q = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]
            if all(c in idx for c in q):
                fs.append([idx[c] for c in q])
    me = bpy.data.meshes.new("s")
    me.from_pydata(vs, [], fs)
    ob = link(bpy.data.objects.new("s", me), m, True)
    so = ob.modifiers.new("t", "SOLIDIFY")
    so.thickness = thick / U
    return ob


def text(s, x, y, size, m, font="Cinzel", depth=6.0, bevel=1.5, z=0.0, align="CENTER", width=None):
    cu = bpy.data.curves.new("f", "FONT")
    cu.body, cu.align_x, cu.align_y = s, align, "CENTER"
    cu.font = bpy.data.fonts.load(f"{UI}/kit/fonts/{font}.ttf", check_existing=True)
    cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = size / U, depth / 2 / U, bevel / U, 3
    ob = link(bpy.data.objects.new("f", cu), m)
    ob.location = (x / U, -y / U, (z + depth / 2) / U)
    return ob


# ---------- rendering ----------
def sun(energy=4.5, angle=8, direction=(-.55, .7, -1.0), color=(1, .93, .82)):
    li = bpy.data.lights.new("sun", "SUN")
    li.energy, li.angle, li.color = energy, math.radians(angle), color
    ob = link(bpy.data.objects.new("sun", li))
    ob.rotation_euler = Vector((-direction[0], -direction[1], direction[2])).to_track_quat("-Z", "Y").to_euler()
    return ob


def world(top=(1.5, 1.38, 1.2), low=(.05, .06, .09), strength=.75):
    """Reflections: a soft bright patch to the upper left, dark bands elsewhere, so metal gets contrast."""
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    new = t.nodes.new
    co, sep = new("ShaderNodeTexCoord"), new("ShaderNodeVectorMath")
    sep.operation = "DOT_PRODUCT"
    sep.inputs[1].default_value = Vector((-.5, .55, .67)).normalized()
    ns = new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.2
    add = new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = .7
    ramp = new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .45, (*low, 1)
    e[1].position, e[1].color = 1.25 / 1.3, (*top, 1)
    x = e.new(.72)
    x.color = (*(l + (h - l) * .16 for l, h in zip(low, top)), 1)
    bg, out = new("ShaderNodeBackground"), new("ShaderNodeOutputWorld")
    bg.inputs[1].default_value = strength
    ln = t.links.new
    ln(co.outputs["Generated"], sep.inputs[0]); ln(co.outputs["Generated"], ns.inputs["Vector"])
    ln(ns.outputs["Fac"], add.inputs[0]); ln(sep.outputs["Value"], add.inputs[2])
    ln(add.outputs[0], ramp.inputs[0]); ln(ramp.outputs[0], bg.inputs[0]); ln(bg.outputs[0], out.inputs[0])


def setup(samples=64, look="AgX - Medium High Contrast", exposure=0.0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "CUDA"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "CUDA"
    s.cycles.device = "GPU"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = samples, True, 5
    s.cycles.use_adaptive_sampling = True
    s.render.film_transparent = True
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.view_settings.view_transform, s.view_settings.look = "AgX", look
    s.view_settings.exposure = exposure


def shoot(path, w, h, scale=2.0, shadow=True, x0=0, y0=0):
    """Renders the rectangle (x0, y0, w, h) seen from straight above, with the cast shadow in the alpha."""
    s = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.type, cam.ortho_scale = "ORTHO", max(w, h) / U
    ob = link(bpy.data.objects.new("c", cam))
    ob.location = ((x0 + w / 2) / U, -(y0 + h / 2) / U, 20)
    s.camera = ob
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        bpy.context.object.is_shadow_catcher = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = round(w * scale), round(h * scale), 100
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------- the game's own models ----------


@material
def painted(n, atlas, bright=1.6):
    """Atlas colours of the game models; grey areas become metal."""
    t = n("TexImage", image=bpy.data.images.load(atlas, check_existing=True)).outputs["Color"]
    hsv = n("SeparateColor", {"Color": t}, mode="HSV").outputs
    met = n.ramp(hsv[1], .22, .1)
    c = n.mix(1.0, t, (bright,) * 3, "MULTIPLY")
    grime = n.noise(9, 7, .7)
    c = n.mix(n.math("MULTIPLY", n.ramp(grime, .45, .75), .55), c, (.03, .02, .012))
    c = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", n.edge(.02), met), .8), c, (.9, .9, .9))
    return n.done(Base_Color=c, Metallic=met, Roughness=n.math("SUBTRACT", .75, n.math("MULTIPLY", met, .42)), Normal=n.bump(grime, .25, .02))


def weapon(name, x, y, length, angle, z=30, fat=1.6, m=None, face=False):
    """Lays a weapon model flat, its grip end at the lower left when angle is 45. x, y is its middle."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=place(name, "glb"))
    obs = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in obs if o.type == "MESH")
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    if face:   # shields are wide along the other axis
        vs = [Vector((-v.y, v.x, v.z)) for v in vs]
    lo, hi = min(v.z for v in vs), max(v.z for v in vs)
    k = length / (hi - lo) / U
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    mid = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
    for v, p in zip(ob.data.vertices, vs):
        a, b = (p.z - (lo + hi) / 2) * k, (p.y - mid) * k * fat
        v.co = (x / U + a * c - b * s, -y / U + a * s + b * c, z / U + p.x * k * fat)
    ob.parent = None
    ob.matrix_world.identity()
    ob.data.materials.clear()
    ob.data.materials.append(m or painted(folder(name.replace("X", "H")) + "/atlas.png"))
    if ob.data.has_custom_normals:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    b = ob.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = 1.0 / U, 2, "ANGLE"
    ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    for o in obs:
        if o is not ob:
            bpy.data.objects.remove(o)
    return ob


def run(pieces, light=None):
    scale, out, *names = sys.argv[sys.argv.index("--") + 1:]
    for name in names or pieces:
        f, w, h, *rest = pieces[name]
        k = rest[0] if rest else 1.0       # some pieces need less than the common scale
        random.seed(1)
        reset(); setup(); world()
        light() if light else sun()
        f()
        shoot(f"{out}/{name}.png", w, h, float(scale) * k, not name.endswith("_mark"))
        print("DONE", name, flush=True)


# ---------- shared by the grown and the dead skins ----------
@material
def stone(n, a=(.022, .022, .027), b=(.085, .085, .1), glow=None):
    big, fine = n.noise(2.4, 9, .66), n.noise(24, 6, .7)
    crack = n("TexVoronoi", {"Vector": n("VectorMath", {0: n.co, 1: n("TexNoise", {"Vector": n.co, "Scale": 2.0, "Detail": 5.0}).outputs["Color"]}, operation="ADD").outputs[0], "Scale": 1.5}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    split = n.math("MULTIPLY", n.ramp(crack, .035, .008), n.ramp(big, .42, .55))
    c = n.mix(n.ramp(big, .3, .72), a, b)
    c = n.mix(n.math("MULTIPLY", n.edge(.05), n.ramp(fine, .3, .55)), c, (.3, .3, .33))
    c = n.mix(n.math("MAXIMUM", split, n.math("MULTIPLY", n.dirt(.2), .8)), c, (.004, .004, .005))
    nor = n.bump(n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", big, .5), n.math("MULTIPLY", fine, .25)), split, False), .7, .05)
    i = dict(Base_Color=c, Roughness=n.ramp(big, .3, .7, .45, .8), Normal=nor)
    if glow:
        i.update(Emission_Color=glow, Emission_Strength=n.math("MULTIPLY", split, .7, False))
    return n.done(**i)


@material
def bone(n, color=(.58, .47, .29), dark=(.13, .075, .03)):
    big, fine = n.noise(3, 8, .65), n.noise(28, 6, .7)
    c = n.mix(n.ramp(big, .42, .75), color, tuple(p * .55 + q * .45 for p, q in zip(color, dark)))
    c = n.mix(n.math("MULTIPLY", n.ramp(fine, .55, .72), .5), c, dark)
    c = n.mix(n.dirt(.22), c, (.03, .016, .008))
    return n.done(Base_Color=c, Roughness=.55, Subsurface_Weight=.08, Subsurface_Scale=.05, Normal=n.bump(fine, .3, .02, n.bump(big, .4, .05)))


@material
def leafy(n, a=(.03, .1, .012), b=(.19, .3, .04)):
    big = n.noise(3.5, 6, .6)
    c = n.mix(n.ramp(big, .3, .7), a, b)
    c = n.mix(n.math("MULTIPLY", n.dirt(.12), .6), c, (.008, .018, .004))
    return n.done(Base_Color=c, Roughness=.42, Normal=n.bump(n.noise(18, 4), .3, .02))


def leaf(x, y, angle, length, m, z=14, wide=.36, bend=5):
    """Leaf with a raised middle rib; angle in degrees, 0 to the right, 90 upwards."""
    c, s = math.cos(math.radians(angle)), -math.sin(math.radians(angle))
    vs, fs, k = [], [], 12
    for i in range(k + 1):
        t = i / k
        w = length * wide * math.sin(math.pi * t ** .75) ** .85 * (1 - .15 * t)
        lift = z + bend * math.sin(math.pi * t) - bend * .8 * t * t
        for j, h in ((-1, -2.2), (-.5, 1.2), (0, -.4), (.5, 1.2), (1, -2.2)):
            a, b = t * length, j * w * .5
            vs.append(((x + a * c - b * s) / U, -(y + a * s + b * c) / U, (lift + h * min(1, w / 6)) / U))
    for i in range(k):
        for j in range(4):
            p = i * 5 + j
            fs.append((p, p + 5, p + 6, p + 1))
    me = bpy.data.meshes.new("l")
    me.from_pydata(vs, [], fs)
    ob = link(bpy.data.objects.new("l", me), m, True)
    so = ob.modifiers.new("t", "SOLIDIFY")
    so.thickness = .9 / U
    ob.modifiers.new("s", "SUBSURF").render_levels = 1
    return ob


def vine(points, m, r=5, seed=0, wild=1.5, z=12, ends=.25):
    """Living branch through (x, y) points: knots, uneven thickness, thin tips."""
    pts = rough(points, wild, 12, seed, False)
    n = len(pts)
    taper = [(ends + (1 - ends) * min(1, min(i, n - 1 - i) / (n * .22))) * (1 + .22 * noise.noise(Vector((i * .55, seed, 1)))) for i in range(n)]
    return tube([(x, y, z + 3 * noise.noise(Vector((x * .03, y * .03, seed)))) for x, y in pts], m, r, taper, res=5)


def twist(points, m, r=4, seed=0, amp=6, z=12, turns=.05):
    """Two branches wound around each other."""
    dense = rough(points, 0, 9, seed, False)
    for k in (0, math.pi):
        out = []
        for i, (x, y) in enumerate(dense):
            q = dense[min(i + 1, len(dense) - 1)] if i < len(dense) - 1 else dense[i - 1]
            a = math.atan2(q[1] - y, q[0] - x)
            p = i * 9 * turns + k + seed
            out.append((x - math.sin(a) * math.cos(p) * amp, y + math.cos(a) * math.cos(p) * amp, z + math.sin(p) * amp * .7))
        tube(out, m, r, [.5 + .5 * min(1, min(i, len(out) - 1 - i) / 5) for i in range(len(out))], res=5)


def curl(x, y, r, a0, turns, m, w=2.2, z=14, way=1):
    """Spiral of thin metal wire."""
    k = int(20 * turns)
    pts = [(x + r * (1 - i / k * .82) * math.cos(a0 + way * i / 20 * math.tau), y + r * (1 - i / k * .82) * math.sin(a0 + way * i / 20 * math.tau), z) for i in range(k + 1)]
    tube(pts, m, w, [1 - .5 * i / k for i in range(k + 1)])
    ball(*pts[-1], w * 1.7, m)


def long_bone(x0, y0, x1, y1, r, m, z=14):
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    nx, ny = -dy / n, dx / n
    tube([(x0 + dx * t, y0 + dy * t, z) for t in (0, .12, .3, .5, .7, .88, 1)], m, r, [1.25, 1.05, .8, .74, .8, 1.05, 1.25])
    for ex, ey in ((x0, y0), (x1, y1)):
        for s in (-1, 1):
            ball(ex + nx * r * .75 * s, ey + ny * r * .75 * s, z, r * 1.05, m)


def spine(points, m, size=8, z=14):
    """Row of vertebrae along (x, y) points."""
    dense = rough(points, 0, size * 1.75, 0, False)
    for i, (x, y) in enumerate(dense[:-1]):
        q = dense[i + 1]
        a = math.atan2(q[1] - y, q[0] - x)
        c, s = math.cos(a), math.sin(a)
        f = lambda px, py: (x + px * c - py * s, y + px * s + py * c)
        k = size * random.uniform(.9, 1.08)
        plate([f(-k * .62, -k * .8), f(k * .62, -k * .62), f(k * .5, 0), f(k * .62, k * .62), f(-k * .62, k * .8), f(-k * .45, 0)], m, z - k * .6, k * 1.2, k * .26)
        for s_ in (-1, 1):
            tube([(*f(0, s_ * k * .5), z), (*f(-k * .35, s_ * k * 1.35), z - 2)], m, k * .27, [1, .45], smooth=False)
        ball(*f(0, 0), z + k * .55, k * .34, m)


def skull(x, y, r, m, z=10, glow=None):
    """Front view, joined from soft balls."""
    mb = bpy.data.metaballs.new("k")
    mb.resolution = mb.render_resolution = r / U / 11
    mb.threshold = .35
    def add(px, py, pz, rad, neg=False, sx=1, sy=1, sz=1):
        e = mb.elements.new(type="ELLIPSOID")
        e.co, e.radius, e.use_negative = (px * r / U, -py * r / U, pz * r / U), rad * r / U * 1.35, neg
        e.size_x, e.size_y, e.size_z = sx, sy, sz
    add(0, -.28, .3, .95, sy=.95)
    add(-.45, .22, .5, .36); add(.45, .22, .5, .36)
    add(0, .3, .5, .46, sy=1.1)
    add(0, .78, .42, .42, sx=1.05, sy=.62)
    for s in (-1, 1):
        add(.36 * s, .04, 1.14, .36, True)
    add(0, .4, 1.1, .2, True, sy=1.25)
    ob = bpy.data.objects.new("k", mb)
    link(ob)
    ob.location = (x / U, -y / U, z / U)
    mb.materials.append(m)
    for i in range(-2, 3):   # teeth
        plate(rect(x + i * r * .15 - r * .06, y + r * .62, x + i * r * .15 + r * .06, y + r * .84, 1), m, z + r * .72, r * .16, r * .04)
    # Sockets and nose lie on the surface, wherever the balls have put it.
    def top(px, py):
        hit = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(((x + px * r) / U, -(y + py * r) / U, 15)), Vector((0, 0, -1)))
        return hit[1].z * U if hit[0] else z + r
    hollow = plain((.006, .004, .003), .95)
    spots = [(s, top(.38 * s, .04)) for s in (-1, 1)]
    nose = top(0, .4)
    for s, h in spots:
        ball(x + .38 * s * r, y + .04 * r, h, r * .235, hollow, .25, (1.08, 1))
        if glow:
            ball(x + .38 * s * r, y + .06 * r, h + r * .06, r * .115, plain(glow, .4, 0, 1.6), .5)
    plate([(x, y + .27 * r), (x + .11 * r, y + .47 * r), (x + .02 * r, y + .44 * r), (x - .02 * r, y + .44 * r), (x - .11 * r, y + .47 * r)], hollow, nose, r * .05, r * .01)


def surface(x, y, other=0.0):
    """Height of what lies at this place, in pixels."""
    hit = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x / U, -y / U, 15)), Vector((0, 0, -1)))
    return hit[1].z * U if hit[0] else other


def grim_skull(x, y, r, m, z=10, glow=None):
    """An old skull that looks out from under its brows: slanting sockets, hollow cheeks, long teeth."""
    mb = bpy.data.metaballs.new("g")
    mb.resolution = mb.render_resolution = r / U / 16
    mb.threshold = .35
    def add(px, py, pz, rad, neg=False, sx=1, sy=1, sz=1):
        e = mb.elements.new(type="ELLIPSOID")
        e.co, e.radius, e.use_negative = (px * r / U, -py * r / U, pz * r / U), rad * r / U * 1.35, neg
        e.size_x, e.size_y, e.size_z = sx, sy, sz
    add(0, -.42, .25, .86, sy=.98)
    add(0, -.1, .45, .6)
    add(0, .42, .5, .44, sy=1.15)
    add(0, .86, .36, .34, sx=1.15, sy=.7)
    for s in (-1, 1):
        add(.34 * s, -.1, .92, .2, sx=1.5, sy=.5)     # brow
        add(.52 * s, .26, .52, .27, sx=1.1, sy=.7)    # cheekbone
        add(.44 * s, .62, .62, .24, True)             # hollow cheek
        add(.34 * s, .12, 1.14, .3, True, sx=1.1)     # socket
        add(.74 * s, -.1, .5, .22, True)              # temple
    ob = bpy.data.objects.new("g", mb)
    link(ob)
    ob.location = (x / U, -y / U, z / U)
    mb.materials.append(m)
    dark = plain((.006, .004, .004), .95)
    for s in (-1, 1):
        pts = [(.09, .2), (.14, .04), (.34, -.06), (.56, -.1), (.62, .06), (.5, .25), (.26, .32)]
        h = surface(x + .36 * s * r, y + .1 * r, z + r)
        plate([(x + s * px * r, y + py * r) for px, py in pts], dark, h - r * .02, r * .07, r * .02)
        if glow:
            ball(x + .33 * s * r, y + .12 * r, h + r * .05, r * .062, plain(glow, .4, 0, 3.0), .5)
    h = surface(x, y + .44 * r, z + r)
    plate([(x, y + .3 * r), (x + .12 * r, y + .52 * r), (x + .03 * r, y + .5 * r), (x, y + .44 * r), (x - .03 * r, y + .5 * r), (x - .12 * r, y + .52 * r)], dark, h - r * .02, r * .06, r * .01)
    h = surface(x, y + .8 * r, z + r * .7)
    plate([(x + px * r, y + py * r) for px, py in [(-.4, .66), (.4, .66), (.34, .98), (-.34, .98)]], dark, h - r * .06, r * .1, r * .02)
    for row, (top, low) in enumerate(((.66, .84), (.85, 1.0))):
        for i in range(-3, 4):
            w = r * (.052 if abs(i) < 3 else .04); cx = x + i * r * .108; drop = (.02 if abs(i) == 2 and not row else 0) * r
            plate([(cx - w, y + top * r), (cx + w, y + top * r), (cx + w * .7, y + low * r + drop), (cx - w * .7, y + low * r + drop)], m, h - r * .03 - abs(i) * r * .03, r * .14, r * .02)
    crack = [(.12, -1.2), (.06, -.98), (.17, -.82), (.1, -.62), (.2, -.5), (.16, -.34)]
    tube([(x + px * r, y + py * r, surface(x + px * r, y + py * r, z) + .2) for px, py in crack], dark, r * .018, [1, 1, 1.3, 1, .7, .2], smooth=False)
