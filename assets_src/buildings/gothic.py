"""Great buildings, bridges and homes of the Necropolis."""
import numpy as np
import pieces
from kit import *
from pieces import arch, arch_ring, banner, bone, flame, house, skull, u
from cities import bat, claw, gargoyle, lancet, n_slab, needle, rose, skywalk, spike
from walls import rest
import cities
import towers as TW


def whole(ps, size, kind="keep", **k):
    return dict(parts=ps, whole=True, **k, **rest(kind, 1e6, size, []))


def flying(a, b, w=.8, drop=.35):
    """Flying buttress: a thin arched strut from a pinnacle at a up to a wall at b."""
    a, b = np.array(a, float), np.array(b, float)
    pts = [a + (b - a) * t + np.array([0, np.linalg.norm(b - a) * drop * (t * (1 - t)) , 0]) for t in np.linspace(0, 1, 7)]
    return [beam(pts[i], pts[i + 1], w, w * 1.3, "trim", core="trim") for i in range(6)] + [spike(p, p + (0, w * 2.4, 0), w * .26) for p in pts[1:6]]


def span(drop):
    """Thin bridge of 16 m on two pointed ribs, 5.8 m wide; its deck lies at y = 0 and sinks by `drop` towards +x."""
    def make():
        xs = np.linspace(-8, 8, 13)
        ps = [box(xs[i], xs[i + 1], -.55, 0, -2.8, 2.8, "floor") for i in range(0, 12)]
        low = [(x, -1.0 - 5.4 * (abs(x) / 8) ** 1.7) for x in xs]
        for z in (-2.0, 2.0):
            ps += [prism([(xs[i], -.5), (xs[i + 1], -.5), low[i + 1], low[i]], z - .3, z + .3, "z", "stone") for i in range(12)]
            ps += [claw([(s * 5, -3.2, z), (s * 3.4, -4.4, z), (s * 2.6, -6.0, z)], .22, "metal", 4) for s in (-1, 1)] + [spike((0, -1, z), (0, -3.6, z), .28)]
        for z in (-2.65, 2.65):
            ps += [box(xs[i], xs[i + 1], .82, 1.05, z - .16, z + .16, "trim", core="trim") for i in range(12)] + [box(x - .11, x + .11, 0, .85, z - .1, z + .1, "trim", core="trim") for x in np.arange(-7.6, 8, .8)]
            ps += [spike((x, .9, z), (x, 2.3, z), .17) for x in (-8, -5.33, -2.67, 2.67, 5.33, 8)] + [box(-.35, .35, -.3, 1.7, z - .3, z + .3, "trim", core="trim"), lathe([(0, 1.7), (.3, 2.1), (0, 2.9)], 5, "glow", smooth=0).move(0, 0, z)]
        for p in ps:
            p.v = p.v - np.c_[np.zeros(len(p.v)), (p.v[:, 0] + 8) / 16 * drop, np.zeros(len(p.v))]
        return whole(ps, [16, 8, 6], "bridge", flat=True)
    return make


def pier():
    """Slender leg of a bridge, 10 m high, stretched to need."""
    ps = [box(-2.8, 2.8, -.8, .7, -2.0, 2.0, "big", (.9, .9))]
    for s in (-1, 1):
        ps += [box(s * 1.9 - .75, s * 1.9 + .75, .6, 10, -1.1, 1.1, "stone", (.8, .7)), claw([(s * 2.5, 1.5, 0), (s * 3.6, 3.4, 0), (s * 3.5, 6.4, 0)], .4)]
    ps += [p for z in (-.7, .4) for p in arch_ring(1.2, .6, 6.0, 8.6, z, z + .3, .3, 8)] + [box(-2.4, 2.4, 9.2, 10, -1.0, 1.0, "trim", core="trim")]
    return whole(ps, [6, 10, 4], "bridge")


