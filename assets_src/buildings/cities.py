"""The wooden city of the elves and the vampire's castle of the Necropolis. No piece is shared with the Human city or with each other.
Walls keep the common measures: floor at 6 m, from 1.28 m inside to 1.5 m outside the middle line; stairs climb along +X on the inner side."""
import numpy as np
import pieces
from kit import *
from rooms import door, flight, landing, pillar, well, winding
from rooms import rail as balustrade
from pieces import flame, FLOOR, GA, GS, GW, arch, arch_pts, arch_ring, banner, gable, gate, horn, move, u, under_roof, vine, walk, wall_body, window

TAU = 2 * np.pi


def rng(): return pieces.rng


def rest(kind, hp, size, walks=(), bites=None, stump=.75, piece=7, **k):
    return dict(kind=kind, hp=hp, size=size, walk=list(walks), bites=bites or [((size[0] * .2, size[1] * .8, .6), 1.4)], stump=stump, piece=piece, **k)


def swirl(c, r, a0, turns, w, z=0, sign=1, strip="log", n=12):
    """Curl like a young fern, in the XY plane."""
    pts = [(c[0] + r * (1 - .8 * t) * np.cos(a0 + sign * t * turns * TAU), c[1] + r * (1 - .8 * t) * np.sin(a0 + sign * t * turns * TAU), z) for t in np.linspace(0, 1, n)]
    return tube(pts, np.linspace(w, w * .35, n), 5, strip)


# --- elves: wood ----------------------------------------------------------------------------------------------------------
def stake(x, z, h, r=.24, lean=0.0, y=-.2):
    """Trunk with a hewn point."""
    return lathe([(r * 1.06, y, "log"), (r, h - .9, "wood"), (.015, h)], 7, "log", core="wood", smooth=70, phase=u(0, 1)).move(x, 0, z, r=rot((1, 0, 0), lean))


def boards(x0, x1, z0, z1, y=FLOOR, along=False, w=.42):
    """Floor of planks whose top is at y."""
    a, b = (z0, z1) if along else (x0, x1)
    n = max(1, round((b - a) / w)); w = (b - a) / n
    out = []
    for i in range(n):
        p, q, t = a + w * i + .012, a + w * (i + 1) - .012, y - u(0, .03)
        out.append(box(x0, x1, t - .09, t, p, q, "wood", mode="beam", core="wood") if along else box(p, q, t - .09, t, z0, z1, "wood", mode="beam", core="wood"))
    return out


def rail(a, b, h=.95, posts=2):
    """Hand rail of round wood with a rope that hangs between its posts."""
    a, b = np.array(a, float), np.array(b, float)
    ps = []
    for i in range(posts):
        p = a + (b - a) * (i + .5) / posts
        ps.append(tube([p - (0, .1, 0), p + (0, h + .12, 0)], [.075, .05], 5, "log"))
    q = [a + (b - a) * t + (0, h - .10 * np.sin(t * posts * np.pi + np.pi / 2) ** 2 * -1 - .1, 0) for t in np.linspace(0, 1, 2 * posts + 1)]
    return ps + [tube(q, .045, 4, "log"), tube([p - (0, .42, 0) for p in q], .03, 3, "log")]


def lantern(s=1.0):
    """Amber light in a cage of twigs, hanging from the origin."""
    return move([tube([(0, 0, 0), (0, -.35, 0)], .02, 3, "log"), lathe([(0, -.95), (.17, -.78), (.17, -.5), (0, -.38)], 6, "glass", smooth=0), lathe([(.24, -.5), (.12, -.38), (0, -.28)], 6, "accent", core="accent")]
                + [tube([polar(.05, -.98, a), polar(.21, -.72, a), polar(.17, -.42, a)], .022, 3, "log") for a in (0, 90, 180, 270)], s=s)


def e_wall_parts(x0, x1, rails=True):
    ps, n = [], int(round((x1 - x0) / .44))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        ps.append(stake(x, 1.78 + u(-.04, .04), u(7.05, 8.3), u(.215, .245)))
        ps.append(lathe([(.21, -.2), (.2, 5.72)], 6, "log", core="wood", smooth=70, phase=u(0, 1)).move(x, 0, -1.42 + u(-.04, .04)))
    ps += boards(x0, x1, -1.45, 1.62)
    ps += [box(x0, x1, y - .11, y + .11, 2.0, 2.16, "wood", mode="beam", core="wood") for y in (2.2, 5.2)] + [box(x0, x1, y - .1, y + .1, -1.74, -1.6, "wood", mode="beam", core="wood") for y in (1.6, 4.6)]
    m = int(round((x1 - x0) / 1.33))
    for i in range(m):  # slanted stakes against a storm
        x = x0 + (i + .5) * (x1 - x0) / m
        ps.append(tube([(x, -.3, 2.3), (x + u(-.1, .1), 1.7, 3.9), (x + u(-.1, .1), u(2.7, 3.3), u(4.9, 5.4))], [.17, .14, .01], 6, "log"))
    ps.append(tube([(x0, .85, 3.12), (x1, .85, 3.12)], .09, 5, "log"))
    if rails:
        ps += rail((x0, FLOOR, -1.4), (x1, FLOOR, -1.4))
    return ps


E_BITES = [((.8, 6.8, 1.6), 1.5), ((-1.1, 3.4, 1.8), 1.0)]


def e_wall():
    ps = e_wall_parts(-2, 2)
    return dict(parts=ps, debris="wood", **rest("wall", 1600, [4, 8.3, 5], [walk(-2, 2)], E_BITES))


def e_wall_shield():
    ps = e_wall_parts(-2, 2) + move(banner(1.3, 3.2), 0, 5.3, 2.12)
    for x in (-1.45, 1.45):  # leaf shields and curled posts
        ps += [prism([(x, 2.5), (x + .5, 3.4), (x + .28, 4.3), (x, 4.7), (x - .28, 4.3), (x - .5, 3.4)], 2.1, 2.24, "z", "accent"), tube([(x, 6.6, 1.9), (x, 8.7, 2.0), (x, 9.3, 2.5), (x, 9.1, 3.0), (x, 8.7, 2.9)], [.14, .1, .08, .05, .02], 6)] + move(lantern(), x, 9.12, 2.7)
    ps += vine([(-1.9, 0, 2.2), (-1.2, 2, 2.15), (-1.7, 4, 2.1), (-.6, 6, 2.2), (.4, 7, 2.1)], .13)
    return dict(parts=ps, debris="wood", **rest("wall", 1800, [4, 9.3, 5], [walk(-2, 2)], E_BITES))


def e_steps(posts=True):
    """Wooden stairs on the inner side, 15 steps from x = -3.7 to 2.3, then a landing."""
    x0, run, rise, n, z0, z1 = -3.7, .4, FLOOR / 16, 16, -3.62, -1.5
    ps = []
    for i in range(n - 1):
        x, y = x0 + run * i, rise * (i + 1)
        ps.append(box(x - .04, x + run + .02, y - .1, y, z0 + .06, z1, "wood", mode="beam", core="wood"))
    x2 = x0 + run * (n - 1)
    ps += boards(x2, 3.95, z0 + .06, -1.4)
    for z in (z0 + .12, z1 - .1):
        ps.append(beam((x0 - .1, .05, z), (x2 + .1, FLOOR - .15, z), .26, .16))
    ps += rail((x0, .35, z0 + .08), (x2, FLOOR, z0 + .08), .95, 4) + rail((x2, FLOOR, z0 + .08), (3.95, FLOOR, z0 + .08), .95, 1) + rail((3.92, FLOOR, z0), (3.92, FLOOR, -1.5), .95, 2)
    ps += [tube([(x0 - .1, 0, z0 + .08), (x0 - .1, 1.6, z0 + .08)], [.13, .09], 6)] + move([swirl((0, 0), .26, -np.pi / 2, 1.2, .08)], x0 - .1, 1.85, z0 + .08)
    for x in (-1.4, 1.0, 3.8):
        ps.append(tube([(x, -.1, z0 + .14), (x, min(FLOOR, (x - x0) / run * rise) - .1, z0 + .14)], [.17, .12], 6))
    return ps


def e_stairs():
    ps = e_wall_parts(-4, 4, False) + rail((-4, FLOOR, -1.4), (2.2, FLOOR, -1.4), .95, 3) + e_steps()
    return dict(parts=ps, debris="wood", **rest("stairs", 2000, [8, 8.3, 8], [walk(-4, 4)], [((-2.2, 7.0, 1.3), 1.6), ((1.0, 3.0, 2.2), 1.2)], piece=11))


def swept(r, y, h, segs=10, strip="roof", cup=False):
    """Roof with a deep curve and eaves that turn up, like a leaf hat."""
    if cup:  # a small lantern room with a second hat on top
        return swept(r, y, h, segs, strip)[:1] + [lathe([(r * .36, y + h * .40), (r * .30, y + h * .80)], 8, "glass", smooth=0)] + [tube([polar(r * .40, y + h * .36, a), polar(r * .33, y + h * .82, a)], .05, 4) for a in range(0, 360, 45)] + swept(r * .46, y + h * .78, h * .85, 8)
    return [lathe([(r * .9, y - .1, "wood"), (r * 1.26, y + .16), (r * 1.18, y + .2), (r * .82, y + h * .22), (r * .46, y + h * .46), (r * .18, y + h * .72), (0, y + h)], segs, strip, mode="cone", smooth=30, core="wood"),
            tube([(0, y + h * .9, 0), (0, y + h + .5, 0), (.25, y + h + .95, 0), (.5, y + h + .8, 0), (.42, y + h + .55, 0)], [.13, .09, .07, .05, .02], 5)]


def e_lookout():
    """Small roof on four crooked posts over the walk."""
    ps = []
    for x in (-1.9, 1.9):
        for z in (-1.75, 2.0):
            s = np.sign(z)
            ps.append(tube([(x * 1.15, -.2, z + .3 * s), (x, 3, z + .05 * s), (x, 7, z), (x * .86, 9.4, z * .9)], [.3, .22, .19, .15], 7))
            ps.append(tube([(x, 8.1, z), (x * .7, 8.9, z * .95), (x * .2, 9.25, z * .9)], [.1, .09, .05], 5))
    ps += [beam((-1.9, 9.2, z), (1.9, 9.2, z), .2) for z in (-1.7, 1.9)] + [beam((x, 9.2, -1.8), (x, 9.2, 2.0), .2) for x in (-1.75, 1.75)]
    ps += move(swept(2.7, 9.3, 5.0, 8, cup=True), 0, 0, .1) + move(lantern(1.3), 0, 9.1, .1)
    ps += [box(-2.0, 2.0, 7.0, 7.25, 2.02, 2.2, "wood", mode="beam", core="wood")] + move([swirl((0, 0), .55, 0, 1.4, .1)], 0, 8.0, 2.1)
    return dict(parts=ps, debris="wood", **rest("tower", 1200, [5, 14, 5], [], [((1.4, 9.0, 1.4), 1.6)]))


