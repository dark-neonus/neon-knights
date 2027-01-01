"""Necropolis units. Run: scripts/races.sh necropolis [unit ids]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from clips import NecroRig

GR, GL = U.GR, U.GL
OUTF = OUTFIT + "Textures/"
LOOKS = {  # tile: (colour, pattern, contrast, team tint)
    "steel": ((.42, .40, .40), "rust", .5, 0), "darksteel": ((.30, .29, .33), "rust", .5, 0), "mail": ((.34, .31, .30), "rings", .4, 0),
    "gold": ((.50, .40, .20), "metal", .5, 0), "leather": ((.23, .17, .14), "plain", .6, 0), "wood": ((.27, .21, .17), "grain", .7, 0),
    "cloth": ((.55, .55, .55), "weave", .9, 1), "quarter": ((.30, .27, .25), "weave", .9, 0), "bone": ((.83, .77, .62), "plain", .45, 0),
    "bark": ((.56, .48, .35), "plain", .6, 0), "leaf": ((.52, .16, .15), "plain", .8, 0), "black": ((.07, .07, .08), "plain", .4, 0),
    "eye": ((.37, .39, .29), "plain", .7, 0), "hair": ((.16, .14, .13), "grain", .8, 0), "white": ((.88, .85, .77), "plain", .3, 0),
    "glow": ((.35, 1.0, .42), "plain", .1, 0), "kinds": {"bone": "bone", "bark": "bone", "eye": "flesh", "leaf": "flesh", "black": "hide"}}
OLDBONE, FLESH = "bark", "leaf"
RECOLOUR = {"skin": (BASE + "Base Characters/Textures/T_Superhero_Male_Ligh.png", lambda c: graded(c, (.46, .56, .40), .25, .95)),
            "peasant": (OUTF + "Peasant/T_Peasant_BaseColor.png", lambda c: graded(c, (.50, .46, .40), .3, .75)),
            "ranger": (OUTF + "Ranger/T_Ranger_BaseColor.png", lambda c: graded(c, (.46, .44, .42), .3, .8))}
_cache = {}


def skull_field(p):
    q = mirrored(p)
    d = join(.03, ell(q, (0, 1.742, -.022), (.092, .092, .115)), ell(q, (0, 1.672, .045), (.062, .055, .058)))
    d = join(.02, d, cap(q, (.056, 1.672, .062), (.082, 1.685, -.01), .016, .012), cap(q, (0, 1.625, .062), (.026, 1.63, .052), .024))
    d = join(.015, d, cap(q, (.012, 1.728, .092), (.062, 1.732, .062), .013))  # brow
    d = carve(.008, d, ell(q, (.036, 1.692, .100), (.028, .026, .040)))
    d = carve(.006, d, ell(q, (.085, 1.665, .012), (.020, .030, .034)))
    return carve(.004, d, cap(q, (0, 1.665, .112), (.009, 1.648, .112), .010, .009))


def skull_mat(c, n):
    q = np.abs(c[:, 0])
    eye = np.linalg.norm((np.c_[q, c[:, 1:]] - [.036, 1.692, .088]) / [.027, .025, .034], axis=1) < 1.02
    nose = (q < .015) & (c[:, 1] > 1.640) & (c[:, 1] < 1.676) & (c[:, 2] < .1055) & (c[:, 2] > .08)
    return np.where(eye | nose, "black", "bone")


def skull(lod, eyes=True, jaw=True, tris=None):
    key = ("skull", lod, eyes, jaw, tris)
    if key in _cache:
        return _cache[key]
    ps = [sculpt(skull_field, (-.13, 1.57, -.16), (.13, 1.86, .15), .0065, tris or pick(lod, 620, 210, 54), skull_mat, "Head", smooth=50)]
    if jaw:
        half = [(.066, 1.648, .0), (.062, 1.598, .012), (.040, 1.578, .066), (0, 1.574, .084)]
        path = half + [(-x, y, z) for x, y, z in half[-2::-1]]
        ps.append(sweep(path if lod < 2 else path[1::2], [.010, .014, .016, .019, .016, .014, .010] if lod < 2 else .018, pick(lod, 6, 4, 3), "bone", "Head", flat=.8))
        if lod < 2:
            for y0, y1, z, n in ((1.612, 1.594, .083, 5), (1.589, 1.603, .086, 4)):
                if lod == 1:
                    ps.append(S.rigid(S.box((.055, .012, .012), "white", (0, (y0 + y1) / 2, z)), "Head"))
                    continue
                for i in range(n):
                    a = (i - (n - 1) / 2) * .0135
                    ps.append(spike((a, y0, z - 3 * a * a * 6), (a, y1, z - 3 * a * a * 6), .0075, "white", "Head", smooth=20))
    if eyes:
        for s in (-1, 1):
            c = np.array([s * .036, 1.691, .078])
            if lod < 2:
                ps.append(S.rigid(S.lathe([(0, -.015), (.015, 0), (0, .015)], pick(lod, 6, 4), "glow", center=c), "Head"))
            else:
                ps.append(S.rigid(S.box((.03, .026, .004), "glow", c + [0, 0, .016]), "Head"))
    _cache[key] = ps
    return ps


def big(ps, k=1.13):
    """Oversized heads read better from afar."""
    o = np.array([0, 1.60, -.02])
    return [{**p, "v": o + (p["v"] - o) * k} for p in ps]


def bone(a, b, bone_name, r=.017, knob=.030, segs=6, mat="bone", lod=0):
    r, knob = r * 1.25, knob * 1.18
    a, b = np.array(a, float), np.array(b, float)
    if lod == 2:
        return sweep([a, b], [knob * .9, knob * .8], 3, mat, bone_name, caps=False)
    t, k = ([0, .05, .17, .5, .84, .95, 1], [.75, 1.0, r / knob * 1.15, r / knob, r / knob * 1.1, 1.0, .7]) if lod == 0 else ([0, .1, .5, .9, 1], [.8, .95, r / knob, .95, .7])
    return sweep([a + (b - a) * q for q in t], [knob * q for q in k], segs if lod == 0 else 4, mat, bone_name)


def ribcage(lod, dark=True):
    out = []
    top, bot = 1.445, 1.175
    n = pick(lod, 6, 5, 0)
    for i in range(n):
        t = i / (n - 1)
        y = top + (bot - top) * t
        rx, rz = .150 * (1 - .55 * abs(t - .45) ** 1.8) - .03 * (t < .1), .108 * (1 - .3 * abs(t - .5))
        zc = -.022
        for s in (-1, 1):
            end = 2.72 if i < n - 2 else 2.05 - .25 * (i - n + 2)  # floating ribs stop at the side
            a = np.linspace(.10, end, pick(lod, 7, 5))
            path = [(s * rx * np.sin(q), y + .028 * np.cos(q) - .035 * (q / 2.7) + .012, zc - rz * np.cos(q)) for q in a]
            r = np.interp(a, [0, 1.4, end], [.013, .019, .013])
            out.append(sweep(path, r, pick(lod, 4, 3), "bone", trunk, flat=.62, caps=lod == 0, up=(0, 1, 0)))
    if lod < 2:
        out.append(sweep([(0, 1.46, .062), (0, 1.40, .086), (0, 1.31, .092), (0, 1.25, .084)], [.026, .024, .020, .010], pick(lod, 6, 4), "bone", trunk, flat=.45))
    if dark:
        # Shrivelled dark core: keeps the chest solid from afar without hiding the ribs.
        out.append(skin(S.lathe([(0, 1.16), (.075, 1.2), (.112, 1.32), (.095, 1.42), (0, 1.47)] if lod < 2 else [(.05, 1.17), (.145, 1.32), (.10, 1.46)], pick(lod, 8, 6, 6),
                                "black" if lod < 2 else OLDBONE, rz=.68, center=(0, 0, -.02)), trunk))
    return out


def vertebrae(lod):
    joints = np.array([(0, 1.0, -.045), B["spine_01"] - [0, 0, .035], B["spine_02"] - [0, 0, .05], B["spine_03"] - [0, 0, .075], B["neck_01"] - [0, 0, .02], (0, 1.62, -.025)])
    if lod == 2:
        return [sweep(joints[[0, 2, 4, 5]], [.035, .028, .026, .024], 3, "bone", spine_w, caps=False)]
    s = np.linspace(0, len(joints) - 1, pick(lod, 25, 13))
    c = np.stack([np.interp(s, range(len(joints)), joints[:, k]) for k in range(3)], 1)
    out = [sweep(c, [.034 if i % 2 else .019 for i in range(len(c))], pick(lod, 6, 4), "bone", spine_w, smooth=30)]
    if lod == 0:
        for q in c[7:21:2]:
            out.append(spike(q - [0, 0, .015], q - [0, .02, .055], .010, OLDBONE, spine_w, 3))
    return out


def spine_w(v):
    w = np.zeros((len(v), len(BONES)))
    names, ys = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"], [1.03, 1.12, 1.24, 1.40, 1.55, 1.62]
    for i, b in enumerate(names):
        w[:, IDX[b]] = np.interp(v[:, 1], ys, np.eye(6)[i])
    return w


def pelvis(lod):
    if lod == 2:
        return [S.rigid(S.lathe([(.04, .92), (.125, 1.0), (.06, 1.06)], 5, "bone", rz=.6, center=(0, 0, -.04)), "pelvis")]

    def f(p):
        q = mirrored(p)
        d = join(.02, ell(q, (.085, 1.015, -.045), (.062, .068, .035)), ell(q, (0, 1.0, -.075), (.05, .055, .03)), cap(q, (.10, .965, -.035), (0, .930, .012), .028, .020))
        return carve(.012, d, ell(q, (0, 1.0, .0), (.055, .055, .055)))
    key = ("pelvis", lod)
    if key not in _cache:
        _cache[key] = [sculpt(f, (-.18, .88, -.13), (.18, 1.11, .07), .0085, pick(lod, 190, 80), "bone", "pelvis", smooth=60)]
    return _cache[key]


def hand(s, lod):
    side = "_" + s
    h = B["hand" + side]
    p = lambda f, k: (U.rig.fingers[f"{f}_0{k}{side}"] @ U.rig.bind[f"{f}_0{k}{side}"])[:3, 3]
    if lod == 2:
        return [sweep([h, p("middle", 1)], [.032, .045], 4, "bone", "hand" + side)]
    out = []
    for f in ("index", "middle", "ring", "pinky"):
        a, b, c = p(f, 1), p(f, 2), p(f, 3)
        tip = c + (c - b) * .55
        path = [h + (a - h) * .12, a, b, c, tip] if lod == 0 else [h, a, b, c]
        out.append(sweep(path, [.009, .0135, .0125, .0115, .007][:len(path)], pick(lod, 4, 3), "bone", "hand" + side, caps=False, smooth=40))
    t = [p("thumb", k) for k in (1, 2, 3)]
    out.append(sweep([h, *t], [.010, .013, .012, .009], pick(lod, 4, 3), "bone", "hand" + side, caps=False, smooth=40))
    return out


def foot(s, lod):
    x = B["foot_" + s][0]
    sg = 1 if s == "l" else -1
    w = lambda v: (lambda t: np.eye(len(BONES))[IDX["ball_" + s]] * t + np.eye(len(BONES))[IDX["foot_" + s]] * (1 - t))(np.clip((v[:, 2:3] - .03) / .05, 0, 1))
    if lod == 2:
        return [sweep([(x, .03, -.14), (x + sg * .01, .025, .13)], [.032, .035], 3, "bone", w, up=(0, 1, 0))]
    out = [sweep([(x, .022, -.148), (x, .035, -.115), (x, .07, -.08), (x, .05, -.02)], [.022, .030, .034, .024], pick(lod, 6, 4), "bone", w)]
    for i in range(pick(lod, 4, 3)):
        a = (i / (pick(lod, 4, 3) - 1) - .4) * sg
        out.append(sweep([(x + a * .025, .055, -.03), (x + a * .06, .026, .05), (x + a * .07, .024, .09), (x + a * .072, .012, .135 - abs(a) * .03)], [.014, .0145, .013, .007], pick(lod, 4, 3), "bone", w))
    return out


def arm(s, lod, fore=True):
    a, e, h = B["upperarm_" + s], B["lowerarm_" + s], B["hand_" + s]
    out = [bone(a, e, "upperarm_" + s, .0185, .034, 6, lod=lod)]
    if fore:
        if lod == 0:
            out += [bone(e + [0, .004, .012], h + [0, .004, .014], "lowerarm_" + s, .0125, .021, 5), bone(e + [0, -.004, -.014], h + [0, -.004, -.014], "lowerarm_" + s, .0115, .021, 5)]
        else:
            out.append(bone(e, h, "lowerarm_" + s, .020, .028, 4, lod=lod))
    return out


def leg(s, lod, thigh=True, shin=True):
    a, k, f = B["thigh_" + s], B["calf_" + s], B["foot_" + s]
    out = []
    if thigh:
        out.append(bone(a, k + [0, .012, 0], "thigh_" + s, .023, .041, 6, lod=lod))
    if shin:
        out.append(bone(k + [0, -.012, 0], f, "calf_" + s, .019, .036, 6, lod=lod))
        if lod == 0:
            sg = 1 if s == "l" else -1
            out += [bone(k + [sg * .030, -.04, -.012], f + [sg * .024, .0, 0], "calf_" + s, .009, .015, 4),
                    S.rigid(S.lathe([(0, -.026), (.024, 0), (0, .026)], 5, "bone", rz=.7, center=k + [0, 0, .036]), "calf_" + s)]
    return out


def shoulders(lod):
    out = []
    for s in "lr":
        sg = 1 if s == "l" else -1
        if lod < 2:
            w = between("spine_03", "clavicle_" + s, 0, sg * .05, 0) if s == "l" else between("clavicle_r", "spine_03", -.05, 0, 0)
            out.append(sweep([(sg * .012, 1.462, .062), (sg * .09, 1.485, .052), (sg * .16, 1.487, .0), (sg * .218, 1.48, -.05)], [.014, .012, .013, .020], pick(lod, 5, 3), "bone", w))
            blade = np.array([(sg * .06, 1.47, -.115), (sg * .185, 1.475, -.095), (sg * .10, 1.30, -.135)])
            v = np.vstack([blade, blade.mean(0) + [0, 0, -.022]])
            f = np.array([(1, 0, 3), (2, 1, 3), (0, 2, 3), (0, 1, 2)])
            p = S.piece(v, f if s == "l" else f[:, ::-1], np.array([[(0, 0), (1, 0), (.5, 1)]] * 4), "bone", smooth=20)
            out.append(S.rigid(p, "clavicle_" + s))
        else:
            out.append(S.rigid(S.rod((sg * .03, 1.47, -.02), (sg * .22, 1.47, -.05), .025, .03, "bone", 3), "clavicle_" + s))
    return out


def skeleton(lod, head=True, ribs=True, hips=True, upper="lr", fore="lr", thighs="lr", shins="lr", feet="lr", hands="lr", collar=True):
    ps = vertebrae(lod)
    ps += big(skull(lod)) if head else []
    ps += ribcage(lod) if ribs else []
    ps += pelvis(lod) if hips else []
    ps += shoulders(lod) if collar else []
    for s in "lr":
        ps += arm(s, lod, s in fore) if s in upper else []
        ps += hand(s, lod) if s in hands else []
        ps += leg(s, lod, s in thighs, s in shins) if s in thighs or s in shins else []
        ps += foot(s, lod) if s in feet else []
    return ps


# --- cloth and armour -----------------------------------------------------------------------------------------------------
def loincloth(lod, y0=.60, y1=1.0, mat="cloth", tint=1.0, seed=1, back=True, wide=.105):
    """Torn strips in front and behind, hanging from a rope belt."""
    rng = np.random.default_rng(seed)
    out = []
    n, r = pick(lod, 5, 4, 2), pick(lod, 4, 2, 1)
    for sign in (1, -1)[:2 if back else 1]:
        rows = []
        for i in range(r + 1):
            t = i / r
            rows.append([(sign * a * (wide + .03 * t), y1 + (y0 - y1) * t + (rng.uniform(-.02, .13) if i == r else 0),
                          sign * (.088 + .05 * t - .35 * (a * wide) ** 2 * 10 * (1 - .4 * t) + .008 * (k % 2)) - .03) for k, a in enumerate(np.linspace(-1, 1, n + 1))])
        p = cloth(np.array(rows)[::-1], mat, tint=tint, smooth=60)
        out.append({**p, "w": legs_follow(p["v"], y0, y1, .9)})
    belt = S.lathe([(.128, -.018), (.135, 0), (.128, .018)], pick(lod, 12, 8, 5), "leather", rz=.80, center=(0, y1 + .005, -.034))
    out.append(S.rigid(belt, "pelvis"))
    return out


def tatters(lod, y0, y1, flare, mat="cloth", tint=1.0, seed=3, depth=.12):
    """Full torn skirt."""
    segs, rng = pick(lod, 14, 10, 6), np.random.default_rng(seed)
    rows = []
    for i, (t, k) in enumerate(((0, 0), (.4, .45), (1, 1))):
        rows.append([((.142 + flare * k) * np.sin(a) * (1 + .06 * k * (-1) ** j), y1 + (y0 - y1) * t + (rng.uniform(-.03, 1) * depth if i == 2 else 0),
                      (.118 + flare * k) * np.cos(a) * (1 + .06 * k * (-1) ** j) - .03) for j, a in enumerate(np.arange(segs) * 2 * np.pi / segs)])
    p = cloth(np.array(rows)[::-1], mat, closed=True, tint=tint, smooth=65)
    return [{**p, "w": legs_follow(p["v"], y0, y1, .95)}]


def shawl(lod, drop=.17, tint=1.0, mat="cloth", seed=4, r=.20):
    """Ragged cloth around the neck and shoulders."""
    segs, rng = pick(lod, 14, 10, 6), np.random.default_rng(seed)
    rows = []
    for i, (rr, y) in enumerate(((r + .035, 1.475 - drop), (r * .93, 1.462), (.105, 1.535), (.078, 1.55))):
        rows.append([(rr * 1.08 * np.sin(a) * (1 + .05 * (-1) ** j * (i == 0)), y + (rng.uniform(-.4, 1) * .08 if i == 0 else .012 * (-1) ** j * (i < 3)) + .02 * np.cos(a) * (i < 2) * -1,
                      rr * (.72 if i < 2 else .95) * np.cos(a) - .022) for j, a in enumerate(np.arange(segs) * 2 * np.pi / segs)])
    p = cloth(np.array(rows), mat, closed=True, tint=tint, smooth=60)
    return [skin(p, "spine_03")]


def pauldron(s, lod, r=.095, mat="steel", spikes=0, layers=2, lift=.015):
    sg = 1 if s == "l" else -1
    c = B["upperarm_" + s] + [sg * .015, lift, 0]
    out = []
    w = lambda v: np.eye(len(BONES))[IDX["clavicle_" + s]] * .45 + np.eye(len(BONES))[IDX["upperarm_" + s]] * .55 + np.zeros((len(v), 1))
    for i in range(layers if lod < 2 else 1):
        rr = r * (1 - .13 * i)
        m = aim(c + np.array([sg * .052 * i, -.028 * i, 0]), (sg * .32, 1, 0), (0, 0, 1))
        dome = S.lathe([(rr * 1.04, -.030), (rr * 1.02, .006), (rr * .78, .046), (0, .066)], pick(lod, 10, 7, 5), mat, rz=1.08, smooth=40)
        inner = S.lathe([(rr * 1.0, -.030), (0, .05)], pick(lod, 10, 7, 5), "black")
        inner = {**inner, "f": inner["f"][:, ::-1], "uv": inner["uv"][:, ::-1]}
        out += [skin(S.place(q, m), w) for q in ((dome, inner) if lod == 0 else (dome,))]
    for i in range(spikes):
        a = (i - (spikes - 1) / 2) * .75
        b = c + [sg * .03, .05, 0]
        out.append(spike(b + [0, 0, a * .06], b + np.array([sg * (.09 - .02 * abs(a)), .155 - .04 * abs(a), a * .13]), .024, "darksteel", w, pick(lod, 5, 4, 3)))
    return out


def helm(kind, lod):
    c = HEAD + [0, .022, -.012]
    n = pick(lod, 14, 9, 6)
    if kind == "sallet":  # rusty pot with a dented peak and neck guard
        ps = [S.lathe([(.112, .0), (.114, .045), (.102, .095), (.062, .135), (0, .158)], n, "steel", rz=1.18, center=c, smooth=40),
              S.lathe([(.110, .012), (.158, -.040), (.114, .028)], pick(lod, 9, 6, 4), "steel", rz=1.2, center=c, arc=(np.pi - 1.5, np.pi + 1.5), double=True, smooth=30)]
        if lod < 2:
            ps += [S.lathe([(.116, .0), (.117, .022)], n, "darksteel", rz=1.18, center=c), S.box((.018, .085, .012), "darksteel", c + [0, -.012, .134])]
        ps.append(S.rigid(spike(c + [0, .145, 0], c + [0, .265, -.03], .018, "darksteel", "Head", pick(lod, 5, 4, 3)), "Head"))
        return [S.rigid(p, "Head") for p in ps]
    if kind == "horned":  # open-faced helm of a grave knight with a crown of spikes and long horns
        ps = [S.lathe([(.120, -.02), (.122, .045), (.108, .10), (.066, .142), (0, .165)], n, "darksteel", rz=1.18, center=c, smooth=35)]
        for s in (-1, 1):  # cheek plates
            ps.append(S.lathe([(.090, -.150), (.116, -.09), (.122, -.01)], pick(lod, 5, 4, 3), "darksteel", rz=1.15, center=c, arc=(s * 1.42 - .80, s * 1.42 + .80), double=True, smooth=35))
            horn = [c + np.array(q) * [s, 1, 1] for q in ((.095, .07, .0), (.165, .095, -.005), (.225, .150, .015), (.245, .235, .035), (.225, .325, .040))]
            ps.append((keep if lod == 2 else dict)(sweep(horn if lod < 2 else horn[::2], [.032, .029, .023, .015, .003] if lod < 2 else [.032, .022, .003], pick(lod, 6, 5, 3), "bone", "Head")))
        ps.append(S.lathe([(.100, -.150), (.128, -.09), (.124, .0)], pick(lod, 7, 5, 4), "darksteel", rz=1.18, center=c, arc=(np.pi - 1.0, np.pi + 1.0), double=True, smooth=35))
        if lod < 2:
            ps += [S.lathe([(.125, .005), (.127, .032)], n, "gold", rz=1.18, center=c), S.box((.02, .11, .014), "gold", c + [0, -.01, .143])]
        return [S.rigid({k: v for k, v in p.items() if k != "w"} | {"w": None}, "Head") for p in ps]
    raise ValueError(kind)


def hood(lod, tint=1.0):
    """Deep ragged hood with a dark lining."""
    n = pick(lod, 9, 7, 5)
    rows = []
    # Rings run from the face opening to the back of the head.
    for z, rx, ry, cy, k in ((.118, .098, .128, 1.715, 0), (.10, .122, .150, 1.72, 0), (.02, .135, .158, 1.725, 0), (-.08, .125, .140, 1.72, 0), (-.155, .075, .085, 1.70, 0), (-.215, .012, .016, 1.665, 0)):
        rows.append([(rx * np.sin(a), cy + ry * np.cos(a) * (1.12 if abs(a) < .3 else 1), z + .02 * np.cos(a)) for a in np.linspace(-2.35, 2.35, n)])
    if lod == 2:
        rows = rows[1::2] + rows[-1:]
    out = S.grid(np.array(rows)[::-1], "cloth", closed=False, tint=tint, smooth=50)
    inn = S.grid(np.array(rows) * [pick(lod, .95, .88, .86), 1, 1] - [0, pick(lod, .006, .02, .02), 0], "black", closed=False, smooth=60)
    return [S.rigid(out, "Head"), S.rigid(inn, "Head")]


def boot(s, lod, mat="darksteel"):
    if lod == 2:
        return foot_block(s, mat)
    ps = [p for i, (p, _) in enumerate(U.boots(mat)) if (i < 2) == (s == "l")]
    return ps if lod == 0 else [(p, 60) for p in ps]


def foot_block(s, mat):
    return [S.rigid(S.box((.095, .085, .27), mat, (B["foot_" + s][0], .042, .0)), "foot_" + s)]


# --- weapons: grip at the origin, blade along +Y, knuckles towards +Z ---------------------------------------------------------
def notched(length, width, mat, seed, h=.085, broken=False, n=7, curve=0.0, teeth=.35):
    """Blade with a chipped edge."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n + 1):
        t = i / n
        k = 1 - .30 * t
        a, b = width * k * (1 - teeth * rng.random() * (0 < i)), width * k * (1 - teeth * rng.random() * (0 < i))
        rows.append([(.010 * k, h + t * length, curve * t * t), (0, h + t * length + rng.uniform(-.01, .01), a + curve * t * t), (-.010 * k, h + t * length, curve * t * t), (0, h + t * length, -b + curve * t * t)])
    y, z = h + length, curve
    tip = [(.002, y + .03, z + .3 * width), (0, y + (.05 if broken else .02), z + .75 * width), (-.002, y + .03, z + .3 * width), (0, y - (.05 if broken else -.0), z - .8 * width)] if broken else [(.001, y + 2.2 * width, z), (0, y + 2.2 * width, z + .002), (-.001, y + 2.2 * width, z), (0, y + 2.2 * width, z - .002)]
    return S.grid(np.array(rows + [tip]), mat, cap=(True, True), smooth=15)


