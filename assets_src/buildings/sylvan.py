"""The living city of the Elves: giant trees with halls, bridges of boughs and ropes, waterfalls, the hall of the moon."""
import numpy as np
import pieces
import towers as TW
from kit import *
from pieces import arch, arch_ring, banner, u, vine, window
from cities import boards, brace, perch_half, e_hut_parts, lantern, perch, ring_floor, spike, spiral, swept, swirl, tree, way_up
from walls import rest

LOW, HIGH = 20.0, 30.0  # platforms of the giant trees and of the great tree; the plans in native/src/land/castle/elf.rs build on them
STOPS = ((8, 1.9), (7, 1.7), (7, 1.6))
GREAT = ((11, 3.0), (11, 2.6), (12, 2.8), (11, 2.4))


def giant_tree():
    trunk, tips = tree(104, 4.4, 1.8, .95, .002, 28)
    ps = []
    way, y, a = TW.trunk_way(4.4, LOW, 25, STOPS, 1.8)
    a -= perch_half(4.4, STOPS[-1][1]) - 1
    up, nest = TW.mast(4.4, y, a, 86, 2.5, .7, 13, 9)
    way = way[:-4] + up.way()
    ps += ring_floor(3.9, 10.3, LOW, [(0, 17), (180, 17), (60, 15), (300, 15), (114, 17), (246, 17)], 36) + [p for a in range(30, 390, 60) for p in brace(4.4, LOW - 7, 9.8, LOW, a, .45)]
    ps += way_up(4.4, LOW, 25, STOPS, 1.8)[0]
    ps += [p for a, y in ((95, 24), (-60, 23.5), (150, 26), (20, 9), (140, 11), (260, 8)) for p in move(window(1.0, 1.8), *polar(4.1, y, a), yaw=a)] + [p for a in range(30, 390, 60) for p in move(lantern(1.6), *polar(9.8, LOW - .2, a))]
    ps += move(arch_ring(1.3, 0, 2.4, 3.9, 0, .6, .36, 8, "log") + [arch(1.3, 0, 2.4, 3.9, -.3, .25, "glass", 8)], *polar(5.2, .1, 180), yaw=180)
    for a, y, s in ((40, 5, 1.0), (52, 6.6, .7), (200, 5.4, 1.1), (215, 7.0, .8), (320, 6, .9)):  # shining shelves of fungus
        ps.append(lathe([(0, -.22 * s), (.9 * s, -.08 * s, "accent"), (.95 * s, .05 * s, "accent"), (0, .3 * s)], 9, "glow", smooth=40, core="accent").move(*polar(4.6, y, a)))
    return TW.whole(up.clear(trunk) + ps + up.ps + nest, trunk + ps + nest + up.newel_only(), {"Giant tree": way}, [21, 104, 21], "tree", tips=tips)