def e_post():
    ps = [lathe([(.62, -.2), (.5, 1.0), (.44, 8.6, "accent"), (.6, 8.8, "accent"), (.6, 9.0, "accent"), (.3, 9.2), (0, 10.4)], 8, "log", smooth=60).move(0, 0, 1.85), lathe([(.36, -.2), (.3, 7.0), (0, 7.8)], 7, "log", smooth=60).move(0, 0, -1.55)]
    ps += [tube([(0, 8.3, 1.9), (0, 8.9, 2.9), (0, 8.7, 3.6), (0, 8.2, 3.5)], [.12, .1, .06, .03], 5)] + move(lantern(1.2), 0, 8.6, 3.35) + vine([(.3, 0, 2.3), (-.4, 2, 2.35), (.4, 4, 2.3), (-.3, 6, 2.3), (.2, 7.6, 2.3)], .12)
    return dict(parts=ps, debris="wood", **rest("wall", 900, [2, 10.4, 4]))


def e_gate():
    ps = []
    for s in (-1, 1):
        n = 8
        for i in range(n):
            x = s * (GW + .24 + (6 - GW - .24) * i / (n - .5))
            ps += [stake(x, 1.78, u(7.0, 7.9)), lathe([(.21, -.2), (.2, 5.72)], 6, "log", core="wood", smooth=70).move(x, 0, -2.4)]
        ps += [lathe([(.2, -.2), (.2, 5.72)], 6, "log", core="wood", smooth=70).move(s * (GW + .2), 0, z) for z in np.arange(-2.2, 1.7, .42)]
        # lookout on tall legs beside the gate
        for x in (2.95, 5.95):
            for z in (1.1, 4.3):
                ps.append(tube([(s * x, -.2, z + (.3 if z > 2 else 0)), (s * x, 5, z), (s * x, 9, z), (s * (4.45 + (x - 4.45) * .85), 11.6, 2.7 + (z - 2.7) * .85)], [.32, .26, .22, .17], 7))
        a, b = sorted((s * 2.8, s * 6.1))
        ps += boards(a, b, 1.0, 4.45, 8.2) + [box(a, b, 7.9, 8.1, z - .1, z + .1, "wood", mode="beam", core="wood") for z in (1.1, 4.3)]
        ps += [p for q in (((a, 8.2, 4.4), (b, 8.2, 4.4)), ((a, 8.2, 1.1), (a, 8.2, 4.4)), ((b, 8.2, 1.1), (b, 8.2, 4.4))) for p in rail(*q, 1.1, 2)]
        ps += move(swept(2.55, 11.5, 5.6, 8, cup=True), s * 4.45, 0, 2.7) + move(lantern(1.3), s * 4.45, 11.4, 2.7) + move(banner(1.3, 4.0), s * 4.45, 7.7, 4.5)
        ps += [tube([(s * 6.9, -.3, 4.4 + .8 * i), (s * (6.6 + .3 * i), 1.8, 5.8 + .8 * i), (s * (6.4 + .4 * i), 3.4, 7.2 + .7 * i)], [.2, .16, .01], 6) for i in range(3)]
        # two living trees bow to each other over the gate
        ps += [tube([(s * 3.1, -.4, 2.7), (s * 2.95, 3, 2.6), (s * 3.2, 6, 2.6), (s * 2.6, 9, 2.7), (s * 1.2, 11.2, 2.8), (s * -.4, 12.4, 2.9), (s * -1.6, 12.6, 3.0)], [.75, .52, .46, .4, .3, .2, .05], 8)]
        ps += [tube([(s * 2.8, 8.6, 2.7), (s * 3.6, 10.4, 2.9), (s * 3.3, 12.4, 3.1)], [.2, .15, .04], 5)]
    ps += boards(-6, 6, -2.72, 1.6) + [box(-6, 6, 5.62, 5.86, z - .14, z + .14, "wood", mode="beam", core="wood") for z in (-2.3, -.8, .8)] + rail((-6, FLOOR, -2.66), (6, FLOOR, -2.66), .95, 6)
    ps += [box(-2.9, 2.9, 5.5, 6.1, 1.5, 2.2, "log", mode="beam", core="wood"), box(-2.7, 2.7, 6.1, 7.3, 1.62, 1.86, "wood", mode="beam", core="wood")]
    ps += [prism([(0, 6.2), (1.0, 7.4), (.6, 8.6), (0, 9.6), (-.6, 8.6), (-1.0, 7.4)], 2.2, 2.46, "z", "accent"), prism([(0, 6.8), (.55, 7.5), (0, 8.8), (-.55, 7.5)], 2.3, 2.54, "z", "glow")]
    ps += [p for s in (-1, 1) for p in move([swirl((0, 0), .8, np.pi / 2 - s * 1.2, 1.3, .13, sign=s)], s * 1.7, 7.3, 2.3)]
    return dict(parts=ps, debris="wood", keep_out=2.3, opening=[2 * GW, GA], **rest("gatehouse", 5000, [12, 17, 9], [walk(-6, 6, -2.72, .65)], [((4.4, 9.6, 3.6), 2.1), ((-2.0, 7.4, 2.0), 1.5)], 1.6, 14))


def e_door(w=.62, h=2.1):
    return [arch(w, 0, h * .7, h, -.06, .1, "wood", 8)] + arch_ring(w, 0, h * .7, h, -.06, .2, .16, 8, "log") + [box(w * .5, w * .62, h * .4, h * .5, .1, .16, "accent")]


def e_lodge():
    """Long wooden house under a deep curved roof."""
    X, Z, y1, h = 3.0, 2.2, 2.9, 3.4
    ps = [box(-X - .25, X + .25, -.2, .35, -Z - .25, Z + .25, "wood", mode="beam", core="wood")]
    ps += carve([under_roof(Z, .3, y1, h, -X, X, "wood")], [box(-X + .25, X - .25, .4, y1 + .6, -Z + .25, Z - .25, "wood")], "wood")
    ps += gable(-X, X, Z, y1, h, .95)
    for x in (-X, X):
        for z in (-Z, Z):
            ps += [tube([(x * 1.16, -.2, z * 1.2), (x * 1.03, .8, z * 1.04), (x * 1.02, y1 + .1, z * 1.03)], [.3, .19, .15], 6)]
            ps += [tube([(x * 1.03, y1 - .9, z * 1.04), (x * 1.08, y1 - .2, z * 1.22), (x * 1.08, y1 - .1, z * 1.42)], [.09, .08, .04], 5)]
        q = 1 if x > 0 else -1
        ps += move(window(.8, 1.4), x, 1.1, 0, yaw=90 * q) + move([swirl((0, 0), .5, -np.pi / 2, 1.3, .1, .1)], x, y1 + 1.5, 0, yaw=90 * q)
        ps += [tube([(x, y1 + h * 1.0, 0), (x + q * .9, y1 + h * 1.2, 0), (x + q * 1.4, y1 + h * 1.5, 0), (x + q * 1.1, y1 + h * 1.66, 0), (x + q * .9, y1 + h * 1.52, 0)], [.17, .13, .09, .06, .02], 6)]
    for x in np.arange(-X + .5, X, .5):
        ps += [box(x - .04, x + .04, .35, y1, s * Z - .05, s * Z + .05, "log", mode="beam", core="wood") for s in (-1, 1)]
    ps += move(e_door(), 0, .3, Z) + move(gable(-.3, .9, .85, 2.55, 1.1, .3), 0, 0, Z, yaw=-90) + [p for x in (-1.8, 1.8) for p in move(window(.8, 1.4), x, .75, Z) + move(window(.8, 1.4), x, .75, -Z, yaw=180)]
    ps += move(lantern(.9), 1.0, 2.6, Z + .7) + [box(-.9, .9, -.2, .16, Z, Z + 1.1, "wood", mode="beam", core="wood")]
    return dict(parts=ps, debris="wood", **rest("house", 500, [7.6, 7.6, 6.4], [], [((2, 4, 1), 1.8)], .8, 9))


def e_hut_parts(r=2.5, y1=5.2, h=4.8, door=True, storey=True):
    """Round house of staves with a leaf-hat roof."""
    ps = [lathe([(r + .3, -.2, "wood"), (r + .3, .3, "wood"), (r, .32, "wood"), (r * 1.04, y1 * .5, "wood"), (r * 1.12, y1, "wood")], 12, "wood", smooth=40)]
    ps += [tube([polar(r + .35, -.1, a), polar(r + .06, .9, a), polar(r * 1.08, y1 * .55, a), polar(r * 1.2, y1 + .1, a)], [.17, .12, .1, .09], 5) for a in range(15, 375, 30)]
    if storey:
        ps += [lathe([(r * 1.12, y1 * .54, "accent"), (r * 1.12, y1 * .54 + .16, "accent")], 12, "accent", core="accent")]
        ps += [p for a in (-60, 0, 60, 120, 180, 240) for p in move(window(.7, 1.1), *polar(r * 1.05, y1 * .64, a), yaw=a)]
    ps += [p for a in ((-60, 60, 120, 240) if door else (-50, 0, 50, 130, 230)) for p in move(window(.7, 1.2), *polar(r, .95, a), yaw=a)]
    return ps + swept(r * 1.12, y1, h, 12, cup=storey) + (move(e_door(), *polar(r, .3, 0)) + [box(-.8, .8, -.2, .16, r, r + 1.0, "wood", mode="beam", core="wood")] if door else [])


def e_tower_house():
    ps = e_hut_parts() + move(lantern(), 1.0, 2.7, 3.0) + vine([polar(2.9, 0, 100), polar(2.75, 2, 120), polar(2.85, 4, 95), polar(3.1, 5.3, 110)], .13)
    ps += [clump((*polar(2.75, 0, a)[:1], .3, polar(2.75, 0, a)[2]), u(.35, .6), rng=rng()) for a in (75, 110, 200, 300, 325)]
    return dict(parts=ps, debris="wood", **rest("house", 700, [6.6, 11.5, 6.6], [], [((1.4, 6.6, 1.4), 1.8)], .8, 10))


