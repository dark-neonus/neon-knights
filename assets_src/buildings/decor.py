"""Things that stand between the houses: fountains, statues, gardens, lanterns, stalls, cypresses and fences. One set per race; none of them can be broken.
Also the small ornaments that roofs, towers and houses share."""
import numpy as np
import pieces
from kit import *
from pieces import arch, arch_ring, banner, by, flame, move, spire, u, vine, window


def rest(parts, kind, size, **k):
    return dict(parts=parts, whole=True, kind=kind, hp=1e6, size=size, walk=[], **k)


def clump_at(p, r):
    return clump(p, r, rng=pieces.rng)


# --- ornaments ------------------------------------------------------------------------------------------------------------
def finial(y, s=1.0):
    """Gilded knob for the top of a roof."""
    return lathe([(.10 * s, y - .5 * s), (.22 * s, y - .35 * s), (.08 * s, y - .1 * s), (.26 * s, y + .15 * s), (.07 * s, y + .45 * s), (0, y + 1.3 * s)], 6, "accent", core="accent", smooth=30)


def lucarne(w, h, d=1.2):
    """Small gabled window that looks out of a steep roof; origin at the bottom middle of its face."""
    k, steep = w / 2, by(1.25, 1.9, 1.5)
    ps = [box(-k, k, -.4, h, -d, 0, by("stone", "stone", "wood")), prism([(-k - .16, h - .06), (k + .16, h - .06), (0, h + w * steep)], -d - w * .5, .16, "z", by("roof", "roof", "roof"), by("trim", "trim", "wood"), core="wood")]
    return ps + [arch(k * .55, h * .12, h * .6, h * .98, -.1, .07, "glass", 6)] + [lathe([(.06, h + w * steep - .1), (.1, h + w * steep + .1), (0, h + w * steep + .55)], 4, "accent", core="accent", smooth=0).move(0, 0, .08)]


def crown_of_gables(r, y, n=4, w=1.0, h=1.1, phase=45):
    return [p for i in range(n) for p in move(lucarne(w, h, .9), *polar(r, y, phase + 360 / n * i), yaw=phase + 360 / n * i)]


def corbels(r, y, n, s=.35):
    """Row of brackets under a parapet."""
    return [prism([(-.05, -s * 1.6), (s * .35, -s * 1.3), (s, -.05), (s, .1), (-.05, .1)], -s * .32, s * .32, "x", "trim", core="trim").move(*polar(r, y, 360 / n * i), yaw=360 / n * i) for i in range(n)]


def flower_box(w=.9):
    ps = [box(-w / 2, w / 2, -.38, -.14, .1, .42, "wood", core="wood")]
    for i in range(4):
        x = (i - 1.5) * w / 4
        ps.append(lathe([(0, -.2), (.16, -.08), (.12, .08), (0, .14)], 5, ("leaf", "cloth", "leaf", "accent")[i], smooth=0, core="leaf").move(x, 0, .27))
    return ps


def blooms(n, rx, rz, y=.35, s=1.0):
    """Flowers scattered over a bed."""
    out = []
    for i in range(n):
        a, k = u(0, 360), np.sqrt(u(0, 1))
        x, z, h = np.sin(np.radians(a)) * rx * k, np.cos(np.radians(a)) * rz * k, u(.18, .42) * s
        out += [lathe([(0, y - .1), (.05 * s, y + h * .5), (0, y + h)], 3, "leaf", smooth=0).move(x, 0, z), lathe([(0, y + h - .05), (.13 * s, y + h + .05), (0, y + h + .13)], 5, ("cloth", "accent", "plaster")[i % 3], smooth=0).move(x, 0, z)]
    return out


