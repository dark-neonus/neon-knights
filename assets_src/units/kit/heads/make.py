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


def tube(pts, radii, n=5):
    """A beak, a horn or a vine: rings along the points, closed at the far end."""
    pts = np.array(pts, float)
    ring, out, faces = np.arange(n) * 2 * np.pi / n, [], []
    for i, p in enumerate(pts[:-1]):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        e = np.cross(d, (1, 0, 0) if abs(d[0]) < .9 else (0, 1, 0)); e /= np.linalg.norm(e)
        out.append(p + radii[i] * (np.cos(ring)[:, None] * e + np.sin(ring)[:, None] * np.cross(d, e)))
    v = np.vstack(out + [pts[-1:]])
    for i in range(len(pts) - 2):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces += [[a, b, b + n], [a, b + n, a + n]]
    k = (len(pts) - 2) * n
    faces += [[k + j, k + (j + 1) % n, len(v) - 1] for j in range(n)]
    return v, np.array(faces)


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
    """Two rings of a few broad locks."""
    out = []
    for j, (z, r0, length, count, thick) in enumerate(((.020, .104, .095, 10, .040), (-.055, .120, .130, 11, .046))):
        for i in range(count):
            a = 2 * np.pi * (i + .5 * (j % 2) + .25) / count  # 0 = top
            d = V(np.sin(a), np.cos(a), 0)
            if j == 0 and d[1] < -.80:
                continue  # the open mouth stays free
            turn = V(np.cos(a), -np.sin(a), 0) * .020 * np.sign(d[0])  # the locks sweep down at both sides
            long = length * (1 + .45 * max(-d[1], 0))
            pts = [d * r0 * .68 + (0, -.01, z + .015), d * (r0 + long * .36) + turn + (0, -long * .12, z - .028), d * (r0 + long * .56) + turn * 2.2 + (0, -long * .52, z - .070)]
            out.append((pts, (thick, thick * .74, .004), j))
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
    ear = carve(.004, chain(q, [(.096, .080, .030), (.112, .112, .026), (.122, .136, .022)], [.028, .024, .006]), ell(q, (.110, .108, .050), (.017, .024, .016)))
    for pts, radii, _ in LOCKS:
        d = join(.005, d, lock(p, pts, radii))
    return join(.008, d, ear)


def lock(p, pts, radii):
    """A flattened lock: a clear plane to the front."""
    z0 = pts[1][2]
    flat = np.stack([p[..., 0], p[..., 1], z0 + (p[..., 2] - z0) * 1.45], -1)
    return chain(flat, [(x, y, z0 + (z - z0) * 1.45) for x, y, z in pts], radii)


