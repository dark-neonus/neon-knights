"""All Necropolis units: the first ones (necropolis.py) and the later ones. Run: scripts/races.sh necropolis [unit ids]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from necropolis import *
from giants import *
from folk import *
import heroes
from more_clips import More
from giant_bodies import Abomination


class NecroMore(More, NecroRig):
    pass


CORPSE = "eye"  # tile of dead flesh
n_xbow = lambda lod: crossbow(lod, "wood", "bone", "darksteel", "white", bone=True)


def n_u04(lod):
    """Skeleton under a rusty pot, with a crossbow of bone."""
    ps = skeleton(lod) + big(helm("sallet", lod)) + loincloth(lod, .58, 1.0, seed=14) + shawl(lod, .16, seed=15) + pauldron("l", lod, .105) + greave("l", lod) + greave("r", lod)
    q = aim((-.17, .92, .0), (-.12, 1, -.12), (0, 0, 1))
    ps += [S.place(S.lathe([(.040, -.15), (.050, .12), (.044, .12)], pick(lod, 7, 5, 4), "leather", cap=(True, True)), q, "pelvis")] + ([S.place(S.box((.05, .07, .05), "bone", (0, .15, 0)), q, "pelvis")] if lod < 2 else [])
    m = aim((0, 1.20, -.175), (.25, 1, 0), (0, 0, -1))  # a coffin board on the back
    ps.append(S.place(strip(plate([(-.10, -.42), (.10, -.42), (.19, .16), (.12, .34), (-.12, .34), (-.19, .16)], .03, "wood", None, .008)), m, "spine_03"))
    return ps + [keep(S.place(n_xbow(lod), GR, "hand_r"))]


def dread_blade(lod=0):
    guard_ = [strip(sweep([(0, .12, 0), (0, .14, s * .11), (0, .21, s * .21)], [.026, .022, .004], pick(lod, 5, 4, 3), "bone", "hand_r")) for s in (-1, 1)]
    return S.merge([notched(1.18, .088, "darksteel", 9, h=.13, n=pick(lod, 10, 6, 2), teeth=.36), *guard_, S.rod((0, -.30, 0), (0, .13, 0), .018, .019, "leather", pick(lod, 6, 4, 3)),
                    lit(S.box((.030, .66, .026), "glow", (0, .50, 0))), S.lathe([(0, -.04), (.042, 0), (0, .04)], pick(lod, 6, 4, 3), "bone", center=(0, -.33, 0))])


def n_u06(lod):
    """Dread guard: a great skeleton in heavy black plate."""
    n = pick(lod, 14, 9, 6)
    f = U.torso
    ps = big((skull(lod) if lod < 2 else [S.rigid(S.box((.12, .16, .09), "bone", (0, 1.665, .06)), "Head")] + skull(2)[-2:]) + helm("horned", lod), 1.18) + (vertebrae(lod) if lod == 0 else [])
    ps += [f([(.10, .050), (.32, .070), (.60, .098), (.84, .080), (1.0, .020)], n, "darksteel", smooth=35), f([(-.06, .044), (.12, .050)], n, "mail")]
    ps += tatters(lod, .30, 1.03, .11, seed=31, depth=.22) + [cape(.16, 1.47, .46, .28, -.42, -.27, pick(lod, 8, 6, 3), pick(lod, 6, 3, 2), tint=1, tear=.26, seed=32)]
    if lod < 2:
        for y in ((.32, .46, .60, .74) if lod == 0 else (.4, .65)):  # ribs over the breastplate
            ps.append(f([(y, .092 + .026 * (y > .4)), (y + .05, .100 + .026 * (y > .4))], n, "bone", arc=(-1.05, 1.05), smooth=25))
        ps += [S.rigid(S.lathe([(.150, -.05), (.128, .02), (.158, .10)], n, "darksteel", rz=1.05, center=(0, 1.515, -.03), double=True, smooth=30), "spine_03")] + [S.rigid(p, "pelvis") for p in tassets(lod)]
        for i in range(pick(lod, 7, 5)):  # spikes on the collar
            a = np.pi + (i - (pick(lod, 7, 5) - 1) / 2) * .45
            o = V(np.sin(a) * .15, 1.60, np.cos(a) * .155 - .03)
            ps.append(spike(o, o + V(np.sin(a) * .06, .13, np.cos(a) * .06), .020, "bone", "spine_03"))
        m = np.eye(4)
        m[:3, :3] *= .70
        m[:3, 3] = [0, 1.02 - 1.69 * .70, .160]
        ps += [S.place(p, m, "pelvis") for p in skull(1, eyes=True, jaw=False)]
    k = pick(lod, 9, 6, 4)
    for s in "lr":
        ps += pauldron(s, lod, .165, "darksteel", 3 if lod < 2 else 1, layers=3 if lod == 0 else 2, lift=.045) + hand(s, lod) + boot(s, lod)
        ps += [U.limb("lowerarm", "hand", ["lowerarm"], [(-.06, .052), (.3, .040), (.75, .026), (1.0, .058)], k, "darksteel", s, smooth=35), U.limb("upperarm", "lowerarm", ["upperarm"], [(.1, .018), (.6, .016), (1.04, .018)], k, "mail", s),
               U.limb("thigh", "calf", ["thigh"], [(.0, .022), (.6, .034), (.98, .034)], k, "darksteel", s, smooth=35), U.limb("calf", "foot", ["calf"], [(-.02, .050), (.35, .046), (.95, .046)], k, "darksteel", s, smooth=35)]
        if lod < 2:
            q = B["calf_" + s]
            ps.append(spike(q + [0, .01, .06], q + [0, .06, .19], .050, "bone", "calf_" + s, pick(lod, 6, 4)))
    return ps + [keep(S.place(dread_blade(lod), GR, "hand_r"))]


def cross(lod=0):
    """Wooden grave cross torn from the ground, with chains and earth."""
    n = pick(lod, 7, 5, 4)
    ps = [S.rod((0, -.38, 0), (0, .20, 0), .032, .038, "wood", n), S.box((.105, 1.0, .125), "wood", (0, .62, 0)), S.box((.095, .125, .74), "wood", (0, .78, 0))]
    if lod < 2:
        ps += [S.box((.125, .03, .155), "darksteel", (0, y, 0)) for y in (.66, .90)] + [S.box((.115, .155, .03), "darksteel", (0, .78, z)) for z in (-.29, .29)]
        a = np.linspace(0, 2 * np.pi, pick(lod, 9, 6))
        ps += [strip(sweep([V(.085 * np.sin(q), .42 + sl * .09 * np.cos(q), .095 * np.cos(q)) for q in a], .014, 4, "darksteel", "hand_r", caps=False)) for sl in (-1, 1)]
        ps += [strip(spike((0, 1.10, z), (0, 1.22, z * 1.2), .030, "wood", "hand_r")) for z in (-.03, .03)] + [strip(spike((sx * .04, .78, .0), (sx * .13, .78, .0), .012, "darksteel", "hand_r")) for sx in (-1, 1)]
        ps.append(S.lathe([(.042, -.07), (.044, .12)], n, "leather"))
    return S.merge(ps)


def n_u07(lod):
    """Abomination: a mountain of sewn dead flesh."""
    ps = [body_of(Abomination, "own2", man_segs(.09, .10, .18)).levels()[lod]]
    for s, sg in (("l", 1), ("r", -1)):
        ps.append(S.rigid(S.lathe([(0, -.010), (.013, 0), (0, .010)], pick(lod, 6, 4, 3), "glow", center=(sg * .036, 1.665, .124 + .010 * lod)), "Head"))
        x = V(sg * .60, 1.43, -.07)
        if lod < 2:
            for dx in (-.05, 0, .05):  # chain bracers
                ps.append(S.rigid(S.place(S.lathe([(.116, -.016), (.126, 0), (.116, .016)], pick(lod, 9, 6), "darksteel"), aim(x + [dx, 0, 0], (1, .12 * (-1) ** int(dx * 20), 0), (0, 0, 1))), "lowerarm_" + s))
            ps += [spike((sg * .02, 1.584, .150), (sg * .024, 1.625, .162), .009, "white", "Head")]
    if lod < 2:
        seams = [[(-.16, 1.34, .175), (-.05, 1.28, .215), (.08, 1.22, .265), (.18, 1.12, .235)], [(.02, 1.735, .09), (.05, 1.69, .128), (.075, 1.63, .11)]]
        for i, path in enumerate(seams):  # stitches
            path = np.array(path)
            b = "Head" if i else trunk
            ps.append(sweep(path, .006, 3, "black", b))
            for t in np.linspace(.08, .92, pick(lod, 7, 4) - 2 * i):
                k = t * (len(path) - 1)
                j = min(int(k), len(path) - 2)
                o, d = path[j] + (path[j + 1] - path[j]) * (k - j), norm(path[j + 1] - path[j])
                e = norm(np.cross(d, V(0, .15, 1))) * (.030 if i == 0 else .015)
                ps.append(sweep([o - e, o + V(0, 0, .010), o + e], .006, 3, "black", b))
        for z, x0 in ((-.24, .10), (-.27, .0), (-.23, -.11)):  # bones and hooks stick out of the back
            ps.append(sweep([(x0, 1.50, z + .05), (x0 * 1.3, 1.62, z - .05), (x0 * 1.5, 1.74, z - .04)], [.034, .024, .004], pick(lod, 5, 4), "bone", "spine_03"))
        for y, r in ((1.02, .06),):
            m = np.eye(4)
            m[:3, :3] *= .62
            m[:3, 3] = [-.02, .985 - 1.69 * .62, .235]
            ps += [S.place(p, m, "pelvis") for p in skull(1, eyes=False, jaw=False)]
    p = tatters(lod, .46, 1.0, .06, seed=41, depth=.20)[0]
    ps.append({**p, "v": (p["v"] - [0, 0, -.03]) * [1.85, 1, 2.05] + [0, 0, .01]})
    ps.append(S.rigid(S.lathe([(.262, -.035), (.274, 0), (.262, .035)], pick(lod, 14, 9, 5), "leather", rz=.96, center=(0, .995, .01)), "pelvis"))
    sash_ = [[(.10 + .10 * e, 1.62 - .02 * e, -.05), (.12 + .09 * e, 1.52, .10), (.02 + .10 * e, 1.36 + .05 * e, .205), (-.10 + .08 * e, 1.18 + .06 * e, .268), (-.22 + .05 * e, 1.02 + .08 * e, .19)][::pick(lod, 1, 1, 2)] for e in (0, 1)]
    q = cloth(np.array(sash_).transpose(1, 0, 2), "cloth", tint=1, smooth=60)
    ps.append({**q, "w": trunk(q["v"])})
    return ps + [keep(S.place(cross(lod), GR, "hand_r"))]


def soul_staff(lod=0):
    m = np.eye(4)
    m[:3, :3] *= .80
    m[:3, 3] = [0, .74 - 1.69 * .80, 0]
    sk = [S.place(strip(p), m) for p in skull(max(lod, 1), eyes=True, jaw=False, tris=pick(lod, 260, 90, 40))]
    horns = [strip(sweep([(0, .55, 0), (0, .64, s * .10), (0, .78, s * .15), (0, .92, s * .10)], [.026, .024, .017, .003], pick(lod, 5, 4, 3), "bone", "hand_r")) for s in (-1, 1)]
    return staff(lod, OLDBONE, "darksteel", sk + horns + [flame(lod, (0, .82, -.02), .30, .055, "glow", "white")], knots=.006)


def n_u09(lod):
    """Lich in rotten robes with a high collar."""
    n = pick(lod, 14, 9, 6)
    ps = big(skull(lod)) + (vertebrae(lod) if lod == 0 else [])
    ps += [torso_n([(-.08, .020), (.2, .022), (.55, .028), (.85, .024), (1.0, .008)], n, "cloth", tint=1, smooth=65), robe(lod, "cloth", 1, .06, .15, tear=.14, seed=51), robe(lod, "quarter", 0, .28, .15, tear=.24, seed=52, r=(.156, .128))]
    ps += shawl(lod, .16, 0.0, "darksteel", seed=53, r=.215) + [cape(.10, 1.47, .44, .22, -.38, -.20, pick(lod, 8, 6, 3), pick(lod, 6, 3, 2), tint=1, tear=.26, seed=54)]
    k = pick(lod, 7, 5, 3)
    for i in range(k):  # collar of tall plates
        a = np.pi + (i - (k - 1) / 2) * .46 * pick(lod, 1, 1.4, 2)
        o, d = V(np.sin(a) * .13, 1.50, np.cos(a) * .13 - .03), V(np.sin(a), 0, np.cos(a))
        ps.append(S.rigid(S.place(leaf(.34 - .05 * abs(i - (k - 1) / 2), .13 * pick(lod, 1, 1.3, 1.9), "darksteel", bend=.12, n=2), aim(o, UP + d * .45, d * -1)), "spine_03"))
    for i in range(pick(lod, 9, 7, 4)):  # crown grown from the skull
        a = 2 * np.pi * i / pick(lod, 9, 7, 4)
        o = HEAD + V(np.sin(a) * .100, .115, np.cos(a) * .118 - .025)
        ps.append(S.rigid(spike(o, o + V(np.sin(a) * .045, .13 + .05 * (i % 2), np.cos(a) * .045), .018, "gold", "Head"), "Head"))
    if lod < 2:
        ps += [S.rigid(S.lathe([(.112, .108), (.116, .140)], n, "gold", rz=1.18, center=HEAD + V(0, -.010, -.025)), "Head"), torso_n([(.02, .034), (.10, .034)], n, "gold")]
        ps.append(lit(S.rigid(S.lathe([(0, -.030), (.028, 0), (0, .030)], pick(lod, 7, 5), "glow", center=(0, 1.36, .155)), "spine_03")))
    for s in "lr":
        a, b = sleeve(U.fit, s, lod, "cloth", 1.0, .085)
        ps += [a, ragsleeve(b, s, 5)] + hand(s, lod) + arm(s, lod)[1:]
    return veil(ps) + [keep(S.place(soul_staff(lod), GR, "hand_r"))]


torso_n = U.torso


def ragsleeve(p, s, seed):
    """Tears the open end of a sleeve."""
    v, rng = p["v"].copy(), np.random.default_rng(seed)
    x = np.abs(v[:, 0])
    seen = {}
    for i in np.flatnonzero(x > x.max() - .03):
        k = tuple(np.round(v[i], 2))
        seen.setdefault(k, rng.uniform(-.07, .05))
        v[i, 0] += np.sign(v[i, 0]) * seen[k]
    return {**p, "v": v}


def n_u10(lod):
    """Wailing ghost: torn shroud, long hair, a mouth without a bottom."""
    n = pick(lod, 16, 10, 6)
    hang = lambda v: (lambda t: np.eye(len(BONES))[IDX["pelvis"]] * (1 - t) + np.eye(len(BONES))[IDX["spine_02"]] * t)(np.clip((v[:, 1:2] - 1.0) / .2, 0, 1))

    def f(p):
        q = mirrored(p)
        d = join(.03, ell(q, (0, 1.725, -.015), (.082, .098, .105)), ell(q, (0, 1.63, .035), (.052, .085, .055)))
        d = join(.015, d, cap(q, (.045, 1.675, .062), (.062, 1.68, .02), .016))
        d = carve(.010, d, ell(q, (.034, 1.708, .090), (.024, .024, .035)))
        return carve(.008, d, ell(q, (0, 1.605, .092), (.024, .046, .045)))

    def mat(c, nn):
        q = np.c_[np.abs(c[:, 0]), c[:, 1:]]
        e = (np.linalg.norm((q - [.034, 1.708, .083]) / [.025, .025, .034], axis=1) < 1.03) | (np.linalg.norm((c - [0, 1.605, .082]) / [.026, .049, .046], axis=1) < 1.03)
        return np.where(e, "black", "white")
    ps = [sculpt(f, (-.13, 1.52, -.16), (.13, 1.86, .15), .0068, pick(lod, 620, 210, 60), mat, "Head", smooth=60)]
    for s in (-1, 1):
        ps.append(lit(S.rigid(S.lathe([(0, -.009), (.011, 0), (0, .009)], pick(lod, 6, 4, 3), "glow", center=(s * .034, 1.708, .076 + .012 * lod)), "Head")))
    # Shroud: gown that thins out into rags above the ground, bright from within.
    ps[0] = ps[0] if lod else lit(ps[0], .3)
    ps += [torso_n([(-.08, .0), (.3, -.004), (.7, .006), (.95, .0), (1.06, -.03)], n, "white", smooth=70)]
    layers = ((.42, "white", 0, .08, .30, 61, (.150, .122)), (.20, "cloth", 1, .0, .30, 62, (.135, .108)), (.02, "glow", 0, -.055, .34, 63, (.105, .085)))
    for y0, m, t, fl, tear, seed, r in layers[:pick(lod, 3, 3, 2)]:
        p = robe(lod, m, t, y0, fl, tear=tear, seed=seed, r=r, folds=.09)
        p = {**p, "v": p["v"] + np.c_[0 * p["v"][:, 0], 0 * p["v"][:, 0], -.20 * np.clip(1.0 - p["v"][:, 1], 0, 1) ** 1.6]}
        p["w"] = hang(p["v"])
        ps.append(lit(p, 1 if m == "glow" else .3) if m != "cloth" else p)
    ps += shawl(lod, .22, 1.0, seed=64, r=.19) + [cape(.24, 1.50, .34, .15, -.46, -.13, pick(lod, 8, 6, 3), pick(lod, 6, 3, 2), "white", tear=.40, seed=65)]
    ps[-1]["w"] = hang(ps[-1]["v"])
    k = pick(lod, 13, 8, 4)
    for i in range(k):  # hair adrift
        a = np.pi + (i - (k - 1) / 2) * 4.0 / (k - 1)
        d = V(np.sin(a), 0, np.cos(a))
        o = V(0, 1.795, -.02) + d * [.055, 0, .06]
        L_ = .42 + .16 * ((i * 7) % 5) / 4
        path = [o, o + d * .045 + UP * -.07, o + d * .10 + UP * -L_ * .5 + V(0, 0, -.05), o + d * (.13 + .03 * (i % 3)) + UP * -L_ + V(0, 0, -.13)]
        ps.append(sweep(path if lod < 2 else path[::3], [.024, .030, .022, .003] if lod < 2 else [.05, .01], pick(lod, 4, 3, 3), "bone", back_drift))
    for s in "lr":
        a, b = sleeve(U.fit, s, lod, "white", 0, .055)
        ps += [a, ragsleeve(b, s, 6)]
        sg = 1 if s == "l" else -1
        for i in range(pick(lod, 4, 3, 2)):  # long fingers
            z = (i - 1.5) * .024
            o = B["hand_" + s] + V(sg * .05, -.005, z)
            ps.append(sweep([o - V(sg * .07, 0, z * .5), o, o + V(sg * .09, .01, z * .5), o + V(sg * .17, -.035, z * .7)], [.016, .014, .010, .002], pick(lod, 4, 3), "white", "hand_" + s))
        o = B["hand_" + s] + V(sg * .03, -.01, .03)
        ps.append(sweep([o, o + V(sg * .05, -.02, .05), o + V(sg * .10, -.03, .07)], [.014, .011, .002], pick(lod, 4, 3), "white", "hand_" + s))
    return veil(ps)


def back_drift(v):
    w = np.zeros((len(v), len(BONES)))
    t = np.clip((v[:, 1] - 1.40) / .25, 0, 1)
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = t, 1 - t
    return w


def n_rider(lod):
    ps = n_u05(lod)[:-1]
    if lod == 2:  # far away the horse needs the triangles more
        far = S.merge([S.box((.02, .95, .10), "darksteel", (0, .58, 0)), S.box((.03, .05, .26), "bone", (0, .12, 0))])
        ps = [p for p in ps[:-1] if len(p["f"]) > 8] + [keep(S.place(far, GR, "hand_r"))]
    return ps


def n_u08(lod):
    """Black knight; soul fire burns in the horse's mane and hooves."""
    ps = HORSE.flesh(lod, "glow", wild=True) + HORSE.tack(lod, "leather", "darksteel", y0=.60, tear=.26, seed=71, length=.20)
    h, w = HORSE.w("head"), HORSE.w("body")
    if lod < 2:
        ps.append(skin(S.place(strip(plate([(-.06, .22), (-.085, .02), (-.035, -.24), (.035, -.24), (.085, .02), (.06, .22)], .014, "darksteel", None, .030)), aim((0, 1.90, 1.318), (0, .88, -.40), (0, .40, .88))), h))
        ps += [spike(V(0, 2.04 - .09 * i, 1.235 + .045 * i), V(0, 2.13 - .09 * i, 1.36 + .05 * i), .020, "bone", h) for i in range(pick(lod, 3, 2))]
    for s, sx in (("l", 1), ("r", -1)):
        ps.append(skin(S.lathe([(0, -.016), (.018, 0), (0, .016)], pick(lod, 6, 4, 3), "glow", center=(sx * .102, 1.925, 1.220)), h))
        for leg, z in (("ff_", 0), ("hf_", 0)) if lod < 2 else ():  # fire over the hooves
            at = HORSE.at[HORSE.i[leg + s]]
            for i in range(pick(lod, 4, 3, 1)):
                a = 2.1 * i + .6
                d = V(np.sin(a), 0, np.cos(a))
                o = V(at[0], .08, at[2] + .03) + d * .095
                ps.append(sweep([o, o + d * .055 + UP * .09, o + d * .045 + UP * .20 + V(0, 0, -.05)], [.026, .024, .002], pick(lod, 4, 3, 3), "glow", HORSE.w(leg + s), tint=3.0))
    return ps + list(HORSE.mount(n_rider(lod)))


