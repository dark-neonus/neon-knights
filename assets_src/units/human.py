"""Builds unit models. Run: tools/blender/blender -b --python-exit-code 1 -P assets_src/units/human.py -- <out dir>"""
import json, os, sys
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base")]
import bpy
import atlas, shapes as S
from gltf import GlbWriter, Gltf
from forms import FORMS, shade
from rig import BASE, IDX, OUTFIT, Rig, add_skeleton, animate, write_clips, BONES

OUT = sys.argv[sys.argv.index("--") + 1]
SHARED = os.path.normpath(OUT + "/../../shared/units")  # arrows and flags belong to nobody
PARTS = OUTFIT + "Exports/glTF (Godot-Unreal)/Modular Parts/"
rig = Rig()
TORSO = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "clavicle_l", "clavicle_r"]
HEAD = np.array([0, 1.70, -0.01])


def decimate(p, target):
    """Collapses a piece to about `target` triangles, keeping UVs, weights and tint."""
    if len(p["f"]) <= target:
        return p
    q = np.round(p["v"], 5)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.ravel()
    f = inv[p["f"]]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    first = np.zeros(len(uniq), int)
    first[inv] = np.arange(len(inv))
    me = bpy.data.meshes.new("t")
    me.from_pydata(uniq.tolist(), [], f[ok].tolist())
    me.uv_layers.new(name="uv").data.foreach_set("uv", p["uv"][ok].reshape(-1))
    me.validate()  # drops duplicate faces, which make the modifier give up
    ob = bpy.data.objects.new("t", me)
    bpy.context.collection.objects.link(ob)
    # The team tint travels as an extra vertex group so mixed pieces keep it.
    vt = np.zeros(len(uniq))
    np.maximum.at(vt, f[ok].ravel(), np.repeat(p["tint"][ok] / 3, 3))  # a group holds 0 to 1, tints go to 3 (glow, fire)
    w = np.c_[p["w"][first], vt]
    for b in np.flatnonzero(w.any(0)):
        g = ob.vertex_groups.new(name=str(b))
        for i in np.flatnonzero(w[:, b] > 1e-3):
            g.add([int(i)], float(w[i, b]), "REPLACE")
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = target / len(me.polygons), True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    r = ev.to_mesh()
    v = np.array([x.co for x in r.vertices])
    fo = np.array([list(x.vertices) for x in r.polygons])
    uv = np.zeros(len(r.loops) * 2)
    r.uv_layers[0].data.foreach_get("uv", uv)
    ow = np.zeros((len(v), len(BONES) + 1))
    names = [int(g.name) for g in ob.vertex_groups]
    for i, x in enumerate(r.vertices):
        for g in x.groups:
            ow[i, names[g.group]] = g.weight
    tint = np.round(ow[:, -1][fo].min(1) * 3, 3)
    ow = ow[:, :-1]
    ow /= np.maximum(ow.sum(1, keepdims=True), 1e-6)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return {**p, "v": v, "f": fo, "uv": uv.reshape(-1, 3, 2), "w": ow, "tint": tint}


def corners(p):
    """Per-corner normals, smooth below the piece's crease angle."""
    v, f = p["v"], p["f"]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    area = np.linalg.norm(fn, axis=1, keepdims=True)
    unit = fn / np.maximum(area, 1e-12)
    _, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    inv = inv.ravel()
    around = {}
    for i, t in enumerate(f):
        for k in t:
            around.setdefault(inv[k], []).append(i)
    lim = np.cos(np.radians(p["smooth"]))
    out = np.zeros((len(f), 3, 3))
    for i, t in enumerate(f):
        for c, k in enumerate(t):
            nb = np.array(around[inv[k]])
            nb = nb[unit[nb] @ unit[i] > lim]
            n = fn[nb].sum(0) if len(nb) else unit[i]
            out[i, c] = n / max(np.linalg.norm(n), 1e-12)
    return out


