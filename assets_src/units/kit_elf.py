"""The seven foot units of the elves (E-U01..E-U07) on the kit: scripts/kit_units.sh elf [ids]
Run after scripts/races.sh elf, which makes the older look of these units (and their movements)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import U, S, IDX, BONES, keep, write, shrink
from elf2 import RIG  # the movements of all elves, so that building a few units loses none of the others
from giant_bodies import BearMan, Dendroid
from body import body_of
from more import man_segs
import pikemen
from kit import bake
from kit.core import Kit, merge, move, facing, draped, unit
from kit.elf_names import LAYOUT
from kit.elf_parts import Elf, SIDES, HEAD, UP, V, free, kept, lit, leaf, tuft, thorn, branch, mushroom, blade, spear, bow, crossbow


def all_clips(made_by=RIG.all_clips):
    """The pikemen's own movements are made with the pikeman; without this they would be lost from the race's clips."""
    RIG.made = made_by()
    pikemen.clips(RIG)
    return RIG.made


RIG.all_clips = all_clips


def body():
    """The base body as a measure, and its hands at three levels."""
    bind, prims = U.rig.bind, U.rig.base.prims()
    skin = max(prims, key=lambda p: len(p["v"]))
    pos, w = U.rig.reduce(skin, bind)
    f = skin["f"]
    kit = Kit(LAYOUT, pos, f, w)
    t = pos[f]
    key, inv = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
    whole = np.zeros_like(key)
    np.add.at(whole, inv.ravel()[f.ravel()], np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0))
    nr = unit(whole[inv.ravel()])
    c = pos[f].mean(1)
    hands = {}
    for s, sx in SIDES:
        mask = c[:, 0] * sx > .69
        q = {"v": pos + nr * .0035, "f": f[mask], "uv": np.zeros((mask.sum(), 3, 2)), "w": w, "tint": np.zeros(mask.sum()), "smooth": 60}
        used, back = np.unique(q["f"], return_inverse=True)
        q = {**q, "v": q["v"][used], "w": w[used], "f": back.reshape(-1, 3)}
        hands[s] = [(p["v"], p["f"], p["w"]) for p in (U.decimate(q, n) for n in (420, 150, 36))]
    return kit, Elf(kit, None, [], hands)


K, E = body()


def both(fn, *a, **k):
    return [p for s, _ in SIDES for p in fn(s, *a, **k)]


def weapon(p, side="r"):
    return free(keep(S.place(p, U.GR if side == "r" else U.GL, "hand_" + side)))


def arm_shield(p, drop=0.0):
    return free(keep(U.on_forearm(p, drop)))


# --- U01 Blade Dancer -----------------------------------------------------------------------------------------------------
def fox_mask():
    ps = E.skull("hair", .98, (0, -.005, -.02))
    o = HEAD + (0, .0, .045)
    ps.append(kept(K.revolve([(.001, .125), (.062, .108), (.095, .050), (.092, -.010), (.060, -.060), (.022, -.100), (.001, -.112)], o, "bone", K.n(14, 9, 6), rz=.85)))
    ps.append(kept(K.tube([o + (0, -.005, .055), o + (0, -.028, .10), o + (0, -.042, .145)], [.050, .030, .008], "bone", K.n(8, 6, 4), w="Head", flat=.75, up=(0, 1, 0))))
    for q in (-1, 1):
        base = o + (q * .058, .085, -.005)
        ps.append(kept(K.tube([base, base + (q * .025, .065, -.005), base + (q * .048, .150, -.015)], [.046, .030, .002], "bone", K.n(7, 5, 3), w="Head", flat=.55, up=(0, 0, 1))))
        if K.lod < 2:
            ps.append(K.tube([base + (q * .006, .018, .022), base + (q * .040, .110, .006)], [.020, .001], "autumn", 4, w="Head", flat=.3))
            ps.append(leaf(K, o + (q * .016, .012, .082), (q, .45, -.2), (0, 0, 1), .058, .026, "black", "Head", two=False))
            ps.append(leaf(K, o + (q * .030, -.035, .075), (q, .25, -.45), (q * .3, 0, 1), .055, .012, "autumn", "Head", two=False))
    if K.lod < 2:
        ps.append(K.ball(o + (0, -.043, .148), .012, .010, .010, "black", 6, 3, w="Head"))
        ps.append(leaf(K, o + (0, .045, .085), (0, 1, -.25), (0, 0, 1), .07, .028, "gold", "Head", two=False))
    return ps


def long_hair():
    """Pale locks: two beside the mask, a mane down the back."""
    ps = []

    def w(v):
        out = np.zeros((len(v), len(BONES)))
        t = np.clip((v[:, 1] - 1.48) / .16, 0, 1)
        out[:, IDX["Head"]], out[:, IDX["spine_03"]] = t, 1 - t
        return out
    for q, x, y, z, L in ((-1, .085, 1.73, .02, .48), (1, .085, 1.73, .02, .44)):
        path = [HEAD + (q * x, .035, .02), (q * .135, 1.64, .03), (q * .125, 1.52, .115), (q * .155, 1.38, .14), (q * .13, 1.30, .155)]
        ps.append(kept(K.tube(path, [.030, .034, .028, .018, .002], "hair", K.n(7, 5, 3), w=w, flat=.55)))
    for i, x in enumerate(np.linspace(-.075, .075, K.n(4, 3, 2))):
        path = [HEAD + (x * .7, .075, -.075), (x, 1.66, -.135), (x * 1.5, 1.45, -.205), (x * 1.8, 1.22, -.215), (x * 2.4, 1.02 - .06 * (i % 2), -.235)]
        ps.append(free(K.tube(path, [.042, .050, .042, .028, .003], "hair", K.n(7, 5, 3), w=w, flat=.45), .5))
    return ps


def ribbon(path, width, w):
    """A long flowing band of the side's colour."""
    pts = np.array(path, float)
    n = K.n(17, 9, 5)
    t = np.linspace(0, len(pts) - 1, n)
    i = np.clip(t.astype(int), 0, len(pts) - 2)
    u = (t - i)[:, None]
    p0, p1, p2, p3 = pts[np.maximum(i - 1, 0)], pts[i], pts[i + 1], pts[np.minimum(i + 2, len(pts) - 1)]
    c = .5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
    rows = []
    for j in range(n):
        d = unit(c[min(j + 1, n - 1)] - c[max(j - 1, 0)])
        side = unit(np.cross(d, (0, 0, 1)))
        half = width * (1 - .75 * (j / (n - 1)) ** 4) * (1 + .25 * np.sin(j * .9))
        rows.append([c[j] - side * half, c[j] + (0, 0, .012 * np.sin(j * 1.3)), c[j] + side * half])
    return free(K.cloth(rows, "cloth_b", out=(0, 0, 1), w=w, gap=.003), .6)


