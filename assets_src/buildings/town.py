"""What people live in and work at, for all three peoples, and the royal keep. Measures as in native/src/land/castle: B24 stands on 10 x 16 m, B25 on 16 x 12 m, B26 and B27 on 14 x 10 m, a field on 19 x 13 m."""
import numpy as np
import pieces
import towers as TW
from kit import *
from pieces import arch, arch_ring, banner, bone, by, flame, gable, house, pennant, skull, spire, u, under_roof, vine, window
from cities import claw, lancet, lantern, needle, rose, spike, swirl
from walls import rest, teeth
import cities
import decor as D

T = lambda: by("trim", "trim", "plaster")


def village(ps, size, tall):
    return dict(parts=ps, whole=True, **rest("house", 1e6, size, []))


def goods(x, y, z, n=4):
    ps = [box(x - .45, x + .45, y, y + .35, z - .35, z + .35, "log", core="wood")]
    return ps + [lathe([(0, .3), (.15, .42), (0, .58)], 5, pieces.rng.choice(["accent", "cloth", "leaf"]), smooth=60).move(x + u(-.3, .3), y, z + u(-.22, .22)) for _ in range(n)]


def barrel(x, z, y=0):
    return [lathe([(.34, 0), (.44, .5), (.34, 1.05), (0, 1.05)], 9, "wood", core="wood").move(x, y, z), lathe([(.43, .3), (.45, .38)], 9, "metal", core="metal").move(x, y, z)]


# --- streets, fields, small things ------------------------------------------------------------------------------------
def paving(half):
    def make():
        rng, n = pieces.rng, 4
        xs, zs = np.linspace(-4, 4, n + 1), [-half - .5, -half, -half * .5, 0, half * .5, half, half + .5]
        v = [(x, {0: -.12, 6: -.12, 1: .02, 5: .02}.get(j, .05), z + (rng.uniform(-.16, .16) if j in (1, 5) and 0 < i < n else 0)) for i, x in enumerate(xs) for j, z in enumerate(zs)]
        m = len(zs)
        f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n) for j in range(m - 1)]
        return dict(parts=[Part(v, f, "floor", closed=False, shade=1.12)], flat=True, whole=True, **rest("decor", 1e6, [8, .2, 2 * half], []))
    return make


def square():
    """Round place, 8 m in radius."""
    return dict(parts=[lathe([(8.6, -.12, "floor"), (8.0, .02, "floor"), (6.9, .05, "trim"), (6.5, .05, "floor"), (3.4, .05, "floor"), (1.7, .05, "accent"), (1.5, .05, "floor"), (0, .05)], 28, "floor", mode="flat", shade=1.12)], flat=True, whole=True, **rest("decor", 1e6, [16, .2, 16], []))


def field():
    ps, k = [], 7
    for i in range(k):
        z = -5.4 + 1.8 * i
        ps.append(prism([(z - .55, -.1), (z + .55, -.1), (z + .3, .16), (z - .3, .16)], -9, 9, "x", "core", core="core", shade=.62))
        for j in range(9):
            x = -8 + 2 * j + u(-.15, .15)
            if pieces.R == "H":  # wheat on one half, cabbages on the other
                if i < 4:
                    h = u(.95, 1.3)
                    ps.append(prism([(z - .3, .1), (z + .3, .1), (z + .5, h), (z + .1, h + .16), (z - .48, h * .96)], x - .97, x + .97, "x", "thatch", core="thatch"))
                else:
                    ps += [lathe([(.1, .1), (.42, .3), (.36, .52), (0, .62)], 6, "leaf", smooth=70, jitter=.1, rng=pieces.rng, core="leaf").move(x + d, 0, z) for d in (-.5, .5)]
            elif pieces.R == "N":  # bones and pale mushrooms ripen here
                if (i + j) % 3 == 0:
                    ps += [claw([(x, 0, z + s * .1), (x + .1, .8, z + s * .55), (x + .2, 1.5, z + s * .25)], .07, "accent", 4) for s in (-1, 1)]
                elif (i + j) % 3 == 1:
                    ps += [tube([(x, 0, z), (x + .08, .55, z)], [.09, .06], 5, "plaster"), lathe([(.32, .5), (.2, .75), (0, .82)], 6, "glow" if j % 4 == 0 else "accent", smooth=60).move(x + .08, 0, z)]
                else:
                    ps += move(skull(.55, False), x, .35, z, yaw=u(-40, 40))
            else:
                ps.append(clump((x, .4, z), u(.5, .75), rng=pieces.rng))
                ps += [lathe([(0, .75), (.13, .9), (0, 1.0)], 5, pieces.rng.choice(["accent", "cloth", "glass"]), smooth=60).move(x + u(-.4, .4), u(0, .1), z + u(-.3, .3)) for _ in range(2)]
    for x in np.linspace(-9.3, 9.3, 7):  # fence along the back
        ps.append(box(x - .09, x + .09, -.3, 1.1, -6.6, -6.42, T() if pieces.R == "N" else "log", core="log"))
    ps += [beam((-9.3, y, -6.5), (9.3, y, -6.5), .12, .07, "log") for y in (.5, .95)]
    if pieces.R != "E":  # scarecrow
        ps += [beam((3, 0, -1.8), (3, 2.3, -1.8), .1), beam((2.1, 1.7, -1.8), (3.9, 1.7, -1.8), .08), box(2.7, 3.3, 1.0, 1.8, -1.95, -1.65, "cloth", (.7, .8))] + (move(skull(.5, True), 3, 2.3, -1.75) if pieces.R == "N" else [lathe([(0, 2.1), (.2, 2.3), (0, 2.55)], 7, "thatch").move(3, 0, -1.8), lathe([(.42, 2.42), (.18, 2.5), (0, 2.85)], 8, "log").move(3, 0, -1.8)])
    return dict(parts=ps, whole=True, **rest("decor", 1e6, [19, 2.6, 13], []))


