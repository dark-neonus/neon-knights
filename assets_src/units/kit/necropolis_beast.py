"""The great spider of the dead (N-U11): the shape on the skeleton of the old Black Widow (giants.py), with a chapel on its back.
Model units are a seventh of a metre; the deck (b.deck) is where riders stand and walk, so nothing is built inside it."""
import numpy as np

from common import U, S, sculpt
from heroes import ell, cap, join, mirrored
from . import necropolis_parts as P
from .beast_pack import opened

UP = np.array((0, 1.0, 0))


def unit(v):
    return np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)


def box(x0, x1, y0, y1, z0, z1, mat, w):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    f = [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]
    return P.K.piece(v, f, mat, w=w, smooth=20)


def spire(c, r, h, mat, w, n=4):
    """A pointed roof: a pyramid over the point c."""
    c = np.asarray(c, float)
    a = np.arange(n) * 2 * np.pi / n + np.pi / n
    v = np.vstack([c + np.stack([np.sin(a) * r, np.zeros(n), np.cos(a) * r], 1), c + (0, h, 0)])
    return P.K.piece(v, [(i, (i + 1) % n, n) for i in range(n)], mat, w=w, smooth=15)


def cross(at, h, w, mat="iron", t=.008):
    at = np.asarray(at, float)
    return [P.K.tube([at, at + (0, h, 0)], t, mat, 4, w=w), P.K.tube([at + (-h * .3, h * .65, 0), at + (h * .3, h * .65, 0)], t, mat, 4, w=w)]


def pointed(x, h):
    return [(-x, 0), (x, 0), (x, h * .62), (x * .6, h * .86), (0, h), (-x * .6, h * .86), (-x, h * .62)]


def window(at, way, wide, high, w, frame=True):
    """A pointed window that shines green, facing along way (x or z)."""
    at, way = np.asarray(at, float), unit(way)
    side = np.cross(UP, way)
    place = lambda q, out: at + side * q[0] + UP * q[1] + way * out
    o = pointed(wide / 2, high)
    v = np.array([place(q, .004) for q in o] + [place((0, high * .5), .006)])
    n = len(o)
    glow = S.piece(v, [(i, (i + 1) % n, n) for i in range(n)], np.tile([(0, 0), (1, 0), (.5, 1)], (n, 1, 1)), "glow", smooth=10)
    ps = [{**S.rigid(glow, "pelvis"), "w": w(v)}]
    if frame and P.K.lod < 2:
        ps.append(P.K.tube([place(q, .006) for q in o + o[:1]], wide * .09, "stone", 3, w=w, caps=(False, False)))
        if P.K.lod == 0:
            ps.append(P.K.tube([place((0, 0), .010), place((0, high * .92), .010)], wide * .045, "chitin", 3, w=w))
    return ps


def sculpted(fn, lo, hi, cell, target, w, paint):
    """A smooth body from a distance field; paint(centres) -> name of a picture cell for every face."""
    p = sculpt(fn, lo, hi, cell, target, "plain", w, smooth=32)
    p = {k: q for k, q in p.items() if k != "nor"}
    v, f = p["v"], p["f"]
    names = paint(v[f].mean(1))
    uv = np.zeros((len(f), 3, 2))
    local = P.K.box_local(v, f)
    for name in np.unique(names):
        uv[names == name] = P.K.uv(str(name), local[names == name])
    p["uv"], p["tint"] = uv, np.zeros(len(f))
    return p


# --- the animal ------------------------------------------------------------------------------------------------------------
BELLY = np.array((0, .930, -.60))
RADII = np.array((.425, .415, .480))


def belly_field(p):
    q = mirrored(p)
    d = join(.05, ell(q, tuple(BELLY), tuple(RADII)), ell(q, (0, .86, -.96), (.19, .18, .20)), ell(q, (0, .84, -.12), (.085, .080, .13)))
    d = join(.02, d, cap(q, (.045, .80, -1.10), (.055, .73, -1.19), .042, .018))  # spinnerets
    return d


def belly_paint(c):
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2] + .60
    out = np.full(len(c), "chitin", object)
    out[(y < .78) & (x < .06 + .55 * np.abs(z + .02)) & (np.abs(z) < .25)] = "membrane"  # the red hourglass below
    out[(np.abs((y - .93) - (z + .10) * .8) < .045) & (z > -.34) & (z < .26) & (x > .25)] = "membrane"  # one broad red band on each flank
    out[(y < .66) & (out == "chitin")] = "membrane_d"
    out[(z < -.20) & (y > .93) & (x < .055 + .6 * np.clip(-z - .28, 0, .12))] = "membrane"  # the widow's mark, seen from behind
    return out.astype(str)


