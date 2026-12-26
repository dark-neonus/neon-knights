"""Mesh kit for buildings. A Part is one closed solid; textures are named strips of the trim sheet and UVs are laid out only at export,
so parts can be cut freely before that. X runs along a wall, +Z points outward, Y is up."""
import os, sys
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.dirname(HERE) + "/base"]
from gltf import GlbWriter
from places import RACES
from texture import H, NAMES, PPM, STRIPS

UP = np.array([0, 1.0, 0])


def polar(r, y, deg):
    """Point at a compass angle: 0 = +Z, 90 = +X."""
    return r * np.sin(np.radians(deg)), y, r * np.cos(np.radians(deg))


def norm(v):
    return v / max(np.linalg.norm(v), 1e-9)


def rot(axis, deg):
    a, (x, y, z) = np.radians(deg), norm(np.array(axis, float))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


class Part:
    def __init__(self, v, f, strip, mode="flat", core="core", smooth=0, shade=1.0, closed=True, data=None):
        self.v, self.f = np.asarray(v, float), [tuple(q) for q in f]
        self.m = list(strip) if isinstance(strip, (list, tuple)) else [strip] * len(self.f)
        self.mode, self.core, self.smooth, self.shade, self.closed, self.data = mode, core, smooth, shade, closed, data
        self.r, self.t = np.eye(3), np.zeros(3)  # local to world, used by the UV layout
        if closed and self.volume() < 0:
            self.f = [q[::-1] for q in self.f]

    def volume(self):
        return sum(np.dot(self.v[q[0]], np.cross(self.v[q[i]], self.v[q[i + 1]])) for q in self.f for i in range(1, len(q) - 1)) / 6

    def like(self, v, f, m):
        p = Part.__new__(Part)
        p.__dict__.update(self.__dict__)
        p.v, p.f, p.m = v, f, m
        return p

    def move(self, x=0, y=0, z=0, yaw=0, r=None, s=1.0):
        """Scale, then rotate, then shift."""
        q = rot(UP, yaw) if r is None else r
        p = self.like((self.v * s) @ q.T + (x, y, z), self.f, self.m)
        p.r, p.t = q @ self.r, q @ (self.t * s) + (x, y, z)
        if np.prod(np.broadcast_to(s, 3)) < 0:
            p.f = [g[::-1] for g in p.f]
        return p

    def dim(self, k):
        p = self.like(self.v, self.f, self.m)
        p.shade = self.shade * k
        return p

    @property
    def lo(self):
        return self.v.min(0)

    @property
    def hi(self):
        return self.v.max(0)


def move(ps, *a, **k):
    return [p.move(*a, **k) for p in ps]


# --- solids -----------------------------------------------------------------------------------------------------------
def prism(pts, lo, hi, axis, strip, ends=None, **k):
    """Outline swept along an axis. Points are (z, y) for x, (x, y) for z, (x, z) for y. strip may be one name per outline edge."""
    n = len(pts)
    mk = {"x": lambda a, b, h: (h, b, a), "z": lambda a, b, h: (a, b, h), "y": lambda a, b, h: (a, h, b)}[axis]
    v = [mk(a, b, h) for h in (lo, hi) for a, b in pts]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    s = list(strip) if isinstance(strip, (list, tuple)) else [strip] * n
    return Part(v, f, s + [ends or s[0]] * 2, **k)


def box(x0, x1, y0, y1, z0, z1, strip, taper=(1, 1), top=None, mode="flat", **k):
    c, e = np.array([x0 + x1, 0, z0 + z1]) / 2, np.array([x1 - x0, 0, z1 - z0]) / 2
    ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    v = [c + (sx * e[0] * q[0], y, sz * e[2] * q[1]) for y, q in ((y0, (1, 1)), (y1, taper)) for sx, sz in ring]
    f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    return Part(v, f, [strip, top or strip] + [strip] * 4, mode, **k)


def beam(a, b, w, d=None, strip="wood", up=UP, w1=None, **k):
    """Squared timber from a to b."""
    a, b, d = np.array(a, float), np.array(b, float), d or w
    L, x = np.linalg.norm(b - a), norm(b - a)
    z = norm(np.cross(x, up if abs(x @ up) < .95 else (0, 0, 1.0)))
    y = np.cross(z, x)
    q = (w1 or w) / w
    p = box(-w / 2, w / 2, 0, L, -d / 2, d / 2, strip, (q, q), mode="beam", core=k.pop("core", "wood"), **k)
    r = np.stack([z, x, np.cross(z, x)], 1)
    return p.move(*a, r=r)


