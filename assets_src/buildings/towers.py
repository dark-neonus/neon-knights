"""Ways up inside towers: a hollow shaft, winding stairs with landings, windows and candles, floors, and an open platform under the roof.
`Shaft` collects parts, cutters for the masonry and the way itself, which game/tests/climb_test.gd walks (`ways` in buildings.json).
Rise of a step: .29 m; pieces are stretched up to 1.9 times and a man climbs .65 m."""
from kit import *
from rooms import door, wedge
import kit
import pieces


class Shaft:
    """`c`: middle (x, z), `ri`: clear radius, `y`: floor of the door, `deg`: side of the door, `r`: outside of the wall there.
    wide: stairs run along the wall around round rooms; otherwise around a newel."""

    def __init__(s, c, ri, y, deg, r, wide=0, enter=True, h=2.6, w=1.5, core=.3, strip="floor", open_=False):
        s.strip, s.open_, s.core = strip, open_, core
        s.c, s.ri, s.r0, s.wide, s.y, s.bottom = c, ri, ri - wide if wide else core, wide, y, y
        s.half = np.degrees(1.3 / ri) if wide else 36
        s.ps, s.cuts, s.pts, s.windows, s.fires = [], [], [], 0, []
        s.head = .3
        s.mid = (s.r0 + ri) / 2 if wide else max(ri * .64, (core + ri) / 2)
        s.ps.append(lathe([(ri + .15, y - .4), (ri + .15, y), (0, y)], 16, "floor", core="trim").move(c[0], 0, c[1]))
        if enter:
            s.open(y, deg, r, w, h)
            s.pts += [s.at(r + 1.4, y, deg), s.at(r, y, deg), s.at(s.mid, y, deg)]
        s.a = deg + s.half
        s.pts.append(s.at(s.mid, y, s.a - 4))

    def at(s, r, y, deg):
        p = polar(r, y, deg)
        return np.array([p[0] + s.c[0], y, p[2] + s.c[1]])

    def open(s, y, deg, r, w=1.5, h=2.6):
        """Doorway from the shaft to the outside."""
        s.cuts.append(door(s.c, deg, s.ri - .5, r + 1.2, y, w, h))
        return s

    def candle(s, y, a):
        if pieces.R == "N":  # an iron bowl with a high flame; its light is baked, see `firelight`
            s.fires.append(s.at(s.ri - .3, y + .6, a))
            s.ps += [lathe([(.03, -.3), (.08, -.05), (.24, .1), (.26, .24), (0, .2)], 6, "metal", core="metal").move(*s.at(s.ri - .14, y, a)), lathe([(.16, .18), (.19, .32), (.08, .6), (0, .95)], 5, "glow", smooth=0).move(*s.at(s.ri - .14, y, a))]
            return
        s.ps += [lathe([(.05, 0), (.16, .08), (.16, .14), (.06, .16), (.06, .4), (0, .4)], 5, "metal", core="metal").move(*s.at(s.ri - .22, y, a)), lathe([(0, .38), (.07, .5), (0, .74)], 4, "glow", smooth=0).move(*s.at(s.ri - .22, y, a))]

    def steps(s, y1, deg=None, windows=0):
        """Winds up to y1 and arrives at the side `deg`."""
        n = max(1, int(np.ceil((y1 - s.y) / .29)))
        da = plain = np.degrees(.46 / s.mid)
        if deg is not None:
            more = (deg - s.half - s.a - n * da) % 360  # rather broader steps than narrower ones
            da += (more - 360 if 360 - more < .12 * n * da or more > .7 * n * da and 360 - more < .3 * n * da else more) / n
            if not .7 < da / plain < 1.75:
                print("  stairs to", y1, "are bent", round(da / plain, 2))
        dy, last = (y1 - s.y) / n, s.a - 60
        for i in range(n):
            y, a = s.y + dy * (i + 1), s.a + da * i
            s.ps.append(wedge(s.c, s.r0, s.ri + .1, a - .8, a + da + .8, y - .36, y, s.strip))
            s.pts.append(s.at(s.mid, y, a + da * .6))
            if not windows and pieces.R == "N" and a - last > 170 and i < n - 5:
                last = a
                s.candle(y + 1.5, a + 20)
            if windows and a - last > 105 and i < n - 5:
                last = a
                s.cuts.append(box(-.35, .35, y + 1.0, y + 2.7, s.ri - .4, windows + .6, "stone").move(s.c[0], 0, s.c[1], yaw=a + da / 2))
                s.candle(y + 1.5, a + 40)
        if s.wide:  # rail towards the rooms
            for i in range(0, n, 3):
                p, q = s.at(s.r0 + .06, s.y + dy * (i + 1), s.a + da * i), s.at(s.r0 + .06, s.y + dy * min(n, i + 4), s.a + da * min(n, i + 3))
                s.ps += [beam(p + (0, 1, 0), q + (0, 1, 0), .1, strip="trim", core="trim"), beam(p, p + (0, 1, 0), .08, strip="metal", core="metal")]
        if s.open_:  # stairs in the open air have a rail outside
            for i in range(0, n, 2):
                p, q = s.at(s.ri, s.y + dy * (i + 1), s.a + da * (i + .5)), s.at(s.ri, s.y + dy * min(n, i + 3), s.a + da * min(n, i + 2.5))
                s.ps += [beam(p + (0, 1, 0), q + (0, 1, 0), .09, strip="log", core="log"), beam(p, p + (0, 1, 0), .08, strip="log", core="log")]
        s.y, s.a = y1, s.a + da * n
        return da

    def stop(s, y1, deg=None, windows=0, r=None, things=()):
        """A floor on the way; `r`: outside of the wall, if a door leads out there."""
        s.steps(y1, deg, windows)
        m, s.head = s.a + s.half, 2.5
        k = max(2, int(s.half / 9))
        s.ps += [wedge(s.c, s.r0 - .15 * bool(s.wide), s.ri + .1, s.a + 2 * s.half * i / k - .5, s.a + 2 * s.half * (i + 1) / k + .5, y1 - .36, y1, s.strip) for i in range(k)]
        if r:
            s.open(y1, m, r)
        if s.wide:
            s.ps.append(lathe([(s.r0 - .5, y1 - .7, "trim"), (s.r0 + .02, y1 - .3, "trim"), (s.r0 + .02, y1), (0, y1)], 16, "floor", core="trim").move(s.c[0], 0, s.c[1]))
            lo, hi, k = m + s.half + 3, m + 357 - s.half, 12
            q = [s.at(s.r0 - .12, y1, lo + (hi - lo) * i / k) for i in range(k + 1)]
            s.ps += [beam(q[i] + (0, 1, 0), q[i + 1] + (0, 1, 0), .1, strip="trim", core="trim") for i in range(k)] + [beam(p, p + (0, 1, 0), .1, strip="trim", core="trim") for p in q]
            t = s.at(s.r0 * .55, y1, m + 180)
            s.ps += [lathe([(.12, 0), (.12, .7), (.7, .72), (.7, .82), (0, .82)], 9, "wood", core="wood").move(*t), lathe([(0, .8), (.09, .95), (0, 1.25)], 4, "glow", smooth=0).move(*t)] + [lathe([(.24, 0), (.24, .45), (0, .45)], 6, "log", core="wood").move(*s.at(s.r0 * .55, y1, m + 180 + d)) for d in (-32, 32)]
            t = s.at(s.r0 * .72, y1, m + 90)
            s.ps += [box(-.8, .8, 0, 2.0, -.22, .22, "wood", core="wood").move(*t, yaw=m + 90), box(-.7, .7, .35, 1.7, -.26, -.2, "cloth", core="wood").move(*t, yaw=m + 90)]
            s.pts += [s.at(s.mid, y1, m), s.at(s.r0 * .7, y1, m), s.at(s.mid, y1, m)]
        else:
            s.pts.append(s.at(s.mid, y1, m))
            s.candle(y1 + 1.5, m + 20)
        s.a = m + s.half
        s.pts.append(s.at(s.mid, y1, s.a - 5))
        return s

    def top(s, y1, r, deg=None, windows=0, round_=True):
        """Comes out through the floor of a platform of the radius r at y1."""
        da = s.steps(y1, deg, windows)
        s.head = .3
        hole, k = min(250, 9 * da + 4), 12
        lo, hi = s.a - .5, s.a + 360 - hole
        s.ps += [wedge(s.c, 0 if not s.wide else s.r0 - .1, s.ri + .25, lo + (hi - lo) * i / k, lo + (hi - lo) * (i + 1) / k, y1 - .36, y1, s.strip) for i in range(k)]
        if s.wide:
            s.ps.append(lathe([(s.r0 + .02, y1 - .36), (s.r0 + .02, y1), (0, y1)], 16, "floor", core="trim").move(s.c[0], 0, s.c[1]))
        edge = [s.at(max(s.r0, .2), y1, hi)] + [s.at(s.ri + .1, y1, hi + (hole - da * 1.5) * i / 5) for i in range(6)]
        if s.wide:
            edge = [s.at(s.r0 + .05, y1, hi + (hole - 2) * i / 5) for i in range(6)][::-1] + edge
        s.ps += [beam(a + (0, 1, 0), b + (0, 1, 0), .1, strip="trim", core="trim") for a, b in zip(edge, edge[1:])] + [beam(p, p + (0, 1, 0), .1, strip="trim", core="trim") for p in edge]
        s.pts.append(s.at(s.mid, y1, s.a + 20))
        if r > s.ri + 1:
            s.pts += [s.at(min(r - .9, s.ri + 1.1), y1, s.a + a) for a in ((25, 80, 140, 200) if round_ else (25,))]
        return s

    def newel(s):
        if s.fires:
            kit.ROOMS.append((*s.c, s.ri, s.bottom, s.y, s.fires))
        for p in s.ps:
            p.inner = True
        h = s.y + (1.2 if not s.wide else 0)
        x = s.core + .1 if not s.wide else .5
        s.ps.append(lathe([(x, s.bottom - .1), (x, h), (0, h + (.4 if not s.wide else 0))], 8, "log" if s.open_ else "trim", smooth=60, core="trim").move(s.c[0], 0, s.c[1]))
        return s

    def hollow(s, body, y1=None, more=()):
        """Cuts shaft, doors and windows out of the masonry."""
        w = lathe([(0, s.bottom - .2), (s.ri, s.bottom - .2), (s.ri, (y1 or s.y) + s.head), (0, (y1 or s.y) + s.head)], 16, "stone", smooth=0).move(s.c[0], 0, s.c[1])
        return carve(body, [w, *s.cuts, *more], "stone")

    def way(s):
        return [[round(float(x), 2) for x in p] for p in s.pts]

    def newel_only(s):
        """The mast alone, for the look from far away."""
        return [lathe([(s.ri * .7, s.bottom), (s.ri * .7, s.y), (0, s.y)], 8, "log", core="log").move(s.c[0], 0, s.c[1])]

    def clear(s, ps):
        """Bands and other things around the tower that would close the shaft."""
        k = s.ri if s.open_ else .5
        lo, hi = np.array([s.c[0] - k, s.bottom, s.c[1] - k]), np.array([s.c[0] + k, s.y, s.c[1] + k])
        return [q for p in ps for q in (carve([p], s.cutters(), "stone") if p.closed and np.all(p.lo < hi) and np.all(p.hi > lo) else [p])]

    def cutters(s):
        """Everything that must be free, for the walls of a house the tower stands in."""
        return [lathe([(0, s.bottom - .1), (s.ri, s.bottom - .1), (s.ri, s.y + s.head), (0, s.y + s.head)], 16, "stone", smooth=0).move(s.c[0], 0, s.c[1]), *s.cuts]


