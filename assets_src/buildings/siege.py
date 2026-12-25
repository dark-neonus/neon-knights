"""Siege engines, facing +Z. `nodes` maps a moving part to (parts, pivot, parent); `motion` tells how code should turn it, in degrees around the pivot."""
import numpy as np
from kit import *
from pieces import flame, gable, pennant, horn


def wheel(x, y, z, r=.6, w=.2):
    s = np.sign(x)
    ps = [lathe([(r * .86, -w / 2, "wood"), (r, -w / 2, "metal"), (r, w / 2, "wood"), (r * .86, w / 2)], 14, "wood", core="wood", smooth=0), lathe([(.17, -w * .9), (.13, w * 1.1)], 8, "metal", core="wood")]
    ps += [box(-.08, .08, -w / 2 - .04, w / 2 + .04, -r * .84, r * .84, "wood", mode="beam", core="wood").move(yaw=a) for a in (0, 90)]
    return move(ps, x, y, z, r=rot((0, 0, 1), -90 * s)), (x, y, z)


def stone(c, r, seed=3):
    return lathe([(0, -1), (.8, -.55), (1, .1), (.7, .75), (0, 1)], 8, "big", smooth=0, jitter=.08, rng=np.random.default_rng(seed)).move(*c, s=r)


def rope(a, b, r=.035):
    return tube([a, b], r, 4, "thatch", core="thatch")


def catapult():
    f = [beam((x, .8, -2.7), (x, .8, 2.6), .34, .36) for x in (-.95, .95)] + [beam((-1.2, .8, z), (1.2, .8, z), .28) for z in (-2.45, -1.2, 1.1, 2.35)]
    for x in (-.95, .95):
        f += [beam((x, .9, .55), (x, 3.0, .55), .32), beam((x, .95, 2.2), (x, 2.6, .68), .22), beam((x, .95, -1.0), (x, 2.0, .42), .2), box(x - .2, x + .2, 1.75, 2.0, .36, .74, "metal"), box(x - .22, x + .22, .55, 1.1, -.38, .22, "metal")]
    f += [beam((-1.25, 3.0, .55), (1.25, 3.0, .55), .34), tube([(-.55, 2.98, .40), (.55, 2.98, .40)], .22, 8, "cloth", core="cloth"), tube([(-1.2, .95, -.1), (1.2, .95, -.1)], [.24, .24], 8, "thatch", core="thatch")]
    f += [tube([(x, .62, z), (x * 1.5, .62, z)], .09, 6, "metal") for x in (-1, 1) for z in (-1.8, 1.7)]
    d = np.array([0, np.sin(np.radians(14)), -np.cos(np.radians(14))])  # cocked: almost flat, towards the back
    p = np.array([0, .95, -.1])
    end = p + d * 3.1
    arm = [beam(p - d * .25, end, .26, w1=.17), box(-.17, .17, -.12, .12, -.16, .16, "metal").move(*(p + d * 1.2)), box(-.15, .15, -.12, .12, -.13, .13, "metal").move(*(p + d * 2.2)),
           lathe([(0, 0), (.42, .06), (.52, .36), (.44, .36), (.34, .14), (0, .12)], 10, "wood", core="wood", smooth=0).move(*(end + (0, .02, -.2)), r=rot((1, 0, 0), 14))]
    winch = [tube([(-1.25, 1.12, -2.1), (1.25, 1.12, -2.1)], .13, 8, "log")] + [beam((x, 1.12 - .5 * c, -2.1 - .5 * s), (x, 1.12 + .5 * c, -2.1 + .5 * s), .07) for x in (-1.3, 1.3) for c, s in ((1, 0), (0, 1))]
    n = {"frame": (f, (0, 0, 0)), "arm": (arm, tuple(p)), "load": ([stone(end + (0, .42, -.2), .36)], tuple(end + (0, .42, -.2)), "arm"), "winch": (winch, (0, 1.12, -2.1)),
         **{k: wheel(x, .6, z) for k, x, z in (("wheel_fl", 1.4, 1.7), ("wheel_fr", -1.4, 1.7), ("wheel_bl", 1.4, -1.8), ("wheel_br", -1.4, -1.8))}}
    m = {"arm": {"axis": "x", "rest_deg": 0, "fire_deg": 82, "fire_s": .25}, "load": {"release_deg": 70}, "winch": {"axis": "x", "turns": 4}, **{k: {"axis": "x", "radius": .6} for k in n if "wheel" in k}}
    return engine(n, m, 400, [3.2, 3.3, 5.6], [((.9, 2.7, .6), .8), ((-1.0, .9, -2.0), .7)], 10, notes="Modelled cocked. Turn the arm to fire_deg quickly, hide `load` at release_deg, then wind it back slowly.")


