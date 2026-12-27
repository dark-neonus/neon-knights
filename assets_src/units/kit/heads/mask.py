"""The elephant's lion mask, a shell of beaten gold laid out plane by plane (not sculpted): tools/blender/blender -b -t 4 -P
assets_src/units/kit/heads/mask.py. Every face takes one flat gold from a small palette; flat shaded."""
import os, sys, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make2 import elephant_front, ORIGIN
from common import mirrored
from body import hose
from elephant import ElephantBody

SIZE = 512
# gold, edge light, deep, shadow, eye, eye's heart
PALETTE = [(150, 114, 54), (188, 152, 82), (112, 84, 40), (58, 40, 18), (255, 150, 24), (255, 222, 120)]
GOLD, LIGHT, DEEP, DARK, EYE, HEART = range(6)


def surface(x, y):
    """How far forward the elephant's head and trunk reach at (x, y)."""
    z = np.arange(1.20, .74, -.004)
    p = np.stack([np.full_like(z, abs(x)), np.full_like(z, max(y, 1.17)), z], -1)
    d = np.minimum(elephant_front(p), hose(p, ElephantBody.TRUNK, ElephantBody.THICK))
    hit = np.nonzero(d < 0)[0]
    return min(max(float(z[hit[0]]) if len(hit) else .0, .76), .925)  # the trunk's bulge is not followed


def low(y):  # the lower face is short, so that the trunk comes out below
    return y if y > 1.26 else 1.26 - (1.26 - y) * .62


# the right half: name: (x, y, height over the head)
P = {"oa": (0, 1.52, .008), "ob": (.085, 1.51, .008), "oc": (.15, 1.465, .008), "od": (.175, 1.39, .008), "oe": (.172, 1.29, .008), "of": (.14, 1.20, .008), "og": (.10, 1.135, .008), "oh": (.05, 1.11, .008), "oi": (0, 1.10, .008),
     "t0": (0, 1.49, .034), "t1": (.068, 1.488, .022), "f0": (0, 1.445, .062), "f1": (.048, 1.455, .040),
     "b0": (0, 1.392, .070), "b1": (.058, 1.428, .098), "b2": (.138, 1.438, .058), "u0": (0, 1.368, .050), "u1": (.058, 1.392, .060), "u2": (.128, 1.412, .032),
     "ei": (.030, 1.362, .030), "et": (.072, 1.380, .034), "eo": (.122, 1.400, .030), "eb": (.074, 1.358, .034),
     "s1": (.022, 1.362, .058), "n0": (0, 1.270, .132), "n1": (.046, 1.270, .108), "v0": (0, 1.234, .134), "v1": (.040, 1.242, .110),
     "c1": (.082, 1.328, .082), "c2": (.142, 1.352, .040), "c3": (.155, 1.272, .036), "c4": (.100, 1.262, .070),
     "m0": (0, 1.214, .082), "m1": (.058, 1.232, .098), "m2": (.096, 1.205, .070),
     "l0": (0, 1.186, .052), "l1": (.052, 1.184, .052), "l2": (.094, 1.166, .032),
     "h0": (0, 1.160, .084), "h1": (.042, 1.162, .072), "g0": (0, 1.126, .052), "g1": (.046, 1.132, .034), "j": (.104, 1.170, .022)}
FACES = [(GOLD, "oa ob t1 t0"), (GOLD, "ob oc t1"), (LIGHT, "t0 t1 f1 f0"), (GOLD, "f0 f1 b1 b0"), (GOLD, "f1 t1 b1"), (GOLD, "t1 oc b2 b1"), (GOLD, "oc od b2"),
         (DEEP, "b0 b1 u1 u0"), (DEEP, "b1 b2 u2 u1"), (DARK, "u0 u1 et ei"), (DARK, "u1 u2 eo et"), (EYE, "ei et eb"), (EYE, "et eo eb"), (DARK, "u0 ei s1"),
         (LIGHT, "u0 s1 n1 n0"), (DEEP, "s1 ei n1"), (DEEP, "ei eb c1"), (DEEP, "ei c1 n1"), (LIGHT, "eb eo c1"), (LIGHT, "eo c2 c1"), (GOLD, "u2 b2 c2"), (DARK, "u2 c2 eo"), (GOLD, "b2 od c2"),
         (GOLD, "c2 od oe c3"), (LIGHT, "c2 c3 c4 c1"), (LIGHT, "n0 n1 v1 v0"), (DEEP, "c1 c4 m1 n1"), (DEEP, "n1 m1 v1"), (DEEP, "v0 v1 m1 m0"),
         (GOLD, "c4 c3 m2"), (GOLD, "c4 m2 m1"), (DEEP, "c3 oe of m2"), (LIGHT, "m0 m1 l1 l0"), (LIGHT, "m1 m2 l2 l1"), (DARK, "l0 l1 h1 h0"), (DARK, "l1 l2 h1"),
         (GOLD, "m2 of j l2"), (DARK, "l2 j h1"), (LIGHT, "h0 h1 g1 g0"), (GOLD, "h1 j g1"), (DEEP, "of og j"), (DEEP, "j og g1"), (DEEP, "g1 og oh"), (DEEP, "g0 g1 oh oi")]
