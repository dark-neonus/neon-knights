"""All Elf units: the first ones (elf.py) and the later ones. Run: scripts/races.sh elf [unit ids]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elf import *
from giants import *
from folk import *
import heroes
from eagle import EagleBody
from more_clips import More
from giant_bodies import BearMan, Dendroid


class ElfMore(More, ElfRig):
    pass


MOSS = "leaf"


def e_xbow(lod):
    return crossbow(lod, "bark", "gold", "gold", "white")


def e_u04(lod):
    """Ranger under a wide hat of leaves."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    t = pick(lod, 1, .32, .08)
    rp = lambda name, tint=0.0: slim(U.part(name, "ranger", tint), .88)
    ps = head(lod, helmet=True, tris=(420, 150, 36)) + hands(lod)
    if lod < 2:
        ps += [(rp("Male_Ranger_Body", .9), int(640 * t)), (rp("Male_Ranger_Legs"), int(330 * t)), torso(f, [(-.03, .032), (.05, .033)], n, "gold")]
    else:
        ps += [torso(f, [(-.06, .03), (.5, .02), (1.02, .01)], 6, "cloth", tint=1, smooth=60)] + [limb(f, "thigh", "calf", ["thigh"], [(-.02, .01), (1.02, .01)], 4, "quarter", s, smooth=70) for s in "lr"]
    ps += [(rp("Male_Ranger_Arms"), int(360 * max(t, .12)))]
    c = HEAD + [0, .045, -.012]
    ps.append(S.rigid(strip(S.lathe([(.108, .0), (.104, .045), (.070, .100), (0, .125)], n, MOSS, rz=1.12, center=c, smooth=50)), "Head"))
    k = pick(lod, 10, 8, 5)
    for i in range(k):  # brim
        a = 2 * np.pi * i / k
        d = V(np.sin(a), 0, np.cos(a))
        ps.append(S.rigid(S.place(leaf(.20, .135 * pick(lod, 1, 1.1, 1.6), "cloth" if i % 2 else MOSS, bend=-.10, n=2, tint=i % 2), aim(c + d * [.090, 0, .102] + UP * (.012 + .006 * (i % 2)), d + UP * -.18, UP)), "Head"))
    if lod < 2: ps.append(S.rigid(S.place(leaf(.30, .06, "gold", bend=.35, n=3), aim(c + V(.095, .03, -.02), (.35, 1, -.9), (1, 0, 0))), "Head"))
    ps += leaf_skirt(lod, tint=1, length=.30, out=.26, r=(.150, .122), tiers=1, count=(8, 6, 5), width=.17) + leaf_pads("l", lod, "gold", 3, .19) + leaf_pads("r", lod, "cloth", 2, .17)
    ps += leaf_cape(lod, .84, .22, 3) + boots(f, lod, "leather", .06)
    q = aim((-.18, .92, .0), (-.12, 1, -.12), (0, 0, 1))
    ps += [S.place(S.lathe([(.036, -.15), (.048, .12), (.040, .12)], pick(lod, 7, 5, 4), "bark", cap=(True, True)), q, "pelvis")] + ([S.place(S.box((.05, .07, .05), "white", (0, .15, 0)), q, "pelvis")] if lod < 2 else [])
    for s in "lr":
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.25, .026), (.9, .018)], pick(lod, 8, 5, 4), "bark", s))
    return ps + [keep(S.place(e_xbow(lod), GR, "hand_r"))]


def leafy(o, r, n, seed, bone, lod, size=.17, up=.3, team=.45):
    """Tuft of leaves around a point."""
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        d = norm(rng.normal(size=3) + UP * up)
        t = float(rng.random() < team)
        side = norm(np.cross(d, V(.3, .2, 1)))
        out.append(skin(S.place(leaf(size * rng.uniform(.8, 1.2), size * .55 * pick(lod, 1, 1.35, 1.9), "cloth" if t else MOSS, bend=.3, tint=t, n=2), aim(np.array(o) + d * r, d, side)), bone))
    return out


def claws(s, lod, base, mat, size=1.0, thick=.024, n=3):
    """Fingers of wood or claws in a half closed hand; the arm lies along x."""
    sg, out = (1 if s == "l" else -1), []
    for i in range(pick(lod, n, n, 2)):
        z = (i - (n - 1) / 2) * .055 * size
        o = np.array(base) + [0, 0, z]
        out.append(sweep([o, o + V(sg * .09, .01, z * .5) * size, o + V(sg * .15, -.05, z * .7) * size, o + V(sg * .14, -.13, z * .6) * size], [thick * size, thick * .9 * size, thick * .7 * size, .003], pick(lod, 5, 4, 3), mat, "hand_" + s))
    o = np.array(base) + [0, -.01, .06 * size]
    out.append(sweep([o, o + V(sg * .06, -.02, .06) * size, o + V(sg * .10, -.09, .07) * size], [thick * size, thick * .8 * size, .003], pick(lod, 5, 4, 3), mat, "hand_" + s))
    return out


