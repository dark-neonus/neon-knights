"""Figures of the skill cards, from the game's own models; skills.py paints the rest around them.
blender -b -P card_scenes.py -- <out dir> <name>...   (all if no name)"""
import os, sys
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
OUT, *ONLY = sys.argv[sys.argv.index("--") + 1:]
A = f"{ROOT}/game/assets"
RACE = {"H": "human", "E": "elf", "N": "necropolis"}
TINT = {"H": (.03, .10, .5), "E": (.03, .28, .08), "N": (.16, .03, .3)}

def cloth_mat(L):
    n = Nodes("s" + L); t = n("TexImage", image=bpy.data.images.load(f"{A}/{RACE[L]}/units/atlas.png", check_existing=True)); t.image.alpha_mode = "CHANNEL_PACKED"
    marks = n("SeparateXYZ", {0: n("UVMap", uv_map="UVMap.001").outputs[0]}).outputs; k = n.math("MAXIMUM", marks[0], n.math("DIVIDE", n.math("SUBTRACT", 1.0, t.outputs["Alpha"]), .8))
    hsv = n("SeparateColor", {"Color": t.outputs["Color"]}, mode="HSV").outputs; lum = n("RGBToBW", {0: t.outputs["Color"]}).outputs[0]
    dyed = n.mix(1.0, (*TINT[L],), n("CombineXYZ", {i: n.math("MULTIPLY_ADD", lum, 1.5) for i in range(3)}).outputs[0], "MULTIPLY"); c = n.mix(k, t.outputs["Color"], dyed)
    met = n.math("MULTIPLY", n.ramp(hsv[1], .2, .1), n.math("SUBTRACT", 1.0, k)); g = n.noise(14, 7, .7)
    return n.done(Base_Color=c, Metallic=n.math("MULTIPLY", met, .85), Roughness=n.math("SUBTRACT", .75, n.math("MULTIPLY", met, .42)), Normal=n.bump(g, .3, .01))
def glow_mat(c, rim=1.5, core=.12):
    """Made of light: bright at its edges."""
    n = Nodes("g"); f = n("LayerWeight", {"Blend": .45}).outputs["Facing"]; return n.done(Base_Color=tuple(x * .25 for x in c), Roughness=.6, Emission_Color=c, Emission_Strength=n.math("MULTIPLY_ADD", n.math("POWER", f, 1.6), rim) if core == 0 else n.math("ADD", n.math("MULTIPLY", n.math("POWER", f, 1.6), rim), core))
def flat(c, rough=.6, metal=0., emit=0.):
    n = Nodes("f"); g = n.noise(9, 6, .65); return n.done(Base_Color=n.mix(n.ramp(g, .35, .7), tuple(x * .45 for x in c), c), Roughness=rough, Metallic=metal, Normal=n.bump(g, .5, .03), Emission_Color=c, Emission_Strength=emit)
def load(p):
    b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
def unit(who, clip, at, m=None, x=0, y=0, z=0, turn=0, k=1., tilt=0, roll=0):
    """who: H-U12. Faces the camera at turn 0."""
    L = who[0]; mark = "clips" + L
    if mark not in bpy.data.collections: load(f"{A}/{RACE[L]}/units/clips.glb"); bpy.data.collections.new(mark)
    obs = load(f"{A}/{RACE[L]}/units/{who}.glb"); arm = next(o for o in obs if o.type == "ARMATURE"); body = next(o for o in obs if o.type == "MESH" and o.name.startswith("LOD0"))
    own = f"{who[2:].lower()}_{clip}"; names = [a.name for a in bpy.data.actions]; clip = own if any(q.startswith(own) for q in names) else clip
    act = next((a for a in bpy.data.actions if a.name == clip or a.name.startswith(clip + "_Arm") or a.name.startswith(clip + ".")), None) or next(a for a in bpy.data.actions if a.name.startswith(clip))
    arm.animation_data_create().action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    a, b = act.frame_range; bpy.context.scene.frame_set(round(a + (b - a) * at)); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg); me.transform(ev.matrix_world)
    me.materials.clear(); me.materials.append(m or cloth_mat(L))
    for o in obs: bpy.data.objects.remove(o)
    o = link(bpy.data.objects.new("u", me)); o.location = (x, y, z); o.scale = (k,) * 3; o.rotation_euler = (math.radians(tilt), math.radians(roll), math.radians(turn)); return o
