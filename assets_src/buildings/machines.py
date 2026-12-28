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
    "E": dict(log=(.24, .17, .12), wood=(.33, .23, .15), plaster=(.40, .39, .36), big=(.34, .34, .31), core=(.40, .31, .21), glow=(1.0, .66, .22), glass=(1.0, .66, .22), accent=(.55, .50, .39), leaf=(.13, .17, .09), roof=(.30, .23, .09), thatch=(.42, .33, .20), metal=(.20, .19, .18), gap=(.10, .07, .05)),
    "N": dict(big=(.25, .25, .26), roof=(.12, .12, .14), core=(.20, .18, .17), accent=(.50, .46, .36), glow=(.25, 1.0, .55), glass=(.16, .62, .38), thatch=(.38, .31, .22), wood=(.17, .12, .10), log=(.20, .15, .12), metal=(.17, .17, .19), leaf=(.20, .22, .16))}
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


# --- Necropolis and elves: wagons after the player's drawings ----------------------------------------------------------
# The arms, pivots and poses are those of the human machines (siege.py), so they wind, throw and follow through alike.
ARM = V(0, np.sin(np.radians(14)), -np.cos(np.radians(14)))  # the cocked catapult arm
PIV = V(0, .95, -.1)
END = PIV + ARM * 3.1
TOP = 6.6
LONG = V(0, -np.sin(np.radians(41)), -np.cos(np.radians(41)))  # the cocked trebuchet arm
SHORT, TIP = V(0, TOP, 0) - LONG * 2.2, V(0, TOP, 0) + LONG * 8.0
POUCH = V(0, .62, TIP[2] + 3.6)
THROW = {"wind": {"arm": [0]}, "release": {"arm": [66]}, "follow": {"arm": [84]}, "idle": {"arm": [82]}, "reach": {"arm": [40], "winch": [720]}, "wait": {"arm": [0], "winch": [1440]}}
SLING = {"wind": {"arm": [0]}, "release": {"arm": [112], "counterweight": [-112], "sling": [104]}, "follow": {"arm": [146], "counterweight": [-138], "sling": [150]},
         "idle": {"arm": [139], "counterweight": [-139], "sling": [40]}, "reach": {"arm": [60], "counterweight": [-60], "sling": [-12]}}
WHEELS = (("wheel_fl", 1, 1), ("wheel_fr", -1, 1), ("wheel_bl", 1, -1), ("wheel_br", -1, -1))


def ring(x, y, z, r, w, strip, n=12):
    """A hoop around the X axis."""
    return tube([(x, y + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, n + 1)], w, 4, strip, core=strip)


def hearse_wheel(x, z, r=.66):
    """Thin spoked wheel with an iron tyre."""
    q = rot((0, 0, 1), -90)
    ps = [lathe([(r * .82, -.09), (r, -.09), (r, .09), (r * .82, .09), (r * .82, -.09)], 14, "wood", core="wood", smooth=0).move(x, r, z, r=q), ring(x, r, z, r, .05, "metal", 14)]
    ps += [beam((x, r - np.cos(a) * r * .84, z - np.sin(a) * r * .84), (x, r + np.cos(a) * r * .84, z + np.sin(a) * r * .84), .08) for a in np.arange(4) * np.pi / 4]
    ps += [lathe([(.17, -.17), (.17, .13), (.07, .26)], 8, "metal", core="metal").move(x, r, z, r=rot((0, 0, 1), -90 * np.sign(x)))]
    return ps, (x, r, z)


def disc_wheel(x, z, r=.66):
    """Thick wooden disc bound with iron."""
    q = rot((0, 0, 1), -90)
    ps = [lathe([(r * .9, -.19), (r, -.11), (r, .11), (r * .9, .19)], 11, "wood", core="wood", smooth=0).move(x, r, z, r=q), ring(x + np.sign(x) * .2, r, z, r * .72, .05, "metal", 11)]
    ps += [box(x - .22, x + .22, r - .07, r + .07, z - r * .85, z + r * .85, "log", core="log"), box(x - .23, x + .23, r - r * .85, r + r * .85, z - .07, z + .07, "log", core="log")]
    ps += [lathe([(.19, -.25), (.19, .24), (.08, .3)], 8, "metal", core="metal").move(x, r, z, r=rot((0, 0, 1), -90 * np.sign(x)))]
    return ps, (x, r, z)


def lantern(x, y, z, s=1.0):
    """Hangs below the point given."""
    return [tube([(x, y, z), (x, y - .2 * s, z)], .025, 4, "metal", core="metal"), box(x - .13 * s, x + .13 * s, y - .58 * s, y - .24 * s, z - .13 * s, z + .13 * s, "glass", (.85, .85), core="glow"),
            box(x - .17 * s, x + .17 * s, y - .25 * s, y - .17 * s, z - .17 * s, z + .17 * s, "metal", (.5, .5), core="metal"), box(x - .16 * s, x + .16 * s, y - .66 * s, y - .57 * s, z - .16 * s, z + .16 * s, "metal", core="metal")]