def pack(ps):
    """Joins pieces into indexed vertex buffers with two bone weights."""
    pos, nor, uv, tint, w = [], [], [], [], []
    for p in ps:
        f = p["f"].reshape(-1)
        pos.append(p["v"][f]); nor.append((p["nor"][p["f"]] if "nor" in p else corners(p)).reshape(-1, 3)); uv.append(p["uv"].reshape(-1, 2)); w.append(p["w"][f])
        tint.append(np.repeat(p["tint"], 3))
    pos, nor, uv, tint, w = map(np.concatenate, (pos, nor, uv, tint, w))
    j = np.argsort(-w, axis=1)[:, :2]
    ww = np.take_along_axis(w, j, 1)
    ww /= ww.sum(1, keepdims=True)
    key = np.round(np.c_[pos, nor * 0.5, uv, tint, j, ww], 4)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return {"pos": pos[first], "nor": nor[first], "uv": uv[first], "tint": tint[first], "j": j[first], "w": ww[first], "idx": inv.ravel()}


def part(name, mat, tint=0.0, keep=None):
    g = Gltf(PARTS + name + ".gltf")
    bind = g.bind()
    out = []
    for p in g.prims():
        v, w = rig.reduce(p, bind)
        out.append({"v": v, "f": p["f"], "uv": atlas.remap(p["uv"], mat)[p["f"]], "w": w, "tint": np.full(len(p["f"]), tint), "smooth": 55})
    return S.merge(out)


def base_body():
    body, bind = None, rig.bind
    face = []
    for p in rig.base.prims():
        v, w = rig.reduce(p, bind)
        big = len(v) > 3000
        mat = "skin" if big else ("eye" if "Eyes" in p["mat"] else "hair")
        uv = atlas.remap(p["uv"], mat)[p["f"]]
        q = {"v": v, "f": p["f"], "uv": uv, "w": w, "tint": np.zeros(len(p["f"])), "smooth": 60}
        if big:
            body = q
        else:
            face.append(q)
    return body, face


def cut(p, keep):
    """Keeps faces whose vertices all satisfy the mask."""
    k = keep[p["f"]].all(1)
    return {**p, "f": p["f"][k], "uv": p["uv"][k], "tint": p["tint"][k]}


body, face = base_body()
fit = S.Body(body["v"], body["w"])
bw = body["w"]
heads = cut(body, (bw[:, IDX["Head"]] + bw[:, IDX["neck_01"]] > 0.6) & (body["v"][:, 1] > 1.5))
hands = cut(body, bw[:, IDX["hand_l"]] + bw[:, IDX["hand_r"]] > 0.3)
GR, GL = rig.grip_matrix("r"), rig.grip_matrix("l")
L = lambda b, s: rig.bind[f"{b}_{s}"][:3, 3]


def limb(b0, b1, bones, prof, segs, mat, s, **k):
    return fit.tube(L(b0, s), L(b1, s), [x + "_" + s for x in bones], prof, segs, mat, front=(0, 1, 0) if "arm" in b0 else (0, 0, 1), **k)


def torso(prof, segs, mat, y0=0.98, y1=1.47, **k):
    return fit.tube((0, y0, -0.02), (0, y1, -0.02), TORSO, prof, segs, mat, **k)


def skirt(y0, y1, flare, mat, segs=14, tint=0.0, **k):
    p = fit.tube((0, y1, -0.02), (0, y0, -0.02), ["pelvis", "thigh_l", "thigh_r"], [(0, .03), (.35, .045 + flare * .5), (1, .055 + flare)], segs, mat, squash=1, tint=tint, double=True, smooth=70, **k)
    # Cloth follows the legs less than skin does, so it does not tear between them.
    down = np.clip((y1 - p["v"][:, 1]) / (y1 - y0), 0, 1)
    side = np.clip(p["v"][:, 0] / 0.07, -1, 1)
    w = np.zeros_like(p["w"])
    leg = np.clip(2.6 * down, 0, 0.97)
    w[:, IDX["thigh_l"]], w[:, IDX["thigh_r"]] = leg * (0.5 + side / 2), leg * (0.5 - side / 2)
    w[:, IDX["pelvis"]] = 1 - leg
    p["w"] = w
    return p


