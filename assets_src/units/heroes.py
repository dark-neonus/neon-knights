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


def visage(fn, hair, lod, tris=(2300, 460, 90)):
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


def lock(path, r, lod, w=drift, mat="locks", flat=.45, segs=(5, 4, 3)):
    path, r = np.array(path, float), np.asarray(r, float)
    if lod > 1:
        k = np.unique(np.r_[np.arange(0, len(path), 2), len(path) - 1])
        path, r = path[k], r[k]
    return sweep(path, r, pick(lod, *segs), mat, w, flat=flat, smooth=85)


def mane(lod, length, count, layers=2, front=.62, wide=1.0, wave=.012, r=.024, seed=4):
    """Hair combed from the crown to the sides and the back. front: angle beside the face where it begins."""
    rng, ps = np.random.default_rng(seed), []
    for t in range(pick(lod, layers, 1, 1)):
        n = pick(lod, count, count * 2 // 3, count // 3)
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
    return keep(lit(S.rigid(S.lathe([(0, -r * 1.2), (r, 0), (0, r * 1.2)], pick(lod, 7, 5, 4), mat, rz=rz, center=at), bone), shine))


def disc(at, prof, lod, mat, bone):
    """Round boss that faces forward."""
    p = S.lathe(prof, pick(lod, 10, 6), mat, smooth=50)
    return S.rigid(strip(S.place(p, aim(at, (0, 0, 1), (0, 1, 0)))), bone)


# --- cloth -------------------------------------------------------------------------------------------------------------------
def great_cape(lod, top=(.225, .150), hem=(.50, .52), wide=(1.75, 1.45), y1=1.475, y0=.03, folds=6, deep=.05, hem_fn=None, trim=None, z=-.035):
    """Cape round the shoulders with the painted picture on its back. hem_fn(u in -1..1) -> how much the hem rises."""
    rows, cols = pick(lod, 10, 5, 2), pick(lod, 26, 12, 5)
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
        w = legs_follow(p["v"], y0, .98, .45)
        t = np.clip((p["v"][:, 1] - 1.02) / .28, 0, 1)[:, None]
        w = w * (1 - t)
        w[:, IDX["spine_03"]] += t[:, 0]
        return {**p, "w": w}
    s = sheet(0)
    ps = [hang(S.grid(s, "cape", closed=False, smooth=75)), hang(S.grid(sheet(-.010)[:, ::-1], "lining", closed=False, smooth=75))]
    if trim and lod < 2:  # a roll of fur or gold along the open edges and the hem
        ps.append(hang(sweep(np.vstack([s[::-1, 0], s[0, 1:-1], s[:, -1]]), trim[1], pick(lod, 5, 3), trim[0], "spine_03")))
    return [keep(p) for p in ps]


def panel(lod, mat, y1, y0, w1, w0, z1, z0, follow=.5, point=0.0, fold=.010, back="lining"):
    """Hanging strip in front (z above 0) with its picture upright."""
    rows, cols = pick(lod, 7, 4, 2), pick(lod, 6, 3, 1)
    g = np.array([[((w1 + (w0 - w1) * t) * u, y1 + (y0 - y1) * t - point * t * (1 - abs(u)), z1 + (z0 - z1) * t ** .8 - .30 * (w1 + (w0 - w1) * t) * u * u + fold * t * np.cos(np.pi * u * 2)) for u in np.linspace(-1, 1, cols + 1)] for t in np.linspace(1, 0, rows + 1)])
    p = S.merge([S.grid(g, mat, closed=False, smooth=70), S.grid(g[:, ::-1] - [0, 0, .006], back, closed=False, smooth=70)])
    return keep({**p, "w": legs_follow(p["v"], y0, y1, follow)})


def coat(lod, mat, y0, gap, r=(.158, .132), flare=.17, y1=1.03, folds=.03, edge="braid", follow=.62, turns=9, back=.0):
    """Skirt of a long coat, open in front by the angle gap, with a golden edge."""
    rows, cols = pick(lod, 7, 4, 2), pick(lod, 24, 12, 6)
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
        ps.append(on(sweep(np.vstack([s[::-1, 0], s[0, 1:-1], s[:, -1]]), .0085, pick(lod, 4, 3), edge, "pelvis")))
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


# --- King of Men -------------------------------------------------------------------------------------------------------------
def king_head(lod):
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.081, .098, .104)), ell(q, (0, 1.655, .020), (.066, .076, .068)))
        d = join(.016, d, cap(q, (.046, 1.690, .060), (.070, 1.695, .010), .015), cap(q, (0, 1.600, .070), (.026, 1.606, .056), .020))
        d = join(.010, d, cap(q, (.012, 1.7385, .080), (.056, 1.741, .058), .0125))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .104), (.019, .0105, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0665), (.0155, .0135, .0145)))
        d = join(.007, d, cap(q, (0, 1.732, .084), (0, 1.688, .111), .0095, .0125), ell(q, (.0115, 1.6815, .098), (.0100, .0080, .0110)))
        d = join(.006, d, cap(q, (0, 1.6455, .086), (.018, 1.6425, .077), .0065), cap(q, (0, 1.6355, .085), (.014, 1.6360, .077), .0075))
        return join(.008, d, ell(q, (.083, 1.695, -.012), (.010, .028, .016)))
    ps = [visage(f, lambda x, y, z: ((y > 1.790 - .4 * x) & (z > -.02)) | ((z < -.005) & (y > 1.60) & (x < .088)), lod)]
    ps += mane(lod, .27, 17, 2, front=.98, wave=.010, r=.025, seed=6)
    # Beard: a full one in locks that run together below the chin, moustache with turned ends.
    for t in range(pick(lod, 3, 2, 1)):
        n = pick(lod, 11, 7, 4) - 2 * t * (lod < 2)
        for i in range(n):
            a = (2 * i / (n - 1) - 1) * (1.30 - .28 * t)
            k = np.cos(a) ** 1.5
            o = V3(np.sin(a) * .072, 1.655 - .046 * k - .004 * t, .012 + .072 * np.cos(a) + .004 * t)
            e = V3(np.sin(a) * (.050 - .014 * k), o[1] - .055 - .125 * k + .018 * t, .034 + .092 * np.cos(a) + .012 * t)
            ps.append(lock([o, o * .55 + e * .45 + V3(np.sin(a) * .010, 0, .014), o * .2 + e * .8 + V3(.004 * np.sin(i * 2), 0, .006), e], [.016, .0185, .013, .0015], lod, HEAD_ONLY, flat=.62) | ({"keep": True} if lod == 0 else {}))
    if lod < 2:
        for s in (-1, 1):
            ps.append(sweep([(s * .001, 1.6610, .1010), (s * .018, 1.6580, .0980), (s * .036, 1.6440, .0820), (s * .047, 1.6240, .0720), (s * .056, 1.6200, .0700)], [.0065, .0085, .0075, .0050, .001], pick(lod, 6, 4), "locks", "Head", flat=.75))
            ps.append(sweep([(s * .011, 1.7385, .0945), (s * .030, 1.7450, .0895), (s * .054, 1.7400, .0690)], [.0045, .0055, .0015], pick(lod, 5, 3), "locks", "Head", flat=.7))
    return ps