def ogive(at, w, spring, apex, r, strip, side=False):
    """Pointed arch on two posts, foot at `at`; across X, or along Z."""
    h = w / 2
    pts = [(-h, 0), (-h, spring), (-h * .72, spring + (apex - spring) * .62), (0, apex), (h * .72, spring + (apex - spring) * .62), (h, spring), (h, 0)]
    return tube([V(*at) + (V(0, y, a) if side else V(a, y, 0)) for a, y in pts], r, 4, strip, core=strip)


def pinnacle(x, y, z, h=1.0, w=.16):
    return [box(x - w, x + w, y - .1, y + .22, z - w, z + w, "big", core="big"), spike((x, y + .2, z), (x, y + .2 + h, z), w * 1.15, "big"), ball((x, y + .22 + h, z), .07, "accent", 6, "accent")]


def bones(at, n=5, s=.45):
    ps = []
    for i in range(n):
        c, a = V(*at) + (RNG.uniform(-.2, .2), .03 * i, RNG.uniform(-.45, .45)), RNG.uniform(0, 3.1)
        d = V(np.sin(a), RNG.uniform(-.2, .4), np.cos(a)) * s * .5
        ps += bone(c - d, c + d, .05)
    return ps


def coil():
    return [tube([(-1.2, .95, -.1), (1.2, .95, -.1)], .24, 8, "thatch", core="thatch")]


def winch():
    return [tube([(-1.25, 1.12, -2.1), (1.25, 1.12, -2.1)], .13, 8, "log")] + [beam((x, 1.12 - .5 * c, -2.1 - .5 * s), (x, 1.12 + .5 * c, -2.1 + .5 * s), .07) for x in (-1.3, 1.3) for c, s in ((1, 0), (0, 1))]


def thrower(frame, arm, load, at, wheels, height):
    n = {"frame": (frame, (0, 0, 0)), "arm": (arm, tuple(PIV)), "load": (load, tuple(at), "arm"), "winch": (winch(), (0, 1.12, -2.1)),
         **{k: wheels(1.4 * x, 1.75 * z) for k, x, z in WHEELS}}
    d = engine(n, {**{k: {"axis": "x", "radius": .66} for k, *_ in WHEELS}, "load": {"release_deg": 70}}, 400, [3.3, height, 5.6], [((.9, 2.7, .6), .8), ((-1.0, .9, -2.0), .7)], 10)
    d["poses"], d["grab"] = THROW, .13
    return d


def n_catapult():
    f = [beam((x, .75, -2.7), (x, .75, 2.6), .3, .34) for x in (-.95, .95)] + [beam((-1.2, .75, z), (1.2, .75, z), .26) for z in (-2.45, -1.2, 1.1, 2.35)]
    for x in (-.95, .95):
        f += [beam((x, .85, .55), (x, 3.0, .55), .3), beam((x, .9, 2.3), (x, 2.7, .66), .24), beam((x, .9, -1.0), (x, 2.0, .42), .2)]
        f += [spike((x, 3.05, .55), (x, 3.85, .55), .2, "metal"), box(x - .2, x + .2, 2.82, 3.18, .36, .74, "metal", core="metal"), box(x - .22, x + .22, .55, 1.1, -.38, .22, "metal", core="metal")]
        s = np.sign(x)
        f += [spike((s * 1.1, .75, z), (s * 1.75, .62, z + .1), .09) for z in (-.6, .1, .8)] + move(skull((0, 0, 0), .24)[0], s * 1.18, 1.35, .55)
        f += lantern(s * 1.32, 2.5, .55, .8)
    f += [beam((-1.3, 3.0, .55), (1.3, 3.0, .55), .32), tube([(-.55, 2.98, .40), (.55, 2.98, .40)], .22, 8, "thatch", core="thatch"), ogive((0, 3.1, .55), 1.9, 0, .8, .09, "metal")] + coil()
    f += move(pieces.pennant(3.6, h=.9, L=.8), 0, 0, .55)
    # the open coffin at the end of the arm
    o = [(-.3, -.85), (.3, -.85), (.55, .25), (.34, .85), (-.34, .85), (-.55, .25)]
    c = [prism(o, -.12, .02, "y", "wood", core="wood"), prism([(a * .82, b * .9) for a, b in o], .02, .14, "y", "glow", core="glow")]
    for (a, b), (e, g) in zip(o, o[1:] + o[:1]):
        c += [beam((a, .18, b), (e, .18, g), .12, .42), beam((a, .41, b), (e, .41, g), .09, .07, "metal", core="metal")]
    c += bones((0, .26, 0), 6, .7) + move(skull((0, 0, 0), .2)[0], .05, .36, -.25)
    c += [prism([(a * .9, b * .9) for a, b in o], 0, .1, "y", "wood", core="wood").move(0, .55, -1.15, r=rot((1, 0, 0), -62))]  # the lid thrown back
    q = rot((1, 0, 0), 14)
    arm = [beam(PIV - ARM * .25, END, .28, w1=.2)] + [box(-.19, .19, -.13, .13, -.14, .14, "metal", core="metal").move(*(PIV + ARM * t), r=q) for t in (.9, 1.8, 2.5)] + [p.move(*(END + (0, .05, 0)), r=q, s=1.3) for p in c]
    at = END + (0, .5, 0)
    load = move(skull((0, 0, 0), .3)[0], *at) + [ball(at + (x * .28, -.06, z), .17, "accent", 7, "accent") for x, z in ((-1, -1), (1, -.6), (.3, 1.3))] + [ball(at + (0, .1, -.2), .16, "glow", 6, "glow")]
    return thrower(f, arm, load, at, hearse_wheel, 4.6)