def e_twin_house():
    """A tall slender house and a low one that lean on each other, with a balcony between."""
    ps = move(e_hut_parts(1.95, 3.6, 3.4, True, False), 1.5, 0, .3) + move(e_hut_parts(1.6, 8.2, 4.6, False), -1.7, 0, -.5)
    ps += [p for a in (-60, 20, 100, 200) for p in move(window(.65, 1.2), *(np.array(polar(1.62, 2.9, a)) + (-1.7, 0, -.5)), yaw=a)]
    ps += [lathe([(2.35, 4.35, "wood"), (2.35, 4.5, "wood")], 12, "wood", core="wood").move(-1.7, 0, -.5)] + [tube([np.array(polar(2.25, 4.4, a)) + (-1.7, 0, -.5), np.array(polar(2.25, 5.4, a)) + (-1.7, 0, -.5)], .05, 4) for a in range(0, 360, 30)] + [tube([np.array(polar(2.25, 5.35, a)) + (-1.7, 0, -.5), np.array(polar(2.25, 5.35, a + 30)) + (-1.7, 0, -.5)], .05, 4) for a in range(0, 360, 30)]
    ps += [p for a in (-40, 60) for p in move(lantern(1.0), *(np.array(polar(2.3, 4.3, a)) + (-1.7, 0, -.5)))] + [clump((x, y, z), r, rng=rng()) for x, y, z, r in ((-.2, .3, 2.2, .6), (.3, 1.2, 1.9, .5), (-3.2, .3, .8, .6), (3.4, .3, 1.0, .5))]
    return dict(parts=ps, debris="wood", **rest("house", 700, [7.4, 15, 5.6], [], [((1.4, 3.6, 1.0), 1.6)], .8, 11))


# --- the giant trees
def ring_floor(r0, r1, y, gaps, n=30, lo=0, hi=360, h=1.0, th=.16):
    """Round platform of boards with a rail that is open towards the bridges."""
    ps = []
    for i in range(n):
        a, b = lo + (hi - lo) * (i + .02) / n, lo + (hi - lo) * (i + .98) / n
        q = [polar(r0, 0, a), polar(r1, 0, a), polar(r1, 0, b), polar(r0, 0, b)]
        ps.append(prism([(p[0], p[2]) for p in q], y - th, y - u(0, .02), "y", "wood", core="wood"))
        mid = (a + b) / 2
        if not any(abs((mid - g + 180) % 360 - 180) < w for g, w in gaps):
            ps += [tube([polar(r1 - .12, y - .1, mid), polar(r1 - .12, y + h + .1, mid)], [.07, .05], 4), tube([polar(r1 - .12, y + h - .08, a), polar(r1 - .12, y + h, b)], .045, 4), tube([polar(r1 - .12, y + h * .5, a), polar(r1 - .12, y + h * .5, b)], .03, 3)]
    m = int(abs(hi - lo) / 12)
    ps += [tube([polar(r1 - .3, y - th - .1, lo + (hi - lo) * i / m), polar(r1 - .3, y - th - .1, lo + (hi - lo) * (i + 1) / m)], .13, 5) for i in range(m)]
    return ps


def brace(r0, y0, r1, y1, deg, w=.3):
    """Arm from the trunk to a platform that ends in a curl."""
    k = r1 - r0
    ps = [tube([(0, y0, r0 - .4), (0, y0 + (y1 - y0) * .1, r0 + k * .3), (0, y0 + (y1 - y0) * .45, r0 + k * .75), (0, y1 - .3, r1 - .1)], [w * 1.2, w, w * .85, w * .7], 6)]
    c = move([swirl((0, 0), k * .2, np.pi * .9, 1.35, w * .5, sign=-1)], r0 + k * .32, y0 + (y1 - y0) * .62, 0, yaw=0)
    ps += move(c, yaw=-90)
    return move(ps, yaw=deg)


def tree(h, r0, roots, reach, sway, ribs):
    """Trunk, roots and limbs of a giant tree. Returns the parts and the places of its foliage as (x, y, z, size)."""
    g, ps, tips = rng(), [], []
    ys = np.array([-1.5, 0, .03, .08, .16, .28, .40, .50]) * h; ys[0] = -1.5
    k = np.array([1.7, 1.42, 1.2, 1.04, .96, .90, .92, 1.0])
    bend = np.cumsum(g.normal(0, sway * h, (8, 2)), 0); bend[:5] = 0
    ps.append(tube([(bend[i][0], ys[i], bend[i][1]) for i in range(8)], r0 * k, 14, "log", smooth=80))
    for i in range(9):  # ribs that wind up the trunk and run out into roots
        a, tw = 40 * i + g.uniform(-10, 10), g.uniform(-26, 26)
        ps.append(tube([polar(r0 * roots, -.8, a), polar(r0 * (1 + roots) / 2, .35 * r0 ** .5, a + tw * .1), polar(r0 * 1.18, ribs * .05, a + tw * .3), polar(r0 * .92, ribs * .16, a + tw), polar(r0 * .84, ribs * .34, a + tw * 1.8)],
                       np.array([.05, .20, .27, .17, .05]) * r0, 7, "log", smooth=80))

    def limb(p, d, l, w, depth):
        d = norm(d)
        side = norm(np.cross(d, g.normal(size=3)))
        q = p + d * l + side * l * .08
        m1, m2 = p + d * l * .35 + side * l * g.uniform(-.10, .10) - UP * l * .05, p + d * l * .7 + side * l * .12
        ps.append(tube([p, m1, m2, q], [w, w * .82, w * .7, w * .55], 8 if depth > 1 else 6, "log", smooth=80))
        if depth == 0:
            return tips.append((*q, l))
        tips.append((*(m2 if depth == 1 else q), l * (.9 if depth == 1 else .6)))
        a0 = g.uniform(0, TAU)
        for i in range(3):
            a = a0 + TAU * i / 3
            x = norm(np.cross(d, (.2, .1, 1))); z = np.cross(x, d)
            limb(q - d * w * .3, d + (x * np.cos(a) + z * np.sin(a)) * g.uniform(.55, .85) + UP * .10, l * g.uniform(.58, .74), w * .58, depth - 1)
    top = np.array((bend[-1][0], ys[-1], bend[-1][1]))
    for i in range(6):
        a, out = TAU * i / 6 + g.uniform(-.2, .2), (1.45 if i % 2 else .85) * reach
        limb(top - UP * h * .035 * (i % 3) + np.array((np.sin(a), 0, np.cos(a))) * r0 * .35, np.array((np.sin(a) * out, 1.0, np.cos(a) * out)), h * .19 * g.uniform(.92, 1.1), r0 * .46, 2)
    limb(top, np.array((.05, 1, .05)), h * .2, r0 * .5, 2)
    return ps, tips


def spiral(r, y0, y1, a0, dirn=1, w=1.5):
    """Steps that wind around a trunk."""
    n, ps = int((y1 - y0) / .34), []
    da = np.degrees(.62 / r) * dirn
    for i in range(n):
        a, y = a0 + da * i, y0 + (i + 1) * (y1 - y0) / n
        ps.append(box(-.44, .44, y - .09, y, r - .7, r + w, "wood", mode="beam", core="wood").move(yaw=a))
        if i % 14 == 7:
            ps += move(lantern(1.25), *polar(r + w, y - .15, a))
        if i % 3 == 0:
            ps += [tube([polar(r + w - .1, y - .1, a), polar(r + w - .1, y + 1.0, a)], [.05, .04], 4), tube([polar(r - .3, y - 1.1, a), polar(r + w * .8, y - .12, a)], [.1, .06], 4)]
            if i + 3 < n:
                ps.append(tube([polar(r + w - .1, y + .95, a), polar(r + w - .1, y + .95 + 3 * (y1 - y0) / n, a + 3 * da)], .04, 4))
    return ps


def perch_half(r, size):
    return np.degrees((size + 1.6) / (r + size))


def way_up(r, y, a, stops, w):
    """Stairs around the trunk from perch to perch: each flight ends at the edge of a platform, the next one starts at its other side."""
    ps = []
    for rise, size in stops:
        turn = np.degrees(.62 / r) * int(rise / .34)
        ps += spiral(r, y, y + rise, a, 1, w)
        y, a = y + rise, a + turn + perch_half(r, size) - 1
        ps += perch(r, y, a % 360, size, 3 if size < 2 else 4)
        a += perch_half(r, size) - 1
    return ps, y, a


def perch(r, y, deg, size, arms=3):
    """Platform on curled arms with a round house, high in a tree."""
    half, out = perch_half(r, size), r + size * 2 + 2.6  # room to pass between the trunk and the house
    ps = ring_floor(r - .8, out, y, [], int(11 + size * 2), -half, half)
    ps += move(e_hut_parts(size, size * 1.35, size * 1.9, False, False), 0, y, r + size + 1.8)
    for a in np.linspace(-1, 1, arms) * np.degrees((size * .8) / (r + size)):
        ps += brace(r, y - size * 1.9, r + size * 1.9, y, a, .34)
    return move(ps + move(lantern(1.3), size * .9, y - .2, r + size * 1.9), yaw=deg)


def e_tree():
    ps, tips = tree(78, 2.9, 1.9, 1.0, .003, 22)
    gaps = [(0, 15), (120, 13), (240, 13), (180, 13)]
    ps += ring_floor(2.6, 7.15, FLOOR, gaps, 30) + [p for a in range(30, 390, 60) for p in brace(3.2, 1.6, 6.8, FLOOR, a, .3)]
    ps += way_up(2.95, FLOOR, 40, ((7.4, 1.9), (6.2, 1.7), (6.6, 1.6)), 1.6)[0]
    ps += [p for a, y in ((95, 9.5), (-60, 9.0), (150, 11)) for p in move(window(.8, 1.4), *polar(2.72, y, a), yaw=a)] + [p for a in (60, 150, 300) for p in move(lantern(1.4), *polar(6.6, FLOOR - .2, a))]
    return dict(parts=ps, whole=True, tips=tips, **rest("tree", 1e6, [16, 78, 16]))