def lion_mask(lod):
    """Lion's head looking along +Z."""
    if lod == 2:
        return strip(S.place(S.lathe([(.075, -.03), (.060, .03), (0, .075)], 6, "bright"), aim((0, 0, 0), (0, 0, 1), (0, 1, 0))))
    def f(p):
        q = mirrored(p)
        d = ell(q, (0, 0, 0), (.060, .060, .048))
        for i in range(9):  # mane in flames
            a = -.15 + i * (np.pi + .3) / 8
            u = V3(np.sin(a), np.cos(a), 0)
            d = join(.008, d, cap(q, u * .045 + V3(0, 0, -.006), u * (.112 if i % 2 else .094) + V3(.004, -.008, -.030), .0200, .0030))
        d = join(.010, d, ell(q, (0, -.020, .046), (.025, .021, .032)), cap(q, (0, .024, .040), (0, -.006, .074), .012, .011))
        d = join(.006, d, cap(q, (.012, .020, .047), (.040, .030, .030), .010), ell(q, (.045, .052, .012), (.015, .018, .010)), cap(q, (.012, -.018, .072), (.024, -.028, .058), .010))
        d = carve(.004, d, ell(q, (.021, .010, .054), (.010, .006, .010)))
        d = carve(.004, d, cap(q, (0, -.034, .076), (.018, -.036, .060), .0060))
        return join(.004, d, cap(q, (.010, -.030, .076), (.010, -.046, .074), .0045, .001))
    return strip(true(sculpt(f, (-.14, -.14, -.05), (.14, .14, .11), .0046, pick(lod, 620, 150), "bright", "hand_r", smooth=50), f))


def crown_royal(lod):
    c, rz = V3(0, 1.783, -.014), 1.16
    at = lambda a, r, y: c + V3(np.sin(a) * r, y, np.cos(a) * r * rz)
    ps = [S.rigid(S.lathe([(.099, -.022), (.103, -.018), (.1035, .016), (.107, .022)], pick(lod, 22, 12, 8), "braid", rz=rz, center=c, smooth=50), "Head"),
          S.rigid(S.lathe([(.098, .010), (.101, .052), (.074, .086), (0, .098)], pick(lod, 14, 9, 6), "lining", rz=rz, center=c, smooth=70), "Head")]
    for i in range(8):
        a, big = i * np.pi / 4, i % 2 == 0
        d, h = V3(np.sin(a), 0, np.cos(a)), .088 if big else .060
        o = [(-.013, 0), (.013, 0), (.010, .40 * h), (.027, .58 * h), (.012, .70 * h), (0, h), (-.012, .70 * h), (-.027, .58 * h), (-.010, .40 * h)] if big else [(-.016, 0), (.016, 0), (.007, .5 * h), (0, h), (-.007, .5 * h)]
        ps.append(S.rigid(S.place(strip(plate(o, .006, "bright", None, .006)), aim(at(a, .106, .018), V3(0, 1, 0) + d * .20, d)), "Head"))
        if lod < 2:
            ps.append(gem(at(a, .108, 0), .0085 if big else .0055, lod, "lining" if big else "leaf"))
    if lod < 2:
        for a in (0, np.pi / 2):  # two arches with an orb and a cross
            ps.append(sweep([at(a, .104 * np.cos(q), .020 + .100 * np.sin(q)) for q in np.linspace(.1, np.pi - .1, pick(lod, 9, 5))], .0062, pick(lod, 5, 3), "bright", "Head"))
        ps += [S.rigid(S.lathe([(0, -.016), (.016, 0), (0, .016)], pick(lod, 8, 5), "bright", center=c + V3(0, .132, 0)), "Head"), S.rigid(S.box((.010, .046, .010), "bright", c + V3(0, .166, 0)), "Head"), S.rigid(S.box((.034, .010, .010), "bright", c + V3(0, .172, 0)), "Head")]
    return [keep(p) for p in ps]