def pale_hands(lod, claws_=True):
    """Pale fists with long nails."""
    ps = []
    for s in "lr":
        p = shrink(U.cut(U.hands, U.hands["v"][:, 0] * (1 if s == "l" else -1) > 0), pick(lod, 230, 70, 14))
        ps.append({**p, "uv": planar(p, "white"), "tint": np.zeros(len(p["f"]))})
        for f in ("thumb", "index", "middle", "ring", "pinky")[:pick(lod, 5, 3, 0)] if claws_ else ():
            j = [(RIG.fingers[f"{f}_0{k}_{s}"] @ RIG.bind[f"{f}_0{k}_{s}"])[:3, 3] for k in (2, 3)]
            d = norm(j[1] - j[0])
            ps.append(S.rigid(spike(j[1] + d * .012, j[1] + d * .075, .0085, "black", "hand_" + s, pick(lod, 4, 3)), "hand_" + s))
    return ps


def dracula_head(lod, hair="hair", beard=True):
    """Long pale face: high brow, hooked nose, hollow cheeks, moustache and a pointed beard."""
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.080, .100, .103)), ell(q, (0, 1.665, .028), (.056, .082, .062)))
        d = join(.016, d, cap(q, (.046, 1.688, .062), (.066, 1.695, .015), .014), cap(q, (0, 1.592, .070), (.018, 1.602, .060), .017))  # cheekbones, chin
        d = join(.010, d, cap(q, (.010, 1.737, .082), (.060, 1.752, .056), .011))  # brows rise outwards
        d = join(.008, d, cap(q, (0, 1.728, .086), (0, 1.688, .118), .009, .011), ell(q, (.010, 1.683, .106), (.009, .007, .010)))
        d = carve(.008, d, ell(q, (.031, 1.716, .096), (.021, .010, .022)))
        d = carve(.014, d, ell(q, (.062, 1.645, .050), (.014, .034, .030)))
        d = join(.006, d, cap(q, (0, 1.647, .091), (.018, 1.645, .084), .0065), cap(q, (0, 1.635, .089), (.014, 1.636, .083), .0070))
        return join(.005, d, cap(q, (.082, 1.690, -.012), (.094, 1.748, -.036), .013, .004))  # pointed ears

    def mat(c, n):
        x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
        m = np.full(len(c), "white", object)
        edge = 1.795 - .55 * np.maximum(x - .012, 0) + .9 * np.maximum(.020 - x, 0) * -1  # widow's peak
        m[((y > edge) & (z > -.02)) | ((z < -.02) & (y > 1.60) & (x < .086)) | ((x > .058) & (y > 1.735) & (z < .035) & (x < .084))] = hair
        m[(np.abs(y - (1.742 + .22 * x)) < .0055) & (x > .010) & (x < .062) & (z > .05)] = "black"
        m[(np.abs(y - 1.6405) < .0035) & (x < .020) & (z > .080)] = "leaf"
        return m
    ps = [sculpt(f, (-.13, 1.54, -.16), (.13, 1.88, .15), pick(lod, .0056, .0068, .0072), pick(lod, 1150, 330, 80), mat, "Head", smooth=60)]
    for s in (-1, 1):
        ps.append(keep(lit(S.rigid(S.lathe([(0, -.006), (.0125, 0), (0, .006)], pick(lod, 7, 5, 3), "leaf", rz=.7, center=(s * .031, 1.716, .0745 + .012 * lod)), "Head"))))
        if lod < 2 and beard:
            ps += [sweep([(s * .002, 1.660, .103), (s * .020, 1.657, .099), (s * .037, 1.640, .080), (s * .044, 1.622, .068)], [.0055, .0070, .0050, .001], pick(lod, 5, 4), "black", "Head"),
                   spike((s * .009, 1.643, .092), (s * .009, 1.628, .094), .0032, "white", "Head", 3)]
    if not beard:
        return ps + ([spike((s * .009, 1.645, .092), (s * .009, 1.624, .095), .0036, "white", "Head", 3) for s in (-1, 1)] if lod < 2 else []) + tresses(lod, hair, .34, out=1.25)
    ps.append(sweep([(0, 1.620, .084), (0, 1.588, .092), (0, 1.545, .096), (0, 1.505, .102)], [.013, .019, .012, .001], pick(lod, 7, 5, 3), "black", "Head", flat=.7))
    for t in range(pick(lod, 3, 2, 1)):  # hair swept back, long over the shoulders
        k = pick(lod, 11, 7, 5)
        for i in range(k):
            a = np.pi + (i - (k - 1) / 2) / (k - 1) * (3.7 - .3 * t)
            d, L_ = V(np.sin(a), 0, np.cos(a)), .40 + .08 * ((i * 5 + t) % 3) - .05 * t
            o = V(0, 1.800 - .035 * t, -.030) + d * V(.050 + .012 * t, 0, .066)
            ps.append(sweep([o, o + d * .040 + UP * -.07, o + d * V(.050, 0, .058) + UP * -.20, o + d * V(.085, 0, .080) + UP * -L_, o + d * V(.100 + .02 * (i % 2), 0, .10) + UP * -(L_ + .13)][:: pick(lod, 1, 1, 2)], [.020, .030, .030, .022, .002][:: pick(lod, 1, 1, 2)], pick(lod, 5, 4, 3), "hair", back_drift, flat=.6))
    return ps


