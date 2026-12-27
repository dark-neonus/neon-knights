"""Parts of the dead, for all their units: bones (skeletons), black plate (armoured dead), rags, cloaks, chains, lights.
`K` (the Kit, with its level of detail) and `M` (regions of a man's body) are set once by body()."""
import numpy as np
from common import B as BIND, BONES
from common import U, S, B, HEAD as SKULL, IDX, BONES, atlas, trunk, sweep, spike, sculpt, ell, cap, join, carve, mirrored, keep, aim
import necropolis as N
from more import lit, burning
from .core import Kit, merge, move, facing, draped, unit
from .layout import head_faces
from .necropolis_names import LAYOUT
from .human_parts import Man, SIDES, HEAD

K = M = None
UP, FRONT = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))


def body():
    """The base body as a measure, and its hands, at three levels."""
    global K, M
    bind, prims = U.rig.bind, U.rig.base.prims()
    skin = max(prims, key=lambda p: len(p["v"]))
    pos, w = U.rig.reduce(skin, bind)
    f = skin["f"]
    K = Kit(LAYOUT, pos, f, w)
    t = pos[f]
    nr = np.zeros_like(pos)
    np.add.at(nr, f.ravel(), np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0))
    key, inv = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
    whole = np.zeros_like(key)
    np.add.at(whole, inv.ravel(), nr)
    nr = unit(whole[inv.ravel()])
    c = t.mean(1)
    hands = {}
    for s, sx in SIDES:
        q = {"v": pos + nr * .006, "f": f[c[:, 0] * sx > .69], "w": w, "uv": np.zeros(((c[:, 0] * sx > .69).sum(), 3, 2))}
        used, back = np.unique(q["f"], return_inverse=True)
        q = {**q, "v": q["v"][used], "w": w[used], "f": back.reshape(-1, 3), "tint": np.zeros(len(q["f"])), "smooth": 60}
        hands[s] = [(d["v"], d["f"], d["w"]) for d in (U.decimate(q, n) for n in (420, 120, 30))]
    M = Man(K, None, None, hands)
    return K, M


def both(fn, *a, **k):
    return [p for s, _ in SIDES for p in fn(s, *a, **k)]


def free(p, lift=0.0):
    """Moves away from the man: no baked shade."""
    return {**p, "free": True, "lift": lift}


def part(ps, name="head"):
    """Keeps its share of triangles far away."""
    return [{**p, "part": name} for p in ps]


def weapon(p, side="r"):
    return free(keep(S.place(p, U.GR if side == "r" else U.GL, "hand_" + side)), .2)


def shield(p, drop=0.0):
    return free(keep(U.on_forearm(p, drop)), .2)


# --- pieces of the old builders moved to the picture of the dead -------------------------------------------------------------
TILES = {"bone": "bone", "bark": "bone_d", "black": "black", "white": "wax", "steel": "iron", "darksteel": "iron", "leather": "leather",
         "wood": "wood", "gold": "bronze", "cloth": "cloth_t", "quarter": "rag", "hair": "black", "mail": "mail", "leaf": "corpse", "eye": "corpse"}


def kitted(p, **over):
    """A piece made with the race atlas, moved to the kit's picture tile by tile. Glow stays on the atlas."""
    names = TILES | over
    c = p["uv"].mean(1) * atlas.SIZE
    uv = p["uv"].copy()
    done = np.zeros(len(p["f"]), bool)
    for tile, (x, y, s) in atlas.RECT.items():
        hit = ~done & (c[:, 0] >= x) & (c[:, 0] <= x + s) & (c[:, 1] >= y) & (c[:, 1] <= y + s)
        if hit.any() and tile in names:
            uv[hit] = K.uv(names[tile], K.box_local(p["v"], p["f"][hit]))
            done |= hit
    return {**p, "uv": uv, "tint": np.where(p["tint"] > 1.5, p["tint"], 0)}


def old(ps, **over):
    return [kitted(p, **over) for p in ps]