def front_field(p):
    q = mirrored(p)
    d = join(.045, ell(q, (0, .800, .13), (.225, .110, .255)), cap(q, (0, .840, .27), (0, .835, .455), .130, .112))
    d = join(.02, d, ell(q, (.05, .885, .465), (.058, .048, .058)), ell(q, (.10, .815, .50), (.042, .042, .042)))
    for a in (.5, 1.15, 1.85, 2.55):  # sockets the legs grow from
        d = join(.025, d, cap(q, (.10 * np.sin(a), .80, .14 + .12 * np.cos(a)), (.215 * np.sin(a), .80, .16 + .265 * np.cos(a)), .075, .058))
    for a in (.9, 1.5, 2.15):  # furrows from the middle
        d = np.maximum(d, -cap(q, (.04 * np.sin(a), .925, .13 + .04 * np.cos(a)), (.24 * np.sin(a), .875, .13 + .25 * np.cos(a)), .012, .008))
    return d


def front_paint(c):
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    out = np.full(len(c), "chitin", object)
    far = np.hypot(x, z - .15)
    out[((far > .235) & (y < .86)) | (y < .735)] = "membrane_d"
    out[(np.abs(z - .31) < .022) | ((far > .255) & (far < .285))] = "membrane"  # dark red joints of the body
    return out.astype(str)