def e_great_tree():
    ps, tips = tree(136, 6.4, 1.45, 1.05, .002, 40)
    gaps = [(20, 8), (140, 8), (260, 8)]
    ps += ring_floor(6.0, 12.9, FLOOR, gaps, 54) + [p for a in range(0, 360, 30) if a for p in brace(6.6, 1.0, 12.4, FLOOR, a, .42)]
    q, y, a = way_up(6.6, FLOOR, 100, ((9, 2.7), (8, 2.3), (9, 2.6), (8, 2.2)), 1.9)
    turn = np.degrees(.62 / 6.6) * int(7 / .34)
    ps += q + spiral(6.6, y, y + 7, a, 1, 1.9)
    # the lookout right below the crown: a wide ring, open where the stairs come up
    y, a = y + 7, a + turn
    ps += ring_floor(5.3, 12.4, y, [], 44, a - 1, a + 250) + [p for d in range(0, 250, 28) for p in brace(6.0, y - 3.6, 11.8, y, (a + 8 + d) % 360, .42)]
    ps += [p for d in (50, 130, 205) for p in move(e_hut_parts(1.9, 2.6, 3.6, False, False), *polar(9.9, y, (a + d) % 360)) + move(lantern(1.6), *polar(11.6, y + 2.4, (a + d + 25) % 360))]
    for d, h2, s2 in ((10, 9, 1.9), (125, 12, 1.7), (235, 8, 1.8)):  # houses in the crown, seen from below only
        ps += perch(5.7, y + h2, (a + d) % 360, s2)
    for a2, y2, s2 in ((42, 3.0, 1.1), (55, 4.4, .8), (-40, 2.2, 1.2), (-52, 3.7, .9), (200, 3.0, 1.2), (215, 4.3, .8), (300, 3.6, 1.0), (150, 2.4, .9)):  # shining shelves of fungus
        ps.append(lathe([(0, y2 - .22 * s2), (.9 * s2, y2 - .08 * s2, "accent"), (.95 * s2, y2 + .05 * s2, "accent"), (0, y2 + .3 * s2)], 10, "glow", smooth=40, core="accent").move(*polar(7.0, 0, a2)))
    # the door of the elf king, amber under carved boughs
    z = 6.9
    ps += [arch(2.3, -.2, 3.4, 5.2, z - 1.2, z + 1.35, "log", 10), arch(1.9, 0, 3.2, 4.8, z - 1, z + 1.45, "glass", 10)] + arch_ring(2.2, -.2, 3.4, 5.1, z, z + 1.8, .5, 10, "log") + [box(-.1, .1, 0, 4.7, z + 1.4, z + 1.6, "log", mode="beam")]
    ps += [p for s in (-1, 1) for p in move([swirl((0, 0), 1.2, np.pi / 2 - s, 1.4, .2, sign=s)], s * 2.9, 4.5, z + 1.7)] + [box(-2.4 - .3 * i, 2.4 + .3 * i, -.6, .30 - .15 * i, z + 1, z + 2 + .5 * i, "wood", mode="beam", core="wood") for i in range(2)]
    ps += [p for a, y in ((-28, 11), (30, 12), (70, 9.5), (165, 11), (200, 10), (-75, 12.5), (10, 22), (-15, 28), (190, 27), (240, 21)) for p in move(window(1.2, 2.3), *polar(5.95, y, a), yaw=a)]
    ps += [p for a in range(10, 370, 40) for p in move(lantern(1.7), *polar(12.3, FLOOR - .2, a))] + move(banner(2.2, 6.0), 0, 13.6, 6.5)
    return dict(parts=ps, whole=True, tips=tips, **rest("keep", 1e6, [28, 136, 28]))


def e_bridge():
    """Four metres of hanging bridge; its floor is at the origin."""
    ps = boards(-2, 2, -1.12, 1.12, 0, w=.5)
    for z in (-1.15, 1.15):
        ps += [tube([(-2, 1.05, z), (-1, .88, z), (0, .82, z), (1, .88, z), (2, 1.05, z)], .055, 5), tube([(-2, -.16, z * .8), (2, -.16, z * .8)], .07, 5), tube([(-2, .5, z), (0, .38, z), (2, .5, z)], .028, 3)]
        ps += [tube([(x, -.18, z * .9), (x, y, z)], .03, 3) for x, y in ((-2, 1.2), (-1, .88), (0, .82), (1, .88))]
    ps += [tube([(x, -.1, s * 1.1), (x + .1, -.9, s * 1.15), (x, -u(1.3, 2.2), s * 1.1)], [.03, .025, .01], 3, "leaf") for x, s in ((-1.2, 1), (.7, -1), (1.5, 1))]
    return dict(parts=ps, whole=True, **rest("bridge", 600, [4, 1.2, 2.4]))


def e_spur():
    ps = boards(-4, 4, -1.4, 1.4) + e_steps() + rail((-4, FLOOR, 1.35), (4, FLOOR, 1.35), 1, 4) + rail((-3.95, FLOOR, -1.35), (-3.95, FLOOR, 1.35), 1, 2) + rail((-4, FLOOR, -1.35), (2.2, FLOOR, -1.35), 1, 3)
    for x in (-3.5, 0, 3.3):
        for z in (-1.2, 1.2):
            ps.append(tube([(x, -.2, z * 1.3), (x, 3, z), (x, FLOOR - .1, z)], [.24, .17, .15], 6))
        ps += [beam((x, FLOOR - .25, -1.4), (x, FLOOR - .25, 1.4), .2), beam((x, 1.2, -1.45), (x, 5.4, 1.15), .12)]
    return dict(parts=ps + move(lantern(1.2), -3.7, 5.8, 1.5), whole=True, **rest("stairs", 900, [8, 7, 6]))


# --- Necropolis: black stone, iron and red glass --------------------------------------------------------------------------------
def spike(p, q, r, strip="trim", segs=4):
    """Straight thorn from p to q."""
    return tube([p, tuple(np.array(p) * .4 + np.array(q) * .6), q], [r, r * .5, .012], segs, strip, smooth=0, core="core")


def claw(pts, r, strip="trim", segs=5):
    return tube(pts, np.linspace(1, .04, len(pts)) ** .8 * r, segs, strip, smooth=0, core="core")


def lancet(w, h, t=.16):
    """Narrow red window in a pointed frame, origin at the bottom middle."""
    ps = arch_ring(w / 2, 0, h * .62, h, -.1, .22, t, 8) + [arch(w / 2, 0, h * .62, h, -.12, .07, "glass", 8), box(-w / 2 - t * 1.5, w / 2 + t * 1.5, -.22, 0, -.1, .34, "trim", core="trim")]
    if w > 1.3:  # tracery: two narrow lights and a ring over them
        q = w / 4
        ps += [p for s in (-1, 1) for p in move(arch_ring(q - .12, 0, h * .46, h * .62, .0, .16, .1, 4, "metal"), s * q)] + [hoop((0, h * .74, .1), q * .72, .07, "metal", 10)]
        return ps + [box(-w / 2, w / 2, h * k - .04, h * k + .04, .0, .13, "metal", core="metal") for k in (.16, .32)]
    return ps + ([box(-.045, .045, 0, h * .84, .0, .14, "metal")] if w > .8 else [])


def n_wall_parts(x0, x1, plain=False):
    ps, n = [wall_body(x0, x1)], int(round((x1 - x0) / 2))
    for i in range(2 * n):  # battlements like a row of teeth
        x, k = x0 + .5 + i, (1.75, 1.05)[i % 2] * u(.9, 1.12)
        ps.append(prism([(x - .42, 6.9), (x + .42, 6.9), (x + .3, 6.95 + k * .55), (x + u(-.08, .08), 6.95 + k), (x - .3, 6.95 + k * .55)], 1.52, 2.03, "z", "trim", core="core"))
    for i in range(n):  # iron thorns under the edge
        x = x0 + 1 + 2 * i
        ps += [claw([(x + s * .5, 5.4, 1.9), (x + s * .5, 5.15, 2.7), (x + s * .5, 5.5, 3.3)], .10, "metal", 4) for s in (-1, 1)]
        if not plain:
            ps += move(arch_ring(.55, 1.3, 3.2, 4.4, -.05, .14, .16, 6), x, 0, 1.6) + [arch(.55, 1.3, 3.2, 4.4, 1.5, 1.63, "core", 6).move(x)]
    return ps


N_BITES = [((.8, 7.0, 1.4), 1.5), ((-1.1, 3.6, 2.1), 1.0)]


def n_wall():
    return dict(parts=n_wall_parts(-2, 2), **rest("wall", 4000, [4, 8.8, 6], [walk(-2, 2)], N_BITES))


def n_wall_window():
    ps = n_wall_parts(-2, 2, True) + move(lancet(1.0, 2.6), 0, 1.7, 1.62)
    for x in (-1.45, 1.45):  # buttress that ends in a thorn
        ps += [prism([(1.5, 0), (3.0, 0), (2.7, 2.2), (2.35, 4.4), (1.5, 5.2)], x - .3, x + .3, "x", ["big", "big", "stone", "trim", "stone"], "stone"), claw([(x, 3.9, 2.4), (x, 6.4, 2.75), (x, 8.4, 2.5), (x, 10.2, 1.9)], .34, segs=4)]
    return dict(parts=ps, **rest("wall", 4400, [4, 10, 6], [walk(-2, 2)], N_BITES))


def n_stairs():
    n, x0, run, rise, z0, z1 = 16, -3.7, .4, FLOOR / 16, -3.6, -1.55
    x2 = x0 + run * 15
    pts, m = [(3.9, 0), (3.9, FLOOR)], ["stone", "floor"]
    for i in range(n - 1, 0, -1):
        pts += [(x0 + run * i, rise * (i + 1)), (x0 + run * i, rise * i)]
        m += ["trim", "floor"]
    pts, m = pts + [(x0, rise), (x0, 0)], m + ["trim", "big"]
    ps = n_wall_parts(-4, 4) + carve([prism(pts, z0, z1, "z", m, "stone")], [arch(1.0, -1, 1.7, 3.2, z0 - 1, z0 + 1.3).move(2.4)], "core") + move(arch_ring(1.0, 0, 1.7, 3.2, z0 - .1, z0 + .1, .22), 2.4)
    for i, x in enumerate(np.linspace(x0 + .2, 3.7, 9)):  # iron rail
        y = min(FLOOR, max(rise, (x - x0) / run * rise))
        ps.append(spike((x, y - .1, z0 + .1), (x, y + 1.25, z0 + .1), .06, "metal"))
    ps += [tube([(x0 + .1, 1.0, z0 + .1), (x2, FLOOR + .85, z0 + .1), (3.8, FLOOR + .85, z0 + .1)], .045, 4, "metal", core="metal")]
    return dict(parts=ps, **rest("stairs", 5000, [8, 8.8, 9], [walk(-4, 4)], [((-2.2, 7.0, 1.3), 1.6), ((1.0, 3.0, 2.2), 1.2)], piece=11))


