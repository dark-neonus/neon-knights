"""Shared tools for the race builders: Human pipeline reuse, race atlas, sculpted shapes, cloth, writing files."""
import json, os, shutil, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
sys.path[:0] = [HERE, SRC + "/base"]
import atlas, shapes as S
from gltf import GlbWriter, Gltf
from forms import FORMS, SUFFER, shade, veil
from rig import BASE, BONES, IDX, OUTFIT, PARENT, Rig, add_skeleton, animate, norm, rot, swing, write_clips


class _Human:
    pass


def _human():
    """The definitions of human.py without its last part, which writes the Human files."""
    path = HERE + "/human.py"
    head, mark, _ = open(path).read().partition("\nos.makedirs(OUT")
    if not mark:
        raise RuntimeError("human.py changed: cannot find where it starts writing")
    ns = {"__file__": path, "__name__": "human_units"}
    exec(compile(head, path, "exec"), ns)
    h = _Human()
    h.__dict__.update(ns)
    return h


U = _human()
B = {b: m[:3, 3] for b, m in U.rig.bind.items() if b in IDX}
HEAD = U.HEAD


def pick(lod, *a):
    """The value for this level of detail; the last one serves the levels after it."""
    return a[min(lod, len(a) - 1)]


def strip(p):
    """A piece without bone weights, ready to be merged into a weapon."""
    return {**p, "w": None}


KINDS = {"steel": "metal", "darksteel": "metal", "gold": "metal", "leather": "leather", "wood": "wood", "cloth": "cloth", "quarter": "cloth", "hair": "hair"}  # handiwork on the tiles, see atlas.detail


# --- atlas: same layout and tile names as the Humans, so shared shapes work, but every race has its own colours ------------
def paint(name, look, rng, kinds={}):
    """look = (rgb, pattern, contrast, tint)."""
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    col, pattern, amount, tint = look
    noise = atlas.noise
    soft, fine = noise(n, 5, rng) * .6 + noise(n, 20, rng) * .4, noise(n, 80, rng)
    rgb = np.array(col)[None, None] * np.ones((n, n, 1))
    shade = 1 + amount * (soft - .5) * 1.4
    if pattern == "rust":
        spots = np.clip((noise(n, 9, rng) * .6 + noise(n, 34, rng) * .4 - .5) * 6, 0, 1)[..., None]
        rgb = rgb * (1 - spots) + np.array([.40, .20, .10]) * spots
        shade += .18 * (fine - .5)
    elif pattern == "grain":  # fibres along v
        shade += amount * (np.repeat(noise(n, 44, rng)[:1], n, 0) - .5) + .1 * (fine - .5)
    elif pattern == "bark":
        ridge = np.abs(np.sin((x * 7 + .55 * noise(n, 6, rng) + .2 * noise(n, 24, rng)) * np.pi))
        shade = .5 + .75 * ridge ** .6 + .25 * (soft - .5)
    elif pattern == "weave":
        shade += .07 * (((x * 64).astype(int) + (y * 64).astype(int)) % 2) - .25 * np.clip(noise(n, 14, rng) - .62, 0, 1) * 3 * amount
    elif pattern == "leaf":
        rib = np.abs((x * 4) % 1 - .5)
        vein = np.abs(((y * 10 + rib * 3) % 1) - .5)
        shade += .28 * (rib < .035) + .14 * (vein < .08)
    elif pattern == "metal":
        shade += .16 * (np.repeat(noise(n, 48, rng)[:, :1], n, 1) - .5) + .1 * (noise(n, 40, rng) > .86)
    elif pattern == "rings":
        shade = .55 + .6 * np.abs(np.sin(x * 32 * np.pi + (np.floor(y * 40) % 2) * np.pi / 2)) * np.abs(np.sin(y * 40 * np.pi))
    a = np.full((n, n), float(tint))
    rgb = np.clip(rgb * shade[..., None], 0, 1)
    return np.dstack([atlas.detail(kinds[name], rgb, rng) if name in kinds else rgb, a])


def build_atlas(path, looks, recolour):
    """recolour: rectangle -> (texture file, function on its rgb)."""
    import subprocess
    rng = np.random.default_rng(5)
    a = np.zeros((atlas.SIZE, atlas.SIZE, 4))
    for k, (f, fn) in recolour.items():
        x, y, w = atlas.RECT[k]
        a[y:y + w, x:x + w, :3] = np.clip(fn(atlas.load(f, w)), 0, 1)
    for t in atlas.TILES:
        if t not in recolour:
            x, y, w = atlas.RECT[t]
            a[y:y + w, x:x + w] = paint(t, looks[t], rng, KINDS | looks.get("kinds", {}))
    a[..., 3] = 1 - .8 * a[..., 3]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{atlas.SIZE}x{atlas.SIZE}", "-i", "-", path],
                   input=(np.clip(a, 0, 1) * 255).astype("u1").tobytes(), check=True)