def boots(mat="leather", top=0.12, trim=None):
    """Clean low-poly boots: fitted shafts plus a lofted foot."""
    out = []
    for s in "lr":
        out.append((limb("calf", "foot", ["calf", "foot"], [(top - .015, .012), (top, .032), (top + .1, .026), (.55, .018), (.85, .016), (1.02, .02)], 9, mat, s, smooth=70), 999))
        if trim:
            out.append((limb("calf", "foot", ["calf"], [(top + .02, .036), (top + .09, .034)], 9, trim, s), 999))
        x = L("foot", s)[0]
        rows = []
        for z, hw, h, y0 in ((-.145, .025, .07, .01), (-.13, .042, .13, 0), (-.06, .047, .15, 0), (0, .048, .115, 0), (.07, .053, .078, 0), (.12, .047, .06, 0), (.155, .022, .04, .006)):
            rows.append([(x + hw * np.sin(a), y0 + (h - y0) * (.5 - .5 * np.cos(a)) if abs(np.sin(a)) > .01 else (y0 if a < 1 else h), z) for a in np.arange(8) * np.pi / 4])
        f = S.grid(rows, mat, cap=(True, True), smooth=60)
        w = np.zeros((len(f["v"]), len(BONES)))
        t = np.clip((f["v"][:, 2] - .03) / .05, 0, 1)
        w[:, IDX["ball_" + s]], w[:, IDX["foot_" + s]] = t, 1 - t
        out.append(({**f, "w": w}, 999))
    return out


def bracers(mat="leather"):
    return [(limb("lowerarm", "hand", ["lowerarm"], [(.22, .02), (.3, .026), (.88, .016), (.96, .022)], 9, mat, s, smooth=50), 999) for s in "lr"] + [
        (limb("lowerarm", "hand", ["lowerarm"], [(t, .028 - t * .006), (t + .07, .028 - t * .006)], 9, "darksteel", s, smooth=30), 0) for s in "lr" for t in (.38, .66)]


def on_forearm(shield, drop=0.0):
    a = (L("lowerarm", "l") + L("hand", "l")) / 2
    m = np.eye(4)
    # Outer side of the forearm is up in the T-pose, the thumb side points forward.
    m[:3, 0], m[:3, 1], m[:3, 2] = (-1, 0, 0), (0, 0, 1), (0, 1, 0)
    m[:3, 3] = a + [0.12, 0.115, drop]
    return S.place(shield, m, "lowerarm_l")


peasant_legs, ranger_legs = part("Male_Peasant_Legs", "peasant"), part("Male_Ranger_Legs", "ranger")
peasant_body, peasant_arms = part("Male_Peasant_Body", "peasant", 1.0), part("Male_Peasant_Arms", "peasant")
head_set = lambda n: [(heads, n)] + [(q, 60) for q in face]


def swordsman():
    return head_set(520) + [(peasant_body, 620), (peasant_legs, 460), (peasant_arms, 260), *bracers(), (hands, 400), *boots(trim="darksteel"),
        (torso([(-.06, .024), (.25, .022), (.6, .024), (.92, .018)], 14, "quarter", smooth=70, vr=(0, .5)), 999),
        (skirt(0.62, 1.0, .06, "quarter", vr=(.5, 1)), 999),
        (torso([(.07, .034), (.15, .034)], 14, "leather"), 999),
        (S.rigid(S.helmet("kettle", HEAD), "Head"), 999), (S.place(S.sword(), GR, "hand_r"), 999)]


def legionary():
    ps = head_set(420) + [(peasant_arms, 200), (hands, 420), (peasant_legs, 320)] + boots()
    ps += [(torso([(-.02, .002), (.98, .002), (1.03, -.004)], 14, "leather", smooth=60), 999)]
    for i in range(5):  # overlapping steel hoops
        t = .1 + i * .15
        ps.append((torso([(t, .062), (t + .17, .050)], 14, "steel", smooth=30), 999))
    ps += [(skirt(0.60, 0.98, .05, "cloth", tint=1), 999), (skirt(0.72, 1.02, .07, "leather", segs=12), 999), (torso([(.02, .064), (.1, .064)], 14, "gold"), 999)]
    for s in "lr":
        for k in range(3):
            ps.append((limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.12 + k * .16, .045 - k * .004), (.07 + k * .16, .04 - k * .004)], 8, "steel", s, smooth=30), 999))
        ps.append((limb("calf", "foot", ["calf"], [(.02, .046), (.5, .040), (.86, .042)], 9, "steel", s), 999))
        ps.append((limb("lowerarm", "hand", ["lowerarm"], [(.25, .016), (.9, .014)], 8, "leather", s), 999))
    ps += [(S.rigid(S.helmet("galea", HEAD), "Head"), 999), (S.place(S.spear(), GR, "hand_r"), 999), (on_forearm(S.shield("scutum")), 999)]
    return ps