def u01():
    """Blade Dancer: white fox mask, pale hair, blue scale armour, flowing ribbons, two curved blades."""
    ps = []
    for s, q in SIDES:
        ps += E.legging(s, "scale", .30, .99, .006)
        ps += E.leather_boot(s, .52, "scale", .016, "steel", "steel")
        if K.lod < 2:
            ps.append(kept(leaf(K, (q * .114, .50, .085), (0, 1, .05), (0, 0, 1), .15, .085, "gold", "calf_" + s)))
        ps += E.sleeve(s, "scale", .14, .70, .008) + E.hands(s, "leather") + E.cuff(s, "leather", .012, .63)
        ps += E.sleeve(s, "bronze" if q > 0 else "scale", .49, .68, 0, rows=[(.49, .022), (.54, .018), (.68, .012)])
        ps += E.leaf_shoulder(s, ("scale", "steel"), .95, 2, .0, "steel")
        if K.lod == 0:
            for x0 in (.485, .665):
                ps += E.sleeve(s, "steel", x0, x0 + .018, .026)
    # a woman's cut: narrow waist, full chest and hips
    ps += E.torso("scale", 0, rows=[(.93, .016), (1.01, .006), (1.09, -.006), (1.18, -.004), (1.28, .014), (1.38, .018), (1.47, .006), (1.52, -.006)], ridge=.006)
    for q in (-1, 1):
        ps.append(K.ball((q * .056, 1.335, .098), .060, .058, .050, "scale", K.n(10, 7, 5), K.n(6, 4, 3), w="spine_03"))
    ps += E.belt(1.04, .020, "steel", .04, None) + E.neck("scale")
    if K.lod == 0:
        ps += E.torso("steel", 0, rows=[(1.235, .016), (1.252, .018)]) + E.torso("steel", 0, rows=[(1.45, .016), (1.47, .012)])
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(leaf(K, (q * .015, 1.17, .125), (q * .5, 1, .02), (0, 0, 1), .22, .07, "steel", "spine_02", two=False))
    ps += E.hang([(1.03, 1.0, .140), (.86, 1.25, .17), (.68, 1.35, .175)], -.085, .085, 1, point=.12, most=.85)
    ps += E.hang([(1.02, 1.0, .140), (.80, 1.3, .17), (.56, 1.5, .185)], -.10, .10, -1, point=.14, seed=8)
    ps += E.leaf_skirt(("cloth_b",), 1.01, .27, 9, (.165, .128), .12, .50, .75)
    ps += fox_mask() + long_hair()

    def legw(v):
        return draped({"v": v}, .55, .98, .55)["w"]
    for q in (-1, 1):
        ps.append(ribbon([(q * .10, 1.45, -.14), (q * .27, 1.68, -.16), (q * .43, 1.62, -.14), (q * .40, 1.36, -.17), (q * .31, 1.12, -.19), (q * .42, .90, -.20), (q * .50, .93, -.19)], .040, "spine_03"))
        ps.append(ribbon([(q * .13, 1.03, -.13), (q * .29, .90, -.19), (q * .33, .66, -.22), (q * .45, .46, -.24), (q * .40, .30, -.25)], .042, legw))
    return ps + [weapon(blade(K, .74, .050, .17)), weapon(blade(K, .62, .044, .12), "l")]


# --- U02 Thorn Guard ------------------------------------------------------------------------------------------------------
def thorn_helm():
    """Closed pointed helm of bronze bark: a high peak, leaf fins, a slit visor."""
    ps = []
    o = HEAD
    ps.append(kept(K.revolve([(.001, .235), (.030, .185), (.085, .125), (.116, .055), (.118, -.02), (.108, -.09), (.120, -.145)], o, "bronze", K.n(14, 10, 6), rz=1.12)))
    ps.append(kept(K.tube([o + (0, .018, .115), o + (0, -.06, .142), o + (0, -.165, .128)], [.062, .058, .004], "bronze_d", K.n(8, 6, 4), w="Head", flat=.6, up=(0, 0, 1))))
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(leaf(K, o + (q * .010, .008, .142), (q, .28, -.38), (q * .25, 0, 1), .10, .024, "black", "Head", two=False))
            ps.append(leaf(K, o + (q * .008, .035, .138), (q, .45, -.38), (q * .25, .2, 1), .125, .030, "gold", "Head", two=False))
    for q in (-1, 1):  # fins sweeping up and back
        ps.append(kept(leaf(K, o + (q * .10, .03, .02), (q * .35, 1, -.45), (q, 0, .35), .22, .085, "bronze", "Head")))
    ps.append(kept(leaf(K, o + (0, .10, .105), (0, 1, -.30), (0, 0, 1), .20, .07, "gold", "Head")))
    ps.append(kept(leaf(K, o + (0, .12, -.09), (0, .8, -.8), (0, 1, .4), .19, .08, "bronze", "Head")))
    return ps


def great_leaf_shield():
    """A giant leaf with golden veins and a thorned rim."""
    half = [(0, -.74), (.13, -.55), (.25, -.30), (.32, -.03), (.33, .17), (.26, .35), (.13, .50), (0, .66)]
    o = half + [(-x, y) for x, y in half[-2:0:-1]]
    ps = [K.plate(o, "leafshield", .024, .055, emblem="leafshield", rim="wood", back="leather", w="lowerarm_l")]
    ps.append(K.tube([(0, -.77, .0), (0, -.45, .050), (0, -.05, .070), (0, .35, .050), (0, .70, .0)], [.008, .016, .019, .012, .002], "gold", K.n(5, 4, 3), w="lowerarm_l"))
    if K.lod < 2:
        for i in range(1, len(o)):
            if i == len(half) - 1:
                continue
            x, y = o[i]
            d = unit(V(x, y * .4 + .12, 0))
            ps.append(thorn(K, (x, y, -.006), V(x, y, .0) + d * .085, .020, "wood", "lowerarm_l"))
    return [arm_shield(move(merge(ps), at=(0, -.06, 0)), -.02)]


def u02():
    """Thorn Guard: thorny bronze bark, closed pointed helm, giant leaf shield, thorn spear."""
    ps = []
    for s, q in SIDES:
        if K.lod == 0:
            for y in (.66, .80):
                ps.append(thorn(K, (q * .15, y, .0), (q * .25, y + .09, -.02), .022, "wood", "thigh_" + s))
            for y in (.22, .34):
                ps.append(thorn(K, (q * .13, y, -.02), (q * .22, y + .09, -.05), .020, "wood", "calf_" + s))
            for x in (.34, .40):
                ps += E.sleeve(s, "bronze_d", x, x + .02, .030)
        if K.lod < 2:
            ps.append(kept(thorn(K, (q * .114, .55, .09), (q * .13, .67, .17), .024, "wood", "calf_" + s)))
        ps += E.sleeve(s, "bronze", .24, .42, 0, rows=[(.24, .018), (.30, .026), (.42, .016)])
        ps += E.greave(s, "bronze", "gold", .006, rims="bronze_d") + E.dressed_arm(s, "cloth_g", "bronze", "bronze_d", .022, .46)
        ps += E.leaf_shoulder(s, ("bronze", "bronze_d"), 1.22, 3, .006)
        for i, (dx, dy, dz) in enumerate(((.03, .14, .01), (.13, .11, .06), (.10, .10, -.09), (.20, .02, .02))):
            if K.lod < 2 or i < 2:
                ps.append(kept(thorn(K, (q * (.20 + dx * .5), 1.56 - .02 * i, -.06 + dz * .5), (q * (.22 + dx * 1.4), 1.58 + dy, -.06 + dz * 1.5), .024, "wood", "upperarm_" + s)))
        if K.lod == 0:
            for x in (.53, .60):
                ps.append(thorn(K, (q * x, 1.455, -.10), (q * (x - .04), 1.47, -.19), .016, "wood", "lowerarm_" + s))
    ps += E.cuirass("bronze", .030, 1.50) + E.torso("cloth_g", .012) + E.neck("bronze_d")
    ps += E.patch("leaf_e", -.065, .065, 1.24, 1.37, .060, 1)
    if K.lod < 2:  # vines bound across the chest and waist
        for a in (1, -1):
            pts = [(a * x, y, z) for x, y, z in ((-.17, 1.47, .08), (-.07, 1.36, .19), (.04, 1.24, .185), (.14, 1.10, .14))]
            ps.append(K.tube(pts, .012, "wood", K.n(6, 4), w="body", caps=(False, False)))
        for x in (-.13, .13):
            ps.append(thorn(K, (x, 1.47, .11), (x * 1.6, 1.56, .19), .017, "wood", "spine_03"))
    ps += E.belt(1.02, .052, "leather", .065, "gold")
    ps += E.hang([(1.01, 1.0, .175), (.82, 1.15, .195), (.62, 1.2, .20)], -.085, .085, 1, point=.11)
    ps += E.hang([(1.01, 1.0, .16), (.80, 1.2, .185), (.55, 1.35, .20)], -.13, .13, -1, "cloth_g", "band_root", point=.10, seed=9)
    ps += E.leaf_skirt(("bronze", "bronze_d"), 1.0, .27, 11, (.185, .148), .14, .30, .45)
    ps += thorn_helm() + great_leaf_shield()
    return ps + [weapon(spear(K))]