def great_tree():
    """The heart of the city, 220 m high."""
    r = 10.0
    trunk, tips = tree(222, r, 1.4, .8, .001, 66)
    ps = []
    ps += ring_floor(9.0, 21.8, HIGH, [(30, 9), (90, 9), (150, 9), (210, 9), (270, 9), (330, 9)], 72) + [p for a in range(0, 360, 30) for p in brace(9.6, HIGH - 11, 21.0, HIGH, a, .8)]
    q, y, a = way_up(r, HIGH, 100, GREAT, 2.2)
    turn = np.degrees(.62 / r) * int(9 / .34)
    ps += q + spiral(r, y, y + 9, a, 1, 2.2)
    y, a = y + 9, a + turn
    ps += ring_floor(8.4, 17.5, y, [], 48, a - 1, a + 250) + [p for d in range(0, 250, 28) for p in brace(9.2, y - 6, 16.8, y, (a + 8 + d) % 360, .6)]
    ps += [p for d in (60, 130, 200) for p in move(e_hut_parts(2.3, 3.2, 4.6, False, False), *polar(14.2, y, (a + d) % 360)) + move(lantern(1.9), *polar(16.4, y + 2.6, (a + d + 25) % 360))]
    way, y0, a0 = TW.trunk_way(r, HIGH, 100, GREAT, 2.2)
    way += [polar(11.2, y0 + 9 * (i + 1) / int(9 / .34), a0 + np.degrees(.062) * i) for i in range(int(9 / .34))] + [polar(11.4, y, a + 10)]
    up, nest = TW.mast(r, y, a + 25, 188, 3.6, 1.3, 18, 14)
    way += up.way()
    for d in (0, 72, 144, 216, 288):  # white halls hang around the trunk under the platform and over it
        ps += move(lathe_hall(3.0, 7.5, 9), *polar(12.0, HIGH + 64 + d * .04, d + 40), yaw=d + 40) + move(lathe_hall(2.4, 5.5, 8), *polar(11.8, 14 + (d % 100) * .05, d + 20), yaw=d + 20)
    for a2, y2, s2 in ((42, 5.0, 2.0), (55, 7.4, 1.4), (-40, 4.2, 2.2), (-52, 6.7, 1.6), (200, 5.0, 2.2), (215, 7.3, 1.4), (300, 6.6, 1.8), (150, 4.4, 1.6)):
        ps.append(lathe([(0, -.22 * s2), (.9 * s2, -.08 * s2, "accent"), (.95 * s2, .05 * s2, "accent"), (0, .3 * s2)], 10, "glow", smooth=40, core="accent").move(*polar(11.2, y2, a2)))
    z = 11.6  # the door of the elf king
    ps += [arch(3.6, -.2, 5.4, 8.4, z - 2, z + 1.5, "log", 12), arch(3.0, 0, 5.1, 7.8, z - 1, z + 1.65, "glass", 12)] + arch_ring(3.5, -.2, 5.4, 8.3, z, z + 2.4, .8, 12, "plaster") + arch_ring(4.3, -.2, 5.6, 9.2, z - .4, z + 1.9, .3, 12, "accent") + [box(-.14, .14, 0, 7.6, z + 1.6, z + 1.8, "log", mode="beam")]
    ps += [p for s in (-1, 1) for p in move([swirl((0, 0), 2.0, np.pi / 2 - s, 1.4, .3, sign=s, strip="accent")], s * 4.9, 7.4, z + 1.9)] + [box(-4 - .4 * i, 4 + .4 * i, -.6, .32 - .16 * i, z + 1, z + 3 + .6 * i, "plaster", core="plaster") for i in range(2)]
    ps += [p for a, y in ((-28, 17), (30, 19), (70, 15), (165, 17), (200, 15), (-75, 20), (10, 40), (-15, 52), (190, 48), (240, 38), (60, 60), (120, 74)) for p in move(window(1.9, 3.8), *polar(9.4, y, a), yaw=a)]
    ps += [p for a in range(10, 370, 30) for p in move(lantern(2.2), *polar(21.2, HIGH - .2, a))] + [p for s in (-24, 24) for p in move(banner(3.2, 9.0), *polar(10.6, 24, s), yaw=s)]
    return TW.whole(up.clear(trunk) + ps + up.ps + nest, trunk + ps + nest + up.newel_only(), {"Great tree": way}, [44, 222, 44], "keep", tips=tips)


def lathe_hall(r, h, segs):
    """White drop-shaped room on a trunk, with golden bands, lit windows and a leaf roof."""
    ps = [lathe([(0, -r * 1.7, "accent"), (r * .35, -r * 1.2, "plaster"), (r, 0, "accent"), (r * 1.04, .4, "plaster"), (r * .9, h, "accent"), (r * 1.1, h + .4, "plaster"), (0, h + .4)], segs, "plaster", smooth=40, core="plaster")]
    return ps + [p for a in (-55, 0, 55) for p in move(window(r * .42, h * .55), *polar(r * .96, h * .2, a), yaw=a)] + swept(r * 1.2, h + .3, r * 2.2, segs)


