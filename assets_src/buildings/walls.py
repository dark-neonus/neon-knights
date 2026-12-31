"""Walls, gates and towers of the three peoples on common measures: the walk lies 15 m over the foot, clear from z = -3.4 to 3.1; the wall is 8 m thick.
Every piece turns its outer side to +z. The layouts in native/src/land/castle/mason.rs rely on these numbers."""
import numpy as np
import pieces
from kit import *
from pieces import arch, arch_ring, banner, by, flame, horn, move, pennant, skull, slit, spire, u, vine, window
from cities import claw, lancet, lantern, needle, spike, swirl
import decor as D
import towers as TW

H = 15.0
FACE = 4.25  # outer side of the battlements
BREAST = H + .5  # top of the breastwork; the castles stretch the walls by a third to a half: with the teeth it must stay under a man's eyes (1.64 m)


def rest(kind, hp, size, bites, stump=1.6, piece=9, **k):
    return dict(kind=kind, hp=hp, size=size, walk=[], bites=bites, stump=stump, piece=piece, **k)


def section(foot):
    """Cross-section (z, y) with the strip of every edge. Extra rows near the ground and under the battlements carry the baked shade."""
    batter = by(.9, 1.3, .7)
    p = [(-4.0, foot, "big"), (4.0 + batter * (1 + max(0, -foot - 1) * .05), foot, "big"), (4.0 + batter * .8, .5, "big"), (4.0 + batter * .4, 2.2, "trim"), (3.86, 2.6, "stone"), (3.8, 7.5, "stone"), (3.8, 12.4, "stone"), (3.8, 13.7, "trim"), (FACE, 14.5, "stone"), (FACE, BREAST, "trim"),
         (3.15, BREAST, "stone"), (3.15, H, "floor"), (-3.65, H, "trim"), (-3.65, H + .2, "trim"), (-4.1, H + .2, "trim"), (-4.1, 14.5, "trim"), (-3.9, 14.3, "stone"), (-3.9, 12.6, "stone"), (-3.9, 6, "stone"), (-3.9, 1.6, "big"), (-4.0, .4, "big")]
    return [(a, b) for a, b, _ in p], [s for *_, s in p]


def body(x0, x1, foot=-1.5):
    """Wall from x0 to x1, in lengths of two metres so that shade can change along it."""
    p, s = section(foot)
    n, k = len(p), max(1, int(round((x1 - x0) / 2.0)))
    v = [(x0 + (x1 - x0) * i / k, b, a) for i in range(k + 1) for a, b in p]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)] + [tuple(range(n))[::-1], tuple(range(k * n, k * n + n))]
    return Part(v, f, s * k + ["core"] * 2)


def teeth(x0, x1, z=3.7, y=BREAST - .05):
    """Battlements: low on a walk, so that bowmen see and are seen; full size as the crown of a roof (y = 0)."""
    q = 1 if y == 0 else by(.4, .3, .32)
    ps, n = [], int(round((x1 - x0) / 2))
    for i in range(n):
        x = x0 + 1 + 2 * i
        if pieces.R == "H":
            ps += [box(x - .62, x + .62, y, y + 1.05 * q, z - .5, z + .5, "stone"), box(x - .7, x + .7, y + 1.05 * q, y + 1.35 * q, z - .58, z + .58, "trim", (.9, .15), core="trim")]
        elif pieces.R == "N":
            for d, k in ((-.5, 1.9), (.5, 1.1)):
                k *= u(.9, 1.12) * q
                ps.append(prism([(x + d - .42, y), (x + d + .42, y), (x + d + .3, y + k * .55), (x + d + u(-.08, .08), y + k), (x + d - .3, y + k * .55)], z - .3, z + .3, "z", "trim", core="core"))
        else:
            ps += [prism([(x - .7, y), (x + .7, y), (x + .85, y + .55 * q), (x + .5, y + 1.1 * q), (x, y + 1.7 * q), (x - .5, y + 1.1 * q), (x - .85, y + .55 * q)], z - .22, z + .22, "z", "plaster", core="plaster"),
                   prism([(x, y + .2 * q), (x + .34, y + .65 * q), (x, y + 1.25 * q), (x - .34, y + .65 * q)], z + .2, z + .3, "z", "accent", core="accent")]
    return ps


def brackets(x0, x1, step=1.0):
    """Row of stone brackets that carry the battlements; the shade between them draws the line of the wall from afar."""
    n = int(round((x1 - x0) / step))
    return [prism([(3.7, 12.9), (3.95, 12.95), (FACE - .02, 14.0), (FACE - .02, 14.5), (3.7, 14.5)], x0 + (i + .5) * step - .2, x0 + (i + .5) * step + .2, "x", "trim", core="trim") for i in range(n)]


def blind(x, w, y0, y1, z=3.8):
    """Frame of a blind arch that stands out of the wall and is dark inside."""
    ps = [p.move(x) for p in arch_ring(w, y0, y1 - w * 1.5, y1, z - .2, z + .34, .34, 8, by("trim", "trim", "plaster"))]
    return ps + [arch(w, y0, y1 - w * 1.5, y1, z - .1, z + .05, "core" if pieces.R == "N" else "stone", 8, shade=.62).move(x)] + [box(x - w - .5, x + w + .5, y0 - .35, y0, z - .1, z + .45, "trim", core="trim")]