def lion_paint(p, n):
    """A few flat calm colours; the shape does the rest."""
    p = lion_short(p)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    tan, cream, mane, deep, dark = rgb(170, 132, 88), rgb(202, 182, 144), rgb(128, 92, 58), rgb(90, 64, 42), rgb(44, 28, 20)
    c = np.tile(deep, (len(p), 1))
    best = np.full(len(p), 9.0)
    for i, (pts, radii, ring) in enumerate(LOCKS):
        d = lock(p, pts, radii)
        sel = (d < .006) & (d < best)
        best[sel] = d[sel]
        t = np.clip(np.linalg.norm(p[sel] - pts[0], axis=1) / np.linalg.norm(np.asarray(pts[2]) - pts[0]), 0, 1)
        c[sel] = (mane if ring == 0 else deep * 1.12) * ((.80 if i % 2 else .92) + .30 * t)[:, None]
    face = soft(ell(p, (0, -.022, .085), (.100, .112, .100)), .012) * soft(-(z - .030), .006)
    c = mix(c, tan, face)
    c = mix(c, tan * .82, soft(cap(p, (0, .085, .080), (0, .012, .172), .024, .013), .006) * face)  # the bridge of the nose
    c = mix(c, cream, soft(ell(q, (.030, -.040, .160), (.040, .030, .045)), .005))  # whisker pads
    c = mix(c, cream, soft(ell(p, (0, -.130, .120), (.050, .030, .060)), .005))  # chin
    c = mix(c, tan * .92, soft(chain(q, [(.096, .080, .030), (.112, .112, .026), (.122, .136, .022)], [.031, .027, .009]), .004))
    c = mix(c, dark * 1.8, soft(ell(q, (.110, .108, .046), (.014, .021, .018)), .003))
    c = mix(c, dark, soft(ell(q, (0, .006, .184), (.029, .018, .022)), .003))
    c = mix(c, dark, soft(cap(q, (0, -.004, .192), (0, -.034, .186), .0035, .0035), .002))
    m = lion_mouth(q)
    c = mix(c, dark, soft(m - .012, .002))
    c = mix(c, rgb(108, 38, 32), soft(m - .005, .002))
    c = mix(c, rgb(42, 12, 10), soft(m + .012, .008) * soft(z - .12, .02))
    c = mix(c, rgb(150, 82, 74), soft(ell(p, (0, -.108, .110), (.024, .014, .048)), .003) * soft(m - .010, .003))
    ex, ey = np.abs(x) - .041, y - .029 - (np.abs(x) - .041) * .28
    front = soft(ell(q, (.042, .029, .095), (.028, .024, .030)), .003)
    e = np.hypot(ex / 1.55, ey)
    c = mix(c, dark, soft(e - .0145, .0012) * front)
    c = mix(c, rgb(196, 148, 56), soft(e - .0095, .0012) * front)
    c = mix(c, rgb(14, 8, 6), soft(np.hypot(ex, ey) - .0048, .001) * front)
    c = mix(c, dark, soft(chain(q, [(.014, .042, .112), (.040, .052, .108), (.070, .045, .088)], [.004, .009, .003]) - .002, .003) * .85)  # frowning brow
    for a, b, w in FANGS:
        a, b = lion_short(V(*a)), lion_short(V(*b))
        c = mix(c, rgb(222, 212, 184), soft(cap(p, a, b, w, .0005) - .0015, .0015))
    return c


# --- thin flat feathers that lie close on a form -----------------------------------------------------------------------------
def push(fn, q, off):
    """A point brought to the height off over the form, and the way out there."""
    fl = lambda a: fn(a[None, None])[0, 0]
    q = np.array(q, float)
    for _ in range(6):
        d = fl(q)
        g = np.array([fl(q + e) - fl(q - e) for e in np.eye(3) * .003])
        g /= max(np.linalg.norm(g), 1e-9)
        q = q - g * (d - off)
    return q, g


def lay(fn, base, way, length, width, lift=.010):
    """One broad pointed feather from base towards way: (corners, faces, base, tip, width)."""
    b, n = push(fn, base, .003)
    way = V(*way) - n * (V(*way) @ n)
    way /= max(np.linalg.norm(way), 1e-9)
    side = np.cross(n, way)
    c, _ = push(fn, b + way * length * .55, .008 + lift * .5)
    tip, _ = push(fn, b + way * length, .005 + lift)
    pts = [b - side * width * .40, b + side * width * .40, push(fn, c - side * width * .52, .004 + lift * .4)[0], c, push(fn, c + side * width * .52, .004 + lift * .4)[0], tip]
    faces = np.array([[0, 3, 2], [0, 1, 3], [1, 4, 3], [2, 3, 5], [3, 4, 5]])
    v = np.array(pts)
    t = v[faces]
    if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ n).sum() < 0:
        faces = faces[:, [0, 2, 1]]
    return v, faces, b, tip, width


def on_feathers(p, feathers):
    """For each point: the laid feather it lies on (-1: none), and how far along it."""
    best, which, along_ = np.full(len(p), 9.0), np.full(len(p), -1), np.zeros(len(p))
    for i, (_, _, a, b, w) in enumerate(feathers):
        ab = b - a
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(p - a - t[:, None] * ab, axis=1)
        sel = (d < w * .5 * np.clip(1.6 - 1.4 * t, .15, 1) * 1.25) & (d < best)
        best[sel], which[sel], along_[sel] = d[sel], i, t[sel]
    return which, along_


