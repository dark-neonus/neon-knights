"""Elf units. Run: scripts/races.sh elf [unit ids]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from clips import ElfRig

GR, GL = U.GR, U.GL
LOOKS = {  # tile: (colour, pattern, contrast, team tint)
    "steel": ((.70, .66, .50), "metal", .4, 0), "darksteel": ((.45, .42, .26), "metal", .5, 0), "mail": ((.80, .60, .46), "plain", .15, 0),
    "gold": ((.88, .70, .36), "metal", .35, 0), "leather": ((.36, .24, .14), "plain", .5, 0), "wood": ((.60, .44, .27), "grain", .55, 0),
    "cloth": ((.60, .60, .60), "leaf", .6, 1), "quarter": ((.24, .33, .14), "weave", .7, 0), "bone": ((.76, .65, .47), "grain", .4, 0),
    "bark": ((.46, .33, .21), "bark", .6, 0), "leaf": ((.33, .52, .16), "leaf", .6, 0), "black": ((.10, .08, .06), "plain", .4, 0),
    "eye": ((.3, .6, .3), "plain", .1, 0), "hair": ((.82, .66, .36), "grain", .7, 0), "white": ((.92, .90, .82), "plain", .2, 0),
    "glow": ((.85, 1.0, .35), "plain", .1, 0), "kinds": {"leather": "fur", "bark": "bark", "bone": "wood"}}
SKIN = "mail"  # plain skin colour for ears
TEX = BASE + "Base Characters/Textures/"
pale = lambda c: np.clip(c * [1.02, 1.04, 1.06] + .03, 0, 1)
RECOLOUR = {"skin": (TEX + "T_Superhero_Male_Ligh.png", pale), "peasant": (TEX + "T_Superhero_Female_Light_BaseColor.png", pale), "eye": (TEX + "T_Eye_Brown.png", lambda c: c[..., [1, 0, 2]] * [.8, 1.3, .8]),
            "ranger": (OUTFIT + "Textures/Ranger/T_Ranger_BaseColor.png", lambda c: c * [1.02, 1.05, .85])}
HAIR = BASE + "Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)/"


def skinned(path, mat, smooth=60, tint=0.0):
    """Pieces of a pack model, moved to the shared skeleton. mat: tile, or function(primitive) -> tile."""
    g = Gltf(path)
    bind = g.bind()
    out = []
    for p in g.prims():
        v, w = U.rig.reduce(p, bind)
        m = mat if isinstance(mat, str) else mat(p)
        out.append({"v": v, "f": p["f"], "uv": atlas.remap(p["uv"], m)[p["f"]], "w": w, "tint": np.full(len(p["f"]), tint), "smooth": smooth})
    return out


def share(p, *names):
    return p["w"][:, [IDX[b + s] if b + s in IDX else IDX[b] for b in names for s in ("_l", "_r")]].sum(1) / (2 if names[0] in IDX else 1)


FEM = skinned(BASE + "Base Characters/Godot - UE/Superhero_Female_FullBody.gltf", lambda p: "peasant" if len(p["v"]) > 3000 else ("eye" if "Eyes" in p["mat"] else "hair"))
SHE = max(FEM, key=lambda p: len(p["v"]))
FEM = [p for p in FEM if p is not SHE]
HE = slim(U.body, .84)
HE = {**HE, "w": U.body["w"]}
FIT_HE, FIT_SHE = S.Body(HE["v"], HE["w"]), S.Body(SHE["v"], SHE["w"])
long_hair = skinned(HAIR + "Hair_Long.gltf", "hair")
TORSO = U.TORSO
L = lambda b, s: B[f"{b}_{s}"]


def body_part(p, *bones, low=.3):
    return U.cut(p, share(p, *bones) > low)


def limb(fit, b0, b1, bones, prof, segs, mat, s, **k):
    return fit.tube(L(b0, s), L(b1, s), [x + "_" + s for x in bones], prof, segs, mat, front=(0, 1, 0) if "arm" in b0 else (0, 0, 1), **k)


def torso(fit, prof, segs, mat, **k):
    return fit.tube((0, .98, -.02), (0, 1.47, -.02), TORSO, prof, segs, mat, **k)


def ears(lod, she=False, k=1.0):
    """Long pointed ears, the mark of the race."""
    out = []
    for s in (-1, 1):
        a = np.array([s * .070, 1.685, -.012])
        tip = a + np.array([s * .150, .085, -.075]) * k
        mid = a + (tip - a) * .42 + [0, .014, 0]
        up, down, fr = np.array([0, .040, 0]), np.array([0, -.034, .0]), np.array([s * -.004, 0, .018])
        ring = lambda c, q: [c + up * q, c + fr * q, c + down * q, c - fr * q]
        rows = np.array([ring(a, 1.0), ring(mid, .92), ring(tip, .06)])
        if s > 0:
            rows = rows[:, ::-1]
        p = S.grid(rows, SKIN, cap=(False, True), smooth=50)
        out.append(S.rigid(p, "Head"))
    return out


def head(lod, she=False, helmet=False, tris=(560, 190, 40)):
    src = SHE if she else HE
    h = U.cut(src, (src["w"][:, IDX["Head"]] + src["w"][:, IDX["neck_01"]] > .6) & (src["v"][:, 1] > 1.48))
    ps = [(h, tris[lod])] + ears(lod, she)
    if lod < 2:
        ps += [(p, pick(lod, 60, 18)) for p in (FEM if she else U.face)]
    if lod == 2:
        c = HEAD + [0, .0 if she else .03, -.025]
        ps.append(S.rigid(S.lathe([(.085, -.14), (.105, .02), (.0, .125)], 5, "hair", rz=1.0, center=c, arc=(1.0, 2 * np.pi - 1.0)), "Head"))
    for p in long_hair if lod < 2 else []:
        p = U.cut(p, p["v"][:, 2] < -.02) if helmet else p
        ps += [(p if she else {**p, "v": (p["v"] - [0, 1.62, 0]) * [1.03, 1.03, 1.05] + [0, 1.645, .006]}, pick(lod, 620, 170, 34))]
    return ps


def hands(lod, she=False):
    src = SHE if she else HE
    return [(U.cut(src, src["w"][:, IDX["hand_l"]] + src["w"][:, IDX["hand_r"]] > .3), pick(lod, 360, 90, 16))]


def leaf_skirt(lod, mat="cloth", tint=0.0, y=1.0, length=.36, r=(.150, .122), count=(9, 7, 5), tiers=2, out=.35, front=True, width=.17):
    """Overlapping leaves hanging from the belt."""
    ps = []
    for t in range(pick(lod, tiers, tiers, 1)):
        n = pick(lod, *count) - t
        for i in range(n):
            a = (i + .5 * t) * 2 * np.pi / n + .2
            o = np.array([np.sin(a), 0, np.cos(a)])
            lf = leaf(length * (1 - .26 * t), width * pick(lod, 1, 1.15, 1.5), mat, bend=-.16, n=pick(lod, 3, 2, 1) if lod < 2 else 2)
            m = aim(np.array([o[0] * r[0], y - .012 * t, o[2] * r[1] - .03]) + o * .012 * t, np.array([0, -1, 0]) + o * out * (1 + .15 * t), o)
            p = S.place(lf, m)
            ps.append({**p, "w": legs_follow(p["v"], y - length, y, .92), "smooth": 40})
    return ps


def leaf_pads(s, lod, mat="cloth", n=3, size=.21, lift=.05, w=.15):
    """Shoulder guard of stacked leaves."""
    sg = 1 if s == "l" else -1
    k = pick(lod, n, n, 1)
    out = []
    mixw = lambda v: np.eye(len(BONES))[IDX["clavicle_" + s]] * .5 + np.eye(len(BONES))[IDX["upperarm_" + s]] * .5 + np.zeros((len(v), 1))
    for i in range(k):
        o = B["upperarm_" + s] + [sg * (-.075 + .030 * i), lift + .034 - .016 * i, .0]
        p = S.place(leaf(size, w * pick(lod, 1, 1, 1.3), mat, bend=.75, n=pick(lod, 4, 3, 2)), aim(o, (sg, .42 - .26 * i, 0), (0, -1, 0)))
        out.append(skin(p, mixw))
    return out


def thorn(a, d, size, mat, w, lod):
    return spike(np.array(a) - norm(np.array(d, float)) * .01, np.array(a) + norm(np.array(d, float)) * size, size * .26, mat, w, pick(lod, 4, 3))


def splinter(p, seed, depth, top=False):
    """Uneven, splintered lower (or upper) rim for bark plates."""
    v = p["v"].copy()
    rng = np.random.default_rng(seed)
    edge = v[:, 1].max() if top else v[:, 1].min()
    near = np.abs(v[:, 1] - edge) < .012
    moves = {}
    for i in np.flatnonzero(near):
        moves.setdefault(tuple(np.round(v[i], 3)), rng.uniform(-.2, 1) * depth)
        v[i, 1] += moves[tuple(np.round(p["v"][i], 3))] * (1 if top else -1)
    return {**p, "v": v}


def boots(fit, lod, mat="leather", top=.12, trim="gold"):
    out = []
    n = pick(lod, 9, 6, 4)
    for s in "lr":
        out.append(limb(fit, "calf", "foot", ["calf", "foot"], [(top, .016), (.5, .012), (1.02, .018)] if lod else [(top - .02, .004), (top, .020), (.5, .011), (.85, .010), (1.02, .016)], n, mat, s, smooth=70))
        if lod == 0 and trim:
            out.append(limb(fit, "calf", "foot", ["calf"], [(top + .01, .024), (top + .05, .022)], n, trim, s))
        x = L("foot", s)[0]
        if lod == 2:
            out.append(S.rigid(S.box((.08, .08, .26), mat, (x, .04, 0)), "foot_" + s))
            continue
        rows = []
        for z, hw, h, y0 in ((-.14, .024, .075, .01), (-.125, .038, .13, 0), (-.05, .042, .14, 0), (.07, .044, .074, 0), (.12, .036, .056, 0), (.175, .010, .062, .03)):
            rows.append([(x + hw * np.sin(a), y0 + (h - y0) * (.5 - .5 * np.cos(a)), z) for a in np.arange(pick(lod, 7, 5)) * 2 * np.pi / pick(lod, 7, 5)])
        f = S.grid(rows, mat, cap=(True, True), smooth=60)
        w = np.zeros((len(f["v"]), len(BONES)))
        t = np.clip((f["v"][:, 2] - .03) / .05, 0, 1)
        w[:, IDX["ball_" + s]], w[:, IDX["foot_" + s]] = t, 1 - t
        out.append({**f, "w": w})
    return out


def belt(lod, mat="leather", y=1.0, r=.140, rz=.84):
    ps = [S.rigid(S.lathe([(r, -.024), (r + .006, 0), (r, .024)], pick(lod, 14, 9, 5), mat, rz=rz, center=(0, y, -.03)), "pelvis")]
    if lod == 0:
        ps.append(S.place(strip(plate([(-.03, 0), (0, -.045), (.03, 0), (0, .045)], .012, "gold", None, .012)), aim((0, y, r * rz - .018), (0, 1, 0), (0, 0, 1)), "pelvis"))
    return ps


def antlers(lod, size=1.0, origin=(.062, 1.80, -.01), mat="bone"):
    out = []
    for s in (-1, 1):
        o = np.array(origin) * [s, 1, 1]
        q = lambda *p: o + np.array(p) * [s, 1, 1] * size
        beam = [q(0, -.02, 0), q(.09, .07, -.03), (q(.19, .16, -.04)), q(.25, .29, -.01), q(.24, .43, .05)]
        out.append(sweep(beam if lod < 2 else beam[::2], ([.021, .019, .016, .012, .003] if lod < 2 else [.024, .018, .004]), pick(lod, 6, 4, 3), mat, "Head"))
        for i, tip in ((1, (.09, .21, .05)), (2, (.32, .22, .05)), (2, (.15, .30, .06)), (3, (.36, .38, .0)))[:pick(lod, 4, 4, 1)]:
            out.append(spike(beam[i], q(*tip), .013 if lod < 2 else .018, mat, "Head", pick(lod, 5, 3)))
    return [keep(p) for p in out] if lod == 2 else out


def leaf_cape(lod, y0=.62, w0=.27, tiers=4, mat="cloth", seed=2):
    """Cape of overlapping leaves on cloth."""
    ps = [cape(y0, 1.47, w0, .16, -.25, -.145, pick(lod, 8, 5, 3), pick(lod, 6, 3, 2), mat, tint=1, tear=.14, seed=seed)]
    if lod == 0:
        for t in range(tiers):
            y = 1.40 - .17 * t
            n = 4 if t % 2 else 3
            half = .16 + (w0 - .16) * (t / tiers) ** .8
            for i in range(n):
                x = (i - (n - 1) / 2) * 2 * half / n
                z = -.165 - .025 * t + .35 * x * x / half
                p = S.place(leaf(.24, .15, "leaf" if (i + t) % 3 == 0 else mat, bend=-.12, n=2), aim((x, y, z - .012), (x * .5, -1, -.16), (0, 0, -1)))
                ps.append({**p, "w": ps[0]["w"][[np.argmin(((ps[0]["v"] - q) ** 2).sum(1)) for q in p["v"]]]})
    return ps


# --- weapons: grip at the origin, blade along +Y, knuckles towards +Z ---------------------------------------------------------
def leaf_sword(lod=0, length=.70, width=.044, curve=.10, big=False):
    """Slender curved blade shaped like a willow leaf."""
    n = pick(lod, 7, 4, 2)
    h = .10 if not big else .15
    rows = []
    for i in range(n + 1):
        t = i / n
        k = [.55, .75, 1, 1.05, .95, .7, .4, .04][round(t * 7)] if n == 7 else np.interp(t, [0, .4, .8, 1], [.6, 1.05, .7, .04])
        z = curve * t * t
        rows.append([(.010 * (1 - .5 * t), h + t * length, z), (0, h + t * length, z + width * k), (-.010 * (1 - .5 * t), h + t * length, z), (0, h + t * length, z - width * k)])
    ps = [S.grid(np.array(rows), "steel", cap=(True, True), smooth=15), S.rod((0, -h, 0), (0, h, 0), .015, .013, "wood" if not big else "leather", pick(lod, 6, 4, 3))]
    if lod < 2:
        for s in (-1, 1):
            ps.append(S.place(leaf(.12 if not big else .20, .045 if not big else .07, "gold", bend=.5, n=2), aim((0, h, 0), (0, .25, s), (0, 1, 0))))
        ps.append(S.lathe([(0, -.03), (.02, 0), (0, .05)], pick(lod, 6, 4), "gold", center=(0, -h - .02, 0)))
    if big:
        ps.append(S.box((.024, length * .55, .014), "glow", (0, h + length * .36, curve * .13)))
    return S.merge(ps)


def thorn_spear(lod=0, length=2.6, grip=.42):
    lo, hi = -length * grip, length * (1 - grip)
    n = pick(lod, 9, 5, 2)
    path = [(.010 * np.sin(i * 2.1) * (0 < i < n - 1), y, .010 * np.cos(i * 1.7) * (0 < i < n - 1)) for i, y in enumerate(np.linspace(lo, hi, n))]
    ps = [strip(sweep(path, [.0175 - .003 * i / n for i in range(n)], pick(lod, 6, 4, 3), "wood", "hand_r", up=(1, 0, 0)))]
    rows = [[(.011 * k, y, 0), (0, y, z), (-.011 * k, y, 0), (0, y, -z)] for y, z, k in ((hi - .02, .012, 1), (hi + .10, .052, 1), (hi + .19, .042, .8), (hi + .40, .002, .1))]
    ps.append(S.grid(rows, "steel", cap=(True, False), smooth=15))
    if lod < 2:
        for s in (-1, 1):
            ps.append(S.place(leaf(.17, .06, "leaf", bend=.6, n=2), aim((0, hi - .06, 0), (0, .8, s * .8), (0, -.3, s))))
        for i, y in enumerate(np.linspace(hi * .45, hi - .15, pick(lod, 5, 3))):
            ps.append(strip(thorn((0, y, 0), (np.sin(i * 2.4), .5, np.cos(i * 2.4)), .055, "wood", "hand_r", lod)))
        ps.append(S.rod((0, hi - .07, 0), (0, hi + .02, 0), .022, .018, "gold", pick(lod, 6, 4)))
    return S.merge(ps)


def elf_bow(lod=0, h=.86):
    """Tall recurved bow with leaf tips."""
    t = np.linspace(-1, 1, pick(lod, 17, 9, 5))
    a = np.abs(t)
    z = -.24 * np.sin(np.clip(a / .74, 0, 1) * np.pi / 2) ** 2 + 1.15 * np.maximum(a - .74, 0) ** 1.25
    c = np.stack([0 * t, t * h, z], 1)
    r = .023 * (1 - .66 * a) + .004
    ps = [strip(sweep(c, r, pick(lod, 6, 4, 3), "gold", "hand_l", up=(1, 0, 0), flat=1.3)), S.rod(c[0], c[-1], .003, .003, "white", 3),
          S.rod((0, -.075, 0), (0, .075, 0), .028, .028, "leather", pick(lod, 7, 4, 3))]
    if lod < 2:
        for s in (-1, 1):
            ps += [S.place(leaf(.19, .06, "leaf", bend=.3, n=2), aim((0, s * .09, .015), (0, s, .55), (0, 0, 1))), S.place(leaf(.12, .045, "leaf", bend=.3, n=2), aim((0, s * h * .97, z[0]), (0, s * .6, 1), (0, 1, 0)))]
    return S.merge(ps)


def leaf_shield(lod=0):
    """Tall leaf with a golden rib and thorned rim."""
    o = np.array([(0, -.66), (.15, -.42), (.27, -.10), (.29, .16), (.20, .40), (0, .62), (-.20, .40), (-.29, .16), (-.27, -.10), (-.15, -.42)])
    ps = [plate(o, .022, "cloth", None, .05, back="wood", tint=1, smooth=20)]
    ps.append(strip(sweep([(0, -.70, 0), (0, -.3, .040), (0, .05, .058), (0, .45, .03), (0, .70, .0)], [.012, .018, .020, .014, .003], pick(lod, 5, 4, 3), "gold", "hand_l", up=(0, 0, 1))))
    if lod < 2:
        n = len(o)
        for i in range(n):
            ps.append(S.rod((*o[i], -.008), (*o[(i + 1) % n], -.008), .019, .019, "wood", pick(lod, 5, 3)))
        for i in ((1, 2, 3, 4, 6, 7, 8, 9) if lod == 0 else (2, 4, 6, 8)):
            d = norm(np.array([*o[i], 0]) - [0, .1, 0])
            ps.append(strip(thorn((*o[i], 0), d + [0, .5, .3], .085, "wood", "hand_l", lod)))
        if lod == 0:
            for y in (-.28, 0, .26):
                for s in (-1, 1):
                    ps.append(S.rod((0, y, .045), (s * .19 * (1 - abs(y) * .6), y + .15, .018), .009, .004, "gold", 3))
    return S.merge(ps)


def stump_shield(lod=0):
    """Slab of a great tree: bark rim, pale heartwood, a golden tree with tinted leaves."""
    n = pick(lod, 13, 9, 7)
    rng = np.random.default_rng(4)
    a = np.arange(n) * 2 * np.pi / n
    k = 1 + rng.uniform(-.07, .07, n)
    ring = lambda r, z, sy=1.18: [(r * q * np.sin(b), r * q * sy * np.cos(b), z) for q, b in zip(k, a)][::-1]
    rim = S.grid([ring(.30, -.045), ring(.37, -.04), ring(.385, .0), ring(.36, .03), ring(.325, .022)][::pick(lod, 1, 1, 2)], "bark", smooth=35)
    face = S.grid([ring(.33, .020), ring(.17, .030), ring(.001, .036)][::pick(lod, 1, 1, 2)], "cloth", smooth=60, tint=1)
    back = S.grid([ring(.001, -.035), ring(.33, -.035)], "wood", smooth=60)
    ps = [rim, face, back]
    if lod < 2:
        trunk_ = [(0, -.30, .035), (.0, -.05, .046), (0, .12, .046)]
        ps.append(strip(sweep(trunk_, [.034, .020, .016], pick(lod, 5, 4), "gold", "hand_l", flat=.6)))
        for s in (-1, 1):
            for y, x, up in ((-.02, .17, .13), (.07, .14, .19), (.10, .045, .22)):
                ps.append(S.rod((0, y, .046), (s * x, y + up, .036), .011, .004, "gold", 3))
            for x, y in ((.10, -.36), (.16, -.31)):
                ps.append(S.rod((0, -.24, .036), (s * x, y, .030), .012, .004, "gold", 3))
    if lod == 0:
        ps += [S.place(leaf(.13, .07, "leaf", bend=.3, n=2), aim((.385 * np.sin(b), .45 * np.cos(b), .0), (np.sin(b) + .4, np.cos(b), .4), (0, 0, 1))) for b in (.5, .9, 3.9)]
    return S.merge(ps)


def elf_quiver(lod):
    m = np.eye(4)
    c, s = np.cos(.42), np.sin(.42)
    m[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    m[:3, 3] = (-.05, 1.30, -.225)
    tip = [S.box((.04, .13, .04), "leaf", (.024 * x, .34, .024 * z)) for x, z in ((-1, -1), (1, -.4), (0, 1))]
    ps = [S.lathe([(.030, -.32), (.055, .0), (.064, .27), (.05, .27)], pick(lod, 8, 5, 4), "wood", cap=(True, True))] + tip[:pick(lod, 3, 3, 1)]
    if lod == 0:
        ps += [S.lathe([(.066, .20), (.069, .27)], 8, "gold")] + [S.rod((.024 * x, .2, .024 * z), (.024 * x, .3, .024 * z), .006, .006, "wood", 4) for x, z in ((-1, -1), (1, -.4), (0, 1))]
    return [S.place(p, m, "spine_03") for p in ps]


# --- units ----------------------------------------------------------------------------------------------------------------
def e_u01(lod):
    f, n = FIT_SHE, pick(lod, 14, 9, 6)
    skin_ = lambda *b: U.cut(SHE, share(SHE, *b) > .3)
    ps = head(lod, True) + hands(lod, True)
    if lod:  # plain tubes keep their shape better than collapsed skin
        ps = [q for s in "lr" for q in (limb(f, "upperarm", "hand", ["upperarm", "lowerarm", "clavicle"], [(-.12, .0), (.5, .0), (.98, .0)], pick(lod, 6, 5, 4), SKIN, s, smooth=70),
              limb(f, "thigh", "calf", ["thigh"], [(-.02, .0), (1.05, .0)], pick(lod, 7, 6, 4), SKIN, s, smooth=70))] + ps
        ps.append(torso(f, [(.86, .0), (1.0, -.01), (1.13, -.07)], n, SKIN, smooth=70))
    else:
        ps += [(skin_("upperarm", "lowerarm", "clavicle"), 300), (U.cut(SHE, (share(SHE, "thigh", "calf") > .3) & (SHE["v"][:, 1] > .36)), 260)]
    ps += [(U.cut(SHE, (SHE["w"][:, IDX["spine_03"]] + SHE["w"][:, IDX["neck_01"]] > .1) & (SHE["v"][:, 1] > 1.385)), pick(lod, 150, 80, 20))]
    ps += [torso(f, [(-.08, .008), (.2, .008), (.45, .009), (.72, .012), (.90, .006), (.97, -.004)], n, "quarter", smooth=70)]
    if lod < 2:
        ps += [torso(f, [(.17, .032), (.34, .031), (.50, .030)], n, "gold", smooth=40)]
        for s in (-1, 1):  # crossed leaves over the chest
            p = S.place(leaf(.27, .13, "cloth", bend=-.35, n=3), aim((s * .015, 1.20, .118), (s * .42, 1, .13), (0, 0, 1)))
            ps.append({**p, "w": trunk(p["v"])})
        ps += circlet(lod)
        # Long tail of hair, and ribbons that show the team from behind.
        ps.append(sweep([(0, 1.77, -.10), (0, 1.76, -.18), (0, 1.62, -.225), (.01, 1.42, -.215), (.015, 1.22, -.205)], [.022, .036, .036, .028, .004], pick(lod, 6, 4), "hair", back_hair))
    ps += ribbons(lod)
    ps += leaf_skirt(lod, tint=1, length=.33, out=.50, count=(9, 7, 5), r=(.146, .118)) + belt(lod, "gold", r=.142)
    ps += leaf_pads("l", lod, "gold", 3) + leaf_pads("r", lod, "cloth", 2, .17)
    ps += boots(f, lod, "leather", .05)
    for s in "lr":
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.20, .010), (.5, .012), (.94, .008)], pick(lod, 8, 5, 4), "leather", s))
        if lod == 0:
            ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.62, .018), (.80, .016)], 8, "gold", s))
    return ps + [keep(S.place(leaf_sword(lod), GR, "hand_r")), keep(S.place(leaf_sword(lod, .60), GL, "hand_l"))]


def back_hair(v):
    w = np.zeros((len(v), len(BONES)))
    t = np.clip((v[:, 1] - 1.48) / .16, 0, 1)
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = t, 1 - t
    return w


def circlet(lod, y=1.735, r=.093, rz=1.22):
    c = np.array([0, y, -.012])
    ps = [S.lathe([(r, -.008), (r + .003, .008)], pick(lod, 12, 8), "gold", rz=rz, center=c)]
    for a in (-.55, 0, .55):
        d = np.array([np.sin(a), 0, np.cos(a)])
        ps.append(S.place(leaf(.075 if a else .10, .04, "gold", bend=.2, n=2), aim(c + d * [r, 0, r * rz], (0, 1, 0), d)))
    return [S.rigid(p, "Head") for p in ps]


def ribbons(lod):
    out = []
    for s in (-1, 1):
        rows = [[(s * (.03 + .05 * t + .03 * e), 1.02 - .52 * t, -.150 - .10 * t - .03 * np.sin(t * 5 + s)) for e in (-1, 1)] for t in np.linspace(0, 1, pick(lod, 6, 4, 2))]
        p = cloth(np.array(rows)[::-1], "cloth", tint=1, smooth=60)
        out.append({**p, "w": legs_follow(p["v"], .5, .95, .6)})
    return out


def leaf_helm(lod, crest="cloth", face=True):
    """Pale gold helm with a tall crest of leaves."""
    c = HEAD + [0, .008, -.008]
    n = pick(lod, 13, 9, 6)
    ps = [S.lathe([(.104, .010), (.108, .045), (.098, .095), (.060, .145), (0, .185)], n, "steel", rz=1.22, center=c, smooth=50),
          S.lathe([(.085, -.115), (.112, -.06), (.108, .02)], pick(lod, 7, 5, 4), "steel", rz=1.22, center=c, arc=(np.pi - 1.35, np.pi + 1.35), double=True, smooth=50)]
    if lod < 2:
        for s in (-1, 1):  # leaf-shaped cheeks
            ps.append(S.place(leaf(.17, .085, "steel", bend=.15, n=3), aim(c + [s * .108, .035, .050], (s * -.12, -1, .30), (s, 0, .5))))
        ps.append(S.lathe([(.110, .008), (.112, .026)], n, "gold", rz=1.22, center=c))
        ps.append(S.place(leaf(.12, .035, "gold", bend=.1, n=2), aim(c + [0, .030, .128], (0, -1, .12), (0, 0, 1))))
    for i, (z, size, tilt) in enumerate(((.075, .20, .30), (.02, .27, -.10), (-.05, .27, -.50), (-.105, .22, -.95))[:pick(lod, 4, 4, 2)]):
        ps.append(S.place(leaf(size, .10, crest, bend=.25, tint=1, n=pick(lod, 3, 2)), aim(c + [0, .165 - .25 * abs(z + .01), z], (0, 1, tilt), (1, 0, .0))))
    return [S.rigid(strip(p), "Head") for p in ps]


def e_u02(lod):
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod, helmet=True, tris=(420, 150, 36)) + hands(lod) + leaf_helm(lod)
    ps += [torso(f, [(-.05, .012), (.5, .012), (.97, .008), (1.04, .0), (1.12, -.05)], n, "quarter", smooth=70)]
    if lod < 2:
        for i, (t, q) in enumerate(((.06, .026), (.27, .030), (.48, .036))):  # overlapping bands of bark
            ps.append(splinter(torso(f, [(t, q + .012), (t + .24, q)], n, "bark", smooth=30), i, .025))
        ps.append(torso(f, [(.70, .046), (.90, .036), (.99, .012)], n, "bark", smooth=40))
        p = S.place(leaf(.34, .20, "cloth", bend=-.25, tint=1, n=3), aim((0, 1.09, .172), (0, 1, .10), (0, 0, 1)))
        ps.append({**p, "w": trunk(p["v"])})
    else:
        ps[-1] = torso(f, [(-.05, .02), (.6, .045), (1.02, .01)], n, "bark", smooth=50)
    ps += leaf_skirt(lod, tint=1, length=.40, out=.28, r=(.156, .126), width=.19) + belt(lod, "wood", r=.152) + boots(f, lod, "leather", .10)
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps.append(limb(f, "thigh", "calf", ["thigh"], [(-.02, .008), (.5, .008), (1.02, .01)], pick(lod, 8, 5, 4), "quarter", s, smooth=70))
        ps.append(limb(f, "upperarm", "lowerarm", ["upperarm"], [(-.02, .010), (.5, .010), (1.02, .008)], pick(lod, 8, 5, 4), "quarter", s, smooth=70))
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(-.02, .020), (.3, .022), (.95, .014)], pick(lod, 8, 5, 4), "bark", s, smooth=30))
        ps.append(limb(f, "calf", "foot", ["calf"], [(-.05, .034), (.12, .030), (.70, .022)], pick(lod, 8, 5, 4), "bark", s, smooth=30))
        ps += bark_pad(s, lod, .100, 3)
        if lod == 0:
            for t in (.25, .5, .75):
                a = B["lowerarm_" + s] + (B["hand_" + s] - B["lowerarm_" + s]) * t
                ps.append(thorn(a + [0, .0, -.050], (sg * -.5, .1, -1), .065, "wood", "lowerarm_" + s, lod))
    return ps + [keep(S.place(thorn_spear(lod), GR, "hand_r")), keep(U.on_forearm(leaf_shield(lod)))]


def bark_pad(s, lod, r, thorns, layers=2, moss=False, lift=.028):
    sg = 1 if s == "l" else -1
    c = B["upperarm_" + s] + [sg * .012, lift, 0]
    w = lambda v: np.eye(len(BONES))[IDX["clavicle_" + s]] * .5 + np.eye(len(BONES))[IDX["upperarm_" + s]] * .5 + np.zeros((len(v), 1))
    out = []
    rng = np.random.default_rng(3)
    for i in range(pick(lod, layers, layers, 1)):
        rr = r * (1 - .10 * i)
        n = pick(lod, 9, 7, 5)
        m = aim(c + [sg * .05 * i, -.032 * i, 0], (sg * .36, 1, 0), (0, 0, 1))
        dome = S.lathe([(rr * 1.10, -.040), (rr * 1.04, .004), (rr * .75, .048), (0, .070)], n, "bark", rz=1.1, smooth=35)
        dome = splinter(dome, i, .030)
        out.append(skin(S.place(dome, m), w))
        if lod == 0:
            out.append(skin(S.place({**dome, "v": dome["v"] * [.97, 1, .97] - [0, .006, 0], "f": dome["f"][:, ::-1], "uv": dome["uv"][:, ::-1]}, m), w))
    for i in range(pick(lod, thorns, thorns, 1)):
        a = (i - (thorns - 1) / 2) * .8 if lod < 2 else 0
        out.append(thorn(c + [sg * .02, .052, a * .06], (sg * .75, 1, a), r * 1.15, "wood", w, lod))
    if moss and lod < 2:
        for i in range(4):
            a = i * 1.5 + .5
            out.append(skin(S.place(leaf(.15, .085, "leaf" if i % 2 else "cloth", bend=.6, n=2, tint=i % 2 ^ 1), aim(c + [sg * .0, .066, 0], (np.sin(a) + sg * .3, .2, np.cos(a)), (0, -1, 0))), w))
    return out


def e_u03(lod):
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    t = pick(lod, 1, .32, .08)
    rp = lambda name, tint=0.0: slim(U.part(name, "ranger", tint), .88)
    under = U.cut(HE, (HE["w"][:, IDX["Head"]] + HE["w"][:, IDX["neck_01"]] > .6) & (HE["v"][:, 1] > 1.5) & ~((HE["v"][:, 1] > 1.735) | (HE["v"][:, 2] < 0)))
    ps = [(under, pick(lod, 400, 130, 22)), (U.part("Male_Ranger_Head_Hood", "ranger", 1.0), pick(lod, 400, 150, 40))] + ears(lod, k=1.12)
    ps += [(p, pick(lod, 60, 16)) for p in U.face] if lod < 2 else []
    if lod < 2:
        ps += [(rp("Male_Ranger_Body", .9), int(700 * t)), (rp("Male_Ranger_Legs"), int(360 * t))]
        ps += [torso(f, [(-.03, .032), (.05, .033)], n, "gold")]
    else:
        ps += [torso(f, [(-.06, .03), (.5, .02), (1.02, .01)], 6, "cloth", tint=1, smooth=60)] + [limb(f, "thigh", "calf", ["thigh"], [(-.02, .01), (1.02, .01)], 4, "quarter", s, smooth=70) for s in "lr"]
    ps += [(rp("Male_Ranger_Arms"), int(380 * max(t, .12)))] + hands(lod)
    ps += leaf_skirt(lod, tint=1, length=.27, out=.30, r=(.150, .122), tiers=1, count=(8, 6, 5), width=.16) + leaf_pads("l", lod, "gold", 3, .19)
    ps += leaf_cape(lod) + boots(f, lod, "leather", .06) + elf_quiver(lod)
    if lod == 0:
        ps += [S.rigid(S.place(leaf(.10, .05, "gold", bend=.2, n=2), aim((0, 1.80, .095), (0, .9, -.5), (0, .3, 1))), "Head")]
    for s in "lr":
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.25, .026), (.9, .018)], pick(lod, 8, 5, 4), "gold" if s == "l" else "leather", s))
    return ps + [keep(S.place(elf_bow(lod), GL, "hand_l"))]


def mask(lod):
    """Wooden helm like a tree spirit's face, with burning eyes."""
    c = HEAD + [0, .012, 0]
    n = pick(lod, 13, 9, 6)

    def fld(p):
        q = mirrored(p) - [0, c[1], c[2]]
        d = join(.03, ell(q, (0, .04, -.01), (.115, .125, .138)), cap(q, (0, -.02, .04), (0, -.13, .072), .085, .045))
        d = join(.012, d, cap(q, (.015, .045, .140), (.085, .075, .098), .016))
        d = join(.012, d, cap(q, (0, .04, .135), (0, -.035, .155), .013))
        d = carve(.008, d, ell(q, (.045, .015, .135), (.032, .014, .045)))
        return carve(.006, d, cap(q, (0, -.082, .150), (.030, -.074, .125), .008))
    dark = lambda p, nn: np.where((np.linalg.norm((np.c_[np.abs(p[:, 0]), p[:, 1:]] - [.045, c[1] + .015, c[2] + .125]) / [.032, .016, .042], axis=1) < 1.03), "black", "bark")
    ps = [sculpt(fld, (-.15, 1.50, -.18), (.15, 1.92, .20), .0085, pick(lod, 520, 190, 46), dark, "Head", smooth=40)]
    for s in (-1, 1):
        e = c + np.array([s * .045, .014, .118])
        ps.append(S.rigid(S.lathe([(0, -.012), (.022, 0), (0, .012)], pick(lod, 6, 4), "glow", rz=.7, center=e) if lod < 2 else S.box((.04, .02, .01), "glow", e + [0, 0, .012]), "Head"))
    return ps