def root(x, z, top, r=.55, lean=.5, leaves=2):
    """Living column that grows along a wall of the elves."""
    s = u(-.3, .3)
    ps = [tube([(x + lean * 1.6, -1.2, z + 1.3), (x + lean * .7, 1.2, z + .5), (x + s, 4.5, z + .15), (x - s, 9, z + .1), (x + s * .5, top, z + .25)], [r * 1.5, r * 1.05, r * .8, r * .66, r * .5], 7, "log", smooth=70)]
    ps += [tube([(x + s, 3.4, z + .2), (x + d * 1.0, 6.0, z + .15), (x + d * 1.7, 8.8, z + .2), (x + d * 1.5, 11.5, z + .25)], [r * .5, r * .36, r * .26, .05], 5, "log", smooth=70) for d in (-1, 1)]
    return ps + [clump((x + u(-1.4, 1.4), top - u(.2, 1.6), z + .4), u(.6, 1.05), rng=pieces.rng) for _ in range(leaves)]


def wall(foot=-1.5):
    ps = [body(-4, 4, foot)] + teeth(-4, 4)
    if pieces.R == "H":
        ps += brackets(-4, 4) + [p for x in (-2, 2) for p in blind(x, 1.15, 4.2, 10.6)] + [p for x in (-2, 2) for p in move(slit(2.2), x, 7.6, 3.9)]
    elif pieces.R == "N":
        ps += brackets(-4, 4, 1.34) + [p for x in (-2.7, 0, 2.7) for p in blind(x, .82, 3.4, 11.4)] + [claw([(x, 13.2, 4.1), (x, 12.7, 5.2), (x, 13.4, 6.0)], .17, "metal", 4) for x in (-3.4, -1.35, 1.35, 3.4)]
    else:
        ps += [p for x in (-2, 2) for p in blind(x, 1.3, 3.4, 11.2)] + [box(-4, 4, 12.7, 13.0, 3.7, 4.05, "accent", core="accent")] + root(0, 4.0, 12.6)
        ps += [p for x in (-2, 2) for p in move([swirl((0, 0), .75, -np.pi / 2, 1.3, .1, sign=s) for s in (-1, 1)], x, 9.2, 4.0)]
    return dict(parts=ps, debris="stone", **rest("wall", 4000, [8, 17.5, 9.5], [((1.4, 14.5, 2.6), 2.6), ((-2.2, 7.6, 4.2), 1.7)]))


def wall_dressed(foot=-1.5):
    ps = [body(-4, 4, foot)] + teeth(-4, 4)
    for x in (-3.1, 3.1):
        if pieces.R == "E":
            ps += root(x, 3.9, 15.2, .62, -.4 * np.sign(x), 3)
        else:
            out = [(3.7, foot), (6.6, foot), (6.2, .6), (5.7, 4.2), (5.3, 5.0), (5.1, 9.6), (4.7, 10.4), (3.7, 12.6)]
            ps += [prism(out, x - .65, x + .65, "x", ["big", "big", "stone", "trim", "stone", "trim", "trim", "stone"], "stone")]
            if pieces.R == "N":
                ps += [claw([(x, 9.2, 4.9), (x, 13.6, 5.5), (x, 17.5, 5.1), (x, 21.5, 4.0)], .55, segs=4)]
            else:
                ps += [box(x - .78, x + .78, 4.35, 4.7, 3.7, 5.75, "trim", core="trim"), box(x - .78, x + .78, 9.7, 10.0, 3.7, 5.2, "trim", core="trim")]
    if pieces.R == "N":
        ps += move(lancet(2.1, 7.2, .26), 0, 3.4, 3.84) + brackets(-2.4, 2.4, 1.2)
    elif pieces.R == "H":
        ps += move(banner(2.4, 7.0), 0, 12.0, 3.95) + brackets(-4, 4) + [box(-1.6, 1.6, 12.0, 12.3, 3.7, 4.2, "trim", core="trim")]
    else:
        ps += move(banner(2.0, 6.0), 0, 12.2, 4.1) + blind(0, 1.6, 2.6, 12.4) + move(lantern(1.7), 0, 5.4, 4.7)
    return dict(parts=ps, debris="stone", **rest("wall", 4000, [8, 17.5, 11], [((-1.4, 14.5, 2.6), 2.6), ((1.6, 6.6, 4.4), 1.8)]))


def wall_high():
    """Holds a terrace: its foot reaches 12 m down."""
    d = wall(-12)
    ps = d["parts"]
    if pieces.R != "E":
        ps += [prism([(3.7, -12), (7.6, -12), (6.6, -4), (5.4, 1.5), (3.7, 4.5)], x - .6, x + .6, "x", ["big", "big", "stone", "trim", "stone"], "stone") for x in (-4, 0)]
    return dict(parts=ps, whole=True, **rest("wall", 1e6, [8, 17.5, 12], []))


