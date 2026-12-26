"""Body of the great eagle: gold nape, hooked bill under a heavy brow, feathered thighs, yellow feet. Wings and tail are feathers of wings.py."""
from body import *


class EagleBody(Body):
    NAME, BUMPS = "eagle", False
    LO, HI, CELL = (-.60, .10, -1.10), (.60, 2.32, 1.62), .0125
    TRIS = (2100, 420, 120)
    SIDE = [(-1.02, 1.60, 1.46, .10, .5), (-.78, 1.70, 1.32, .20, .5), (-.45, 1.82, 1.12, .33, .48), (-.05, 1.90, 1.00, .41, .47), (.30, 1.92, 1.00, .41, .48), (.62, 1.93, 1.12, .33, .5), (.84, 1.93, 1.36, .23, .5), (.97, 1.88, 1.56, .11, .5)]
    KNEE, HEEL, SOLE = np.array([.25, .92, -.02]), np.array([.25, .60, -.14]), np.array([.25, .34, -.06])

    def part(self, p):
        q = mirrored(p)
        d = barrel(q, self.SIDE, 2.1)
        d = join(.10, d, hose(q, [(0, 1.62, .55), (0, 1.80, .82), (0, 1.97, 1.02), (0, 2.03, 1.14)], [.27, .225, .175, .160]))
        d = join(.04, d, ell(q, (0, 2.055, 1.18), (.142, .135, .185)))
        d = join(.022, d, cap(q, (.052, 2.150, 1.325), (.120, 2.120, 1.170), .026, .030))  # brow
        d = join(.07, d, cap(q, (.19, 1.32, -.10), tuple(self.KNEE), .185, .085))
        eye = ell(q, (.103, 2.088, 1.262), (.030, .031, .034))
        d = carve(.012, d, ell(q, (.128, 2.088, 1.275), (.026, .026, .040)))
        # Bill: deep at the root, the upper half hooks over the lower one.
        upper = join(.02, hose(q, [(0, 2.045, 1.30), (0, 2.052, 1.40), (0, 2.025, 1.495), (0, 1.960, 1.540), (0, 1.895, 1.535)], [.080, .066, .047, .027, .006]), cap(q, (.030, 2.005, 1.29), (.018, 1.995, 1.42), .042, .026))
        lower = cap(q, (0, 1.965, 1.27), (0, 1.958, 1.42), .042, .020)
        bill = np.minimum(upper, lower)
        bill = carve(.005, bill, cap(q, (.052, 2.055, 1.375), (.040, 2.050, 1.395), .010, .010))
        foot = join(.02, cap(q, tuple(self.KNEE), tuple(self.HEEL), .056, .044), cap(q, tuple(self.HEEL), tuple(self.SOLE), .044, .050))
        claws = np.full(d.shape, 9.0)
        for dx, dz, k in ((-.42, .90, 1), (0, 1, 1.12), (.42, .90, 1), (.10, -1, .85)):
            a = self.SOLE + np.array([dx, .10, dz]) * .11 * k
            b = self.SOLE + np.array([dx, -.30, dz]) * .225 * k
            foot = join(.012, foot, cap(q, tuple(self.SOLE), tuple(a), .038, .036), cap(q, tuple(a), tuple(b), .036, .030))
            c, e = b + np.array([dx * .25, -.55, dz * .55]) * .085, b + np.array([dx * .2, -1.55, dz * .35]) * .085
            claws = np.minimum(claws, np.minimum(cap(q, tuple(b), tuple(c), .024, .018), cap(q, tuple(c), tuple(e), .018, .003)))
        part = np.zeros(d.shape, int)
        for i, e in ((1, bill), (2, eye), (3, foot), (4, claws)):
            part[e < d] = i
            d = np.minimum(d, e)
        return d, part

    @staticmethod
    def scales(p):
        """Feathers of the body as overlapping scales: place within one (0 root .. 1 tip), its number."""
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        head = np.clip((z - .55) * 2.2, 0, 1)
        leg = (y < 1.25) & (z < .2) & (x > .08)
        long = np.where(leg, -y, -z + .35 * (y - 1.6) * head)
        turn_ = np.where(leg, np.arctan2(p[:, 2] + .06, x - .24), np.arctan2(x, y - 1.55 - .45 * head))
        n = 13 + 9 * head
        row = np.floor(long * n)
        a = turn_ * 5.5 + .5 * (row % 2)
        return (long * n) % 1, a % 1 * 2 - 1, row, np.floor(a)

    def fine(self, p, part):
        t, a, _, _ = self.scales(p)
        h = .006 * np.clip(t - .55 * a * a, 0, 1) + .0011 * np.sin(a * 16)
        return np.where(part > 0, .0016 * np.sin(p[:, 1] * 150) * (part == 3), h)

    def paint(self, p, n, part, h):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        t, a, row, col = self.scales(p)
        each = np.sin(row * 12.9 + col * 78.2) * .5 + .5
        c = np.array([.30, .185, .10]) * (.75 + .5 * each)[:, None]
        nape = (np.clip((z - .55) * 2.6, 0, 1) * np.clip((n[:, 1] * .7 + n[:, 2] * -.2 + .75), 0, 1))[:, None]
        c = c * (1 - nape) + np.array([.66, .43, .17]) * (.75 + .4 * each)[:, None] * nape
        pale = np.clip((t - .55 * a * a - .62) * 4, 0, 1)[:, None]
        c = c + (np.array([.72, .52, .28]) - c) * pale * .42
        c = c * (.72 + .42 * np.clip(t, 0, 1) - .25 * np.clip(1 - np.abs(a) / .10, 0, 1))[:, None]
        cere = np.clip((1.385 - z) * 16, 0, 1)[:, None]
        bill = np.array([.115, .110, .125]) * (1 - cere) + np.array([.80, .58, .10]) * cere
        bill = bill * (.55 + .45 * np.clip(np.abs(y - 1.985) / .010, 0, 1))[:, None]
        e = p * [np.sign(1), 1, 1]
        r = np.linalg.norm((np.c_[x, y, z] - [.128, 2.088, 1.272]) * [.2, 1, 1], axis=1)
        eye = np.where((r < .0125)[:, None], [.01, .01, .01], [.95, .58, .06]) * np.where(r > .025, .25, 1)[:, None]
        foot = np.array([.82, .60, .14]) * (.72 + .28 * np.sin(y * 150) * np.sin(z * 90 + x * 70))[:, None]
        for i, k in ((1, bill), (2, eye), (3, foot), (4, np.full_like(c, .07))):
            c = np.where((part == i)[:, None], k, c)
        return c
