"""Race versions of the shared clips. Same names and roles as the Human set, plus a few of their own."""
import numpy as np
from rig import CONTACT, IDX, Rig, join, retime, rot

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))


def pose(rig, m, fn):
    out = m.copy()
    for i in range(len(out)):
        fn(out[i], i / len(out) * 2 * np.pi)
    return out


class NecroRig(Rig):
    """Hunched, head pushed forward, a limp and a loose sway in the run."""

    def clip(self, name):
        m, loop = super().clip(name)
        if name in ("run", "walk", "sprint"):
            m = pose(self, m, self.shamble)
        elif name in ("idle", "sword_idle", "block"):
            m = pose(self, m, self.hunch)
        return m, loop

    def hunch(self, g, a):
        self.twist(g, "spine_01", rot(X, .10))
        self.twist(g, "spine_03", rot(X, .14) @ rot(Z, .05 * np.sin(a)))
        self.twist(g, "Head", rot(X, -.20) @ rot(Z, .10 + .05 * np.sin(a)))

    def shamble(self, g, a):
        self.twist(g, "spine_01", rot(X, .12) @ rot(Z, .10 * np.sin(a)))
        self.twist(g, "spine_03", rot(X, .16) @ rot(Y, .16 * np.sin(a + .6)))
        self.twist(g, "Head", rot(X, -.30) @ rot(Z, -.20 * np.sin(a) + .08))
        g[1:, 1, 3] -= .025 * (1 + np.sin(a))  # drops on one leg

    def all_clips(self):
        c = super().all_clips()
        idle = pose(self, c["zombie_idle"][0], lambda g, a: (self.twist(g, "spine_01", rot(X, -.22)), self.twist(g, "Head", rot(X, -.30))))
        c["zombie_idle"] = idle, True
        # A run with the arms stretched out in front.
        def grab(g, a):
            s = g[IDX["spine_03"], :3, 3]
            for side, sx in (("l", 1), ("r", -1)):
                w = .07 * np.sin(a + (0 if sx > 0 else 2.2))
                self.hold(g, side, s + np.array([sx * (.17 - w * .5), .02 + w, .50 + w]), [-sx * .9, .25, .2], [0, .25, 1], [sx, -1, -.2])
        c["zombie_run"] = (pose(self, c["run"][0], grab), True)

        def claw(sides, n=33, start=-.35):
            fr = []
            for i in range(n):
                g = idle[i % len(idle)].copy()
                k = start * ease(i, 0, 7) + (1 - start) * ease(i, 7, CONTACT + 1) - ease(i, CONTACT + 5, n - 1)
                turn = sum(1 if s == "r" else -1 for s in sides)
                self.twist(g, "spine_01", rot(Y, turn * (.5 * k)) @ rot(X, .30 * max(k, 0)))
                s = g[IDX["spine_03"], :3, 3]
                for side in sides:
                    sx = 1 if side == "l" else -1
                    up, reach = .38 * ease(i, 0, 7) * (1 - ease(i, 7, CONTACT + 3)), max(k, 0)
                    self.hold(g, side, s + np.array([sx * (.28 - .30 * reach), .10 + up - .22 * reach, .22 + .36 * reach]), [-sx * .8, .5, .3], [0, .3 - .6 * reach, 1], [sx, -.5, -.3])
                fr.append(g)
            return np.array(fr), False
        c["claw_right"], c["claw_left"], c["claw_both"] = claw("r"), claw("l"), claw("lr")
        return c


class ElfRig(Rig):
    """Upright and light: long steps, chest open, little sway."""

    def clip(self, name):
        if name == "run":
            m, loop = super().clip("sprint")
            n = 24  # a slower beat than the sprint, a quicker one than the Human run
            m = retime(np.concatenate([m, m[:1]]), [(0, 0), (len(m), n)], n)
            return pose(self, m, self.light), loop
        m, loop = super().clip(name)
        return (pose(self, m, self.proud) if name in ("idle", "sword_idle", "block") else m), loop

    def proud(self, g, a):
        self.twist(g, "spine_03", rot(X, -.05))
        self.twist(g, "Head", rot(X, .04))

    def light(self, g, a):
        self.twist(g, "spine_01", rot(X, -.12))
        self.twist(g, "Head", rot(X, .10))
        g[1:, 1, 3] += .02 * (1 + np.cos(2 * a)) / 2