def trebuchet():
    top = 6.6
    f = [beam((x, .3, -4.6), (x, .3, 3.6), .42, .44) for x in (-1.5, 1.5)] + [beam((-2.6, .3, z), (2.6, .3, z), .36) for z in (-4.2, -1.8, 0, 1.9, 3.2)]
    for x in (-1, 1):
        f += [beam((x * 1.5, .4, z), (x * 1.12, top + .1, 0), .34, .32) for z in (-2.5, 2.5)] + [beam((x * 1.38, 2.9, -1.55), (x * 1.38, 2.9, 1.55), .24), beam((x * 2.5, .4, 0), (x * 1.2, 5.0, 0), .24), beam((x * 1.48, .5, 0), (x * 1.14, top, 0), .26)]
        f += [box(x * 1.14 - .22, x * 1.14 + .22, top - .3, top + .35, -.3, .3, "metal")]
        f += [beam((x * 1.0, .55, -4.4), (x * 1.0, .55, -.6), .12)]  # rails for the sling
    f += [tube([(-1.45, top, 0), (1.45, top, 0)], .13, 8, "metal"), beam((-1.3, 3.0, 1.5), (1.3, 3.0, 1.5), .2), beam((-1.3, 3.0, -1.5), (1.3, 3.0, -1.5), .2)]
    f += move(pennant(top + .3, h=1.4, L=1.3), 1.14)
    a = np.radians(41)
    d = np.array([0, -np.sin(a), -np.cos(a)])
    p, tip, short = np.array([0, top, 0]), np.array([0, top, 0]) + d * 8.0, np.array([0, top, 0]) - d * 2.2
    arm = [beam(short - d * .3, tip, .5, .42, w1=.2)] + [box(-.27, .27, -.3, .3, -.27, .27, "metal").move(*(p + d * t), r=rot((1, 0, 0), -41 + 90)) for t in (-1.6, 0, 1.4)] + [box(-.2, .2, -.12, .12, -.24, .24, "metal").move(*(p + d * t), r=rot((1, 0, 0), 49)) for t in (3, 4.6, 6.2)]
    arm += [tube([(-.55, *short[1:]), (.55, *short[1:])], .09, 6, "metal"), tube([tip, tip + d * .35 + (0, .12, 0)], [.05, .03], 5, "metal")]
    q = short - (0, 1.0, 0)
    cw = [beam((x * .42, *short[1:]), (x * .5, *(short - (0, 1.1, 0))[1:]), .13, strip="metal", core="metal") for x in (-1, 1)]
    cw += [box(-.85, .85, short[1] - 2.7, short[1] - 1.0, short[2] - .8, short[2] + .8, "wood", (1.08, 1.08), core="big"), box(-.78, .78, short[1] - 1.1, short[1] - .72, short[2] - .74, short[2] + .74, "big", (.7, .7))]
    cw += [box(-.92, .92, short[1] - y - .1, short[1] - y + .1, short[2] - .88, short[2] + .88, "metal") for y in (1.25, 2.4)]
    pouch = np.array([0, .62, tip[2] + 3.6])
    sl = [rope(tip + (x * .06, 0, 0), pouch + (x * .3, .1, -.25)) for x in (-1, 1)] + [lathe([(0, 0), (.4, .08), (.46, .3), (.36, .26), (0, .1)], 8, "cloth", core="cloth").move(*(pouch - (0, .08, 0)))]
    n = {"frame": (f, (0, 0, 0)), "arm": (arm, tuple(p)), "counterweight": (cw, tuple(short), "arm"), "sling": (sl, tuple(tip), "arm"), "load": ([stone(pouch + (0, .33, 0), .42, 5)], tuple(pouch + (0, .33, 0)), "sling")}
    m = {"arm": {"axis": "x", "rest_deg": 0, "fire_deg": 150, "fire_s": .9}, "counterweight": {"axis": "x", "note": "turn by minus the arm angle so it keeps hanging"}, "sling": {"axis": "x", "note": "trails the arm: 0 to 150 degrees while firing"}, "load": {"release_deg": 135}}
    return engine(n, m, 700, [5.4, 9.2, 10.4], [((1.2, 5.6, .8), 1.2), ((-1.4, .6, -3.4), 1.0)], 13, notes="Modelled cocked. Throws towards +Z. No wheels: it is built on the spot.")