RIM = "oa ob oc od oe of og oh oi".split()


def build(lod):
    tris, col = [], []
    where = {k: np.array((x, low(y), surface(x, low(y)) + h)) for k, (x, y, h) in P.items()}

    def face(c, pts, out=(0, 0, 1)):
        for i in range(1, len(pts) - 1):
            t = np.array((pts[0], pts[i], pts[i + 1]), float)
            if np.cross(t[1] - t[0], t[2] - t[0]) @ out < 0:
                t = t[::-1]
            tris.append(t), col.append(c)

    for s in (1, -1):
        m = np.array((s, 1, 1))
        for c, names in FACES:
            face(c, [where[k] * m for k in names.split()])
        for a, b in zip(RIM, RIM[1:]):  # the thickness of the shell, back onto the head
            pa, pb = where[a], where[b]
            out = (pa + pb) / 2 - (0, 1.33, .80)
            face(DEEP, [pa * m, pb * m, (pb - (0, 0, .03)) * m, (pa - (0, 0, .03)) * m], out * (s, 1, .3))
        # the eyes' hearts
        e = [where[k] * m for k in ("ei", "et", "eo", "eb")]
        mid = sum(e) / 4
        face(HEART, [mid + (q - mid) * .45 + (0, 0, .004) for q in e])
    # one layer of flat blades behind the face: longest at the crown, short at the cheeks, swept back
    for deg, long, wide in ((0, .20, .066), (33, .175, .070), (65, .155, .072), (97, .130, .070), (127, .095, .060)):
        for s in (1, -1) if deg else (1,):
            a = np.radians(deg) * s
            d, side = np.array((np.sin(a), np.cos(a), 0)), np.array((np.cos(a), -np.sin(a), 0))
            root = np.array((np.sin(a) * .150, 1.315 + np.cos(a) * .170, 0))
            root[2] = min(surface(root[0], root[1]), .90) + .012
            tip = root + d * (long + .025) + (0, -long * .55 * min(deg / 90, 1), -.055 - long * .15)  # they fall as a mane does
            l, r = root - side * wide, root + side * wide
            ridge = root + d * .055 + (0, 0, .034)
            face(GOLD, [l, ridge, tip]), face(LIGHT, [ridge, r, tip]), face(DEEP, [l, r, ridge], (0, 0, 1))
            if lod < 2:
                face(DARK, [l, tip, r], (0, 0, -1))
    # two small rounded ears
    for s in (1, -1):
        c = np.array((s * .116, 1.505, surface(.11, 1.47) + .060))
        ring = [c + (np.cos(t) * .046, np.sin(t) * .050, -.012) for t in np.radians(np.arange(-20, 201, 44))]
        heart = c + (0, .004, -.016)
        rim = [c + (q - c) * .58 + (0, 0, .024) for q in ring]
        for i in range(len(ring) - 1):
            face(GOLD, [ring[i], ring[i + 1], rim[i + 1], rim[i]])
            face(DARK, [rim[i], rim[i + 1], heart])
    return np.array(tris), np.array(col)


out = {}
for lod in range(3):
    t, col = build(lod)
    v = t.reshape(-1, 3) - ORIGIN["lionmask"]
    f = np.arange(len(v)).reshape(-1, 3)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), 3, 0)
    cell = np.stack([col % 3, col // 3], 1)
    uv = (cell[:, None] + np.array(((.45, .45), (.55, .45), (.5, .55)))) / (3, 2)
    out |= {f"v{lod}": v.astype("f4"), f"n{lod}": n.astype("f4"), f"uv{lod}": uv.astype("f4"), f"f{lod}": f.astype("i4")}
np.savez_compressed(f"{HERE}/lionmask.npz", **out)
img = np.zeros((SIZE, SIZE, 4), "u1")
for i, c in enumerate(PALETTE):
    x, y = i % 3, i // 3
    img[y * SIZE // 2:(y + 1) * SIZE // 2, x * SIZE // 3:(x + 1) * SIZE // 3 + 1] = (*c, 255)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-i", "-", f"{HERE}/lionmask.png"], input=img.tobytes(), check=True)
print("lionmask", [len(out[f"f{k}"]) for k in range(3)])
