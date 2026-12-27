"""The three heroes: King of Men, Elf Queen, Dracula. Their cloth, plate and faces lie on a painted sheet (hero_paint.py), see atlas.PARTS."""
from more import *

HERO = (10000, 2600, 800)
V3 = lambda *a: np.array(a, float)
L = lambda b, s: B[f"{b}_{s}"]
HEAD_ONLY = lambda v: np.eye(len(BONES))[[IDX["Head"]] * len(v)]


# --- heads: the face is painted from the front and lies on x -.11 to .11, y 1.585 to 1.805 ------------------------------------
def true(p, fn):
    """Collapsed corners go back onto the sculpted surface and take its own normals, so that few triangles look smooth."""
    def slope(v, e=.0022):
        g = np.stack([fn((v + d)[None, None])[0, 0] - fn((v - d)[None, None])[0, 0] for d in np.eye(3) * e], -1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    v = p["v"].copy()
    for _ in range(3):
        v -= slope(v) * np.clip(fn(v[None, None])[0, 0], -.004, .004)[:, None] * .8
    return {**p, "v": v, "nor": slope(v, .0035)}


def visage(fn, hair, lod, tris=(1750, 460, 90)):
    """Sculpted head: fn = distance function, hair(x, y, z) -> where the scalp is."""
    def names(c, n):
        return np.where(hair(np.abs(c[:, 0]), c[:, 1], c[:, 2]), "locks", "face")
    p = sculpt(fn, (-.19, 1.47, -.17), (.19, 1.88, .15), pick(lod, .0050, .0065, .0075), pick(lod, *tris), names, "Head", smooth=70)
    p = true(p, fn)
    t = p["v"][p["f"]]
    on = names(t.mean(1), None) == "face"
    uv = np.stack([(t[..., 0] + .11) / .22, (1.805 - t[..., 1]) / .22], -1)
    p["uv"][on] = atlas.remap(np.clip(uv, .004, .996), "face")[on]
    low = on & (t[..., 1].mean(1) < 1.592)
    p["uv"][low] = atlas.remap(np.clip(np.stack([t[..., 0] * 3 + .5, (1.60 - t[..., 1]) * 6], -1), .02, .98), "flesh")[low]
    return keep(p) if lod == 0 else {k: q for k, q in p.items() if k != "nor"}  # the others are collapsed once more


def placed(p, m):
    q = S.place(p, m)
    return {**q, "nor": p["nor"] @ m[:3, :3].T} if len(p.get("nor", ())) > 300 else {k: x for k, x in q.items() if k != "nor"}


def elbow(s, lod, mat, r):
    """Fills the sleeve where the arm bends."""
    p = S.lathe([(0, -r), (r * .75, -r * .66), (r, 0), (r * .75, r * .66), (0, r)][:: pick(lod, 1, 1, 2)], pick(lod, 10, 6, 4), mat, center=B["lowerarm_" + s], smooth=80)
    return skin(p, lambda v: (np.eye(len(BONES))[[IDX["upperarm_" + s]] * len(v)] + np.eye(len(BONES))[[IDX["lowerarm_" + s]] * len(v)]) / 2)


def drift(v):
    """Long hair: the head leads, the ends lie on the back."""
    w = np.zeros((len(v), len(BONES)))
    t = np.clip((v[:, 1] - 1.42) / .20, 0, 1)
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = t, 1 - t
    return w


def lock(path, r, lod, w=drift, mat="locks", flat=.45, segs=(4, 4, 3)):
    path, r = np.array(path, float), np.asarray(r, float)
    if lod > 1:
        k = np.unique(np.r_[np.arange(0, len(path), 2), len(path) - 1])
        path, r = path[k], r[k]
    return sweep(path, r, pick(lod, *segs), mat, w, flat=flat, smooth=85, caps=False) | ({"keep": True} if lod == 0 else {})


def mane(lod, length, count, layers=2, front=.62, wide=1.0, wave=.012, r=.024, seed=4):
    """Hair combed from the crown to the sides and the back. front: angle beside the face where it begins."""
    rng, ps = np.random.default_rng(seed), []
    for t in range(pick(lod, layers, 1, 1)):
        n = pick(lod, count - 7 * t, count * 2 // 3, count // 3)
        for i in range(n):
            a = front + (2 * np.pi - 2 * front) * (i + .5 * (t % 2)) / max(n - 1 + (t % 2), 1)
            d, l = V3(np.sin(a), 0, np.cos(a)), length * rng.uniform(.82, 1.08) * (1 - .22 * t)
            back, o = .5 - .5 * np.cos(a), 1 + .05 * (layers - 1 - t)
            c = lambda rx, rz, y: V3(d[0] * rx * o, y, d[2] * rz * o - .020)
            path = [c(.030, .030, 1.842), c(.070, .085, 1.808), c(.093, .112, 1.735), c(.098, .120, 1.640)]
            for q in (.35, .7, 1):
                y = 1.640 - l * q
                rest = wide * (.100 + .055 * min(1, (1.640 - y) / .16))  # shoulders push it out
                path.append(V3(d[0] * rest * 1.12 + wave * np.sin(q * 6 + i * 1.7), y, d[2] * rest * (1.0 + .28 * back) - .022 + wave * np.cos(q * 5 + i)))
            ps.append(lock(path, np.array([.6, 1, 1.1, 1.1, 1, .75, .08]) * r * pick(lod, 1, 1.3, 2.2), lod))
    return ps


def gem(at, r, lod, mat="lining", bone="Head", shine=.45, rz=.7):
    return keep(lit(S.rigid(S.lathe([(0, -r * 1.2), (r, 0), (0, r * 1.2)], pick(lod, 6, 5, 4), mat, rz=rz, center=at), bone), shine))


def disc(at, prof, lod, mat, bone):
    """Round boss that faces forward."""
    p = S.lathe(prof, pick(lod, 10, 6), mat, smooth=50)
    return S.rigid(strip(S.place(p, aim(at, (0, 0, 1), (0, 1, 0)))), bone)


# --- cloth -------------------------------------------------------------------------------------------------------------------
def great_cape(lod, top=(.225, .150), hem=(.50, .52), wide=(1.75, 1.45), y1=1.475, y0=.03, folds=6, deep=.05, hem_fn=None, trim=None, z=-.035, float_=False):
    """Cape round the shoulders with the painted picture on its back. hem_fn(u in -1..1) -> how much the hem rises."""
    rows, cols = pick(lod, 8, 5, 2), pick(lod, 20, 12, 5)
    def sheet(off):
        out = []
        for i in range(rows + 1):
            t, r = i / rows, []
            for c in range(cols + 1):
                u = 2 * c / cols - 1
                a = np.pi + u * (wide[0] + (wide[1] - wide[0]) * t)
                k = 1 + deep * t ** .8 * np.cos(np.pi * u * folds) * (lod < 2)
                rx, rz = top[0] + (hem[0] - top[0]) * t ** .85 + off, top[1] + (hem[1] - top[1]) * t ** 1.05 + off
                y = y1 + (y0 - y1) * t - .045 * (1 - t) * abs(np.sin(a)) + (hem_fn(u) * t ** 4 if hem_fn and lod < 2 else 0)
                r.append((np.sin(a) * rx * k, y, np.cos(a) * rz * k + z))
            out.append(r)
        return np.array(out)[::-1]
    def hang(p):
        w = legs_follow(p["v"], y0, .98, .70 if float_ else .45)
        t = np.clip((p["v"][:, 1] - 1.02) / .28, 0, 1)[:, None]
        w = w * (1 - t)
        w[:, IDX["spine_03"]] += t[:, 0]
        if float_:  # it streams behind the trailing legs
            k = np.clip((.62 - p["v"][:, 1]) / .5, 0, 1) * .85
            for s in "lr":
                x = w[:, IDX["thigh_" + s]] * k
                w[:, IDX["thigh_" + s]] -= x
                w[:, IDX["calf_" + s]] += x
            for b in ("thigh_", "calf_"):  # both legs carry it alike, so that it does not tear between them
                w[:, [IDX[b + "l"], IDX[b + "r"]]] = w[:, [IDX[b + "l"], IDX[b + "r"]]].mean(1, keepdims=True)
        return {**p, "w": w}
    s = sheet(0)
    ps = [hang(S.grid(s, "cape", closed=False, smooth=75)), hang(S.grid(sheet(-.010)[:, ::-1], "lining", closed=False, smooth=75))]
    if trim and lod < 2:  # a roll of fur or gold along the open edges and the hem
        ps.append(hang(sweep(np.vstack([s[::-1, 0], s[0, 1:-1], s[:, -1]]), trim[1], 3, trim[0], "spine_03")))
    return [keep(p) for p in ps]


def panel(lod, mat, y1, y0, w1, w0, z1, z0, follow=.5, point=0.0, fold=.010, back="lining"):
    """Hanging strip in front (z above 0) with its picture upright."""
    rows, cols = pick(lod, 7, 4, 2), pick(lod, 6, 3, 1)
    g = np.array([[((w1 + (w0 - w1) * t) * u, y1 + (y0 - y1) * t - point * t * (1 - abs(u)), z1 + (z0 - z1) * t ** .8 - .30 * (w1 + (w0 - w1) * t) * u * u + fold * t * np.cos(np.pi * u * 2)) for u in np.linspace(-1, 1, cols + 1)] for t in np.linspace(1, 0, rows + 1)])
    p = S.merge([S.grid(g, mat, closed=False, smooth=70), S.grid(g[:, ::-1] - [0, 0, .006], back, closed=False, smooth=70)])
    return keep({**p, "w": legs_follow(p["v"], y0, y1, follow)})


def coat(lod, mat, y0, gap, r=(.158, .132), flare=.17, y1=1.03, folds=.03, edge="braid", follow=.62, turns=9, back=.0):
    """Skirt of a long coat, open in front by the angle gap, with a golden edge."""
    rows, cols = pick(lod, 6, 4, 2), pick(lod, 18, 12, 6)
    def g(off):
        out = []
        for t in np.linspace(1, 0, rows + 1):
            k, w = t ** .85, gap * (.35 + .65 * t)
            q = lambda a: 1 + folds * k * np.cos(a * turns) * (lod < 2)
            out.append([((r[0] + flare * k + off) * np.sin(a) * q(a), y1 + (y0 - y1) * t, (r[1] + (flare + back * (np.cos(a) < 0)) * k + off) * np.cos(a) * q(a) - .03) for a in np.linspace(w, 2 * np.pi - w, cols + 1)])
        return np.array(out)
    s, on = g(0), lambda p: {**p, "w": legs_follow(p["v"], y0, y1, follow)}
    ps = [on(S.grid(s, mat, closed=False, smooth=70, tile=(pick(lod, 3, 3, 1), 1))), on(S.grid(g(-.008)[:, ::-1], "lining", closed=False, smooth=70))]
    if lod < 2 and edge:
        ps.append(on(sweep(np.vstack([s[::-1, 0], s[0, 1:-1], s[:, -1]]), .0075, 3, edge, "pelvis")))
    return ps


def neck(lod, r):
    p = S.lathe([(r * 1.35, 1.455), (r * 1.05, 1.50), (r, 1.55), (r, 1.63)], pick(lod, 14, 8, 5), "flesh", center=(0, 0, -.022), smooth=80)
    return [skin(p, between("neck_01", "Head", 1.53, 1.60))]


def ring(lod, r, y, h, mat, bone, rz=.84, z=-.03):
    return S.rigid(S.lathe([(r, -h), (r + .004, 0), (r, h)], pick(lod, 20, 12, 6), mat, rz=rz, center=(0, y, z), smooth=50), bone)


def firm(tube, lod):
    """Layers of the trunk lie close upon each other: from near they must not be collapsed."""
    return lambda *a, **k: keep(tube(*a, **k)) if lod == 0 else tube(*a, **k)


def shoulder(s):
    return lambda v: np.eye(len(BONES))[IDX["clavicle_" + s]] * .5 + np.eye(len(BONES))[IDX["upperarm_" + s]] * .5 + np.zeros((len(v), 1))


def dome(s, lod, r, mat, lift=.0, out=.0, rim="braid", low=1.45):
    """Shoulder plate: part of a ball round the joint, its rim turned out."""
    sg = 1 if s == "l" else -1
    m = aim(B["upperarm_" + s] + [sg * out, lift, 0], (sg * .55, 1, 0), (0, 0, 1))
    prof = [(r * np.sin(q), r * np.cos(q)) for q in np.linspace(low, .02, pick(lod, 6, 4, 3))]
    ps = [skin(S.place(S.lathe(prof, pick(lod, 14, 9, 6), mat, smooth=60), m), shoulder(s))]
    if lod < 2:
        x, y = prof[0]
        ps.append(skin(S.place(S.lathe([(x + .002, y - .012), (x + .009, y), (x + .001, y + .013)], pick(lod, 14, 9), rim, smooth=50), m), shoulder(s)))
    return ps


def plated_arm(limb_, s, lod, up, low):
    m, sg = pick(lod, 11, 7, 4), 1 if s == "l" else -1
    ps = [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.12, .020), (.5, .022), (1.03, .018)], m, up, s, smooth=60),
          limb_("lowerarm", "hand", ["lowerarm"], [(.08, .034), (.22, .030), (.60, .022), (.90, .026), (.99, .040)], m, low, s, smooth=45)]
    if lod < 2:
        ps += [limb_("lowerarm", "hand", ["lowerarm"], [(q, o), (q + .035, o + .006), (q + .07, o)], m, "braid", s, smooth=45) for q, o in ((.10, .036), (.90, .036))]
        ps.append(skin(S.place(strip(spike((0, 0, 0), (0, .055, 0), .046, "bright", "hand_r", pick(lod, 8, 5))), aim(B["lowerarm_" + s] + [0, 0, -.022], (sg * .05, .1, -1), (0, 1, 0))), "lowerarm_" + s))
    return ps


