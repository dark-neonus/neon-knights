"""Animal heads as finished parts: tools/blender/blender -b -t 4 --python-exit-code 1 -P assets_src/units/kit/heads/make.py -- [lion owl raven bear]
Each head is one sculpted form (distance field), painted where its texels lie in space, so nothing smears from any side.
Writes <name>.npz and <name>.png beside this file; kit/heads.py loads them. Metres, y up, +z front, +x the left side."""
import os, subprocess, sys
import numpy as np
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import common
from common import U, ell, cap, join, carve, mirrored, sculpt
from body import unwrap, carry

SIZE = 512
V = lambda *a: np.array(a, float)
rgb = lambda r, g, b: np.array((r, g, b)) / 255.0


def chain(p, pts, radii):
    """A tapering limb through the points."""
    d = [cap(p, a, b, ra, rb) for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:])]
    return np.minimum.reduce(d)


def cone(a, b, r, n=5):
    """A tooth or claw of its own: base at a, tip at b."""
    a, b = V(*a), V(*b)
    d = (b - a) / np.linalg.norm(b - a)
    e = np.cross(d, (1, 0, 0) if abs(d[0]) < .9 else (0, 1, 0)); e /= np.linalg.norm(e)
    k = np.cross(d, e)
    t = np.arange(n) * 2 * np.pi / n
    v = np.vstack([a + r * (np.cos(t)[:, None] * e + np.sin(t)[:, None] * k), b[None]])
    return v, np.array([[i, (i + 1) % n, n] for i in range(n)])


def noise(p, freq, seed=0):
    """Smooth noise at points in space, 0..1."""
    q = p * freq
    i = np.floor(q).astype(np.int64)
    f = q - i; f = f * f * (3 - 2 * f)
    def h(o):
        n = (i[:, 0] + o[0]) * 374761393 + (i[:, 1] + o[1]) * 668265263 + (i[:, 2] + o[2]) * 2147483647 + seed * 1442695
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xffff) / 0xffff
    out = 0
    for o in np.ndindex(2, 2, 2):
        w = np.prod(np.where(np.array(o), f, 1 - f), 1)
        out = out + w * h(o)
    return out


def mix(c, col, a):
    a = np.clip(a, 0, 1)
    return c + (np.asarray(col) - c) * a[:, None]


def soft(d, edge=.003):
    """1 inside the field d, 0 outside, with a soft border."""
    return np.clip(.5 - d / edge, 0, 1)


def strokes(c, p, centre, freq, amount, seed=3):
    """Fur: streaks that run away from the centre."""
    r = p - V(*centre)
    n = np.linalg.norm(r, axis=1, keepdims=True)
    q = r / np.maximum(n, 1e-6) * freq + n * freq * .12
    k = noise(q, 1.0, seed) - .5
    k = np.round(k * 5) / 5  # a few tones, as painted
    return c * (1 + amount * k)[:, None]


# --- lion ----------------------------------------------------------------------------------------------------------------------
def lion_locks():
    out = []
    for j, (z, r0, length, count, thick) in enumerate(((.030, .100, .085, 12, .030), (-.030, .128, .100, 13, .034), (-.085, .112, .120, 10, .036))):
        for i in range(count):
            a = 2 * np.pi * (i + .5 * (j % 2) + .25) / count  # 0 = top
            d = V(np.sin(a), np.cos(a), 0)
            if j == 0 and d[1] < -.80:
                continue  # the open mouth stays free
            turn = V(np.cos(a), -np.sin(a), 0) * .018 * np.sign(d[0])  # the locks sweep down at both sides
            long = length * (1 + .45 * max(-d[1], 0) + .15 * (i % 2)) * (.6 if j == 0 and abs(abs(np.arctan2(d[0], d[1])) - .72) < .35 else 1)
            pts = [d * r0 * .70 + (0, -.01, z + .015), d * (r0 + long * .38) + turn + (0, -long * .12, z - .030), d * (r0 + long * .55) + turn * 2.2 + (0, -long * .55, z - .075)]
            out.append((pts, (thick, thick * .75, .006)))
    return out


LOCKS = lion_locks()
FANGS = [((s * .024, -.042, .141), (s * .022, -.084, .144), .0085) for s in (-1, 1)] + [((s * .021, -.116, .124), (s * .021, -.086, .131), .0068) for s in (-1, 1)]


def lion_mouth(p):
    return ell(p, (0, -.078, .150), (.042, .036, .072))


def lion_short(p):
    """Field space of the lion: everything before the eyes is drawn in, so the muzzle is short and deep."""
    z = p[..., 2]
    return np.stack([p[..., 0], p[..., 1], np.where(z > .08, .08 + (z - .08) * 1.32, z)], -1)


