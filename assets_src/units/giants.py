"""The three giants, built at a seventh of their size: war elephant, gigantic bear, black widow. Each has a driver and a deck for riders."""
from horse import *
from elephant import ElephantBody
from bear import BearBody

SIZE = 7.0  # 12.6 m to the tips of the flags, seven times a swordsman
BIG = (14000, 4000, 1000)
SIDES = (("l", 1), ("r", -1))


class Giant(Beast):
    DRIVER = (0, 1.42, .40)

    def __init__(self, rig, bones, legs, order, stride, duty, lift, frames):
        super().__init__(bones, legs, SIZE, "giant_", BIG)
        self.rig, self.order, self.stride, self.duty, self.lift, self.n = rig, order, stride, duty, lift, frames
        self.make_clips()

    def gait(self, g, t):
        for leg, ph in self.order.items():
            z, up = cycle(t - ph, self.duty)
            self.step(g, leg, np.array(self.legs[leg][3]) + [0, self.lift * up, self.stride * z])

    def stand(self, g, moved=None):
        for leg in self.legs:
            self.step(g, leg, np.array(self.legs[leg][3]) + (moved or {}).get(leg, (0, 0, 0)))

    def driver(self, make, lod):
        """A man of this people sits on the beast; one bone, because he is small beside it."""
        h = Horse.__new__(Horse)
        h.rig = self.rig
        h.g0 = h.seated()
        h.SEAT, h.K = np.array(self.DRIVER) - [0, .95 / SIZE, 0], 1 / SIZE
        h.map = np.zeros((len(BONES), len(BONES)))
        h.map[:, self.i["body"]] = 1
        ps = [x if isinstance(x, tuple) else (x, 9999) for x in make(max(lod, 1))]
        if not ps:
            return []
        size = [min(len(p["f"]), n) for p, n in ps]
        k = min(1, pick(lod, 640, 200, 50) / sum(size))
        return h.mount([shrink({a: b for a, b in p.items() if a != "keep"}, max(4, int(n * k))) for (p, _), n in zip(ps, size) if lod < 2 or n > 11])

    def extra(self):
        return {"deck": [round(SIZE * q, 2) for q in self.deck]}  # half width, height, half length, centre along the beast; metres

    def rig_of(self):
        """What the game needs to move the bones of <uid>-rig.glb itself; metres, the beast looks along +Z."""
        m = lambda v: [round(float(q), 4) for q in v]
        legs = []
        for n, (u, l, f, sole, pole) in self.legs.items():
            legs.append({"name": n, "bones": [q for q in (u, l, f) if q], "foot": m(SIZE * np.array(sole)), "bend": m(norm(np.array(pole, float))), "phase": round(self.order[n] % 1, 3),
                         "len": m(SIZE * np.linalg.norm(q) for q in (self.at[self.i[l]] - self.at[self.i[u]], (self.at[self.i[f]] if f else np.array(sole)) - self.at[self.i[l]]))})
        has = lambda *n: [q for q in n if q in self.i]
        one = lambda n: n if n in self.i else ""
        return {"mesh": "body_mesh", "legs": legs, "body": "body", "neck": one("neck"), "head": one("head"), "trunk": has("t1", "t2", "t3", "t4"), "jaw": one("jaw"), "ears": has("ear_l", "ear_r"),
                "fangs": has("fang_l", "fang_r"), "abdomen": one("belly"), "tail": one("tail"), "gait": {"stride": SIZE * self.stride * 2, "duty": self.duty, "lift": round(SIZE * self.lift, 3), "seconds": self.n / 30}}