def plated_leg(limb_, s, lod, mat):
    m = pick(lod, 11, 7, 4)
    ps = [limb_("thigh", "calf", ["thigh"], [(.25, .012), (.6, .014), (1.02, .014)], m, "leather", s, smooth=60), limb_("calf", "foot", ["calf"], [(.05, .030), (.30, .028), (.60, .022), (.97, .030)], m, mat, s, smooth=45)]
    if lod < 2:
        ps.append(limb_("calf", "foot", ["calf"], [(.90, .032), (.94, .038), (.98, .032)], m, "braid", s, smooth=45))
        ps.append(skin(S.place(S.lathe([(.062, -.030), (.066, .0), (.040, .030), (0, .044)], pick(lod, 10, 6), "bright", smooth=50), aim(B["calf_" + s] + [0, .01, .030], (0, .15, 1), (0, 1, 0))), "calf_" + s))
    return ps


def sabaton(s, lod, mat="engraved"):
    x, n = L("foot", s)[0], pick(lod, 9, 6, 4)
    rows = [[(x + hw * np.sin(a), y0 + (h - y0) * (.5 - .5 * np.cos(a)), z) for a in np.arange(n) * 2 * np.pi / n] for z, hw, h, y0 in ((-.145, .025, .08, .01), (-.12, .045, .14, 0), (-.03, .050, .145, 0), (.06, .053, .092, 0), (.13, .040, .062, 0), (.205, .006, .034, .012))[:: pick(lod, 1, 1, 2)]]
    p = S.grid(rows, mat, cap=(True, True), smooth=45)
    w, t = np.zeros((len(p["v"]), len(BONES))), np.clip((p["v"][:, 2] - .03) / .05, 0, 1)
    w[:, IDX["ball_" + s]], w[:, IDX["foot_" + s]] = t, 1 - t
    return {**p, "w": w}


# --- shared by the three ------------------------------------------------------------------------------------------------------
def front_of(fit):
    """on(x, y, off) -> point on the front of the trunk."""
    v = fit.v[(fit.w[:, [IDX[b] for b in U.TORSO]].sum(1) > .5) & (fit.v[:, 2] > -.01)]
    def on(x, y, off=0.0):
        d = (v[:, 0] - x) ** 2 + (v[:, 1] - y) ** 2
        k = np.argsort(d)[:10]
        q = 1 / (d[k] + 2e-4)
        return V3(x, y, (v[k, 2] * q).sum() / q.sum() + off)
    return on


def ribbon(rows, mat, w, back=None, thick=.004, **k):
    """Strip of cloth: rows from the bottom up, each from his right to his left; its face looks forward."""
    rows = np.array(rows, float)
    p = S.merge([S.grid(rows, mat, closed=False, smooth=70, **k), S.grid(rows[:, ::-1] - [0, 0, thick], back or mat, closed=False, smooth=70, **k)])
    return keep(skin(p, w))


def smooth_path(pts, n):
    pts = np.array(pts, float)
    q = np.stack([np.interp(np.linspace(0, len(pts) - 1, n), range(len(pts)), pts[:, i]) for i in range(3)], 1)
    for _ in range(2):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return q


