"""Parts of the elves: leaf-pointed boots, leaf knees and shoulders, leaves, thorns, antlers, cloth, and their arms.
The elf wears the same measured body as the man of human_parts; what is shaped here is shared by all elves (riders, mages, hero too)."""
import numpy as np
from common import IDX, BONES
from .core import merge, move, facing, draped, unit
from .human_parts import Man, SIDES, HEAD

UP, FRONT = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))


def V(*a):
    return np.array(a, float)


def free(p, lift=0.0):
    """Moves away from the body: no baked shade."""
    return {**p, "free": True, "lift": lift}


def kept(p):
    return {**p, "keep": True}


def lit(p, k=1.0):
    """Shines in the game."""
    return {**p, "tint": np.full(len(p["f"]), 1.501 + .499 * k), "keep": True}


# --- leaves, thorns, tufts ---------------------------------------------------------------------------------------------
def leaf(k, at, down, out, length, width, mat="leaf", w="spine_03", bend=.0, two=True):
    """A pointed leaf from `at` along `down`, its face towards `out`, folded along the midrib."""
    d, o = unit(V(*down)), unit(V(*out))
    o = unit(o - d * (o @ d))
    side = unit(np.cross(d, o))
    at = V(*at)
    stations = ((0, .18), (.28, 1), (.62, .80), (1, .04)) if k.lod == 0 else ((0, .3), (.4, 1), (1, .04))
    rows = []
    for t, s in stations:
        c = at + d * length * t + o * (bend * length * t * t)
        rows.append([c - side * width * .5 * s, c + o * width * .14 * min(s, .8), c + side * width * .5 * s])
    if not two:
        return k.grid(rows, mat, closed=False, w=w, smooth=45, out=o)
    return k.cloth(rows, mat, out=o, w=w, smooth=45, gap=.003)