def home():
    """Crooked town house."""
    ps = house(2.8, 2.4, 6.4, 4.2, "roof", upper=3.2)
    ps += [claw([(s * 2.9, 3.0, 2.7), (s * 3.6, 5.2, 3.2), (s * 3.3, 7.6, 3.0)], .22) for s in (-1, 1)] + move(lancet(1.1, 2.4), 0, 7.0, 2.6)
    return dict(parts=move(ps, r=rot((1, 0, .8), 1.6)), whole=True, **rest("house", 1e6, [7.4, 13, 7], []))


def stall():
    """Ghoul's stall: rags on bones, skulls and red flasks for sale."""
    ps = [bone([(x, 0, z), (x * 1.04, 1.4, z), (x, 2.8 - .4 * (z > 0), z)], .11) for x in (-1.7, 1.7) for z in (-1, 1)] + [box(-1.75, 1.75, 0, .9, .2, 1.0, "wood", core="wood")]
    ps += [sheet([[(-2 + 4 * i / 8, 2.9 - .5 * t - .12 * (i % 2) - (t == 1) * u(0, .3), -1.2 + 2.6 * t) for i in range(9)] for t in (0, .5, 1)])] + [p for x in (-1.2, 0, 1.1) for p in move(skull(.42, False), x, 1.12, .6)]
    ps += [lathe([(.1, .9), (.16, 1.05), (.05, 1.3), (0, 1.3)], 6, "glass", smooth=40).move(x, 0, .5) for x in (-.7, -.4, .5, .75)]
    return dict(parts=ps, whole=True, **rest("decor", 1e6, [4.4, 3, 2.6], []))


