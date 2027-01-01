"""The seven foot units of the elves (E-U01..E-U07) on the kit: scripts/kit_units.sh elf [ids]
Run after scripts/races.sh elf, which makes the older look of these units (and their movements)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import U, S, IDX, BONES, keep, shrink
from elf2 import RIG  # the movements of all elves, so that building a few units loses none of the others
from giant_bodies import BearMan, Dendroid
from body import body_of
from more import man_segs
from kit import build
from kit import stubs
from kit.core import Kit, bowstring, shins, merge, move, facing, draped, unit
import heroes, pikemen
from elf import HE, SHE, FIT_SHE, hands as bare_hands
from kit import heads
from kit.eyes import eyes, FEMALE, surface
from elf2 import HORSE, EAGLE, FLYER, WORK, GIANT_
import giants
from kit import elf_beast, beast_pack
from elf import head, hands, FEM
import atlas
from more import HORSE_STATES
from kit.elf_names import LAYOUT
from kit.elf_parts import Elf, SIDES, HEAD, UP, V, free, kept, lit, leaf, tuft, thorn, branch, mushroom, blossom, blade, spear, bow, crossbow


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
def sculpted_head(name, mat, **kw):
    """A finished head of kit/heads, whole at the near levels."""
    p = heads.piece(K, name, mat, **kw)
    return free(kept(p)) if K.lod < 2 else kept(p)


def mantle(tiers, seed=1, open_=.42, count=17, wide=.085):
    """Layers of leaves and feathers over the shoulders. tiers: (y, rx, rz, length, materials)."""
    ps = []
    rng = np.random.default_rng(seed)
    for t, (y, rx, rz, L, mats) in enumerate(tiers):
        m = K.n(count, min(11, count), 7)
        for i in range(m):
            a = open_ + (2 * np.pi - 2 * open_) * (i + .5 * (t % 2)) / m
            at = (np.sin(a) * rx, y, np.cos(a) * rz - .045)
            d = V(np.sin(a) * .55, -1, np.cos(a) * .45)
            ps.append(leaf(K, at, d, (np.sin(a), .7, np.cos(a)), L * rng.uniform(.88, 1.15), K.n(wide, max(.12, wide), .17), mats[i % len(mats)], "spine_03", bend=.08))
    return ps


def cloak_tips():
    """Green and orange leaf tips along the hem and the sides of the archer's cloak (its outline as E.cloak lays it)."""
    top, wide, z0, back, curl, y1, y0 = (.20, -.19), .36, -.19, -.33, .5, 1.47, .26

    def at(t, a):
        hw, z = .20 + (wide - .20) * t ** .7, z0 + (back - z0) * t ** .8
        return V(a * hw, y1 + (y0 - y1) * t - (t ** 4) * .05 * (1 - a * a), z + curl * hw * a * a * (1 - .4 * t) + .035 * (.25 + t) * np.sin(a * 11.0 + 1.3))
    ps = []
    mats = ("leaf", "leaf_red", "leaf")
    spots = [(1.0, a, (a * .3, -1, -.15), i) for i, a in enumerate(np.linspace(-1, 1, K.n(9, 7, 5)))]
    for t, a, d, i in spots:
        p = leaf(K, at(t, a) + (0, .045, -.012), d, (0, 0, -1), .19, K.n(.125, .14, .18), mats[i % 3], "body")
        w = draped(p, y0, .98, .5)["w"]
        ps.append(free({**p, "w": w}, .4))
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
    ps += [sculpted_head("owl", "owlhead", at=(0, 1.693, -.012))] + E.neck("leather")  # a little low: the neck goes down into the collar
    ps += mantle(((1.59, .112, .125, .17, ("leaf", "autumn", "autumn")),), 5, open_=0, count=13, wide=.11)  # leaves over the neck all round
    ps += mantle(((1.54, .19, .15, .18, ("autumn", "autumn", "leaf")), (1.545, .12, .10, .12, ("muzzle",))))
    ps += mantle(((1.53, .29, .18, .22, ("autumn", "leaf", "autumn")),), 3) if K.lod < 2 else []
    ps += E.cloak("cloth_b", None, .26, top=(.20, -.19), wide=.36, back=-.33, tear=.06)
    ps += cloak_tips()
    ps += E.quiver((-.13, 1.28, -.26), (-.55, 1, -.05)) + E.quiver((-.21, .92, -.08), (-.25, 1, -.40), "pelvis")
    return ps + [weapon(bow(K, string=False), "l"), free(keep(bowstring((0, -.86, -.026), (0, .86, -.026))))]


# --- U04 Ranger -----------------------------------------------------------------------------------------------------------
def moss_hood():
    ps = E.skull("leather", .93)
    n = K.n(17, 11, 7)
    rows = []
    prof = [(.215, .004, .006, -.11, .45), (.180, .080, .115, -.030, .50), (.11, .145, .185, -.005, .70), (.01, .150, .180, -.005, .80), (-.08, .132, .150, -.02, .78), (-.15, .185, .155, -.035, .55), (-.19, .235, .175, -.045, .45)]
    for y, rx, rz, z, gap in prof:
        a = np.linspace(gap, 2 * np.pi - gap, n)
        rows.append(np.stack([np.sin(a) * rx, np.full(n, HEAD[1] + y), np.cos(a) * rz + z], 1))
    ps.append(kept(K.cloth(rows, "moss", "moss", out=None, w="Head", gap=.010)))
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


def leaf_mantle(low, mats):
    """One cloak of leaves from the shoulders down the back; the leaves lie on the cloth and move with it."""
    def at(t, a):
        hw, z = .22 + .17 * t ** .7, -.165 - .17 * t ** .8
        return V(a * hw, 1.52 - (1.52 - low) * t, z + .55 * hw * a * a * (1 - .4 * t) + .018 * (.25 + t) * np.sin(a * 8 + 1.3))

    def weigh(p):
        w = draped(p, low, .98, .5)["w"]
        high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
        w = w * (1 - high)
        w[:, IDX["spine_03"]] += high[:, 0]
        return free({**p, "w": w}, .5)
    ps = [weigh(K.cloth([[at(t, a) for a in np.linspace(1, -1, K.n(13, 9, 5))] for t in np.linspace(0, 1, K.n(9, 6, 3))], "moss", "moss", out=(0, 0, -1)))]
    rows, per = K.n(8, 5, 0), K.n(8, 5, 4)
    for j in range(rows):
        t = j / rows
        for i in range(per):
            a = ((i + .25 + .5 * (j % 2)) / per * 2 - 1)
            here = at(t, a)
            down = at(t + 1.5 / rows, a) - here
            ps.append(weigh(leaf(K, here + (0, 0, -.014), down, (a * .4, .3, -1), np.linalg.norm(down), .85 / per, mats[(i + j) % len(mats)], "spine_03", two=False)))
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
    ps += E.torso("cloth_g", .028) + E.torso("leather", .040, 1.04, 1.45)
    if K.lod == 0:
        for y in (1.10, 1.22):
            ps += E.torso("leather", .048, y, y + .028) + E.belt(1.02, .056, "leather", .07, "bronze")
    ps += E.strap(1, .052) + E.strap(-1, .056) + E.pouch(-.18, .95, .08) + E.pouch(.10, .95, .15) + E.pouch(.18, .94, .06)
    ps += E.leaf_skirt(("moss", "cloth_g", "leaf"), 1.0, .34, 13, (.185, .150), .14, .34, .35)
    ps += moss_hood() + E.neck("cloth_g")
    ps += leaf_mantle(.50, ("moss", "leaf", "moss", "crown"))
    ps += mantle(((1.545, .22, .165, .17, ("moss", "leaf", "moss")),), 7, .55)
    if K.lod < 2:
        for a, y, r in ((-1.85, 1.535, .040), (-2.45, 1.520, .030), (2.05, 1.540, .036), (1.55, 1.525, .026)):  # they grow out of the mantle
            out = V(np.sin(a), 0, np.cos(a))
            ps += mushroom(K, V(out[0] * .192, y - .016, out[2] * .15 - .045), out * .45 + UP, r * 1.1, "spine_03")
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


def dark_cowl():
    """A deep hood of dark cloth behind the skull and round the neck, closed below by a gorget."""
    n = K.n(17, 11, 7)
    rows = []
    for y, rx, rz, z, gap in ((.155, .004, .006, -.07, .5), (.130, .080, .090, -.030, .75), (.060, .122, .125, -.025, 1.05), (-.030, .118, .120, -.022, .95), (-.110, .105, .115, -.018, .55), (-.175, .165, .150, -.030, .12), (-.225, .235, .180, -.040, .12)):
        a = np.linspace(gap, 2 * np.pi - gap, n)
        rows.append(np.stack([np.sin(a) * rx, np.full(n, HEAD[1] + y), np.cos(a) * rz + z], 1))
    ps = [kept(K.cloth(rows, "cloth_g", "cloth_g", out=None, w="neck_01", gap=.008))]
    for p in ps:
        high = np.clip((p["v"][:, 1] - 1.55) / .12, 0, 1)
        low = np.clip((1.53 - p["v"][:, 1]) / .08, 0, 1)
        w = np.zeros((len(p["v"]), len(BONES)))
        w[:, IDX["Head"]], w[:, IDX["spine_03"]] = high, low
        w[:, IDX["neck_01"]] = 1 - high - low
        p["w"] = w
    ps.append(kept(K.revolve([(.150, 1.475), (.108, 1.525), (.082, 1.575), (.078, 1.600)], np.array((0, 0, -.022)), "bronze", K.n(16, 10, 7), rz=.95, w="neck_01", caps=(False, False))))
    if K.lod == 0:
        ps.append(K.tube([(np.sin(a) * .114, 1.522, np.cos(a) * .108 - .022) for a in np.linspace(0, 2 * np.pi, 17)], .007, "gold", 4, w="neck_01", caps=(False, False)))
    return ps