def archer():
    m = np.eye(4)
    c, s = np.cos(0.45), np.sin(0.45)
    m[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    m[:3, 3] = (-0.07, 1.32, -0.2)
    under = cut(heads, ~((heads["v"][:, 1] > 1.735) | (heads["v"][:, 2] < 0.0)))  # hidden by the hood
    return [(under, 420)] + [(q, 60) for q in face] + [(part("Male_Ranger_Head_Hood", "ranger", 1.0), 420), (part("Male_Ranger_Body", "ranger", 0.85), 720), (part("Male_Ranger_Arms", "ranger"), 420),
        *bracers(), (part("Male_Ranger_Body_Belts", "ranger"), -160), (ranger_legs, 380), *boots(), (hands, 120),
        (S.place(S.quiver(), m, "spine_03"), 999), (S.place(S.bow(), GL, "hand_l"), 999)]


def knight():
    ps = [(hands, 300), (torso([(-.02, .018), (.98, .018), (1.08, .012)], 12, "mail", smooth=70), 999),
          (torso([(.12, .050), (.3, .056), (.62, .062), (.86, .044), (.98, .018)], 16, "steel", smooth=45), 999),
          (skirt(0.60, 1.03, .06, "quarter"), 999), (torso([(.07, .046), (.16, .046)], 14, "leather"), 999),
          (S.lathe([(0.115, -0.06), (0.10, 0.0), (0.105, 0.04)], 12, "steel", rz=1.1, center=(0, 1.52, -0.03)), 999)]
    ps[-1] = (S.rigid(ps[-1][0], "spine_03"), 999)
    for s in "lr":
        ps += [(limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.2, .03), (-.1, .062), (.12, .066), (.34, .05)], 10, "steel", s, smooth=50), 999),
               (limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(.28, .05), (.5, .036)], 10, "steel", s, smooth=30), 999),
               (limb("upperarm", "lowerarm", ["upperarm"], [(.3, .016), (.98, .014)], 8, "mail", s, smooth=70), 999),
               (limb("lowerarm", "hand", ["lowerarm"], [(-.04, .034), (.1, .03), (.6, .02), (1.0, .034)], 8, "steel", s), 999),
               (limb("thigh", "calf", ["thigh"], [(.06, .016), (.45, .02), (.93, .018)], 9, "steel", s), 999),
               (limb("calf", "foot", ["calf", "thigh"], [(-.1, .03), (0, .058), (.1, .046)], 9, "steel", s, smooth=30), 999),
               (limb("calf", "foot", ["calf"], [(.04, .044), (.3, .044), (.9, .042)], 9, "steel", s), 999)]
    ps += boots("darksteel")
    ps += [(S.rigid(S.helmet("greathelm", HEAD), "Head"), 999), (S.place(S.sword(0.95, 0.06, 0.24, 0.19, True), GR, "hand_r"), 999), (on_forearm(S.shield("heater"), 0.04), 999)]
    return ps


def crown(c, r=.108, points=8, high=.075, mat="gold", rz=1.2):
    """Ring with points, sits around the head."""
    c = np.array(c)
    ps = [S.lathe([(r, 0), (r + .006, .012), (r + .003, .045)], 16, mat, rz=rz, center=c, double=True, smooth=30)]
    for i in range(points):
        a = 2 * np.pi * i / points
        o = c + [np.sin(a) * r, .04, np.cos(a) * r * rz]
        ps.append(S.rod(o, o + [np.sin(a) * .018, high * (1.25 if i == 0 else 1 if i % 2 == 0 else .7), np.cos(a) * .018], .017, .003, mat, 4))
    return [S.rigid(p, "Head") for p in ps]