def n_dracula(lod):
    """Hero: the count in a long black coat, high collar and a cape lined with red."""
    n, m = pick(lod, 18, 11, 7), pick(lod, 9, 6, 4)
    ps = dracula_head(lod) + pale_hands(lod)
    ps += [torso_n([(-.08, .018), (.2, .016), (.45, .017), (.72, .022), (.92, .016), (1.04, .004)], n, "black", smooth=70)]
    ps += [robe(lod, "black", 0, .03, .15, seed=81, r=(.146, .118), folds=.035)]
    if lod < 2:  # waistcoat of the side's colour, gold seams and buttons, belt
        ps += [torso_n([(.06, .022), (.30, .021), (.60, .025), (.90, .022)], pick(lod, 7, 5), "cloth", arc=(-.42, .42), tint=1, smooth=70)] + [torso_n([(.06, .025), (.30, .024), (.60, .028), (.93, .025)], 2, "gold", arc=(a - .05, a + .05), smooth=70) for a in (-.46, .46)]
        ps += [S.rigid(S.lathe([(0, -.006), (.009, 0), (0, .006)], 5, "gold", center=(0, y, z)), b) for y, z, b in ((1.40, .140, "spine_03"), (1.33, .150, "spine_03"), (1.26, .150, "spine_02"), (1.19, .145, "spine_02"))[:pick(lod, 4, 2)]]
    ps += [torso_n([(-.02, .026), (.045, .027)], n, "leather", smooth=60), S.rigid(S.box((.062, .055, .018), "gold", (0, 1.0, .130)), "pelvis")]
    for x in (-1, 1):  # the coat is open below the belt: red inside, gold along the edge
        k = pick(lod, (0, .2, .5, 1), (0, .5, 1), (0, 1))
        edge = lambda t, o: (x * (.012 + .060 * t + o), 1.0 - .955 * t, .118 + .155 * t ** .85)
        for mat_, a, b in (("leaf", -.03 - .02, .022), ("gold", .022, .040)):
            p = cloth(np.array([[edge(t, a if x > 0 else b), edge(t, b if x > 0 else a)] for t in k])[::-1] if x > 0 else np.array([[edge(t, b), edge(t, a)] for t in k])[::-1], mat_, smooth=70)
            if x < 0: p = {**p, "v": p["v"] * 1.0}
            ps.append({**p, "w": legs_follow(p["v"], .03, 1.03, .62)})
    # Cape: black without, red within, a band of the side's colour and gold along the hem.
    rows, cols, wide = pick(lod, 8, 4, 2), pick(lod, 12, 7, 4), 2.10
    def sheet(off, t0=0.0, t1=1.0, rows=rows):
        out = []
        for i in range(rows + 1):
            t = t0 + (t1 - t0) * i / rows
            r = []
            for c in range(cols + 1):
                a = np.pi + (2 * c / cols - 1) * (wide - .55 * t)
                k = 1 + .055 * t * (-1) ** c
                r.append((np.sin(a) * (.205 + .235 * t ** .9 + off) * k, 1.485 - 1.465 * t - .05 * (1 - t) * abs(np.sin(a)), np.cos(a) * (.150 + .300 * t ** .9 + off) * k - .035))
            out.append(r)
        return np.array(out)[::-1]
    def hang(p):
        v = p["v"]
        w = legs_follow(v, .0, 1.0, .9)
        top = np.clip((v[:, 1] - 1.02) / .30, 0, 1)[:, None]
        w = w * (1 - top)
        w[:, IDX["spine_03"]] += top[:, 0]
        return {**p, "w": w}
    cape_ = [keep(hang(S.grid(sheet(.0), "black", closed=False, smooth=70))), keep(hang(S.grid(sheet(-.024)[:, ::-1], "leaf", closed=False, smooth=70)))]
    if lod < 2:
        cape_ += [keep(hang(S.grid(sheet(.007, .90, .98, 1), "cloth", closed=False, tint=1, smooth=70))), keep(hang(S.grid(sheet(.009, .975, 1.0, 1), "gold", closed=False, smooth=70)))]
    # High collar, open in front.
    for off, mat_ in ((0, "black"), (-.006, "leaf")):
        r = []
        for y, q in ((1.455, .120), (1.56, .128), (1.70, .172), (1.775, .205))[::pick(lod, 1, 1, 3)]:
            r.append([((q + off) * np.sin(a), y - .10 * (y > 1.6) * (abs(a - np.pi) / 2.2) ** 3 + .035 * (y > 1.75) * (abs(a - np.pi) > 1.0), (q + off) * .95 * np.cos(a) - .030) for a in np.linspace(np.pi - 2.2, np.pi + 2.2, pick(lod, 13, 8, 5))])
        r = np.array(r)
        ps.append(S.rigid(S.grid(r if off == 0 else r[:, ::-1], mat_, closed=False, smooth=60), "spine_03"))
        if off == 0 and lod < 2:
            ps.append(sweep(r[-1], .0065, pick(lod, 4, 3), "gold", "spine_03"))
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps += [U.limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.18, .030), (.02, .036), (.25, .022), (.6, .016), (1.03, .016)], m, "black", s, smooth=65), U.limb("lowerarm", "hand", ["lowerarm"], [(-.03, .016), (.5, .018), (.80, .026)], m, "black", s, smooth=65),
               U.limb("lowerarm", "hand", ["lowerarm"], [(.70, .032), (.74, .040), (.97, .062)], m, "leaf", s, smooth=60, double=lod < 2)]
        if lod < 2:  # turned cuffs with gold, clasps and chain
            ps += [U.limb("lowerarm", "hand", ["lowerarm"], [(q, .0345 + (q - .70) * .11), (q + .035, .0385 + (q - .70) * .11)], m, "gold", s, smooth=40) for q in (.70, .93)]
            ps.append(S.rigid(S.lathe([(0, -.012), (.026, 0), (.018, .010), (0, .016)], pick(lod, 8, 5), "gold", center=(sg * .125, 1.452, .088)), "spine_03"))
    if lod < 2:
        ps += [sweep([(.125 * x, 1.452 - .055 * (1 - x * x), .100 + .040 * (1 - x * x)) for x in np.linspace(-1, 1, pick(lod, 9, 5))], .0055, pick(lod, 4, 3), "gold", "spine_03"), lit(S.rigid(S.lathe([(0, -.022), (.017, 0), (0, .022)], 6, "leaf", center=(0, 1.400, .150)), "spine_03"), .5)]
    return veil(ps + cape_, range(len(ps), len(ps) + len(cape_))) + [keep(S.place(count_sword(lod), GR, "hand_r"))]