def stairs():
    """Flight of 30 m along the inner side, 5.6 m broad; its landing meets the walk at x = 0 to 5."""
    n, z0, z1 = 60, -9.6, -3.95
    pts, m = [(5, -1), (5, H), (0, H)], ["stone", "floor", "trim"]
    for i in range(n - 1, 0, -1):
        pts += [(-30 + 30 / n * i, H / n * (i + 1) - .0), (-30 + 30 / n * i, H / n * i)][:2]
        m += ["trim", "floor"]
    pts[2:] = [(0, H)] + [q for i in range(n - 1, 0, -1) for q in ((-30 + .5 * i, .25 * (i + 1)), (-30 + .5 * i, .25 * i))] + [(-30, .25), (-30, -1)]
    m = ["stone", "floor"] + ["trim", "floor"] * (len(pts) // 2)
    m = (m[:len(pts) - 1] + ["big"])[:len(pts)]
    flight = prism(pts, z0, z1, "z", m, "stone")
    holes = [(2.4, 5.0, 9.6), (-4.6, 5.0, 8.6), (-11.6, 4.0, 5.6)]
    ps = carve([flight], [arch(2.3, -3, a * .8, b, z0 - 1, z1 - .8, n=8).move(x) for x, a, b in holes], "stone")
    ps += [p for x, a, b in holes for p in move(arch_ring(2.3, -.5, a * .8, b, z0 - .16, z0 + .3, .42, 8, by("trim", "trim", "plaster")), x)]
    w = z0 + .18
    if pieces.R == "H":
        ps += [prism([(-30, .1), (-30, 1.35), (0, H + 1.1), (5, H + 1.1), (5, H - .3), (0, H - .3)], w - .3, w + .2, "z", "trim", core="trim")] + [box(x - .5, x + .5, y - 1, y + 1.6, w - .55, w + .45, "trim", (.9, .9), core="trim") for x, y in ((-30, .6), (-15, 7.5), (0, H), (4.6, H))]
    elif pieces.R == "N":
        ps += [tube([(-30, 1.2, w), (0, H + 1.2, w), (4.9, H + 1.2, w)], .07, 4, "metal", core="metal")] + [spike((x, min(H, (x + 30) / 2) - .2, w), (x, min(H, (x + 30) / 2) + 1.9, w), .1, "metal") for x in np.arange(-29.5, 5, 1.5)]
    else:
        ps += [tube([(-30, 1.2, w), (0, H + 1.1, w), (4.9, H + 1.1, w)], .13, 6, "plaster", core="plaster")] + [tube([(x, min(H, (x + 30) / 2) - .2, w), (x + .3, min(H, (x + 30) / 2) + .6, w), (x, min(H, (x + 30) / 2) + 1.2, w)], [.12, .08, .1], 5, "plaster", core="plaster") for x in np.arange(-29.5, 5, 1.5)]
    return dict(parts=ps, whole=True, **rest("stairs", 1e6, [35, 16, 6], []))


GW, GS, GA = 4.0, 5.6, 9.2  # half width, spring and top of the passage


def gatehouse():
    block = prism([(-4, -1.5), (9.6, -1.5), (9.0, 2.2), (8.6, 2.6), (8.6, H), (-4, H)], -13, 13, "x", ["big", "big", "trim", "stone", "floor", "stone"], "core")
    ps = carve([block], [arch(GW, -3, GS, GA, -12, 14, n=12)], "stone")
    ps += [q for i in range(3) for q in arch_ring(GW + .42 * i, -.5, GS, GA + .42 * i, 8.4 + .3 * (2 - i), 9.0 + .3 * (2 - i), .46, 12, by("trim", "trim", ("plaster", "accent", "plaster")[i]))] + arch_ring(GW, -.5, GS, GA, -4.3, -3.9, .5, 12)
    ps += [box(-13, 13, H, H + .2, -4.1, -3.65, "trim", core="trim"), box(-5, 5, H - .1, H + 6.5, 4.0, 9.2, "stone") if pieces.R != "E" else box(-5, 5, H - .1, H + 1.2, 6.6, 9.2, "stone")]
    ps += [box(x - .09, x + .09, 6.4, 9.6, 7.0, 7.2, "metal") for x in np.linspace(-3.2, 3.2, 7)] + [box(-3.9, 3.9, y - .09, y + .09, 6.98, 7.22, "metal") for y in (6.9, 8.0)]
    inner, far, ways = [], [], {}
    for sx in (-1, 1):
        c = (sx * 9.0, 6.6)
        if pieces.R == "H":
            body = [lathe([(5.4, -1.5, "big"), (4.9, .6, "big"), (4.5, 2.6, "trim"), (4.4, 3.0), (4.4, 9), (4.4, 17.0), (4.4, 18.6, "trim"), (5.1, 19.6), (5.1, 21.3, "trim"), (0, 21.3)], 14, "stone")]
            q = D.corbels(4.4, 19.5, 18, .62)
            q += [p for i in range(9) for p in move(teeth(-1, 1, 0, 0), *polar(4.85, 21.2, 40 * i), yaw=40 * i)] + TW.crown((0, 0), 4.7, 21.3, 5.4, 12, 6, w=.3) + spire(4.5, 26.8, 14, 12)
            q += [p for y in (8, 14.5) for a in (0, 60 * sx) for p in move(slit(2.4), *polar(4.36, y, a), yaw=a)] + move(banner(2.2, 8), 0, 17.6, 4.4)
            s = TW.Shaft((0, 0), 3.2, H, 180, 4.8).top(21.3, 4.9, None, 4.8).newel()
            inner += move(s.hollow(body) + s.ps, c[0], 0, c[1])
            far += move(body, c[0], 0, c[1])
            ways["Gate tower"] = [[x + c[0], y, z + c[1]] for x, y, z in s.way()]
        elif pieces.R == "N":
            q = [lathe([(5.8, -1.5, "big"), (5.0, 1.0), (4.6, 4)], 8, "stone", smooth=0)] + []
            near = TW.lookout(4.0, 1.5, 25 + 2 * sx, 15, 2.75, H, 180)
            inner += move(near[0], c[0], 0, c[1])
            far += move(near[1], c[0], 0, c[1])
            ways["Gate tower"] = [[x + c[0], y, z + c[1]] for x, y, z in near[2]]
            q += [claw([polar(4.6, y, a), polar(7.0, y + 2, a), polar(6.8, y + 6.5, a)], .6, segs=4) for y in (2.0, 9.5) for a in (45, -45)]
        else:
            body = [lathe([(5.2, -1.5, "big"), (4.6, 1.2), (4.2, 6), (4.0, 14), (4.3, 17, "plaster"), (5.0, 18.6, "accent"), (5.0, 19.0, "floor"), (0, 19)], 14, "stone")]
            q = []
            s = TW.Shaft((0, 0), 2.7, H, 180, 4.4).top(19, 5.0, None, 4.6).newel()
            inner += move(s.hollow(body) + s.ps, c[0], 0, c[1])
            far += move(body, c[0], 0, c[1])
            ways["Gate tower"] = [[x + c[0], y, z + c[1]] for x, y, z in s.way()]
            q += [tube([polar(4.7, 19, a), polar(4.9, 22, a), polar(4.2, 25.6, a)], [.24, .2, .26], 6, "plaster", core="plaster") for a in range(0, 360, 45)] + swept_leaf(5.4, 25, 13)
            q += [p for t in (0, 180) for p in vine([polar(np.interp(k, [0, .2, 1], [6.2, 4.9, 4.3]), -1 + 19 * k, t + sx * 230 * k) for k in np.linspace(0, 1, 10)], .5, 5, 6)] + [p for y in (6, 12) for p in move(window(1.1, 2.8), *polar(4.1, y, 0))] + move(lantern(2.4), 0, 24.6, 0)
        ps += move(q, c[0], 0, c[1])
    if pieces.R == "H":
        ps += move(teeth(-4, 4, 0, 0), 0, H + 6.4, 8.7)
        ps += [p for x in (-2.8, 0, 2.8) for p in move(window(1.3, 3.2), x, H + 1.6, 9.2)] + move(D.figure("angel"), 0, 10.6, 9.6, s=1.3) + [box(-1.2, 1.2, 10.0, 10.6, 8.4, 10.6, "trim", core="trim")]
        ps += [prism([(-5.3, H + 6.4), (5.3, H + 6.4), (0, H + 14.5)], 4.6, 7.6, "z", ["trim", "roof", "roof"], "stone", core="wood")]
    elif pieces.R == "N":
        ps += [prism([(-5.4, H + 6), (5.4, H + 6), (3.6, H + 12), (0, H + 19), (-3.6, H + 12)], 4.4, 9.4, "z", "stone", core="core")] + [beam((s * 5.6, H + 6, 9.5), (0, H + 20, 9.5), .7, .6, "trim", core="trim") for s in (-1, 1)] + [spike((0, H + 18, 8), (0, H + 23, 8), .4)]
        import cities
        ps += cities.rose(0, H + 8.5, 9.4, 2.4) + [claw([(x, 9.9, 9.4), (x, 8.8, 9.8), (x, 7.6 - abs(x) * .5, 9.6)], .24, "metal", 4) for x in np.linspace(-3.4, 3.4, 9)] + [p for x in (-2.6, 2.6) for p in move(lancet(1.5, 4.4), x, H + .8, 9.2)] + cities.gargoyle(-4.6, H + 6, 9.4, -20, 1.8) + cities.gargoyle(4.6, H + 6, 9.4, 20, 1.8)
    else:  # two trees bow to each other over the gate
        for s in (-1, 1):
            ps.append(tube([(s * 5.4, -1, 10.2), (s * 4.9, 5, 9.6), (s * 5.4, 10, 9.4), (s * 4.6, 16, 9.0), (s * 2.6, 21, 8.8), (s * -.6, 23.4, 8.8), (s * -3.4, 23.0, 9.0)], [1.15, .85, .75, .62, .48, .34, .06], 9, "log", smooth=70))
            ps += [clump((s * x, y, 8.8 + u(-.6, .6)), r, rng=pieces.rng) for x, y, r in ((3.2, 21.5, 2.0), (1.4, 23.8, 2.2), (5.2, 18.5, 1.6), (4.6, 24, 1.8))] + [p for p in move([swirl((0, 0), 1.7, np.pi / 2 - s * 1.2, 1.3, .24, sign=s, strip="accent")], s * 2.6, 13.2, 9.5)]
        ps += [prism([(0, 10.4), (1.7, 12.6), (1.0, 14.6), (0, 17), (-1.0, 14.6), (-1.7, 12.6)], 9.1, 9.5, "z", "accent"), prism([(0, 11.4), (1.0, 12.8), (0, 15.6), (-1.0, 12.8)], 9.3, 9.7, "z", "glow")] + teeth(-4, 4, 8.8, H + 1.2)
    ps = [q for q in ps if not (q.lo[1] >= H - .5 and q.hi[1] <= H + 2.2 and q.lo[2] < 1)] + [box(-13, 13, H, H + .2, -4.1, -3.7, "trim", core="trim")]
    return TW.whole(ps + inner, ps + far, ways, [28, 45, 16], "gatehouse")


def swept_leaf(r, y, h):
    import cities
    return cities.swept(r, y, h, 12, cup=True)


def doors(w=GW, h=(GS, GA), rough=False):
    """Two leaves, hinged at the sides of the passage."""
    side = [q for q in pieces.arch_pts(w, *h, 12) if q[0] > -1e-6]
    top = lambda x: float(np.interp(x, [q[0] for q in side][::-1], [q[1] for q in side][::-1])) - .04
    nodes = {}
    for sx, name in ((-1, "door_l"), (1, "door_r")):
        ps, k = [], 7
        for i in range(k):
            a, b, z = w * i / k + .015, w * (i + 1) / k - .015, .2 + .03 * (i % 2)
            hi = (lambda x: u(4.0, 5.2)) if rough else top
            t = hi(b)
            q = prism([(a, .06), (b, .06), (b, t), (a, t if rough else top(a))], -z, z, "z", "log" if rough else "wood", core="wood")
            q.mode, q.data = "beam", None
            ps.append(q)
        for y in ((.8, 2.4, 3.6) if rough else (.9, 3.4, 6.2)):
            ps += [box(.05, w - .15, y - .2, y + .2, -.32, .32, "wood" if rough else "metal")] + ([] if rough else [box(x - .1, x + .1, y - .1, y + .1, -.42, .42, by("accent", "metal", "accent")) for x in np.linspace(.6, w - .5, 4)])
        ps.append(beam((.4, .8, -.3), (w - .4, 3.6 if rough else 6.0, -.3), .34, .2))
        nodes[name] = (move(ps, s=(sx, 1, 1)), (sx * w, 0, 0))
    return dict(parts=[p for q, _ in nodes.values() for p in q], nodes=nodes, motion={"door_l": {"axis": "y", "open_deg": -95}, "door_r": {"axis": "y", "open_deg": 95}}, kind="gate", hp=1500, size=[2 * w, h[1], 1], walk=[],
                bites=[((1.2, h[1] * .7, 0), 1.6), ((-2.2, 1.8, 0), 1.2), ((w * .8, .8, 0), 1.0)], stump=.5, piece=14, debris="wood")


def breach_doors():
    return doors(3.2, (3.6, 5.2), True)


def breach():
    """Old gap in the wall: broken ends on both sides, fallen stone, a barricade of trunks with a gate."""
    rng, ps = pieces.rng, []
    for s in (-1, 1):
        a, b = sorted((s * 3.6, s * 9.2))
        cut = above(np.array([a, 0, -5]), np.array([b, 0, 6]), lambda x, z: 5.0 + (abs(x) - 3.6) * 2.1 + .8 * np.sin(z * 1.7 + x), rng, 1.3)
        ps += carve([body(a, b)], [cut])
        ps += [rock((s * u(4.2, 9.5), u(.2, 1.2), u(4.6, 9.8)), u(1.0, 2.6), rng.choice(["core", "big", "stone"]), rng) for _ in range(11)] + [rock((s * u(4.4, 9), u(.2, .7), u(-7, -4.4)), u(.8, 1.6), "big", rng) for _ in range(4)]
        ps += [lathe([(.34, -.6, "log"), (.3, y - 1, "wood"), (.02, y)], 7, "log", core="wood").move(s * x, 0, 2.2 + u(-.2, .2)) for x, y in ((3.5, 7.2), (4.2, 6.4), (4.9, 7.4), (5.6, 8.2))]
        ps += [beam((s * 3.6, 1.0, 2.7), (s * 7.4, 6.0, 1.0), .34), beam((s * 3.4, 4.6, 2.75), (s * 6.4, 4.4, 2.75), .3)] + [tube([(s * (4.6 + 1.2 * i), -.3, 6.4), (s * (4.8 + 1.2 * i), 1.6, 8.0), (s * (4.8 + 1.2 * i), 2.9, 9.4)], [.22, .18, .02], 6) for i in range(3)]
    ps += [beam((-4.4, 6.2, 2.2), (4.4, 6.3, 2.2), .46), beam((-3.6, 7.3, 2.2), (3.6, 7.0, 2.2), .32)] + move(banner(1.6, 1.8), 0, 7.1, 2.4)
    return dict(parts=ps, whole=True, **rest("gatehouse", 1e6, [18, 15, 18], []))


def tower_corner():
    """Round tower on a corner. Its floor continues the walk; the roof stands on open arches."""
    R = 7.4
    if pieces.R == "H":
        body = [lathe([(9.4, -12, "big"), (8.6, -3, "big"), (8.2, .8, "big"), (R + .2, 2.8, "trim"), (R, 3.2), (R, 9), (R, 13.2, "trim"), (R + .6, 14.4, "trim"), (R + .6, H, "floor"), (0, H)], 18, "stone")]
        T = H + 9.2
        deck = [lathe([(R - .4, H + 6.2, "trim"), (R + .7, H + 7.2, "stone"), (R + .7, T, "floor"), (0, T)], 18, "stone")]
        ps = D.corbels(R, 14.3, 26, .6) + [lathe([(.62, H), (.5, H + .8), (.5, H + 5.6), (.8, H + 6.4, "trim")], 8, "stone").move(*polar(6.5, 0, a)) for a in range(20, 380, 40)]
        for p in ps[-9:]:
            TW.bearing(p)
        ps += [p for a in range(0, 360, 40) for p in move(window(1.3, 1.6), *polar(R + .6, H + 7.4, a), yaw=a)] + TW.crown((0, 0), R + .7, T, 3.8, 18, 9, w=.34) + spire(R + .3, T + 3.8, 19, 18) + [p for a in (0, 50, -50) for p in move(slit(2.6), *polar(R - .05, 7, a), yaw=a)] + move(banner(2.6, 7), 0, 13, R)
        ps += [p for a in (0, 90, -90) for p in move([lathe([(0, 21.4, "trim"), (1.3, 23.4), (1.3, 27, "trim"), (0, 27)], 8, "stone", smooth=0)] + spire(1.5, 27, 8, 8), *polar(R + 1.5, 0, a))]
        s = TW.Shaft((0, 0), 5.5, .15, 180, 8.6, 1.9).stop(7.6, None, 7.9).top(H, 8.0, None, 7.8, False).newel()
        k = TW.Shaft((0, 0), 1.9, H, s.a + 90, 2, enter=False).top(T, 8.1).newel()
        return TW.whole(s.hollow(body) + s.ps + k.ps + k.hollow(deck) + ps, body + deck + ps + k.newel_only(), {"Corner tower": s.way() + k.way()}, [16, 50, 16])
    elif pieces.R == "N":
        body = [lathe([(10.5, -12, "big"), (8.8, .4, "big"), (7.4, 4), (7.0, 10, "trim"), (7.8, 14, "trim"), (7.8, H, "floor"), (0, H)], 10, "stone", smooth=0)]
        ps, T = [], H + 14
        for i in range(6):
            a = 60 * i + 30
            ps += [tube([polar(6.9, H - 1, a), polar(7.8, H + 4, a), polar(7.8, H + 8, a), polar(6.0, H + 12, a), polar(4.6, H + 13.6, a)], [.9, .66, .58, .66, .8], 5, "trim", smooth=0, core="core"), claw([polar(7.4, 11, a), polar(10.4, 15, a), polar(11.2, 21, a), polar(10.2, 28, a)], .75), claw([polar(8.2, 4, a + 30), polar(10.2, 7, a + 30), polar(10.4, 12, a + 30)], .55)]
        deck = [lathe([(4.6, T - 1.2, "trim"), (7.6, T - .4, "trim"), (7.6, T, "floor"), (0, T)], 10, "stone", smooth=0)]
        ps += TW.crown((0, 0), 7.6, T, 3.8, 10, 6, phase=30) + move([lathe([(5.0, H + 13, "trim"), (7.6, H + 13.6), (4.6, H + 16), (2.8, H + 20), (1.4, H + 25), (.6, H + 29), (0, H + 33)], 10, "roof", mode="cone", smooth=0, core="wood"), tube([(0, H + 31, 0), (0, H + 36, 0)], [.16, .04], 4, "metal", core="metal"), lathe([(0, H + 11.4), (.9, H + 12.4), (0, H + 13.6)], 6, "glow", smooth=0)], 0, 5, 0)
        ps += [p for a in range(0, 360, 60) for p in move(needle(.8, 0, 3, 9, (), 0, 6), *polar(7.4, T - .5, a))] + [p for a in range(0, 360, 72) if a != 144 and a != 216 for p in move(lancet(1.6, 5.4), *polar(7.0, 4.6, a), yaw=a)]
        s = TW.Shaft((0, 0), 5.3, .15, 180, 8.8, 1.9).stop(7.6, None, 7.6).top(H, 7.8, None, 7.6, False).newel()
        k = TW.Shaft((0, 0), 1.9, H, s.a + 90, 2, enter=False).top(T, 7.6).newel()
        return TW.whole(s.hollow(body) + s.ps + k.ps + k.hollow(deck) + ps, body + deck + ps + k.newel_only(), {"Corner tower": s.way() + k.way()}, [16, 50, 16])
    else:
        body = [lathe([(9.2, -4, "big"), (8.2, .6, "big"), (7.3, 3), (7.0, 9), (7.4, 13.4, "plaster"), (8.1, 14.6, "accent"), (8.1, H, "floor"), (0, H)], 18, "stone")]
        T = H + 9.6
        deck = [lathe([(5.6, T - 1.0, "accent"), (7.6, T - .4, "accent"), (7.6, T, "floor"), (0, T)], 18, "plaster", core="plaster")]
        ps = [tube([polar(7.4, H - .4, a), polar(8.0, H + 4, a), polar(7.0, H + 8, a), polar(5.8, H + 9.2, a)], [.42, .34, .34, .5], 7, "plaster", core="plaster") for a in range(18, 378, 36)] + move(swept_leaf(7.6, 0, 16), 0, T + 3.8, 0) + TW.crown((0, 0), 7.6, T, 3.8, 18, 9, strip="plaster", w=.24)
        for p in ps[:10]:
            TW.bearing(p)
        ps += [p for t in (60, 120, 300) for p in vine([polar(np.interp(k, [0, .2, 1], [10.5, 8.2, 7.6]), -2 + 17 * k, t + 60 * k) for k in np.linspace(0, 1, 10)], .7, 6, 7)] + move(lantern(3.0), 0, T + 3.9, 0) + [p for a in range(0, 360, 60) if a != 180 for p in move(window(1.4, 3.6), *polar(7.0, 6, a), yaw=a)]
        s = TW.Shaft((0, 0), 5.3, .15, 180, 8.4, 1.9).stop(7.6, None, 7.6).top(H, 8.1, None, 7.6, False).newel()
        k = TW.Shaft((0, 0), 1.9, H, s.a + 90, 2, enter=False, strip="wood", open_=True).top(T, 7.6).newel()
        return TW.whole(s.hollow(body) + s.ps + k.ps + k.hollow(deck) + ps, body + deck + ps + k.newel_only(), {"Corner tower": s.way() + k.way()}, [16, 50, 16])
    return dict(parts=ps, whole=True, **rest("tower", 1e6, [16, 50, 16], []))


def tower_front():
    """Tower that stands before the wall, beside the walk."""
    if pieces.R == "H":
        ps = [box(-4.6, 4.6, -12, 1.5, 1, 12.0, "big", (.96, .97)), box(-4.2, 4.2, 1.4, 23, 1.8, 11.4, "stone"), box(-4.4, 4.4, 1.4, 1.9, 1.6, 11.6, "trim", core="trim"), box(-4.9, 4.9, 22.2, 24.6, 1.1, 12.1, "stone"), box(-5.0, 5.0, 24.5, 24.8, 1.0, 12.2, "trim", core="trim")]
        ps += [prism([(0, 20.6), (.7, 22.3), (0, 22.4)], x - .25, x + .25, "x", "trim", core="trim").move(0, 0, 11.4) for x in np.linspace(-3.8, 3.8, 7)] + [p for a in range(4) for p in move(teeth(-4, 4, 4.6, 0), 0, 24.7, 6.6, yaw=90 * a)]
        ps += [p.move(0, 0, 6.6) for p in pieces.hip(4.0, 28.6, 9, .5)] + [D.finial(38.8, 1.6).move(0, 0, 6.6)] + [box(x - .3, x + .3, 24.7, 28.6, z - .3, z + .3, "stone") for x in (-4, 4) for z in (2.6, 10.6)]
        ps += move(banner(2.8, 9), 0, 18.4, 11.4) + [p for x in (-2.6, 2.6) for y in (7, 13.5) for p in move(slit(2.4), x, y, 11.4)] + [p for s in (-1, 1) for p in move(window(1.2, 2.8), s * 4.2, 17.6, 6.6, yaw=90 * s)]
        s = TW.Shaft((0, 6.6), 3.2, H, 180, 5.4).top(24.8, 4.4, None, 0).newel()
        return TW.whole(s.clear(ps) + s.ps, ps, {"Wall tower": s.way()}, [10, 40, 11])
    elif pieces.R == "N":
        near, far, way = TW.lookout(3.8, -6, 26, 16, 2.6, H, 180, c=(0, 7.4))
        ps = [lathe([(6, -12, "big"), (4.8, 1, "big"), (4.0, 5)], 8, "stone", smooth=0).move(0, 0, 7.4)] + move(skull(2.4), 0, 20, 11.4) + [claw([(s * 3.6, 8, 8), (s * 6.4, 12, 9.6), (s * 6.4, 19, 9.6)], .6) for s in (-1, 1)]
        return TW.whole(near + ps, far + ps, {"Wall tower": way}, [10, 40, 11])
    else:
        ps = [lathe([(6.4, -3, "log"), (4.6, .8, "log"), (3.8, 6, "log"), (3.5, 16, "log"), (4.2, 22, "log")], 12, "log", smooth=70).move(0, 0, 7.4)] + [tube([(np.sin(a) * 7.5, -1.5, 7.4 + np.cos(a) * 6), (np.sin(a) * 4.6, 1.5, 7.4 + np.cos(a) * 4.6), (np.sin(a + .3) * 3.7, 8, 7.4 + np.cos(a + .3) * 3.7)], [.5, .8, .2], 7, "log") for a in np.arange(7) * .9]
        ps += [lathe([(3.4, 20.6, "plaster"), (5.4, 22.4, "accent"), (5.4, 22.8, "floor"), (0, 22.8)], 14, "plaster", core="plaster").move(0, 0, 7.4)] + [tube([(np.sin(a) * 5, 22.6, 7.4 + np.cos(a) * 5), (np.sin(a) * 4.6, 28, 7.4 + np.cos(a) * 4.6)], .2, 6, "plaster", core="plaster") for a in np.arange(8) * np.pi / 4] + move(swept_leaf(5.4, 27.5, 12), 0, 0, 7.4) + move(lantern(2.2), 0, 27.4, 7.4)
        s = TW.Shaft((0, 7.4), 2.5, H, 180, 4.0, strip="wood").top(22.8, 5.4, None, 4.2).newel()
        return TW.whole(s.clear(ps) + s.ps, ps, {"Wall tower": s.way()}, [10, 40, 11])
    return dict(parts=ps, whole=True, **rest("tower", 1e6, [10, 40, 11], []))


def tower_low():
    """Corner of an inner wall: a floor with a light, open to the sky."""
    if pieces.R == "H":
        return tower_corner()
    ps = [lathe([(8.6, -12, "big"), (7.4, .4, "big"), (6.6, 3), (6.4, 12, "trim"), (7.2, 14.2, "trim"), (7.2, H, "floor"), (0, H)], 10 if pieces.R == "N" else 16, "stone", smooth=0 if pieces.R == "N" else 40)]
    for a in (-52, 0, 52):
        ps += needle(1.3, 0, 12, 14, (4,), 3, 6) if False else move(needle(1.2, 0, 9, 13, (), 3, 6), *polar(6.6, H - 1, a)) if pieces.R == "N" else [tube([polar(6.6, H - .4, a), polar(7.2, H + 5, a), polar(5.6, H + 8.4, a), polar(4.4, H + 8.6, a)], [.4, .3, .2, .05], 7, "plaster", core="plaster")] + move(lantern(2.0), *polar(4.7, H + 8.5, a)) + [clump(polar(7.0, H + 7, a), 1.2, rng=pieces.rng)]
    return dict(parts=ps, whole=True, **rest("tower", 1e6, [15, 36, 15], []))


def magic_tower():
    """Tower of the mages: an open floor 28 m up, joined to the walk of the wall (z = 31, y = 15) by a flying stair."""
    top, ps = 28.0, []
    crystal = lambda y, s: [lathe([(0, y - 1.4 * s), (.7 * s, y), (.5 * s, y + 1.2 * s), (0, y + 2.6 * s)], 6, "glow", smooth=0)]
    seg = by(14, 8, 14)
    body = [lathe([(7.0, -3, "big"), (6.0, .6, "big"), (5.0, 3.5), (4.4, 10), (4.2, 19), (4.4, 23.5, "trim"), (5.5, 26.6, "trim"), (5.5, top, "floor"), (0, top)], seg, "stone", smooth=0 if pieces.R == "N" else 40)]
    s = TW.Shaft((0, 0), 3.2, .15, 180, 6.4).stop(14, 90, 4.4).top(top, 5.5, 20, 4.6).newel()
    ps += D.corbels(4.4, 26.4, 16, 1.0)
    for i in range(12):  # low rail, open where the stair arrives
        a, b = 24 + 312 * i / 12, 24 + 312 * (i + 1) / 12
        p, q = polar(5.2, top + .85, a), polar(5.2, top + .85, b)
        ps += [beam(p, q, .3, .3, by("trim", "trim", "plaster"), core="trim"), beam((p[0], top - .1, p[2]), (p[0], top + .9, p[2]), .3, strip=by("trim", "trim", "plaster"), core="trim")]
    for a in (60, 180, 300):  # three horns hold a burning stone over the floor
        if pieces.R == "N":
            ps.append(claw([polar(5.2, top - 2, a), polar(7.4, top + 4, a), polar(6.4, top + 11, a), polar(1.6, top + 15, a)], .7))
        else:
            ps.append(tube([polar(5.2, top - 1, a), polar(6.3, top + 4, a), polar(4.6, top + 9, a), polar(1.4, top + 11, a)], [.5, .34, .28, .1], 7, by("trim", "trim", "plaster"), core="trim"))
    ps += crystal(top + by(11, 14, 11), 1.9) + [hoop((0, top + by(11.4, 14.4, 11.4), 0), 2.3, .14, by("accent", "metal", "accent"), 18)] + [p for y in (8, 15, 21) for a in (90, 180, 270) for p in move(by(window, lambda w, h: lancet(w, h), window)(1.1, 3.2), *polar(4.3, y, a + y * 9), yaw=a + y * 9)]
    # flying stair
    n = 52
    run = lambda i: (32 - 26.6 / n * i, H + 13 / n * i)  # from the edge of the walk to the edge of the floor
    pts = [q for i in range(n) for q in ((run(i)[0], run(i)[1] + .25), (run(i + 1)[0], run(i)[1] + .25))]
    under = [(4, top - 1.6)] + [(32 - 28 * t, H + 13 * t - 1.2 - 5.5 * abs(np.cos(t * np.pi * 2)) ** 3) for t in np.linspace(1, 0, 17)]
    ps.append(prism(pts + under, -1.7, 1.7, "x", ["floor", "trim"] * n + ["stone"] * len(under), "stone", core="stone"))
    ps += [prism([(32, H + .9), (5.2, top + .9), (5.2, top - .6), (32, H - .6)], s * 1.85 - .18, s * 1.85 + .18, "x", by("trim", "trim", "plaster"), core="trim") for s in (-1, 1)]
    ps += [box(-1.5, 1.5, -2, H + 4.6, 16.4, 18.6, "stone", (.92, .9)), box(-1.9, 1.9, -2, 1, 16, 19, "big")]
    return TW.whole(s.hollow(body) + s.ps + ps, body + ps, {"Tower of the mages": s.way()}, [12, 44, 40])


def causeway():
    """Road up to the next ring: 58 m long, 16 m wide, 14 m high at z = 0."""
    ps = [prism([(-.5, 14.03), (58, .03), (58.5, -2), (-.5, -2)], -7.6, 7.6, "x", ["floor", "big", "big", "big"], "big")]
    ps[0] = Part([(x, 14.03 - z * 14 / 58, z) for z in np.linspace(-.5, 58, 16) for x in np.linspace(-7.6, 7.6, 7)] , [(i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1) for i in range(15) for j in range(6)], "floor", closed=False)
    for s in (-1, 1):
        a, b = sorted((s * 7.5, s * 8.7))
        n = 10
        prof = [(58 * i / n, 14 - 14 * i / n + 1.1) for i in range(n + 1)]
        ps += [prism([prof[i], prof[i + 1], (prof[i + 1][0], -3), (prof[i][0], -3)], a, b, "x", ["trim", "stone", "big", "stone"], "stone") for i in range(n)]
        for i in range(0, n + 1, 2):
            z, y = prof[i]
            ps += [box(s * 8.1 - .9, s * 8.1 + .9, -3, y + .8, z - .9, z + .9, "stone", (.96, .96)), box(s * 8.1 - 1.05, s * 8.1 + 1.05, y + .75, y + 1.1, z - 1.05, z + 1.05, "trim", core="trim"), lathe([(.5, 0), (.62, .7), (0, 1.5)], 6, "glass", smooth=0).move(s * 8.1, y + 1.1, z)]
        ps += [p for i in (1, 3, 5) for p in move(arch_ring(1.6, 0, 3.6 - .5 * i, 6.4 - .8 * i, -.1, .3, .4, 8) + [arch(1.6, 0, 3.6 - .5 * i, 6.4 - .8 * i, -.1, .06, "core", 8, shade=.45)], s * 8.7, 0, prof[i][0], yaw=90 * s)]
    return dict(parts=ps, whole=True, **rest("stairs", 1e6, [18, 16, 58], []))