def royal_sword(lod=0):
    """Broad blade with a golden fuller, curved golden guard, rubies in the pommel."""
    blade = [[(.0085 * k, y, 0), (.0035 * k, y, .034 * k), (0, y, .040 * k), (-.0035 * k, y, .034 * k), (-.0085 * k, y, 0), (-.0035 * k, y, -.034 * k), (0, y, -.040 * k), (.0035 * k, y, -.034 * k)] for y, k in ((.12, 1.0), (.55, .88), (.98, .72), (1.10, .10))]
    ps = [S.grid(np.array(blade)[:, ::-1], "steel", cap=(True, True), smooth=20), S.rod((0, -.17, 0), (0, .10, 0), .0155, .0170, "leather", pick(lod, 8, 5, 3))]
    ps += [S.box((.0195, .62, .016), "bright", (0, .42, 0), taper=.6)] if lod < 2 else []
    for s in (-1, 1):
        ps.append(strip(sweep([(0, .105, 0), (0, .108, s * .060), (0, .125, s * .110), (0, .155, s * .135)], [.020, .015, .017, .004], pick(lod, 7, 5, 3), "bright", "hand_r")))
    ps += [S.lathe([(0, -.045), (.020, -.030), (.034, 0), (.020, .030), (0, .045)], pick(lod, 9, 6, 4), "bright", rx=.6, center=(0, -.205, 0))]
    if lod < 2:
        ps += [strip(gem((s * .016, -.205, 0), .016, lod, "lining", "hand_r", rz=1)) for s in (-1, 1)] + [S.box((.046, .050, .050), "braid", (0, .108, 0))]
    return S.merge(ps)


def human_king(lod):
    """King in engraved plate: closed crown, long beard, ermine, golden lions on the shoulders, tabard and a great cape with the cross of the city."""
    limb_, torso_, n = U.limb, firm(U.torso, lod), pick(lod, 16, 10, 6)
    ps = king_head(lod) + crown_royal(lod) + neck(lod, .060)
    ps += [torso_([(-.02, .036), (.18, .040), (.42, .052), (.66, .066), (.86, .054), (.98, .020)], pick(lod, 13, 8, 4), "engraved", arc=(-1.55, 1.55), smooth=50),
           torso_([(-.02, .036), (.45, .044), (.86, .044), (.98, .018)], pick(lod, 9, 6, 3), "engraved", arc=(1.55, 2 * np.pi - 1.55), smooth=50), ring(lod, .176, 1.005, .030, "braid", "pelvis", rz=.90)]
    if lod < 2:
        ps += [torso_([(.44, .060), (.475, .068), (.51, .062)], n, "bright", smooth=50), disc((0, 1.005, .128), [(.034, -.006), (.036, .004), (.024, .012)], lod, "bright", "pelvis"), gem((0, 1.005, .138), .024, lod, bone="pelvis", rz=.5)]
    ps += coat(lod, "damask", .40, .62, r=(.165, .140), flare=.13, folds=.035, follow=.80)
    ps.append(panel(lod, "tabard", 1.0, .22, .088, .125, .150, .285, .55, point=.05))
    for s in "lr":
        sg = 1 if s == "l" else -1
        for i in range(pick(lod, 3, 2, 1)):  # tassets over the hips
            a = sg * (.62 + .52 * i)
            d = V3(np.sin(a), 0, np.cos(a) * .85)
            p = S.place(strip(plate([(-.052, 0), (-.058, -.20), (0, -.255), (.058, -.20), (.052, 0)], .008, "engraved", None, .018, "darksteel")), aim(V3(0, .985, -.03) + d * .180, V3(0, 1, 0) - d * .28, d))
            w, t = np.zeros((len(p["v"]), len(BONES))), np.clip((.98 - p["v"][:, 1]) / .2, 0, .8)
            w[:, IDX["thigh_" + s]], w[:, IDX["pelvis"]] = t, 1 - t
            ps.append({**p, "w": w})
        ps += dome(s, lod, .122, "engraved", lift=.004, out=.012) + (dome(s, lod, .108, "engraved", lift=-.040, out=.050, low=1.5) if lod < 2 else [])
        ps.append((keep if lod == 0 else dict)(skin(placed(lion_mask(lod), aim(B["upperarm_" + s] + [sg * .070, .070, .030], (-sg * .35, 1, -.1), (sg * .80, .22, .75))), shoulder(s))))
        ps += [elbow(s, lod, "mail", .064)] + plated_arm(limb_, s, lod, "mail", "engraved") + plated_leg(limb_, s, lod, "engraved") + [sabaton(s, lod)]
    # Ermine: a thick collar with black tails, the chain of the kingdom upon it.
    k = pick(lod, 22, 12, 7)
    fur = [[(q * 1.04 * np.sin(a) * (1 + .020 * (-1) ** i * (lod == 0)), y - .045 * np.cos(a) * (j < 2) * (np.cos(a) > 0), q * z * np.cos(a) - .028) for i, a in enumerate(np.arange(k) * 2 * np.pi / k)] for j, (q, y, z) in enumerate(((.236, 1.392, .80), (.258, 1.425, .80), (.225, 1.488, .78), (.145, 1.545, .82), (.098, 1.560, .92), (.088, 1.535, .92)))]
    ps.append(S.rigid(S.grid(np.array(fur), "white", smooth=70), "spine_03"))
    for i in range(pick(lod, k, 0)):  # they lie on the fur in two rows
        a, up = i * 2 * np.pi / k, i % 2
        o = (V3(*fur[1][i]) * .45 + V3(*fur[2][i]) * .55) if up else (V3(*fur[2][i]) * .35 + V3(*fur[3][i]) * .65)
        e = V3(*fur[1][i]) if up else V3(*fur[2][i])
        d = V3(np.sin(a), .5, np.cos(a)) * .010
        ps.append(keep(spike(o + d, o * .25 + e * .75 + d * 1.3, .0105, "black", "spine_03", 4)))
    if lod < 2:
        c = [(x * .178, 1.452 - .125 * (1 - x * x) ** .8, .128 + .070 * (1 - x * x) ** .7) for x in np.linspace(-1, 1, pick(lod, 15, 7))]
        ps.append(sweep(c, .0085, pick(lod, 5, 3), "bright", "spine_03", flat=.6))
        ps += [S.rigid(S.lathe([(0, -.008), (.016, 0), (0, .010)], pick(lod, 6, 4), "bright", center=q), "spine_03") for q in c[1:-1:2]]
        star = [(np.sin(i * np.pi / 6) * r, np.cos(i * np.pi / 6) * r) for i in range(12) for r in [.040 if i % 3 == 0 else .025]][::-1]
        ps += [S.rigid(S.place(strip(plate(star, .008, "bright", None, .012)), aim((0, 1.285, .196), (0, 1, .10), (0, 0, 1))), "spine_03"), gem((0, 1.285, .206), .014, lod, bone="spine_03")]
    p = shrink(U.hands, pick(lod, 420, 110, 16))  # steel gloves
    ps.append({**p, "uv": planar(p, "steel"), "tint": np.zeros(len(p["f"]))})
    ps += great_cape(lod, top=(.228, .175), hem=(.47, .56), wide=(1.60, 1.25), folds=6, trim=("white", .024))
    return ps + [keep(S.place(royal_sword(lod), GR, "hand_r"))]