def thing(path, m=None, x=0, y=0, z=0, rot=(0, 0, 0), size=1., spin=0):
    """A weapon or prop, its longest side made `size` long, its middle at the place."""
    obs = load(path); mesh = [o for o in obs if o.type == "MESH"]; o = next((q for q in mesh if q.name.startswith("LOD0")), mesh[0]); me = o.data.copy(); me.transform(o.matrix_world)
    lo, hi = [Vector([f(v.co[i] for v in me.vertices) for i in range(3)]) for f in (min, max)]; k = size / max(hi - lo); me.transform(Matrix.Rotation(math.radians(spin), 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation(-(lo + hi) / 2))
    if m: me.materials.clear(); me.materials.append(m)
    for q in obs: bpy.data.objects.remove(q)
    o = link(bpy.data.objects.new("t", me)); o.location = (x, y, z); o.rotation_euler = [math.radians(a) for a in rot]; return o
def weapon3(w, m=None, **k): return thing(f"{A}/{RACE[w[0]]}/arms/{w}.glb", m or cloth_mat(w[0]), **k)
def tube3(p, m, r0, r1=0., res=8):
    c = bpy.data.curves.new("c", "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1.; c.bevel_resolution = res // 3; s = c.splines.new("NURBS"); s.points.add(len(p) - 1); s.use_endpoint_u = True; s.order_u = 3
    for i, q in enumerate(p): s.points[i].co = (*q, 1); s.points[i].radius = r0 + (r1 - r0) * i / max(1, len(p) - 1)
    c.materials.append(m); return link(bpy.data.objects.new("c", c))
def crystal(x, y, z, h, r, lean, m):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=r * .72, depth=h * .7, location=(0, 0, h * .35)); a = bpy.context.object; bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r * .72, radius2=0, depth=h * .3, location=(0, 0, h * .85)); b = bpy.context.object
    e = bpy.data.objects.new("e", None); link(e)
    for o in (a, b): o.data.materials.append(m); o.parent = e
    e.location = (x, y, z); e.rotation_euler = (lean[1], lean[0], x * 7)
def camera(at, to, lens=50):
    c = bpy.data.cameras.new("c"); c.lens = lens; o = link(bpy.data.objects.new("c", c)); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = o
def lamp(at, to, size, power, c):
    l = bpy.data.lights.new("a", "AREA"); l.size, l.energy, l.color = size, power, c; o = link(bpy.data.objects.new("a", l)); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
def light(c, z=1., key=(1, .93, .85), power=1.):
    """One light from the upper left, and the colour of the branch from behind."""
    lamp((-2.6, -2.6, z + 2.6), (0, 0, z), 1.2, 420 * power, key); lamp((2.4, 2.6, z + 1.4), (0, 0, z), 1.6, 620, c); lamp((-2.6, 2.4, z), (0, 0, z), 1.2, 260, c); lamp((0, -1.2, z - 2.4), (0, 0, z), 2., 40, c)
def feathers(m, z=1.45, y=.18, k=1., lift=.55):
    """Two great wings of three layers."""
    for s in (-1, 1):
        for layer, (n, l0) in enumerate(((17, 1.), (14, .62), (11, .36))):
            for i in range(n):
                u = (i + .5) / n; px = .08 + 1.75 * u; pz = z + lift * 1.5 * math.sin(u * 2.1); a = math.radians(-100 + 92 * u ** 1.3); l = (.75 + 1.05 * u) * l0
                p = [(px * k * s, y + .02 * layer, pz * 1.)] ; out = []; w = .085 * (1.25 if layer else 1)
                for t in (0, .3, .6, .85, 1):
                    c = Vector((math.cos(a) * l * t, 0, math.sin(a) * l * t - .12 * t * t)); q = w * (1 - t ** 5) + .004; d = Vector((-math.sin(a), 0, math.cos(a))) * q; out.append((c - d, c + d))
                v = [Vector((px, 0, 0)) + b for b, _ in out] + [Vector((px, 0, 0)) + b for _, b in out]; me = bpy.data.meshes.new("w"); g = len(out)
                me.from_pydata([(s * q.x * k, y - .03 * layer + .012 * i, pz + q.z * k) for q in v], [], [(j, j + 1, g + j + 1, g + j) for j in range(g - 1)]); me.materials.append(m); o = link(bpy.data.objects.new("w", me)); o.modifiers.new("s", "SOLIDIFY").thickness = .012
RED, FIRE, ICE, BOLT, WILD, VIO, SOUL = (1, .16, .07), (1, .36, .06), (.35, .7, 1), (.35, .5, 1), (.35, 1, .22), (.5, .2, 1), (.2, 1, .45)

