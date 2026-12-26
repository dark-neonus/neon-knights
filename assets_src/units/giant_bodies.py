"""Bodies of the giants that walk on two legs, in the pose of the human skeleton with its arms out: living tree, bear, abomination."""
from bear import *


def fist(q, r, x=.80, y=1.415, z0=-.06, k=1.0):
    """Closed hand around a shaft that runs along z."""
    d = ell(q, (x - .025 * k, y + .015, z0), (.060 * k, .044 * k, .078 * k))
    for i in range(4):
        z = z0 + (i - 1.5) * .040 * k
        path = [(x + .010, y + .040 * k, z), (x + .062 * k, y + .026 * k, z), (x + .068 * k, y - .030 * k, z), (x + .008, y - .052 * k, z)]
        d = join(.007, d, *[cap(q, a, b, r * (1 - .06 * abs(i - 1)), r * .92) for a, b in zip(path[:-1], path[1:])])
    return join(.010, d, cap(q, (x - .05 * k, y - .005, z0 + .070 * k), (x + .01, y - .038 * k, z0 + .092 * k), r * 1.15, r), cap(q, (x + .01, y - .038 * k, z0 + .092 * k), (x + .055 * k, y - .044 * k, z0 + .055 * k), r, r * .85))


def foot(q, x, r=.030, long=.10, wide=.030):
    d = join(.03, cap(q, (x, .055, -.075), (x + .008, .050, .055), .058, .056), ell(q, (x + .005, .040, .065), (.075, .040, .070)))
    for i in range(5):
        a = (i - 2) * wide
        d = join(.010, d, cap(q, (x + a, .034, .095), (x + a * 1.15, .026, .095 + long * (.62 - .10 * abs(i - 1.2))), r * (1.25 if i == 0 else 1), r * .85))
    return d