# --- figures --------------------------------------------------------------------------------------------------------------
def figure(kind="knight", strip="trim"):
    """Statue of 2.6 m, its feet at the origin."""
    fold = lathe([(.62, 0), (.58, .15), (.40, .9), (.31, 1.35), (.40, 1.75), (.36, 1.98), (.14, 2.08), (.12, 2.2)], 9, strip, smooth=50, core=strip)
    ps = [fold, lathe([(0, 2.12), (.15, 2.2), (.18, 2.36), (.13, 2.52), (0, 2.58)], 8, strip, smooth=60, core=strip)]
    arm = lambda s, *p: tube([(s * .36, 1.88, 0), *[(s * a, b, c) for a, b, c in p]], [.13, .11, .08][:len(p) + 1], 6, strip, core=strip)
    if kind == "knight":
        ps += [arm(1, (.42, 1.45, .2), (.08, 1.3, .42)), arm(-1, (.42, 1.45, .2), (.08, 1.35, .42)), box(-.05, .05, .1, 1.35, .40, .46, strip, core=strip), box(-.26, .26, 1.22, 1.31, .38, .48, strip, core=strip), tube([(0, 1.3, .43), (0, 1.62, .43)], .035, 4, strip, core=strip)]
        ps += [lathe([(.2, 2.42), (.22, 2.6), (.17, 2.6)], 6, "accent", smooth=0, core="accent"), prism([(-.42, .5), (0, .0), (.42, .5), (.38, 1.15), (-.38, 1.15)], -.5, -.42, "z", strip, core=strip)]
    elif kind == "angel":
        ps += [arm(1, (.4, 1.5, .25), (.12, 1.55, .5)), arm(-1, (.4, 1.5, .25), (.12, 1.55, .5))]
        for s in (-1, 1):
            ps.append(prism([(s * .12, 1.3), (s * .5, .55), (s * .75, 1.1), (s * 1.05, 1.7), (s * 1.15, 2.5), (s * .95, 3.05), (s * .55, 2.45)][::s], -.42, -.28, "z", strip, core=strip))
    elif kind == "reaper":
        ps[1] = lathe([(.24, 2.0), (.27, 2.25), (.2, 2.5), (0, 2.75)], 7, strip, smooth=40, core=strip)
        ps += [lathe([(0, 2.15), (.13, 2.26), (0, 2.38)], 5, "glow", smooth=0).move(0, 0, .17), arm(1, (.5, 1.6, .3), (.55, 1.7, .5)), arm(-1, (.35, 1.4, .3), (.5, 1.2, .5))]
        ps += [tube([(.5, -.1, .55), (.56, 3.2, .5)], .045, 5, strip, core=strip), prism([(.6, 3.2), (.1, 3.25), (-.75, 2.75), (.05, 3.02), (.6, 3.0)], .46, .53, "z", "metal", core="metal")]
    else:  # elf lady holding up a light
        ps += [arm(1, (.42, 2.2, .25), (.2, 2.75, .35)), arm(-1, (.42, 2.2, .25), (.2, 2.75, .35)), lathe([(.05, 2.75), (.3, 2.95), (.26, 2.98), (0, 2.9)], 8, "accent", core="accent").move(0, 0, .35), lathe([(0, 2.92), (.2, 3.1), (0, 3.42)], 6, "glow", smooth=0).move(0, 0, .35)]
        ps += [tube([(s * .13, 2.45, 0), (s * .3, 2.75, -.05), (s * .26, 3.05, -.05), (s * .45, 3.25, -.05)], [.045, .035, .025, .01], 4, strip, core=strip) for s in (-1, 1)]
    return ps


def plinth(w, h):
    return [box(-w * 1.3, w * 1.3, -.4, .22, -w * 1.3, w * 1.3, "big", core="big"), box(-w, w, .2, h - .15, -w, w, "stone", (.94, .94)), box(-w * 1.1, w * 1.1, h - .2, h, -w * 1.1, w * 1.1, "trim", core="trim")]


# --- pieces ---------------------------------------------------------------------------------------------------------------
def basin(r, segs, h=.75):
    return lathe([(r + .25, -.4, "big"), (r + .2, .12, "trim"), (r + .02, .16, "stone"), (r + .02, h - .14, "trim"), (r + .2, h - .1, "trim"), (r + .2, h, "trim"), (r - .16, h, "stone"), (r - .16, h - .22, by("metal", "glass", "metal")), (0, h - .22)], segs, "stone", smooth=0)


