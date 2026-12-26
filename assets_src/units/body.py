"""Bodies given by a distance function: smooth outlines from measured cross sections, one mesh, own UVs, and a picture painted from the exact form.

A body is a class with: part(p) -> (distance, number of the part), paint(p, n, part, h) -> colour, fine(p, part) -> height of folds and fur in units of the model."""
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import U, S, atlas, cap, ell, join, carve, mirrored, sculpt, BONES, norm
import animals


def smooth(xs, ys):
    """Curve through points that never overshoots (monotone cubic)."""
    xs, ys = np.array(xs, float), np.array(ys, float)
    d = np.diff(ys, axis=0) / np.diff(xs)[:, None]
    m = np.zeros_like(ys)
    m[1:-1] = np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0)
    m[0], m[-1] = d[0], d[-1]

    def fn(x):
        x = np.clip(x, xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]
        t = ((x - xs[i]) / h)[..., None]
        h = h[..., None]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]
    return fn


def barrel(q, rows, e=2.3):
    """Trunk along z. rows: (z, top, bottom, half width, height of the widest place 0..1)."""
    r = np.array(rows, float)
    f = smooth(r[:, 0], r[:, 1:])(q[..., 2])
    top, bot, w, k = np.moveaxis(f, -1, 0)
    mid = bot + (top - bot) * k
    y = q[..., 1] - mid
    h = np.where(y > 0, top - mid, mid - bot)
    ex = lambda a, b: (np.abs(a) ** e + np.abs(b) ** e) ** (1 / e)
    d = (ex(q[..., 0] / w, y / h) - 1) * np.minimum(w, h)
    over = np.maximum(np.maximum(r[0, 0] - q[..., 2], q[..., 2] - r[-1, 0]), 0)
    return np.where(over > 0, np.hypot(np.maximum(d, 0), over) + np.minimum(d, 0) * 0, d)


def column(q, rows, e=2.0):
    """Leg along y. rows from the top: (y, x, z, half width, half depth)."""
    r = np.array(rows, float)[::-1]
    f = smooth(r[:, 0], r[:, 1:])(q[..., 1])
    x, z, w, dep = np.moveaxis(f, -1, 0)
    a, b = np.abs(q[..., 0] - x) / w, np.abs(q[..., 2] - z) / dep
    d = ((a ** e + b ** e) ** (1 / e) - 1) * np.minimum(w, dep)
    over = np.maximum(np.maximum(r[0, 0] - q[..., 1], q[..., 1] - r[-1, 0]), 0)
    return np.where(over > 0, np.hypot(np.maximum(d, 0), over), d)


def hose(q, path, radii, n=24):
    """Smooth tube through points."""
    t = np.arange(len(path))
    f = smooth(t, np.c_[np.array(path, float), radii])(np.linspace(0, len(path) - 1, n))
    d = np.full(q.shape[:-1], 9.0)
    for a, b in zip(f[:-1], f[1:]):
        d = np.minimum(d, cap(q, a[:3], b[:3], a[3], b[3]))
    return d


def noise3(p, k, seed=0):
    """Soft noise in space, -1..1."""
    r = np.random.default_rng(seed)
    out = 0
    for i in range(5):
        a, ph = r.normal(size=(3, 3)), r.uniform(0, 7, 3)
        a = a / np.linalg.norm(a, axis=1, keepdims=True) * k * (1 + .35 * i)
        out = out + np.prod([np.sin(p @ a[j] + ph[j] + 1.3 * np.sin(p @ a[(j + 1) % 3])) for j in range(2)], axis=0) / 5
    return np.clip(out * 2.2, -1, 1)


def slope(fn, p, e):
    """Gradient of fn at points."""
    g = np.zeros_like(p)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[:, i] = fn(p + d) - fn(p - d)
    return g / (2 * e)


