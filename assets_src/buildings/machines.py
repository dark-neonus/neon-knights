"""War machines in the style of each race: S01 throws like a catapult, S02 like a trebuchet, S03 is a ram. All face +Z.
Run in Blender: -P assets_src/buildings/machines.py -- <folder> <race H|E|N> [ids like S01, textures]
Moving parts are rigid limbs on pivots, as in siege.py. `poses` names the turns of the parts in degrees (x, y, z, then metres of shift if any):
wind (ready to throw), release, follow, idle (just after), reach (fetching the next stone); rams use back and hit. engines_view.gd moves between them."""
import json, os, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py")).read().split("t0 = time.time()")[0]
import bpy
import numpy as np
from kit import *
import pieces, siege, texture
from siege import engine, rope, stone, wheel

# Own colours on the same trim sheet, so that skin, bark and soul fire have a place.
PAINT = {
    "H": dict(roof=(.12, .25, .60), accent=(.92, .68, .22), wood=(.50, .32, .17), metal=(.36, .37, .42), glow=(1.0, .72, .30)),
    "E": dict(log=(.56, .40, .24), wood=(.60, .42, .23), plaster=(.80, .62, .38), core=(.72, .55, .33), glow=(1.0, .78, .25), accent=(.95, .74, .30), leaf=(.33, .56, .15), gap=(.24, .16, .09)),
    "N": dict(big=(.31, .29, .31), plaster=(.43, .49, .36), core=(.44, .13, .11), accent=(.84, .79, .64), glow=(.25, 1.0, .55), glass=(.25, 1.0, .55), thatch=(.46, .38, .27), wood=(.30, .20, .16), metal=(.25, .23, .25), leaf=(.42, .16, .52))}
RNG = np.random.default_rng(1)
V = lambda *a: np.array(a, float)


def ball(c, r, strip, seg=12, core="core", squash=1.0, jitter=0, r3=None, **k):
    r = np.broadcast_to(r, 3)
    p = lathe([(0, -1), (.5, -.866), (.866, -.5), (1, 0), (.866, .5), (.5, .866), (0, 1)] if seg > 8 else [(0, -1), (.82, -.57), (.82, .57), (0, 1)] if seg < 7 else [(0, -1), (.75, -.66), (1, 0), (.75, .66), (0, 1)], seg, strip, smooth=70, core=core, jitter=jitter, rng=RNG, **k)
    return p.move(*c, r=r3, s=r)


def limb(a, b, r0, r1, strip, bulge=1.15, seg=9, core="core"):
    a, b = np.array(a, float), np.array(b, float)
    return tube([a, a + (b - a) * .3, a + (b - a) * .7, b], [r0, max(r0, r1) * bulge, (r0 + r1) / 2 * bulge, r1], seg, strip, core=core)


def bone(a, b, r, knob=1.9):
    a, b = np.array(a, float), np.array(b, float)
    x = norm(np.cross(b - a, (0, .2, 1.0)))
    ps = [tube([a, a + (b - a) * .2, b - (b - a) * .2, b], [r * 1.35, r * .9, r * .9, r * 1.35], 6, "accent", core="accent")]
    return ps + [ball(p + x * s * r * .8, r * knob * .62, "accent", 6, "accent") for p in (a, b) for s in (-1, 1)]


def flame(c, h, w, n=5):
    ps = []
    for i in range(n):
        a = i * 2 * np.pi / n + .4
        o = V(np.sin(a) * w * .5, 0, np.cos(a) * w * .5) * (i > 0)
        k = 1.0 if i == 0 else RNG.uniform(.45, .75)
        ps.append(tube([V(*c) + o, V(*c) + o * 1.5 + (0, h * k * .35, 0), V(*c) + o * 1.1 + (RNG.uniform(-.1, .1) * h, h * k * .7, -.05 * h), V(*c) + o * .6 + (RNG.uniform(-.15, .15) * h, h * k, -.12 * h)], [w * .30, w * .42, w * .22, .01], 6, "glow", core="glow"))
    return ps


def spike(a, b, r, strip="accent"):
    a, b = np.array(a, float), np.array(b, float)
    return tube([a, (a + b) / 2, b], [r, r * .62, .008], 7, strip, core=strip)


def horn(pts, r, strip="accent"):
    return tube(pts, np.linspace(r, .015, len(pts)), 8, strip, core=strip)


def drape(x0, x1, y0, y1, z, waves=3, depth=.07, tail=0.0):
    """Hanging cloth in the colour of the army."""
    n = 7
    return sheet([[(x0 + (x1 - x0) * i / (n - 1), y1 + (y0 - y1) * t - tail * t * (1 - abs(i / (n - 1) * 2 - 1)), z + depth * t * np.sin(i * waves * np.pi / (n - 1) * 2)) for i in range(n)] for t in (0, .35, .7, 1)])


def turn(ps, deg, at=(0, 0, 0), axis=(0, 1, 0)):
    q, c = rot(axis, deg), np.array(at, float)
    return [p.move(*(c - q @ c), r=q) for p in ps]


def skull(c, s, jaw=True, horns=0):
    """Looks along +Z, `s` is half its width."""
    big = s > .5
    ps = [ball((0, .25, -.15), (1, .95, 1.1), "accent", 14 if big else 8, "accent"), ball((0, -.22, .52), (.62, .52, .55), "accent", 10 if big else 6, "accent")]
    ps += [ball((x * .60, -.10, .52), (.34, .28, .36), "accent", 8 if big else 6, "accent") for x in (-1, 1)]
    ps += [ball((x * .40, .16, .84), (.27, .25, .20), "gapdark", 9 if big else 6) for x in (-1, 1)] + [ball((x * .40, .15, .95), (.12, .12, .11), "glow", 8 if big else 6, "glow") for x in (-1, 1)]
    ps += [ball((0, -.18, 1.02), (.10, .15, .08), "gapdark", 6)]
    ps += [limb((x * .16, .48, .90), (x * .70, .42, .70), .10, .13, "accent", core="accent") for x in (-1, 1)]
    ps += [box(x - .055, x + .055, -.86, -.60, .78 - abs(x) * .45, .98 - abs(x) * .45, "accent", core="accent") for x in np.linspace(-.42, .42, 7 if big else 4)]
    if horns:
        ps += [horn([(x * .8, .5, -.1), (x * 1.5, .75, -.25), (x * 2.0, .55, .25), (x * 2.05, .30, .95), (x * 1.75, .35, 1.5)], .30) for x in (-1, 1)] if horns == 1 else []
    ps = [p.like(p.v, p.f, ["metal" if m == "gapdark" else m for m in p.m]).dim(.35) if "gapdark" in p.m else p for p in ps]
    j = [tube([(-.62, -.35, .0), (-.55, -.95, .55), (0, -1.05, .98), (.55, -.95, .55), (.62, -.35, .0)], [.15, .17, .2, .17, .15], 7, "accent", core="accent")]
    j += [box(x - .05, x + .05, -.95, -.74, .86 - abs(x) * .6, 1.02 - abs(x) * .6, "accent", core="accent") for x in np.linspace(-.38, .38, 6 if big else 3)]
    q = move(ps, *c, s=s), move(j, *c, s=s)
    return q if jaw else q[0]