def steel(): weapon3("H-W01", rot=(0, 38, 0), size=2.6, z=1, spin=90); light(RED, power=1.3); camera((0, -5, 1), (0, 0, 1), 62)
def thirst(): unit("N-U12", "count_claw", .45, turn=8); light(RED, 1.6, (1, .7, .6)); camera((.1, -2.6, 1.75), (0, 0, 1.62), 62)
def execute(): unit("H-U06", "great_over", .28, turn=-28); light(RED); camera((0, -4.6, .5), (0, 0, 1.45), 50)
def leap(): unit("H-U12", "attack_overhead", .30, turn=-35, z=.9, tilt=12); light(RED, 1.8); camera((.4, -4.6, .5), (0, 0, 1.75), 46)
def split(): weapon3("H-W07", rot=(0, 18, 14), size=2.4, z=1.55, x=.1); light(FIRE); camera((0, -4.6, 1.9), (0, 0, 1.05), 50)
def giant():
    unit("H-U07", "maul_slash", .25, turn=-12, k=1.7)
    for i, x in enumerate((-1.75, -1.15, 1.2, 1.8, .55)): unit("H-U01", ["run", "attack_overhead", "run", "attack_slash", "hit_front"][i], .3, x=x, y=-.9 + .2 * (i % 2), turn=180 - x * 30, k=.55)
    light(RED, 2.2); camera((0, -6.2, .35), (0, 0, 1.7), 42)
def banner():
    thing(f"{A}/shared/units/X-P00.glb", cloth_mat("H"), x=.25, z=1.9, size=3.6); g = glow_mat((1, .5, .2), 1.6, .10)
    for x, y in ((-1.05, .5), (1.25, .7), (-.35, .9)): unit("H-U05", "sword_idle", .3, g, x=x, y=y, turn=-x * 12)
    light(RED, 1.8); camera((0, -6., 1.2), (.05, 0, 1.75), 50)
def ember(): unit("H-U09", "cast_raise", .55, turn=-10); light(FIRE, 1.8, (1, .6, .3)); camera((0, -4.2, 1.1), (0, 0, 1.65), 52)
def brand(): weapon3("H-W01", rot=(0, 0, 14), size=2.6, z=1, spin=90); light(FIRE, 1, (1, .75, .5)); camera((0, -5, 1), (0, 0, 1), 62)
def phoenix():
    m = flat((1, .38, .05), .4, .3, 1.1); feathers(m, .75, .1, 1.05, .8); g = flat((1, .6, .15), .4, .3, .8)
    tube3([(0, 0, .1), (0, -.1, .5), (0, -.12, 1.0), (.02, -.15, 1.35), (.1, -.3, 1.62)], g, .24, .1); tube3([(.1, -.3, 1.6), (.2, -.42, 1.62), (.36, -.55, 1.5)], flat((1, .85, .5)), .10, .0)
    for i in range(5): tube3([(0, 0, .3), ((i - 2) * .18, .05, -.2), ((i - 2) * .34, .0, -.95 + abs(i - 2) * .12)], m, .09, .02)
    light(FIRE); camera((0, -6.4, .7), (0, 0, .78), 58)
def lightning(): unit("H-U05", "hit_back", .4, turn=160, tilt=0, x=.15); light(BOLT, 1.2, (.6, .75, 1), 1.2); camera((0, -5., .8), (0, 0, 1.25), 50)
def nova():
    m = flat((.45, .72, .95), .12, 0, .10); unit("H-U01", "attack_overhead", .3, m, turn=-14); r = random.Random(4)
    for i in range(22): a = i * .9; d = .55 + r.random() * .75; crystal(math.cos(a) * d, math.sin(a) * d * .8, 0, .5 + r.random() * .9, .10 + r.random() * .09, (math.cos(a) * .5, -math.sin(a) * .5), m)
    light(ICE, 1.2, (.85, .95, 1)); camera((0, -4.7, 1.2), (0, 0, .98), 48)
def rain():
    thing(f"{A}/human/buildings/H-B04.glb" if os.path.exists(f"{A}/human/buildings/H-B04.glb") else f"{A}/human/buildings/H-B01.glb", flat((.10, .08, .08), .9), x=.7, z=.65, size=2.2, rot=(0, 0, 25)); light(FIRE, 1.2, (1, .5, .2)); camera((0, -5.4, .4), (0, 0, 1.25), 48)