def leaves(lod, at, count, size, mats, bone="Head", seed=1, open_=.7):
    """Leaves along points at = [(point, outward direction)]."""
    rng, ps = np.random.default_rng(seed), []
    for i in range(count):
        o, d = at[i % len(at)]
        u = norm(V3(*d) * open_ + rng.normal(0, .35, 3) + V3(0, .55, 0))
        ps.append(S.rigid(strip(S.place(leaf(size * rng.uniform(.8, 1.25), size * .48, mats[i % len(mats)], bend=.3, n=2), aim(V3(*o), u, V3(*d)))), bone))
    return ps


def curls(lod, count, y, length, r, mat="locks", inner=1.0):
    """Short beard: small tufts that lie along the jaw."""
    ps = []
    for t in range(pick(lod, 2, 2, 1)):
        n = pick(lod, count, count * 2 // 3, 4) - t
        for i in range(n):
            a = (2 * i / (n - 1) - 1) * 1.42
            k = max(np.cos(a), 0) ** 1.2
            o = V3(np.sin(a) * (.071 - .003 * t), y - .030 * k - .015 * t + .024 * (1 - k), -.006 + .083 * np.cos(a) - .004 * t)
            e = o + V3(-np.sin(a) * .016, -length * (.75 + .5 * k), .003 * np.cos(a) - .004)
            ps.append(lock([o, (o + e) / 2 + V3(np.sin(a), 0, np.cos(a)) * .007, e], [r, r * .95, .0015], lod, HEAD_ONLY, flat=.5) | ({"keep": True} if lod == 0 else {}))
    return ps


# --- King of Men -------------------------------------------------------------------------------------------------------------
def king_head(lod):
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.081, .098, .104)), ell(q, (0, 1.655, .020), (.066, .076, .068)))
        d = join(.016, d, cap(q, (.046, 1.690, .060), (.070, 1.695, .010), .015), cap(q, (0, 1.600, .070), (.026, 1.606, .056), .020))
        d = join(.010, d, cap(q, (.012, 1.7385, .080), (.056, 1.741, .058), .0115))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .104), (.019, .0105, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0665), (.0155, .0135, .0145)))
        d = join(.007, d, cap(q, (0, 1.732, .084), (0, 1.688, .109), .0090, .0112), ell(q, (.0110, 1.6815, .097), (.0092, .0076, .0105)))
        d = join(.006, d, cap(q, (0, 1.6455, .086), (.018, 1.6425, .077), .0065), cap(q, (0, 1.6355, .085), (.014, 1.6360, .077), .0075))
        return join(.008, d, ell(q, (.083, 1.695, -.012), (.010, .028, .016)))
    ps = [visage(f, lambda x, y, z: ((y > 1.796 - .5 * x) & (z > -.02)) | ((z < -.005) & (y > 1.60) & (x < .088)), lod)]
    ps += mane(lod, .155, 19, 1, front=1.05, wide=.90, wave=.028, r=.031, seed=6)
    ps += curls(lod, 13, 1.650, .034, .0125)
    if lod < 2:
        for s in (-1, 1):
            ps.append(sweep([(s * .001, 1.6590, .1010), (s * .018, 1.6570, .0970), (s * .033, 1.6470, .0850), (s * .043, 1.6300, .0745)], [.0045, .0062, .0055, .001], pick(lod, 6, 4), "locks", "Head", flat=.75))
            for i in range(pick(lod, 4, 2)):  # waves beside the face, swept away from it
                path = smooth_path([(s * (.020 + .016 * i), 1.815, .080 - .012 * i), (s * (.060 + .008 * i), 1.818, .050 - .012 * i), (s * (.094 + .003 * i), 1.765, .020 - .004 * i), (s * (.098 + .005 * (i % 2)), 1.700, .012 + .010 * i), (s * (.092 + .004 * i), 1.640, .020 + .012 * i), (s * (.112 + .005 * i), 1.585, .024 + .013 * i), (s * (.136 + .004 * i), 1.545 + .012 * (i % 2), .030 + .014 * i)], 10)
                path[3:, 0] += .009 * np.sin(np.arange(7) * 1.7 + i * 1.4)
                ps.append(lock(path, np.array([.35, .9, 1, 1, 1, 1, .9, .8, .5, .06]) * .0185, lod))
    return ps


def crown_royal(lod):
    """Open golden crown: crosses and loops in turn, rubies on the band."""
    c, rz = V3(0, 1.783, -.012), 1.17
    at = lambda a, r, y: c + V3(np.sin(a) * r, y, np.cos(a) * r * rz)
    n = pick(lod, 24, 14, 8)
    ps = [S.rigid(S.lathe([(.101, -.020), (.106, -.016), (.106, .016), (.109, .021), (.104, .023), (.099, .016), (.098, -.018)], n, "bright", rz=rz, center=c, smooth=40), "Head")]
    for i in range(8):
        a, o = i * np.pi / 4, np.pi / 8
        d = V3(np.sin(a), 0, np.cos(a))
        x = V3(np.cos(a), 0, -np.sin(a))
        h = .056 if i % 2 == 0 else .044
        q = [(-.0055, 0), (.0055, 0), (.0045, h * .52), (.0185, h * .44), (.0185, h * .86), (.0045, h * .78), (.0075, h * 1.18), (-.0075, h * 1.18), (-.0045, h * .78), (-.0185, h * .86), (-.0185, h * .44), (-.0045, h * .52)]
        if lod == 2:
            q = [(-.018, 0), (.018, 0), (0, h * 1.18)]
        ps.append(S.rigid(S.place(strip(plate(q, .006, "bright", None, .002)), aim(at(a, .107, .020), V3(0, 1, 0) + d * .16, d)), "Head"))
        if lod < 2:
            ps.append(gem(at(a, .109, .0), .0095 if i % 2 == 0 else .006, lod, "gem1", shine=.7))
        if lod == 0:
            ps.append(gem(at(a, .114, .020 + h * .65), .0052, lod, "gem1", shine=.7))
            m = at(a + o, .106, 0)
            e = V3(np.cos(a + o), 0, -np.sin(a + o))
            u = V3(np.sin(a + o), 0, np.cos(a + o))
            ps.append(sweep([m + e * .020 * np.cos(t) + V3(0, .022 + .020 * np.sin(t), 0) + u * .003 * np.sin(t) for t in np.linspace(0, np.pi, pick(lod, 6, 4))], .0036, pick(lod, 4, 3), "bright", "Head", caps=False))
            ps.append(gem(at(a + o, .1085, .048), .0056, lod, "bright", shine=.5))
    return [keep(p) for p in ps]


def royal_sword(lod=0):
    """Long broad blade, straight golden cross-guard with square ends, round golden pommel."""
    blade = [[(.0085 * k, y, 0), (.0035 * k, y, .034 * k), (0, y, .040 * k), (-.0035 * k, y, .034 * k), (-.0085 * k, y, 0), (-.0035 * k, y, -.034 * k), (0, y, -.040 * k), (.0035 * k, y, -.034 * k)] for y, k in ((.12, .92), (.55, .84), (1.02, .70), (1.15, .08))]
    ps = [S.grid(np.array(blade)[:, ::-1], "steel", cap=(True, True), smooth=20), S.rod((0, -.17, 0), (0, .10, 0), .0155, .0170, "plain", pick(lod, 8, 5, 3))]
    ps += [S.box((.030, .032, .270), "bright", (0, .112, 0)), S.place(S.lathe([(0, -.016), (.034, -.012), (.040, 0), (.034, .012), (0, .016)], pick(lod, 14, 8, 5), "bright", smooth=50), aim((0, -.205, 0), (1, 0, 0), (0, 0, 1)))]
    if lod < 2:
        ps += [S.box((.0195, .50, .013), "bright", (0, .37, 0), taper=.6)] + [S.box((.036, .044, .036), "bright", (0, .112, s * .128)) for s in (-1, 1)] + [S.box((.040, .058, .058), "braid", (0, .112, 0))] + [strip(gem((s * .016, -.205, 0), .016, lod, "gem1", "hand_r", rz=1)) for s in (-1, 1)]
    return S.merge(ps)