# --- Elf Queen ---------------------------------------------------------------------------------------------------------------
def queen_head(lod):
    def f(p):
        q = mirrored(p)
        d = join(.028, ell(q, (0, 1.745, -.020), (.076, .097, .100)), ell(q, (0, 1.668, .022), (.055, .074, .061)))
        d = join(.016, d, cap(q, (.043, 1.691, .058), (.064, 1.700, .012), .0125), cap(q, (0, 1.607, .066), (.008, 1.609, .062), .0150))
        d = join(.010, d, cap(q, (.012, 1.7400, .076), (.054, 1.747, .054), .0085))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .100), (.020, .0110, .022)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0630), (.0165, .0145, .0145)))
        d = join(.007, d, cap(q, (0, 1.728, .080), (0, 1.6885, .1025), .0058, .0078), ell(q, (.0075, 1.6835, .092), (.0068, .0055, .0085)))
        d = join(.005, d, cap(q, (0, 1.6455, .0825), (.013, 1.6430, .0745), .0060), cap(q, (0, 1.6360, .0820), (.010, 1.6365, .0750), .0070))
        d = join(.012, d, cap(q, (0, 1.61, -.015), (0, 1.47, -.030), .043, .050))
        return join(.006, d, cap(q, (.074, 1.690, -.012), (.166, 1.772, -.080), .0165, .0025))
    p = visage(f, lambda x, y, z: ((y > 1.800 - .55 * x) & (z > -.02) & (x < .09)) | ((z < -.012) & (y > 1.62) & (x < .078)), lod)
    ps = [{**p, "w": between("neck_01", "Head", 1.53, 1.59)(p["v"])}]
    ps += mane(lod, .62, 21, 2, front=.92, wide=1.02, wave=.018, r=.023, seed=11)
    if lod < 2:
        for s in (-1, 1):  # two plaits before the shoulders, bound in gold
            path = [V3(s * x, y, z) for x, y, z in ((.060, 1.800, .045), (.086, 1.725, .035), (.092, 1.620, .040), (.100, 1.520, .085), (.098, 1.400, .150), (.092, 1.270, .165), (.088, 1.180, .160))]
            t = np.linspace(0, len(path) - 1, pick(lod, 22, 9))
            pts = np.stack([np.interp(t, range(len(path)), np.array(path)[:, i]) for i in range(3)], 1)
            ps.append(sweep(pts, .0145 + .0045 * np.where(np.arange(len(t)) % 2, 1, -1) * (lod == 0) - .006 * (t / t[-1]) ** 3, pick(lod, 6, 4), "locks", drift, flat=.8))
            ps += [S.rigid(S.lathe([(.013, -.014), (.017, 0), (.013, .014)], pick(lod, 7, 5), "bright", center=path[k]), "spine_03") for k in (4, 5)] + [S.rigid(strip(S.place(leaf(.070, .030, "bright", bend=.1, n=2), aim(path[6], (0, -1, 0), (0, 0, 1)))), "spine_03")]
    return ps