# --- owl: a mask-head over the man's own head; a few big clear shapes, flat calm colours ----------------------------------------
def onto(fn, origin, d, far=.35):
    """Where a ray from inside leaves the form."""
    a, b = 0.0, far
    for _ in range(24):
        m = (a + b) / 2
        a, b = (m, b) if fn((V(*origin) + V(*d) * m)[None, None])[0, 0] < 0 else (a, m)
    return V(*origin) + V(*d) * a


def owl_skull(p):
    """Round full back that widens onto the neck, a face of two planes that meet in a ridge."""
    q = mirrored(p)
    d = join(.05, ell(q, (0, .028, -.006), (.132, .142, .136)), np.maximum(chain(p, [(0, .000, -.030), (0, -.100, -.030), (0, -.205, -.028)], [.122, .100, .074]), -(p[..., 1] + .235)))
    d = carve(.010, d, .140 - .34 * np.abs(p[..., 0]) - p[..., 2])
    return join(.02, d, ell(p, (0, -.008, .004), (.108, .146, .128)))  # the man's head stays inside


def owl_disc(p):
    """Outline of the pale face, seen from the front: two rounds that run together."""
    r = np.hypot(np.abs(p[..., 0]) - .050, (p[..., 1] + .002) / 1.05)
    return np.maximum(r - .070, .060 - p[..., 2])


EYE = (.049, .012)
BROW = [(0, .036, .140), (.050, .076, .126), (.100, .104, .086)]
TUFT = [(.080, .092, .086), (.130, .146, .052), (.164, .226, .020)]


def owl_brow(q):
    flat = np.stack([q[..., 0], q[..., 1], .052 + (q[..., 2] - .052) * 1.6], -1)
    tuft = [(x, y, .052 + (z - .052) * 1.6) for x, y, z in TUFT]
    return np.minimum(chain(q, BROW, [.012, .021, .022]), chain(flat, tuft, [.034, .026, .003]))


def owl(p):
    q = mirrored(p)
    d = owl_skull(p)
    d = np.minimum(d, np.maximum(d - .008, owl_disc(p)))
    d = join(.006, d, owl_brow(q))
    d = carve(.006, d, ell(q, (EYE[0], EYE[1], .128), (.028, .027, .026)))  # deep sockets
    return join(.002, d, ell(q, (EYE[0], EYE[1], .100), (.027, .027, .012)))


def owl_beak():
    v, f = tube([(0, .022, .126), (0, -.002, .154), (0, -.030, .160), (0, -.060, .140)], (.023, .019, .012, .001), 5)
    return v * (.8, 1, 1), f


def owl_rows(lod):
    """Three rows of large flat feather tips about the neck."""
    out = []
    step = (1, 2, 0)[lod]
    for j, (y, count) in enumerate(((-.012, 9), (-.058, 9))):
        for i in range(count)[::step] if step else ():
            a = 1.35 + (2 * np.pi - 2.7) * (i + .5) / count
            top = onto(owl_skull, (0, y, -.020), (np.sin(a), 0, np.cos(a)))
            out.append((j,) + lay(owl_skull, top, (0, -1, 0), .068, .058 * (1 + .6 * lod), .002))
    return out