def lathe(prof, segs, strip, center=(0, 0, 0), phase=None, smooth=40, squash=(1, 1), jitter=0, rng=None, **k):
    """Solid of revolution. prof = [(radius, y)] from bottom to top, optionally with a strip name per step."""
    ph = np.pi / segs if phase is None else phase
    rad = max(p[0] for p in prof)
    v, f, m, rings = [], [], [], []
    names = [p[2] if len(p) > 2 else strip for p in prof]
    for p in prof:
        r, y = p[0], p[1]
        if r < 1e-6:
            rings.append([len(v)])
            v.append((0, y, 0))
            continue
        rings.append(list(range(len(v), len(v) + segs)))
        for i in range(segs):
            a, q = ph + i * 2 * np.pi / segs, 1 + (rng.uniform(-jitter, jitter) if jitter else 0)
            v.append((np.sin(a) * r * squash[0] * q, y + (rng.uniform(-jitter, jitter) * rad * .5 if jitter else 0), np.cos(a) * r * squash[1] * q))
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for s in range(segs):
            t = (s + 1) % segs
            q = (a[0], b[t], b[s]) if len(a) == 1 else (a[s], a[t], b[0]) if len(b) == 1 else (a[s], a[t], b[t], b[s])
            f.append(q), m.append(names[i])
    if len(rings[0]) > 1:
        f.append(tuple(rings[0][::-1])), m.append(names[0])
    if len(rings[-1]) > 1:
        f.append(tuple(rings[-1])), m.append(names[-1])
    return Part(v, f, m, k.pop("mode", "cyl"), smooth=smooth, data=rad, **k).move(*center)


def tube(pts, radii, segs=6, strip="log", smooth=60, core="wood", **k):
    """Log, branch, root, bone or horn along a path."""
    pts = np.array(pts, float)
    n = len(pts)
    radii = np.broadcast_to(radii, n)
    tan = [norm(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]) for i in range(n)]
    mean = norm(pts[-1] - pts[0])
    ref = np.array([0, 0, 1.0]) if abs(mean[2]) < .8 else np.array([1.0, 0, 0])
    v, f = [], []
    for p, r, t in zip(pts, radii, tan):
        x = norm(np.cross(t, ref))
        z = np.cross(x, t)
        v += [p + max(r, .004) * (np.sin(a) * x + np.cos(a) * z) for a in np.arange(segs) * 2 * np.pi / segs]
    for i in range(n - 1):
        f += [(i * segs + s, i * segs + (s + 1) % segs, (i + 1) * segs + (s + 1) % segs, (i + 1) * segs + s) for s in range(segs)]
    f += [tuple(range(segs))[::-1], tuple(range((n - 1) * segs, n * segs))]
    return Part(v, f, strip, "tube", core, smooth, data=(pts, ref), **k)


def hoop(c, r, w, strip="trim", segs=14):
    """Upright ring in the XY plane."""
    a = np.linspace(0, 2 * np.pi, segs + 1)
    return tube([(c[0] + r * np.cos(q), c[1] + r * np.sin(q), c[2]) for q in a], w, 4, strip, core=strip)


def rock(c, size, strip, rng, j=.22, **k):
    """Rough block standing for a broken stone."""
    s = np.broadcast_to(size, 3) / 2
    b = box(-1, 1, -1, 1, -1, 1, strip, **k)
    b.v = b.v * s * (1 + rng.uniform(-j * 1.6, j, (8, 3)))
    return b.move(*c, r=rot(rng.normal(size=3), rng.uniform(0, 360)))


def clump(c, r, strip="leaf", rng=None, squash=.8, **k):
    """Ball of foliage."""
    return lathe([(0, -squash), (.78, -.5 * squash), (1, .12 * squash), (.66, .72 * squash), (0, squash)], 7, strip, smooth=80, jitter=.15, rng=rng, core="leaf", **k).move(*c, yaw=rng.uniform(0, 360), s=r)