def lion(p):
    p = lion_short(p)
    q = mirrored(p)
    d = ell(q, (0, .012, .000), (.100, .098, .095))
    d = join(.022, d, chain(q, [(.008, .040, .100), (.050, .058, .088), (.090, .036, .060)], [.020, .027, .015]))  # brow
    d = join(.020, d, cap(q, (0, -.006, .070), (0, -.018, .148), .052, .038), ell(q, (.062, -.020, .062), (.046, .044, .046)))
    d = join(.010, d, cap(q, (0, .040, .092), (0, .010, .166), .022, .020))  # bridge
    d = join(.008, d, ell(q, (.026, -.030, .158), (.033, .029, .028)), ell(q, (0, .004, .178), (.027, .017, .017)))
    d = join(.018, d, cap(q, (.034, -.066, .030), (.016, -.128, .128), .030, .020), ell(q, (0, -.130, .132), (.033, .020, .028)))  # lower jaw
    d = join(.012, d, ell(q, (.024, -.036, .140), (.040, .042, .040)), ell(q, (0, -.137, .112), (.042, .030, .044)))  # square pads, chin
    for k, wy in enumerate((.050, .036, .022)):  # wrinkles of the snarl
        d = carve(.003, d, chain(q, [(0, wy - .006, .150 + .006 * k), (.030, wy + .004, .128)], [.0040, .0030]))
    d = carve(.008, d, lion_mouth(q))
    d = carve(.008, d, ell(q, (.043, .030, .106), (.021, .013, .018)))
    d = join(.003, d, ell(q, (.041, .029, .089), (.015, .012, .013)))
    d = join(.030, d, ell(p, (0, -.020, -.070), (.140, .158, .095)), chain(p, [(0, -.11, -.02), (0, -.19, -.05)], [.070, .022]))
    ear = carve(.006, ell(q, (.112, .098, .010), (.032, .034, .019)), ell(q, (.112, .098, .032), (.019, .021, .015)))
    for pts, radii in LOCKS:
        d = join(.011, d, chain(p, pts, radii))
    return join(.008, d, ear)


def lion_paint(p, n):
    p = lion_short(p)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    tan, cream, dark, mid = rgb(184, 146, 99), rgb(218, 198, 160), rgb(80, 54, 34), rgb(146, 108, 68)
    # mane: golden beside the face, dark brown outside and behind
    r = np.hypot(x, y + .01)
    k = np.clip((r - .115) / .075 + np.clip((-z - .02) / .10, 0, 1) * .5, 0, 1)
    c = mix(np.tile(mid * 1.12, (len(p), 1)), dark, k)
    c = strokes(c, p, (0, 0, -.02), 16, .55)
    for i, (pts, radii) in enumerate(LOCKS):  # every lock its own tone
        on = soft(chain(p, pts, radii) - .004, .006)
        t = np.clip(np.linalg.norm(p - pts[0], axis=1) / np.linalg.norm(np.asarray(pts[2]) - pts[0]), 0, 1)
        c = mix(c, c * (.80 if i % 3 == 0 else 1.22 if i % 3 == 1 else 1.0), on * .7)
        c = c * (1 - on * (.42 * (1 - t) ** 1.5 - .14 * t))[:, None]  # dark at the root, sandy at the tip
    face = soft(ell(p, (0, -.022, .085), (.100, .112, .100)), .030) * soft(-(z - .030), .02)
    f = strokes(np.tile(tan, (len(p), 1)), p, (0, 0, .05), 26, .20, 9)
    f = mix(f, mid, soft(cap(p, (0, .085, .080), (0, .012, .172), .026, .014), .016))  # darker stripe down the nose
    f = mix(f, cream, soft(ell(q, (.030, -.040, .160), (.040, .030, .045)), .012))  # whisker pads
    f = mix(f, cream, soft(ell(p, (0, -.130, .120), (.050, .030, .060)), .010))  # chin
    f = mix(f, cream * 1.03, soft(ell(q, (.042, .012, .104), (.022, .008, .022)), .006) * .8)  # under the eyes
    c = mix(c, f, face)
    for k, wy in enumerate((.050, .036, .022)):
        c = mix(c, dark, soft(chain(q, [(0, wy - .006, .150 + .006 * k), (.030, wy + .004, .128)], [.0030, .0015]) - .002, .003) * .75)
    ear = soft(ell(q, (.112, .098, .010), (.036, .038, .023)), .006)
    c = mix(c, tan * .9, ear)
    c = mix(c, rgb(80, 45, 32), soft(ell(q, (.112, .098, .028), (.020, .022, .019)), .006))
    # nose, lips, mouth, whisker dots
    c = mix(c, rgb(48, 26, 20), soft(ell(q, (0, .006, .184), (.027, .016, .020)), .003))
    c = mix(c, rgb(48, 26, 20), soft(cap(q, (0, -.004, .192), (0, -.034, .186), .0035, .0035), .002))
    m = lion_mouth(q)
    c = mix(c, rgb(38, 20, 16), soft(m - .013, .003))  # lips
    c = mix(c, rgb(104, 28, 24), soft(m - .006, .002))
    c = mix(c, rgb(40, 8, 8), soft(m + .012, .010) * soft(z - .12, .03))  # throat
    c = mix(c, rgb(150, 76, 70), soft(ell(p, (0, -.108, .110), (.024, .014, .048)), .004) * soft(m - .010, .003))  # tongue
    for sx in (.020, .032, .043):
        for sy in (-.026, -.038):
            c = mix(c, rgb(90, 58, 36), soft(np.linalg.norm(q - (sx, sy, .183 - (sx - .02) * .5), axis=1) - .003, .002))
    # eyes: dark rim, amber, black pupil, seen from the front
    ex, ey = np.abs(x) - .041, y - .029 - (np.abs(x) - .041) * .28
    front = soft(ell(q, (.042, .029, .095), (.028, .024, .030)), .004)
    e = np.hypot(ex / 1.55, ey)
    c = mix(c, rgb(34, 16, 10), soft(e - .0145, .0015) * front)
    c = mix(c, rgb(214, 170, 72), soft(e - .0105, .0012) * front)
    c = mix(c, rgb(16, 8, 6), soft(np.hypot(ex, ey) - .0046, .001) * front)
    c = mix(c, rgb(255, 244, 214), soft(np.hypot(ex + .003, ey - .003) - .0016, .001) * front)
    c = mix(c, dark, soft(chain(q, [(.014, .040, .112), (.040, .050, .108), (.070, .044, .088)], [.004, .008, .003]) - .002, .006) * .75)  # frowning brow
    for a, b, w in FANGS:
        a, b = lion_short(V(*a)), lion_short(V(*b))
        c = mix(c, rgb(232, 222, 194), soft(cap(p, a, b, w, .0005) - .0015, .0015))
    return c