def bearing(p):
    """Marks a part that carries a roof: it is seen from any distance."""
    p.bears = True
    return p


def crown(c, r, y, up, segs=8, n=8, roof=(), strip="trim", w=.3, phase=0, posts=True):
    """Parapet of an open platform and the posts that carry the roof `up` over it."""
    k = r * np.cos(np.pi / segs) - .08
    ps = [wedge(c, k - .34, k, 360 / 16 * i, 360 / 16 * (i + 1), y - .1, y + 1.05, strip) for i in range(16)]
    if posts:
        ps += [bearing(lathe([(w * 1.4, y), (w, y + .7), (w * .8, y + up - .5), (w * 1.7, y + up + .3), (0, y + up + .3)], 6, strip, smooth=50, core=strip).move(*(polar(k - .3, 0, phase + 360 / n * i) + np.array([c[0], 0, c[1]])))) for i in range(n)]
    return ps + list(roof)


def whole(near, far, ways, size, kind="tower", **k):
    """Piece with rooms: `far` is what is seen from further away, with closed walls."""
    from walls import rest
    return dict(parts=near, far=far, ways=ways, whole=True, **k, **rest(kind, 1e6, size, []))


def needle_tower(r, y0, y1, h, ri, start, deg, segs=8, fins=4, stops=(), c=(0, 0), up=3.8, wins=(), enter=True, w=1.5, wide=0):
    """Needle of the Necropolis with a way up from `start` to an open platform under its roof.
    stops: (height, side, door out?). Returns the closed masonry, everything around it, and the shaft."""
    from cities import needle
    q = move(needle(r, y0, y1, h, wins, fins, segs), c[0], 0, c[1])
    s = Shaft(c, ri, start, deg, r, wide, enter, w=w)
    for y, d, out in stops:
        s.stop(y, d, r, r if out else None)
    s.top(y1, r * 1.38, None, r).newel()
    return q[:1], crown(c, r * 1.38, y1, up, segs, 6, w=min(.4, r * .09), phase=20) + move(q[1:3], 0, up, 0) + s.clear(q[3:]), s


