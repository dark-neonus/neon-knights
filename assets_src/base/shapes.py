"""Mesh pieces: fitted armour, helmets, weapons, shields. A piece is a dict of numpy arrays:
v (n,3), f (m,3), uv (m,3,2) in atlas space, w (n,23), tint (m), smooth angle in degrees."""
import numpy as np
from atlas import remap
from rig import BONES, IDX, norm

UP = np.array([0, 1.0, 0])


def piece(v, f, uv, mat, w=None, tint=0.0, smooth=40):
    v, f = np.asarray(v, float), np.asarray(f, int)
    return {"v": v, "f": f, "uv": remap(np.asarray(uv, float), mat), "w": w, "tint": np.full(len(f), float(tint)), "smooth": smooth}


def rigid(p, bone):
    w = np.zeros((len(p["v"]), len(BONES)))
    w[:, IDX[bone]] = 1
    return {**p, "w": w}


def place(p, m, bone=None):
    v = p["v"] @ m[:3, :3].T + m[:3, 3]
    f = p["f"][:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else p["f"]
    uv = p["uv"][:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else p["uv"]
    q = {**p, "v": v, "f": f, "uv": uv}
    return rigid(q, bone) if bone else q


def merge(ps):
    o, vs, fs = 0, [], []
    for p in ps:
        vs.append(p["v"]); fs.append(p["f"] + o); o += len(p["v"])
    has = all(p["w"] is not None for p in ps)
    return {"v": np.concatenate(vs), "f": np.concatenate(fs), "uv": np.concatenate([p["uv"] for p in ps]), "tint": np.concatenate([p["tint"] for p in ps]),
            "w": np.concatenate([p["w"] for p in ps]) if has else None, "smooth": ps[0]["smooth"]}


def grid(rows, mat, closed=True, cap=(False, False), tile=(1, 1), tint=0.0, smooth=40, double=False, vr=(0, 1)):
    """Skin over rings of points: rows (r, s, 3). Outward faces for rings that turn counter-clockwise seen from +axis."""
    rows = np.asarray(rows, float)
    r, s = rows.shape[:2]
    v, f, uv = rows.reshape(-1, 3), [], []
    n = s if closed else s - 1
    for i in range(r - 1):
        for k in range(n):
            a, b, c, d = i * s + k, i * s + (k + 1) % s, (i + 1) * s + (k + 1) % s, (i + 1) * s + k
            u0, u1, v0, v1 = k / n * tile[0], (k + 1) / n * tile[0], 1 - i / (r - 1), 1 - (i + 1) / (r - 1)
            f += [(a, b, c), (a, c, d)]
            uv += [((u0, v0), (u1, v0), (u1, v1)), ((u0, v0), (u1, v1), (u0, v1))]
    for e, on in zip((0, r - 1), cap):
        if on:
            c = len(v)
            v = np.vstack([v, rows[e].mean(0)])
            for k in range(n):
                a, b = e * s + k, e * s + (k + 1) % s
                f.append((b, a, c) if e == 0 else (a, b, c))
                q = [(0.5 + 0.45 * np.cos(2 * np.pi * z / n), 0.5 + 0.45 * np.sin(2 * np.pi * z / n)) for z in (k, k + 1)]
                uv.append((q[1], q[0], (.5, .5)) if e == 0 else (q[0], q[1], (.5, .5)))
    uv = np.array(uv)
    if max(tile) > 1:
        uv = uv - np.floor(uv.min(1, keepdims=True) + 1e-6)
        uv = np.clip(uv, 0, 1)
    uv[..., 1] = vr[0] + uv[..., 1] * (vr[1] - vr[0])  # part of the texture tile used from top to bottom
    p = piece(v, f, uv, mat, tint=tint, smooth=smooth)
    if double:
        k = len(p["v"])
        p = {**p, "v": np.vstack([p["v"], p["v"]]), "f": np.vstack([p["f"], p["f"][:, ::-1] + k]), "uv": np.concatenate([p["uv"], p["uv"][:, ::-1]]),
             "tint": np.tile(p["tint"], 2)}
    return p


def lathe(prof, segs, mat, rx=1.0, rz=1.0, center=(0, 0, 0), arc=(0, 2 * np.pi), **k):
    """Profile of (radius, y) around the Y axis, bottom to top."""
    closed = abs(arc[1] - arc[0] - 2 * np.pi) < 1e-6
    t = np.linspace(arc[0], arc[1], segs, endpoint=not closed)
    rows = [[(r * rx * np.sin(a) + center[0], y + center[1], r * rz * np.cos(a) + center[2]) for a in t] for r, y in prof]
    return grid(rows, mat, closed=closed, **k)


def box(size, mat, center=(0, 0, 0), taper=1.0, tint=0.0):
    x, y, z = np.array(size) / 2
    v = np.array([[sx * x * (taper if sy > 0 else 1), sy * y, sz * z * (taper if sy > 0 else 1)] for sy in (-1, 1) for sz in (-1, 1) for sx in (-1, 1)]) + center
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f, uv = [], []
    for a, b, c, d in q:
        f += [(a, b, c), (a, c, d)]
        uv += [((0, 1), (1, 1), (1, 0)), ((0, 1), (1, 0), (0, 0))]
    return piece(v, f, uv, mat, tint=tint, smooth=10)


def rod(a, b, r0, r1, mat, segs=6, **k):
    a, b = np.array(a, float), np.array(b, float)
    d = norm(b - a)
    x = norm(np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else UP))
    z = np.cross(x, d)
    t = np.arange(segs) * 2 * np.pi / segs
    ring = lambda c, r: [c + r * (np.sin(q) * x + np.cos(q) * z) for q in t]
    return grid([ring(a, r0), ring(b, r1)], mat, cap=(True, True), smooth=60, **k)


# --- fitted armour --------------------------------------------------------------------------------------------------
class Body:
    """Reference body used to fit armour and to copy skin weights."""

    def __init__(self, v, w):
        self.v, self.w = v, w

    def weights(self, pts, only=None):
        ok = np.ones(len(self.v), bool) if only is None else self.w[:, [IDX[b] for b in only]].sum(1) > 0.5
        sv, sw = self.v[ok], self.w[ok]
        out = np.zeros((len(pts), len(BONES)))
        for i, p in enumerate(pts):
            d = ((sv - p) ** 2).sum(1)
            k = np.argpartition(d, 6)[:6]
            q = 1 / (d[k] + 1e-5)
            out[i] = (sw[k] * q[:, None]).sum(0) / q.sum()
        return out

    def tube(self, a, b, bones, prof, segs, mat, front=(0, 0, 1), arc=None, weight=None, squash=0.35, **k):
        """Shell around the body between points a and b. prof = [(t, offset)], t in 0..1 along a->b."""
        a, b = np.array(a, float), np.array(b, float)
        d, L = norm(b - a), np.linalg.norm(b - a)
        z = np.array(front, float)
        z = norm(z - d * (z @ d))
        x = np.cross(d, z)
        pts = self.v[self.w[:, [IDX[q] for q in bones]].sum(1) > 0.5] - a
        t, px, pz = pts @ d / L, pts @ x, pts @ z
        ang, rad = np.arctan2(px, pz), np.hypot(px, pz)
        lo, hi = arc or (0, 2 * np.pi)
        closed = arc is None
        th = np.linspace(lo, hi, segs, endpoint=not closed)
        rows = []
        for tt, off in prof:
            near = np.abs(t - np.clip(tt, t.min() + .03, t.max() - .03)) < max(0.05, 0.03 / L)
            r = np.full(32, np.nan)
            bins = ((ang[near] + np.pi) / (2 * np.pi) * 32).astype(int) % 32
            for q in range(32):
                if (bins == q).any():
                    r[q] = rad[near][bins == q].max()
            good = np.flatnonzero(~np.isnan(r))
            if len(good) == 0:
                r[:] = 0.08
            else:
                r = np.interp(np.arange(32), np.r_[good - 32, good, good + 32], np.tile(r[good], 3))
            for _ in range(3):
                r = 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)
            r = r * (1 - squash * 0.3) + r.max() * squash * 0.3
            s = (((th + np.pi) / (2 * np.pi)) % 1.0) * 32 - 0.5
            rr = np.interp(s, np.arange(-1, 33), np.r_[r[-1], r, r[0]]) + off
            rows.append([a + d * tt * L + rr[i] * (np.sin(q) * x + np.cos(q) * z) for i, q in enumerate(th)])
        p = grid(rows, mat, closed=closed, **k)
        p["w"] = self.weights(p["v"], weight or bones)
        return p