# --- U03 Archer -----------------------------------------------------------------------------------------------------------
def owl_head():
    """Hood with the face of an owl: round facial discs, amber eyes, hooked beak, ear tufts."""
    ps = E.skull("leather", .95)
    o = HEAD + (0, .045, .0)
    ps.append(kept(K.ball(o + (0, .01, -.005), .150, .135, .135, "feather", K.n(14, 10, 6), K.n(9, 6, 4), w="Head")))
    for q in (-1, 1):
        d = o + (q * .058, -.012, .115)
        m = facing((q * .30, -.08, 1), (0, 1, 0))
        disc = K.revolve([(.001, .030), (.045, .024), (.066, .008), (.070, -.012)], np.zeros(3), "bone", K.n(12, 8, 6), w="Head", caps=(True, False))
        ps.append(kept(move(disc, m, d)))
        eye = d + m @ V(0, .034, 0)
        ps.append(lit(move(K.revolve([(.001, .010), (.022, .006), (.028, -.004)], np.zeros(3), "glow", K.n(9, 7, 5), w="Head", caps=(True, False)), m, eye), .12))
        if K.lod < 2:
            ps.append(K.ball(eye + m @ V(0, .010, 0), .012, .012, .008, "black", 7, 4, w="Head"))
            ps.append(leaf(K, o + (q * .008, .025, .150), (q, .55, -.35), (q * .2, .15, 1), .15, .045, "leather", "Head", two=False))
        ps.append(kept(leaf(K, o + (q * .085, .085, .045), (q * .55, 1, -.05), (0, 0, 1), .17, .085, "feather", "Head")))
    ps.append(kept(K.tube([o + (0, -.008, .140), o + (0, -.040, .178), o + (0, -.085, .165)], [.028, .020, .002], "gold", K.n(7, 5, 3), w="Head", up=(0, 0, 1))))
    if K.lod < 2:  # feathers falling over the neck
        for i, a in enumerate(np.linspace(-2.6, 2.6, K.n(13, 8))):
            d = V(np.sin(a), 0, np.cos(a))
            front = abs(a) < .9
            ps.append(leaf(K, o + d * .118 + (0, -.075 - .02 * front, -.01), d * .35 + (0, -1, 0), d, .11 if front else .17, .075, "bone" if front else "feather", "Head"))
    return ps


def mantle(tiers, seed=1, open_=.42):
    """Layers of leaves and feathers over the shoulders. tiers: (y, rx, rz, length, materials)."""
    ps = []
    rng = np.random.default_rng(seed)
    for t, (y, rx, rz, L, mats) in enumerate(tiers):
        m = K.n(17, 11, 7)
        for i in range(m):
            a = open_ + (2 * np.pi - 2 * open_) * (i + .5 * (t % 2)) / m
            at = (np.sin(a) * rx, y, np.cos(a) * rz - .045)
            d = V(np.sin(a) * .55, -1, np.cos(a) * .45)
            ps.append(leaf(K, at, d, (np.sin(a), .7, np.cos(a)), L * rng.uniform(.88, 1.15), K.n(.085, .12, .17), mats[i % len(mats)], "spine_03", bend=.08))
    return ps


def u03():
    """Archer: owl hood, mantle of orange and green leaves, blue coat with leaf scales, a blossoming bow, two quivers."""
    ps = []
    for s, q in SIDES:
        ps += E.legging(s, "cloth_g", .36, .99, .012) + E.leather_boot(s, .50)
        ps += E.dressed_arm(s, "cloth_g", "leather", "leather", .022, .48)
        if K.lod == 0:
            ps += E.sleeve(s, "gold", .50, .52, .030)
    ps += E.torso("cloth_b", .020) + E.torso("leather", .032, 1.06, 1.42) + E.scale_leaves("autumn", 1.15, 1.36, .046)
    ps += E.belt(1.03, .050, "leather", .07, "gold") + E.strap(1, .048) + E.pouch(-.17, .95, .08) + E.pouch(.16, .95, .10, (.08, .11, .05))
    # the blue coat: open in front, long at the sides and the back
    ps += E.hang([(1.01, 1.0, .165), (.82, 1.05, .185), (.62, 1.1, .19)], -.175, -.035, 1, curve=1.6, point=.07)
    ps += E.hang([(1.01, 1.0, .165), (.82, 1.05, .185), (.62, 1.1, .19)], .035, .175, 1, curve=1.6, point=.07, seed=5)
    ps += E.leaf_skirt(("leather", "autumn"), 1.0, .22, 11, (.170, .138), .12, .34, .35)
    ps += owl_head() + E.neck("leather")
    ps += mantle(((1.56, .19, .15, .19, ("autumn", "autumn", "leaf")), (1.57, .12, .105, .15, ("feather",))))
    ps += mantle(((1.53, .29, .18, .22, ("autumn", "leaf", "autumn")),), 3) if K.lod < 2 else []
    ps += E.cloak("cloth_b", None, .26, top=(.20, -.19), wide=.36, back=-.33, tear=.06)
    ps += E.quiver((-.13, 1.28, -.26), (-.55, 1, -.05)) + E.quiver((-.21, .92, -.08), (-.25, 1, -.40), "pelvis")
    return ps + [weapon(bow(K), "l")]


# --- U04 Ranger -----------------------------------------------------------------------------------------------------------
def moss_hood():
    ps = E.skull("black", .93)
    n = K.n(17, 11, 7)
    rows = []
    prof = [(.215, .004, .006, -.11, .45), (.180, .080, .115, -.030, .50), (.11, .145, .185, -.005, .70), (.01, .150, .180, -.005, .80), (-.08, .132, .150, -.02, .78), (-.15, .185, .155, -.035, .55), (-.19, .235, .175, -.045, .45)]
    for y, rx, rz, z, gap in prof:
        a = np.linspace(gap, 2 * np.pi - gap, n)
        rows.append(np.stack([np.sin(a) * rx, np.full(n, HEAD[1] + y), np.cos(a) * rz + z], 1))
    ps.append(kept(K.cloth(rows, "moss", "black", out=None, w="Head", gap=.010)))
    # the dark mask: a face of carved bark under the hood
    o = HEAD + (0, -.012, .024)
    ps.append(kept(K.revolve([(.001, .085), (.060, .070), (.078, .020), (.070, -.040), (.040, -.090), (.001, -.112)], o, "iron", K.n(10, 8, 5), rz=1.05)))
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(lit(leaf(K, o + (q * .012, .012, .083), (q, .32, -.32), (q * .25, 0, 1), .055, .020, "glow", "Head", two=False), .25))
            ps.append(leaf(K, o + (q * .006, -.015, .086), (q * .55, -1, -.25), (q * .3, 0, 1), .085, .030, "gold", "Head", two=False))
        for i, a in enumerate(np.linspace(.6, 2 * np.pi - .6, K.n(15, 8))):  # leaves round the face opening and over the crown
            y = .02 + .13 * np.cos(a * .5) ** 2
            p = HEAD + (np.sin(a) * .135, y, np.cos(a) * .125 - .01)
            ps.append(leaf(K, p, (np.sin(a) * .4, -1, .12), (np.sin(a), .4, np.cos(a)), .11, .07, ("moss", "leaf", "crown")[i % 3], "Head"))
    for x, y, z, r in ((.02, .175, -.04, .050), (-.075, .135, .0, .038), (.10, .105, -.05, .032)):
        ps += mushroom(K, HEAD + (x, y - .02, z), (x * 2.5, 1, z), r) if K.lod < 2 else []
    return ps