def hero_head(ps):
    """Pieces of a head painted on the hero's sheet (heroes.py), moved to the cells of the kit that hold the same paint."""
    out = []
    for p in ps:
        c = p["uv"].mean(1) * atlas.SIZE
        uv, done = p["uv"].copy(), np.zeros(len(p["f"]), bool)
        for name, cell in (("face", "face_h"), ("flesh", "face_h"), ("locks", "hair_h")):
            x, y, w, h = atlas.PARTS[name]
            hit = ~done & (c[:, 0] >= x) & (c[:, 0] <= x + w) & (c[:, 1] >= y) & (c[:, 1] <= y + h)
            if hit.any():
                st = np.clip((p["uv"][hit] * atlas.SIZE - (x, y)) / (w, h), 0, 1)
                if name == "flesh":  # plain skin: a strip along the top of the face's own square
                    fx, fy, fw, fh = atlas.PARTS["face"]
                    st = (np.array((x, y)) - (fx, fy) + st * (w, h)) / (fw, fh)
                uv[hit] = K.fit_uv(cell, st)
                done |= hit
        rest = ~done
        if rest.any():
            uv[rest] = K.uv("hair_h", K.box_local(p["v"], p["f"][rest]))
        out.append({**p, "uv": uv, "tint": np.where(p["tint"] > 1.5, p["tint"], 0)})
    return out


# --- lights ------------------------------------------------------------------------------------------------------------------
def orb(c, r, w="Head", n=8):
    """A ghost light."""
    c = np.asarray(c, float)
    return free(S.rigid(S.lathe([(.001, -r), (r * .8, -r * .6), (r, 0), (r * .8, r * .6), (.001, r)], K.n(n, 6, 4), "glow", center=c), w), .7)


def flame(at, h, r, w="Head", shine=True):
    """Green tongues of fire."""
    at, ps = np.asarray(at, float), []
    for i in range(K.n(4, 3, 1)):
        a, k = i * 2.4, (1, .7, .82, .6)[i]
        d = np.array([np.sin(a), 0, np.cos(a)])
        path = [at, at + d * r * .9 + UP * h * .3 * k, at + d * r * .45 + UP * h * .65 * k, at - d * r * .1 + UP * h * k]
        q = sweep(path if K.lod < 2 else path[::3], [r * .6, r * .65, r * .35, .002][:4 if K.lod < 2 else 2], K.n(5, 4, 3), "glow", w)
        ps.append(free(burning(q) if shine else lit(q, .25), .7))
    return ps


# --- bones: skeletons --------------------------------------------------------------------------------------------------------
def skull_field(p):
    """Round cranium, brow, deep sockets, cheekbones, nose hole, upper jaw."""
    q = mirrored(p)
    d = join(.035, ell(q, (0, 1.745, -.022), (.096, .094, .112)), ell(q, (0, 1.672, .040), (.056, .048, .056)))
    d = join(.012, d, cap(q, (.030, 1.668, .078), (.078, 1.674, .042), .019, .013))  # cheekbone
    d = join(.010, d, cap(q, (.078, 1.674, .042), (.086, 1.686, -.02), .012, .010))  # its arch back to the ear
    d = join(.012, d, cap(q, (.0, 1.730, .086), (.064, 1.728, .064), .015))  # brow
    d = join(.008, d, cap(q, (0, 1.628, .068), (.034, 1.632, .052), .019))  # upper jaw
    d = carve(.008, d, ell(q, (.038, 1.695, .100), (.029, .027, .050)))  # sockets
    d = carve(.008, d, ell(q, (.094, 1.700, .040), (.022, .034, .034)))  # temple
    d = carve(.008, d, ell(q, (.064, 1.632, .060), (.022, .020, .040)))  # under the cheekbone
    return carve(.003, d, cap(q, (0, 1.668, .108), (.010, 1.650, .106), .007, .009))