# --- weapons: grip at the origin, blade along +Y, knuckles towards +Z --------------------------------------------------
def sword(length=0.85, width=0.055, guard=0.2, handle=0.17, big=False):
    h = handle / 2 + (0.03 if big else 0)
    rows = []
    for t, k in ((0, 1), (0.82, 0.78), (0.93, 0.5)):
        y = h + 0.02 + t * length
        rows.append([(0.011 * k, y, 0), (0, y, width * k), (-0.011 * k, y, 0), (0, y, -width * k)])
    blade = grid(rows, "steel", cap=(True, False), smooth=15)
    tip = len(blade["v"])
    last = 2 * 4
    tv = np.vstack([blade["v"], [0, h + 0.02 + length, 0]])
    tf = [(last + k, last + (k + 1) % 4, tip) for k in range(4)]
    tuv = remap(np.array([[(0, .1), (1, .1), (.5, 0)]] * 4), "steel")
    blade = {**blade, "v": tv, "f": np.vstack([blade["f"], tf]), "uv": np.concatenate([blade["uv"], tuv]), "tint": np.zeros(len(blade["f"]) + 4)}
    return merge([blade, box((0.035, 0.035, guard), "gold" if big else "darksteel", (0, h + 0.01, 0)),
                  rod((0, -h, 0), (0, h, 0), 0.017, 0.017, "leather"), lathe([(0.0, -0.03), (0.03, 0), (0.0, 0.03)], 6, "gold" if big else "darksteel", center=(0, -h - 0.02, 0))])