def fountain():
    if pieces.R == "E":  # spring under a leaning crystal bough
        ps = [lathe([(2.7, -.3, "big"), (2.6, .35, "big"), (2.1, .42, "leaf"), (1.9, .22, "accent"), (1.0, .2, "glow"), (0, .22)], 14, "big", smooth=30)]
        ps += [rock((*polar(2.55, .25, a)[:2], polar(2.55, 0, a)[2]), (.9, .7, .8), "big", pieces.rng) for a in range(0, 360, 36)] + [clump_at(polar(2.8, .35, a), u(.3, .5)) for a in (20, 130, 200, 290)]
        ps += move(figure("lady"), 0, .75, -1.3) + [box(-.6, .6, -.2, .78, -1.9, -.7, "big", (.85, .85))] + blooms(12, 3.0, 3.0, .15)
        return rest(ps, "decor", [6, 4.2, 6])
    if pieces.R == "N":
        ps = [basin(2.5, 8), lathe([(.5, 0), (.34, .8), (.3, 1.7), (.95, 2.0, "trim"), (.95, 2.15, "trim"), (.8, 2.15, "glass"), (0, 2.05)], 8, "trim", smooth=0)] + move(figure("reaper"), 0, 2.05, 0, s=.95)
        ps += [tube([polar(2.55, .4, a), polar(2.95, 1.3, a), polar(2.7, 2.6, a), polar(2.2, 3.1, a)], [.2, .16, .1, .02], 4, "trim", smooth=0, core="trim") for a in range(0, 360, 45)]
        ps += [tube([polar(.8, 2.1, a), polar(1.15, 1.6, a), polar(1.25, .55, a)], [.05, .06, .09], 4, "glass", core="glass") for a in (0, 90, 180, 270)]
        return rest(ps, "decor", [6, 5.4, 6])
    ps = [basin(2.6, 8), lathe([(.6, 0), (.36, .7), (.32, 1.5), (1.25, 1.85, "trim"), (1.3, 2.05, "trim"), (1.1, 2.05, "metal"), (.3, 1.95, "trim"), (.24, 2.9), (.6, 3.05, "trim"), (.62, 3.2, "trim"), (.5, 3.2, "metal"), (0, 3.1)], 10, "trim")]
    ps += [finial(3.6, 1.1)] + [tube([polar(r + .75 * t, y + .5 * t - (h + .5) * t * t, a) for t in (0, .25, .5, .75, 1)], [.02, .03, .035, .04, .05], 4, "plaster", core="plaster") for r, y, h, m in ((.55, 3.15, 1.1, 4), (1.2, 2.05, 1.5, 8)) for a in np.arange(m) * 360 / m]
    return rest(ps, "decor", [5.7, 5, 5.7])


def statue():
    if pieces.R == "E":
        ps = [rock((0, .15, 0), (1.9, 1.0, 1.8), "big", pieces.rng), box(-.55, .55, 0, .95, -.55, .55, "big", (.8, .8))] + move(figure("lady"), 0, .9, 0) + [clump_at(polar(.9, .15, a), .34) for a in (30, 150, 260)] + vine([(.7, 0, .5), (.35, 1.1, .5), (-.3, 1.7, .42), (.1, 2.4, .35)], .05, 2)
        return rest(ps, "decor", [2, 4.4, 2])
    if pieces.R == "N":
        return rest(plinth(.62, 2.1) + move(figure("reaper"), 0, 2.1, 0, s=1.15) + [tube([(s * .6, 1.9, .6), (s * 1.0, 2.3, 1.0), (s * .95, 3.1, .95)], [.14, .1, .01], 4, "trim", smooth=0, core="trim") for s in (-1, 1)], "decor", [1.8, 5.8, 1.8])
    return rest(plinth(.68, 1.9) + move(figure("knight" if pieces.rng.random() < .5 else "angel"), 0, 1.9, 0, s=1.1) + [prism([(-.3, .8), (0, .5), (.3, .8), (.3, 1.3), (-.3, 1.3)], .62, .7, "z", "accent", core="accent")], "decor", [1.9, 4.9, 1.9])


def angel():
    return rest(plinth(.68, 1.9) + move(figure("angel"), 0, 1.9, 0, s=1.1), "decor", [2.4, 5.2, 1.9])