def king():
    """Hero: a king in plate with crown, beard and a long cape."""
    ps = knight()[:-3] + head_set(700)
    ps += [(p, 999) for p in crown(HEAD + [0, .058, .002], r=.0985, high=.06, rz=1.17)]
    ps.append((S.rigid(S.lathe([(.090, .050), (.091, .075), (.078, .105), (.045, .128), (0, .134)], 14, "hair", rz=1.17, center=HEAD + [0, 0, -.002], smooth=70), "Head"), 999))
    for a in np.linspace(1.35, 2 * np.pi - 1.35, 11):  # hair down to the collar
        o = HEAD + [np.sin(a) * .080, .070, np.cos(a) * .094]
        ps.append((S.rigid(S.rod(o, o + [np.sin(a) * .016, -.165, np.cos(a) * .014 - .004], .030, .013, "hair", 5), "Head"), 999))
    # Beard: tufts from ear to ear around the jaw, longest at the chin, and a moustache.
    for a in np.linspace(-1.25, 1.25, 9):
        k = np.cos(a)
        o = np.array((np.sin(a) * .066, 1.672 - .018 * k, .022 + k * .066))
        ps.append((S.rigid(S.rod(o, o + [-np.sin(a) * .030, -.045 - .062 * k ** 2, .004 + .016 * k], .024, .006, "hair", 5), "Head"), 999))
    ps += [(S.rigid(S.rod((x * .004, 1.692, .100), (x * .046, 1.672, .076), .010, .004, "hair", 5), "Head"), 999) for x in (-1, 1)]
    rows = []
    for t in np.linspace(1, 0, 7):  # cape, bottom to top
        rows.append([((.17 + .20 * t ** .8) * a, 1.49 - 1.32 * t, -.155 - .17 * t ** 1.2 + .10 * a * a + .022 * t * (-1) ** k) for k, a in enumerate(np.linspace(-1, 1, 10))])
    c = S.grid(rows, "cloth", closed=False, double=True, tint=1, smooth=65)
    w, y = np.zeros((len(c["v"]), len(BONES))), c["v"][:, 1]
    top, low = np.clip((y - 1.1) / .2, 0, 1), np.clip((.95 - y) / .8, 0, 1) * .5
    side = np.clip(c["v"][:, 0] / .1, -1, 1)
    w[:, IDX["spine_03"]], w[:, IDX["pelvis"]] = top, (1 - top) * (1 - low)
    w[:, IDX["thigh_l"]], w[:, IDX["thigh_r"]] = (1 - top) * low * (.5 + side / 2), (1 - top) * low * (.5 - side / 2)
    ps.append(({**c, "w": w}, 999))
    ps.append((S.rigid(S.lathe([(.215, -.045), (.225, .0), (.14, .065), (.115, .06)], 14, "white", rz=.78, center=(0, 1.47, -.03), smooth=70), "spine_03"), 999))  # fur
    ps.append((torso([(.86, .066), (.93, .062)], 16, "gold"), 999))
    return ps + [(S.place(S.sword(0.95, 0.06, 0.24, 0.19, True), GR, "hand_r"), 999)]


def war_hammer(handle="wood", head="steel", band="gold", spikes=None):
    """Small two-faced hammer; the head leaves the shockwave."""
    ps = [S.rod((0, -.20, 0), (0, .50, 0), .016, .019, handle, 8), S.box((.105, .125, .25), head, (0, .53, 0)), S.box((.125, .145, .045), band, (0, .53, .115)), S.box((.125, .145, .045), band, (0, .53, -.115)),
          S.lathe([(.024, .43), (.034, .455), (.024, .475)], 8, band), S.lathe([(0, -.235), (.028, -.21), (.018, -.18)], 8, band), S.rod((0, .59, 0), (0, .68, 0), .026, .002, band, 5)]
    if spikes:
        ps += [S.box((.110, .030, .13), "glow", (0, .53, 0))] + [S.rod((x * .05, .53, 0), (x * .13, .56, 0), .022, .002, spikes, 5) for x in (-1, 1)]
    return S.merge(ps)


MOVES = ["idle", "walk", "run", "sprint", "crouch_idle", "crouch_walk", "jump"]
SUFFER = ["hit_front", "hit_head", "hit_left", "hit_right", "hit_back", "knockdown", "death_forward", "death_twist", "death_thrown", "death_crumple"]
SWORD = ["attack_slash", "attack_backhand", "attack_overhead", "attack_chop", "attack_lunge", "attack_punch", "attack_finisher", "attack_combo"]
CLIPS = {"H-U01": ["sword_idle"] + MOVES + SWORD + SUFFER,
         "H-U02": ["spear_idle", "spear_run", "block"] + MOVES + ["spear_attack", "spear_high", "spear_low", "attack_bash"] + SUFFER,
         "H-U03": ["bow_idle", "bow_run"] + MOVES + ["bow_shoot", "bow_high", "bow_snap", "attack_punch"] + SUFFER,
         "H-U05": ["sword_idle", "shield_run", "block"] + MOVES + SWORD + ["attack_bash"] + SUFFER}