def count_sword(lod=0):
    """Long narrow blade with swept bats' wings for a guard."""
    q = pick(lod, 1, 1, 3)
    wing = lambda s: strip(sweep(np.array([(0, .105, 0), (0, .150, s * .060), (0, .135, s * .120), (0, .200, s * .165)])[::q], np.array([.020, .017, .014, .002])[::q], pick(lod, 5, 4, 3), "gold", "hand_r"))
    return S.merge([notched(1.02, .046, "black", 4, h=.12, n=pick(lod, 6, 4, 2), teeth=.0), wing(1), wing(-1), S.rod((0, -.125, 0), (0, .12, 0), .0155, .0170, "leather", pick(lod, 7, 5, 3)),
                    S.lathe([(0, -.03), (.024, 0), (0, .026)], pick(lod, 7, 5, 3), "gold", center=(0, -.14, 0))] + ([lit(S.lathe([(0, -.014), (.013, 0), (0, .014)], 6, "leaf", center=(.012, .125, 0)))] if lod < 2 else []))


# --- general, vampire, the dead at work ---------------------------------------------------------------------------------------------
def dead_captain(lod, horse=False):
    """Death knight captain: horned helm, black plate edged with bone, torn cloak, a banner in rags."""
    n, k, f = pick(lod, 14, 9, 6), pick(lod, 9, 6, 4), U.torso
    ps = big(skull(lod) + helm("horned", lod), 1.14)
    ps += [f([(.02, .030), (.32, .054), (.60, .074), (.84, .060), (1.0, .018)], n, "darksteel", smooth=35), f([(-.06, .040), (.12, .046)], n, "gold"), U.skirt(.55, 1.02, .10, "mail", segs=n)]
    ps += tatters(lod, .34, 1.03, .10, seed=91, depth=.20) + [cape(.72 if horse else .10, 1.47, .36 if horse else .46, .26, -.40, -.235, pick(lod, 9, 6, 3), pick(lod, 7, 3, 2), tint=1, tear=.24, seed=92)]
    if lod < 2:
        ps += [f([(y, .072 + .024 * (y > .4)), (y + .035, .078 + .024 * (y > .4))], n, "bone", arc=(-1.0, 1.0), smooth=25) for y in (.38, .52, .66, .78)[::pick(lod, 1, 2)]]
        m = np.eye(4)
        m[:3, :3] *= .62
        m[:3, 3] = [0, 1.0 - 1.69 * .62, .150]
        ps += [S.place(p, m, "pelvis") for p in skull(1, eyes=True, jaw=False)]
    for s in "lr":
        ps += pauldron(s, lod, .150, "darksteel", 4 if lod < 2 else 1, layers=3 if lod == 0 else 2, lift=.04) + hand(s, lod) + boot(s, lod)
        ps += [U.limb("lowerarm", "hand", ["lowerarm"], [(-.06, .044), (.3, .034), (.75, .024), (1.0, .050)], k, "darksteel", s, smooth=35), U.limb("upperarm", "lowerarm", ["upperarm"], [(.1, .018), (.6, .016), (1.04, .016)], k, "mail", s, smooth=60),
               U.limb("thigh", "calf", ["thigh"], [(.0, .020), (.6, .028), (.98, .028)], k, "darksteel", s, smooth=35), U.limb("calf", "foot", ["calf"], [(-.02, .046), (.35, .042), (.95, .042)], k, "darksteel", s, smooth=35)]
    return ps + standard(lod, pole="bone", tip="bone", tear=.22, seed=93) + [keep(S.place(bone_bow(max(lod, 1)), ON_BACK, "spine_03")), keep(S.place(grave_blade(lod), GR, "hand_r"))]