def mantle(lod):
    """Thick white fur over the shoulders, open before the breast."""
    k = pick(lod, 24, 13, 8)
    prof = ((.280, 1.300, .70), (.315, 1.385, .62), (.272, 1.462, .64), (.190, 1.505, .74), (.118, 1.535, .84), (.092, 1.520, .92))
    def at(a, j, off=0.0):
        r, y, z = prof[j]
        f = max(np.cos(a), 0)
        return V3((r + off) * np.sin(a), y + .055 * f * (2 - min(j, 2)) / 2, (r + off) * z * np.cos(a) - .025 + .050 * f * (j < 4))
    def hold(v):
        w = np.zeros((len(v), len(BONES)))
        t = np.clip((abs(v[:, 0]) - .15) / .14, 0, 1) * .55
        w[:, IDX["spine_03"]] = 1 - t
        for s, side in (("l", v[:, 0] > 0), ("r", v[:, 0] <= 0)):
            w[:, IDX["clavicle_" + s]], w[:, IDX["upperarm_" + s]] = t * side * .4, t * side * .6
        return w
    lo = .50
    g = np.array([[at(a, j) for a in np.linspace(lo, 2 * np.pi - lo, k)] for j in range(len(prof))])
    ps = [keep(skin(S.grid(g, "white", closed=False, smooth=80), hold))]
    for a in (lo, -lo) if lod < 2 else ():
        ps.append(keep(sweep([at(a, j) for j in range(5)], [.010, .014, .016, .015, .010], pick(lod, 5, 4), "white", hold)))
    v, f, rng = [], [], np.random.default_rng(3)
    for i in range(pick(lod, 310, 56, 0)):  # tufts: three flat triangles each, one over the other like feathers
        j = (i % 5) * .92 + rng.uniform(0, .35)
        a = lo - .10 + (2 * np.pi - 2 * lo + .20) * ((i * .61803) % 1)
        q = lambda h, off: at(a, int(min(max(h, 0), 4.999)), off) * (1 - max(h, 0) % 1) + at(a, min(int(max(h, 0)) + 1, 5), off) * (max(h, 0) % 1)
        side = V3(np.cos(a), 0, -np.sin(a))
        l, wd = rng.uniform(.75, 1.15), rng.uniform(.011, .017) * pick(lod, 1, 1.9)
        o, m = q(j + .35, .004), q(j - .25 * l, .020)
        e = q(j - .95 * l, .026) if j > .95 * l else at(a, 0, .022) - V3(0, .075 * (.95 * l - j) + .012, 0)
        e = e + side * rng.uniform(-.026, .026)
        c = len(v)
        v += [o - side * wd * .8, o + side * wd * .8, m - side * wd, m + side * wd, e]
        f += [(c, c + 2, c + 3), (c, c + 3, c + 1), (c + 2, c + 4, c + 3)]
    if v:
        x = S.piece(np.array(v), np.array(f), np.tile([(.1, .1), (.1, .9), (.9, .5)], (len(f), 1, 1)).astype(float), "white", smooth=85)
        ps.append(keep(skin(x, hold)))
    return ps


def boot(s, lod, limb_, mat, top=.10, trim="bright", fat=.018):
    m = pick(lod, 11, 7, 4)
    ps = [limb_("calf", "foot", ["calf"], [(top, fat + .010), (top + .06, fat + .006), (.55, fat), (.80, fat * .8), (1.0, fat * 1.2)], m, mat, s, smooth=65), sabaton(s, lod, mat)]
    if lod < 2 and trim:
        ps.append(limb_("calf", "foot", ["calf"], [(top - .01, fat + .010), (top + .025, fat + .017), (top + .06, fat + .010)], m, trim, s, smooth=50))
    return ps


def human_king(lod):
    """King Arthur: open crown, white fur, red cloak with the golden beast, steel breastplate, dark red tunic."""
    limb_, torso_, on = U.limb, firm(U.torso, lod), front_of(U.fit)
    ps = king_head(lod) + crown_royal(lod) + neck(lod, .060) + mantle(lod)
    ps.append(S.rigid(S.lathe([(.125, 1.462), (.092, 1.490), (.074, 1.530), (.076, 1.548)], pick(lod, 14, 9, 5), "damask", center=(0, 0, -.022), smooth=60), "neck_01"))  # collar of the tunic
    ps += [torso_([(-.02, .034), (.18, .036), (.42, .042), (.66, .046), (.86, .036), (.98, .020)], pick(lod, 13, 8, 4), "engraved", arc=(-1.55, 1.55), smooth=60),
           torso_([(-.02, .034), (.45, .036), (.86, .034), (.98, .018)], pick(lod, 9, 6, 3), "steel", arc=(1.55, 2 * np.pi - 1.55), smooth=60)]
    ps += [S.rigid(S.lathe([(.176, .955), (.188, .964), (.189, 1.034), (.176, 1.042)], pick(lod, 22, 12, 6), "plain", rz=.90, center=(0, 0, -.03), smooth=40), "pelvis")]  # broad belt
    if lod < 2:
        ps += [disc((0, 1.000, .144), [(.040, -.006), (.043, .004), (.030, .011), (.022, .006), (.012, .012)], lod, "bright", "pelvis")]
        for i in range(pick(lod, 12, 6)):
            a = .45 + (2 * np.pi - .9) * i / (pick(lod, 12, 6) - 1)
            ps.append(S.rigid(S.lathe([(0, -.012), (.012, 0), (0, .012)], 4, "bright", center=(.190 * np.sin(a), 1.0, .171 * np.cos(a) - .03)), "pelvis"))
        ps += [ring(lod, .182, .955, .008, "bright", "pelvis", rz=.90), ring(lod, .182, 1.042, .008, "bright", "pelvis", rz=.90)]
    ps += coat(lod, "damask", .40, .16, r=(.160, .138), flare=.12, y1=.98, folds=.035, follow=.80, edge="bright")
    ps.append(panel(lod, "tabard", .97, .41, .060, .082, .128, .245, .75, back="lining"))
    for s in "lr":
        sg, m = 1 if s == "l" else -1, pick(lod, 11, 7, 4)
        ps += dome(s, lod, .108, "bright", lift=-.012, out=.030, low=1.5, rim="braid") + [elbow(s, lod, "bright", .060)]
        ps += [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.12, .018), (.5, .018), (1.03, .015)], m, "mail", s, smooth=60),
               limb_("lowerarm", "hand", ["lowerarm"], [(-.02, .016), (.2, .015), (.34, .012)], m, "mail", s, smooth=60),
               limb_("lowerarm", "hand", ["lowerarm"], [(.20, .026), (.55, .020), (.88, .020), (.97, .030)], m, "bright", s, smooth=50)]
        if lod < 2:
            ps += [limb_("upperarm", "lowerarm", ["upperarm"], [(.46, .030), (.56, .034), (.66, .028)], m, "bright", s, smooth=50)]
            ps += [limb_("lowerarm", "hand", ["lowerarm"], [(q, o), (q + .035, o + .005), (q + .07, o)], m, "braid", s, smooth=45) for q, o in ((.20, .028), (.88, .026))]
        ps += [limb_("thigh", "calf", ["thigh"], [(.25, .012), (.6, .014), (1.05, .014)], m, "plain", s, smooth=60)] + boot(s, lod, limb_, "plain")
    if lod < 2:  # two round clasps on the fur and the chains between them
        for s in (-1, 1):
            for prof, m in (([(.050, -.012), (.054, .000), (.050, .010), (.043, .013)], "bright"), ([(.043, .008), (.036, .020), (.020, .028), (0, .031)], "braid")):
                ps.append(S.rigid(strip(S.place(S.lathe(prof, pick(lod, 16, 8), m, smooth=50), aim(V3(s * .130, 1.415, .212), V3(s * .35, .15, 1), (0, 1, 0)))), "spine_03"))
        for drop in (.045, .095):
            ps.append(keep(sweep([on(x * .110, 1.392 - drop * (1 - x * x), .050) for x in np.linspace(-1, 1, pick(lod, 11, 6))], .0055, 4 if lod == 0 else 3, "bright", "spine_03", caps=False)))
            n = pick(lod, 15, 9)
            for i, x in enumerate(np.linspace(-1, 1, n)):
                c = on(x * .100, 1.392 - drop * (1 - x * x), .050)
                ps.append(S.rigid(S.lathe([(0, -.0105), (.0105, 0), (0, .0105)], pick(lod, 5, 4), "bright", rz=.7, center=c), "spine_03"))
    p = shrink(U.hands, pick(lod, 420, 110, 16))
    ps.append({**p, "uv": planar(p, "plain"), "tint": np.zeros(len(p["f"]))})
    ps += great_cape(lod, top=(.225, .165), hem=(.50, .58), wide=(1.55, 1.15), y1=1.47, folds=5, trim=("bright", .007))
    return ps + [keep(S.place(royal_sword(lod), GR, "hand_r"))]