# --- owl: a mask-head over the man's own head ----------------------------------------------------------------------------------
def onto(fn, origin, d, far=.35):
    """Where a ray from inside leaves the form."""
    a, b = 0.0, far
    for _ in range(24):
        m = (a + b) / 2
        a, b = (m, b) if fn((V(*origin) + V(*d) * m)[None, None])[0, 0] < 0 else (a, m)
    return V(*origin) + V(*d) * a


def owl_base(p):
    """The head without feathers: flat face in front, round crown, a nape that widens onto neck and shoulders."""
    q = mirrored(p)
    d = join(.035, ell(q, (0, .012, -.008), (.122, .142, .122)), ell(q, (0, .048, -.012), (.128, .108, .120)))
    nape = chain((p - (0, 0, -.035)) * (1, 1, 1.22) + (0, 0, -.035), [(0, .000, -.035), (0, -.095, -.038), (0, -.180, -.045)], [.116, .134, .172])
    d = join(.040, d, np.maximum(nape, -(p[..., 1] + .196)))
    d = carve(.014, d, .112 - p[..., 2])  # the face is a flat disc
    return carve(.010, d, ell(q, (.052, .000, .150), (.060, .068, .048)))  # two shallow dishes with a ridge about them


def owl_feathers():
    """A few big feathers that hang over one another: nape, back and breast."""
    out = []
    for j, (y, step, length, r, open_) in enumerate(((.075, 26, .085, .017, 1.45), (.000, 24, .095, .019, 1.30), (-.075, 30, .095, .020, 1.10), (-.135, 30, .095, .022, .80))):
        a = np.radians(np.arange(step * (j % 2) / 2, 360, step))
        for t in a[np.cos(a) < np.cos(open_) + 1e-6] if open_ else a:
            d = V(np.sin(t), 0, np.cos(t))
            top = onto(owl_base, (0, y, -.020), d)
            low = onto(owl_base, (0, max(y - length * .65, -.180), -.020), d)  # never from below the form
            out.append(([top - d * .012, low + d * .006, low + d * .014 + (0, -length * .40, 0)], (r * .7, r * .8, .003)))
    return out


FEATHERS = owl_feathers()
# ear tufts grow out of the brow line
BROW = [(.004, .034, .108), (.050, .074, .110), (.102, .098, .082)]
TUFTS = [([(.078, .076, .080), (.128, .142, .044), (.162, .226, .010)], (.036, .024, .002))]
EYE = (.050, .010)
BEAK_O = ([(0, .016, .100), (0, .000, .140), (0, -.030, .158), (0, -.062, .136)], (.020, .024, .017, .002))
NARES = ((.012, .008, .136), (.008, -.012, .160), .009, .006)


def owl_beak(p):
    return chain(p * (1.3, 1, 1), *BEAK_O)


def owl(p):
    core = ell(p, (0, -.008, .008), (.108, .146, .128))
    p = p - (0, 0, .020)
    q = mirrored(p)
    d = owl_base(p)
    for pts, radii in FEATHERS:
        d = join(.006, d, chain(p, pts, radii))
    d = join(.012, d, chain(q, BROW, [.008, .014, .015]))
    for pts, radii in TUFTS:
        d = join(.010, d, chain(q, pts, radii))
    d = carve(.006, d, ell(q, (EYE[0], EYE[1], .112), (.033, .032, .020)))  # sockets
    d = join(.002, d, ell(q, (EYE[0], EYE[1], .090), (.029, .029, .014)))  # round balls that look forward
    d = join(.006, d, owl_beak(p), cap(q, *NARES))  # beak and the ridge of its nostrils
    return join(.02, d, core)


def scales(p, w, h, seed):
    """Small feathers in rows round the head: (tone of each, light along its lower edge, dark shaft)."""
    a = np.arctan2(p[:, 0], p[:, 2] + .02) * .125
    jitter = noise(p, 60, seed) - .5
    v = -p[:, 1] / h + jitter * .5
    row = np.floor(v + np.abs(((a / w) % 1) - .5) * .9)
    u = a / w + .5 * (row % 2)
    fu, fv = (u % 1) - .5, (v + np.abs(((a / w) % 1) - .5) * .9) - row
    tone = noise(np.c_[np.floor(u) * 7.31, row * 3.17, np.zeros(len(p))], 1.0, seed + 1) - .5
    return tone, np.clip((fv - .62) * 4, 0, 1), np.clip((.10 - np.abs(fu)) * 12, 0, 1) * np.clip((fv - .2) * 3, 0, 1)