def well():
    r = 1.25
    ps = [lathe([(1.7, -.2, "big"), (1.65, .15, "trim"), (r, .15), (r * .97, .9, "trim"), (r * 1.1, .95), (r * 1.1, 1.12, "trim"), (.85, 1.12, "stone"), (.85, .35, "metal"), (0, .35)], 12, "stone", smooth=0)]
    if pieces.R == "E":
        ps += [tube([(s * 1.15, 1, 0), (s * 1.4, 2.4, 0), (s * .8, 3.4, 0), (0, 3.7, 0)], [.14, .11, .09, .07], 6, "plaster", core="plaster") for s in (-1, 1)] + move(lantern(.9), 0, 3.6, 0) + [clump((s * 1.2, 2.6, 0), .45, rng=pieces.rng) for s in (-1, 1)]
    else:
        ps += [beam((s * 1.12, .9, 0), (s * 1.12, 3.0, 0), .2, strip=by("log", "trim", "log")) for s in (-1, 1)] + [tube([(-1.3, 2.2, 0), (1.3, 2.2, 0)], .12, 7, "log")] + gable(-1.2, 1.2, .95, 2.9, 1.0, .3)
        ps += move(skull(.6), 0, 3.2, 1.0) if pieces.R == "N" else []
    return dict(parts=ps + [lathe([(.2, 1.12), (.26, 1.5)], 8, "wood", core="wood").move(1.0, 0, .55)], whole=True, **rest("decor", 1e6, [3.4, 4, 3.4], []))


def bench():
    ps = [box(-1.5, 1.5, .42, .54, -.28, .30, by("wood", "trim", "plaster"), core="wood")] + [box(s * 1.15 - .14, s * 1.15 + .14, -.1, .44, -.25, .25, by("stone", "trim", "log"), core="stone") for s in (-1, 1)]
    ps += [beam((-1.45, .85, -.36), (1.45, .85, -.36), .28, .07, by("wood", "metal", "plaster"))] + [beam((s * 1.1, .4, -.26), (s * 1.1, 1.05, -.42), .1, strip=by("wood", "metal", "log")) for s in (-1, 1)]
    ps += [claw([(s * 1.5, .5, -.3), (s * 1.75, .95, -.4), (s * 1.6, 1.5, -.45)], .07, "accent", 4) for s in (-1, 1)] if pieces.R == "N" else []
    return dict(parts=ps, whole=True, **rest("decor", 1e6, [3.2, 1.1, 1], []))


def yard():
    """Training yard: puppets, targets, racks with arms, a rail around it."""
    ps = [box(-12.6, 12.6, -.2, .04, -8.6, 8.6, "core", (.99, .985), shade=1.25)]
    for x0, z0, x1, z1 in ((-12.8, -8.8, 12.8, -8.8), (-12.8, -8.8, -12.8, 8.8), (12.8, -8.8, 12.8, 8.8)):
        n = 9 if x0 != x1 else 7
        ps += [box(x - .13, x + .13, -.2, 1.25, z - .13, z + .13, "log", core="log") for x, z in zip(np.linspace(x0, x1, n), np.linspace(z0, z1, n))] + [beam((x0, 1.0, z0), (x1, 1.0, z1), .14, strip="wood")]
    for i, x in enumerate((-10, -6, -2)):  # puppets
        ps += [tube([(x, 0, -5), (x, 1.9, -5)], .11, 6), beam((x - .7, 1.35, -5), (x + .7, 1.35, -5), .12), lathe([(.2, .75), (.32, 1.1), (.26, 1.5), (0, 1.6)], 7, "thatch").move(x, 0, -5)] + (move(skull(.5), x, 1.85, -5) if pieces.R == "N" else [lathe([(0, 1.6), (.19, 1.8), (0, 2.05)], 7, "cloth").move(x, 0, -5)])
    for x in (3, 7, 11):  # targets
        ps += [lathe([(.95, -.12, "thatch"), (.95, .12, "cloth"), (.62, .13, "accent"), (.3, .14, "glass"), (0, .14)], 14, "thatch", core="thatch").move(x, 1.3, -7.4, r=rot((1, 0, 0), 80)), beam((x - .6, 0, -7.6), (x, 2.4, -7.6), .12), beam((x + .6, 0, -7.6), (x, 2.4, -7.6), .12)]
    for x in (-11, 11):  # racks
        ps += [beam((x, 1.2, 1), (x, 1.2, 5), .12)] + [beam((x, 0, z), (x, 1.3, z), .14) for z in (1, 5)] + [tube([(x + .4, 0, z), (x - .05, 2.4, z), (x - .12, 2.75, z)], [.035, .035, .005], 4, "metal") for z in np.linspace(1.4, 4.6, 6)]
    return dict(parts=ps, whole=True, **rest("decor", 1e6, [26, 2.6, 18], []))