def lookout(*a, **k):
    """The same as near parts, far parts and the way."""
    body, more, s = needle_tower(*a, **k)
    return s.hollow(body) + s.ps + more, body + more, s.way()


def winding_way(c, r1, y0, y1, a0):
    """Middle of the stairs that `winding` in rooms.py builds, and the angle where they arrive."""
    n, da = int(np.ceil((y1 - y0) / .29)), np.degrees(.46 / ((.3 + r1) / 2 + .15))
    at = lambda y, a: polar(r1 * .65, y, a) + np.array([c[0], 0, c[1]])
    return [at(y0, a0 - 22)] + [at(y0 + (y1 - y0) * (i + 1) / n, a0 + da * (i + .6)) for i in range(n)], a0 + da * n


def trunk_way(r, y, a, stops, w):
    """Middle of the stairs that `way_up` in cities.py builds."""
    from cities import perch_half
    pts = [polar(r + w * .55, y, a - 8)]
    for rise, size in stops:
        n, da, half = int(rise / .34), np.degrees(.62 / r), perch_half(r, size)
        pts += [polar(r + w * .55, y + (i + 1) * rise / n, a + da * i) for i in range(n)]
        y, a = y + rise, a + da * n + half - 1
        pts += [polar(r + w * .45, y, a + half * (k / 4 - 1) * .95) for k in range(9)]
        a += half - 1
    return pts, y, a