def great_needle():
    """The giant of the castle, 230 m: one needle held by four lesser ones, on 40 x 34 m."""
    base = [lathe([(18.5, -14, "big"), (16.5, .8, "big"), (14.6, 4, "trim"), (12.6, 7), (11.6, 30, "trim"), (12.6, 33, "trim"), (12.6, 35), (0, 35)], 8, "stone", smooth=0)]
    small = [(-14, 11, 68, 44), (14, 11, 86, 50), (14, -11, 104, 54), (-14, -11, 120, 50)]
    stops, y = [(18, None, False), (35, 0, True)], 52
    for x, z, top, h in small:
        stops, y = stops + [(y, TW.side((0, 0), (x, z)), True)], y + 17.5
    body, ps, shaft = TW.needle_tower(8.6, 20, 150, 76, 6.3, .9, 0, 8, 8, stops + [(134, None, False)], up=4, w=3.2, wide=2.2)
    shaft.cuts[0] = box(-1.6, 1.6, .9, 6.2, 5.8, 19, "stone")
    shaft.pts[:2] = [np.array([0, .9, 16.0]), np.array([0, .9, 12.0])]
    # inside the roof a last stair to a balcony over everything
    attic = TW.Shaft((0, 0), 1.9, 150, shaft.a + 60, 2, enter=False)
    attic.stop(168, None, 0).stop(186, 0, 0, 4.2)
    attic.pts += [attic.at(5.0, 186, a) for a in (0, 60, 130)]
    roof = [p for p in ps if p.hi[1] > 225 and p.closed and p.hi[0] > 5][:1]
    ps = [p for p in ps if p is not roof[0]] + [TW.wedge((0, 0), 3.3, 6.0, 15 * i, 15 * i + 15, 185.6, 186, "floor") for i in range(24)] + TW.crown((0, 0), 6.1, 186, 0, posts=False) + TW.crown((0, 0), 12.6, 35, 0, posts=False)
    ps += [claw([polar(3.9, 178, a), polar(6.2, 182, a), polar(6.6, 189, a)], .5, segs=4) for a in range(0, 360, 60)]
    inside, ways = shaft.ps + attic.newel().ps + attic.hollow(roof), {"Great needle": shaft.way() + attic.way()}
    closed = base + body + roof
    for y, r, k in ((36, 8.2, 13), (56, 8.1, 14), (78, 8.0, 14), (100, 8.0, 13), (120, 7.8, 10)):
        # no window before the door of a footbridge
        door = lambda a: any(y - 4 < 52 + 17.5 * i < y + k + 1 and abs((TW.side((0, 0), q[:2]) - a + 180) % 360 - 180) < 25 for i, q in enumerate(small))
        ps += [p for a in range(0, 360, 45) if not door(a) for p in move(lancet(2.2, k), *polar(r, y, a), yaw=a)] + [lathe([(8.9, y - 3), (9.8, y - 2.2), (8.6, y - 1.4)], 8, "trim", core="trim", smooth=0)]
    ps += [p for a in (0, 90, 180, 270) for p in move(lancet(3.4, 15), *polar(11.7, 11, a), yaw=a) + move(rose(0, 0, 0, 3.8), *polar(12.2, 30.5, a), yaw=a, s=.8)]
    # portal between skulls
    ps += [p for i in range(3) for p in arch_ring(2.4 + .6 * i, 0, 5, 8 + .6 * i, 14.4 - .7 * i, 16.6 - .7 * i, .6, 8)] + [p for x in (-2.9, 2.9) for y in (1.4, 3, 4.6) for p in move(skull(1.2, False), x * 1.35, y, 15.6)] + [box(-2.8 - .4 * i, 2.8 + .4 * i, -.6, .9 - .3 * i, 14, 17.0 + .5 * i, "floor", core="floor") for i in range(3)]
    for i, (x, z, top, h) in enumerate(small):
        y, d = 52 + 17.5 * i, TW.side((0, 0), (x, z))
        near, far, way = TW.lookout(3.4, -14, top, h, 2.25, y, d + 180, c=(x, z), wins=tuple(np.arange(8, y - 8, 14)))
        inside, closed = inside + near, closed + far
        ways[f"Lesser needle {i + 1}"] = way
        e = np.array([x, z]) / np.hypot(x, z)
        ps += TW.footbridge(e * 7.4, e * (np.hypot(x, z) - 2.9), y)
        for y in (28, 36 + 17.5 * i):
            ps += flying((x * .82, y - 5, z * .82), (x * .46, y + 5, z * .46), 1.1)
        k = np.array([x, 0, z]) / np.hypot(x, z)
        ps += [claw([k * 18 + (0, 2, 0), k * 24 + (0, 9, 0), k * 24.5 + (0, 22, 0), k * 21 + (0, 36, 0)], 1.4)]
    for a in range(0, 360, 45):  # crown of claws over a burning heart
        ps += [claw([polar(9, 118, a), polar(15, 128, a), polar(17, 142, a), polar(13, 158, a), polar(8, 168, a)], 1.3, segs=5), claw([polar(8.6, 88, a + 22), polar(12.5, 92, a + 22), polar(13, 102, a + 22)], .8, segs=4)]
    ps += [p for a in range(22, 360, 90) for p in gargoyle(*polar(11.6, 33, a), a, 2.4)] + [p for i in range(9) for p in move(bat(2.4), *polar(u(18, 30), u(110, 190), 40 * i), yaw=u(0, 360))]
    cuts = shaft.cutters()
    return TW.whole(carve(base + body, cuts, "stone") + inside + shaft.clear(attic.clear(ps)), closed + ps, ways, [40, 236, 34], "keep")