def rails(b, lod, mat="wood", trim="gold", skirt=True, spikes=False, bone_="body"):
    """Deck with a low rail and two flags; soldiers get on from behind."""
    x, y, hz, cz = b.deck
    z0, z1, w, m = cz - hz, cz + hz, b.w(bone_), pick(lod, 5, 4, 3)
    ps = [S.box((2 * x, .030, z1 - z0), "wood", (0, y - .015, cz)), S.rod((-x, y + .12, z1 - .01), (x, y + .12, z1 - .01), .010, .010, trim, m)]
    for s in (-1, 1):
        for z in np.linspace(z0 + .02, z1 - .02, pick(lod, 4, 3, 2)):
            ps.append(S.rod((s * (x - .015), y - .02, z), (s * (x - .012), y + .12, z), .013, .010, mat, m))
            if spikes and lod < 2: ps.append(strip(spike((s * (x - .012), y + .11, z), (s * (x + .03), y + .21, z), .014, trim, "pelvis")))
        ps += [S.rod((s * (x - .012), y + .12, z0), (s * (x - .012), y + .12, z1), .010, .010, trim, m), S.box((.018, .055, z1 - z0), mat, (s * x, y + .012, cz))]
        if skirt:  # cloth along the rail
            k = pick(lod, 6, 4, 2)
            rows = [[(s * (x + .012 + .02 * t), y + .11 - (.26 + .05 * (j % 2)) * t, z0 + (z1 - z0) * j / k) for j in range(k + 1)] for t in (0, .5, 1)]
            ps.append(cloth(np.array(rows)[::s], "cloth", thick=.002, tint=1, smooth=60))
        o, k = np.array([s * (x - .02), y, z0 + .03]), pick(lod, 5, 3, 1)
        ps.append(S.rod(o, o + [0, .30, 0], .009, .006, mat, m))
        ps.append(cloth(np.array([[o + [.018 * np.sin(j * 2.1), .29 - q * .10 * (1 - .75 * j / k), -.24 * j / k] for j in range(k + 1)] for q in (0, 1)]), "cloth", thick=.002, tint=1, smooth=60))
    return [skin(p, w) for p in ps]


def around(b, z, a, y, off):
    """Point on the real body of the beast at place z; a = angle from the top."""
    if not hasattr(b, "tree"):
        b.tree = BVHTree.FromPolygons([Vector(q) for q in b.form.raw["v"]], b.form.raw["f"].tolist())
    d = Vector((np.sin(a), np.cos(a), 0))
    hit = b.tree.ray_cast(Vector((0, y, z)), d, 1.0)  # from inside, so that ears and arms do not count
    return V(0, y, z) + V(*d) * ((hit[3] if hit[0] is not None else .35) + off)


def drape(b, lod, z0, z1, y0, y, mat="cloth", trim="gold", tint=1, tear=0.0, seed=4):
    """Blanket over the back that hangs free below the widest place."""
    n, rows, rng, w = pick(lod, 9, 6, 3), [], np.random.default_rng(seed), b.w("body")
    for i, z in enumerate(np.linspace(z0, z1, pick(lod, 9, 6, 3))):
        r = []
        for a in np.linspace(-1, 1, 2 * n + 1):
            s, t = np.sign(a), abs(a)
            p = around(b, z, s * min(t / .66, 1) * 1.50, y, pick(lod, .012, .025, .04))
            if t > .66:
                k = (t - .66) / .34
                p = p + V(s * (.015 * k + .016 * (-1) ** i * k), -(p[1] - y0) * k - (tear * rng.uniform(0, 1) if t == 1 else 0), 0)
            r.append(p)
        rows.append(r)
    ps = [skin(cloth(np.array(rows), mat, thick=.004, tint=tint, smooth=60), w)]
    if lod < 2 and trim:
        ps += [skin(sweep(np.array(r)[::pick(lod, 1, 2)], .011, pick(lod, 4, 3), trim, w), w) for r in (rows[0], rows[-1])]
        ps += [skin(sweep(np.array([r[q] for r in rows]), .011, pick(lod, 4, 3), trim, w), w) for q in (0, -1)] if not tear else []
    return ps


def girth(b, lod, z, y, mat="leather", r=.018):
    w = b.w("body")
    return skin(sweep([around(b, z, a, y, .010) for a in np.linspace(0, 2 * np.pi, pick(lod, 21, 11))], r, pick(lod, 4, 3), mat, w, caps=False, flat=.5), w)


def four_legs(front, hind):
    """Bones and legs of a four-footed beast: joints (hip, knee, ankle) in front and behind."""
    bones, legs = [], {}
    for n, sx in SIDES:
        for k, (a, b, c) in (("f", front), ("h", hind)):
            m = V(sx, 1, 1)
            bones += [(k + "u_" + n, "body", a * m), (k + "l_" + n, k + "u_" + n, b * m), (k + "f_" + n, k + "l_" + n, c * m)]
            legs[k + n] = (k + "u_" + n, k + "l_" + n, k + "f_" + n, (c[0] * sx, 0, c[2] + .02), (0, 0, 1))
    return bones, legs


def face_x(m, a):
    """Bend about the sideways axis of a turned bone."""
    return m @ rot(X, a) @ m.T