CLIPS["H-U12"] = CLIPS["H-U01"]
UNITS = {"H-U01": ("Swordsman", swordsman), "H-U02": ("Legionary", legionary), "H-U03": ("Archer", archer), "H-U05": ("Knight", knight), "H-U12": ("King", king)}
WEAPONS = {"H-W01": ("Arming sword", S.sword()), "H-W02": ("Legion spear", S.spear()), "H-W03": ("Longbow", S.bow()), "X-W01": ("Arrow", S.arrow()),
           "H-W05": ("Knight's longsword", S.sword(0.95, 0.06, 0.24, 0.19, True)), "H-W06": ("Tower shield", S.shield("scutum")), "H-W07": ("Heater shield", S.shield("heater")), "H-W14": ("War hammer", war_hammer())}


SWORDS = ["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"]
STATES = {"H-U01": SWORDS, "H-U12": SWORDS, "H-U02": ["spear_idle", "spear_run", "spear_attack", "spear_high", "spear_low", "attack_bash"],
          "H-U03": ["bow_idle", "bow_run", "bow_shoot", "bow_shoot", "bow_high", "bow_snap"], "H-U05": ["block", "shield_run", "attack_chop", "attack_overhead", "attack_finisher", "attack_bash"]}


def flag():
    """Capture-point flag: 6 m pole with a team-coloured pennant."""
    t = np.linspace(0, 1, 9)
    rows = [[(0.05 + q * 2.0, y0 + (y1 - y0) * k + (0 if abs(k - .5) < .1 else (.5 - k) * .35 * q), .14 * np.sin(q * 7) * q) for q in t] for k, y0, y1 in ((0, 4.5, 5.8), (.5, 4.5, 5.8), (1, 4.5, 5.8))]
    rows[1][-1] = (1.75, 5.15, .05)
    return S.merge([S.rod((0, 0, 0), (0, 6, 0), .05, .035, "wood", 8), S.grid(rows, "cloth", closed=False, double=True, smooth=60),
                    S.lathe([(0, -.02), (.07, .05), (0, .2)], 6, "gold", center=(0, 6, 0)), S.lathe([(.32, 0), (.22, .12), (.06, .16)], 8, "darksteel")])


WEAPONS["X-P00"] = ("Capture flag", flag())


def add_mesh(w, name, d):
    a = {"POSITION": w.acc(d["pos"], "VEC3", minmax=True, target=34962), "NORMAL": w.acc(d["nor"], "VEC3", target=34962), "TEXCOORD_0": w.acc(d["uv"], "VEC2", target=34962),
         "TEXCOORD_1": w.acc(np.c_[d["tint"], 0 * d["tint"]], "VEC2", target=34962), "COLOR_0": w.acc(shade(d), "VEC4", target=34962)}
    if d.get("j") is not None:
        z = np.zeros((len(d["pos"]), 2))
        a["JOINTS_0"], a["WEIGHTS_0"] = w.acc(np.c_[d["j"], z], "VEC4", "u1", target=34962), w.acc(np.c_[d["w"], z], "VEC4", target=34962)
    mat = 0 if w.j.get("materials") else w.add("materials", {"name": "atlas", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.8}})
    return w.add("meshes", {"name": name, "primitives": [{"attributes": a, "indices": w.acc(d["idx"], "SCALAR", "<u4", target=34963), "material": mat}]})