# --- Human ------------------------------------------------------------------------------------------------------------
def lion(c, s):
    """Gilded lion's head, looks along +Z."""
    ps = [ball((0, 0, 0), (.60, .64, .55), "accent", 12, "accent"), ball((0, -.20, .42), (.34, .28, .34), "accent", 10, "accent"), ball((0, -.06, .74), (.13, .10, .08), "metal", 7, "metal")]
    ps += [ball((x * .26, .16, .44), (.09, .08, .07), "glow", 7, "glow") for x in (-1, 1)] + [ball((x * .46, .50, .05), (.17, .2, .1), "accent", 8, "accent") for x in (-1, 1)]
    ps += [limb((x * .08, .30, .46), (x * .42, .30, .34), .08, .06, "accent", core="accent") for x in (-1, 1)] + [ball((0, -.48, .32), (.24, .10, .26), "accent", 8, "accent")]
    for n, q, l, z in ((11, .46, .86, -.02), (13, .55, 1.06, -.26)):  # two rows of locks, falling back and down
        ps += [tube([V(np.sin(a) * q, np.cos(a) * q, z), V(np.sin(a) * l, np.cos(a) * l - .04, z - .06), V(np.sin(a + .16) * l * 1.08, np.cos(a + .16) * l * 1.08 - .22, z - .22)], [.17, .19, .03], 6, "thatch", core="thatch") for a in (np.arange(n) + .5 * (n > 11)) * 2 * np.pi / n]
    ps += [torus((0, -.52, .52), .20, .035, "metal")]
    return move(ps, *c, s=s)


def torus(c, R, r, strip):
    a = np.linspace(0, 2 * np.pi, 13)
    return tube([V(np.sin(t) * R, np.cos(t) * R, 0) + c for t in a], r, 5, strip, core=strip)


def band(ps, old, new):
    return [p.like(p.v, p.f, [new if m == old else m for m in p.m]) for p in ps]


def hang(n, top, low, zs, strip, r):
    """Ropes or chains that hold the ram; each pair turns about its own upper end."""
    n.pop("ropes", None)
    for k, z in zip(("rope_b", "rope_f"), zs):
        n[k] = ([tube([(x * top[0], top[1], z), (x * (top[0] + low[0]) / 2, (top[1] + low[1]) / 2, z), (x * low[0], low[1], z)], r, 6, strip, core=strip) for x in (-1, 1)], (0, top[1], z))


def swing(back, hit):
    """Poses of a ram on ropes."""
    f = lambda lift, z, a: {"ram": [0, 0, 0, 0, lift, z], "rope_b": [a], "rope_f": [a]}
    return {"back": f(.26, -1.1, back), "hit": f(.09, .7, hit)}


def h_catapult():
    d = siege.catapult()
    n = d["nodes"]
    f, piv = n["frame"]
    f = f + lion((0, 2.05, .80), .52) + [beam((-1.0, 2.05, .56), (1.0, 2.05, .56), .22)]
    f += [box(x - .21, x + .21, .72, 1.02, z - .12, z + .12, "accent", core="accent") for x in (-.95, .95) for z in (-2.62, -1.2, 1.1, 2.5)]
    f += [box(x - .2, x + .2, 2.84, 3.2, .36, .74, "accent", core="accent") for x in (-1.0, 1.0)] + [spike((x, 3.18, .55), (x, 3.62, .55), .11) for x in (-1.0, 1.0)]
    f += [drape(x * 1.16 - .001, x * 1.16 + .001, 0, 0, 0) for x in ()]
    for x in (-1, 1):  # painted side boards with gilded bosses
        f += [box(x * 1.14 - .05, x * 1.14 + .05, .92, 1.62, -.95, .35, "cloth", core="wood"), box(x * 1.17 - .05, x * 1.17 + .05, 1.58, 1.70, -1.0, .4, "accent", core="accent"), ball((x * 1.21, 1.24, -.3), (.07, .2, .2), "accent", 9, "accent")]
    f += [p.move(0, 0, 2.62) for p in [drape(-.8, .8, .22, .92, 0, 2, .05, .22)]]
    f += [tube([(-1.0, 3.0, .55), (-1.0, 4.6, .45)], .035, 5, "wood")] + [sheet([[(-1.0 - .0 * i, 4.55 - .55 * t, .45 - i * .32 * (1 - .35 * t)) + V(.09 * np.sin(i * 1.4 + t), 0, 0) for i in range(5)] for t in (0, .5, 1)]).move()]
    n["frame"] = (f, piv)
    arm = n["arm"]
    a = V(0, np.sin(np.radians(14)), -np.cos(np.radians(14)))
    n["arm"] = (band(arm[0], "metal", "accent") + [lathe([(.24, -.07), (.24, .07)], 8, "accent", core="accent").move(*(V(0, .95, -.1) + a * t), r=rot((1, 0, 0), -76)) for t in (.7, 1.7, 2.6)], *arm[1:])
    for k in list(n):
        if "wheel" in k:
            x, y, z = n[k][1]
            n[k] = (n[k][0] + [ball((x + np.sign(x) * .14, y, z), (.13, .22, .22), "accent", 9, "accent")], n[k][1])
    d = engine(n, d["motion"], 400, [3.2, 4.6, 5.8], [((.9, 2.7, .6), .8), ((-1.0, .9, -2.0), .7)], 10)
    d["poses"] = {"wind": {"arm": [0]}, "release": {"arm": [66]}, "follow": {"arm": [84]}, "idle": {"arm": [82]}, "reach": {"arm": [40], "winch": [720]}, "wait": {"arm": [0], "winch": [1440]}}
    d["grab"] = .13
    return d


def h_trebuchet():
    d = siege.trebuchet()
    n = d["nodes"]
    f, piv = n["frame"]
    f = band(f, "metal", "accent") if False else list(f)
    for x in (-1, 1):
        f += [drape(-1.15, 1.15, 3.35, 4.75, 0, 3, .08, .5).move(x * 1.42, 0, 0, yaw=90), box(x * 1.42 - .07, x * 1.42 + .07, 4.72, 4.88, -1.2, 1.2, "accent", core="accent")]
        f += [spike((x * 1.14, 6.9, 0), (x * 1.14, 7.6, 0), .14)] + [box(x * 1.5 - .26, x * 1.5 + .26, .06, .56, z - .16, z + .16, "accent", core="accent") for z in (-4.4, -2.4, 2.4, 3.4)]
        f += [box(x * 1.5 - .07, x * 1.5 + .07, .5, 1.25, -1.9, 1.9, "cloth", core="wood"), box(x * 1.52 - .08, x * 1.52 + .08, 1.2, 1.34, -2.0, 2.0, "accent", core="accent")]
        f += [tube([(x * 1.6, .3, 3.3), (x * 1.6, 3.6, 3.3)], .05, 6, "wood"), ball((x * 1.6, 3.65, 3.3), .11, "accent", 8, "accent"), sheet([[(x * 1.6 + .06 * np.sin(i * 1.3), 3.5 - 1.1 * t, 3.3 - i * .24 * (1 - .4 * t)) for i in range(5)] for t in (0, .5, 1)])]
    f += lion((0, 3.05, 1.72), .75)
    n["frame"] = (f, piv)
    cw, short, up = n["counterweight"]
    s = np.array(short)
    n["counterweight"] = (band(cw, "metal", "accent") + lion(s + (0, -1.85, .92), .55) + lion_back(s + (0, -1.85, -.92), .55), short, up)
    n["arm"] = (band(n["arm"][0], "metal", "accent"), *n["arm"][1:])
    d = engine(n, d["motion"], 700, [5.4, 9.2, 10.4], [((1.2, 5.6, .8), 1.2), ((-1.4, .6, -3.4), 1.0)], 13)
    d["poses"] = {"wind": {"arm": [0]}, "release": {"arm": [112], "counterweight": [-112], "sling": [104]}, "follow": {"arm": [146], "counterweight": [-138], "sling": [150]},
                  "idle": {"arm": [139], "counterweight": [-139], "sling": [40]}, "reach": {"arm": [60], "counterweight": [-60], "sling": [-12]}}
    d["grab"] = .13
    return d


def lion_back(c, s):
    return turn(lion((0, 0, 0), s), 180) and [p.move(*c) for p in turn(lion((0, 0, 0), s), 180)]


