"""All Necropolis units: the first ones (necropolis.py) and the later ones. Run: scripts/races.sh necropolis [unit ids]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from necropolis import *
from giants import *
from more_clips import More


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
    def f(p):
        q = mirrored(p)
        d = join(.08, ell(q, (0, 1.10, .04), (.27, .22, .25)), ell(q, (0, 1.36, -.04), (.31, .19, .21)), ell(q, (.17, 1.50, -.08), (.17, .14, .16)), ell(q, (0, 1.52, -.15), (.20, .13, .13)))
        d = join(.05, d, ell(q, (.095, 1.39, .10), (.13, .09, .08)))
        d = join(.05, d, cap(q, (.22, 1.48, -.07), (.45, 1.45, -.07), .135, .105), ell(q, (.33, 1.51, -.07), (.12, .075, .10)), cap(q, (.46, 1.45, -.07), (.71, 1.425, -.07), .125, .088), ell(q, (.77, 1.42, -.06), (.10, .085, .095)))
        d = join(.05, d, cap(q, (.125, .95, -.01), (.120, .54, .01), .150, .105), cap(q, (.12, .54, .01), (.115, .10, -.05), .100, .070))
        d = join(.02, d, ell(q, (.120, .045, .015), (.075, .055, .145)))
        d = join(.03, d, cap(q, (0, 1.56, .0), (0, 1.66, .045), .11, .092), cap(q, (0, 1.61, .085), (0, 1.60, .105), .062, .050))
        d = join(.012, d, cap(q, (0, 1.695, .118), (.068, 1.700, .090), .018))
        d = carve(.008, d, ell(q, (.036, 1.665, .130), (.023, .018, .030)))
        d = carve(.008, d, cap(q, (0, 1.602, .168), (.040, 1.596, .135), .014))
        return np.maximum(d + .006 * np.sin(p[..., 0] * 41 + 2) * np.sin(p[..., 1] * 37) * np.sin(p[..., 2] * 43), -p[..., 1])

    def mat(c, n):
        m = np.full(len(c), CORPSE, object)
        x, y, z = c.T
        m[(np.abs(x + .10) < .085 + .03 * np.sin(y * 70)) & (np.abs(y - 1.14) < .10) & (z > .1)] = FLESH  # open side
        m[((x > .36) & (x < .52) & (np.sin(z * 40 + y * 30) > -.2)) | ((x < -.10) & (y > 1.48) & (y < 1.62) & (z < 0))] = FLESH
        m[(np.abs(x) < .045) & (np.abs(y - 1.60) < .015) & (z > .10)] = "black"
        m[np.linalg.norm((np.c_[np.abs(x), y, z] - [.036, 1.665, .122]) / [.024, .019, .032], axis=1) < 1.03] = "black"
        m[(np.abs(x) < .22) & (y < 1.0) & (y > .52)] = "quarter"
        return m
    ps = [sculpt(f, (-.92, -.02, -.34), (.92, 1.82, .34), pick(lod, .0150, .018, .022), pick(lod, 2200, 680, 190), mat, near(man_segs(.09, .10, .18), .04), smooth=60)]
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
    return ps + [keep(S.place(soul_staff(lod), GR, "hand_r"))]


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
    layers = ((.30, "white", 0, .13, .30, 61, (.150, .122)), (.12, "cloth", 1, .06, .34, 62, (.135, .108)), (.02, "glow", 0, .0, .42, 63, (.105, .085)))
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
    return ps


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
    ps = list(HORSE.flesh(lod, "black", "glow", "darksteel", wild=True)) + list(HORSE.tack(lod, "leather", "darksteel", y0=.62, tear=.26, seed=71, length=.78))
    h, w = HORSE.w("head"), HORSE.w("body")
    if lod < 2:
        ps.append(skin(S.place(strip(plate([(-.06, .22), (-.085, .02), (-.035, -.24), (.035, -.24), (.085, .02), (.06, .22)], .014, "darksteel", None, .030)), aim((0, 2.10, 1.27), (0, .62, -.72), (0, .75, .66))), h))
        ps += [spike(V(0, 2.27 - .10 * i, 1.16 + .10 * i), V(0, 2.42 - .10 * i, 1.24 + .12 * i), .020, "bone", h) for i in range(pick(lod, 3, 2))]
    for s, sx in (("l", 1), ("r", -1)):
        ps.append(skin(S.lathe([(0, -.016), (.018, 0), (0, .016)], pick(lod, 6, 4, 3), "glow", center=(sx * .088, 2.10, 1.17)), h))
        for leg, z in (("ff_", .53), ("hf_", -.72)) if lod < 2 else ():  # fire over the hooves
            at = HORSE.at[HORSE.i[leg + s]]
            for i in range(pick(lod, 4, 3, 1)):
                a = 2.1 * i + .6
                d = V(np.sin(a), 0, np.cos(a))
                o = V(at[0], .08, at[2] + .03) + d * .05
                ps.append(sweep([o, o + d * .055 + UP * .09, o + d * .045 + UP * .20 + V(0, 0, -.05)], [.026, .024, .002], pick(lod, 4, 3, 3), "glow", HORSE.w(leg + s)))
    return ps + list(HORSE.mount(n_rider(lod)))


RIG = NecroMore()
HORSE, GIANT_ = Horse(RIG), Widow(RIG)
RIG.beast_clips = {**HORSE.baked(), **GIANT_.baked()}
UNITS |= {"N-U04": soldier("Bone Crossbowman", n_u04, XBOW, SRC_BONES), "N-U06": soldier("Dread Guard", n_u06, GREAT, SRC_BONES), "N-U07": soldier("Abomination", n_u07, MAUL, "Generated; animations Quaternius (CC0), adapted"),
          "N-U08": dict(name="Black Knight", beast=HORSE, make=n_u08, arms=n_rider, states=HORSE_STATES, source="Generated horse, rider and armour"),
          "N-U09": soldier("Lich", n_u09, CAST, SRC_BONES), "N-U10": soldier("Ghost", n_u10, GHOST, "Generated; animations Quaternius (CC0), adapted")}
UNITS["N-U11"] = giant("Black Widow", GIANT_, widow, lambda lod: n_u01(lod)[:-1], "Generated")
WEAPONS |= {"N-W04": ("Bone crossbow", n_xbow(0)), "N-W08": ("Dread blade", dread_blade()), "N-W09": ("Grave cross", cross()), "N-W10": ("Grave blade", grave_blade()), "N-W11": ("Staff of soul fire", soul_staff())}
if __name__ == "__main__":
    write(U.OUT, "Necropolis", RIG, LOOKS, RECOLOUR, UNITS, WEAPONS)