class Elephant(Giant):
    HALF = .445  # half the width of the body, for lying on the side

    def __init__(self, rig):
        bones = [("body", None, (0, 1.05, 0)), ("head", "body", (0, 1.18, .52)), ("t1", "head", (0, 1.08, .88)), ("t2", "t1", (0, .84, .99)), ("t3", "t2", (0, .58, 1.01)), ("t4", "t3", (0, .34, 1.02)),
                 ("ear_l", "head", (.19, 1.28, .66)), ("ear_r", "head", (-.19, 1.28, .66)), ("tail", "body", (0, 1.12, -.66))]
        b, legs = four_legs((V(.22, .98, .33), V(.23, .50, .37), V(.23, .10, .34)), (V(.21, .98, -.40), V(.22, .52, -.37), V(.22, .10, -.42)))
        self.deck = (.31, 1.50, .30, -.17)
        super().__init__(rig, bones + b, legs, {"hl": 0, "fl": .25, "hr": .5, "fr": .75}, .30, .66, .10, 90)

    def base(self, body=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0, head=0.0, hyaw=0.0, trunk=(0, 0, 0, 0), side=0.0, ears=0.0, tail=0.0):
        """trunk: bend of its four links, negative is forward and up."""
        g = self.rest()
        self.turn(g, "body", rot(Y, yaw) @ rot(X, pitch) @ rot(Z, roll), body)
        self.turn(g, "head", rot(Y, hyaw) @ rot(X, head))
        for k in range(4):
            self.turn(g, f"t{k + 1}", rot(X, trunk[k]) @ rot(Z, side * .5) @ rot(Y, side * .3))
        self.turn(g, "ear_l", rot(Y, -ears))
        self.turn(g, "ear_r", rot(Y, ears))
        self.turn(g, "tail", rot(Z, tail) @ rot(X, .1))
        for _ in range(40):  # the trunk curls up before it reaches the ground
            i = self.i["t4"]
            low = [g[i, :3, 3] + g[i, :3, :3] @ np.array(q) for q in ((0, 0, 0), (0, -.10, .01), (0, -.19, .10))]
            if min(q[1] for q in low) > .06 or abs(roll) > .5:
                break
            for k in range(1, 5):
                self.turn(g, f"t{k}", face_x(g[self.i["head"], :3, :3], -.05 - .02 * k))
        return g

    def make_clips(self):
        wave = lambda a, k=.10: [k * np.sin(a - .7 * i) for i in range(4)]
        fr = []
        for i in range(120):
            a = 2 * np.pi * i / 120
            g = self.base(body=(.012 * np.sin(a), .006 * np.sin(2 * a) - .006, 0), head=.03 * np.sin(a), trunk=wave(a, .09), side=.10 * np.sin(a + 1), ears=.16 + .16 * np.sin(2 * a), tail=.3 * np.sin(2 * a))
            self.stand(g)
            fr.append(g)
        self.add("idle", fr, True)
        fr = []
        for i in range(self.n):
            t = i / self.n
            a = 2 * np.pi * t
            g = self.base(body=(.028 * np.sin(a), -.035 + .012 * np.sin(2 * a), 0), roll=-.035 * np.sin(a), pitch=.012 * np.sin(2 * a), head=.05 * np.sin(2 * a + .8), hyaw=.05 * np.sin(a), trunk=wave(a, .12), side=.18 * np.sin(a), ears=.2 + .15 * np.sin(2 * a), tail=.35 * np.sin(a))
            self.gait(g, t)
            fr.append(g)
        self.add("walk", fr, True)
        hit, n = 32, 72  # 2.4 s, the blow falls at 45 %

        def swing_(sx, up=False):
            """Head down, then a wide swing; or tusks thrown up at the end."""
            fr = []
            for i in range(n):
                q = track([(0, (0, 0, 0, 0)), (18, (.42, .75 * sx, .18 * sx, 0)), (hit, (.50, -.15 * sx, -.05 * sx, -.85)), (44, (.20, -.85 * sx, -.20 * sx, -.75)), (n - 1, (0, 0, 0, 0))], i)
                toss = .9 * ease(i, 24, 42) * (1 - ease(i, 50, 71)) if up else 0
                step_ = ease(i, 18, hit) * (1 - ease(i, 50, 71))
                g = self.base(body=(-.08 * q[2], -.10 * q[0], .10 * step_), pitch=.13 * q[0], yaw=q[2], roll=.05 * q[1], head=q[0] - toss, hyaw=q[1] * (.4 if up else 1), trunk=[q[3] * k for k in (.7, .6, .4, .3)], side=-.9 * q[1], ears=.75 * ease(i, 4, 16) * (1 - ease(i, 56, 71)), tail=.4 * np.sin(i * 2 * np.pi / 71))
                self.stand(g, {"fr" if sx > 0 else "fl": (0, .10 * ease(i, 8, 18) * (1 - ease(i, 24, hit)), .10 * step_)})
                fr.append(g)
            return fr
        self.add("swing_left", swing_(1), False)
        self.add("swing_right", swing_(-1), False)
        self.add("toss", swing_(1, True), False)
        fr = []
        for i in range(n):  # rears and stamps
            k, j = ease(i, 2, 20) * (1 - ease(i, 24, hit)), ease(i, hit - 3, hit + 2) * (1 - ease(i, 44, 71))
            g = self.base(body=(0, .20 * k - .07 * j, -.10 * k), pitch=-.36 * k + .07 * j, head=-.25 * k + .35 * j, trunk=(-.6 * k, -.6 * k, -.5 * k, -.4 * k), ears=.7 * max(k, j))
            self.stand(g, {"fl": (0, .55 * k, .22 * k), "fr": (0, .46 * k, .25 * k)})
            fr.append(g)
        self.add("stomp", fr, False)
        fr = []
        for i in range(26):
            k = math.exp(-i / 7) * min(i / 3, 1)
            g = self.base(body=(0, -.03 * k, -.03 * k), head=-.22 * k, hyaw=.18 * k, trunk=(-.5 * k, -.4 * k, -.3 * k, -.2 * k), ears=.8 * k)
            self.stand(g)
            fr.append(g)
        self.add("flinch", fr, False)
        fr = []
        for i in range(80):
            k = ease(i, 0, 22) * (1 - ease(i, 40, 78))
            g = self.base(body=(.05 * k, -.26 * k, .02 * k), pitch=.24 * k, roll=-.08 * k, head=.25 * k + .10 * np.sin(i * .4) * k, trunk=(-.2 * k, -.3 * k, -.3 * k, -.3 * k), ears=.6 * k)
            self.stand(g, {"fl": (0, 0, .10 * k), "fr": (0, 0, -.16 * k)})
            fr.append(g)
        self.add("stumble", fr, False)
        fr = []
        for i in range(100):  # knees give way, then it rolls onto its side
            j, k = ease(i, 0, 30), ease(i, 30, 66) ** 1.5
            roll = -1.42 * k + .02 * math.sin(max(i - 66, 0) * .55) * math.exp(-max(i - 66, 0) / 8)
            g = self.base(body=(.55 * k, -.30 * j * (1 - k) - (self.at[0][1] - self.HALF - .02) * k, .03 * j), pitch=.14 * j * (1 - k), roll=roll, head=-.30 * j + .45 * k, trunk=(-.5 * j * (1 - k), -.4 * j * (1 - k), -.3 * j, -.3 * j), ears=.5 * j)
            for leg, (_, _, ft, sole, _) in self.legs.items():
                p, up = np.array(sole, float), leg[1] == "l"
                hip = g[self.i[self.legs[leg][0]], :3, 3]
                flat = V(hip[0] - .88, .12 + (.34 if up else 0), p[2] * 1.12 + (.10 if up else -.03))
                self.step(g, leg, p * (1 - k) + flat * k)
                g[self.i[ft], :3, :3] = rot(Z, roll) @ g[self.i[ft], :3, :3]
            fr.append(g)
        self.add("death", fr, False)