def h_ram():
    d = siege.ram()
    n = d["nodes"]
    f, piv = n["frame"]
    f = band(f, "thatch", "roof")
    f = [p for p in f if not (p.lo[2] > 2.7 and p.hi[1] > 3.5 and p.lo[1] > 2.4)]  # the old horns at the gable
    f += [spike((0, 4.35, z), (0, 5.1, z), .13) for z in (-2.7, 2.7)] + [ball((0, 4.45, z), .16, "accent", 8, "accent") for z in (-2.7, 2.7)]
    f += [tube([(0, 4.3, z), (0, 4.42, z)], .1, 6, "accent", core="accent") for z in np.arange(-2.2, 2.3, .55)] + [tube([(0, 4.36, -2.7), (0, 4.36, 2.7)], .07, 6, "accent", core="accent")]
    f += lion((0, 3.35, 2.98), .42) + [torus((x * 1.56, 1.8, z), .30, .05, "accent").move(0, 0, 0) for x in () for z in ()]
    f += [box(x * 1.36 - .19, x * 1.36 + .19, .68, 1.02, z - .19, z + .19, "accent", core="accent") for x in (-1, 1) for z in (-2.7, 2.7)]
    n["frame"] = (f, piv)
    log = [p for p in n["ram"][0] if not (p.hi[2] > 4.0)] + [tube([(0, 1.6, 3.0), (0, 1.6, 3.4)], .36, 9, "log")]
    # a ram's head: long nose, curled golden horns
    h = [ball((0, .06, .05), (.44, .46, .5), "metal", 12, "metal"), limb((0, 0, .2), (0, -.16, .62), .36, .24, "metal", core="metal"), ball((0, -.17, .62), (.26, .22, .14), "metal", 9, "metal")]
    h += [ball((x * .33, .14, .32), (.08, .07, .09), "glow", 7, "glow") for x in (-1, 1)]
    for x in (-1, 1):
        a = np.linspace(.5, 6.6, 12)
        h += [tube([V(x * (.36 + .06 * t), .06 + np.cos(t) * (.44 - .035 * t), -.12 - np.sin(t) * (.44 - .035 * t)) for t in a], np.linspace(.19, .03, 12), 8, "accent", core="accent")]
    n["ram"] = (band(log, "metal", "accent") + move(h, 0, 1.6, 3.2, s=1.0), n["ram"][1])
    for k in list(n):
        if "wheel" in k:
            x, y, z = n[k][1]
            n[k] = (n[k][0] + [ball((x + np.sign(x) * .16, y, z), (.12, .22, .22), "accent", 9, "accent")], n[k][1])
    hang(n, (.5, 2.6), (.36, 1.62), (-1.3, 1.3), "thatch", .05)
    d["motion"].pop("ropes", None)
    d = engine(n, d["motion"], 900, [4.0, 5.1, 8.0], [((1.0, 3.6, -1.6), 1.2), ((-1.4, 1.6, 1.7), .8)], 12, crew=4)
    d["poses"] = swing(48, -36)
    return d


# --- Necropolis -------------------------------------------------------------------------------------------------------
def boulder(c, r, race):
    """What the machine throws."""
    if race == "N":
        q = skull((0, 0, 0), r * .85)
        return move(q[0] + q[1] + flame((0, r * .4, -r * .5), r * 1.9, r * 1.1), *c)
    if race == "E":
        ps = [ball((0, 0, 0), r * .86, "log", 9, "log", jitter=.08)]
        for i in range(6):
            q = rot(RNG.normal(size=3), RNG.uniform(0, 360))
            ps.append(tube([q @ V(np.sin(t) * r * .92, np.cos(t) * r * .92, .25 * r * np.sin(2 * t)) for t in np.linspace(0, 5.2, 8)], r * .12, 5, "log"))
        ps += [spike(q * r * .85, q * r * 1.35, r * .09) for q in (norm(RNG.normal(size=3)) for _ in range(12))]
        return move(ps + [clump(norm(RNG.normal(size=3)) * r * .8, r * .3, rng=RNG) for _ in range(3)], *c)
    return [stone(c, r)]


def hand(c, s, strip, down=V(0, -1, 0), claws=True):
    """Fingers half closed around something held in front of the palm (towards +Z when the arm hangs)."""
    ps = [ball((0, -.25, 0), (.42, .40, .30), strip, 9)]
    for i, x in enumerate((-.33, -.11, .11, .33)):
        a, b, e = V(x, -.50, .05), V(x * 1.25, -.95, .18), V(x * 1.2, -1.18, .55)
        ps += [tube([a, b, e], [.15, .14, .10], 6, strip, core="core")] + ([spike(e, e + (0, -.02, .28), .08)] if claws else [])
    ps += [tube([(.38, -.15, .1), (.62, -.45, .32), (.50, -.78, .58)], [.15, .14, .09], 6, strip, core="core")]
    return move(ps, *c, s=s)