# --- Elf Queen ---------------------------------------------------------------------------------------------------------------
def queen_head(lod, on):
    def f(p):
        q = mirrored(p)
        d = join(.028, ell(q, (0, 1.745, -.020), (.076, .097, .100)), ell(q, (0, 1.670, .020), (.055, .070, .062)))
        d = join(.024, d, ell(q, (.036, 1.682, .044), (.025, .026, .025)), cap(q, (0, 1.613, .064), (.006, 1.615, .060), .0145))
        d = join(.010, d, cap(q, (.012, 1.7420, .072), (.052, 1.748, .052), .0070))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .101), (.021, .0120, .020)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0630), (.0165, .0145, .0145)))
        d = join(.010, d, cap(q, (0, 1.728, .077), (0, 1.6905, .0935), .0050, .0062), ell(q, (.0055, 1.6860, .086), (.0052, .0045, .0070)))
        d = join(.005, d, cap(q, (0, 1.6455, .0825), (.013, 1.6430, .0745), .0060), cap(q, (0, 1.6360, .0820), (.010, 1.6365, .0750), .0070))
        d = join(.012, d, cap(q, (0, 1.61, -.015), (0, 1.47, -.030), .040, .046))
        return join(.006, d, cap(q, (.074, 1.690, -.012), (.176, 1.765, -.070), .0165, .0025))
    p = visage(f, lambda x, y, z: ((y > 1.800 - .55 * x) & (z > -.02) & (x < .09)) | ((z < -.012) & (y > 1.62) & (x < .078)), lod)
    ps = [{**p, "w": between("neck_01", "Head", 1.53, 1.59)(p["v"])}]
    ps += mane(lod, .74, 20, 1, front=1.15, wide=.95, wave=.004, r=.031, seed=11)
    for s in (-1, 1):  # long straight strands before the shoulders, parted in the middle
        for i in range(pick(lod, 4, 2, 1)):
            x = .078 + .017 * i
            path = [(s * .004, 1.842 - .008 * i, .020 + .020 * i), (s * .042, 1.826 - .006 * i, .060 + .010 * i), (s * .083, 1.775, .040 + .006 * i), (s * .092, 1.690, .018 + .010 * i), (s * .088, 1.600, .030 + .010 * i)] + [on(s * (x + e), y, .062 + .006 * (i % 2)) for y, e in ((1.46, .0), (1.34, .008), (1.20, .0), (1.08, -.008), (.98 + .05 * (i % 2), -.012))]
            ps.append(lock(smooth_path(path, 13), np.array([.4, .8, 1, 1, 1, 1, 1, 1, 1, .95, .8, .55, .05]) * .0165, lod, flat=.42) | ({"keep": True} if lod == 0 else {}))
    return ps


def wreath(lod):
    """Golden circlet with a blue stone, green leaves at the temples and small golden twigs."""
    c, rz = V3(0, 1.772, -.014), 1.20
    at = lambda a, r=.092, y=0: c + V3(np.sin(a) * r, y - .014 * max(np.cos(a), 0), np.cos(a) * r * rz)
    out = lambda a: V3(np.sin(a), 0, np.cos(a))
    ps = [S.rigid(sweep([at(a) for a in np.linspace(-np.pi, np.pi, pick(lod, 25, 13, 7))], .0062, pick(lod, 5, 4, 3), "bright", "Head"), "Head")]
    if lod == 2:
        return ps
    spots = [(at(s * a, .094), out(s * a) + V3(0, .2, 0)) for a in (.62, .85, 1.08, 1.30, 1.55) for s in (-1, 1)]
    ps += leaves(lod, spots, pick(lod, 40, 12), .062, ("plain", "plain", "plain", "leaf", "plain"), seed=5)
    ps += leaves(lod, [(at(s * a, .096), out(s * a)) for a in (.20, .38, .55) for s in (-1, 1)], pick(lod, 12, 6), .036, ("bright", "plain"), seed=8, open_=.35)
    for s in (-1, 1):  # horns of leaf that rise from the temples
        for k, (h, b) in enumerate(((.150, .10), (.105, .05), (.085, .16))[: pick(lod, 3, 1)]):
            o = at(s * (1.05 + .25 * k), .094)
            ps.append(sweep([o, o + V3(s * b * .45, h * .45, -.010 * k), o + V3(s * b * .55, h, -.030 * k + .01)], [.013, .010, .001], pick(lod, 5, 3), "plain", "Head", flat=.6))
        ps.append(sweep([at(s * .16, .096), at(s * .09, .098, -.012), at(0, .099, -.024)], .0028, 4, "bright", "Head"))
    ps += [gem(at(0, .097, .006), .0125, lod, "gem2", shine=.8), gem(at(0, .098, -.026), .0065, lod, "gem2", shine=.8)] + [gem(at(s * .24, .096), .0065, lod, "gem1", shine=.6) for s in (-1, 1)]
    ps += [S.rigid(strip(S.place(leaf(.040, .020, "bright", bend=.2, n=2), aim(at(s * .05, .097, .010), (s * .55, 1, .1), (0, 0, 1)))), "Head") for s in (-1, 0, 1)]
    return [keep(p) for p in ps]


def petals(lod, count, y, r, length, width, mat, out, bend, a0=0.0, a1=2 * np.pi, follow=.75, n=(3, 3, 2)):
    """Fan of hanging leaves. length: function of the angle."""
    ps, k = [], pick(lod, *count)
    for i in range(k):
        a = a0 + (a1 - a0) * i / max(k - 1, 1)
        d, l = V3(np.sin(a), 0, np.cos(a)), length(a)
        p = S.place(leaf(l, width * pick(lod, 1, 1.1, 1.5), mat, bend=bend, n=pick(lod, *n), tip=.72), aim(V3(d[0] * r[0], y, d[2] * r[1] - .03), V3(0, -1, 0) + d * out, d))
        ps.append({**p, "w": legs_follow(p["v"], y - l, y, follow), "smooth": 40})
    return ps


def gown(lod):
    """Long skirt, close to the hips and the knees, then wide, with a train."""
    prof = [(1.02, .128, .112, .112), (.94, .150, .124, .132), (.80, .166, .136, .146), (.62, .176, .150, .162), (.44, .186, .166, .196), (.26, .218, .196, .290), (.12, .280, .245, .440), (.02, .370, .300, .640)][::-1]
    prof, k = prof[:: pick(lod, 1, 1, 3)], pick(lod, 30, 18, 8)
    rows = []
    for y, rx, zf, zb in prof:
        f = .055 * np.clip((.95 - y) / .8, 0, 1) * (lod < 2)
        rows.append([(rx * np.sin(a) * (1 + f * np.cos(a * 10)), y, (zf if np.cos(a) > 0 else zb) * np.cos(a) * (1 + f * np.cos(a * 10)) - .025) for a in np.linspace(-np.pi, np.pi, k + 1)])
    rows = np.array(rows)
    on = lambda p: keep({**p, "w": legs_follow(p["v"], .02, 1.0, .80)})
    return [on(S.grid(rows, "cape", closed=False, smooth=75)), on(S.grid((rows * [.97, 1, .97])[:4][:, ::-1], "lining", closed=False, smooth=75))]