def head(b):
    K, lod = P.K, P.K.lod
    body, ps = b.w("body"), []
    for s, sx in (("l", 1), ("r", -1)):
        for x, y, z, r in ((.036, .868, .575, .023), (.100, .878, .540, .017), (.058, .922, .526, .015), (.130, .912, .484, .012))[:K.n(4, 4, 2)]:
            eye = S.lathe([(.001, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (.001, r)], K.n(8, 5, 3), "glow", center=(sx * x, y, z))
            ps.append({**S.rigid(eye, "pelvis"), "w": body(eye["v"])})
            if lod == 0:
                ps.append(K.ball((sx * x, y, z - r * .55), r * 1.25, r * 1.25, r * .7, "membrane_d", 8, 4, w=body))
        fang = b.w("fang_" + s)
        if lod < 2:  # two horns and a red ridge over the eyes
            o = np.array((sx * .11, .915, .42))
            ps.append(K.tube([o, o + (sx * .04, .065, .02), o + (sx * .08, .095, -.03)], [.022, .013, .001], "chitin", 4, w=body, smooth=20, caps=(False, False)))
            ps.append(K.tube([(sx * .012, .945, .50), (sx * .085, .950, .48), (sx * .15, .88, .41)], [.010, .016, .004], "membrane", 4, w=body, smooth=20))
        ps.append(K.tube([(sx * .055, .775, .50), (sx * .066, .71, .575), (sx * .064, .61, .59)], [.050, .058, .038], "chitin", K.n(8, 6, 4), w=fang))
        ps.append(K.ball((sx * .064, .605, .59), .040, .030, .040, "membrane", K.n(8, 6, 4), K.n(5, 4, 3), w=fang))
        ps.append(K.tube([(sx * .064, .60, .595), (sx * .066, .535, .625), (sx * .050, .47, .605), (sx * .030, .43, .56)], [.028, .022, .013, .002], "membrane", K.n(7, 5, 3), w=fang))
        if lod < 2:  # feelers beside the jaws
            path = [(sx * .11, .775, .47), (sx * .18, .80, .60), (sx * .20, .73, .71), (sx * .17, .60, .74), (sx * .14, .545, .71)]
            ps.append(K.tube(path, [.032, .030, .028, .018, .002], "chitin", K.n(7, 4), w=body))
            ps.append(K.ball(path[2], .032, .032, .032, "membrane_d", K.n(7, 5), K.n(5, 3), w=body))
    return ps


def thorns(a, b, ts, r, out, long, w, sides):
    """Curved spikes standing off a limb."""
    K, ps = P.K, []
    for i, t in enumerate(ts):
        o = a + (b - a) * t
        side = unit(np.cross(b - a, out)) * (.55 if i % 2 else -.55) * (sides > 1)
        d = unit(out + side)
        o = o + d * r * .7
        tip = o + d * long + unit(a - b) * long * .55
        ps.append(K.tube([o, o + d * long * .7 + unit(a - b) * long * .05, tip], [r * .42, r * .24, .001], "iron" if i % 3 == 0 else "chitin", sides + 1 if sides > 2 else 3, w=w, caps=(False, False)))
    return ps


def legs(b):
    K, lod = P.K, P.K.lod
    ps = []
    for u, d, _, sole, _ in b.legs.values():
        hip, knee, sole = b.at[b.i[u]], b.at[b.i[d]], np.asarray(sole, float)
        wu, wd = b.w(u), b.w(d)
        out = unit((sole - hip) * (1, 0, 1))
        n = K.n(6, 5, 4)
        along = lambda a, c, t: a + (c - a) * t
        outer = lambda a, c: unit(np.cross(np.cross(c - a, UP + out * .2), c - a))  # the upper, outer side of the limb
        for a, c, w, cuts, radii in ((hip, knee, wu, (0, .10, .24, 1), ((.050, .056), (.052, .046), (.058, .044))),
                                    (knee, sole, wd, (0, .50, .60, 1), ((.048, .040), (.050, .046), (.040, .003)))):
            for k, ((t0, t1), (r0, r1)) in enumerate(zip(zip(cuts[:-1], cuts[1:]), radii)):
                red = w is wu and k == 0 or w is wd and k == 1
                p0, p1 = along(a, c, t0), along(a, c, t1)
                if lod < 2:
                    ps.append(K.tube([p0, along(p0, p1, .12), along(p0, p1, .9), p1], [r0 * .72, r0, r1, r1 * .72], "membrane_d" if red else "chitin", n, w=w, smooth=25))
                else:
                    ps.append(K.tube([p0, p1], [r0, r1], "membrane_d" if red else "chitin", n, w=w, caps=(False, False)))
        for at, r, w in ((knee, .054, wu), (along(knee, sole, .55), .042, wd), (along(hip, knee, .17), .050, wu))[:K.n(3, 2, 1)]:  # red joints
            ps.append(K.ball(at, r, r, r, "membrane", K.n(6, 5, 4), K.n(4, 3, 3), w=w, smooth=20))
        if lod < 2:
            ps.append(K.tube([along(knee, sole, .86), sole], [.020, .002], "membrane_d", K.n(6, 4), w=wd, caps=(False, False)))  # the red tip
        ou, od = outer(hip, knee), outer(knee, sole)
        if lod == 0:
            ps += thorns(hip, knee, (.50, .78), .058, ou, .12, wu, 3)
            ps += thorns(knee, sole, (.22, .40, .74), .048, od, .10, wd, 3)
        elif lod == 1:
            ps += thorns(hip, knee, (.6,), .050, ou, .09, wu, 2) + thorns(knee, sole, (.3, .72), .040, od, .08, wd, 2)
        ps += thorns(hip, knee, (1.0,), .075, unit(UP + out * .5), .13, wu, K.n(4, 3, 2))  # the knee's great thorn
    return ps


# --- what hangs and clings ---------------------------------------------------------------------------------------------------
def chain(a, b, w, r=.009, sag=0.0, mat="silver"):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = P.K.n(max(4, int(np.linalg.norm(b - a) / .034) + 1), 4, 2)
    path = [a + (b - a) * t - (0, sag * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, n)]
    if P.K.lod == 0:  # links: thick and thin by turns
        return [P.K.tube(path, [r * (1.25 if i % 2 else .55) for i in range(n)], mat, 4, w=w, smooth=20)]
    return [P.K.tube(path, r * .9, mat, 3, w=w, caps=(False, False))]


def slab(outline, at, yaw, thick, mat, w, rim=None, emblem=None):
    """A flat thing cut from an outline, both faces shown."""
    p = P.K.plate(outline, mat, thick, 0.0, w=w, rim=rim if P.K.lod == 0 else None, emblem=emblem, back=mat)
    c, s = np.cos(yaw), np.sin(yaw)
    turn = np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))
    return {**p, "v": p["v"] @ turn.T + at}


