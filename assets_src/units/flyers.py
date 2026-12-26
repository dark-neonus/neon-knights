"""Units of the air: a man of his people whose limbs, wings, bird or bats share one skeleton of 23 bones."""
from wings import *

FLYER = ["idle", "run", "dash", "dash", "dash", "dash", "hit_a", "hit_b", "hit_a", "hit_b", "hit_a", "tumble", "death_a", "death_b", "death_a", "death_b"]
MAN = [("pelvis", None, "pelvis", ["pelvis"]), ("spine", "pelvis", "spine_02", ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]), ("head", "spine", "neck_01", ["neck_01", "Head"]),
       ("ur", "spine", "upperarm_r", ["upperarm_r"]), ("lr", "ur", "lowerarm_r", ["lowerarm_r", "hand_r"]), ("ul", "spine", "upperarm_l", ["upperarm_l"]), ("ll", "ul", "lowerarm_l", ["lowerarm_l", "hand_l"]),
       ("tl", "pelvis", "thigh_l", ["thigh_l"]), ("cl", "tl", "calf_l", ["calf_l", "foot_l", "ball_l"]), ("tr", "pelvis", "thigh_r", ["thigh_r"]), ("cr", "tr", "calf_r", ["calf_r", "foot_r", "ball_r"])]
TOP = (7000, 2000, 600)
wave = lambda t, ph=0.0: math.sin(2 * math.pi * (t + ph))


def moved(p, r=np.eye(3), about=(0, 0, 0)):
    """Matrix that turns by r around a point and then moves by p."""
    m, a = np.eye(4), np.array(about, float)
    m[:3, :3], m[:3, 3] = r, a - r @ a + np.array(p, float)
    return m


class Flyer(Beast):
    """men: rows of MAN used here. seat: matrix from the pose of the human rig to the model."""
    BUDGET = TOP

    def __init__(self, rig, men, more, scale=1.0, rider=None):
        self.rig, self.men = rig, men
        self.g0 = np.array([rig.bind[b] for b in BONES]) if rider is None else rider[0]
        self.seat = np.eye(4) if rider is None else moved(rider[1])
        first = [(n, p, tuple((self.seat @ self.g0[IDX[h]])[:3, 3])) for n, p, h, _ in men]
        super().__init__(first + more if rider is None else more + first, {}, scale, "fly_", self.BUDGET)
        self.map = np.zeros((len(BONES), len(BONES)))
        home = self.i["pelvis" if rider is None else "body"]
        self.map[:, home] = 1
        for n, _, _, own in men:
            for b in own:
                self.map[IDX[b]] = 0
                self.map[IDX[b], self.i[n]] = 1
        self.make_clips()

    def mount(self, ps):
        """Pieces of a man, posed and handed to the bones of this creature."""
        out, m = [], self.seat @ self.g0 @ np.array([self.rig.inv[b] for b in BONES])
        for x in ps:
            p, n = x if isinstance(x, tuple) else (x, None)
            w = p["w"] / p["w"].sum(1, keepdims=True)
            q = {**p, "v": np.einsum("vb,bij,vj->vi", w, m[:, :3], np.c_[p["v"], np.ones(len(p["v"]))]), "w": w @ self.map}
            out.append(q if n is None else (q, n))
        return out

    def man(self, g, pose, root):
        """Puts the man's bones of g into a pose of the human rig, seen from the matrix root."""
        inv, si = {}, np.linalg.inv(self.seat)
        for n, _, h, _ in self.men:
            i, k = self.i[n], IDX[h]
            g[i] = root @ self.seat @ pose[k] @ np.linalg.inv(self.g0[k]) @ si @ self.rest()[i]

    def delta(self, g, bone):
        i = self.i[bone]
        return g[i] @ np.linalg.inv(self.rest()[i])