def n_tower():
    f = [beam((x, .55, -4.4), (x, .55, 3.0), .3, .34) for x in (-1.5, 1.5)] + [beam((-1.6, .55, z), (1.6, .55, z), .3) for z in (-4.2, -1.9, 2.6)]
    X, Z0, Z1 = 1.3, -1.0, 2.4
    for x in (-X, X):
        for z in (Z0, Z1):  # corner buttresses with pinnacles
            f += [box(x - .25, x + .25, .5, 4.9, z - .25, z + .25, "big", (.78, .78), core="big"), box(x - .15, x + .15, 4.9, 7.6, z - .15, z + .15, "big", core="big")] + pinnacle(x, 7.6, z, 1.5, .2)
            f += [box(x - .32, x + .32, y, y + .16, z - .32, z + .32, "big", core="big") for y in (.55, 2.55)]
        for y, spring, apex in ((2.85, .9, 1.75), (5.05, 1.45, 2.45)):  # two storeys of pointed windows in the sides
            f += [ogive((x, y, z), 1.45, spring, apex, .11, "big", True) for z in (Z0 + .85, Z1 - .85)] + [beam((x, y - .05, Z0), (x, y - .05, Z1), .26, .2, "big", core="big")]
        f += [box(x - .08, x + .08, 2.9, 3.9, z - .34, z + .34, "glass", core="glow") for z in (Z0 + .85, Z1 - .85)]
        f += [box(x - .12, x + .12, .7, 2.5, Z0 + .2, Z1 - .2, "big", core="big")] + [spike((x, 2.6, (Z0 + Z1) / 2), (x * 1.55, 2.95, (Z0 + Z1) / 2), .12, "big")]
        f += [beam((x * 1.5, .6, -2.9), (x, 4.4, Z0), .28), tube([(x * 1.02, TOP, -.0), (x, TOP, 0)], .28, 8, "metal")] + lantern(x * 1.45, 5.0, Z1, 1.1)
        f += [box(x - .16, x + .16, TOP - .28, TOP + .2, Z0, .28, "big", core="big")]
    f += [tube([(-X - .1, TOP, 0), (X + .1, TOP, 0)], .13, 8, "metal")]
    # the front: a door, a gable over it and a row of windows
    f += [box(-X, X, .7, 4.6, Z1 - .18, Z1 + .02, "big", core="big"), box(-.48, .48, .7, 1.9, Z1, Z1 + .08, "wood", core="wood"), ogive((0, .7, Z1 + .12), 1.1, 1.2, 2.0, .12, "accent")]
    f += [ogive((x * .72, 2.85, Z1 + .09), .52, .8, 1.35, .07, "accent") for x in (-1, 0, 1)] + [box(x * .72 - .2, x * .72 + .2, 2.9, 3.7, Z1, Z1 + .06, "glass", (.6, .6), core="glow") for x in (-1, 0, 1)]
    f += [beam((x, 4.55, Z1 + .1), (0, 5.5, Z1 + .1), .18, .14, "big", core="big") for x in (-X, X)] + pinnacle(0, 5.35, Z1 + .1, .7, .12) + [beam((-X, 4.6, Z1), (X, 4.6, Z1), .3, .24, "big", core="big")]
    f += [beam((x, .55, -4.4), (x, .55, -1.2), .1) for x in (-.9, .9)]  # rails for the sling
    for x in (-1, 1):
        for z in (-3.2, 1.6):
            f += hearse_wheel(x * 1.85, z, .62)[0]
        f += [tube([(x * 1.4, .62, z), (x * 1.9, .62, z)], .1, 6, "metal") for z in (-3.2, 1.6)]
    f += move(pieces.pennant(TOP + .2, h=2.6, L=1.0), -X, 0, Z0)
    # arm: a spine on a bone beam; the bell is its counterweight
    arm = [beam(SHORT - LONG * .25, TIP, .34, .3, "wood", w1=.17)]
    for t in np.arange(-1.8, 7.4, .55):
        k = 1 - max(t, 0) / 12
        arm += [ball(V(0, TOP, 0) + LONG * t + (0, .24 * k, 0), (.22 * k, .14 * k, .2 * k), "accent", 7, "accent"), spike(V(0, TOP, 0) + LONG * t + (0, .3 * k, 0), V(0, TOP, 0) + LONG * (t - .15) + (0, .65 * k, 0), .07 * k)]
    arm += move(skull((0, 0, 0), .34)[0], *(SHORT - LONG * .35))
    bell = [tube([SHORT - (x, 0, 0), SHORT - (x, .55, 0)], .08, 5, "metal", core="metal") for x in (-.18, .18)]
    bell += [lathe([(.0, 1.15), (.34, 1.08), (.46, .75), (.52, .35), (.78, .0), (.66, .0), (.0, .2)], 12, "thatch", core="thatch", smooth=40).move(*(SHORT - (0, 1.95, 0)), s=1.25),
             ring_y(SHORT - (0, 1.9, 0), .95, .08, "accent"), ball(SHORT - (0, 2.08, 0), .2, "metal", 8, "metal")]
    sl = [rope(TIP + (x * .08, 0, 0), POUCH + (x * .34, .12, -.2)) for x in (-1, 1)] + [lathe([(0, 0), (.4, .08), (.5, .32), (.4, .28), (0, .1)], 8, "wood", core="wood").move(*(POUCH - (0, .08, 0)))]
    at = POUCH + (0, .36, 0)
    load = move(skull((0, 0, 0), .4)[0], *at) + [ball(at + (0, .05, -.1), .3, "glow", 7, "glow")]
    n = {"frame": (f, (0, 0, 0)), "arm": (arm, (0, TOP, 0)), "counterweight": (bell, tuple(SHORT), "arm"), "sling": (sl, tuple(TIP), "arm"), "load": (load, tuple(at), "sling")}
    d = engine(n, {"load": {"release_deg": 135}}, 700, [4.4, 9.2, 9.0], [((1.2, 5.6, .8), 1.2), ((-1.4, .8, -3.4), 1.0)], 13)
    d["poses"], d["grab"] = SLING, .13
    return d