def needle(r, y0, y1, h, wins=(), fins=4, segs=8, tilt=0.0, turn=0.0):
    """Thin tower: wide corbelled head, thorns around the eaves, a roof drawn out to a point with a bat on it."""
    ps = [lathe([(r * 1.12, y0, "stone"), (r, y0 + r), (r * .93, y1 - r * 2.2, "trim"), (r * 1.38, y1 - r * .7, "stone"), (r * 1.38, y1, "trim"), (0, y1)], segs, "stone", smooth=0),
          lathe([(r * 1.3, y1 - .2, "trim"), (r * 1.62, y1 - .05), (r * 1.05, y1 + h * .10), (r * .62, y1 + h * .28), (r * .34, y1 + h * .52), (r * .13, y1 + h * .78), (0, y1 + h)], segs, "roof", mode="cone", smooth=0, core="wood"),
          tube([(0, y1 + h * .94, 0), (0, y1 + h + r * .9 + .8, 0)], [.09, .03], 4, "metal", core="metal")]
    for i in range(fins):
        a = 360 / fins * i + 45
        ps.append(claw([polar(r * 1.3, y1 - r * 1.0, a), polar(r * 1.85, y1 + r * .6, a), polar(r * 1.75, y1 + r * 2.6, a), polar(r * 1.45, y1 + r * 4.0, a)], r * .24, segs=4))
    for y in wins:
        ps += [p for a in (0, 90, 180, 270) for p in move(lancet(min(1.5, r * .5), min(3.6, r * 1.6)), *polar(r * .95, y, a), yaw=a)]
    ps += [lathe([(r * 1.03, y, "trim"), (r * 1.06, y + .3)], segs, "trim", core="trim", smooth=0) for y in np.arange(y0 + 6, y1 - r * 2.4, 9)]
    return move(ps, r=rot((np.cos(turn), 0, np.sin(turn)), tilt)) if tilt else ps


def bat(s=1.0):
    return move([prism([(0, -.25), (.25, .1), (.9, .45), (1.9, .25), (1.5, -.1), (1.1, .02), (.8, -.3), (.45, -.12), (0, -.5), (-.45, -.12), (-.8, -.3), (-1.1, .02), (-1.5, -.1), (-1.9, .25), (-.9, .45), (-.25, .1)][::-1], -.03, .03, "z", "metal", core="metal", shade=.4)], s=s)


def n_gate():
    body = prism([(-3.0, 0), (2.6, 0), (2.35, 1.2), (2.3, FLOOR), (-3.0, FLOOR)], -6, 6, "x", ["big", "big", "stone", "floor", "stone"], "core")
    ps = carve([body], [arch(GW, -1, GS, GA, -9, 9, n=10)], "stone") + [p for i in range(3) for p in arch_ring(GW + .32 * i, 0, GS, GA + .3 * i, 2.1 + .3 * i, 2.6 + .32 * i, .34, 10)] + arch_ring(GW, 0, GS, GA, -3.14, -2.9, .40, 10)
    ps += [box(-6, 6, FLOOR, 6.16, -3.05, -2.72, "trim", core="trim")]
    # steep gable with a red eye over the gate
    ps += [prism([(-3.1, 5.6), (3.1, 5.6), (2.3, 9.0), (0, 15.5), (-2.3, 9.0)], 1.5, 3.0, "z", "stone", core="core")] + [beam((s * 3.3, 5.6, 3.1), (0, 16.2, 3.1), .5, .4, "trim", core="trim") for s in (-1, 1)] + [spike((0, 15.4, 2.6), (0, 19.0, 2.6), .3)]
    ps += [lathe([(0, 0, "trim"), (1.25, 0, "trim"), (1.25, .35, "trim"), (.95, .35, "glass"), (0, .35)], 12, "trim", core="trim").move(0, 9.4, 2.8, r=rot((1, 0, 0), 90))] + [beam((np.cos(a) * 1.1, 9.4 + np.sin(a) * 1.1, 3.2), (-np.cos(a) * 1.1, 9.4 - np.sin(a) * 1.1, 3.2), .09, strip="metal", core="metal") for a in np.arange(4) * np.pi / 4]
    ps += [claw([(x, 5.7, 2.9), (x, 5.0, 3.1), (x, 4.5 - abs(x) * .35, 3.0)], .13, "metal", 4) for x in np.linspace(-1.9, 1.9, 7)] + [p for x in (-1.0, 1.0) for p in move(lancet(.6, 2.0), x, 11.0 if False else 6.6, 3.0)]
    for s in (-1, 1):
        ps += move([lathe([(2.3, 0, "big"), (1.95, 2.0), (1.85, 4)], 8, "stone", smooth=0)] + needle(1.75, 1.5, 15 + 2.5 * s, 14, (6.0, 10.5)), s * 4.45, 0, 2.6)
        ps += [claw([(s * 6.2, y, 3.2), (s * 7.6, y + .8, 4.6), (s * 7.4, y + 2.6, 5.4)], .3) for y in (2.2, 5.0)]
    return dict(parts=ps, keep_out=2.3, opening=[2 * GW, GA], **rest("gatehouse", 8000, [12, 31, 10], [walk(-6, 6, -2.72, .65)], [((4.4, 12.6, 3.6), 2.4), ((-2.0, 8.4, 2.6), 1.7)], 2.1, 16))


def n_tower():
    """Thorn tower on a spur of the wall: an open floor between stone claws that carry a needle roof."""
    ps = [lathe([(5.0, -2, "big"), (4.5, .4, "big"), (4.0, 2.2), (3.85, 4.6, "trim"), (4.25, 5.6, "trim"), (4.25, FLOOR, "floor"), (0, FLOOR)], 10, "stone", smooth=0)]
    for i in range(6):
        a = 60 * i + 30
        ps.append(tube([polar(3.85, 5.6, a), polar(4.3, 7.4, a), polar(4.35, 9.0, a), polar(3.5, 10.8, a), polar(2.6, 11.8, a)], [.46, .36, .32, .36, .42], 5, "trim", smooth=0, core="core"))
        ps.append(claw([polar(4.1, 5.2, a), polar(5.6, 6.6, a), polar(6.0, 8.8, a), polar(5.5, 11.0, a)], .36))
        ps.append(claw([polar(4.4, 1.4, a + 30), polar(5.9, 2.2, a + 30), polar(6.5, 4.0, a + 30)], .4))
    ps += [lathe([(2.9, 11.3, "trim"), (4.0, 11.6), (2.6, 13.4), (1.7, 17.5), (1.0, 23), (.4, 30), (0, 37)], 10, "roof", mode="cone", smooth=0, core="wood"), tube([(0, 36, 0), (0, 39, 0)], [.1, .03], 4, "metal", core="metal")]
    ps += [lathe([(0, 9.0, "metal"), (.5, 9.4, "metal"), (.6, 9.8, "metal"), (0, 9.7)], 8, "metal"), lathe([(.36, 9.75), (.42, 10.1), (0, 11.0)], 6, "glow", smooth=0), tube([(0, 10.9, 0), (0, 12, 0)], .05, 4, "metal", core="metal")]
    return dict(parts=ps + move(bat(1.1), .9, 33.5, .3, yaw=20) + [p for a in (0, 120, 240) for p in move(needle(.55, 0, 3.4, 6.5, (), 0, 6), *polar(3.3, 11.4, a))], **rest("tower", 7000, [9, 39, 9], [], [((2.6, 12.0, 2.0), 2.4), ((-3, 4, 3), 1.6)], 2.4, 16))


def n_pier():
    ps = [lathe([(3.3, -1, "big"), (2.9, .8, "big"), (2.7, 2.0), (2.6, 5.2, "trim"), (2.85, 5.7, "trim"), (2.85, FLOOR, "floor"), (0, FLOOR)], 9, "stone", smooth=0)]
    return dict(parts=ps + [claw([polar(2.6, 4.8, a), polar(3.6, 6.4, a), polar(3.6, 8.8, a), polar(3.0, 11.0, a)], .4) for a in (-26, 26)], **rest("wall", 4400, [6, 11, 6]))


def n_tomb():
    """Family tomb like a tiny chapel."""
    pieces.R = "N"
    ps = [box(-2.5, 2.5, -.6, .4, -2.9, 2.9, "big", top="floor"), box(-2.0, 2.0, .3, 3.0, -2.4, 2.1, "stone"), box(-2.2, 2.2, 2.9, 3.2, -2.6, 2.7, "trim", core="trim")]
    ps += [prism([(-2.4, 3.1), (2.4, 3.1), (1.5, 4.3), (0, 7.2), (-1.5, 4.3)], -2.5, 2.6, "z", ["trim", "roof", "roof", "roof", "roof"], "stone", core="core"), spike((0, 7.0, 2.4), (0, 8.8, 2.4), .14, "metal"), box(-.4, .4, 7.95, 8.1, 2.34, 2.46, "metal")]
    ps += [lathe([(.3, .3, "trim"), (.2, .6), (.18, 2.6, "trim"), (.3, 2.95)], 6, "trim", smooth=0).move(x, 0, 2.45) for x in (-1.8, 1.8)] + move(lancet(1.3, 2.4), 0, .4, 2.1) + move(lancet(.6, 1.3), 0, 4.0, 2.55)
    ps += [claw([(s * 2.3, 3.0, 2.5), (s * 2.9, 3.9, 2.8), (s * 2.7, 5.2, 2.7)], .18) for s in (-1, 1)] + [box(-1.2, 1.2, -.6, .2, 2.8, 3.4, "trim", top="floor", core="trim")]
    return dict(parts=ps, **rest("house", 900, [5, 8.8, 6], [], [((1, 5, 1), 1.6)]))


def n_crypt():
    ps = [lathe([(2.9, -.6, "big"), (2.8, .5, "floor"), (2.2, .5), (2.1, 4.0, "trim"), (2.6, 4.6, "trim"), (2.6, 4.9), (0, 4.9)], 8, "stone", smooth=0), lathe([(2.4, 4.8), (1.5, 6.2), (.9, 8.2), (.35, 10.5), (0, 12.5)], 8, "roof", mode="cone", smooth=0, core="wood")]
    ps += [claw([polar(2.4, 4.2, a), polar(3.2, 5.4, a), polar(3.0, 7.2, a)], .24) for a in range(0, 360, 45)] + [p for a in (0, 90, 180, 270) for p in move(lancet(.8 if a else 1.3, 2.4), *polar(2.05, .6 if a == 0 else 1.2, a + 22.5 * 0), yaw=a)]
    return dict(parts=ps, **rest("house", 900, [5.4, 12.5, 5.4], [], [((1, 6, 1), 1.6)]))