def e_u05(lod):
    f, n = FIT_HE, pick(lod, 13, 9, 6)
    ps = mask(lod) + antlers(lod, 1.0, (.070, 1.80, .0))
    ps.append(splinter(torso(f, [(.30, .066), (.55, .080), (.80, .074), (1.0, .030)], n, "bark", smooth=35), 1, .04))
    ps.append(splinter(torso(f, [(-.04, .050), (.12, .048), (.36, .056)], n, "bark", smooth=35), 2, .05))
    if lod < 2:
        ps.append(torso(f, [(.02, .064), (.10, .064)], n, "leather"))
        ps.append(S.rigid(S.lathe([(.15, -.05), (.12, .02), (.135, .07)], n, "bark", rz=1.05, center=(0, 1.50, -.03), double=True, smooth=30), "spine_03"))
        # Heart of light between splits in the breastplate.
        crack = [(-.028, 1.185, .178), (.012, 1.235, .190), (-.012, 1.285, .204), (.030, 1.335, .204), (.008, 1.395, .194)]
        side = [((.012, 1.235, .190), (.072, 1.262, .180)), ((-.012, 1.285, .204), (-.078, 1.335, .184)), ((.030, 1.335, .204), (.092, 1.375, .172))]
        for i, (a, b) in enumerate(list(zip(crack, crack[1:])) + side):
            ps.append(S.rigid(S.rod(np.add(a, [0, 0, .030]), np.add(b, [0, 0, .030]), .010 if i < 4 else .008, .010 if i < 3 else .003, "glow", 4), "spine_03"))
        for i in range(pick(lod, 5, 3)):
            a = (i - (pick(lod, 5, 3) - 1) / 2) * .55 + np.pi
            o = np.array([np.sin(a) * .15, 1.50, np.cos(a) * .13 - .03])
            ps.append(S.rigid(S.place(leaf(.24, .13, "leaf" if i % 2 else "cloth", bend=.5, tint=i % 2 ^ 1), aim(o, (np.sin(a), .55, np.cos(a)), (np.sin(a), -1, np.cos(a)))), "spine_03"))
    ps += leaf_skirt(lod, tint=1, length=.46, out=.24, r=(.172, .145), width=.22) + leaf_cape(lod, .42, .34, 5, seed=5)
    for s in "lr":
        ps += bark_pad(s, lod, .135, 2, 3 if lod == 0 else 2, True, .04)
        m = pick(lod, 9, 6, 4)
        ends = lambda *prof: prof if lod < 2 else prof[::len(prof) - 1]
        ps.append(limb(f, "upperarm", "lowerarm", ["upperarm"], ends((.0, .022), (.5, .024), (1.04, .020)), m, "quarter", s, smooth=60))
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], ends((-.06, .040), (.25, .040), (.7, .026), (1.0, .038)), m, "bark", s, smooth=35))
        ps.append(limb(f, "thigh", "calf", ["thigh"], ends((-.02, .02), (.5, .022), (1.0, .022)), m, "bark", s, smooth=40))
        ps.append(limb(f, "calf", "foot", ["calf"], ends((-.10, .040), (.0, .056), (.3, .034), (.75, .030), (1.05, .050)), m, "bark", s, smooth=35))
        x, sg = L("foot", s)[0], 1 if s == "l" else -1
        # Feet of spreading roots.
        for a, r in (((-.35, .15)), (.05, .17), (.5, .15), (np.pi, .11))[:pick(lod, 4, 4, 1)]:
            a = a * sg
            w = (lambda v, s=s: S.rigid({"v": v}, "foot_" + s)["w"])
            ps.append(sweep([(x, .085, -.07), (x + np.sin(a) * r * .5, .055, -.05 + np.cos(a) * r * .55), (x + np.sin(a) * r, .012, -.03 + np.cos(a) * r)], [.055, .040, .012] if lod < 2 else [.06, .05, .03], pick(lod, 5, 4, 3), "bark", w, up=(0, 1, 0)))
        ps += [S.rigid(S.lathe([(.052, .02), (.062, .10)], m, "bark", center=(x, 0, -.07)), "foot_" + s)] if lod < 2 else []
    return ps + hands(lod) + [keep(S.place(leaf_sword(lod, 1.0, .062, .07, True), GR, "hand_r")), keep(U.on_forearm(stump_shield(lod), .02))]