def sheet(rows, strip="cloth", tile=None, **k):
    """Open two-sided surface (banners). rows = (r, s, 3); U follows the rows downwards so folds hang vertically."""
    g = np.array(rows, float)
    r, s = g.shape[:2]
    v = np.vstack([g.reshape(-1, 3)] * 2)
    f = [(i * s + c, (i + 1) * s + c, (i + 1) * s + c + 1, i * s + c + 1) for i in range(r - 1) for c in range(s - 1)]
    return Part(v, f + [tuple(q + r * s for q in t[::-1]) for t in f], strip, "sheet", closed=False, smooth=80, data=(r, s, g), **k)


# --- cutting ----------------------------------------------------------------------------------------------------------
_mats = []


def to_mesh(name, p, strips=None):
    if not _mats:
        _mats.extend(bpy.data.materials.new(n) for n in NAMES)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in p.v], [], [list(q) for q in p.f])
    for m in _mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", [NAMES.index(s) for s in (strips or p.m)])
    me.update()
    return me


_obs = None


def cut(p, cutter, op="DIFFERENCE", inside=None):
    """Boolean of one part. New faces get the part's core strip, or `inside` ("own" = the cutter's). Returns None when nothing is left."""
    global _obs
    if not p.closed:
        mid = (p.lo + p.hi) / 2
        inn = np.all(mid > cutter.lo) and np.all(mid < cutter.hi)
        return p if inn == (op == "INTERSECT") else None
    if np.any(p.lo > cutter.hi) or np.any(p.hi < cutter.lo):
        return p if op == "DIFFERENCE" else None
    if _obs is None:
        _obs = [bpy.data.objects.new(n, bpy.data.meshes.new(n)) for n in "ab"]
        for o in _obs:
            bpy.context.scene.collection.objects.link(o)
        mod = _obs[0].modifiers.new("b", "BOOLEAN")
        mod.object, mod.material_mode = _obs[1], "INDEX"
    a, b = _obs
    old = [a.data, b.data]
    a.data, b.data = to_mesh("a", p), to_mesh("b", cutter, None if inside == "own" else [inside or p.core] * len(cutter.f))
    for o in old:
        bpy.data.meshes.remove(o)
    mod = a.modifiers[0]
    mod.operation = op
    for solver in ("MANIFOLD", "EXACT"):
        mod.solver = solver
        bpy.context.view_layer.update()
        me = a.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        n = len(me.polygons)
        if n and (n != len(p.f) or op == "INTERSECT" or len(me.vertices) != len(p.v)) or solver == "EXACT":
            break
    if not n:
        return None
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4 or len(f.verts) == 4 and not all(c.is_convex for c in f.loops)], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.verts.index_update()
    out = p.like(np.array([tuple(v.co) for v in bm.verts]).reshape(-1, 3), [tuple(v.index for v in f.verts) for f in bm.faces], [NAMES[f.material_index] for f in bm.faces])
    bm.free()
    a.to_mesh_clear()
    return out if len(out.f) else None


def carve(ps, cutters, inside=None):
    out = []
    for p in ps:
        for c in cutters:
            p = p and cut(p, c, inside=inside)
        if p:
            out.append(p)
    return out


def grounded(ps, floor=0):
    """Drops pieces left hanging in the air after a cut: keeps what touches the ground through a chain of overlapping boxes."""
    bits = []
    for p in ps:
        root = list(range(len(p.v)))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        for q in p.f if p.closed else [range(len(p.v))]:
            for i in q:
                root[find(i)] = find(q[0])
        own = np.array([find(i) for i in range(len(p.v))])
        for k in np.unique(own[[i for q in p.f for i in q]]):
            v = p.v[own == k]
            bits.append((p, own, k, v.min(0) - .03, v.max(0) + .03))
    keep, todo = set(), [i for i, b in enumerate(bits) if b[3][1] <= floor + .25]
    while todo:
        i = todo.pop()
        if i not in keep:
            keep.add(i)
            todo += [j for j, b in enumerate(bits) if j not in keep and np.all(b[3] < bits[i][4]) and np.all(b[4] > bits[i][3])]
    out = []
    for p in ps:
        ks = [bits[i][2] for i in keep if bits[i][0] is p]
        if ks:
            own = next(b[1] for b in bits if b[0] is p)
            g = [i for i, q in enumerate(p.f) if own[q[0]] in ks]
            out.append(p if len(g) == len(p.f) else p.like(p.v, [p.f[i] for i in g], [p.m[i] for i in g]))
    return out