# --- houses for everybody ---------------------------------------------------------------------------------------------
def chapel():
    """Nave along z with a tower over its door."""
    H1, wall = by(7.0, 8.5, 6.5), "stone" if pieces.R != "E" else "plaster"
    ps = move([box(-6.4, 4.0, -.3, .5, -3.9, 3.9, "big", (.99, .98)), under_roof(3.5, .4, H1, by(4.6, 7.5, 5.5), -6.2, 3.6, wall)] + gable(-6.2, 3.6, 3.5, H1, by(4.6, 7.5, 5.5), .5), yaw=90)
    win = (lambda: lancet(1.2, 3.8)) if pieces.R == "N" else lambda: window(1.1, 3.4)
    for s in (-1, 1):
        for z in (-3.2, -.2, 2.8):
            ps += move(win(), s * 3.5, 2.0, z - .8, yaw=90 * s)
        for z in (-5.4, -2.5, .5):
            ps += [prism([(3.4, -.2), (4.7, -.2), (4.5, 2.6), (4.0, 3.2), (3.9, 5.2), (3.4, 6.0)], -.32, .32, "z", T() if pieces.R == "E" else "stone", core="stone").move(yaw=0 if s > 0 else 180, z=z)]
    ps += [lathe([(2.2, 0, "stone"), (2.2, H1 - 1, "trim"), (2.5, H1 - .6, "roof"), (0, H1 + 2.4)], 7, wall, smooth=0).move(0, 0, -6.0)]
    t = 5.2
    ps += [box(-2.3, 2.3, -.3, 1.0, t - 2.4, t + 2.5, "big", (.96, .96)), box(-2.0, 2.0, .9, 13.5, t - 2.0, t + 2.0, wall), box(-2.25, 2.25, 8.6, 9.0, t - 2.25, t + 2.25, T(), core="trim"), box(-2.4, 2.4, 13.3, 13.9, t - 2.4, t + 2.4, T(), core="trim")]
    ps += [p for a in (0, 90, 180, 270) for p in move(win(), *(np.array([0, 9.6, t]) + polar(2.0, 0, a)), yaw=a)] + [p.move(0, 0, t) for p in pieces.hip(2.1, 13.9, by(9, 13, 10), .3)]
    ps += move(arch_ring(.95, 0, 2.3, 3.5, 0, .35, .3, 8) + [arch(.95, 0, 2.3, 3.5, -.1, .12, "wood", 8)], 0, .3, t + 2.0) + [box(-1.6, 1.6, -.1, .3, t + 2, t + 3.0, T(), core="trim")]
    ps += rose(0, 6.3, t + 2.0, 1.2) if pieces.R != "E" else move([swirl((0, 0), 1.1, -np.pi / 2, 1.3, .14, sign=s, strip="accent") for s in (-1, 1)], 0, 6.2, t + 2.1)
    ps += [p for s in (-1, 1) for p in move(lantern(.9), s * 1.7, 3.6, t + 2.3)]
    return village(ps, [10, 26, 16], 26)


def tavern():
    big = house(5.6, 3.9, 6.4, 4.0, "roof", upper=3.4)
    side = move(house(3.2, 2.7, 3.2, 3.0, "roof"), 3.9, 0, 2.0, yaw=90)
    ps = move(big, -1.2, 0, -1.0) + side
    ps += [p for i, (x, z) in enumerate(((-6.6, 4.4), (-5.7, 4.7), (-6.2, 3.7), (1.4, 5.2))) for p in barrel(x, z)] + barrel(-6.15, 4.3, 1.05)
    for x in (-4.0, -1.0):  # tables in front
        ps += [box(x - .95, x + .95, .72, .82, 4.0, 4.9, "wood", core="wood"), box(x - .1, x + .1, 0, .75, 4.3, 4.6, "log", core="log")] + [box(x - .9, x + .9, .4, .48, z - .16, z + .16, "wood", core="wood") for z in (3.65, 5.25)] + [lathe([(.09, .82), (.09, 1.04), (0, 1.04)], 6, "accent").move(x + d, 0, 4.4) for d in (-.5, .3)]
    ps += [beam((-2.9, 5.2, 3.3), (-2.9, 5.2, 5.4), .14)] + [lathe([(.3, 0), (.42, .5), (.3, 1.0), (0, 1.0)], 8, "wood", core="wood").move(-2.9, 3.9, 5.0)] + move(lantern(.8), -4.6, 4.4, 3.8) if pieces.R != "N" else move(skull(1.2), -2.9, 4.9, 3.8)
    return village(ps, [16, 11, 12], 11)