def cathedral():
    """Black cathedral, 26 x 54 m, its towers 98 m high; the front looks to +z."""
    ps = [box(-11.5, 11.5, -14, 1, -24, 25, "big", (.98, .99)), box(-10.6, 10.6, .9, 13, -21, 21, "stone"), box(-6.4, 6.4, 12, 30, -22, 23, "stone"), box(-10.9, 10.9, 12.6, 13.3, -21.3, 21, "trim", core="trim"), box(-6.8, 6.8, 29.4, 30.2, -22.3, 23.2, "trim", core="trim")]
    ps += [prism([(s * 10.9, 13.2), (s * 6.3, 19.5), (s * 6.3, 13.2)], -21.3, 21, "z", ["roof", "stone", "stone"], "stone", core="wood") for s in (-1, 1)]
    ps += [prism([(-7.2, 30), (7.2, 30), (3.9, 38), (0, 50), (-3.9, 38)], -22.4, 23.4, "z", ["trim", "roof", "roof", "roof", "roof"], "stone", core="wood")]
    for i, z in enumerate(np.arange(-18, 20, 6)):
        for s in (-1, 1):
            ps += [box(s * 12.4 - 1.1, s * 12.4 + 1.1, -14, 17, z - .8, z + .8, "stone", (.7, .85))] + move(needle(.75, 0, 4, 8, (), 3, 6), s * 12.3, 16.6, z) + flying((s * 12.1, 17.5, z), (s * 6.4, 26, z), .7) + flying((s * 12.1, 12.5, z), (s * 6.4, 20, z), .5)
            ps += move(lancet(1.9, 7.5), s * 10.6, 3.2, z + 3, yaw=90 * s) + move(lancet(2.2, 8.0), s * 6.4, 20.2, z + 3, yaw=90 * s) if z < 17 else []
        ps += [spike((0, 49, z), (0, 53 + 2 * (i % 2), z), .35)]
    ps += [lathe([(9.5, -14, "big"), (8.4, 1), (8.0, 20, "trim"), (8.6, 21, "roof"), (4, 30), (0, 40)], 9, "stone", smooth=0).move(0, 0, -22)] + [p for a in (120, 150, 180, 210, 240) for p in move(lancet(1.9, 11), *(np.array([0, 5, -22]) + polar(7.8, 0, a)), yaw=a)]
    inside, closed, ways, free = [], [], {}, []
    for s, top, h in ((-1, 60, 36), (1, 56, 34)):
        body, more, k = TW.needle_tower(4.4, -14, top, h, 3.0, 1.05, 0, c=(s * 8.4, 21), stops=((24, None, False), (46, -90 * s, True)))
        inside, closed, free = inside + k.hollow(body) + k.ps + more, closed + body + more, free + k.cutters()
        ways[f"Tower of the cathedral {s}"] = k.way()
        ps += [box(s * 8.4 - 1.4 - .4 * i, s * 8.4 + 1.4 + .4 * i, -.6, .75 - .25 * i, 25, 25.8 + .5 * i, "floor", core="floor") for i in range(3)] + [claw([(s * 12, 6, 23.5), (s * 15.5, 13, 25), (s * 15.4, 25, 25), (s * 13, 36, 24)], 1.0)]
    ps += [box(-5.2, 5.2, 0, 34, 20, 25.2, "stone"), prism([(-5.6, 34), (5.6, 34), (2.8, 41), (0, 52), (-2.8, 41)], 20.5, 25.4, "z", ["trim", "roof", "roof", "roof", "roof"], "stone", core="wood"), spike((0, 51, 23), (0, 59, 23), .5)] + rose(0, 22, 25.2, 4.0) + move(lancet(2.4, 6.5), 0, 35, 25.3)
    ps += [p for i in range(4) for p in arch_ring(2.2 + .55 * i, 0, 5, 8.6 + .8 * i, 25 + .1 * (4 - i), 27.6 - .55 * i, .56, 8)] + [arch(2.2, 0, 5, 8.6, 25, 25.35, "wood", 8)] + [box(-4.8 - .7 * i, 4.8 + .7 * i, -.6, .75 - .25 * i, 25, 27.6 + .5 * i, "floor", core="floor") for i in range(3)]
    ps += skywalk(-4.6, 4.6, 46, 21, 21, .9) + [p for s in (-1, 1) for p in gargoyle(s * 5.4, 34, 25.2, s * 15, 2.0) + move(skull(1.6), s * 4.0, 13.5, 25.4)] + move(needle(1.7, 0, 12, 24, (6,), 4, 6), 0, 46, -6)
    # Inside: nave and aisles, pews, altar.
    cuts = [box(-9.6, 9.6, 1.05, 12.2, -13.5, 19.6, "stone"), box(-5.4, 5.4, 11, 28.8, -13.5, 19.8, "stone"), arch(2.0, 1.05, 4.7, 8.1, 19, 30, "stone", 8), box(-6, 6, 46, 48.8, 20.2, 21.8, "stone"), *free]
    near = [q for p in ps for q in ([p] if not p.closed else carve([p], cuts, "stone"))]
    from rooms import pillar
    for s in (-1, 1):
        near += [p for z in (-10, -4, 2, 8, 14) for p in pillar(s * 5.9, z, 1, 12.4, .55)] + [p for z in np.arange(-7, 13, 2.2) for p in (box(s * 3 - 1.5, s * 3 + 1.5, 1.4, 1.55, z, z + .5, "wood", core="wood"), box(s * 3 - 1.5, s * 3 + 1.5, 1, 2.1, z + .5, z + .6, "wood", core="wood"))]
        near += [p for z in (-10, 2, 14) for p in [flame(1.6).move(s * 5.0, 3.4, z), lathe([(.35, 1, "metal"), (.08, 1.3), (.08, 3.3), (.4, 3.5), (0, 3.5)], 6, "metal", core="metal").move(s * 5.0, 0, z)]] + move(banner(2.2, 8), s * 4.2, 24, -13.3)
    near += [box(-1.8, 1.8, 1, 2.1, -11.6, -10.2, "trim", (.9, .9), core="trim"), box(-.9, .9, 1.05, 1.12, -10, 18, "cloth", core="cloth")] + move(skull(2.6), 0, 6.5, -13.0) + [p for x in (-1.2, 1.2) for p in [flame(.9).move(x, 2.1, -10.9)]]
    ways["Black cathedral"] = [[0, .9, 26.5], [0, 1.05, 23], [0, 1.05, 10], [0, 1.05, -8.5]]
    return TW.whole(near + inside, ps + closed, ways, [26, 98, 54], "keep")