def e_u06(lod):
    """Dendroid: an old tree that walks."""
    ps = [body_of(Dendroid, "own3", man_segs(.07, .09, .15)).levels()[lod]]
    for s, sg in (("l", 1), ("r", -1)):
        e = V(sg * .040, 1.702, .100)
        ps.append(S.rigid(S.lathe([(0, -.010), (.016, 0), (0, .010)], pick(lod, 6, 4, 3), "glow", center=e + [0, 0, .006 * lod]), "Head"))
        ps += claws(s, lod, (sg * .80, 1.42, -.06), "bark", 1.15)
        x = B["foot_" + s][0]
        for a, r in ((.15, .27), (-.45, .24), (.80, .25), (1.6, .22), (np.pi, .24), (2.4, .20), (-2.5, .16))[:pick(lod, 7, 4, 2)]:
            a *= sg
            wig = V(np.cos(a), 0, -np.sin(a)) * .035 * (-1) ** int(a * 7)
            ps.append(sweep([V(x, .16, -.06), V(x + np.sin(a) * r * .5, .060, -.05 + np.cos(a) * r * .55) + wig, V(x + np.sin(a) * r, .008, -.03 + np.cos(a) * r)], [.075, .042, .006], pick(lod, 5, 4, 3), "bark", "foot_" + s, up=(0, 1, 0)))
        # Broken boughs on the shoulders.
        o = V(sg * .15, 1.50, -.06)
        for d, L_ in ((V(sg * .10, .22, -.05), 1), (V(sg * .24, .13, .02), .8))[:pick(lod, 2, 2, 1)]:
            ps.append(sweep([o, o + d * .6 * L_ + V(0, .02, 0), o + d * 1.3 * L_], [.045, .032, .008], pick(lod, 5, 4, 3), "bark", "spine_03"))
            ps += leafy(o + d * 1.15 * L_, .02, pick(lod, 5, 3, 1), int(9 + sg * 3 + L_ * 10), "spine_03", lod, .17)
    for i, (d, L_) in enumerate(((V(.06, .24, -.02), 1), (V(-.07, .22, -.04), 1), (V(.15, .13, -.06), .9), (V(-.15, .12, -.02), .9), (V(0, .15, -.15), 1))[:pick(lod, 5, 4, 2)]):  # crown
        o = V(d[0] * .3, 1.77, d[2] * .4 - .01)
        ps.append(sweep([o, o + d * .6 + V(.01, 0, 0), o + d], [.040, .026, .006], pick(lod, 5, 4, 3), "bark", "Head"))
        ps += leafy(o + d * .85, .02, pick(lod, 7, 4, 2), 30 + i, "Head", lod, .17)
    for i in range(pick(lod, 7, 4, 2)):  # beard of moss
        a = (i - (pick(lod, 7, 4, 2) - 1) / 2) / 3
        o = V(a * .06, 1.60 + .02 * a * a, .115 - .04 * a * a)
        ps.append(S.rigid(S.place(leaf(.17 - .05 * abs(a), .055 * pick(lod, 1, 1.4, 2), MOSS, bend=-.1, n=2), aim(o, (a * .2, -1, .28), (0, .2, 1))), "Head"))
    ps += leaf_skirt(lod, tint=1, length=.34, out=.30, r=(.185, .165), width=.20, tiers=1)
    if lod < 2:
        ps += [torso(FIT_HE, [(.0, .10), (.05, .10)], pick(lod, 12, 8), "leaf")]
    return ps