def ring_y(c, r, w, strip, n=12):
    return tube([V(*c) + (r * np.cos(a), 0, r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, n + 1)], w, 4, strip, core=strip)


def rammer(f, head, wheels, chain, strip, size):
    n = {"frame": (f, (0, 0, 0)), "ram": (head, (0, 1.6, 0)), **{k: wheels(1.75 * x, 2.0 * z, .66) for k, x, z in WHEELS}}
    hang(n, chain[0], chain[1], (-1.6, 1.2), strip, .05)
    d = engine(n, {k: {"axis": "x", "radius": .66} for k, *_ in WHEELS}, 900, size, [((1.0, 3.2, -1.6), 1.0), ((-1.4, 1.6, 1.7), .8)], 12, crew=4)
    d["poses"] = swing(48, -36)
    return d


def n_ram():
    f = [beam((x, .7, -3.0), (x, .7, 3.0), .34) for x in (-1.3, 1.3)] + [beam((-1.45, .7, z), (1.45, .7, z), .26) for z in (-2.85, -.95, .95, 2.85)]
    for x in (-1.3, 1.3):
        for z in (-2.7, 0, 2.7):
            f += [box(x - .19, x + .19, .8, 3.2, z - .19, z + .19, "big", core="big"), box(x - .26, x + .26, .8, 1.15, z - .26, z + .26, "big", core="big")] + pinnacle(x, 3.2, z, .85 if z else .5)
            if z:
                f += move(skull((0, 0, 0), .2)[0], x + np.sign(x) * .2, 2.85, z)
        f += [ogive((x, .9, z), 2.3, 1.35, 2.35, .13, "accent", True) for z in (-1.35, 1.35)] + [beam((x, 3.25, -2.75), (x, 3.25, 2.75), .3, .28, "big", core="big")]
        f += [beam((x, 1.25, -2.7), (x, 1.25, 2.7), .12, .16, "big", core="big")] + [box(x - .05, x + .05, .85, 1.25, z - .07, z + .07, "big", core="big") for z in np.arange(-2.25, 2.3, .45)]
        f += [p for z in (-1.35, 1.35) for p in lantern(x * 1.12, 3.0, z)]
    f += move(pieces.gable(-2.95, 2.95, 1.4, 3.3, 1.75, .25, "roof"), yaw=90)
    f += [tube([(0, 5.08, -3.0), (0, 5.08, 3.0)], .09, 5, "metal", core="metal")] + [spike((0, 5.1, z), (0, 5.55, z), .08, "metal") for z in np.arange(-1.6, 1.7, .8)]
    for z in (-2.95, 2.95):  # gable ends: arch, rose window and finial
        f += [beam((x, 3.3, z), (0, 5.15, z), .26, .24, "big", core="big") for x in (-1.45, 1.45)] + [beam((-1.45, 3.3, z), (1.45, 3.3, z), .24, .24, "big", core="big")]
        f += [hoop((0, 4.05, z), .38, .08, "accent"), lathe([(.33, -.05), (.33, .05)], 10, "glass", core="glow").move(0, 4.05, z, r=rot((1, 0, 0), 90))] + pinnacle(0, 5.1, z, .9, .14)
    f += move(pieces.pennant(5.3, h=1.0, L=.8), 0, 0, -2.95)
    # a stone sarcophagus with a great skull at its head
    o = [(-.45, -2.6), (.45, -2.6), (.72, .8), (.5, 2.5), (-.5, 2.5), (-.72, .8)]
    c = [prism(o, 1.2, 1.9, "y", "big", core="big"), prism([(a * 1.1, b * 1.02) for a, b in o], 1.9, 2.05, "y", "big", core="big"), prism([(a * .75, b * .92) for a, b in o], 2.05, 2.22, "y", "big", core="big")]
    c += [prism([(a * 1.07, b * 1.02) for a, b in o], y, y + .09, "y", "metal", core="metal") for y in (1.18, 1.78)] + [box(-.09, .09, 2.2, 2.3, -1.9, 1.5, "accent", core="accent"), box(-.36, .36, 2.2, 2.3, .4, .58, "accent", core="accent")]
    sk, jw = skull((0, 0, 0), .7)
    c += [tube([(0, 1.6, 2.4), (0, 1.66, 3.1)], .3, 8, "big", core="big")] + move(sk + jw, 0, 1.68, 3.2) + [lathe([(.52, 0), (.64, .15), (.52, .3)], 10, "metal", core="metal").move(0, 1.6, 2.3, r=rot((1, 0, 0), 90))]
    return rammer(f, c, hearse_wheel, ((1.05, 3.15), (.62, 1.75)), "metal", [4.0, 5.6, 7.8])


