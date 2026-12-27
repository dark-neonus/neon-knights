"""Parts only men have: the dressed limbs, hands, head, boots, knees, elbows, belts, shoulders, a lion's head.
Every function takes the Kit (with its level of detail) and returns a list of pieces."""
import numpy as np
from common import IDX, BONES, U, keep
from .core import merge, move, facing, draped, unit

SIDES = (("r", -1), ("l", 1))
HEAD = np.array((0, 1.705, -.008))  # middle of the skull


class Man:
    """Regions of the body the shells are measured on, and the parts taken from the body itself."""

    def __init__(self, k, head, hair, hands):
        self.k, self.head_mesh, self.hair_mesh, self.hand_mesh = k, head, hair, hands
        x, y = lambda c: c[:, 0], lambda c: c[:, 1]
        self.trunk = k.select(lambda c: (abs(x(c)) < .215) & (y(c) > .84) & (y(c) < 1.66))
        self.arm = {s: k.select(lambda c: (x(c) * q > .14) & (y(c) > 1.25)) for s, q in SIDES}
        self.leg = {s: k.select(lambda c: (x(c) * q > 0) & (y(c) < 1.04) & (abs(x(c)) < .25)) for s, q in SIDES}
        self.foot = {s: k.select(lambda c: (x(c) * q > 0) & (y(c) < .15)) for s, q in SIDES}

    # --- trunk -------------------------------------------------------------------------------------------------------------
    def torso(self, mat, th, y0=.95, y1=1.50, rows=None, n=None, **kw):
        """th: thickness, or (y, thickness) pairs."""
        k = self.k
        n = n or k.n(20, 12, 7)
        if rows is None:
            rows = [(y, th) for y in np.linspace(y0, y1, k.n(10, 6, 3))]
        elif k.lod == 2:
            rows = [rows[0], rows[len(rows) // 2], rows[-1]]
        elif k.lod == 1:
            rows = rows[::2] + ([] if len(rows) % 2 else [rows[-1]])
        return [k.shell(self.trunk, "y", lambda y: (0, y, -.022), rows, mat, n=n, **kw)]

    def patch(self, mat, x0, x1, y0, y1, th, front=1, nx=4, ny=4, fit=True, skew=0.0):
        """A piece lying on the chest (front 1) or the back (-1): emblems, patches, straps (skew: how x moves with y)."""
        k = self.k
        nx, ny = k.n(nx, 3, 2), k.n(ny, 3, 2)
        rows = []
        for y in np.linspace(y1, y0, ny):
            row = []
            for x in np.linspace(x0, x1, nx) + skew * (y - (y0 + y1) / 2):
                c = np.array((x, y, -.022))
                r = k.radius(self.trunk, c, np.array([(0, 0, float(front))]))[0]
                if r == 0:
                    r = k.radius(self.trunk, c * (.7, 1, 1), np.array([(0, 0, float(front))]))[0] - .02
                row.append(c + (0, 0, front * (max(r, .05) + th)))
            rows.append(row if front > 0 else row[::-1])
        return [k.grid(rows, mat, closed=False, out=(0, 0, front), fit=fit, smooth=60)]

    def strap(self, sx, th=.03, mat="leather", w=.045):
        """A belt across the chest and back, from the shoulder of side sx to the other hip."""
        return [p for f in (1, -1) for p in self.patch(mat, -w / 2, w / 2, 1.02, 1.44, th, f, 2, 7, False, skew=sx * f * 0 + sx * .55)]

    def belt(self, y=1.03, th=.03, mat="leather", h=.055, buckle="gold"):
        k = self.k
        ps = [k.shell(self.trunk, "y", lambda t: (0, t, -.022), [(y - h / 2, th), (y + h / 2, th)], mat, n=k.n(18, 10, 6))]
        if buckle and k.lod < 2:
            ps += self.patch(buckle, -.032, .032, y - .03, y + .03, th + .008, 1, 3, 3, False)
        return ps

    def pouch(self, x, y=.97, z=.13, size=(.09, .11, .05), mat="leather"):
        k = self.k
        if k.lod == 2:
            return []
        w, h, d = size
        return [k.revolve([(w * .3, h * .5), (w * .55, h * .35), (w * .58, -h * .3), (w * .4, -h * .5)], np.array((x, y, z)), mat, k.n(8, 5), rz=d / w, w="pelvis", caps=(True, True))]

    # --- limbs -------------------------------------------------------------------------------------------------------------
    def sleeve(self, s, mat, x0, x1, th, rows=None, n=None, **kw):
        k, q = self.k, dict(SIDES)[s]
        n = n or k.n(12, 8, 4)
        if k.lod == 2 and x1 - x0 < .4:
            return []
        if rows is None:
            m = max(2, int(round((x1 - x0) / .55 * k.n(13, 7, 3))) + 1)
            rows = [(x, th) for x in np.linspace(x0, x1, m)]
        elif k.lod == 2:
            rows = [rows[0], rows[-1]]
        centre = lambda x: (q * x, 1.455, np.interp(x, (.1, .21, .46, .71), (-.045, -.062, -.072, -.063)))
        return [k.shell(self.arm[s], "x", centre, rows, mat, n=n, **kw)]

    def legging(self, s, mat, y0, y1, th, rows=None, n=None, **kw):
        k, q = self.k, dict(SIDES)[s]
        n = n or k.n(12, 8, 4)
        if k.lod == 2 and y1 - y0 < .25:
            return []
        if rows is None:
            m = max(2, int(round((y1 - y0) / .9 * k.n(16, 8, 3))) + 1)
            rows = [(y, th) for y in np.linspace(y0, y1, m)]
        elif k.lod == 2:
            rows = [rows[0], rows[len(rows) // 2], rows[-1]]
        centre = lambda y: (q * .114, y, np.interp(y, (.05, .1, .54, .97), (-.07, -.075, -.033, -.028)))
        return [k.shell(self.leg[s], "y", centre, rows, mat, n=n, **kw)]

    def foot_shell(self, s, mat, th=.012, point=0.0, lames=0.0):
        """Boot or sabaton from heel to toe; point lengthens the toe."""
        k, q = self.k, dict(SIDES)[s]
        zs = (-.125, -.09, -.05, -.015, .02, .05, .08, .105, .128) if k.lod == 0 else (-.12, -.04, .05, .12) if k.lod == 1 else (-.11, .1)
        cs, dirs, r = k.rings(self.foot[s], "z", lambda z: (q * .114, .055, z), zs, k.n(12, 8, 4))
        r = r + th + lames * (np.arange(len(zs)) % 2)[:, None]
        rows = cs[:, None] + r[..., None] * dirs[None]
        rows[..., 1] = np.clip(rows[..., 1], .002, np.interp(rows[..., 2], (-.05, .04, .13), (.135, .085, .048)))
        tip = rows[-1].mean(0)
        end = tip + (rows[-1] - tip) * .15 + (0, -.012, .02 + point)
        mid = (rows[-1] + end) / 2 + (0, 0, point * .1)
        heel = rows[0].mean(0) + (rows[0] - rows[0].mean(0)) * .4 + (0, 0, -.018)
        rows = np.concatenate([heel[None], rows, mid[None], end[None]])
        return [k.grid(rows, mat, w="body", caps=(True, True), out=("axis", rows.mean(1)), smooth=50)]

    def boot(self, s, mat="leather", top=.40, th=.014, cuff=True):
        k = self.k
        ps = self.legging(s, mat, .075, top, th, rows=None if k.lod == 2 else [(.075, th), (.14, th * .8), (.25, th), (top - .05, th), (top, th * 1.3)], lip=.004)
        ps += self.foot_shell(s, mat, .008, .035)
        if cuff and k.lod < 2:
            ps += self.legging(s, mat, top - .06, top + .01, th + .012, rows=[(top - .06, th + .012), (top + .01, th + .018)])
        return ps

    def sabaton(self, s, mat="steel", top=.50, th=.022, point=.12):
        k = self.k
        return self.legging(s, mat, .08, top, th, rows=[(.08, th * .8), (.11, th * 1.2), (.14, th * .7), (.30, th * .9), (.40, th), (top, th)], ridge=.008) + self.foot_shell(s, mat, .012, point, .008)

    def cop(self, s, joint, mat="steel", r=.062, boss=None):
        """Dome on the knee or elbow with a side wing."""
        k, q = self.k, dict(SIDES)[s]
        if k.lod == 2:
            return []
        knee = joint == "knee"
        c = np.array((q * .114, .54, .008) if knee else (q * .465, 1.455, -.112))
        m = facing((0, 0, 1 if knee else -1), (0, 1, 0))  # the dome's axis (its y) forwards on the knee, backwards on the elbow
        prof = [(r * .12, r * .75), (r * .6, r * .62), (r * .92, r * .3), (r, 0), (r * .86, -r * .35)]
        p = move(k.revolve(prof, np.zeros(3), mat, k.n(10, 6), rz=1.1, w="body", caps=(True, False)), m, c)
        bone = "calf_" + s if knee else "lowerarm_" + s
        w = np.zeros((len(p["v"]), len(BONES)))
        w[:, IDX[bone]] = .5
        w[:, IDX[("thigh_" if knee else "upperarm_") + s]] = .5
        ps = [{**p, "w": w}]
        if k.lod == 0:
            wing = k.revolve([(.006, .012), (r * .62, .006), (r * .7, -.006)], np.zeros(3), boss or mat, 9, w="body", caps=(True, False))
            a = np.array((q, 0, .25)) if knee else np.array((0, -.2, -1.0))
            ps.append({**move(wing, facing(a, (0, 1, 0)), c + (np.array((q * .062, 0, -.025)) if knee else np.array((0, -.04, -.01)))), "w": np.repeat(w[:1], len(wing["v"]), 0)})
        return ps

    def pauldron(self, s, mat="steel", size=1.0, lames=3, trim=None, ridge=0.0, smooth=40):
        """Shoulder guard: overlapping plates from the collar down the upper arm."""
        k, q = self.k, dict(SIDES)[s]
        n = k.n(11, 7, 4)
        xs, rs, aa = [.135, .175, .235], [.062, .105, .118], [1.3, 1.75, 1.95]
        for i in range(lames):
            x = .235 + .045 * i
            r = .118 - .011 * i
            xs += [x + .006, x + .05]
            rs += [r - .014 + .006, r]
            aa += [1.95, 1.9]
        if k.lod == 2:
            xs, rs, aa = [xs[0], xs[2], xs[-1]], [rs[0], rs[2], rs[-1]], [1.4, 1.9, 1.9]
        rows = []
        for x, r, a in zip(xs, rs, aa):
            t = np.linspace(-a, a, n)
            rows.append(np.stack([np.full(n, q * x), 1.452 + r * size * np.cos(t) * (1 + ridge * np.maximum(np.cos(t), 0) ** 8), -.062 + r * size * 1.08 * np.sin(t)], 1))
        rows.append(rows[-1] * (1, .985, 1) + (-q * .008, 0, 0))

        def w(v):
            out = np.zeros((len(v), len(BONES)))
            t = np.clip((np.abs(v[:, 0]) - .13) / .13, 0, 1)
            out[:, IDX["upperarm_" + s]] = t
            out[:, IDX["clavicle_" + s]] = 1 - t
            return out
        ps = [k.cloth(rows, mat, out=(0, 1, 0), w=w, smooth=smooth, gap=.008)]
        if k.lod == 0:
            ps.append(k.tube(rows[-2], .007, trim or "steel", 5, w=w, caps=(False, False)))
            for i in (2, len(rows) - 4):
                for j in (1, n - 2):
                    ps.append(k.ball(rows[i][j] + (0, .006, (.006 if j > n / 2 else -.006)), .009, .009, .009, trim or "steel", 6, 3, w="upperarm_" + s))
        return ps

    def hands(self, s, mat="leather"):
        k = self.k
        v, f, w = self.hand_mesh[s][min(k.lod, 2)]
        return [k.piece(v, f, mat, w=w, smooth=60)]

    def cuff(self, s, mat="leather", th=.014, x0=.60):
        return self.sleeve(s, mat, x0, .715, th, rows=[(x0, th + .014), (x0 + .03, th), (.69, th * .6), (.715, th)])

    # --- head ----------------------------------------------------------------------------------------------------------------
    def face(self):
        k = self.k
        v, f, uv, w = self.head_mesh[min(k.lod, 2)]
        p = {"v": v, "f": f, "uv": k.fit_uv("face", uv), "w": w, "tint": np.zeros(len(f)), "smooth": 60, "part": "head"}
        out = [p]
        if k.lod == 0:
            for q, mat in self.hair_mesh:
                st = np.full((len(q[1]), 3, 2), (.5, .75))
                out.append(k.piece(q[0], q[1], "black", st=st, w="Head"))
        return out

    def helm(self, profile, mat, rz=1.14, c=(0, 0, 0), **kw):
        k = self.k
        if k.lod == 2 and len(profile) > 3:
            profile = [profile[0], profile[len(profile) // 2], profile[-1]]
        kw.setdefault("caps", (True, False))
        return [k.revolve(profile, HEAD + c, mat, k.n(16, 10, 6), rz=rz, **kw)]

    def arch(self, mat, rx, rz, y, h, a0=-1.0, a1=1.0, c=(0, 0, 0), n=9):
        """A band round the front of the head: eye slit, brow, visor edge."""
        k = self.k
        o = HEAD + c
        rows = [k.ring(o, rx, rz, k.n(n, 5, 3), y + d, a0, a1) for d in (h / 2, -h / 2)]
        return [k.grid(rows, mat, closed=False, w="Head", out=("axis", np.array([o, o])), smooth=40)]


def lion_head(k, R, mane="gold", face="gold", w="spine_03", locks=True):
    """A lion's head of radius R at the origin looking along +z: skull, muzzle, open jaws, ears, a mane of locks."""
    ps = [k.ball((0, 0, 0), R * .62, R * .66, R * .55, face, k.n(10, 7, 5), k.n(6, 4, 3), w=w)]
    ps.append(k.ball((0, -R * .12, R * .52), R * .34, R * .24, R * .34, face, k.n(8, 6, 4), k.n(5, 3, 3), w=w))
    if k.lod < 2:
        ps.append(k.ball((0, -R * .52, R * .40), R * .28, R * .12, R * .30, face, k.n(8, 5), 3, w=w))
        ps.append(k.ball((0, -R * .34, R * .46), R * .24, R * .14, R * .24, "black", k.n(8, 5), 3, w=w))
        ps.append(k.ball((0, R * .0, R * .84), R * .11, R * .08, R * .08, "black", 6, 3, w=w))
        for q in (-1, 1):
            ps.append(k.ball((q * R * .23, R * .17, R * .52), R * .085, R * .055, R * .05, "black", 6, 3, w=w))
            ps.append(k.ball((q * R * .24, R * .28, R * .49), R * .18, R * .075, R * .12, face, 6, 3, w=w))
            ps.append(k.ball((q * R * .46, R * .55, R * .02), R * .2, R * .2, R * .09, face, 7, 4, w=w))
            for dx, dy in ((q * R * .15, -R * .25), (q * R * .12, -R * .47)):
                ps.append(k.tube([(dx, dy, R * .72), (dx, dy + (R * .1 if dy < -R * .3 else -R * .1), R * .74)], [R * .035, .001], "wax", 4, w=w))
    m = k.n(13, 8, 5)
    for ring, (rr, z, L) in enumerate(((.62, .12, .62), (.60, -.18, .72))):
        if k.lod == 2 and ring:
            break
        for i in range(m):
            a = 2 * np.pi * (i + .5 * ring) / m
            d = np.array((np.sin(a), np.cos(a), 0))
            path = [d * R * rr * .75 + (0, 0, R * z), d * R * (rr + L * .5) + (0, -R * .1, R * (z - .1)), d * R * (rr + L) + (0, -R * .28, R * (z - .28))]
            ps.append(k.tube(path, [R * .24, R * .17, R * .01], mane, k.n(5, 4, 3), w=w, flat=.55, up=(0, 0, 1), caps=(False, False)))
    return [merge(ps)]


def feather(k, at, down, out, length, width, mat="feather", w="spine_03"):
    """A flat pointed feather hanging from `at` along `down`, its face towards `out`."""
    d, o = unit(np.asarray(down, float)), unit(np.asarray(out, float))
    side = unit(np.cross(d, o))
    at = np.asarray(at, float)
    rows = [[at + d * length * t - side * width * s + o * .012 * np.sin(np.pi * t), at + d * length * t + o * (.014 + .012 * np.sin(np.pi * t)), at + d * length * t + side * width * s + o * .012 * np.sin(np.pi * t)]
            for t, s in ((0, .2), (.45, .55), (1.0, .02))]
    return k.cloth(rows if k.lod < 2 else [rows[0], rows[-1]], mat, out=o, w=w, smooth=40, gap=.003)