def workshop():
    ps = move(house(3.0, 3.6, 3.4, 3.2, by("thatch", "roof", "roof")), -3.4, 0, -.4)
    post = by("log", "trim", "plaster")
    ps += [beam((x, 0, z), (x, 3.3, z), .26, strip=post) for x in (.6, 6.2) for z in (-3.4, 3.4)] + [beam((.4, 3.2, z), (6.4, 3.2, z), .24) for z in (-3.4, 3.4)] + move(gable(.4, 6.4, 3.7, 3.3, 2.4, .4), 0, 0, 0)
    ps += [box(2.2, 5.0, 0, 1.1, -3.0, -1.4, "big"), box(2.5, 4.7, 1.0, 1.25, -2.8, -1.6, "glow"), box(2.4, 4.8, 2.6, 3.6, -3.1, -1.4, "stone", (.35, .5)), box(3.1, 4.1, 3.4, 7.2, -2.7, -1.8, "stone", (.9, .9))]
    ps += [box(3.2, 3.9, 0, .6, .4, .9, "log", core="log"), box(2.9, 4.2, .6, .95, .42, .88, "metal", (1.1, 1)), lathe([(0, 0), (.95, .02), (.95, .3), (0, .32)], 14, "stone").move(5.6, 1.2, 1.8, r=rot((0, 0, 1), 90))] + barrel(1.2, 2.9)
    ps += [tube([(-6.6 + .1 * j, .25 + .42 * i, -3.0 + .5 * j + .25 * i), (-6.6 + .1 * j, .25 + .42 * i, 3.0)], .22, 7) for i in range(2) for j in range(1)]
    return village(ps, [14, 7.5, 10], 7)


def hall():
    """Market hall: an arcade under a great roof with a turret."""
    y, post = 4.2, "stone" if pieces.R != "E" else "plaster"
    ps = [box(-6.8, 6.8, -.2, .3, -4.8, 4.8, "floor")]
    for z in (-4.3, 4.3):
        for x in np.linspace(-6.2, 6.2, 5):
            ps += [lathe([(.42, .2, "trim"), (.3, .6), (.28, 2.6), (.46, 3.0, "trim")], 8, post, smooth=30).move(x, 0, z)]
        front = box(-6.6, 6.6, 2.9, y + .3, z - .26, z + .26, "stone")
        ps += carve([front], [arch(1.3, 1, 2.7, 4.1, z - 1, z + 1, n=8).move(x) for x in (-4.65, -1.55, 1.55, 4.65)], "stone")
    ps += [under_roof(4.5, y + .2, y + .35, 4.2, -6.5, 6.5, by("plaster", "stone", "plaster"))] + gable(-6.5, 6.5, 4.6, y + .3, 4.2, .6)
    ps += [q for x in (-4.6, -1.5, 1.6, 4.7) for z in (-3, 2.8) for q in [box(x - 1.0, x + 1.0, .3, 1.1, z - .5, z + .5, "wood", core="wood")] + goods(x - .45, 1.1, z) + goods(x + .5, 1.1, z)]
    ps += [lathe([(1.0, y + 3.2), (1.0, y + 6.0), (1.25, y + 6.2, "trim")], 6, post, smooth=0)] + spire(1.3, y + 6.2, 4.5, 6) + [p for a in (0, 180) for p in move(window(.8, 1.3), *polar(.9, y + 4.6, a), yaw=a)] + move(banner(1.6, 2.6), 0, y + 3.0, 4.75)
    return village(ps, [14, 15, 10], 15)


# --- the royal keep ---------------------------------------------------------------------------------------------------
def round_tower(r, y0, y1, h, segs=14, wins=(), foot=1.0, high=False):
    # high: an open platform under the roof
    """White tower: spreading foot, bands, a corbelled head with battlements and a warm roof."""
    ps = [lathe([(r * 1.18 * foot, y0, "big"), (r * 1.06, y0 + 3.5, "trim"), (r, y0 + 4), (r, (y0 + y1) / 2, "trim"), (r * 1.03, (y0 + y1) / 2 + .5), (r * .97, y1 - 4), (r * .97, y1 - 2.2, "trim"), (r * 1.24, y1 - .8), (r * 1.24, y1 + 1.0, "trim"), (0, y1 + 1.0)], segs, "stone")]
    ps += D.corbels(r * .97, y1 - 1.0, int(r * 5), .13 * r + .25)
    n = max(8, int(r * 3.2))
    ps += [p for i in range(n) for p in move([box(-.5, .5, 0, 1.2, -.3, .3, "stone"), box(-.58, .58, 1.2, 1.5, -.38, .38, "trim", core="trim")], *polar(r * 1.17, y1 + .95, 360 * i / n), yaw=360 * i / n)]
    if high:
        ps += TW.crown((0, 0), r * 1.24, y1 + 1, 4, segs, 6, w=.26) + spire(r * 1.1, y1 + 5, h, segs)
    else:
        ps += [lathe([(r * .86, y1 + .9), (r * .86, y1 + 4.2, "trim"), (r * .96, y1 + 4.8), (0, y1 + 4.8)], segs, "stone")] + spire(r * .92, y1 + 4.8, h, segs)
    for y in wins:
        ps += [p for a in (0, 90, 180, 270) for p in move(window(min(1.5, r * .34), min(3.6, r * .8)), *polar(r * .98, y, a), yaw=a)]
    return ps + [p for a in (() if high else (0, 90, 180, 270)) for p in move(window(r * .22, r * .45), *polar(r * .84, y1 + 1.8, a), yaw=a)]


