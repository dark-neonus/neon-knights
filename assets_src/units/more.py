"""Shared shapes of the later units (weapons, flames, robes) and beasts with a skeleton of their own (horse with rider, giants with a deck)."""
import json, math
from common import *
from rig import globals_of, mat_quat, CONTACT
from more_clips import ease, track

GR, GL = U.GR, U.GL
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
UP = np.array([0, 1.0, 0])
V = lambda *a: np.array(a, float)
GREAT = ["great_idle", "great_run", "great_slash", "great_back", "great_over", "great_stab"]
MAUL = ["great_idle", "great_run", "maul_over", "maul_slash", "maul_back", "maul_over"]
CAST = ["staff_idle", "staff_run", "cast_throw", "cast_sweep", "cast_raise", "cast_slam"]
XBOW = ["xbow_idle", "xbow_run", "xbow_shoot", "xbow_shoot", "xbow_high", "xbow_snap"]
FISTS = ["fist_idle", "fist_run", "fist_right", "fist_left", "fist_both", "fist_right"]
COUNT = ["count_idle", "count_run", "count_slash", "count_back", "count_claw", "count_pierce"]
GHOST = ["ghost_idle", "ghost_run", "ghost_scream", "ghost_wail", "ghost_reach", "ghost_scream"]


def soldier(name, make, states, source):
    return dict(name=name, make=make, states=states, clips=list(dict.fromkeys(states)) + list(U.MOVES) + list(U.SUFFER), source=source)


def guard(s, lod, r=.125, mat="steel", trim="gold", layers=3):
    """Shoulder of overlapping plates."""
    sg, out = (1 if s == "l" else -1), []
    w = lambda v: np.eye(len(BONES))[IDX["clavicle_" + s]] * .45 + np.eye(len(BONES))[IDX["upperarm_" + s]] * .55 + np.zeros((len(v), 1))
    for i in range(pick(lod, layers, 2, 1)):
        rr, c = r * (1 - .10 * i), B["upperarm_" + s] + [sg * (.015 + .055 * i), .035 - .030 * i, 0]
        m = aim(c, (sg * .34, 1, 0), (0, 0, 1))
        n = pick(lod, 11, 8, 5)
        out.append(skin(S.place(S.lathe([(rr * 1.05, -.040), (rr * 1.02, .006), (rr * .76, .052), (0, .074)], n, mat, rz=1.1, smooth=45, double=lod == 0), m), w))
        if lod < 2:
            out.append(skin(S.place(S.lathe([(rr * 1.075, -.046), (rr * 1.075, -.026)], n, trim, rz=1.1), m), w))
    return out


def lit(p, k=1.0):
    """Shines in the game, whatever its tile. Not for pieces that are collapsed later."""
    return {**p, "tint": np.full(len(p["f"]), 1.501 + .499 * k)}


def flame(lod, at, h=.30, r=.07, outer="glow", core="white", shine=True):
    """Tongues of fire around a bright core."""
    at, ps = np.array(at, float), []
    for i in range(pick(lod, 6, 4, 2)):
        a, k = i * 2.4, (1, .72, .85, .6, .78, .66)[i]
        d = np.array([np.sin(a), 0, np.cos(a)])
        path = [at + d * r * .35, at + d * r * .95 + UP * h * .28 * k, at + d * r * .55 + UP * h * .62 * k, at - d * r * .15 + UP * h * k]
        ps.append(strip(sweep(path if lod < 2 else path[1:], [r * .5, r * .55, r * .33, .002][-len(path if lod < 2 else path[1:]):], pick(lod, 5, 4, 3), outer, "hand_r")))
    if lod < 2:
        ps.append(S.lathe([(0, -.1 * h), (r * .62, .12 * h), (r * .4, .36 * h), (0, .62 * h)], pick(lod, 7, 5), core, center=at))
    return S.merge([burning(p) for p in ps] if shine else ps)


def burning(p):
    """Marks fire: it shines, and the game makes its tips dance."""
    return {**p, "tint": np.full(len(p["f"]), 3.0)}