def span(drop):
    """Bridge of 16 m: planks between two arched boughs, ropes with lanterns; the deck is at y = 0 and sinks by `drop` towards +x."""
    def make():
        ps = boards(-8, 8, -2.55, 2.55, 0, w=1.0)
        for s in (-1, 1):
            z = s * 2.3
            ps += [tube([(x, -.6 - 3.6 * (abs(x) / 8) ** 2, z) for x in np.linspace(-8, 8, 9)], [.55, .42, .34, .3, .28, .3, .34, .42, .55], 7, "log", smooth=80), tube([(-8, -.3, z), (0, -.25, z), (8, -.3, z)], .2, 6, "log")]
            ps += [tube([(x, -.3, z), (x * 1.06, -.7 - 3.4 * (abs(x) / 8) ** 2, z)], .14, 5, "log") for x in (-6, -4, 4, 6)]
            ps += [tube([(x, -.3, s * 2.6), (x + .06, .6, s * 2.72), (x, 1.35, s * 2.6)], [.16, .11, .14], 6, "plaster", core="plaster") for x in (-7.8, -4, 0, 4, 7.8)]
            for x in (-6, -2, 2, 6):  # sagging ropes
                ps += [tube([(x - 1.9, y + .2, s * 2.62), (x, y, s * 2.62), (x + 1.9, y + .2, s * 2.62)], .055, 4, "accent" if y > .8 else "log") for y in (.4, .98)]
            ps += move(lantern(1.0), 0, 1.5, s * 2.6) + [clump((x + u(-.6, .6), -.6 - 3.2 * (abs(x) / 8) ** 2, s * 2.6), u(.5, .9), rng=pieces.rng) for x in (-7, 6.8)] + [tube([(x, -.3, s * 2.7), (x + .1, -1.2, s * 2.75), (x, -u(1.8, 3), s * 2.7)], [.05, .04, .02], 3, "leaf") for x in (-5, -1.2, 2.6)]
        for p in ps:
            p.v = p.v - np.c_[np.zeros(len(p.v)), (p.v[:, 0] + 8) / 16 * drop, np.zeros(len(p.v))]
        return dict(parts=ps, flat=True, whole=True, **rest("bridge", 1e6, [16, 6, 6], []))
    return make


def pier():
    """Two living trunks that carry a bridge, 10 m high, stretched to need."""
    ps = [q for s in (-1, 1) for q in [tube([(s * 2.8, -1, .3 * s), (s * 2.0, 1.2, 0), (s * 1.5, 4, -.2 * s), (s * 1.8, 7.5, .1), (s * 2.5, 10, 0)], [1.0, .7, .55, .5, .6], 8, "log", smooth=80), tube([(s * 1.6, 5, 0), (-s * .6, 7.4, .3), (-s * 2.2, 9.8, .2)], [.4, .3, .24], 6, "log", smooth=80)]]
    ps += [tube([(np.sin(a) * 1.9, 1.4, np.cos(a) * .4), (np.sin(a) * 3.1, .2, np.cos(a) * 1.5), (np.sin(a) * 3.8, -.8, np.cos(a) * 2.1)], [.4, .3, .08], 5, "log") for a in np.arange(6) * 1.05 + .3] + [clump((s * 2.3, 8.8, 0), u(.8, 1.2), rng=pieces.rng) for s in (-1, 1)]
    return dict(parts=ps, whole=True, **rest("bridge", 1e6, [6, 10, 4], []))