def great_hall(x0, x1, z0, z1, y0, y1, h, bays=4):
    """Hall along x with tall windows between buttresses."""
    c, d = (z0 + z1) / 2, (z1 - z0) / 2
    ps = move([under_roof(d, y0, y1, h, x0, x1, "stone")] + gable(x0, x1, d, y1, h, .8), 0, 0, c) + [box(x0 - .3, x1 + .3, y1 - .9, y1 - .3, z0 - .4, z1 + .4, "trim", core="trim")]
    for s, z in ((1, z1), (-1, z0)):
        w = (x1 - x0) / bays
        for i in range(bays + 1):
            x = x0 + w * i
            ps += move([prism([(0, y0), (2.2, y0), (2.0, y0 + (y1 - y0) * .5), (1.3, y0 + (y1 - y0) * .56), (1.1, y1 - 2), (0, y1 - .5)], -.55, .55, "x", ["big", "stone", "trim", "stone", "trim", "stone"], "stone"), lathe([(.75, y1 - 1.8), (.6, y1 + 1.2, "trim"), (.8, y1 + 1.4, "roof"), (0, y1 + 4.6)], 4, "stone", smooth=0).move(0, 0, .75)], x, 0, z, yaw=0 if s > 0 else 180)
        for i in range(bays):
            ps += move(window(w * .42, (y1 - y0) * .62), x0 + w * (i + .5), y0 + (y1 - y0) * .2, z, yaw=0 if s > 0 else 180)
            ps += move(D.lucarne(1.8, 2.2, 2.0), x0 + w * (i + .5), y1 + h * .1, c + s * (d - .3), yaw=0 if s > 0 else 180)
    return ps