def thorns():
    """Black thorns around stakes with skulls."""
    ps, r = [], pieces.rng
    for a in range(0, 360, 45):
        q, far = polar(r.uniform(.1, .7), -.2, a), r.uniform(1.2, 2.1)
        ps.append(claw([q, polar(far * .55, r.uniform(1.2, 2.4), a + 15), polar(far, r.uniform(.5, 1.4), a + 40), polar(far * 1.1, -.1, a + 60)], .09, "log", 4))
        ps += [spike(polar(far * k, h, a + d), polar(far * k + .35, h + .5, a + d + 12), .035, "log", 3) for k, h, d in ((.4, .9, 12), (.75, 1.3, 26))]
    for x, z, h in ((-.5, .2, 3.0), (.7, -.4, 2.3)):
        ps += [spike((x, -.2, z), (x + .15, h, z + .1), .08, "log")] + move(skull(.55), x + .12, h - .5, z + .08)
    return dict(parts=ps, **rest("decor", 1e6, [4, 3, 4], []))


def ribs():
    """What is left of a great beast, half in the ash."""
    ps = [bone([(-3.4, .1, 0), (-1.5, .55, .1), (.5, .6, 0), (2.4, .2, -.1)], .2)]
    for i, x in enumerate(np.linspace(-2.6, 1.6, 6)):
        h = 2.3 - .22 * abs(i - 2)
        ps += [claw([(x, .5, 0), (x + .1, h * .8, s * 1.0), (x + .2, h, s * 1.35), (x + .35, h * .7, s * .75)][:4], .11, "accent", 4) for s in (-1, 1) if (i, s) != (4, 1)]
    return dict(parts=ps + move(skull(1.5), 3.4, .35, -.1, yaw=70), **rest("decor", 1e6, [7.4, 2.4, 2.8], []))