def n_zombie():
    sk = "plaster"
    legs = []
    for x, z in ((-1, .38), (1, -.30)):
        legs += [limb((x * .60, 1.45, z * .4), (x * .82, .72, z), .50, .42, sk), limb((x * .82, .80, z), (x * .88, .16, z - .05), .42, .36, sk), ball((x * .88, .17, z + .28), (.42, .20, .62), sk)]
        legs += [ball((x * .88 + t, .14, z + .82), (.13, .12, .16), sk, 7) for t in (-.25, 0, .25)] + [torus((0, 0, 0), .42, .06, "metal").move(x * .87, .36, z - .03, r=rot((1, 0, 0), 90))]
    legs += [tube([(-.62, .30, .5), (-.3, .1, .75), (.2, .08, .3), (.62, .28, -.2)], .05, 5, "metal", core="metal")]
    legs += [rock((x, .2, z), s, "big", RNG) for x, z, s in ((-1.0, -1.7, .6), (.7, -2.1, .5), (1.2, -1.5, .35), (-.2, -2.3, .4))]
    b = [ball((0, 1.95, .18), (1.18, .92, 1.02), sk, 14), ball((0, 2.72, -.05), (1.28, .74, .85), sk, 14), ball((0, 3.08, -.38), (.95, .48, .62), sk, 12)]
    b += [ball((x * 1.18, 2.98, -.02), (.50, .46, .48), sk, 10) for x in (-1, 1)] + [ball((x * .50, 2.52, .60), (.50, .34, .30), sk, 10) for x in (-1, 1)]
    # torn belly with ribs, stitches, spikes on the back
    b += [ball((.42, 1.78, 1.02), (.36, .42, .16), "core", 9)] + [tube([(.12, y, 1.16 - .05 * i), (.42, y + .05, 1.24 - .06 * i), (.76, y - .02, 1.0 - .04 * i)], .055, 5, "accent", core="accent") for i, y in enumerate((1.98, 1.80, 1.62))]
    b += [beam((-.62 + .13 * i, 2.02 - .10 * i, 1.10 + .02 * i), (-.48 + .13 * i, 2.20 - .10 * i, 1.10 + .02 * i), .05, strip="metal") for i in range(4)]
    b += [spike((x, 3.38 - abs(x) * .2, -.45), (x * 1.3, 3.92 - abs(x) * .25, -.75), .13) for x in (-.7, -.25, .25, .7)]
    b += [lathe([(1.12, -.13), (1.18, .0), (1.10, .13)], 16, "log", core="log").move(0, 1.42, .12, s=(1, 1, .92))] + [drape(-.62, .62, .62, 1.42, 1.12, 2, .09, .2), drape(-.8, .8, .75, 1.42, -.95, 2, -.09, .15)]
    b += skull((0, 1.42, 1.22), .20)[0]
    # the bag: a wide sack held by chains, full of rocks and skulls
    b += [lathe([(0, -1.0), (.62, -.92), (1.0, -.35), (1.02, .15), (.80, .62), (.92, .86), (.80, .86), (.66, .60), (0, .55)], 14, "thatch", core="thatch", smooth=60, jitter=.03, rng=RNG).move(0, 2.62, -1.42, r=rot((1, 0, 0), -10), s=(1.12, 1.0, .82))]
    b += [torus((0, 0, 0), .84, .07, "log").move(0, 3.24, -1.52, r=rot((1, 0, 0), 80), s=(1.12, .85, 1))]
    b += [rock((x, y, z), s, "big", RNG) for x, y, z, s in ((-.42, 3.40, -1.5, .62), (.35, 3.36, -1.75, .58), (.1, 3.45, -1.25, .5))] + skull((.55, 3.50, -1.25), .24)[0]
    b += [tube([(x * .80, 3.36, -1.05), (x * .92, 3.40, -.3), (x * .86, 2.95, .72), (x * .60, 2.2, 1.12), (x * .95, 1.5, .55)], .085, 6, "metal", core="metal") for x in (-1, 1)]
    b += [box(-.36, .36, 2.0, 2.5, -2.35, -2.22, "wood", core="wood").move(0, 0, 0)] + [ball((x, 2.5, -2.2), .09, "metal", 6, "metal") for x in (-.3, .3)]
    h = [ball((0, .12, .10), (.44, .46, .46), sk, 12), ball((0, -.22, .26), (.42, .28, .40), sk, 10), ball((0, .06, .56), (.11, .10, .08), "core", 6)]
    h += [ball((x * .18, .17, .49), (.10, .09, .07), "glow", 7, "glow") for x in (-1, 1)] + [limb((-.34, .30, .42), (.34, .34, .42), .09, .09, sk, core="core")]
    h += [spike((x, -.34, .60), (x * 1.05, -.06, .66), .055) for x in (-.24, .24)] + [box(x - .035, x + .035, -.30, -.20, .60, .68, "accent", core="accent") for x in (-.12, 0, .12)] + [beam((.12, .56, .1), (.34, .42, .28), .05, strip="metal"), spike((.05, .5, 0), (.10, .95, -.12), .05, "metal")]
    H = V(0, 3.14, .72)
    n = {"frame": (legs, (0, 0, 0)), "body": (b, (0, 1.35, 0)), "head": (move(h, *H), tuple(H), "body")}
    for s, x in (("r", -1), ("l", 1)):  # hanging arms; his right one throws
        S = V(x * 1.42, 2.95, 0)
        E = S - (0, 1.08, 0)
        n[f"arm_{s}"] = ([limb(S + (0, .1, 0), E, .40, .32, sk, 1.2), ball(S + (x * .05, .12, 0), (.46, .36, .44), sk, 10)] + ([torus((0, 0, 0), .40, .07, "metal").move(*(S - (0, .62, 0)), r=rot((1, 0, 0), 90))] if x < 0 else [ball(S - (-.18 * x, .55, -.2), (.2, .3, .2), "core", 7)]), tuple(S), "body")
        n[f"fore_{s}"] = ([ball(E, .34, sk, 9), limb(E, E - (0, 1.0, 0), .34, .28, sk, 1.35)] + hand(E - (0, .95, 0), .62, sk) + [torus((0, 0, 0), .33, .08, "metal").move(*(E - (0, .82, 0)), r=rot((1, 0, 0), 90))], tuple(E), f"arm_{s}")
    L = V(-1.42, .72, .48) + (0, 0, 0)
    n["load"] = (boulder(L, .44, "H"), tuple(L), "fore_r")
    d = engine(n, {"body": {"sway": [1.6, 0, 1.3]}, "head": {"sway": [4, 1.4, 1.3, 6]}, "arm_l": {"sway": [3, .8, 1.3]}, "fore_l": {"sway": [4, 1.6, 1.3]}}, 400, [3.3, 4.0, 5.0], [((.9, 2.5, .6), .7), ((-.4, 2.7, -1.9), .7)], 10)
    d["poses"] = {"wind": {"body": [-14, -22, 0], "head": [10, 18, 0], "arm_r": [165, 0, -8], "fore_r": [-62], "arm_l": [-70, 0, 12], "fore_l": [-25]},
                  "release": {"body": [16, 18, 0], "head": [-8, -12, 0], "arm_r": [222, 0, 14], "fore_r": [-12], "arm_l": [20, 0, 18], "fore_l": [-50]},
                  "follow": {"body": [34, 34, 0], "head": [-24, -20, 0], "arm_r": [318, 0, 24], "fore_r": [-22], "arm_l": [48, 0, 24], "fore_l": [-40]},
                  "idle": {"body": [6, 0, 0], "head": [0, 0, 0], "arm_r": [350, 0, -7], "fore_r": [-24], "arm_l": [-6, 0, 8], "fore_l": [-26]},
                  "reach": {"body": [10, 14, 6], "head": [4, 34, 0], "arm_r": [212, 0, 16], "fore_r": [-128], "arm_l": [-20, 0, 10], "fore_l": [-60]}}
    d["grab"] = .46
    return d