def royal_keep():
    """White keep, 110 m high, on 44 x 38 m: halls step up towards the great tower behind them."""
    far, rooms, free, ways = [], [], [], {}
    ps = [prism([(-20.5, -.5), (20.5, -.5), (19.0, 7), (-19.0, 7)], -17.5, 16.0, "z", ["big", "big", "trim", "big"], "big")]
    ps += [prism([(16, -.5), (19, -.5), (17.6, 5), (16, 7)], x - 1.1, x + 1.1, "x", ["big", "big", "trim", "big"], "big") for x in (-15, -9.5, 9.5, 15)]
    ps += great_hall(-17, 17, -1, 14.5, 6.8, 26, 13, 5) + great_hall(-13, 13, -16.5, -2, 6.8, 40, 12, 4)
    # Front: porch, rose, king's balcony
    ps += [box(-6.2, 6.2, -.5, 30, 13.5, 17.6, "stone"), prism([(-6.8, 30), (6.8, 30), (0, 42)], 13.2, 18.0, "z", ["trim", "roof", "roof"], "stone", core="wood")]
    ps += [q for i in range(3) for q in arch_ring(2.6 + .5 * i, 0, 5.4, 8.4 + .5 * i, 17.3, 18.9 - .4 * i, .52, 12, ("trim", "accent", "trim")[i])] + [arch(2.6, 0, 5.4, 8.4, 17.4, 17.75, "wood", 12)] + [box(-.12, .12, 0, 8, 17.7, 17.85, "metal")] + [box(-2.5, 2.5, y - .15, y + .15, 17.7, 17.88, "metal") for y in (1.4, 3.6, 5.8)]
    ps += [box(-4.6 - .8 * i, 4.6 + .8 * i, -.3, .9 - .3 * i, 17.5, 19.0 + .45 * i, "floor", core="floor") for i in range(3)] + rose(0, 21, 17.6, 3.4) + [box(-3.6, 3.6, 11.6, 12.1, 17.4, 20.2, "trim", core="trim")] + [lathe([(.16, 12.1), (.24, 12.5), (.14, 13.0)], 6, "trim", core="trim").move(x, 0, 19.95) for x in np.linspace(-3.4, 3.4, 9)] + [box(-3.6, 3.6, 13.0, 13.25, 19.8, 20.15, "trim", core="trim")] + move(window(1.8, 3.6), 0, 12.2, 17.6)
    ps += [p for s in (-1, 1) for p in move(banner(2.6, 13), s * 4.6, 27, 17.7) + move(D.figure("angel"), s * 5.0, 9.6, 18.3, s=1.7) + [box(s * 5 - .8, s * 5 + .8, 9, 9.6, 17.4, 19.2, "trim", core="trim")]]
    # Towers on the corners, each of its own height
    for x, z, r, top, h, w in ((-18.4, 13.6, 4.2, 36, 17, (12, 25)), (18.4, 13.6, 4.2, 40, 18, (14, 28)), (-16.6, -13.6, 4.8, 54, 21, (14, 30, 44)), (16.6, -13.6, 4.4, 62, 20, (16, 34, 50))):
        q = move(round_tower(r, -.5, top, h, 14, w, 1.0, True), x, 0, z)
        d = 0 if z > 0 else 90 * np.sign(x)
        k = TW.Shaft((x, z), r * .68, .3, d, r * 1.2, w=1.4).stop(top * .5, d + 180).top(top + 1.0, r * 1.24, None, r).newel()
        ps, far, rooms, free = ps + k.clear(q[1:]), far + q, rooms + k.hollow(q[:1]) + k.ps, free + k.cutters()
        ways[f"Tower of the keep {len(ways) + 1}"] = k.way()
    # The great tower: square, buttressed, eight-sided above, a crown of turrets
    ps += [box(-7.6, 7.6, 6, 70, -15.4, -.2, "stone", (.94, .94))] + [box(-8.0 + .3 * i, 8.0 - .3 * i, y, y + .8, -15.8 + .3 * i, .2 - .3 * i, "trim", core="trim") for i, y in enumerate((42, 55, 69.4))]
    ps += [p for a in range(4) for s in (-1, 1) for p in move([prism([(7.2, 36), (9.0, 36), (8.6, 52), (8.0, 54), (7.8, 66), (7.0, 69)], s * 6.4 - .7, s * 6.4 + .7, "x", ["stone", "stone", "trim", "stone", "trim", "stone"], "stone")], 0, 0, -7.8, yaw=90 * a)]
    ps += [p for a in range(4) for x in (-3, 0, 3) for y, k in ((44, 8.0), (57, 9.4)) for p in move(move(window(1.7, k), x, y, 7.35 if y < 50 else 7.2), 0, 0, -7.8, yaw=90 * a)]
    ps += [p for a in range(4) for p in move(move(banner(3.4, 12), 0, 43, 7.7), 0, 0, -7.8, yaw=90 * a) if a != 2]
    ps += [p for x in (-6.6, 6.6) for z in (-14.4, -1.2) for p in move(round_tower(2.0, 60, 76, 11, 10, (70,), .5), x, 0, z)]
    ps += [lathe([(6.2, 70), (5.6, 86, "trim"), (6.8, 88), (6.8, 89.4, "trim"), (0, 89.4)], 8, "stone", smooth=0).move(0, 0, -7.8)] + move(D.corbels(5.6, 87.8, 24, .9), 0, 0, -7.8) + [p for a in range(0, 360, 45) for p in move(window(2.0, 9), *(np.array([0, 73, -7.8]) + polar(5.6, 0, a)), yaw=a)]
    ps += [tube([(x * .95, 76, -7.8 + z * .95), (x * .8, 82, -7.8 + z * .8), (x * .5, 85.5, -7.8 + z * .5)], [.7, .6, .5], 5, "trim", smooth=0, core="trim") for x in (-6.4, 6.4) for z in (-6.4, 6.4)]
    ps += [p for i in range(12) for p in move([box(-.6, .6, 0, 1.5, -.3, .3, "trim", core="trim")], *(np.array([0, 89.3, -7.8]) + polar(6.4, 0, 30 * i)), yaw=30 * i)] + move(spire(6.2, 93.4, 24, 8), 0, 0, -7.8) + TW.crown((0, -7.8), 6.8, 89.4, 4, 8, 8, w=.3)
    # Inside: hall, and the stairs of the great tower from the hall to its top
    s = TW.Shaft((0, -7.8), 4.3, .9, 0, 8.8, 1.6, w=2.2)
    s.pts[0][2] += .6
    for y in (15, 29, 43, 57, 71):
        s.stop(y)
    s.top(89.4, 6.7, None, 0).newel()
    cuts = [box(-15.6, 15.6, .9, 24.6, 1.2, 13.0, "stone"), arch(2.4, .9, 5.2, 8.0, 12, 30, "stone", 12), *s.cutters(), *free]
    near = [q for p in ps for q in (carve([p], cuts, "stone") if p.closed else [p])]
    from rooms import pillar
    rooms += [p for x in (-10.5, -5, 5, 10.5) for p in pillar(x, 7.1, .9, 24.8, .55)] + [box(-1.2, 1.2, .88, .96, 1.6, 13, "cloth", core="cloth")]
    for k in (-1, 1):
        rooms += [box(k * 8 - 4, k * 8 + 4, 1.65, 1.8, 3.2, 4.5, "wood", core="wood")] + [box(k * 8 + x - .15, k * 8 + x + .15, .9, 1.7, 3.4, 4.3, "wood", core="wood") for x in (-3, 3)] + [box(k * 8 - 4, k * 8 + 4, 1.3, 1.4, z, z + .4, "wood", core="wood") for z in (2.3, 5.0)]
        rooms += move(banner(2.4, 10), k * 6, 20, 1.3) + [lathe([(0, 0), (.09, .16), (0, .4)], 5, "glow", smooth=0).move(k * 8 + x, 1.8, 3.9) for x in (-2, 0, 2)]
    ways["Royal keep"] = [[0, .6, 19.6], [0, .9, 16.5], [0, .9, 12], [0, .9, 6]] + s.way()
    return TW.whole(near + rooms + s.ps, ps + far, ways, [44, 118, 38], "keep")