ROWS = [owl_rows(k) for k in range(3)]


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
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = mirrored(p)
    cream, brown, dark, amber, black = rgb(186, 170, 136), rgb(102, 76, 50), rgb(62, 44, 30), rgb(188, 124, 30), rgb(30, 22, 16)
    c = np.tile(brown, (len(p), 1))
    breast = soft(y + .070 - .3 * x, .012) * soft(.055 + .5 * (x - .05) - z, .020)
    c = mix(c, rgb(138, 114, 82), breast)
    which, t = on_feathers(p, [f[1:] for f in ROWS[0]])
    for j, col in enumerate((brown * .92, brown * .72)):
        sel = np.isin(which, [i for i, f in enumerate(ROWS[0]) if f[0] == j])
        c[sel] = col * (.84 + .34 * t[sel])[:, None]
    d = owl_disc(p)
    face = soft(z - 9, 1) * soft(d - .002, .003)
    c = mix(c, dark, soft(d - .012, .004) * (1 - face))  # a calm dark surround of the face
    c = mix(c, cream, face)
    c = mix(c, cream * .82, soft(np.hypot(x - EYE[0], y - EYE[1]) - .040, .016) * face)  # the dish about each eye
    c = mix(c, dark, soft(owl_brow(q) - .004, .003))
    c = mix(c, brown, soft(chain(q, TUFT, [.015, .012, .002]) - .006, .006) * soft(-(y - .120), .02) * soft(-(z - .040), .01))
    e = np.hypot(x - EYE[0], y - EYE[1])
    eye = soft(-(z - .085), .006)
    c = mix(c, black, soft(e - .0265, .0015) * eye)
    c = mix(c, amber, soft(e - .0215, .0012) * eye)
    c = mix(c, black, soft(e - .0100, .0012) * eye)
    c = mix(c, rgb(236, 220, 186), soft(np.hypot(p[:, 0] - np.sign(p[:, 0]) * EYE[0] + .006, y - EYE[1] - .003) - .0032, .001) * eye)
    lid = y - (EYE[1] + .010 + (x - EYE[0]) * .40)
    c = mix(c, c * .42, soft(-lid, .002) * soft(e - .0265, .002) * eye)
    v, f = owl_beak()
    beak = soft(chain(p * (1.25, 1, 1), [(0, .022, .126), (0, -.002, .154), (0, -.030, .160), (0, -.060, .140)], [.023, .019, .012, .001]) - .003, .002)
    return mix(c, mix(np.tile(rgb(92, 82, 66), (len(p), 1)), black * 1.4, np.clip((-y - .012) / .040, 0, 1)), beak)


# --- raven hood ------------------------------------------------------------------------------------------------------------------
FOLD = [(.052, .212, .030), (.102, .160, -.085), (.085, .060, -.165)]