def crystal(lod, at, h=.26, r=.045, mat="leaf"):
    at, ps = np.array(at, float), []
    for i in range(pick(lod, 5, 4, 2)):
        a, k, tilt = i * 2.5, (1, .62, .7, .5, .6)[i], (0, .55, .5, .7, .6)[i]
        d = norm(np.array([np.sin(a) * tilt, 1, np.cos(a) * tilt]))
        m = aim(at, d, (1, 0, 0) if abs(d[0]) < .8 else (0, 0, 1))
        ps.append(S.place(S.lathe([(r * .6 * k, -.02), (r * k, h * .3 * k), (r * .8 * k, h * .72 * k), (0, h * k)], pick(lod, 5, 4, 3), mat, smooth=10), m))
    return S.merge([lit(p) for p in ps])


# --- weapons: grip at the origin, shaft along +Y, knuckles towards +Z ----------------------------------------------------------
def crossbow(lod=0, stock="wood", prod="darksteel", trim="darksteel", cord="white", bone=False):
    """Pistol grip in the fist, stock along +Z, bow across. The left hand holds the stock 0.34 m ahead."""
    n = pick(lod, 6, 5, 3)
    t = np.linspace(-1, 1, pick(lod, 11, 7, 5))
    a = np.abs(t)
    c = np.stack([t * .36, .085 + 0 * t, .50 - .15 * a ** 1.7 + (.09 * np.maximum(a - .72, 0) * 3 if bone else 0)], 1)
    ps = [S.box((.045, .065, .34), stock, (0, .065, .32)), S.box((.040, .055, .26), stock, (0, .070, .04)), S.box((.044, .12, .10), stock, (0, .050, -.13)), S.rod((0, -.07, -.012), (0, .05, .01), .017, .019, "leather", n),
          strip(sweep(c, .021 * (1 - .55 * a) + .004, n, prod, "hand_r", up=(0, 1, 0), flat=.7))]
    s = np.array([0, .108, .12])
    ps += [S.rod(c[0], s, .0032, .0032, cord, 3), S.rod(s, c[-1], .0032, .0032, cord, 3)]
    if lod < 2:
        ps += [S.box((.05, .022, .03), trim, s), S.rod((-.035, .02, .56), (.035, .02, .56), .008, .008, trim, 4), S.rod((-.035, .02, .56), (-.03, .075, .47), .008, .008, trim, 4), S.rod((.035, .02, .56), (.03, .075, .47), .008, .008, trim, 4),
               S.rod((0, .112, .12), (0, .112, .55), .007, .007, stock, 4), S.rod((0, .112, .55), (0, .112, .62), .013, .001, trim, 4), S.rod((0, .02, .02), (0, .005, .12), .006, .006, trim, 4)]
    return S.merge(ps)


def staff(lod=0, wood="wood", trim="gold", head=(), low=-1.08, high=.62, knots=0.0):
    n, k = pick(lod, 7, 5, 3), pick(lod, 9, 6, 3)
    ys = np.linspace(low, high, k)
    path = [(knots * np.sin(i * 1.9) * (0 < i < k - 1) * (abs(y) > .15), y, knots * np.cos(i * 2.3) * (0 < i < k - 1) * (abs(y) > .15)) for i, y in enumerate(ys)]
    ps = [strip(sweep(path, np.linspace(.015, .020, k), n, wood, "hand_r", up=(1, 0, 0)))]
    if lod < 2 and trim:
        ps += [S.lathe([(.020, -.02), (.030, 0), (.020, .02)], n, trim, center=(0, y, 0)) for y in (.20, high - .05)] + [S.lathe([(0, -.05), (.024, 0), (.018, .08)], n, trim, center=(0, low, 0))]
    return S.merge(ps + list(head))


def cage(lod, y, r=.075, h=.20, mat="darksteel", n=4):
    """Prongs that hold a flame or a stone."""
    out = []
    for i in range(pick(lod, n, n, 2)):
        a = 2 * np.pi * i / pick(lod, n, n, 2)
        d = np.array([np.sin(a), 0, np.cos(a)])
        o = np.array([0, y, 0])
        out.append(strip(sweep([o, o + d * r + UP * h * .35, o + d * r * .95 + UP * h * .75, o + d * r * .55 + UP * h * 1.1], [.014, .013, .010, .003], pick(lod, 4, 3), mat, "hand_r")))
    return out


