"""The war elephant of men (H-U11) dressed from the kit: a plain grey body in large planes, a golden lion on the brow,
navy cloth with golden lions, ringed tusks and a small chapel on his back. Skeleton, deck and driver are the old ones
(giants.Elephant); sizes are those of the beast at a seventh. The deck stays free for the riders."""
import numpy as np
from common import shrink
from more import burning
from giants import around, elephant as old_elephant
from elephant import ElephantBody
from .core import unit
from .beast_pack import opened

SIDES = (("l", 1), ("r", -1))
# The fan of an ear, as ElephantBody.ear draws it: its root, the way out, the way it faces, and the rim by angle.
EAR_ROOT, EAR_OUT, EAR_SIDE = np.array((.155, 1.30, .66)), np.array((.80, 0, -.60)), np.array((.60, 0, .80))
EAR_ANGLE = [-3.2, -1.9, -1.55, -1.15, -.7, -.2, .3, .8, 1.3, 1.7, 3.2]
EAR_RIM = [.05, .20, .40, .47, .43, .42, .415, .36, .27, .18, .05]


def on(b, p, bone):
    p["w"] = b.w(bone)(p["v"])
    return p


def old_parts(v):
    """Which corners of the older body are its tusks and its ears: both are made anew here."""
    q = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    q = np.stack(q, 1)
    far = np.full(len(q), 9.0)
    line = np.array(ElephantBody.TUSK)
    for a, c in zip(line, line[1:]):
        t = np.clip((q - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
        far = np.minimum(far, np.linalg.norm(q - a - t[:, None] * (c - a), axis=1))
    out = (q - EAR_ROOT) @ EAR_OUT
    return (far < .066) & (q[:, 2] > .925), (np.abs(ElephantBody.ear(None, q)) < .02) & (out > .075)


def body(K, b):
    """The body of the older elephant (same shape, same weights) in one warm grey, darker below and under the cloth."""
    if not hasattr(b, "form"):  # as giants.elephant makes it
        old_elephant(b, 2, lambda lod: [])
    p = {a: v for a, v in b.form.levels()[K.lod].items() if a != "keep"}
    tusk, ear = old_parts(p["v"])
    stay = ~(tusk[p["f"]].all(1) | ear[p["f"]].all(1))
    p = {**p, **{k: p[k][stay] for k in ("f", "uv", "tint")}}
    p = shrink(p, K.n(3000, 950, 190))
    x, y, z = (p["v"][p["f"]][..., i] for i in range(3))
    t = p["v"][p["f"]]
    up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    up = (up / np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None])[:, 1:2]
    light = np.clip((y - .30) / .75, 0, 1) * .25 + .75
    light = light - .45 * np.clip((.22 - np.abs(x)) / .10, 0, 1) * np.clip((1.0 - y) / .2, 0, 1) * (z < .6)  # between the legs
    light = light - .35 * ((z > -.60) & (z < .24) & (y < .80) & (y > .35))  # under the hem of the cloth
    light = light - .30 * np.clip(-up, 0, 1)
    p["uv"] = K.fit_uv("hide", np.stack([np.clip(light, 0, 1), np.full(x.shape, .5)], -1))
    return {**p, "smooth": 28}


def ears(K, b):
    """Two ears of their own: a wide fan with a smooth rim, two-sided, its root in the head."""
    ps = []
    angles = np.linspace(-1.95, 2.55, K.n(14, 9, 6))
    for s in (1, -1):
        rows = []
        for part in (K.n((0, .34, .70, 1.0), (0, .55, 1.0), (0, 1.0))):
            row = []
            for a in angles:
                d = part * np.interp(a, EAR_ANGLE, EAR_RIM) * .98
                u, y = -.02 + np.cos(a) * d, -.10 + np.sin(a) * d
                wave = .045 * np.sin(a * 3.2 + .6) * np.clip(d / .4, 0, 1) ** 2 + .10 * np.clip(d - .20, 0, 1) - .05 * np.clip(-y - .1, 0, 1)
                q = EAR_ROOT + EAR_OUT * u + np.array((0, y, 0)) - EAR_SIDE * wave
                row.append(q * (s, 1, 1))
            rows.append(row[::s])
        p = K.cloth(rows, "hide", out=(.6 * s, 0, .8), w="spine_03", gap=.016, smooth=40)
        n_ = len(p["f"]) // 2
        light = np.where(np.arange(len(p["f"])) < n_, .86, .62)
        p["uv"] = K.fit_uv("hide", np.stack([np.repeat(light[:, None], 3, 1), np.full((len(p["f"]), 3), .5)], -1))
        out = (np.abs(p["v"][:, 0]) - EAR_ROOT[0]) * EAR_OUT[0] + (p["v"][:, 2] - EAR_ROOT[2]) * EAR_OUT[2]
        flap = np.clip((out - .03) / .14, 0, 1)[:, None]
        p["w"] = b.w("head")(p["v"]) * (1 - flap) + b.w("ear_" + ("l" if s > 0 else "r"))(p["v"]) * flap
        ps.append(p)
    return ps


def tusks(K, b):
    ps = []
    for s in (1, -1):
        pts = [np.array((s * x, y, z)) for x, y, z in ElephantBody.TUSK]
        radii = [.056, .052, .045, .036, .023, .004]
        line, r = (pts, radii) if K.lod < 2 else (pts[::2] + pts[-1:], radii[::2] + radii[-1:])
        p = on(b, K.tube(line, r, "ivory", K.n(8, 6, 3), w="spine_03"), "head")
        p["free"] = True  # one clean form: no baked blotches
        ps.append(p)
        if K.lod < 2:
            for i in (1, 3):
                d = unit(pts[i + 1] - pts[i - 1])
                ps.append(on(b, K.tube([pts[i] - d * .022, pts[i] + d * .022], [radii[i] + .010, radii[i] + .008], "gold", K.n(8, 6), w="spine_03"), "head"))
    return ps


def mask(K, b):
    """A lion's mask of gold on the brow, all hard planes: flat blades for a mane, slit eyes that glow orange."""
    at = np.array((0, 1.33, .945))
    ps = []
    ring = lambda pts, z: [(x, y, z) for x, y in pts]
    out = [(0, .165), (.095, .135), (.135, .045), (.115, -.055), (.070, -.135), (0, -.160), (-.070, -.135), (-.115, -.055), (-.135, .045), (-.095, .135)]
    v = np.array(ring(out, .0) + ring([(x * .62, y * .62) for x, y in out], .055) + [(0, .02, .080)], float) + at
    n = len(out)
    f = []
    for i in range(n):
        k = (i + 1) % n
        f += [(i, n + k, k), (i, n + i, n + k), (n + i, 2 * n, n + k)]
    ps.append(K.piece(v, f, "gold", w="spine_03", smooth=8))
    for s in (1, -1):
        m = np.array((s, 1, 1))
        if K.lod < 2:
            ps.append(K.tube([at + m * (.008, .030, .088), at + m * (.062, .072, .082), at + m * (.128, .082, .040)], [.014, .022, .004], "gold", 3, w="spine_03", smooth=8))  # brow
            for y, r in ((-.092, .046),):
                ps.append(K.ball(at + m * (.038, y, .078), r, r * .72, r * .8, "gold", 6, 4, w="spine_03", smooth=8))  # muzzle
            ps.append(K.tube([at + m * (.040, -.120, .098), at + m * (.036, -.175, .100)], [.012, .001], "white", 4, w="spine_03"))  # fang
        eye = np.array([(.030, .032, .090), (.060, .050, .092), (.098, .054, .072), (.062, .030, .090)]) * m + at
        q = K.piece(eye, [(0, 1, 2), (0, 2, 3)] if s < 0 else [(0, 2, 1), (0, 3, 2)], "flame", w="spine_03", smooth=8)
        ps.append(burning(q))
    ps.append(K.tube([at + (0, .045, .080), at + (0, -.040, .112), at + (0, -.072, .122)], [.016, .030, .038], "gold", 4, w="spine_03", smooth=8, up=(0, 0, 1)))  # nose
    if K.lod < 1:
        ps.append(K.ball(at + (0, -.070, .148), .024, .015, .012, "black", 6, 3, w="spine_03"))
        ps.append(K.ball(at + (0, -.138, .068), .062, .030, .030, "black", 8, 4, w="spine_03"))  # open mouth
        ps.append(K.ball(at + (0, -.178, .055), .050, .026, .032, "gold", 6, 4, w="spine_03", smooth=8))  # chin
    for row, (count, r0, r1, z, wide) in enumerate(((K.n(13, 9, 5), .135, .265, -.005, .046), (K.n(12, 0), .110, .215, .018, .034))):
        for i in range(count):
            a = 2 * np.pi * (i + .5 * row) / count
            d = np.array((np.sin(a), np.cos(a) * 1.12, 0))
            long = r1 * (1.0 + .16 * max(-np.cos(a), 0)) * (1 - .10 * (i % 2))
            ps.append(K.tube([at + d * r0 * .8 + (0, 0, z), at + d * (r0 + long) / 2 + (0, 0, z - .012), at + d * long + (0, 0, z - .045)], [wide * .8, wide, .001], "gold", 4, w="spine_03", flat=.24, up=(0, 0, 1), smooth=8))
    for p in ps:
        p["v"] = at + (p["v"] - at) * (1.13, 1.13, 1.06)
        on(b, p, "head")
    if K.lod < 2:
        ps += [on(b, K.ball((s * .152, 1.247, .866), .020, .020, .014, "black", 6, 4, w="spine_03"), "head") for s in (1, -1)]
    return ps


def side(b, z, s, y, off):
    """The point of the flank at height y; below the belly's widest place the flank goes on under it."""
    if not hasattr(b, "rings"):
        b.rings = {}
    key = (round(z, 3), off)
    if key not in b.rings:
        b.rings[key] = np.array([around(b, z, a, 1.04, off) for a in np.linspace(.15, 2.55, 25)])
    ring = b.rings[key]
    low = np.minimum.accumulate(ring[:, 1])
    q = np.array([np.interp(y, low[::-1], ring[::-1, i]) for i in range(3)])
    return q * (s, 1, 1)


def cloth_of(K, b, z0, z1, y0):
    """The blanket: over the back and down the flanks, lying on the body all the way, with gold hems."""
    zs = np.linspace(z0, z1, K.n(8, 5, 3))
    rows = []
    for i, z in enumerate(zs):
        hem = y0 + .018 * (-1) ** i
        top = [around(b, z, a, 1.04, .030) for a in np.linspace(-1.0, 1.0, K.n(7, 5, 3))]
        ys = np.linspace(top[-1][1], hem, K.n(5, 3, 2) + 1)[1:]
        rows.append([side(b, z, -1, y, .030) for y in ys[::-1]] + top + [side(b, z, 1, y, .030) for y in ys])
    rows = np.array(rows)
    p = K.cloth(rows, "wool", out=("axis", np.array([(0, 1.0, z) for z in zs])), w="body", gap=.008, smooth=60)
    ps = [{**p, "w": b.w("body")(p["v"])}]
    if K.lod < 2:
        for line in (rows[:, 0], rows[:, -1], rows[0], rows[-1]):
            out = line + (line - np.c_[np.zeros(len(line)), np.full(len(line), 1.0), line[:, 2]]) * .015
            ps.append(on(b, K.tube(out, .012, "gold", K.n(4, 3), w="spine_03", caps=(False, False)), "body"))
    return ps


def flank(K, b, s, z0, z1, y0, y1, mat):
    """An emblem lying on the blanket."""
    n = K.n(5, 4, 3)
    rows = [[side(b, z, s, y, .040) for z in (np.linspace(z1, z0, n) if s > 0 else np.linspace(z0, z1, n))] for y in np.linspace(y1, y0, n)]
    return on(b, K.cloth(rows, mat, "leather", out=(s, 0, 0), w="spine_03", gap=.006, fit=True), "body")


def saddle(K, b):
    """What carries the deck: a padded saddle on the blanket, wooden beams under the floor and two girths round the belly."""
    x, y, hz, cz = b.deck
    z0, z1 = cz - hz + .01, cz + hz - .01
    top = y - .085
    zs = np.linspace(z0, z1, K.n(6, 4, 2))
    rows = []
    for i, z in enumerate(zs):
        under = [around(b, z, a, 1.04, .040) for a in np.linspace(.95, -.95, K.n(7, 5, 3))]
        wide = .25 - (.02 if i in (0, len(zs) - 1) else 0)
        rows.append(under + [np.array((-wide, top, z)), np.array((0, top, z)), np.array((wide, top, z))])
    ps = [K.grid(rows, "leather", w="spine_03", smooth=40, out=("axis", np.array([(0, 1.36, z) for z in zs])), caps=(True, True))]
    for s in (-1, 1):
        ps.append(K.tube([(s * .255, top + .012, z0 - .03), (s * .255, top + .012, z1 + .03)], .030, "leather", 4, w="spine_03"))
    if K.lod < 2:
        for z in np.linspace(z0 + .02, z1 - .02, 3):
            ps.append(K.tube([(-x - .05, top + .035, z), (x + .05, top + .035, z)], .028, "leather", 4, w="spine_03"))
    ps = [on(b, p, "body") for p in ps]
    if K.lod < 1:
        for z in (-.49, .13):
            a = np.linspace(0, 2 * np.pi, K.n(21, 11))
            ps.append(on(b, K.tube([around(b, z, t, 1.02, .052) for t in a], .030, "leather", 4, w="spine_03", flat=.35, up=(0, 0, 1), caps=(False, False)), "body"))
    return ps


def plates(K, b):
    """Dark steel with a gold edge: a shield on the chest and two lames down the front of the trunk."""
    ps = []
    shield = [(0, -.17), (.14, -.05), (.17, .12), (0, .15), (-.17, .12), (-.14, -.05)]
    p = K.plate(shield, "dark", thick=.02, bulge=.05, curve=1.6, w="spine_03", rim="gold")
    p["v"] = p["v"] + (0, .84, .665)
    ps.append(on(b, p, "body"))
    line = np.array(ElephantBody.TRUNK, float)
    for (y0, y1, bone, wide) in ((1.06, .86, "t1", .095), (.83, .63, "t2", .078)):
        rows = []
        for t in np.linspace(y0, y1, K.n(3, 3, 2)):
            z = np.interp(t, line[::-1, 1], line[::-1, 2])
            r = np.interp(t, line[::-1, 1], np.array(ElephantBody.THICK)[::-1])
            rows.append([(np.sin(a) * (r + .022), t, z + np.cos(a) * (r + .022)) for a in np.linspace(-1.35, 1.35, K.n(5, 4, 3))])
        ps.append(on(b, K.cloth(rows, "dark", out=("axis", np.array([(0, t, np.interp(t, line[::-1, 1], line[::-1, 2])) for t in np.linspace(y0, y1, len(rows))])), w="spine_03", gap=.01, smooth=20), bone))
        if K.lod < 2:
            for row in (rows[0], rows[-1]):
                ps.append(on(b, K.tube(row, .010, "gold", K.n(4, 3), w="spine_03"), bone))
    return ps


def legs(K, b):
    """Plates of steel on the forelegs, rimmed with gold."""
    ps = []
    if K.lod == 2:
        return ps
    for n, s in SIDES:
        for bone, y0, y1, r0, r1, z in (("fu_" + n, .53, .72, .122, .140, .375), ("fl_" + n, .22, .50, .115, .128, .362)):
            c = np.array((s * .238, 0, z))
            a = np.linspace(-1.3, 2.1, K.n(8, 5)) * s  # front and outer side
            for y, h, rl, ru, mat in ((y0, y1 - y0, r0, r1, "steel"), (y0, .025, r0 + .008, r0 + .010, "gold"), (y1 - .025, .025, r1 + .007, r1 + .009, "gold")):
                rows = [[c + (np.sin(t) * rad, yy, np.cos(t) * rad) for t in np.sort(a)] for yy, rad in ((y + h, ru), (y, rl))]
                ps.append(on(b, K.cloth(rows, mat, "leather", out=None, w="spine_03", gap=.006), bone))
    return ps


def nails(K, b):
    ps = []
    if K.lod:
        return ps
    for n, s in SIDES:
        for x, zc, bone in ((.24, .365, "ff_" + n), (.22, -.41, "hf_" + n)):
            ps += [on(b, K.ball((s * (x + dx), .035, z), .026, .032, .018, "white", 6, 4, w="spine_03"), bone) for dx, z in ((-.066, zc + .100), (0, zc + .126), (.066, zc + .100))]
    return ps


def sun(K, c, r, face, n):
    """A sun of gold facing along z (face 1 or -1)."""
    c = np.asarray(c, float)
    a = np.linspace(0, 2 * np.pi, K.n(13, 9, 7))[:-1]
    v = np.array([c + (np.sin(t) * r, np.cos(t) * r, 0) for t in a] + [c + (0, 0, face * .03)])
    f = [((i + 1) % len(a), i, len(a)) if face > 0 else (i, (i + 1) % len(a), len(a)) for i in range(len(a))]
    ps = [K.piece(v, f, "gold", w="spine_03", smooth=20)]
    for i in range(n):
        t = 2 * np.pi * i / n
        d = np.array((np.sin(t), np.cos(t), 0))
        ps.append(K.tube([c + d * r * .9, c + d * r * (2.1 if i % 2 == 0 else 1.6)], [r * .22, .001], "gold", 4, w="spine_03", flat=.35, up=(0, 0, 1)))
    return ps


def chapel(K, b):
    """The deck with its rail, pinnacles and at the back a chapel wall of three pointed arches under a gable with the sun."""
    x, y, hz, cz = b.deck
    z0, z1 = cz - hz - .02, cz + hz + .02
    ps = [K.tube([(0, y - .055, z0), (0, y - .055, z1)], [x + .03, x + .03], "leather", 4, w="spine_03", flat=.12, up=(0, 1, 0), smooth=10)]
    stone = "stone"

    def post(px, pz, top, r, spire):
        out = [K.tube([(px, y - .08, pz), (px, top, pz)], [r, r * .9], stone, 4, w="spine_03", smooth=10),
               K.tube([(px, top, pz), (px, top + .025, pz), (px, top + spire, pz)], [r * 1.35, r * 1.2, .001], "slate", 4, w="spine_03", smooth=10)]
        if K.lod == 0:
            out.append(K.ball((px, top + spire, pz), .013, .013, .013, "gold", 6, 4, w="spine_03"))
        return out
    X = x + .015
    for s in (-1, 1):
        ps += post(s * X, z0, 1.86, .040, .20) + post(s * X, z1, 1.66, .032, .12)
        ps.append(K.tube([(s * X, y + .13, z0), (s * X, y + .13, z1)], [.014, .014], "gold", K.n(5, 4, 3), w="spine_03"))
        if K.lod < 2:
            ps += [K.tube([(s * X, y - .02, pz), (s * X, y + .13, pz)], [.012, .012], stone, 4, w="spine_03") for pz in np.linspace(z0, z1, K.n(6, 4))[1:-1]]
    for px in (-.115, .115) if K.lod < 1 else ():
        ps += post(px, z0, 1.84, .030, .14)
    for a, c in ((-X, -.115), (-.115, .115), (.115, X)) if K.lod < 2 else ():  # the arches
        m, w = (a + c) / 2, (c - a) / 2
        ps.append(K.tube([(a, 1.68, z0), (a + w * .30, 1.76, z0), (m, 1.83, z0), (c - w * .30, 1.76, z0), (c, 1.68, z0)], .024, stone, 4, w="spine_03", smooth=10))
        if K.lod < 2:
            ps.append(K.tube([(a, 1.82, z0), (c, 1.82, z0)], .026, stone, 4, w="spine_03", smooth=10))
    zm = z0 + .17

    def gable(z, face, sunned):
        g = np.array(((-.17, 1.86, z), (.17, 1.86, z), (0, 2.12, z)))
        v = np.vstack([g + (0, 0, .020), g - (0, 0, .020)])
        out = [K.piece(v, [(0, 1, 2), (3, 5, 4), (0, 2, 5), (0, 5, 3), (2, 1, 4), (2, 4, 5), (1, 0, 3), (1, 3, 4)], stone, w="spine_03", smooth=10)]
        if K.lod < 2:
            out.append(K.tube([g[0], g[2], g[1]], .016, "gold", 4, w="spine_03", smooth=10))
        return out + (sun(K, (0, 1.95, z + face * .030), .056, face, K.n(12, 0)) if sunned and (face > 0 or K.lod == 0) else [])
    ps += gable(z0, -1, True) + gable(zm, 1, True)
    for s in (-1, 1):  # side walls with a lancet window, the roof and the pointed arch of the front
        wall = [(z0, y - .02), (zm, y - .02), (zm, 1.80), (z0, 1.80)]
        a_ = np.array([(s * (X + .012), h, z) for z, h in wall])
        b_ = a_ - (s * .030, 0, 0)
        f = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (3, 2, 6), (3, 6, 7), (1, 5, 6), (1, 6, 2), (0, 3, 7), (0, 7, 4)]
        ps.append(K.piece(np.vstack([a_, b_]), [q if s < 0 else q[::-1] for q in f], stone, w="spine_03", smooth=8))
        mid = (z0 + zm) / 2
        win = np.array([(mid - .030, 1.56), (mid + .030, 1.56), (mid + .030, 1.67), (mid, 1.735), (mid - .030, 1.67)])
        v = np.array([(s * (X + .016), h, z) for z, h in win])
        f = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]
        ps.append(K.piece(v, [q[::-1] if s > 0 else q for q in f], "black", w="spine_03", smooth=8))
        roof = [[(s * (X + .045), 1.80, z), (s * X * .5, 1.99, z), (0, 2.10, z)] for z in (z0, zm)]
        ps.append(K.cloth(roof, "slate", out=(s, 1, 0), w="spine_03", gap=.012, smooth=10))
        ps.append(K.tube([(s * X, 1.66, zm), (s * X * .6, 1.80, zm), (0, 1.90, zm)], .022, stone, 4, w="spine_03", smooth=10))
    return [on(b, p, "body") for p in ps]