def limb_segs(b, r):
    out = []
    for u, l, f, sole, _ in b.legs.values():
        a, k, e = b.at[b.i[u]], b.at[b.i[l]], b.at[b.i[f]]
        out += [(b.i[u], a - [0, .08, 0], k, r), (b.i[l], k, e, r * .9), (b.i[f], e - [0, .02, 0], sole, r)]
    return out


def elephant(b, lod, driver):
    if not hasattr(b, "form"):
        i = b.i
        segs = [(i["body"], (0, 1.05, .20), (0, 1.05, -.45), .32), (i["head"], (0, 1.28, .66), (0, 1.12, .86), .17)] + limb_segs(b, .10)
        segs += [(i[n], b.at[i[n]], b.at[i[m]] if m else (0, .16, 1.18), .06) for n, m in (("t1", "t2"), ("t2", "t3"), ("t3", "t4"), ("t4", None))]
        for n, sx in SIDES:
            segs += [(i["ear_" + n], (sx * .22, 1.36, .62), (sx * .46, 1.30, .42), .03), (i["ear_" + n], (sx * .22, 1.16, .62), (sx * .44, 1.05, .44), .03), (i["ear_" + n], (sx * .25, 1.0, .60), (sx * .36, .90, .50), .03)]
            segs.append((i["head"], (sx * .12, 1.0, .98), (sx * .19, .80, 1.40), .05))
        segs.append((i["tail"], (0, 1.10, -.76), (0, .5, -.78), .02))
        b.form = ElephantBody("own1", near(segs, .035))
    body, head = b.w("body"), b.w("head")
    ps = [b.form.levels()[lod]]
    # Brow plate, blanket, girths.
    brow = aim((0, 1.36, .925), (0, 1, -.30), (0, .30, 1))
    ps.append(skin(S.place(strip(plate([(-.10, .16), (-.12, .03), (-.05, -.13), (0, -.24), (.05, -.13), (.12, .03), (.10, .16), (0, .21)], .014, "gold", None, .03)), brow), head))
    if lod < 2:
        ps += [skin(S.place(strip(plate([(-.05, 0), (0, -.09), (.05, 0), (0, .09)], .02, "cloth", None, .045, tint=1)), brow), head), spike((0, 1.45, .92), (0, 1.50, 1.09), .022, "steel", head)]
    ps += drape(b, lod, -.56, .20, .62, 1.04)
    if lod < 2:
        ps += [girth(b, lod, z, 1.02) for z in (-.36, .08)]
    _, y, hz, cz = b.deck
    return ps + [skin(S.box((.50, .09, hz * 1.9), "wood", (0, y - .075, cz)), body)] + rails(b, lod) + b.driver(driver, lod)