def maul(lod=0, handle="wood", head="steel", band="gold"):
    """Great hammer of the giants."""
    n = pick(lod, 8, 6, 4)
    ps = [S.rod((0, -.34, 0), (0, .66, 0), .020, .023, handle, n), S.box((.17, .19, .36), head, (0, .74, 0)), S.box((.205, .225, .065), band, (0, .74, .165)), S.box((.205, .225, .065), band, (0, .74, -.165))]
    if lod < 2:
        ps += [S.lathe([(.026, -.03), (.042, 0), (.026, .03)], n, band, center=(0, y, 0)) for y in (-.33, .14, .60)] + [S.rod((0, .83, 0), (0, 1.0, 0), .045, .002, band, 5), S.box((.19, .10, .10), band, (0, .74, 0))]
    return S.merge(ps)


# --- cloth ------------------------------------------------------------------------------------------------------------------
def robe(lod, mat="cloth", tint=1.0, y0=.05, flare=.13, open_=False, seed=3, r=(.150, .122), tear=0.0, folds=.05):
    """Long robe from the belt to the ground."""
    segs, rng = pick(lod, 18, 12, 7), np.random.default_rng(seed)
    rows = []
    ts = pick(lod, (0, .15, .45, .75, 1), (0, .4, 1), (0, 1))
    for t in ts:
        k = t ** .85
        rows.append([((r[0] + flare * k) * np.sin(a) * (1 + folds * k * (-1) ** j), 1.03 + (y0 - 1.03) * t + (tear * rng.uniform(-.1, 1) if t == 1 else 0), (r[1] + flare * k) * np.cos(a) * (1 + folds * k * (-1) ** j) - .03 - .03 * k)
                     for j, a in enumerate(np.arange(segs) * 2 * np.pi / segs)])
    p = cloth(np.array(rows)[::-1], mat, closed=True, tint=tint, smooth=65)
    return {**p, "w": legs_follow(p["v"], y0, 1.03, .62)}


def sleeve(fit, s, lod, mat="cloth", tint=1.0, wide=.06):
    """Loose sleeve that opens towards the wrist."""
    n = pick(lod, 10, 7, 4)
    a = fit.tube(B["upperarm_" + s], B["lowerarm_" + s], ["upperarm_" + s, "clavicle_" + s], [(-.15, .025), (.4, .022), (1.02, .026)], n, mat, front=UP, tint=tint, smooth=65)
    b = fit.tube(B["lowerarm_" + s], B["hand_" + s], ["lowerarm_" + s], [(-.02, .030), (.5, .030 + wide * .4), (.92, .030 + wide)], n, mat, front=UP, tint=tint, smooth=65, double=lod < 2)
    return [a, b]


def mantle(lod, mat="white", tint=0.0, r=.235, drop=.13, tear=0.0, seed=2):
    n, rng = pick(lod, 16, 10, 6), np.random.default_rng(seed)
    rows = [[(q * 1.05 * np.sin(a), y + (tear * rng.uniform(-1, .3) if i == 0 else 0), q * .78 * np.cos(a) - .025) for a in np.arange(n) * 2 * np.pi / n] for i, (q, y) in enumerate(((r + .02, 1.47 - drop), (r, 1.47), (.13, 1.535), (.085, 1.565)))]
    p = cloth(np.array(rows), mat, closed=True, tint=tint, smooth=60)
    return skin(p, "spine_03")


def long_beard(lod, mat="hair", length=.38, y=1.655, wide=1.0):
    ps = []
    n = pick(lod, 7, 5, 1)
    for i in range(n):
        a = (i - (n - 1) / 2) / max((n - 1) / 2, 1)
        o = np.array([a * .062, y + .02 * a * a, .070 - .035 * a * a])
        tip = o + [-a * .03 * wide, -length * (1 - .45 * a * a), .05 - .01 * abs(a)]
        ps.append(sweep([o, o * .5 + tip * .5 + [a * .022 * wide, 0, .028], tip], [.026, .030, .003] if lod < 2 else [.06, .055, .01], pick(lod, 5, 4, 3), mat, lambda v: beard_w(v, y)))
    return ps


def beard_w(v, y):
    w = np.zeros((len(v), len(BONES)))
    t = np.clip((v[:, 1] - (y - .22)) / .2, .25, 1)
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = t, 1 - t
    return w