class Abomination(Body):
    """Sewn from several dead giants: one arm bigger, belly over the belt, ribs open on one side."""
    NAME, BUMPS = "abomination", False
    LO, HI, CELL = (-.97, -.03, -.36), (.97, 1.84, .40), .0115
    TRIS = (3300, 900, 210)

    def part(self, p):
        q, big = mirrored(p), np.clip(p[..., 0] * 9, 0, 1) * .16  # his left arm is the thicker one
        d = join(.07, ell(q, (0, 1.075, .055), (.265, .205, .255)), ell(q, (0, 1.30, -.02), (.255, .175, .195)), ell(q, (0, .985, -.03), (.225, .120, .185)))
        d = carve(.018, d, cap(q, (0, .965, .275), (.22, 1.005, .165), .014, .010))  # fold under the belly
        d = join(.035, d, ell(q, (.108, 1.365, .115), (.120, .078, .075)))
        d = join(.06, d, ell(q, (.10, 1.50, -.115), (.155, .115, .125)))
        arm = join(.035, ell(q, (.235, 1.465, -.07), (.120, .122, .122)), ell(q, (.365, 1.480, -.050), (.115, .066, .068)), ell(q, (.350, 1.430, -.095), (.125, .066, .066)), cap(q, (.43, 1.452, -.07), (.48, 1.45, -.07), .076, .074))
        arm = join(.035, arm, ell(q, (.545, 1.455, -.068), (.115, .084, .088)), cap(q, (.60, 1.442, -.07), (.735, 1.425, -.068), .070, .052))
        d = join(.045, d, arm - big * .13)
        d = join(.014, d, fist(q, .025, .812) - big * .05)
        d = join(.055, d, cap(q, (.130, .94, -.01), (.125, .58, .015), .140, .098), ell(q, (.130, .80, .055), (.105, .150, .085)))
        d = join(.035, d, cap(q, (.122, .55, .010), (.115, .13, -.045), .080, .056), ell(q, (.122, .405, -.045), (.078, .130, .080)), ell(q, (.122, .560, .078), (.050, .055, .036)))
        d = join(.030, d, foot(q, .115))
        for i in range(7):  # spine pushes through the skin
            y = 1.12 + .075 * i
            d = join(.022, d, ell(q, (0, y, -.200 - .075 * np.sin((y - 1.0) * 3.4)), (.026, .024, .030)))
        head = join(.028, ell(q, (0, 1.700, .015), (.083, .088, .098)), ell(q, (0, 1.625, .058), (.064, .056, .062)), cap(q, (.020, 1.582, .095), (0, 1.578, .102), .034), cap(q, (.052, 1.665, .062), (.074, 1.660, .020), .021))
        head = join(.012, head, cap(q, (.010, 1.722, .100), (.066, 1.728, .066), .017, .013), cap(q, (0, 1.700, .108), (0, 1.668, .114), .010, .013))
        head = carve(.010, head, ell(q, (.036, 1.692, .112), (.021, .017, .030)))
        head = carve(.007, head, ell(q, (.010, 1.658, .125), (.007, .007, .016)))
        head = carve(.006, head, cap(q, (0, 1.614, .150), (.046, 1.624, .100), .0125, .010))
        head = join(.010, head, cap(q, (.082, 1.690, -.005), (.098, 1.715, -.020), .020, .010))
        d = join(.045, d, cap(q, (0, 1.53, -.01), (0, 1.63, .02), .105, .078))
        d = join(.030, d, head)
        ribs = np.full(d.shape, 9.0)
        hole = ell(p, (-.205, 1.20, .125), (.085, .115, .105))
        d = carve(.012, d, hole)
        for i in range(4):
            y = 1.125 + .048 * i
            ribs = np.minimum(ribs, hose(p, [(-.285, y + .03, .02), (-.275, y + .01, .125), (-.205, y - .012, .205), (-.115, y - .02, .240)], [.013, .014, .013, .011], 9))
        teeth = np.minimum.reduce([cap(q, (x, 1.600 + .004 * i, z), (x, 1.626, z + .004), .0075, .004) for i, (x, z) in enumerate(((.008, .133), (.024, .128), (.039, .117)))])
        part = np.zeros(d.shape, int)
        part[(hole < .006) & (p[..., 2] > 0)] = 3
        for i, e in ((1, ribs), (2, teeth)):
            part[e < d] = i
            d = np.minimum(d, e)
        return np.maximum(d, -p[..., 1]), part

    SEAMS = [((.10, 1.20, .2), (.80, .55, .20)), ((-.30, 1.45, 0), (1, .12, 0)), ((.47, 1.45, 0), (1, -.10, .1)), ((0, 1.545, 0), (.12, 1, .25)), ((.0, 1.70, 0), (1, .28, .10)), ((-.12, .72, 0), (.1, 1, .1)), ((.12, .30, 0), (-.1, 1, .2)), ((-.60, 1.44, 0), (1, .1, -.1))]

    def cuts(self, p):
        """Signed distance to the nearest seam and the place along it; and which patch of skin this is."""
        best, along, patch = np.full(len(p), 9.0), np.zeros(len(p)), np.zeros(len(p), int)
        zones = [lambda x, y, z: (y > 1.0) & (y < 1.5) & (np.abs(x) < .3) & (z > -.05), lambda x, y, z: x < 0, lambda x, y, z: x > .3, lambda x, y, z: np.abs(x) < .20, lambda x, y, z: y > 1.6, lambda x, y, z: (x < 0) & (y < .9), lambda x, y, z: (x > 0) & (y < .6), lambda x, y, z: x < -.5]
        for i, ((o, n), zone) in enumerate(zip(self.SEAMS, zones)):
            n = norm(np.array(n, float))
            t = norm(np.cross(n, [.3, .2, 1.0]))
            b = np.cross(n, t)
            r = p - np.array(o, float)
            s = r @ n + .010 * np.sin(r @ t * 40 + i)
            ok = zone(*p.T)
            patch += (ok & (s > 0)) * (i + 1)
            m = ok & (np.abs(s) < np.abs(best))
            best[m], along[m] = s[m], (np.arctan2(r @ t, r @ b) * .22 if abs(o[0]) > .2 or i == 3 else r @ t)[m]
        return best, along, patch

    def fine(self, p, part):
        s, along, _ = self.cuts(p)
        skin = .0035 * noise3(p, 16, 3) + .0014 * noise3(p, 60, 4) + .0016 * np.abs(noise3(p * [1, 2.2, 1], 26, 5))
        seam = -.006 * np.clip(1 - np.abs(s) / .006, 0, 1) + .003 * np.clip(1 - np.abs(np.abs(s) - .011) / .008, 0, 1)
        return np.where((part == 1) | (part == 2), .001 * noise3(p, 50, 6), skin + seam)

    def paint(self, p, n, part, h):
        s, along, patch = self.cuts(p)
        x, y, z = p.T
        a, b = noise3(p, 8, 7)[:, None], noise3(p, 21, 8)[:, None]
        tones = np.array([[.41, .47, .36], [.50, .49, .40], [.37, .41, .37], [.47, .43, .37], [.36, .45, .38], [.46, .50, .42], [.40, .39, .34]])
        c = tones[patch % 7] * (1 + .12 * a + .08 * b)
        bruise = np.clip(noise3(p, 6, 9) * 1.6 - .55, 0, .65)[:, None]
        c = c * (1 - bruise) + np.array([.27, .17, .27]) * bruise
        vein = np.clip(1 - np.abs(noise3(p, 10, 10)) * 22, 0, 1)[:, None] * np.clip(a + .5, 0, 1) * .5
        c = c * (1 - vein) + np.array([.17, .24, .25]) * vein
        c = c * np.clip(1 + 45 * h[:, None], .6, 1.35)
        sore = np.clip(1 - np.abs(s) / .020, 0, 1)[:, None] * .75
        c = c * (1 - sore) + np.array([.47, .17, .13]) * sore
        stitch = (np.abs(s) < .0035) | ((np.abs(s) < .019) & (np.abs((along / .030) % 1 - .5) < .11))
        c = np.where(stitch[:, None], [.055, .045, .04], c)
        raw = np.array([.36, .055, .045]) * (1 + .4 * b)
        c = np.where((part == 3)[:, None], raw, c)
        c = np.where((part == 1)[:, None], np.array([.78, .72, .57]) * (1 + .15 * b), c)
        c = np.where((part == 2)[:, None], np.array([.74, .66, .44]) * (1 + .15 * b), c)
        q = np.c_[np.abs(x), y, z]
        eye = np.clip(1.25 - np.linalg.norm((q - [.036, 1.692, .104]) / [.030, .025, .035], axis=1), 0, 1)
        mouth = np.clip(1.3 - np.linalg.norm((q - [.016, 1.617, .125]) / [.040, .014, .035], axis=1), 0, 1) * (part != 2)
        c = c * (1 - .92 * np.clip(2 * np.maximum(eye, mouth), 0, 1))[:, None]
        pants = (y < .985 + .012 * np.sin(np.arctan2(x, z) * 9)) & (y > .50 + .05 * np.sin(x * 60 + z * 47)) & (np.abs(x) < .32)
        weave = 1 + .10 * np.sign(np.sin(x * 420) * np.sin(y * 420)) + .25 * a[:, 0]
        return np.where(pants[:, None], np.array([.21, .165, .125]) * weave[:, None], c)