def antler(at, side, s=1.0, r=.09):
    """A stag's antler rising from `at` towards `side` (±1), `s` metres tall."""
    a = [V(*at) + V(side * x, y, z) * s for x, y, z in ((0, 0, 0), (.22, .34, -.08), (.38, .68, -.03), (.34, 1.0, .12))]
    ps = [tube(a, [r * s ** .5 * 1.3, r * s ** .5, r * s ** .5 * .8, .012], 6, "accent", core="accent")]
    ps += [tube([p, p + V(side * x, y, z) * s * .55 + (0, .02, 0), p + V(side * x, y, z) * s], [r * s ** .5 * .8, r * s ** .5 * .55, .01], 5, "accent", core="accent")
           for p, (x, y, z) in ((a[1], (-.06, .2, .34)), (a[2], (-.12, .38, .14)), (a[2], (.3, .18, .05)))]
    return ps


def moss(at, r=.22):
    return clump(at, r, rng=RNG, squash=.45)


def vine_round(a, b, r=.15, turns=3):
    """Ivy wound around a beam from a to b, with a few leaves."""
    a, b = V(*a), V(*b)
    x = norm(np.cross(b - a, (.3, .2, 1.0)))
    y = norm(np.cross(b - a, x))
    pts = [a + (b - a) * t + (x * np.cos(t * turns * 6.28) + y * np.sin(t * turns * 6.28)) * r for t in np.linspace(0, 1, turns * 6 + 1)]
    return [tube(pts, .035, 4, "leaf", core="leaf")] + [clump(p, .1, rng=RNG, squash=.6) for p in pts[1::4]]


def roots(at, out, r=.22):
    at = V(*at)
    return [tube([at + (0, .5, 0), at + V(out * np.cos(a) * .45, .05, np.sin(a) * .6), at + V(out * np.cos(a) * .9, -.22, np.sin(a) * 1.15)], [r, r * .6, .03], 6, "log") for a in (-1.1, .1, 1.2)]