def log_club(lod=0):
    """A whole young tree, held like a club."""
    n, rng = pick(lod, 9, 7, 4), np.random.default_rng(5)
    rows = [[(r * (1 + .09 * (-1) ** j) * np.sin(a) + dx, y, r * (1 + .09 * (-1) ** j) * np.cos(a)) for j, a in enumerate(np.arange(n) * 2 * np.pi / n)] for y, r, dx in ((-.36, .030, 0), (-.05, .030, 0), (.18, .036, 0), (.36, .070, .004), (.62, .098, .008), (1.02, .115, 0))[::pick(lod, 1, 1, 2)]]
    if lod == 2: rows.append([(.115 * np.sin(a), 1.02, .115 * np.cos(a)) for a in np.arange(n) * 2 * np.pi / n])
    ps = [S.grid(np.array(rows), "bark", cap=(True, False), smooth=50), S.lathe([(.108, 1.018), (.0, 1.03)], n, "wood")]
    if lod < 2:
        for y, a, L_ in ((.50, .4, .12), (.72, 2.6, .15), (.88, 4.6, .11), (.60, 3.8, .08)):
            d = V(np.sin(a), .5, np.cos(a))
            ps.append(S.rod(V(0, y, 0) + d * .07, V(0, y, 0) + d * (.08 + L_), .026, .018, "bark", 5))
        for y, a in ((.50, .4), (.72, 2.6)):
            d = V(np.sin(a), .5, np.cos(a))
            ps += [strip(p) for p in leafy(V(0, y, 0) + d * .2, .01, 3, int(y * 100), "hand_r", lod, .13, team=0)]
        ps.append(S.lathe([(.040, -.06), (.042, .10)], n, "leather"))
    return S.merge(ps)


def e_u07(lod):
    """Great bear that walks upright, with leaves and roots tied on."""
    ps = [body_of(BearMan, "own2", man_segs(.09, .11, .18)).levels()[lod]]
    for s, sg in (("l", 1), ("r", -1)):
        ps.append(S.rigid(S.lathe([(0, -.013), (.014, 0), (0, .013)], pick(lod, 6, 4, 3), "glow", center=(sg * .052, 1.722, .128 + .006 * lod)), "Head"))
        if lod < 2:
            ps.append(spike((sg * .022, 1.632, .215), (sg * .022, 1.596, .222), .008, "white", "Head"))
            for i in range(4):
                o = V(sg * (.835 + .004 * i), 1.435 - .002 * i, -.115 + .036 * i)
                ps.append(sweep([o, o + V(sg * .035, -.02, 0), o + V(sg * .042, -.065, 0)], [.012, .010, .002], 4, "black", "hand_" + s))
                o = V(sg * (.075 + .027 * i), .035, .155 - .012 * abs(i - 1.5))
                ps.append(spike(o, o + V(0, -.025, .055), .011, "black", "foot_" + s))
        ps += bark_pad(s, lod, .150, 2, 2, True, .085)
        if lod < 2:
            ps.append(S.rigid(S.place(S.lathe([(.100, -.05), (.106, 0), (.100, .05)], pick(lod, 10, 7), "bark"), aim((sg * .60, 1.435, -.07), (1, 0, 0), (0, 0, 1))), "lowerarm_" + s))
    n = pick(lod, 13, 8, 5)
    for i in range(n):  # collar of leaves
        a = 2 * np.pi * i / n
        d = V(np.sin(a), 0, np.cos(a))
        t = i % 2
        ps.append(S.rigid(S.place(leaf(.25, .15 * pick(lod, 1, 1.3, 2), "cloth" if t else MOSS, bend=-.25, tint=t, n=2), aim(V(0, 1.53, -.04) + d * [.15, 0, .13], d * .75 + UP * -.75, d + UP)), "spine_03"))
    return ps + leaf_skirt(lod, tint=1, y=.98, length=.40, out=.20, r=(.275, .255), width=.24) + [S.rigid(S.lathe([(.268, -.03), (.278, 0), (.268, .03)], pick(lod, 14, 9, 5), "leather", rz=.95, center=(0, .985, .0)), "pelvis"), keep(S.place(log_club(lod), GR, "hand_r"))]


e_fire = lambda lod: staff(lod, "wood", "gold", twist(lod) + [flame(lod, (0, .72, 0), .32, .070, "gold", "glow")], knots=.010)
e_vine = lambda lod: staff(lod, "bark", None, bloom(lod), knots=.014)


def twist(lod):
    """Two roots wound into a cup."""
    out = []
    for s in (0, np.pi):
        a = np.linspace(0, 2.6, pick(lod, 7, 5, 3)) + s
        t = np.linspace(0, 1, len(a))
        out.append(strip(sweep(np.stack([np.sin(a) * (.02 + .075 * np.sin(t * 2.4)), .56 + .28 * t, np.cos(a) * (.02 + .075 * np.sin(t * 2.4))], 1), .017 * (1 - .8 * t), pick(lod, 5, 4, 3), "wood", "hand_r")))
    return out