# --- bridges ----------------------------------------------------------------------------------------------------------
def span(drop):
    """Stone bridge of 16 m; its deck lies at y = 0 and sinks by `drop` towards +x."""
    def make():
        n = 16
        xs = np.linspace(-8, 8, n + 1)
        under = [(x, -5.2 + 4.0 * np.sqrt(max(0, 1 - (x / 7.4) ** 2))) for x in xs]
        ps = [prism([(-8, 0), (8, 0)] + under[::-1], -2.7, 2.7, "z", ["floor"] + ["stone"] * (n + 2), "stone")]
        ps[0] = Part(*(lambda v: (v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)] + [(2 * (n + 1) + i, 3 * (n + 1) + i, 3 * (n + 1) + i + 1, 2 * (n + 1) + i + 1) for i in range(n)] + [(i, 2 * (n + 1) + i, 2 * (n + 1) + i + 1, i + 1) for i in range(n)] + [(n + 1 + i, n + 2 + i, 3 * (n + 1) + i + 1, 3 * (n + 1) + i) for i in range(n)]))(
            [(x, 0, -2.7) for x in xs] + [(x, y, -2.7) for x, y in under] + [(x, 0, 2.7) for x in xs] + [(x, y, 2.7) for x, y in under]), ["stone"] * (2 * n) + ["floor"] * n + ["core"] * n, closed=False)
        for s in (-1, 1):
            a, b = sorted((s * 2.45, s * 2.95))
            ps += [box(x, x + 4, -.5, 1.0, a, b, "stone") for x in (-8, -4, 0, 4)] + [box(x, x + 4, 1.0, 1.2, a - .1, b + .1, "trim", core="trim") for x in (-8, -4, 0, 4)] + [box(x, x + 4, -.75, -.35, *sorted((s * 2.7, s * 3.05)), "trim", core="trim") for x in (-8, -4, 0, 4)]
            ps += [box(x - .4, x + .4, -.8, 1.55, a - .15, b + .15, "trim", core="trim") for x in (-7.6, 0, 7.6)] + [lathe([(.34, 1.55), (.42, 1.9), (0, 2.5)], 6, "accent", smooth=0).move(0, 0, s * 2.7)]
        for p in ps:
            p.v = p.v - np.c_[np.zeros(len(p.v)), (p.v[:, 0] + 8) / 16 * drop, np.zeros(len(p.v))]
        return dict(parts=ps, flat=True, whole=True, **rest("bridge", 1e6, [16, 7, 6], []))
    return make


def pier():
    """Carries a bridge; 10 m high, stretched to need. x runs across the bridge."""
    ps = [box(-3.2, 3.2, -.6, .6, -2.1, 2.1, "big", (.95, .93)), box(-2.8, 2.8, .5, 9.4, -1.6, 1.6, "stone", (.96, .9)), box(-3.0, 3.0, 9.2, 10, -1.9, 1.9, "trim", core="trim"), box(-3.0, 3.0, 5.0, 5.3, -1.75, 1.75, "trim", core="trim")]
    return dict(parts=ps + [p for s in (-1, 1) for p in move(arch_ring(1.2, 1, 6.6, 8.4, -.1, .25, .3, 8) + [arch(1.2, 1, 6.6, 8.4, -.1, .06, "core", 8, shade=.6)], 0, 0, s * 1.5, yaw=0 if s > 0 else 180)], whole=True, **rest("bridge", 1e6, [6, 10, 4], []))


def crossing():
    """Tower whose open top joins four bridges; the ground lies 18 m below."""
    ps = [lathe([(5.4, -18.5, "big"), (4.4, -16.5, "trim"), (4.1, -16), (4.0, -4.5), (4.3, -3.4, "trim"), (5.9, -1.2, "trim"), (5.9, 0, "floor"), (0, 0)], 8, "stone", phase=np.pi / 8, smooth=0)] + D.corbels(4.2, -1.0, 16, 1.0)
    for a in (45, 135, 225, 315):
        ps += move([box(-1.6, 1.6, 0, 1.0, -.3, .3, "stone"), box(-1.7, 1.7, 1.0, 1.2, -.4, .4, "trim", core="trim")], *polar(5.1, 0, a), yaw=a) + move(D.lantern_post()["parts"], *polar(4.6, 0, a), yaw=a, s=.8)
    return dict(parts=ps + [p for y in (-14, -9) for a in range(0, 360, 90) for p in move(window(1.1, 2.6), *polar(3.75, y, a), yaw=a)], flat=True, whole=True, **rest("bridge", 1e6, [12, 21, 12], []))