def tresses(lod, mat="hair", length=.40, top=1.800, wide=3.7, layers=(3, 2, 1), out=1.0):
    """Hair swept back from the brow, long over the shoulders."""
    ps = []
    for t in range(pick(lod, *layers)):
        k = pick(lod, 11, 7, 5)
        for i in range(k):
            a = np.pi + (i - (k - 1) / 2) / (k - 1) * (wide - .3 * t)
            d, L_ = V(np.sin(a), 0, np.cos(a)), length + .08 * ((i * 5 + t) % 3) - .05 * t
            o = V(0, top - .035 * t, -.030) + d * V(.050 + .012 * t, 0, .066)
            path = [o, o + d * .040 + UP * -.07, o + d * V(.050, 0, .058) + UP * -.20, o + d * V(.085, 0, .080) * out + UP * -L_, o + d * V(.100 + .02 * (i % 2), 0, .10) * out + UP * -(L_ + .13)]
            ps.append(sweep(path[::pick(lod, 1, 1, 2)], np.array([.022, .032, .031, .022, .003])[::pick(lod, 1, 1, 2)] * pick(lod, 1, 1.2, 1.7), pick(lod, 5, 4, 3), mat, lambda v: beard_w(v, 1.70)))
    return ps


def standard(lod, cloth_="cloth", pole="wood", tip="gold", tear=0.0, seed=5, high=1.02, wide=.46):
    """Banner on the back of a general, so that his men find him in the crowd."""
    o, rng = V(0, 1.18, -.265), np.random.default_rng(seed)
    top = o + V(0, .55 + high, -.10)
    ps = [S.rod(o, top, .014, .011, pole, pick(lod, 6, 4, 3)), S.rod(top + V(-.03, -.03, 0), top + V(wide + .02, -.03, 0), .010, .008, pole, pick(lod, 5, 4, 3))]
    if lod < 2:
        ps += [strip(spike(top - UP * .02, top + UP * .16, .030, tip, "pelvis", 4)), S.rod(o + V(-.10, .16, .05), o + V(.10, .16, .05), .012, .012, "leather", 4)]
    k, m = pick(lod, 5, 3, 1), pick(lod, 7, 4, 2)
    rows = [[(wide * j / k, top[1] - .04 - (.80 - .16 * (j % 2 if k > 1 else 0)) * t - (tear * rng.uniform(-.6, .4) if t == 1 else 0), top[2] + .035 * math.sin(3 * t + 4.5 * j / k) * (.3 + t)) for j in range(k + 1)] for t in np.linspace(0, 1, m)]
    ps.append(cloth(np.array(rows)[::-1], cloth_, tint=1, smooth=60))
    if lod < 2:
        for q in (-.006, .008):  # gold device on both sides
            ps.append(S.box((.15, .20, .004), tip, (wide * .5, top[1] - .36, top[2] + .02 + q * 3)))
    return [keep(S.rigid(strip(p), "spine_03")) for p in ps]


# --- weights by nearness -----------------------------------------------------------------------------------------------------
def near(segs, k=.03, n=len(BONES)):
    """segs: [(bone index, a, b, radius)]. Weights of the two nearest bones, blended over a distance of about k."""
    def fn(v):
        d = np.full((len(v), n), 1e3)
        for i, a, b, r in segs:
            d[:, i] = np.minimum(d[:, i], cap(v, a, np.array(b, float) + 1e-6, r))
        q = np.exp(-(d - d.min(1, keepdims=True)) / k)
        q[q < np.sort(q, 1)[:, -2:-1]] = 0
        return q / q.sum(1, keepdims=True)
    return fn