def flower(at, r, lod, mat="white", heart="gold", d=(0, 1, 0)):
    n = pick(lod, 6, 5, 4)
    z = (1, 0, 0) if abs(d[0]) < .7 else (0, 0, 1)
    m = aim(np.array(at, float), d, z)
    out = []
    for i in range(n):
        a = 2 * np.pi * i / n
        q = V(np.sin(a), 0, np.cos(a))
        out.append(S.place(leaf(r, r * .62, mat, bend=.35, n=2), m @ aim(V(0, 0, 0), q + UP * .45, UP)))
    return out + [S.place(S.lathe([(0, -.1 * r), (.25 * r, .08 * r), (0, .28 * r)], pick(lod, 6, 5, 3), heart), m)]


def bloom(lod):
    out = twist(lod) + [strip(p) for p in flower((0, .74, 0), .17, lod, "white", "glow")]
    if lod < 2:
        a = np.linspace(0, 14, pick(lod, 26, 14))
        out.append(strip(sweep(np.stack([np.sin(a) * .027, -.9 + 1.4 * a / 14, np.cos(a) * .027], 1), .007, 3, MOSS, "hand_r")))
        out += [strip(S.place(leaf(.09, .05, MOSS, bend=.3, n=2), aim((np.sin(q) * .03, -.9 + 1.4 * q / 14, np.cos(q) * .03), (np.sin(q), .6, np.cos(q)), (0, 1, 0)))) for q in np.arange(1.2, 14, pick(lod, 1.4, 2.8)) if abs(-.9 + .1 * q) > .12]
    return out