def mast(r, y, deg, y1, ri, core, every, hat):
    """Stairs inside the trunk that climb out of its fork, around a mast and up to a nest over the crown."""
    s = Shaft((0, 0), ri, y, deg, r, core=core, strip="wood", open_=True)
    at = y
    while at + every * 1.6 < y1:
        at += every
        s.stop(at)
    s.top(y1, ri + 2.2).newel()
    from cities import lantern, swept
    deck = [wedge((0, 0), ri - .02, ri + 2.2, 15 * i, 15 * i + 15, y1 - .3, y1, "wood") for i in range(24)] + [tube([polar(ri + .15, y1 - 4.2, a), polar(ri + .7, y1 - 1.9, a), polar(ri + 2.0, y1 - .3, a)], [.3, .22, .16], 5, "log") for a in range(20, 380, 60)]
    return s, deck + crown((0, 0), ri + 2.3, y1, 3.6, 14, 7, strip="plaster", w=.2) + swept(ri + 2.6, y1 + 3.6, hat, 12) + move(lantern(2.0), 0, y1 + 3.5, 0)


def side(a, b):
    """Direction from a to b, both (x, z)."""
    return float(np.degrees(np.arctan2(b[0] - a[0], b[1] - a[1])))


def footbridge(a, b, y, w=1.0):
    """Stone bridge with parapets between two places (x, z)."""
    from cities import skywalk
    return skywalk(a[0], b[0], y, a[1], b[1], w)


def between(a, r, b, q, y, w=.95):
    """Footbridge from the door of one round tower to that of another, along the line between their middles. `r`, `q`: where their walls are."""
    a, b = np.array(a, float), np.array(b, float)
    e = (b - a) / np.hypot(*(b - a))
    return footbridge(a + e * r, b - e * q, y, w)