def captain_rides(lod):
    return HORSE.flesh(lod, "glow", wild=True) + HORSE.tack(lod, "leather", "gold", y0=.55, tear=.26, seed=94, length=.62) + HORSE.mount(dead_captain(lod, True))


def n_u14(lod):
    """Vampire: white hair, black and red, a cape cut like bat wings, and bats all around him."""
    n, k = pick(lod, 14, 9, 6), pick(lod, 9, 6, 4)
    ps = dracula_head(lod, "white", False) + pale_hands(lod)
    ps += [torso_n([(-.08, .018), (.2, .016), (.45, .018), (.72, .024), (.92, .018), (1.04, .006)], n, "black", smooth=70), torso_n([(-.02, .028), (.05, .030)], n, "gold", smooth=50), robe(lod, "black", 0, .44, .10, tear=.10, seed=95, r=(.146, .118))]
    if lod < 2:
        ps += [torso_n([(.06, .024), (.30, .023), (.60, .029), (.90, .024)], pick(lod, 7, 5), "cloth", arc=(-.46, .46), tint=1, smooth=70)] + [torso_n([(.06, .028), (.30, .027), (.60, .033), (.93, .028)], 2, "gold", arc=(a - .05, a + .05), smooth=60) for a in (-.46, .46)]
    for off, mat_ in ((0, "black"), (-.006, "leaf")):  # high collar
        r = np.array([[((q + off) * math.sin(a), y - .10 * (y > 1.6) * (abs(a - np.pi) / 2.2) ** 3, (q + off) * .95 * math.cos(a) - .030) for a in np.linspace(np.pi - 2.1, np.pi + 2.1, pick(lod, 13, 7, 5))] for y, q in ((1.455, .120), (1.56, .130), (1.75, .195))[::pick(lod, 1, 1, 2)]])
        ps.append(S.rigid(S.grid(r if off == 0 else r[:, ::-1], mat_, closed=False, smooth=60), "spine_03"))
    for s in "lr":
        ps += [U.limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.15, .030), (.02, .034), (.3, .020), (1.03, .016)], k, "black", s, smooth=65), U.limb("lowerarm", "hand", ["lowerarm"], [(-.03, .016), (.5, .020), (.95, .040)], k, "black", s, smooth=60),
               U.limb("lowerarm", "hand", ["lowerarm"], [(.80, .036), (.97, .046)], k, "leaf", s, smooth=60), U.limb("thigh", "calf", ["thigh"], [(-.02, .012), (.5, .012), (1.03, .012)], k, "black", s, smooth=70), U.limb("calf", "foot", ["calf"], [(-.02, .030), (.08, .032), (.5, .024), (1.0, .020)], k, "darksteel", s, smooth=55)]
    ps += [(q, 80) for q, _ in U.boots("darksteel")] if lod < 2 else []
    return VAMPIRE.mount(ps) + VAMPIRE.cape(lod) + VAMPIRE.bats(lod)