def e_u09(lod):
    """Old elf with a long beard and a staff of fire."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod, tris=(480, 170, 36)) + hands(lod) + (circlet(lod) if lod < 2 else []) + long_beard(lod, "white", .50, wide=.6)
    ps += [torso(f, [(-.08, .030), (.2, .034), (.55, .036), (.85, .026), (1.0, .010)], n, "white", smooth=70), robe(lod, "white", 0, .05, .13, r=(.146, .120)), torso(f, [(.0, .044), (.10, .044)], n, "gold")]
    for sx in (-1, 1):  # long stole of the side's colour
        rows = [[(sx * (.035 + .09 * e), 1.46 - 1.22 * t, .118 + .16 * t ** .8 - .02 * e + (.02 if .1 < t < .5 else 0)) for e in (0, 1)] for t in pick(lod, (0, .15, .35, .65, 1), (0, .3, 1), (0, 1))]
        p = cloth(np.array(rows)[::-sx], "cloth", tint=1, smooth=60)
        ps.append({**p, "w": legs_follow(p["v"], .06, 1.03, .62)})
    for s in "lr":
        ps += sleeve(f, s, lod, "white", 0, .075)
        ps.append(limb(f, "lowerarm", "hand", ["lowerarm"], [(.86, .100), (.94, .106)], pick(lod, 10, 7, 4), "gold", s))
        ps += leaf_pads(s, lod, "gold", 3, .22)
    ps += leaf_cape(lod, .14, .38, 5, seed=11)
    return ps + [keep(S.place(e_fire(lod), GR, "hand_r"))]


def wooden(p, mat="bone"):
    return {**p, "uv": planar(p, mat), "tint": np.zeros(len(p["f"]))}


def e_u10(lod):
    """Girl of living wood in a gown of leaves and flowers."""
    f, n = FIT_SHE, pick(lod, 14, 9, 6)
    ps = []
    for i, x in enumerate(head(lod, True, tris=(520, 180, 40))):
        p, t = x if isinstance(x, tuple) else (x, None)
        if i == 0 or i in (1, 2):
            p = wooden(p)
        elif i > pick(lod, 2 + len(FEM), 2 + len(FEM), 2):  # her own hair is left out, leaves take its place
            continue
        ps.append(p if t is None else (p, t))
    ps += [(wooden(p), t) for p, t in hands(lod, True)]
    ps += [torso(f, [(-.08, .012), (.2, .012), (.45, .014), (.72, .018), (.90, .014), (.97, .006)], n, MOSS, smooth=60), torso(f, [(.95, .004), (1.13, -.04)], n, "bone", smooth=70)]
    k = pick(lod, 11, 8, 5)
    for t in range(pick(lod, 3, 2, 1)):  # bodice of overlapping leaves
        for i in range(k):
            a = 2 * np.pi * (i + .5 * (t % 2)) / k
            d = V(np.sin(a), 0, np.cos(a))
            q = float((i + t) % 2)
            p = S.place(leaf(.21, .105 * pick(lod, 1, 1.25, 1.8), "cloth" if q else MOSS, bend=-.12, tint=q, n=2), aim(V(0, 1.37 - .10 * t, -.02) + d * [.155 - .012 * t, 0, .125], UP * -1 + d * .02, d))
            ps.append({**p, "w": trunk(p["v"])})
    for s in "lr":
        m = pick(lod, 9, 6, 4)
        ps += [limb(f, "upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.12, .004), (.5, .004), (1.02, .004)], m, "bone", s, smooth=70), limb(f, "lowerarm", "hand", ["lowerarm"], [(-.02, .004), (.5, .003), (1.0, .003)], m, "bone", s, smooth=70),
               limb(f, "thigh", "calf", ["thigh"], [(-.02, .004), (1.05, .004)], m, "bark", s, smooth=70), limb(f, "calf", "foot", ["calf"], [(-.05, .004), (.4, .004), (1.05, .008)], m, "bark", s, smooth=70)]
        ps += leaf_pads(s, lod, "cloth", 2, .19)
        if lod == 0:  # vines around the arms
            a = np.linspace(0, 11, 18)
            o, e = B["lowerarm_" + s], B["hand_" + s]
            ps.append(sweep([o + (e - o) * (.05 + .85 * q / 11) + V(0, np.sin(q), np.cos(q)) * .046 for q in a], .007, 3, MOSS, "lowerarm_" + s))
        x, sg = L("foot", s)[0], 1 if s == "l" else -1
        for a, r in ((-.3, .13), (.25, .15), (np.pi, .09))[:pick(lod, 3, 2, 1)]:
            a *= sg
            ps.append(sweep([(x, .075, -.07), (x + np.sin(a) * r * .5, .045, -.05 + np.cos(a) * r * .55), (x + np.sin(a) * r, .010, -.03 + np.cos(a) * r)], [.040, .030, .008], pick(lod, 5, 4, 3), "bark", "foot_" + s, up=(0, 1, 0)))
    # Hair of long leaves.
    for t in range(pick(lod, 4, 3, 1)):
        k = pick(lod, 7, 5, 4)
        for i in range(k):
            a = np.pi + ((i - (k - 1) / 2) / (k - 1)) * (3.9 - .45 * t)
            d = V(np.sin(a), 0, np.cos(a))
            o = V(0, 1.80 - .085 * t, -.02) + d * (.050 + .024 * min(t, 2) + .012 * t)
            q = (i + t) % 4 == 0
            p = S.place(leaf(.30 + .06 * t, .105 * pick(lod, 1, 1.3, 2), "cloth" if q else MOSS, bend=-.30, tint=float(q), n=pick(lod, 3, 2, 2)), aim(o, d * .55 + UP * -.85, d + UP * .5))
            ps.append({**p, "w": back_hair(p["v"])})
    if lod < 2:
        for a in (-.9, -.45, 0, .45, .9):
            ps += [S.rigid(p, "Head") for p in flower(V(np.sin(a) * .098, 1.79 + .015 * np.cos(a * 2), np.cos(a) * .100 - .015), .045 + .012 * (a == 0), lod, "white", "gold", (np.sin(a), .5, np.cos(a)))]
        for x, y in ((-.09, 1.02), (.10, 1.00)):
            ps += [S.rigid(p, "pelvis") for p in flower((x, y, .125), .06, lod, "white", "gold", (x, .2, 1))]
        for s in (-1, 1):
            p = S.place(leaf(.29, .15, "cloth", bend=-.35, tint=1, n=3), aim((s * .015, 1.18, .125), (s * .42, 1, .13), (0, 0, 1)))
            ps.append({**p, "w": trunk(p["v"])})
    ps += leaf_skirt(lod, tint=1, length=.70, out=.30, r=(.150, .122), width=.23, count=(9, 7, 5)) + leaf_skirt(lod, MOSS, y=.99, length=.34, out=.50, r=(.156, .128), width=.17, tiers=1)
    return ps + [keep(S.place(e_vine(lod), GR, "hand_r"))]


def e_rider(lod):
    """Knight of the wood in white and gold."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod, tris=(460, 160, 36)) + hands(lod) + (circlet(lod) if lod < 2 else [])
    ps += [torso(f, [(-.06, .020), (.45, .024), (.97, .010)], n, "white", smooth=70), torso(f, [(.28, .036), (.52, .042), (.74, .046), (.92, .024)], n, "gold", smooth=40)] + belt(lod, "gold", r=.158) + leaf_skirt(lod, "white", length=.42, out=.30, r=(.160, .134), width=.20)
    ps += leaf_pads("l", lod, "gold", 3, .22) + leaf_pads("r", lod, "gold", 3, .22) + boots(f, lod, "white", .02)
    for s in "lr":
        m = pick(lod, 9, 6, 4)
        ps += [limb(f, "upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.08, .014), (.5, .022), (1.04, .018)], m, "white", s, smooth=60), limb(f, "lowerarm", "hand", ["lowerarm"], [(-.05, .020), (.4, .016), (.98, .012)], m, "white", s, smooth=60),
               limb(f, "lowerarm", "hand", ["lowerarm"], [(.45, .026), (.86, .024)], m, "gold", s), limb(f, "thigh", "calf", ["thigh"], [(-.02, .012), (.5, .012), (1.05, .012)], m, "white", s, smooth=70)]
    ps.append(cape(.70, 1.47, .34, .18, -.30, -.155, pick(lod, 8, 6, 3), pick(lod, 6, 4, 2), "cloth", tint=1, seed=3))
    return ps + [keep(S.place(leaf_sword(lod, .95, .050, .10, True), GR, "hand_r"))]


def e_u08(lod):
    ps = HORSE.flesh(lod, "white") + HORSE.tack(lod, "white", "gold", y0=.74, length=.84)
    h = HORSE.w("head")
    t = np.linspace(0, 1, pick(lod, 9, 5, 2))
    base, tip = V(0, 2.03, 1.20), V(0, 2.44, 1.58)  # horn
    ps.append(keep(lit(sweep([base + (tip - base) * q for q in t], (.034 * (1 - t) + .002) * (1 + .22 * (np.arange(len(t)) % 2)), pick(lod, 7, 5, 3), "gold", h))))
    if lod < 2:
        for i in range(pick(lod, 9, 5)):  # garland on the breast
            a = (i - (pick(lod, 9, 5) - 1) / 2) / pick(lod, 4.6, 2.6)
            o = V(np.sin(a * 1.3) * .25, 1.19 + .10 * a * a, .50 + .37 * np.cos(a * 1.25))
            d = V(np.sin(a * 1.3), .1, np.cos(a * 1.25))
            ps.append(skin(S.place(leaf(.17, .10, "leaf" if i % 2 else "cloth", bend=.2, tint=float(i % 2 == 0), n=2), aim(o, V(d[0] * .3, -1, .15), d)), HORSE.w("body")))
    return ps + list(HORSE.mount(e_rider(lod)))


# --- general, eagle rider, townspeople -----------------------------------------------------------------------------------------------
def warden(lod, horse=False):
    """Warden: pale gold scales, a crest of leaves, bow and quiver, a long cloak and a banner."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod, helmet=True, tris=(460, 160, 36)) + leaf_helm(lod) + hands(lod)
    ps += [torso(f, [(-.06, .020), (.45, .024), (.97, .010)], n, "quarter", smooth=70), torso(f, [(.18, .036), (.34, .044), (.52, .050), (.74, .054), (.92, .028)], n, "steel", smooth=40), torso(f, [(.66, .058), (.74, .060)], n, "gold"), torso(f, [(.28, .046), (.34, .050)], n, "gold")]
    if lod < 2:
        for s in (-1, 1):
            p = S.place(leaf(.30, .14, "gold", bend=-.35, n=3), aim((s * .02, 1.16, .172), (s * .42, 1, .10), (0, 0, 1)))
            ps.append({**p, "w": trunk(p["v"])})
    ps += belt(lod, "gold", r=.160) + leaf_skirt(lod, tint=1, length=.50, out=.26, r=(.165, .140), width=.21) + leaf_pads("l", lod, "gold", 4, .27) + leaf_pads("r", lod, "gold", 4, .27) + boots(f, lod, "leather", .02)
    ps += [cape(.72 if horse else .14, 1.47, .34 if horse else .42, .20, -.34, -.165, pick(lod, 9, 6, 3), pick(lod, 7, 4, 2), "cloth", tint=1, seed=8)]
    for s in "lr":
        m = pick(lod, 9, 6, 4)
        ps += [limb(f, "upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.08, .014), (.5, .022), (1.04, .018)], m, "quarter", s, smooth=60), limb(f, "lowerarm", "hand", ["lowerarm"], [(-.05, .022), (.4, .022), (.92, .020)], m, "gold", s, smooth=45),
               limb(f, "thigh", "calf", ["thigh"], [(-.02, .010), (.5, .012), (1.05, .012)], m, "leather", s, smooth=70), limb(f, "calf", "foot", ["calf"], [(-.02, .034), (.3, .032), (.8, .026)], m, "gold", s, smooth=45)]
    return ps + (elf_quiver(lod) if lod < 2 else []) + standard(lod, pole="gold", tip="gold", wide=.40, high=1.06) + [keep(S.place(elf_bow(max(lod, 1)), ON_BACK, "spine_03")), keep(S.place(leaf_sword(lod, .98, .056, .08, True), GR, "hand_r"))]


def warden_rides(lod):
    return HORSE.flesh(lod, "white") + HORSE.tack(lod, "white", "gold", y0=.62, length=.90) + HORSE.mount(warden(lod, True))


def e_u14(lod):
    """An elf with a long spear on a great eagle."""
    b, E = EAGLE, np.eye(len(BONES))
    body = b.w("body")
    ps = [b.form.levels()[lod]] + b.wing.make(b, lod) + b.tail_feathers(lod) + b.mount(list(e_rider(lod)[:-1]) + [keep(S.place(thorn_spear(lod, 3.1, .34), GR, "hand_r"))])
    if lod < 2:
        m = pick(lod, 12, 8)
        ring = lambda z, w, h, y, r: keep(skin(sweep([(w * math.sin(a), y + h * math.cos(a), z) for a in np.arange(m + 1) * 2 * np.pi / m], r, pick(lod, 5, 3), "leather", body, flat=.45), body))
        ps += [ring(.42, .405, .455, 1.485, .030), ring(.10, .425, .470, 1.460, .026)]
        ps.append(keep(skin(sweep([(0, 2.00, .06), (0, 1.955, .20), (0, 1.94, .40), (0, 1.99, .58)], [.12, .19, .185, .07], pick(lod, 9, 6), "leather", body, flat=.36), body)))

        def held(v):
            t = np.clip((v[:, 2:] - .75) / .3, 0, 1)
            return E[b.i["neck"]] * t + E[b.i["body"]] * (1 - t)
        ps += [keep(sweep([(sx * .055, 1.99, 1.33), (sx * .24, 1.94, .98), (sx * .12, 2.08, .80)], .011, 3, "gold", held)) for sx in (-1, 1)]  # reins
    return ps


def garland(lod, y=.055):
    c, k, out = HEAD + [0, y, -.012], pick(lod, 13, 8, 0), []
    for i in range(k):
        a = 2 * np.pi * i / k
        d = V(math.sin(a), 0, math.cos(a) * 1.18)
        out.append(S.rigid(S.place(leaf(.070, .036 * pick(lod, 1, 1.4), "leaf" if i % 3 else "white", bend=.3, n=2), aim(c + d * .094, V(math.cos(a), .55 * (-1) ** i, -math.sin(a)), d)), "Head"))
    return out


CLOTHES = {n: slim(U.part("Male_Ranger_" + n, "ranger", .5 if n == "Body" else 0.0), .90) for n in ("Body", "Arms", "Legs")}


def e_u15(lod):
    """Elf of the woods without weapons: tunic, sash, a wreath of leaves."""
    f, n = FIT_HE, pick(lod, 14, 9, 6)
    ps = head(lod) + hands(lod) + garland(lod) + boots(f, lod, "leather", .10)
    ps += [(CLOTHES["Body"], pick(lod, 620, 190, 50)), (CLOTHES["Arms"], pick(lod, 360, 110, 30)), (CLOTHES["Legs"], pick(lod, 380, 130, 36))]
    return ps + [wide_skirt(lod, .66, "cloth", 1.0, .05, (.165, .140), folds=.03), torso(f, [(.0, .034), (.10, .036)], n, "leather")]


def e_u16(lod):
    """Elf woman: long dress in two colours, golden girdle, flowers in her hair."""
    f, n, m = FIT_SHE, pick(lod, 14, 9, 6), pick(lod, 9, 6, 4)
    ps = head(lod, True) + hands(lod, True) + garland(lod)
    ps += [(U.cut(SHE, (SHE["w"][:, IDX["spine_03"]] + SHE["w"][:, IDX["neck_01"]] > .1) & (SHE["v"][:, 1] > 1.385)), pick(lod, 150, 80, 20)), torso(f, [(-.08, .010), (.2, .008), (.45, .010), (.72, .013), (.90, .007), (.99, -.002)], n, "white", smooth=70)]
    ps += [wide_skirt(lod, .05, "white", 0, .20, (.143, .118)), wide_skirt(lod, .40, "cloth", 1.0, .15, (.150, .125), .22)] + belt(lod, "gold", r=.150)
    for s in "lr":
        ps += [f.tube(L("upperarm", s), L("lowerarm", s), ["upperarm_" + s, "clavicle_" + s], [(-.12, .012), (.4, .014), (1.02, .016)], m, "white", front=UP, smooth=65), f.tube(L("lowerarm", s), L("hand", s), ["lowerarm_" + s], [(-.02, .018), (.5, .030), (.90, .070)], m, "white", front=UP, smooth=65, double=lod < 2)]
    return ps + (boots(f, 1, "leather", .55) if lod < 2 else [])


RIG = ElfMore()
HORSE, GIANT_, EAGLE = Horse(RIG), Bear(RIG), Eagle(RIG)
at_ = lambda n, a, b, r: (EAGLE.i[n], a, b, r)
EAGLE.form = EagleBody("own5", near([at_("body", (0, 1.5, .45), (0, 1.55, -.70), .40), at_("neck", (0, 1.78, .80), (0, 2.05, 1.40), .17), at_("tail", (0, 1.55, -.92), (0, 1.55, -1.05), .12)] + [at_("leg_" + s, (sx * .22, 1.12, -.08), (sx * .25, .34, -.05), .13) for s, sx in (("l", 1), ("r", -1))], .05))
PICTURES = lambda: [animals.horse_white(), animals.picture("bear"), animals.picture("bearman"), animals.picture("dendroid"), feather_picture((.42, .27, .14), (.17, .10, .06), (.74, .56, .30), .8), animals.picture("eagle")]
RIG.beast_clips = {**HORSE.baked(), **GIANT_.baked(), **EAGLE.baked()}
WOOD = "Generated; animations Quaternius (CC0), adapted"
UNITS |= {
    "E-U04": soldier("Ranger", e_u04, XBOW, "Quaternius (CC0) body, ranger outfit and animations; hat, leaves and crossbow generated"), "E-U06": soldier("Dendroid", e_u06, FISTS, WOOD), "E-U07": soldier("Great Bear", e_u07, MAUL, WOOD),
    "E-U08": dict(name="Unicorn Knight", beast=HORSE, make=e_u08, arms=e_rider, states=HORSE_STATES, source="Generated unicorn, clothes and sword; rider's body and hair Quaternius (CC0)"),
    "E-U09": soldier("Sun Druid", e_u09, CAST, SRC_ALL), "E-U10": soldier("Dryad", e_u10, CAST, SRC_ALL)}
UNITS["E-U11"] = giant("Gigantic Bear", GIANT_, bear_quad, lambda lod: e_u02(lod)[:-2], "Generated; driver's body Quaternius (CC0)")
for q in ("E-U06", "E-U07"):
    UNITS[q]["budget"] = GIANTS
UNITS |= {"E-G01": spirit_unit(HORSE, "Spirit unicorn", horn=True), "E-U13": soldier("Warden", warden, UNITS["E-U01"]["states"], SRC_ALL), "E-U13r": dict(name="Warden on a white horse", beast=HORSE, make=warden_rides, states=HORSE_STATES, source=SRC_ALL),
          "E-U14": dict(name="Eagle Rider", beast=EAGLE, make=e_u14, states=FLYER, source="Generated eagle, clothes and spear; rider's body and hair Quaternius (CC0)"),
          "E-U15": dict(name="Elf", make=e_u15, states=BRAWL, work=WORK, source="Quaternius (CC0) body, hair, clothes and animations; sash and wreath generated"), "E-U16": dict(name="Elf Woman", make=e_u16, states=BRAWL, work=WORK, source="Quaternius (CC0) body, hair and animations; dress generated")}
UNITS["E-U12"] = soldier("Elf Queen", lambda lod: heroes.elf_queen(FIT_SHE, SHE, lod) + [keep(S.place(heroes.queen_sword(leaf_sword(lod, 1.0, .062, .07, True), lod), GR, "hand_r"))], ["staff_idle", *UNITS["E-U01"]["states"][1:]], SRC_ALL) | {"budget": heroes.HERO}
UNITS["E-U13"]["budget"], UNITS["E-U13r"]["budget"] = GENERAL, GENERAL_RIDES
WEAPONS |= {"E-W04": ("Heartwood crossbow", e_xbow(0)), "E-W09": ("Log", log_club(0)), "E-W10": ("Rider's blade", leaf_sword(0, .95, .050, .10, True)), "E-W11": ("Staff of sunfire", e_fire(0)), "E-W12": ("Flowering staff", e_vine(0))}
import pikemen
UNITS["E-U17"] = pikemen.unit("Glaive Guard", pikemen.e_u17, RIG, "Quaternius (CC0) body, hair and animations; armour, shield and pike generated")
WEAPONS |= {"E-W15": ("Leaf pike", pikemen.weapon(pikemen.pike_of_elves())), "E-W16": ("Living shield", pikemen.shield_piece(pikemen.arms_of_elves()))}
if __name__ == "__main__":
    write(U.OUT, "Elf", RIG, LOOKS, RECOLOUR, UNITS, WEAPONS, PICTURES)