def mound(w=.75, l=1.1):
    return lathe([(0, -.2), (1, -.18), (.8, .1), (.4, .2), (0, .22)], 8, "core", smooth=80, squash=(w, l), jitter=.08, rng=rng(), core="core").move(0, 0, l + .15)


def n_stone():
    s = [prism([(-.5, -.3), (.5, -.3), (.48, 1.05), (.36, 1.38), (0, 1.55), (-.36, 1.38), (-.48, 1.05)], -.12, .12, "z", "trim", core="trim"), box(-.3, .3, .55, .62, .1, .145, "metal", shade=.5), box(-.22, .22, .75, .82, .1, .145, "metal", shade=.5), box(-.62, .62, -.3, .12, -.22, .24, "big")]
    return dict(parts=move(s, r=rot((1, 0, .5), -7)) + [mound()], whole=True, **rest("grave", 50, [1.2, 1.6, 2.5]))


def n_cross():
    s = [box(-.13, .13, -.3, 2.5, -.11, .11, "trim", (.8, .9), core="trim"), box(-.72, .72, 1.62, 1.86, -.1, .1, "trim", core="trim"), box(-.5, .5, -.3, .3, -.36, .36, "big", (.8, .8))]
    s += [beam((np.cos(a) * .42, 1.74 + np.sin(a) * .42, 0), (np.cos(a + .8) * .42, 1.74 + np.sin(a + .8) * .42, 0), .1, .12, "trim", core="trim") for a in np.arange(8) * np.pi / 4]
    return dict(parts=move(s, r=rot((.3, 0, 1), 6)) + [mound(.7, 1.0)], whole=True, **rest("grave", 50, [1.5, 2.5, 2.5]))


def n_slab():
    ps = [box(-.75, .75, -.3, .55, -.2, 2.1, "stone", (.94, .96)), box(-.86, .86, .55, .76, -.32, 2.2, "trim", core="trim"), prism([(-.6, .7), (.6, .7), (.4, 2.0), (0, 2.7), (-.4, 2.0)], -.55, -.32, "z", "trim", core="trim"), box(-.7, .7, -.3, .75, -.6, -.25, "big")]
    for x, z, h in ((-.55, 1.9, .28), (.5, 1.95, .2), (.6, .1, .34)):
        ps += [lathe([(.07, .74, "plaster"), (.06, .74 + h)], 5, "plaster", smooth=0).move(x, 0, z), lathe([(0, .74 + h), (.05, .8 + h), (0, .95 + h)], 4, "glow", smooth=0).move(x, 0, z)]
    return dict(parts=ps, whole=True, **rest("grave", 60, [1.8, 2.7, 2.8]))


def n_dead_tree():
    ps, g = [], rng()

    def limb(p, d, l, w, k):
        d = norm(d); m = p + d * l * .5 + g.normal(0, .09, 3) * l; q = p + d * l
        ps.append(tube([p, m, q], [w, w * .8, w * .55 if k else .01], 6 if k > 2 else 4, "log"))
        if k:
            for _ in range(3 if k > 2 else 2):
                limb(q, d + g.normal(0, .55, 3) + UP * .08, l * g.uniform(.62, .85), w * .55, k - 1)
    limb(np.array((0, -.3, 0.)), np.array((.14, 1, .05)), 2.4, .42, 4)
    ps += [tube([polar(1.5, -.3, a), polar(.7, .2, a + 8), polar(.2, 1.1, a)], [.04, .15, .2], 5, "log") for a in (20, 95, 170, 240, 310)]
    return dict(parts=ps, whole=True, **rest("tree", 100, [6, 8, 6]))


def n_bridge():
    """Eight metres of arched bridge that falls 1.07 m towards +X, on a pier that reaches far down."""
    k, d = -7.46 / 56, 21.0
    top = lambda x: k * x
    und = [(x, y + top(x)) for x, y in arch_pts(2.75, -7.5, -1.5, 10)]
    pts = [(4, -d), (4, top(4)), (-4, top(-4)), (-4, -d), (-2.75, -d)] + [(x, y) for x, y in und][::-1] + [(2.75, -d)]
    ps = [prism(pts, -2.55, 2.55, "z", ["big", "floor", "big", "big"] + ["stone"] * (len(und) + 1) + ["big"], "stone")]
    for s in (-1, 1):
        a, b = sorted((s * 2.1, s * 2.7))
        ps.append(prism([(4, top(4) - .5), (4, top(4) + .75), (-4, top(-4) + .75), (-4, top(-4) - .5)], a, b, "z", ["stone", "trim", "stone", "trim"], "stone", core="stone"))
        for x in (-3, -2, -1, 0, 1, 2, 3):
            ps.append(spike((x, top(x) + .6, s * 2.4), (x, top(x) + (1.7 if x % 2 else 1.35), s * 2.4), .16))
        a, b = sorted((s * 2.5, s * 2.72))
        out = [(x * 1.14, y + .4 * max(0, (y + 8) / 6.5)) for x, y in und]
        ps += [prism([und[i], und[i + 1], out[i + 1], out[i]], a, b, "z", "trim", core="trim") for i in range(len(und) - 1)]
        ps += [prism([(s * 2.4, -d), (s * 4.0, -d), (s * 3.5, -9), (s * 2.95, -3.4), (s * 2.4, -2.6)], 3.0, 4.0, "x", ["big", "stone", "stone", "trim", "stone"], "stone").move(0, 0, 0)]
        # lantern pillar with a thin roof
        y, z = top(4), s * 2.6
        ps += move([box(-.42, .42, -1, 2.3, -.42, .42, "trim", (.85, .85), core="trim"), box(-.27, .27, 2.3, 3.0, -.27, .27, "glass"), lathe([(.62, 2.95, "trim"), (.5, 3.15), (.2, 4.6), (0, 6.6)], 4, "roof", mode="cone", smooth=0)], 3.55, y, z)
    return dict(parts=ps, whole=True, **rest("bridge", 9000, [8, 28, 7]))


def n_inside(ps):
    """Opens the castle: hall with a throne and two stairs, gallery, library, attic, and the winding stairs of the great tower to its balcony."""
    top, c = 64.0, (-13, -17)
    cuts = [box(*b, "stone") for b in (
        (-31, 29, .25, 16.3, -25, -7), (-6.6, 6.6, .25, 16.3, -8, -5.2), (-28.6, -21.4, .25, 16.3, -8, -5.8), (18.8, 25.2, .25, 14.0, -8, -5.8),  # hall and its bays
        (-19, 17, 17.2, 30.2, -23, -10), (6, 13.5, 16, 17.6, -23.2, -20.2),  # library, stairs to it
        (-17, 0, 31.3, 40.3, -22, -12), (-13.2, -5.5, 30, 31.6, -21.9, -19.3),  # attic, stairs to it
        (-15.2, -13.6, 17.2, 20, -11, -7.5), (14.6, 16.2, 17.2, 20, -11, -7.5))]  # doors to the terrace in front
    cuts += [arch(2.0, .25, 3.0, 5.0, -9, -3.4, "stone", 8)]
    glass = {"glass"}
    # The panes of the hall's windows glow inwards as well.
    cuts += [arch(.5 if y > 20 else .82, y, y + h * .62, y + h, 0, 3, "stone", 8).move(x, 0, z, yaw=a) for x, y, h, z, a in
             [(x, 6.5, 6.0, -8.5, 0) for x in (-18, -13.5, 13.8, 17.1)] + [(x, 5.0, 7.5, -23.5, 180) for x in np.arange(-27, 29, 7.4)] + [(x, 21, 4.6, -21.5, 180) for x in (-16, -12, 5, 14)] + [(x, 33, 4.2, -20.5, 180) for x in (-14, -9, -4)]]
    ps = [q for p in ps for q in ([p] if set(p.m) <= glass or not p.closed else carve([p], cuts, "stone"))]
    # gallery around the hall, two stairs beside the throne
    g = 8.2
    ps += [box(*b, g - .4, g, *z, "floor", core="trim") for b, z in (((-31, 29), (-25, -19)), ((-31, -12), (-19, -7)), ((12, 29), (-19, -7)))]
    ps += balustrade((-7.8, -19), (7.8, -19), g) + balustrade((-12, -18.8), (-12, -7.2), g) + balustrade((12, -18.8), (12, -7.2), g)
    for s in (-1, 1):
        ps += flight((s * 9.9, .25, -8.6), (s * 9.9, g, -19), 3.6)
        ps += [q for x, z in ((12, -19), (12, -13), (22, -15), (7.6, -19)) for q in pillar(s * x, z, .25, g - .4, .42)] + [q for x, z in ((12, -13), (22, -17)) for q in pillar(s * x, z, g, 16.3, .38)]
        ps += [q for z in (-10, -14.5) for q in [lathe([(.4, .25, "metal"), (.08, .4), (.06, 1.7), (.3, 1.8), (.3, 1.9)], 6, "metal", core="metal").move(s * 3.6, 0, z), flame(1.6).move(s * 3.6, 1.9, z)]]
        ps += move(banner(2.2, 6.0), s * 5.2, 15.6, -24.8)
        ps += [box(s * 25 - 1.0, s * 25 + 1.0, .25, .9, -14 - 1.6, -14 + 1.6, "trim", (.8, .9), core="trim"), box(s * 25 - .8, s * 25 + .8, .9, 1.15, -14 - 1.4, -14 + 1.4, "big", (.7, .85))]  # tombs
    ps += [box(-2.0, 2.0, .2, .29, -21.6, -5.6, "cloth", core="cloth")] + [box(-3.4 + .5 * i, 3.4 - .5 * i, .25, .55 + .3 * i, -24, -19.6 - .5 * i, "big", top="floor") for i in range(3)]
    ps += [box(-1.0, 1.0, 1.15, 1.75, -23.2, -21.9, "trim", core="trim"), box(-1.1, 1.1, 1.15, 4.6, -23.6, -23.1, "trim", (.5, 1), core="trim")] + [claw([(s * 1.0, 1.2, -22.4), (s * 1.5, 2.6, -22.2), (s * 1.2, 5.6, -23.2)], .22, segs=4) for s in (-1, 1)] + [box(s * 1.05 - .16, s * 1.05 + .16, 1.15, 2.3, -23.2, -21.9, "metal", core="metal") for s in (-1, 1)]
    ps += [lathe([(0, 9.8, "metal"), (1.6, 10.6, "metal"), (1.7, 10.8), (0, 10.9)], 10, "metal", core="metal").move(0, 0, -12.5), tube([(0, 10.8, -12.5), (0, 16.4, -12.5)], .06, 4, "metal")] + [flame(1.5).move(1.5 * np.sin(a), 10.85, -12.5 + 1.5 * np.cos(a)) for a in np.arange(8) * TAU / 8]
    # library
    ps += flight((17, g, -21.7), (6, 17.25, -21.7), 2.6) + balustrade((6.4, -20.1), (13.5, -20.1), 17.2) + balustrade((13.6, -22.9), (13.6, -20.1), 17.2)
    ps += [box(-19, -.6, 23.9, 24.2, -23, -10, "floor", core="trim")] + balustrade((-.7, -22.8), (-.7, -13.2), 24.2) + flight((8.2, 17.2, -11.5), (-.6, 24.2, -11.5), 2.4)
    for x in (-17.6, -11.0, -4.4):
        ps += [box(x - 1.4, x + 1.4, 17.2, 21.8, -17.2, -16.4, "wood", core="wood")] + [box(x - 1.3, x + 1.3, 17.6 + .85 * i, 18.2 + .85 * i, -17.35, -16.25, ("accent", "cloth", "metal")[i % 3], core="cloth") for i in range(5)]
    ps += [p for x in (-9, 9) for p in pillar(x, -17, 17.2, 30.2, .45)] + [p for x in (4, 12) for p in [box(x - 1.4, x + 1.4, 17.95, 18.1, -16.4, -14.8, "wood", core="wood"), box(x - .2, x + .2, 17.2, 18.0, -15.8, -15.4, "wood"), flame(1.0).move(x, 18.1, -15.6)]]
    # attic with coffins, stairs to the tower
    ps += flight((-4, 24.2, -20.6), (-13, 31.3, -20.6), 2.2) + balustrade((-12.9, -19.2), (-5.6, -19.2), 31.3) + balustrade((-5.5, -21.8), (-5.5, -19.2), 31.3)
    ps += [box(x - .5, x + .5, 31.3, 32.0, -14.6, -12.6, "wood", (1.1, 1.05), core="wood") for x in (-2, -4.2, -6.4)]
    ps += landing(c, 3.8, 7.0, top, 0, 360, rail=True, th=.4)
    ps += [claw([polar(4.4, top - 6, a), polar(6.4, top - 3, a), polar(6.7, top - .3, a)], .5, segs=4).move(c[0], 0, c[1]) for a in range(0, 360, 45)]
    return ps