os.makedirs(OUT, exist_ok=True); os.makedirs(SHARED, exist_ok=True)
sources = atlas.build(OUT + "/atlas.png")
rig.made, own = rig.all_clips(), {}
meta = {"clips": {}, "units": {}, "weapons": {}}
for uid, (title, fn) in UNITS.items():
    ps = fn()
    w, form, packs, pre = GlbWriter(), FORMS[uid].fit(rig), [], "u" + uid[3:].lower() + "_"
    ids, skin = add_skeleton(w, form)
    # A budget of 0 or below marks small detail that disappears at the far level.
    l0 = [decimate(p, abs(t) or 999) for p, t in ps]
    detail = [t <= 0 for _, t in ps]
    for lod, budget in enumerate((4000, 1200, 300)):
        use = [p for p, small in zip(l0, detail) if lod < 2 or not small]
        n = np.array([len(p["f"]) for p in use], float)
        if n.sum() > budget:
            # Small parts keep a larger share, otherwise limbs vanish before torsos do.
            share = n ** (0.8 if lod == 1 else 0.55)
            goal = budget
            for _ in range(8):
                got = [decimate(p, max(4, int(g))) for p, g in zip(use, np.minimum(share / share.sum() * goal, n))]
                total = sum(len(p["f"]) for p in got)
                if total <= budget:
                    break
                goal *= budget / total * 0.97
            use = got
        packs.append(form.mesh(pack(use)))
        w.j["scenes"][0]["nodes"].append(w.node(name=f"LOD{lod}", mesh=add_mesh(w, f"LOD{lod}", packs[-1]), skin=skin))
    form.probe = packs[1]
    names, made = form.clips(rig, rig.made, STATES[uid])
    for n, (m, loop, g) in made.items():
        own[pre + n] = m, loop
        animate(w, ids, pre + n, np.concatenate([g, g[:1]]) if loop else g)
    w.save(f"{OUT}/{uid}.glb")
    tris, names = [len(d["idx"]) // 3 for d in packs], [pre + n for n in names]
    meta["units"][uid] = {"name": title, "race": "Human", "tris": tris, "clips": list(dict.fromkeys(names)), "states": names, "source": "Quaternius (CC0) body, outfit and animations; armour and weapons generated"}
    print(uid, title, tris, flush=True)
meta["clips"] = write_clips(rig, OUT + "/clips.glb", own)
for wid, (title, p) in WEAPONS.items():
    w = GlbWriter()
    d = pack([S.rigid(p, "hand_r")])
    tris = len(d["idx"]) // 3
    d["j"] = None
    w.j["scenes"][0]["nodes"].append(w.node(name=wid, mesh=add_mesh(w, wid, d)))
    w.save(f"{SHARED if wid[0] == 'X' else OUT}/{wid}.glb")
    meta["weapons"][wid] = {"name": title, "race": "Human" if wid[0] == "H" else "Shared", "tris": [tris], "source": "Generated"}


def bare_arm(ps, bones, side, m):
    """Faces of a unit that follow the given arm bones, moved into frame m; weapons and shields are left out."""
    inv, keep = np.linalg.inv(m), []
    for p, _ in ps:
        k = p["w"][:, [IDX[f"{b}_{side}"] for b in bones]].sum(1) > 0.5
        if k.any() and np.abs(p["v"][k] - (L("lowerarm", side) + L("hand", side)) / 2)[:, 1:].max() < 0.3:
            q = cut(p, k)
            if len(q["f"]):
                keep.append({**q, "v": p["v"] @ inv[:3, :3].T + inv[:3, 3]})
    d = pack(keep)
    d["j"] = None
    return d


# First-person arms: the fist in its grip frame (like the weapons), the arm with the wrist at the origin and the elbow along +Z.
for uid, (title, fn) in UNITS.items():
    w = GlbWriter()
    for s, grip in (("r", GR), ("l", GL)):
        z = L("lowerarm", s) - L("hand", s)
        z = z / np.linalg.norm(z)
        x = np.cross(grip[:3, 1], z)
        x = x / np.linalg.norm(x)
        arm = np.eye(4)
        arm[:3, 0], arm[:3, 1], arm[:3, 2], arm[:3, 3] = x, np.cross(z, x), z, L("hand", s)
        ps = fn()
        w.j["scenes"][0]["nodes"].append(w.node(name="hand_" + s, mesh=add_mesh(w, "hand_" + s, bare_arm(ps, ["hand"], s, grip))))
        at = (np.linalg.inv(grip) @ np.append(L("hand", s), 1))[:3]
        w.j["scenes"][0]["nodes"].append(w.node(name="arm_" + s, translation=at.tolist(), mesh=add_mesh(w, "arm_" + s, bare_arm(ps, ["lowerarm", "upperarm"], s, arm))))
    w.save(f"{OUT}/{uid}-arms.glb")
json.dump(meta, open(OUT + "/meta.json", "w"), indent=1)
print("sources", {k: os.path.basename(v) for k, v in sources.items()})
