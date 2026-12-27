"""The horse of men dressed from the kit: its painted body, mane and tail, caparison, golden chanfron, saddle.
Pieces carry weights on the horse's own bones (horse.Horse), not on the man's."""
import numpy as np
from common import shrink
from more import near
from .core import merge, unit

AXIS_A, AXIS_B = np.array((0, 1.99, 1.155)), np.array((0, 1.735, 1.315))  # down the middle of the head


def body(K, H):
    """The animal itself with its painting, mane and tail in locks, dark eyes."""
    m, (segs, w) = H.mesh(), H.weights()
    p = {"v": m["v"], "f": m["f"], "uv": m["raw"][m["f"]] if m["raw"].ndim == 2 else m["raw"], "tint": np.zeros(len(m["f"])), "smooth": 70}
    p["w"] = w(p["v"])
    top, lie = p["v"][:, 1] > 1.45, near(segs[:3], .06)
    p["w"][top] = lie(p["v"][top])
    if K.lod < 2:
        p = shrink(p, K.n(2300, 800))
        p["uv"] = K.fit_uv("horse", p["uv"])
        ps = [p]
    else:
        ps = far_body(K, H, p)
    if K.lod < 2:
        for sx in (-1, 1):
            ps.append(K.ball((sx * .098, 1.925, 1.215), .022, .019, .022, "black", 7, 4, w=H.w("head")))
    crest = np.array([(1.68, .42), (1.74, .55), (1.87, .69), (2.03, .87), (2.11, 1.03), (2.11, 1.13)])
    k, rng = K.n(11, 6, 3), np.random.default_rng(8)
    for i in range(k):  # mane: broad locks on the left of the neck
        t = i / (k - 1) * 4.6
        y, z = [np.interp(t, np.arange(6), crest[:, q]) for q in (0, 1)]
        long, back = .34 + rng.uniform(-.05, .05), rng.uniform(-.01, .05)
        path = [(-.02, y - .02, z), (.07, y + .005, z - .005), (.135, y - long * .45, z - back * .5), (.140, y - long, z - back * 1.6)]
        ps.append(K.tube(path, [.03, .055, .048, .004], "leather", K.n(6, 4, 3), w=lie, flat=.45, up=(1, 0, 0)))
    for i in range(K.n(7, 4, 2)):  # tail: a bunch of round strands
        x, z, q = .05 * np.sin(i * 2.4), .045 * np.cos(i * 2.4), .10 * (i % 3)
        path = [(x * .3, 1.58, -.88), (x, 1.55 + z, -1.04), (x * 1.6, 1.27, -1.13 + z), (x * 2.0, .90, -1.12 + z), (x * 1.7, .48 + q, -1.08 + z * 1.5)]
        ps.append(K.tube(path, np.array([.025, .045, .05, .036, .002]) * K.n(1, 1.3, 1.9), "leather", K.n(5, 4, 3), w=H.w("tail")))
    return ps


def far_body(K, H, p):
    """Far away: the barrel, neck and head reduced, the legs as four-sided posts down to the ground, which no reduction thins."""
    mid = p["v"][p["f"]].mean(1)
    top = mid[:, 1] > .92
    used, f = np.unique(p["f"][top], return_inverse=True)
    trunk = shrink({**p, "v": p["v"][used], "w": p["w"][used], "f": f.reshape(-1, 3), "uv": p["uv"][top], "tint": p["tint"][top]}, 170)
    trunk["uv"] = K.fit_uv("horse", trunk["uv"])
    ps, bones = [{**trunk, "keep": True}], H.weights()[1]
    coat = p["uv"].mean(1)
    for sx in (-1, 1):
        for path, radii in (([(.21, 1.15, .55), (.275, .50, .465), (.28, .17, .455), (.28, 0, .50)], (.12, .065, .055, .085)),
                            ([(.19, 1.20, -.55), (.225, .60, -.61), (.21, .20, -.55), (.21, 0, -.49)], (.14, .075, .055, .085))):
            leg = K.tube([(sx * x, y, z) for x, y, z in path], radii, "black", 4, w=bones, caps=(False, True))
            t = leg["v"][leg["f"]].mean(1)
            near_ = ((t[:, None] - mid[None]) ** 2).sum(2).argmin(1)  # each face takes the colour of the coat beside it
            leg["uv"] = K.fit_uv("horse", np.repeat(coat[near_][:, None], 3, 1))
            ps.append({**leg, "keep": True})
    return ps


def side_point(H, z, t, s, y0, off, tear=0.0):
    """On the flank: t 0 is the spine, 1 the hem; below the widest place the cloth hangs free. s: +1 left."""
    p = H.on(z, s * min(t / .62, 1) * 1.52, off)
    if t > .62:
        k = (t - .62) / .38
        p = p + (s * .045 * k, -(p[1] - y0) * k - tear * (t == 1), 0)
    return p