def u04():
    """Ranger: deep hood and cloak of moss and leaves with mushrooms, dark mask, crossbow."""
    ps = []
    for s, q in SIDES:
        ps += E.legging(s, "cloth_g", .30, .99, .020) + E.leather_boot(s, .46, "leather", .016, "bronze")
        ps += E.knee(s, "leather", "bronze", .0)[1:]
        ps += E.dressed_arm(s, "cloth_g", "leather", "leather", .024, .48)
        if K.lod == 0:
            for y in (.16, .24, .32):
                ps += E.legging(s, "wood", y, y + .022, .030)
    ps += E.torso("cloth_g", .028) + E.torso("jerkin", .040, 1.04, 1.45)
    if K.lod == 0:
        for y in (1.10, 1.22):
            ps += E.torso("leather", .048, y, y + .028) + E.belt(1.02, .056, "leather", .07, "bronze")
    ps += E.strap(1, .052) + E.strap(-1, .056) + E.pouch(-.18, .95, .08) + E.pouch(.10, .95, .15) + E.pouch(.18, .94, .06)
    ps += E.leaf_skirt(("moss", "cloth_g", "leaf"), 1.0, .34, 13, (.185, .150), .14, .34, .35)
    ps += moss_hood() + E.neck("cloth_g")
    ps += E.cloak("moss", "cloth_g", .46, hem=None, top=(.25, -.19), wide=.41, back=-.33, tear=.10, curl=.6, y1=1.52)
    ps += mantle(((1.555, .21, .16, .17, ("moss", "leaf", "moss")), (1.51, .31, .19, .19, ("moss", "crown", "leaf"))), 7, .12)
    for y, z, x in ((1.33, -.27, .27), (1.13, -.305, .32), (.93, -.33, .36), (.73, -.34, .38)):  # leaves down the cloak
        for i, a in enumerate(np.linspace(-1, 1, K.n(6, 4, 0))):
            at = (a * x, y + .03 * (i % 2), z - .045 + .12 * a * a)
            ps.append(free(leaf(K, at, (a * .2, -1, -.12), (a * .5, .2, -1), .22, K.n(.12, .17, .2), ("moss", "leaf", "crown", "autumn")[(i + int(y * 10)) % 4 if i % 3 == 0 else i % 3], "spine_02", two=False), .5))
    if K.lod < 2:
        for x, y, z, r in ((-.27, 1.55, -.02, .045), (-.32, 1.50, -.09, .032), (.26, 1.55, -.07, .040), (.33, 1.48, .0, .028)):
            ps += mushroom(K, (x, y, z), (x, 1, 0), r, "spine_03")
    ps += E.quiver((-.17, .93, .02), (-.12, 1, -.35), "pelvis", 6, "bone")
    return ps + [weapon(crossbow(K))]


# --- U05 golden knight ----------------------------------------------------------------------------------------------------
def antlers(o, size=1.0, mat="wood"):
    """Great branched antlers of a stag from the skull at o."""
    ps = []
    for q in (-1, 1):
        at = lambda *p: o + V(*p) * (q, 1, 1) * size
        beam = [at(.035, 0, 0), at(.13, .07, -.035), at(.24, .15, -.04), at(.29, .27, -.01), at(.25, .39, .03)]
        ps.append(kept(branch(K, beam, [.026, .024, .019, .013, .003], mat, "Head")))
        for i, tip in ((1, (.11, .22, .05)), (2, (.37, .21, .03)), (2, (.17, .31, .05)), (3, (.39, .37, -.02)))[:K.n(4, 4, 2)]:
            ps.append(kept(branch(K, [beam[i], (beam[i] + at(*tip)) / 2 + (0, -.008, 0), at(*tip)], [.016, .011, .002], mat, "Head")))
    return ps


def bell(at, r=.026, bone="Head"):
    at = V(*at)
    ps = [K.tube([at + (0, r * 2.6, 0), at + (0, r, 0)], .0035, "black", 3, w=bone, caps=(False, False))]
    ps.append(K.revolve([(.001, r * 1.1), (r * .65, r * .8), (r * .75, 0), (r * 1.1, -r * .8)], at, "gold", K.n(8, 6), w=bone, caps=(True, False)))
    return ps


def stag_mask():
    ps = E.skull("cloth_g", 1.05, (0, 0, -.012))
    o = HEAD + (0, .025, .035)
    ps.append(kept(K.ball(o + (0, .022, .012), .088, .090, .075, "hair", K.n(12, 9, 6), K.n(8, 5, 3), w="Head")))
    ps.append(kept(K.tube([o + (0, .035, .03), o + (0, .02, -.04), HEAD + (0, .01, -.07)], [.080, .072, .030], "hair", K.n(10, 7, 4), w="Head", smooth=80)))
    muzzle = [o + (0, .015, .055), o + (0, -.055, .110), o + (0, -.125, .140), o + (0, -.170, .150)]
    ps.append(kept(K.tube(muzzle, [.062, .040, .028, .022], "hair", K.n(10, 7, 4), w="Head", flat=.85, up=(0, 0, 1))))
    for q in (-1, 1):
        ps.append(kept(leaf(K, o + (q * .020, .048, .084), (q, -.12, -.25), (q * .3, .1, 1), .072, .050, "black", "Head", two=False)))
        if K.lod < 2:
            ps.append(K.ball(o + (q * .046, .040, .088), .010, .010, .006, "glow", 6, 3, w="Head"))
            ps.append(leaf(K, o + (q * .006, .085, .080), (q, .12, -.3), (0, .3, 1), .09, .028, "hair", "Head", two=False))
            ps.append(leaf(K, o + (q * .008, -.160, .168), (q * .5, -.6, 0), (0, 0, 1), .032, .016, "black", "Head", two=False))
            ps.append(leaf(K, o + (q * .075, .045, .0), (q, .25, -.35), (0, 0, 1), .13, .065, "hair", "Head"))
    ps += antlers(o + (0, .085, -.005), 1.15, "wood")
    if K.lod < 2:
        for q in (-1, 1):
            for x, y in ((.20, .14), (.30, .26), (.36, .14)):
                ps += bell(o + (q * x * 1.12, y + .03, -.02))
        for q, x, y in ((-1, .13, .09), (1, .24, .18), (-1, .28, .24)):
            ps += tuft(K, o + (q * x, y + .08, -.04), .02, K.n(4, 2), .09, "leaf", "Head", int(x * 100))
    return ps