def rusted_sword(lod=0):
    return S.merge([notched(.66, .036, "steel", 2, broken=True, n=pick(lod, 6, 4, 2)), S.box((.03, .028, .19), "darksteel", (0, .078, 0)),
                    S.rod((0, -.09, 0), (0, .07, 0), .015, .015, "leather", pick(lod, 6, 4, 3))] + ([S.lathe([(0, -.022), (.026, 0), (0, .022)], 5, "darksteel", center=(0, -.105, 0))] if lod < 2 else []))


def bone_spear(lod=0, length=2.45, grip=.42):
    lo, hi = -length * grip, length * (1 - grip)
    n = pick(lod, 6, 4, 3)
    ys = np.linspace(lo, hi, pick(lod, 7, 4, 2))
    shaft = [S.grid([[(.0165 * (1.35 if i % 2 else 1) * np.sin(a), y, .0165 * (1.35 if i % 2 else 1) * np.cos(a)) for a in np.arange(n) * 2 * np.pi / n] for i, y in enumerate(ys)], OLDBONE, cap=(True, True), smooth=50)]
    head = S.grid([[(.013 * k, y, 0), (0, y, a), (-.013 * k, y, 0), (0, y, -b)] for y, a, b, k in ((hi - .02, .018, .018, 1), (hi + .06, .060, .050, 1), (hi + .12, .038, .044, .9), (hi + .20, .036, .026, .7), (hi + .38, .002, .002, .1))], "bone", cap=(True, False), smooth=15)
    wrap = S.rod((0, hi - .10, 0), (0, hi + .02, 0), .026, .022, "leather", n)
    barb = [strip(spike((0, hi - .02, 0), (0, hi - .13, s * .10), .013, "bone", "hand_r", 4)) for s in (-1, 1)] if lod < 2 else []
    return S.merge(shaft + [head, wrap] + barb)


