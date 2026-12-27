"""What makes the units differ from each other: proportions, stance, gait, trailing robes, baked shade.
All men are modelled on one skeleton at 1.8 m. A form stretches the finished mesh and its bones, then makes the unit's own set of clips."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from rig import BONES, CONTACT, IDX, PARENT, globals_of, join, locals_of, mix, norm, retime, rot, swing

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
N = len(BONES)
ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
SUFFER = ["hit_front", "hit_head", "hit_left", "hit_right", "hit_back", "knockdown", "death_forward", "death_twist", "death_thrown", "death_crumple"]
SIDES = (("l", 1), ("r", -1))
LEGS = [IDX[b + s] for b in ("thigh_", "calf_", "foot_", "ball_") for s in "lr"]
ARMS = [IDX[b + s] for b in ("clavicle_", "upperarm_", "lowerarm_", "hand_") for s in "lr"]
# Units without legs: their leg bones carry two chains of cloth instead, the gown (left) and the cape or train behind (right).
KNOTS = np.array([1.02, .77, .52, .27, .02])
CHAIN = {s: [IDX[b + s] for b in ("thigh_", "calf_", "foot_", "ball_")] for s in "lr"}


class Form:
    """hips, belly, chest: (width, height, depth) of the trunk. arm, leg: (length, thickness). hunch and neck: bend forward, back. stance: metres the feet stand wider.
    swing: how far the feet swing. sway, bob, breath, lean: movement of the trunk. speed: metres a second in the size of the model. heft: how deep blows drive the body.
    veil: no legs, robes trail; the number is the height it floats at. hover: floats on legs, see float."""

    def __init__(self, hips=(1, 1, 1), belly=(1, 1, 1), chest=(1, 1, 1), neck_=1.0, head=1.0, arm=(1, 1), fore=None, leg=(1, 1), foot=1.0, shoulder=1.0, hunch=0.0, neck=None, stance=0.0, swing=1.0,
                 sway=0.0, bob=0.0, breath=.012, lean=0.0, speed=4.0, heft=0.0, veil=None, idle=None, two=False, slow=1.0, limp=0.0, wind=1.0, hover=None):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})
        fore = fore or arm
        s = np.ones((N, 3))
        s[IDX["pelvis"]], s[IDX["spine_01"]], s[IDX["spine_02"]], s[IDX["spine_03"]] = hips, belly, (np.array(belly, float) + chest) / 2, chest
        s[IDX["neck_01"]], s[IDX["Head"]] = neck_, head
        for q in "lr":
            s[IDX["clavicle_" + q]] = (shoulder, arm[1], arm[1])
            s[IDX["upperarm_" + q]], s[IDX["lowerarm_" + q]] = (arm[0], arm[1], arm[1]), (fore[0], fore[1], fore[1])
            s[IDX["thigh_" + q]] = s[IDX["calf_" + q]] = (leg[1], leg[0], leg[1])
            s[IDX["foot_" + q]] = s[IDX["ball_" + q]] = foot
        self.s = s

    def fit(self, rig):
        """Bones of this body: joints before and after, in the T pose."""
        if hasattr(self, "p0"):
            return self
        self.rig, self.r = rig, np.array([rig.bind[b][:3, :3] for b in BONES])
        p = np.array([rig.bind[b][:3, 3] for b in BONES])
        if self.veil is not None:
            for q, z in (("l", -.03), ("r", -.17)):
                for k, i in enumerate(CHAIN[q]):
                    p[i], self.r[i] = (0, KNOTS[k], z), np.eye(3)
                    self.s[i] = (self.leg[1], self.leg[0], self.leg[1])
        q = p.copy()
        for i in range(2, N):
            q[i] = q[PARENT[i]] + self.s[PARENT[i]] * (p[i] - p[PARENT[i]])
        f = IDX["foot_l"]
        if self.veil is None:
            q[1:, 1] += p[f][1] * self.foot - q[f][1]
        else:
            q[1:, 1] += self.veil - (q[IDX["ball_l"]][1] - .25 * self.leg[0])
        self.p0, self.p1, self.k = p, q, q[1][1] / p[1][1]
        self.bind, self.inv = {}, {}
        for i, b in enumerate(BONES):
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = self.r[i], q[i]
            self.bind[b], self.inv[b] = m, np.linalg.inv(m)
        return self

    def mesh(self, d):
        """Stretches a packed mesh along with the bones."""
        v, n = 0, 0
        for c in range(2):
            j, w = d["j"][:, c], d["w"][:, c:c + 1]
            v = v + w * (self.p1[j] + self.s[j] * (d["pos"] - self.p0[j]))
            n = n + w * d["nor"] / self.s[j]
        d["pos"], d["nor"] = v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        return d

    # --- clips ---------------------------------------------------------------------------------------------------------------
    def move(self, m):
        """A clip of the common skeleton on the bones of this body."""
        loc = locals_of(m)
        for i in range(2, N):
            r = self.r[PARENT[i]]
            loc[:, i, :3, 3] = loc[:, i, :3, 3] @ (r.T @ np.diag(self.s[PARENT[i]]) @ r).T
        g = globals_of(loc)
        old, a0, a1 = m[:, 1, :3, 3], self.rig.bind["foot_l"][1, 3], (self.p1[IDX["foot_l"]][1] if self.veil is None else self.rig.bind["foot_l"][1, 3])
        new = np.c_[old[:, 0] * self.k, (old[:, 1] - a0) * self.k + a1, old[:, 2] * self.k]
        g[:, 1:, :3, 3] += (new - g[:, 1, :3, 3])[:, None]
        return g

    def feet(self, g, at, turn=None):
        """Puts both ankles where they belong and bends the knees."""
        for s, sx in SIDES:
            f, b = IDX["foot_" + s], IDX["ball_" + s]
            rel = np.linalg.inv(g[f]) @ g[b]
            knee = g[IDX["calf_" + s], :3, 3] - (g[IDX["thigh_" + s], :3, 3] + g[f, :3, 3]) / 2
            pole = knee + g[1, :3, :3] @ self.r[1].T @ np.array([sx * .10, 0, .25])
            self.rig.reach(g, s, at[s], g[f, :3, :3].copy(), pole, ("thigh_", "calf_", "foot_"))
            g[b] = g[f] @ rel

    def stand(self, m, extra, bent=True, two=False):
        """extra(i): (bend, roll, turn of the trunk, move of the hips (3), nod of the head, factor of the arms' way). Hands and feet stay where the clip has them."""
        out, rig = self.move(m), self.rig
        for i, g in enumerate(out):
            up = ease(m[i, IDX["spine_03"], :3, :3] @ self.rig.bind["spine_03"][:3, :3].T @ np.array([0, 1.0, 0]) @ np.array([0, 1.0, 0]), .35, .85)
            bend, roll, turn, hips, nod = extra(i)
            c0 = m[i, IDX["spine_03"], :3, 3]
            hand = {s: (m[i, IDX["hand_" + s]].copy(), m[i, IDX["lowerarm_" + s], :3, 3].copy()) for s in "lr"}
            grip = np.linalg.inv(m[i, IDX["hand_r"]]) @ m[i, IDX["hand_l"]]
            if self.veil is None:
                mid = g[1, :3, 3]
                at = {}
                for s, sx in SIDES:
                    p = g[IDX["foot_" + s], :3, 3].copy()
                    side = g[1, :3, :3] @ self.r[1].T @ np.array([sx, 0, 0])
                    p += side * [1, 0, 1] * self.stance * up
                    at[s] = p
            g[1:, :3, 3] += np.array(hips) * up
            if self.veil is None:
                self.feet(g, at)
            if not bent or up < .01:
                continue
            b = (self.hunch + bend) * up
            side = g[1, :3, :3] @ self.r[1].T  # way the hips face
            tw = lambda bone, r: rig.twist(g, bone, side @ r @ side.T)
            tw("spine_01", rot(Y, turn * up) @ rot(X, .45 * b) @ rot(Z, roll * up))
            tw("spine_03", rot(X, .55 * b) @ rot(Z, -.4 * roll * up))
            tw("neck_01", rot(X, .15 * b) @ rot(Y, -.7 * turn * up))
            tw("Head", rot(X, (-(1.0 if self.neck is None else self.neck) * b + nod * up)) @ rot(Z, -.5 * roll * up))
            c1 = g[IDX["spine_03"], :3, 3]
            far = self.arm[0]
            for s in "rl":
                h, e = hand[s]
                sh0, sh1 = m[i, IDX["upperarm_" + s], :3, 3], g[IDX["upperarm_" + s], :3, 3]
                if s == "l" and two:
                    t = g[IDX["hand_r"]] @ grip
                    self.rig.reach(g, s, t[:3, 3], t[:3, :3], e - (sh0 + h[:3, 3]) / 2 + [.05, -.05, 0], ("upperarm_", "lowerarm_", "hand_"))
                    continue
                near = c1 + (h[:3, 3] - c0) * far
                t = near * .5 + (sh1 + (h[:3, 3] - sh0) * far) * .5
                rig.reach(g, s, t, h[:3, :3].copy(), e - (sh0 + h[:3, 3]) / 2 + g[IDX["spine_03"], :3, :3] @ self.r[IDX["spine_03"]].T @ np.array([(1 if s == "l" else -1) * .05, -.05, -.02]), ("upperarm_", "lowerarm_", "hand_"))
        return out

    def gait(self, run, walk):
        """A gait that fits the speed: between walk and run, feet that do not slide, arms of the run."""
        v = self.speed * self.slow / self.k
        k = float(np.clip((v - .9) / 5.0, 0, 1))
        n = 34

        def beat(m, n):
            m = np.concatenate([m, m[:1]])
            return retime(m, [(0, 0), (len(m) - 1, n)], n)
        a = beat(run, n)
        if k < 1:
            b = mix(beat(walk, n), a, np.full(n, k))
            loc, arm = locals_of(b), locals_of(a)
            loc[:, ARMS] = arm[:, ARMS]
            a = globals_of(loc)
        if self.swing != 1:
            for g in a:
                for s, _ in SIDES:
                    f, b = IDX["foot_" + s], IDX["ball_" + s]
                    rel, p = np.linalg.inv(g[f]) @ g[b], g[f, :3, 3].copy()
                    p[2], p[1] = g[1, 2, 3] + (p[2] - g[1, 2, 3]) * self.swing, .086 + (p[1] - .086) * self.swing
                    self.rig.reach(g, s, p, g[f, :3, :3].copy(), np.array([0, 0, 1.0]), ("thigh_", "calf_", "foot_"))
                    g[b] = g[f] @ rel
        for g in a:  # nobody sails through the air
            g[1:, 1, 3] -= (.6 if self.heft < 1 else .85) * max(min(g[IDX["ball_" + s], 1, 3] for s in "lr") - .015, 0)
        z = np.concatenate([a, a[:1]])[:, IDX["ball_l"], :3, 3]
        low = z[:-1, 1] < z[:, 1].min() + .025
        per = -np.diff(z[:, 2])[low].mean() * self.k  # way in one frame
        return beat(a, int(np.clip(round(n * per / (self.speed * self.slow / 30)), 22, 52)))

    def clips(self, rig, base, states, more=()):
        """name of the state -> (skin matrices, looped, globals), for all 16 states and then more."""
        self.fit(rig)
        made, out = {}, []
        for st, name in enumerate(list(states) + SUFFER + list(more)):
            if name in made:
                out.append(name)
                continue
            m, loop = base[name]
            two = self.two and st < 6
            if st == 1:
                m = m if self.veil is not None or self.hover else self.gait(m, base["walk"][0])
                w = 2 * np.pi / len(m)
                g = self.stand(m, lambda i: (self.lean + .02 * np.sin(2 * i * w), self.sway * np.sin(i * w + .3), .5 * self.sway * np.sin(i * w + 1.0), (.10 * self.sway * np.sin(i * w), self.bob * (np.sin(2 * i * w) - 1) - self.limp * (1 + np.sin(i * w)), 0), .04 * np.sin(2 * i * w - .8) + .3 * self.lean), two=two)
            elif st == 0:
                m = m if len(m) > 50 else np.concatenate([m] * 2)
                w, b = 2 * np.pi / len(m), self.breath
                g = self.stand(m, self.idle or (lambda i: (1.5 * b * np.sin(2 * i * w), .8 * b * np.sin(i * w), 2 * b * np.sin(i * w + 1), (b * np.sin(i * w), .25 * b * (np.sin(2 * i * w) - 1), 0), -1.2 * b * np.sin(2 * i * w - .9))), two=two)
            elif st < 6:  # the weight goes into the blow
                h = self.heft
                g = self.stand(m, lambda i: ((lambda back, hit: (-.10 * h * back + .16 * h * hit, 0, 0, (0, -.10 * h * hit - .03 * h * back, -.07 * h * back + .13 * h * hit), .10 * h * hit))(ease(i, 0, 7) * (1 - ease(i, 8, CONTACT)), ease(i, 8, CONTACT + 1) * (1 - ease(i, CONTACT + 6, len(m) - 2)))), two=two)
            else:
                g = self.stand(m, lambda i: (0, 0, 0, (0, 0, 0), 0))
            if self.hover and st < 6:
                g = self.float(g, st, loop)
            made[name] = [g, loop]
            out.append(name)
        self.ground(made)
        if self.veil is not None:
            for n, q in made.items():
                q[0] = self.trail(q[0], q[1], n == states[1])
        inv = np.array([self.inv[b] for b in BONES])
        return out, {n: (g @ inv, loop, g) for n, (g, loop) in made.items()}

    def float(self, out, st, loop):
        """Hangs in the air on legs that trail close together, toes down. hover: height of the toes when it stands and when it moves."""
        n = len(out)
        for i, g in enumerate(out):
            a = 2 * np.pi * i / n if loop else 0.0
            face = g[1, :3, :3] @ self.r[1].T
            yaw = rot(Y, np.arctan2(face[0, 2], face[2, 2]))
            at, run = {}, st == 1
            for s, sx in SIDES:
                f, b = IDX["foot_" + s], IDX["ball_" + s]
                t, c = g[IDX["thigh_" + s], :3, 3], g[IDX["calf_" + s], :3, 3]
                L = np.linalg.norm(c - t) + np.linalg.norm(g[f, :3, 3] - c)
                sway = np.sin(a - .9 + .5 * sx)
                down, back = ((.92, -.34) if s == "l" else (.83, -.37)) if run else ((.965, -.05) if s == "l" else (.90, -.17))
                at[s] = t + yaw @ np.array([sx * .055 - (t - g[1, :3, 3]) @ yaw[:, 0], -down * L, (back + (.030 if run else .018) * sway) * L])
                rel = np.linalg.inv(g[f]) @ g[b]
                g[f, :3, :3] = yaw @ rot(X, (1.05 if run else .62) + .06 * sway) @ self.r[f]
                g[b] = g[f] @ rel
            self.feet(g, at)
            low = min(g[IDX["ball_" + s], 1, 3] for s in "lr") - .07 * self.k
            g[1:, 1, 3] += self.hover[run] + (.035 if run else .022) * np.sin(a) - low
        return out

    def ground(self, made):
        """No body under the ground, and none that lies in the air."""
        d = self.probe
        hand = np.isin(d["j"][np.arange(len(d["j"])), d["w"].argmax(1)], [IDX["hand_l"], IDX["hand_r"]] + (LEGS if self.veil is not None else []) + [IDX["lowerarm_l"]])
        pos, j, w = np.c_[d["pos"], np.ones(len(d["pos"]))][~hand], d["j"][~hand], d["w"][~hand]
        inv = np.array([self.inv[b] for b in BONES])
        for name, q in made.items():
            g = q[0]
            sk = g @ inv
            low = np.array([(w[:, 0] * np.einsum("vj,vj->v", s[j[:, 0], 1], pos) + w[:, 1] * np.einsum("vj,vj->v", s[j[:, 1], 1], pos)).min() for s in sk])
            floor = -.012 if self.veil is None else .0
            up = np.maximum(floor - low, 0)
            lying = ease(-g[:, IDX["spine_03"], 1, 3] / (self.k * 1.31), -.45, -.25) if "death" in name or name == "knockdown" else 0
            up = up * (1 - lying) + (floor - low) * lying
            pad = np.pad(up, 3, "edge")
            up = np.maximum(np.convolve(pad, np.array([1, 2, 3, 4, 3, 2, 1]) / 16, "valid"), up if "death" in name or name == "knockdown" else 0)
            g[:, 1:, 1, 3] += up[:, None]

    # --- cloth that trails ---------------------------------------------------------------------------------------------------
    def trail(self, m, loop, run):
        """Lets both chains hang from the hips and swing as the body moves; the feet of the common clips are forgotten."""
        n, dt = len(m), 1 / 30
        t = np.concatenate([m] * 4) if loop else np.concatenate([np.repeat(m[:1], 40, 0), m])
        L = .25 * self.leg[0] * np.ones(4)
        rest = {s: self.p1[CHAIN[s][0]] - self.p1[1] for s in "lr"}
        out, pos, old = m.copy(), {}, {}
        for i, g in enumerate(t):
            face = g[1, :3, :3] @ self.r[1].T
            yaw = np.arctan2(face[0, 2], face[2, 2])
            h = g[1, 1, 3] / self.p1[1][1]
            stand = ease(face[1, 1], .5, .9)
            q = 1 - stand * (1 - np.clip((g[1, 1, 3] + rest["l"][1] - .035) / L.sum(), .35, 1))  # a lowered body folds its robe instead of pushing it into the ground
            links = L * q
            for s in "lr":
                top = g[1, :3, 3] + face @ rest[s]
                back = rot(Y, yaw) @ np.array([0, 0, -1.0])
                if s not in pos:
                    pos[s] = np.array([top + [0, -L[0] * k, 0] for k in range(5)])
                    old[s] = pos[s].copy()
                p, o = pos[s], old[s]
                wave = np.array([.9 * np.sin(2 * np.pi * i / n * (2 if run else 1) - .9 * k + (1 if s == "r" else 0)) for k in range(5)])[:, None] if loop else np.zeros((5, 1))
                k = np.arange(5)[:, None] / 4
                wind = back * (11.0 * self.wind if run else .4 if s == "l" else .7) * k + rot(Y, yaw) @ np.array([1.0, 0, 0]) * wave * (2.6 if run else 1.5) * k
                v = (p - o) * .90
                old[s] = p.copy()
                p = p + v + (np.array([0, -9.8, 0]) + wind) * dt * dt * 1.0
                for _ in range(6):
                    p[0] = top
                    p[:, 1] = np.maximum(p[:, 1], .03 + .09 * (1 - stand))
                    for a in range(4):
                        d = p[a + 1] - p[a]
                        d = d / max(np.linalg.norm(d), 1e-6) * links[a] - d
                        p[a + 1] += d * (1 if a == 0 else .5)
                        if a: p[a] -= d * .5
                p[0] = top
                pos[s] = p
                f = i - (len(t) - n)
                if f >= 0:
                    flat = face if h > .5 else rot(Y, yaw)
                    for a, b in enumerate(CHAIN[s]):
                        d = norm(p[a + 1] - p[a])
                        out[f, b] = np.eye(4)
                        out[f, b, :3, :3] = swing(np.array([0, -1.0, 0]), d) @ rot(Y, yaw) @ np.diag([1, q, 1])
                        out[f, b, :3, 3] = p[a]
        return out


def veil(ps, cape=()):
    """Gives everything that hangs below the belt to the two chains. cape: numbers of the pieces that hang from the back."""
    out = []
    for n, x in enumerate(ps):
        p, t = x if isinstance(x, tuple) else (x, None)
        w = p["w"]
        if w[:, LEGS].sum() > 0:
            w = w.copy()
            y, side = p["v"][:, 1], "r" if n in cape or p["v"][:, 2].max() < -.02 else "l"
            q = np.clip((KNOTS[0] - y) / .25 - .5, 0, 3)
            k = np.floor(q).astype(int).clip(0, 2)
            c = np.zeros_like(w)
            for a in range(4):
                c[:, CHAIN[side][a]] = np.where(k == a, 1 - (q - k), 0) + np.where(k + 1 == a, q - k, 0)
            top = ease(y, KNOTS[0] - .06, KNOTS[0] + .10)[:, None]
            w[:, LEGS] = 0
            s = w.sum(1, keepdims=True)
            w = np.where(s > 1e-6, w / np.maximum(s, 1e-6), np.eye(N)[IDX["pelvis"]])
            w = w * top + c * (1 - top)
        out.append({**p, "w": w} if t is None else ({**p, "w": w}, t))
    return out


# --- baked shade -------------------------------------------------------------------------------------------------------------
RAYS = [Vector(norm(q)) for q in np.random.default_rng(5).normal(size=(20, 3))]
FINE = [Vector(norm(q)) for q in np.random.default_rng(5).normal(size=(96, 3))]  # heroes


def shade(d, light=None, tip=None):
    """COLOR of every corner: r = open to the sky (1) or hidden (0), g = worn edge, b = tip of a flame."""
    pos, idx = d["pos"], d["idx"].reshape(-1, 3)
    size = np.ptp(pos, axis=0).max()
    reach = float(np.clip(.16 * size, .05, 1.8))
    uniq, inv = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
    f = inv.ravel()[idx]
    fn = np.cross(uniq[f[:, 1]] - uniq[f[:, 0]], uniq[f[:, 2]] - uniq[f[:, 0]])
    flat = np.linalg.norm(fn, axis=1) < 1e-12
    tree = BVHTree.FromPolygons([Vector(p) for p in uniq], f[~flat].tolist())
    key, first, back = np.unique(np.round(np.c_[pos, d["nor"] * 2], 3), axis=0, return_index=True, return_inverse=True)
    ao = np.ones(len(first))
    for n, i in enumerate(first):
        nn, p = Vector(d["nor"][i]), Vector(pos[i])
        o, free, tot = p + nn * reach * .035, 0.0, 0.0
        for r in FINE if d.get("fine") else RAYS:
            c = r.dot(nn)
            if c < 0:
                r, c = -r, -c
            h = tree.ray_cast(o, r, reach)
            tot += c
            free += c * (1 if h[0] is None else .85 * h[3] / reach)
        ao[n] = free / max(tot, 1e-6)
    ao = ao[back.ravel()]
    # Worn edges: how sharply the surface falls away around a corner.
    unit, conv, cnt = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12), np.zeros(len(uniq)), np.zeros(len(uniq))
    vn = np.zeros_like(uniq)
    np.add.at(vn, f.ravel(), np.repeat(unit, 3, 0))
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        e = uniq[f[:, a]] - uniq[f[:, b]]
        ln = np.linalg.norm(e, axis=1)
        e = e / np.maximum(ln, 1e-9)[:, None]
        q = np.clip(.10 * size / np.maximum(ln, 1e-9), 0, 1)
        np.add.at(conv, f[:, a], (vn[f[:, a]] * e).sum(1) * q)
        np.add.at(conv, f[:, b], -(vn[f[:, b]] * e).sum(1) * q)
        np.add.at(cnt, f[:, a], 1); np.add.at(cnt, f[:, b], 1)
    worn = np.clip(conv / np.maximum(cnt, 1) * 2.0 - .35, 0, 1)[inv.ravel()]
    if light is not None:
        ao, worn = np.maximum(ao, np.clip(light, 0, 1)), np.where(light > .3, 0, worn)
    return np.c_[ao, worn, np.zeros(len(pos)) if tip is None else tip, np.ones(len(pos))]