# --- angel -------------------------------------------------------------------------------------------------------------------
class Angel(Flyer):
    def __init__(self, rig):
        self.wing = Wing([(0, 0, 0), (.62, .46, 0), (1.42, .40, 0), (1.98, .16, 0)], (.075, 1.36, -.150), ((1, 0, 0), (0, 1, 0), (0, 0, -1)), 1.30, .92, "own2", "spine")
        men = [r for r in MAN]
        men[4:5] = [("lr", "ur", "lowerarm_r", ["lowerarm_r"]), ("hr", "lr", "hand_r", ["hand_r"])]
        super().__init__(rig, men, self.wing.bones(), 1.12)

    def pose(self, lift=.35, pitch=0.0, roll=0.0, side=0.0, ahead=0.0, legs=(.25, .25), knees=(.35, .55), sword=(-.38, .95, .20, -.15, .45, .9), off=(.40, 1.02, .20), chest=(0, 0), nod=0.0, spread=.05, **wing):
        """One frame. sword: grip and blade of the right hand, off: left hand, in the frame of the upright man."""
        r = self.rig
        g = r.base_pose.copy()
        r.twist(g, "spine_01", rot(X, chest[0]) @ rot(Y, chest[1]))
        r.twist(g, "neck_01", rot(X, nod) @ rot(Y, -.7 * chest[1]))
        for k, (s, sx) in enumerate((("l", 1), ("r", -1))):
            r.twist(g, "thigh_" + s, rot(Z, sx * spread) @ rot(X, -legs[k]))
            r.twist(g, "calf_" + s, rot(X, knees[k]))
            r.twist(g, "foot_" + s, rot(X, .75))
        q = np.array(sword, float)
        d = norm(q[3:])
        o = g[IDX["spine_03"], :3, 3] - self.home
        r.hold(g, "r", q[:3] + o, d, np.array([0, 0, 1.0]) if abs(d[2]) < .85 else np.array([0, -1.0, 0]), [-1, -.6, -.4])
        r.hold(g, "l", np.array(off, float) + o, [-.6, .5, .4], [0, -.3, 1], [1, -.7, -.4])
        out = self.rest()
        root = moved((side, lift, ahead), rot(Z, roll) @ rot(X, pitch), (0, 1.0, 0))
        self.man(out, g, root)
        d = self.delta(out, "spine")
        for s in "lr":
            q = {k: v[s == "r"] if isinstance(v, tuple) and k != "flap" else v for k, v in wing.items()}
            f = q.get("flap", (0, 0, 0))
            q["flap"] = f[s == "r"] if isinstance(f[0], tuple) else f
            self.wing.pose(self, out, d, s, **q)
        return out

    @staticmethod
    def beat(t, big, at=.10):
        """Flap angles with the hand behind the arm, and the wing folding a little on its way up."""
        up = max(0.0, math.cos(2 * math.pi * t))
        return dict(flap=(at + big * wave(t), at + big * 1.25 * wave(t, -.06), at + big * 1.55 * wave(t, -.14)), fold=.06 + .20 * up, spread=.10 - .12 * up)

    def make_clips(self):
        r = self.rig
        r.base_pose = r.made["idle"][0][0] if hasattr(r, "made") else r.clip("idle")[0][0]
        r.base_pose = r.base_pose.copy()
        self.home = r.base_pose[IDX["spine_03"], :3, 3].copy()
        self.up = (-.42, .98, .22, -.10, .75, .65)
        n = 30
        self.add("idle", [self.pose(lift=.42 - .10 * wave(t, -.10), pitch=.12 + .03 * wave(t), legs=(.20 + .06 * wave(t, .3), .52 + .05 * wave(t, .2)), knees=(.35, .95 + .08 * wave(t)), twist=.62, sword=(*self.up[:1], .98 + .02 * wave(t, .2), *self.up[2:]), **self.beat(t, .62)) for t in np.arange(n) / n], True)
        n = 24
        fly = (-.34, 1.02, .02, -.25, -.70, .25)
        self.add("run", [self.pose(lift=.34 - .06 * wave(t, -.1), pitch=1.12 + .03 * wave(t), legs=(.05 + .05 * wave(t), .02 - .05 * wave(t)), knees=(.10, .22), nod=-.75, chest=(-.10, 0), twist=.12, sword=fly, off=(.30, .98, .05), **self.beat(t, .55, .12)) for t in np.arange(n) / n], True)
        keys = [(0, (1.0, .20, 1.0, .0)), (6, (.75, .45, .2, -.25)), (CONTACT, (1.42, .92, .0, .25)), (23, (1.42, .92, .0, .25)), (32, (1.0, .20, .5, .0))]
        pull, stab = np.array((-.40, 1.20, -.12, .0, .75, .60)), np.array((-.10, 1.72, .22, .05, 1.0, .05))
        fr = []
        for i in range(33):
            q, k = track(keys, i), ease(i, 5, CONTACT - 1) * (1 - ease(i, 24, 32))
            fr.append(self.pose(lift=.34, pitch=q[0], legs=(.04, -.04), knees=(.06, .12), nod=-.80, chest=(-.12, q[3]), twist=.05, sword=tuple(pull * (1 - k) + stab * k), off=(.26, .86, -.04), flap=(.10 + .5 * q[2] * wave(i / 14),) * 2 + (.05,), fold=q[1] * .75, sweep=.35 * q[1], spread=-.25 * q[1]))
        self.add("dash", fr, False)
        for name, sx in (("hit_a", 1), ("hit_b", -1)):
            fr = []
            for i in range(22):
                k = math.exp(-i / 5.5) * min(i / 2, 1)
                b = self.beat(i / 22, .5)
                b["fold"] += .35 * k
                fr.append(self.pose(lift=.40 - .25 * k, side=-.15 * sx * k, pitch=.12 - .55 * k, roll=.45 * sx * k, chest=(.35 * k, .5 * sx * k), nod=.4 * k, legs=(.25 + .6 * k, .5 + .3 * k), knees=(.4 + .5 * k, .9), twist=.6, sword=self.up, **b))
            self.add(name, fr, False)
        fr = []
        for i in range(60):  # thrown back, drops almost to the ground, catches himself
            k, d = ease(i, 0, 9) * (1 - ease(i, 26, 46)), ease(i, 4, 22) * (1 - ease(i, 30, 52))
            b = self.beat(i / 15 if i > 24 else .2, .75 * (1 - k))
            b["fold"] = b["fold"] * (1 - k) + .55 * k
            fr.append(self.pose(lift=.42 - .75 * d, pitch=.12 - 1.05 * k, ahead=-.5 * k, chest=(.45 * k, .2 * k), nod=.3 * k, legs=(.25 + 1.0 * k, .5 + .8 * k), knees=(.4 + .4 * k, .9), twist=.6 * (1 - k), sword=(-.52, 1.15, .10, -.6, .6, .3) if k > .3 else self.up, **b))
        self.add("tumble", fr, False)
        for name, sx in (("death_a", 1), ("death_b", -1)):
            fr = []
            for i in range(56):  # the wings give way, he falls on his face or on his back
                k, j = ease(i, 0, 24) ** 1.5, ease(i, 0, 8)
                b = .05 * abs(math.sin(max(i - 24, 0) * .55)) * math.exp(-max(i - 24, 0) / 6)
                pit = (1.50 if sx > 0 else -1.46) * k
                flutter = .35 * math.sin(i * .9) * (1 - k)
                w = dict(flap=((.75 * j + flutter - (.70 * k), .85 * j - .80 * k, 1.0 * j - .92 * k), (.55 * j - flutter - .52 * k, .60 * j - .56 * k, .7 * j - .64 * k)), fold=(.25 + .20 * k, .30 + .45 * k), sweep=(.15 * k, .35 * k), twist=.5 * (1 - k)) if sx > 0 else dict(flap=((-.4 * j + .46 * k, -.5 * j + .52 * k, -.6 * j + .62 * k),) * 2, fold=(.35 + .1 * k, .30 + .25 * k), sweep=(.2 * k, .05 * k), twist=.4 * (1 - k))
                fr.append(self.pose(lift=.42 * (1 - k) - (.83 if sx > 0 else .80) * k + b, pitch=pit, roll=.3 * sx * j * (1 - k), chest=(.10 * j, .25 * sx * j), nod=-.2 * k if sx > 0 else -.1, legs=(.35 * (1 - k) + .10 * k, .6 * (1 - k) + (.05 if sx > 0 else .45) * k), knees=(.5 * (1 - k) + .15 * k, .9 * (1 - k) + (.30 if sx > 0 else .9) * k),
                                    spread=.05 + .15 * k, sword=(-.55, 1.32, .12 * (1 - k) + (.08 if sx > 0 else -.10) * k, -.75, .60, .10), off=(.52, 1.25 - .3 * k, .10 * (1 - k) + (.10 if sx > 0 else -.10) * k), **w))
            self.add(name, fr, False)


