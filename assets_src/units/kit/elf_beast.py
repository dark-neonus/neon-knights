"""The great bear of the elves (E-U11): the shape on the skeleton of the old Gigantic Bear (giants.py), with a wood on its back.
Model units are a seventh of a metre; the deck (b.deck) is where riders stand and walk, so nothing is built inside it."""
import numpy as np

from common import sculpt
from heroes import ell, cap, join, mirrored
from more import near
from . import heads
from .elf_parts import leaf, lit
from .beast_pack import opened
from .basket import baskets
from .lookout import lookout

UP = np.array((0, 1.0, 0))
FRONT = ((.24, .96, .44), (.27, .54, .435), (.28, .15, .48))  # hip, knee, ankle, as the bones of giants.Bear
HIND = ((.21, .94, -.55), (.26, .55, -.46), (.27, .15, -.59))


def field(p):
    q = mirrored(p)
    d = join(.12, ell(q, (0, 1.03, .22), (.385, .375, .36)), ell(q, (0, .99, -.38), (.37, .36, .40)), cap(q, (0, .95, .20), (0, .95, -.35), .31, .31))
    d = join(.09, d, ell(q, (0, 1.22, .28), (.25, .19, .25)))  # the hump of the shoulders
    d = join(.08, d, cap(q, (0, 1.09, .42), (0, 1.165, .86), .265, .170))  # the neck, into the head without a step
    d = join(.05, d, ell(q, (0, 1.06, -.76), (.09, .08, .08)))  # tail
    for hip, knee, ankle in (FRONT, HIND):
        sole = np.array((ankle[0], .085, ankle[2] + .065))
        leg = join(.03, cap(q, hip, knee, .165, .112), cap(q, knee, ankle, .112, .092), ell(q, tuple(sole), (.118, .085, .155)))
        d = join(.055, d, leg)
    return np.maximum(d, -p[..., 1] + .004)  # flat soles


def paint(c):
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    out = np.full(len(c), "pelt", object)
    out[(y < .76) | ((y < .90) & (x < .17))] = "pelt_d"  # legs and belly
    edge = 1.17 + .07 * np.sin(z * 17) + .06 * np.sin(x * 31 + z * 7)
    out[(y > edge) & (z < .52)] = "moss"  # the mossy back, a ragged edge
    out[(y > .93) & (z < .46) & (x > .20) & (np.sin(z * 13 + 1.3) + np.sin(y * 19 + x * 6) > 1.05)] = "moss"  # patches down the flanks
    return out.astype(str)


def body(K, w):
    p = sculpt(field, (-.48, -.02, -.92), (.48, 1.50, 1.04), K.n(.03, .042, .056), K.n(3200, 1250, 420), "plain", w, smooth=30)
    p = {k: q for k, q in p.items() if k != "nor"}
    v, f = p["v"], p["f"]
    names = paint(v[f].mean(1))
    uv, local = np.zeros((len(f), 3, 2)), K.box_local(v, f)
    for name in np.unique(names):
        uv[names == name] = K.uv(str(name), local[names == name])
    p["uv"], p["tint"] = uv, np.zeros(len(f))
    return p


def surface_x(y, z, side):
    """Where the flank is at this height and length."""
    lo, hi = 0.0, .62
    for _ in range(14):
        m = (lo + hi) / 2
        if field(np.array([[[side * m, y, z]]], float))[0, 0] < 0:
            lo = m
        else:
            hi = m
    return side * lo


def tufts(K, w):
    """Large planes of fur that stand a little off the hide."""
    ps = []
    if K.lod == 2:
        return ps
    spots = ((1.24, .42), (1.10, .50), (1.02, .28), (1.04, -.02), (1.00, -.38), (1.10, -.60))
    for i, (y, z) in enumerate(spots[:K.n(6, 4)]):
        for s in (-1, 1):
            x = surface_x(y, z, s)
            ps.append(leaf(K, (x + s * .004, y + .075, z), (s * .10, -1, -.34), (s, .25, 0), .15 + .02 * (i % 3), .10, "pelt_d" if i % 2 else "pelt", w, two=False))
    return ps