def n_tower():
    f = []
    legs = [(x, z) for x in (-1, 1) for z in (-1, 1)]
    for x, z in legs:  # four long bones to a stage, crossed by more
        f += bone((x * 1.75, .15, z * 2.3 - .2), (x * 1.25, 3.3, z * 1.45), .22) + bone((x * 1.25, 3.3, z * 1.45), (x * .85, 6.1, z * .7), .19)
        f += skull((x * 1.8, .32, z * 2.45 - .2), .34)[0]
        f += [spike((x * 1.35, 3.4, z * 1.5), (x * 2.2, 3.9, z * 2.1), .13)]
    for x in (-1, 1):
        f += bone((x * 1.7, .7, -2.2), (x * 1.32, 3.0, 1.3), .12) + bone((x * 1.7, .7, 1.8), (x * 1.32, 3.0, -1.5), .12) + bone((x * 1.25, 3.5, -1.3), (x * .95, 5.7, .7), .1) + bone((x * 1.25, 3.5, 1.3), (x * .95, 5.7, -.7), .1)
        f += bone((x * 1.55, .55, -4.0), (x * 1.55, .55, 3.4), .2)
        f += [tube([(x * .25, 5.0 - .55 * i, .5), (x * 1.0, 5.1 - .55 * i, .85), (x * 1.12, 4.8 - .55 * i, 1.5), (x * .30, 4.45 - .55 * i, 1.85)], [.11, .11, .1, .06], 6, "accent", core="accent") for i in range(5)]
        f += [drape(-.7, .7, 3.3, 4.9, 0, 2, .1, .45).move(x * 1.42, 0, -.2, yaw=90 * x)]
        f += [tube([(x * 1.0, 6.0, .2), (x * 1.9, 5.2, 1.0), (x * 1.9, .4, 3.2)], .045, 5, "metal", core="metal")]
    for y, w, z in ((3.3, 1.25, 1.45), (3.3, 1.25, -1.45), (6.1, .85, .7), (6.1, .85, -.7), (.5, 1.8, 2.9), (.5, 1.8, -3.6)):
        f += bone((-w - .25, y, z), (w + .25, y, z), .16)
    f += [lathe([(.28, -.2), (.34, 0), (.26, .2)], 7, "accent", core="accent").move(0, 3.4 + .42 * i, .35) for i in range(7)]  # the spine
    f += bone((-1.05, 6.35, 0), (1.05, 6.35, 0), .26) + [ball((0, .1, -.2), (1.5, .55, 1.7), "big", 11, jitter=.12)]
    f += [p for i in range(9) for p in skull((RNG.uniform(-1.0, 1.0), .55 + .12 * (i % 3), RNG.uniform(-1.4, 1.2)), .27)[0]]
    # crate of the next skulls, behind
    f += [beam((x, .7, z), (x * 1.25, 2.1, z), .12) for x in (-.8, .8) for z in (-3.9, -2.7)] + [beam((-.95, y, z), (.95, y, z), .09) for y in (1.1, 1.6, 2.05) for z in (-3.95, -2.65)] + [beam((x, y, -3.9), (x, y, -2.7), .09) for x in (-.92, .92) for y in (1.1, 1.6, 2.05)]
    f += [p for x, y, z in ((-.4, 1.35, -3.5), (.4, 1.35, -3.0), (.05, 1.8, -3.3)) for p in boulder(V(x, y, z), .42, "N")]
    hd, jaw = skull((0, 5.55, 1.55), .95)
    hd += [horn([(x * .7, 6.1, 1.4), (x * 1.5, 6.6, 1.1), (x * 1.9, 7.4, 1.3), (x * 1.7, 8.1, 1.7)], .26) for x in (-1, 1)] + flame((0, 6.25, 1.25), 1.7, 1.15, 6)
    P = V(0, 6.35, 0)
    E, W = P - (0, 2.7, 0), P - (0, 5.2, 0)
    arm = bone(P + (0, .1, 0), E, .27) + [ball(P, .42, "accent", 10, "accent"), torus((0, 0, 0), .36, .08, "metal").move(*(P - (0, 1.3, 0)), r=rot((1, 0, 0), 90))]
    fore = bone(E + (-.2, 0, 0), W + (-.14, .1, 0), .15) + bone(E + (.2, 0, 0), W + (.14, .1, 0), .13) + [ball(E, .32, "accent", 9, "accent")]
    fore += [spike(E + (0, 0, -.2), E + (0, .1, -.95), .16)]
    for x in (-.36, -.12, .12, .36):
        a = [W + (x * .7, 0, 0), W + (x * 1.5, -.55, .02), W + (x * 1.7, -1.0, .30), W + (x * 1.45, -1.15, .75)]
        for p, q in zip(a, a[1:]):
            fore += bone(p, q, .075)
        fore += [spike(a[-1], a[-1] + (0, .08, .4), .07)]
    for p, q in (((.3, -.05, .05), (.62, -.4, .4)), ((.62, -.4, .4), (.5, -.7, .8))):
        fore += bone(W + p, W + q, .08)
    L = W + (0, -.68, .52)
    n = {"frame": (f, (0, 0, 0)), "head": (hd, (0, 5.4, .8)), "jaw": (jaw, (0, 5.3, 1.5), "head"), "arm": (arm, tuple(P)), "fore": (fore, tuple(E), "arm"), "load": (boulder(L, .56, "N"), tuple(L), "fore")}
    d = engine(n, {"head": {"sway": [3, 0, .9, 7]}, "jaw": {"sway": [3, .5, 1.7]}, "arm": {"sway": [1.5, .3, .8]}, "fore": {"sway": [2.5, 1.2, .8]}}, 700, [4.4, 8.4, 8.0], [((1.0, 4.8, .8), 1.0), ((-1.4, .8, -2.6), .9)], 13)
    d["poses"] = {"wind": {"arm": [128], "fore": [-58], "jaw": [4]}, "release": {"arm": [184], "fore": [-6], "jaw": [34], "head": [-8]}, "follow": {"arm": [226], "fore": [-6], "jaw": [26], "head": [8]},
                  "idle": {"arm": [150], "fore": [-78], "jaw": [2]}, "reach": {"arm": [72], "fore": [-46], "jaw": [10], "head": [-6]}}
    d["grab"] = .46
    return d


def bone_wheel(x, z, r=.72):
    q = rot((0, 0, 1), -90)
    ps = [lathe([(r * .80, -.12), (r, -.12), (r, .12), (r * .80, .12)], 14, "wood", core="wood", smooth=0).move(r=q), lathe([(r * 1.02, -.05), (r * 1.02, .05)], 14, "metal", core="metal", smooth=0).move(r=q)]
    for a in np.arange(3) * np.pi / 3:
        ps += [p for p in bone((0, -np.cos(a) * r * .86, -np.sin(a) * r * .86), (0, np.cos(a) * r * .86, np.sin(a) * r * .86), .06)]
    ps += turn(skull((0, 0, 0), .2)[0], 90 * np.sign(x))
    return [p.move(x + (np.sign(x) * .1 if False else 0), r, z) for p in ps], (x, r, z)


def n_ram():
    f = bone((-1.15, .72, -3.3), (-1.15, .72, 3.0), .2) + bone((1.15, .72, -3.3), (1.15, .72, 3.0), .2)
    for z in (-3.0, -1.9, 1.9, 2.8):
        f += bone((-1.45, .72, z), (1.45, .72, z), .13)
    for i, z in enumerate(np.linspace(-3.0, 2.7, 8)):  # a giant's ribcage arches over the coffin
        k = 1 - .10 * abs(i - 3.5) / 3.5
        f += [tube([(0, 3.75 * k + .2, z - .1), (x * .75, 3.7 * k, z), (x * 1.45, 2.85 * k, z + .08), (x * 1.55, 1.75, z + .12), (x * 1.18, .8, z + .05)], [.13, .15, .15, .13, .08], 7, "accent", core="accent") for x in (-1, 1)]
        f += [lathe([(.24, -.26), (.31, 0), (.24, .26)], 7, "accent", core="accent").move(0, 3.78 * k + .2, z, r=rot((1, 0, 0), 90)), spike((0, 3.9 * k + .25, z), (0, 4.6 * k + .2, z - .28), .12)]
    f += [drape(-1.3, 1.3, 1.5, 2.9, 0, 4, .07, .3).move(x * 1.66, 0, z, yaw=90 * x) for x in (-1, 1) for z in (-1.7, 1.3)]
    for x in (-1, 1):  # lanterns of soul fire
        f += [tube([(x * 1.0, 3.5, 2.7), (x * 1.35, 3.8, 3.2), (x * 1.4, 3.45, 3.4)], .05, 5, "metal", core="metal"), box(x * 1.4 - .15, x * 1.4 + .15, 2.95, 3.35, 3.25, 3.55, "glass", (.8, .8), core="glow"), box(x * 1.4 - .19, x * 1.4 + .19, 3.35, 3.44, 3.21, 3.59, "metal", core="metal")]
    # the coffin, bound in iron, and the skull at its head
    o = [(-.45, -3.0), (.45, -3.0), (.82, .9), (.50, 2.5), (-.50, 2.5), (-.82, .9)]
    c = [prism(o, 1.15, 1.95, "y", "wood", core="wood"), prism([(a * .82, b * .95) for a, b in o], 1.95, 2.18, "y", "wood", core="wood"), prism([(a * 1.03, b * 1.01) for a, b in o], 1.88, 1.97, "y", "glow", core="glow")]
    c += [prism([(a * 1.05, b * 1.02) for a, b in o], y, y + .1, "y", "metal", core="metal") for y in (1.12, 1.76)]
    c += [box(-.08, .08, 2.14, 2.26, -2.2, 1.7, "accent", core="accent"), box(-.42, .42, 2.14, 2.26, .5, .68, "accent", core="accent")]
    c += [ball((x * (.62 + .16 * (z + 2) / 3), 1.5, z), .11, "metal", 6, "metal") for x in (-1, 1) for z in (-2, -1, 0, .9)]
    sk, jw = skull((0, 0, 0), .72)
    sk += [horn([(x * .55, .45, .0), (x * 1.15, .75, -.15), (x * 1.55, .55, .25), (x * 1.50, .25, .85), (x * 1.15, .25, 1.25)], .24) for x in (-1, 1)]
    sk += [box(-.46, .46, .52, .70, .15, .72, "metal", (.8, .9), core="metal").move(r=rot((1, 0, 0), 18)), spike((0, .5, .55), (0, .58, 1.1), .16, "metal")]
    c += move(sk + jw, 0, 1.68, 2.72) + [lathe([(.5, 0), (.62, .15), (.5, .3)], 10, "metal", core="metal").move(0, 1.58, 2.2, r=rot((1, 0, 0), 90))]
    n = {"frame": (f, (0, 0, 0)), "ram": (c, (0, 1.6, 0)), **{k: bone_wheel(x, z) for k, x, z in (("wheel_fl", 1.72, 2.1), ("wheel_fr", -1.72, 2.1), ("wheel_bl", 1.72, -2.3), ("wheel_br", -1.72, -2.3))}}
    hang(n, (1.05, 3.2), (.66, 1.75), (-1.9, 1.0), "metal", .055)
    d = engine(n, {**{k: {"axis": "x", "radius": .72} for k in n if "wheel" in k}}, 900, [3.9, 4.8, 7.8], [((1.0, 3.2, -1.6), 1.0), ((-1.4, 1.6, 1.7), .8)], 12, crew=4)
    d["poses"] = swing(48, -36)
    return d


