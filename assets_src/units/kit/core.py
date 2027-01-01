"""Shells of the body, cloth and clean shapes with even texture density. Knows no people: it gets a Kit with a body and a picture.
A piece is the dict of shapes.py (v, f, uv, w, tint, smooth). Body frame: y up, +z front, +x the left side, T pose."""
import numpy as np
from common import U, S, IDX, BONES, legs_follow, shrink
from .layout import CELL, DENSITY, STRIP_W

AXES = {"x": (np.array((0, 0, 1.0)), np.array((0, 1.0, 0))), "y": (np.array((0, 0, 1.0)), np.array((1.0, 0, 0))), "z": (np.array((0, 1.0, 0)), np.array((1.0, 0, 0)))}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Kit:
    def __init__(self, layout, pos, tri, weight):
        """The body in the bind pose: vertices, triangles, weights on the 23 bones."""
        self.L, self.pos, self.tri, self.weight = layout, pos, tri, weight
        self.lod, self.count = 0, 0

    def n(self, *a):
        return a[min(self.lod, len(a) - 1)]

    # --- places on the picture -----------------------------------------------------------------------------------------
    def uv(self, mat, local):
        """local: (faces, 3, 2) in metres, y down. One density everywhere; only a piece too large for its cell shrinks."""
        x, y, w, h = self.L.rect[mat]
        W, H = self.L.size
        q = np.array(local, float)
        if mat in self.L.strips:
            k = h / max(np.ptp(q[..., 1]), 1e-6)  # the band fills the hem in its height
            q[..., 1] = (q[..., 1] - q[..., 1].min()) * k
            u = q[..., 0] * k
            u -= np.floor(u.min(1, keepdims=True) / STRIP_W) * STRIP_W
            u -= np.maximum(u.max(1, keepdims=True) - STRIP_W, 0)
            q[..., 0] = np.clip(u, 0, STRIP_W)
        else:
            q = (q - q.reshape(-1, 2).min(0)) * DENSITY
            q *= min(1.0, (w - 12) / max(q.reshape(-1, 2).max(0).max(), 1e-6))
            self.count += 1
            free = np.maximum(np.array((w - 12, h - 12)) - q.reshape(-1, 2).max(0), 0)
            q += 6 + free * (np.array((self.count * .37, self.count * .61)) % 1)
        out = (q + (x, y)) / (W, H)
        out[..., 1] = 1 + 2 * out[..., 1]  # below the atlas, see soldier.gdshader
        return out

    def fit_uv(self, mat, st):
        """st: (faces, 3, 2) from 0 to 1 across the whole cell (emblems), t down."""
        x, y, w, h = self.L.rect[mat]
        W, H = self.L.size
        out = (np.clip(st, 0, 1) * (w - 8, h - 8) + (x + 4, y + 4)) / (W, H)
        out[..., 1] = 1 + 2 * out[..., 1]
        return out

    def piece(self, v, f, mat, local=None, st=None, w="spine_02", tint=0.0, smooth=50):
        v, f = np.asarray(v, float), np.asarray(f, int)
        if local is None and st is None:
            local = self.box_local(v, f)
        uv = self.fit_uv(mat, st) if st is not None else self.uv(mat, local)
        return {"v": v, "f": f, "uv": uv, "w": self.weights(v, w), "tint": np.full(len(f), float(tint)), "smooth": smooth}

    def box_local(self, v, f):
        """Flat projection of every face along its main axis, in metres."""
        t = v[f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ax = np.abs(n).argmax(1)
        out = np.empty((len(f), 3, 2))
        for a, (i, j) in enumerate(((2, 1), (0, 2), (0, 1))):
            out[ax == a] = t[ax == a][:, :, [i, j]] * (1, -1)
        return out

    # --- weights ---------------------------------------------------------------------------------------------------------
    def weights(self, v, w):
        """w: bone name, "body" (from the skin nearby), an array, or a function of the points."""
        if callable(w):
            return w(v)
        if not isinstance(w, str):
            return w
        out = np.zeros((len(v), len(BONES)))
        if w != "body":
            out[:, IDX[w]] = 1
            return out
        for i in range(0, len(v), 256):
            d = ((v[i:i + 256, None] - self.pos[None]) ** 2).sum(2)
            near = np.argpartition(d, 8, 1)[:, :8]
            k = 1 / (np.take_along_axis(d, near, 1) + 4e-4)
            out[i:i + 256] = (self.weight[near] * k[..., None]).sum(1) / k.sum(1)[:, None]
        return out

    # --- the body as a measure --------------------------------------------------------------------------------------------
    def select(self, mask):
        """mask(centres) -> the triangles that count."""
        return self.pos[self.tri[mask(self.pos[self.tri].mean(1))]]

    def radius(self, tris, c, dirs):
        """How far from c the skin lies in every direction (0: nothing there)."""
        a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
        out = np.zeros(len(dirs))
        s = c - a
        q = np.cross(s, e1)
        for i, d in enumerate(dirs):
            p = np.cross(d, e2)
            det = (e1 * p).sum(1)
            ok = np.abs(det) > 1e-12
            inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            u, v = (s * p).sum(1) * inv, (q @ d) * inv
            t = (e2 * q).sum(1) * inv
            hit = ok & (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (t > 0)
            if hit.any():
                out[i] = t[hit].max()
        return out

    def rings(self, tris, axis, centre, stations, n, arc=None, round_=0.0):
        """Points and radii: for every station t a ring about centre(t) across the axis. Angle 0 is front (top along z)."""
        e1, e2 = AXES[axis]
        a = np.arange(n) * 2 * np.pi / n if arc is None else np.linspace(*arc, n)
        dirs = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
        cs = np.array([centre(t) for t in stations], float)
        r = np.array([self.radius(tris, c, dirs) for c in cs])
        for row in r:
            good = row > 0
            if good.any() and not good.all():
                row[~good] = np.interp(np.flatnonzero(~good), np.flatnonzero(good), row[good])
        for i in np.flatnonzero(~r.any(1)):
            r[i] = r[np.flatnonzero(r.any(1))[np.abs(np.flatnonzero(r.any(1)) - i).argmin()]]
        closed = arc is None
        for _ in range(2):  # calm the muscles, the big forms stay
            side = (np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 2 if closed else np.concatenate([r[:, :1], (r[:, 2:] + r[:, :-2]) / 2, r[:, -1:]], 1)
            r = r * .5 + side * .5
        if round_:
            r = r * (1 - round_) + r.mean(1, keepdims=True) * round_
        return cs, dirs, r

    def shell(self, tris, axis, centre, stations, mat, n=14, arc=None, round_=0.0, lip=.006, ends=(True, True), w="body", tint=0.0, smooth=68, ridge=0.0):
        """Armour or clothes over the body: stations (t, thickness) along the axis; a step of thickness makes a lame.
        The ends roll inwards to the skin, so no gap shows. ridge: a keel down the front."""
        if self.lod == 2:
            ends = (False, False)
        ts = [s[0] for s in stations]
        th = np.array([s[1] for s in stations], float)[:, None]
        cs, dirs, r = self.rings(tris, axis, centre, ts, n, arc, round_)
        a = np.arctan2(dirs @ AXES[axis][1], dirs @ AXES[axis][0])
        r = r + th + ridge * np.maximum(np.cos(a), 0) ** 12
        rows = cs[:, None] + r[..., None] * dirs[None]
        for end, on in zip((0, -1), ends):
            if on:
                roll = cs[end] + np.maximum(r[end] - th[end, 0] * .8 - lip, .004)[:, None] * dirs
                rows = np.concatenate([roll[None], rows] if end == 0 else [rows, roll[None]])
        return self.grid(rows, mat, closed=arc is None, w=w, tint=tint, smooth=smooth, out=("axis", rows.mean(1)))

    # --- plain shapes ------------------------------------------------------------------------------------------------------
    def grid(self, rows, mat, closed=True, w="body", tint=0.0, smooth=68, out=None, caps=(False, False), fit=False):
        """Skin over rows of points, unrolled by the lengths along it. out: which way is outside: ("axis", centres of the rows),
        a direction, a point to look away from; by default the middle of each row."""
        rows = np.asarray(rows, float)
        r, s = rows.shape[:2]
        v = rows.reshape(-1, 3)
        wrap = np.concatenate([rows, rows[:, :1]], 1) if closed else rows
        m = wrap.shape[1]
        u = np.concatenate([np.zeros((r, 1)), np.linalg.norm(np.diff(wrap, axis=1), axis=2).cumsum(1)], 1)
        u -= u[:, -1:] / 2  # every row centred: a neck does not drag the chest's texture sideways
        d = np.concatenate([[0], np.linalg.norm(np.diff(wrap, axis=0), axis=2).mean(1).cumsum()])
        f, local = [], []
        for i in range(r - 1):
            for k in range(m - 1):
                q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
                for tri in ((0, 1, 2), (0, 2, 3)):
                    f.append([q[j][0] * s + q[j][1] % s for j in tri])
                    local.append([(k_ / (m - 1), i_ / (r - 1)) if fit else (u[i_, k_], d[i_]) for i_, k_ in (q[j] for j in tri)])
        f, local = np.array(f), np.array(local)
        for end, on in zip((0, r - 1), caps):
            if on:
                c = len(v)
                v = np.vstack([v, rows[end].mean(0)])
                e1 = unit(rows[end][0] - v[c])
                nrm = unit(np.cross(rows[end][0] - v[c], rows[end][s // 4] - v[c]))
                e2 = np.cross(nrm, e1)
                for k in range(s if closed else s - 1):
                    a, b = end * s + k, end * s + (k + 1) % s
                    tri = (b, a, c) if end == 0 else (a, b, c)
                    f = np.vstack([f, tri])
                    local = np.concatenate([local, [[((v[j] - v[c]) @ e1, (v[j] - v[c]) @ e2) for j in tri]]])
        # turn the faces outwards
        t = v[f]
        nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        side = (r - 1) * (m - 1) * 2
        if out is None:
            to = t[:side].mean(1) - rows.mean(1)[f[:side, 0] // s]
        elif isinstance(out, tuple) and isinstance(out[0], str):
            to = t[:side].mean(1) - out[1][f[:side, 0] // s]
        else:
            out = np.asarray(out, float)
            to = np.broadcast_to(out, (side, 3))
        if (nn[:side] * to).sum() < 0:
            f, local = f[:, ::-1], local[:, ::-1]
        return self.piece(v, f, mat, None if fit else local, local if fit else None, w, tint, smooth)

    def ring(self, c, rx, rz, n, y=0.0, a0=0.0, a1=2 * np.pi):
        a = np.arange(n) * (a1 - a0) / n + a0 if a1 - a0 >= 6.28 else np.linspace(a0, a1, n)
        return np.stack([np.sin(a) * rx, np.full(n, y), np.cos(a) * rz], 1) + c

    def revolve(self, profile, c, mat, n=14, rz=1.0, arc=(0, 2 * np.pi), w="Head", smooth=62, **k):
        """profile: (radius, height) from top to bottom or back; c the centre."""
        full = arc[1] - arc[0] >= 6.28
        rows = [self.ring(c, max(r, 1e-4), max(r, 1e-4) * rz, n, y, *arc) for r, y in profile]
        return self.grid(rows, mat, closed=full, w=w, smooth=smooth, out=("axis", np.array([c + np.array((0, y, 0)) for _, y in profile])), **k)

    def tube(self, path, radii, mat, n=6, w="spine_03", flat=1.0, up=(0, 0, 1), tint=0.0, smooth=55, caps=(True, True)):
        path = np.asarray(path, float)
        radii = np.broadcast_to(radii, len(path))
        rows = []
        for i, (p, r) in enumerate(zip(path, radii)):
            d = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            x = unit(np.cross(d, up))
            if not np.abs(x).any():
                x = np.array((1.0, 0, 0))
            y = np.cross(x, d)
            a = np.arange(n) * 2 * np.pi / n
            rows.append(p + r * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y * flat))
        return self.grid(rows, mat, w=w, tint=tint, smooth=smooth, out=("axis", path), caps=caps)

    def ball(self, c, rx, ry, rz, mat, n=10, rows=6, w="spine_03", smooth=60, **k):
        lat = np.linspace(.04, np.pi - .04, rows)
        return self.revolve([(np.sin(a) * rx, np.cos(a) * ry) for a in lat], np.asarray(c, float), mat, n, rz / rx, w=w, smooth=smooth, caps=(True, True), **k)

    def plate(self, outline, mat, thick=.012, bulge=0.0, curve=0.0, w="spine_03", emblem=None, rim=None, back=None, smooth=35):
        """A shape cut from the outline (x, y), facing +z. emblem: cell that covers the whole face. curve: bent around the y axis.
        rim: material of a raised edge."""
        o = np.asarray(outline, float)
        n = len(o)
        lo, size = o.min(0), np.ptp(o, axis=0)
        mid = (lo + size / 2)
        def lay(k, z):
            p = mid + (o - mid) * k
            return np.c_[p, z - curve * (p[:, 0] - mid[0]) ** 2]
        loops = [(1.0, 0), (.62, bulge * .75), (.25, bulge)] if self.lod < 2 else [(1.0, 0)]

        def face(rows, mat_, flip, fit):
            v = np.concatenate(rows + [np.array([[*mid, rows[-1][:, 2].max()]])])
            f = []
            for i in range(len(rows) - 1):
                for k in range(n):
                    a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k
                    f += [(a, b, c), (a, c, d)]
            f += [((len(rows) - 1) * n + k, (len(rows) - 1) * n + (k + 1) % n, len(v) - 1) for k in range(n)]
            f = np.array(f)
            t = v[f]
            if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2].sum() < 0) != flip:
                f = f[:, ::-1]
            st = np.stack([(v[:, 0] - mid[0]) / size.max() + .5, .5 - (v[:, 1] - mid[1]) / size.max()], 1)[f] if fit else None
            return self.piece(v, f, mat_, None if fit else (v[:, :2] * (1, -1))[f], st, w, 0, smooth)
        front = face([lay(k, z) for k, z in loops], emblem or mat, False, emblem is not None)
        rear = face([lay(k, z - thick) for k, z in loops], back or mat, True, False)
        edge = self.grid([lay(1, 0), lay(1, -thick)], rim or mat, w=w, out=("axis", np.array([(*mid, 0), (*mid, -thick)])), smooth=30)
        ps = [front, rear, edge] if self.lod < 2 else [front, rear]
        if rim and self.lod < 2:
            band = [lay(1.04, -thick * .5), lay(1.02, .012), lay(.9, .010), lay(.87, .0)]
            band = [b + (0, 0, bulge * q) for b, q in zip(band, (0, 0, .22, .3))]
            ps.append(self.grid(band, rim, w=w, out=(0, 0, 1), smooth=40))
        return merge(ps)

    def hem(self, edge, inner, mat, away, height=.04, closed=False, w="body"):
        """A band along the free edge of a cloth or plate, lying just over it. inner: the row before the edge."""
        edge, inner = np.asarray(edge, float), np.asarray(inner, float)
        away = np.broadcast_to(np.asarray(away, float), edge.shape)
        lift = unit(away) * .005
        up = unit(inner - edge) * height
        return self.grid([edge + up + lift, edge + up * .02 + lift], mat, closed=closed, w=w, smooth=60, out=away[0] if not closed else None)

    def cloth(self, rows, mat, lining=None, out=(0, 0, 1), w="body", tint=0.0, smooth=65, gap=.006, fit=False):
        """An open or closed sheet seen from both sides: rows from top to hem."""
        rows = np.asarray(rows, float)
        away = out if not isinstance(out, str) else None
        a = self.grid(rows, mat, closed=False, w=w, tint=tint, smooth=smooth, out=away, fit=fit)
        t = a["v"][a["f"]]
        nn = np.zeros_like(a["v"])
        np.add.at(nn, a["f"].ravel(), np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0))
        b = self.piece(a["v"] - unit(nn) * gap, a["f"][:, ::-1], lining or mat, None if lining is None else self.box_local(a["v"], a["f"][:, ::-1]),
                       None, a["w"], tint, smooth) if lining else {**a, "v": a["v"] - unit(nn) * gap, "f": a["f"][:, ::-1], "uv": a["uv"][:, ::-1]}
        return merge([a, b])


def bowstring(a, b, r=.0035):
    """The string of a bow from tip to tip, on the left hand. Its middle is marked (a trace of the right hand in its
    weights): soldier.gdshader takes it into the drawing hand while that hand is behind the bow."""
    a, b = np.array(a, float), np.array(b, float)
    d = unit(b - a)
    x = unit(np.cross(d, (0, 0, 1.0)))
    z, t = np.cross(x, d), np.arange(3) * 2 * np.pi / 3
    p = S.place(S.grid([[c + r * (np.sin(q) * x + np.cos(q) * z) for q in t] for c in (a, (a + b) / 2, b)], "white", smooth=60), U.GL, "hand_l")
    p["w"][3:6, IDX["hand_l"]], p["w"][3:6, IDX["hand_r"]] = .996, .004
    return p


def shins(ps, knee=.55, fall=.18):
    """A long skirt bends at the knee: below it the cloth goes from the thighs to the shins (else it sits as a shelf)."""
    for p in ps:
        t = np.clip((knee - p["v"][:, 1]) / fall, 0, 1)
        w = p["w"].copy()
        for s in "lr":
            move_ = w[:, IDX["thigh_" + s]] * t
            w[:, IDX["thigh_" + s]] -= move_
            w[:, IDX["calf_" + s]] += move_
        p["w"] = w
    return ps


def merge(ps):
    o, f = 0, []
    for p in ps:
        f.append(p["f"] + o)
        o += len(p["v"])
    return {"v": np.concatenate([p["v"] for p in ps]), "f": np.concatenate(f), "uv": np.concatenate([p["uv"] for p in ps]),
            "w": None if ps[0]["w"] is None else np.concatenate([p["w"] for p in ps]), "tint": np.concatenate([p["tint"] for p in ps]), "smooth": ps[0]["smooth"]}


def move(p, m=None, at=(0, 0, 0), bone=None, k=1.0):
    """The piece turned by m, grown k times and set at `at`; bone binds it rigidly."""
    m = np.eye(3) if m is None else np.asarray(m, float)
    flip = np.linalg.det(m) < 0
    v = p["v"] @ m.T * k + at
    w = p["w"]
    if bone:
        w = np.zeros((len(v), len(BONES)))
        w[:, IDX[bone]] = 1
    return {**p, "v": v, "w": w, "f": p["f"][:, ::-1] if flip else p["f"], "uv": p["uv"][:, ::-1] if flip else p["uv"]}


def facing(y, z):
    """Frame whose columns are x, y (along y) and z (as near z as it can)."""
    y = unit(np.asarray(y, float))
    z = np.asarray(z, float)
    z = unit(z - y * (z @ y))
    return np.stack([np.cross(y, z), y, z], 1)


def draped(p, y0, y1, most):
    """Weights of cloth that hangs over the legs."""
    return {**p, "w": legs_follow(p["v"], y0, y1, most)}