def crown_of_boughs(lod):
    """Golden antlers and a high sheaf of leaves, a green stone on the brow."""
    c = V3(0, 1.768, -.014)
    ps = [S.rigid(S.lathe([(.090, -.010), (.0945, 0), (.092, .012)], pick(lod, 20, 12, 7), "braid", rz=1.20, center=c, smooth=50), "Head")]
    n = pick(lod, 9, 7, 3)
    for i in range(n):
        a = (2 * i / (n - 1) - 1) * 1.15
        d, h = V3(np.sin(a), 0, np.cos(a)), .135 - .075 * abs(a) / 1.15
        ps.append(S.rigid(strip(S.place(leaf(h, .036 + .014 * (i == n // 2), "bright", bend=.22, n=pick(lod, 4, 3, 2)), aim(c + V3(d[0] * .092, .004, d[2] * .110), V3(0, 1, 0) + d * .16, d))), "Head"))
    for s in (-1, 1):  # antlers sweep back and up, tines forward
        q = lambda x, y, z: V3(s * x, y, z)
        beam = [q(.070, 1.790, .010), q(.115, 1.860, -.030), q(.175, 1.925, -.060), q(.215, 2.020, -.060), q(.205, 2.130, -.030)]
        ps.append(sweep(beam if lod < 2 else beam[::2], [.0125, .0115, .0100, .0075, .0015][:: pick(lod, 1, 1, 2)], pick(lod, 7, 4, 3), "bright", "Head"))
        for i, tip, r in ((1, q(.150, 1.960, .060), .0085), (2, q(.285, 1.975, -.020), .0085), (3, q(.290, 2.110, -.080), .0065), (2, q(.150, 2.030, -.120), .0070))[: pick(lod, 4, 3, 1)]:
            ps.append(sweep([beam[i], (beam[i] + tip) / 2 + V3(0, -.012, .006), tip], [r, r * .8, .001], pick(lod, 5, 3), "bright", "Head"))
        for i, (k, t) in enumerate(((1, .5), (2, .4), (3, .3), (3, .8))[: pick(lod, 4, 0)]):
            ps.append(S.rigid(strip(S.place(leaf(.060, .030, "leaf", bend=.3, n=2), aim(beam[k] * (1 - t) + beam[k + 1] * t, (s * (.6 if i % 2 else -.7), .5, .4 - .5 * (i % 2)), (0, 0, 1)))), "Head"))
    if lod < 2:
        ps += [gem(c + V3(0, .006, .116), .013, lod, "leaf", shine=.6), sweep([c + V3(-.040, -.004, .104), c + V3(0, -.030, .114), c + V3(.040, -.004, .104)], .0022, 3, "bright", "Head"), gem(c + V3(0, -.034, .115), .0060, lod, "leaf", shine=.6)]
    return [keep(p) for p in ps]


def petals(lod, count, y, r, length, width, mat, out, bend, bone=None, a0=0.0, a1=2 * np.pi, follow=.75, n=(5, 3, 2), dy=-1):
    """Fan of long leaves. length: function of the angle. dy -1: they hang; 1: they stand up."""
    ps, k = [], pick(lod, *count)
    for i in range(k):
        a = a0 + (a1 - a0) * i / max(k - 1, 1)
        d, l = V3(np.sin(a), 0, np.cos(a)), length(a)
        p = S.place(leaf(l, width * pick(lod, 1, 1.1, 1.5), mat, bend=bend, tint=float(mat == "cloth"), n=pick(lod, *n), tip=.72), aim(V3(d[0] * r[0], y, d[2] * r[1] - .03), V3(0, dy, 0) + d * out, d))
        ps.append(S.rigid(strip(p), bone) if bone else {**p, "w": legs_follow(p["v"], y - l, y, follow), "smooth": 40})
    return ps


def elf_queen(fit, body, lod):
    """Queen of the woods: golden antlers, silver-gold hair to the waist, breastplate of leaves, a gown in layers of petals and a cape with the tree."""
    limb_ = lambda b0, b1, bones, prof, segs, mat, s, **k: fit.tube(L(b0, s), L(b1, s), [x + "_" + s for x in bones], prof, segs, mat, front=(0, 1, 0) if "arm" in b0 else (0, 0, 1), **k)
    torso_ = firm(lambda prof, segs, mat, **k: fit.tube((0, .98, -.02), (0, 1.47, -.02), U.TORSO, prof, segs, mat, **k), lod)
    n, turn = pick(lod, 18, 11, 6), 2 * np.pi
    ps = queen_head(lod) + crown_of_boughs(lod)
    ps += [torso_([(-.06, .012), (.2, .010), (.45, .010), (.75, .012), (.98, .006), (1.06, -.002)], n, "damask", smooth=70), torso_([(-.02, .020), (.16, .017), (.36, .020), (.58, .030), (.76, .030), (.84, .016)], pick(lod, 14, 8, 5), "engraved", arc=(-1.5, 1.5), smooth=60),
           S.rigid(S.lathe([(.165, 1.440), (.125, 1.478), (.074, 1.502), (.050, 1.530), (.046, 1.56)], pick(lod, 16, 10, 6), "flesh", rz=.72, center=(0, 0, -.026), smooth=70), "spine_03"),
           torso_([(-.02, .018), (.36, .017), (.72, .020)], pick(lod, 8, 5, 3), "engraved", arc=(1.5, turn - 1.5), smooth=60)]
    if lod < 2:
        ps.append(torso_([(.80, .022), (.835, .030), (.87, .018)], n, "braid", smooth=50))
        for s in (-1, 1):  # leaves cross on the breast
            for i in range(pick(lod, 3, 2)):
                p = S.place(leaf(.17 - .03 * i, .070, "bright" if i % 2 == 0 else "leaf", bend=-.30, n=3), aim((s * .012, 1.225 + .035 * i, .150 + .012 * i), (s * (.50 + .25 * i), 1, .10), (0, 0, 1)))
                ps.append({**p, "w": trunk(p["v"])})
        ps += [gem((0, 1.235, .176), .017, lod, "leaf", "spine_02", .6), ring(lod, .053, 1.545, .010, "bright", "neck_01", rz=1.0, z=-.022), gem((0, 1.535, .036), .008, lod, "leaf", "neck_01", .6)]
    # Gown: ivory damask to the ground, open in front over a painted panel, petals of the side's colour, green and gold over it.
    ps += coat(lod, "damask", .035, .22, r=(.138, .118), flare=.20, folds=.045, turns=8, back=.06, follow=.60)
    ps.append(panel(lod, "tabard", 1.0, .10, .055, .125, .118, .255, .60, back="damask"))
    ps += petals(lod, (11, 8, 5), 1.0, (.142, .124), lambda a: .62 - .12 * np.cos(a), .150, "cloth", .34, -.10, a0=.42, a1=turn - .42)
    ps += petals(lod, (9, 6, 0), 1.0, (.150, .132), lambda a: .40 - .08 * np.cos(a), .115, "leaf", .46, -.14, a0=.55, a1=turn - .55)
    ps += petals(lod, (13, 0, 0), 1.004, (.156, .138), lambda a: .17, .062, "bright", .52, -.18, a0=.30, a1=turn - .30, n=(3, 2, 2))
    ps += [ring(lod, .150, 1.005, .020, "braid", "pelvis", rz=.88)] + ([gem((0, 1.005, .108), .017, lod, "leaf", "pelvis", .6)] if lod < 2 else [])
    for s in "lr":
        sg, m = 1 if s == "l" else -1, pick(lod, 11, 7, 4)
        for i in range(pick(lod, 4, 3, 1)):  # shoulders of golden leaves that rise like wings
            p = S.place(leaf((.235, .205, .175, .15)[i], .115 * pick(lod, 1, 1, 1.4), "bright" if i % 2 == 0 else "leaf", bend=(-.10, .22, .50, .75)[i], n=pick(lod, 5, 3, 2)), aim(B["upperarm_" + s] + [sg * (-.050 + .020 * i), .050 - .016 * i, -.010], (sg, .62 - .30 * i, -.12), (0, -1, 0)))
            ps.append(skin(p, shoulder(s)))
        ps += [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.26, .012), (-.05, .016), (.2, .011), (.5, .009), (1.04, .010)], m, "damask", s, smooth=65), limb_("lowerarm", "hand", ["lowerarm"], [(-.05, .010), (.5, .009), (.97, .008)], m, "damask", s, smooth=65)]
        if lod < 2:
            ps += [limb_("lowerarm", "hand", ["lowerarm"], [(.42, .016), (.55, .017), (.80, .015), (.95, .022)], m, "engraved", s, smooth=50), limb_("upperarm", "lowerarm", ["upperarm"], [(.62, .014), (.66, .020), (.70, .014)], m, "bright", s, smooth=50)]
        ps.append(elbow(s, lod, "damask", .046))
        # Long open sleeve that falls from the elbow.
        e, h = B["lowerarm_" + s], B["hand_" + s]
        g = np.array([[e + (h - e) * (-.10 + u) + V3(0, .010 - q * (.10 + .38 * u ** 1.6), -.035 - .05 * q) for u in np.linspace(0, 1, pick(lod, 6, 4, 2) + 1)] for q in np.linspace(1, 0, pick(lod, 4, 2, 1) + 1)])[:, ::1 if s == "r" else -1]
        ps += [S.rigid(S.grid(a, mat, closed=False, smooth=70), "lowerarm_" + s) for a, mat in ((g[:, ::-1], "damask"), (g + [0, 0, .006], "lining"))]
        ps += [limb_("calf", "foot", ["calf"], [(.1, .008), (.5, .008), (1.0, .010)], pick(lod, 8, 5, 3), "leather", s), sabaton(s, lod, "bright")]
    # High collar of leaves behind the head.
    ps += petals(lod, (9, 7, 5), 1.470, (.120, .100), lambda a: .270 - .065 * abs(np.sin(a)), .105, "cloth", .52, -.12, "spine_03", a0=np.pi - 1.45, a1=np.pi + 1.45, dy=1)
    ps += petals(lod, (8, 6, 0), 1.470, (.112, .092), lambda a: .195 - .045 * abs(np.sin(a)), .070, "bright", .50, -.12, "spine_03", a0=np.pi - 1.30, a1=np.pi + 1.30, dy=1, n=(4, 3, 2))
    ps += great_cape(lod, top=(.185, .135), hem=(.46, .74), wide=(1.45, 1.15), folds=5, deep=.045, hem_fn=lambda u: .10 - .11 * abs(np.sin(u * np.pi * 3.5)) ** .7, trim=("bright", .0075), y0=.02)
    return ps + [(U.cut(body, body["w"][:, IDX["hand_l"]] + body["w"][:, IDX["hand_r"]] > .3), pick(lod, 360, 90, 16))]


# --- Dracula -----------------------------------------------------------------------------------------------------------------
def count_head(lod):
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.079, .100, .103)), ell(q, (0, 1.660, .024), (.055, .082, .062)))
        d = join(.014, d, cap(q, (.046, 1.690, .062), (.068, 1.697, .014), .0140), cap(q, (0, 1.596, .072), (.017, 1.603, .061), .0165))
        d = join(.009, d, cap(q, (.010, 1.7385, .080), (.056, 1.7450, .057), .0105))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .102), (.0200, .0100, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0645), (.0155, .0135, .0145)))
        d = carve(.014, d, ell(q, (.070, 1.646, .052), (.013, .030, .028)))
        d = join(.007, d, cap(q, (0, 1.734, .083), (0, 1.706, .106), .0080, .0098), cap(q, (0, 1.706, .106), (0, 1.684, .112), .0098, .0080), ell(q, (.0100, 1.6825, .099), (.0080, .0070, .0110)))
        d = join(.005, d, cap(q, (0, 1.6460, .0850), (.018, 1.6430, .0765), .0058), cap(q, (0, 1.6355, .0835), (.013, 1.6365, .0765), .0064))
        return join(.006, d, cap(q, (.078, 1.688, -.012), (.116, 1.768, -.050), .0150, .0025))
    ps = [visage(f, lambda x, y, z: ((y > 1.792 - .62 * np.maximum(x - .014, 0) - 1.1 * np.maximum(.014 - x, 0)) & (z > -.02) & (x < .086)) | ((z < -.010) & (y > 1.60) & (x < .084)), lod)]
    ps += mane(lod, .46, 19, 2, front=.95, wave=.012, r=.025, seed=21)
    for s in (-1, 1) if lod < 2 else ():
        ps.append(sweep([(s * .001, 1.6600, .0995), (s * .018, 1.6565, .0955), (s * .034, 1.6420, .0800), (s * .042, 1.6200, .0700)], [.0045, .0060, .0045, .0008], pick(lod, 6, 4), "locks", "Head", flat=.7))
        ps.append(sweep([(s * .012, 1.7385, .0925), (s * .032, 1.7465, .0870), (s * .057, 1.7455, .0635)], [.0032, .0040, .0008], pick(lod, 5, 3), "black", "Head", flat=.7))
    n = pick(lod, 5, 3, 1)
    for i in range(n):  # pointed beard
        x = (i - (n - 1) / 2) * pick(lod, .0095, .014)
        ps.append(lock([(x, 1.6180, .0800 - abs(x) * .6), (x * 1.1, 1.590, .0930 - abs(x) * .6), (x * .7, 1.550, .100), (x * .2, 1.500 + abs(x) * 1.4, .108)], [.009, .0125, .0085, .001], lod, HEAD_ONLY, flat=.8))
    return ps