def owl_paint(p, n):
    p = p - (0, 0, .020)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    brown, dark, gold, cream, white = rgb(122, 86, 52), rgb(66, 43, 26), rgb(178, 134, 76), rgb(212, 194, 156), rgb(232, 222, 194)
    small = np.clip((y - .0) / .08, 0, 1)
    tone, edge, shaft = scales(p, .027, .024, 3)
    c = np.tile(brown, (len(p), 1)) * (1 + .55 * np.round(tone * 4) / 4)[:, None]
    c = mix(c, gold * 1.1, edge * .7)
    c = mix(c, dark, shaft * .8)
    c = mix(c, white, np.clip((noise(p, 90, 5) - .70) * 9, 0, 1) * soft(-(y - .06), .03) * .8)  # pale flecks of the crown
    breast = soft(y + .060, .03) * soft(-(z - .03), .04) * soft(np.abs(x) - .10, .06)
    t2, e2, s2 = scales(p * (1, 1, .2), .030, .030, 9)
    c = mix(c, mix(np.tile(cream, (len(p), 1)) * (1 + .08 * np.round(t2 * 4) / 4)[:, None], gold, np.maximum(s2 * .6, e2 * .7)), breast)
    for i, (pts, radii) in enumerate(FEATHERS):  # each big feather: light tip, dark quill
        on = soft(chain(p, pts, radii) - .0025, .004)
        a, b = pts[1], pts[2]
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)) + .5, 0, 1.5)
        col = mix(c * (.80 if i % 2 else 1.14), gold * 1.15, np.clip((t - .85) * 2.2, 0, 1))
        col = mix(col, dark, soft(chain(p, pts, (.004, .004, .001)) - np.array(radii[1]) + .001, .004) * .6)
        c = c + (col - c) * on[:, None]
    # face: two discs of fine rays that meet in a heart, a speckled rim, small feathers in rings round the eyes
    r = np.hypot((np.abs(x) - .052) / 1.02, (y + .002) / 1.08)
    front = soft(-(z - .072), .012)
    ang = np.arctan2(y - EYE[1], np.abs(x) - EYE[0])
    rays = noise(np.c_[ang * 13, r * 26, np.zeros(len(p))], 1.0, 4) - .5
    disc = mix(np.tile(white * 1.05, (len(p), 1)), rgb(196, 166, 120), np.clip((r - .040) / .040, 0, 1)) * (1 + .40 * np.round(rays * 4) / 4)[:, None]
    re = np.hypot(np.abs(x) - EYE[0], y - EYE[1])
    for k, rr in enumerate((.037, .049, .062)):
        sc = np.abs(np.sin(ang * (8 + 2 * k) + k * 1.7 + 2.5 * noise(p, 55, 12)))
        disc = mix(disc, rgb(150, 112, 74), soft(np.abs(re - rr - .006 * sc) - .0022, .003) * (.55 - .12 * k))
    wobble = .002 * (noise(p, 75, 14) - .5) * 2
    inside = soft(r + wobble - .072, .006) * front * soft(-(y + .082), .02)
    c = mix(c, disc * .86, inside)
    rim = soft(np.abs(r + wobble - .079) - .0085, .004) * front * soft(-(y + .090), .02)
    c = mix(c, dark * (1 + .5 * np.clip((noise(p, 130, 15) - .6) * 6, 0, 1))[:, None], rim)
    c = mix(c, brown, soft(np.abs(x) - .007 - np.clip(y - .01, 0, 1) * .25, .006) * soft(-(y - .012), .006) * front)  # dark wedge from the crown to the beak
    c = mix(c, white * 1.04, soft(chain(q, [(.012, .046, .120), (.052, .078, .118), (.104, .104, .088)], [.004, .008, .004]) - .001, .005))  # pale brows
    c = mix(c, dark, soft(chain(q, [(.008, .032, .122), (.046, .058, .122), (.096, .082, .100)], [.003, .005, .002]) - .001, .004))  # their dark underside
    for i, (pts, radii) in enumerate(TUFTS):
        on = soft(chain(q, pts, radii) - .003, .005) * soft(-(y - .092), .02)
        t = np.clip((y - .09) / .13, 0, 1)
        c = mix(c, mix(np.tile(dark, (len(p), 1)), gold, np.clip((noise(p * (1, .25, 1), 190, 21 + i) - .52) * 6, 0, 1)), on)
        c = mix(c, cream, on * soft(chain(q, [np.asarray(v) + (-.009, -.003, .014) for v in pts], (.010, .008, .001)) - .002, .004) * (1 - t * .5))
    # stern amber eyes: a soft dark surround, the lid's shadow slanting over the top of the iris
    e = np.hypot(np.abs(x) - EYE[0], y - EYE[1])
    eye = soft(-(z - .080), .006)
    c = mix(c, rgb(46, 29, 17), soft(e - .0240, .011) * eye * .85)
    c = mix(c, rgb(34, 21, 12), soft(e - .0196, .002) * eye)
    c = mix(c, rgb(168, 96, 16), soft(e - .0176, .0012) * eye)
    c = mix(c, rgb(198, 128, 26), soft(e - .0134, .003) * eye)
    c = mix(c, rgb(12, 8, 6), soft(e - .0084, .0012) * eye)
    c = mix(c, rgb(236, 216, 176), soft(np.hypot(x - np.sign(x) * EYE[0] + .0045, y - EYE[1] - .0005) - .0023, .0012) * eye)
    lid = y - (EYE[1] + .0062 + (np.abs(x) - EYE[0]) * .42)  # down to the middle
    c = mix(c, rgb(40, 25, 15), soft(-lid, .0035) * soft(e - .0225, .006) * eye)
    c = mix(c, rgb(22, 13, 8), soft(np.abs(lid) - .0018, .0012) * soft(e - .0205, .003) * eye)
    beak = soft(np.minimum(owl_beak(p), cap(q, *NARES)) - .0025, .003)
    c = mix(c, mix(np.tile(rgb(128, 112, 88), (len(p), 1)), rgb(40, 33, 28), np.clip((-y - .004) / .058, 0, 1)), beak)
    c = mix(c, rgb(34, 26, 20), soft(np.linalg.norm(q - (.0115, -.002, .160), axis=1) - .0042, .0015))
    c = mix(c, rgb(176, 158, 124), soft(cap(p, (0, .004, .154), (0, -.044, .172), .002, .0015) - .001, .002))
    return c