def tree_shield():
    o = [(0, -.50), (.17, -.36), (.27, -.12), (.29, .17), (.23, .25), (.10, .26), (0, .32), (-.10, .26), (-.23, .25), (-.29, .17), (-.27, -.12), (-.17, -.36)]
    sh = K.plate(o, "cloth_b", .024, .035, curve=.6, emblem="tree_b", rim="gold", back="leather", w="lowerarm_l")
    return arm_shield(sh, -.17)


def u05():
    """Golden knight: stag skull with great antlers and bells, pale gold plate, green cloak, blue shield with the golden tree."""
    ps = []
    for s, q in SIDES:
        ps += E.greave(s, "gold", "bronze", .008, rims="bronze") + E.dressed_arm(s, "bronze_d", "gold", "gold", .026, .45)
        ps += E.sleeve(s, "gold", .25, .41, 0, rows=[(.25, .018), (.31, .026), (.41, .018)])
        ps += E.pauldron(s, "gold", 1.20, 3, "bronze")
    ps += E.cuirass("gold", .032, 1.50, True, "bronze") + E.neck("bronze_d")
    ps += E.patch("leaf_au", -.075, .075, 1.22, 1.39, .066, 1)
    if K.lod == 0:
        for y, t in ((1.19, .040), (1.44, .046), (1.05, .056), (.97, .058)):
            ps += E.torso("bronze", t, y, y + .022)
        for s, q in SIDES:
            ps.append(leaf(K, (q * .125, .84, .085), (q * .05, -1, .05), (q * .2, 0, 1), .17, .085, "leaf_au", "thigh_" + s, two=False))
            for x in (.30, .38):
                ps += E.sleeve(s, "bronze", x, x + .018, .032)
    ps += E.belt(1.01, .058, "leather", .065, "gold")
    ps += E.hang([(1.0, 1.0, .185), (.78, 1.2, .205), (.52, 1.35, .215)], -.095, .095, 1, point=.12)
    ps += E.hang([(1.0, 1.0, .17), (.75, 1.2, .20), (.50, 1.3, .21)], -.12, .12, -1, "cloth_b", "band_knot", point=.10, seed=4)
    ps += E.leaf_skirt(("gold",), 1.0, .26, 12, (.190, .152), .13, .30, .5)
    ps += E.cloak("cloth_g", None, .14, "band_knot", top=(.23, -.20), wide=.43, back=-.36, curl=.4)
    ps += stag_mask()
    return ps + [tree_shield(), weapon(blade(K, .98, .058, .0, .22, "gold", "cross"))]


# --- U06 Dendroid ---------------------------------------------------------------------------------------------------------
def sculpted(kind, slot, segs, pick_mat, soft=75):
    """A sculpted body with the kit's picture. pick_mat: centres of the faces -> [(mask, cell), ...], the first that fits wins."""
    b = body_of(kind, slot, man_segs(*segs)).levels()[K.lod]
    v, f, w = b["v"], b["f"], b["w"]
    if K.lod == 2 and len(f) > 240:  # far away the body itself has to give way
        q = shrink({"v": v, "f": f, "uv": np.zeros((len(f), 3, 2)), "tint": np.zeros(len(f)), "w": w, "smooth": 80}, 220)
        v, f, w = q["v"], q["f"], q["w"]
    c = v[f].mean(1)
    left = np.ones(len(f), bool)
    ps = []
    for mask, mat in pick_mat(c):
        m = mask & left
        left &= ~m
        if not m.any():
            continue
        used, back = np.unique(f[m], return_inverse=True)
        p = K.piece(v[used], back.reshape(-1, 3), mat, w=w[used], smooth=soft)
        ps.append({**p, "keep": True, "skin": True})
    return ps


def clump(at, r, mat, bone, seed, squash=.70):
    """A rounded cluster of foliage: a dark heart and overlapping leaves over it."""
    rng = np.random.default_rng(seed)
    at = V(*at)
    ps = [kept(K.ball(at, r * .72, r * .72 * squash, r * .66, "crown_d", K.n(11, 8, 5), K.n(7, 5, 3), w=bone, smooth=70))]
    n = K.n(34, 9, 0)
    for i in range(n):  # evenly over the ball, hanging downwards
        y = 1 - 2 * (i + .5) / n
        a = i * 2.39996 + seed
        d = V(np.sin(a) * np.sqrt(1 - y * y), y, np.cos(a) * np.sqrt(1 - y * y))
        p = at + d * (r, r * squash, r * .9) * rng.uniform(.82, 1.02)
        down = unit(V(0, -1, 0) + d * .45 + rng.normal(size=3) * .25)
        ps.append(leaf(K, p - down * r * .25, down, d + UP * .25, r * .62 * K.n(1, 1.5), r * .40 * K.n(1, 1.6), "crown_d" if y < -.45 else mat, bone, bend=.10, two=False))
    return ps


def twisted(a, b, r0, r1, bone, turns=1.1, phase=0.0, n=3):
    """Roots wound round a limb from a to b."""
    a, b = V(*a), V(*b)
    d = unit(b - a)
    x = unit(np.cross(d, (0, 0, 1)))
    y = np.cross(d, x)
    ps = []
    for i in range(n if K.lod == 0 else 0):
        path = []
        for t in np.linspace(0, 1, 9):
            c = phase + i * 2 * np.pi / n + turns * 2 * np.pi * t
            path.append(a + (b - a) * t + (x * np.cos(c) + y * np.sin(c)) * np.interp(t, (0, 1), (r0, r1)))
        ps.append(K.tube(path, [r0 * .34 * (1 - .3 * t) for t in np.linspace(0, 1, 9)], "trunk", 5, w=bone, caps=(False, False)))
    return ps


def tree_face():
    """A carved wooden face: brow, long nose, deep eyes that glow, moustache and a beard of roots."""
    o = V(0, 1.685, .045)
    ps = [kept(K.ball(o, .088, .125, .088, "trunk", K.n(12, 9, 6), K.n(9, 6, 3), w="Head"))]
    for q in (-1, 1):
        ps.append(kept(branch(K, [(q * .006, 1.718, .136), (q * .055, 1.752, .134), (q * .125, 1.742, .07)], [.024, .022, .004], "wood", "Head")))
        ps.append(leaf(K, (q * .012, 1.704, .136), (q, .25, -.25), (q * .25, 0, 1), .082, .038, "black", "Head", two=False))
        ps.append(lit(K.ball((q * .044, 1.704, .143), .019, .010, .008, "glow", K.n(8, 6, 4), 3, w="Head"), .8))
        ps.append(kept(branch(K, [(q * .030, 1.668, .125), (q * .075, 1.650, .105), (q * .095, 1.69, .05)], [.022, .018, .004], "wood", "Head")))
        ps.append(kept(branch(K, [(q * .006, 1.640, .145), (q * .060, 1.615, .150), (q * .095, 1.545, .150), (q * .135, 1.50, .14)], [.020, .019, .012, .002], "wood", "Head")))
    ps.append(kept(branch(K, [(0, 1.730, .130), (0, 1.690, .158), (0, 1.648, .168)], [.015, .019, .024], "wood", "Head")))
    for i, x in enumerate((-.066, -.044, -.022, 0, .022, .044, .066)[::K.n(1, 1, 2)]):
        L = .36 - 2.4 * abs(x) + .03 * (i % 2)
        ps.append(kept(branch(K, [(x * .8, 1.610, .118), (x * 1.1, 1.610 - L * .35, .170), (x * 1.0, 1.610 - L * .72, .165), (x * 1.5, 1.610 - L, .150)], [.020, .020, .012, .002], "wood" if i % 3 else "trunk", "Head", 5)))
    return ps