def e_catapult():
    f = [beam((x, .75, -2.7), (x, .75, 2.6), .34, .38, "log", core="log") for x in (-.95, .95)] + [beam((-1.2, .75, z), (1.2, .75, z), .28) for z in (-2.45, -1.2, 1.1, 2.35)]
    for x in (-1, 1):  # two great antlers hold the crossbar
        f += [tube([(x * .95, .8, .75), (x * 1.0, 2.0, .65), (x * 1.08, 3.05, .55)], [.3, .23, .17], 8, "accent", core="accent")] + antler((x * 1.06, 2.95, .55), x, 1.45, .13)
        f += [tube([(x * 1.05, 2.0, .65), (x * 1.55, 2.45, 1.0), (x * 1.6, 3.2, 1.25)], [.13, .09, .012], 6, "accent", core="accent"), beam((x * .95, .9, 2.3), (x * 1.0, 2.5, .7), .24, strip="log", core="log")]
        f += vine_round((x * .95, .9, .75), (x * 1.08, 2.9, .57), .28, 2) + [moss((x * .95, .98, z), .27) for z in (-2.2, -.7, 1.7)] + lantern(x * 1.45, 2.7, .55, .9)
    f += [beam((-1.3, 3.0, .55), (1.3, 3.0, .55), .3, strip="log", core="log"), tube([(-.55, 2.98, .40), (.55, 2.98, .40)], .22, 8, "thatch", core="thatch")] + coil()
    f += [rope((x * 1.05, 3.9, .5), (x * .9, .9, 2.5)) for x in (-1, 1)] + move(pieces.pennant(3.1, h=1.0, L=.8), 0, 0, .55)
    at = END + (0, .45, -.1)
    spoon = [lathe([(0, -.05), (.45, .05), (.62, .42), (.5, .42), (.38, .18), (0, .14)], 10, "thatch", core="thatch", smooth=0).move(*END, r=rot((1, 0, 0), 14))]
    spoon += [ring_y(END + (0, y, 0), r, .05, "log") for y, r in ((.14, .5), (.42, .62))]
    arm = [tube([PIV - ARM * .25, PIV + ARM * 1.2 + (.05, .03, 0), PIV + ARM * 2.2 - (.04, 0, 0), END], [.19, .17, .14, .12], 8, "log")] + vine_round(PIV + ARM * .5, END - ARM * .4, .19, 4) + spoon
    load = [stone(at + (x * .2, y, z * .2), .24, 3 + i) for i, (x, y, z) in enumerate(((-1, 0, -.5), (1, 0, .4), (0, .26, 0), (0, -.02, 1.2)))]
    return thrower(f, arm, load, at, disc_wheel, 4.6)


def deer_skull(c, s=1.0):
    """Looks along +Z."""
    c = V(*c)
    ps = [ball(c, (.34 * s, .32 * s, .34 * s), "accent", 10, "accent"), limb(c + V(0, -.05, .2) * s, c + V(0, -.62, .66) * s, .25 * s, .11 * s, "accent", 1.0, 8, "accent")]
    ps += [ball(c + V(x * .19, -.03, .28) * s, .1 * s, "log", 7, "log") for x in (-1, 1)]
    for x in (-1, 1):
        ps += antler(c + V(x * .18, .22, -.05) * s, x, 1.5 * s, .1)
    return ps