# --- raven hood ------------------------------------------------------------------------------------------------------------------
BEAK = ([(0, .146, .060), (0, .152, .148), (0, .122, .226), (0, .066, .256)], (.050, .032, .018, .002))
PLUMES = [([(-.128, .092, .012), (-.172, .138, -.070), (-.178, .155, -.210)], (.022, .028, .003)),
          ([(-.138, .064, .006), (-.184, .078, -.092), (-.194, .060, -.250)], (.023, .030, .003)),
          ([(-.138, .038, -.004), (-.178, .014, -.088), (-.182, -.032, -.202)], (.019, .025, .003))]
FOLD = [(.052, .212, .030), (.102, .160, -.085), (.085, .060, -.165)]


def raven_opening(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    k = np.sqrt((x / .094) ** 2 + ((y + .030) / .130) ** 2)
    return np.maximum((k - 1) * .094, .020 - z)


def beak_field(p):
    narrow = p * (1.35, 1, 1)
    return chain(narrow, *BEAK)


def raven(p):
    q = mirrored(p)
    d = join(.045, ell(q, (0, .045, -.028), (.138, .166, .148)), cap(q, (0, .095, -.110), (0, .045, -.188), .062, .014))  # round crown, the slack of the hood behind
    cowl = chain(p, [(0, -.060, -.030), (0, -.140, -.030)], [.118, .150])
    d = join(.030, d, np.maximum(cowl, -(p[..., 1] + .170)))
    d = join(.022, d, ell(q, (0, .140, .058), (.062, .046, .066)), beak_field(p))  # the raven's skull and beak, one form with the cloth
    for pts, radii in PLUMES:
        d = join(.005, d, chain(p, pts, radii))
    d = carve(.016, d, chain(q, FOLD, [.007, .012, .006]))  # soft fold of the cloth
    # the man: his head with ears and hair, the neck, and the opening in front of his face
    d = carve(.004, d, join(.02, ell(q, (0, .000, -.008), (.112, .132, .128)), cap(q, (0, -.070, -.028), (0, -.240, -.030), .092, .136)))
    return carve(.005, d, raven_opening(p))


def raven_paint(p, n):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    cloth, deep, bone, goldc = rgb(128, 134, 150), rgb(92, 96, 110), rgb(166, 156, 132), rgb(166, 130, 66)  # cloth: the shader dyes it
    fold = noise(p * (1, .35, 1), 30, 2) - .5
    c = np.tile(cloth, (len(p), 1)) * (1 + .26 * fold)[:, None] * (1 + .08 * (noise(p, 260, 6) - .5))[:, None]
    c = mix(c, deep, soft(y + .09, .06) * .6)
    c = mix(c, deep * .8, soft(chain(q, FOLD, [.004, .009, .003]) - .004, .012))
    c = mix(c, cloth * 1.18, soft(chain(q, [np.asarray(v) + (.014, .006, .012) for v in FOLD], [.004, .008, .003]) - .004, .012))
    dye = np.ones(len(p))
    # inside of the hood: deep shadow
    inner = soft(ell(p, (0, .000, -.008), (.119, .139, .135)), .004) * soft(-(z + .2), .01)
    inner = np.maximum(inner, soft(cap(p, (0, -.07, -.028), (0, -.24, -.03), .099, .144), .004))
    c = mix(c, rgb(12, 14, 22), inner)
    # gold trim round the opening and at the lower edge
    open_k = np.sqrt((x / .094) ** 2 + ((y + .030) / .130) ** 2)
    ring = np.abs(open_k - 1.090) * .094
    front = soft(-(z - .045), .006) * (1 - inner)
    low = (1 - inner) * soft(y + .12, .01)
    edge = np.maximum(soft(ring - .0095, .0015) * front, soft(np.abs(y + .152) - .0100, .0015) * low)
    trim = np.maximum(soft(ring - .0062, .0015) * front, soft(np.abs(y + .152) - .0065, .0015) * low)
    c = mix(c, rgb(34, 28, 22), edge)
    c = mix(c, goldc * (.92 + .16 * noise(p, 90, 3))[:, None], trim)
    dye *= (1 - edge) * (1 - inner)
    # beak of old bone, darker towards the tip, with its mouth line and nostrils
    b = soft(np.minimum(beak_field(p), ell(q, (0, .140, .058), (.062, .046, .066))) - .004, .003) * soft(-(z - .040), .01) * (1 - inner)
    bc = mix(np.tile(bone, (len(p), 1)), rgb(70, 62, 52), np.clip((z - .150) / .075, 0, 1)) * (1 + .22 * np.round((noise(p * (1, 1, .3), 130, 9) - .5) * 4) / 4)[:, None]
    bc = mix(bc, rgb(52, 44, 36), soft(chain(q, [(.046, .124, .095), (.024, .130, .160), (.013, .102, .226), (0, .078, .253)], [.003, .003, .0025, .002]) - .001, .003))
    bc = mix(bc, rgb(30, 24, 20), soft(np.linalg.norm(q - (.017, .158, .163), axis=1) - .008, .002))
    c = mix(c, bc, b)
    dye *= 1 - b
    e = np.linalg.norm(q - (.055, .150, .092), axis=1)  # the eyes of the skull, painted only
    c = mix(c, rgb(64, 56, 46), soft(e - .018, .003))
    c = mix(c, rgb(12, 12, 16), soft(e - .012, .002))
    c = mix(c, rgb(210, 216, 228), soft(np.linalg.norm(q - (.056, .155, .098), axis=1) - .0035, .002))
    dye *= 1 - soft(e - .018, .003)
    for i, (pts, radii) in enumerate(PLUMES):
        on = soft(chain(p, pts, radii) - .003, .004)
        t = np.clip((-z + .02) / .25, 0, 1)
        col = mix(np.tile(rgb(228, 226, 216), (len(p), 1)), rgb(62, 64, 72), np.clip(np.sin(t * 19 + i * 2) * 1.5, 0, 1) * .6 + np.clip((t - .72) * 5, 0, 1))
        c = mix(c, col, on)
        dye *= 1 - on
    return c, dye


# --- bear --------------------------------------------------------------------------------------------------------------------------
def bear_ruff():
    out = []
    for j, (y, z, rx, rz, length, count) in enumerate(((.060, .010, .122, .100, .070, 11), (.010, -.010, .128, .112, .085, 12), (-.050, .000, .124, .112, .095, 14))):
        for i in range(count):
            open_ = 1.05 if j < 2 else 0.0  # the lowest ring closes the neck under the chin
            a = open_ + (2 * np.pi - 2 * open_) * (i + .5) / count
            d = V(np.sin(a), 0, np.cos(a))
            base = d * (rx, 0, rz) * .88 + (0, y, z)
            out.append(([base, base + d * .028 + (0, -length * .45, 0), base + d * .034 + (0, -length, 0)], (.028, .020, .003)))
    return out


RUFF = bear_ruff()


def bear_short(p):
    """Field space of the bear: the muzzle drawn in by a third, broader and higher."""
    w = np.clip((p[..., 2] - .09) / .09, 0, 1)
    z = p[..., 2]
    return np.stack([p[..., 0] / (1 + .22 * w), .062 + (p[..., 1] - .062) / (1 + .20 * w), np.where(z > .13, .13 + (z - .13) * 1.5, z)], -1)


def bear(p):
    p = bear_short(p)
    q = mirrored(p)
    d = join(.035, cap(q, (0, -.040, -.015), (0, .085, .025), .132, .118), ell(q, (0, .112, .040), (.134, .112, .122)))
    d = join(.030, d, ell(q, (.074, .072, .075), (.070, .068, .064)))  # cheeks
    d = join(.040, d, ell(q, (0, .150, .078), (.088, .082, .080)))  # round forehead
    d = join(.022, d, cap(q, (0, .072, .130), (0, .050, .252), .064, .043))
    d = join(.015, d, cap(q, (0, .122, .140), (0, .078, .255), .032, .022))  # bridge
    d = join(.018, d, cap(q, (0, .020, .105), (0, .012, .222), .046, .026))  # jaw
    d = carve(.004, d, chain(q, [(0, .033, .285), (.030, .030, .245), (.052, .038, .185)], [.006, .006, .004]))
    d = join(.006, d, ell(q, (0, .072, .288), (.035, .027, .023)))
    d = join(.020, d, chain(q, [(.008, .148, .152), (.055, .156, .145), (.096, .140, .115)], [.018, .024, .014]))  # brow
    d = carve(.007, d, ell(q, (.054, .122, .178), (.020, .015, .018)))
    d = join(.003, d, ell(q, (.052, .121, .158), (.013, .012, .012)))
    for pts, radii in RUFF:
        d = join(.012, d, chain(p, pts, radii))
    ear = carve(.008, ell(q, (.108, .214, .004), (.049, .050, .027)), ell(q, (.108, .214, .032), (.029, .031, .018)))
    return join(.014, d, ear)


def bear_paint(p, n):
    p = bear_short(p)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    brown, dark, light, muzzle = rgb(104, 66, 40), rgb(62, 38, 24), rgb(140, 94, 56), rgb(158, 116, 76)
    c = strokes(np.tile(brown, (len(p), 1)), p, (0, .08, .12), 22, .50)
    c = mix(c, light, np.clip((noise(p, 30, 11) - .55) * 4, 0, 1) * .6)
    c = mix(c, dark, soft(y + .01, .08) * .75)
    for i, (pts, radii) in enumerate(RUFF):
        c = mix(c, c * (.78 if i % 2 else 1.20), soft(chain(p, pts, radii) - .003, .006) * .7)
    mz = soft(cap(p, (0, .060, .200), (0, .048, .268), .068, .052), .025)
    mz = np.maximum(mz, soft(cap(p, (0, .012, .150), (0, .012, .225), .048, .030), .012))
    c = mix(c, strokes(np.tile(muzzle, (len(p), 1)), p, (0, .06, .30), 30, .18, 4), mz)
    c = mix(c, brown * 1.05, soft(cap(p, (0, .135, .150), (0, .095, .235), .022, .018), .012))  # the bridge stays darker
    ear = soft(ell(q, (.108, .214, .004), (.053, .054, .031)), .006)
    c = mix(c, brown * .92, ear)
    c = mix(c, rgb(70, 40, 30), soft(ell(q, (.108, .214, .032), (.030, .032, .024)), .006))
    c = mix(c, rgb(30, 20, 16), soft(ell(q, (0, .075, .292), (.037, .028, .026)), .003))
    c = mix(c, rgb(84, 64, 54), soft(ell(q, (0, .090, .310), (.020, .007, .012)), .004))  # light on the nose
    c = mix(c, rgb(10, 6, 5), soft(ell(q, (.016, .074, .312), (.008, .009, .012)), .002))  # nostrils
    c = mix(c, rgb(40, 22, 16), soft(chain(q, [(0, .060, .306), (0, .033, .290), (.030, .030, .248), (.052, .038, .188)], [.004, .0055, .005, .003]) - .001, .003))
    ex, ey = np.abs(x) - .054, y - .122
    front = soft(ell(q, (.054, .122, .165), (.028, .026, .028)), .004)
    e = np.hypot(ex / 1.25, ey)
    c = mix(c, rgb(46, 27, 17), soft(e - .0125, .010) * front * .8)
    c = mix(c, rgb(28, 15, 9), soft(e - .0090, .0015) * front)
    c = mix(c, rgb(92, 50, 22), soft(e - .0062, .0012) * front)
    c = mix(c, rgb(10, 6, 5), soft(np.hypot(ex, ey) - .0038, .001) * front)
    c = mix(c, rgb(196, 176, 148), soft(np.hypot(ex + .0022 * np.sign(x), ey - .0012) - .0013, .001) * front)
    brow_shade = soft(-(ey - .0030 - ex * .30), .004) * soft(np.hypot(ex / 1.5, ey - .004) - .0130, .008)
    c = mix(c, rgb(34, 19, 11), brow_shade * front * .85)
    paint = rgb(112, 148, 190)
    for pts, radii in (([(.014, .150, .172), (.052, .188, .140), (.098, .200, .075)], (.006, .013, .002)), ([(.038, .158, .172), (.085, .172, .128), (.130, .162, .060)], (.004, .009, .002)),
                       ([(.062, .098, .170), (.105, .080, .125), (.138, .058, .060)], (.005, .011, .002)), ([(.052, .082, .185), (.085, .048, .145), (.110, .012, .095)], (.003, .008, .002))):
        streak = np.clip(.85 + 1.6 * (noise(p * (1, 2.5, 1), 130, 2) - .45), 0, 1)
        c = mix(c, paint * (.85 + .3 * noise(p, 150, 2))[:, None], soft(chain(q, pts, [r * .72 for r in radii]) - .002, .004) * streak * .92)
    return c


# name: field, paint, box, cell of the grid, triangles of the three levels, loose teeth
HEADS = {
    "lion": (lion, lion_paint, (-.27, -.30, -.22), (.27, .24, .22), .0042, (1750, 300, 70), FANGS),
    "owl": (owl, owl_paint, (-.22, -.24, -.20), (.22, .27, .21), .0036, (1500, 300, 60), []),
    "raven": (raven, raven_paint, (-.23, -.20, -.23), (.18, .24, .28), .0036, (1100, 260, 70), []),
    "bear": (bear, bear_paint, (-.21, -.21, -.18), (.21, .28, .30), .0040, (1100, 250, 60), []),
}


def surface(v, fn, e=.0022):
    """Corners go back onto the sculpted surface; normals are those of the field."""
    def slope(v, e):
        g = np.stack([fn((v + d)[None, None])[0, 0] - fn((v - d)[None, None])[0, 0] for d in np.eye(3) * e], -1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    for _ in range(3):
        v = v - slope(v, e) * np.clip(fn(v[None, None])[0, 0], -.003, .003)[:, None] * .8
    return v, slope(v, .0030)


def smooth_normals(v, f):
    t = v[f]
    fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def far(v, f, target):
    """The far level: corners within one cube of a grid become one (thin locks do not collapse otherwise)."""
    lo, hi = .005, .15
    for _ in range(24):
        h = (lo + hi) / 2
        _, k = np.unique(np.floor(v / h).astype(int), axis=0, return_inverse=True)
        k = k.ravel()
        t = k[f]
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        _, first = np.unique(np.sort(t, 1), axis=0, return_index=True)
        if len(first) > target:
            lo = h
        else:
            hi = h
            used, out = np.unique(t[first], return_inverse=True)
            cv = np.array([v[k == u].mean(0) for u in used])
            best = cv, out.reshape(-1, 3)
    return best


def raster(v, nor, f, uv):
    """For every texel of the picture: its place and normal on the head. uv: (faces, 3, 2), v down."""
    pos, nn, hit = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE, 3)), np.full((SIZE, SIZE), -1e9)
    for t, q in zip(f, uv * SIZE):
        x0, y0 = np.clip(q.min(0).astype(int) - 3, 0, SIZE - 1)
        x1, y1 = np.clip(q.max(0).astype(int) + 4, 0, SIZE)
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0])
        if abs(d) < 1e-9:
            continue
        b1 = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (Y - q[0, 1]) * (q[2, 0] - q[0, 0])) / d
        b2 = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (q[1, 1] - q[0, 1]) * (X - q[0, 0])) / d
        b = np.stack([1 - b1 - b2, b1, b2], -1)
        h = np.array([abs(d) / max(np.hypot(*(q[(i + 2) % 3] - q[(i + 1) % 3])), 1e-9) for i in range(3)])
        score = (b * h).min(-1)  # texels outside the triangle, negative
        sel = (score > -3) & (score > hit[y0:y1, x0:x1])
        ys, xs = np.nonzero(sel)
        bb = np.clip(b[sel], -.2, 1.2)
        bb /= bb.sum(1, keepdims=True)
        hit[ys + y0, xs + x0] = np.minimum(score[sel], 0)
        pos[ys + y0, xs + x0] = bb @ v[t]
        nn[ys + y0, xs + x0] = bb @ nor[t]
    return pos, nn, hit > -1e8