def tuft(k, c, r, n, size, mat="leaf", w="spine_03", seed=1, up=.25, two=True):
    """Leaves bursting from a point."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        d = unit(rng.normal(size=3) + UP * up)
        side = unit(np.cross(d, V(.3, 1, .2)))
        out.append(leaf(k, V(*c) + d * r, side * .7 + d * .5, d, size * rng.uniform(.85, 1.2), size * .6, mat, w, two=two))
    return out


def thorn(k, base, tip, r, mat="wood", w="spine_03"):
    base, tip = V(*base), V(*tip)
    return k.tube([base, (base + tip) / 2 + (0, .006, 0), tip], [r, r * .55, .0015], mat, 4 if k.lod else 5, w=w, caps=(False, False))


def branch(k, path, radii, mat="wood", w="spine_03", n=6):
    path = [V(*p) for p in path]
    if k.lod == 2:
        path, radii = path[::len(path) - 1], [radii[0], radii[-1]]
    return k.tube(path, radii, mat, k.n(n, 4, 3), w=w, caps=(False, False))


def mushroom(k, at, up, r, w="Head", cap="autumn"):
    at, u = V(*at), unit(V(*up))
    top = k.revolve([(.001, r * .8), (r * .65, r * .65), (r, r * .2), (r * .55, r * .05)], np.zeros(3), cap, k.n(8, 6, 4), w=w, caps=(True, True))
    ps = [move(top, facing(u, (0, 0, 1)), at + u * r * .9)]
    ps.append(k.tube([at, at + u * r * 1.1], [r * .28, r * .22], "bone", 4, w=w, caps=(False, False)))
    return ps


def blossom(k, at, face, r=.04, w="hand_l"):
    at, f = V(*at), unit(V(*face))
    m = facing(f, (0, 1, 0))
    ps = []
    for i in range(5 if k.lod == 0 else 3):
        a = 2 * np.pi * i / (5 if k.lod == 0 else 3)
        d = m @ V(np.sin(a), 0, np.cos(a))
        ps.append(leaf(k, at, d + f * .35, f, r, r * .8, "white", w, two=False))
    ps.append(k.ball(at + f * .006, r * .22, r * .22, r * .22, "glow", 5, 3, w=w))
    return ps


class Elf(Man):
    """The body of the elves and what many of them wear."""

    # --- legs --------------------------------------------------------------------------------------------------------------
    def leather_boot(self, s, top=.44, mat="leather", th=.014, trim="bronze", cuff="leather"):
        """A tall supple boot with a pointed toe; the cuff is a pointed leaf up the shin."""
        k, q = self.k, dict(SIDES)[s]
        ps = self.legging(s, mat, .075, top, th, rows=None if k.lod == 2 else [(.075, th), (.14, th * .7), (.25, th * 1.1), (top - .05, th), (top, th * 1.5)], lip=.004)
        ps += self.foot_shell(s, mat, .008, .06)
        if k.lod < 2:
            ps += self.legging(s, trim, .10, .125, th + .006, rows=[(.10, th + .004), (.125, th + .006)])
            ps.append(leaf(k, (q * .114, top - .02, .045), (0, 1, .1), (0, 0, 1), .11, .09, cuff, "calf_" + s, two=False))
        return ps

    def greave(self, s, mat="bronze", trim="gold", heavy=0.0, under="leather", thigh=True, rims=None):
        """Plate leg: thigh, shin with a keel, leaf knee, layered pointed foot."""
        k = self.k
        ps = self.legging(s, under, .12, .99, .006)
        if thigh:
            ps += self.legging(s, mat, .58, .90, 0, rows=[(.58, .016 + heavy), (.63, .026 + heavy), (.80, .028 + heavy), (.90, .018 + heavy)], ridge=.012)
        ps += self.sabaton(s, mat, .50, .022 + heavy, .085)
        if k.lod == 0:
            ps += self.legging(s, trim, .475, .50, .030 + heavy, rows=[(.475, .030 + heavy), (.50, .034 + heavy)])
        if rims and k.lod == 0:  # plate edges at thigh and shin
            for y, t in ((.60, .030), (.715, .032), (.865, .028), (.15, .028), (.30, .030), (.415, .032)):
                ps += self.legging(s, rims, y, y + .022, t + heavy, rows=[(y, t + heavy + .006), (y + .022, t + heavy)])
        return ps + self.knee(s, mat, trim, heavy)

    def knee(self, s, mat="bronze", trim="gold", heavy=0.0):
        k, q = self.k, dict(SIDES)[s]
        if k.lod == 2:
            return []
        ps = self.cop(s, "knee", mat, .060 + heavy, trim)[:1]
        ps.append(kept(leaf(k, (q * .114, .50, .082 + heavy), (0, 1, .05), (0, 0, 1), .16 + heavy, .095, mat, "calf_" + s, bend=-.1)))
        return ps

    # --- arms --------------------------------------------------------------------------------------------------------------
    def dressed_arm(self, s, upper="cloth_g", lower="bronze", glove="leather", th=.018, x0=.50):
        k = self.k
        ps = self.sleeve(s, upper, .14, .70, .008)
        ps += self.sleeve(s, lower, x0, .69, 0, rows=[(x0, th + .010), (x0 + .035, th), (.66, th * .7), (.69, th)])
        if k.lod == 0:
            ps += self.sleeve(s, "leather", x0 - .02, x0 + .005, th + .006)
        return ps + self.hands(s, glove) + self.cuff(s, glove, .014, .64)

    def leaf_shoulder(self, s, mats=("bronze", "bronze"), size=1.0, tiers=3, lift=.0, trim="gold"):
        """A dome on the shoulder and pointed leaves falling down the upper arm."""
        k, q = self.k, dict(SIDES)[s]

        def w(v):
            out = np.zeros((len(v), len(BONES)))
            t = np.clip((np.abs(v[:, 0]) - .13) / .13, 0, 1)
            out[:, IDX["upperarm_" + s]], out[:, IDX["clavicle_" + s]] = t, 1 - t
            return out
        ps = []
        for i in range(tiers if k.lod < 2 else 1):
            r = .105 * size * (1 - .12 * i)
            x = q * (.20 + .065 * i)
            rows = []
            for dx, rr, a in ((-.06, .55, 1.4), (-.01, 1.0, 1.75), (.055, .98, 1.9), (.095, .80, .9), (.125, .72, .12)):
                t = np.linspace(-a, a, k.n(9, 6, 4))
                rows.append(np.stack([x + q * dx * size * np.ones(len(t)), 1.455 + lift - .012 * i + r * rr * np.cos(t), -.062 + r * rr * 1.1 * np.sin(t)], 1))
            ps.append(kept(k.cloth(rows, mats[i % len(mats)], out=(0, 1, 0), w=w, smooth=40, gap=.007)))
            if k.lod == 0:
                ps.append(k.tube(rows[2], .007, trim, 4, w=w, caps=(False, False)))
        return ps

    # --- trunk -------------------------------------------------------------------------------------------------------------
    def cuirass(self, mat="bronze", th=.024, top=1.49, lames=True, trim="gold"):
        k = self.k
        ps = self.torso(mat, 0, rows=[(1.13, th - .006), (1.20, th - .002), (1.33, th + .014), (1.43, th + .008), (top, th - .008)], ridge=.018)
        if lames:
            ps += self.torso(mat, 0, rows=[(.95, th + .020), (1.0, th + .004), (1.005, th + .017), (1.06, th), (1.065, th + .012), (1.125, th - .008)], ridge=.008)
        if trim and k.lod == 0:
            ps += self.torso(trim, 0, rows=[(1.127, th + .006), (1.147, th + .004)])
        return ps

    def scale_leaves(self, mat="autumn", y0=1.12, y1=1.38, th=.045, n=7, size=.085):
        """Rows of small leaves over the chest and back."""
        k = self.k
        ps = []
        if k.lod:
            return ps
        for j, y in enumerate(np.arange(y1, y0 - .001, -.07)):
            cs, dirs, r = k.rings(self.trunk, "y", lambda t: (0, t, -.022), [y], 2 * n + 2)
            for i in range(j % 2, 2 * n + 2, 2):
                p = cs[0] + dirs[i] * (r[0, i] + th - .012)
                ps.append(leaf(k, p + (0, .03, 0), (dirs[i][0] * .12, -1, dirs[i][2] * .12), dirs[i], size, size * .9, mat, "body", two=False))
        return ps

    def neck(self, mat="leather"):
        k = self.k
        return [k.tube([(0, 1.47, -.035), (0, 1.56, -.028), (0, 1.65, -.012)], [.085, .060, .062], mat, k.n(9, 6, 4), w="neck_01", caps=(False, False))]

    def skull(self, mat="hair", r=1.0, c=(0, 0, 0)):
        """The head under a mask or hood."""
        k = self.k
        return [k.ball(HEAD + c, .098 * r, .122 * r, .112 * r, mat, k.n(12, 9, 6), k.n(8, 5, 3), w="Head")]

    # --- cloth -------------------------------------------------------------------------------------------------------------
    def hang(self, rows_t, x0, x1, front=1, mat="cloth_b", hem="band_leaf", nx=6, most=.8, point=0.0, curve=.9, folds=.016, tear=0.0, seed=3, lining=None):
        """A panel from the waist. rows_t: (height, half width factor, z) from top to hem. point: the middle of the hem hangs lower."""
        k = self.k
        rng = np.random.default_rng(seed)
        nx = k.n(max(nx, int((x1 - x0) * 40) + 3), 4, 3 if point else 2)
        rows_t = rows_t if k.lod == 0 else rows_t[::2] + ([rows_t[-1]] if len(rows_t) % 2 == 0 else [])
        rows = []
        for i, (y, wide, depth) in enumerate(rows_t):
            row = []
            for a in np.linspace(-1, 1, nx):
                x = (x0 + x1) / 2 + a * (x1 - x0) / 2 * wide
                last = i == len(rows_t) - 1
                drop = (tear * rng.uniform(-.4, 1) + point * (1 - abs(a))) if last else 0
                wave = folds * np.sin(a * np.pi * max(1.5, (x1 - x0) * 13)) * (.25 + i / len(rows_t))
                row.append((x, y - drop, front * (depth + wave - curve * x * x) - .02))
            rows.append(row if front > 0 else row[::-1])
        p = k.cloth(rows, mat, lining, out=(0, 0, front))
        ps = [p] + ([k.hem(np.array(rows[-1]), np.array(rows[-2]), hem, (0, 0, front), .045)] if k.lod == 0 and hem else [])
        return [draped(q, rows_t[-1][0], 1.03, most) for q in ps]

    def leaf_skirt(self, mats=("cloth_g",), y=1.02, length=.26, n=13, r=(.168, .135), width=.12, out=.28, arc=.0, seed=4):
        """Pointed leaves hanging round the hips. arc: left open in front."""
        k = self.k
        rng = np.random.default_rng(seed)
        ps = []
        n = k.n(n, 9, 6)
        for i in range(n):
            a = arc + (2 * np.pi - 2 * arc) * (i + .5) / n
            d = V(np.sin(a), 0, np.cos(a))
            p = leaf(k, (d[0] * r[0], y, d[2] * r[1] - .025), (d[0] * out, -1, d[2] * out), d, length * rng.uniform(.85, 1.15), width * k.n(1, 1.3, 1.7), mats[i % len(mats)], "pelvis", bend=.06)
            ps.append(draped(p, y - length, y, .85))
        return ps

    def cloak(self, mat="cloth_b", lining=None, y0=.20, hem="band_leaf", x=(-1, 1), top=(.19, -.19), wide=.36, back=-.34, tear=0.0, seed=2, folds=.035, curl=.5, y1=1.47):
        """From the shoulders, with deep folds."""
        k = self.k
        rng = np.random.default_rng(seed)
        ny, nx = k.n(9, 5, 3), max(3, int(round(k.n(17, 9, 5) * (x[1] - x[0]) / 2)))
        rows = []
        for i in range(ny):
            t = i / (ny - 1)
            hw, z = top[0] + (wide - top[0]) * t ** .7, top[1] + (back - top[1]) * t ** .8
            row = []
            for j, a in enumerate(np.linspace(*x, nx)):
                y = y1 + (y0 - y1) * t + (.04 * (1 - a * a) if i == 0 else 0) - (t ** 4) * .05 * (1 - a * a)
                if i == ny - 1:
                    y -= tear * rng.uniform(-.3, 1) * (1.5 if j % 2 else .4)
                row.append((a * hw, y, z + curl * hw * a * a * (1 - .4 * t) + folds * (.25 + t) * np.sin(a * 11.0 + 1.3)))
            rows.append(row[::-1])

        def weigh(p):
            w = draped(p, y0, .98, .5)["w"]
            high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
            w = w * (1 - high)
            w[:, IDX["spine_03"]] += high[:, 0]
            return free({**p, "w": w}, .4)
        ps = [weigh(k.cloth(rows, mat, lining, out=(0, 0, -1)))]
        if k.lod == 0 and hem:
            edge = np.array(rows)
            ps.append(weigh(k.hem(edge[-1], edge[-2], hem, (0, 0, -1), .05)))
        return ps

    def quiver(self, at, lean, bone="spine_03", arrows=5, fletch="autumn"):
        k = self.k
        m = facing(unit(V(*lean)), (0, 0, -1))
        at = V(*at)
        put = lambda *p: at + m @ V(*p)
        ps = [k.tube([put(0, -.28, 0), put(0, .0, 0), put(0, .24, 0)], [.040, .055, .066], "leather", k.n(9, 6, 4), w=bone)]
        if k.lod < 2:
            ps.append(k.tube([put(0, .19, 0), put(0, .245, 0)], [.070, .072], "bronze", k.n(9, 6), w=bone, caps=(False, False)))
        for i in range(k.n(arrows, 3, 1)):
            a = i * 2.4
            x, z = .033 * np.sin(a), .033 * np.cos(a)
            h = .36 + .025 * (i % 3)
            ps.append(kept(leaf(k, put(x, h + .06, z), m @ V(0, -1, 0), m @ V(np.sin(a), 0, np.cos(a)), .14, .06, fletch, bone)))
            if k.lod == 0:
                ps.append(k.tube([put(x * .8, .15, z * .8), put(x, h, z)], .006, "wood", 4, w=bone, caps=(False, False)))
        return ps


# --- arms: grip at the origin, up +y, knuckles +z ----------------------------------------------------------------------
def blade(k, length=.85, width=.045, curve=.10, handle=.20, gilt="gold", guard="leaf"):
    """A slender willow-leaf blade with a lit edge; curved towards the knuckles."""
    h = handle / 2
    rows = []
    n = k.n(8, 5, 3)
    for i in range(n):
        t = i / (n - 1)
        wd = width * np.interp(t, [0, .35, .7, .9, 1], [.55, 1.0, .9, .55, .03])
        z, y = curve * t * t, h + .02 + t * length
        rows.append([(.009 * (1 - .6 * t), y, z), (0, y, z + wd), (-.009 * (1 - .6 * t), y, z), (0, y, z - wd)])
    ps = [k.grid(rows, "steel", w="hand_r", smooth=20, caps=(True, True))]
    ps.append(k.tube([(0, -h, 0), (0, 0, 0), (0, h + .02, 0)], [.015, .018, .015], "leather", k.n(7, 5, 3), w="hand_r"))
    if k.lod < 2:
        if k.lod == 0:
            ps.append(k.tube([(0, h + .05, .0), (0, h + length * .45, curve * .2), (0, h + length * .75, curve * .56)], [.012, .007, .002], gilt, 4, w="hand_r", flat=.6))
        for q in (-1, 1):
            ps.append(leaf(k, (0, h + .015, 0), (0, .35, q), (1, 0, 0), .15 if guard == "leaf" else .10, .06, gilt, "hand_r"))
        ps.append(k.ball((0, -h - .025, 0), .026, .034, .026, gilt, 7, 4, w="hand_r"))
    return merge(ps)


def spear(k, length=2.6, grip=.42):
    lo, hi = -length * grip, length * (1 - grip)
    n = k.n(11, 5, 2)
    path = [(.012 * np.sin(i * 2.1) * (0 < i < n - 1), y, .012 * np.cos(i * 1.7) * (0 < i < n - 1)) for i, y in enumerate(np.linspace(lo, hi, n))]
    ps = [k.tube(path, np.linspace(.030, .026, n), "trunk", k.n(6, 4, 3), w="hand_r")]
    rows = [[(.012 * t, y, 0), (0, y, z), (-.012 * t, y, 0), (0, y, -z)] for y, z, t in ((hi - .02, .022, 1), (hi + .11, .090, 1), (hi + .23, .066, .8), (hi + .48, .002, .1))]
    ps.append(k.grid(rows, "steel", w="hand_r", smooth=20, caps=(True, False)))
    if k.lod < 2:
        for i, y in enumerate(np.linspace(hi * .30, hi - .14, k.n(9, 4))):  # thorned vine
            a = i * 2.4
            ps.append(thorn(k, (0, y, 0), (.11 * np.sin(a), y + .08, .11 * np.cos(a)), .022, "wood", "hand_r"))
        ps.append(k.tube([(0, hi - .09, 0), (0, hi + .02, 0)], [.030, .022], "gold", 7, w="hand_r"))
        for q in (-1, 1):
            ps.append(leaf(k, (0, hi - .05, 0), (0, .55, q), (1, 0, 0), .17, .065, "leaf", "hand_r"))
        ps.append(k.tube([(.034 * np.sin(t * 1.4), lo * .1 + t * .075, .034 * np.cos(t * 1.4)) for t in range(k.n(22, 8))], .012, "leaf", 4, w="hand_r", caps=(False, False)))
    return merge(ps)


def bow(k, h=.86, string=True):
    """A branch bent to a bow, in blossom."""
    t = np.linspace(-1, 1, k.n(17, 9, 5))
    a = np.abs(t)
    z = -.24 * np.sin(np.clip(a / .74, 0, 1) * np.pi / 2) ** 2 + 1.15 * np.maximum(a - .74, 0) ** 1.25
    c = np.stack([0 * t, t * h, z], 1)
    r = .026 * (1 - .62 * a) + .005
    ps = [k.tube(c, r, "wood", k.n(6, 4, 3), w="hand_l"), *([k.tube([c[0], c[-1]], .0035, "white", 3, w="hand_l", caps=(False, False))] if string else []),
          k.tube([(0, -.08, 0), (0, .08, 0)], .030, "leather", k.n(8, 5, 3), w="hand_l")]
    if k.lod < 2:
        for i, s in enumerate((-.88, -.62, -.34, .28, .55, .80, .96)):
            at = V(0, s * h, np.interp(s, t, z))
            q = 1 if i % 2 else -1
            ps.append(leaf(k, at, (q * .4, np.sign(s) * .6, .9), (1, 0, 0), .11, .05, "leaf", "hand_l"))
            if i % 2 == 0 or k.lod == 0:
                ps += blossom(k, at + (.028, .02 * q, .02), (1, .2 * q, .3), .045 if i % 2 else .055)
    return merge(ps)


def crossbow(k):
    """Stock along +z, bow across, as the clips hold it."""
    n = k.n(6, 4, 3)
    t = np.linspace(-1, 1, k.n(11, 7, 3))
    a = np.abs(t)
    c = np.stack([t * .36, .085 + 0 * t, .50 - .15 * a ** 1.7], 1)
    ps = [k.tube([(0, .050, -.20), (0, .068, -.02), (0, .072, .30), (0, .066, .52)], [.050, .036, .032, .026], "wood", n, w="hand_r", up=(0, 1, 0)),
          k.tube([(0, -.07, -.012), (0, .05, .01)], [.018, .020], "leather", n, w="hand_r"),
          k.tube(c, .022 * (1 - .55 * a) + .005, "bronze", n, w="hand_r", up=(0, 1, 0), flat=.7)]
    s = V(0, .108, .12)
    ps += [k.tube([c[0], s], .0035, "white", 3, w="hand_r", caps=(False, False)), k.tube([s, c[-1]], .0035, "white", 3, w="hand_r", caps=(False, False))]
    if k.lod < 2:
        ps.append(k.tube([(0, .112, .10), (0, .112, .56), (0, .112, .65)], [.008, .008, .001], "steel", 4, w="hand_r"))
        for q in (-1, 1):
            ps.append(leaf(k, c[0 if q < 0 else -1], (q, .1, -.5), (0, 1, 0), .12, .05, "leaf", "hand_r"))
    return merge(ps)