def ram():
    f = [beam((x, .85, -2.9), (x, .85, 2.9), .3) for x in (-1.35, 1.35)] + [beam((-1.5, .85, z), (1.5, .85, z), .24) for z in (-2.7, 2.7)]
    for z in (-2.6, 0, 2.6):
        f += [beam((x, .9, z), (x, 2.7, z), .22) for x in (-1.35, 1.35)] + [beam((-1.4, 2.65, z), (1.4, 2.65, z), .22), beam((0, 2.65, z), (0, 3.9, z), .16)]
    f += [beam((x, 1.0, a), (x, 2.55, b), .14) for x in (-1.36, 1.36) for a, b in ((-2.5, -.1), (2.5, .1))]
    f += move(gable(-2.8, 2.8, 1.5, 2.75, 1.5, .45, "thatch"), yaw=90)
    f += [box(x - .05, x + .05, 1.0, 2.6, z, z + 1.05, "cloth", core="cloth") for x in (-1.48, 1.48) for z in (-2.45, -1.3, .25, 1.4)]  # hanging shields along the sides
    f += [box(x - .09, x + .09, 1.65, 1.95, z + .37, z + .67, "metal") for x in (-1.5, 1.5) for z in (-2.45, -1.3, .25, 1.4)]
    f += [horn([(x, 2.7, 2.95), (x * 1.25, 3.0, 3.5), (x * 1.2, 3.6, 3.7)], .14) for x in (-1.3, 1.3)]
    log = [tube([(0, 1.6, -3.2), (0, 1.6, 3.3)], [.34, .36], 9, "log"), lathe([(.44, 0), (.46, .5), (.30, .95), (0, 1.12)], 8, "metal", smooth=0, core="metal").move(0, 1.6, 3.2, r=rot((1, 0, 0), 90))]
    log += [lathe([(.40, -.09), (.40, .09)], 9, "metal", core="metal").move(0, 1.6, z, r=rot((1, 0, 0), 90)) for z in (-2.6, -1.3, 1.3, 2.5)] + [beam((-.75, 1.6, z), (.75, 1.6, z), .09) for z in (-2.2, -.5, .5)]
    ropes = [rope((x * .5, 2.6, z), (x * .36, 1.62, z), .04) for x in (-1, 1) for z in (-1.3, 1.3)]
    n = {"frame": (f, (0, 0, 0)), "ram": (log, (0, 1.6, 0)), "ropes": (ropes, (0, 2.6, 0)), **{k: wheel(x, .68, z, .68, .24) for k, x, z in (("wheel_fl", 1.75, 1.9), ("wheel_fr", -1.75, 1.9), ("wheel_bl", 1.75, -1.9), ("wheel_br", -1.75, -1.9))}}
    m = {"ram": {"slide": "z", "back_m": -1.1, "hit_m": .7, "note": "slides along Z; also lift it by 1 - cos of the rope angle if you want a true swing"}, "ropes": {"axis": "x", "note": "angle = -asin(slide / 1.0), about 40 degrees at most"}, **{k: {"axis": "x", "radius": .68} for k in ("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br")}}
    return engine(n, m, 900, [4.0, 4.6, 8.0], [((1.0, 3.6, -1.6), 1.2), ((-1.4, 1.6, 1.7), .8)], 12, crew=4)


def ladder():
    H = 8.2
    l = [beam((x, 0, 0), (x * .82, H, 0), .14, .12) for x in (-.5, .5)] + [beam((-.5 + .09 * y / H, y, 0), (.5 - .09 * y / H, y, 0), .075) for y in np.arange(.4, H - .1, .38)]
    l += [tube([(x, H - .15, 0), (x, H + .22, .12), (x, H + .18, .48), (x, H - .1, .55)], [.05, .05, .045, .015], 5, "metal", core="metal") for x in (-.41, .41)]
    l += [box(x - .1, x + .1, y - .08, y + .08, -.09, .09, "metal") for y in (2.7, 5.4) for x in (-.5 + .09 * y / H, .5 - .09 * y / H)]
    f = [beam((x, .38, -1.5), (x, .38, .7), .18) for x in (-.72, .72)] + [beam((-.9, .38, z), (.9, .38, z), .16) for z in (-1.3, 0, .55)] + [beam((x, .4, -1.2), (x * .9, 1.7, -.15), .11) for x in (-.72, .72)] + [beam((-.72, 1.65, -.16), (.72, 1.65, -.16), .11)]
    n = {"frame": (f, (0, 0, 0)), "ladder": (l, (0, .38, 0)), "wheel_l": wheel(.98, .4, -.6, .4, .14), "wheel_r": wheel(-.98, .4, -.6, .4, .14)}
    n["ladder"] = (move(l, 0, .38, 0), (0, .38, 0))
    m = {"ladder": {"axis": "x", "travel_deg": -80, "climb_deg": 15, "note": "stands upright at 0; -80 lies back for travel; 15 leans on a wall whose face is 2 m in front"}, **{k: {"axis": "x", "radius": .4} for k in ("wheel_l", "wheel_r")}}
    d = engine(n, m, 250, [2.2, 8.9, 2.4], [((.4, 5.5, 0), .8)], 8)
    d["ladder"] = [0, .38, 0, 0, 7.9, 2.0]
    return d


def engine(nodes, motion, hp, size, bites, piece, crew=2, notes=""):
    return dict(parts=[p for q in nodes.values() for p in q[0]], nodes=nodes, motion=motion, kind="siege", hp=hp, size=size, walk=[], bites=bites, stump=.55, piece=piece, debris="wood", crew=crew, notes=notes)


ENGINES = {"S01": ("Catapult", catapult), "S02": ("Trebuchet", trebuchet), "S03": ("Battering ram", ram), "S04": ("Siege ladder", ladder)}