def e_tree():
    f = [beam((x, .55, -4.3), (x, .55, 3.0), .34, .38, "log", core="log") for x in (-1.5, 1.5)] + [beam((-1.6, .55, z), (1.6, .55, z), .3) for z in (-4.1, -1.8, 2.6)]
    for x in (-1, 1):  # a hollow dead tree: two forked trunks
        for z in (-2.3, 2.3):
            f += [tube([(x * 1.55, .4, z), (x * 1.5, 2.0, z * .68), (x * 1.2, 4.3, z * .34), (x * 1.1, TOP + .1, z * .06)], [.42, .33, .27, .22], 8, "log")] + roots((x * 1.55, .5, z), x, .24)
        f += [tube([(x * 1.45, 2.3, -1.45), (x * 1.3, 2.9, 0), (x * 1.45, 2.4, 1.45)], [.16, .2, .16], 6, "log"), tube([(x * 1.1, TOP - .2, 0), (x * 1.25, TOP + .9, .25), (x * 1.55, TOP + 1.6, .1)], [.24, .14, .02], 6, "log")]
        f += [tube([(x * 1.2, TOP, 0), (x * 1.0, TOP + .8, -.5), (x * 1.1, TOP + 1.35, -.75)], [.17, .1, .015], 5, "log"), tube([(x * 1.3, 4.0, .9), (x * 2.0, 4.55, 1.3), (x * 2.2, 5.2, 1.3)], [.16, .09, .02], 5, "log")]
        f += [tube([(x * 1.02, TOP, 0), (x * 1.3, TOP, 0)], .26, 8, "log")] + vine_round((x * 1.55, .6, 2.2), (x * 1.2, 4.6, .6), .42, 3) + lantern(x * 2.05, 4.55, 1.3, 1.2)
        f += [moss((x * 1.5, .85, z), .34) for z in (-3.4, .3)]
        for z in (-3.0, 1.7):
            f += disc_wheel(x * 1.95, z, .68)[0]
    f += [tube([(-1.35, TOP, 0), (1.35, TOP, 0)], .13, 8, "metal"), beam((-1.4, 2.9, 1.3), (1.4, 2.9, 1.3), .24, strip="log", core="log")]
    f += deer_skull((0, 4.3, 1.55), 1.15) + bone((1.55, .9, 2.9), (1.3, 3.2, 1.7), .08) + move(pieces.pennant(TOP + 1.3, h=.9, L=1.0), -1.45, 0, .2)
    f += [beam((x, .55, -4.3), (x, .55, -1.2), .1) for x in (-.9, .9)]
    arm = [tube([SHORT - LONG * .3, V(0, TOP, 0), V(.12, TOP, 0) + LONG * 3, V(-.1, TOP, 0) + LONG * 5.6, TIP], [.3, .33, .25, .18, .09], 8, "log")]
    for t, s in ((2.0, 1), (3.8, -1), (5.9, 1)):
        p = V(0, TOP, 0) + LONG * t
        arm += [tube([p, p + (s * .4, .45, -.1), p + (s * .5, .95, -.4)], [.1, .06, .012], 5, "log"), moss(p + (s * .5, .9, -.4), .2)]
    arm += [ring(0, *(V(0, TOP, 0) + LONG * t)[1:], .3, .07, "thatch", 8) for t in (-1.0, .8, 7.0)]
    c = SHORT - (0, 1.75, 0)  # an ivy cage full of stones
    cage = [rope(SHORT + (x * .1, 0, 0), c + (0, .85, 0), .06) for x in (-1, 1)]
    cage += [tube([c + (0, .9, 0), c + (np.cos(a) * .7, .55, np.sin(a) * .7), c + (np.cos(a + .35) * .95, -.1, np.sin(a + .35) * .95), c + (np.cos(a + .7) * .65, -.65, np.sin(a + .7) * .65), c + (0, -.85, 0)], .07, 5, "log") for a in np.arange(7) * 2 * np.pi / 7]
    cage += [stone(c + (x * .36, y, z * .36), .42, 7 + i) for i, (x, y, z) in enumerate(((-1, -.3, -.6), (1, -.3, .5), (-.4, -.25, 1.1), (.5, -.3, -1.1), (0, .25, 0)))]
    cage += [ring_y(c + (0, .1, 0), .95, .035, "leaf")] + [clump(c + (np.cos(a) * .92, RNG.uniform(-.3, .4), np.sin(a) * .92), .17, rng=RNG, squash=.6) for a in np.arange(8) * .8]
    sl = [rope(TIP + (x * .08, 0, 0), POUCH + (x * .34, .12, -.2)) for x in (-1, 1)] + [lathe([(0, 0), (.4, .08), (.5, .32), (.4, .28), (0, .1)], 8, "thatch", core="thatch").move(*(POUCH - (0, .08, 0)))]
    at = POUCH + (0, .36, 0)
    n = {"frame": (f, (0, 0, 0)), "arm": (arm, (0, TOP, 0)), "counterweight": (cage, tuple(SHORT), "arm"), "sling": (sl, tuple(TIP), "arm"), "load": ([stone(at, .44, 5)], tuple(at), "sling")}
    d = engine(n, {"load": {"release_deg": 135}}, 700, [4.8, 9.2, 9.4], [((1.2, 5.6, .8), 1.2), ((-1.4, .8, -3.4), 1.0)], 13)
    d["poses"], d["grab"] = SLING, .13
    return d


def leaf_roof(half, y0, y1, z0, z1):
    """Two slopes of large overlapping leaves over a plank roof."""
    ps = [sheet([[(x * half * t, y1 - (y1 - y0) * t - .1, z) for z in (z0 + .2, z1 - .2)] for t in (0, .5, 1.02)], "log") for x in (-1, 1)]
    n = 8
    w = (z1 - z0) / n
    for x in (-1, 1):
        for row in range(4):  # from the eaves up, so that each row lies over the one below
            t = 1.0 - row * .26
            for i in range(n + row % 2):
                z = z0 + w * (i + .5 - .5 * (row % 2)) + RNG.uniform(-.08, .08)
                p = lambda dt, dz, lift: (x * half * (t + dt), y1 - (y1 - y0) * (t + dt) + lift, z + dz)
                ps.append(sheet([[p(-.34, -.1 * w, .02), p(-.36, 0, .03), p(-.34, .1 * w, .02)], [p(-.1, -.66 * w, .08), p(-.1, 0, .2), p(-.1, .66 * w, .08)], [p(.14, -.06, .06), p(.22, 0, .08), p(.14, .06, .06)]],
                                "roof" if (i * 3 + row) % 5 in (0, 2) else "leaf"))
    return ps