def bone_bow(lod=0, h=.76, string=True):
    """Two horns joined at the grip."""
    t = np.linspace(-1, 1, pick(lod, 15, 9, 5))
    a = np.abs(t)
    z = .06 - .16 * a ** 1.5 + .20 * np.maximum(a - .66, 0) ** 1.2 * 2.6
    c = np.stack([0 * t, t * h, z - .06], 1)
    r = .027 * (1 - .78 * a ** 1.4)
    n = pick(lod, 6, 4, 3)
    limbs = strip(sweep(c, r, n, "bone", "hand_l", up=(1, 0, 0)))
    ps = [limbs, *([S.rod(c[0] * [1, .97, 1], c[-1] * [1, .97, 1], .003, .003, "white", 3)] if string else []), S.rod((0, -.065, 0), (0, .065, 0), .030, .030, "leather", n)]
    if lod < 2:
        ps += [strip(spike((0, s * y, z0), (0, s * (y + .06), z0 + .075), .012, "bone", "hand_l", 4)) for s in (-1, 1) for y, z0 in ((.22, .0), (.40, -.035))]
    return S.merge(ps)


def coffin(lod=0):
    """Coffin lid carried as a tall shield."""
    o = [(-.13, -.60), (.13, -.60), (.27, .28), (.17, .54), (-.17, .54), (-.27, .28)]
    k = .93
    ps = [plate(o, .045, "wood", None, 0.012), plate([(x * .62, y * .74) for x, y in o], .01, "cloth", None, .004, tint=1)]
    ps[1]["v"][:, 2] += .022
    if lod < 2:
        n = len(o)
        for i in range(n):
            a, b = np.array([*o[i], .008]), np.array([*o[(i + 1) % n], .008])
            ps.append(S.rod(a * [k, k, 1], b * [k, k, 1], .022, .022, "steel", 4))
        sk = [strip(p) for p in skull(1, eyes=False, jaw=False, tris=pick(lod, 320, 90))]
        m = np.eye(4)
        m[:3, :3] *= .92
        m[:3, 3] = [0, .18 - 1.70 * .92, .035]
        ps += [S.place(p, m) for p in sk]
        ps += [S.place(strip(bone((-.15, -.30, .04), (.15, -.06, .04), "hand_r", .014, .026, lod=1)), np.diag([s, 1, 1, 1.0])) for s in (-1, 1)]
    return S.merge(ps)