def e_u12(lod):
    """Hero: the lord of the woods, tall antlers, golden leaves, a long cape of leaves."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod) + antlers(lod, 1.3, (.066, 1.80, -.01), "gold") + (circlet(lod) if lod < 2 else [])
    ps += [torso(f, [(-.06, .020), (.2, .022), (.45, .024), (.72, .028), (.97, .010)], n, "quarter", smooth=70)]
    ps += [torso(f, [(.28, .040), (.52, .046), (.74, .050), (.92, .026)], n, "gold", smooth=40)]
    if lod < 2:
        for s in (-1, 1):
            p = S.place(leaf(.30, .15, "leaf", bend=-.35, n=3), aim((s * .02, 1.17, .165), (s * .42, 1, .10), (0, 0, 1)))
            ps.append({**p, "w": trunk(p["v"])})
        for x in (-.075, .075):  # long hair over the back
            ps.append(sweep([(x * .6, 1.76, -.10), (x, 1.62, -.15), (x * 1.3, 1.40, -.205), (x * 1.2, 1.20, -.24)], [.045, .052, .040, .004], pick(lod, 6, 4), "hair", back_hair))
    ps += leaf_skirt(lod, tint=1, length=.62, out=.22, r=(.165, .140), width=.22) + belt(lod, "gold", r=.160) + leaf_cape(lod, .16, .40, 5, seed=8)
    ps += leaf_pads("l", lod, "gold", 3, .25) + leaf_pads("r", lod, "gold", 3, .25) + boots(f, lod, "leather", .05)
    for s in "lr":
        m = pick(lod, 9, 6, 4)
        ps.append(limb(f, "upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.08, .014), (.5, .020), (1.04, .016)], m, "quarter", s, smooth=60))
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(-.05, .018), (.4, .016), (.98, .012)], m, "leather", s, smooth=60))
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.45, .026), (.86, .024)], m, "gold", s))
        ps.append(limb(f, "thigh", "calf", ["thigh"], [(-.02, .010), (.5, .010), (1.05, .010)], m, "leather", s, smooth=70))
    return ps + hands(lod) + [keep(S.place(leaf_sword(lod, 1.0, .062, .07, True), GR, "hand_r"))]


SRC_ALL = "Quaternius (CC0) body, hair and animations; armour, leaves and weapons generated"
M, F = U.MOVES, U.SUFFER
UNITS = {
    "E-U01": dict(name="Blade Dancer", make=e_u01, states=["sword_idle", "run", "attack_slash", "attack_backhand", "attack_finisher", "attack_lunge"], clips=["sword_idle"] + M + U.SWORD + F, source=SRC_ALL),
    "E-U02": dict(name="Thorn Guard", make=e_u02, states=["spear_idle", "spear_run", "spear_attack", "spear_high", "spear_low", "attack_bash"], clips=U.CLIPS["H-U02"], source=SRC_ALL),
    "E-U03": dict(name="Elven Archer", make=e_u03, states=["bow_idle", "bow_run", "bow_shoot", "bow_shoot", "bow_high", "bow_snap"], clips=U.CLIPS["H-U03"], source="Quaternius (CC0) body, ranger outfit and animations; leaves, ears and bow generated"),
    "E-U05": dict(name="Bark Knight", make=e_u05, states=["block", "shield_run", "attack_chop", "attack_overhead", "attack_finisher", "attack_bash"], clips=U.CLIPS["H-U05"], source=SRC_ALL)}
UNITS["E-U12"] = dict(name="Elf Lord", make=e_u12, states=UNITS["E-U01"]["states"], clips=UNITS["E-U01"]["clips"], source=SRC_ALL)
WEAPONS = {"E-W14": ("Heartwood hammer", U.war_hammer("bark", "wood", "gold", "gold")), "E-W01": ("Willow blade", leaf_sword()), "E-W02": ("Thorn spear", thorn_spear()), "E-W03": ("Golden recurve bow", elf_bow()), "E-W05": ("Heartwood greatsword", leaf_sword(0, 1.0, .062, .07, True)),
           "E-W06": ("Leaf shield", leaf_shield()), "E-W07": ("Stump shield", stump_shield())}
if __name__ == "__main__":
    write(U.OUT, "Elf", ElfRig(), LOOKS, RECOLOUR, UNITS, WEAPONS)