def barding(K, H, y0=.80, z0=-.86, z1=.40):
    """Caparison in the colour of the side over barrel and haunches, a lion and a sun on each flank, a golden hem."""
    flank = lambda z: .045 + .055 * np.clip((-.35 - z) / .4, 0, 1)  # the haunches swing as he runs
    nz, nt = K.n(15, 8, 4), K.n(9, 5, 3)
    body_w = H.w("body")
    zs = np.linspace(z0, z1, nz)
    ts = np.linspace(0, 1, nt)
    rows = [[side_point(H, z, abs(a), np.sign(a), y0 + .03 * np.sin(z * 17), flank(z) + .008 * np.sin(z * 23) * abs(a)) for a in np.concatenate([-ts[::-1], ts[1:]])] for z in zs]
    if K.lod == 2:  # so few rows cut into the body: stand further off it
        rows = [[q + np.array((np.sign(q[0]) * .06, .05 * (abs(q[0]) < .2), 0)) for q in r] for r in rows]
    ps = [K.cloth(rows, "wool", out=None, w=body_w)]
    if K.lod == 2:
        return [{**ps[0], "keep": True}]
    for q in (0, -1):
        ps.append(K.tube([r[q] for r in rows], .018, "gold", 4, w=body_w, caps=(False, False)))
    for z in (z0, z1):
        row = [side_point(H, z, abs(a), np.sign(a), y0 + .03 * np.sin(z * 17), flank(z) + .006) for a in np.concatenate([-ts[::-1], ts[1:]])]
        ps.append(K.tube(row, .016, "gold", 4, w=body_w, caps=(False, False)))
    for s in (-1, 1):
        for mat, za, zb, ta, tb in (("ramp_w", -.66, -.28, .46, .94), ("sun_w", -.04, .28, .50, .92)):
            n = K.n(6, 4)
            patch = [[side_point(H, z, t, s, y0, flank(z) + .02) for z in (np.linspace(za, zb, n) if s < 0 else np.linspace(zb, za, n))] for t in np.linspace(ta, tb, n)]
            ps.append(K.grid(patch, mat, closed=False, w=body_w, out=(s, .2, 0), fit=True))
    return ps


def neck_cover(K, H):
    """Cloth over the crest of the neck and three golden lames on it."""
    body_w = near([(H.i["body"], (0, 1.45, .45), (0, 1.62, .70), .17), (H.i["neck"], (0, 1.65, .72), (0, 1.95, 1.02), .12)], .06)
    path = np.array([(0, 1.42, .50), (0, 1.60, .70), (0, 1.77, .83), (0, 1.90, .97), (0, 1.97, 1.07)])
    n = K.n(11, 7, 4)

    def ring(c, d, r, a1=2.75):
        up = unit(np.cross(d, (1, 0, 0)))
        if up[1] < 0:
            up = -up
        a = np.linspace(-a1, a1, n)
        return c + np.outer(np.sin(a) * r, (1, 0, 0)) + np.outer(np.cos(a) * r * 1.18, up)
    rad = (.29, .235, .19, .162, .145)
    rows = [ring(path[i], unit(path[min(i + 1, 4)] - path[max(i - 1, 0)]), rad[i]) for i in range(5)]
    ps = [K.cloth(rows, "wool", out=(0, 1, 0), w=body_w)]
    if K.lod < 2:
        for i in (1, 2, 3):
            a, b = rows[i], rows[i] + (rows[i + 1] - rows[i]) * .62
            ps.append(K.cloth([a[2:-2] * (1, 1, 1) + (0, .022, -.008), b[2:-2] + (0, .014, 0)], "gold", out=(0, 1, 0), w=body_w))
    return ps


def breast(K, H):
    """Cloth of the side over the chest, hanging below it in a gold hem, a sun in the middle."""
    H.mesh()
    from mathutils import Vector
    body_w = H.w("body")
    xs = np.linspace(-.36, .36, K.n(9, 5, 3))

    def at(x, y, off=.025):
        hit = H.TREE.ray_cast(Vector((x * .8, max(y, 1.12), 2.0)), Vector((0, 0, -1)), 2.5)
        z = hit[0].z if hit[0] is not None else .62
        z = min(z, .84)
        return np.array((x, y, max(z, .66 - 1.1 * x * x) + off))
    ys = np.linspace(1.42, .84, K.n(7, 4, 3))
    rows = [[at(x * (.75 if i == 0 else 1), y - .04 * abs(np.sin(x * 13)) * (i == len(ys) - 1)) for x in xs] for i, y in enumerate(ys)]
    ps = [K.cloth(rows, "wool", out=(0, 0, 1), w=body_w)]
    if K.lod < 2:
        ps.append(K.tube(rows[-1], .020, "gold", 4, w=body_w, caps=(False, False)))
        ps.append(K.tube([r[0] for r in rows], .016, "gold", 4, w=body_w, caps=(False, False)))
        ps.append(K.tube([r[-1] for r in rows], .016, "gold", 4, w=body_w, caps=(False, False)))
        ps.append(K.grid([[at(x, y, .075) for x in np.linspace(-.15, .15, 4)] for y in np.linspace(1.25, .96, 4)], "sun_w", closed=False, w=body_w, out=(0, 0, 1), fit=True))
    return ps