def hanging(b):
    K, lod = P.K, P.K.lod
    w, ps = b.w("belly"), []
    grave = [(-.055, -.16), (.055, -.16), (.055, -.04), (.035, -.01), (0, 0), (-.035, -.01), (-.055, -.04)]
    coffin = [(-.030, -.20), (.030, -.20), (.058, -.06), (.034, 0), (-.034, 0), (-.058, -.06)]
    for x, z, y, kind in ((.34, -.36, .46, "grave"), (-.35, -.40, .44, "cage"), (.36, -.78, .42, "cage"), (-.35, -.80, .48, "coffin")):
        top = (x * .88, BELLY[1] - RADII[1] * np.sqrt(max(1 - (x * .88 / RADII[0]) ** 2 - ((z - BELLY[2]) / RADII[2]) ** 2, .05)) + .03, z)
        ps += chain(top, (x, y, z), w, .014)
        at = np.array((x, y, z))
        yaw = .5 * np.sign(x) if x else 0
        if kind == "grave":
            ps.append(slab(grave, at, yaw, .030, "stone", w, rim="stone"))
            if lod == 0:
                ps += cross(at + (0, -.125, .024 * np.cos(yaw)), .075, w, "chitin", .006)
        elif kind == "coffin":
            ps.append(slab(coffin, at, yaw, .050, "wood", w, rim="iron"))
            if lod == 0:
                ps += cross(at + (.022 * np.sin(yaw), -.155, .022), .09, w, "iron", .005)
        else:
            top_, low = at, at + (0, -.19, 0)
            a = np.arange(K.n(9, 6, 4)) * 2 * np.pi / K.n(9, 6, 4)
            for t in a:
                d = np.array((np.sin(t), 0, np.cos(t)))
                ps.append(K.tube([top_, top_ + d * .068 + (0, -.05, 0), low + d * .068], .0065, "iron", 3, w=w, caps=(False, False)))
            ring = [(np.sin(t) * .070, 0, np.cos(t) * .070) for t in np.append(a, a[0])]
            for dy in (-.055, -.19)[:K.n(2, 2, 1)]:
                ps.append(K.tube([at + q + (0, dy, 0) for q in ring], .009, "iron", 3, w=w, caps=(False, False)))
            if lod == 0:
                ps.append(K.ball(at + (0, -.165, 0), .028, .026, .028, "bone", 8, 5, w=w))
    for s in (-1, 1):  # a heavy swag between them
        ps += chain((s * .34, .62, -.34), (s * .36, .62, -.80), w, .014, sag=.13)
    return ps


def cobwebs(b):
    """Grey threads spread over the round of the belly."""
    K = P.K
    if K.lod == 2:
        return []
    w, ps, rng = b.w("belly"), [], np.random.default_rng(7)
    on = lambda d: BELLY + unit(d) * 1.0 / np.linalg.norm(unit(d) / (RADII * 1.035))
    spots = ((.95, -.05, -.20), (-.90, -.20, .25), (.80, .25, -.65), (-.75, .30, -.60), (.55, -.45, .55), (.20, .15, -1.0), (-.95, -.25, -.30))
    for i, c in enumerate((spots[0], spots[1], spots[4])[:K.n(3, 2)]):
        c = unit(c)
        e1 = unit(np.cross(c, UP))
        e2 = np.cross(c, e1)
        spokes = K.n(5, 4)
        a = np.arange(spokes) * 2 * np.pi / spokes + i
        reach = rng.uniform(.34, .52, spokes)
        point = lambda j, t: on(c + (e1 * np.cos(a[j % spokes]) + e2 * np.sin(a[j % spokes])) * reach[j % spokes] * t)
        for j in range(spokes):
            ps.append(K.tube([point(j, t) for t in (0, .35, .7, 1.15)], .005, "web", 3, w=w, caps=(False, False)))
        for t in (.45, .85)[:K.n(2, 1)]:
            path = []
            for j in range(spokes):
                path += [point(j, t), on((point(j, t * .86) - BELLY) / 2 + (point(j + 1, t * .86) - BELLY) / 2)]
            ps.append(K.tube(path + path[:1], .0045, "web", 3, w=w, caps=(False, False)))
    return ps


def skull(b):
    """The great skull that looks ahead from under the front of the deck."""
    K = P.K
    at = np.array((0, 1.165, -.215))
    ps = P.skull(eyes=True, k=1.0)
    from common import HEAD
    w = b.w("belly")
    out = []
    for p in ps:
        v = (p["v"] - (HEAD + (0, .02, 0))) * 1.55 + at
        out.append({**p, "v": v, "w": w(v)})
    return out


