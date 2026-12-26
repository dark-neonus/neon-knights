"""Clips of the later units: crossbow run, two-handed weapons, staffs, bare fists and the ghost. Mixed into every race's rig."""
import numpy as np
from rig import CONTACT, IDX, join, norm, retime, rot

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))


def track(keys, t):
    """Value between keys [(frame, vector)], slow at every key."""
    f = [k for k, _ in keys]
    i = int(np.clip(np.searchsorted(f, t, "right") - 1, 0, len(keys) - 2))
    k = ease(t, f[i], f[i + 1])
    return np.array(keys[i][1], float) * (1 - k) + np.array(keys[i + 1][1], float) * k


# Two hands on one shaft: grip x y z, direction of the shaft x y z, turn of the chest, lean forward.
GUARD = (-.10, 1.08, .32, .20, .92, .32, -.10, .05)
SLASH = [(0, GUARD), (7, (-.30, 1.48, .10, -.75, .55, -.45, -.60, .0)), (CONTACT, (.0, 1.24, .46, .10, .02, 1, .15, .16)), (17, (.30, 1.04, .26, .92, -.30, .20, .60, .20)), (24, (.24, 1.05, .28, .6, .5, .3, .35, .1)), (36, GUARD)]
BACK = [(0, GUARD), (7, (.24, 1.42, .16, .80, .50, -.35, .60, .0)), (CONTACT, (.02, 1.22, .46, -.05, .02, 1, -.05, .16)), (17, (-.34, 1.06, .22, -.95, -.20, .15, -.60, .18)), (24, (-.26, 1.08, .26, -.5, .6, .3, -.35, .1)), (36, GUARD)]
OVER = [(0, GUARD), (7, (-.04, 1.72, .08, .0, .45, -.90, -.05, -.22)), (CONTACT, (.0, 1.10, .46, .0, -.22, 1, .05, .34)), (16, (.0, .92, .42, .0, -.52, .85, .05, .42)), (24, (.0, .96, .40, .05, -.1, 1, .0, .3)), (38, GUARD)]
STAB = [(0, GUARD), (7, (-.26, 1.18, .08, .15, .05, 1, -.55, .0)), (CONTACT, (-.02, 1.26, .50, .0, .02, 1, .25, .28)), (16, (-.02, 1.24, .48, .0, .0, 1, .25, .28)), (33, GUARD)]