def claws(K, b):
    ps = []
    if K.lod == 2:
        return ps
    for n, (u, lo, ft, sole, _) in b.legs.items():
        sole = np.asarray(sole, float)
        for dx in (-.055, 0, .055)[:K.n(3, 3)]:
            o = sole + (dx, .045, .185 - abs(dx) * .4)
            ps.append(K.tube([o, o + (0, -.008, .040), o + (0, -.043, .055)], [.022, .014, .002], "black", K.n(5, 3), w=b.w(ft), caps=(False, False)))
    return ps


def antlers(K, b):
    w, ps = b.w("head"), []
    tips = []
    for s in (-1, 1):
        beam = [np.array(p, float) * (s, 1, 1) for p in ((.09, 1.40, .90), (.22, 1.55, .84), (.37, 1.66, .86), (.45, 1.82, .90), (.43, 1.99, .98))]
        ps.append(K.tube(beam if K.lod < 2 else beam[::2], [.048, .040, .032, .022, .003] if K.lod < 2 else [.048, .032, .004], "gold", K.n(6, 4, 3), w=w, smooth=25, caps=(False, False)))
        for i, end in ((1, (.19, 1.76, .95)), (2, (.53, 1.72, 1.00)), (3, (.33, 1.96, .88))):
            if K.lod == 2 and i != 2:
                continue
            a, e = beam[i], np.array(end) * (s, 1, 1)
            ps.append(K.tube([a, (a + e) / 2 + (s * .025, -.01, 0), e], [.028, .018, .002], "gold", K.n(5, 4, 3), w=w, smooth=25, caps=(False, False)))
        tips.append(beam[2])
    return ps