def bite(c, r, rng, squash=(1, 1, 1)):
    """Jagged hole."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    v = np.array([tuple(q.co) for q in bm.verts]) * rng.uniform(.72, 1.18, (len(bm.verts), 1)) * r * np.array(squash) + c
    f = [tuple(q.index for q in g.verts) for g in bm.faces]
    bm.free()
    return Part(v, f, "core")


def above(lo, hi, height, rng, cell=1.1):
    """Everything above a jagged surface; height(x, z) gives its level."""
    n = [max(2, int(np.ceil((hi[a] - lo[a]) / cell))) for a in (0, 2)]
    X, Z = np.linspace(lo[0] - .3, hi[0] + .3, n[0] + 1), np.linspace(lo[2] - .3, hi[2] + .3, n[1] + 1)
    v = [(x + rng.uniform(-.2, .2) * cell, max(.12, height(x, z) * rng.uniform(.55, 1.4)), z + rng.uniform(-.2, .2) * cell) for x in X for z in Z]
    v += [(x, 60, z) for x in X for z in Z]
    s, k = n[1] + 1, len(X) * len(Z)
    f = [q for i in range(n[0]) for j in range(n[1]) for a in [i * s + j] for q in ((a, a + 1, a + s + 1), (a, a + s + 1, a + s), (k + a + s, k + a + s + 1, k + a + 1, k + a))]
    rim = [j for j in range(s)] + [i * s + n[1] for i in range(1, n[0] + 1)] + [n[0] * s + j for j in range(n[1] - 1, -1, -1)] + [i * s for i in range(n[0] - 1, 0, -1)]
    f += [(rim[i], k + rim[i], k + rim[(i + 1) % len(rim)], rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    return Part(v, f, "core")


def shatter(ps, n, rng):
    """Splits parts into n groups along random planes; together they are exactly the whole building."""
    lo, hi = np.min([p.lo for p in ps], 0), np.max([p.hi for p in ps], 0)
    d = hi - lo
    cell = (np.prod(d) / n) ** (1 / 3)
    g = np.maximum(1, np.round(d / cell)).astype(int)
    seeds = np.array([lo + (np.array(i) + .5 + rng.uniform(-.28, .28, 3)) * d / g for i in np.ndindex(*g)])
    groups = [[] for _ in seeds]
    cells = {}

    def make(i):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((lo + hi) / 2 + np.array(v.co) * (d + 2))
        for j, s in enumerate(seeds):
            if j != i and np.linalg.norm(s - seeds[i]) < cell * 3.2:
                r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((s + seeds[i]) / 2), plane_no=Vector(s - seeds[i]), clear_outer=True)
                e = [q for q in r["geom_cut"] if isinstance(q, bmesh.types.BMEdge)]
                if e:
                    bmesh.ops.contextual_create(bm, geom=e)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        c = Part([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], "core")
        bm.free()
        return c
    for p in ps:
        near = np.argmin(((p.v[:, None] - seeds[None]) ** 2).sum(-1), 1)
        used = np.unique(near)
        if len(used) == 1 or not p.closed or np.max(p.hi - p.lo) < cell * .75:
            groups[np.argmin(((seeds - (p.lo + p.hi) / 2) ** 2).sum(1))].append(p)
            continue
        for i in range(len(seeds)):
            if i not in cells:
                cells[i] = make(i)
            q = cut(p, cells[i], "INTERSECT")
            if q:
                groups[i].append(q)
    return [g for g in groups if g]


# --- export -----------------------------------------------------------------------------------------------------------
def clip(poly, k, sign, at):
    """Keeps the side of a convex polygon where sign * row[k] >= sign * at."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        da, db = sign * (a[k] - at), sign * (b[k] - at)
        if da >= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * da / (da - db))
    return np.array(out)