def chanfron(K, H):
    """Golden plate down the face with a lion's mane of points round its top, a noseband."""
    H.mesh()
    from mathutils import Vector
    axis = unit(AXIS_B - AXIS_A)
    front = unit(np.cross((1, 0, 0), axis))
    if front[2] < 0:
        front = -front
    head = H.w("head")

    def on(t, a, off=.014):
        c = AXIS_A + axis * t
        d = front * np.cos(a) + np.array((1.0, 0, 0)) * np.sin(a)
        hit = H.TREE.ray_cast(Vector(c + d * .35), Vector(-d), .35)
        r = .35 - hit[3] if hit[0] is not None else .09
        return c + d * (min(r, .17) + off)
    ts, n = np.linspace(-.10, .31, K.n(8, 5, 3)), K.n(9, 5, 3)
    rows = [[on(t, a, .016 + .012 * (abs(a) < .1)) for a in np.linspace(-1.05, 1.05, n) * (1 - .45 * max(t, 0) / .31)] for t in ts]
    ps = [K.grid(rows, "gold", closed=False, w=head, out=tuple(front), smooth=35)]
    if K.lod < 2:
        for i in range(K.n(9, 7)):
            a = -1.9 + 3.8 * i / (K.n(9, 7) - 1)
            root = on(-.085, a * .8, .012)
            d = unit(front * np.cos(a) * .7 + np.array((np.sin(a), 0, 0)) - axis * .9)
            ps.append(K.tube([root, root + d * .08, root + d * .15 + (0, 0, -.02)], [.032, .022, .001], "gold", 4, w=head, flat=.45))
        for sx in (-1, 1):
            ps.append(K.ball(on(.06, sx * .95, .03), .032, .026, .032, "black", 6, 3, w=head))
            ps.append(K.tube([on(.02, sx * 1.0, .03), on(.06, sx * .8, .045), on(.10, sx * 1.05, .03)], [.008, .016, .006], "gold", 4, w=head))
        ps.append(K.tube([on(.27, a, .012) for a in np.linspace(-np.pi, np.pi, K.n(15, 9))], .016, "leather", 4, w=head, caps=(False, False)))
    return ps


def saddle(K, H, leather="leather"):
    body_w, head = H.w("body"), H.w("head")
    y = H.on(0, 0, 0)[1]
    ps = [K.tube([(0, y + .06, -.30), (0, y + .05, -.16), (0, y + .035, 0), (0, y + .055, .16), (0, y + .11, .26)], [.13, .17, .155, .12, .05], leather, K.n(9, 6, 4), w=body_w, flat=.38, up=(0, 1, 0))]
    if K.lod == 2:
        return ps
    ps += [K.tube([(-.18, y + .04, -.27), (-.10, y + .15, -.31), (0, y + .20, -.325), (.10, y + .15, -.31), (.18, y + .04, -.27)], .034, leather, 5, w=body_w),
           K.tube([(-.10, y + .04, .22), (0, y + .21, .27), (.10, y + .04, .22)], .028, "gold", 5, w=body_w)]
    breast = [H.on(.34, 1.15, .05, 1.22), H.on(.50, 1.35, .045, 1.22)]
    for sx in (-1, 1):
        m = np.array((sx, 1, 1))
        ps.append(K.tube([breast[0] * m, breast[1] * m, (.21 * sx, 1.19, .74), (0, 1.16, .86)], .024, leather, 4, w=body_w, flat=.5))
        rein = [(sx * .085, 1.665, 1.37), (sx * .18, 1.70, .95), (sx * .12, 1.88, .42)]
        ps.append(K.tube(rein, .011, leather, 3, w=near([(H.i["head"], (0, 1.66, 1.37), (0, 1.67, 1.2), .1), (H.i["neck"], (0, 1.70, 1.0), (0, 1.75, .7), .1), (H.i["body"], (0, 1.85, .45), (0, 1.86, .35), .1)], .05), caps=(False, False)))
        ps.append(K.tube([(sx * .083, 1.67, 1.37), (sx * .115, 1.86, 1.23), (sx * .095, 2.04, 1.10)], .013, leather, 3, w=head, caps=(False, False)))
    for sx in (-1, 1):  # stirrups under the rider's feet
        foot = np.array((sx * .42, 1.08, .19))
        ps.append(K.tube([(sx * .16, y + .02, .02), (sx * .40, y - .12, .10), foot + (0, .08, 0)], .016, leather, 4, w=body_w, flat=.4))
        ps.append(K.tube([foot + (0, .08, 0), foot + (0, 0, .07), foot + (0, -.035, 0), foot + (0, 0, -.07), foot + (0, .08, 0)], .012, "gold", 4, w=body_w, caps=(False, False)))
    return ps


def dressed(K, H, **k):
    return body(K, H) + barding(K, H, **k) + neck_cover(K, H) + breast(K, H) + chanfron(K, H) + saddle(K, H)