def crown_of_thorns(lod):
    c, rz = V3(0, 1.786, -.014), 1.18
    ps = [S.rigid(S.lathe([(.093, -.014), (.098, -.004), (.096, .016)], pick(lod, 20, 12, 7), "braid", rz=rz, center=c, smooth=50), "Head")]
    n = pick(lod, 13, 9, 5)
    for i in range(n):
        a = 2 * np.pi * i / n
        d = V3(np.sin(a), 0, np.cos(a))
        h = (.150 if i == 0 else .115 if i in (1, n - 1) else .085 if i % 2 else .062) * (1 if np.cos(a) > -.2 else .8)
        o = c + V3(d[0] * .096, .006, d[2] * .096 * rz)
        ps.append(sweep([o, o + d * .018 + UP * h * .45, o + d * .006 + UP * h], [.0125, .0085, .0008], pick(lod, 5, 4, 3), "black", "Head", flat=.7))
        if lod < 2 and i % 2 == 0:
            ps.append(gem(o + d * .004, .0075 if i else .0120, lod, "lining", shine=.8))
    return [keep(p) for p in ps]


def bat_pauldron(s, lod):
    """Black wing of steel over the shoulder: three long claws joined by scalloped plate with golden ribs."""
    sg = 1 if s == "l" else -1
    o = B["upperarm_" + s] + [sg * -.030, .045, -.005]
    tips = [o + V3(sg * .165, .175, -.040), o + V3(sg * .235, .070, .005), o + V3(sg * .215, -.050, .020)]
    root = [o + V3(sg * -.030, .015, z) for z in (-.085, .010, .085)]
    ps = []
    for a, b, c, d in ((root[0], root[1], tips[0], tips[1]), (root[1], root[2], tips[1], tips[2])):
        rows = []
        for q in np.linspace(0, 1, pick(lod, 4, 3, 2)):
            r = []
            for u in np.linspace(0, 1, pick(lod, 5, 3, 1) + 1):
                e = c + (d - c) * u
                e = e + (o - e) * .34 * np.sin(np.pi * u)  # scallop between the claws
                r.append(a + (b - a) * u + (e - a - (b - a) * u) * q + V3(0, .035 * np.sin(np.pi * q * .8), 0))
            rows.append(r)
        ps.append(skin(strip(cloth(np.array(rows)[:, :: 1 if s == "r" else -1], "engraved", thick=.007, smooth=50)), shoulder(s)))
    for r, t in zip(root, tips):
        mid = (r + t) / 2 + V3(0, .045, 0)
        ps.append(sweep([r, mid, t, t + (t - mid) * .28 + V3(0, .012, 0)], [.012, .0115, .0075, .0008], pick(lod, 5, 4, 3), "bright", shoulder(s)))
    return ps