def man_segs(arm=.05, leg=.07, body=.13):
    """The human bones as capsules, for sculpted giants."""
    h = lambda b: B[b]
    out = [(IDX["pelvis"], (0, .95, -.03), (0, 1.03, -.03), body), (IDX["spine_01"], (0, 1.07, -.02), (0, 1.15, -.02), body), (IDX["spine_02"], (0, 1.18, -.02), (0, 1.28, -.02), body), (IDX["spine_03"], (0, 1.32, -.02), (0, 1.45, -.02), body),
           (IDX["neck_01"], (0, 1.52, -.03), (0, 1.57, -.02), .06), (IDX["Head"], (0, 1.64, 0), (0, 1.76, 0), .09)]
    for s in "lr":
        sg = 1 if s == "l" else -1
        out += [(IDX["clavicle_" + s], (sg * .10, 1.46, -.03), (sg * .17, 1.455, -.05), .07), (IDX["upperarm_" + s], h("upperarm_" + s), h("lowerarm_" + s), arm), (IDX["lowerarm_" + s], h("lowerarm_" + s), h("hand_" + s), arm),
                (IDX["hand_" + s], h("hand_" + s), h("hand_" + s) + [sg * .10, 0, 0], arm), (IDX["thigh_" + s], h("thigh_" + s), h("calf_" + s), leg), (IDX["calf_" + s], h("calf_" + s), h("foot_" + s), leg * .8), (IDX["foot_" + s], h("foot_" + s), h("foot_" + s) + [0, -.05, .08], leg * .7)]
    return out


def fist(s, r=.060):
    """Middle of the closed hand."""
    return (GR if s == "r" else GL)[:3, 3]