def moon_hall():
    """White hall of the moon with golden ribs, 24 x 28 m, 52 m high."""
    ps = [box(-12, 12, -.8, .5, -14, 14, "plaster", (.98, .98)), box(-11, 11, .4, .9, -13, 13, "floor", (.98, .98))]
    body = [lathe([(8.4, .8), (8.0, 9, "accent"), (8.5, 9.6), (8.3, 13, "accent"), (9.2, 14), (0, 14)], 20, "plaster", core="plaster", smooth=30)]
    up = TW.Shaft((0, 0), 2.1, .92, 0, 2.1, strip="floor").stop(18).top(31.8, 5.0, None, 3.0).newel()
    up.cuts = up.cuts[1:]
    up.pts[:2] = [np.array([0, .92, 11.0]), np.array([0, .92, 6.0])]
    for a in range(0, 360, 30):
        ps += [tube([polar(10.6, .6, a), polar(10.8, 5, a), polar(10.2, 10, a), polar(8.8, 14, a)], [.5, .34, .32, .4], 7, "plaster", core="plaster"), lathe([(.8, .8), (.62, 1.4), (0, 1.5)], 8, "accent").move(*polar(10.6, 0, a))]
        ps += move(window(1.9, 6.2), *polar(8.15, 1.6, a + 15), yaw=a + 15) + [tube([polar(10.4, 9, a), polar(10.4, 11.2, a + 15), polar(10.4, 9, a + 30)], .2, 5, "accent", core="accent")]
        ps += [tube([polar(9.4, 14, a), polar(7.2, 20, a), polar(3.6, 25, a), polar(3.0, 27, a)], [.26, .22, .18, .2], 5, "accent", core="accent")]
    ps += swept(11.2, 13.6, 14, 20) + [lathe([(3.0, 24), (2.9, 29.5, "accent"), (5.0, 31.4, "accent"), (5.0, 31.8, "floor"), (0, 31.8)], 12, "plaster", core="plaster")] + [p for a in range(0, 360, 60) for p in move(window(1.2, 4.2), *polar(2.8, 25.8, a), yaw=a)] + TW.crown((0, 0), 5.0, 31.8, 4, 12, 6, strip="plaster", w=.2) + swept(5.0, 35.6, 10, 12)
    ps += [tube([(np.cos(q) * 3.4, 51.5 + np.sin(q) * 3.4, 0) for q in np.linspace(-2.6, .9, 13)], np.sin(np.linspace(.02, np.pi - .02, 13)) * .62 + .03, 7, "glow", core="accent"), tube([(0, 45, 0), (0, 48.2, 0)], [.24, .12], 6, "accent", core="accent")]
    ps += arch_ring(2.2, .8, 4.6, 7.2, 7.8, 9.6, .6, 10, "accent") + [arch(2.2, .8, 4.6, 7.2, 7, 8.5, "glass", 10)] + [box(-3 - .4 * i, 3 + .4 * i, -.4, .8 - .3 * i, 9, 13.4 + .4 * i, "plaster", core="plaster") for i in range(2)] + [p for s in (-1, 1) for p in move(lantern(2.0), s * 4.2, 5.6, 11.2)]
    cuts = [lathe([(0, .92), (7.3, .92), (7.3, 12.8), (0, 13.4)], 20, "plaster", smooth=0), arch(1.9, .92, 4.4, 6.8, 6, 16, "plaster", 10)]
    room = [p for a in range(30, 360, 60) for p in (box(-1.3, 1.3, .9, 1.4, -.35, .35, "plaster", core="plaster").move(*polar(6.0, 0, a), yaw=a), lathe([(.3, .9, "accent"), (.1, 1.2), (.1, 2.6), (.4, 2.9), (0, 3.6)], 8, "glow", smooth=30, core="accent").move(*polar(4.6, 0, a + 30)))]
    near = [q for p in ps + body for q in (carve([p], cuts, "plaster") if p.closed else [p])]
    return TW.whole(up.clear(near) + up.ps + room, ps + body, {"Hall of the moon": up.way()}, [24, 56, 28], "house")