class BearMan(BearBody):
    """The bear that walks upright."""
    NAME, BUMPS = "bearman", False
    LO, HI, CELL = (-.97, -.03, -.36), (.97, 1.95, .42), .0115
    TRIS = (3300, 900, 210)
    K, AT, FROM = .84, np.array([0, 1.690, .035]), np.array([0, 1.195, .925])

    def skull(self, q):
        """Into the space of the four-footed bear's head."""
        return (q - self.AT) / self.K + self.FROM

    def part(self, p):
        q = mirrored(p)
        s = self.skull(q)
        d = join(.08, ell(q, (0, 1.075, .025), (.262, .235, .245)), ell(q, (0, 1.32, -.03), (.265, .195, .200)), ell(q, (0, .97, -.02), (.225, .13, .195)))
        d = join(.04, d, ell(q, (.110, 1.385, .100), (.130, .085, .070)))
        d = join(.07, d, ell(q, (.10, 1.52, -.10), (.160, .115, .125)))
        arm = join(.04, ell(q, (.235, 1.465, -.07), (.125, .118, .122)), ell(q, (.365, 1.478, -.052), (.120, .068, .072)), ell(q, (.350, 1.430, -.092), (.130, .072, .070)), cap(q, (.43, 1.452, -.07), (.48, 1.45, -.07), .080, .080))
        arm = join(.04, arm, ell(q, (.560, 1.450, -.070), (.130, .092, .096)), cap(q, (.60, 1.442, -.07), (.735, 1.425, -.068), .082, .070))
        d = join(.05, d, arm)
        hand = fist(q, .032, .812, k=1.12)
        d = join(.020, d, hand)
        d = join(.06, d, cap(q, (.130, .94, -.01), (.125, .58, .015), .150, .108), ell(q, (.135, .80, .040), (.115, .160, .100)))
        d = join(.04, d, cap(q, (.122, .55, .010), (.115, .13, -.045), .092, .068), ell(q, (.122, .405, -.045), (.088, .135, .090)))
        d = join(.035, d, ell(q, (.115, .050, .015), (.082, .056, .135)))
        for i in range(5):
            d = join(.012, d, ell(q, (.115 + (i - 2) * .033, .040, .125 - .009 * (i - 2) ** 2), (.021, .034, .040)))
        d = join(.07, d, cap(q, (0, 1.52, -.02), (0, 1.66, .0), .150, .118))
        d = join(.045, d, self.head(s) * self.K)
        fur = .008 * strands(q, np.where(q[..., :1] > .30, [1., .1, 0], [0, 1., .15]), 27, 7, 3) * np.clip((q[..., 1] - .08) * 6, 0, 1) * np.clip((.13 - q[..., 2] + 9 * (q[..., 1] < 1.56)) * 8, 0, 1) * np.clip((.72 - q[..., 0]) * 9, 0, 1)
        d = d - fur
        jaw, nose, eye, fangs = [e * self.K for e in self.mouth(s)]
        claws = np.full(d.shape, 9.0)
        for i in range(5):
            x = .115 + (i - 2) * .036
            o = .150 - .009 * (i - 2) ** 2
            claws = np.minimum(claws, cap(q, (x, .040, o), (x + (i - 2) * .003, .010, o + .055), .013, .003))
        for i in range(4):
            z = -.06 + (i - 1.5) * .045
            claws = np.minimum(claws, cap(q, (.812, 1.352, z), (.768, 1.352, z), .012, .003))
        part = np.zeros(d.shape, int)
        for i, e in ((1, jaw), (2, nose), (3, eye), (4, claws), (5, fangs)):
            part[e < d] = i
            d = np.minimum(d, e)
        return np.maximum(d, -p[..., 1]), part

    def fine(self, p, part):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        arm = (q[:, :1] > .30)
        way = np.where(arm, [1., .1, 0], [0, 1., .12])
        face = np.clip((q[:, 1:2] - 1.60) * 12, 0, 1) * np.clip((q[:, 2:3] - .02) * 12, 0, 1)
        way = way * (1 - face) + np.array([-.25, -.3, 1.]) * face
        h = .0032 * strands(q, way, 105, 11, 11) + .0030 * strands(q, way, 52, 6, 12)
        return np.where(part >= 2, 0, h * np.where(q[:, 2] > .16, np.where(q[:, 1] > 1.6, .35, 1), 1))

    def paint(self, p, n, part, h):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        x, y, z = q.T
        head = np.clip((y - 1.60) * 14, 0, 1) * (x < .2)
        a = noise3(q, 6, 7)
        dark = np.clip(np.clip((.50 - y) * 1.6, 0, .5) + np.clip((x - .60) * 4, 0, .55) + .10 * a, 0, 1)[:, None]
        c = np.array([.35, .205, .110]) * (1 - dark) + np.array([.150, .088, .055]) * dark
        chest = (np.clip(1 - np.linalg.norm((q - [0, 1.40, .16]) / [.19, .13, .16], axis=1), 0, 1) * 1.6 + .35 * np.clip(1.2 - np.linalg.norm((q - [0, 1.10, .24]) / [.17, .17, .16], axis=1), 0, 1)).clip(0, .75)[:, None]
        c = c * (1 - chest) + np.array([.56, .40, .23]) * chest
        c = c * np.clip(1 + 100 * h[:, None], .45, 1.7)
        f = BearBody.paint(self, self.skull(q), n, part, h)
        return np.where((head > .3)[:, None] | (part >= 1)[:, None], f, c)