def spear(length=2.5, grip=0.42):
    lo, hi = -length * grip, length * (1 - grip)
    head = grid([[(0.012, y, 0), (0, y, r), (-0.012, y, 0), (0, y, -r)] for y, r in ((hi, 0.014), (hi + 0.08, 0.042), (hi + 0.3, 0.003))], "steel", smooth=15)
    return merge([rod((0, lo, 0), (0, hi, 0), 0.017, 0.015, "wood"), rod((0, hi - 0.08, 0), (0, hi + 0.02, 0), 0.022, 0.018, "darksteel"), head,
                  rod((0, lo - 0.06, 0), (0, lo, 0), 0.004, 0.02, "darksteel")])


def bow(h=0.78, string=True):
    t = np.linspace(-1, 1, 13)
    z = 0.10 - 0.30 * t ** 2 + 0.16 * np.maximum(np.abs(t) - 0.72, 0) * 3
    c = np.stack([0 * t, t * h, z - z[6]], 1)
    rows = [[(0.012 * k, p[1], p[2]), (0, p[1], p[2] + 0.017 * k), (-0.012 * k, p[1], p[2]), (0, p[1], p[2] - 0.014 * k)] for p, k in zip(c, 1.25 - 0.75 * np.abs(t))]
    return merge([grid(rows, "wood", cap=(True, True), smooth=50), *([rod(c[0], c[-1], 0.003, 0.003, "white", 3)] if string else []), rod((0, -0.07, 0), (0, 0.07, 0), 0.02, 0.02, "leather")])


def arrow():
    fl = [box((0.002 if i else 0.05, 0.12, 0.05 if i else 0.002), "white", (0, -0.36, 0)) for i in (0, 1)]
    return merge([rod((0, -0.42, 0), (0, 0.38, 0), 0.006, 0.006, "wood", 4), rod((0, 0.38, 0), (0, 0.45, 0), 0.014, 0.001, "darksteel", 4)] + fl)


def quiver():
    ar = [place(arrow(), np.array([[1, 0, 0, 0.022 * np.cos(a)], [0, -1, 0, 0.17], [0, 0, -1, 0.022 * np.sin(a)], [0, 0, 0, 1.0]])) for a in np.arange(5) * 1.257]
    return merge([lathe([(0.045, -0.3), (0.055, 0.0), (0.06, 0.28), (0.052, 0.28), (0.045, 0.1)], 8, "leather", cap=(True, True)), lathe([(0.064, 0.2), (0.066, 0.26)], 8, "darksteel")] + ar)