def blanket(b):
    """Torn cloth of the side's colour: under the front rail and down the left flank."""
    K = P.K
    w, ps = b.w("belly"), []
    x, y, hz, cz = b.deck
    z = cz + hz + .026
    n = K.n(9, 7, 4)
    rows = []
    for k, t in enumerate((0, .35, .7, 1)):
        rows.append([(q * (.15 + .01 * t), y + .09 - .17 * t - (.050 * (j % 2) if t == 1 else 0), z + .10 * np.sin(t * 2.2)) for j, q in enumerate(np.linspace(-1, 1, n))])
    ps.append(K.cloth(rows, "cloth_t", out=(0, 0, 1), w=w, tint=1, gap=.006))
    flank = []
    for t in np.linspace(0, 1, K.n(5, 4, 3)):
        flank.append([(.305 + .15 * np.sin(t * 1.9), 1.31 - .50 * t - (.07 * (j % 2) if t == 1 else 0), q) for j, q in enumerate(np.linspace(-.72, -.42, K.n(7, 5, 3)))])
    ps.append(K.cloth(flank, "cloth_t", out=(1, .3, 0), w=w, tint=1, gap=.006))
    return ps


# --- the deck and the chapel -------------------------------------------------------------------------------------------------
def deck(b):
    K, lod = P.K, P.K.lod
    w, ps = b.w("belly"), []
    x, y, hz, cz = b.deck
    z0, z1 = cz - hz, cz + hz
    ps.append(box(-x - .02, x + .02, y - .045, y, z0 - .005, z1 + .02, "wood", w))  # the floor riders stand on
    ps.append(box(-x, x, y - .115, y - .045, -1.20, z1 - .04, "stone", w))
    ps.append(box(-x - .012, x + .012, y - .045, y, -1.235, z0 - .005, "stone", w))  # the ledge of the chapel
    if lod < 2:
        for s in (-1, 1):
            for z in np.linspace(z0 - .25, z1 - .06, K.n(5, 3)):  # corbels that hold the deck
                ps.append(K.tube([(s * (x + .005), y - .05, z), (s * (x - .09), y - .19, z)], [.022, .014], "wood", 4, w=w))
    post = lambda px, pz, h: [K.tube([(px, y - .03, pz), (px, y + h, pz)], .015, "iron", K.n(4, 3), w=w)] + ([spire((px, y + h, pz), .020, .05, "iron", w)] if lod < 2 else [])
    rx = x + .012
    for s in (-1, 1):
        for z in np.linspace(z0, z1 + .01, K.n(6, 4, 3)):
            ps += post(s * rx, z, .125)
        for h in (.035, .10)[K.n(0, 0, 1):]:
            ps.append(K.tube([(s * rx, y + h, z0), (s * rx, y + h, z1 + .01)], .008, "iron", 4, w=w, up=(0, 1, 0)))
    for z in (z1 + .012, z0 - .012):
        for px in np.linspace(-rx, rx, K.n(6, 4, 3))[1:-1]:
            ps += post(px, z, .12)
        for h in (.035, .10)[K.n(0, 0, 1):]:
            ps.append(K.tube([(-rx, y + h, z), (rx, y + h, z)], .008, "iron", 4, w=w, up=(0, 1, 0)))
    for s, z in ((1, z1 - .03), (-1, z0 + .02)):  # two lanterns on arms
        foot, elbow, end = np.array((s * rx, y, z)), np.array((s * rx, y + .34, z)), np.array((s * (rx + .17), y + .34, z))
        ps.append(K.tube([foot, elbow], .016, "iron", K.n(5, 4, 3), w=w))
        ps.append(K.tube([elbow, end], .013, "iron", 4, w=w, up=(0, 1, 0)))
        ps.append(K.tube([foot + (0, .22, 0), elbow + (s * .10, 0, 0)], .008, "iron", 4, w=w))
        low = end + (0, -.12, 0)
        ps += chain(end, low, w, .007)
        ps.append(spire(low + (0, -.015, 0), .060, .050, "iron", w, K.n(6, 4, 4)))
        glow = S.lathe([(.001, -.105), (.036, -.09), (.042, -.045), (.030, -.012), (.001, -.008)], K.n(8, 6, 4), "glow", center=low)
        ps.append({**S.rigid(glow, "pelvis"), "w": w(glow["v"])})
        ps.append(spire(low + (0, -.105, 0), .045, -.040, "iron", w, K.n(6, 4, 4)))
        if lod < 2:
            for t in range(4):
                a = t * np.pi / 2 + np.pi / 4
                d = np.array((np.sin(a) * .045, 0, np.cos(a) * .045))
                ps.append(K.tube([low + d + (0, -.012, 0), low + d + (0, -.108, 0)], .005, "iron", 3, w=w, caps=(False, False)))
    return ps


