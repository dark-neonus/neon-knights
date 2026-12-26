"""Feathered wings that beat and fold: an arm of three bones, and flight feathers that turn on bones of their own, as birds do.
A wing is built in its own plane: s = out along the span, c = towards the leading edge, n = the upper side."""
from more import *
import animals

LINKS = ("h", "u", "s", "p", "o")  # upper arm, forearm, secondaries, inner primaries, hand with the outer primaries


def feather_picture(light, dark, tip, bars=0.0, seed=4, size=1024):
    """Eight upright strips, root of the feather at the top: 0-2 primaries, 3-4 secondaries, 5-6 coverts, 7 down."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size
    k = np.minimum((x * 8).astype(int), 7)
    a = (x * 8) % 1 * 2 - 1
    light, dark, tip = (np.array(q, float) for q in (light, dark, tip))
    soft = atlas.noise(size, 9, rng) * .5 + atlas.noise(size, 40, rng) * .5
    barb = np.sin((y * 95 - np.abs(a) * 7 + 2.2 * soft) * 2 * np.pi)
    long = np.clip(y * 1.25 - .15 + .25 * (soft - .5), 0, 1)
    t = (long ** 1.6)[..., None]
    c = light * (1 - t) + dark * t
    c = c * (1 - .28 * bars * (np.sin((y * 7 + .25 * np.abs(a) + .5 * soft) * 2 * np.pi) > .15) * (k < 5))[..., None]
    edge = np.clip((np.abs(a) - .62) * 3, 0, 1) * (k >= 3) + np.clip((y - .86) * 9, 0, 1) * (k >= 3)
    c = c + (tip - c) * np.clip(edge, 0, .85)[..., None]
    c *= (1 + .10 * barb * (k < 7) + .22 * (soft - .5) - .20 * np.clip(1 - np.abs(a) / .5, 0, 1) * (k >= 3) * (1 - y))[..., None]
    split = (np.sin(y * 61 + k * 5) > .985) & (np.abs(a) > .25) & (k < 5)
    c *= (1 - .45 * split)[..., None]
    shaft = np.clip(1 - np.abs(a + .12) / (.085 * (1.15 - y)), 0, 1)[..., None] * (k < 7)[..., None]
    c = c * (1 - .75 * shaft) + (light * .55 + .42) * .75 * shaft
    row = np.floor(y * 26)  # down: small overlapping tufts
    u, v = (a * 3 + (row % 2) * .5) % 1 * 2 - 1, (y * 26) % 1
    tuft = np.clip(1.1 - v - .5 * u * u, 0, 1)
    down = (light * .8 + dark * .2) * (.62 + .5 * tuft + .25 * (soft - .5))[..., None]
    return np.clip(np.where((k == 7)[..., None], down, c), 0, 1)


def feather(o, d, n, length, width, strip_, slot, lod, w, curve=.10, both=True):
    """Blade from o along d, both sides. w(t) = weights at the share t of its length."""
    d, x = norm(d), norm(np.cross(d, n))
    ts = pick(lod, (0, .30, .62, .88, 1), (0, .45, .9, 1), (0, .6, 1))
    wide = np.interp(ts, (0, .30, .62, .88, .97, 1), (.42, .95, 1, .74, .40, .16))
    v, uv, ws = [], [], []
    for t, q in zip(ts, wide):
        c = o + d * length * t - n * curve * length * t * t
        for e in (-1, 0, 1):
            v.append(c + x * e * q * width / 2 + n * (.012 * (e == 0) - .010) * (width / .2))
            uv.append(((strip_ + .5 + e * q * .46) / 8, .01 + .98 * t))
            ws.append(w(t))
    v, uv, ws, f = np.array(v), np.array(uv), np.array(ws), []
    for i in range(len(ts) - 1):
        for e in (0, 1):
            a, b, c_, d_ = i * 3 + e, i * 3 + e + 1, i * 3 + e + 3, i * 3 + e + 4
            f += [(a, b, d_), (a, d_, c_)]
    f = np.array(f)
    nn = np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]])
    if nn @ n < 0:
        f = f[:, ::-1]
    m = len(v)
    under = v - n * .010 * (width / .2)
    q = {"v": np.vstack([v, under]), "f": np.vstack([f, f[:, ::-1] + m]) if both else f, "w": np.vstack([ws, ws]), "smooth": 70}
    return {**q, "uv": atlas.remap(np.vstack([uv, uv]), slot)[q["f"]], "tint": np.zeros(len(q["f"])), "keep": True}


class Wing:
    """Both wings of one creature. arm: root, elbow, wrist, tip of the hand in (s, c, n); at: root of the left one in the model; axes: where s, c, n point there."""

    def __init__(self, arm, at, axes, primary, secondary, slot, parent):
        self.arm, self.at, self.primary, self.secondary, self.slot, self.parent = np.array(arm, float), np.array(at, float), primary, secondary, slot, parent
        self.A = {s: np.stack([np.array(axes[0], float) * (sx, 1, 1), axes[1], axes[2]], 1) for s, sx in (("l", 1), ("r", -1))}
        self.root = {"l": self.at, "r": self.at * (-1, 1, 1)}

    def bones(self):
        out, j = [], dict(h=0, u=1, s=1, p=2, o=2)
        for s in "lr":
            for n in LINKS:
                out.append((f"{n}_{s}", self.parent if n == "h" else ("h_" if n == "u" else "u_") + s, tuple(self.root[s] + self.A[s] @ (self.arm[j[n]] - self.arm[0]))))
        return out

    def pose(self, b, g, delta, side, flap=(0, 0, 0), fold=0.0, sweep=0.0, twist=0.0, spread=0.0):
        """flap: angles of arm, forearm, hand upwards. fold 0..1. sweep: whole wing backwards. twist: trailing edge down... up when negative."""
        cs = lambda a: (math.cos(a), math.sin(a))
        def flat(a): c, s = cs(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        def lift(a): c, s = cs(a); return np.array([[c, 0, -s], [0, 1.0, 0], [s, 0, c]])
        c, s = cs(twist)
        T = np.array([[1.0, 0, 0], [0, c, s], [0, -s, c]])
        k, D = fold, np.radians
        turn = lambda f, a, x=1.0: T @ lift(f) @ flat(a - sweep) @ np.diag([x, 1, 1])
        A, R = self.A[side], {"h": turn(flap[0], D(-68) * k), "u": turn(flap[1], D(72) * k), "s": turn(flap[1], D(-4) * k, 1 - .78 * k), "p": turn((flap[1] + flap[2]) / 2, D(-14) * k + spread * .3, 1 - .62 * k), "o": turn(flap[2], D(-66) * k + spread, 1 - .2 * k)}
        e = R["h"] @ (self.arm[1] - self.arm[0])
        w = e + R["u"] @ (self.arm[2] - self.arm[1])
        for n, p in (("h", 0 * e), ("u", e), ("s", e), ("p", w), ("o", w)):
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = A @ R[n] @ A.T, self.root[side] + A @ p
            g[b.i[f"{n}_{side}"]] = delta @ m

    def make(self, b, lod, down=7):
        ps = []
        for side in "lr":
            A, i = self.A[side], {n: b.i[f"{n}_{side}"] for n in LINKS}
            E = np.eye(len(BONES))
            R, El, Wr, Ti = self.arm
            put = lambda q: self.root[side] + (np.asarray(q, float) - R) @ A.T
            N = A[:, 2]
            one = lambda n: E[i[n]]
            fade = lambda t: np.clip(t / .35, 0, 1)
            base = lambda j, q: Ti + (Wr - Ti) * q if j == "o" else Wr + (El - Wr) * q if j == "u" else El + (R - El) * q
            layers = [(pick(lod, 10, 7, 4), pick(lod, 11, 7, 4), pick(lod, 4, 3, 1), 1.0, 0, 0.0)]
            if lod < 2:
                layers += [(pick(lod, 10, 5), pick(lod, 11, 6), pick(lod, 4, 2), .56, 5, .018), (8, 12, 4, .34, 6, .034)][:pick(lod, 2, 1)]
            for np_, ns, nt, size, strip_, up in layers:
                slim_ = pick(lod, 1, 1.35, 2.1) * (1 if size == 1 else 1.15)
                for j in range(np_):  # primaries: a fan at the hand
                    q = j / max(np_ - 1, 1)
                    o, a = base("o", q ** .9), np.radians(-22 - 58 * q ** .85)
                    L_ = self.primary * (.78 + .22 * math.sin(math.pi * (q * .75 + .22))) * size
                    mixw = one("o") * (1 - q) + one("p") * q
                    ps.append(feather(put(o + [0, 0, up - .0025 * j]), A @ [math.cos(a), math.sin(a), 0], N, L_, self.primary * .145 * slim_, strip_ + j % 3 if not strip_ else strip_, self.slot, max(lod, int(size < 1)), lambda t: one("o") * (1 - fade(t)) + mixw * fade(t), both=size == 1))
                for j in range(ns):
                    q = j / max(ns - 1, 1)
                    o, a = base("u", q), np.radians(-82 - 10 * q)
                    L_ = (self.primary * .80 * (1 - q) + self.secondary * q) * size if q < .3 else self.secondary * size * (1.05 - .1 * q)
                    ps.append(feather(put(o + [0, 0, up - .0025 * j - .025]), A @ [math.cos(a), math.sin(a), 0], N, L_, self.secondary * .20 * slim_, strip_ or 3 + j % 2, self.slot, max(lod, int(size < 1)), lambda t: one("u") * (1 - fade(t)) + one("s") * fade(t), both=size == 1))
                for j in range(nt):
                    q = (j + 1) / (nt + .6)
                    o, a = base("h", q), np.radians(-94 - 5 * q)
                    ps.append(feather(put(o + [0, 0, up - .0025 * j - .05]), A @ [math.cos(a), math.sin(a), 0], N, self.secondary * size * (.95 - .25 * q), self.secondary * .23 * slim_, strip_ or 4, self.slot, max(lod, int(size < 1)), lambda t: one("h") * (1 - fade(t)) + one("s") * fade(t), both=size == 1))
            # The arm: a flat wedge of down in front of the feathers.
            path, r = [R - (El - R) * .10, (R + El) / 2, El, (El + Wr) / 2, Wr, (Wr + Ti) / 2, Ti + (Ti - Wr) * .05], np.array([.17, .155, .15, .125, .115, .080, .02]) * self.secondary
            segs = [(i["h"], put(R), put(El), .05), (i["u"], put(El), put(Wr), .05), (i["o"], put(Wr), put(Ti), .05)]
            st = pick(lod, 1, 1, 2)
            p = sweep([put(q - [0, .05 * self.secondary, 0]) for q in path][::st], r[::st], pick(lod, 9, 6, 4), "white", near(segs, .06), flat=.42, up=N)
            u = p["uv"] - p["uv"].reshape(-1, 2).min(0)
            u = u / np.maximum(u.reshape(-1, 2).max(0), 1e-9)
            p["uv"] = atlas.remap(np.stack([(down + .04 + .92 * u[..., 0]) / 8, u[..., 1]], -1), self.slot)
            ps.append(p)
        return ps