def rose(x, y, z, r):
    """Round window with stone spokes."""
    ps = [lathe([(0, 0), (r + .5, 0, "trim"), (r + .5, .35, "trim"), (r, .45, "glass"), (0, .3)], 18, "trim", core="trim").move(x, y, z, r=rot((1, 0, 0), 90))]
    ps += [beam((x + np.cos(a) * r * .28, y + np.sin(a) * r * .28, z + .42), (x + np.cos(a) * r, y + np.sin(a) * r, z + .42), .14, .16, "trim", core="trim") for a in np.arange(10) * TAU / 10]
    ps += [hoop((x, y, z + .42), q, .12) for q in (r * .26, r * .62)]
    return ps + [claw([(x + np.cos(a) * (r + .4), y + np.sin(a) * (r + .4), z + .2), (x + np.cos(a) * (r + 1.0), y + np.sin(a) * (r + 1.0), z + .5), (x + np.cos(a + .25) * (r + 1.5), y + np.sin(a + .25) * (r + 1.5), z + .3)], .2, segs=4) for a in np.arange(8) * TAU / 8 + .2]


def skywalk(x0, x1, y, z0, z1, w=.9):
    """Thin arched bridge between two towers."""
    L, yaw = np.hypot(x1 - x0, z1 - z0) / 2, -np.degrees(np.arctan2(z1 - z0, x1 - x0))
    und = [(L * q, y - .5 - L * .55 * q * q) for q in np.linspace(-1, 1, 9)]
    ps = [prism([(L, y), (-L, y)] + und, -w, w, "z", ["floor"] + ["stone"] * 10, "stone", core="stone")]
    for s in (-1, 1):
        ps += [box(-L, L, y, y + .8, s * w - .14, s * w + .14, "trim", core="trim")] + [spike((x, y + .7, s * w), (x, y + 1.8, s * w), .14) for x in np.arange(-L + .8, L - .5, 1.4)]
    return move(ps, (x0 + x1) / 2, 0, (z0 + z1) / 2, yaw=yaw)


def gargoyle(x, y, z, yaw=0, s=1.0):
    """Winged beast that leans out from a ledge."""
    ps = [tube([(0, 0, -.3), (0, .35, .3), (0, .75, 1.0), (0, .85, 1.5)], [.34, .36, .24, .15], 6, "trim", smooth=50, core="trim"), lathe([(0, -.22), (.2, -.05), (.16, .2), (0, .3)], 6, "trim", smooth=50, core="trim").move(0, .95, 1.6)]
    for q in (-1, 1):
        ps += [prism([(q * .1, .5), (q * .7, 1.5), (q * 1.7, 1.9), (q * 1.4, 1.1), (q * 1.0, 1.1), (q * .9, .5), (q * .5, .6)][::-q], -.05, .05, "z", "trim", core="trim").move(0, .1, .2), spike((q * .1, 1.1, 1.55), (q * .22, 1.6, 1.4), .06), tube([(q * .28, .1, .1), (q * .34, -.2, .5), (q * .3, -.35, .7)], [.16, .12, .06], 5, "trim", core="trim")]
        ps.append(lathe([(0, -.05), (.05, 0), (0, .05)], 4, "glow", smooth=0).move(q * .08, 1.0, 1.78))
    return move(ps, x, y, z, yaw=yaw, s=s)