def stag_mask():
    """The skull of a stag: a long narrow muzzle that tapers straight forward and down, eye sockets at its sides."""
    ps, hood = [], E.skull("leather", .86, (0, -.015, -.03))
    o = HEAD + (0, -.030, .040)
    ps.append(kept(K.ball(o + (0, .035, .035), .074, .066, .072, "hair", K.n(12, 9, 6), K.n(8, 5, 3), w="Head")))
    path = [o + (0, .040, .070), o + (0, -.015, .118), o + (0, -.085, .150), o + (0, -.150, .172), o + (0, -.178, .178)]
    ps.append(kept(K.tube(path, [.052, .034, .024, .019, .010], "hair", K.n(10, 7, 4), w="Head", flat=.8, up=(0, 0, 1))))
    for q in (-1, 1):
        eye = o + (q * .058, .018, .078)
        ps.append(kept(K.tube([o + (q * .030, .070, .080), o + (q * .072, .052, .072), o + (q * .078, .010, .062), o + (q * .038, -.022, .092)], [.010, .014, .011, .007], "hair", K.n(6, 5, 3), w="Head", caps=(False, False))))
        ps.append(kept(K.ball(eye + (-q * .006, .004, .004), .022, .026, .016, "black", K.n(9, 6, 4), 4, w="Head")))
        if K.lod < 2:
            ps.append(leaf(K, o + (q * .006, -.130, .192), (q * .35, -1, .20), (q * .2, .3, 1), .048, .014, "black", "Head", two=False))
            ps.append(K.tube([o + (q * .008, .085, .092), o + (q * .012, .000, .140), o + (q * .006, -.110, .178)], [.003, .004, .002], "wood", 4, w="Head"))
    ps = hood + [{**p, "v": o + (p["v"] - o) * 1.25} for p in ps]  # larger than the head it covers
    ps += dark_cowl()
    crown = o + (0, .095, .03)
    ps += antlers(crown, 1.15, "wood")
    if K.lod < 2:
        for q in (-1, 1):
            at = lambda *p: crown + V(*p) * (q, 1, 1) * 1.15  # the same points as the antlers
            for p in ((.24, .15, -.04), (.29, .27, -.01), (.37, .21, .03)):
                ps += bell(at(*p) - (0, .026 * 2.6, 0))
        for q, p in ((-1, (.13, .07, -.035)), (1, (.24, .15, -.04)), (-1, (.29, .27, -.01))):
            ps += tuft(K, crown + V(*p) * (q, 1, 1) * 1.15, .012, K.n(4, 2), .085, "leaf", "Head", int(p[0] * 100))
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
    if K.lod < 2:  # leaf-shaped plates, each over a darker one that draws its edge
        for s, q in SIDES:
            for at, down, out, L, W, bone in (((q * .13, 1.47, .135), (-q * .7, -.75, .25), (q * .25, .1, 1), .20, .11, "spine_03"),
                                             ((q * .115, 1.02, .175), (q * .15, -1, .1), (q * .35, 0, 1), .21, .12, "pelvis"),
                                             ((q * .115, .82, .095), (0, -1, .05), (q * .25, 0, 1), .22, .10, "thigh_" + s),
                                             ((q * .115, .27, .025), (0, 1, .12), (q * .2, 0, 1), .19, .08, "calf_" + s)):
                ps.append(kept(leaf(K, V(*at) - unit(V(*down)) * .012, down, out, L * 1.14, W * 1.28, "bronze_d", bone, two=False)))
                ps.append(kept(leaf(K, V(*at) + unit(V(*out)) * .012, down, out, L, W, "gold", bone, two=False)))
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
        return [(claws, "black"), (muzzle, "muzzle"), (y < .10, "coat_d"), (np.ones(len(c), bool), "fur")]
    ps = sculpted(BearMan, "own2", (.09, .11, .18), mats, 180)
    for p in ps:  # the sculpted head takes the place of the body's own
        c = p["v"][p["f"]].mean(1)
        rest = ~((c[:, 1] > 1.61) & (np.abs(c[:, 0]) < .21))
        p["f"], p["uv"], p["tint"] = p["f"][rest], p["uv"][rest], p["tint"][rest]
    ps.append(sculpted_head("bear", "bearhead"))

    # the collar of the armour stands round the neck: the fur goes down inside it
    a = np.linspace(-np.pi, np.pi, K.n(13, 9, 7))
    ring = lambda r, y, dip: np.stack([np.sin(a) * r, y - dip * np.clip(np.cos(a), 0, 1), np.cos(a) * r * np.where(np.cos(a) > 0, 1.14, .92) + .012], 1)
    rows = [ring(.215, 1.455, .0), ring(.172, 1.565, .060)]
    armour = [K.grid(rows, "bronze", closed=False, out=("axis", np.array([(0, r[:, 1].mean(), .012) for r in rows])), w="spine_03")]
    if K.lod < 2:
        armour.append(K.tube(rows[-1], .013, "gold", 3, w="spine_03", caps=(False, False)))

    def shell(tris, axis, centre, rows, mat, n=None, **kw):
        if K.lod == 2:
            rows = [rows[0], rows[len(rows) // 2], rows[-1]]
        armour.append(B.shell(tris, axis, centre, rows, mat, n=n or B.n(14, 11, 7), **kw))
    spine = lambda y: (0, y, -.02)
    # one cuirass of lames from belt to neck, its borders edged, so that fur and plate part cleanly
    shell(trunk, "y", spine, [(1.02, .060), (1.11, .050), (1.115, .064), (1.20, .052), (1.205, .066), (1.29, .056), (1.37, .066), (1.45, .058), (1.515, .034)], "bronze", round_=.25, smooth=50)
    if K.lod == 0:
        for y, t in ((1.022, .066), (1.112, .068), (1.202, .070), (1.488, .052)):
            shell(trunk, "y", spine, [(y, t), (y + .022, t - .004)], "gold", round_=.25)
    shell(trunk, "y", spine, [(.90, .058), (.95, .076), (1.035, .068)], "cloth_b", round_=.25)
    shell(trunk, "y", spine, [(1.00, .083), (1.04, .083)], "leather", round_=.25)
    if K.lod < 2:
        d = K.plate([(np.sin(a) * .072, np.cos(a) * .072) for a in np.arange(12) * np.pi / 6], "gold", .014, .022, emblem="leaf_e", rim="gold", w="spine_03")
        armour.append(move(d, at=(0, 1.37, .262), bone="spine_03"))
    for s, q in SIDES:  # paws with claws and fur over the ankle
        for k, dx in enumerate((-.062, -.031, .0, .031, .062)):
            x, z = q * (.115 + dx * .9), .135 - 1.6 * dx * dx
            ps.append(free(kept(K.tube([(x, .050, z - .01), (x, .034, z + .035), (x, .004, z + .062)], [.015, .010, .001], "black", K.n(5, 4, 3), w="ball_" + s))))
            if K.lod < 2:
                ps.append(leaf(K, (x, .105, z - .075), (q * dx, -.55, 1), (0, 1, .4), .085, .042, "fur", "foot_" + s, two=False))
        if K.lod < 2:
            for i, a in enumerate(np.linspace(0, 2 * np.pi, K.n(9, 6), endpoint=False)):
                d = V(np.sin(a), 0, np.cos(a))
                ps.append(leaf(K, V(q * .118, .175, -.035) + d * .082, d * .45 + (0, -1, 0), d, .095, .050, ("fur", "coat_d")[i % 2], "calf_" + s, two=False))
    ps += E.hang([(.95, 1.0, .295), (.83, 1.05, .265), (.70, 1.1, .235)], -.11, .11, 1, "cloth_b", "band_knot", point=.11, curve=.7, most=.85)
    ps += E.hang([(.96, 1.0, .29), (.84, 1.1, .275), (.72, 1.15, .255)], -.14, .14, -1, "cloth_b", "band_knot", point=.06, curve=.8, seed=6, most=.85)
    for s, q in SIDES:
        centre = lambda x, q=q: (q * x, 1.45, -.07)
        armour += [move(p, at=(q * .095, .035, -.008)) for p in E.leaf_shoulder(s, ("bronze", "leather", "bronze"), 1.62, 3)]
        shell(arm[s], "x", centre, [(.22, .034), (.34, .030), (.46, .026), (.54, .040)], "leather", n=B.n(12, 9, 5), round_=.3)  # nothing gapes under the pauldron
        shell(arm[s], "x", centre, [(.52, .058), (.58, .044), (.68, .036), (.725, .048)], "bronze", n=B.n(11, 9, 5), round_=.4)
        if K.lod == 0:
            for x in (.525, .70):
                shell(arm[s], "x", centre, [(x, .062), (x + .024, .058)], "leather", n=10, round_=.4)
            shell(arm[s], "x", centre, [(.36, .024), (.40, .024)], "cloth_b", n=10, round_=.4)  # paint round the upper arm
        legc = lambda y, q=q: (q * .122, y, np.interp(y, (.1, .5, .9), (-.035, .01, -.01)))

        def own(v, s=s):
            """A leg's armour follows that leg only: in the bind pose the other one is as near."""
            out = B.weights(v, "body")
            for n in ("thigh", "calf", "foot", "ball"):
                other = IDX[n + ("_r" if s == "l" else "_l")]
                out[:, IDX[n + "_" + s]] += out[:, other]
                out[:, other] = 0
            return out
        shell(leg[s], "y", legc, [(.60, .050), (.68, .036), (.685, .052), (.78, .040), (.785, .058), (.88, .046), (.97, .040)], "leather", n=B.n(11, 9, 5), round_=.3, w=own)
        if K.lod == 0:
            for y in (.60, .685, .785):
                shell(leg[s], "y", legc, [(y, .056), (y + .022, .050)], "bronze", n=10, round_=.3, w=own)
        shell(leg[s], "y", legc, [(.13, .038), (.20, .050), (.34, .042), (.41, .050)], "bronze", n=B.n(11, 9, 5), round_=.3, w=own)
    ps += [kept(p) for p in armour]
    amber = lambda at, rx, ry, rz, w: lit(K.ball(at, rx, ry, rz, "glow", 5, 3, w=w), .8)
    ps.append(free(kept(amber((0, 1.37, .285), .036, .045, .022, "spine_03"))))  # an amber on the breast, runes on the club
    runes = [weapon(amber((0, y, s * r), .022, .048, .014, "hand_r")) for y, r in ((.66, .110), (1.00, .124)) for s in (-1, 1)]
    return ps + [weapon(iron_log())] + runes


def iron_log():
    """A whole young tree with iron bands."""
    n = K.n(10, 7, 4)
    rows = []
    for y, r, dx in ((-.36, .034, 0), (-.05, .033, 0), (.18, .040, 0), (.36, .080, .004), (.62, .105, .008), (1.02, .122, 0))[::1 if K.lod < 2 else 2] + (((1.02, .122, 0),) if K.lod == 2 else ()):
        rows.append([(r * (1 + .09 * (-1) ** j) * np.sin(a) + dx, y, r * (1 + .09 * (-1) ** j) * np.cos(a)) for j, a in enumerate(np.arange(n) * 2 * np.pi / n)])
    ps = [K.grid(rows, "trunk", w="hand_r", caps=(True, False), smooth=50)]
    ps.append(K.revolve([(.116, 1.018), (.001, 1.04)], np.zeros(3), "wood", n, w="hand_r", caps=(False, True)))
    if K.lod < 2:
        for y, r in ((.47, .104), (.90, .130)):
            ps.append(K.revolve([(r, y + .045), (r + .012, y), (r, y - .045)], np.zeros(3), "iron", n, w="hand_r", caps=(False, False)))
        for y, a, L in ((.62, 2.6, .10), (.74, 4.6, .09), (.34, .6, .07)):
            d = V(np.sin(a), .6, np.cos(a))
            ps.append(K.tube([V(0, y, 0) + d * .06, V(0, y, 0) + d * (.09 + L)], [.030, .018], "trunk", 5, w="hand_r"))
        ps.append(K.tube([(0, -.07, 0), (0, .11, 0)], .042, "leather", n, w="hand_r"))
        ps += tuft(K, (.13, .80, .03), .02, 4, .12, "leaf", "hand_r", 5)
    return merge(ps)


# --- the captain, the riders, the pikeman ------------------------------------------------------------------------------------
def gold_helm(crown=1.2, wings=False):
    """A closed helm of gold with a narrow face, on it antlers with golden leaves or wings of leaves."""
    o = HEAD + (0, .005, -.004)
    ps = [kept(K.revolve([(.001, .148), (.062, .134), (.101, .090), (.112, .025), (.106, -.040), (.082, -.100), (.050, -.135)], o, "gold", K.n(14, 10, 7), rz=1.12, w="Head"))]
    ps.append(kept(K.tube([o + (0, .148, .0), o + (0, .10, .105), o + (0, .02, .132), o + (0, -.08, .108), o + (0, -.14, .060)], [.010, .014, .013, .010, .004], "bronze", K.n(5, 4, 3), w="Head")))
    for q in (-1, 1):
        if K.lod < 2:
            ps.append(leaf(K, o + (q * .014, .006, .128), (q, .28, -.30), (q * .3, 0, 1), .078, .026, "black", "Head", two=False))
            ps.append(leaf(K, o + (q * .010, .040, .130), (q, .22, -.36), (q * .2, .2, 1), .12, .030, "bronze", "Head", two=False))
            ps.append(leaf(K, o + (q * .095, -.02, .045), (-q * .1, -1, .35), (q, 0, .5), .13, .055, "bronze", "Head", two=False))
        ps.append(kept(leaf(K, o + (q * .100, .02, -.02), (q * .55, .35, -.75), (q, 0, .2), .16, .055, "gold", "Head")))
        if wings:
            for i, (ln, up) in enumerate(((.30, 1.0), (.24, .55), (.17, .10))):
                ps.append(kept(leaf(K, o + (q * .098, .055 - .03 * i, -.01 - .01 * i), (q * .30, up, -.65), (q, -.1, .25), ln, .066, "gold" if i != 1 else "leaf_au", "Head")))
    ps.append(leaf(K, o + (0, .075, .112), (0, 1, -.35), (0, 0, 1), .13, .055, "leaf_au", "Head", two=False))
    if crown:
        at = o + (0, .095, -.01)
        ps += antlers(at, crown, "gold")
        if K.lod < 2:
            for q in (-1, 1):
                for j, c in enumerate(((.13, .08, -.02), (.25, .24, -.02), (.33, .23, .02), (.20, .30, .04))[:K.n(4, 2)]):
                    ps += tuft(K, at + V(*c) * (q, 1, 1) * crown, .012, K.n(4, 2), .075, "leaf_au", "Head", 40 + j + 7 * q)
    return ps


def ivy(y, z, wide, seed=6):
    """Leaves of ivy along the hem of a long cloak."""
    rng = np.random.default_rng(seed)
    ps = []
    for i in range(K.n(30, 10, 0)):
        x = rng.uniform(-wide, wide)
        h = y + rng.uniform(-.02, .02) + .32 * rng.uniform(0, 1) ** 2.5
        p = leaf(K, (x, h, z + .5 * wide * (x / wide) ** 2 - .02), (rng.uniform(-.5, .5), -1, -.1), (0, .1, -1), rng.uniform(.10, .15), .075, "leaf" if i % 3 else "leaf_e", "pelvis", two=False)
        ps.append(free(draped(p, .10, .98, .5), .4))
    return ps


def banner():
    """The banner of the captain on his back: the tree on blue."""
    ps = [K.tube([(0, .92, -.235), (0, 1.9, -.265), (0, 2.86, -.30)], [.018, .017, .015], "wood", K.n(6, 4, 3), w="spine_03"),
          K.tube([(-.24, 2.74, -.30), (.24, 2.74, -.30)], .012, "gold", K.n(5, 4, 3), w="spine_03")]
    o = [(-.21, .39), (.21, .39), (.21, -.39), (.11, -.33), (0, -.42), (-.11, -.33), (-.21, -.39)]
    for turn in (0, 1):  # seen from both sides
        cloth = K.plate(o, "cloth_b", .004, .0, curve=.5, emblem="tree_b", rim="gold", w="spine_03")
        ps.append(move(cloth, facing((0, 1, 0), (0, 0, -1 if turn else 1)), (0, 2.33, -.30 + (-.024 if turn else .024))))
    if K.lod < 2:
        ps.append(leaf(K, (0, 2.86, -.30), (0, 1, 0), (0, 0, 1), .20, .075, "gold", "spine_03"))
        ps += [leaf(K, (q * .235, 2.74, -.30), (q * .2, -1, 0), (0, 0, 1), .11, .045, "leaf_au", "spine_03") for q in (-1, 1)]
    ps.append(lit(K.ball((0, 2.93, -.29), .055, .072, .055, "glow", K.n(8, 6, 4), K.n(6, 4, 3), w="spine_03"), .85))  # the banner's lamp
    return [free(keep(p)) for p in ps]


def gold_suit(horse=False, shoulders=1.3):
    """The gilded harness of the captain and the knight of the unicorn."""
    ps = []
    for s, q in SIDES:
        ps += E.greave(s, "bronze", "gold", .008, rims="bronze_d") + E.dressed_arm(s, "cloth_g", "bronze", "leather", .026, .45)
        ps += E.sleeve(s, "bronze_d", .25, .41, 0, rows=[(.25, .018), (.31, .026), (.41, .018)])
        ps += E.pauldron(s, "gold", shoulders, 3, "bronze_d")
    ps += E.cuirass("bronze", .032, 1.50, True, "gold") + E.neck("leather")
    ps += E.patch("leaf_au", -.085, .085, 1.19, 1.40, .066, 1)
    if K.lod < 2:
        for s, q in SIDES:
            for at, down, out, L, W, bone in (((q * .13, 1.47, .135), (-q * .7, -.75, .25), (q * .25, .1, 1), .20, .11, "spine_03"),
                                             ((q * .115, .82, .095), (0, -1, .05), (q * .25, 0, 1), .22, .10, "thigh_" + s)):
                ps.append(kept(leaf(K, V(*at) - unit(V(*down)) * .012, down, out, L * 1.14, W * 1.28, "bronze_d", bone, two=False)))
                ps.append(kept(leaf(K, V(*at) + unit(V(*out)) * .012, down, out, L, W, "gold", bone, two=False)))
    ps += E.belt(1.01, .058, "leather", .065, "gold")
    ps += E.hang([(1.0, 1.0, .185), (.78, 1.2, .205), (.52, 1.35, .215)], -.095, .095, 1, point=.13, hem="band_knot")
    if not horse:
        ps += E.hang([(1.0, 1.0, .17), (.75, 1.2, .20), (.50, 1.3, .21)], -.12, .12, -1, "cloth_b", "band_knot", point=.10, seed=4)
    return ps + E.leaf_skirt(("bronze", "gold", "bronze_d"), 1.0, .24 if horse else .30, 12, (.190, .152), .13, .30, .55 if horse else .4)


def captain(horse=False):
    """Captain of the woods: gold from head to foot, gilded antlers, a blue cloak grown over with ivy, a curved blade and the banner."""
    ps = gold_suit(horse)
    ps += E.cloak("cloth_b", None, .62 if horse else .12, "band_leaf", top=(.23, -.20), wide=.40 if horse else .46, back=-.42 if horse else -.37, curl=.4)
    if not horse:
        ps += ivy(.14, -.375, .44)
    return ps + gold_helm(1.25) + banner() + [weapon(blade(K, 1.0, .066, .24, .22, "gold", "cross"))]


def butterfly():
    """Golden wing on the back, the mantle of the knights of the unicorn."""
    ps = []
    for q in (-1, 1):
        for o, mat, z in (([(.02, .02), (.20, .30), (.46, .40), (.50, .20), (.34, .02), (.14, -.05)], "gold", -.215),
                          ([(.02, -.02), (.16, -.06), (.36, -.14), (.34, -.34), (.20, -.38), (.08, -.22)], "leaf_au", -.205)):
            pts = [(q * x, y) for x, y in o][::q]
            wing = move(K.plate(pts, mat, .008, .012, curve=.5, rim="gold", back="gold", w="spine_03"), at=(0, 1.33, z))
            ps.append(free(keep(lit(wing, .22) if mat == "leaf_au" else wing), .5))  # the inner wings shine faintly
            if K.lod == 0:
                c = V(q * .03, 1.33, z - .02)
                ps += [free(K.tube([c, c + V(q * x * .55, y * .55, -.02), c + V(q * x * .92, y * .92, -.01)], [.007, .005, .001], "gold", 4, w="spine_03"), .5) for x, y in o[2:4]]
    return ps


def unicorn_knight():
    ps = gold_suit(True, 1.15) + E.cloak("cloth_b", None, .66, "band_leaf", top=(.21, -.17), wide=.36, back=-.40, curl=.35)
    return ps + butterfly() + gold_helm(.72) + [weapon(blade(K, .95, .052, .08, .22, "gold", "leaf"))]


def on_horse(p, bone):
    return {**p, "w": HORSE.w(bone)(p["v"])}


def lantern(at, bone):
    at = V(*at)
    ps = [K.tube([at + (0, .10, 0), at + (0, .03, 0)], .004, "black", 3, w="Head", caps=(False, False)),
          K.revolve([(.001, .045), (.038, .028), (.030, .022)], at, "gold", K.n(6, 5, 4), w="Head", caps=(True, False)),
          lit(K.ball(at, .028, .034, .028, "glow", K.n(6, 5, 4), K.n(5, 4, 3), w="Head"), .7),
          K.revolve([(.030, -.030), (.022, -.044), (.001, -.055)], at, "gold", K.n(6, 5, 4), w="Head", caps=(False, True))]
    return [kept(on_horse(p, bone)) for p in ps]


def horse_dress(lod):
    """Horn, antlers with lanterns and a garland of blossom for the white horse of the wood."""
    ps = []
    t = np.linspace(0, 1, K.n(9, 5, 2))
    base, tip = V(0, 2.03, 1.20), V(0, 2.42, 1.57)
    ps.append(kept(on_horse(K.tube([base + (tip - base) * q for q in t], (.032 * (1 - t) + .002) * (1 + .25 * (np.arange(len(t)) % 2)), "gold", K.n(7, 5, 3), w="Head"), "head")))
    if lod < 2:
        ps += [on_horse(p, "head") for p in antlers(V(0, 2.07, 1.08), .62, "wood")]
        for q in (-1, 1):
            ps += lantern((q * .16, 2.10, 1.05), "head") + lantern((q * .24, 1.45, .66), "body")
        breast = lambda a: V(np.sin(a * 1.3) * .235, 1.19 + .11 * a * a, .49 + .34 * np.cos(a * 1.25))
        if lod == 0:
            ps.append(on_horse(K.tube([breast(a) for a in np.linspace(-1.35, 1.35, 13)], .026, "leather", 5, w="Head", flat=.5), "body"))
        n = 11 if lod == 0 else 5
        for i in range(n):  # garland on the breast
            a = (i - (n - 1) / 2) / (n / 2.2)
            o = V(np.sin(a * 1.3) * .238, 1.19 + .11 * a * a, .495 + .348 * np.cos(a * 1.25))
            out = V(np.sin(a * 1.3), .1, np.cos(a * 1.25))
            ps.append(kept(on_horse(leaf(K, o, (np.cos(a), -.35, -np.sin(a)), out, .19, .11, "leaf" if i % 2 else "leaf_e", "spine_03", two=False), "body")))
            if i % 2 == 0:
                ps += [on_horse(p, "body") for p in blossom(K, o + unit(out) * .025, out, .048, "spine_03")]
    return ps


def grey_coat(p):
    """The atlas horse is a bay: this one is light grey, darker at the legs and the muzzle, its hooves like iron."""
    v, f = p["v"], p["f"]
    c = v[f].mean(1)
    hoof, leg = c[:, 1] < .11, c[:, 1] < .55
    muzzle = (c[:, 2] > 1.24) & (c[:, 1] > 1.5) & (c[:, 1] < 1.80)
    out = []
    for mask, mat in ((hoof, "iron"), ((leg & ~hoof) | muzzle, "coat_d"), (~(leg | muzzle), "coat")):
        if mask.any():
            used, back = np.unique(f[mask], return_inverse=True)
            q = K.piece(v[used], back.reshape(-1, 3), mat, w=p["w"][used], smooth=p["smooth"])
            out.append({**q, "keep": True})
    return out


def rider(man, extra=None, **tack):
    """The levels of a horse with its rider; the man is built one level coarser than on foot, the horse has to fit in too."""
    def make(lod):
        ps = maker(man)(min(lod + 1, 2))
        K.lod, K.count = lod, 0
        coat, *locks = HORSE.flesh(lod, "white", tris=(2500, 900, 210))
        blanket, *gear = HORSE.tack(lod, "cloth", "gold", **tack)
        for i, g in enumerate(gear):  # the off rein runs across into the rein hand instead of ending over the saddle
            q = g["v"]
            if q[:, 0].max() < 0 and q[:, 1].min() > 1.6 and q[:, 2].min() < .6:
                t = np.clip((.95 - q[:, 2:]) / .53, 0, 1)
                gear[i] = {**g, "v": q + t * (.20, .015, -.02)}
        out = blanket["v"] - (0, 1.28, 0)
        out[:, 2] = 0
        blanket = {**blanket, "v": blanket["v"] + unit(out) * .045}  # the coarser horse must not show through
        horse = grey_coat(coat) + [{**p, "uv": K.piece(p["v"], p["f"], "coat_d", w=p["w"])["uv"]} if p["v"][:, 1].max() > .5 else p for p in locks] + [blanket] + gear
        return horse + (extra(lod) if extra else []) + HORSE.mount(ps)
    return make


def u08():
    return rider(unicorn_knight, horse_dress, y0=.74, length=.84)


def u13r():
    return rider(lambda: captain(True), horse_dress, y0=.64, length=.90)


def u13():
    return captain()


def pike_shield():
    o = [(0, -.88), (.17, -.62), (.28, -.25), (.30, .15), (.24, .50), (.13, .73), (0, .88), (-.13, .73), (-.24, .50), (-.30, .15), (-.28, -.25), (-.17, -.62)]
    sh = K.plate(o, "wood", .03, .05, curve=.7, emblem="tree_b", rim="gold", back="leather", w="lowerarm_l")
    ps = [sh]
    if K.lod < 2:
        ps += [move(K.ball((0, 0, 0), .05, .09, .035, "gold", K.n(8, 6), 4, w="lowerarm_l"), at=(0, -.02, .065))]
        ps += [leaf(K, (q * .06, y, .045), (q * .7, up, -.1), (0, 0, 1), .20, .085, "leaf_au", "lowerarm_l", two=False) for q in (-1, 1) for y, up in ((.56, 1), (-.52, -1))]
    return merge(ps)


def shouldered():
    """The tall shield on the forearm, standing upright in front of him as the older pikemen hold it."""
    pikemen.clips(RIG)

    def stand(joint, turn=.22):
        hand, m = joint("hand_l"), np.eye(4)
        m[:3, :3] = [[np.cos(turn), 0, np.sin(turn)], [0, 1, 0], [-np.sin(turn), 0, np.cos(turn)]]
        m[:3, 3] = (max(hand[0] + .10, .33), pikemen.TALL + .02, hand[2] + .11)
        return m
    return pikemen.held(RIG, "E-U17", [pike_shield()], "lowerarm_l", "spear_idle", 0, stand)[0]


def u17():
    """Glaive Guard: no drawing, in the manner of the others. A winged helm, leaf scales over blue, the tall shield and the long pike."""
    ps = []
    for s, q in SIDES:
        ps += E.greave(s, "bronze", "gold", .002, under="cloth_b", thigh=False)
        ps += E.dressed_arm(s, "cloth_b", "bronze_d", "leather", .020, .48)
        ps += E.leaf_shoulder(s, ("gold", "leaf_e"), 1.12, 3, .006, "gold")
    ps += E.torso("cloth_b", .010) + E.cuirass("bronze_d", .024, 1.47, True, "gold") + E.neck("cloth_b")
    ps += E.scale_leaves("gold", 1.16, 1.36, .056, 6, .09) + E.patch("leaf_au", -.07, .07, 1.22, 1.38, .066, 1)
    ps += E.belt(1.02, .052, "leather", .06, "gold")
    ps += E.hang([(1.01, 1.0, .165), (.75, 1.2, .195), (.46, 1.35, .205)], -.085, .085, 1, point=.12)
    ps += E.hang([(1.01, 1.0, .155), (.75, 1.25, .19), (.40, 1.45, .215)], -.14, .14, -1, "cloth_b", "band_root", point=.08, seed=7)
    ps += E.leaf_skirt(("leaf", "leaf_e"), 1.0, .40, 12, (.170, .140), .15, .30, .45) + E.leaf_skirt(("bronze", "gold"), 1.02, .24, 11, (.185, .152), .11, .36, .6, seed=9)
    ps += gold_helm(0, True)
    pike = [free(keep(S.place(p, U.GR, "hand_r"))) for p in pikemen.pike_of_elves()]
    return ps + [free(keep(shouldered()))] + pike


# --- U12 the queen ---------------------------------------------------------------------------------------------------------
def female():
    kit = Kit(LAYOUT, SHE["v"], SHE["f"], SHE["w"])
    return kit, Elf(kit, None, [], {s: [] for s, _ in SIDES})


K2, E2 = female()


def queen_head(lod):
    """Head, hair and crown of the queen; they are the hero builder's, so a new head arrives here by itself."""
    return heroes.queen_head(lod, heroes.front_of(FIT_SHE)) + heroes.wreath(lod)


GOWN = [(1.03, .130, .114), (.94, .150, .126), (.80, .168, .140), (.62, .182, .156), (.44, .196, .175), (.26, .232, .210), (.12, .295, .262), (.02, .385, .320)]


def gown():
    k = K.n(28, 16, 8)
    prof = GOWN[::K.n(1, 1, 3)] + ([GOWN[-1]] if K.lod == 2 else [])
    rows = []
    for y, rx, rz in prof:
        f = .06 * np.clip((.95 - y) / .8, 0, 1) * (K.lod < 2)
        rows.append([(rx * np.sin(a) * (1 + f * np.cos(a * 9)), y, rz * np.cos(a) * (1 + f * np.cos(a * 9)) * (1 if np.cos(a) > 0 else 1.25) - .025) for a in np.linspace(-np.pi, np.pi, k + 1)])
    hang = lambda p: keep(draped(p, .02, 1.0, .80))
    ps = [hang(K.grid(rows, "cloth_g", closed=False, out=("axis", np.array([(0, r[0][1], -.025) for r in rows])), smooth=75))]
    if K.lod < 2:
        ps.append(hang(K.hem(np.array(rows[-1]), np.array(rows[-2]), "band_leaf", unit(np.array(rows[-1]) * (1, 0, 1)), .06, closed=False)))
    front = lambda y: float(np.interp(y, [g[0] for g in GOWN][::-1], [g[2] for g in GOWN][::-1])) - .025 + .022
    for x, w, low, mat, seed in ((0, .075, .24, "cloth_b", 1), (-.135, .040, .42, "cloth_b", 2), (.135, .040, .42, "cloth_b", 3)):
        ys = np.linspace(1.02, low, K.n(8, 5, 3))
        rows = [[(x * (1 + (1.02 - y) * .5) + a * w * (1 + (1.02 - y) * .35), y - (.09 * (1 - abs(a)) if i == len(ys) - 1 else 0), front(y) - .9 * (x * x + (a * w) ** 2)) for a in (-1, 0, 1)] for i, y in enumerate(ys)]
        ps.append(hang(K.cloth(rows, mat, out=(0, 0, 1))))
        if K.lod == 0:
            for side in (0, -1):
                edge = [V(*r[side]) + (0, 0, .006) for r in rows]
                ps.append(hang(K.tube(edge, .006, "gold", 4, w="pelvis", caps=(False, False))))
            ps.append(hang(K.tube([V(*v) + (0, 0, .006) for v in rows[-1]], .007, "gold", 4, w="pelvis", caps=(False, False))))
    return ps


def leaf_cloak():
    """The long mantle of leaves, green at the shoulders and golden at the ground, two moth's wings glowing on it."""
    def at(t, a):
        hw, z = .17 + .40 * t ** .75, -.135 - .33 * t ** .8
        y = 1.47 - 1.38 * t + .03 * (1 - a * a) * (t < .1)
        return V(a * hw, y, z + .42 * hw * a * a * (1 - .45 * t) + .022 * (.25 + t) * np.sin(a * 9 + 1.3))

    def weigh(p, lift=.4):
        w = draped(p, .09, .98, .5)["w"]
        high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
        w = w * (1 - high)
        w[:, IDX["spine_03"]] += high[:, 0]
        return free({**p, "w": w}, lift)
    ny, nx = K.n(10, 6, 4), K.n(13, 9, 5)
    ps = [weigh(K.cloth([[at(t, a) for a in np.linspace(1, -1, nx)] for t in np.linspace(0, 1, ny)], "crown_d", "cloth_g", out=(0, 0, -1)))]
    rng = np.random.default_rng(21)
    rows, per = K.n(12, 7, 4), K.n(12, 7, 4)
    for j in range(rows):
        t = (j + .3) / rows
        mat = ("leaf", "leaf_e", "leaf", "leaf_au", "autumn")[min(int(t * 5), 4)]
        for i in range(per):
            a = ((i + .5 + .5 * (j % 2)) / per * 2 - 1) * .98
            if abs(a) > 1:
                continue
            here = at(t, a)
            down = at(min(t + .12, 1.1), a) - here
            p = leaf(K, here + (0, .05, -.012), down, (a * .35, .25, -1), np.linalg.norm(down) * 1.25 * rng.uniform(.9, 1.15), (.17 + .40 * t) / per * 2.7, mat, "body", two=False)
            ps.append(weigh(p, .55))
    if K.lod < 2:  # veins of light in the shape of wings
        for q in (-1, 1):
            on = lambda t, a: at(t, q * a) + (0, 0, -.045)
            outline = ((.48, .06), (.55, .50), (.66, .88), (.80, .78), (.86, .45), (.96, .42), (.92, .14), (.70, .05), (.48, .06))
            curve = [np.add(a, np.subtract(b, a) * s) for a, b in zip(outline, outline[1:]) for s in (0, .5)] + [outline[-1]]
            for _ in range(2 if K.lod == 0 else 0):
                curve = [curve[0]] + [(np.array(a) + 2 * np.array(b) + c) / 4 for a, b, c in zip(curve, curve[1:], curve[2:])] + [curve[-1]]
            ps.append(kept(weigh(lit(K.tube([on(*p) for p in curve], .0075, "glow", 4, w="body", caps=(False, False)), .35), .6)))
            for end in outline[1:7][::K.n(1, 2)]:
                mid = (.58 + (end[0] - .58) * .45, .05 + (end[1] - .05) * .55)
                ps.append(kept(weigh(lit(K.tube([on(.52, .07), on(*mid), on(*end)], [.007, .005, .002], "glow", 3, w="body"), .25), .6)))
    return ps


def sun_blade():
    """A long blade of pale light on a hilt of golden branches."""
    n = K.n(9, 5, 3)
    rows = []
    for i in range(n):
        t = i / (n - 1)
        wd = .062 * np.interp(t, [0, .1, .6, .9, 1], [.55, .75, .85, .55, .03])
        y = .13 + t * .98
        rows.append([(.008 * (1 - .5 * t), y, 0), (0, y, wd), (-.008 * (1 - .5 * t), y, 0), (0, y, -wd)])
    ps = [lit(K.grid(rows, "glow", w="hand_r", smooth=20, caps=(True, True)), .3),
          K.tube([(0, -.13, 0), (0, 0, 0), (0, .12, 0)], [.015, .019, .016], "bronze", K.n(7, 5, 3), w="hand_r")]
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(K.tube([(0, .11, 0), (0, .12, q * .07), (0, .19, q * .12), (0, .27, q * .10)], [.016, .013, .009, .001], "gold", 5, w="hand_r"))
            ps.append(leaf(K, (0, .11, 0), (0, .5, q), (1, 0, 0), .16, .065, "gold", "hand_r"))
        ps.append(K.ball((0, .12, 0), .020, .028, .034, "gold", 7, 4, w="hand_r"))
    ps.append(K.ball((0, -.155, 0), .024, .032, .024, "gold", K.n(7, 5, 3), K.n(4, 3, 3), w="hand_r"))
    return merge(ps)


def queen_body():
    ps = gown() + leaf_cloak()
    ps += E2.torso("cloth_g", .006, .96, 1.40) + E2.cuirass("gold", .008, 1.385, False, "bronze")
    ps += E2.torso("bronze", 0, rows=[(.97, .022), (1.06, .010), (1.12, .012)])
    if K.lod < 2:
        front = lambda y: float(np.interp(y, (1.0, 1.10, 1.22, 1.30, 1.40), (.130, .120, .135, .165, .130)))
        for q in (-1, 1):
            for y, x, L, W in ((1.17, .03, .20, .085), (1.11, .08, .17, .08), (1.23, .06, .17, .075)):
                ps.append(kept(leaf(K, (q * x * .4, y - .06, front(y) + .008), (q * .55, 1, -.05), (q * .15, 0, 1), L, W, "gold", "spine_03", two=False)))
        ps.append(kept(leaf(K, (0, 1.14, .155), (0, -1, .05), (0, 0, 1), .22, .085, "gold", "pelvis", two=False)))
        ps.append(free(lit(K.ball((0, 1.075, .155), .040, .048, .024, "glow", K.n(9, 7), K.n(6, 4), w="spine_01"), .55)))
    for i, (x, L, W, mat) in enumerate(((0, .0, .0, "gold"), (.085, .30, .13, "gold"), (.155, .24, .12, "leaf_au"), (.19, .19, .11, "gold"))):
        for q in (-1, 1):
            if L:
                p = leaf(K, (q * x, 1.04, .135 - .5 * x * x * 2.2), (q * x * 1.3, -1, .16), (q * x * 3, 0, 1), L, W * K.n(1, 1.2, 1.5), mat, "pelvis", bend=.04, two=False)
                ps.append(kept(draped(p, .72, 1.04, .8)))
    ps += E2.leaf_skirt(("gold", "leaf_au"), 1.03, .22, 14, (.150, .125), .11, .42, .75, seed=12)
    ps += E2.belt(1.035, .016, "bronze", .035, None)
    for s, q in SIDES:
        ps += E2.sleeve(s, "cloth_g", .14, .70, .004) + E2.sleeve(s, "gold", .46, .685, 0, rows=[(.46, .022), (.50, .012), (.64, .009), (.685, .014)])
        ps += E2.leaf_shoulder(s, ("gold", "leaf_au"), 1.12, 3, .0, "gold")
        for i, (dx, up, back, L, W) in enumerate(((.02, 1.0, -.10, .27, .12), (.07, .72, -.20, .25, .11), (.11, .42, -.12, .22, .10))):
            ps.append(kept(leaf(K, (q * (.19 + dx * .6), 1.50 - .012 * i, -.075), (q * (1 - up * .45), up, back), (q * .2, .2, 1), L, W, "gold" if i != 1 else "leaf_au", "clavicle_" + s)))
        beam = [V(q * .16, 1.49, -.10), V(q * .25, 1.60, -.13), V(q * .33, 1.68, -.13), V(q * .34, 1.82, -.10)]
        ps.append(kept(branch(K, beam, [.022, .017, .012, .002], "wood", "clavicle_" + s)))
        for i, tip in ((1, (.22, 1.76, -.13)), (2, (.43, 1.75, -.12)), (2, (.28, 1.80, -.18)))[:K.n(3, 2, 0)]:
            tip = V(q * tip[0], *tip[1:])
            ps.append(kept(branch(K, [beam[i], (beam[i] + tip) / 2 + (q * .01, -.012, 0), tip], [.013, .009, .002], "wood", "clavicle_" + s)))
        if K.lod == 0:
            for x, a in ((.52, .9), (.58, -1.0), (.64, .2)):
                o = V(q * x, 1.455 + .040 * np.cos(a), -.070 + .040 * np.sin(a))
                ps.append(branch(K, [o, o + (q * .045, .045 * np.cos(a), .045 * np.sin(a)), o + (q * .11, .065 * np.cos(a), .065 * np.sin(a))], [.009, .007, .001], "wood", "lowerarm_" + s, 4))
        ps += E2.foot_shell(s, "leather", .006, .03)
    return ps


def from_hero_sheet(x, lod):
    """The queen's head is painted on the hero's sheet, which lies in the block "hero" of kit.png. No baked shade falls on it:
    hair and crown would leave dirty spots on the face."""
    p, t = x if isinstance(x, tuple) else (x, None)
    px = p["uv"] * 2048.0
    hero = px[..., 1].min(1) > 4096
    if hero.any():
        x0, y0 = LAYOUT.rect["hero"][:2]
        W, H = LAYOUT.size
        uv = p["uv"].copy()
        q = (px[hero] - (1024, 5120) + (x0, y0)) / (W, H)
        q[..., 1] = 1 + 2 * q[..., 1]
        uv[hero] = q
        p = {**p, "uv": uv}
    if lod == 0:
        p = {**p, "free": True, "lift": .75}
    return p if t is None else (p, t)


def queen(lod):
    K.lod, K2.lod, K.count, K2.count = lod, lod, 0, 0
    ps = queen_body()
    if lod == 2:
        ps = [p for p in ps if np.ptp(p["v"], axis=0).max() > (.16 if "keep" in p else .26)]
    if lod:
        ps = [p if "free" in p else {k: v for k, v in p.items() if k != "keep"} for p in ps]
    neck = S.rigid(S.lathe([(.165, 1.440), (.125, 1.478), (.074, 1.502), (.050, 1.530), (.044, 1.56)], (16, 10, 6)[lod], "flesh", rz=.60, center=(0, 0, -.026), smooth=80), "spine_03")
    return ps + [from_hero_sheet(x, lod) for x in [neck] + queen_head(lod)] + bare_hands(lod, True) + [free(keep(S.place(sun_blade(), U.GR, "hand_r")))]


def u12():
    return queen


# --- U09, U10: casters ------------------------------------------------------------------------------------------------------
def as_mat(p, mat, k=None):
    """A piece of the base body painted with a cell of the elves' sheet."""
    return (k or K).piece(p["v"], p["f"], mat, w=p["w"], smooth=p.get("smooth", 60))


def robe(prof, mat, hem=None, folds=.05, k=None, arc=np.pi, z=-.025):
    """A long skirt of rings (y, rx, rz) that the legs carry along."""
    k = k or K
    n = k.n(24, 14, 8)
    prof = prof if k.lod < 2 else [prof[0], prof[len(prof) // 2], prof[-1]]
    rows = []
    for y, rx, rz in prof:
        f = folds * np.clip((.95 - y) / .8, 0, 1) * (k.lod < 2)
        rows.append([(rx * np.sin(a) * (1 + f * np.cos(a * 8)), y, rz * np.cos(a) * (1 + f * np.cos(a * 8)) * (1 if np.cos(a) > 0 else 1.2) + z) for a in np.linspace(-arc, arc, n + 1)])
    hang = lambda p: keep(draped(p, .02, 1.0, .80))
    ps = [hang(k.grid(rows, mat, closed=False, out=("axis", np.array([(0, r[0][1], z) for r in rows])), smooth=75))]
    if hem and k.lod < 2:
        ps.append(hang(k.hem(np.array(rows[-1]), np.array(rows[-2]), hem, unit(np.array(rows[-1]) * (1, 0, 1)), .06, closed=False)))
    return ps


def face_line(front, path, r, mat):
    """A line that lies on a face: bark, a brow, a moustache. path: (x, y, height above the skin)."""
    pts = []
    for x, y, lift in path:
        z = front(x, y)
        pts.append((x, y, (.055 if z is None else z) + lift))
    return kept(K.tube(pts, r, mat, 4 if K.lod == 0 else 3, w="Head", caps=(False, False)))


def bare_head(lod, she=False, helmet=False, **kw):
    """The head without the pack's own eyeballs and brows: kit/eyes lays one pair, and one only."""
    ps = head(lod, she, helmet, **kw)
    return ps if lod >= 2 else ps[:3] + ps[3 + len(FEM if she else U.face):]


def old_face():
    """An old man with skin of bark: the elf's own face, heavy brows over deep amber eyes, a moustache, grey hair, antlers."""
    ps = []
    for x in head(K.lod, False, True)[:3]:
        p, t = x if isinstance(x, tuple) else (x, None)
        ps.append(as_mat(p, "wood") if t is None else (as_mat(p, "wood"), t))
    look = eyes(K, HE["v"], HE["f"], iris="glow", brow="hair", white="hair")
    ps += [lit(p, .2) if K.lod == 0 and i % 5 == 1 else p for i, p in enumerate(look)]
    front = surface(HE["v"], HE["f"])
    for q in (-1, 1):
        if K.lod < 2:  # brow ridge, cheekbone, the folds of the bark
            ps.append(face_line(front, [(q * .006, 1.714, .002), (q * .034, 1.724, .008), (q * .066, 1.712, .002)], [.005, .009, .003], "wood"))
            ps.append(face_line(front, [(q * .064, 1.690, .000), (q * .048, 1.676, .004), (q * .024, 1.670, .000)], [.003, .006, .002], "wood"))
            ps.append(face_line(front, [(q * .006, 1.668, .008), (q * .030, 1.652, .012), (q * .052, 1.625, .010), (q * .062, 1.585, .012)], [.008, .011, .007, .001], "hair"))
        if K.lod == 0:
            for path in ([(q * .012, 1.735, .001), (q * .020, 1.752, .001), (q * .016, 1.768, .001)], [(q * .040, 1.734, .001), (q * .052, 1.750, .001)], [(q * .056, 1.680, .001), (q * .062, 1.662, .001), (q * .056, 1.645, .001)]):
                ps.append(face_line(front, path, .0014, "leather"))
        for k, (x, y, z, L, mat) in enumerate(((.060, 1.655, .045, .24, "hair"), (.045, 1.630, .070, .30, "moss"))):  # the beard grows along the jaw
            ps.append(free(K.tube([(q * x, y, z), (q * x * 1.15, y - L * .4, z + .08), (q * x, y - L, .165)], [.009, .020, .002], mat, K.n(6, 4, 3), w="Head", flat=.55), .3))
        ps.append(free(K.tube([(q * .060, 1.752, -.030), (q * .086, 1.67, -.050), (q * .100, 1.56, -.030), (q * .125, 1.47, .040)], [.014, .022, .018, .002], "hair", K.n(6, 4, 3), w="spine_03", flat=.5), .3))
    ps.append(K.ball((0, 1.722, -.040), .088, .085, .080, "hair", K.n(10, 8, 6), K.n(7, 5, 3), w="Head"))
    ps += antlers(HEAD + (0, .095, .02), .46, "wood")
    for i, a in enumerate(np.linspace(.9, 2 * np.pi - .9, K.n(13, 8, 5))):  # leaves in his hair
        d = V(np.sin(a), 0, np.cos(a))
        ps.append(leaf(K, HEAD + (0, .085, -.02) + d * .095, d * .5 + (0, -1, 0), d, .17, K.n(.075, .10, .14), ("autumn", "leaf_au", "moss")[i % 3], "Head", two=False))
    return ps


def ember_staff():
    """A gnarled staff of roots wound round each other, an ember caged at its head."""
    ps = []
    for k, ph in enumerate((0, np.pi)):
        ys = np.linspace(-1.08, .56, K.n(15, 9, 4))
        a = ys * 9 + ph
        ps.append(K.tube(np.stack([np.sin(a) * .013, ys, np.cos(a) * .013], 1), .014 + .006 * np.clip(ys, 0, 1) + .002 * np.sin(ys * 17 + k), "wood", K.n(6, 4, 3), w="hand_r"))
    for k, ph in enumerate((0, 2.1, 4.2)):
        t = np.linspace(0, 1, K.n(10, 6, 4))
        a = t * 3.6 + ph
        r = .012 + .090 * np.sin(t * np.pi * .9)
        ps.append(K.tube(np.stack([np.sin(a) * r, .54 + .40 * t, np.cos(a) * r], 1), .014 * (1 - .65 * t), "trunk", K.n(5, 4, 3), w="hand_r"))
    ps.append(lit(K.ball((0, .735, 0), .052, .085, .052, "leaf_red", K.n(12, 8, 6), K.n(9, 6, 4), w="hand_r"), 1.0))
    ps.append(lit(K.ball((0, .725, 0), .026, .040, .062, "glow", K.n(8, 6, 4), K.n(6, 4, 3), w="hand_r"), .6))
    return merge(ps)


def leaf_sleeves(mats, seed=3):
    """Leaves in layers down the outside of both arms."""
    if K.lod == 2:
        return []
    ps = []
    rng = np.random.default_rng(seed)
    for s_, q in SIDES:
        for i, x in enumerate(np.linspace(.20, .60, K.n(3, 3, 2))):
            bone = "upperarm_" + s_ if x < .43 else "lowerarm_" + s_
            for j, (dy, dz) in enumerate(((.075, .01), (.045, -.055), (.045, .065))[:K.n(2, 2, 1)]):
                o = V(q * x, 1.452 + dy, -.066 + dz)
                p = leaf(K, o, (q * .75, -.25 - .3 * j, dz * 3), (0, 1, dz * 8), rng.uniform(.22, .26), K.n(.14, .15, .17), mats[(i + j) % len(mats)], bone, two=False)
                ps.append(kept(p) if j == 0 else p)
    return ps


def leaf_train(mats, seed=6):
    """A hem of leaves that trails on the ground behind and round the feet."""
    if K.lod == 2:
        return []
    ps = []
    rng = np.random.default_rng(seed)
    n = K.n(14, 11, 8)
    for row, (y, rx, rz, L) in enumerate(((.20, .30, .28, .26), (.11, .34, .32, .24))):
        for i in range(n):
            a = -np.pi + 2 * np.pi * (i + .5 * row) / n
            back = max(0.0, -np.cos(a))
            if abs(a) < .35:
                continue
            o = V(np.sin(a) * rx, y, np.cos(a) * rz * (1 + .25 * back) - .03)
            d = V(np.sin(a) * (.5 + .5 * back), -1 + .45 * back, np.cos(a) * (.5 + 1.1 * back))
            p = leaf(K, o, d, (np.sin(a), .35, np.cos(a)), L * (1 + .5 * back) * rng.uniform(.85, 1.1), K.n(.17, .18, .2), mats[(i + row) % len(mats)], "pelvis", two=False)
            ps.append(keep(draped(p, .02, 1.0, .85)))
    return ps


def full_beard():
    """One faceted volume of grey-green beard from cheeks to belt, with four big locks."""
    path = [(1.650, .100, .055, .026), (1.610, .125, .085, .046), (1.530, .160, .105, .055), (1.400, .188, .092, .048), (1.280, .190, .060, .032), (1.180, .186, .006, .006)]
    n = K.n(8, 8, 6)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rows = [np.stack([rx * np.sin(a), y + 0 * a, z + rz * np.cos(a)], 1) for y, z, rx, rz in path]
    ps = [free(kept(K.grid(rows, "greygreen", w="spine_03", out=("axis", np.array([r.mean(0) for r in rows])), smooth=0)), .25)]
    if K.lod < 2:
        for x, L in ((-.070, .34), (-.026, .52), (.028, .47), (.072, .31)):
            ps.append(free(K.tube([(x * .7, 1.625, .155), (x, 1.50, .225), (x * 1.3, 1.62 - L, .220)], [.014, .034, .002], "greygreen", 4, w="spine_03", flat=.7, smooth=0), .3))
    return ps


def leaf_mask():
    """Gold leaves round the eyes, two of them sweeping up into horns."""
    if K.lod == 2:
        return []
    ps = []
    for q in (-1, 1):
        for o, d, L, W, mat in (((.012, 1.722, .100), (q, .55, -.2), .12, .050, "gold"), ((.040, 1.730, .092), (q * .55, 1, -.3), .15, .046, "leaf_au"),
                                ((.050, 1.676, .092), (q, -.15, -.45), .09, .038, "gold"), ((.006, 1.722, .104), (q * .2, 1, -.15), .10, .040, "leaf_au")):
            ps.append(kept(leaf(K, (q * o[0], o[1], o[2]), d, (q * .3, 0, 1), L, W, mat, "Head", two=False)))
        ps.append(kept(K.tube([(q * .060, 1.745, .060), (q * .140, 1.800, .020), (q * .175, 1.885, -.020), (q * .150, 1.960, -.030)], [.026, .020, .012, .001], "gold", K.n(7, 5, 3), w="Head")))
    ps.append(kept(K.tube([(0, 1.745, .094), (0, 1.700, .112), (0, 1.672, .122)], [.014, .011, .003], "gold", K.n(5, 4, 3), w="Head")))
    return ps


def u09():
    """Sun Druid: blue robe under a dark red panel, thick autumn leaves on shoulders, sleeves and hem, a gold leaf mask, one great beard."""
    fire = ("leaf_red", "robe_red", "leaf_red", "bronze", "leaf_red")
    ps = robe([(1.04, .165, .140), (.80, .200, .175), (.50, .230, .210), (.22, .265, .245), (.035, .330, .300)], "cloth_b", "band_root")
    ps += E.torso("cloth_b", .030)
    for s, q in SIDES:
        ps += E.legging(s, "wood", .08, .60, .010) + E.foot_shell(s, "leather", .014, .06)
        ps += E.sleeve(s, "cloth_b", .14, .70, .016) + E.hands(s, "skin") + E.cuff(s, "leather", .030, .62)
        x = lambda t, q=q: (q * t, 1.445, -.066)
        ps.append(kept(K.tube([x(.44), x(.55), x(.655)], [.070, .090, .122], "cloth_b", K.n(12, 8, 5), w="lowerarm_" + s, caps=(False, False), up=(0, 1, 0))))
    ps += leaf_sleeves(fire)
    ps += E.leaf_skirt(fire, 1.03, .44, 8, (.195, .168), .27, .34, 1.0, seed=5) + E.leaf_skirt(fire, .72, .44, 9, (.232, .208), .29, .30, .95, seed=8)
    ps += leaf_train(fire)
    ps += E.hang([(1.03, 1.0, .200), (.66, 1.15, .248), (.24, 1.25, .295)], -.100, .100, 1, "robe_red", "band_leaf", point=.11)
    for y, z, r in ((.78, .232, .060), (.48, .266, .042)):  # the ornament of the panel
        d = K.plate([(0, r * 1.4), (r * .7, 0), (0, -r * 1.4), (-r * .7, 0)], "gold", .008, .006, w="pelvis")
        ps.append(keep(draped(move(d, at=(0, y, z), bone="pelvis"), .24, 1.03, .8)))
    ps += E.belt(1.03, .045, "leather", .06, "bronze")
    ps += mantle(((1.56, .20, .145, .23, fire), (1.49, .28, .19, .26, fire), (1.40, .28, .195, .27, fire)), 4, .50, count=9, wide=.17)
    return ps + old_face() + leaf_mask() + full_beard() + E.neck("leather") + [weapon(ember_staff())]


def skull_staff():
    """A pale staff with the skull of a deer and hanging charms."""
    ys = np.linspace(-1.08, .62, K.n(9, 6, 3))
    ps = [K.tube([(.016 * np.sin(i * 1.9) * (abs(y) > .2), y, .016 * np.cos(i * 2.3) * (abs(y) > .2)) for i, y in enumerate(ys)], np.linspace(.015, .022, len(ys)), "wood", K.n(7, 5, 3), w="hand_r")]
    ps.append(kept(heads.piece(K, "deerskull", "deerskull")))
    for q in (-1, 1):  # charms under the antlers
        if K.lod < 2:
            ps.append(K.tube([(q * .07, .80, -.01), (q * .075, .68, 0)], .003, "leather", 3, w="hand_r", caps=(False, False)))
            ps.append(K.ball((q * .075, .66, 0), .012, .022, .012, "glow" if q > 0 else "gold", 6, 4, w="hand_r"))
    return merge(ps)


def root_foot(s):
    """Bare feet of wood: toes that are roots."""
    q = dict(SIDES)[s]
    at = U.rig.bind["foot_" + s][:3, 3]
    ps = []
    for dx in (-.040, -.012, .016, .042)[:K.n(4, 3, 0)]:
        ps.append(K.tube([(at[0] + q * dx * .4, .085, at[2] + .03), (at[0] + q * dx, .040, at[2] + .12), (at[0] + q * dx * 1.5, .006, at[2] + .20 - abs(dx))], [.022, .016, .003], "wood", K.n(5, 4, 3), w="ball_" + s))
    for a in (-1.9, 2.3)[:K.n(2, 2, 0)]:
        ps.append(K.tube([(at[0], .16, at[2]), (at[0] + q * np.sin(a) * .05, .06, at[2] + np.cos(a) * .05), (at[0] + q * np.sin(a) * .11, .006, at[2] + np.cos(a) * .10)], [.020, .013, .002], "wood", 4, w="foot_" + s))
    return ps


def u10():
    """Dryad: a body of birch wood, a bodice and a skirt of layered leaves, hair of twigs and blossom."""
    K2.lod = K.lod
    ps = E2.torso("birch", .001, .86, 1.52)
    for q in (-1, 1):
        ps.append(K2.ball((q * .058, 1.335, .092), .058, .052, .050, "moss", K.n(10, 7, 5), K.n(6, 4, 3), w="spine_03"))
    ps += E2.torso("moss", .012, 1.02, 1.30)
    for s, q in SIDES:
        ps += E2.legging(s, "birch", .06, .99, .002) + E2.foot_shell(s, "birch", -.004, .0) + root_foot(s) + E2.sleeve(s, "birch", .12, .72, .001)
        ps += E2.leaf_shoulder(s, ("crown", "leather"), .78, 2, .0, "wood")
        if K.lod == 0:  # dark streaks of the birch
            for x0, x1 in ((.30, .34), (.52, .555), (.64, .665)):
                ps += E2.sleeve(s, "wood", x0, x1, .006)
            for y0 in (.22, .38, .66):
                ps += E2.legging(s, "wood", y0, y0 + .03, .007)
    for p, t in bare_hands(K.lod, True):
        ps.append((as_mat(p, "birch"), t))
    for x in head(K.lod, True, tris=(620, 200, 44))[:3]:  # her face and ears; leaves and twigs are her hair
        p, t = x if isinstance(x, tuple) else (x, None)
        ps.append(as_mat(p, "birch") if t is None else (as_mat(p, "birch"), t))
    for j, (y, L, mats) in enumerate(((1.375, .15, ("crown_g", "crown")), (1.29, .17, ("leather", "crown")), (1.19, .15, ("crown", "crown_d")))):
        for i in range(K.n(12, 8, 5)):
            a = 2 * np.pi * (i + .5 * j) / K.n(12, 8, 5)
            d = V(np.sin(a), 0, np.cos(a))
            ps.append(leaf(K, V(0, y, -.02) + d * (.145 if j < 2 else .125, 0, .128), (d[0] * .1, -1, d[2] * .1), d, L, K.n(.09, .12, .16), mats[i % 2], "spine_03" if j < 2 else "spine_01", two=False))
    ps += E2.leaf_skirt(("crown", "leather", "crown_d", "crown_g"), 1.07, .42, 16, (.150, .125), .13, .30, 0, seed=3)
    ps += E2.leaf_skirt(("crown_d", "crown", "leather"), .72, .50, 13, (.185, .165), .14, .34, 1.3, seed=9)
    ps += E2.cloak("crown_d", "crown", .10, "band_root", top=(.15, -.15), wide=.30, back=-.34, tear=.10, seed=9)
    look = eyes(K, SHE["v"], SHE["f"], at=FEMALE, iris="leaf_au", brow="moss", white="glow")
    ps += [lit(p, .12) if look and i % (len(look) // 2) == 0 else p for i, p in enumerate(look)]
    front = surface(SHE["v"], SHE["f"])
    if K.lod == 0:  # fine lines of the birch
        for q in (-1, 1):
            for path in ([(q * .052, 1.652, .001), (q * .056, 1.628, .001), (q * .044, 1.604, .001)], [(q * .046, 1.640, .001), (q * .036, 1.620, .001)],
                         ):
                ps.append(face_line(front, path, .0009, "wood"))
    for at, r, w in (((0, 1.385, .150), .030, "spine_03"), ((-.078, 1.765, .045), .024, "Head"), ((.070, 1.785, .030), .020, "Head"), ((.090, 1.715, -.020), .018, "Head")):
        ps.append(free(kept(lit(K.ball(at, r, r, r * .8, "glow", 5, 3, w=w), .8))))  # lights of the wood on her breast and in her hair
    ps.append(kept(K.ball((0, 1.748, .004), .080, .052, .084, "moss", K.n(12, 9, 6), K.n(8, 6, 4), w="Head")))
    for i, a in enumerate(np.linspace(-2.0, 2.0, K.n(17, 11, 5))):  # moss, leaves and blossom lie over the hairline
        at = V(np.sin(a) * .072, 1.658 + .072 * np.cos(a), .012 + .050 * np.cos(a))
        out = V(np.sin(a), .35, .9)
        ps.append(leaf(K, at + (0, .012, .004), (np.sin(a) * .8, -.45 if abs(a) > .5 else .35, -.25), out, .075 + .02 * (i % 3), K.n(.038, .048, .08), ("crown", "leather", "crown_g")[i % 3], "Head", two=False))
        if K.lod == 0 and i % 4 == 1:
            ps += blossom(K, at + unit(out) * .016 + (0, .008, 0), out, .016, "Head")
    rng = np.random.default_rng(12)
    top = HEAD + (0, .07, -.015)
    ps.append(kept(K.ball(top + (0, -.005, -.012), .094, .082, .096, "moss", K.n(12, 9, 6), K.n(8, 6, 4), w="Head")))
    for i in range(K.n(16, 10, 6)):  # hair of leaves down the back
        a = .95 + (2 * np.pi - 1.9) * i / (K.n(16, 10, 6) - 1)
        d = V(np.sin(a), 0, np.cos(a))
        ps.append(kept(leaf(K, top + d * .08, d * .35 + (0, -1, -.15), d, .28 + .10 * (i % 3), K.n(.07, .09, .14), ("crown", "leather", "crown_g")[i % 3], "Head", two=False)))
    for i in range(K.n(7, 6, 4)):
        a = -2.4 + 4.8 * i / (K.n(7, 6, 4) - 1)
        base = top + V(np.sin(a) * .07, .045, np.cos(a) * .05 - .02)
        tip = base + V(np.sin(a) * .15, .15 + .07 * rng.random(), np.cos(a) * .02 - .04)
        ps.append(kept(branch(K, [base, (base + tip) / 2 + (0, .02, 0), tip], [.016, .010, .002], "wood", "Head", 4)))
        if K.lod < 2:
            ps += blossom(K, tip + (0, -.012, .012), V(np.sin(a) * .3, .5, 1), .030, "Head")
            ps += blossom(K, (base + tip) / 2 + (0, .012, .02), V(np.sin(a) * .3, .2, 1), .022, "Head")
            ps.append(leaf(K, (base + tip) / 2, (np.sin(a), .4, 0), (0, 0, 1), .07, .034, "leaf_e", "Head", two=False))
    return ps + [weapon(skull_staff())]


# --- U14 the eagle rider ----------------------------------------------------------------------------------------------------
def eagle_coat(p):
    """The great eagle on the elves' sheet: brown, blue on the head, gold bill, mask and feet."""
    v, f = p["v"], p["f"]
    c = v[f].mean(1)
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    eye = np.linalg.norm((np.c_[x, y, z] - (.110, 2.088, 1.270)) * (.6, 1, 1), axis=1) < .030
    bill = (z > 1.305) & (y > 1.86) & (y < 2.09)
    claws, feet = (y < .20), (y < .66) & (z > -.45) & (z < .5)
    head_ = (z > .86) & (y > 1.80)
    plume = head_ & (y > 2.075)
    mask = head_ & ~plume & (z > 1.17) & (y > 2.02)
    taken = np.zeros(len(f), bool)
    out = []
    for m, mat in ((eye, "black"), (bill, "gold"), (claws, "iron"), (feet, "gold"), (plume, "cloth_b"), (mask, "gold"), (head_, "leather"), ((y < 1.25) & (z < .3), "wood"), (np.ones(len(f), bool), "leather")):
        m = m & ~taken
        taken |= m
        if m.any():
            used, back = np.unique(f[m], return_inverse=True)
            q = K.piece(v[used], back.reshape(-1, 3), mat, w=p["w"][used], smooth=p.get("smooth", 70))
            out.append({**q, "keep": True} if mat in ("black", "iron") else q)
    return out


def eagle_wings(lod):
    """The wings and tail of wings.py, their pictures taken from the elves' sheet."""
    x0, y0, size = atlas.RECT["own4"]
    out = []
    for p in EAGLE.wing.make(EAGLE, lod) + EAGLE.tail_feathers(lod):
        strip_ = int(np.clip((p["uv"][..., 0].mean() * np.atleast_1d(atlas.SIZE)[0] - x0) / size * 8, 0, 7))
        mat = ("wood", "leather", "wood", "cloth_b", "cloth_b", "cloth_b", "leather", "wood")[strip_]
        q = K.piece(p["v"], p["f"], mat, w=p["w"], smooth=p.get("smooth", 70))
        out.append({**q, "keep": True} if p.get("keep") else q)
    return out


def sky_rider():
    """Elf in scales of gilt leaves, the skull of a bird for a helm, a crest of feathers, a long spear with ribbons."""
    ps = []
    for s, q in SIDES:
        ps += E.legging(s, "cloth_g", .30, .99, .012) + E.leather_boot(s, .50, "leather", .016, "gold")
        ps += E.dressed_arm(s, "cloth_g", "bronze", "leather", .016, .48)
        ps += E.leaf_shoulder(s, ("gold", "leaf_au"), 1.3, 3, .0, "gold")
    ps += E.torso("bronze", .026) + E.neck("leather") + E.belt(1.02, .048, "leather", .06, "gold")
    if K.lod < 2:
        for k, (y0, y1, th) in enumerate(((1.34, 1.44, .050), (1.25, 1.36, .056), (1.16, 1.27, .060), (1.07, 1.18, .062))):
            ps += E.scale_leaves(("leaf_au", "gold")[k % 2], y0, y1, th, 6, .125)
    ps += E.leaf_skirt(("leaf_au", "gold"), 1.02, .24, 13, (.180, .148), .11, .42, .3) + E.leaf_skirt(("gold", "leaf_au"), .93, .25, 14, (.200, .166), .11, .40, .6, seed=9)
    ps += E.cloak("cloth_b", None, .40, "band_leaf", top=(.22, -.18), wide=.46, back=-.62, tear=.12, curl=.3)
    o = HEAD + (0, .085, .030)
    ps.append(kept(K.ball(o, .118, .082, .128, "hair", K.n(12, 9, 6), K.n(8, 6, 4), w="Head")))
    ps.append(kept(K.tube([o + (0, .016, .100), o + (0, .000, .190), o + (0, -.040, .235), o + (0, -.085, .232)], [.052, .032, .018, .002], "hair", K.n(8, 6, 4), w="Head", flat=.8, up=(0, 1, 0))))
    for q in (-1, 1):
        ps.append(kept(K.ball(o + (q * .082, .008, .086), .030, .028, .022, "black", 7, 5, w="Head")))
    for i in range(K.n(9, 7, 4)):  # crest
        a = -1.25 + 2.5 * i / (K.n(9, 7, 4) - 1)
        base = o + (np.sin(a) * .075, .035 * np.cos(a), -.045)
        ps.append(kept(leaf(K, base, (np.sin(a) * .7, .75 * np.cos(a), -.8), (0, .5, 1), .36, K.n(.052, .065, .11), ("hair", "muzzle", "leather")[i % 3], "Head", two=K.lod < 2)))
    for q in (-1, 1):  # pale locks
        ps.append(free(K.tube([HEAD + (q * .085, .04, -.02), (q * .12, 1.60, .02), (q * .12, 1.45, .10), (q * .13, 1.34, .12)], [.028, .030, .020, .002], "hair", K.n(6, 4, 3), w="spine_03", flat=.5), .3))
    lance = spear(K, 3.1, .34)
    lance = list(lance) if isinstance(lance, list) else [lance]
    if K.lod < 2:  # a pennant under the point
        lance.append(K.cloth([[(0, 1.64 - .025 * i, -.095 * i), (0, 1.44 + .02 * i, -.095 * i)] for i in range(K.n(5, 3, 2))], "cloth_b", out=(1, 0, 0), w="hand_r"))
    return ps + [weapon(merge(lance))]


def u14(lod):
    man = maker(sky_rider)(min(lod + 1, 2))
    K.lod, K.count = lod, 0
    K.lod = min(lod + 1, 2)
    face = eyes(K, HE["v"], HE["f"], iris="moss", brow="hair", white="white")
    K.lod = lod
    b = EAGLE
    body = b.w("body")
    old = b.form.levels()[lod]  # of it only the legs and feet stay; head and body are those of kit/heads
    ps = eagle_coat({**old, "f": old["f"][old["v"][old["f"]][..., 1].mean(1) < .92]}) + eagle_wings(lod)
    new = [heads.piece(K, "eaglehead", "eaglehead", w=heads.eagle_weights(b)), heads.piece(K, "eaglebody", "eaglebody", w=heads.weights_from(old))]
    ps += [kept(p) for p in new] if lod == 0 else new
    ps += b.mount(head(min(lod + 1, 2), tris=(520, 300, 90))[:3] + hands(lod) + man + face)
    on = lambda p, w=body: {**p, "w": w(p["v"]), "keep": True}
    if lod < 2:
        m = K.n(14, 9, 6)
        ring = lambda z, w, h, y, r: on(K.tube([(w * np.sin(a), y + h * np.cos(a), z) for a in np.arange(m + 1) * 2 * np.pi / m], r, "leather", K.n(5, 4, 3), w="spine_03", flat=.45))
        ps += [ring(.42, .405, .455, 1.485, .030), ring(.10, .425, .470, 1.460, .026)]
        ps.append(on(K.tube([(0, 2.00, .06), (0, 1.955, .20), (0, 1.94, .40), (0, 1.99, .58)], [.12, .19, .185, .07], "cloth_b", K.n(10, 7), w="spine_03", flat=.36)))
        for s, q in SIDES:
            for y in (.56, .66):
                p = K.tube([(q * .25 + .065 * np.sin(a), y, -.13 + (y - .60) * .9 + .065 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, K.n(10, 7))], .018, "gold", 4, w="spine_03", caps=(False, False))
                ps.append(on(p, b.w("leg_" + s)))
    for q in (-1, 1):  # two lanterns on the girth
        ps.append(on(lit(K.ball((q * .45, 1.26, .26), .050, .068, .050, "glow", K.n(8, 6, 4), K.n(6, 4, 3), w="spine_03"), .85)))
        ps.append(on(K.tube([(q * .43, 1.40, .26), (q * .45, 1.32, .26)], .008, "leather", 3, w="spine_03")))
    return ps


# --- U15, U16 the people of the wood -----------------------------------------------------------------------------------------
def u15():
    """Elf of the woods, a bee keeper: straw hat with a net veil, ragged yellow scarf, torn blue tunic, pots and herbs, hives and a rake on his back."""
    ps = []
    for s, q in SIDES:
        ps += E.legging(s, "wood", .30, .99, .022) + E.leather_boot(s, .46, "leather", .018, "bronze_d")
        ps += E.sleeve(s, "coat", .14, .70, .012) + E.cuff(s, "leather", .022, .60)
    ps += E.neck("skin") + E.torso("cloth_b", .026) + E.belt(1.02, .046, "leather", .07, "bronze")
    ps += E.hang([(1.02, 1.0, .150), (.84, 1.2, .185), (.66, 1.35, .200)], -.13, .13, 1, "cloth_b", "", point=.02, tear=.11)
    ps += E.hang([(1.02, 1.0, .145), (.84, 1.25, .180), (.64, 1.45, .205)], -.14, .14, -1, "cloth_b", "", point=.02, seed=8, tear=.11)
    ps += E.leaf_skirt(("cloth_b",), 1.0, .24, 9, (.180, .148), .13, .30, .7) + E.strap(1, .040) + E.strap(-1, .044)
    # the scarf: one ragged yellow cloth over the shoulders
    n = K.n(24, 14, 8)
    a = np.linspace(-np.pi, np.pi, n + 1)
    jag = np.where(np.arange(n + 1) % 2, .075, 0)
    rows = [np.stack([np.sin(a) * .085, 1.565 + 0 * a, np.cos(a) * .080 - .02], 1), np.stack([np.sin(a) * .185, 1.500 + 0 * a, np.cos(a) * .150 - .025], 1),
            np.stack([np.sin(a) * .235, 1.445 - jag - .09 * np.clip(np.cos(a), 0, 1), np.cos(a) * .190 - .025], 1)]
    ps.append(free(K.cloth(rows, "crown_g", out="axis" if False else (0, 1, 0), w="body"), .3))
    for x, z, mat, r in ((-.19, .10, "bronze", .066), (.17, .13, "coat", .062), (.23, .01, "leaf_au", .056), (-.09, .18, "wood", .046)):
        ps.append(kept(K.revolve([(.001, -r), (r * .85, -r * .8), (r, 0), (r * .55, r * .8), (r * .42, r), (r * .62, r * 1.25)], (x, .91, z), mat, K.n(10, 7, 5), w="pelvis", caps=(True, False), smooth=50)))
        ps.append(K.tube([(x, .91 + r, z), (x, 1.01, z * .9)], .008, "leather", 4, w="pelvis"))
    if K.lod < 2:  # herbs at both hips
        ps += tuft(K, (-.21, .86, -.02), .08, K.n(5, 4), .17, "leaf", "pelvis", 3) + tuft(K, (.12, .85, .17), .06, K.n(4, 3), .15, "crown", "pelvis", 5)
    # the hives, stacked high enough to be seen over the shoulder
    for y in (1.10, 1.34, 1.58, 1.82)[:K.n(4, 4, 3)]:
        d = K.plate([(-.135, -.095), (.135, -.095), (.135, .095), (-.135, .095)], "wood", .15, 0, w="spine_02", rim="wood")
        ps.append(kept(move(d, at=(.13, y, -.235), bone="spine_02")))
        for z in (-.232, -.388):
            comb = K.plate([(-.105, -.068), (.105, -.068), (.105, .068), (-.105, .068)], "leaf_au", .006, .004, w="spine_02")
            ps.append(kept(move(comb, at=(.13, y, z + (.008 if z > -.3 else -.004)), bone="spine_02")))
    for x in (-.015, .275):
        ps.append(kept(K.tube([(x, .98, -.31), (x, 1.94, -.31)], .018, "wood", K.n(6, 4, 3), w="spine_02")))
    # the rake, slung across his back
    foot, head_ = V(.14, .72, -.24), V(-.34, 1.93, -.24)
    ps.append(kept(K.tube([foot, head_], .018, "wood", K.n(6, 4, 3), w="spine_02")))
    across = unit(V(1.21, .48, 0))
    ps.append(kept(K.tube([head_ - across * .17, head_ + across * .17], .022, "wood", K.n(6, 4, 3), w="spine_02")))
    for t in np.linspace(-.16, .16, K.n(7, 5, 3)):
        o = head_ + across * t
        ps.append(kept(K.tube([o, o + (0, .02, .045), o + (0, -.055, .085)], [.012, .009, .002], "iron", 4, w="spine_02")))
    ps += bare_head(K.lod, False, True) + hands(K.lod) + eyes(K, HE["v"], HE["f"], iris="leather", brow="wood", white="white")
    o = HEAD + (0, .085, -.012)
    ps.append(kept(K.revolve([(.295, -.012), (.190, .022), (.108, .040), (.092, .095), (.050, .125), (.001, .132)], o, "leaf_au", K.n(18, 12, 8), w="Head", caps=(False, False))))
    ps.append(K.revolve([(.001, .030), (.110, .026), (.290, -.020)], o, "leather", K.n(18, 12, 8), w="Head", caps=(False, False)))
    ps.append(kept(K.revolve([(.110, .044), (.104, .068)], o, "leather", K.n(14, 10, 7), w="Head", caps=(False, False))))
    if K.lod == 0:  # the net: threads from the brim to the scarf, the face behind them
        net = lambda a, t: o + (np.sin(a) * (.270 - .085 * t), -.015 - .235 * t, np.cos(a) * (.265 - .105 * t) + .004)
        for a in np.linspace(-np.pi, np.pi, 13)[:-1]:
            ps.append(kept(K.tube([net(a, 0), net(a, .5), net(a, 1)], .003, "black", 3, w="Head", caps=(False, False))))
        for t in (.55, 1.0):
            ps.append(kept(K.tube([net(a, t) for a in np.linspace(-np.pi, np.pi, 25)], .004, "black", 3, w="Head", caps=(False, False))))
    return ps


def mushroom_basket():
    """A great basket of glowing mushrooms, hung by its handle from her hand."""
    b = V(0, -.27, 0)
    ps = [K.revolve([(.001, -.10), (.100, -.095), (.140, -.020), (.150, .060)], b, "crown_g", K.n(14, 10, 7), rz=.8, w="hand_l", caps=(False, False), smooth=25),
          K.revolve([(.146, .048), (.166, .068), (.142, .074)], b, "wood", K.n(14, 10, 7), rz=.8, w="hand_l", caps=(False, False)),
          K.tube([b + (-.145, .065, 0), b + (-.11, .20, 0), (0, 0, 0), b + (.11, .20, 0), b + (.145, .065, 0)], .013, "wood", K.n(6, 4, 3), w="hand_l")]
    if K.lod < 2:
        for y in (-.055, .012):
            ps.append(K.revolve([(.128 if y < 0 else .148, y), (.136 if y < 0 else .155, y + .016)], b, "wood", K.n(14, 10), rz=.8, w="hand_l", caps=(False, False)))
    for dx, dz, h, r in ((-.070, .030, .125, .055), (.060, .030, .150, .064), (.000, -.045, .110, .048), (.020, .060, .095, .038), (-.040, -.040, .150, .040))[:K.n(5, 4, 2)]:
        ps.append(K.tube([b + (dx * .7, .03, dz * .7), b + (dx, h, dz)], [.018, .013], "bone", 5, w="hand_l"))
        ps.append(lit(K.revolve([(r, -.008), (r * .85, r * .42), (.001, r * .68)], b + (dx, h, dz), "teal", K.n(10, 8, 5), w="hand_l", caps=(True, False)), .3))
    return merge(ps)


DROP = .032


def u16():
    """Elf woman: a broad hat of one great leaf, dark hair, blue dress with apron, a basket of shining mushrooms, an owl."""
    K2.lod = K.lod
    ps = robe([(1.03, .130, .114), (.90, .172, .150), (.74, .196, .170), (.54, .222, .198), (.30, .256, .232), (.06, .305, .278)], "cloth_b", "band_leaf", k=K2, folds=.13)
    ps += robe([(.22, .252, .228), (.030, .288, .262)], "bone", k=K2, folds=.10) if K.lod < 2 else []
    ps = shins(ps)
    front = lambda y: float(np.interp(y, (.06, .30, .54, .74, .90, 1.03), (.292, .245, .212, .178, .150, .114))) + .006
    ys = (1.02, .86, .70, .52, .34) if K.lod < 2 else (1.02, .34)
    apron = K.cloth([[(x * (1 + (1.02 - y) * .6), y - (.06 * (1 - abs(x) / .11) if y < .4 else 0), front(y) - x * x + .012 * np.sin(x * 90) * (y < .9)) for x in (-.11, -.055, 0, .055, .11)] for y in ys], "bone", out=(0, 0, 1))
    ps += shins([keep(draped(apron, .02, 1.0, .85))])
    ps += E2.torso("cloth_b", .008, .98, 1.40) + E2.torso("leather", .018, 1.0, 1.27) + E2.belt(1.03, .028, "wood", .04, "bronze")
    if K.lod == 0:  # laced in front
        lace = lambda x, y: (x, y, float(np.interp(y, (1.04, 1.10, 1.18, 1.25), (.126, .116, .134, .160))))
        for k, y in enumerate((1.06, 1.11, 1.16, 1.21)):
            for q_ in (-1, 1):
                ps.append(kept(K.tube([lace(q_ * .034, y), lace(-q_ * .034, y + .045)], .0045, "hair", 3, w="spine_02", caps=(False, False))))
    for s, q in SIDES:
        x = lambda t, q=q: (q * t, 1.445, -.066)
        ps.append(kept(K.tube([x(.13), x(.22), x(.34), x(.44), x(.47)], [.052, .082, .066, .056, .040], "bone", K.n(12, 8, 5), w="body", caps=(False, False), up=(0, 1, 0))))
        ps += E2.sleeve(s, "skin", .45, .70, .0) + E2.cuff(s, "leather", .016, .64)
    ps += bare_hands(K.lod, True) + E2.neck("skin")
    ps.append(K.tube([(0, 1.375, -.035), (0, 1.43, -.038), (0, 1.488, -.032)], [.13, .115, .064], "skin", K.n(12, 8, 6), w="spine_03", flat=.7, caps=(False, False)))  # her breast under the neck
    face = bare_head(K.lod, True, tris=(640, 210, 46))
    low = lambda p: {**p, "v": p["v"] - (0, DROP, 0)}  # her head sits lower: the neck was long
    for i, x in enumerate(face):
        p, t = x if isinstance(x, tuple) else (x, None)
        if K.lod < 2 and i == len(face) - 1:  # her hair is dark
            p = as_mat(p, "wood")
        ps.append(low(p) if t is None else (low(p), t))
    ps += [low(p) for p in eyes(K, SHE["v"], SHE["f"], at=FEMALE, iris="moss", brow="wood", white="white")]
    if K.lod < 2:
        ps.append(K.tube([(-.055, 1.50, .045), (-.03, 1.43, .125), (0, 1.39, .140), (.03, 1.43, .125), (.055, 1.50, .045)], .006, "gold", 4, w="spine_03"))
        ps.append(K.ball((0, 1.375, .142), .018, .022, .008, "gold", 7, 4, w="spine_03"))
    o = HEAD + (0, .138 - DROP, -.03)
    n = K.n(28, 18, 10)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    wave = .030 * np.sin(a * 5 + 1) + .012 * np.sin(a * 11)
    brim = lambda r, y, k: np.stack([o[0] + np.sin(a) * r * (1 + .05 * k * np.sin(a * 7)), o[1] + y + k * wave, o[2] + np.cos(a) * r * (1 + .05 * k * np.sin(a * 7))], 1)
    rows = [brim(.001, .140, 0), brim(.060, .115, 0), brim(.150, .070, 0), brim(.290, .020, .4), brim(.420, -.085, 1)]
    ps.append(kept(K.grid(rows, "leaf", w="Head", out=(0, -1, 0) if False else ("axis", np.array([(o[0], r[:, 1].mean() - .3, o[2]) for r in rows])), smooth=45)))
    ps.append(K.grid([r - (0, .012, 0) for r in rows[:0:-1]], "crown", w="Head", out=("axis", np.array([(o[0], r[:, 1].mean() + .3, o[2]) for r in rows[:0:-1]])), smooth=45))
    if K.lod < 2:
        for j in range(6):
            i_ = j * n // 6
            ps.append(K.tube([r[i_] + (0, .006, 0) for r in rows], [.008, .007, .005, .004, .002], "leaf_e", 3, w="Head"))
            if abs(np.angle(np.exp(1j * a[i_]))) > .9:  # none hangs before her face
                tip = rows[-1][i_]
                ps.append(K.tube([tip, tip - (0, .12 + .04 * (j % 3), 0)], .0035, "wood", 3, w="Head", caps=(False, False)))
                ps.append(K.ball(tip - (0, .14 + .04 * (j % 3), 0), .015, .026, .015, ("gold", "wood", "crown_g")[j % 3], 6, 4, w="Head"))
    ps += E2.pouch(.14, .93, .12) + E2.strap(-1, .022)
    for k, (x, z, mat) in enumerate(((-.17, .10, "muzzle"), (-.20, .02, "muzzle"), (-.12, .15, "hair"), (-.21, -.06, "crown"))[:K.n(4, 2, 0)]):  # roots and herbs at her belt
        ps.append(K.tube([(x, 1.0, z), (x * 1.15, .84, z + .03), (x * 1.3, .68 - .03 * k, z + .02)], [.022, .014, .002], mat, 4, w="pelvis"))
    if K.lod < 2:
        ps += tuft(K, (-.20, .86, .09), .07, K.n(5, 4), .17, "leaf", "pelvis", 4) + tuft(K, (.19, .90, .08), .05, K.n(3, 3), .15, "crown", "pelvis", 8)
    return ps + [free(kept(heads.piece(K, "woodowl", "woodowl")))] + [weapon(mushroom_basket(), "l")]


def u11():
    """The great bear is made by kit/elf_beast.py."""


UNITS_ = (("E-U01", "Blade Dancer", u01), ("E-U02", "Thorn Guard", u02), ("E-U03", "Elven Archer", u03), ("E-U04", "Ranger", u04),
          ("E-U05", "Golden Knight", u05), ("E-U06", "Dendroid", u06), ("E-U07", "Great Bear", u07),
          ("E-U08", "Unicorn Knight", u08), ("E-U09", "Sun Druid", u09), ("E-U10", "Dryad", u10), ("E-U14", "Eagle Rider", u14), ("E-U15", "Elf", u15), ("E-U16", "Elf Woman", u16),
          ("E-U12", "Elf Queen", u12), ("E-U13", "Warden", u13), ("E-U13r", "Warden on a white horse", u13r), ("E-U17", "Glaive Guard", u17), ("E-U11", "Gigantic Bear", u11))


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 2:  # far away: small things are not seen
            ps = [p for p in ps if isinstance(p, tuple) or "skin" in p or np.ptp(p["v"], axis=0).max() > (.18 if "keep" in p else .28)]
        if lod:  # only what moves away from the body stays whole, the rest may be collapsed
            ps = [p if isinstance(p, tuple) or "free" in p or "skin" in p and lod == 1 else {k: v for k, v in p.items() if k != "keep"} for p in ps]
        return ps
    return make


if __name__ == "__main__":
    with open(U.OUT + "/meta.json") as f:
        OLD = __import__("json").load(f)["units"]

    mine = [i for i, *_ in UNITS_ if i != "E-U11"]  # the great beast has no cell on kit_shade.png
    drawn = "Quaternius (CC0) body and animations; clothes, armour and arms generated (assets_src/units/kit), picture from two sheets made with Gemini"

    def entry(uid):
        name, fn = next((n, f) for i, n, f in UNITS_ if i == uid)
        if uid in ("E-U08", "E-U13r"):  # horses with riders
            arms = unicorn_knight if uid == "E-U08" else captain
            return dict(name=name, beast=HORSE, make=fn(), arms=lambda lod: maker(arms)(0), states=HORSE_STATES,
                        budget=(6500, 2000, 500) if uid == "E-U08" else (8000, 2700, 900), extra={"kit": True}, source="Horse by Lyndon (CC0), adapted; " + drawn)
        if uid == "E-U11":  # skeleton, gait, clips and deck of the old bear (giants.py), only the look is new
            make = lambda lod: elf_beast.bear(GIANT_, K, lod, lambda l: maker(u02)(l)[:-2])
            return dict(name=name, beast=GIANT_, make=make, states=giants.GIANT, extra=GIANT_.extra() | {"kit": True}, pack=beast_pack.pack, budget=(14000, 4000, 1200), source=drawn)
        if uid == "E-U14":
            return dict(name=name, beast=EAGLE, make=fn, states=FLYER, budget=EAGLE.BUDGET, extra={"kit": True}, source=drawn)
        states = [s.split("_", 1)[1] for s in OLD[uid]["states"][:6]]  # the same movements as before
        if uid == "E-U12":
            return dict(name=name, make=fn(), states=states, budget=(10000, 2600, 800), extra={"kit": True}, source=drawn)
        make = maker(fn) if uid != "E-U13" else maker(captain)
        if uid in ("E-U15", "E-U16"):  # townspeople: they also walk about their work
            return dict(name=name, make=make, states=states, work=WORK, budget=(7000, 1800, 400), extra={"kit": True}, source=drawn)
        return dict(name=name, make=make, states=states, budget=(9800 if uid == "E-U07" else 9000, 2000, 440 if uid != "E-U13" else 640), extra={"kit": True}, source=drawn)
    build.run("Elf", RIG, *stubs.add("E", mine, entry, maker, UNITS_))