class More:
    def two_hand(self, keys, base, gap=.17, scale=1.0, total=None):
        total = total or keys[-1][0] + 1
        out = []
        for i in range(total):
            g = base[i % len(base)].copy()
            q = track(keys, i * keys[-1][0] / (total - 1) if scale == 1 else i)
            self.twist(g, "spine_01", rot(Y, q[6]) @ rot(X, q[7]))
            self.twist(g, "neck_01", rot(Y, -.8 * q[6]) @ rot(X, -.6 * q[7]))
            self.both(g, q[:3], q[3:6], gap)
            out.append(g)
        return np.array(out)

    def both(self, g, grip, shaft, gap=.17):
        shaft = norm(np.array(shaft, float))
        out = norm(np.cross(shaft, [1.0, 0, 0]) if abs(shaft[0]) < .8 else np.cross(shaft, [0, 0, -1.0]))
        z = out if out @ np.array([0, -.3, 1.0]) > 0 else -out
        self.hold(g, "r", grip, shaft, z, [-1, -.8, -.1])
        self.hold(g, "l", np.array(grip) - shaft * gap, shaft, z, [1, -.8, -.1])

    def more(self, c):
        """New clips from the finished set c."""
        run, wide, idle = c["run"][0], c["block"][0], c["idle"][0]
        each = lambda m, fn: np.array([(lambda g: (fn(g, 2 * np.pi * i / len(m)), g)[1])(m[i].copy()) for i in range(len(m))])
        up, out = np.array([0, 1.0, 0]), {}
        heavy = run.copy()  # big units would sail through the air: keeps a foot near the ground
        for g in heavy:
            g[1:, 1, 3] -= .85 * max(min(g[IDX["ball_" + q], 1, 3] - self.bind["ball_" + q][1, 3] for q in "lr"), 0)
        chest = lambda g: g[IDX["spine_03"], :3, 3] - [0, 1.311, 0]

        # crossbow
        def carry(g, a):
            o = chest(g) + np.array([-.13, 1.16, .20])
            aim = norm(np.array([.55, -.25, .8]))
            self.hold(g, "r", o, [0, 1, .25], aim, [-1, -.8, 0])
            self.hold(g, "l", o + aim * .32 + [0, -.02, 0], [-.9, .2, .2], [.1, 1, .1], [1, -1, 0])
        out["xbow_run"] = each(run, carry), True

        def tilted(a, side):
            m = c["xbow_shoot"][0].copy()
            for i in range(len(m)):
                k = ease(i, 0, 6) * (1 - ease(i, 14, 24))
                self.twist(m[i], "spine_01", rot(X, -a * k) @ rot(Z, side * k))
            return m, False
        out["xbow_high"], out["xbow_snap"] = tilted(.32, 0), tilted(.0, .22)

        # great swords, hammers, logs
        still = np.repeat(wide[:1], 60, 0)
        out["great_idle"] = np.array([(lambda g, a: (self.both(g, np.array(GUARD[:3]) + [0, .012 * np.sin(a), 0], np.array(GUARD[3:6]) + [.04 * np.sin(a), 0, 0]), g)[1])(still[i].copy(), 2 * np.pi * i / 60) for i in range(60)]), True
        out["great_run"] = each(heavy, lambda g, a: self.both(g, chest(g) + [-.17, 1.24, .20], [-.22, .80, -.50])), True
        for n, k in (("great_slash", SLASH), ("great_back", BACK), ("great_over", OVER), ("great_stab", STAB)):
            out[n] = self.two_hand(k, wide), False
        slow = lambda k: [(f if f <= CONTACT else round(CONTACT + (f - CONTACT) * 1.5), q) for f, q in k]
        for n, k in (("maul_slash", SLASH), ("maul_back", BACK), ("maul_over", OVER)):
            out[n] = self.two_hand(slow(k), wide), False

        # staffs: right hand on the staff, left hand shapes the spell
        def staff(g, r, d, l=None, turn=0.0, lean=0.0):
            self.twist(g, "spine_01", rot(Y, turn) @ rot(X, lean))
            self.twist(g, "neck_01", rot(Y, -.8 * turn) @ rot(X, -.6 * lean))
            self.hold(g, "r", r, d, [-.2, 0, 1], [-1, -.7, -.3])
            if l is not None: self.hold(g, "l", l, [-.7, .5, .2], [.1, .9, .5], [1, -.8, -.2])
        rest = (-.36, 1.10, .22, 0, 1, .06, .22, .98, .16, 0, 0)
        out["staff_idle"] = each(idle, lambda g, a: staff(g, (-.36, 1.10 + .006 * np.sin(a), .22), (0, 1, .06))), True
        out["staff_run"] = each(heavy, lambda g, a: self.hold(g, "r", chest(g) + [-.34, 1.10, .20], [.1, .85, .55], [0, -.3, 1], [-1, -.7, -.3])), True
        sets = {"cast_throw": [(0, rest), (7, (-.42, 1.42, -.02, -.1, .85, -.5, .25, 1.35, .42, -.5, -.08)), (CONTACT, (-.12, 1.36, .50, .0, .45, .9, .32, 1.10, .12, .35, .18)), (18, (-.12, 1.34, .48, .0, .4, .9, .32, 1.08, .12, .35, .18)), (40, rest)],
                "cast_sweep": [(0, rest), (7, (.05, 1.40, .32, .8, .7, -.2, .34, 1.2, .25, .5, .0)), (CONTACT, (-.30, 1.30, .42, -.25, .5, .85, .20, 1.38, .46, -.2, .12)), (18, (-.42, 1.20, .25, -.7, .6, .4, .28, 1.32, .40, -.45, .1)), (40, rest)],
                "cast_raise": [(0, rest), (6, (-.34, 1.12, .25, 0, 1, .2, .25, 1.05, .30, 0, .15)), (CONTACT, (-.28, 1.86, .18, .0, 1, .1, .30, 1.80, .20, 0, -.18)), (22, (-.28, 1.84, .18, .0, 1, .1, .30, 1.78, .20, 0, -.18)), (42, rest)],
                "cast_slam": [(0, rest), (7, (-.28, 1.62, .20, .0, 1, .0, .26, 1.45, .30, 0, -.12)), (CONTACT, (-.24, .98, .38, .0, 1, .12, .34, 1.02, .36, 0, .30)), (20, (-.24, .98, .38, .0, 1, .12, .34, 1.02, .36, 0, .30)), (42, rest)]}
        for n, k in sets.items():
            fr = []
            for i in range(k[-1][0] + 1):
                g, q = idle[i % len(idle)].copy(), track(k, i)
                free = min(ease(i, 0, 5), 1 - ease(i, k[-1][0] - 8, k[-1][0]))
                l0 = g[IDX["hand_l"], :3, 3].copy()
                staff(g, q[:3], q[3:6], l0 * (1 - free) + q[6:9] * free if free > .02 else None, q[9], q[10])
                fr.append(g)
            fr = np.array(fr)
            out[n] = join(join(np.repeat(out["staff_idle"][0][:1], 4, 0), fr[1:], 3), np.repeat(out["staff_idle"][0][:1], 6, 0), 5), False

        # bare fists of the tree men: wide, heavy swings
        def loom(g, a):
            self.twist(g, "spine_01", rot(X, .12) @ rot(Z, .03 * np.sin(a)))
            for s, sx in (("l", 1), ("r", -1)):
                self.hold(g, s, chest(g) + [sx * (.40 + .01 * np.sin(a)), .88, .16], [-sx * .2, -.35, 1], [sx * -.2, -1, -.2], [sx, .1, -.8])
        out["fist_idle"] = each(np.repeat(wide[:1], 60, 0), loom), True

        def stride(g, a):
            self.twist(g, "spine_01", rot(X, .10) @ rot(Z, .09 * np.sin(a)))
            for s, sx in (("l", 1), ("r", -1)):
                self.hold(g, s, chest(g) + [sx * .42, .92, .10 - sx * .26 * np.sin(a)], [-sx * .2, -.35, 1], [sx * -.2, -1, -.2], [sx, .1, -.8])
        out["fist_run"] = each(heavy, stride), True
        low = {s: (sx * .40, .88, .16) for s, sx in (("l", 1), ("r", -1))}

        def blow(hit, turn, over=False):
            fr = []
            for i in range(40):
                g = wide[0].copy()
                t = track([(0, (0, .05)), (7, (-turn, -.15)), (CONTACT, (.8 * turn, .30)), (18, (turn, .34)), (39, (0, .05))], i)
                self.twist(g, "spine_01", rot(Y, t[0]) @ rot(X, t[1]))
                self.twist(g, "neck_01", rot(Y, -.8 * t[0]) @ rot(X, -.5 * t[1]))
                for s, sx in (("l", 1), ("r", -1)):
                    way = [(0, low[s]), (39, low[s])]
                    if s in hit:
                        way = [(0, low[s]), (7, (sx * .30, 1.80, -.05) if over else (sx * .62, 1.42, -.10)), (CONTACT, (sx * .10, 1.18, .55)), (18, (sx * .06, .86, .50) if over else (-sx * .20, 1.0, .46)), (39, low[s])]
                    p = track(way, i)
                    self.hold(g, s, p, [-sx * .3, .1, 1] if i < 5 or i > 26 else [-sx * .8, .4, .3], [0, -.6, 1], [sx, .2, -.6])
                fr.append(g)
            return np.array(fr), False
        out["fist_right"], out["fist_left"], out["fist_both"] = blow("r", .6), blow("l", -.6), blow("lr", .0, True)

        # ghost: hangs in the air, arms adrift; the scream throws everything open
        def drift(g, a, lean=.0, lift=.10):
            legs = [b for b in IDX if b[:4] in ("thig", "calf", "foot", "ball")]
            self.twist(g, "spine_01", rot(X, lean + .05 * np.sin(a)) @ rot(Z, .05 * np.sin(a + 1)))
            self.twist(g, "Head", rot(X, -.6 * lean + .06 * np.sin(a + 2)))
            g[1:, 1, 3] += lift + .05 * np.sin(a)
            for s, sx in (("l", 1), ("r", -1)):
                w = .05 * np.sin(a + sx)
                self.hold(g, s, chest(g) + [sx * (.26 + w * .4), 1.12 + w, .34 - lean * .5], [-sx * .7, .3, .4], [0, -.4, 1], [sx, -.4, -.5])
        out["ghost_idle"] = each(np.repeat(idle[:1], 80, 0), lambda g, a: drift(g, a)), True
        out["ghost_run"] = each(np.repeat(idle[:1], 40, 0), lambda g, a: drift(g, a, .62, .14)), True

        def scream(wideness, high):
            fr = []
            for i in range(44):
                g = idle[0].copy()
                k = -.5 * ease(i, 0, 6) + 1.5 * ease(i, 6, CONTACT) - ease(i, 26, 43)
                shake = .03 * np.sin(i * 2.4) * max(k, 0)
                self.twist(g, "spine_01", rot(X, .30 * k))
                self.twist(g, "Head", rot(X, -.35 * max(k, 0)) @ rot(Z, 3 * shake))
                g[1:, 1, 3] += .10 + .08 * max(k, 0)
                for s, sx in (("l", 1), ("r", -1)):
                    p = np.array([sx * .26, 1.12, .34]) * (1 - max(k, 0)) + np.array([sx * wideness + shake, high, .22]) * max(k, 0) + [0, .1, -.12 * max(-k, 0)]
                    self.hold(g, s, p + [0, 0, 0], [-sx * .5, .7, .1], [sx * .3, .3, 1], [sx, -.4, -.5])
                fr.append(g)
            return np.array(fr), False
        out["ghost_scream"], out["ghost_wail"], out["ghost_reach"] = scream(.58, 1.50), scream(.40, 1.80), scream(.16, 1.38)

        # The count: stands still and straight, glides, and strikes without haste.
        still = np.repeat(idle[:1], 120, 0)

        def lord(g, a, lean=0.0):
            self.twist(g, "spine_03", rot(X, -.17 + lean))
            self.twist(g, "Head", rot(X, .13 - lean + .015 * np.sin(a)) @ rot(Y, .06 * np.sin(a)))
            self.hold(g, "r", chest(g) + [-.34, .86, .16 - .3 * lean], [-.18, -.62, .76], [.1, -.7, -.6], [-1, -.3, -.8])
            self.hold(g, "l", chest(g) + [.17, 1.02 + .006 * np.sin(a), .30], [-.75, .62, .15], [-.2, .2, 1], [1, -.7, -.2])
        out["count_idle"] = each(still, lord), True
        out["count_run"] = each(np.repeat(idle[:1], 48, 0), lambda g, a: lord(g, a, .16)), True

        def duel(keys, n=36):
            """keys: (frame, (right grip, blade, left grip, turn, lean, glide ahead))."""
            fr = []
            for i in range(n):
                g, q = idle[0].copy(), track(keys, i)
                self.twist(g, "spine_01", rot(Y, q[9]) @ rot(X, q[10]))
                self.twist(g, "neck_01", rot(Y, -.8 * q[9]) @ rot(X, -.7 * q[10]))
                d = norm(q[3:6])
                z = np.array([0, 0, 1.0]) if abs(d[2]) < .75 else np.array([0, -1.0, 0])
                self.hold(g, "r", q[:3], d, z, [-1, -.5, -.5])
                self.hold(g, "l", q[6:9], [-.7, .6, .2], [-.2, .2, 1], [1, -.6, -.4])
                g[1:, 2, 3] += q[11]
                fr.append(g)
            return np.array(fr), False
        low = (-.34, .86, .16, -.18, -.62, .76, .17, 1.02, .30, 0, 0, 0)
        out["count_slash"] = duel([(0, low), (7, (-.46, 1.52, -.05, -.6, .75, -.4, .30, 1.10, .20, -.55, -.05, -.05)), (CONTACT, (-.05, 1.22, .55, .35, .05, .95, .40, 1.05, .05, .25, .10, .12)), (18, (.26, 1.02, .34, .95, -.2, .25, .46, 1.0, -.10, .55, .10, .10)), (35, low)])
        out["count_back"] = duel([(0, low), (7, (.24, 1.38, .22, .85, .5, -.2, .34, 1.0, .0, .60, .0, -.04)), (CONTACT, (-.08, 1.24, .55, -.25, .05, 1, .34, .95, -.05, -.05, .08, .12)), (18, (-.55, 1.25, .16, -.95, .1, .1, .36, .95, .0, -.55, .02, .10)), (35, low)])
        out["count_claw"] = duel([(0, low), (7, (-.40, .95, -.10, -.4, -.3, -.8, .50, 1.62, .0, .60, -.10, -.05)), (CONTACT, (-.46, .95, -.16, -.4, -.4, -.8, .02, 1.28, .60, -.35, .14, .16)), (18, (-.46, .95, -.16, -.4, -.4, -.8, -.24, 1.0, .42, -.60, .12, .14)), (35, low)])
        out["count_pierce"] = duel([(0, low), (7, (-.34, 1.30, -.15, .05, .05, 1, .34, 1.20, .34, -.70, -.05, -.12)), (CONTACT, (-.12, 1.32, .62, .02, .0, 1, .52, 1.25, -.25, .35, .18, .30)), (17, (-.12, 1.30, .60, .02, .0, 1, .52, 1.25, -.25, .35, .18, .30)), (35, low)])
        out.update(self.civil(c))
        return out

    def civil(self, c):
        """People without weapons: a brawl with fists, and what they do all day. The hands are empty; tools are weapons of their own files."""
        out, idle = {}, c["idle"][0]
        for name, lib, src, hand in (("box_right", 1, "Punch_Cross", "hand_r"), ("box_left", 1, "Punch_Jab", "hand_l"), ("box_hook", 2, "Melee_Hook", "hand_r")):
            m = self.raw(lib, src)
            m = m.copy()
            m[:, 1:, :3, 3] -= (m[:, 1, :3, 3] - idle[0, 1, :3, 3])[:, None] * [1, 0, 1]
            hit = max(int(np.argmax(m[:, IDX[hand], 2, 3] - m[:, 1, 2, 3])), 2)
            m = retime(m, [(0, 4), (hit, CONTACT), (len(m) - 1, 24)], 25)[4:]
            out[name] = join(join(np.repeat(idle[:1], 5, 0), m, 4), np.repeat(idle[:1], 9, 0), 7), False
        for name, lib, src in (("sit", 1, "Sitting_Idle_Loop"), ("sit_talk", 1, "Sitting_Talking_Loop"), ("talk", 1, "Idle_Talking_Loop"), ("carry", 2, "Walk_Carry_Loop"), ("harvest", 2, "Farm_Harvest"), ("sow", 2, "Farm_PlantSeed"), ("mend", 1, "Fixing_Kneeling"), ("arms_folded", 2, "Idle_FoldArms_Loop")):
            m = self.raw(lib, src)
            out[name] = (m[:-1] if "Loop" in src else join(m[6:], m[:7], 6)), True

        def work(keys, n, one):
            fr = []
            for i in range(n):
                g, q = c["block" if not one else "idle"][0][0].copy(), track(keys, i)
                self.twist(g, "spine_01", rot(Y, q[6]) @ rot(X, q[7]))
                self.twist(g, "neck_01", rot(X, .10))
                if one:
                    self.hold(g, "r", q[:3], q[3:6], [0, -.3, 1], [-1, -.6, -.5])
                    self.hold(g, "l", [.16, .98, .40], [-.9, .2, .2], [0, -.6, 1], [1, -.7, -.3])
                else:
                    self.both(g, q[:3], q[3:6], .42)
                fr.append(g)
            return np.array(fr), True
        up, low = (-.06, 1.42, .30, .05, .75, .65, -.08, .05), (.0, .92, .52, .02, -.42, .90, .06, .50)
        out["hoe"] = work([(0, up), (9, (-.06, 1.52, .20, .05, .95, .2, -.10, .0)), (17, low), (22, low), (32, (.02, .98, .36, .02, -.30, .95, .02, .46)), (47, up)], 47, False)
        raised, hit = (-.30, 1.42, .12, -.05, .8, -.5, -.18, .10), (-.12, 1.04, .46, .15, .05, 1, .08, .26)
        out["hammer"] = work([(0, hit), (3, (-.13, 1.10, .45, .1, .3, 1, .06, .24)), (13, raised), (16, raised), (22, hit), (24, hit)], 24, True)
        return out

    def all_clips(self):
        c = super().all_clips()
        c.update(self.more(c))
        return c