def raven_opening(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    k = np.sqrt((x / .094) ** 2 + ((y + .030) / .130) ** 2)
    return np.maximum((k - 1) * .094, .020 - z)


def raven(p):
    q = mirrored(p)
    d = join(.045, ell(q, (0, .045, -.028), (.138, .166, .148)), cap(q, (0, .095, -.110), (0, .045, -.188), .062, .014))  # round crown, the slack of the hood behind
    cowl = chain(p, [(0, -.060, -.030), (0, -.140, -.030)], [.118, .150])
    d = join(.030, d, np.maximum(cowl, -(p[..., 1] + .170)))
    d = join(.030, d, ell(q, (0, .130, .050), (.072, .060, .068)))  # the peak over the brow
    d = carve(.016, d, chain(q, FOLD, [.007, .012, .006]))  # soft fold of the cloth
    # the man: his head with ears and hair, the neck, and the opening in front of his face
    d = carve(.004, d, join(.02, ell(q, (0, .000, -.008), (.112, .132, .128)), cap(q, (0, -.070, -.028), (0, -.240, -.030), .092, .136)))
    return carve(.005, d, raven_opening(p))


BONE, BONE_D, HOLLOW = rgb(152, 141, 118), rgb(108, 98, 80), rgb(30, 24, 19)
QUILL, QUILL_W, QUILL_D = rgb(196, 192, 180), rgb(232, 228, 216), rgb(70, 70, 76)


def raven_extras(lod):
    """The raven's skull along the crown and three feathers at the temple, plane by plane: [(corners (3, 3), colour)]."""
    out = []

    def face(pts, col, away):
        for i in range(1, len(pts) - 1):
            t = np.array((pts[0], pts[i], pts[i + 1]), float)
            if np.cross(t[1] - t[0], t[2] - t[0]) @ (t.mean(0) - away) < 0:
                t = t[::-1]
            out.append((t, col))

    def outer(start, way):  # the cloth met from outside (the hood is hollow)
        s = V(*start) + np.arange(0, .4, .001)[:, None] * V(*way)
        return s[np.argmax(raven(s) < 0)]
    top = lambda z: outer((0, .34, z), (0, -1, 0))[1]  # the cloth's height along the crown
    front = top(.085)
    # along the skull: z, lower edge, height, half width. Behind, it rests in the cloth; the beak runs on, straight
    rows = [(-.040, top(-.040) - .010, .024, .016), (-.002, top(-.002) - .012, .052, .043), (.030, top(.030) - .012, .056, .045),
            (.072, top(.072) - .010, .048, .038), (.102, front - .006, .040, .022), (.190, front - .032, .032, .016), (.252, front - .056, .024, .011), (.278, front - .074, .018, .007)]
    if lod == 2:
        rows = [rows[0], rows[2], rows[4], rows[7]]
    rows = [(z, b, h * 1.10, w * 1.15) for z, b, h, w in rows]
    rings = [[np.array(v, float) for v in ((0, b + h, z), (w * .72, b + h * .76, z), (w, b + h * .24, z), (0, b, z), (-w, b + h * .24, z), (-w * .72, b + h * .76, z))] for z, b, h, w in rows]
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        axis = (np.mean(a, 0) + np.mean(b, 0)) / 2
        beak = rows[k][0] >= .100
        for i in range(6):
            quad = [a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]]
            col = BONE_D if i in (2, 3) else BONE
            if lod < 2 and k == 2 and i in (1, 4):  # the eye: one hollow in each side
                mid = sum(quad) / 4
                deep = mid + (axis - mid) * .55
                rim = [mid + (q - mid) * .80 for q in quad]
                for j in range(4):
                    face([quad[j], quad[(j + 1) % 4], rim[(j + 1) % 4], rim[j]], BONE, axis)
                    face([rim[j], rim[(j + 1) % 4], deep], HOLLOW, axis)
                continue
            face(quad, BONE_D * .9 if beak and i in (2, 3) else col, axis)
    tip = np.array((0, front - .100, .288))
    for i in range(6):
        face([rings[-1][i], rings[-1][(i + 1) % 6], tip], BONE_D * .8, np.mean(rings[-1], 0))
    for y, way, long, col in ((.092, (-.26, .60, -.76), .200, QUILL), (.066, (-.30, .28, -.91), .235, QUILL_W), (.040, (-.28, -.04, -.96), .180, QUILL))[: 0 if lod == 2 else 3]:
        skin = outer((-.30, y, .004), (1, 0, 0))
        root = skin + (.012, 0, 0)  # inside the cloth
        d = V(*way) / np.linalg.norm(way)
        side = np.cross(d, (1, 0, 0)); side /= np.linalg.norm(side)

        def lie(t, off):  # along the hood, a little proud of it
            q = skin + d * long * t
            a = outer((-.30, q[1], q[2]), (1, 0, 0))
            return np.array((a[0] - off if a[0] < -.02 else skin[0] * .78, q[1], q[2]))
        mid, end = lie(.50, .010), lie(1.0, .018)
        a, b = mid - side * .034, mid + side * .034
        ridge = mid + (-.009, 0, 0)
        for dx, away in ((0, (-1, 0, 0)), (.004, (1, 0, 0))):  # seen from both sides
            o, k = ridge + np.array(away) * .05, np.array((dx, 0, 0))
            face([root + k, a + k, ridge + k], col, o), face([root + k, ridge + k, b + k], col, o)
            a2, b2 = a + (end - a) * .55 + k, b + (end - b) * .55 + k
            r2 = ridge + (end - ridge) * .55 + k
            face([a + k, a2, r2, ridge + k], col, o), face([ridge + k, r2, b2, b + k], col, o)
            face([a2, end + k, r2], QUILL_D, o), face([r2, end + k, b2], QUILL_D, o)
    return out


EXTRAS = [raven_extras(k) for k in range(3)]