# --- eagle -------------------------------------------------------------------------------------------------------------------
class Eagle(Flyer):
    BUDGET = (7400, 2400, 700)  # a bird and a man
    SEAT = (0, 1.06, .40)

    def __init__(self, rig):
        self.wing = Wing([(0, 0, 0), (.95, .34, .04), (2.15, .42, .06), (2.95, .12, .02)], (.27, 1.76, .16), ((1, 0, 0), (0, 0, 1), (0, 1, 0)), 1.75, 1.22, "own4", "body")
        bones = [("body", None, (0, 1.50, 0)), ("neck", "body", (0, 1.62, .62)), ("tail", "body", (0, 1.52, -.88)), ("leg_l", "body", (.20, 1.22, -.12)), ("leg_r", "body", (-.20, 1.22, -.12))] + self.wing.bones()
        men = [("spine", "body", "spine_01", ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]), ("head", "spine", "neck_01", ["neck_01", "Head"]), *[r for r in MAN if r[0] in ("ur", "lr", "ul", "ll")]]
        self.rig = rig
        super().__init__(rig, men, bones, 1.0, (self.seated(), self.SEAT))

    def seated(self):
        r = self.rig
        g = r.clip("idle")[0][0].copy()
        g[:, :3, 3] -= [g[IDX["pelvis"], 0, 3], 0, g[IDX["pelvis"], 2, 3]]
        for s, sx in (("l", 1), ("r", -1)):
            r.reach(g, s, np.array([sx * .345, .52, -.06]), rot(Y, .25 * sx) @ rot(X, .35) @ g[IDX["foot_" + s], :3, :3], np.array([sx * .5, .3, 1.0]), ("thigh_", "calf_", "foot_"))
            f, b = IDX["foot_" + s], IDX["ball_" + s]
            g[b] = g[f] @ np.linalg.inv(r.bind["foot_" + s]) @ r.bind["ball_" + s]
        self.arms(g)
        return g

    def arms(self, g, q=(-.34, 1.10, .16, .05, .45, .9, 0, .05), rein=(.10, 1.02, .42)):
        """q: grip, shaft, turn and lean of the rider."""
        r = self.rig
        r.twist(g, "spine_01", rot(Y, q[6]) @ rot(X, q[7]))
        r.twist(g, "neck_01", rot(Y, -.8 * q[6]) @ rot(X, -.6 * q[7]))
        d = norm(np.array(q[3:6], float))
        r.hold(g, "r", q[:3], d, np.array([0, 0, 1.0]) if abs(d[2]) < .8 else np.array([0, -1.0, 0]), [-1, -.6, -.4])
        r.hold(g, "l", rein, [-.9, .3, .2], [0, .1, 1], [1, -.8, -.3])

    def pose(self, lift=0.0, pitch=0.0, roll=0.0, side=0.0, ahead=0.0, neck=0.0, tail=0.0, legs=(0, 0), rider=None, **wing):
        g = self.rest()
        root = moved((side, lift, ahead), rot(Z, roll) @ rot(X, pitch), self.at[0])
        for n in ("body", "neck", "tail", "leg_l", "leg_r"):
            g[self.i[n]] = root @ g[self.i[n]]
        self.turn(g, "neck", root[:3, :3] @ rot(X, neck) @ root[:3, :3].T)
        self.turn(g, "tail", root[:3, :3] @ rot(X, tail) @ root[:3, :3].T)
        for k, s in enumerate("lr"):
            self.turn(g, "leg_" + s, root[:3, :3] @ rot(X, legs[k]) @ root[:3, :3].T)
        m = self.sit.copy()
        self.arms(m, *(rider or ()))
        self.man(g, m, root)
        for s in "lr":
            q = {k: v[s == "r"] if isinstance(v, tuple) and k != "flap" else v for k, v in wing.items()}
            f = q.get("flap", (0, 0, 0))
            q["flap"] = f[s == "r"] if isinstance(f[0], tuple) else f
            self.wing.pose(self, g, root, s, **q)
        return g

    def make_clips(self):
        base = self.rig.clip("idle")[0][0].copy()
        base[:, :3, 3] -= [base[IDX["pelvis"], 0, 3], 0, base[IDX["pelvis"], 2, 3]]
        self.sit = base
        beat = Angel.beat
        n = 34
        self.add("idle", [self.pose(lift=.45 - .20 * wave(t, -.10), pitch=-.52 + .05 * wave(t), neck=.48 - .06 * wave(t, .1), tail=.30 + .10 * wave(t, .3), legs=(-.10 + .08 * wave(t, .4), .05 + .08 * wave(t, .3)), rider=((-.34, 1.14 + .01 * wave(t), .16, .05, .35, .9, 0, .32),), twist=.25, **beat(t, .58, .12)) for t in np.arange(n) / n], True)
        n = 30
        self.add("run", [self.pose(lift=.30 - .10 * wave(t, -.1), pitch=.02 + .03 * wave(t), neck=-.05 * wave(t), tail=-.04 + .06 * wave(t, .3), legs=(1.25, 1.30), rider=((-.34, 1.08, .20, .05, .12, 1, 0, .22),), **beat(t, .46, .10)) for t in np.arange(n) / n], True)
        fr = []
        for i in range(33):  # stoop: wings half closed, talons and lance ahead
            k, up = ease(i, 3, CONTACT - 1) * (1 - ease(i, 24, 32)), ease(i, 0, 4) * (1 - ease(i, 5, 10))
            q = np.array((-.34, 1.08, .20, .05, .12, 1, 0, .22)) * (1 - k) + np.array((-.30, 1.02, .30, .05, -.10, 1, .15, .48)) * k
            fr.append(self.pose(lift=.30, pitch=-.12 * up + .10 * k, neck=.10 * k, tail=-.05, legs=(1.28 - 1.75 * k,) * 2, rider=(tuple(q),), flap=(.10 + .5 * up, .12 + .6 * up, .10 + .7 * up), fold=.08 + .50 * k, sweep=.22 * k, spread=.1 - .3 * k))
        self.add("dash", fr, False)
        for name, sx in (("hit_a", 1), ("hit_b", -1)):
            fr = []
            for i in range(24):
                k, b = math.exp(-i / 6) * min(i / 2, 1), beat(i / 24, .45)
                b["fold"] += .25 * k
                fr.append(self.pose(lift=.40 - .30 * k, side=-.2 * sx * k, pitch=-.45 - .2 * k, roll=.40 * sx * k, neck=.4 + .5 * k, tail=.3 + .4 * k, legs=(-.1 - .5 * k, .05 - .4 * k), rider=((-.38, 1.16, .10, -.2, .6, .7, .4 * sx * k, .3 - .5 * k),), twist=.25, **b))
            self.add(name, fr, False)
        fr = []
        for i in range(60):
            k, d = ease(i, 0, 9) * (1 - ease(i, 26, 46)), ease(i, 4, 22) * (1 - ease(i, 30, 52))
            b = beat(i / 15 if i > 24 else .2, .7 * (1 - k))
            b["fold"] = b["fold"] * (1 - k) + .45 * k
            fr.append(self.pose(lift=.45 - .85 * d, pitch=-.5 - .25 * k, roll=.75 * k, side=-.4 * k, neck=.5 + .3 * k, tail=.3 + .5 * k, legs=(-.1 - .4 * k, -.6 * k), rider=((-.40, 1.16, .06, -.3, .7, .5, .3 * k, .3 - .4 * k),), twist=.25 * (1 - k), **b))
        self.add("tumble", fr, False)
        for name, sx in (("death_a", 1), ("death_b", -1)):
            fr = []
            for i in range(60):  # comes down on the breast, one wing under it
                k, j = ease(i, 0, 25) ** 1.5, ease(i, 0, 8)
                b, fl = .07 * abs(math.sin(max(i - 25, 0) * .5)) * math.exp(-max(i - 25, 0) / 6), .3 * math.sin(i * .8) * (1 - k)
                near_, far = (.55 * j + fl - .92 * k, .7 * j - 1.0 * k, .8 * j - 1.02 * k), (.55 * j - fl - .10 * k, .6 * j - .30 * k, .7 * j - .52 * k)
                fr.append(self.pose(lift=.45 * (1 - k) - .98 * k + b, pitch=-.5 * (1 - k) + .05 * k, roll=.42 * sx * k, side=-.2 * sx * k, neck=.5 * (1 - k) + .38 * k, tail=.3 * (1 - k) + .10 * k, legs=(1.35 * k, 1.1 * k),
                                    rider=((-.42, 1.02, .22, -.5, .1, .8, .35 * sx * j, .3 + .85 * k), (.24, .98, .42)), flap=(near_, far) if sx < 0 else (far, near_), fold=(.12 + .10 * k, .15 + .45 * k), sweep=(.1 * k, .25 * k)))
            self.add(name, fr, False)

    def tail_feathers(self, lod):
        ps, w, n = [], self.w("tail"), pick(lod, 11, 7, 3)
        for j in range(n):
            a = (j - (n - 1) / 2) / ((n - 1) / 2)
            ps.append(feather(V(.10 * a, 1.52 - .012 * abs(a) * 2, -.86), V(.48 * a, -.06, -1), V(0, 1, 0), 1.18 - .12 * a * a, .25 * pick(lod, 1, 1.4, 2.8), 3 + j % 2, "own4", lod, lambda t: w(np.zeros((1, 3)))[0], curve=.05))
        for j in range(pick(lod, 7, 4, 0)):
            a = (j - (pick(lod, 7, 4) - 1) / 2) / 3
            ps.append(feather(V(.10 * a, 1.58, -.72), V(.45 * a, -.10, -1), V(0, 1, 0), .62, .24, 5, "own4", 1, lambda t: w(np.zeros((1, 3)))[0], curve=.05, both=False))
        return ps