# --- Elves ------------------------------------------------------------------------------------------------------------
def root(a, b, r, h=.35):
    a, b = np.array(a, float), np.array(b, float)
    m = (a + b) / 2 + (RNG.uniform(-.15, .15), h, RNG.uniform(-.15, .15))
    return tube([a, a * .6 + m * .4 + (0, .12, 0), m, b * .65 + m * .35 - (0, h * .4, 0), b], np.linspace(r, .04, 5), 7, "log", core="core")


def bark_face(c, s, up=0.0):
    """Eyes, brows, nose and mouth of old wood, looks along +Z."""
    ps = [ball((x * .32, .12, .0), (.15, .11, .12), "glow", 8, "glow") for x in (-1, 1)] + [limb((x * .10, .20, .08), (x * .62, .42, -.05), .10, .07, "log") for x in (-1, 1)]
    ps += [tube([(0, .22, .05), (.02, -.05, .24), (0, -.18, .10)], [.08, .13, .07], 6, "log"), ball((0, -.42, .02), (.34, .13, .10), "metal", 9, "core").dim(.3)]
    ps += [tube([(x * .16, -.52, .08), (x * .26, -.95, .18), (x * .10, -1.35, .10)], [.12, .09, .02], 6, "leaf", core="leaf") for x in (-1, 0, 1)]
    return move(ps, *c, s=s)


def e_tree():
    f = [root((np.sin(a) * .5, .55, np.cos(a) * .5 - .5), (np.sin(a) * w, -.05, np.cos(a) * l - .3), .30, .25) for a, w, l in ((.25, 1.4, 2.9), (-.3, 1.5, 2.7), (1.3, 1.7, 1.5), (-1.35, 1.7, 1.4), (2.2, 1.5, 2.2), (-2.3, 1.5, 2.3), (3.0, 1.0, 2.6))]
    f += [ball((0, .35, -.5), (.85, .55, .85), "log", 11, jitter=.05)] + [clump((x, .15, z), .32, rng=RNG) for x, z in ((1.0, .8), (-1.1, .5), (.9, -1.7), (-.8, -1.8), (0, 1.5))]
    f += boulder(V(1.0, .42, -2.2), .40, "E") + boulder(V(.35, .40, -2.6), .38, "E") + [p for x in (-.7, .7) for p in flower((x, .35, 1.4), .14)]
    # a bending trunk of four joints; each ring of leaves hides the seam
    J = [V(0, .55, -.5), V(0, 1.55, -.5), V(0, 2.45, -.5), V(0, 3.25, -.5)]
    R = [.62, .52, .42, .33]
    n = {"frame": (f, (0, 0, 0))}
    for i in range(3):
        a, b = J[i], J[i + 1]
        ps = [limb(a - (0, .1, 0), b + (0, .08, 0), R[i], R[i + 1], "log", 1.03, 11), ball(b, R[i + 1] * 1.04, "log", 11), tube([a + (R[i] * .7, 0, .2), a + (R[i], .5, 0), b + (R[i + 1] * .8, 0, -.2)], [.13, .11, .08], 6, "log")]
        ps += [clump(b + (np.sin(t) * R[i + 1], -.05, np.cos(t) * R[i + 1]), .20, rng=RNG) for t in np.arange(5) * 1.26 + i]
        ps += [box(-.06, .06, a[1] + .35, a[1] + .8, a[2] + t * R[i] * .97 - .03, a[2] + t * R[i] * .97 + .03, "glow", core="glow") for t in (-1,)]
        if i == 1:
            ps += bark_face(a + (0, .55, R[i] * .98), .62)
        n[f"t{i + 1}"] = (ps, tuple(a), *([f"t{i}"] if i else []))
    T = J[3]
    cup = [tube([T, T + (np.sin(a) * .32, .30, np.cos(a) * .32), T + (np.sin(a) * .62, .66, np.cos(a) * .62), T + (np.sin(a) * .52, 1.08, np.cos(a) * .52)], [.20, .14, .10, .03], 6, "log") for a in np.arange(6) * np.pi / 3]
    cup += [clump(T + (np.sin(a) * .85, .55 + .2 * (i % 2), np.cos(a) * .85), .36, rng=RNG) for i, a in enumerate(np.arange(9) * 2 * np.pi / 9)] + [ball(T + (0, .12, 0), (.36, .2, .36), "log", 9)]
    n["crown"] = (cup, tuple(T), "t3")
    L = T + (0, .74, 0)
    n["load"] = (boulder(L, .42, "E"), tuple(L), "crown")
    for s, x in (("r", -1), ("l", 1)):
        S = J[2] + V(x * .42, -.25, .05)
        E = S + V(x * .55, -.55, .25)
        n[f"arm_{s}"] = ([tube([S, (S + E) / 2 + (0, .10, 0), E], [.20, .15, .13], 7, "log"), clump(S + (x * .1, .16, -.1), .24, rng=RNG)], tuple(S), "t2")
        n[f"fore_{s}"] = ([tube([E, E + (x * .15, -.40, .25), E + (x * .05, -.80, .45)], [.14, .12, .09], 7, "log")] + [tube([E + (x * .05, -.78, .44), E + V(x * .05 + q, -1.05, .60), E + V(x * .05 + q * .8, -1.18, .82)], [.06, .05, .012], 5, "log") for q in (-.18, 0, .18)], tuple(E), f"arm_{s}")
    d = engine(n, {"t1": {"sway": [1.4, 0, .9]}, "t2": {"sway": [1.8, .7, .9]}, "t3": {"sway": [2.2, 1.4, .9]}, "crown": {"sway": [3, 2.0, .9]}, "arm_r": {"sway": [5, .4, 1.1]}, "arm_l": {"sway": [5, 2.4, 1.1]}, "fore_r": {"sway": [6, 1, 1.1]}, "fore_l": {"sway": [6, 3, 1.1]}}, 400, [3.4, 4.7, 5.6], [((.3, 2.3, -.3), .5), ((-1.0, .3, -1.2), .7)], 10)
    d["poses"] = {"wind": {"t1": [-24], "t2": [-36], "t3": [-38], "crown": [-10], "arm_r": [-70, 0, -20], "arm_l": [-70, 0, 20]}, "release": {"t1": [8], "t2": [10], "t3": [8], "crown": [16], "arm_r": [40, 0, -30], "arm_l": [40, 0, 30]},
                  "follow": {"t1": [20], "t2": [26], "t3": [24], "crown": [22], "arm_r": [70, 0, -30], "arm_l": [70, 0, 30]}, "idle": {"t1": [2], "t2": [3], "t3": [2], "crown": [0]},
                  "reach": {"t1": [-20], "t2": [-42], "t3": [-48], "crown": [-34], "arm_r": [30, 0, -50], "arm_l": [110, 0, 40], "fore_l": [30]}}
    d["grab"] = .46
    return d