def graded(rgb, col, keep=.35, gain=1.0):
    """Pulls a texture towards one colour and keeps its light and dark."""
    l = (rgb @ [.3, .59, .11])[..., None]
    return (rgb * keep + np.array(col) * l * 2 * (1 - keep)) * gain


# --- sculpted shapes: distance functions turned into a mesh ---------------------------------------------------------------
def ell(p, c, r):
    r = np.array(r, float)
    q = (p - np.array(c, float)) / r
    k = np.linalg.norm(q, axis=-1)
    return (k - 1) * r.min()


def cap(p, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + ((ra if rb is None else rb) - ra) * t)


def block(p, c, h, r=.01):
    q = np.abs(p - np.array(c, float)) - (np.array(h, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def join(k, *d):
    out = d[0]
    for e in d[1:]:
        h = np.clip(.5 + .5 * (e - out) / k, 0, 1)
        out = e + (out - e) * h - k * h * (1 - h)
    return out


def carve(k, d, e):
    return -join(k, -d, e)


def mirrored(p):
    return np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)


def sculpt(fn, lo, hi, cell, target, mat, w, smooth=45, tint=0.0):
    """Mesh of fn < 0 (surface nets), collapsed to target triangles. mat: tile name or function(centres, normals) -> names.
    w: bone name or function(points) -> weights."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    P = lo + np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1) * cell
    d = fn(P)
    d[[0, -1]] = d[:, [0, -1]] = d[:, :, [0, -1]] = np.maximum(d.max(), cell)  # always closed
    inside = d < 0
    acc, cnt = np.zeros((*(n - 1), 3)), np.zeros(n - 1)
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = lambda c: tuple(slice(c[q], n[q] - 1 + c[q]) for q in range(3))
    for a in corner:
        for ax in range(3):
            if a[ax]:
                continue
            b = tuple(1 if q == ax else a[q] for q in range(3))
            da, db = d[cut(a)], d[cut(b)]
            x = inside[cut(a)] != inside[cut(b)]
            t = np.where(x, da / np.where(x, da - db, 1), 0)
            pt = np.broadcast_to(np.array(a, float), (*(n - 1), 3)).copy()
            pt[..., ax] += t
            acc += pt * x[..., None]
            cnt += x
    ids = np.full(n - 1, -1)
    on = cnt > 0
    ids[on] = np.arange(on.sum())
    v = lo + (np.argwhere(on) + acc[on] / cnt[on][:, None]) * cell
    f = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        sl = [slice(1, -1)] * 3
        sl[ax] = slice(0, -1)
        up = [slice(1, -1)] * 3
        up[ax] = slice(1, None)
        for flip in (False, True):
            i = np.argwhere((inside[tuple(sl)] != inside[tuple(up)]) & (inside[tuple(sl)] != flip))
            i[:, b] += 1
            i[:, c] += 1
            e, g = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[c]
            q = [ids[tuple((i - x).T)] for x in (e + g, g, 0 * e, e)]
            q = q[::-1] if flip else q
            f += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    f = np.concatenate(f)
    one = np.zeros((len(v), len(BONES)))
    one[:, 0] = 1
    p = U.decimate({"v": v, "f": f, "uv": np.zeros((len(f), 3, 2)), "w": one, "tint": np.full(len(f), float(tint)), "smooth": smooth}, target)
    return skin({**p, "uv": planar(p, mat)}, w)


def planar(p, mat):
    t = p["v"][p["f"]]
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ax = np.abs(nn).argmax(1)
    names = np.full(len(t), mat) if isinstance(mat, str) else mat(t.mean(1), nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12))
    lo, size = p["v"].min(0), np.ptp(p["v"], axis=0).max()
    q = (t - lo) / size
    uv = np.empty((len(t), 3, 2))
    for a, (u, v) in enumerate(((2, 1), (0, 2), (0, 1))):
        uv[ax == a] = q[ax == a][:, :, [u, v]]
    for m in np.unique(names):
        uv[names == m] = atlas.remap(uv[names == m], m)
    return uv


def skin(p, w):
    if isinstance(w, str):
        return S.rigid(p, w)
    return {**p, "w": w(p["v"])}


def between(b0, b1, y0, y1, axis=1):
    """Weights that pass from bone b0 to b1 while the coordinate goes from y0 to y1."""
    def fn(v):
        t = np.clip((v[:, axis] - y0) / (y1 - y0), 0, 1)
        w = np.zeros((len(v), len(BONES)))
        w[:, IDX[b0]] = 1 - t
        w[:, IDX[b1]] += t
        return w
    return fn


SPINE = [("pelvis", 1.02), ("spine_01", 1.12), ("spine_02", 1.24), ("spine_03", 1.38)]


def trunk(v):
    """Weights along the spine by height."""
    w = np.zeros((len(v), len(BONES)))
    ys = [y for _, y in SPINE]
    for i, (b, _) in enumerate(SPINE):
        w[:, IDX[b]] = np.interp(v[:, 1], ys, np.eye(len(SPINE))[i])
    return w


def cloth(rows, mat, thick=.003, **k):
    """Open sheet seen from both sides. The back lies a little behind the front, so that neither shades the other."""
    a = S.grid(rows, mat, **{"closed": False, **k})
    v, f = a["v"], a["f"]
    n = np.zeros_like(v)
    np.add.at(n, f.ravel(), np.repeat(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), 3, 0))
    b = {**a, "v": v - thick * n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), "f": f[:, ::-1], "uv": a["uv"][:, ::-1]}
    return S.merge([a, b])


# --- tubes and cloth ----------------------------------------------------------------------------------------------------
def sweep(path, radius, segs, mat, w, flat=1.0, caps=True, up=(0, 0, 1), **k):
    """Tube along a path. radius: one per point (or a number); flat < 1 squeezes it along the second axis."""
    path = np.array(path, float)
    r = np.broadcast_to(np.asarray(radius, float), len(path))
    t = np.gradient(path, axis=0)
    rows = []
    ref = np.array(up, float)
    for c, d, q in zip(path, t, r):
        d = norm(d)
        x = norm(np.cross(d, ref if abs(d @ norm(ref)) < .97 else [1.0, 0, 0]))
        z = np.cross(x, d)
        ref = z
        rows.append([c + q * (np.sin(a) * x + flat * np.cos(a) * z) for a in np.arange(segs) * 2 * np.pi / segs])
    return skin(S.grid(rows, mat, cap=(caps, caps), **{"smooth": 60, **k}), w)


def spike(a, b, r, mat, w, segs=4, **k):
    """Closed cone from a to its tip b."""
    a, b = np.array(a, float), np.array(b, float)
    d = norm(b - a)
    x = norm(np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [0, 1.0, 0]))
    z = np.cross(x, d)
    ring = np.array([a + r * (np.sin(q) * x + np.cos(q) * z) for q in np.arange(segs) * 2 * np.pi / segs])
    f = [(i, (i + 1) % segs, segs) for i in range(segs)]
    p = S.piece(np.vstack([ring, b]), f, np.array([[(0, 1), (1, 1), (.5, 0)]] * segs), mat, smooth=k.get("smooth", 50), tint=k.get("tint", 0.0))
    return skin(p, w)


def plate(points, thick, mat, w, bulge=0.0, back=None, tint=0.0, smooth=30):
    """Flat outline in the XY plane (counter-clockwise seen from +Z) with thickness and a raised middle, faces +Z."""
    o = np.array(points, float)
    n, c = len(o), o.mean(0)
    v = np.vstack([np.c_[o, np.zeros(n)], np.c_[o, np.full(n, -thick)], [[*c, bulge]], [[*c, -thick + bulge * .8]]])
    f = [(i, (i + 1) % n, 2 * n) for i in range(n)] + [t for i in range(n) for t in ((i, n + i, n + (i + 1) % n), (i, n + (i + 1) % n, (i + 1) % n))]
    g = [(n + (i + 1) % n, n + i, 2 * n + 1) for i in range(n)]
    lo, size = o.min(0), np.ptp(o, axis=0)
    uv = lambda q: np.clip(np.stack([(v[q][..., 0] - lo[0]) / size[0], 1 - (v[q][..., 1] - lo[1]) / size[1]], -1), 0, 1)
    f, g = np.array(f), np.array(g)
    p = S.merge([S.piece(v, f, uv(f), mat, tint=tint, smooth=smooth), S.piece(v, g, uv(g), back or mat, tint=0 if back else tint, smooth=smooth)])
    return skin(p, w) if w else p


def leaf(length, width, mat, bend=.25, tint=0.0, tip=.62, n=3):
    """Pointed leaf from the origin along +Y, curving towards +Z, folded along its rib. Seen from both sides."""
    rows = []
    for i in range(n + 1):
        t = i / n
        hw = width / 2 * (np.sin(np.pi * t ** tip) ** .8 if 0 < t < 1 else (.18 if t == 0 else .0))
        y, z = length * np.sin(t * bend * 2) / (bend * 2), length * (1 - np.cos(t * bend * 2)) / (bend * 2)
        rows.append([(-hw, y, z + hw * .25), (0, y, z), (hw, y, z + hw * .25)])
    return cloth(np.array(rows)[::-1], mat, tint=tint, smooth=30)


def aim(origin, y, z):
    """Matrix that puts +Y and +Z of a piece along the given directions."""
    y = norm(np.array(y, float))
    z = np.array(z, float)
    z = norm(z - y * (z @ y))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, z), y, z, origin
    return m


def legs_follow(v, y0, y1, most):
    """Cloth below y1 follows the thighs, more towards y0."""
    down, side = np.clip((y1 - v[:, 1]) / (y1 - y0), 0, 1), np.clip(v[:, 0] / .07, -1, 1)
    w = trunk(v)
    leg = np.clip(2.2 * down, 0, most)
    w *= (1 - leg)[:, None]
    w[:, IDX["thigh_l"]] += leg * (.5 + side / 2)
    w[:, IDX["thigh_r"]] += leg * (.5 - side / 2)
    return w


def ragged(p, y, depth, rng, slits=0):
    """Tears the hem of cloth: corners at height y or below move up or down at random."""
    v = p["v"].copy()
    low = np.flatnonzero(v[:, 1] < y)
    key = {}
    for i in low:
        k = tuple(np.round(v[i], 3))
        key.setdefault(k, rng.uniform(-.35, 1) * depth)
        v[i, 1] += key[k]
    return {**p, "v": v}


def cape(y0, y1, w0, w1, z0, z1, segs, rows, mat="cloth", tint=0.0, tear=0.0, seed=1, curl=.35, folds=.02, collar=True):
    """Cloth on the back from the shoulders at y1 down to y0. Widths are half widths."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(rows + 1):
        t = i / rows
        hw, z = w1 + (w0 - w1) * t ** .8, z1 + (z0 - z1) * t ** 1.3
        r = []
        for k in range(segs + 1):
            a = 2 * k / segs - 1
            f = folds * (0.3 + t) * (1 if k % 2 else -1)
            y = y1 + (y0 - y1) * t + (.05 * (1 - a * a) if i == 0 and collar else 0)
            if i == rows:
                y += tear * rng.uniform(-.3, 1) * (1.6 if k % 2 else .4)
            r.append((a * hw, y, z + curl * hw * a * a * (1 - .5 * t) + f))
        out.append(r)
    p = cloth(np.array(out)[::-1], mat, tint=tint, smooth=65)
    w = legs_follow(p["v"], y0, .98, .55)
    top = np.clip((p["v"][:, 1] - 1.2) / .1, 0, 1)[:, None]
    w *= 1 - top
    w[:, IDX["spine_03"]] += top[:, 0]
    return {**p, "w": w}


def slim(p, k, bones=("upperarm", "lowerarm", "thigh", "calf", "spine_01", "spine_02", "spine_03", "pelvis", "neck_01")):
    """Thins a skinned piece around the axes of its bones."""
    ends = {"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}
    out = np.zeros_like(p["v"])
    for i, b in enumerate(BONES):
        w = p["w"][:, i:i + 1]
        if not w.any():
            continue
        base = b[:-2] if b[-2:] in ("_l", "_r") else b
        if base in bones:
            a = B[b]
            d = norm(B[ends[base] + b[-2:]] - a) if base in ends else np.array([0, 1.0, 0])
            r = p["v"] - a
            along = np.outer(r @ d, d)
            q = a + along + (r - along) * (k if base in ends else (k + 1) / 2)
        elif base in ("clavicle",):
            q = p["v"] * [k * .5 + .5, 1, k]
        else:
            q = p["v"]
        out += w * q
    return {**p, "v": out}


# --- writing ------------------------------------------------------------------------------------------------------------
BUDGET = (4000, 1200, 300)
GIANTS = (4400, 1700, 620)  # the few that stand far above the men; their skins cannot be collapsed as far

GENERAL, GENERAL_RIDES = (5400, 1900, 640), (7600, 2700, 900)  # one for each group


def keep(p):
    """Marks weapons and shields, whose thin symmetrical shapes break when collapsed."""
    return {**p, "keep": True}


def shrink(p, target):
    """decimate, but corners that the collapse throws outside the piece return to its nearest corner."""
    q = U.decimate(p, target)
    v = q["v"].copy()
    for i in np.flatnonzero(((v < p["v"].min(0) - .01) | (v > p["v"].max(0) + .01)).any(1)):
        v[i] = p["v"][((p["v"] - v[i]) ** 2).sum(1).argmin()]
    return {**q, "v": v}


def fit_budget(ps, budget):
    """Pack pieces come with a triangle target: (piece, target). Over budget those shrink first, because generated pieces are
    already simple; then everything but the pieces marked keep."""
    ps = [x if isinstance(x, tuple) else (x, 0) for x in ps]
    soft = np.array([t > 0 for _, t in ps])
    fixed = np.array(["keep" in p for p, _ in ps])
    ps = [shrink(p, t) if t else p for p, t in ps]
    n = np.array([len(p["f"]) for p in ps], float)
    if n.sum() <= budget:
        return ps
    if n[~soft].sum() + .55 * n[soft].sum() > budget:
        soft = ~fixed
    share, goal = np.where(soft, n ** .75, 0), budget - n[~soft].sum()
    for _ in range(14):
        got = [shrink(p, max(4, int(g))) if s else p for p, g, s in zip(ps, np.minimum(share / share.sum() * goal, n), soft)]
        total = sum(len(p["f"]) for p in got)
        if total <= budget:
            return got
        goal -= (total - budget) * 1.1
    raise RuntimeError(f"over budget: {n[fixed].sum()} fixed of {n.sum()} for {budget}")


# --- automatic levels of detail: only the finest model is made by hand ------------------------------------------------------
PIKE = (5000, 1300, 320)
SMALL = (0, .075, .15)  # metres: smaller pieces are not seen at that level
HEADS = .2  # guaranteed share of the head and helmet


def tag(ps, part):
    """head: guaranteed share of the budget; gear: never dropped or collapsed."""
    out = []
    for x in ps:
        p, t = x if isinstance(x, tuple) else (x, 0)
        p = {**p, "part": part}
        out.append((keep(p), 999) if part == "gear" else (p, t or 999))
    return out


def loft(rows, mat, near=None, far=None, fat=1.0, **k):
    """S.grid which the coarser levels rebuild from fewer rows and columns (near, far), so its outline stays."""
    rows = np.asarray(rows, float)
    return {**S.grid(rows, mat, **k), "loft": (rows.shape[:2], mat, k, (near, far), fat)}


def coarse(p, lod):
    (r, s), mat, k, goals, fat = p["loft"]
    if goals[lod - 1] is None:
        return p
    nr, ns = goals[lod - 1]
    rows = p["v"][:r * s].reshape(r, s, 3)
    ri = np.unique(np.linspace(0, r - 1, nr).round().astype(int))
    si = np.arange(ns) * s // ns if k.get("closed", True) else np.unique(np.linspace(0, s - 1, ns).round().astype(int))
    rows = rows[np.ix_(ri, si)]
    if lod == 2 and fat != 1:
        mid = rows.mean(1, keepdims=True)
        rows = mid + (rows - mid) * fat
    q = S.grid(rows, mat, **k)
    return {**p, "v": q["v"], "f": q["f"], "uv": q["uv"], "tint": q["tint"], "w": np.repeat(p["w"][:1], len(q["v"]), 0)}


def core(mat, width, bone="spine_02"):
    """A plain trunk that only the farthest level shows, where thin armour and ribs are gone."""
    return (keep(sweep([(0, 1.0, -.02), (0, 1.22, -.01), (0, 1.45, -.02)], [width * .9, width, width * .85], 5, mat, bone, flat=.7)) | {"far": 2, "part": "gear"}, 999)


def auto_level(made, lod, budget):
    """Level 1 or 2 from the pieces of level 0: small ones go, lofts are rebuilt, the rest is collapsed."""
    k = 1.0
    while True:
        head, rest = [], []
        for x in made:
            p = x[0] if isinstance(x, tuple) else x
            part, size = p.get("part"), np.ptp(p["v"][np.unique(p["f"])], axis=0).max()
            if p.get("far", 0) > lod or part != "gear" and size < SMALL[lod] * k * (.5 if part == "head" else 1) or lod > p.get("last", 9):
                continue
            p = coarse(p, lod) if "loft" in p else p
            (head if part == "head" else rest).append(p)
        n = np.array([len(p["f"]) for p in head], float) ** .75
        head = [shrink(p, max(4, int(HEADS * budget * q / n.sum()))) for p, q in zip(head, n)]
        try:
            return fit_budget([keep(p) for p in head] + [p if "keep" in p else (p, 9999) for p in rest], budget)
        except RuntimeError:
            if k > 4:
                raise
            k *= 1.2  # too many pieces for the budget: drop more of the small ones


def held(rig, uid, ps, bone, clip, frame, at):
    """Places pieces on a bone so that they stand as at(joint positions) says, a matrix in the man's own space, at that moment of the clip."""
    form = FORMS[uid].fit(rig)
    form.probe = {"pos": np.array([[0, 1.0, 0]]), "j": np.array([[1, 1]]), "w": np.array([[1.0, 0]])}  # one point, to put no feet on the ground
    pose = form.clips(rig, rig.made, [clip] * 6)[1][clip][0][frame]
    i = IDX[bone]
    m = np.linalg.inv(pose[i]) @ at(lambda b: pose[IDX[b]][:3, :3] @ form.p1[IDX[b]] + pose[IDX[b]][:3, 3])
    return [S.rigid({**p, "v": form.p0[i] + (p["v"] @ m[:3, :3].T + m[:3, 3] - form.p1[i]) / form.s[i]}, bone) for p in ps]


def add_mesh(w, name, d):
    """Like the Human one, but TEXCOORD_1.y is 1 on glowing parts (the glow tile). Flames (tint 3) carry their height in COLOR.b."""
    x, y, s = atlas.RECT["glow"]
    u = d["uv"] * atlas.SIZE
    d["tint"] = d["tint"].astype(float)
    lit = d["tint"] > 1.5  # tint 2 makes any tile shine, 1.5 to 2 a little
    shine = np.where(lit, np.clip((d["tint"] - 1.5) * 2, 0, 1), 0)
    fire = d["tint"] > 2.5
    tip = np.where(fire, np.clip(1 - (d["uv"][:, 1] * atlas.SIZE % 256 - 4) / 248, 0, 1), 0)
    d["tint"][lit] = 0
    glow = np.maximum(((u >= [x, y]) & (u <= [x + s, y + s])).all(1), shine).astype(float)
    a = {"POSITION": w.acc(d["pos"], "VEC3", minmax=True, target=34962), "NORMAL": w.acc(d["nor"], "VEC3", target=34962),
         "TEXCOORD_0": w.acc(d["uv"], "VEC2", target=34962), "TEXCOORD_1": w.acc(np.c_[d["tint"], glow], "VEC2", target=34962), "COLOR_0": w.acc(toned(d, shade(d, glow, tip)), "VEC4", target=34962)}
    if "near" in d:  # place on the picture of baked shade
        a["TEXCOORD_2"] = w.acc(d["near"], "VEC2", target=34962)
    if d.get("j") is not None:
        z = np.zeros((len(d["pos"]), 2))
        a["JOINTS_0"], a["WEIGHTS_0"] = w.acc(np.c_[d["j"], z], "VEC4", "u1", target=34962), w.acc(np.c_[d["w"], z], "VEC4", target=34962)
    mat = 0 if w.j.get("materials") else w.add("materials", {"name": "atlas", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.8}})
    return w.add("meshes", {"name": name, "primitives": [{"attributes": a, "indices": w.acc(d["idx"], "SCALAR", "<u4", target=34963), "material": mat}]})


def toned(d, col):
    """Units on a kit: "lift" keeps their shade from going black, "tone" (colour a) darkens from top to bottom."""
    if "lift" in d:
        col[:, 0], col[:, 1], col[:, 3] = np.maximum(col[:, 0], d["lift"]), np.minimum(col[:, 1] * 1.5, 1), d["tone"]
    return col


def arm_piece(ps, bones, side, m):
    """Faces that follow the given arm bones, in frame m. Shoulder guards, weapons and shields stay behind."""
    inv, out = np.linalg.inv(m), []
    for p in ps:
        k = p["w"][:, [IDX[f"{b}_{side}"] for b in bones]].sum(1) > .6
        q = U.cut(p, k) if k.any() and ("keep" not in p or "skin" in p) else {"f": []}
        if len(q["f"]):
            out.append({**q, "v": p["v"] @ inv[:3, :3].T + inv[:3, 3]})
    d = U.pack(out)
    d["j"] = None
    return d


def write_arms(path, ps):
    """First-person arms in the same frames as the Human ones: fist in its grip frame, arm from the wrist to the elbow along +Z."""
    w = GlbWriter()
    for s, grip in (("r", U.GR), ("l", U.GL)):
        z = norm(B["lowerarm_" + s] - B["hand_" + s])
        x = norm(np.cross(grip[:3, 1], z))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, B["hand_" + s]
        at = (np.linalg.inv(grip) @ np.append(B["hand_" + s], 1))[:3]
        w.j["scenes"][0]["nodes"].append(w.node(name="hand_" + s, mesh=add_mesh(w, "hand_" + s, arm_piece(ps, ["hand"], s, grip))))
        w.j["scenes"][0]["nodes"].append(w.node(name="arm_" + s, translation=at.tolist(), mesh=add_mesh(w, "arm_" + s, arm_piece(ps, ["lowerarm", "upperarm"], s, m))))
    w.save(path)


def old_clips(out, meta):
    """Clips of single units from the last build, so that one unit can be made again without the others."""
    if not os.path.exists(out + "/clips.bin"):
        return {}
    rows = np.fromfile(out + "/clips.bin", "<f4").reshape(-1, len(BONES), 3, 4)
    got = {}
    for n, c in meta.get("clips", {}).items():
        if n[0] == "u" and n[1:3].isdigit() or n.startswith(("ride_", "giant_", "pike_")):
            m = np.tile(np.eye(4), (c["frames"], len(BONES), 1, 1))
            m[:, :, :3] = rows[c["start"]:c["start"] + c["frames"]]
            got[n] = m, c["loop"]
    return got


def lift_face(a, at, uv, f):
    """Hair and beard shade a face in dirty spots: on the hero's face and skin only an eighth of the baked shade stays."""
    lo, hi = atlas.remap(np.array([[0.0, 0.0], [1.0, 1.0]]), "face")
    skin = ((uv >= lo - .001) & (uv <= hi + .001)).all(1)
    n = len(a)
    hit = np.zeros(a.shape, bool)
    for t in f[skin[f].all(1)]:
        p = at[t] * n  # column, row
        x0, y0 = np.maximum(p.min(0).astype(int) - 3, 0)
        x1, y1 = np.minimum(p.max(0).astype(int) + 4, n)
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        e = [((p[j, 0] - p[i, 0]) * (Y - p[i, 1]) - (p[j, 1] - p[i, 1]) * (X - p[i, 0])) / max(np.hypot(*(p[j] - p[i])), 1e-6) for i, j in ((0, 1), (1, 2), (2, 0))]
        hit[y0:y1, x0:x1] |= (np.min(e, 0) > -3) | (np.max(e, 0) < 3)
    print("shade lifted on", int(skin[f].all(1).sum()), "faces of skin")
    a[hit] = 1 - (1 - a[hit]) * .12


def bake_shade(d, path, size=2048, samples=56, reach=.22, margin=8):
    """Soft shade of a hero from close by: his mesh gets UVs of its own and Cycles bakes how open every spot lies to the sky."""
    import bpy
    from body import unwrap
    f = d["idx"].reshape(-1, 3)
    fo, uv = unwrap(d["pos"], f, 55, .0022)
    key, first, inv = np.unique(np.round(np.c_[fo.reshape(-1), uv.reshape(-1, 2)], 5), axis=0, return_index=True, return_inverse=True)
    old = fo.reshape(-1)[first]
    out = {k: v[old] if k != "idx" else inv.ravel() for k, v in d.items() if isinstance(v, np.ndarray)}
    near = np.clip(uv.reshape(-1, 2)[first], .0005, .9995)
    t = out["idx"].reshape(-1, 3)  # corners that fell together, or a face twice, crash Blender
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    ok &= np.isin(np.arange(len(t)), np.unique(np.sort(t, 1), axis=0, return_index=True)[1])
    out["idx"] = t[ok].ravel()
    me = bpy.data.meshes.new("hero")
    me.from_pydata(out["pos"].tolist(), [], out["idx"].reshape(-1, 3).tolist())
    me.uv_layers.new(name="uv").data.foreach_set("uv", near[out["idx"]].ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices(out["nor"].tolist())
    ob = bpy.data.objects.new("hero", me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    im, m = bpy.data.images.new("shade", size, size), bpy.data.materials.new("shade")
    m.use_nodes = True
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image, m.node_tree.nodes.active = im, n
    me.materials.append(m)
    sc.render.engine, sc.cycles.samples, sc.cycles.device = "CYCLES", samples, "CPU"
    sc.render.threads_mode, sc.render.threads = "FIXED", 4
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.light_settings.distance = reach  # folds and seams darken, a cloak half an arm away does not
    bpy.ops.object.bake(type="AO", margin=margin, margin_type="EXTEND")
    a = np.empty(size * size * 4, "f4")
    im.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1, :, 0]
    a = np.clip(sum(np.roll(a, k, x) for k in (-1, 0, 1) for x in (0, 1)) / 6, 0, 1)
    if "uv" in out:  # the kit bakes bare shapes; its heroes' faces take no baked shade at all
        lift_face(a, np.c_[near[:, 0], 1 - near[:, 1]], out["uv"], out["idx"].reshape(-1, 3))
    a = .55 + .45 * a ** .75  # never black
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{size}x{size}", "-i", "-", path], input=(a * 255).astype("u1").tobytes(), check=True)
    bpy.data.objects.remove(ob)
    return out | {"near": np.c_[near[:, 0], 1 - near[:, 1]], "fine": True}


def write_unit(out, uid, rig, base, states, packs, own, more=()):
    """Model of a man in his own form, with his own clips. packs: mesh of every level. Returns the names of the states."""
    form, w, pre = FORMS[uid].fit(rig), GlbWriter(), "u" + uid[3:].lower() + "_"
    packs = [form.mesh(d) for d in packs]
    if uid[2:] == "U12" and "near" not in packs[0]:  # a kit king has his shade on kit_shade.png
        packs = [bake_shade(packs[0], out + "/hero_shade.png")] + [{**d, "fine": True} for d in packs[1:]]
    form.probe = {k: packs[1][k] for k in ("pos", "j", "w")}
    names, made = form.clips(rig, base, states, more)
    ids, sk = add_skeleton(w, form)
    for lod, d in enumerate(packs):
        w.j["scenes"][0]["nodes"].append(w.node(name=f"LOD{lod}", mesh=add_mesh(w, f"LOD{lod}", d), skin=sk))
    for n, (m, loop, g) in made.items():
        own[pre + n] = m, loop
        animate(w, ids, pre + n, np.concatenate([g, g[:1]]) if loop else g)
    w.save(f"{out}/{uid}.glb")
    return [pre + n for n in names]


def write(out, race, rig, looks, recolour, units, weapons, pictures=None, part=None):
    """units: id -> dict(name, make(lod) -> pieces, states, clips, scale). weapons: id -> (name, piece)."""
    only = [a for a in sys.argv[sys.argv.index("--") + 2:]] if not part else list(units)  # build just these units while working on them
    os.makedirs(out, exist_ok=True)
    meta = json.load(open(out + "/meta.json")) if only or not looks else {"units": {}, "weapons": {}, "clips": {}}
    own = old_clips(out, meta)
    rig.made = rig.all_clips()
    if looks:
        build_atlas(out + "/atlas.png", looks, recolour)
    if pictures and (not only or "pictures" in only):
        import animals
        animals.write_pictures(out + "/beasts.png", pictures(), race[0])
        for part in ("skin", "bumps"):  # the great beast from close by
            shutil.copy(f"{animals.HERE}{ {'Human': 'elephant', 'Elf': 'bear', 'Necropolis': 'widow'}[race] }_{part}.png", f"{out}/beast_{part}.png")
    for uid, u in units.items():
        if only and uid not in only:
            continue
        if "special" in u:
            u["special"](out, uid)
            continue
        if "beast" in u:
            u["beast"].write(out, uid, u, race, meta)
            own.update(u["beast"].baked())
            continue
        packs, auto = [], u.get("auto")
        for lod, budget in enumerate(PIKE if auto else u.get("budget", BUDGET)):
            if auto and lod:
                packs.append(U.pack(auto_level(fine, lod, budget)))
                continue
            made = fine = u["make"](lod)
            if auto:  # stand-ins for far away are no part of the finest model
                made = [x for x in made if not (x[0] if isinstance(x, tuple) else x).get("far")]
            if lod == 0:  # seen from close by, so they keep four times the detail
                write_arms(f"{out}/{uid}-arms.glb", [shrink(x[0], 4 * x[1]) if isinstance(x, tuple) else x for x in made])
            made = fit_budget(made, budget)
            packs.append(u["pack"](made, lod) if "pack" in u else U.pack(made))
        work = u.get("work", {})  # what a peasant does all day: name -> clip
        states = write_unit(out, uid, rig, rig.made, u["states"], packs, own, list(work.values()))
        meta["units"][uid] = {"name": u["name"], "race": race, "tris": [len(d["idx"]) // 3 for d in packs], "clips": list(dict.fromkeys(states)), "states": states[:16], "source": u["source"], **u.get("extra", {})}
        if work:
            meta["units"][uid]["work"] = dict(zip(work, states[16:]))
        print(uid, u["name"], meta["units"][uid]["tris"], flush=True)
    if part:  # one unit built on its own: its entry and clips are joined to the others later (kit/build.py)
        uid = next(iter(units))
        clips = {n: c for n, c in own.items() if n.startswith("u" + uid[3:].lower() + "_")}
        np.savez(part, meta=json.dumps(meta["units"][uid]), loops=json.dumps({n: c[1] for n, c in clips.items()}), **{"clip_" + n: c[0] for n, c in clips.items()})
        return
    meta["clips"] = write_clips(rig, out + "/clips.glb", own)
    for wid, (title, p) in weapons.items():
        if only and wid not in only and "weapons" not in only:
            continue
        w = GlbWriter()
        d = U.pack([S.rigid(p, "hand_r")])
        d["j"] = None
        w.j["scenes"][0]["nodes"].append(w.node(name=wid, mesh=add_mesh(w, wid, d)))
        w.save(f"{out}/{wid}.glb")
        meta["weapons"][wid] = {"name": title, "race": race, "tris": [len(d["idx"]) // 3], "source": "Generated"}
    order = list(units) if looks else sorted(meta["units"])
    meta["units"] = {k: meta["units"][k] for k in order if k in meta["units"]}
    json.dump(meta, open(out + "/meta.json", "w"), indent=1)