# --- beasts ------------------------------------------------------------------------------------------------------------------
class Beast:
    """A skeleton of at most 23 named joints. Poses are written as frames of global matrices, legs find their feet by themselves."""

    def __init__(self, bones, legs, scale=1.0, prefix="", budget=BUDGET):
        self.names = [b[0] for b in bones]
        self.at = np.array([b[2] for b in bones], float)
        self.parent = [self.names.index(b[1]) if b[1] else -1 for b in bones]
        self.i = {n: k for k, n in enumerate(self.names)}
        self.legs = legs  # name -> (upper, lower, foot or None, sole point, pole)
        self.scale, self.prefix, self.budget = scale, prefix, budget
        self.clips = {}
        assert len(bones) <= len(BONES)

    def w(self, name):
        def fn(v):
            q = np.zeros((len(v), len(BONES)))
            q[:, self.i[name]] = 1
            return q
        return fn

    def rest(self):
        g = np.tile(np.eye(4), (len(self.names), 1, 1))
        g[:, :3, 3] = self.at
        return g

    def turn(self, g, name, r, move=None):
        """Rotates a joint and all that hangs on it, then moves it."""
        i = self.i[name]
        o, kids = g[i, :3, 3].copy(), {i}
        for k in range(i + 1, len(g)):
            if self.parent[k] in kids:
                kids.add(k)
        for k in kids:
            g[k, :3, :3] = r @ g[k, :3, :3]
            g[k, :3, 3] = o + r @ (g[k, :3, 3] - o) + (0 if move is None else np.array(move, float))

    def step(self, g, leg, sole, tilt=0.0):
        """Puts the sole of a leg on a point of the world."""
        up, lo, ft, sole0, pole = self.legs[leg]
        u, l = self.i[up], self.i[lo]
        end0 = self.at[self.i[ft]] if ft else np.array(sole0, float)
        target = np.array(sole, float) + (rot(X, tilt) @ (end0 - np.array(sole0, float)) if ft else 0)
        a, e0 = g[u, :3, 3].copy(), self.at[l] - self.at[u]
        f0 = end0 - self.at[l]
        l1, l2 = np.linalg.norm(e0), np.linalg.norm(f0)
        d = target - a
        dist = np.clip(np.linalg.norm(d), abs(l1 - l2) + 1e-3, (l1 + l2) * .999)
        d = norm(d)
        x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        y = math.sqrt(max(l1 * l1 - x * x, 0))
        p = np.array(pole, float)
        p = norm(p - d * (p @ d))
        e, w = a + d * x + p * y, a + d * dist
        g[u, :3, :3], g[l, :3, :3] = swing(e0, e - a), swing(f0, w - e)
        g[l, :3, 3] = e
        if ft:
            g[self.i[ft], :3, 3], g[self.i[ft], :3, :3] = w, rot(X, tilt)

    def skin_of(self, g):
        inv = np.tile(np.eye(4), (len(self.names), 1, 1))
        inv[:, :3, 3] = -self.at
        m = g @ inv
        m[..., :3, 3] *= self.scale
        full = np.tile(np.eye(4), (len(g), len(BONES), 1, 1))
        full[:, :len(self.names)] = m
        return full

    def add(self, name, frames, loop):
        self.clips[self.prefix + name] = (np.array(frames), loop)

    def baked(self):
        return {n: (self.skin_of(g), loop) for n, (g, loop) in self.clips.items()}

    def skeleton(self):
        w = GlbWriter()
        ids = []
        for i, n in enumerate(self.names):
            t = (self.at[i] - (self.at[self.parent[i]] if self.parent[i] >= 0 else 0)) * self.scale
            ids.append(w.node(name=n, translation=t.tolist(), rotation=[0, 0, 0, 1.0]))
        for i, p in enumerate(self.parent):
            if p >= 0:
                w.j["nodes"][ids[p]].setdefault("children", []).append(ids[i])
        w.j["scenes"][0]["nodes"].append(ids[0])
        inv = np.tile(np.eye(4), (len(ids), 1, 1))
        inv[:, :3, 3] = -self.at * self.scale
        sk = w.add("skins", {"joints": ids, "skeleton": ids[0], "inverseBindMatrices": w.acc(inv.transpose(0, 2, 1).reshape(-1, 16), "MAT4")})
        return w, ids, sk

    def write(self, out, uid, u, race, meta):
        w, ids, sk = self.skeleton()
        tris = []
        for lod, budget in enumerate(u.get("budget", self.budget)):
            made = u["make"](lod)
            if lod == 0 and "arms" in u:
                write_arms(f"{out}/{uid}-arms.glb", [shrink(x[0], 4 * x[1]) if isinstance(x, tuple) else x for x in u["arms"](0)])
            ps = [{**p, "v": p["v"] * self.scale} for p in fit_budget(made, budget)]
            d = u["pack"](ps, lod) if "pack" in u else U.pack(ps)
            tris.append(len(d["idx"]) // 3)
            w.j["scenes"][0]["nodes"].append(w.node(name=f"LOD{lod}", mesh=add_mesh(w, f"LOD{lod}", d), skin=sk))
            if lod == 0 and hasattr(self, "rig_of"):  # the same body with real bones only, for legs that are set in the game
                r, _, rk = self.skeleton()
                r.j["scenes"][0]["nodes"].append(r.node(name="body_mesh", mesh=add_mesh(r, "body_mesh", d), skin=rk))
                r.save(f"{out}/{uid}-rig.glb")
        for name, (g, loop) in self.clips.items():
            g = np.concatenate([g, g[:1]]) if loop else g
            an = {"name": name, "samplers": [], "channels": []}
            t = w.acc(np.arange(len(g)) / 30.0, "SCALAR", minmax=True)
            for i, n in enumerate(ids):
                loc = g[:, i] if self.parent[i] < 0 else np.linalg.inv(g[:, self.parent[i]]) @ g[:, i]
                q = mat_quat(loc[:, :3, :3])
                for k in range(1, len(q)):
                    if q[k] @ q[k - 1] < 0:
                        q[k] = -q[k]
                for path, v, kind in (("rotation", q, "VEC4"), ("translation", loc[:, :3, 3] * self.scale, "VEC3")):
                    an["samplers"].append({"input": t, "output": w.acc(v, kind)})
                    an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": n, "path": path}})
            w.add("animations", an)
        w.save(f"{out}/{uid}.glb")
        meta["units"][uid] = {"name": u["name"], "race": race, "tris": tris, "clips": list(self.clips), "states": [self.prefix + s for s in u["states"]], "source": u["source"], "own_rig": True, **u.get("extra", {})}
        if hasattr(self, "rig_of"):
            meta["units"][uid]["rig"] = self.rig_of()
        print(uid, u["name"], tris, flush=True)


SUFFER_HORSE = ["hit_a", "hit_b", "hit_a", "hit_b", "hit_a", "rear_back", "death_left", "death_right", "death_left", "death_right"]
SUFFER_GIANT = ["flinch", "flinch", "flinch", "flinch", "flinch", "stumble", "death", "death", "death", "death"]


def cycle(phase, duty):
    """Way of a foot: (-1..1 along the ground from front to back, lift 0..1)."""
    t = phase % 1
    if t < duty:
        return 1 - 2 * t / duty, 0.0
    q = (t - duty) / (1 - duty)
    return -1 + 2 * (q * q * (3 - 2 * q)), math.sin(math.pi * q)


HORSE_STATES = ["idle", "run", "slash_right", "slash_left", "thrust", "rear_strike"] + SUFFER_HORSE