def n_u15(lod):
    """The dead at work: a bare skeleton with a straw hat, a neck cloth and an apron of rags."""
    return skeleton(lod) + tatters(lod, .55, 1.03, .07, seed=96, depth=.16) + straw_hat(HEAD + V(0, .055, -.008), pick(lod, 14, 9, 6)) + shawl(lod, .10, 1.0, seed=97, r=.165)


def n_u16(lod):
    """Ghost of a townswoman: a hood, a gown that ends in mist."""
    n = pick(lod, 14, 9, 6)
    ps = n_u10(lod)[:3]  # the wailing face and its two eyes
    ps += [S.rigid(S.lathe([(.120, -.170), (.112, -.10), (.116, .02), (.098, .095), (.052, .136), (0, .146)], n, "white", rz=1.14, center=HEAD + V(0, -.004, -.022), arc=(.80, 2 * np.pi - .80), double=lod < 2, smooth=70), "Head")]
    ps += [torso_n([(-.08, .0), (.3, -.002), (.7, .010), (.95, .004), (1.06, -.02)], n, "white", smooth=70)]
    hang = lambda v: (lambda t: np.eye(len(BONES))[IDX["pelvis"]] * (1 - t) + np.eye(len(BONES))[IDX["spine_02"]] * t)(np.clip((v[:, 1:2] - 1.0) / .2, 0, 1))
    for y0, m, t, fl, seed in ((.05, "white", 0, .13, 98), (.38, "cloth", 1, .09, 99)):
        p = robe(lod, m, t, y0, fl, tear=.22, seed=seed, r=(.150, .122) if t else (.140, .112), folds=.07)
        ps.append({**p, "w": hang(p["v"])})
    for s in "lr":
        a, b = sleeve(U.fit, s, lod, "white", 0, .050)
        sg, o = 1 if s == "l" else -1, B["hand_" + s]
        ps += [a, ragsleeve(b, s, 9)] + [sweep([o, o + V(sg * .07, 0, z * .7), o + V(sg * .15, -.03, z)], [.018, .012, .002], pick(lod, 4, 3), "white", "hand_" + s) for z in (-.030, .0, .030)[:pick(lod, 3, 2, 1)]]
    return veil(ps)