def flower(c, r):
    return [ball(c, r * .5, "glow", 6, "glow")] + [ball(V(*c) + (np.sin(a) * r, .02, np.cos(a) * r), (r * .5, r * .2, r * .5), "plaster", 6, "plaster") for a in np.arange(5) * 1.257]


def e_giant():
    f = []
    for x in (-1, 1):  # legs that have become roots
        f += [tube([(x * .75, 4.0, 0), (x * 1.0, 2.8, .15), (x * 1.15, 1.4, 0), (x * 1.3, .3, .1)], [.72, .62, .60, .78], 10, "log")]
        f += [root((x * 1.3 + np.sin(a) * .4, .6, np.cos(a) * .4), (x * 1.35 + np.sin(a) * w, -.05, np.cos(a) * l), .30, .3) for a, w, l in ((.2, .7, 3.4), (x * .9, .95, 2.4), (x * 1.9, .95, 1.8), (2.7, .8, 3.0), (-x * 2.4, .8, 2.4))]
        f += [clump((x * 1.6, .25, z), .5, rng=RNG) for z in (-1.4, 1.3)] + [tube([(x * 1.6, .6, .3), (x * 1.75, 1.6, .5), (x * 1.0, 2.5, .8), (x * .5, 3.4, .5)], [.09, .1, .08, .05], 6, "leaf", core="leaf")]
    f += [p for q in ((.0, .55, -3.1), (-.9, .5, -2.6), (.8, .5, -2.7)) for p in boulder(V(*q), .55, "E")] + [p for q in ((.3, .2, 2.4), (-.5, .2, 2.0)) for p in flower(q, .22)]
    b = [ball((0, 4.0, 0), (1.05, .75, .85), "log", 12), tube([(0, 3.8, 0), (0, 4.9, -.05), (0, 6.0, .0), (0, 6.9, .1)], [.98, 1.02, 1.32, .85], 13, "log"), ball((0, 6.45, -.05), (1.72, .85, 1.05), "log", 13)]
    b += [tube([(x * .5, 3.6, .75), (x * .7, 4.8, 1.0), (x * 1.0, 6.0, 1.05), (x * 1.4, 6.8, .6)], [.16, .2, .22, .15], 7, "log") for x in (-1, 1)] + [tube([(x * .3, 4.0, -.8), (x * .5, 5.2, -1.0), (x * .9, 6.6, -.9)], [.2, .22, .18], 7, "log") for x in (-1, 1)]
    b += [clump((x, y, z), r, rng=RNG) for x, y, z, r in ((-1.35, 7.05, -.3, .72), (1.35, 7.05, -.3, .75), (-.7, 7.1, -.75, .65), (.7, 7.1, -.75, .65), (0, 6.7, -1.1, .7), (1.75, 6.7, .1, .5), (-1.75, 6.7, .1, .5), (0, 5.4, -1.1, .4))]
    b += [ball((0, 5.6, .95), (.34, .48, .22), "glow", 9, "glow")] + [tube([(np.sin(a) * .5, 5.6 + np.cos(a) * .66, 1.02 - .05 * abs(np.sin(a))) for a in np.linspace(q, q + 2.6, 5)], .10, 6, "log") for q in (0, 2.1, 4.2)]  # the heart
    b += [drape(-.75, .75, 2.75, 4.0, .98, 2, .1, .4), drape(-.75, .75, 2.75, 4.0, -.9, 2, -.1, .4), lathe([(1.02, -.1), (1.1, 0), (1.02, .1)], 13, "accent", core="accent").move(0, 4.02, 0, s=(1, 1, .92))]
    H = V(0, 7.0, .55)
    h = [limb((0, -.2, -.2), (0, .45, .0), .50, .55, "log", 1.0, 11), ball((0, .55, .05), (.60, .62, .58), "log", 12)] + bark_face((0, .50, .58), .85)
    h += [tube([(x * .35, .95, -.05), (x * .85, 1.7, -.2), (x * .95, 2.5, -.1), (x * 1.35, 3.1, .1)], [.18, .15, .11, .03], 7, "log") for x in (-1, 1)] + [tube([(x * .88, 1.75, -.2), (x * 1.5, 2.0, .1), (x * 1.8, 2.5, .15)], [.11, .08, .02], 6, "log") for x in (-1, 1)] + [tube([(x * .93, 2.2, -.12), (x * .5, 2.7, -.1), (x * .5, 3.1, 0)], [.09, .06, .02], 6, "log") for x in (-1, 1)]
    h += [clump(q, r, rng=RNG) for q, r in (((0, 1.15, -.25), .55), ((-.5, 1.05, -.2), .4), ((.5, 1.05, -.2), .4), ((-1.35, 3.0, .1), .28), ((1.35, 3.0, .1), .28))]
    n = {"frame": (f, (0, 0, 0)), "body": (b, (0, 3.9, 0)), "head": (move(h, *H), tuple(H), "body")}
    for s, x in (("r", -1), ("l", 1)):
        S = V(x * 1.75, 6.5, 0)
        E = S - (0, 2.1, 0)
        n[f"arm_{s}"] = ([limb(S + (0, .15, 0), E, .48, .36, "log", 1.1, 9), ball(S, (.56, .52, .56), "log", 10), tube([S + (x * .35, 0, .2), S + (x * .42, -1.1, .1), E + (x * .2, 0, -.2)], [.12, .13, .08], 6, "log"), clump(S + (x * .25, .35, 0), .48, rng=RNG)], tuple(S), "body")
        n[f"fore_{s}"] = ([ball(E, .42, "log", 9), limb(E, E - (0, 1.75, 0), .38, .42, "log", 1.2, 9), torus((0, 0, 0), .46, .09, "accent").move(*(E - (0, 1.3, 0)), r=rot((1, 0, 0), 90)), clump(E + (x * .1, .05, -.35), .30, rng=RNG)] + band(hand(E - (0, 1.7, 0), .95, "log", claws=False), "x", "log"), tuple(E), f"arm_{s}")
    L = V(-1.75, 6.5 - 2.1 - 2.45, .62)
    n["load"] = (boulder(L, .62, "E"), tuple(L), "fore_r")
    d = engine(n, {"body": {"sway": [1.4, 0, .8]}, "head": {"sway": [3, 1.4, .8, 6]}, "arm_l": {"sway": [3, .8, .8]}, "fore_l": {"sway": [4, 1.6, .8]}, "arm_r": {"sway": [2, .4, .8]}}, 700, [5.0, 10.1, 7.2], [((1.2, 5.6, .8), 1.0), ((-1.4, 1.2, 0), .9)], 13)
    d["poses"] = {"wind": {"body": [-12, -18, 0], "head": [8, 14, 0], "arm_r": [168, 0, -6], "fore_r": [-52], "arm_l": [-62, 0, 14], "fore_l": [-20]},
                  "release": {"body": [10, 14, 0], "head": [-4, -10, 0], "arm_r": [204, 0, 14], "fore_r": [-10], "arm_l": [16, 0, 16], "fore_l": [-40]},
                  "follow": {"body": [27, 28, 0], "head": [-18, -14, 0], "arm_r": [306, 0, 20], "fore_r": [-20], "arm_l": [36, 0, 20], "fore_l": [-36]},
                  "idle": {"body": [2, 0, 0], "head": [2, 0, 0], "arm_r": [354, 0, -6], "fore_r": [-16], "arm_l": [-4, 0, 6], "fore_l": [-18]},
                  "reach": {"body": [-6, -30, -8], "head": [22, -30, 0], "arm_r": [402, 0, -4], "fore_r": [-6], "arm_l": [-28, 0, 12], "fore_l": [-40]}}
    d["grab"] = .46
    return d