# --- bear -----------------------------------------------------------------------------------------------------------------------
class Bear(Elephant):
    HALF = .40
    DRIVER = (0, 1.43, .30)

    def __init__(self, rig):
        bones = [("body", None, (0, 1.0, 0)), ("head", "body", (0, 1.14, .56)), ("jaw", "head", (0, 1.08, .93))]
        b, legs = four_legs((V(.24, .96, .44), V(.27, .54, .435), V(.28, .15, .48)), (V(.21, .94, -.55), V(.26, .55, -.46), V(.27, .15, -.59)))
        self.deck = (.30, 1.50, .28, -.20)
        Giant.__init__(self, rig, bones + b, legs, {"hl": 0, "fl": .25, "hr": .5, "fr": .75}, .30, .64, .13, 80)

    def base(self, body=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0, head=0.0, hyaw=0.0, trunk=None, side=0.0, ears=0.0, tail=0.0):
        g = self.rest()
        self.turn(g, "body", rot(Y, yaw) @ rot(X, pitch) @ rot(Z, roll), body)
        self.turn(g, "head", rot(Y, hyaw) @ rot(X, head) @ rot(Z, .25 * side))
        self.turn(g, "jaw", rot(X, .04 + .8 * max(min(ears, .8) - .25, 0)))
        return g


def bear_quad(b, lod, driver):
    if not hasattr(b, "form"):
        i = b.i
        segs = [(i["body"], (0, .98, .30), (0, .98, -.55), .34), (i["head"], (0, 1.22, .84), (0, 1.14, 1.2), .15), (i["jaw"], (0, 1.035, 1.0), (0, 1.03, 1.19), .035)] + limb_segs(b, .12)
        b.form = BearBody("own1", near(segs, .035))
    i, head, body, jaw = b.i, b.w("head"), b.w("body"), b.w("jaw")
    ps = [b.form.levels()[lod]]
    for n, sx in SIDES:
        ps.append(skin(S.lathe([(0, -.018), (.020, 0), (0, .018)], pick(lod, 6, 4, 3), "glow", center=(sx * .074, 1.233, 1.068 + .01 * lod)), head))
        beam, q = np.array([(.08, 1.38, .88), (.20, 1.52, .82), (.27, 1.66, .86), (.25, 1.80, .94)]) * [sx, 1, 1], pick(lod, 1, 1, 3)  # roots like antlers
        ps.append(sweep(beam[::q], np.array([.030, .024, .017, .003])[::q], pick(lod, 6, 4, 3), "wood", head))
        if lod < 2:
            ps += [spike(beam[1], beam[1] + [sx * .12, .06, .06], .017, "wood", head), spike(beam[2], beam[2] + [sx * .10, .06, -.04], .013, "wood", head)]
    n = pick(lod, 15, 9, 5)
    for k in range(pick(lod, 2, 1, 1)):  # collar of leaves
        for j in range(n):
            a = 2 * np.pi * (j + .5 * k) / n
            d, t = V(np.sin(a), np.cos(a), 0), float((j + k) % 3 > 0)
            ps.append(skin(S.place(leaf(.24, .15 * pick(lod, 1, 1.3, 2.0), "cloth" if t else "leaf", bend=.35, tint=t, n=2), aim(around(b, .60 - .07 * k, 2 * np.pi * (j + .5 * k) / n, 1.05, .012), d * .45 + V(0, 0, -.9), d)), body))
    if lod < 2:
        ps += [girth(b, lod, z, .95, "wood", .020) for z in (-.42, .04)]
        for j in range(pick(lod, 10, 4)):  # ferns on the flanks
            a = (.9 + .4 * (j % 3)) * (1 if j % 2 else -1)
            d = norm(V(np.sin(a), np.cos(a), .2))
            o = around(b, -.52 + .09 * j, a, .95, .004)
            ps += [skin(S.place(leaf(.13, .08, "leaf", bend=.5, n=2), aim(o, d + V(0, 0, .8 * e), d)), body) for e in (-1, 1)]
    ps += drape(b, lod, -.50, .10, .74, .95, trim="wood")
    _, y, hz, cz = b.deck
    return ps + [skin(S.box((.46, .11, hz * 1.9), "bark", (0, y - .08, cz)), body)] + rails(b, lod, "wood", "wood") + b.driver(driver, lod)