class Dendroid(Body):
    """An old tree that walks: limbs of twisted roots, a face in the bark."""
    NAME, BUMPS = "dendroid", False
    LO, HI, CELL = (-.92, -.02, -.34), (.92, 1.92, .30), .0112
    TRIS = (3300, 900, 210)

    @staticmethod
    def rope(q, path, r, turn, n=3, thick=.60, phase=0.0, steps=16):
        """Strands wound around a line."""
        path, d = np.array(path, float), np.full(q.shape[:-1], 9.0)
        t = np.linspace(0, len(path) - 1, steps)
        c = np.stack([np.interp(t, np.arange(len(path)), path[:, i]) for i in range(3)], 1)
        rad = np.interp(t, np.arange(len(path)), r)
        ax = norm(path[-1] - path[0])
        u = norm(np.cross(ax, [0, 0, 1.0]))
        w = np.cross(ax, u)
        for k in range(n):
            a = 2 * np.pi * k / n + phase + turn * t / (len(path) - 1)
            line = c + (np.sin(a)[:, None] * u + np.cos(a)[:, None] * w) * rad[:, None] * (1 - thick * .72)
            s = np.full(q.shape[:-1], 9.0)
            for i in range(steps - 1):
                s = np.minimum(s, cap(q, line[i], line[i + 1], rad[i] * thick, rad[i + 1] * thick))
            d = join(.010, d, s)
        return d

    def part(self, p):
        q = mirrored(p)
        a, y = np.arctan2(p[..., 0], p[..., 2] + .03), p[..., 1]
        trunk = join(.06, cap(q, (0, .96, -.03), (0, 1.18, -.03), .150, .128), cap(q, (0, 1.20, -.02), (0, 1.42, -.03), .134, .175), ell(q, (.10, 1.455, -.04), (.150, .095, .135)))
        trunk = trunk + .013 * np.sin(a * 7 + 5 * np.sin(y * 4) + y * 9) + .006 * np.sin(a * 17 - y * 21)
        trunk = join(.02, trunk, self.rope(q, [(.05, .98, .09), (.12, 1.20, .10), (.10, 1.42, .09)], [.040, .038, .030], 2.5, 2))
        trunk = carve(.02, trunk, ell(p, (.035, 1.20, .135), (.030, .055, .05)))  # knothole
        arm = join(.02, self.rope(q, [(.14, 1.47, -.05), (.30, 1.465, -.06), (.46, 1.45, -.07)], [.100, .080, .066], 2.6), self.rope(q, [(.44, 1.45, -.07), (.58, 1.445, -.07), (.74, 1.425, -.07)], [.068, .088, .070], -3.0, 4, .52), ell(q, (.77, 1.42, -.06), (.070, .050, .078)))
        leg = join(.02, self.rope(q, [(.110, 1.0, -.01), (.120, .78, .01), (.115, .53, .0)], [.125, .102, .078], 2.2, 4, .52), self.rope(q, [(.115, .55, .0), (.115, .32, -.02), (.115, .07, -.06)], [.076, .080, .092], -2.4, 4, .52), ell(q, (.118, .545, .055), (.050, .060, .040)))
        d = join(.035, trunk, arm, leg)
        d = join(.022, d, hose(q, [(.10, 1.50, -.10), (.17, 1.62, -.12), (.20, 1.76, -.10), (.27, 1.86, -.13)], [.055, .040, .028, .008], 9), hose(q, [(.16, 1.50, -.03), (.26, 1.60, .0), (.36, 1.66, -.02)], [.045, .030, .008], 7))
        head = join(.035, cap(q, (0, 1.50, -.02), (0, 1.70, .0), .100, .092), cap(q, (0, 1.66, .045), (0, 1.565, .080), .060, .042)) + .006 * np.sin(a * 11 + 6 * np.sin(y * 9))
        head = join(.012, head, cap(q, (.010, 1.722, .108), (.092, 1.768, .055), .020, .013), hose(q, [(0, 1.735, .100), (0, 1.690, .128), (0, 1.648, .142)], [.014, .016, .021], 7), cap(q, (.050, 1.662, .085), (.075, 1.640, .045), .022, .016))
        head = carve(.010, head, ell(q, (.042, 1.698, .115), (.027, .017, .042)))
        head = carve(.008, head, cap(q, (0, 1.612, .145), (.048, 1.600, .098), .0115, .008))
        d = join(.030, d, head)
        return d, (carve(.0, ell(q, (.042, 1.698, .100), (.030, .020, .035)), d - 9) < 0).astype(int)

    def fine(self, p, part):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        way = np.where(q[:, :1] > .28, [1., 0, 0], [0, 1., 0])
        crack = np.abs(strands(q, way, 38, 8, 3))
        return .0065 * np.clip(crack * 2.6, 0, 1) + .0020 * strands(q, way, 100, 14, 4)

    def paint(self, p, n, part, h):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        x, y, z = q.T
        a = noise3(p, 7, 7)[:, None]
        k = np.clip(h[:, None] / .0065, 0, 1.2)
        c = np.array([.105, .072, .050]) * (1 - k) + np.array([.425, .325, .225]) * k * (1 + .16 * a)
        grey = np.clip(noise3(p, 5, 8), 0, .5)[:, None]
        c = c * (1 - grey) + np.array([.40, .39, .33]) * k * grey
        moss = (np.clip((n[:, 1] - .15) * 2.6, 0, 1) * np.clip((noise3(p, 12, 9) + .35 * (y > 1.4) - .05) * 5, 0, 1) + np.clip((.16 - y) * 5, 0, .6))[:, None].clip(0, .9)
        c = c * (1 - moss) + np.array([.24, .37, .10]) * (.55 + .6 * k) * (1 + .3 * a) * moss
        eye = np.clip(1.3 - np.linalg.norm((q - [.042, 1.698, .106]) / [.030, .020, .040], axis=1), 0, 1)
        mouth = np.clip(1.25 - np.linalg.norm((q - [.020, 1.608, .125]) / [.040, .013, .040], axis=1), 0, 1)
        return c * (1 - .94 * np.clip(2.2 * np.maximum(eye, mouth), 0, 1))[:, None]