def e_ram():
    f = []
    for z in (-2.3, 0, 2.3):  # living arches, grown from the shoulders of the legs
        f += [tube([(-1.45, 1.5, z), (-1.35, 2.7, z), (-.7, 3.5, z + .1), (.05, 3.75, z), (.75, 3.5, z - .1), (1.35, 2.7, z), (1.45, 1.5, z)], [.26, .22, .19, .18, .19, .22, .26], 8, "log")]
        f += [clump((x * 1.5, 1.9, z), .3, rng=RNG) for x in (-1, 1)]
    f += [tube([(x, y, -2.9), (x * 1.03, y + .1, -1), (x * 1.03, y + .05, 1), (x, y, 2.9)], [.12, .16, .16, .10], 7, "log") for x, y in ((-1.42, 1.65), (1.42, 1.65), (0, 3.7), (-1.05, 3.05), (1.05, 3.05))]
    for i, z in enumerate(np.linspace(-2.7, 2.7, 8)):  # roof of big leaves
        for x in (-1, 1):
            y = .06 * (i % 2)
            leaf = lambda q, h, a, b, c: [(x * q, h + y, z + a), (x * q, h + .05 + y, z + b), (x * q, h - .07 + y, z + c)]
            f += [sheet([leaf(0, 4.0, -.45, 0, .45), leaf(1.0, 3.5, -.52, 0, .50), leaf(1.65, 2.95, -.42, -.05, .32), leaf(2.0, 2.5, -.18, -.12, -.06)], "roof")]
    f += [clump((0, 4.0, z), .34, rng=RNG) for z in np.linspace(-2.5, 2.5, 6)] + [p for z in (-1.2, .6, 2.0) for x in (-1, 1) for p in flower((x * .6, 4.02 - .2, z), .16)]
    f += [drape(-.75, .75, 1.3, 2.35, 0, 2, .06, .3).move(x * 1.62, 0, z, yaw=90 * x) for x in (-1, 1) for z in (-1.15, 1.15)]
    f += [tube([(x * 1.2, 3.0, 2.7), (x * 1.3, 3.3, 3.2), (x * 1.3, 3.0, 3.45)], .05, 5, "log") for x in (-1, 1)] + [ball((x * 1.3, 2.8, 3.45), (.14, .19, .14), "glow", 8, "glow") for x in (-1, 1)]
    log = [tube([(0, 1.6, -3.3), (.03, 1.62, -1), (-.02, 1.58, 1.4), (0, 1.6, 3.0)], [.40, .44, .42, .36], 11, "log")] + [lathe([(.47, -.1), (.47, .1)], 11, "accent", core="accent").move(0, 1.6, z, r=rot((1, 0, 0), 90)) for z in (-2.6, -1.0, 1.0, 2.4)] + [clump((.1, 2.0, z), .22, rng=RNG) for z in (-1.9, .2, 1.8)]
    # the stag, carved in pale wood with golden antlers
    s = [limb((0, -.05, -.35), (0, .10, .15), .36, .34, "plaster", 1.05, 10, "plaster"), ball((0, .14, .22), (.33, .34, .36), "plaster", 11, "plaster"), limb((0, .06, .35), (0, -.10, .95), .27, .17, "plaster", 1.0, 9, "plaster"), ball((0, -.09, .96), (.18, .15, .12), "log", 8)]
    s += [ball((x * .27, .20, .38), (.07, .08, .10), "glow", 7, "glow") for x in (-1, 1)] + [tube([(x * .26, .34, .05), (x * .55, .48, -.05), (x * .72, .44, -.18)], [.09, .10, .015], 6, "plaster", core="plaster") for x in (-1, 1)]
    for x in (-1, 1):
        a = [V(x * .15, .42, .12), V(x * .45, .80, -.10), V(x * .85, 1.05, -.05), V(x * 1.0, 1.35, .25)]
        s += [tube(a, [.10, .085, .07, .015], 7, "accent", core="accent")] + [tube([p, p + q * .6 + (0, .06, 0), p + q], [.06, .05, .012], 6, "accent", core="accent") for p, q in ((V(x * .33, .64, -.02), V(x * .1, .12, .55)), (a[1], V(x * .02, .42, .25)), ((a[1] + a[2]) / 2, V(-x * .02, .45, .15)), (a[2], V(x * .28, .16, .28)))]
    log += move(s, 0, 1.6, 2.75)
    n = {"frame": (f, (0, 0, 0)), "ram": (log, (0, 1.6, 0))}
    hang(n, (.85, 3.1), (.40, 1.7), (-1.7, 1.5), "leaf", .06)
    legs = {}
    for i, z in enumerate((-2.3, 0, 2.3)):  # six root legs walk in two groups
        for s, x in (("l", 1), ("r", -1)):
            P = V(x * 1.45, 1.6, z)
            ps = [ball(P, (.34, .34, .36), "log", 9), tube([P, P + (x * .28, -.45, .05), P + (x * .30, -1.05, .0), P + (x * .20, -1.5, .05)], [.28, .25, .19, .20], 8, "log")]
            ps += [tube([P + (x * .20, -1.42, .05), P + V(x * .20 + np.sin(a) * .25, -1.50, .05 + np.cos(a) * .3), P + V(x * .20 + np.sin(a) * .45, -1.62, .05 + np.cos(a) * .55)], [.13, .10, .02], 6, "log") for a in (0, x * 1.1, 3.1)]
            k = f"leg_{'bmf'[i]}{s}"
            n[k] = (ps, tuple(P))
            legs[k] = {"step": [20, ((i + (x > 0)) % 2) * .5, 1.1]}
    d = engine(n, legs, 900, [3.9, 4.6, 7.8], [((1.0, 3.2, -1.6), 1.0), ((-1.4, 1.6, 1.7), .8)], 12, crew=4)
    d["poses"] = swing(48, -36)
    return d


MACHINES = {
    "H": {"S01": ("Lion Catapult", h_catapult), "S02": ("Royal Trebuchet", h_trebuchet), "S03": ("Golden Ram", h_ram)},
    "E": {"S01": ("Bending Willow", e_tree), "S02": ("Rooted Giant", e_giant), "S03": ("Stag Ram", e_ram)},
    "N": {"S01": ("Grave Hurler", n_zombie), "S02": ("Tower of Bones", n_tower), "S03": ("Horned Hearse", n_ram)}}

def inner(fn):
    """Keeps bones and gold away from the edge of their strip: from afar the glowing strip beside it would shine through."""
    y0, h = texture.STRIPS["accent"]
    lo, hi = y0 / texture.H, (y0 + h) / texture.H

    def wrapped(*a, **k):
        out = fn(*a, **k)
        for t in out:
            v = t[:, 7]
            if v.min() >= lo and v.max() <= hi:
                t[:, 7] = (lo + hi) / 2 + (v - (lo + hi) / 2) * .5
        return out
    return wrapped


if __name__ == "__main__":
    at = sys.argv.index("--")
    folder, race, only = sys.argv[at + 1], sys.argv[at + 2], sys.argv[at + 3:]
    os.makedirs(folder, exist_ok=True)
    sys.argv = sys.argv[:at + 1] + [folder, race]
    exec(_src)  # build(), states() and debris() of build.py
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import kit
    kit.layout = layout = inner(layout)
    texture.PAL[race] = {**texture.PAL[race], **PAINT[race]}
    if not only or "textures" in only:
        texture.build(race, folder)
    meta = {}
    for k, (title, fn) in MACHINES[race].items():
        if not only or k in only:
            pid = f"{race}-{k}"
            pieces.setup(race, zlib.crc32(pid.encode()))
            RNG = np.random.default_rng(zlib.crc32(pid.encode()))
            d = fn()
            d["debris"] = {"H": "wood", "E": "wood", "N": "stone"}[race]
            meta[pid] = {**build(pid, title, d, folder, "", race), "poses": d["poses"], "grab": d.get("grab", 0), "source": "Generated by assets_src/buildings/machines.py"}
    json.dump(meta, open(f"{folder}/.meta_{race}m.json", "w"))