def skull_tiles(c, n):
    q = np.abs(c[:, 0])
    eye = np.linalg.norm((np.c_[q, c[:, 1:]] - [.038, 1.695, .070]) / [.028, .027, .034], axis=1) < 1.0
    nose = (q < .014) & (c[:, 1] > 1.644) & (c[:, 1] < 1.674) & (c[:, 2] < .100) & (c[:, 2] > .07)
    return np.where(eye | nose, "black", "bone")


_cache = {}


def skull(eyes=True, k=1.2):
    """Head of a skeleton with jaw and teeth, k times life size so that it reads from afar."""
    lod = K.lod
    if ("skull", lod) not in _cache:
        ps = [sculpt(skull_field, (-.13, 1.56, -.16), (.13, 1.86, .15), .0055 if lod == 0 else .009, (1300, 300, 60)[lod], skull_tiles, "Head", smooth=60)]
        half = [(.070, 1.668, -.008), (.064, 1.606, .006), (.046, 1.578, .056), (.020, 1.570, .086), (0, 1.569, .090)]
        path = half + [(-x, y, z) for x, y, z in half[-2::-1]]
        ps.append(sweep(path if lod < 2 else path[::2], [.009, .013, .016, .018, .018, .018, .016, .013, .009] if lod < 2 else .016, (8, 5, 3)[lod], "bone", "Head", flat=.75))
        if lod < 2:
            for y0, y1, z in ((1.622, 1.603, .081), (1.584, 1.599, .085)):
                for i in range((8, 4)[lod]):
                    a = (i - ((8, 4)[lod] - 1) / 2) * (.0095, .019)[lod]
                    zz = z - 9 * a * a
                    ps.append(sweep([(a, y0, zz), (a, y1, zz)], [(.0048, .009)[lod], (.0036, .007)[lod]], 4, "white", "Head", smooth=30))
        _cache["skull", lod] = ps
    ps = list(_cache["skull", lod])
    if eyes:
        ps += [orb((s * .037, 1.695, .066), .0125 if lod < 2 else .018, n=8) for s in (-1, 1)]
    o = np.array((0, 1.57, -.015))
    return part([{**p, "v": o + (p["v"] - o) * k} for p in old(ps)])


def ribs(glow=True):
    """Spine, a cage of curved ribs from the spine round to the breastbone, collar bones and blades; a ghost light inside."""
    lod = K.lod
    ps = old(N.vertebrae(lod) + N.shoulders(lod))
    n = (7, 5, 3)[lod]
    bars = []
    for i in range(n):
        t = i / (n - 1)
        y = 1.465 - .235 * t
        rx = np.interp(t, (0, .2, .6, 1), (.098, .146, .156, .128))
        rz = np.interp(t, (0, .3, 1), (.080, .112, .100))
        short = i == n - 1  # the lowest pair stops at the side of the belly
        for s in (-1, 1):
            a = np.linspace(.12, 2.3 if short else np.pi - .12, (13, 7, 4)[lod])
            u = a / np.pi
            drop = .085 * np.sin(np.minimum(u * 1.25, 1) * np.pi / 2) ** 2 - .05 * np.clip((u - .72) / .28, 0, 1) * (.4 + t)  # down the side, up again to the breastbone
            path = [(s * max(rx * np.sin(q), .010), y + .02 - d, -.022 - rz * np.cos(q)) for q, d in zip(a, drop)]
            bars.append(sweep(path, np.interp(np.linspace(0, 1, len(a)), (0, .45, 1), (.011, .0135, .009)) * (1, 1.3, 1.8)[lod], (6, 3, 3)[lod], "bone", trunk, flat=.75, caps=lod == 0))
    bars.append(sweep([(0, 1.462, .050), (0, 1.41, .080), (0, 1.32, .096), (0, 1.245, .086), (0, 1.215, .072)], [.020, .025, .019, .013, .005], (8, 5, 3)[lod], "bone", trunk, flat=.45))
    ps += old(bars)
    g = lambda p: {**p, "w": trunk(p["v"])}
    if glow:
        ps.append(g(free(lit(orb((0, 1.30, -.015), .066, "spine_02", 12), .5), .6)))
        if lod < 2:
            ps += [g(p) for p in flame((0, 1.28, -.01), .20, .072, "spine_02", False)]
    else:  # a shrivelled core keeps the chest solid
        ps += old([sweep([(0, 1.19, -.045), (0, 1.30, -.04), (0, 1.43, -.045)], [.03, .065, .045], (8, 6, 4)[lod], "black", trunk)])
    return ps