def wall_open():
    """Wall of a terrace with an opening in its battlements, 6 m wide, for a bridge."""
    from walls import BREAST, body, brackets
    ps = [p for p in [body(-4, 4, -12)]]
    keep = ps[0]
    keep.v = np.where((np.abs(keep.v[:, 1:2] - BREAST) < .01) & (keep.v[:, 2:3] > 3), np.c_[keep.v[:, 0], np.full(len(keep.v), 15.02), keep.v[:, 2]], keep.v)
    ps += [box(s * 3.55 - .5, s * 3.55 + .5, 14.4, 18.0, 3.0, 4.6, "stone") for s in (-1, 1)] + [box(s * 3.55 - .62, s * 3.55 + .62, 18.0, 18.35, 2.9, 4.7, "trim", core="trim") for s in (-1, 1)] + brackets(-4, 4) + [lathe([(.4, 0), (.5, .5), (0, 1.2)], 6, "accent", smooth=0).move(s * 3.55, 18.35, 3.8) for s in (-1, 1)]
    return dict(parts=ps, whole=True, **rest("wall", 1e6, [8, 18, 12], []))


# --- clutter ----------------------------------------------------------------------------------------------------------
def cart():
    ps = [box(-1.3, 1.3, .75, .9, -.7, .7, "wood", core="wood")] + [box(-1.3, 1.3, .9, 1.35, z - .05, z + .05, "wood", core="wood") for z in (-.7, .7)] + [beam((1.2, .8, z), (2.5, .35, z), .1, strip="log") for z in (-.45, .45)]
    ps += [lathe([(.62, -.06), (.62, .06), (0, .06)], 12, "log", core="log").move(-.2, .62, s * .82, r=rot((1, 0, 0), 90)) for s in (-1, 1)]
    return dict(parts=ps + ([lathe([(1.0, 0), (.9, .5), (0, 1.0)], 7, "thatch", smooth=60, jitter=.08, rng=pieces.rng, squash=(1, .62)).move(-.1, .9, 0)] if pieces.R != "N" else move(skull(.6), 0, 1.2, 0) + move(skull(.5), -.7, 1.15, .1)), whole=True, **rest("decor", 1e6, [3.8, 2, 2], []))


def stack():
    ps = [box(-1.1, -.1, 0, .95, -1.0, 0, "wood", core="wood"), box(0, .95, 0, .8, -.95, -.1, "log", core="wood"), box(-.7, .2, .95, 1.7, -.9, -.1, "log", core="wood")] + barrel(.65, .55) + barrel(-.3, .7)
    return dict(parts=ps + [lathe([(.36, 0), (.42, .35), (.2, .7), (0, .75)], 7, "cloth", smooth=60, jitter=.06, rng=pieces.rng).move(-1.0, 0, .75)], whole=True, **rest("decor", 1e6, [2.4, 1.8, 2.2], []))


def lane_arch():
    """Room on an arch over a lane, 7.4 m clear; the lane runs along z."""
    ps = carve([box(-5.6, 5.6, -.3, 6.4, -1.5, 1.5, "stone")], [arch(3.7, -1, 2.6, 5.4, -3, 3, n=10)], "stone") + [p for s in (0, 180) for p in move(arch_ring(3.7, -.2, 2.6, 5.4, 1.4, 1.72, .5, 10, T()), yaw=s)]
    ps += [under_roof(1.6, 6.3, 8.8, 2.4, -5.2, 5.2, by("plaster", "stone", "plaster"))] + gable(-5.2, 5.2, 1.6, 8.8, 2.4, .5) + [beam((x, 6.3, s * 1.62), (x, 8.8, s * 1.62), .2, .1) for x in (-5, -2.5, 0, 2.5, 5) for s in (-1, 1)]
    return dict(parts=ps + [p for s in (0, 180) for x in (-3.7, -1.2, 1.3, 3.8) for p in move(move(window(.9, 1.3), x, 7.0, 1.6), yaw=s)], whole=True, **rest("house", 1e6, [11.2, 11, 3.4], []))


def plot():
    """Kitchen garden behind a low hedge."""
    ps = [box(*q, "leaf", (.94, .8), core="leaf") for q in ((-2.5, 2.5, -.1, .75, -2.5, -2.0), (-2.5, -2.0, -.1, .75, -2, 2.5), (2.0, 2.5, -.1, .75, -2, 2.5))]
    ps += [box(-1.7, 1.7, -.1, .16, z - .3, z + .3, "core", shade=.6) for z in (-1.2, 0, 1.2)]
    return dict(parts=ps + [lathe([(.1, .1), (.34, .3), (.28, .5), (0, .6)], 5, pieces.rng.choice(["leaf", "leaf", "accent", "cloth"]), smooth=70, jitter=.1, rng=pieces.rng, core="leaf").move(x, 0, z) for z in (-1.2, 0, 1.2) for x in (-1.3, -.45, .45, 1.3)], whole=True, **rest("decor", 1e6, [5, .8, 5], []))