# --- spider ---------------------------------------------------------------------------------------------------------------------
class Widow(Giant):
    DRIVER = (0, .985, .20)
    HUB = V(0, 0, .16)

    def __init__(self, rig):
        bones, legs = [("body", None, (0, .80, .12)), ("belly", "body", (0, .86, -.12)), ("fang_l", "body", (.06, .72, .56)), ("fang_r", "body", (-.06, .72, .56))], {}
        for s, sx in SIDES:
            for k, a in enumerate((.50, 1.15, 1.85, 2.55)):
                d, far = V(sx * np.sin(a), 0, np.cos(a)), (1.32, 1.12, 1.12, 1.34)[k]
                hip, knee, sole = self.HUB + [0, .80, 0] + d * [.21, 1, .27], self.HUB + [0, 1.42 - .05 * (k in (1, 2)), 0] + d * far * .50, self.HUB + d * far
                bones += [(f"u{k}_{s}", "body", hip), (f"d{k}_{s}", f"u{k}_{s}", knee)]
                legs[f"{k}{s}"] = (f"u{k}_{s}", f"d{k}_{s}", None, tuple(sole), (d[0] * .25, 1, d[2] * .25))
        self.deck = (.29, 1.345, .27, -.58)
        super().__init__(rig, bones, legs, {f"{k}{s}": (.5 if (k + (s == "r")) % 2 else 0) + .06 * k for k in range(4) for s in "lr"}, .20, .60, .16, 54)

    def base(self, body=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0, belly=0.0, fang=0.0, sway=0.0):
        g = self.rest()
        self.turn(g, "body", rot(Y, yaw) @ rot(X, pitch) @ rot(Z, roll), body)
        self.turn(g, "belly", rot(X, belly) @ rot(Y, sway))
        self.turn(g, "fang_l", rot(X, -fang) @ rot(Z, .4 * fang))
        self.turn(g, "fang_r", rot(X, -fang) @ rot(Z, -.4 * fang))
        return g

    def make_clips(self):
        fr = []
        for i in range(90):
            a = 2 * np.pi * i / 90
            g = self.base(body=(0, .014 * np.sin(a) - .01, 0), belly=.03 * np.sin(a + 1), fang=.15 + .15 * np.sin(3 * a), sway=.03 * np.sin(a))
            self.stand(g, {"0l": (0, .05 * max(np.sin(2 * a), 0), 0), "0r": (0, .05 * max(-np.sin(2 * a), 0), 0)})
            fr.append(g)
        self.add("idle", fr, True)
        fr = []
        for i in range(self.n):
            t = i / self.n
            a = 2 * np.pi * t
            g = self.base(body=(.012 * np.sin(a), -.02 + .014 * np.sin(2 * a), 0), roll=.02 * np.sin(a), yaw=.02 * np.sin(a), belly=.04 * np.sin(2 * a), fang=.2, sway=.05 * np.sin(a))
            self.gait(g, t)
            fr.append(g)
        self.add("walk", fr, True)
        hit, n = 32, 72

        def sweep_(sx, busy):
            """Forelegs up, then the whole front swings low across."""
            fr = []
            for i in range(n):
                q = track([(0, (0, 0, 0, 0)), (18, (.55 * sx, 1, 0, .8)), (hit, (-.10 * sx, .15, 1, 1)), (44, (-.60 * sx, .10, .8, .4)), (n - 1, (0, 0, 0, 0))], i)
                g = self.base(body=(0, .10 * q[1] - .16 * q[2], .16 * q[2] - .10 * q[1]), pitch=-.30 * q[1] + .22 * q[2], yaw=q[0], roll=.06 * q[0], belly=.15 * q[2], fang=.9 * q[3], sway=-.3 * q[0])
                self.stand(g)
                for leg in busy:
                    p = rot(Y, q[0] * 1.5) @ (np.array(self.legs[leg][3]) * [1, 1, 1 + .15 * max(q[1], q[2])])
                    self.step(g, leg, p + [0, .95 * q[1] + .22 * q[2], .10 * q[2]])
                fr.append(g)
            return fr
        self.add("swing_left", sweep_(1, ("0l", "1l")), False)
        self.add("swing_right", sweep_(-1, ("0r", "1r")), False)
        self.add("toss", sweep_(.6, ("0l", "0r")), False)
        fr = []
        for i in range(n):  # rears and drops with the fangs
            k, j = ease(i, 2, 20) * (1 - ease(i, 24, hit)), ease(i, hit - 4, hit + 1) * (1 - ease(i, 42, 71))
            g = self.base(body=(0, .22 * k - .30 * j, -.08 * k + .22 * j), pitch=-.55 * k + .28 * j, belly=.30 * k, fang=1.1 * k + .2 * j)
            self.stand(g, {"0l": (.1 * k, 1.15 * k, .15 * k), "0r": (-.1 * k, 1.15 * k, .15 * k), "1l": (.05 * k, .55 * k, .1 * k), "1r": (-.05 * k, .55 * k, .1 * k)})
            fr.append(g)
        self.add("stomp", fr, False)
        fr = []
        for i in range(26):
            k = math.exp(-i / 7) * min(i / 3, 1)
            g = self.base(body=(0, -.12 * k, -.06 * k), pitch=-.12 * k, yaw=.10 * k, belly=-.10 * k, fang=.8 * k)
            self.stand(g)
            fr.append(g)
        self.add("flinch", fr, False)
        fr = []
        for i in range(80):
            k = ease(i, 0, 18) * (1 - ease(i, 40, 78))
            g = self.base(body=(.08 * k, -.30 * k, 0), pitch=.12 * k, roll=-.12 * k, belly=.10 * k, fang=.6 * k)
            self.stand(g, {"0l": (.12 * k, 0, .1 * k), "2r": (-.15 * k, 0, 0)})
            fr.append(g)
        self.add("stumble", fr, False)
        fr = []
        for i in range(100):  # sinks, and the legs slide apart under it
            j, k, twitch = ease(i, 0, 40), ease(i, 34, 84), .03 * math.sin(i * 1.7) * (1 - ease(i, 70, 99)) * ease(i, 0, 20)
            g = self.base(body=(0, -.40 * j, 0), pitch=.10 * j, roll=.10 * j, belly=-.05 * j, fang=.7 * j)
            for m, (leg, (_, _, _, sole, _)) in enumerate(self.legs.items()):
                p = np.array(sole)
                curl = self.HUB + (p - self.HUB) * (1.16 + .10 * (m % 3)) + [0, max(twitch, 0), 0]
                self.step(g, leg, p * [1 + .12 * j, 1, 1 + .12 * j] * (1 - k) + curl * k)
            fr.append(g)
        self.add("death", fr, False)