def garden():
    """Raised bed of five metres with a hedge, flowers and a small tree."""
    k, ps = 2.3, []
    if pieces.R == "N":  # family plot behind iron: an obelisk and two slabs
        for s in (-1, 1):
            for a in range(2):
                q = [tube([(-k, y, k), (k, y, k)], .035, 4, "metal", core="metal") for y in (.35, 1.25)] + [tube([(x, -.2, k), (x, 1.5 + .25 * (i % 2), k), (x, 1.75 + .25 * (i % 2), k)], [.035, .035, .005], 4, "metal", core="metal", smooth=0) for i, x in enumerate(np.linspace(-k, k, 9)) if a or s < 0 or not 3 <= i <= 5]
                ps += move(q, yaw=90 * a + (180 if s < 0 else 0))
        ps += [box(-.8, .8, -.3, .45, -1.5, .1, "big", (.9, .9)), box(-.48, .48, .4, 3.8, -1.18, -.22, "trim", (.62, .62), core="trim"), lathe([(.42, 3.75), (0, 4.6)], 4, "trim", smooth=0, core="trim").move(0, 0, -.7)] + move(pieces.skull(.5), 0, 1.8, -.25)
        ps += [box(s * 1.35 - .5, s * 1.35 + .5, -.3, .3, -1.3, .9, "stone", (.95, .97)) for s in (-1, 1)] + [lathe([(0, .3), (.06, .42), (0, .62)], 4, "glow", smooth=0).move(s * 1.35, 0, .6) for s in (-1, 1)]
        return rest(ps, "decor", [4.8, 4.8, 4.8])
    if pieces.R == "E":
        ps = [lathe([(2.6, -.3, "big"), (2.5, .3, "leaf"), (1.6, .5, "leaf"), (0, .62)], 12, "leaf", smooth=60)] + blooms(26, 2.3, 2.3, .42, 1.25)
        ps += [tube([(0, 0, 0), (.15, 1.4, .1), (-.1, 2.4, 0)], [.2, .13, .09], 6, "log")] + [clump_at(c, r) for c, r in (((-.1, 3.2, 0), 1.15), ((.7, 2.7, .3), .7), ((-.8, 2.8, -.2), .75), ((.1, 2.6, -.8), .65))]
        for a, s in ((40, 1.2), (165, .9), (190, .6), (290, 1.0)):  # shining mushrooms
            x, _, z = polar(1.9, 0, a)
            ps += [lathe([(.07 * s, .3), (.05 * s, .3 + .5 * s)], 5, "plaster").move(x, 0, z), lathe([(0, .3 + .42 * s), (.3 * s, .3 + .42 * s, "accent"), (.22 * s, .3 + .6 * s, "accent"), (0, .3 + .72 * s)], 8, "glow", smooth=30).move(x, 0, z)]
        return rest(ps, "decor", [5.2, 4.4, 5.2])
    for s in range(4):
        ps += move([box(-k, k - .2, -.3, .5, k - .22, k, "trim", core="trim"), box(-k + .3, k - .5, .35, .95, k - .75, k - .3, "leaf", core="leaf")] + [lathe([(.3, .45, "trim"), (.3, .6), (0, .95)], 6, "trim", smooth=0, core="trim").move(k - .11, 0, k - .11)], yaw=90 * s)
    ps += [box(-k + .1, k - .1, -.2, .4, -k + .1, k - .1, "leaf", core="leaf")] + blooms(20, 1.4, 1.4, .4, 1.1)
    ps += [tube([(0, .2, 0), (.06, 1.9, 0)], [.13, .09], 6, "log"), clump_at((0, 2.6, 0), 1.05), clump_at((0, 3.6, 0), .72)]
    return rest(ps, "decor", [4.6, 4.4, 4.6])


def lantern_post():
    if pieces.R == "E":
        import cities
        ps = [tube([(0, -.3, 0), (.1, 1.6, 0), (-.05, 3.0, 0), (.25, 3.9, 0), (.8, 4.2, 0), (1.15, 3.95, 0)], [.17, .12, .1, .08, .05, .03], 6, "log")] + move(cities.lantern(1.15), .95, 4.12, 0) + vine([(.15, 0, .1), (-.1, .9, .12), (.12, 1.9, .1), (0, 2.9, .1)], .04, 3)
        return rest(ps + move(cities.lantern(.8), .3, 3.9, .1), "decor", [1, 4.3, 1])
    if pieces.R == "N":
        ps = [lathe([(.36, -.3, "big"), (.3, .5, "trim"), (.12, .65, "metal"), (.08, 3.1, "metal"), (.26, 3.3, "metal"), (.26, 3.4)], 6, "metal", smooth=0, core="metal"), lathe([(.18, 3.4), (.24, 3.95), (0, 4.0)], 6, "glass", smooth=0), lathe([(.36, 3.95), (.12, 4.3), (0, 5.2)], 6, "roof", smooth=0, mode="cone")]
        return rest(ps + [tube([polar(.1, 2.8, a), polar(.45, 3.2, a), polar(.4, 3.9, a), polar(.55, 4.3, a)], [.04, .04, .03, .01], 4, "metal", core="metal") for a in (0, 90, 180, 270)], "decor", [1, 5.2, 1])
    ps = [box(-.3, .3, -.3, .6, -.3, .3, "trim", (.8, .8), core="trim"), lathe([(.13, .55), (.09, .9), (.08, 3.0), (.2, 3.15)], 6, "metal", core="metal"), lathe([(.16, 3.15), (.24, 3.7), (0, 3.75)], 4, "glass", smooth=0), lathe([(.4, 3.68), (.1, 4.05), (0, 4.35)], 4, "accent", smooth=0, core="accent")]
    return rest(ps + move(banner(.6, 1.2), 0, 2.85, .08), "decor", [1, 4.3, 1])