def layout(p):
    """Yields triangles as rows (x, y, z, nx, ny, nz, u, v), with polygons split where a strip ends."""
    v = p.v
    fn = []
    faces, mats = [], []
    for q, m in zip(p.f, p.m):
        if len(q) > 4:
            bm = bmesh.new()
            vs = [bm.verts.new(v[i]) for i in q]
            for i, b in enumerate(vs):
                b.index = i
            bm.faces.new(vs)
            bm.normal_update()
            bmesh.ops.triangulate(bm, faces=bm.faces[:], ngon_method="BEAUTY")
            for t in bm.faces:
                faces.append(tuple(q[b.index] for b in t.verts)), mats.append(m)
            bm.free()
        else:
            faces.append(q), mats.append(m)
    for q in faces:
        a = v[list(q)]
        n = np.cross(a[1] - a[0], a[2] - a[0]) if len(q) == 3 else np.cross(a[2] - a[0], a[3] - a[1])
        fn.append(n / 2)
    fn = np.array(fn)
    ln = np.linalg.norm(fn, axis=1)
    unit = fn / np.maximum(ln, 1e-12)[:, None]
    around = {}
    for i, q in enumerate(faces):
        for c in q:
            around.setdefault(c, []).append(i)
    cos = np.cos(np.radians(p.smooth)) if p.smooth else 2
    local = (v - p.t) @ p.r
    ext = np.linalg.norm(p.r[:, 0])
    out = []
    lo, hi = local.min(0), local.max(0)
    for i, (q, s) in enumerate(zip(faces, mats)):
        if ln[i] < 1e-7:
            continue
        ns = []
        for c in q:
            g = [j for j in around[c] if unit[j] @ unit[i] > cos]
            ns.append(norm(fn[g].sum(0)) if g else unit[i])
        y0, h = STRIPS[s]
        hm = h / PPM
        L, n = local[list(q)], unit[i] @ p.r
        mode = p.mode
        if mode == "sheet":
            r, c, g = p.data
            idx = [k % (r * c) for k in q]
            du = np.linalg.norm(g[:, 1:] - g[:, :-1], axis=2).max(0)
            cu = np.r_[0, np.cumsum(du)]
            uv = np.array([(cu[k % c], (1 - k // c / (r - 1)) * hm) for k in idx])
        elif mode == "tube" and s in ("log", "accent", "wood", "metal", "trim", "glow", "stone", "big", "leaf"):
            pts, ref = p.data
            uv, cum = [], np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            for x in L:
                best = min(((np.linalg.norm(x - (a + (b - a) * t)), k, t) for k, (a, b) in enumerate(zip(pts, pts[1:])) for t in [np.clip((x - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)]))
                k, t = best[1], best[2]
                T = norm(pts[k + 1] - pts[k])
                X = norm(np.cross(T, ref))
                e = x - pts[k] - T * ((x - pts[k]) @ T)
                uv.append((cum[k] + t * (cum[k + 1] - cum[k]), np.arctan2(e @ X, e @ np.cross(X, T)) / (2 * np.pi)))
            uv = np.array(uv)
            uv[:, 1] = uv[0, 1] + (uv[:, 1] - uv[0, 1] + .5) % 1 - .5
            uv[:, 1] = np.abs((uv[:, 1] * 2) % 2 - 1) * hm  # mirrored, so no seam
        elif mode == "beam" and s in ("wood", "log", "trim", "metal", "accent", "big", "stone"):
            a = int(np.argmax(hi - lo))
            if abs(n[a]) > .8:
                o = [k for k in range(3) if k != a]
                uv = np.c_[L[:, o[0]], (L[:, o[1]] - lo[o[1]])]
            else:
                o = [k for k in range(3) if k != a]
                b = o[0] if abs(n[o[0]]) < abs(n[o[1]]) else o[1]
                w = max(hi[b] - lo[b], .02)
                pl = .25 if s == "wood" else hm
                cnt = int(np.clip(round(w / pl), 1, hm / pl))
                k0 = int(abs(np.sum(p.t) * 7.3)) % max(1, int(hm / pl) - cnt + 1)
                uv = np.c_[L[:, a] + (p.t[0] + p.t[2]) * 1.7, (k0 + np.clip((L[:, b] - lo[b]) / w, .02, .98) * cnt) * pl]
        elif mode == "cyl" and abs(n[1]) < .82 or mode == "cone" and abs(n[1]) < .98:
            R = p.data
            per = max(1, round(2 * np.pi * R / 4)) * 4 / (2 * np.pi)
            a = np.arctan2(L[:, 0], L[:, 2])
            far = np.hypot(L[:, 0], L[:, 2]) > 1e-4
            r0 = a[far][0]
            a = r0 + (a - r0 + np.pi) % (2 * np.pi) - np.pi
            a[~far] = a[far].mean()
            slope = 1 / max(np.hypot(n[0], n[2]), .25)
            uv = np.c_[a * per, L[:, 1] * slope]
        else:
            if abs(n[1]) > .75 and s not in ("roof", "thatch"):
                uv = L[:, [0, 2]]
            else:
                t = norm(np.cross(UP, n)) if abs(n[1]) < .999 else np.array([1.0, 0, 0])
                uv = np.c_[L @ t, L @ np.cross(n, t)]
        if s in ("trim", "cloth", "glow", "accent", "metal", "glass", "log") and mode not in ("beam", "tube", "sheet"):  # narrow strips: fit instead of repeat
            span = np.ptp(uv[:, 1])
            if s == "glass":
                uv = (uv - uv.min(0)) / np.maximum(np.ptp(uv, 0), 1e-6) * (.5 * max(1, round(np.ptp(uv[:, 0]) / .5)), .5)
            elif span > hm or s == "trim":
                uv[:, 1] = (uv[:, 1] - uv[:, 1].min()) / max(span, 1e-6) * min(hm, max(span, hm * .5))
            else:
                uv[:, 1] -= uv[:, 1].min()
        rows = np.c_[v[list(q)], ns, uv]
        k0, k1 = int(np.floor(uv[:, 1].min() / hm + 1e-4)), int(np.ceil(uv[:, 1].max() / hm - 1e-4))
        for k in range(k0, max(k1, k0 + 1)):
            g = rows
            if k > k0:
                g = clip(g, 7, 1, k * hm)
            if k < k1 - 1 and len(g):
                g = clip(g, 7, -1, (k + 1) * hm)
            if len(g) < 3:
                continue
            g = g.copy()
            t = np.clip((g[:, 7] - k * hm) / hm, 0, 1)
            g[:, 7] = (y0 + 3 + (1 - t) * (h - 6)) / H
            g[:, 6] /= 4
            for j in range(1, len(g) - 1):
                tri = g[[0, j, j + 1]]
                if np.linalg.norm(np.cross(tri[1, :3] - tri[0, :3], tri[2, :3] - tri[0, :3])) > 1e-6:
                    out.append(tri)
    return out


DIRS = []
for _i in range(18):  # even spread over the half sphere, weighted towards the normal
    _z, _a = np.sqrt(1 - (_i + .5) / 18), _i * 2.39996
    DIRS.append((np.sqrt(1 - _z * _z) * np.cos(_a), np.sqrt(1 - _z * _z) * np.sin(_a), _z))
DIRS = np.array(DIRS)


def scene(ps, ground=True):
    v, f, o = [], [], 0
    for p in ps:
        v += [tuple(q) for q in p.v]
        f += [tuple(i + o for i in q) for q in p.f]
        o += len(p.v)
    if ground:
        v += [(-60, -.01, -60), (-60, -.01, 60), (60, -.01, 60), (60, -.01, -60)]
        f.append((o, o + 1, o + 2, o + 3))
    return BVHTree.FromPolygons(v, f)


ROOMS = []  # shafts lit by fire: (x, z, radius, bottom, top, [places of the fires])


def firelight(a):
    """How much of the light of fires falls on the vertices (position, normal) inside the towers, 0 to 1."""
    out = np.zeros(len(a))
    for x, z, r, lo, hi, fires in ROOMS:
        o = np.c_[a[:, 0] - x, a[:, 2] - z]
        d = np.hypot(o[:, 0], o[:, 1])
        away = (o[:, 0] * a[:, 3] + o[:, 1] * a[:, 5]) / np.maximum(d, .01) > .3
        k = np.full(len(a), .22)
        for f in fires:
            v = np.array(f) - a[:, :3]
            l = np.linalg.norm(v, axis=1)
            k += .7 * np.clip(1 - l / 4.5, 0, 1) ** 2 * (.4 + .6 * np.clip(np.sum(v * a[:, 3:6], 1) / np.maximum(l, .05), 0, 1))
        out = np.maximum(out, np.where((d < r + .2) & (a[:, 1] > lo - .3) & (a[:, 1] < hi - .05) & ~(away & (d > r - .3)), np.clip(k, 0, .9), 0))
    return out


def bake(ps, bvh, race, origin=(0, 0, 0), floor=.3, far=0, rough=False):
    """far: strength of the wide shadows between the towers of a great building.
    Triangles with indices, normals, UVs and baked soft shadows as vertex colour."""
    data, shades, counts = [], [], []
    for p in ps:
        t = layout(p)
        data += t
        shades += [p.shade] * (3 * len(t))
        counts.append(3 * len(t))
    a = np.array(data).reshape(-1, 8)
    tints = np.concatenate([np.full(n, sum(getattr(p, 'tint', (1, 1, 1)))) for p, n in zip(ps, counts)])
    key = np.c_[tints, np.round(a[:, :3], 4), np.round(a[:, 3:6], 3), np.round(a[:, 6:], 5), np.round(shades, 3)]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    a, sh = a[first], np.array(shades)[first]
    quick = np.concatenate([np.full(n, getattr(p, 'inner', False)) for p, n in zip(ps, counts)])[first]  # rooms: fewer rays
    warm = firelight(a)
    quick = quick | (warm > 0) | rough
    ao, seen = np.ones(len(a)), {}
    for i, row in enumerate(a):
        k = tuple(np.round(row[:6], 2))
        if k not in seen:
            n = norm(row[3:6])
            x = norm(np.cross(n, (0.31, .9, .2)))
            d = DIRS @ np.stack([x, np.cross(n, x), n])
            o = Vector(row[:3] + n * .04)
            occ, wide = 0, 0
            for q in d[::3] if far and (rough or not quick[i]) else []:
                hit = bvh.ray_cast(o, Vector(q), 16.0)[3]
                wide += (1 - hit / 16.0) / len(d[::3]) if hit is not None else 0
            d = d[::3] if quick[i] else d
            for q in d:
                hit = bvh.ray_cast(o, Vector(q), 3.5)[3]
                if hit is not None:
                    occ += 1 - hit / 3.5
            seen[k] = max(floor, (1 - 1.05 * occ / len(d)) * (1 - far * wide))
        ao[i] = seen[k]
    y = a[:, 1]
    wear = np.sin(a[:, 0] * 1.3 + a[:, 2] * .9) * .03 + np.sin(a[:, 0] * .37 - y * .8 + a[:, 2] * 1.7) * .03
    k = (ao * (1 + wear) * sh * (.80 + .20 * np.clip(y / 2.2, 0, 1)))[:, None]
    damp = np.clip(1 - y / 1.4, 0, 1)[:, None] * .5
    moss = np.array({"H": (.86, .98, .78), "N": (.85, .95, .95), "E": (.80, 1.0, .68)}[race])
    col = np.clip(k * (1 - damp + damp * moss), 0, 1)
    t = np.concatenate([np.repeat([getattr(p, 'tint', (1, 1, 1))], n, 0) for p, n in zip(ps, counts)])[first]  # water and the like
    col = col * t
    return {"v": a[:, :3] - origin, "n": a[:, 3:6], "uv": a[:, 6:], "c": np.c_[col, 1 - warm], "i": inv.reshape(-1)}


class Glb:
    def __init__(self, race, tex=""):
        self.w = GlbWriter()
        w = self.w
        w.add("samplers", {"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 33071})
        for n in ("atlas", "normal", "glow"):
            w.add("textures", {"sampler": 0, "source": w.add("images", {"uri": f"{tex}{n}_{race}.png"})})
        w.add("materials", {"name": f"building_{race}", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": .9},
                            "normalTexture": {"index": 1}, "emissiveTexture": {"index": 2}, "emissiveFactor": [1, 1, 1]})

    def node(self, name, mesh=None, pos=None, children=None, top=False):
        k = {"name": name}
        if mesh is not None:
            w = self.w
            at = {"POSITION": w.acc(mesh["v"], "VEC3", minmax=True, target=34962), "NORMAL": w.acc(mesh["n"], "VEC3", target=34962),
                  "TEXCOORD_0": w.acc(mesh["uv"], "VEC2", target=34962), "COLOR_0": w.acc(np.round(mesh["c"] * 255), "VEC4", "u1", target=34962)}
            w.j["accessors"][at["COLOR_0"]]["normalized"] = True
            k["mesh"] = w.add("meshes", {"name": name, "primitives": [{"attributes": at, "indices": w.acc(mesh["i"], "SCALAR", "<u2" if len(mesh["v"]) < 65535 else "<u4", target=34963), "material": 0}]})
        if pos is not None:
            k["translation"] = [round(float(q), 4) for q in pos]
        if children:
            k["children"] = children
        i = self.w.node(**k)
        if top:
            self.w.j["scenes"][0]["nodes"].append(i)
        return i