def n_castle():
    """The castle of the vampire lord. Its floor is the top of the crag; the front looks to +Z and ends at z = -3."""
    D = -16
    ps = [box(-32, 30, D, 17, -26, -6, "stone"), box(-33, 31, D, 1.0, -27, -4.6, "big", (.985, .96)), box(-32.3, 30.3, 16.4, 17.1, -26.3, -5.7, "trim", core="trim")]
    ps += [box(-20, 18, 16, 31, -24, -9, "stone"), box(-20.3, 18.3, 30.5, 31.1, -24.3, -8.7, "trim", core="trim"), box(-18, 1, 30, 41, -23, -11, "stone"), box(-18.3, 1.3, 40.6, 41.2, -23.3, -10.7, "trim", core="trim")]

    def roof(x0, x1, z0, z1, y, h, along):
        """Very steep roof; its ridge runs along X or Z."""
        a, b = ((z0, z1), (x0, x1)) if along == "x" else ((x0, x1), (z0, z1))
        m, w = (a[0] + a[1]) / 2, (a[1] - a[0]) / 2 + .7
        o = [(m - w, y - .3), (m + w, y - .3), (m + w * .55, y + h * .36), (m, y + h), (m - w * .55, y + h * .36)]
        return [prism(o, b[0] - .3, b[1] + .3, along, ["trim", "roof", "roof", "roof", "roof"], "stone", core="wood")] + [spike((q, y + h - .4, m) if along == "x" else (m, y + h - .4, q), (q, y + h + 3.4, m) if along == "x" else (m, y + h + 3.4, q), .3) for q in (b[0], b[1])]
    ps += roof(-31, -20, -26, -7, 17, 17, "z") + roof(18, 29, -26, -7, 17, 14, "z") + roof(2, 17, -23, -10, 31, 15, "x") + roof(-17.6, .6, -22.6, -11.4, 41, 14, "x")

    def front(x, w, y0, y1, h, z, wins):
        """Gabled bay that stands out of the facade."""
        q = [box(x - w, x + w, y0, y1, z - 5, z, "stone"), prism([(x - w - .3, y1), (x + w + .3, y1), (x + w * .5, y1 + h * .42), (x, y1 + h), (x - w * .5, y1 + h * .42)], z - 9, z + .2, "z", ["trim", "roof", "roof", "roof", "roof"], "stone", core="wood")]
        q += [beam((x + s * (w + .35), y1 - .2, z + .15), (x + s * w * .52, y1 + h * .42, z + .15), .5, .5, "trim", core="trim") for s in (-1, 1)] + [beam((x + s * w * .52, y1 + h * .42, z + .15), (x, y1 + h + .4, z + .15), .5, .5, "trim", core="trim") for s in (-1, 1)]
        q += [spike((x, y1 + h, z), (x, y1 + h + 4.5, z), .32)] + [claw([(x + s * w, y1 - 1.5, z), (x + s * (w + 1.4), y1 + .8, z + .6), (x + s * (w + 1.2), y1 + 4.2, z + .4)], .4) for s in (-1, 1)]
        return q + [p for wx, wy, ww, wh in wins for p in move(lancet(ww, wh, .24), x + wx, wy, z)]
    ps += front(0, 7.6, D, 20, 15, -4.2, [(-2.5, 6.0, 3.0, 10.5), (2.5, 6.0, 3.0, 10.5)]) + rose(0, 24.2, -4.2, 2.5)
    ps += front(-25, 4.6, D, 21, 16, -4.8, [(0, 9.5, 2.4, 8.5), (0, 22.6, 1.4, 3.4)]) + front(22, 4.2, D, 15, 14, -4.8, [(0, 6.0, 2.2, 7.0)]) + front(10, 3.8, 14, 33, 13, -8.2, [(0, 21.5, 1.8, 7.0)]) + front(-8.5, 4.0, 14, 43, 13, -10.0, [(-1.3, 33, 1.5, 6.5), (1.3, 33, 1.5, 6.5)])
    # portal
    z = -4.2
    ps += [p for i in range(3) for p in arch_ring(2.0 + .4 * i, 0, 3.0, 5.0 + .4 * i, z + .5 - .3 * i, z + 1.0 - .2 * i, .42, 8)] + [box(s * 2.0 - .1, s * 2.0 + .1, .3, 4.0, z + .2, z + 2.0, "wood", core="wood") for s in (-1, 1)]
    ps += [claw([(s * 3.4, 0, z + .6), (s * 4.6, 3.5, z + 1.3), (s * 4.0, 7.0, z + 1.2), (s * 1.0, 8.6, z + .9)], .55) for s in (-1, 1)]
    # windows and buttresses of the long walls, front, sides and back
    for x in (-18, -13.5, 13.8, 17.4 - .3):
        ps += move(lancet(1.5, 6.0), x, 6.5, -6)
    for x in (-15.8, -11, 12.0, 16.0, 27.4):
        ps += [prism([(-6.2, D), (-3.4, D), (-4.0, 3), (-4.7, 10), (-6.2, 13)], x - .5, x + .5, "x", ["big", "big", "stone", "trim", "stone"], "stone"), claw([(x, 9, -4.9), (x, 14, -4.3), (x, 19, -4.6), (x, 23, -5.4)], .62, segs=4)]
    for x in np.arange(-27, 29, 7.4):
        ps += move(lancet(1.7, 7.5), x, 5.0, -26, yaw=180) + [prism([(-25.8, D), (-29.5, D), (-28.6, 2), (-27.6, 10), (-25.8, 14)], x + 3.2, x + 4.2, "x", ["big", "big", "stone", "trim", "stone"], "stone"), claw([(x + 3.7, 9, -27.4), (x + 3.7, 15, -28.2), (x + 3.7, 22, -27.2)], .6, segs=4)]
    ps += [p for z in (-21, -16, -11) for q, s in ((30, 1), (-32, -1)) for p in move(lancet(1.5, 6.0), q, 6, z, yaw=90 * s)] + [p for x in (-16, -12, 5, 14) for p in move(lancet(1.2, 4.6), x, 21, -24, yaw=180)] + [p for x in (-14, -9, -4) for p in move(lancet(1.1, 4.2), x, 33, -23, yaw=180)]
    for x in np.arange(-31, 30, 1.9):  # teeth on the roofs' edge
        if abs(x) > 8.2 and not -30 < x < -20 and not 17.4 < x < 26.6:
            ps.append(spike((x, 17, -6), (x, u(18.6, 19.6), -6), .34))
        ps.append(spike((x, 17, -25.9), (x, u(18.6, 19.6), -25.9), .34))
    # towers, all a little out of true
    for x, z, a in (
                    (24, -20, dict(r=2.3, y0=12, y1=38, h=24, wins=(26,), tilt=2.4, turn=.2)),
                    (-20, -24, dict(r=1.7, y0=14, y1=48, h=24, wins=(34, 41), tilt=2.2, turn=2.6)), (1.5, -11.5, dict(r=1.5, y0=28, y1=50, h=22, wins=(41,), tilt=2.6, turn=.4)),
                    (8.8, -5.6, dict(r=1.05, y0=17, y1=31, h=17, wins=(24,), tilt=1.5, turn=.9)), (-8.9, -5.6, dict(r=1.05, y0=17, y1=28, h=16, wins=(22,), tilt=1.8, turn=4.4)), (-20.2, -6.6, dict(r=1.1, y0=17, y1=37, h=19, wins=(30,), tilt=1.6, turn=2.9)), (17.6, -6.4, dict(r=.95, y0=17, y1=26, h=14, wins=(), tilt=2.2, turn=5.2))):
        a = dict(a); base = a["y0"]
        q = needle(a["r"], 0, a["y1"] - base, a["h"], [w - base for w in a["wins"]], 4, 8, a["tilt"], a["turn"])
        ps += move(q, x, base, z)
        if base > 0:
            ps += [lathe([(.1, -a["r"] * 2.2, "trim"), (a["r"] * 1.12, 0, "stone"), (a["r"] * 1.12, .3)], 8, "stone", smooth=0).move(x, base, z)]
    import towers as TW
    main, right = (-13, -17), (30.5, -9)
    ways, near, far, free = {}, [], [], []
    for name, at, r, y0, y1, h, ri, y, deg, stops, enter in (
            ("Vampire's castle", main, 4.6, 36, 76, 46, 3.0, 31.3, 160, ((38, TW.side(main, (-31, -25)), 5.6), (57, TW.side(main, (7, -20)), 1), (64, 90, 1)), False),
            ("Tower of bats", (-32, -8), 3.4, D, 34, 32, 2.2, .3, 125, ((18, None, 0),), True), ("Tower of thorns", right, 3.8, D, 52, 45, 2.6, .3, 235, ((20, None, 0), (40, TW.side(right, (14.5, -13)), 1)), True),
            ("Tower of ravens", (14.5, -13), 2.5, 26, 55, 28, 1.65, 40, TW.side((14.5, -13), right), (), True), ("Tower of dust", (7, -20), 2.4, 28, 67, 30, 1.6, 57, TW.side((7, -20), main), (), True),
            ("Tower of whispers", (-31, -25), 3.0, D, 46, 28, 2.0, 38, TW.side((-31, -25), main), (), True)):
        body, more, s = TW.needle_tower(r, y0, y1, h, ri, y, deg, stops=[(a, d, bool(o)) for a, d, o in stops], c=at, enter=enter, wins=() if enter and y < 1 else tuple(q for q in range(y0 + 8, int(y) - 4, 12)))
        if name[0] == "V":
            more = more + [p for a in (20, 100, 290) for p in pillar(-13 + 4.1 * np.sin(np.radians(a)), -17 + 4.1 * np.cos(np.radians(a)), 31.3, 36.6, .4)]
        elif y0 > 0:
            body += [lathe([(.1, -r * 2.2, "trim"), (r * 1.12, 0, "stone"), (r * 1.12, .3)], 8, "stone", smooth=0).move(at[0], y0, at[1])]
        if name[0] == "V":
            s.cuts += [door(main, a, 2, 8, 64, 1.5, 2.8) for a in (0, 180, 270)]
        near, far, free = near + carve(body, s.cutters(), "stone") + s.ps + more, far + body + more, free + s.cutters()
        ways[name] = s.way()
    ways["Vampire's castle"] = [[0, .3, -1], [0, .3, -7], [9.9, .3, -7.7], [9.9, 8.2, -19.8], [18.4, 8.2, -19.8], [18.4, 8.2, -21.7], [5, 17.2, -21.7], [4.6, 17.2, -18.5], [8, 17.2, -18], [9.6, 17.2, -11.5], [-2, 24.2, -11.5], [-2.4, 24.2, -20.6], [-14.4, 31.3, -20.6]] + ways["Vampire's castle"]
    closed = list(ps)
    ps = [q for p in n_inside(ps) for q in (carve([p], free, "stone") if p.closed else [p])]
    done = len(ps)
    ps += TW.between(main, 4.2, (7, -20), 2.1, 57) + TW.between((14.5, -13), 2.1, right, 3.3, 40) + TW.between((-31, -25), 2.6, main, 4.2, 38)
    ps += [p for x, y, z in ((-7.6, 17.2, -4.2), (7.6, 17.2, -4.2), (-29.6, 17.4, -4.8), (-20.4, 17.4, -4.8), (17.8, 14.6, -4.8), (26.2, 14.6, -4.8), (-12.5, 31.1, -9), (-4.4, 31.1, -9), (13.8, 31.1, -8.4)) for p in gargoyle(x, y, z, 0, 1.25)]
    for lo, hi in ((-19.6, -8.4), (8.4, 17.2)):  # blind arcade under the eaves
        ps += [p for x in np.arange(lo + .6, hi - .5, 1.2) for p in move(arch_ring(.42, 13.6, 14.9, 15.9, -.05, .2, .16, 4), x, 0, -6)] + [box(lo, hi, 13.35, 13.6, -6.05, -5.65, "trim", core="trim")]
    import decor
    for s in (-1, 1):
        ps += move(decor.plinth(.8, 2.2) + move(decor.figure("reaper"), 0, 2.2, 0, s=1.5), s * 5.6, .1, -2.7) + [lathe([(.1, 4.6, "metal"), (.5, 5.0, "metal"), (0, 5.0)], 6, "metal", smooth=0).move(s * 3.4, 0, -3.0), flame(2.2).move(s * 3.4, 5.0, -3.0), tube([(s * 3.4, 0, -3.0), (s * 3.4, 4.7, -3.0)], [.12, .08], 5, "metal", core="metal")]
    # a hanging walk between two towers, and bats
    ps += [prism([(-.4, 0), (.4, 0), (.4, .7), (-.4, .7)], -12, -1, "x", "stone").move(26, 24.5, -12.5)]
    ps += [p for x, y, z, s, a in ((-20, 96, -10, 1.6, 20), (-8, 106, -14, 1.3, -30), (-24, 76, -6, 1.2, 50), (22, 70, -4, 1.5, -20), (36, 78, -10, 1.2, 35), (4, 82, -8, 1.1, 0), (12, 64, 0, 1.0, -40), (-36, 62, -4, 1.3, 15), (30, 58, 2, .9, 60), (-3, 66, 2, 1.0, 25)) for p in move(bat(s), x, y, z, yaw=a)]
    return TW.whole(ps + near, closed + ps[done:] + far, ways, [66, 124, 28], "keep")


ELF = {"B01": ("Spike wall", e_wall), "B02": ("Shield wall", e_wall_shield), "B04": ("Spike wall with stairs", e_stairs), "B05": ("Living gate", e_gate), "B06": ("Gate doors", gate), "B07": ("Lantern post", e_post), "B08": ("Lookout", e_lookout),
       "B11": ("Lodge", e_lodge), "B12": ("Leaf-hat house", e_tower_house), "B13": ("Twin house", e_twin_house), "B18": ("Great tree", e_great_tree), "B20": ("Giant tree", e_tree), "B21": ("Hanging bridge", e_bridge), "B22": ("Tree stairs", e_spur)}
UNDEAD = {"B01": ("Black wall", n_wall), "B02": ("Red window wall", n_wall_window), "B04": ("Black stairs", n_stairs), "B05": ("Black gate", n_gate), "B06": ("Gate doors", gate), "B07": ("Thorn tower", n_tower), "B08": ("Thorn pier", n_pier),
          "B11": ("Family tomb", n_tomb), "B12": ("Crypt", n_crypt), "B13": ("Gravestone", n_stone), "B14": ("Grave cross", n_cross), "B16": ("Slab with candles", n_slab), "B17": ("Dead tree", n_dead_tree), "B18": ("Vampire's castle", n_castle), "B21": ("Arched bridge", n_bridge)}
