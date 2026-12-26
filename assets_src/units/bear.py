"""Body of the great bear: a brown bear with its shoulder hump, broad low head, dished face and flat feet."""
from body import *


def strands(q, way, fine, long, seed):
    """Fur: noise that is stretched along the lie of the hair."""
    t = way / np.maximum(np.linalg.norm(way, axis=-1, keepdims=True), 1e-9)
    return noise3(q * fine - t * (q * t).sum(-1, keepdims=True) * (fine - long), 1.0, seed)


class BearBody(Body):
    NAME = "bear"
    LO, HI, CELL = (-.52, -.03, -1.0), (.52, 1.55, 1.40), .0120
    SIDE = [(-.93, 1.05, .95, .04, .5), (-.87, 1.18, .74, .20, .5), (-.75, 1.30, .58, .315, .46), (-.55, 1.37, .52, .375, .44), (-.30, 1.355, .475, .395, .42), (-.05, 1.345, .455, .39, .42),
            (.18, 1.40, .46, .375, .44), (.36, 1.475, .50, .35, .46), (.52, 1.455, .57, .315, .48), (.66, 1.385, .70, .275, .5), (.80, 1.35, .86, .22, .5)]
    FORE = [(1.15, .20, .42, .17, .22), (.95, .245, .44, .175, .20), (.75, .265, .44, .152, .172), (.55, .27, .445, .134, .150), (.38, .275, .455, .126, .134), (.22, .28, .475, .120, .126), (.10, .28, .51, .126, .150), (.04, .28, .54, .134, .18), (0, .28, .54, .130, .175)]
    HIND = [(1.12, .17, -.57, .19, .28), (.92, .215, -.56, .195, .26), (.72, .25, -.50, .172, .205), (.55, .26, -.485, .142, .158), (.38, .265, -.555, .118, .128), (.24, .27, -.605, .112, .122), (.12, .27, -.585, .116, .155), (.04, .27, -.51, .124, .215), (0, .27, -.51, .120, .21)]

    @staticmethod
    def head(q):
        skull = join(.05, ell(q, (0, 1.245, .92), (.165, .150, .185)), ell(q, (.105, 1.13, .86), (.115, .135, .145)), ell(q, (.055, 1.285, 1.00), (.075, .060, .085)))
        muzzle = join(.03, cap(q, (0, 1.150, 1.06), (0, 1.125, 1.245), .092, .062), cap(q, (.030, 1.095, 1.08), (.028, 1.082, 1.24), .058, .040))
        skull = join(.045, skull, muzzle)
        ears = carve(.012, ell(q, (.135, 1.395, .845), (.064, .070, .038)), ell(q, (.135, 1.392, .885), (.036, .042, .030)))
        skull = join(.025, skull, ears)
        skull = carve(.012, skull, ell(q, (.074, 1.232, 1.075), (.022, .017, .028)))
        return skull

    @staticmethod
    def mouth(q):
        """Jaw, nose, eye and fangs."""
        jaw = join(.02, cap(q, (0, 1.045, .97), (0, 1.030, 1.185), .066, .040), cap(q, (0, 1.05, .90), (0, 1.05, 1.0), .07, .06))
        nose = join(.012, ell(q, (0, 1.150, 1.305), (.044, .032, .026)), ell(q, (.022, 1.140, 1.298), (.022, .024, .022)))
        nose = carve(.006, nose, ell(q, (.022, 1.142, 1.325), (.010, .009, .016)))
        eye = ell(q, (.074, 1.233, 1.064), (.019, .018, .019))
        fangs = np.minimum(cap(q, (.036, 1.085, 1.235), (.036, 1.020, 1.245), .0125, .003), cap(q, (.030, 1.045, 1.185), (.031, 1.098, 1.205), .011, .003))
        return jaw, nose, eye, fangs

    def part(self, p):
        q = mirrored(p)
        d = barrel(q, self.SIDE, 2.2)
        d = join(.08, d, column(q, self.FORE))
        d = join(.08, d, column(q, self.HIND))
        d = join(.06, d, cap(q, (.17, 1.30, .36), (.23, .98, .46), .14, .13))
        skull = self.head(q)
        d = join(.06, d, skull)
        fur = .010 * strands(q, np.where((q[..., 1:2] < .8) | (q[..., 2:3] > .8), [0, 1., .2], [0, .55, .85]), 21, 5, 3) * np.clip((q[..., 1] - .12) * 5, 0, 1) * np.clip((1.02 - q[..., 2]) * 6, 0, 1)
        d = d - fur
        feet = [((.28, .54), 1), ((.27, -.51), 1.18)]
        for (x, z), k in feet:
            for i in range(5):
                a = (i - 2) * .052
                d = join(.018, d, ell(q, (x + a, .050, z + .150 * k - .30 * a * a * 12), (.034, .046, .062)))
        jaw, nose, eye, fangs = self.mouth(q)
        claws = np.full(d.shape, 9.0)
        for (x, z), k in feet:
            for i in range(5):
                a = (i - 2) * .052
                o = z + .150 * k - .30 * a * a * 12 + .045
                claws = np.minimum(claws, np.minimum(cap(q, (x + a, .058, o), (x + a * 1.1, .062, o + .048), .017, .014), cap(q, (x + a * 1.1, .062, o + .048), (x + a * 1.15, .012, o + .105), .014, .003)))
        part = np.zeros(d.shape, int)
        for i, e in ((1, jaw), (2, nose), (3, eye), (4, claws), (5, fangs)):
            part[e < d] = i
            d = np.minimum(d, e)
        return np.maximum(d, -p[..., 1]), part

    def fine(self, p, part):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        x, y, z = q.T
        legs = np.clip((.95 - y) * 5, 0, 1)[:, None] * (z[:, None] < .8)
        way = np.array([0, .5, .85]) * (1 - legs) + np.array([0, 1., .1]) * legs
        face = np.clip((z - .80) * 6, 0, 1)[:, None]
        way = way * (1 - face) + np.array([-.25, -.15, 1.]) * face
        long = np.where(z > 1.04, .3, 1)
        h = .0036 * strands(q, way, 88, 9, 11) + .0030 * strands(q, way, 46, 5, 12)
        return np.where(part >= 2, 0, h * long)

    def paint(self, p, n, part, h):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        x, y, z = q.T
        a = noise3(q, 5, 7)
        dark = np.clip(np.clip((.62 - y) * 1.5, 0, .55) + .10 * a, 0, 1)[:, None]
        c = np.array([.33, .195, .105]) * (1 - dark) + np.array([.135, .080, .050]) * dark
        gold = np.clip((n[:, 1] - .1) * .6 + (y > 1.2) * .15 + .25 * a, 0, .55)[:, None]
        c = c * (1 - gold) + np.array([.52, .34, .175]) * gold
        c = c * np.clip(1 + 95 * h[:, None], .45, 1.7)
        muzzle = (np.clip((z - 1.05) * 9, 0, 1) * np.clip((1.30 - y) * 9, 0, 1))[:, None]
        c = c * (1 - muzzle) + np.array([.50, .37, .24]) * np.clip(1 + 60 * h[:, None], .6, 1.4) * muzzle
        moss = (np.clip((n[:, 1] - .55) * 5, 0, 1) * np.clip((noise3(q, 11, 9) - .05) * 5, 0, 1) * (y > 1.15) * (z < .7))[:, None]
        c = c * (1 - .85 * moss) + np.array([.23, .33, .10]) * np.clip(1 + 90 * h[:, None], .5, 1.6) * .85 * moss
        lip = np.clip(1 - np.abs(y - 1.072) / .011, 0, 1) * (z > .98) * (part < 2)
        ring = np.clip(1 - np.linalg.norm(q - [.074, 1.233, 1.07], axis=1) / .036, 0, 1)
        inner = np.clip(1 - np.linalg.norm((q - [.135, 1.392, .875]) / [1, 1, .6], axis=1) / .045, 0, 1)
        c = c * (1 - .85 * np.maximum(np.maximum(lip, ring), .7 * inner))[:, None]
        for i, k in ((2, [.045, .038, .038]), (3, [.75, .48, .10]), (4, [.13, .11, .09]), (5, [.88, .82, .66])):
            c = np.where((part == i)[:, None], k, c)
        return c
