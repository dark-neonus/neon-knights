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
        for lod, budget in enumerate(self.budget):
            made = u["make"](lod)
            if lod == 0 and "arms" in u:
                write_arms(f"{out}/{uid}-arms.glb", [shrink(x[0], 4 * x[1]) if isinstance(x, tuple) else x for x in u["arms"](0)])
            ps = [{**p, "v": p["v"] * self.scale} for p in fit_budget(made, budget)]
            d = U.pack(ps)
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


# --- horse and rider -----------------------------------------------------------------------------------------------------------
class Horse(Beast):
    SEAT, K = np.array([0, .74, .02]), 1.08  # moves a seated man onto the saddle

    def __init__(self, rig):
        s = lambda x: (.17 * x,)
        bones = [("body", None, (0, 1.38, 0)), ("neck", "body", (0, 1.52, .58)), ("head", "neck", (0, 2.08, 1.02)), ("tail", "body", (0, 1.56, -.88))]
        legs = {}
        for n, sx in (("l", 1), ("r", -1)):
            bones += [("fu_" + n, "body", (.17 * sx, 1.24, .50)), ("fl_" + n, "fu_" + n, (.18 * sx, .68, .54)), ("ff_" + n, "fl_" + n, (.18 * sx, .19, .53)),
                      ("hu_" + n, "body", (.18 * sx, 1.30, -.52)), ("hl_" + n, "hu_" + n, (.20 * sx, .66, -.80)), ("hf_" + n, "hl_" + n, (.20 * sx, .19, -.72))]
            legs["f" + n] = ("fu_" + n, "fl_" + n, "ff_" + n, (.18 * sx, 0, .58), (0, 0, 1))
            legs["h" + n] = ("hu_" + n, "hl_" + n, "hf_" + n, (.20 * sx, 0, -.67), (0, 0, -1))
        # The rider: his bones stand for groups of human bones, posed on the human rig.
        self.rig = rig
        g = self.seated()
        self.g0 = g
        put = lambda b: self.SEAT + self.K * g[IDX[b], :3, 3]
        self.man = [("r_spine", "body", "spine_01"), ("r_head", "r_spine", "neck_01"), ("r_ur", "r_spine", "upperarm_r"), ("r_lr", "r_ur", "lowerarm_r"), ("r_hr", "r_lr", "hand_r"), ("r_ul", "r_spine", "upperarm_l"), ("r_ll", "r_ul", "lowerarm_l")]
        bones += [(n, p, put(h)) for n, p, h in self.man]
        super().__init__(bones, legs, prefix="ride_")
        to = {b: "body" for b in BONES}
        to |= {b: "r_spine" for b in ("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r")} | {"neck_01": "r_head", "Head": "r_head", "upperarm_r": "r_ur", "lowerarm_r": "r_lr", "hand_r": "r_hr", "upperarm_l": "r_ul", "lowerarm_l": "r_ll", "hand_l": "r_ll"}
        self.map = np.zeros((len(BONES), len(BONES)))
        for b, n in to.items():
            self.map[IDX[b], self.i[n]] = 1
        self.make_clips()

    def seated(self):
        r = self.rig
        g = r.clip("idle")[0][0].copy()
        g[:, :3, 3] -= [g[IDX["pelvis"], 0, 3], 0, g[IDX["pelvis"], 2, 3]]
        for s, sx in (("l", 1), ("r", -1)):
            r.reach(g, s, np.array([sx * .37, .43, .16]), rot(Y, .25 * sx) @ rot(X, -.15) @ g[IDX["foot_" + s], :3, :3], np.array([sx * .45, .2, 1.0]), ("thigh_", "calf_", "foot_"))
            f, b = IDX["foot_" + s], IDX["ball_" + s]
            g[b] = g[f] @ np.linalg.inv(r.bind["foot_" + s]) @ r.bind["ball_" + s]
        self.arms(g, (-.36, 1.12, .24, -.10, .95, .35, 0, 0))
        return g

    def arms(self, g, q, rein=(.10, 1.10, .34)):
        r = self.rig
        r.twist(g, "spine_01", rot(Y, q[6]) @ rot(X, q[7]))
        r.twist(g, "neck_01", rot(Y, -.8 * q[6]) @ rot(X, -.6 * q[7]))
        d = norm(np.array(q[3:6], float))
        z = np.array([0, 0, 1.0]) if abs(d[2]) < .85 else np.array([0, -1.0, 0])
        r.hold(g, "r", q[:3], d, z, [-1, -.6, -.4])
        r.hold(g, "l", rein, [-.9, .3, .2], [0, .1, 1], [1, -.8, -.3])

    def mount(self, ps):
        """Seats finished pieces of a man and hands his weights to the rider's bones."""
        out = []
        m = self.g0 @ np.array([self.rig.inv[b] for b in BONES])
        for x in ps:
            p, n = x if isinstance(x, tuple) else (x, None)
            w = p["w"].copy()
            if p["v"][:, 2].max() < -.02 and w[:, IDX["thigh_l"]].any():  # capes hang straight down
                w[:, IDX["pelvis"]] += w[:, [IDX["thigh_l"], IDX["thigh_r"]]].sum(1)
                w[:, [IDX["thigh_l"], IDX["thigh_r"]]] = 0
            w /= w.sum(1, keepdims=True)
            v = np.einsum("vb,bij,vj->vi", w, m[:, :3], np.c_[p["v"], np.ones(len(p["v"]))])
            q = {**p, "v": self.SEAT + self.K * v, "w": w @ self.map}
            out.append(q if n is None else (q, n))
        return out

    def ride(self, g, man):
        """Copies the pose of the human rig onto the rider, on top of the moving horse."""
        b = g[0] @ np.linalg.inv(self.rest()[0])
        a = np.eye(4)
        a[:3, :3] *= self.K
        a[:3, 3] = self.SEAT
        ai = np.linalg.inv(a)
        for n, _, h in self.man:
            i, k = self.i[n], IDX[h]
            m = b @ a @ man[k] @ np.linalg.inv(self.g0[k]) @ ai
            g[i] = m @ self.rest()[i]

    def frame(self, body=(0, 0, 0), pitch=0.0, roll=0.0, neck=0.0, head=0.0, tail=0.0, feet=None, man=None, sway=0.0):
        g = self.rest()
        self.turn(g, "body", rot(X, pitch) @ rot(Z, roll), body)
        self.turn(g, "neck", rot(X, neck) @ rot(Y, sway))
        self.turn(g, "head", rot(X, head))
        self.turn(g, "tail", rot(X, tail) @ rot(Z, sway))
        for leg, (_, _, _, sole, _) in self.legs.items():
            q = (feet or {}).get(leg, (0, 0, 0, 0))
            self.step(g, leg, np.array(sole) + q[:3], q[3])
        self.ride(g, man if man is not None else self.g0)
        return g

    def gallop(self, t):
        """Pose arguments of the gallop at phase t."""
        feet = {}
        for leg, ph in (("hl", 0), ("hr", .10), ("fl", .38), ("fr", .50)):
            z, up = cycle(t - ph, .30)
            feet[leg] = (0, .05 + .34 * up if up else 0, .52 * z + (.10 if leg[0] == "f" else -.02), .9 * up * (1 if leg[0] == "h" else -1) * (-1 if leg[0] == "f" else 1))
        a = 2 * np.pi * t
        return dict(body=(0, -.07 + .06 * np.sin(a + 2.2), 0), pitch=.085 * np.sin(a + .6), neck=.22 - .13 * np.sin(a + .9), head=-.12 + .08 * np.sin(a), tail=.75 + .12 * np.sin(a), feet=feet)

    def make_clips(self):
        r = self.rig
        base = self.seated()

        def man(q=None, bob=0.0, lean=0.0):
            g = base.copy()
            self.arms(g, q if q is not None else (-.36, 1.12 + bob, .24, -.10, .95, .35, 0, lean), (.10, 1.10 + bob, .36))
            return g
        n = 72
        self.add("idle", [self.frame(neck=.03 * np.sin(a), head=.06 * np.sin(a + 1), tail=.05 + .05 * np.sin(2 * a), sway=.07 * np.sin(a), body=(0, .008 * np.sin(a) - .008, 0), man=man(bob=.006 * np.sin(a))) for a in np.arange(n) * 2 * np.pi / n], True)
        n = 16
        self.add("run", [self.frame(**self.gallop(i / n), man=man((-.38, 1.10 + .02 * np.sin(i / n * 6.28), .14, -.25, .90, .10, 0, .20))) for i in range(n)], True)
        carry = (-.36, 1.12, .24, -.10, .95, .35, 0, .10)
        sets = {"slash_right": [(0, carry), (7, (-.42, 1.62, -.10, -.35, .8, -.55, -.55, .0)), (CONTACT, (-.48, 1.10, .34, -.75, -.45, .75, .05, .26)), (17, (-.30, .98, .42, .2, -.45, .9, .45, .26)), (32, carry)],
                "slash_left": [(0, carry), (7, (.10, 1.62, .18, .75, .7, -.3, .55, .0)), (CONTACT, (.24, 1.18, .46, .80, -.35, .7, .5, .22)), (17, (-.05, 1.0, .46, -.3, -.5, .9, .0, .26)), (32, carry)],
                "thrust": [(0, carry), (7, (-.36, 1.30, -.08, .0, -.05, 1, -.5, .0)), (CONTACT, (-.24, 1.22, .58, .0, -.22, 1, .4, .36)), (17, (-.24, 1.20, .54, .0, -.25, 1, .4, .36)), (32, carry)]}
        for name, k in sets.items():
            self.add(name, [self.frame(**self.gallop(i / 16.5), man=man(track(k, i))) for i in range(33)], False)

        def rear(i, up, total):
            k = ease(i, 0, 11) * (1 - ease(i, total - 16, total - 4))
            kick = math.sin(i * .62)
            feet = {"fl": (0, 1.05 * k + .16 * kick * k, .42 * k, -.9 * k), "fr": (0, 1.05 * k - .16 * kick * k, .42 * k, -.9 * k), "hl": (0, 0, .24 * k, 0), "hr": (0, 0, .20 * k, 0)}
            return dict(body=(0, .16 * k * up, -.05 * k), pitch=-.72 * k * up, neck=.28 * k, head=.25 * k, tail=.2 * k, feet=feet)
        high = [(0, carry), (9, (-.34, 1.72, .05, -.1, .9, -.35, -.2, .15)), (13, (-.38, 1.20, .48, -.2, -.25, 1, .2, .5)), (19, (-.36, 1.05, .46, -.1, -.4, 1, .2, .5)), (38, carry)]
        self.add("rear_strike", [self.frame(**rear(i, .75, 39), man=man(track(high, i))) for i in range(39)], False)
        for name, sx in (("hit_a", 1), ("hit_b", -1)):
            fr = []
            for i in range(20):
                k = math.exp(-i / 5) * min(i / 2, 1)
                fr.append(self.frame(body=(-.07 * sx * k, -.10 * k, -.06 * k), roll=.10 * sx * k, neck=-.35 * k, head=.35 * k, sway=.3 * sx * k, tail=.5 * k, feet={"fl": (0, .12 * k, 0, 0), "hr": (0, .10 * k, 0, 0)}, man=man((-.38, 1.14, .16, -.3, .9, .1, .4 * sx * k, -.45 * k))))
            self.add(name, fr, False)
        self.add("rear_back", [self.frame(**rear(i, 1, 60), man=man((-.40, 1.25, .10, -.4, .9, 0, 0, .35 * ease(i, 0, 11) * (1 - ease(i, 44, 56))))) for i in range(60)], False)
        for name, sx in (("death_left", 1), ("death_right", -1)):
            fr = []
            for i in range(56):
                k, j = ease(i, 4, 27) ** 1.4, ease(i, 0, 10)
                b = .035 * math.sin(max(i - 27, 0) * .9) * math.exp(-max(i - 27, 0) / 5)
                roll = -sx * (1.52 * k - b)
                feet = {}
                g = self.rest()
                self.turn(g, "body", rot(Z, roll) @ rot(X, .16 * j * (1 - k)), (sx * .55 * k, -(.93 * k + .22 * j * (1 - k)), 0))
                self.turn(g, "neck", rot(Z, roll * .10) @ rot(X, .45 * j - .1 * k))
                self.turn(g, "tail", rot(X, .3 * k))
                for leg, (up, lo, ft, sole, pole) in self.legs.items():
                    # Lying, the legs stretch away from the body; before that they buckle.
                    p = np.array(sole, float)
                    flat = np.array([sx * (.55 + .95), .12 + (.30 if (leg[1] == "l") != (sx > 0) else 0), p[2] * 1.15 + (.18 if leg[1] == "l" else -.05)])
                    self.legs[leg] = (up, lo, ft, sole, pole)
                    self.step(g, leg, p * (1 - k) + flat * k, 0)
                    g[self.i[ft], :3, :3] = rot(Z, roll) @ g[self.i[ft], :3, :3] if k > .3 else g[self.i[ft], :3, :3]
                self.ride(g, man((-.40, 1.10, .16, -.6 * sx, .7, .3, .5 * sx * j, .35 * j)))
                fr.append(g)
            self.add(name, fr, False)

    def flesh(self, lod, coat, mane, hoof="black", tris=(1500, 470, 118), wild=False):
        """Body of the horse. coat: tile or function of (points, normals)."""
        def f(p):
            q = mirrored(p)
            d = join(.10, ell(q, (0, 1.38, .0), (.27, .31, .74)), ell(q, (0, 1.42, .48), (.23, .34, .34)), ell(q, (.05, 1.43, -.56), (.22, .33, .38)))
            d = join(.08, d, cap(q, (0, 1.52, .60), (0, 2.08, .98), .20, .115), cap(q, (0, 2.14, 1.02), (0, 1.86, 1.40), .115, .068), ell(q, (0, 2.04, 1.12), (.075, .13, .13)))
            d = join(.02, d, cap(q, (.055, 2.24, .97), (.075, 2.37, .96), .034, .006))
            d = join(.05, d, cap(q, (.17, 1.28, .49), (.18, .70, .55), .125, .062), cap(q, (.19, 1.32, -.52), (.20, .96, -.50), .19, .125), cap(q, (.20, 1.0, -.50), (.20, .67, -.79), .115, .058))
            return join(.025, d, cap(q, (.18, .70, .55), (.18, .20, .53), .056, .040), cap(q, (.20, .67, -.79), (.20, .20, -.72), .054, .040),
                        cap(q, (.18, .14, .54), (.18, .02, .60), .048, .072), cap(q, (.20, .14, -.71), (.20, .02, -.66), .048, .072))
        segs = [(self.i["body"], (0, 1.40, .45), (0, 1.40, -.55), .30), (self.i["neck"], (0, 1.62, .68), (0, 2.02, .96), .15), (self.i["head"], (0, 2.14, 1.04), (0, 1.86, 1.40), .10)]
        for s in "lr":
            for a, b, r in (("fu_", "fl_", .09), ("fl_", "ff_", .05), ("hu_", "hl_", .11), ("hl_", "hf_", .05)):
                segs.append((self.i[a + s], self.at[self.i[a + s]] - [0, .10 if a[1] == "u" else 0, 0], self.at[self.i[b + s]], r))
            for a in ("ff_", "hf_"):
                segs.append((self.i[a + s], self.at[self.i[a + s]], self.at[self.i[a + s]] + [0, -.15, .05], .06))
        base = coat if callable(coat) else lambda c, n: np.full(len(c), coat, object)

        def mat(c, n):
            m = np.array(base(c, n), object)
            m[c[:, 1] < .10] = hoof
            return m
        ps = [sculpt(f, (-.45, -.03, -1.02), (.45, 2.42, 1.52), .026, tris[lod], mat, near(segs, .035), smooth=60)]
        for sx in (-1, 1):
            ps.append(skin(S.lathe([(0, -.022), (.020, 0), (0, .022)], pick(lod, 6, 4, 3), "glow" if wild else "black", center=(sx * .088, 2.10, 1.13)), self.w("head")) if lod < 2 or wild else None)
        ps = [p for p in ps if p]
        # Mane and tail in locks.
        k = pick(lod, 9, 6, 3)
        nw = near(segs[:3], .05)
        for i in range(k):
            t = i / (k - 1)
            o = np.array([0, 1.78 + .52 * t, .60 + .36 * t - .04])
            tip = o + (np.array([.20 + .03 * (i % 2), -.30 + .06 * (i % 3), -.10]) if not wild else np.array([.03 * (-1) ** i, .16 + .05 * (i % 2), -.30]))
            mid = o * .5 + tip * .5 + ([.07, .05, .02] if not wild else [0, .05, 0])
            ps.append(sweep([o - [0, .06, -.02], mid, tip], [.050, .046, .004] if lod < 2 else [.085, .06, .01], pick(lod, 5, 4, 3), mane, nw, tint=3.0 if wild else 0.0))
        ps.append(sweep([(0, 2.28, .98), (0, 2.27, 1.10), (.02, 2.10, 1.20)], [.03, .035, .004], pick(lod, 5, 4, 3), mane, self.w("head"), tint=3.0 if wild else 0.0))
        tail = [(0, 1.58, -.86), (0, 1.56, -1.04), (0, 1.22, -1.15), (.02, .72, -1.10)] if not wild else [(0, 1.58, -.86), (0, 1.66, -1.06), (0, 1.55, -1.34), (.02, 1.70, -1.62)]
        ps.append(sweep(tail if lod < 2 else tail[::1], [.035, .070, .095, .008], pick(lod, 7, 5, 3), mane, self.w("tail"), tint=3.0 if wild else 0.0))
        return [keep(p) if wild and i else p for i, p in enumerate(ps)]

    def tack(self, lod, leather="leather", metal="gold", blanket="cloth", tint=1.0, y0=.98, tear=0.0, seed=1, length=.62):
        """Saddle, reins, breast strap and a blanket that shows the side."""
        n, rng = pick(lod, 9, 6, 3), np.random.default_rng(seed)
        rows = []
        for i, z in enumerate(np.linspace(-length, .30, pick(lod, 6, 4, 2))):
            rump = math.exp(-((z + .55) / .30) ** 2)
            half = .315 + .02 * np.cos(z * 3) + .070 * rump
            r = []
            for j, a in enumerate(np.linspace(-1, 1, 2 * n + 1)):
                th = np.clip(abs(a) * 2, 0, 1) * 1.45
                x, y = half * np.sin(th), 1.39 + (.355 + .035 * rump) * np.cos(th)
                if abs(a) > .5:
                    y -= (abs(a) - .5) * 2 * (1.42 - y0) - (tear * rng.uniform(0, 1) if abs(a) == 1 else 0)
                    x += .035 * (abs(a) - .5) * 2
                r.append((x * np.sign(a), y, z * (1 + .05 * (abs(a) > .9))))
            rows.append(r)
        b = cloth(np.array(rows), blanket, tint=tint, smooth=60)
        ps = [skin(b, self.w("body"))]
        if lod < 2:
            ps.append(skin(S.box((.34, .07, .46), leather, (0, 1.735, -.02), .85), self.w("body")))
            ps += [skin(S.box((.30, .13, .05), leather, (0, 1.80, z), .7), self.w("body")) for z in (-.25, .22)]
            for sx in (-1, 1):
                ps.append(sweep([(sx * .075, 1.92, 1.32), (sx * .13, 1.95, .90), (sx * .10, 1.92, .44)], .010, 3, leather, near([(self.i["head"], (0, 1.92, 1.32), (0, 1.94, 1.1), .1), (self.i["neck"], (0, 1.95, .95), (0, 1.9, .7), .1), (self.i["body"], (0, 1.92, .5), (0, 1.9, .4), .1)], .05)))
                ps.append(sweep([(sx * .245, 1.50, .30), (sx * .20, 1.40, .70), (0, 1.36, .85)], .022, 4, leather, self.w("body")))
                ps.append(sweep([(sx * .10, 2.05, 1.20), (sx * .085, 2.24, 1.01)], .011, 3, leather, self.w("head")))
            ps += [skin(S.lathe([(.072, -.018), (.080, 0), (.072, .018)], pick(lod, 9, 6), leather, center=(0, 0, 0)), self.w("head"))]
            m = aim((0, 1.95, 1.285), (0, -.60, .80), (0, .8, .6))
            ps[-1] = {**ps[-1], "v": ps[-1]["v"] @ m[:3, :3].T + m[:3, 3]}
            ps.append(skin(S.lathe([(0, 0), (.05, .01), (0, .035)], pick(lod, 7, 5), metal, center=(0, 0, 0)), self.w("body")))
            m = aim((0, 1.36, .86), (0, .1, 1), (1, 0, 0))
            ps[-1] = {**ps[-1], "v": ps[-1]["v"] @ m[:3, :3].T + m[:3, 3]}
        return ps


HORSE_STATES = ["idle", "run", "slash_right", "slash_left", "thrust", "rear_strike"] + SUFFER_HORSE