def heart():
    """A glowing cleft in the chest between two lips of bark."""
    ps = [lit(K.ball((0, 1.325, .135), .046, .120, .040, "glow", K.n(10, 7, 5), K.n(7, 5, 3), w="spine_03"), .6)]
    for q in (-1, 1):
        ps.append(kept(branch(K, [(q * .010, 1.485, .150), (q * .070, 1.40, .178), (q * .080, 1.31, .180), (q * .045, 1.22, .165), (q * .004, 1.17, .145)], [.016, .030, .032, .026, .010], "trunk", "spine_03", 6)))
    if K.lod < 2:
        for dx, dy in ((-.11, .07), (.11, .02), (-.09, -.10), (.075, -.13)):
            ps.append(lit(K.tube([(dx * .35, 1.32 + dy * .35, .165), (dx * .75, 1.32 + dy * .8, .172), (dx, 1.32 + dy, .150)], [.009, .006, .001], "glow", 4, w="spine_03"), .35))
    return ps


def u06():
    """Dendroid: a tree man of twisted bark, a great crown on branch antlers, a bearded face, an amber heart, root feet."""
    ps = sculpted(Dendroid, "own3", (.07, .09, .15), lambda c: [(np.ones(len(c), bool), "trunk")])
    if K.lod == 2:  # far away: limbs as plain trunks, the crown in three masses, the heart (the sculpted body will not collapse so far)
        B = lambda n: U.rig.bind[n][:3, 3]
        ps = [K.tube([(0, .95, -.03), (0, 1.30, -.02), (0, 1.52, -.03)], [.15, .19, .11], "trunk", 6, w="body", caps=(False, True)), K.ball(HEAD, .09, .13, .10, "trunk", 6, 4, w="Head")]
        for q, t in (("l", 1), ("r", -1)):
            ps.append(K.tube([B("upperarm_" + q), B("lowerarm_" + q), B("hand_" + q) + (t * .14, -.05, 0)], [.11, .085, .06], "trunk", 4, w="body", caps=(False, False)))
            ps.append(K.tube([B("thigh_" + q), B("calf_" + q), B("foot_" + q) * (1, 0, 1) + (0, .02, 0)], [.11, .085, .15], "trunk", 4, w="body", caps=(False, False)))
        ps += [kept(K.ball((x, y, -.08), r, r * .7, r * .8, mat, 7, 4, w="Head")) for x, y, r, mat in ((0, 2.22, .30, "crown"), (.34, 2.03, .22, "crown_g"), (-.34, 2.03, .22, "crown"))]
        ps += [K.tube([(x * .1, 1.75, -.03), (x, 2.02, -.08)], [.05, .03], "trunk", 3, w="Head", caps=(False, False)) for x in (-.3, 0, .3)]
        return ps + [lit(K.ball((0, 1.33, .15), .07, .09, .04, "glow", 6, 3, w="spine_03"), .55)]
    at = lambda n: U.rig.bind[n][:3, 3]
    for s, q in SIDES:
        ps += twisted(at("upperarm_" + s) + (q * .03, 0, 0), at("lowerarm_" + s), .092, .070, "upperarm_" + s, .8, q)
        ps += twisted(at("lowerarm_" + s), at("hand_" + s), .074, .068, "lowerarm_" + s, -.9, q)
        ps += twisted(at("thigh_" + s), at("calf_" + s), .098, .075, "thigh_" + s, .7, q)
        ps += twisted(at("calf_" + s), at("foot_" + s), .075, .090, "calf_" + s, -.8, q)
        # long claws of root
        for i, z in enumerate((-.05, 0, .05)[:K.n(3, 3, 2)]):
            o = V(q * .80, 1.42 - .012 * abs(i - 1), -.06 + z)
            ps.append(kept(branch(K, [o, o + (q * .11, .0, z * .5), o + (q * .19, -.07, z * .8), o + (q * .19, -.18, z * .7)], [.032, .026, .018, .002], "trunk", "hand_" + s, 5)))
        ps.append(kept(branch(K, [(q * .79, 1.41, -.01), (q * .84, 1.37, .07), (q * .90, 1.29, .09)], [.028, .020, .002], "trunk", "hand_" + s, 5)))
        x = U.rig.bind["foot_" + s][0, 3]
        for a, r in ((.15, .30), (-.5, .26), (.85, .28), (1.7, .24), (np.pi, .25), (-2.3, .18))[:K.n(6, 5, 3)]:
            a *= q
            wig = V(np.cos(a), 0, -np.sin(a)) * .035 * (-1) ** int(a * 7)
            ps.append(kept(branch(K, [(x, .20, -.06), V(x + np.sin(a) * r * .5, .065, -.05 + np.cos(a) * r * .55) + wig, (x + np.sin(a) * r, .008, -.03 + np.cos(a) * r)], [.075, .046, .005], "trunk", "foot_" + s)))
        # boughs from the shoulders, each with its foliage
        o = V(q * .17, 1.50, -.08)
        for j, (d, rr) in enumerate(((V(.26, .30, -.06), .15), (V(.44, .13, -.02), .11))[:K.n(2, 2, 1)]):
            end = o + d * (q, 1, 1)
            ps.append(kept(branch(K, [o, o + d * (q * .5, .7, .5), end], [.050, .034, .012], "trunk", "spine_03", 5)))
            ps += clump(end + (0, .03, 0), rr, ("crown_g", "crown")[j], "spine_03", 20 + j + int(q * 3))
        if K.lod < 2:  # moss hanging from shoulders and arms
            for i, x2 in enumerate((.22, .30, .55, .66)):
                bone = ("upperarm_" if x2 < .45 else "lowerarm_") + s
                ps.append(leaf(K, (q * x2, 1.52 if x2 < .45 else 1.45, -.01), (q * .1, -1, .1), (0, .2, 1), .17 + .05 * (i % 2), .075, "moss", bone))
    # the crown on top: branch antlers and masses of leaves, far above the head
    for j, (end, r) in enumerate((((0, 2.27, -.07), .24), ((.29, 2.15, -.06), .20), ((-.29, 2.15, -.06), .20), ((.48, 1.97, -.10), .15), ((-.48, 1.97, -.10), .15), ((.15, 2.03, -.19), .19), ((-.15, 2.03, -.19), .19))):
        o = V(end[0] * .12, 1.77, -.03)
        mid = (o + end) / 2 + (end[0] * .12, -.03, .02)
        ps.append(kept(branch(K, [o, mid, end], [.042, .028, .012], "trunk", "Head", 5)))
        ps += clump(end, r, ("crown", "crown_g", "crown")[j % 3], "Head", j)
    for q in (-1, 1):  # bare antler tips before the leaves
        ps.append(kept(branch(K, [(q * .06, 1.77, .03), (q * .19, 1.90, .06), (q * .23, 2.05, .07)], [.030, .020, .003], "wood", "Head")))
        ps.append(kept(branch(K, [(q * .19, 1.90, .06), (q * .33, 1.94, .08)], [.016, .002], "wood", "Head")))
    ps += tree_face() + heart()
    for i, x in enumerate((-.09, -.035, .03, .085)):  # the back is no plank: roots climb it
        ps.append(branch(K, [(x * .8, .98, -.165), (x * 1.3 + .03 * (i % 2), 1.14, -.19), (x * .6, 1.30, -.215), (x * 1.8, 1.50, -.19)], [.028, .032, .028, .016], "wood" if i % 2 else "trunk", "body", 5))
    if K.lod < 2:
        for i, (x, y) in enumerate(((-.12, 1.52), (-.04, 1.46), (.06, 1.55), (.13, 1.47), (-.08, 1.36), (.02, 1.27))):
            ps.append(leaf(K, (x, y, -.225), (x, -1, -.12), (x, .2, -1), .17, .11, "moss" if i % 2 else "crown_d", "spine_03"))
    for i, a in enumerate(np.linspace(-np.pi, np.pi, K.n(15, 9, 5), endpoint=False)):  # strands of moss from the hips
        d = V(np.sin(a), 0, np.cos(a))
        front = abs(a) < .4
        L = (.48 if front else .26) * (1 + .2 * (i % 3 - 1))
        ps.append(draped(leaf(K, (d[0] * .17, 1.01, d[2] * .14 - .02), d * .18 + (0, -1, 0), d, L, .11, ("moss", "leaf", "moss")[i % 3], "pelvis"), 1.01 - L, 1.0, .85))
    return ps