def e_ram():
    f = [beam((x, .7, -3.0), (x, .7, 3.0), .36, .38, "log", core="log") for x in (-1.3, 1.3)] + [beam((-1.45, .7, z), (1.45, .7, z), .28) for z in (-2.85, -.95, .95, 2.85)]
    for x in (-1.3, 1.3):
        f += [beam((x, .8, z), (x, 3.25, z), .3, strip="log", core="log") for z in (-2.7, 0, 2.7)] + [beam((x, 3.2, -2.9), (x, 3.2, 2.9), .28, strip="log", core="log"), beam((x, 1.45, -2.7), (x, 1.45, 2.7), .14)]
        f += [beam((x, 2.4, z), (x, 3.15, z + s * .8), .14) for z, s in ((-2.7, 1), (0, -1), (0, 1), (2.7, -1))] + vine_round((x, .9, -2.7), (x, 3.1, -2.7), .22, 2) + vine_round((x, .9, 0), (x, 3.1, 0), .22, 2)
        f += bone((x * 1.1, .9, .2), (x * 1.08, 2.4, 1.5), .1) + [p for z in (-1.35, 2.7) for p in lantern(x * 1.22, 3.0, z + .25)] + [moss((x, .95, z), .28) for z in (-1.8, 1.7)]
    f += [beam((x, 3.25, z), (0, 4.85, z), .22, strip="log", core="log") for x in (-1.5, 1.5) for z in (-2.85, 2.85)] + [beam((-1.45, 3.22, z), (1.45, 3.22, z), .24, strip="log", core="log") for z in (-2.85, 0, 2.85)]
    f += leaf_roof(1.95, 3.0, 5.0, -3.1, 2.75) + [tube([(0, 5.05, -3.3), (.05, 5.12, 0), (0, 5.05, 3.3)], .14, 7, "log")] + [tube([(0, 5.0, z), (x * .4, 5.45, z + s * .15), (x * .45, 5.9, z + s * .05)], [.1, .06, .012], 5, "log") for z, s in ((3.15, 1), (-3.15, -1)) for x in (-1, 1)]
    f += move(pieces.pennant(5.2, h=.9, L=.8), 0, 0, -1.0)
    log = [tube([(0, 1.6, -3.3), (.03, 1.62, -1), (-.02, 1.58, 1.4), (0, 1.6, 2.9)], [.40, .46, .42, .36], 11, "log")] + [lathe([(.48, -.1), (.48, .1)], 11, "metal", core="metal").move(0, 1.6, z, r=rot((1, 0, 0), 90)) for z in (-2.6, -1.0, 1.0, 2.4)]
    # the stag, carved in wood, with great antlers
    s = [limb((0, -.05, -.35), (0, .16, .2), .42, .4, "wood", 1.05, 10, "wood"), ball((0, .22, .3), (.4, .4, .42), "wood", 11, "wood"), limb((0, .12, .45), (0, -.14, 1.15), .31, .18, "wood", 1.0, 9, "wood"), ball((0, -.13, 1.16), (.19, .16, .13), "metal", 8, "metal")]
    s += [ball((x * .33, .3, .48), (.08, .08, .1), "glow", 7, "glow") for x in (-1, 1)] + [tube([(x * .3, .46, .1), (x * .68, .6, 0), (x * .9, .52, -.15)], [.1, .11, .015], 6, "wood", core="wood") for x in (-1, 1)]
    for x in (-1, 1):
        s += antler((x * .2, .55, .2), x, 1.3, .12)
    log += [tube([(0, 1.6, 2.8), (0, 1.62, 3.5)], .38, 10, "wood")] + move(s, 0, 1.62, 3.55, s=1.08)
    return rammer(f, log, disc_wheel, ((1.0, 3.15), (.42, 1.72)), "thatch", [4.2, 5.9, 8.2])


MACHINES = {
    "H": {"S01": ("Lion Catapult", h_catapult), "S02": ("Royal Trebuchet", h_trebuchet), "S03": ("Golden Ram", h_ram)},
    "E": {"S01": ("Antler Catapult", e_catapult), "S02": ("Dead Oak", e_tree), "S03": ("Stag Ram", e_ram)},
    "N": {"S01": ("Grave Hurler", n_catapult), "S02": ("Bell Tower", n_tower), "S03": ("Chapel Hearse", n_ram)}}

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