def skull_shield(lod=0):
    """Round iron shield with a horned skull."""
    n = pick(lod, 14, 10, 6)
    a = np.arange(n) * 2 * np.pi / n
    flat = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    face = S.place(S.lathe([(0, -.03), (.36, -.03), (.375, -.01), (.36, .0)] if lod < 2 else [(0, -.03), (.375, -.02), (.33, .006)], n, "darksteel", smooth=30), flat)
    front = S.place(S.lathe([(.335, .004), (.18, .035), (0, .05)] if lod < 2 else [(.335, .004), (0, .05)], n, "cloth", tint=1, smooth=50), flat)
    ps = [face, front]
    if lod < 2:
        ps.append(S.place(S.lathe([(.375, -.012), (.372, .018), (.325, .02)], n, "steel", smooth=25), flat))
        m = np.eye(4)
        m[:3, :3] *= 1.55
        m[:3, 3] = [0, -.02 - 1.69 * 1.55, .055]
        ps += [S.place(strip(p), m) for p in skull(1, eyes=False, jaw=False, tris=pick(lod, 480, 90))]
        ps += [strip(spike((.36 * np.sin(q), .36 * np.cos(q), 0), (.47 * np.sin(q), .47 * np.cos(q), .02), .028, "darksteel", "hand_l", 4)) for q in a[::2] + a[0]]
    return S.merge(ps)