def stall():
    if pieces.R == "N":  # crooked fence along the crag, 4 m
        ps = [box(x - .2, x + .2, -1.2, 1.7, -.2, .2, "trim", (.8, .8), core="trim") for x in (-2, 2)] + [lathe([(.28, 1.65), (0, 2.6)], 4, "trim", smooth=0, core="trim").move(x) for x in (-2, 2)]
        ps += [tube([(-2, y, 0), (2, y, 0)], .04, 4, "metal", core="metal") for y in (.35, 1.4)] + [tube([(x, -1, 0), (x, 1.75 + .3 * (i % 2), 0), (x, 2.1 + .3 * (i % 2), 0)], [.04, .04, .005], 4, "metal", smooth=0, core="metal") for i, x in enumerate(np.linspace(-1.65, 1.65, 9))]
        return rest(ps, "decor", [4.4, 2.6, .5])
    if pieces.R == "E":  # carved arch with climbing roses
        ps = [tube([(s * 1.9, -.3, 0), (s * 1.8, 1.8, 0), (s * 1.4, 3.1, 0), (s * .5, 3.9, 0), (s * -.4, 4.0, 0)], [.2, .15, .12, .09, .03], 6, "log") for s in (-1, 1)] + [clump_at((np.cos(a) * 1.85, 2.1 + np.sin(a) * 1.9, u(-.15, .15)), u(.3, .5)) for a in np.linspace(-.6, np.pi + .6, 11)]
        import cities
        return rest(ps + move(cities.lantern(1.1), 0, 3.9, 0), "decor", [4.2, 4.3, 1])
    ps = [beam((x, 0, z), (x, 2.7 - .35 * (z > 0), z), .13) for x in (-1.6, 1.6) for z in (-1, 1)] + [box(-1.75, 1.75, .8, .95, .1, 1.15, "wood", core="wood"), box(-1.65, 1.65, 0, .8, .25, 1.05, "wood", core="wood")]
    ps += [sheet([[(-1.9 + 3.8 * i / 8, 2.85 - .2 * t * 2.2 - .06 * (i % 2), -1.25 + 2.7 * t) for i in range(9)] for t in (0, .5, 1)])] + [box(-1.9, 1.9, 2.1, 2.4, 1.38, 1.44, "plaster", core="plaster")]
    for x in (-1.2, -.5, .2, .9):
        ps += [box(x - .28, x + .28, .95, 1.15, .3, .95, "log", core="wood")] + [lathe([(0, 1.1), (.11, 1.2), (0, 1.32)], 5, ("accent", "cloth", "leaf")[int(u(0, 3))], smooth=60).move(x + u(-.18, .18), 0, u(.42, .85)) for _ in range(4)]
    ps += [lathe([(.3, 0), (.38, .45), (.3, .9), (0, .9)], 8, "wood", core="wood").move(2.2, 0, -.4), box(-2.7, -2.0, 0, .6, -.6, .1, "wood", core="wood")]
    return rest(ps, "decor", [4.8, 2.9, 2.8])


def cypress():
    if pieces.R == "E":  # young birch-like tree
        ps = [tube([(0, -.3, 0), (.15, 2.2, .1), (-.1, 4.2, 0), (.1, 5.6, 0)], [.22, .15, .1, .05], 6, "plaster")] + [clump_at(c, r) for c, r in (((.1, 5.6, 0), 1.3), ((.9, 4.5, .4), .95), ((-.9, 4.7, -.3), 1.0), ((.1, 4.2, -.9), .8), ((0, 6.8, 0), .8))]
        return rest(ps, "decor", [3.6, 7.8, 3.6])
    ps = [tube([(0, -.3, 0), (0, 1.3, 0)], [.16, .13], 6, "log"), lathe([(.25, .8), (.72, 1.7), (.78, 2.9), (.55, 4.8), (.24, 6.5), (0, 7.4)], 8, "leaf", smooth=70, jitter=.05, rng=pieces.rng, core="leaf"), lathe([(.55, -.1, "trim"), (.55, .32, "trim"), (.42, .32, "leaf"), (0, .4)], 8, "trim", smooth=0, core="trim")]
    return rest(ps, "decor", [1.7, 7.4, 1.7])


DECOR = {"D01": ("Fountain", fountain), "D02": ("Statue", statue), "D03": ("Garden", garden), "D04": ("Lantern post", lantern_post), "D05": ("Stall, arch or fence", stall), "D06": ("Garden tree", cypress), "D07": ("Angel statue", angel)}
USED = {"D06": "HE", "D07": "H"}  # races that need them, if not all