def banners(K, b):
    """A lion banner on each side wall of the chapel and a pennant at the back."""
    x, y, hz, cz = b.deck
    z = cz - hz - .02
    ps = []
    for s in (-1, 1):
        rows = [[(s * (x + .045), 1.77 - .34 * t - (.035 if t == 1 and j % 2 else 0), z + (.035 + .055 * j if s < 0 else .145 - .055 * j)) for j in range(3)] for t in np.linspace(0, 1, K.n(4, 3, 2))]
        ps.append(K.cloth(rows, "ramp_w", out=(s, 0, 0), w="spine_03", gap=.006, fit=True))
    if K.lod < 2:
        px = x + .015
        ps.append(K.cloth([[(px, 2.14, z), (px, 2.135, z - .10), (px, 2.12, z - .24)], [(px, 2.06, z), (px, 2.085, z - .10), (px, 2.115, z - .24)]], "wool", out=(1, 0, 0), w="spine_03", gap=.006))
        ps.append(K.tube([(px, 2.04, z), (px, 2.17, z)], .006, "gold", 4, w="spine_03"))
    return [on(b, p, "body") for p in ps]


def dressed(K, b, driver):
    ps = [body(K, b)] + ears(K, b) + tusks(K, b) + mask(K, b) + cloth_of(K, b, -.56, .20, .66) + opened(saddle(K, b), .7) + plates(K, b) + legs(K, b) + nails(K, b) + opened(chapel(K, b)) + opened(banners(K, b))
    if K.lod < 2:
        ps += [flank(K, b, s, -.34, -.02, .70, 1.10, "ramp_w") for s in (-1, 1)]
    return [{**p, "keep": True} for p in ps] + b.driver(driver, K.lod)