def sparse(fn, step=4):
    """The same function on a grid, computed only near the surface."""
    def on(P):
        c = P[::step, ::step, ::step]
        d = fn(c.reshape(-1, 3)).reshape(c.shape[:3])
        full = np.repeat(np.repeat(np.repeat(d, step, 0), step, 1), step, 2)[:P.shape[0], :P.shape[1], :P.shape[2]].copy()
        near_ = np.abs(d) < step * np.linalg.norm(P[1, 1, 1] - P[0, 0, 0]) * 1.5
        for ax in range(3):  # a block on each side for safety
            near_ |= np.roll(near_, 1, ax) | np.roll(near_, -1, ax)
        m = np.repeat(np.repeat(np.repeat(near_, step, 0), step, 1), step, 2)[:P.shape[0], :P.shape[1], :P.shape[2]]
        q = P[m]
        full[m] = np.concatenate([fn(q[i:i + 150000]) for i in range(0, len(q), 150000)])
        return full
    return on


def unwrap(v, f, angle=60, margin=.006):
    """UVs by angle, both halves of a symmetrical body share the same picture."""
    me = bpy.data.meshes.new("u")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("u", me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    me.uv_layers.new(name="uv")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=margin, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers[0].data.foreach_get("uv", uv)
    fo = np.array([list(x.vertices) for x in me.polygons])
    bpy.data.objects.remove(ob)
    return fo, uv.reshape(-1, 3, 2)


def islands(f, uv):
    """Number of the UV island of each face."""
    key = np.round(np.c_[f.reshape(-1, 1), uv.reshape(-1, 2) * 4000]).astype(int)
    _, k = np.unique(key, axis=0, return_inverse=True)
    k = k.ravel().reshape(-1, 3)
    lab = np.arange(k.max() + 1)
    while True:
        m = lab[k].min(1)
        new = lab.copy()
        for c in range(3):
            np.minimum.at(new, k[:, c], m)
        new = new[new]
        if (new == lab).all():
            return lab[k[:, 0]]
        lab = new


def carry(fine, coarse):
    """Gives a collapsed mesh the UVs of the fine one: each face takes one island and reads its corners there."""
    v, f, uv = fine["v"], fine["f"], fine["uv"]
    lab = islands(f, uv)
    tree = BVHTree.FromPolygons([Vector(x) for x in v], f.tolist())
    parts = {}
    for i in np.unique(lab):
        ids = np.flatnonzero(lab == i)
        parts[i] = ids, BVHTree.FromPolygons([Vector(x) for x in v], f[ids].tolist())
    cv, cf = coarse["v"], coarse["f"]
    t = cv[cf]
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    out = np.zeros((len(cf), 3, 2))
    for i in range(len(cf)):
        votes = {}
        for w in ((1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)):
            for _, _, k, dist in tree.find_nearest_range(Vector(np.array(w) @ t[i]), .06)[:12] or [tree.find_nearest(Vector(np.array(w) @ t[i]))]:
                if fn[k] @ nn[i] > 0:
                    votes[lab[k]] = votes.get(lab[k], 0) + 1 / (dist + .004)
        isl = max(votes, key=votes.get) if votes else lab[tree.find_nearest(Vector(t[i].mean(0)))[2]]
        ids, tr = parts[isl]
        for c in range(3):
            pt = t[i, c] * .985 + t[i].mean(0) * .015
            q, _, k, _ = tr.find_nearest(Vector(pt))
            k = ids[k]
            a, b, d = v[f[k]]
            m = np.stack([b - a, d - a], 1)
            s = np.linalg.lstsq(m, np.array(q) - a, rcond=None)[0]
            out[i, c] = uv[k, 0] + s[0] * (uv[k, 1] - uv[k, 0]) + s[1] * (uv[k, 2] - uv[k, 0])
    return out


def body_of(kind, slot, segs, k=.035):
    """The body of this kind, made once."""
    if "ONE" not in kind.__dict__:
        from more import near
        kind.ONE = kind(slot, near(segs, k))
    return kind.ONE


class Body:
    LO, HI, CELL = (-1, 0, -1), (1, 2, 1), .012
    TRIS = (9000, 2600, 700)
    SIZE = 2048
    NAME, BUMPS = "", True

    def __init__(self, slot=None, weights=None):
        self.slot, self.weights, self.made = slot, weights, None

    def dist(self, p):
        return self.part(p)[0]

    def forge(self):
        """Makes the levels from the distance function; slow, so forge.py keeps the result in animals/."""
        base = sculpt(sparse(self.dist), self.LO, self.HI, self.CELL, self.TRIS[0], "white", "root", smooth=80)
        base["f"], base["uv"] = unwrap(base["v"], base["f"])
        base["tint"] = np.zeros(len(base["f"]))
        base["w"] = np.eye(len(BONES))[np.zeros(len(base["v"]), int)]
        out = [base]
        for n in self.TRIS[1:]:
            q = U.decimate(base, n)
            q["uv"] = carry(base, q)
            out.append(q)
        return out

    def levels(self):
        """Pieces of the three levels, with their UVs in the picture `slot`."""
        if not self.made:
            d = np.load(animals.HERE + self.NAME + ".npz")
            self.raw = {k: d[k + "0"].astype(int if k == "f" else float) for k in ("v", "f")}
            self.made = []
            for i in range(3):
                v, f, uv = d[f"v{i}"].astype(float), d[f"f{i}"].astype(int), d[f"uv{i}"].astype(float)
                self.made.append({"v": v, "f": f, "uv": atlas.remap(np.clip(uv, 0, 1), self.slot), "tint": np.zeros(len(f)), "w": self.weights(v), "keep": True, "skin": True, "smooth": 80})
        return self.made

    def picture(self, b, size=None, bumps=False):
        """Colour of every point of the skin, and with bumps the normal map for the bodies with real bones."""
        size = size or self.SIZE
        v, f, uv = b["v"], b["f"], b["uv"]
        nn = U.corners({**b, "smooth": 80})
        e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
        u1, u2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
        tan, bit = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) / det, (e2 * u1[:, :1] - e1 * u2[:, :1]) / det
        img, seen = animals.onto(uv, f, size, v[f], nn, np.repeat(tan[:, None], 3, 1), np.repeat(bit[:, None], 3, 1))
        x = img[seen]
        p, n0, tan, bit = x[:, :3], x[:, 3:6], x[:, 6:9], x[:, 9:]
        unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
        n0 = unit(n0)
        col, nor = np.zeros((len(p), 3)), np.zeros((len(p), 3))
        for s in range(0, len(p), 200000):
            q = p[s:s + 200000]
            g = unit(slope(self.dist, q, .004))
            for _ in range(2):
                q = q - g * np.clip(self.dist(q), -.02, .02)[:, None]
            part = self.part(q)[1]
            tall = lambda a: self.fine(a, part)
            h, dh = tall(q), slope(tall, q, .0012)
            n = unit(g - (dh - (dh * g).sum(1, keepdims=True) * g))
            open_ = np.ones(len(q))
            for r, k in ((.02, .30), (.05, .30), (.12, .30)):  # hidden places
                open_ -= k * np.clip(1 - self.dist(q + g * r) / r, 0, 1)
            c = self.paint(q, g, part, h) * np.clip(.35 + .65 * open_, .2, 1)[:, None]
            c = c * (1 + np.clip(((n - g) @ norm(np.array([.25, .85, .45]))), -.6, .6) * (.55 if bumps else .9))[:, None]
            col[s:s + 200000], nor[s:s + 200000] = np.clip(c, 0, 1), n
        full = np.zeros((size, size, 3))
        full[seen] = col
        full = animals.bleed(full, seen)
        if not bumps:
            return full
        t = unit(tan - (tan * n0).sum(1, keepdims=True) * n0)
        w = np.cross(n0, t)
        w = w * np.sign((w * bit).sum(1, keepdims=True))
        m = np.stack([(nor * t).sum(1), -(nor * w).sum(1), np.maximum((nor * n0).sum(1), .2)], 1)  # v runs down the picture
        nm = np.full((size, size, 3), (.0, .0, 1.0))
        nm[seen] = unit(m)
        return full, animals.bleed(nm, seen) * .5 + .5