def garland(K, a, b, sag, w, seed=0, leaves=7):
    a, b = np.asarray(a, float), np.asarray(b, float)
    at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
    ps = [K.tube([at(t) for t in np.linspace(0, 1, K.n(9, 6, 3))], .008, "wood", 3, w=w, caps=(False, False))]
    if K.lod < 2:
        rng = np.random.default_rng(seed)
        for i, t in enumerate(np.linspace(.08, .92, K.n(leaves, leaves // 2))):
            out = (rng.uniform(-.4, .4), .35, 1 if i % 2 else -1)
            ps.append(leaf(K, at(t), (rng.uniform(-.5, .5), -1, rng.uniform(-.3, .3)), out, K.n(.085, .12), K.n(.050, .07), "crown" if i % 3 else "leaf", w, two=False))
    return ps


def lantern(K, hang, drop, w):
    top = np.asarray(hang, float)
    at = top - UP * drop
    ps = [K.tube([top, at], .005, "black", 3, w=w, caps=(False, False))]
    ps.append(lit(K.ball(at - UP * .045, .034, .044, .034, "glow", K.n(8, 6, 4), K.n(5, 4, 3), w=w), .7))
    ps.append(K.tube([at + UP * .012, at - UP * .012], [.008, .046], "wood", K.n(6, 5, 4), w=w, smooth=15))
    if K.lod < 2:
        ps.append(K.tube([at - UP * .082, at - UP * .100], [.028, .006], "wood", K.n(6, 5), w=w, smooth=15))
    return ps


def tree(K, root, top, r, w, seed, mats=("crown", "crown_d", "leaf")):
    """A crooked trunk and a crown of a few faceted clumps, broad and flat as on a little old tree."""
    root, top = np.asarray(root, float), np.asarray(top, float)
    mid = (root + top) / 2 + (top - root)[[2, 1, 0]] * (.18, 0, -.18)
    ps = [K.tube([root, mid, top], [.060, .040, .020], "trunk", K.n(7, 5, 3), w=w, smooth=20, caps=(False, False))]
    rng = np.random.default_rng(seed)
    clumps = ((0, .03, 0, 1.0), (.75, -.20, .20, .70), (-.70, -.12, -.25, .72), (.10, -.28, -.75, .60))
    for i, (dx, dy, dz, k) in enumerate(clumps[:K.n(4, 3, 1)]):
        c = top + np.array((dx, dy, dz)) * r
        k = k if K.lod < 2 else 1.3
        ps.append(K.ball(c, r * k, r * k * .52, r * k, mats[i % 3], K.n(8, 6, 5), K.n(5, 4, 3), w=w, smooth=12))
        if i and K.lod < 2:
            ps.append(K.tube([mid, c], [.024, .012], "trunk", 4, w=w, caps=(False, False)))
        if K.lod == 0:
            for j in range(6):
                a = (j + rng.uniform(0, .5)) * np.pi / 3
                d = np.array((np.sin(a), -.1, np.cos(a)))
                ps.append(leaf(K, c + d * r * k * .82, d + (0, -.45, 0), d + (0, .8, 0), r * k * .62, r * k * .40, mats[(i + j) % 3], w, two=False))
    return ps


def deck(K, b):
    w, ps = b.w("body"), []
    x, y, hz, cz = b.deck
    z0, z1 = cz - hz, cz + hz
    v = np.array([(px, py, pz) for px in (-x - .02, x + .02) for py in (y - .055, y) for pz in (z0 - .01, z1 + .01)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    ps.append(K.piece(v, [t for a, c, d, e in quads for t in ((a, c, d), (a, d, e))], "muzzle", w=w, smooth=15))
    rx = x + .012
    for s in (-1, 1):  # posts and a rail of living wood at both sides
        for z in np.linspace(z0, z1, K.n(4, 3, 2)):
            ps.append(K.tube([(s * rx, y - .09, z), (s * (rx + .006), y + .125, z)], [.022, .014], "trunk", K.n(5, 4, 3), w=w, caps=(False, False)))
        ps.append(K.tube([(s * rx, y + .11 + .012 * np.sin(z * 25), z) for z in np.linspace(z0, z1, K.n(7, 4, 2))], .013, "trunk", K.n(5, 4, 3), w=w, caps=(False, False)))
    for z in (z0, z1):
        ps.append(K.tube([(-rx, y + .11, z), (0, y + (.11 if z == z0 else .09), z), (rx, y + .11, z)], .011, "trunk", K.n(5, 4, 3), w=w, caps=(False, False)))
    for s in (-1, 1):  # roots that carry the floor, down the flanks
        for i, z in enumerate((z0 + .03, cz, z1 - .03)[:K.n(3, 2, 1)]):
            path = [(s * (x - .02), y - .03, z)]
            for h, dz in ((1.30, .05), (1.14, -.03), (.99, .04)):
                path.append((surface_x(h, z + dz, s) + s * .014, h, z + dz))
            ps.append(K.tube(path, [.030, .026, .018, .006], "trunk", K.n(5, 4, 3), w=w, caps=(False, False)))
    return ps


def woven(K, b):
    """The side baskets of branches, leaves twined round their rims."""
    x, z, y, r = b.basket
    ps = baskets(K, b, b.w("body"), "trunk", "wood", "wood")
    for s in (-1, 1):
        ring = [(s * x + i * r, y + .058, z + j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            ps += garland(K, ring[k], ring[(k + 1) % 4], .035, b.w("body"), seed=k, leaves=6)
    return ps


def banners(K, b):
    """Cloth of the side's colour: swags along both rails and a saddle cloth over the flank."""
    w, ps = b.w("body"), []
    x, y, hz, cz = b.deck
    for s in (-1, 1):
        zs = np.linspace(cz - hz + .02, cz + hz - .02, K.n(9, 7, 4))
        t = np.linspace(0, 1, len(zs))
        sag = np.sin(t * np.pi)
        rows = [[(s * (x + .040 + .02 * q), y + .11 - .02 * a - q * (.02 + .12 * a), z) for z, a in zip(zs, sag)] for q in (0, .5, 1)]
        ps.append(K.cloth(rows, "cloth_b", out=(s, 0, 0), w=w, tint=1, gap=.005))
        flank = []
        for q in (0, .33, .66, 1):
            h = 1.24 - .50 * q
            flank.append([(surface_x(h, z, s) + s * .022, h - (.06 * (j % 2 == 0) if q == 1 else 0), z) for j, z in enumerate(np.linspace(cz - .19, cz + .19, 5))])
        ps.append(K.cloth(flank, "cloth_b", out=(s, .2, 0), w=w, tint=1, gap=.006))
        if K.lod < 2:  # its gold hem
            ps.append(K.tube([np.array(p) + (s * .006, 0, 0) for p in flank[-1]], .011, "gold", 4, w=w, caps=(False, False)))
    return ps


def wood(K, b):
    """Trees, stones, moss and the waterfall: all outside the riders' room."""
    w, ps = b.w("body"), []
    x, y, hz, cz = b.deck
    back = cz - hz
    ps += tree(K, (-.20, 1.24, back - .14), (-.36, 1.76, back - .22), .21, w, 1)
    tx, tz, ty = b.tower[2], b.tower[3], b.tower[4]  # the lookout stands on an old trunk
    ps.append(K.tube([(tx, 1.24, tz - .03), (tx + .015, (ty + 1.24) / 2, tz), (tx, ty - .02, tz)], [.075, .050, .062], "trunk", K.n(7, 5, 4), w=w, smooth=20, caps=(False, False)))
    for s in (-1, 1) if K.lod < 2 else ():
        ps.append(K.tube([(tx, ty - .20, tz), (tx + s * .085, ty - .025, tz + .06)], [.022, .016], "trunk", 4, w=w, caps=(False, False)))
    ps += lookout(K, b, w, "muzzle", "trunk", "trunk")
    ps += tree(K, (.24, 1.22, back - .20), (.44, 1.80, back - .24), .18, w, 2, ("crown_d", "leaf", "crown"))
    ps += tree(K, (-.37, 1.20, cz + .06), (-.57, 1.70, cz), .15, w, 3, ("leaf", "crown", "crown_d"))
    ps += tree(K, (.37, 1.20, cz - .12), (.55, 1.62, cz - .18), .13, w, 4)
    stones = ((0, 1.38, back - .13, .12), (.20, 1.36, back - .08, .085), (-.34, 1.32, back + .02, .09), (.37, 1.29, cz + .17, .075), (-.33, 1.31, cz + hz, .08), (.02, 1.28, back - .30, .095))
    for i, (px, py, pz, r) in enumerate(stones[:K.n(6, 4, 2)]):
        ps.append(K.ball((px, py, pz), r, r * .72, r * .85, "iron" if i % 2 else "trunk", K.n(7, 6, 4), K.n(4, 4, 3), w=w, smooth=8))
    if K.lod < 2:  # ferns round the stones and in front of the deck
        for i, (px, py, pz) in enumerate(((.17, 1.43, .13), (-.14, 1.42, .14), (.34, 1.30, .02), (-.33, 1.30, -.34), (.10, 1.44, back - .07), (-.14, 1.42, back - .09), (.30, 1.28, back - .14))[:K.n(7, 4)]):
            for j in range(K.n(5, 3)):
                a = j * 2 * np.pi / K.n(5, 3) + i
                d = np.array((np.sin(a), 0, np.cos(a)))
                ps.append(leaf(K, (px, py, pz), d + (0, .25, 0), (0, 1, 0), .12, .055, "leaf" if i % 2 else "crown", w, two=False))
    for s in (-1, 1):  # a few thick vines from the moss down over chest and shoulders
        for i, path in enumerate((((1.30, .44), (1.14, .36), (.98, .45), (.80, .40)), ((1.24, .20), (1.06, .27), (.90, .18), (.76, .22)), ((1.22, -.44), (1.02, -.36), (.88, -.47)))[:K.n(3, 2, 0)]):
            pts = [(surface_x(h, z, s) + s * .018, h, z) for h, z in path]
            ps.append(K.tube(pts, np.linspace(.028, .012, len(pts)), "crown_d", K.n(5, 4), w=w, caps=(False, False)))
            for j, q in enumerate(pts[1:]):
                ps.append(leaf(K, q, (s * .2, -1, .5 if (i + j) % 2 else -.5), (s, .3, 0), .12, .07, "crown" if j % 2 else "leaf", w, two=False))
    return ps


def hung(K, b):
    """Garlands on the antlers and between the trees, and the lanterns."""
    head, w, ps = b.w("head"), b.w("body"), []
    x, y, hz, cz = b.deck
    back = cz - hz
    ps += garland(K, (-.43, 1.79, .91), (.43, 1.79, .91), .17, head, 5, 11)
    for s in (-1, 1):
        ps += garland(K, (s * .38, 1.67, .87), (s * .52, 1.71, 1.0), .10, head, 6 + s, 3)
        ps += lantern(K, (s * .50, 1.71, .995), .10, head)
        ps += garland(K, (surface_x(1.20, .40, s), 1.22, .40), (surface_x(1.20, -.60, s), 1.20, -.60), .26, w, 9 + s, 9)
    ps += lantern(K, (-.50, 1.66, cz + .05), .13, w)
    ps += lantern(K, (.42, 1.74, back - .20), .13, w)
    ps += garland(K, (-.34, 1.82, back - .20), (.40, 1.70, back - .22), .13, w, 3)
    return ps


def bear(b, K, lod, driver):
    K.lod, K.count = lod, 0
    if not hasattr(b, "kit_weights"):
        i = b.i
        segs = [(i["body"], (0, 1.02, .30), (0, 1.00, -.60), .37), (i["head"], (0, 1.22, .84), (0, 1.14, 1.2), .15), (i["head"], (0, 1.15, .72), (0, 1.17, .86), .19),
                (i["jaw"], (0, 1.035, 1.0), (0, 1.03, 1.19), .035)]
        for u, l, f, sole, _ in b.legs.values():  # the thigh starts low so that the rump stays; the whole paw goes with the foot
            hip, knee, ankle, sole = b.at[b.i[u]], b.at[b.i[l]], b.at[b.i[f]], np.asarray(sole, float)
            segs += [(b.i[u], hip - UP * .17, knee, .125), (b.i[l], knee, ankle, .115), (b.i[f], ankle - UP * .04, sole + (0, .05, .17), .13)]
        b.kit_weights = near(segs, .035)
    head = b.w("head")
    face = heads.piece(K, "bear", mat="bearhead_w", at=np.array((0, 1.17, .86)), scale=1.62, w=head)
    y = face["v"][:, 1]  # the locks under the chin: drawn up, so fewer of them show and they lie flatter
    face["v"] = np.c_[face["v"][:, 0], np.where(y < 1.08, 1.08 - (1.08 - y) * .45, y), face["v"][:, 2]]
    ps = [body(K, b.kit_weights), face]
    def front(x, y):  # the face's surface at this spot
        d = np.hypot(face["v"][:, 0] - x, face["v"][:, 1] - y)
        return face["v"][d < .035, 2].max(initial=1.09)
    for s in (-1, 1):  # small deep eyes that glow amber
        ps.append(lit(K.ball((s * .100, 1.381, front(s * .100, 1.381) - .004), .015, .012, .010, "glow", K.n(7, 5, 3), K.n(4, 3, 3), w=head), .35))
    if K.lod < 2:  # a vine round the brow
        brow = [(x, y, front(x, y) + .012) for x, y in ((-.19, 1.40), (-.11, 1.455), (0, 1.47), (.11, 1.455), (.19, 1.40))]
        ps.append(K.tube(brow, .014, "crown_d", K.n(5, 4), w=head, caps=(False, False)))
        for i, q in enumerate(brow):
            ps.append(leaf(K, q, ((i - 2) * .5, .5 if i % 2 else -.3, -.2), (0, .3, 1), .085, .050, "crown" if i % 2 else "leaf", head, two=False))
    ps += tufts(K, b.kit_weights) + claws(K, b) + antlers(K, b) + opened(deck(K, b) + woven(K, b)) + banners(K, b) + wood(K, b) + hung(K, b)
    return ps + b.driver(driver, lod)