def tornado():
    d = flat((.10, .09, .10), .7)
    for x, z, t, r in ((-1., 1.9, 40, 70), (1.05, 1.35, 200, -60), (.75, 2.45, 120, 130), (-.8, .75, 300, -30)): unit("H-U01", "death_thrown", .25, d, x=x, z=z - .4, y=-.4, turn=t, roll=r, k=.42)
    light((.9, .7, .5), 1.4); camera((0, -5.4, 1.3), (0, 0, 1.4), 48)
def voice(): unit("E-U10", "cast_raise", .6, turn=-20); light(WILD, 1.6); camera((0, -4.3, 1.1), (0, 0, 1.6), 52)
def well():
    s = flat((.30, .30, .27), .85); w = flat((.1, .4, 1), .1, 0, 3.); r = random.Random(3)
    for row in range(4):
        for i in range(14): a = (i + row * .5) * math.tau / 14; bpy.ops.mesh.primitive_cube_add(size=1, location=(math.cos(a), math.sin(a), .14 + row * .27), rotation=(0, 0, a)); o = bpy.context.object; o.scale = (.30, .40 + r.random() * .03, .25); o.data.materials.append(s); b = o.modifiers.new("b", "BEVEL"); b.width = .035; b.segments = 2
    bpy.ops.mesh.primitive_cylinder_add(radius=.9, depth=.05, location=(0, 0, .95)); bpy.context.object.data.materials.append(w); r = random.Random(8)
    for i in range(9): a = i * .72; tube3([(math.cos(a) * 1.15, math.sin(a) * 1.15, 0), (math.cos(a + .2) * 1.2, math.sin(a + .2) * 1.2, .5), (math.cos(a + .1) * 1.1, math.sin(a + .1) * 1.1, .9 + r.random() * .3)], flat((.10, .25, .05)), .05, .02)
    l = bpy.data.lights.new("p", "POINT"); l.energy = 160; l.color = (.2, .55, 1); o = link(bpy.data.objects.new("p", l)); o.location = (0, 0, 1.5); light(WILD, .6); camera((0, -4.2, 3.0), (0, 0, .68), 50)
def archers():
    g = glow_mat((.45, 1, .5), 2.2, .16)
    for x, y in ((-1.15, .8), (1.05, .6), (-.1, -.3)): unit("E-U03", "bow_high", .45, g, x=x, y=y, turn=-32)
    light(WILD, 1.4); camera((0, -5.2, .7), (0, 0, 1.25), 48)
def mire():
    unit("H-U05", "cast_raise", .5, z=-1.02, turn=-16); m = flat((.045, .055, .015), .10); bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=9); o = bpy.context.object; o.data.materials.append(m); t = bpy.data.textures.new("t", "CLOUDS"); t.noise_scale = .5; d = o.modifiers.new("d", "DISPLACE"); d.texture = t; d.strength = .12
    for x, y, r in ((-.8, -.7, .16), (.75, -.9, .11), (.95, -.3, .2), (-1.1, .1, .12)): ball3(x, y, .02, r, flat((.10, .15, .03), .1))
    light(WILD, .9); camera((0, -4.2, 1.9), (0, 0, .52), 50)
def ball3(x, y, z, r, m): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=32, ring_count=16); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def thorns():
    m = flat((.13, .20, .05), .6); q = flat((.42, .36, .16), .4); r = random.Random(12)
    for i in range(9):
        x = -1.7 + i * .42; a = r.random() * 6; p = [(x + math.sin(a + t * 4.5) * (.15 + .4 * t), -.2 + math.cos(a + t * 4.5) * .35, -.2 + 2.6 * math.sin(t * 1.9) * (.75 + .25 * math.sin(i * 2.1))) for t in [k / 9 for k in range(10)]]; tube3(p, m, .15, .035)
        for k in range(1, 9):
            for s in (0, 1): b = r.random() * 6.28; c = Vector(p[k]).lerp(Vector(p[k + 1]) if k < 9 else Vector(p[k]), s * .5); d = Vector((math.cos(b), -abs(math.sin(b)) * .6, .35)).normalized() * .36; tube3([c, c + d * .5, c + d], q, .055, 0)
    unit("H-U01", "hit_front", .4, flat((.03, .03, .035)), y=1.1, x=.35, turn=20); light(WILD, 1.2); camera((0, -4.8, .9), (0, 0, 1.12), 50)