def grave_blade(lod=0):
    """Broad serrated two-edged sword of the grave knights."""
    guard = [strip(sweep([(0, .10, 0), (0, .12, s * .08), (0, .17, s * .15)], [.022, .019, .004], pick(lod, 5, 4, 3), "bone", "hand_r")) for s in (-1, 1)]
    return S.merge([notched(.92, .068, "darksteel", 6, h=.11, n=pick(lod, 9, 5, 2), teeth=.42), *guard, S.rod((0, -.12, 0), (0, .11, 0), .017, .017, "leather", pick(lod, 6, 4, 3)),
                    S.box((.012, .30, .028), "glow", (0, .30, 0)), S.lathe([(0, -.03), (.032, 0), (0, .03)], pick(lod, 6, 4, 3), "bone", center=(0, -.14, 0))])


def bone_quiver(lod):
    m = np.eye(4)
    c, s = np.cos(.45), np.sin(.45)
    m[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    m[:3, 3] = (-.05, 1.30, -.215)
    if lod == 2:
        return [S.place(S.rod((0, -.3, 0), (0, .42, 0), .05, .06, "leather", 4), m, "spine_03")]
    if lod == 1:
        ps = [S.rod((0, -.3, 0), (0, .27, 0), .045, .06, "leather", 5)] + [S.box((.04, .16, .04), "white", (.024 * x, .36, .024 * z)) for x, z in ((-1, -1), (1, -.4), (0, 1))]
        return [S.place(p, m, "spine_03") for p in ps]
    return [S.place(S.quiver(), m, "spine_03")]


# --- units ----------------------------------------------------------------------------------------------------------------
def n_u01(lod):
    return skeleton(lod) + loincloth(lod) + sash(lod) + pauldron("l", lod, .100, layers=2) + [keep(S.place(rusted_sword(lod), GR, "hand_r"))]


def sash(lod):
    """Torn strip of cloth from the right shoulder to the left hip."""
    n = pick(lod, 9, 6, 3)
    rows = []
    for front in (1, -1):
        r = []
        for i in range(n):
            t = i / (n - 1)
            x, y = -.13 + .25 * t, 1.475 - .42 * t
            z = front * (.075 + .062 * np.sin(np.pi * np.clip(t * .9 + .08, 0, 1))) - .025
            r.append([(x - .035, y - .025, z), (x + .035, y + .028, z + front * .004)])
        rows.append(np.array(r)[::front])
    p = cloth(np.concatenate(rows), "cloth", tint=1, smooth=60)
    return [{**p, "w": trunk(p["v"])}]


def zombie(lod):
    t = pick(lod, 1, .3, .075)
    ps = [(U.heads, int(520 * t)), (U.cut(U.hands, U.hands["v"][:, 0] < 0), int(200 * t)), (U.peasant_body, int(620 * t)), (U.peasant_legs, int(460 * t)), (U.peasant_arms, int(260 * t))]
    ps = [({**p, "v": slim(p, .93)["v"]}, n) for p, n in ps]
    if lod == 2:  # the shirt falls apart when collapsed this far
        ps[2] = (U.torso([(-.06, .02), (.5, .015), (.95, .0), (1.06, -.05)], 6, "cloth", smooth=60, tint=1), 99)
    has = lambda *n: U.bw[:, [IDX[b + s] for b in n for s in ("_l", "_r")]].sum(1) > .3
    ps += [(U.cut(U.body, has("calf", "foot", "ball")), int(520 * t)), (U.cut(U.body, has("lowerarm") & ~has("hand") & (U.body["v"][:, 0] < 0)), int(140 * t))]
    e, h = B["lowerarm_l"], B["hand_l"]  # one arm is bare bone
    ps += hand("l", lod) + ([bone(e + [-.03, .004, .014], h + [0, .004, .014], "lowerarm_l", .0125, .021, 5), bone(e + [-.03, -.004, -.014], h + [0, -.004, -.014], "lowerarm_l", .0115, .021, 5)] if lod == 0 else [bone(e, h, "lowerarm_l", .020, .028, 4, lod=lod)])
    for s in (-1, 1):
        c = np.array([s * .031, 1.697, .068])
        ps.append(S.rigid(S.lathe([(0, -.014), (.015, 0), (0, .014)], 5, "glow", center=c) if lod < 2 else S.box((.03, .02, .01), "glow", c + [0, 0, .008]), "Head"))
    if lod < 2:
        # Open belly with ribs, and hair in strands.
        ps += [skin(p, trunk) for p in wound(lod)]
        ps += [spike((x, 1.795 - abs(x), z), (x * 1.9, 1.66, z - .05), .022, "hair", "Head", 4) for x, z in ((-.06, -.05), (.06, -.05), (-.03, -.08), (.035, -.085), (0, -.09))]
    return ps + tatters(lod, .66, 1.0, .03, seed=8, depth=.16) + [S.rigid(S.lathe([(.158, -.02), (.158, .02)], pick(lod, 12, 8, 5), "leather", rz=.85, center=(0, 1.0, -.03)), "pelvis")]


def wound(lod):
    """Torn shirt over an open flank."""
    c = np.array([.045, 1.205, 0])
    r = [.085, .045, .10, .055, .078, .05, .105, .05, .09, .045]
    o = [(c[0] + q * .85 * np.cos(a), c[1] + q * np.sin(a)) for q, a in zip(r, np.arange(10) * np.pi / 5)]
    bow = lambda x: .128 - 1.3 * x ** 2
    hole = strip(plate(o, .006, FLESH, None, .001))
    hole["v"][:, 2] += bow(hole["v"][:, 0])
    ribs = [strip(sweep([(x, c[1] + d - .25 * (x - c[0]), bow(x) + z) for x, z in ((-.03, -.006), (.02, .010), (.07, .010), (.12, -.006))], [.006, .011, .011, .006], 4, "bone", trunk)) for d in (-.042, -.004, .034)]
    return [hole] + ribs


def n_u02(lod):
    ps = skeleton(lod, ribs=lod == 0 and True or lod > 0) + big(helm("sallet", lod)) + tatters(lod, .60, 1.02, .05, seed=2) + shawl(lod, .15, seed=5)
    ps.append(S.rigid(S.lathe([(.150, -.03), (.156, 0), (.150, .03)], pick(lod, 12, 8, 5), "leather", rz=.84, center=(0, 1.0, -.03)), "pelvis"))
    for s in "lr":
        ps += greave(s, lod)
    return ps + [keep(S.place(bone_spear(lod), GR, "hand_r")), keep(U.on_forearm(coffin(lod)))]


def greave(s, lod, mat="steel"):
    x, z = B["calf_" + s][0], B["calf_" + s][2]
    return [S.rigid(S.lathe([(.046, .16), (.058, .38), (.052, .50), (.062, .56)] if lod < 2 else [(.046, .08), (.062, .56)], pick(lod, 8, 5, 4), mat, center=(x, 0, z), smooth=40), "calf_" + s)]


def n_u03(lod):
    ps = skeleton(lod) + big(hood(lod)) + shawl(lod, .19, seed=7) + loincloth(lod, .66, 1.0, seed=6)
    ps += cape_n(lod, .74, .24, seed=4)
    return ps + bone_quiver(lod) + [keep(S.place(bone_bow(lod), GL, "hand_l"))]


def cape_n(lod, y0, w0, seed=1, y1=1.47, w1=.17, tear=.16, z0=-.27, z1=-.15):
    return [cape(y0, y1, w0, w1, z0, z1, pick(lod, 8, 6, 3), pick(lod, 6, 3, 2), tint=1, tear=tear, seed=seed)]


def n_u05(lod):
    # Far away only the face shows under the helm.
    ps = big((skull(lod) if lod < 2 else [S.rigid(S.box((.12, .16, .09), "bone", (0, 1.665, .06)), "Head")] + skull(2)[-2:]) + helm("horned", lod))
    ps += vertebrae(lod) if lod < 2 else []
    n = pick(lod, 14, 9, 6)
    f = U.torso
    ps += [f([(.10, .040), (.32, .052), (.60, .072), (.84, .055), (1.0, .015)], n, "darksteel", smooth=35)]
    ps += tatters(lod, .50, 1.03, .07, seed=9, depth=.14) + cape_n(lod, .30, .36, seed=2, w1=.25, tear=.22, z0=-.37, z1=-.245)
    if lod < 2:
        # Ribs of iron over the breastplate, tassets, gorget.
        for y in ((.34, .50, .66) if lod == 0 else (.5,)):
            ps.append(f([(y, .072 + .02 * (y > .4)), (y + .05, .080 + .02 * (y > .4))], n, "bone", arc=(-1.15, 1.15), smooth=25))
        ps += [f([(.05, .058), (.13, .058)], n, "leather"), S.rigid(S.lathe([(.135, -.045), (.112, .02), (.130, .07)], n, "darksteel", rz=1.05, center=(0, 1.515, -.03), double=True, smooth=30), "spine_03")]
        ps += [S.rigid(p, "pelvis") for p in tassets(lod)]
        m = np.eye(4)
        m[:3, :3] *= .55
        m[:3, 3] = [0, 1.035 - 1.69 * .55, .155]
        ps += [S.place(p, m, "pelvis") for p in skull(1, eyes=False, jaw=False)]
    for s in "lr":
        ps += pauldron(s, lod, .128, "darksteel", 3 if lod < 2 else 1, layers=3 if lod == 0 else 2, lift=.03)
        ps += (arm(s, lod, fore=False) + leg(s, lod, shin=False) if lod == 0 else []) + hand(s, lod) + greave(s, lod, "darksteel") + boot(s, lod)
        ps.append(U.limb("lowerarm", "hand", ["lowerarm"], [(.0, .036), (.3, .022), (.75, .016), (1.0, .040)], pick(lod, 9, 6, 4), "darksteel", s, smooth=35))
        ps.append(U.limb("upperarm", "lowerarm", ["upperarm"], [(.2, .008), (.6, .006), (1.04, .010)], pick(lod, 8, 5, 3), "mail", s))
        ps.append(U.limb("thigh", "calf", ["thigh"], [(.25, .006), (.6, .01), (.95, .012)], pick(lod, 9, 6, 4), "mail", s))
        if lod < 2:
            k = B["calf_" + s]
            ps.append(spike(k + [0, 0, .05], k + [0, .03, .15], .040, "steel", "calf_" + s, pick(lod, 6, 4)))
    return ps + [keep(S.place(grave_blade(lod), GR, "hand_r")), keep(U.on_forearm(skull_shield(lod), .02))]


def n_u12(lod):
    """Hero: the lich king, iron crown, torn robes to the ground."""
    n = pick(lod, 14, 9, 6)
    top = [S.rigid(p, "Head") for p in U.crown(HEAD + [0, .070, -.005], .100, pick(lod, 9, 7, 5), .15, "darksteel", 1.15)]
    ps = big(skull(lod) + top) + (vertebrae(lod) if lod < 2 else []) + ribcage(lod)
    ps += [U.torso([(-.02, .020), (.18, .030), (.40, .036)], n, "darksteel", smooth=35)]
    ps += tatters(lod, .10, 1.05, .15, seed=21, depth=.16) + tatters(lod, .45, 1.07, .12, "darksteel" if lod == 9 else "cloth", .0, seed=22, depth=.22)
    ps += cape_n(lod, .08, .44, seed=11, w1=.24, tear=.24, z0=-.42, z1=-.215) + shawl(lod, .15, 0.0, seed=12, r=.21)
    for s in "lr":
        ps += pauldron(s, lod, .135, "darksteel", 4 if lod < 2 else 2, layers=3 if lod == 0 else 2, lift=.03) + arm(s, lod) + leg(s, lod) + foot(s, lod) + hand(s, lod)
        ps.append(U.limb("lowerarm", "hand", ["lowerarm"], [(.35, .012), (.7, .014), (1.0, .036)], pick(lod, 9, 6, 4), "darksteel", s, smooth=35))
    return ps + [keep(S.place(grave_blade(lod), GR, "hand_r"))]


def tassets(lod):
    out = []
    for s in (-1, 1):
        q = strip(plate([(-.065, -.10), (0, -.15), (.065, -.10), (.07, .07), (-.07, .07)], .012, "darksteel", None, .018))
        out.append(S.place(q, aim((s * .115, .945, .105), (s * -.16, 1, -.22), (s * .55, .0, 1))))
        out.append(S.place(q, aim((s * .185, .945, -.03), (s * -.22, 1, 0), (s, .2, 0))))
    return out


SRC_BONES = "Generated skeleton, armour and weapons; animations Quaternius (CC0), adapted"
M, F = U.MOVES, U.SUFFER
UNITS = {
    "N-U01": dict(name="Skeleton", make=n_u01, states=["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"], clips=["sword_idle"] + M + U.SWORD + F, source=SRC_BONES),
    "N-U01b": dict(name="Zombie", make=zombie, states=["zombie_idle", "zombie_run", "claw_right", "claw_left", "claw_both", "claw_right"],
                   clips=["zombie_idle", "zombie_run", "zombie_walk", "claw_right", "claw_left", "claw_both", "zombie_attack"] + F, source="Quaternius (CC0) body, clothes and animations, recoloured; wounds, eyes and rags generated"),
    "N-U02": dict(name="Bone Spearman", make=n_u02, states=["spear_idle", "spear_run", "spear_attack", "spear_high", "spear_low", "attack_bash"], clips=U.CLIPS["H-U02"], source=SRC_BONES),
    "N-U03": dict(name="Skeleton Archer", make=n_u03, states=["bow_idle", "bow_run", "bow_shoot", "bow_shoot", "bow_high", "bow_snap"], clips=U.CLIPS["H-U03"], source=SRC_BONES),
    "N-U05": dict(name="Grave Knight", make=n_u05, states=["block", "shield_run", "attack_chop", "attack_overhead", "attack_finisher", "attack_bash"], clips=U.CLIPS["H-U05"], source=SRC_BONES)}
UNITS["N-U12"] = dict(name="Lich King", make=n_u12, states=UNITS["N-U01"]["states"], clips=UNITS["N-U01"]["clips"], source=SRC_BONES)
WEAPONS = {"N-W14": ("Tomb hammer", U.war_hammer("bone", "darksteel", "bone", "bone")), "N-W01": ("Rusted sword", rusted_sword()), "N-W02": ("Bone spear", bone_spear()), "N-W03": ("Horn bow", bone_bow()), "N-W05": ("Grave blade", grave_blade()),
           "N-W06": ("Coffin shield", coffin()), "N-W07": ("Skull shield", skull_shield())}
if __name__ == "__main__":
    write(U.OUT, "Necropolis", NecroRig(), LOOKS, RECOLOUR, UNITS, WEAPONS)