# --- U07 Great Bear -------------------------------------------------------------------------------------------------------
def bear_kit():
    """The bear's own body as the measure its armour is shaped on."""
    b = body_of(BearMan, "own2", man_segs(.09, .11, .18)).levels()[0]
    kit = Kit(LAYOUT, b["v"], b["f"], b["w"])
    x, y = lambda c: c[:, 0], lambda c: c[:, 1]
    trunk = kit.select(lambda c: (abs(x(c)) < .30) & (y(c) > .80) & (y(c) < 1.62) & (abs(c[:, 2]) < .34))
    arm = {s: kit.select(lambda c: (x(c) * q > .22) & (y(c) > 1.2)) for s, q in SIDES}
    leg = {s: kit.select(lambda c: (x(c) * q > 0) & (y(c) < .95) & (abs(x(c)) < .36)) for s, q in SIDES}
    return kit, trunk, arm, leg


BEAR = bear_kit()


def u07():
    """Great Bear: a standing brown bear with blue war paint, bronze leather armour, blue sash and a log club with iron bands."""
    B, trunk, arm, leg = BEAR
    B.lod, B.count = K.lod, 0

    def mats(c):
        x, y, z = c[:, 0], c[:, 1], c[:, 2]
        claws = ((np.abs(x) > .745) & (y < 1.362) & (np.abs(x) < .83)) | ((y < .035) & (z > .14))
        muzzle = (z > .185) & (y > 1.52) & (y < 1.70) & (np.abs(x) < .10)
        return [(claws, "black"), (muzzle, "muzzle"), (np.ones(len(c), bool), "fur")]
    ps = sculpted(BearMan, "own2", (.09, .11, .18), mats, 180)
    ps.append(kept(K.ball((0, 1.657, .342), .036, .027, .024, "black", 9, 5, w="Head")))
    if K.lod < 2:  # far away the sculpted head is enough
        # broad forehead, long rounded muzzle, nose, small eyes, round ears
        ps.append(kept(K.ball((0, 1.722, .058), .138, .112, .128, "fur", K.n(16, 10, 6), K.n(11, 6, 4), w="Head", smooth=180)))
        ps.append(kept(K.tube([(0, 1.690, .12), (0, 1.668, .21), (0, 1.652, .29), (0, 1.648, .335)], [.092, .068, .052, .036], "muzzle", K.n(14, 9, 6), w="Head", flat=.86, up=(0, 1, 0), smooth=180)))
        ps.append(kept(K.tube([(0, 1.745, .13), (0, 1.710, .22), (0, 1.682, .30)], [.042, .032, .018], "fur", K.n(9, 6, 4), w="Head", smooth=80)))
        ps.append(kept(K.tube([(0, 1.625, .11), (0, 1.605, .22), (0, 1.608, .29)], [.062, .040, .022], "muzzle", K.n(10, 7, 4), w="Head", flat=.7, up=(0, 1, 0), smooth=80)))
        ps.append(kept(K.ball((0, 1.668, .345), .034, .025, .022, "black", K.n(10, 7, 5), K.n(6, 4, 3), w="Head")))
        for q in (-1, 1):
            ps.append(kept(K.ball((q * .064, 1.738, .150), .016, .014, .012, "black", 8, 5, w="Head")))
            ear = (q * .108, 1.832, .012)
            ps.append(kept(K.ball(ear, .052, .052, .030, "fur", K.n(11, 8, 5), K.n(7, 5, 3), w="Head")))
            ps.append(K.ball((ear[0], ear[1], ear[2] + .022), .030, .030, .012, "muzzle", K.n(9, 6, 4), 4, w="Head"))
            if K.lod < 2:
                ps.append(K.ball((q * .060, 1.742, .162), .004, .004, .003, "white", 5, 3, w="Head"))
                ps.append(leaf(K, (q * .022, 1.632, .318), (q, -.25, -.55), (q * .4, 0, 1), .085, .012, "black", "Head", two=False))
                ps.append(K.tube([(q * .03, 1.770, .150), (q * .075, 1.778, .146), (q * .122, 1.755, .105)], [.010, .014, .003], "fur", 6, w="Head", flat=.6))
                # blue war paint: on the brow and under the eyes
                ps.append(K.tube([(q * .014, 1.762, .170), (q * .045, 1.800, .145), (q * .085, 1.815, .100)], [.006, .012, .002], "cloth_b", 5, w="Head", flat=.4))
                ps.append(K.tube([(q * .055, 1.712, .168), (q * .100, 1.680, .135), (q * .132, 1.645, .070)], [.006, .014, .002], "cloth_b", 5, w="Head", flat=.4))
                ps.append(K.tube([(q * .050, 1.690, .180), (q * .085, 1.655, .150), (q * .105, 1.610, .100)], [.004, .010, .002], "cloth_b", 5, w="Head", flat=.4))
        if K.lod < 2:  # large soft tufts: a ruff round the neck and at the cheeks
            for j, (y, rx, rz, L, m) in enumerate(((1.665, .128, .075, .12, K.n(13, 9)), (1.585, .175, .130, .15, K.n(15, 10)))):
                for i in range(m):
                    a = .55 + (2 * np.pi - 1.1) * (i + .5 * j) / m
                    d = V(np.sin(a), 0, np.cos(a))
                    ps.append(leaf(K, (d[0] * rx, y, d[2] * rz), d * .55 + (0, -1, 0), d + UP * .4, L, .085, "fur", "Head" if j == 0 else "spine_03"))

    def shell(tris, axis, centre, rows, mat, n=None, **kw):
        if K.lod == 2:
            rows = [rows[0], rows[len(rows) // 2], rows[-1]]
        return B.shell(tris, axis, centre, rows, mat, n=n or B.n(18, 11, 7), **kw)
    spine = lambda y: (0, y, -.02)
    # chest and back of layered plates, a high belly band
    ps.append(shell(trunk, "y", spine, [(1.27, .030), (1.36, .040), (1.45, .034), (1.515, .012)], "bronze", ridge=.012))
    for i, y in enumerate((1.02, 1.10, 1.18)):
        ps.append(shell(trunk, "y", spine, [(y, .042), (y + .02, .034), (y + .105, .022)], "leather" if i % 2 == 0 else "bronze"))
        if K.lod == 0:
            ps.append(shell(trunk, "y", spine, [(y - .002, .046), (y + .012, .046)], "gold"))
    if K.lod < 2:
        d = K.plate([(np.sin(a) * .068, np.cos(a) * .068) for a in np.arange(12) * np.pi / 6], "gold", .014, .022, emblem="leaf_e", rim="gold", w="spine_03")
        ps.append(move(d, at=(0, 1.375, .235), bone="spine_03"))
        for q in (-1, 1):
            pts = [(q * .21, 1.52, .06), (q * .12, 1.45, .215), (q * .045, 1.38, .235)]
            ps.append(K.tube(pts, .022, "leather", K.n(6, 4), w="spine_03", flat=.4))
    # blue sash and the cloths that hang from it
    ps.append(shell(trunk, "y", spine, [(.90, .040), (.95, .060), (1.03, .050)], "cloth_b"))
    ps.append(shell(trunk, "y", spine, [(1.00, .066), (1.035, .066)], "leather"))
    ps += E.hang([(.95, 1.0, .275), (.76, 1.1, .265), (.55, 1.2, .25)], -.11, .11, 1, "moon_b", "band_knot", point=.10, curve=.7, most=.75)
    ps += E.hang([(.96, 1.0, .26), (.78, 1.15, .27), (.58, 1.3, .27)], -.14, .14, -1, "cloth_b", "band_knot", point=.08, curve=.8, seed=6)
    for q in (-1, 1):
        ps += E.hang([(.95, 1.0, .185), (.80, 1.15, .205), (.66, 1.25, .21)], q * .13 - .08, q * .13 + .08, 1, "leather", None, point=.06, curve=2.2, seed=9 + q)
    for s, q in SIDES:
        centre = lambda x, q=q: (q * x, 1.45, -.07)
        # great shoulders of overlapping bronze and leather
        ps += [move(p, at=(q * .085, .015, -.008)) for p in E.leaf_shoulder(s, ("bronze", "leather", "bronze"), 1.55, 3)]
        ps.append(shell(arm[s], "x", centre, [(x, t) for x, t in ((.53, .044), (.58, .030), (.68, .022), (.725, .032))][::(1 if q > 0 else 1)], "bronze", n=B.n(12, 8, 5)))
        if K.lod == 0:
            for x in (.55, .70):
                ps.append(shell(arm[s], "x", centre, [(x, .042), (x + .022, .042)], "gold", n=12))
            for i, x in enumerate((.34, .40, .46)):  # paint round the upper arm
                if i != 1:
                    ps.append(shell(arm[s], "x", centre, [(x, .012), (x + .022, .012)], "cloth_b", n=12))
        legc = lambda y, q=q: (q * .122, y, np.interp(y, (.1, .5, .9), (-.035, .01, -.01)))
        ps.append(shell(leg[s], "y", legc, [(.60, .040), (.68, .032), (.80, .030), (.88, .020)], "leather", n=B.n(12, 8, 5)))
        ps.append(shell(leg[s], "y", legc, [(.14, .022), (.20, .034), (.34, .026), (.40, .030)], "bronze", n=B.n(12, 8, 5)))
    for s, q in SIDES:  # tufts of fur at the elbows, layered plates over the hips
        if K.lod < 2:
            for i in range(K.n(7, 4)):
                a = i * 2 * np.pi / K.n(7, 4)
                d = V(0, np.sin(a), np.cos(a))
                ps.append(leaf(K, V(q * .46, 1.447, -.07) + d * .085, V(q, 0, 0) + d * .35, d, .13, .075, "fur", "lowerarm_" + s))
        for i, (y, out, mat) in enumerate(((.99, .300, "bronze"), (.90, .318, "leather"), (.81, .330, "bronze"))):
            a = np.linspace(.75, 2.35, K.n(7, 5, 3))
            rows = [np.stack([q * np.sin(a) * (out + dr), np.full(len(a), y + dy) + .03 * (a - 1.55) ** 2, np.cos(a) * (out + dr) * .85 - .01], 1)[::q] for dy, dr in ((0, 0), (-.13, .025))]
            ps.append(draped(K.cloth(rows, mat, out=None, smooth=30), .5, 1.0, .85))
            if K.lod == 0:
                ps.append(draped(K.tube(rows[1], .009, "gold", 4, w="pelvis", caps=(False, False)), .5, 1.0, .85))
    return ps + [weapon(iron_log())]


def iron_log():
    """A whole young tree with iron bands."""
    n = K.n(10, 7, 4)
    rows = []
    for y, r, dx in ((-.36, .034, 0), (-.05, .033, 0), (.18, .040, 0), (.36, .080, .004), (.62, .105, .008), (1.02, .122, 0))[::1 if K.lod < 2 else 2] + (((1.02, .122, 0),) if K.lod == 2 else ()):
        rows.append([(r * (1 + .09 * (-1) ** j) * np.sin(a) + dx, y, r * (1 + .09 * (-1) ** j) * np.cos(a)) for j, a in enumerate(np.arange(n) * 2 * np.pi / n)])
    ps = [K.grid(rows, "bark", w="hand_r", caps=(True, False), smooth=50)]
    ps.append(K.revolve([(.116, 1.018), (.001, 1.04)], np.zeros(3), "wood", n, w="hand_r", caps=(False, True)))
    if K.lod < 2:
        for y, r in ((.47, .104), (.90, .130)):
            ps.append(K.revolve([(r, y + .045), (r + .012, y), (r, y - .045)], np.zeros(3), "iron", n, w="hand_r", caps=(False, False)))
        for y, a, L in ((.62, 2.6, .10), (.74, 4.6, .09), (.34, .6, .07)):
            d = V(np.sin(a), .6, np.cos(a))
            ps.append(K.tube([V(0, y, 0) + d * .06, V(0, y, 0) + d * (.09 + L)], [.030, .018], "bark", 5, w="hand_r"))
        ps.append(K.tube([(0, -.07, 0), (0, .11, 0)], .042, "leather", n, w="hand_r"))
        ps += tuft(K, (.13, .80, .03), .02, 4, .12, "leaf", "hand_r", 5)
    return merge(ps)


UNITS_ = (("E-U01", "Blade Dancer", u01), ("E-U02", "Thorn Guard", u02), ("E-U03", "Elven Archer", u03), ("E-U04", "Ranger", u04),
          ("E-U05", "Golden Knight", u05), ("E-U06", "Dendroid", u06), ("E-U07", "Great Bear", u07))


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 2:  # far away: small things are not seen
            ps = [p for p in ps if "skin" in p or np.ptp(p["v"], axis=0).max() > (.18 if "keep" in p else .28)]
        if lod:  # only what moves away from the body stays whole, the rest may be collapsed
            ps = [p if "free" in p or "skin" in p and lod == 1 else {k: v for k, v in p.items() if k != "keep"} for p in ps]
        return ps
    return make


if __name__ == "__main__":
    meta = __import__("json").load(open(U.OUT + "/meta.json"))
    units = {}
    for uid, name, fn in UNITS_:
        old = meta["units"][uid]
        states = [s.split("_", 1)[1] for s in old["states"][:6]]  # the same movements as before
        cell = [k for k, *_ in UNITS_].index(uid)
        units[uid] = dict(name=name, make=maker(fn), pack=lambda ps, lod, i=cell: bake.pack(ps, lod, U.OUT + "/kit_shade.png", i), states=states, budget=(9000, 2000, 440), extra={"kit": True},
                          source="Quaternius (CC0) body and animations; clothes, armour and arms generated (assets_src/units/kit), picture from two sheets made with Gemini")
    if len(sys.argv) <= sys.argv.index("--") + 2:
        sys.argv += list(units)  # only these: every other unit, weapon and clip stays
    write(U.OUT, "Elf", RIG, None, None, units, {}, None)