def elf_queen(fit, body, lod):
    """Queen of the woods: white-gold hair to the waist, antlers on golden shoulders, a long dress of deep teal with two pale golden veils."""
    limb_ = lambda b0, b1, bones, prof, segs, mat, s, **k: fit.tube(L(b0, s), L(b1, s), [x + "_" + s for x in bones], prof, segs, mat, front=(0, 1, 0) if "arm" in b0 else (0, 0, 1), **k)
    torso_ = firm(lambda prof, segs, mat, **k: fit.tube((0, .98, -.02), (0, 1.47, -.02), U.TORSO, prof, segs, mat, **k), lod)
    n, on = pick(lod, 20, 11, 6), front_of(fit)
    ps = queen_head(lod, on) + wreath(lod) + gown(lod)
    ps += [torso_([(-.02, .012), (.2, .010), (.45, .010), (.60, .010), (.68, .008)], n, "damask", smooth=70), torso_([(.60, -.002), (.72, -.003), (.86, -.002), (.98, -.001), (1.05, -.006)], n, "flesh", smooth=80),
           S.rigid(S.lathe([(.165, 1.440), (.125, 1.478), (.074, 1.502), (.050, 1.530), (.044, 1.56)], pick(lod, 16, 10, 6), "flesh", rz=.60, center=(0, 0, -.026), smooth=80), "spine_03"),
           torso_([(-.02, .026), (.18, .026), (.32, .024), (.42, .016)], pick(lod, 16, 8, 5), "engraved", arc=(-1.7, 1.7), smooth=60), torso_([(-.02, .024), (.36, .015)], pick(lod, 7, 5, 3), "damask", arc=(1.65, 2 * np.pi - 1.65), smooth=60)]
    if lod < 2:
        top = lambda x: 1.362 + .046 * abs(np.sin(x * 1.75)) ** .7  # heart-shaped neckline
        xs = np.linspace(-1.25, 1.25, pick(lod, 15, 9))
        ps.append(ribbon([[on(x * .118, 1.22 + (top(x) - 1.22) * t, .030 + .003 * np.sin(np.pi * t)) for x in xs] for t in np.linspace(0, 1, pick(lod, 5, 3))], "damask", trunk, "flesh"))
        for s in (-1, 1):  # golden edge of the bodice, two lines that meet over the waist stone
            ps.append(sweep([on(s * x * .118, top(x), .034) for x in np.linspace(0, 1.25, pick(lod, 9, 5))], .0062, pick(lod, 5, 3), "bright", trunk))
            ps.append(sweep(smooth_path([on(s * .104, 1.355, .016), on(s * .070, 1.245, .016), on(s * .040, 1.160, .018), on(s * .010, 1.090, .022)], pick(lod, 8, 5)), .0050, pick(lod, 5, 3), "bright", trunk))
            for i in range(pick(lod, 4, 2)):  # rays of gold about the stone
                a = .35 + .55 * i
                p = S.place(leaf(.085 - .008 * i, .026, "bright", bend=.15, n=2), aim(on(s * .016, 1.045, .034), (s * np.sin(a), np.cos(a), .10), (0, 0, 1)))
                ps.append(keep({**strip(p), "w": trunk(p["v"])}))
        ps += [disc(on(0, 1.045, .030), [(.030, -.006), (.034, .002), (.026, .010)], lod, "bright", "spine_01"), gem(on(0, 1.045, .040), .023, lod, "gem1", "spine_01", .9, rz=.5)]
        # Collar of gold with blue stones.
        rows = [[(r * np.sin(a), y - dy * max(np.cos(a), 0) ** 2, r * z * np.cos(a) - .026 + .010 * max(np.cos(a), 0)) for a in np.linspace(-np.pi, np.pi, pick(lod, 25, 13))] for r, y, z, dy in ((.128, 1.462, .80, .050), (.104, 1.490, .88, .034), (.074, 1.512, .92, .012), (.056, 1.538, .90, .004), (.050, 1.556, 1.0, 0))]
        rows = np.array(rows)
        for j in (0, 1):
            for q in rows[j]:
                if q[2] > .02 and abs(q[0]) < .12:
                    q[2] = max(q[2], on(q[0], q[1], .044 - .005 * j)[2])
        ps.append(S.rigid(S.grid(rows, "bright", closed=False, smooth=60, tile=(3, 1)), "spine_03"))
        for i in range(pick(lod, 9, 5)):
            a = (i / (pick(lod, 9, 5) - 1) * 2 - 1) * 1.25
            q = on(.120 * np.sin(a), 1.466 - .050 * np.cos(a) ** 2, .050)
            ps += [gem(q + V3(0, .006, .004), .0085 if i % 2 == 0 else .006, lod, "gem2", "spine_03", .7), S.rigid(strip(S.place(leaf(.040, .020, "bright", bend=-.1, n=2), aim(q, (np.sin(a) * .5, -1, .35), (np.sin(a), 0, np.cos(a))))), "spine_03")]
    ps += petals(lod, (15, 9, 5), 1.005, (.152, .134), lambda a: .215 + .055 * np.cos(a), .098, "plain", .26, -.12)
    ps += petals(lod, (14, 7, 0), 1.010, (.158, .140), lambda a: .135 + .035 * np.cos(a), .060, "bright", .30, -.14, n=(3, 2, 2))
    ps += [ring(lod, .160, 1.010, .014, "bright", "pelvis", rz=.90)]
    for s in "lr":
        sg, m = 1 if s == "l" else -1, pick(lod, 11, 7, 4)
        rows = []  # pale golden veil at the side of the skirt
        for t in np.linspace(1, 0, pick(lod, 10, 5, 2) + 1):
            y, o = 1.0 - .90 * t, .148 + .020 * t + .17 * t ** 2.4
            w = .045 + .065 * t
            rows.append([(sg * (o + .010 + .014 * np.cos(u * 5 + 4 * t) - .055 * (.5 - u * sg * .5) * (1 - .3 * t)), y, u * sg * -w + .075 - .10 * t ** 2 + .03 * np.sin(5 * t)) for u in np.linspace(-1, 1, pick(lod, 6, 3, 1) + 1)])
        rows = np.array(rows)
        p = S.merge([S.grid(rows, "tabard", closed=False, smooth=75), S.grid(rows[:, ::-1] - [sg * .005, 0, 0], "tabard", closed=False, smooth=75)])
        ps.append(keep({**p, "w": legs_follow(p["v"], .10, 1.0, .62)}))
        o = B["upperarm_" + s]
        for i in range(pick(lod, 5, 3, 2)):  # leaves of gold stand on the shoulder, others fall over the arm
            l, lean, up, x = ((.150, .28, 1.0, -.055), (.135, .62, 1.0, -.030), (.190, 1.0, .42, -.040), (.175, 1.0, .02, -.020), (.140, 1.0, -.45, .0))[(0, 1, 2, 3, 4)[i] if lod == 0 else (2, 0, 3)[i]]
            p = S.place(leaf(l, .105 * pick(lod, 1, 1, 1.4), "bright", bend=.30, n=pick(lod, 4, 3, 2)), aim(o + [sg * x, .070 - .010 * i, .0], (sg * lean, up, .05), (sg * .7, -.3, .6) if i < 2 else (0, -1, 0)))
            ps.append(keep(skin(p, "clavicle_" + s if i < 2 else shoulder(s))))
        # Antlers grow from the shoulder.
        q = lambda x, y, z: V3(sg * x, y, z)
        beam = [q(.140, 1.480, -.040), q(.200, 1.560, -.060), q(.270, 1.630, -.065), q(.305, 1.730, -.055), q(.275, 1.845, -.035)]
        ps.append(keep(sweep(beam if lod < 2 else beam[::2], [.0190, .0165, .0135, .0095, .0012][:: pick(lod, 1, 1, 2)], pick(lod, 6, 4, 3), "bright", "clavicle_" + s)))
        for i, tip, r in ((1, q(.165, 1.700, -.020), .0110), (2, q(.375, 1.690, -.040), .0105), (3, q(.385, 1.835, -.080), .0080), (2, q(.215, 1.770, -.100), .0085))[: pick(lod, 4, 2, 0)]:
            ps.append(keep(sweep([beam[i], (beam[i] + tip) / 2 + V3(sg * .010, -.012, .006), tip], [r, r * .8, .001], pick(lod, 5, 3), "bright", "clavicle_" + s)))
        ps += [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.20, .012), (-.02, .014), (.2, .010), (.5, .008), (1.04, .008)], m, "damask", s, smooth=70), limb_("lowerarm", "hand", ["lowerarm"], [(-.05, .008), (.5, .007), (.97, .006)], m, "damask", s, smooth=70),
               limb_("lowerarm", "hand", ["lowerarm"], [(.18, .020), (.36, .016), (.70, .012), (.90, .014), (.96, .020)], m, "bright", s, smooth=50), elbow(s, lod, "damask", .043)]
        if lod < 2:
            ps += [limb_("upperarm", "lowerarm", ["upperarm"], [(.60, .012), (.64, .018), (.68, .012)], m, "bright", s, smooth=50), gem(B["lowerarm_" + s] * .55 + B["hand_" + s] * .45 + [0, .050, 0], .011, lod, "gem2", "lowerarm_" + s, .7)]
            p = S.place(leaf(.11, .062, "bright", bend=-.12, n=3), aim(B["lowerarm_" + s] * .75 + B["hand_" + s] * .25 + [0, .030, 0], (-sg, .42, 0), (0, 1, 0)))
            ps.append(S.rigid(strip(p), "lowerarm_" + s))
        ps += [limb_("calf", "foot", ["calf"], [(.62, .006), (.8, .008), (1.0, .010)], pick(lod, 8, 5, 3), "damask", s), sabaton(s, lod, "bright")]
    return ps + [(U.cut(body, body["w"][:, IDX["hand_l"]] + body["w"][:, IDX["hand_r"]] > .3), pick(lod, 360, 90, 16))]


def queen_sword(blade, lod):
    """A leaf-shaped blade with the head of a staff: wings of gold around blue stones."""
    ps = [blade]
    if lod < 2:
        for s in (-1, 1):
            ps += [strip(sweep([(0, .09, s * .010), (0, .13, s * .055), (0, .20, s * .062), (0, .27, s * .026)], [.009, .010, .008, .001], pick(lod, 5, 3), "bright", "hand_r")), strip(sweep([(0, .10, s * .012), (0, .10, s * .070), (0, .145, s * .105)], [.008, .008, .001], pick(lod, 5, 3), "bright", "hand_r"))]
            ps += [strip(gem((s * .012, y, 0), r, lod, "gem2", "hand_r", .9, rz=1)) for y, r in ((.115, .016), (.165, .012), (.205, .009))]
        ps.append(strip(gem((0, -.170, 0), .020, lod, "gem2", "hand_r", .9, rz=1)))
    return S.merge(ps)