def chapel(b):
    K, lod = P.K, P.K.lod
    w, ps = b.w("belly"), []
    x, y, hz, cz = b.deck
    front, back, half = cz - hz - .045, -1.19, .165
    eave, ridge = y + .30, y + .47
    ps.append(box(-half, half, y, eave, back, front, "stone", w))
    ps.append(box(-half - .016, half + .016, y, y + .035, back - .016, front + .012, "stone", w))  # plinth
    ps.append(box(-half - .016, half + .016, eave - .012, eave + .016, back - .016, front + .012, "stone", w))  # cornice
    # the roof and its two gables
    for s in (-1, 1):
        v = [(s * (half + .03), eave, front), (s * (half + .03), eave, back), (0, ridge, back), (0, ridge, front)]
        ps.append(K.piece(v, [(0, 1, 2), (0, 2, 3)] if s > 0 else [(0, 2, 1), (0, 3, 2)], "plate", w=w, smooth=15))
    for z, s in ((front, 1), (back, -1)):
        v = [(-half, eave, z), (half, eave, z), (0, ridge - .008, z)]
        ps.append(K.piece(v, [(0, 1, 2)] if s > 0 else [(0, 2, 1)], "stone", w=w, smooth=15))
        ps.append(K.tube([(-half - .035, eave - .012, z + s * .01), (0, ridge + .025, z + s * .01), (half + .035, eave - .012, z + s * .01)], .018, "stone", K.n(4, 4, 3), w=w, smooth=10))
        if lod < 2:
            ps += cross((0, ridge + .03, z + s * .01), .14, w, "stone", .011)
    ps.append(K.tube([(0, ridge + .006, front), (0, ridge + .006, back)], .012, "iron", 4, w=w, up=(0, 1, 0)))
    # windows: a great one in front, three along each side
    ps += window((0, y + .045, front), (0, 0, 1), .17, .31, w)
    if lod < 2:
        rose = S.lathe([(.001, -.028), (.028, 0), (.001, .028)], 8, "glow", center=(0, 0, 0))
        v = rose["v"] * (1, 1, .25) + (0, ridge - .085, front + .006)
        ps.append({**S.rigid(rose, "pelvis"), "v": v, "w": w(v)})
    for s in (-1, 1):
        for z in np.linspace(front - .085, back + .085, 2):
            ps += window((s * half, y + .06, z), (s, 0, 0), .080, .22, w)
        if lod < 2:  # buttresses with their pinnacles
            for z in ((front + back) / 2,):
                ps.append(K.tube([(s * (half + .085), y, z), (s * (half + .075), y + .17, z), (s * (half + .005), eave - .02, z)], [.026, .020, .015], "stone", 4, w=w, smooth=10))
                ps.append(spire((s * (half + .078), y + .17, z), .024, .10, "plate", w))
    for s in (-1, 1):  # corner turrets
        for z in (front, back):
            top = eave + .085
            ps.append(K.tube([(s * half, y, z), (s * half, top, z)], .030, "stone", K.n(6, 4, 3), w=w, smooth=10))
            ps.append(spire((s * half, top, z), .042, .19, "plate", w, K.n(6, 4, 4)))
    # the bell tower at the back, with its tall spire
    tz, th, r = back + .085, y + .66, .082
    ps.append(box(-r, r, eave, th, tz - r, tz + r, "stone", w))
    ps.append(box(-r - .014, r + .014, th - .014, th + .012, tz - r - .014, tz + r + .014, "stone", w))
    for way in ((0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 0, -1))[:K.n(4, 4, 2)]:
        ps += window((way[0] * r, ridge + .015, tz + way[2] * r), way, .075, .15, w, False)
    ps.append(spire((0, th + .012, tz), r * 1.35, .40, "plate", w, K.n(8, 6, 4)))
    ps += cross((0, th + .39, tz), .11, w, "iron", .009)
    return ps


def spider(b, lod, driver):
    P.K.lod, P.K.count = lod, 0
    ps = [sculpted(belly_field, (-.46, .46, -1.24), (.46, 1.38, .06), P.K.n(.03, .04, .05), P.K.n(900, 420, 200), b.w("belly"), belly_paint),
          sculpted(front_field, (-.34, .66, -.14), (.34, .98, .60), P.K.n(.022, .03, .04), P.K.n(800, 360, 160), b.w("body"), front_paint)]
    ps += head(b) + legs(b) + hanging(b) + cobwebs(b) + skull(b) + blanket(b) + opened(deck(b) + chapel(b))
    return ps + b.driver(driver, lod)