def pelvis():
    """Two flared hip blades, sacrum and pubic arch."""
    lod = K.lod
    if lod == 2:
        return old(N.pelvis(2))

    def f(p):
        q = mirrored(p)
        d = join(.02, ell(q, (.098, 1.022, -.040), (.060, .072, .030)), cap(q, (.135, 1.062, -.028), (.070, .975, -.050), .018, .022))
        d = join(.015, d, ell(q, (0, .990, -.078), (.040, .070, .026)), cap(q, (.085, .975, -.040), (.092, .945, -.010), .032, .026))
        d = join(.012, d, cap(q, (.092, .945, -.010), (.014, .915, .040), .017, .019), cap(q, (.090, .940, -.020), (.030, .892, -.012), .014, .013))
        d = carve(.01, d, ell(q, (.092, .945, -.010), (.019, .019, .045)))
        d = carve(.008, d, ell(q, (.092, 1.030, -.035), (.032, .040, .028)))
        return d
    if ("pelvis", lod) not in _cache:
        _cache["pelvis", lod] = [sculpt(f, (-.19, .86, -.13), (.19, 1.12, .08), .0065, (620, 160)[lod], "bone", "pelvis", smooth=60)]
    return old(_cache["pelvis", lod])


def skeleton(glow=True, head=True, chest=True, upper="lr", thighs="lr", shins="lr", feet="lr", hands="lr", fore="lr"):
    lod = K.lod
    ps = skull() if head else []
    ps += ribs(glow) if chest else []
    ps += pelvis()
    raw = []
    for s in "lr":
        raw += N.arm(s, lod, s in fore) if s in upper else []
        raw += N.hand(s, lod) if s in hands else []
        raw += N.leg(s, lod, s in thighs, s in shins) if s in thighs or s in shins else []
        raw += N.foot(s, lod) if s in feet else []
    ps += old(raw)
    if lod < 2:  # darker knuckles of the joints
        for s in "lr":
            for b, r, has in (("upperarm", .030, upper), ("lowerarm", .028, fore), ("hand", .019, hands), ("calf", .034, thighs), ("foot", .026, shins)):
                if s in has:
                    ps.append(S.rigid(S.lathe([(.001, -r), (r * .85, -r * .5), (r, 0), (r * .85, r * .5), (.001, r)], K.n(7, 5), "bark", center=B[b + "_" + s]), ("thigh" if b == "calf" else "upperarm" if b == "lowerarm" else b) + "_" + s))
                    ps[-1] = kitted(ps[-1])
    return ps