PICTURES = lambda: [animals.horse_black(Horse.mesh() | {"uv": Horse.mesh()["raw"]}), animals.picture("widow"), animals.picture("abomination")]
RIG = NecroMore()
SEE = {"ghost": True}  # drawn see-through
HORSE, GIANT_, VAMPIRE = Horse(RIG), Widow(RIG), Vampire(RIG)
RIG.beast_clips = {**HORSE.baked(), **GIANT_.baked(), **VAMPIRE.baked()}
UNITS |= {"N-U04": soldier("Bone Crossbowman", n_u04, XBOW, SRC_BONES), "N-U06": soldier("Dread Guard", n_u06, GREAT, SRC_BONES), "N-U07": soldier("Abomination", n_u07, MAUL, "Generated; animations Quaternius (CC0), adapted"),
          "N-U08": dict(name="Black Knight", beast=HORSE, make=n_u08, arms=n_rider, states=HORSE_STATES, source="Generated horse, rider and armour"),
          "N-U09": soldier("Lich", n_u09, CAST, SRC_BONES), "N-U10": soldier("Ghost", n_u10, GHOST, "Generated; animations Quaternius (CC0), adapted") | {"extra": SEE}}
UNITS["N-U12"] = dict(name="Dracula", make=lambda lod: heroes.dracula(lod, pale_hands(lod), count_sword(lod)), budget=heroes.HERO, states=COUNT, clips=[], source="Generated, except the hands (Quaternius, CC0); animations Quaternius (CC0), adapted")
UNITS["N-U11"] = giant("Black Widow", GIANT_, widow, lambda lod: n_u01(lod)[:-1], "Generated")
UNITS["N-U07"]["budget"] = GIANTS
UNITS |= {"N-G01": spirit_unit(HORSE, "Spirit horse of the dead", mane="glow", wild=True), "N-U13": soldier("Captain of the Dead", dead_captain, UNITS["N-U01"]["states"], SRC_BONES), "N-U13r": dict(name="Captain of the Dead on his horse", beast=HORSE, make=captain_rides, states=HORSE_STATES, source=SRC_BONES),
          "N-U14": dict(name="Vampire", beast=VAMPIRE, make=n_u14, states=FLYER, source="Generated, except the hands (Quaternius, CC0)"), "N-U15": dict(name="Skeleton", make=n_u15, states=BRAWL, work=WORK, source=SRC_BONES),
          "N-U16": dict(name="Ghost of the Town", make=n_u16, states=GHOST, work={"walk": "ghost_run", "sit": "ghost_idle"}, source=SRC_BONES, extra=SEE)}
UNITS["N-U13"]["budget"], UNITS["N-U13r"]["budget"] = GENERAL, GENERAL_RIDES
WEAPONS |= {"N-W05": ("Count's sword", count_sword()), "N-W04": ("Bone crossbow", n_xbow(0)), "N-W08": ("Dread blade", dread_blade()), "N-W09": ("Grave cross", cross()), "N-W10": ("Grave blade", grave_blade()), "N-W11": ("Staff of soul fire", soul_staff())}
import pikemen
UNITS["N-U17"] = pikemen.unit("Bone Pikeman", pikemen.n_u17, RIG, "Generated; animations Quaternius (CC0), adapted")
WEAPONS |= {"N-W15": ("Grave pike", pikemen.weapon(pikemen.pike_of_dead())), "N-W16": ("Ossuary shield", pikemen.shield_piece(pikemen.arms_of_dead()))}
if __name__ == "__main__":
    write(U.OUT, "Necropolis", RIG, LOOKS, RECOLOUR, UNITS, WEAPONS, PICTURES)