def shield(kind):
    """Lies in the XY plane, faces +Z, top is +Y."""
    if kind == "scutum":
        a = np.linspace(-0.75, 0.75, 7)
        rows = [[(0.42 * np.sin(q), y, 0.42 * np.cos(q) - 0.42) for q in a] for y in (-0.52, -0.5, 0, 0.5, 0.52)]
        face = grid(rows, "cloth", closed=False, double=True)
        rim = [grid([[(0.425 * np.sin(q), y + s * d, 0.425 * np.cos(q) - 0.42 + e) for q in a] for d, e in ((0, .012), (0.03, .012))], "gold", closed=False, double=True) for y, s in ((-0.52, 1), (0.52, -1))]
        rib = box((0.035, 0.98, 0.02), "gold", (0, 0, 0.005))
        boss = lathe([(0.10, 0), (0.075, 0.035), (0.0, 0.07)], 10, "gold")
        r = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0.005], [0, 0, 0, 1.0]])
        return merge([face, rib, place(boss, r)] + rim)
    out = np.array([(0, -0.44), (0.17, -0.24), (0.26, 0.04), (0.27, 0.32), (0.13, 0.35), (0, 0.37), (-0.13, 0.35), (-0.27, 0.32), (-0.26, 0.04), (-0.17, -0.24)])
    bulge = lambda p, k, z: [(x * k, (y + 0.0) * k, z - 0.55 * (x * k) ** 2) for x, y in p]
    n = len(out)

    def disc(k, z, mat, flip=False):
        v = np.array(bulge(out, k, z) + bulge(out, k * 0.5, z + 0.02) + [(0, 0, z + 0.03)])
        f = [t for i in range(n) for t in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i), (n + i, n + (i + 1) % n, 2 * n))]
        f = np.array(f)
        uv = np.stack([0.5 + v[:, 0] / 0.62, 0.52 - v[:, 1] / 0.9], 1)[f]
        return piece(v, f[:, ::-1] if flip else f, uv[:, ::-1] if flip else uv, mat, smooth=60)
    edge = grid([bulge(out, 1.05, -0.02), bulge(out, 1.05, 0.012), bulge(out, 0.95, 0.014)], "steel", smooth=30)
    return merge([disc(1.0, 0.0, "quarter"), edge, disc(1.0, -0.02, "wood", True)])


# --- helmets, centred on the head ------------------------------------------------------------------------------------
def helmet(kind, c):
    if kind == "kettle":
        return merge([lathe([(0.108, 0.02), (0.112, 0.045), (0.105, 0.09), (0.075, 0.135), (0.0, 0.158)], 14, "steel", rz=1.2, center=c),
                      lathe([(0.104, 0.028), (0.175, 0.0), (0.178, 0.006), (0.108, 0.045)], 14, "steel", rz=1.12, center=c, smooth=30),
                      lathe([(0.113, 0.044), (0.113, 0.058)], 14, "darksteel", rz=1.2, center=c)])
    if kind == "galea":
        crest = []
        for a in np.linspace(-1.0, 2.0, 9):
            y, z = np.cos(a), -np.sin(a)
            crest.append([(0.022, 0.03 + 0.125 * y, 0.135 * z), (0.03, 0.03 + 0.205 * y, 0.215 * z), (-0.03, 0.03 + 0.205 * y, 0.215 * z), (-0.022, 0.03 + 0.125 * y, 0.135 * z)])
        crest = grid(np.array(crest)[::-1] + c, "cloth", cap=(True, True), smooth=30, tint=1)
        cheeks = [lathe([(0.082, -0.115), (0.108, -0.06), (0.112, 0.02)], 4, "steel", rz=1.18, center=c, arc=(s * 1.25 - 0.45, s * 1.25 + 0.45), double=True) for s in (-1, 1)]
        return merge([lathe([(0.11, 0.005), (0.114, 0.04), (0.108, 0.09), (0.075, 0.135), (0, 0.155)], 14, "steel", rz=1.2, center=c),
                      lathe([(0.105, -0.05), (0.15, -0.075), (0.115, 0.0)], 9, "steel", rz=1.2, center=c, arc=(np.pi - 1.3, np.pi + 1.3), double=True),
                      lathe([(0.113, 0.02), (0.145, 0.03), (0.116, 0.045)], 9, "gold", rz=1.2, center=c, arc=(-1.2, 1.2), double=True), crest] + cheeks)
    if kind == "greathelm":
        shell = lathe([(0.10, -0.15), (0.122, -0.1), (0.126, 0.03), (0.115, 0.1), (0.07, 0.145), (0, 0.155)], 14, "steel", rz=1.2, center=c, smooth=30)
        slit = lathe([(0.128, 0.008), (0.128, 0.028)], 9, "black", rz=1.2, center=c, arc=(-1.0, 1.0))
        cross = [lathe([(0.130, -0.004), (0.130, 0.006)], 9, "gold", rz=1.2, center=c, arc=(-1.15, 1.15)), lathe([(0.130, 0.03), (0.130, 0.042)], 9, "gold", rz=1.2, center=c, arc=(-1.15, 1.15)),
                 box((0.016, 0.21, 0.012), "gold", (c[0], c[1] - 0.02, c[2] + 0.152))]
        pl = [[(0.03 * k * np.sin(q), 0.14 + 0.13 * np.sin(t * 2.2), -0.02 - 0.24 * t + 0.03 * k * np.cos(q)) for q in np.arange(5) * 1.257] for t, k in ((0, .5), (.25, 1.1), (.55, 1.4), (.85, 1.0), (1, .2))]
        return merge([shell, slit] + cross + [grid(np.array(pl) + c, "cloth", cap=(True, True), tint=1)])
    raise ValueError(kind)