def on_planes(p, faces):
    """For each point the face it lies on (-1: none)."""
    best, which = np.full(len(p), .0012), np.full(len(p), -1)
    for i, (t, _) in enumerate(faces):
        a, b, c = t
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
        h = (p - a) @ n
        q = p - h[:, None] * n
        inside = np.ones(len(p), bool)
        for u, v in ((a, b), (b, c), (c, a)):
            e = np.cross(n, v - u); e /= np.linalg.norm(e)
            inside &= (q - u) @ e > -.0015
        sel = inside & (np.abs(h) < best)
        best[sel], which[sel] = np.abs(h[sel]), i
    return which


def raven_paint(p, n):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = mirrored(p)
    cloth, deep, goldc = rgb(128, 134, 150), rgb(92, 96, 110), rgb(166, 130, 66)  # cloth: the shader dyes it
    fold = noise(p * (1, .35, 1), 30, 2) - .5
    c = np.tile(cloth, (len(p), 1)) * (1 + .10 * fold)[:, None]
    c = mix(c, deep, soft(y + .09, .06) * .6)
    c = mix(c, deep * .8, soft(chain(q, FOLD, [.004, .009, .003]) - .004, .012))
    c = mix(c, cloth * 1.18, soft(chain(q, [np.asarray(v) + (.014, .006, .012) for v in FOLD], [.004, .008, .003]) - .004, .012))
    dye = np.ones(len(p))
    # inside of the hood: deep shadow
    inner = soft(ell(p, (0, .000, -.008), (.119, .139, .135)), .004) * soft(-(z + .2), .01)
    inner = np.maximum(inner, soft(cap(p, (0, -.07, -.028), (0, -.24, -.03), .099, .144), .004))
    c = mix(c, rgb(12, 14, 22), inner)
    # gold trim round the opening
    open_k = np.sqrt((x / .094) ** 2 + ((y + .030) / .130) ** 2)
    ring = np.abs(open_k - 1.090) * .094
    face = soft(-(z - .045), .006) * (1 - inner)
    edge = soft(ring - .0095, .0015) * face
    trim = soft(ring - .0062, .0015) * face
    c = mix(c, rgb(34, 28, 22), edge)
    c = mix(c, goldc, trim)
    dye *= (1 - edge) * (1 - inner)
    which = on_planes(p, EXTRAS[0])
    for i, (_, col) in enumerate(EXTRAS[0]):
        sel = which == i
        c[sel], dye[sel] = col, 0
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
    "lion": (lion, lion_paint, (-.27, -.30, -.22), (.27, .24, .22), .0046, (1100, 300, 70), FANGS),
    "owl": (owl, owl_paint, (-.22, -.27, -.20), (.22, .27, .21), .0036, (600, 220, 70), lambda lod: [f[1:3] for f in ROWS[lod]] + [owl_beak()]),
    "raven": (raven, raven_paint, (-.23, -.20, -.23), (.18, .24, .28), .0036, (940, 220, 60), lambda lod: [(t, np.array(((0, 1, 2),))) for t, _ in EXTRAS[lod]]),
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
    lo, hi = .005, .5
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


def attach(v, f, nor, extra):
    """Parts of their own beside the sculpted form."""
    for cv, cf in extra:
        f = np.vstack([f, cf + len(v)])
        v, nor = np.vstack([v, cv]), np.vstack([nor, smooth_normals(cv, cf)])
    return v, f, nor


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
            v, f, nor = attach(v, f, nor, teeth(0) if callable(teeth) else [cone(*t) for t in teeth])
            fo, uv = unwrap(v, f, 72, .003)
            f = fo
            uv = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
            fine = {"v": v, "f": f, "uv": np.stack([uv[..., 0], 1 - uv[..., 1]], -1)}
        else:
            if lod == 1:
                q = sculpt(fn, lo, hi, cell * 1.7, target, "leaf", "Head", smooth=80)
                v, f = plain = q["v"], q["f"]
            else:
                v, f = far(*plain, int(target * 1.6))
            nor = smooth_normals(v, f)
            if callable(teeth):  # horns and the like stay at every level
                v, f, nor = attach(v, f, nor, teeth(lod))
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


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else HEADS) or HEADS:
        make(name)