# --- cloth -------------------------------------------------------------------------------------------------------------------
def creased(p, cols, mat="cloth_d"):
    """Every third fold of a cloth of that many columns lies in shadow: cloth is not one flat colour."""
    if cols < 4:
        return p
    hit = (np.arange(len(p["f"])) // 2) % (cols - 1) % 3 == 1
    uv = p["uv"].copy()
    uv[hit] = K.uv(mat, K.box_local(p["v"], p["f"][hit]))
    return {**p, "uv": uv}


def panel(a0, a1, y1, y0, r0, r1, mat="cloth_t", tear=.07, seed=1, w=None, most=.75, z=-.025, folds=.014):
    """A torn rag hanging from the waist between the angles a0 and a1 (0 is the front)."""
    rng = np.random.default_rng(seed)
    nx = max(2, int((a1 - a0) * K.n(9, 4, 1.5)) + 1)
    a = np.linspace(a0, a1, nx)
    rows = []
    for t in K.n((0, .25, .48, .70, 1), (0, .6, 1), (0, 1)):
        rx, rz = r0[0] + (r1[0] - r0[0]) * t ** .7, r0[1] + (r1[1] - r0[1]) * t ** .7
        wave = folds * t * np.where(np.arange(nx) % 2, 1, -1)
        y = np.full(nx, y1 + (y0 - y1) * t)
        if t == 1:
            y -= tear * np.where(np.arange(nx) % 2, rng.uniform(.3, 1.4, nx), rng.uniform(-.6, .1, nx))
        rows.append(np.stack([np.sin(a) * (rx + wave), y, np.cos(a) * (rz + wave) + z], 1))
    if mat == "cloth_t" and K.lod < 2:  # the torn hem is darker and dirty
        p = merge([creased(K.cloth(rows[:-1], mat, out=None), nx), K.cloth(rows[-2:], "cloth_d", out=None)])
    else:
        p = K.cloth(rows, mat, out=None)
    return p if w else draped(p, y0, 1.03, most)


def thigh_cloth(y0=.62, mat="cloth_t", seed=3, top=1.02, r=(.088, .112)):
    """A torn cloth wrapped round each thigh that moves with it: no bare bone comes through the skirt."""
    rng, ps = np.random.default_rng(seed), []
    for s, q in SIDES:
        hip, knee = BIND["thigh_" + s], BIND["calf_" + s]
        n = K.n(13, 9, 6)
        a = np.linspace(0, 2 * np.pi, n)
        rows = []
        for t in K.n((0, .3, .6, .84, 1), (0, .5, 1), (0, 1)):
            y = top + (y0 - top) * t
            c = hip + (knee - hip) * (hip[1] - y) / (hip[1] - knee[1])
            rr = r[0] + (r[1] - r[0]) * t + np.where(np.arange(n) % 2, .006, -.004) * t
            ys = np.full(n, y)
            if t == 1:
                ys -= .07 * np.where(np.arange(n) % 2, rng.uniform(.3, 1.4, n), rng.uniform(-.5, .2, n))
                ys[-1] = ys[0]
            rows.append(np.stack([c[0] + np.sin(a) * rr, ys, c[2] + np.cos(a) * rr * 1.1], 1))
        p = merge([creased(K.cloth(rows[:-1], mat, out=None), n), K.cloth(rows[-2:], "cloth_d", out=None)]) if K.lod < 2 else K.cloth(rows, mat, out=None)
        w = np.zeros((len(p["v"]), len(BONES)))
        h = np.clip((p["v"][:, 1] - (hip[1] - .12)) / .22, 0, .75)
        w[:, IDX["pelvis"]] = h
        w[:, IDX["thigh_" + s]] = 1 - h
        ps.append(free({**p, "w": w}, .3))
    return ps


def rags(y0=.62, mat="cloth_t", seed=1, r0=(.155, .115), r1=(.19, .16), arcs=((-.75, .62), (1.0, 2.1), (2.3, 3.95), (4.3, 5.2)), y1=1.02):
    return [panel(a0, a1, y1, y0 - .05 * (i % 2), r0, r1, mat, seed=seed + i) for i, (a0, a1) in enumerate(arcs)]


def cord(y=1.01, rx=.15, rz=.11, r=.014, mat="leather", w="pelvis"):
    a = np.linspace(0, 2 * np.pi, K.n(19, 11, 7))
    return [K.tube(np.stack([np.sin(a) * rx, np.full(len(a), y), np.cos(a) * rz - .025], 1), r, mat, K.n(6, 4, 3), w=w, caps=(False, False))]


def capelet(mat="cloth_t", y0=1.37, r=.22, tear=.05, seed=4, y1=1.53, lift=.0):
    """Torn mantle round the neck and over the shoulders."""
    rng = np.random.default_rng(seed)
    n = K.n(24, 13, 7)
    a = np.arange(n) * 2 * np.pi / n
    rows = []
    for t in K.n((0, .35, .7, 1), (0, .5, 1), (0, 1)):
        rx, rz = .075 + (r - .075) * t ** .6, .075 + (r * .74 - .075) * t ** .7
        wave = 1 + .06 * t * np.where(np.arange(n) % 2, 1, -1)
        y = np.full(n, y1 + (y0 - y1) * t ** 1.5) + lift
        if t == 1:
            y -= tear * np.where(np.arange(n) % 2, rng.uniform(.3, 1.3, n), rng.uniform(-.4, 0, n))
        rows.append(np.stack([np.sin(a) * rx * wave, y, np.cos(a) * rz * wave - .03], 1))
    w = K.weights(np.concatenate(rows), "spine_03")
    p = K.grid(rows, mat, w=w, smooth=60)
    inner = {**p, "v": p["v"] - (0, .006, 0), "f": p["f"][:, ::-1], "uv": p["uv"][:, ::-1]}
    return [merge([p, inner])]


def cloak(mat="cloth_t", lining="rag", y0=.20, top=.20, wide=.38, z0=-.20, z1=-.36, tear=.22, seed=2, y1=1.48, x=(-1, 1), curl=.45, folds=.035, hem=None):
    """Long torn cloak from the shoulders."""
    rng = np.random.default_rng(seed)
    ny, nx = K.n(9, 5, 3), max(3, int(round(K.n(19, 9, 5) * (x[1] - x[0]) / 2)))
    rows = []
    for i in range(ny):
        t = i / (ny - 1)
        hw, z = top + (wide - top) * t ** .7, z0 + (z1 - z0) * t ** .8
        row = []
        for j, a in enumerate(np.linspace(*x, nx)):
            y = y1 + (y0 - y1) * t + (.04 * (1 - a * a) if i == 0 else 0)
            if i == ny - 1:
                y -= tear * (rng.uniform(.2, .9) if j % 2 else rng.uniform(-.5, 0))
            row.append((a * hw, y, z + curl * hw * a * a * (1 - .4 * t) + folds * (.25 + t) * np.sin(a * 11 + 1.3)))
        rows.append(row[::-1])
    if mat == "cloth_t" and lining and K.lod < 2:  # folds in shadow, and a dirty hem of uneven height
        a = np.array(rows)
        k = rng.uniform(.25, .8, (nx, 1))
        mid = a[-2] * k + a[-1] * (1 - k)
        up = np.concatenate([a[:-1], mid[None]])
        p = merge([creased(K.cloth(up, mat, lining, out=(0, 0, -1)), nx), K.cloth(np.stack([mid, a[-1]]), "cloth_d", "cloth_d", out=(0, 0, -1))])
    else:
        p = K.cloth(rows, mat, lining, out=(0, 0, -1))
    w = draped(p, y0, .98, .5)["w"]
    high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
    w = w * (1 - high)
    w[:, IDX["spine_03"]] += high[:, 0]
    ps = [free({**p, "w": w}, .3)]
    if K.lod == 0 and hem:
        edge = np.array(rows)
        band = K.hem(edge[-1], edge[-2], hem, (0, 0, -1), .05)
        ps.append(free({**band, "w": draped(band, y0, .98, .5)["w"]}, .5))
    return ps


# --- iron --------------------------------------------------------------------------------------------------------------------
def chain(path, r, w, mat="iron"):
    """Links turned by turns along a path; far away a plain rod."""
    path = np.asarray(path, float)
    if K.lod:
        return [K.tube(path, r * .7, mat, 3, w=w, caps=(False, False))]
    d = np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    n = max(2, int(d[-1] / (r * 3.0)) + 1)
    fine = np.stack([np.interp(np.linspace(0, d[-1], n + 1), d, path[:, j]) for j in range(3)], 1)
    ps = []
    for i in range(n):
        v = fine[i + 1] - fine[i]
        ps.append(K.tube([fine[i] - v * .15, fine[i] + v * .5, fine[i + 1] + v * .15], [r * .5, r, r * .5], mat, 4, w=w, up=(0, 0, 1) if i % 2 else (1, 0, 0), flat=.45, caps=(False, False)))
    return ps


def thorn(a, b, r, w, mat="iron", n=5):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return K.tube([a, a + (b - a) * .45, b], [r, r * .55, .001], mat, K.n(n, 4, 3), w=w, smooth=30, caps=(True, False))


def pauldron(s, size=1.1, lames=3, spikes=3, mat="plate", trim="silver", long=.085):
    """Black shoulder of overlapping lames with a bright edge and a crest of thorns."""
    q = dict(SIDES)[s]
    ps = M.pauldron(s, mat, size, lames, trim)
    for i in range(spikes if K.lod < 2 else 1):
        a = (i - (spikes - 1) / 2) * .55 if K.lod < 2 else 0
        o = np.array((q * (.205 + .018 * (i % 2)), 1.452 + .112 * size * np.cos(a), -.062 + .118 * size * np.sin(a)))
        ps.append(thorn(o, o + np.array((q * .35, np.cos(a), np.sin(a) * .6)) * long, .022, "clavicle_" + s, trim))
    return ps


def plate_legs(mat="plate", trim="silver", heavy=0.0):
    ps = []
    for s, _ in SIDES:
        ps += M.legging(s, "mail" if K.lod < 2 else mat, .12, .99, .006)
        ps += M.legging(s, mat, .57, .93, 0, rows=[(.57, .020 + heavy), (.62, .028 + heavy), (.80, .028 + heavy), (.93, .018 + heavy)], ridge=.012)
        ps += M.sabaton(s, mat, .51, .022 + heavy, .09)
        ps += M.cop(s, "knee", mat, .068 + heavy, trim)
        if K.lod == 0:
            ps += M.legging(s, trim, .585, .605, .032 + heavy) + M.legging(s, trim, .455, .475, .030 + heavy)
    return ps


def plate_arms(mat="plate", trim="silver", heavy=0.0):
    ps = []
    for s, _ in SIDES:
        ps += M.sleeve(s, "mail" if K.lod < 2 else mat, .15, .70, .006)
        ps += M.sleeve(s, mat, .25, .43, 0, rows=[(.25, .018 + heavy), (.31, .024 + heavy), (.43, .018 + heavy)])
        ps += M.sleeve(s, mat, .50, .69, 0, rows=[(.50, .022 + heavy), (.56, .027 + heavy), (.66, .018 + heavy), (.69, .026 + heavy)])
        ps += M.cop(s, "elbow", mat, .060 + heavy) + M.hands(s, mat)
        if K.lod == 0:
            ps += M.sleeve(s, trim, .675, .695, .032 + heavy)
    return ps


def cuirass(mat="plate", th=.028, trim="silver", keel=.02, top=1.50):
    """Breastplate with a keel, waist lames and a belt."""
    ps = M.torso(mat, 0, rows=[(1.13, th - .004), (1.20, th), (1.33, th + .012), (1.43, th + .008), (top, th - .008)], ridge=keel)
    ps += M.torso(mat, 0, rows=[(.95, th + .020), (1.0, th + .004), (1.005, th + .018), (1.055, th), (1.06, th + .014), (1.125, th - .006)], ridge=.006)
    ps += M.belt(1.04, th + .022, "leather", .045, trim)
    if K.lod == 0:
        ps += M.torso(trim, 0, rows=[(1.118, th + .004), (1.134, th + .006)])
    return ps


def tassets(mat="plate", trim="silver", th=.0, n=3):
    """Hanging pointed plates over the front of the hips and thighs."""
    ps = []
    for s, q in SIDES:
        rows = []
        for i in range(K.n(n, 2, 2)):
            y, out = .99 - .085 * i * (n / K.n(n, 2, 2)), .17 + .009 * i + th
            for dy, d in ((0, 0), (-.09, .018)):
                a = np.linspace(.14, 1.2, K.n(7, 4, 3))
                rows.append(np.stack([q * np.sin(a) * (out + .03), y + dy + (.05 if dy else 0) * (a - .67) ** 2, np.cos(a) * (out - .01 + d) - .025], 1)[::q])
        ps.append(draped(K.cloth(rows, mat, out=None, smooth=30), .6, 1.0, .85))
        if K.lod == 0:
            ps.append(draped(K.tube(rows[-1], .007, trim, 4, caps=(False, False), w="pelvis"), .6, 1.0, .85))
    return ps


def round_outline(r, n=20):
    a = np.arange(n) * 2 * np.pi / n
    return np.c_[np.sin(a) * r, np.cos(a) * r]


def bone_tube(path, radii, mat="bone", w="hand_r", n=7, **k):
    return K.tube(path, radii, mat, K.n(n, 5, 3), w=w, **k)


def blade(length, width, guard=.22, handle=.22, mat="silver", notch=.0, seed=3, trim="iron"):
    """Grip at the origin, blade up +y, its width along z; notch: teeth bitten out of the edges."""
    rng = np.random.default_rng(seed)
    h, n = handle / 2, K.n(11, 6, 3)
    rows = []
    for i in range(n):
        t = i / (n - 1)
        k = 1 - .28 * t
        a, b = (width * k * (1 - notch * rng.random() * (i % 2)) for _ in range(2))
        y = h + .02 + length * .9 * t
        rows.append([(.011, y, 0), (0, y, a), (-.011, y, 0), (0, y, -b)])
    y = h + .02 + length
    rows.append([(.001, y, 0), (0, y, .002), (-.001, y, 0), (0, y, -.002)])
    ps = [K.grid(rows, mat, w="hand_r", smooth=20)]
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(K.grid([[(q * .012, yy, -.010), (q * .012, yy, .010)] for yy in (h + .06, h + length * .6)], trim, closed=False, w="hand_r", out=(q, 0, 0)))
    ps.append(K.tube([(0, h + .03, -guard / 2), (0, h + .008, -guard * .2), (0, h + .008, guard * .2), (0, h + .03, guard / 2)], [.008, .022, .022, .008], trim, K.n(6, 4, 3), w="hand_r", up=(1, 0, 0)))
    ps.append(K.tube([(0, -h, 0), (0, 0, 0), (0, h, 0)], [.015, .018, .015], "leather", K.n(7, 5, 3), w="hand_r"))
    ps.append(K.ball((0, -h - .02, 0), .028, .032, .028, trim, K.n(8, 5, 4), 4, w="hand_r"))
    return merge(ps)


def feather(at, down, out, length, width, mat="feather", w="spine_03"):
    """A broad pointed feather hanging from `at` along `down`, its face towards `out`."""
    d, o = unit(np.asarray(down, float)), unit(np.asarray(out, float))
    side = unit(np.cross(d, o))
    at = np.asarray(at, float)
    rows = [[at + d * length * t - side * width * s + o * .012 * np.sin(np.pi * t), at + d * length * t + o * (.016 + .014 * np.sin(np.pi * t)), at + d * length * t + side * width * s + o * .012 * np.sin(np.pi * t)]
            for t, s in ((0, .25), (.5, .55), (1.0, .02))]
    return K.cloth(rows if K.lod < 2 else [rows[0], rows[-1]], mat, out=o, w=w, smooth=40, gap=.003)


def helm(profile, mat, rz=1.12, c=(0, 0, 0), **kw):
    if K.lod == 2 and len(profile) > 3:
        profile = [profile[0], profile[len(profile) // 2], profile[-1]]
    kw.setdefault("caps", (True, False))
    return [K.revolve(profile, HEAD + c, mat, K.n(16, 10, 6), rz=rz, **kw)]


def ring(mat, r, y, t=.008, rz=1.12, w="Head", c=HEAD):
    a = np.linspace(0, 2 * np.pi, K.n(21, 11, 7))
    return K.tube(c + np.stack([np.sin(a) * r, np.full(len(a), y), np.cos(a) * r * rz], 1), t, mat, K.n(6, 4, 3), w=w, caps=(False, False))