def falls():
    """Three basins, one over the other, with falling water; 18 x 14 m."""
    ps, water = [], []
    for x, y, z, r in ((0, 7.4, -4.6, 2.6), (-2.8, 4.4, -1.8, 3.0), (2.2, 2.2, .6, 3.6), (0, .5, 2.6, 5.4)):
        ps += [lathe([(r * .8, -1 if y > 1 else -.6, "big"), (r * .72, y * .5, "big"), (r * 1.02, y - .5, "plaster"), (r * 1.08, y + .15, "plaster"), (r * .94, y + .2, "plaster"), (r * .9, y - .2, "plaster"), (0, y - .2)], 14, "big", smooth=30, squash=(1.35 if y < 1 else 1, 1), jitter=.02, rng=pieces.rng).move(x, 0, z)]
        water.append(lathe([(0, y - .1), (r * .96 * (1.33 if y < 1 else 1), y), (0, y + .02)], 14, "plaster", smooth=40, squash=(1, 1 if y > 1 else .76)).move(x, 0, z))
    for (x0, y0, z0), (x1, y1, z1), w in (((-1.0, 7.5, -2.5), (-1.6, 4.4, -1.3), 1.6), ((-.4, 4.5, -.4), (.6, 2.2, .3), 1.8), ((1.6, 2.3, 3.6), (1.4, .5, 4.4), 2.4)):
        pts = [(x0 + (x1 - x0) * min(1, t * 1.6), y0 + .12 - (y0 - y1) * t * t, z0 + (z1 - z0) * min(1, t * 1.5)) for t in np.linspace(0, 1, 6)]
        water += [sheet([[(x + d * w / 2, y, z + .08 * np.cos(d * 6)) for d in (-1, -.4, .4, 1)] for x, y, z in pts], "plaster")]
    for q in water:
        q.tint = (.42, .78, .98)
        q.shade = 1.15
    ps += [rock((np.cos(a) * u(5.5, 8), .3, np.sin(a) * u(4, 6) - .5), u(1.0, 2.2), "big", pieces.rng) for a in np.arange(12) * .55] + [clump((np.cos(a) * u(4.5, 7.6), u(.3, 1.2), -4.6 + np.sin(a) * 1.6), u(.7, 1.4), rng=pieces.rng) for a in np.arange(9) * .7]
    ps += [p for s in (-1, 1) for p in vine([(s * 6.5, 0, -4), (s * 5, 5, -4.6), (s * 2.6, 9.4, -4.8), (0, 11.4, -4.6)], .32, 5, 7)] + move(lantern(1.8), 0, 11, -4.4)
    return dict(parts=ps + water, whole=True, **rest("decor", 1e6, [18, 12, 14], []))


def mushrooms():
    """Shining mushrooms with small blossoms between them."""
    ps, r = [], pieces.rng
    for i in range(9):
        x, _, z = polar(r.uniform(.2, 1.9), 0, i * 137)
        s = r.uniform(.25, .6) * (1.7 if i == 0 else 1)
        h = s * r.uniform(1.6, 2.6)
        ps += [tube([(x, -.1, z), (x + .1 * s, h * .6, z), (x, h, z)], [.2 * s, .13 * s, .15 * s], 5, "plaster", core="plaster"),
               lathe([(0, -.05 * s), (.8 * s, -.14 * s, "glow"), (.85 * s, 0, "accent"), (.5 * s, .38 * s, "accent"), (0, .5 * s)], 8, "glow", smooth=50, core="accent").move(x, h, z)]
    for i in range(12):
        x, _, z = polar(r.uniform(.6, 2.2), 0, i * 101)
        h = r.uniform(.3, .7)
        ps += [spike((x, -.05, z), (x, h, z), .03, "leaf", 3), lathe([(0, 0), (.16, .1), (0, .06)], 5, ("glow", "accent", "cloth")[i % 3], smooth=0).move(x, h, z)]
    return dict(parts=ps, **rest("decor", 1e6, [4, 1.8, 4], []))


def rune_stone():
    """Standing stone with a shining rune in a ring of small ones."""
    ps = [prism([(-.75, -.3), (.75, -.3), (.6, 2.6), (.1, 3.5), (-.5, 2.9)], -.28, .28, "z", "plaster", core="plaster")]
    for s in (-1, 1):
        ps += [beam(a, b, .1, .06, strip="glow") for a, b in (((0, .8, s * .3), (0, 2.7, s * .3)), ((0, 2.6, s * .3), (.38, 2.1, s * .3)), ((0, 2.0, s * .3), (.38, 1.5, s * .3)), ((0, 1.4, s * .3), (-.36, 1.0, s * .3)))]
    for a in range(30, 390, 60):
        ps += [box(-.22, .22, -.2, .5, -.18, .18, "plaster", (.7, .7), core="plaster").move(*polar(1.7, 0, a)), lathe([(0, -.1), (.1, 0), (0, .14)], 5, "glow", smooth=0).move(*polar(1.7, .62, a))]
    return dict(parts=ps, **rest("decor", 1e6, [3.8, 3.5, 3.8], []))