def _forms():
    F = Form
    out = {
        # Humans: drilled soldiers; the great ones broad, the wizards tall and stout.
        "H-U01": F(sway=.03, speed=4.0),
        "H-U02": F(hips=(1.05, 1, 1.05), belly=(1.06, .98, 1.06), chest=(1.08, .98, 1.08), leg=(.95, 1.10), arm=(1, 1.08), stance=.03, speed=3.4, sway=.02),
        "H-U17": F(hips=(1.08, 1, 1.08), belly=(1.09, .98, 1.09), chest=(1.12, .99, 1.10), shoulder=1.04, leg=(.95, 1.13), arm=(1.02, 1.12), stance=.035, speed=3.4, sway=.02),
        "H-U03": F(belly=(.92, 1.02, .92), chest=(.94, 1.02, .92), leg=(1.05, .92), arm=(1.03, .92), head=.97, speed=4.0, lean=.05),
        "H-U04": F(hips=(1.10, .98, 1.12), belly=(1.12, .96, 1.20), chest=(1.06, .96, 1.10), leg=(.88, 1.10), arm=(.96, 1.08), head=1.04, stance=.03, speed=3.4, sway=.05, hunch=.08),
        "H-U05": F(chest=(1.10, 1.02, 1.08), belly=(1.04, 1, 1.04), arm=(1.02, 1.08), leg=(1.0, 1.08), head=.95, stance=.03, speed=2.67, sway=.05, heft=.5),
        "H-U06": F(hips=(1.10, 1, 1.10), belly=(1.14, .98, 1.14), chest=(1.24, 1.02, 1.18), shoulder=1.12, arm=(1.05, 1.18), leg=(.93, 1.20), foot=1.12, head=.90, neck_=.9, stance=.07, speed=1.87, sway=.09, bob=.012, breath=.018, heft=1.0, two=True),
        "H-U07": F(hips=(1.14, 1, 1.14), belly=(1.14, 1, 1.14), chest=(1.30, 1.06, 1.22), shoulder=1.18, arm=(1.08, 1.22), leg=(.95, 1.22), foot=1.15, head=.80, neck_=.9, stance=.08, speed=.96, slow=1.15, sway=.13, bob=.020, breath=.026, heft=1.5, two=True),
        "H-U09": F(belly=(.94, 1.04, .94), chest=(.94, 1.06, .94), leg=(1.08, .95), arm=(1.05, .95), hunch=.16, speed=2.4, swing=.62, sway=.05, breath=.016),
        "H-U10": F(hips=(1.12, .98, 1.14), belly=(1.16, .98, 1.22), chest=(1.14, 1, 1.12), leg=(.94, 1.12), arm=(1, 1.10), head=1.05, speed=2.4, swing=.60, sway=.09, breath=.020),
        "H-U12": F(chest=(1.10, 1.03, 1.06), shoulder=1.05, arm=(1.02, 1.06), leg=(1.03, 1.05), head=.97, speed=2.93, sway=.04, breath=.016, heft=.6),
        # Elves: long legs, narrow waists; the giants are a squat tree on roots and an upright bear.
        "E-U01": F(hips=(.96, 1, .96), belly=(.90, 1.02, .90), chest=(.92, 1.02, .92), leg=(1.09, .92), arm=(1.05, .90), head=.97, speed=4.48, lean=.06, sway=.03),
        "E-U02": F(belly=(.96, 1.02, .96), chest=(1.0, 1.02, .98), leg=(1.06, .98), arm=(1.04, .96), stance=.03, speed=3.8, sway=.02),
        "E-U17": F(belly=(.96, 1.02, .96), chest=(1.02, 1.02, .99), leg=(1.06, 1.0), arm=(1.04, .98), stance=.03, speed=3.6, sway=.02),
        "E-U03": F(hips=(.93, 1, .93), belly=(.88, 1.03, .88), chest=(.90, 1.03, .90), leg=(1.12, .88), arm=(1.07, .88), head=.96, speed=4.48, lean=.08),
        "E-U04": F(belly=(.93, 1, .93), chest=(.95, 1, .95), leg=(1.04, .94), arm=(1.03, .94), hunch=.10, stance=.05, speed=3.8, lean=.10, sway=.03),
        "E-U05": F(hips=(1.06, 1, 1.06), belly=(1.04, 1.04, 1.04), chest=(1.18, 1.05, 1.12), shoulder=1.10, arm=(1.06, 1.12), leg=(1.02, 1.10), head=.95, stance=.04, speed=2.99, sway=.06, heft=.6),
        "E-U06": F(hips=(1.20, 1, 1.20), belly=(1.10, 1.14, 1.10), chest=(1.24, 1.12, 1.16), shoulder=1.18, arm=(1.26, 1.10), fore=(1.24, 1.30), leg=(.74, 1.35), foot=1.25, head=.95, hunch=.22, neck=.7, stance=.10, speed=2.09, sway=.16, bob=.02, breath=.022, heft=1.3),
        "E-U07": F(hips=(1.16, 1, 1.18), belly=(1.18, 1.06, 1.22), chest=(1.22, 1.08, 1.20), shoulder=1.10, arm=(1.08, 1.18), leg=(.74, 1.20), foot=1.12, head=1.08, neck_=1.1, hunch=.24, stance=.07, speed=1.08, slow=1.15, sway=.18, bob=.025, breath=.030, heft=1.5, two=True),
        "E-U09": F(belly=(.92, 1.04, .92), chest=(.92, 1.05, .92), leg=(1.10, .90), arm=(1.06, .90), hunch=.10, speed=2.69, swing=.65, sway=.03, breath=.014),
        "E-U10": F(hips=(1.06, 1, 1.02), belly=(.86, 1.04, .86), chest=(.90, 1.03, .92), leg=(1.12, .90), arm=(1.10, .86), head=.96, speed=2.69, swing=.9, sway=.09, breath=.020),
        "E-U12": F(hips=(.97, 1, .97), belly=(.90, 1.03, .90), chest=(.94, 1.03, .94), shoulder=1.0, leg=(1.14, .94), arm=(1.05, .90), head=.96, speed=3.29, sway=.03, breath=.014, heft=.4),
        # Necropolis: crooked, long-armed, limping; lich, ghost and vampire have no legs to walk on.
        "N-U01": F(chest=(1.02, .98, 1.05), arm=(1.10, 1), leg=(.98, 1), head=1.06, hunch=.20, neck=.9, stance=.02, speed=3.52, sway=.10, limp=.012, breath=.02),
        "N-U01b": F(arm=(1.14, 1), leg=(.94, 1), hunch=.42, neck=.8, stance=.03, speed=3.52, sway=.22, limp=.03, breath=.03),
        "N-U02": F(chest=(1.08, 1, 1.08), arm=(1.06, 1.05), leg=(.94, 1.08), hunch=.14, stance=.04, speed=2.99, sway=.08, limp=.015),
        "N-U17": F(chest=(1.10, 1, 1.10), arm=(1.06, 1.08), leg=(.94, 1.10), hunch=.10, stance=.04, speed=2.9, sway=.07, limp=.012),
        "N-U03": F(belly=(.92, 1.04, .95), chest=(.95, 1.04, .98), arm=(1.12, .95), leg=(1.06, .95), head=1.03, hunch=.10, speed=3.52, sway=.07, limp=.01),
        "N-U04": F(belly=(1.02, .92, 1.05), chest=(1.05, .94, 1.08), arm=(1.08, 1), leg=(.84, 1.02), head=1.12, hunch=.24, stance=.05, speed=2.99, sway=.10, limp=.012),
        "N-U05": F(hips=(1.06, 1, 1.06), belly=(1.06, 1.02, 1.06), chest=(1.18, 1.05, 1.14), shoulder=1.10, arm=(1.08, 1.10), leg=(1.0, 1.10), head=.95, hunch=.10, stance=.04, speed=2.35, sway=.08, heft=.6),
        "N-U06": F(hips=(1.06, 1, 1.06), belly=(1.0, 1.10, 1.02), chest=(1.26, 1.10, 1.16), shoulder=1.22, arm=(1.16, 1.10), leg=(1.05, 1.08), foot=1.1, head=.88, hunch=.18, stance=.07, speed=1.65, sway=.10, bob=.012, breath=.018, heft=1.1, two=True),
        "N-U07": F(hips=(1.12, 1, 1.10), belly=(1.14, 1.0, 1.12), chest=(1.24, 1.04, 1.16), shoulder=1.16, arm=(1.12, 1.18), fore=(1.18, 1.28), leg=(.70, 1.12), foot=1.12, head=.78, hunch=.34, neck=.75, stance=.09, speed=.84, slow=1.2, sway=.22, bob=.025, limp=.03, breath=.034, heft=1.6, two=True),
        "N-U09": F(belly=(.88, 1.08, .88), chest=(.95, 1.10, .95), shoulder=1.05, arm=(1.16, .92), leg=(1.12, 1.0), head=1.05, hunch=.12, neck=.8, veil=.06, speed=2.1, lean=.12, sway=.05, breath=.016),
        "N-U10": F(belly=(.86, 1.05, .86), chest=(.88, 1.05, .88), arm=(1.26, .85), leg=(1.06, 1.0), head=1.05, veil=.14, speed=2.1, sway=.34, wind=2.2, lean=.10),
        "N-U12": F(hips=(.92, 1.04, .92), belly=(.88, 1.10, .88), chest=(1.0, 1.10, .94), shoulder=1.08, arm=(1.12, .94), leg=(1.10, .98), head=.96, speed=2.58, lean=-.06, sway=.02, breath=.006, heft=.4, hover=(.08, .25))}

    out |= {
        "H-U13": F(hips=(1.06, 1, 1.06), belly=(1.06, 1, 1.06), chest=(1.18, 1.03, 1.12), shoulder=1.10, arm=(1.03, 1.10), leg=(1.02, 1.10), head=.95, stance=.04, speed=2.93, sway=.05, breath=.016, heft=.7),
        "E-U13": F(belly=(.96, 1.03, .96), chest=(1.06, 1.04, 1.02), shoulder=1.05, leg=(1.10, .98), arm=(1.06, .98), head=.96, speed=3.29, sway=.03, breath=.014, heft=.5),
        "N-U13": F(hips=(1.04, 1, 1.04), belly=(1.0, 1.06, 1.02), chest=(1.20, 1.07, 1.12), shoulder=1.16, arm=(1.12, 1.06), leg=(1.04, 1.06), head=.96, hunch=.10, stance=.05, speed=2.7, sway=.07, breath=.016, heft=.7),
        # People without weapons: a stout man and a slighter woman, two slim elves, a stooped skeleton, a small ghost.
        "H-U15": F(hips=(1.06, .98, 1.10), belly=(1.10, .97, 1.20), chest=(1.04, .97, 1.06), leg=(.93, 1.05), arm=(.98, 1.06), head=1.06, hunch=.12, speed=3.2, sway=.05, swing=.9),
        "H-U16": F(leg=(.94, 1.0), arm=(.96, .98), head=1.04, hunch=.04, speed=3.2, sway=.05, swing=.85),
        "E-U15": F(hips=(.95, 1, .95), belly=(.90, 1.02, .90), chest=(.93, 1.01, .92), leg=(1.05, .92), arm=(1.04, .90), head=1.0, speed=3.6, sway=.03),
        "E-U16": F(hips=(.96, 1, .96), belly=(.90, 1.01, .90), chest=(.90, 1.0, .90), leg=(1.03, .92), arm=(1.02, .88), head=1.0, speed=3.6, sway=.04),
        "N-U15": F(chest=(.98, .96, 1.0), arm=(1.08, .95), leg=(.94, .95), head=1.10, hunch=.34, neck=.85, stance=.02, speed=2.9, sway=.14, limp=.02, breath=.02),
        "N-U16": F(belly=(.84, 1.0, .84), chest=(.84, 1.0, .84), arm=(1.05, .80), leg=(.96, .92), head=1.05, veil=.12, speed=2.1, sway=.26, wind=1.8, lean=.08)}

    def swinging(i, n=80):  # the ghost hangs like a bell and never comes to rest
        a = 2 * np.pi * i / n
        return .10 * np.sin(2 * a), .20 * np.sin(a), .25 * np.sin(a + .8), (.16 * np.sin(a), .05 * np.sin(2 * a + .5), .04 * np.cos(a)), .10 * np.sin(2 * a - .8)
    out["N-U10"].idle = swinging
    return out


FORMS = _forms()