def widow(b, lod, driver):
    i, body, belly = b.i, b.w("body"), b.w("belly")
    f1 = lambda p: join(.05, ell(p, (0, .82, .20), (.25, .15, .31)), ell(p, (0, .80, .45), (.155, .125, .13)), ell(p, (0, .90, .28), (.14, .09, .16)))
    f2 = lambda p: join(.05, ell(p, (0, .92, -.60), (.44, .42, .50)), ell(p, (0, .90, -.95), (.20, .20, .24)), ell(p, (0, .84, -.12), (.09, .08, .12)))

    def mark(c, n):
        m, x, z = np.full(len(c), "black", object), np.abs(c[:, 0]), c[:, 2] + .58
        under = (c[:, 1] < .80) & (x < .05 + .55 * np.abs(z)) & (np.abs(z) < .27)  # red hourglass, and one on each flank
        flank = (c[:, 1] > .74) & (c[:, 1] < 1.16) & (np.abs(z) < .05 + .85 * np.abs(c[:, 1] - .95))
        m[under | flank] = "leaf"
        return m
    ps = [sculpt(f1, (-.32, .58, -.18), (.32, 1.06, .64), .018, pick(lod, 760, 260, 80), "black", body, smooth=60), sculpt(f2, (-.50, .44, -1.24), (.50, 1.40, .04), .026, pick(lod, 1500, 420, 120), mark, belly, smooth=60)]
    for s, sx in SIDES:
        for x, y, z, r in ((.040, .855, .570, .030), (.105, .865, .535, .024), (.060, .915, .520, .019), (.130, .905, .480, .017))[:pick(lod, 4, 4, 2)]:
            ps.append(skin(S.lathe([(0, -r), (r, 0), (0, r)], pick(lod, 7, 4, 3), "glow", center=(sx * x, y, z)), body))
        q = pick(lod, 1, 1, 3)
        ps.append(sweep([(sx * .06, .78, .50), (sx * .075, .72, .62), (sx * .06, .58, .67), (sx * .035, .47, .62)][::q], np.array([.055, .058, .034, .003])[::q], pick(lod, 7, 5, 3), "black", b.w("fang_" + s)))
        if lod < 2:
            ps += [sweep([(sx * .060, .60, .668), (sx * .048, .53, .650), (sx * .033, .455, .615)], [.036, .024, .002], pick(lod, 6, 4), "leaf", b.w("fang_" + s)), sweep([(sx * .13, .76, .48), (sx * .20, .80, .68), (sx * .17, .60, .80)], [.030, .026, .012], pick(lod, 5, 4), "black", body)]
            ps += [sweep([(sx * .27, 1.33, z), (sx * .43, 1.16, z), (sx * .48, .94, z), (sx * .42, .74, z)], [.026, .024, .019, .003], pick(lod, 5, 4), "bone", belly) for z in (-.80, -.36)]  # ribs grip the belly
    for u, d, _, sole, _ in b.legs.values():
        a, k, e, n = b.at[i[u]], b.at[i[d]], np.array(sole), pick(lod, 7, 5, 3)
        out, q = norm((e - a) * [1, 0, 1]), pick(lod, 1, 1, 3)
        ps.append(sweep([a - out * .06, a + (k - a) * .35 + UP * .03, a + (k - a) * .8 + UP * .02, k][::q], np.array([.060, .052, .038, .046])[::q], n, "black", b.w(u)))
        shin = [k, k + (e - k) * .12 + out * .03, k + (e - k) * .5 + out * .045, k + (e - k) * .62 + out * .04, e]
        ps.append(sweep(shin if lod < 2 else shin[::4], [.046, .042, .030, .035, .004] if lod < 2 else [.046, .008], n, "black", b.w(d)))
        if lod < 2:
            ps.append(sweep([k + (e - k) * .30 + out * .040, k + (e - k) * .38 + out * .043], [.041, .039], n, "leaf", b.w(d)))
        for t in (.15, .3, .45, .6, .75) if lod == 0 else ():  # bristles
            o = k + (e - k) * t + out * .04
            ps.append(spike(o, o + out * .09 + UP * .06, .009, "black", b.w(d), 3))
    n, rng = pick(lod, 12, 8, 5), np.random.default_rng(4)  # torn blanket under the deck
    rows = [[((.30 + .18 * t) * np.sin(a), 1.335 - .30 * t ** 1.7 + (rng.uniform(-.02, .11) if t == 1 else 0), -.58 + (.32 + .20 * t) * np.cos(a)) for a in np.arange(n) * 2 * np.pi / n] for t in (0, .55, 1)]
    ps.append(skin(cloth(np.array(rows)[::-1], "cloth", closed=True, thick=.004, tint=1, smooth=60), belly))
    return ps + rails(b, lod, "bone", "bone", skirt=False, spikes=True, bone_="belly") + b.driver(driver, lod)


GIANT = ["idle", "walk", "swing_left", "swing_right", "toss", "stomp"] + SUFFER_GIANT


def giant(name, beast, make, driver, source):
    return dict(name=name, beast=beast, make=lambda lod: make(beast, lod, driver), states=GIANT, source=source, extra=beast.extra())