# --- vampire ------------------------------------------------------------------------------------------------------------------
class Vampire(Flyer):
    HOMES = [(1.15, 1.75, .35), (-1.25, 1.20, .20), (.95, .55, -.55), (-.90, 2.15, -.45), (.10, 2.45, -.70)]

    def __init__(self, rig):
        more = [("c_l", "spine", (.13, 1.43, -.13)), ("c_r", "spine", (-.13, 1.43, -.13))]
        for k, at in enumerate(self.HOMES):
            more += [(f"b{k}l", "pelvis", at), (f"b{k}r", "pelvis", at)]
        super().__init__(rig, MAN, more, 1.06)

    def pose(self, lift=.30, pitch=0.0, roll=0.0, side=0.0, ahead=0.0, legs=(.1, .3), knees=(.25, .7), right=(-.42, 1.05, .25), left=(.42, 1.05, .25), claw=(0, -.3, 1), chest=(0, 0), nod=0.0, spread=.04, cape=((0, 0, 0), (0, 0, 0)), bats=None):
        """cape: turn of each half around x, y, z. bats: (place, yaw, flap, size) of each flight."""
        r = self.rig
        g = r.base_pose.copy()
        r.twist(g, "spine_01", rot(X, chest[0]) @ rot(Y, chest[1]))
        r.twist(g, "neck_01", rot(X, nod) @ rot(Y, -.7 * chest[1]))
        for k, (s, sx) in enumerate((("l", 1), ("r", -1))):
            r.twist(g, "thigh_" + s, rot(Z, sx * spread) @ rot(X, -legs[k]))
            r.twist(g, "calf_" + s, rot(X, knees[k]))
            r.twist(g, "foot_" + s, rot(X, .8))
            r.hold(g, s, (left, right)[k], [-sx * .8, .5, .3], claw, [sx, -.4, -.5])
        out = self.rest()
        root = moved((side, lift, ahead), rot(Z, roll) @ rot(X, pitch), (0, 1.0, 0))
        self.man(out, g, root)
        d = self.delta(out, "spine")
        for k, (s, sx) in enumerate((("l", 1), ("r", -1))):
            i, q = self.i["c_" + s], cape[k]
            m = moved((0, 0, 0), rot(Y, sx * q[1]) @ rot(Z, sx * q[2]) @ rot(X, q[0]), self.at[i])
            out[i] = d @ m @ self.rest()[i]
        for k, (at, yaw, flap, size, bank) in enumerate(bats):
            for s, sx in (("l", 1), ("r", -1)):
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = rot(Y, yaw) @ rot(Z, bank) @ rot(Z, sx * flap) * size, at
                out[self.i[f"b{k}{s}"]] = m
        return out

    def flock(self, t, how="round", k=0.0):
        """Places of the five flights of bats at the share t of the clip."""
        out = []
        for j, h in enumerate(self.HOMES):
            a, way = 2 * math.pi * (t * (1 if j < 4 else 2) + j * .21), 1 if j % 2 else -1
            flap = .15 + .75 * wave(t * 5 + j * .31)
            r, y = 1.15 + .22 * (j % 3), h[1] + .16 * wave(t * 2 + j * .3)
            ring = np.array([r * math.sin(a * way), y, r * .85 * math.cos(a * way)])
            yaw = a * way + (math.pi / 2) * way
            ahead = np.array([h[0] * (1 + .10 * wave(t + j * .2)), h[1] * .75 + .2 + .14 * wave(t * 2 + j * .37), h[2] - .25 + .20 * wave(t + j * .4)])
            if how == "round":
                out.append((ring, yaw, flap, 1.0, -.35 * way))
            elif how == "ahead":
                out.append((ahead, .12 * wave(t + j * .3), flap, 1.0, .1 * wave(t, j * .2)))
            elif how == "swirl":  # a tight drill around him in the dash
                b = a * 2
                tight = np.array([.75 * math.sin(b), 1.25 + .75 * math.cos(b), .9 - .45 * j])
                out.append((ahead * (1 - k) + tight * k, .15 * math.cos(b), flap, 1.0, -b * k if k > .99 else 0.0))
            else:  # scatter into the sky and are gone
                far = ring + np.array([1.6 * way + .8 * math.sin(j), 2.6 + .5 * j, -1.2 + .6 * j]) * k
                out.append((far, yaw * (1 - k) + 1.2 * way * k, flap, max(1 - k ** 3, .0001), 0.0))
        return out

    def make_clips(self):
        r = self.rig
        r.base_pose = r.clip("idle")[0][0].copy()
        n = 90
        sway = lambda t, a: tuple((.10 + a * wave(t * 3 + p), .12 + a * .8 * wave(t * 3 + p + .1), .04 + .5 * a * wave(t * 3 + p + .2)) for p in (0, .07))
        self.add("idle", [self.pose(lift=.34 + .06 * wave(t * 2), pitch=.04, chest=(-.12, 0), nod=.10, legs=(.05, .30 + .04 * wave(t * 2)), knees=(.20, .75 + .06 * wave(t * 2, .2)), right=(-.50, 1.02 + .03 * wave(t * 2), .22), left=(.50, 1.04 + .03 * wave(t * 2, .3), .22), cape=sway(t, .14), bats=self.flock(t)) for t in np.arange(n) / n], True)
        n = 60
        self.add("run", [self.pose(lift=.30 + .05 * wave(t * 2), pitch=1.05, chest=(-.12, 0), nod=-.70, legs=(.02, .10), knees=(.10, .30), right=(-.34, .92, .0), left=(.34, .92, .0), cape=tuple((-.16 + .16 * wave(t * 3 + p), -.10, .10 + .14 * wave(t * 3 + p + .15)) for p in (0, .05)), bats=self.flock(t, "ahead")) for t in np.arange(n) / n], True)
        fr = []
        for i in range(33):
            k = ease(i, 3, CONTACT - 1) * (1 - ease(i, 24, 32))
            fr.append(self.pose(lift=.30, pitch=1.05 + .40 * k, chest=(-.12, 0), nod=-.7, legs=(.02, .0), knees=(.10, .10), right=(-.34 + .18 * k, .92 + .85 * k, .10 * k), left=(.34 - .18 * k, .92 + .85 * k, .10 * k), claw=(0, -.3 + 1.3 * k, 1), cape=((-.16 + .05 * wave(i / 6), .30 * k, -.75 * k),) * 2, bats=self.flock(i / 33, "swirl", k)))
        self.add("dash", fr, False)
        for name, sx in (("hit_a", 1), ("hit_b", -1)):
            fr = []
            for i in range(24):
                k = math.exp(-i / 6) * min(i / 2, 1)
                fr.append(self.pose(lift=.34 - .2 * k, side=-.15 * sx * k, pitch=.04 - .5 * k, roll=.35 * sx * k, chest=(-.12 + .5 * k, .5 * sx * k), nod=.4 * k, legs=(.05 + .6 * k, .3 + .3 * k), right=(-.50, 1.02 + .3 * k, .22), left=(.50, 1.04 + .2 * k, .22), cape=((.10 + .6 * k, .1, .1 + .4 * k),) * 2, bats=self.flock(i / 90)))
            self.add(name, fr, False)
        fr = []
        for i in range(60):
            k, d = ease(i, 0, 9) * (1 - ease(i, 28, 48)), ease(i, 4, 22) * (1 - ease(i, 32, 54))
            fr.append(self.pose(lift=.34 - .70 * d, ahead=-.5 * k, pitch=.04 - 1.1 * k, chest=(-.12 + .6 * k, .2 * k), nod=.3 * k, legs=(.05 + 1.1 * k, .3 + .8 * k), knees=(.2 + .4 * k, .75), right=(-.55, 1.02 + .35 * k, .22), left=(.55, 1.04 + .35 * k, .22), cape=((.10 + .7 * k, .1, .1 + .5 * k),) * 2, bats=self.flock(i / 90)))
        self.add("tumble", fr, False)
        for name, sx in (("death_a", 1), ("death_b", -1)):
            fr = []
            for i in range(64):
                k, j = ease(i, 2, 27) ** 1.5, ease(i, 0, 9)
                b = .04 * abs(math.sin(max(i - 27, 0) * .55)) * math.exp(-max(i - 27, 0) / 6)
                z = .10 if sx > 0 else -.08
                fr.append(self.pose(lift=.34 * (1 - k) - (.84 if sx > 0 else .80) * k + b, pitch=(1.50 if sx > 0 else -1.47) * k, roll=.25 * sx * j * (1 - k), chest=(.1 * j, .2 * sx * j), nod=-.1, legs=(.4 * j * (1 - k) + .05, .5 * j * (1 - k) + (.0 if sx > 0 else .4) * k), knees=(.2, .75 * (1 - k) + (.2 if sx > 0 else .8) * k), spread=.04 + .14 * k,
                                    right=(-.55, 1.02 + .40 * j, .22 * (1 - k) + z * k), left=(.58, 1.04 + .10 * j, .22 * (1 - k) + z * k), cape=((.10 + .5 * j * (1 - k) - (.02 if sx > 0 else .10) * k, .1 * (1 - k) + (-.05 if sx > 0 else .05) * k, .25 * k),) * 2, bats=self.flock(i / 90, "scatter", ease(i, 4, 56))))
            self.add(name, fr, False)

    def bats(self, lod):
        """Three bats in each flight, one behind the other: they roll around the same axis."""
        ps, E = [], np.eye(len(BONES))
        for k, h in enumerate(self.HOMES):
            l, r_ = E[self.i[f"b{k}l"]], E[self.i[f"b{k}r"]]
            for j in range(pick(lod, 3, 2, 1)):
                o, q = V(*h) + V(0, .10 * (j == 1) - .06 * (j == 2), -.52 * j + .4), (1.0, .82, .9)[j] * pick(lod, 1, 1, 1.35)
                both = lambda v: np.tile((l + r_) / 2, (len(v), 1))
                if lod < 2:
                    ps.append(skin(S.lathe([(0, -.13 * q), (.050 * q, -.05 * q), (.058 * q, .03 * q), (.030 * q, .10 * q), (.048 * q, .14 * q), (0, .20 * q)], pick(lod, 6, 4), "black", smooth=70), both))
                    ps[-1]["v"] = ps[-1]["v"][:, [0, 2, 1]] * [1, 1, 1] + o
                    ps[-1]["f"], ps[-1]["uv"] = ps[-1]["f"][:, ::-1], ps[-1]["uv"][:, ::-1]
                    if lod == 0:
                        for sx in (-1, 1):
                            ps.append(spike(o + V(sx * .026, .030, .13) * q, o + V(sx * .048, .105, .125) * q, .020 * q, "black", both, 3))
                            ps.append(skin(lit(S.lathe([(0, -.009), (.009, 0), (0, .009)], 3, "leaf", center=o + V(sx * .020, .018, .185) * q)), both))
                for sx, own in ((1, l), (-1, r_)):
                    P = lambda x, y, z: o + V(sx * x, y, z) * q
                    wrist, ends = P(.24, .05, .10), [P(.56, .0, -.02), P(.45, -.01, -.20), P(.25, -.015, -.23), P(.03, 0, -.12)]
                    v = [P(.03, .02, .06), wrist] + ends
                    f = [(0, 5, 1)]
                    for a in range(3):
                        if lod == 2:
                            f.append((1, 3 + a, 2 + a))
                            continue
                        v.append((ends[a] + ends[a + 1]) / 2 * .72 + wrist * .28)  # skin hangs in arcs between the fingers
                        m = len(v) - 1
                        f += [(1, m, 2 + a), (1, 3 + a, m)]
                    v, f = np.array(v), np.array(f)
                    if sx > 0:
                        f = f[:, ::-1]
                    c = V(0, .006, 0)
                    v2, f2 = np.vstack([v + c, v - c]), np.vstack([f[:, ::-1], f + len(v)])
                    p = S.piece(v2, f2, np.zeros((len(f2), 3, 2)), "leaf", smooth=30)
                    p["uv"] = planar(p, "black")
                    x = np.clip(np.abs(v2[:, 0] - o[0]) / (.07 * q), 0, 1)[:, None]
                    p["w"] = own * (.5 + .5 * x) + (r_ if sx > 0 else l) * (.5 - .5 * x)
                    ps.append(keep(p))
        return ps

    def cape(self, lod):
        """A cape cut like the wings of a bat, with ribs of bone: black without, blood red within."""
        ps, E = [], np.eye(len(BONES))
        k, m = pick(lod, 5, 3, 1), pick(lod, 6, 3, 2)
        for s, sx in (("l", 1), ("r", -1)):
            root = V(.10 * sx, 1.47, -.15)
            ends = [V(1.62 * sx, 1.98, -.34), V(1.72 * sx, 1.22, -.46), V(1.40 * sx, .52, -.50), V(.86 * sx, .08, -.48), V(.0, .02, -.40)]
            bow = lambda a, b, t: a + (b - a) * t + V(0, .16 * math.sin(math.pi * t) * (abs(b[0]) / 1.7), -.10 * math.sin(math.pi * t))
            rows = []
            for a in range(4):
                for j in range(k + (a == 3)):
                    u = j / k
                    r = []
                    for t in np.linspace(0, 1, m + 1):
                        p, q = bow(root, ends[a], t), bow(root, ends[a + 1], t)
                        c = p * (1 - u) + q * u
                        r.append(c + (root - c) * .16 * math.sin(math.pi * u) * t ** 2 + V(0, 0, -.05 * math.sin(math.pi * u) * t))
                    rows.append(r)
            rows = np.array(rows)
            c_, sp = E[self.i["c_" + s]], E[self.i["spine"]]

            def w(v):
                t = np.clip(np.abs(v[:, :1]) / .42, 0, 1)
                return c_ * t + sp * (1 - t)
            for off, mat, turn in ((0, "black", sx < 0), (.014, "leaf", sx > 0)):
                x = rows + V(0, 0, off)
                p = S.grid(x[:, ::-1] if turn else x, mat, closed=False, smooth=70)
                ps.append(keep(skin(p, w)))
            for a in range(pick(lod, 4, 4, 0)):
                path = [bow(root, ends[a], t) + V(0, 0, -.012) for t in np.linspace(0, 1.03, pick(lod, 6, 4))]
                ps.append(keep(skin(sweep(path, np.linspace(.022, .006, len(path)), pick(lod, 5, 3), "bone", "Head"), w)))
        return ps