# --- Dracula -----------------------------------------------------------------------------------------------------------------
def count_head(lod):
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.079, .100, .103)), ell(q, (0, 1.660, .024), (.056, .080, .062)))
        d = join(.014, d, cap(q, (.046, 1.690, .062), (.068, 1.697, .014), .0140), cap(q, (0, 1.598, .072), (.017, 1.605, .061), .0165))
        d = join(.009, d, cap(q, (.010, 1.7385, .080), (.056, 1.7450, .057), .0110))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .102), (.0200, .0100, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0645), (.0155, .0135, .0145)))
        d = carve(.016, d, ell(q, (.072, 1.646, .052), (.010, .028, .026)))
        d = join(.007, d, cap(q, (0, 1.734, .083), (0, 1.688, .109), .0080, .0096), ell(q, (.0095, 1.6825, .097), (.0078, .0068, .0105)))
        d = join(.005, d, cap(q, (0, 1.6460, .0850), (.017, 1.6430, .0765), .0058), cap(q, (0, 1.6355, .0835), (.013, 1.6365, .0765), .0064))
        return join(.006, d, cap(q, (.078, 1.688, -.012), (.106, 1.745, -.040), .0140, .0030))
    ps = [visage(f, lambda x, y, z: ((y > 1.798 - .55 * x) & (z > -.02) & (x < .086)) | ((z < -.010) & (y > 1.60) & (x < .084)), lod)]
    ps += mane(lod, .26, 21, 1, front=1.15, wide=.90, wave=.028, r=.032, seed=21)
    if lod < 2:
        for s in (-1, 1):
            for i in range(pick(lod, 4, 3)):  # combed back from the brow, then in waves beside the face to the shoulders
                x = .010 + .021 * i
                path = smooth_path([(s * x, 1.790 - .010 * i, .070 - .008 * i), (s * (x + .008), 1.832 - .009 * i, .062 - .007 * i), (s * (x + .034), 1.846 - .012 * i, .020), (s * .096, 1.786 - .006 * i, -.012 + .008 * i), (s * (.107 + .004 * (i % 2)), 1.715, -.004 + .010 * i), (s * .098, 1.645, .006 + .012 * i), (s * (.116 + .004 * i), 1.580, .016 + .014 * i), (s * (.104 + .008 * i), 1.515, .036 + .016 * i), (s * (.128 + .006 * i), 1.450 + .016 * (i % 3), .050 + .018 * i)], 12)
                path[4:, 0] += .011 * np.sin(np.arange(8) * 1.7 + i * 1.3)
                path[4:, 2] += .008 * np.cos(np.arange(8) * 1.7 + i * 1.3)
                ps.append(lock(path, np.array([.15, .8, 1, 1, 1, 1, 1, 1, .95, .85, .55, .06]) * .0195, lod))
            ps.append(sweep([(s * .010, 1.7375, .0930), (s * .032, 1.7470, .0865), (s * .058, 1.7490, .0625)], [.0036, .0044, .0008], pick(lod, 5, 3), "locks", "Head", flat=.7))
            ps.append(keep(sweep(smooth_path([(s * .001, 1.6585, .1010), (s * .016, 1.6565, .0980), (s * .031, 1.6500, .0870), (s * .043, 1.6500, .0790), (s * .050, 1.6590, .0755), (s * .046, 1.6650, .0790)], 9), [.0030, .0042, .0044, .0038, .0032, .0026, .0020, .0014, .0006], pick(lod, 6, 4), "locks", "Head", flat=.8)))
        ps.append(lock(smooth_path([(.014, 1.840, .050), (.002, 1.832, .084), (-.012, 1.800, .102), (-.004, 1.775, .103), (.010, 1.760, .100), (.006, 1.745, .100)], 9), np.array([.7, 1, 1, .9, .8, .65, .5, .3, .05]) * .0085, lod, HEAD_ONLY, flat=.7))
    for x, l in ((0, .072), (-.009, .056), (.009, .056))[: pick(lod, 3, 1)]:
        ps.append(keep(lock([(x, 1.6260, .0820), (x * 1.3, 1.604, .0930), (x * .8, 1.604 - l * .45, .0960), (x * .1, 1.612 - l, .0980)], [.0060, .0125, .0095, .0008], lod, HEAD_ONLY, flat=.8)))
    return ps


def high_collar(lod):
    """Collar of the cloak: low behind the hair, flaring into two points beside the head, blood red inside."""
    rows = []
    for t in np.linspace(0, 1, pick(lod, 6, 4, 2)):
        r = []
        for u in np.linspace(-1, 1, pick(lod, 25, 13, 7)):
            a, b, k = np.pi + u * 2.45, np.pi + u * 1.95, abs(u)
            lo = V3(.118 * np.sin(a), 1.462 - .015 * k, .104 * np.cos(a) - .028)
            top = V3((.165 + .135 * k ** 2) * np.sin(b), 1.640 + .105 * k ** 2.5, (.165 + .02 * k) * np.cos(b) - .040)
            q = lo + (top - lo) * t
            r.append(q + V3(np.sin(b), 0, np.cos(b)) * -.022 * np.sin(np.pi * t))
        rows.append(r)
    r = np.array(rows)
    ps = [S.rigid(S.grid(r, "damask", closed=False, smooth=70), "spine_03"), S.rigid(S.grid((r * [.965, 1, .965] + [0, .001, -.001])[:, ::-1], "lining", closed=False, smooth=70, tile=(2, 1)), "spine_03")]
    if lod < 2:
        ps.append(sweep(np.vstack([r[:-1, 0], r[-1], r[-2::-1, -1]]), .0045, pick(lod, 5, 3), "lining", "spine_03"))
    return [keep(p) for p in ps]


