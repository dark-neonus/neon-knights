"""The horse with its rider: bones, gaits, body, mane and tack. The body is the CC0 model prepared in animals/."""
from more import *
import animals
from mathutils.bvhtree import BVHTree
from mathutils import Vector


class Horse(Beast):
    SEAT, K = np.array([0, .69, .02]), 1.08  # moves a seated man onto the saddle

    def __init__(self, rig):
        bones = [("body", None, (0, 1.30, 0)), ("neck", "body", (0, 1.50, .52)), ("head", "neck", (0, 2.00, 1.05)), ("tail", "body", (0, 1.58, -.88))]
        legs = {}
        for n, sx in (("l", 1), ("r", -1)):
            bones += [("fu_" + n, "body", (.25 * sx, .98, .57)), ("fl_" + n, "fu_" + n, (.275 * sx, .47, .465)), ("ff_" + n, "fl_" + n, (.28 * sx, .17, .455)),
                      ("hu_" + n, "body", (.22 * sx, 1.08, -.54)), ("hl_" + n, "hu_" + n, (.225 * sx, .59, -.61)), ("hf_" + n, "hl_" + n, (.21 * sx, .20, -.55))]
            legs["f" + n] = ("fu_" + n, "fl_" + n, "ff_" + n, (.28 * sx, 0, .50), (0, 0, 1))
            legs["h" + n] = ("hu_" + n, "hl_" + n, "hf_" + n, (.21 * sx, 0, -.48), (0, 0, -1))
        # The rider: his bones stand for groups of human bones, posed on the human rig.
        self.rig = rig
        g = self.seated()
        self.g0 = g
        put = lambda b: self.SEAT + self.K * g[IDX[b], :3, 3]
        self.man = [("r_spine", "body", "spine_01"), ("r_head", "r_spine", "neck_01"), ("r_ur", "r_spine", "upperarm_r"), ("r_lr", "r_ur", "lowerarm_r"), ("r_hr", "r_lr", "hand_r"), ("r_ul", "r_spine", "upperarm_l"), ("r_ll", "r_ul", "lowerarm_l")]
        bones += [(n, p, put(h)) for n, p, h in self.man]
        super().__init__(bones, legs, prefix="ride_", budget=(6000, 1800, 450))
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
            z, up = cycle(t - ph, .27)
            feet[leg] = (0, .02 + (.36 if leg[0] == "f" else .27) * up if up else 0, .58 * z + (.16 if leg[0] == "f" else .02), 1.25 * up)
        a = 2 * np.pi * t
        return dict(body=(0, -.06 + .06 * np.sin(a + 2.2), 0), pitch=.095 * np.sin(a + .6), neck=.30 - .12 * np.sin(a + .9), head=-.22 + .08 * np.sin(a), tail=.75 + .12 * np.sin(a), feet=feet)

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
            feet = {"fl": (0, 0.90 * k + .16 * kick * k, .36 * k, 1.3 * k), "fr": (0, 0.90 * k - .16 * kick * k, .36 * k, 1.3 * k), "hl": (0, 0, .24 * k, 0), "hr": (0, 0, .20 * k, 0)}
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

    # --- body -------------------------------------------------------------------------------------------------------------
    MESH = None

    @classmethod
    def mesh(cls):
        """The body with its own picture, no weights yet; and a tree to lay things on it."""
        if cls.MESH is None:
            p = animals.base("horse")
            cls.MESH = {"v": p["v"], "f": p["f"], "uv": atlas.remap(np.clip(p["uv"], 0, 1), "own0"), "raw": p["uv"], "tint": np.zeros(len(p["f"])), "smooth": 70}
            cls.TREE = BVHTree.FromPolygons([Vector(q) for q in p["v"]], p["f"].tolist())
        return cls.MESH

    def on(self, z, a, off=.012, y=1.28):
        """Point on the barrel at place z along the horse; a = angle from the top, positive to the left."""
        self.mesh()
        d = Vector((np.sin(a), np.cos(a), 0))
        hit = self.TREE.ray_cast(Vector((0, y, z)) + d * 1.5, -d, 1.5)
        r = 1.5 - hit[3] if hit[0] is not None else .3
        return V(0, y, z) + V(*d) * (r + off)

    def weights(self):
        segs = [(self.i["body"], (0, 1.32, .42), (0, 1.32, -.60), .30), (self.i["neck"], (0, 1.62, .68), (0, 1.92, .96), .17), (self.i["head"], (0, 1.98, 1.13), (0, 1.62, 1.36), .11)]
        for s in "lr":
            for a, b, r, top in (("fu_", "fl_", .09, .16), ("fl_", "ff_", .055, 0), ("hu_", "hl_", .13, .10), ("hl_", "hf_", .055, 0)):
                p, q = self.at[self.i[a + s]], self.at[self.i[b + s]]
                segs.append((self.i[a + s], p + (q - p) * top, q, r))
            for a in ("ff_", "hf_"):
                segs.append((self.i[a + s], self.at[self.i[a + s]], self.at[self.i[a + s]] + [0, -.15, .06], .07))
        return segs, near(segs, .035)

    def flesh(self, lod, mane="hair", wild=False, tris=(3300, 960, 215), locks=True):
        m, (segs, w) = self.mesh(), self.weights()
        p = {k: m[k] for k in ("v", "f", "uv", "tint", "smooth")}
        p["w"] = w(p["v"])
        top, lie, tint = p["v"][:, 1] > 1.45, near(segs[:3], .06), 3.0 if wild else 0.0
        p["w"][top] = lie(p["v"][top])
        ps = [shrink(p, tris[lod])]
        for sx in (-1, 1):  # eyes
            ps.append(skin(S.lathe([(0, -.020), (.023, 0), (0, .020)], pick(lod, 7, 4, 3), "glow" if wild else "black", center=(sx * .098, 1.925, 1.215)), self.w("head")) if lod < 2 or wild else None)
        ps = [q for q in ps if q]
        if not locks:
            return ps
        crest = np.array([(1.68, .42), (1.74, .55), (1.87, .69), (2.03, .87), (2.11, 1.03), (2.11, 1.13)])
        k, rng = pick(lod, 17, 9, 4), np.random.default_rng(8)
        for i in range(k):  # mane: flat locks that overlap and lie on the left side of the neck
            t = i / (k - 1) * 4.6
            y, z = [np.interp(t, np.arange(6), crest[:, q]) for q in (0, 1)]
            long, back = .40 - .10 * (t > 4) + rng.uniform(-.05, .06), rng.uniform(-.02, .05)
            if wild:
                path = [(0, y - .04, z), (.02 * (-1) ** i, y + .11, z - .06), (.03 * (-1) ** i, y + .22 + .06 * (i % 2), z - .22 - .04 * (i % 3))]
                ps.append(sweep(path, [.045, .050, .004] if lod < 2 else [.10, .07, .01], pick(lod, 5, 4, 3), mane, lie, tint=tint, up=(1, 0, 0)))
                continue
            side = 1 if i % 6 else -1
            path = [(-.02 * side, y - .015, z), (.045 * side, y + .012, z - .005), (.115 * side, y - long * .35, z - back * .4), (.150 * side, y - long * .70, z - back), (.150 * side, y - long, z - back * 1.8)]
            r = np.array([.030, .052, .062, .050, .004]) * (1 if lod < 2 else 2.2) * (1.25 if lod == 1 else 1)
            ps.append(sweep(path if lod == 0 else path[1::1 if lod == 1 else 2], r if lod == 0 else r[1::1 if lod == 1 else 2], pick(lod, 6, 4, 3), mane, lie, flat=.38, up=(1, 0, 0)))
        if not wild:
            for i in range(pick(lod, 3, 1, 0)):  # forelock
                x = (i - 1) * .03 if lod == 0 else 0
                ps.append(sweep([(x * .5, 2.10, 1.10), (x, 2.12, 1.18), (x * 1.4, 2.02, 1.27), (x * 1.6, 1.90, 1.325)], [.025, .036, .032, .003], pick(lod, 5, 4), mane, self.w("head"), flat=.5, up=(1, 0, 0)))
        n = pick(lod, 5, 3, 1)
        for i in range(n):  # tail
            x, q = (i - (n - 1) / 2) * .035, .10 * (i % 2)
            path = [(x * .4, 1.60, -.86), (x, 1.58, -1.00), (x * 1.8, 1.30 - q, -1.10), (x * 2.2, .85, -1.10 - q * .3), (x * 1.6, .42 + q, -1.05)] if not wild else [(0, 1.60, -.86), (x, 1.66, -1.04), (x * 2, 1.58 + q, -1.32), (x * 2.5, 1.70 + q * 2, -1.66)]
            r = np.array([.035, .055, .075, .066, .004] if not wild else [.035, .075, .080, .006]) * pick(lod, 1, 1.2, 1.7)
            ps.append(sweep(path, r, pick(lod, 6, 4, 3), mane, self.w("tail"), flat=.75, tint=tint))
        return [keep(q) if wild and i else q for i, q in enumerate(ps)]

    def tack(self, lod, leather="leather", metal="gold", blanket="cloth", tint=1.0, y0=.78, tear=0.0, seed=1, length=.80, z1=.36):
        """Saddle, bridle, reins, breast strap and a blanket that shows the side. All lie on the real shape of the back."""
        n, rng, body, head = pick(lod, 9, 6, 3), np.random.default_rng(seed), self.w("body"), self.w("head")
        rows = []
        for i, z in enumerate(np.linspace(-length, z1, pick(lod, 8, 5, 3))):
            r = []
            for j, a in enumerate(np.linspace(-1, 1, 2 * n + 1)):
                s, t = np.sign(a), abs(a)
                p = self.on(z, s * min(t / .62, 1) * 1.52, pick(lod, .016, .03, .05))
                if t > .62:  # hangs free below the widest place
                    k = (t - .62) / .38
                    p = p + V(s * (.035 * k + .018 * (-1) ** i * k), -(p[1] - y0) * k - (tear * rng.uniform(0, 1) if t == 1 else 0), 0)
                r.append(p)
            rows.append(r)
        ps = [skin(cloth(np.array(rows), blanket, tint=tint, smooth=60), body)]
        if lod == 2:
            return ps
        for q in (0, -1):  # hem
            ps.append(skin(sweep(np.array(rows[q])[::pick(lod, 1, 2)], .011, pick(lod, 4, 3), metal, body), body))
        y = self.on(0, 0, 0)[1]
        ps += [skin(sweep([(0, y + .05, -.30), (0, y + .035, -.16), (0, y + .02, .0), (0, y + .04, .16), (0, y + .10, .26)], [.13, .165, .15, .12, .05], pick(lod, 9, 6), leather, body, flat=.38), body),
               skin(sweep([(-.17, y + .02, -.27), (-.10, y + .14, -.31), (0, y + .18, -.325), (.10, y + .14, -.31), (.17, y + .02, -.27)], .032, pick(lod, 5, 4), leather, body), body),
               skin(sweep([(-.10, y + .02, .22), (0, y + .19, .27), (.10, y + .02, .22)], .026, pick(lod, 5, 4), leather, body), body)]
        girth = [self.on(.10, a, .014) for a in np.linspace(.9, 2 * np.pi - .9, pick(lod, 13, 8))]
        ps.append(skin(sweep(girth, .020, 4, leather, body, flat=.4), body))
        breast = [self.on(z, a, .016, 1.22) for z, a in ((.34, 1.15), (.50, 1.35))]
        for sx in (-1, 1):
            m = V(sx, 1, 1)
            ps.append(sweep([breast[0] * m, breast[1] * m, V(.21 * sx, 1.19, .74), V(0, 1.16, .86)], .021, 4, leather, body, flat=.5))
            ps.append(sweep([self.on(-.30, 1.0, .02) * m, self.on(-.62, 1.15, .022) * m, V(.20 * sx, 1.30, -.88), V(0, 1.28, -.93)], .018, 4, leather, body, flat=.5))
            rein = [(sx * .085, 1.665, 1.37), (sx * .17, 1.70, .95), (sx * .10, 1.86, .42)]
            ps.append(sweep(rein, .010, 3, leather, near([(self.i["head"], (0, 1.66, 1.37), (0, 1.67, 1.2), .1), (self.i["neck"], (0, 1.70, 1.0), (0, 1.75, .7), .1), (self.i["body"], (0, 1.85, .45), (0, 1.86, .35), .1)], .05)))
            ps.append(sweep([(sx * .083, 1.67, 1.37), (sx * .108, 1.86, 1.23), (sx * .088, 2.04, 1.10)], .012, 3, leather, head))
        self.band(ps, lod, 1.70, leather, metal)
        m = aim((0, 1.165, .875), (0, .1, 1), (1, 0, 0))
        ps.append(skin(S.place(S.lathe([(0, 0), (.05, .01), (0, .035)], pick(lod, 8, 5), metal), m), body))
        return ps

    def band(self, ps, lod, y, leather, metal):
        """Noseband and browband around the head."""
        axis, head = norm(V(0, -.40, .30)), self.w("head")
        for c, r, mat in ((V(0, 1.735, 1.315), 0, leather), (V(0, 1.99, 1.155), 0, leather)):
            x, z, loop = V(1, 0, 0), np.cross(axis, V(1, 0, 0)), []
            for a in np.linspace(0, 2 * np.pi, pick(lod, 13, 8)):
                d = Vector(x * np.sin(a) + z * np.cos(a))
                hit = self.TREE.ray_cast(Vector(c) + d * .30, -d, .30)
                loop.append(np.array(hit[0]) + np.array(d) * .008 if hit[0] is not None else c + np.array(d) * .10)
            ps.append(skin(sweep(loop, .013, 4, mat, head, caps=False), head))
        for sx in (-1, 1):
            ps.append(skin(S.lathe([(0, -.014), (.022, 0), (0, .014)], pick(lod, 7, 5), metal, center=(sx * .088, 1.68, 1.365)), head))


def spirit(horse, lod, mane="hair", wild=False, horn=False):
    """The horse that the hero calls: no rider, no tack, mane and tail burn. Drawn as light by ghost_horse.gd."""
    ps = horse.flesh(lod, mane, wild)
    ps = [ps[0]] + [burning(p) if i > 2 else lit({**p, "uv": planar(p, "glow")}) for i, p in enumerate(ps) if i]
    if horn:
        t = np.linspace(0, 1, 9)
        base, tip = V(0, 2.03, 1.20), V(0, 2.44, 1.58)
        ps.append(lit(sweep([base + (tip - base) * q for q in t], (.034 * (1 - t) + .002) * (1 + .22 * (np.arange(9) % 2)), 7, "gold", horse.w("head"))))
    return ps


def spirit_unit(horse, name, **k):
    return dict(name=name, beast=horse, make=lambda lod: spirit(horse, lod, **k), states=HORSE_STATES, source="Horse by Lyndon (CC0), adapted", extra={"spirit": True})