def charge():
    g = glow_mat((.45, .9, 1), 2., .14)
    for x, y, a in ((-.95, 1.8, .2), (1.25, 1.3, .55), (0, -.4, .0)): unit("H-U08", "ride_run", a, g, x=x, y=y, turn=28)
    light(WILD, 1.6); camera((0, -6., .7), (.05, 0, 1.35), 46)
def guardian(): unit("E-U06", "fist_both", .3, turn=-14, k=1.35); unit("E-U01", "idle", .3, x=1.25, y=-.5, k=.5, turn=150); light(WILD, 1.9); camera((0, -5.4, .5), (0, 0, 1.42), 46)
def evade(): unit("N-U12", "count_run", .35, turn=62, x=.35); light(VIO, 1.3); camera((0, -4.8, 1.1), (0, 0, 1.1), 50)
def stab(): weapon3("N-W01" if os.path.exists(f"{A}/necropolis/arms/N-W01.glb") else "H-W01", rot=(0, 205, 0), size=2.4, z=1.2, x=.1, spin=90); light(VIO, power=1.3); camera((0, -5, 1), (0, 0, 1), 62)
def blink(): unit("E-U12", "run", .3, turn=52, x=.3); light(VIO, 1.3); camera((0, -4.8, 1.), (0, 0, 1.12), 50)
def drain(): unit("N-U09", "cast_sweep", .5, turn=12); light((1, .08, .14), 1.7); camera((0, -4.2, 1.2), (0, 0, 1.5), 50)
def mirror():
    g = glow_mat((.55, .25, 1), 1.8, .10)
    for x, y, a in ((-1.0, .8, 14), (1.0, .8, -14)): unit("H-U12", "sword_idle", .3, g, x=x, y=y, turn=a)
    unit("H-U12", "sword_idle", .3); light(VIO, 1.4); camera((0, -5., 1.3), (0, 0, 1.28), 50)
def fog():
    d = flat((.012, .010, .02), .8)
    for x, y, a in ((-.95, .9, .1), (.1, -.3, .4), (1.1, 1.3, .7)): unit("H-U02", "spear_idle", a, d, x=x, y=y, turn=-x * 20)
    lamp((0, 3, 3), (0, 0, 1), 3, 900, (.6, .4, 1)); camera((0, -5.2, 1.1), (0, 0, 1.3), 48)
def raising():
    unit("N-U01", "attack_overhead", .3, z=-.62, turn=-10); unit("N-U01", "cast_raise", .55, x=-1.15, y=1.1, z=-.8, turn=20); unit("N-U01", "attack_slash", .3, x=1.15, y=.9, z=-.7, turn=-25); m = flat((.055, .04, .035), .95); r = random.Random(6)
    for i in range(60): a = r.random() * 6.28; d = .36 + r.random() * 1.3; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.04 + r.random() * .10, location=(math.cos(a) * d, math.sin(a) * d * .8 - .1, .02), rotation=(a, d, 0)); bpy.context.object.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=9); bpy.context.object.data.materials.append(m); light(SOUL, 1.6, power=1.6); camera((0, -3.9, .75), (0, 0, .72), 52)
def wings(): feathers(flat((.92, .86, .72), .6, 0, .05), 1.5, .25, 1.1, .6); unit("H-U12", "ghost_wail" if False else "idle", .3, turn=0); light((1, .75, .35), 1.8, power=1.4); camera((0, -7.2, 1.2), (0, 0, 1.55), 52)
def heal(): unit("H-U12", "cast_raise", .55, turn=0); light((1, .8, .4), 1.8, power=1.3); camera((0, -4.4, 1.1), (0, 0, 1.55), 52)
def haste(): unit("H-U12", "run", .3, turn=68, x=.25); light((.55, .8, 1), 1.6, power=1.3); camera((0, -4.8, 1.), (0, 0, 1.12), 50)

ALL = [steel, thirst, execute, leap, split, giant, banner, ember, brand, phoenix, lightning, nova, rain, tornado, voice, well, archers, mire, thorns, charge, guardian, evade, stab, blink, drain, mirror, fog, raising, wings, heal, haste]
for f in ALL:
    if ONLY and f.__name__ not in ONLY or not ONLY and os.path.exists(f"{OUT}/{f.__name__}.png"): continue
    try:
        reset(); setup(40); world(strength=.22); f(); s = bpy.context.scene; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = 512; s.render.resolution_percentage = 100
        s.render.filepath = f"{OUT}/{f.__name__}.png"; bpy.ops.render.render(write_still=True); print("DONE", f.__name__, flush=True)
    except Exception as e: print("BAD", f.__name__, repr(e), flush=True)
