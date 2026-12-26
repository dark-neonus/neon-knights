"""Inside of the great castles: rooms are cut out of the solid outlines, then floors and stairs are put in.
A man climbs steps of up to 0.5 m and needs 1.8 m of height and 0.7 m of width."""
from kit import *


def flight(p0, p1, w, strip="floor", rise=.30, rail=True):
    """Straight stairs from floor to floor along X or Z. `w`: whole width, around the line p0-p1."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    n = int(np.ceil((p1[1] - p0[1]) / rise))
    k = 0 if abs(p1[0] - p0[0]) > abs(p1[2] - p0[2]) else 2
    ps, o = [], 2 - k
    for i in range(n):
        a, b = p0 + (p1 - p0) * i / n, p0 + (p1 - p0) * (i + 1) / n
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        lo[o], hi[o] = p0[o] - w / 2, p0[o] + w / 2
        ps.append(box(lo[0], hi[0], max(b[1] - .55, p0[1] - .1), b[1], lo[2], hi[2], strip, core="trim"))
        if rail and i % 4 == 1:
            for s in (-1, 1):
                q = (a + b) / 2
                q[o] += s * (w / 2 - .06)
                ps.append(beam((q[0], b[1] - .1, q[2]), (q[0], b[1] + 1.0, q[2]), .08, strip="metal", core="metal"))
    if rail:
        for s in (-1, 1):
            q = np.zeros(3)
            q[o] = s * (w / 2 - .06)
            ps.append(beam(p0 + q + (0, 1.2, 0), p1 + q + (0, 1.0, 0), .09, strip="trim", core="trim"))
    return ps


def wedge(c, r0, r1, a, b, y0, y1, strip):
    q = [polar(r0, 0, a), polar(r1, 0, a), polar(r1, 0, b), polar(r0, 0, b)]
    return prism([(p[0] + c[0], p[2] + c[1]) for p in q], y0, y1, "y", strip, core="trim")


def winding(c, r1, y0, y1, a0, strip="floor", run=.46, rail=False, r0=.3):
    """Winding stairs around a column at c = (x, z). Returns the parts and the angle at which they arrive."""
    n = int(np.ceil((y1 - y0) / .29))
    da = np.degrees(run / ((r0 + r1) / 2 + .15))
    ps = [lathe([(r0 + .1, y0 - .1, "trim"), (r0 + .1, y1 + 1.2, "trim"), (0, y1 + 1.5)], 8, "trim", smooth=60, core="trim").move(c[0], 0, c[1])]
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 1) / n
        ps.append(wedge(c, r0, r1, a0 + da * i - .8, a0 + da * (i + 1) + .8, y - .34, y, strip))
        if rail:
            a = a0 + da * (i + .5)
            f, g = polar(r1 - .07, y, a), polar(r1 - .07, y + (y1 - y0) / n, a + da)
            if i % 2 == 0:
                ps.append(beam((f[0] + c[0], y - .1, f[2] + c[1]), (f[0] + c[0], y + 1.05, f[2] + c[1]), .06, strip="metal", core="metal"))
            if i < n - 1:
                ps.append(beam((f[0] + c[0], y + 1.0, f[2] + c[1]), (g[0] + c[0], g[1] + 1.0, g[2] + c[1]), .08, strip="trim", core="trim"))
    return ps, a0 + da * n


def landing(c, r0, r1, y, lo, hi, strip="floor", th=.3, rail=False, gaps=()):
    """Round floor or balcony from angle lo to hi."""
    n = max(2, int((hi - lo) / 15))
    ps = []
    for i in range(n):
        a, b = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        ps.append(wedge(c, r0, r1, a, b, y - th, y, strip))
        if rail:
            f, g = polar(r1 - .15, 0, a), polar(r1 - .15, 0, b)
            ps.append(beam((f[0] + c[0], y + 1.0, f[2] + c[1]), (g[0] + c[0], y + 1.0, g[2] + c[1]), .16, .22, "trim", core="trim"))
            ps += [beam((q[0] + c[0], y - .1, q[2] + c[1]), (q[0] + c[0], y + 1.0, q[2] + c[1]), .13, strip="trim", core="trim") for q in (f, polar(r1 - .15, 0, (a + b) / 2))]
    return ps


def rail(a, b, y, strip="trim"):
    """Balustrade between two places (x, z)."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, int(np.linalg.norm(b - a) / .8))
    ps = [beam((a[0], y + 1.0, a[1]), (b[0], y + 1.0, b[1]), .18, .22, strip, core=strip)]
    return ps + [beam((*(a + (b - a) * i / n)[:1], y - .05, (a + (b - a) * i / n)[1]), ((a + (b - a) * i / n)[0], y + 1.0, (a + (b - a) * i / n)[1]), .13, strip=strip, core=strip) for i in range(n + 1)]


def door(c, deg, r0, r1, y, w=1.5, h=2.7):
    """Cutter for a way through a round wall."""
    return box(-w / 2, w / 2, y, y + h, r0, r1, "stone").move(c[0], 0, c[1], yaw=deg)


def well(c, r, y0, y1, segs=12):
    """Cutter for the inside of a tower."""
    return lathe([(r, y0), (r, y1)], segs, "stone", smooth=0).move(c[0], 0, c[1])


def pillar(x, z, y0, y1, r, strip="stone"):
    return [lathe([(r * 1.5, y0, "trim"), (r * 1.5, y0 + .4, "trim"), (r, y0 + .8, strip), (r * .92, y1 - 1.2, "trim"), (r * 1.6, y1 - .3, "trim"), (r * 1.6, y1)], 8, strip, smooth=50, core="trim").move(x, 0, z)]