def make(name):
    fn, paint, lo, hi, cell, tris, teeth = HEADS[name]
    meshes = []
    if name in ("owl", "raven"):  # the man's head stays inside: of the hood by 1 cm
        d = fn(np.load(f"{HERE}/man_head.npy")[None])[0]
        print(name, "man's head: field from", d.min().round(4), "to", d.max().round(4), flush=True)
    for lod, target in enumerate(tris):
        if lod == 0:
            p = sculpt(fn, lo, hi, cell, target, "leaf", "Head", smooth=80)
            v, nor = surface(p["v"], fn)
            f = p["f"]
            for a, b, r in teeth:
                cv, cf = cone(a, b, r)
                f = np.vstack([f, cf + len(v)])
                v, nor = np.vstack([v, cv]), np.vstack([nor, smooth_normals(cv, cf)])
            fo, uv = unwrap(v, f, 72, .003)
            f = fo
            uv = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
            fine = {"v": v, "f": f, "uv": np.stack([uv[..., 0], 1 - uv[..., 1]], -1)}
        else:
            if lod == 1:
                q = sculpt(fn, lo, hi, cell * 1.7, target, "leaf", "Head", smooth=80)
                v, f = q["v"], q["f"]
            else:
                v, f = far(meshes[1][0], meshes[1][3], int(target * 1.6))
            nor = smooth_normals(v, f)
            uv = carry(fine, {"v": v, "f": f})
            uv = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
        meshes.append((v, nor, uv, f))
    v, nor, uv, f = meshes[0]
    pos, nn, on = raster(v, nor, f, uv)
    print(name, "picture used", round(float(on.mean()), 2), flush=True)
    p, n = pos[on], nn[on] / np.maximum(np.linalg.norm(nn[on], axis=1, keepdims=True), 1e-9)
    c = paint(p, n)
    c, dye = c if isinstance(c, tuple) else (c, np.zeros(len(c)))
    # calm painted depth: creases darker, what looks down a little darker
    occ = np.clip(fn((p + n * .016)[None])[0] / .016, 0, 1)
    c = c * (.74 + .26 * occ)[:, None] * (.97 + .08 * n[:, 1])[:, None]
    img = np.ones((SIZE, SIZE, 3)) * np.median(c, 0)
    img[on] = np.clip(c, 0, 1)
    alpha = np.ones((SIZE, SIZE))
    alpha[on] = 1 - .8 * np.clip(dye, 0, 1)  # the kits' team dye
    img = np.dstack([img, alpha])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-i", "-", f"{HERE}/{name}.png"], input=(img * 255).astype("u1").tobytes(), check=True)
    out = {}
    for lod, (v, nor, uv, f) in enumerate(meshes):
        out |= {f"v{lod}": v.astype("f4"), f"n{lod}": nor.astype("f4"), f"uv{lod}": np.clip(uv, 0, 1).astype("f4"), f"f{lod}": f.astype("i4")}
    np.savez_compressed(f"{HERE}/{name}.npz", **out)
    print(name, [len(m[3]) for m in meshes], flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
for name in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else HEADS) or HEADS:
    make(name)