def dracula(lod, hands, sword):
    """The count: silver hair, crown of black thorns, wings of steel on the shoulders, coat of black damask lined with blood, high collar, cape cut like a bat's wing."""
    limb_, torso_, n = U.limb, firm(U.torso, lod), pick(lod, 18, 11, 7)
    ps = count_head(lod) + crown_of_thorns(lod) + hands
    ps += [torso_([(-.08, .018), (.2, .016), (.45, .017), (.72, .022), (.92, .016), (1.04, .004)], n, "damask", smooth=70), torso_([(.02, .023), (.30, .022), (.60, .028), (.90, .026)], pick(lod, 7, 5, 2), "tabard", arc=(-.44, .44), smooth=70),
           torso_([(.0, .026), (.12, .027), (.24, .024), (.34, .018)], pick(lod, 13, 8, 5), "engraved", arc=(-1.7, 1.7), smooth=55)]
    if lod < 2:
        ps += [torso_([(.02, .025), (.30, .026), (.60, .032), (.96, .028)], 3, "braid", arc=(a - .085, a + .085), smooth=70) for a in (-.50, .50)]
        for i in range(4):  # frogs of gold across the breast
            y, z = 1.17 + .062 * i, .166 + .010 * np.sin(i)
            ps += [sweep([(-.060, y + .012, z - .012), (-.022, y - .004, z + .002), (0, y, z + .005), (.022, y - .004, z + .002), (.060, y + .012, z - .012)], .0045, pick(lod, 4, 3), "bright", trunk), S.rigid(S.lathe([(0, -.008), (.010, 0), (0, .008)], pick(lod, 6, 4), "bright", center=(0, y, z + .008)), "spine_02" if i < 2 else "spine_03")]
        for i in range(pick(lod, 3, 2)):  # lace at the throat with a great ruby
            ps.append(S.rigid(cloth(np.array([[(x * (.034 + .010 * i), 1.450 - .040 * i, .112 + .020 * i + .008 * (-1) ** k) for k, x in enumerate(np.linspace(-1, 1, 7))], [(x * .020, 1.515 - .040 * i, .092 + .020 * i) for x in np.linspace(-1, 1, 7)]]), "white", smooth=40), "spine_03"))
        ps += [disc((0, 1.480, .134), [(.020, -.004), (.024, .002), (.016, .008)], lod, "bright", "spine_03"), gem((0, 1.480, .142), .0165, lod, "lining", "spine_03", .9)]
        ps.append(sweep([(.118 * x, 1.452 - .070 * (1 - x * x), .104 + .050 * (1 - x * x)) for x in np.linspace(-1, 1, pick(lod, 9, 5))], .0062, pick(lod, 5, 3), "bright", "spine_03"))
    ps += neck(lod, .052) + [S.rigid(S.lathe([(.090, 1.468), (.074, 1.500), (.062, 1.535), (.056, 1.552)], pick(lod, 14, 8, 5), "white", center=(0, 0, -.022), smooth=60), "neck_01")]
    ps += [ring(lod, .152, 1.005, .026, "braid", "pelvis", rz=.90), gem((0, 1.005, .112), .021, lod, "lining", "pelvis", .8, rz=.5), robe(lod, "black", 0, .03, .07, seed=81, r=(.120, .098), folds=.03)]
    ps.append(panel(lod, "tabard", 1.0, .07, .055, .085, .118, .185, .60))
    ps += coat(lod, "damask", .035, .42, r=(.150, .124), flare=.18, folds=.035, turns=8, back=.05)
    k = pick(lod, 14, 8, 5)  # shadow under the hem, he has no legs
    p = S.grid(np.array([[(q * .27 * np.sin(a), .10, q * .25 * np.cos(a) - .05) for a in np.arange(k) * 2 * np.pi / k] for q in (.02, 1)]), "black")
    ps.append({**p, "w": legs_follow(p["v"], .05, 1.03, .62)})
    # Collar: a tall fan with points on each side.
    r = []
    for t in np.linspace(0, 1, pick(lod, 5, 3, 2)):
        w = .118 + .105 * t ** 1.4
        r.append([(w * 1.06 * np.sin(a), 1.450 + t * (.275 + .055 * abs(np.cos((a - np.pi) * 2.2)) - .075 * (abs(a - np.pi) / 2.15) ** 4), w * .92 * np.cos(a) - .030 - .020 * t) for a in np.linspace(np.pi - 2.15, np.pi + 2.15, pick(lod, 25, 13, 7))])
    r = np.array(r)
    ps += [S.rigid(S.grid(r, "damask", closed=False, smooth=60, tile=(2, 1)), "spine_03"), S.rigid(S.grid((r * [.965, 1, .965] + [0, .001, -.001])[:, ::-1], "lining", closed=False, smooth=60), "spine_03")]
    if lod < 2:
        ps.append(sweep(np.vstack([r[:-1, 0], r[-1], r[-2::-1, -1]]), .0068, pick(lod, 5, 3), "bright", "spine_03"))
    for s in "lr":
        sg, m = 1 if s == "l" else -1, pick(lod, 11, 7, 4)
        ps += bat_pauldron(s, lod) + [elbow(s, lod, "damask", .062)]
        ps += [limb_("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.02, .030), (.06, .038), (.25, .026), (.6, .018), (1.03, .016)], m, "damask", s, smooth=65), limb_("lowerarm", "hand", ["lowerarm"], [(-.03, .016), (.5, .018), (.80, .024)], m, "damask", s, smooth=65),
               limb_("lowerarm", "hand", ["lowerarm"], [(.62, .032), (.72, .040), (.97, .068)], m, "lining", s, smooth=60, double=lod < 2)]
        if lod < 2:
            ps += [limb_("lowerarm", "hand", ["lowerarm"], [(q, o), (q + .035, o + .006), (q + .07, o + .004)], m, "braid", s, smooth=40) for q, o in ((.62, .036), (.91, .062))]
            ps.append(gem((sg * .118, 1.452, .098), .015, lod, "lining", "spine_03", .8))
    cape_ = great_cape(lod, top=(.205, .150), hem=(.50, .56), wide=(2.00, 1.55), y1=1.485, folds=5, hem_fn=lambda u: .20 * abs(np.cos(u * np.pi * 2.5)) ** .8, trim=("bright", .0070))
    return veil(ps + cape_, range(len(ps), len(ps) + len(cape_))) + [keep(S.place(sword, GR, "hand_r"))]