def dracula(lod, hands, sword):
    """The count: waves of black hair, high collar, red lapels, white cravat, waistcoat with gold, red sash and a great black cloak."""
    limb_, torso_, on = U.limb, firm(U.torso, lod), front_of(U.fit)
    ps = count_head(lod) + neck(lod, .052) + high_collar(lod) + hands
    ps += [torso_([(-.05, .014), (.20, .015), (.45, .016), (.72, .018), (.95, .014)], pick(lod, 9, 6, 3), "tabard", arc=(-.95, .95), smooth=70),
           torso_([(-.08, .022), (.2, .024), (.45, .026), (.72, .028), (.92, .020), (1.04, .004)], pick(lod, 16, 9, 6), "damask", arc=(.85, 2 * np.pi - .85), smooth=75)]
    ps += coat(lod, "damask", .36, .95, r=(.150, .126), flare=.10, y1=1.02, folds=.030, turns=8, back=.05, follow=.80, edge="lining")
    for s in (-1, 1):  # broad red lapels, pointed at the breast, narrow below
        def edge(y):
            i = np.interp(y, [.66, .80, 1.00, 1.20, 1.36, 1.455], [.130, .120, .098, .082, .070, .058])
            return i, i + np.interp(y, [.66, .80, 1.00, 1.20, 1.335, 1.375, 1.40, 1.47], [.022, .034, .044, .064, .092, .100, .074, .040])
        rows = []
        for y in ((.66, .80, .92, 1.0, 1.10, 1.20, 1.28, 1.335, 1.375, 1.40, 1.43, 1.47) if lod == 0 else (.66, 1.0, 1.2, 1.375, 1.47)):
            i, o = edge(y)
            z = lambda x: on(x, max(y, 1.0), .046)[2] + max(1.0 - y, 0) * .26
            r = [(s * x, y + .012 * (x - i) / .1 * (y > 1.36), z(s * x) + .006 * np.sin(np.pi * (x - i) / (o - i))) for x in np.linspace(i, o, pick(lod, 5, 3, 2))]
            rows.append(r if s > 0 else r[::-1])
        w = lambda v: legs_follow(v, .36, 1.02, .80)
        ps.append(ribbon(rows, "lining", w, "damask"))
        if lod < 2:
            r = np.array(rows)
            for c in (0, -1):
                ps.append(keep(sweep(r[:, c] + [0, 0, .001], .0036, pick(lod, 4, 3), "bright", w)))
        # One half of the waistcoat's skirt: a point edged with gold.
        p = panel(lod, "engraved", 1.0, .755, .048, .050, 0, .055, .55, point=.0, fold=.0, back="damask")
        v = p["v"].copy()
        t = np.clip((1.0 - v[:, 1]) / .245, 0, 1)
        v[:, 1] -= .055 * t * (v[:, 0] / .05) * -1 * -1 + 0 * t
        v[:, 0] += .050 + .008 * t
        v[:, 2] += .134
        q = S.place({**p, "v": v}, np.diag([s * 1.0, 1, 1, 1]))
        ps.append(keep({**q, "w": legs_follow(q["v"], .70, 1.0, .55)}))
        ps.append(S.rigid(cloth(np.array([[(s * .004, 1.500, .066), (s * .040, 1.488, .066), (s * .070, 1.500, .030)], [(s * .008, 1.560, .044), (s * .042, 1.556, .036), (s * .058, 1.560, .0)]])[:, :: s], "plain", smooth=60), "neck_01"))  # shirt collar
    if lod < 2:
        for i, (y0, y1, w0, w1, z) in enumerate(((1.225, 1.45, .044, .030, .040), (1.285, 1.46, .050, .030, .050), (1.355, 1.475, .042, .024, .058))[: pick(lod, 3, 2)]):  # cravat in three falls
            rows = [[on(x * (w0 + (w1 - w0) * t), y0 + (y1 - y0) * t - (.022 * (1 - abs(x)) * (1 - t)), z + .007 * np.cos(x * 7 + i) * (1 - .4 * t)) for x in np.linspace(-1, 1, pick(lod, 9, 5))] for t in np.linspace(0, 1, pick(lod, 5, 3))]
            ps.append(ribbon(rows, "plain", trunk))
        ps.append(S.rigid(S.lathe([(0, -.026), (.030, -.012), (.032, .010), (0, .026)], pick(lod, 9, 6), "plain", rz=.7, center=(0, 1.482, .084), smooth=70), "spine_03"))
        ps += [disc((0, 1.468, .116), [(.018, -.004), (.021, .002), (.015, .007)], lod, "bright", "spine_03"), gem((0, 1.468, .123), .0150, lod, "gem1", "spine_03", .9)]
        knot = on(.108, 1.418, .062)
        cord = smooth_path([(-.116, 1.450, .080), on(-.070, 1.425, .062), on(0, 1.408, .078), on(.060, 1.412, .066), knot], pick(lod, 13, 7))
        ps.append(sweep(cord, .0048, pick(lod, 5, 3), "bright", "spine_03"))
        ps.append(gem(knot + V3(0, 0, .004), .011, lod, "bright", "spine_03", .3))
        for s, l in ((-1, .034), (1, .042)):  # bow and its hanging ends
            ps.append(sweep([knot + V3(s * l * (1 - np.cos(q)) / 2 * 1.6, l * .55 * np.sin(q) + .010 * s, .006) for q in np.linspace(.2, 2 * np.pi - .2, pick(lod, 10, 6))], .0036, pick(lod, 4, 3), "bright", "spine_03"))
            e = smooth_path([knot, knot + V3(s * .010, -.050, .008), knot + V3(s * .016, -.105, .004)], pick(lod, 5, 3))
            ps += [sweep(e, .0036, pick(lod, 4, 3), "bright", "spine_03"), S.rigid(S.lathe([(.010, -.024), (.006, -.006), (0, .004)], 5, "bright", center=e[-1]), "spine_03")]
    # Sash: folds round the waist, a knot at his right hip and two long ends.
    for i in range(pick(lod, 4, 2, 1)):
        h = pick(lod, .016, .032, .06)
        ps.append(S.rigid(S.lathe([(.160, -h), (.171 + .003 * (i % 2), 0), (.160, h)], pick(lod, 20, 12, 6), "lining", rz=.94, center=(0, .985 + .024 * i * pick(lod, 1, 2, 1), -.018), smooth=70, tile=(2, 1)), "pelvis"))
    if lod < 2:
        ps.append(S.rigid(S.lathe([(0, -.036), (.030, 0), (0, .036)], pick(lod, 8, 5), "lining", center=(-.108, 1.010, .118), smooth=80), "pelvis"))
    for k, (x, l, w0) in enumerate(((-.112, .46, .034), (-.086, .36, .028))[: pick(lod, 2, 2, 1)]):
        rows = [[(x - .022 * t + (w0 * (.55 + .55 * t)) * u, 1.0 - l * t, .136 - .010 * k + .085 * t ** .8 + .008 * np.cos(u * 4 + k)) for u in np.linspace(-1, 1, pick(lod, 6, 3, 2))] for t in np.linspace(1, 0, pick(lod, 7, 4, 2))]
        w = lambda v: legs_follow(v, .5, 1.0, .75)
        ps.append(ribbon(rows, "lining", w))
        if lod < 2:
            r = np.array(rows[0])
            ps.append(ribbon([r + [0, -.006, 0], r + [0, .012, .001]], "side", w))  # the colour of the side
            for q in r[:: 1]:
                ps.append(keep(spike(q + [0, -.004, 0], q + [0, -.045, 0], .0042, "lining", w, 3)))
    for s in "lr":
        sg, m = 1 if s == "l" else -1, pick(lod, 12, 7, 4)
        ps += [limb_("thigh", "calf", ["thigh"], [(.10, .012), (.35, .022), (.70, .036), (1.03, .040)], m, "damask", s, smooth=75), limb_("calf", "foot", ["calf"], [(-.03, .040), (.08, .046), (.17, .030), (.22, .012)], m, "damask", s, smooth=75)]
        ps += boot(s, lod, limb_, "damask", top=.24, fat=.014)
        ps += [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.05, .004), (.06, .006), (.25, .012), (.6, .016), (1.03, .016)], m, "damask", s, smooth=70), elbow(s, lod, "damask", .058), limb_("lowerarm", "hand", ["lowerarm"], [(-.03, .016), (.5, .018), (.72, .022)], m, "damask", s, smooth=70),
               limb_("lowerarm", "hand", ["lowerarm"], [(.66, .030), (.80, .034), (.93, .040)], m, "lining", s, smooth=60, double=lod < 2)]
        if lod < 2:
            ps += [limb_("lowerarm", "hand", ["lowerarm"], [(.64, .028), (.665, .036), (.69, .030)], m, "bright", s, smooth=50), limb_("lowerarm", "hand", ["lowerarm"], [(.90, .024), (.98, .028), (1.06, .046)], pick(lod, 16, 7), "plain", s, smooth=40, double=True)]
    # The cloak lies over the shoulders and falls along the upper arms.
    g = np.array([[(x * np.sin(a), y, x * z * np.cos(a) - .030) for a in np.linspace(.62, 2 * np.pi - .62, pick(lod, 22, 12, 7))] for x, y, z in ((.225, 1.300, .84), (.222, 1.390, .82), (.190, 1.455, .80), (.110, 1.490, .92))])
    ps += [skin(S.grid(g, "damask", closed=False, smooth=80), "spine_03")] + ([skin(S.grid(g[:, ::-1] * [.96, 1, .96], "lining", closed=False, smooth=80), "spine_03")] if lod < 2 else [])
    for s in "lr":
        sg, o, m = 1 if s == "l" else -1, B["upperarm_" + s], pick(lod, 18, 9, 5)
        rows = [[(sg * x, y + ry * np.cos(a), z + rz * np.sin(a)) for a in np.arange(m) * 2 * np.pi / m] for x, y, z, ry, rz in ((.070, 1.425, -.030, .072, .080), (.130, 1.410, -.030, .080, .124), (o[0] * sg, o[1] - .024, o[2], .070, .114), (o[0] * sg + .070, o[1] - .014, o[2], .072, .098), (o[0] * sg + .160, o[1] - .010, o[2], .086, .094), (o[0] * sg + .260, o[1] - .016, o[2], .100, .104))]
        p = S.grid(np.array(rows)[:, :: sg], "damask", smooth=85, double=lod < 2)
        w, t = np.zeros((len(p["v"]), len(BONES))), np.clip((abs(p["v"][:, 0]) - .11) / (o[0] * sg + .03 - .11), 0, 1)
        w[:, IDX["upperarm_" + s]], w[:, IDX["clavicle_" + s]], w[:, IDX["spine_03"]] = t * t, t * (1 - t), 1 - t
        ps.append(keep({**p, "w": w}))
    ps += great_cape(lod, top=(.228, .175), hem=(.54, .52), wide=(2.05, 1.55), y1=1.485, folds=7, deep=.06, trim=("lining", .0050), float_=True)
    return ps + [keep(S.place(sword, GR, "hand_r"))]
