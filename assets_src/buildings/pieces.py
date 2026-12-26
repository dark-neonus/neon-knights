"""Castle pieces for three races: Human (H), Necropolis (N), Elf (E). Same grid and walk levels for all, so layouts are interchangeable.
Each function returns a dict: parts, kind, hp, walk boxes, and how the piece breaks (bites, stump height, number of chunks)."""
import numpy as np
from kit import *

FLOOR = 6.0            # walkway level
OUT, INN = 1.6, -1.6   # faces of the curtain wall
PAR = 2.05             # outer face of the parapet
R, rng = "H", np.random.default_rng(1)


def setup(race, seed):
    global R, rng
    R, rng = race, np.random.default_rng(seed)


def by(h, n, e):
    return {"H": h, "N": n, "E": e}[R]


def u(a, b):
    return rng.uniform(a, b)


# --- shared details, mostly made at the origin facing +Z ------------------------------------------------------------------
def horn(pts, r, **k):
    """Tapering spike of bone."""
    return tube(pts, np.linspace(1, .05, len(pts)) ** .7 * r, 5, "accent", core="accent", **k)


def bone(pts, r=.12, segs=5):
    n = len(pts)
    return tube(pts, [r * (1.35 if i in (0, n - 1) else 1) for i in range(n)], segs, "accent", core="accent")


def merlon(w=1.1, d=.5, h=.95):
    """Tooth of a battlement."""
    if R == "H":
        return [box(-w / 2, w / 2, -.05, h, -d / 2, d / 2, "stone"), box(-w / 2 - .07, w / 2 + .07, h, h + .26, -d / 2 - .07, d / 2 + .07, "trim", (.97, .2), core="trim")]
    if R == "N":
        k = u(.85, 1.2)
        return [box(-w / 2, w / 2, -.05, h * .5, -d / 2, d / 2, "stone"), tube([(0, h * .4, 0), (0, h * .95 * k, .10), (0, h * 1.75 * k, -.12)], [w * .52, w * .33, .02], 4, "trim", smooth=0, core="core")]
    a = w / 2
    return [prism([(-a, -.05), (a, -.05), (a * 1.06, h * .5), (a * .72, h * .95), (0, h * 1.5), (-a * .72, h * .95), (-a * 1.06, h * .5)], -d / 2, d / 2, "z", "trim")]


def cap_ring(n, r, y, w=1.2, d=.5, h=.95, phase=0):
    return [p for i in range(n) for p in move(merlon(w, d, h), *polar(r, y, phase + 360 / n * i), yaw=phase + 360 / n * i)]


def arch_pts(w, spring, apex, n=8):
    """Upper half of an opening, right to left: round for Humans, pointed for the others."""
    if R == "H":
        return [(w * np.cos(q), spring + (apex - spring) * np.sin(q)) for q in np.linspace(0, np.pi, n + 1)]
    right = [(w * (1 - q ** by(0, 1.7, 1.45)), spring + (apex - spring) * q) for q in np.linspace(0, 1, n // 2 + 1)]
    return right + [(-x, y) for x, y in right[:-1][::-1]]


def arch(w, y0, spring, apex, z0, z1, strip="stone", n=8, **k):
    return prism([(-w, y0), (w, y0)] + arch_pts(w, spring, apex, n), z0, z1, "z", strip, **k)


def arch_ring(w, y0, spring, apex, z0, z1, t=.4, n=8, strip="trim"):
    a = [(w, y0)] + arch_pts(w, spring, apex, n) + [(-w, y0)]
    b = [(w + t, y0)] + arch_pts(w + t, spring, apex + t * by(1, 1.5, 1.5), n) + [(-w - t, y0)]
    return [prism([b[i], b[i + 1], a[i + 1], a[i]], z0, z1, "z", strip, core="trim") for i in range(len(a) - 1)]


def slit(h=1.5):
    """Arrow slit, origin in its middle."""
    if R == "E":
        return [arch(.34, -h / 2, h * .15, h * .62, -.1, .10, "trim", 6), arch(.17, -h / 2 + .15, h * .12, h * .46, -.1, .13, "glass", 4)]
    d, dim = by(("metal", .25), ("glow", 1), 0)
    return [box(-.30, .30, -h / 2, h / 2, -.1, .10, "trim", core="trim"), box(-.09, .09, -h / 2 + .16, h / 2 - .16, -.1, .12, d, shade=dim), box(-.24, .24, -.05, .12, -.1, .125, d, shade=dim)]


def window(w=.9, h=1.5):
    """Lit window with a frame and sill, origin at the bottom middle."""
    return [arch(w / 2 + .14, -.08, h * .62, h + .16, -.12, .10, "trim", 6), arch(w / 2, .06, h * .6, h, -.12, .13, "glass", 6), box(-w / 2 - .22, w / 2 + .22, -.2, 0, -.1, .24, "trim", core="trim")]


def skull(s=1.0, horns=True):
    """Horned skull, about 1 m high at s = 1."""
    ps = [lathe([(0, -.32), (.36, -.22), (.46, .08), (.36, .38), (0, .5)], 8, "accent", smooth=50, squash=(1, 1.05), core="accent", mode="flat").move(0, .12, 0),
          box(-.24, .24, -.52, -.12, .02, .44, "accent", (1.35, 1.0), core="accent"), box(-.055, .055, -.10, .06, .40, .50, "metal", (.3, 1), shade=.25)]
    for x in (-1, 1):
        ps += [lathe([(0, -.11), (.12, 0), (0, .11)], 6, "glow", mode="flat", smooth=0).move(x * .19, .13, .40), box(x * .10 - .05, x * .10 + .05, -.62, -.48, .32, .43, "accent", (.6, .6), core="accent")]
        ps += [horn([(x * .34, .32, 0), (x * .74, .50, .04), (x * .90, .95, .12)], .13)] if horns else []
    return move(ps, s=s)


def vine(pts, r=.09, leaves=0, segs=5):
    """Living branch with foliage along it."""
    ps = [tube(pts, np.linspace(r, r * .35, len(pts)), segs, "log")]
    for _ in range(leaves):
        ps.append(clump(np.array(pts[1 + int(u(0, len(pts) - 1.01))]) + rng.normal(size=3) * (.12, .1, .05), u(.28, .46), rng=rng))
    return ps


def banner(w=1.2, h=3.0):
    """Hanging banner in team colour, origin at the top middle."""
    tip = by(-.45, .5, .5)
    rows = [[(x * w / 2 * (1 - .05 * t), -t * h - (t == 1) * (1 - abs(x)) * tip, .10 + .07 * np.sin(x * 3 + t * 5) * t) for x in (-1, -.35, .35, 1)] for t in np.linspace(0, 1, 5)]
    ps = [sheet(rows), tube([(-w / 2 - .15, .03, .08), (w / 2 + .15, .03, .08)], .045, 5, "accent", core="accent")]
    if R == "H":
        return ps + [box(-.055, .055, -h * .62, -h * .24, .14, .20, "accent"), box(-.26, .26, -h * .42, -h * .36, .14, .20, "accent")]
    if R == "N":
        return ps + move(skull(.42, False), 0, -h * .42, .12)
    return ps + [prism([(0, -h * .62), (.22, -h * .44), (0, -h * .2), (-.22, -h * .44)], .14, .20, "z", "accent")]


def pennant(y, r=.05, h=1.7, L=1.5):
    """Flag pole with a streaming pennant, foot at height y."""
    rows = [[(.04 + q * L, y + h - .1 - k * .7 * (1 - q * .85) - .1 * q, .16 * np.sin(q * 6) * q) for k in (0, 1)] for q in np.linspace(0, 1, 5)]
    return [tube([(0, y - .3, 0), (0, y + h, 0)], [r, r * .6], 5, "wood"), sheet(rows), lathe([(0, -.1), (.1, 0), (0, .16)], 5, "accent", core="accent").move(0, y + h, 0)]


def flame(s=1.0):
    return lathe([(0, 0), (.12, .10), (.08, .26), (0, .46)], 5, "glow", smooth=0, jitter=.05, rng=rng).move(s=s)


def torch():
    return [tube([(0, -.3, .02), (0, .15, .28)], [.04, .06], 4, by("wood", "accent", "log")), flame().move(0, .12, .30)]


def spire(r, y, h, segs=8, strip="roof"):
    """Tower roof with its eaves at height y."""
    if R == "H":
        import decor as D
        ps = [lathe([(r * .96, y - .16, "wood"), (r * 1.17, y), (r * .88, y + h * .10), (r * .64, y + h * .29), (0, y + h)], segs, strip, mode="cone", smooth=0 if segs < 9 else 30, core="wood")]
        ps += [lathe([(r * k * .64 + .03, y + h * (1 - .71 * k) - .1), (r * k * .64 + .07, y + h * (1 - .71 * k) + .1)], segs, "accent", core="accent", smooth=30) for k in (.42,)] if r > 1 else []
        if r > 2.1:  # small windows that look out of the roof
            ps += D.crown_of_gables(r * .94, y + h * .045, 4, r * .30, r * .34, 0) + D.crown_of_gables(r * .60, y + h * .33, 4, r * .20, r * .24, 45)
        return ps + [D.finial(y + h + .1, min(1.5, .5 + r * .3))] + (pennant(y + h + .5, L=1.1 + r * .3) if r > 1.4 else [])
    if R == "N":
        ps = [lathe([(r * .9, y - .3, "trim"), (r * 1.08, y), (r * .60, y + h * .22), (r * .34, y + h * .55), (0, y + h * 1.15)], segs, strip, mode="cone", smooth=0, core="wood")]
        ps += [horn([polar(r * .95, y - .2, a), polar(r * 1.35, y + h * .16, a), polar(r * 1.22, y + h * .42, a)], .24) for a in (45, 135, 225, 315)]
        return ps + move(skull(.6, False), 0, y + h * 1.08, 0) + [lathe([(0, 0), (.13, .3), (0, .9)], 5, "glow", smooth=0).move(0, y + h * 1.08 + .3, 0)]
    ps = [lathe([(r * .92, y - .2, "wood"), (r * 1.12, y - .05), (r, y + h * .16), (r * .74, y + h * .36), (r * .34, y + h * .56), (r * .13, y + h * .76), (0, y + h * 1.1)], segs, strip, mode="cone", smooth=30, core="wood"),
          lathe([(0, -.2), (.2, 0), (.07, .3), (0, .9)], 6, "accent", core="accent").move(0, y + h * 1.06, 0)]
    return ps + [clump(polar(r * 1.02, y + u(-.1, .3), 72 * i + u(-15, 15)), u(.55, .85) * max(.6, r / 4), rng=rng) for i in range(5)]


def hip(a, y, h, over=.5, strip="roof"):
    """Four-sided roof over a square of half size a."""
    if R == "H":
        b = a + over
        return [box(-b, b, y - .18, y, -b, b, "wood"), box(-b, b, y, y + h * .28, -b, b, strip, (.74, .74), core="wood"), box(-b * .74, b * .74, y + h * .28, y + h, -b * .74, b * .74, strip, (.02, .02), core="wood")]
    ps = spire(a * np.sqrt(2) + over, y, h, 4, strip)
    ps[0].mode = "flat"
    return ps


# --- curtain wall -------------------------------------------------------------------------------------------------------
def wall_outline():
    """Cross-section (z, y) and the strip of each edge."""
    p = [(INN, 0, "big"), (OUT + by(.34, .46, .30), 0, "big"), (OUT + .06, 1.15, "trim"), (OUT, 1.25, "stone"), (OUT, 5.05, "trim"), (PAR, 5.55, "stone"), (PAR, 6.95, "trim"), (1.5, 6.95, "stone"),
         (1.5, FLOOR, "floor"), (-1.28, FLOOR, "trim"), (-1.28, 6.16, "trim"), (INN, 6.16, "stone"), (INN, 5.7, "trim"), (INN - .10, 5.62, "trim"), (INN - .10, 5.42, "trim"), (INN, 5.34, "stone")]
    return [(a, b) for a, b, _ in p], [s for *_, s in p]


def wall_body(x0, x1):
    p, s = wall_outline()
    return prism(p, x0, x1, "x", s, "core")


def walk(x0, x1, z0=-1.28, z1=1.5, y=FLOOR):
    """Walkable box as centre and size; its top face is the floor."""
    return [round(float(q), 3) for q in ((x0 + x1) / 2, y - .1, (z0 + z1) / 2, x1 - x0, .2, z1 - z0)]


def dress(x0, x1, plain=False):
    """Battlements and, unless plain, corbels and surface detail for a stretch of wall."""
    ps, n = [], int(round((x1 - x0) / 2))
    for i in range(n):
        ps += move(merlon(1.12, .52), x0 + 1 + 2 * i, 6.95, (PAR + 1.5) / 2)
    if R == "H":
        for i in range(2 * n):
            x = x0 + .5 + i
            ps.append(prism([(OUT - .1, 4.55), (OUT + .10, 4.62), (PAR - .02, 5.42), (OUT - .1, 5.5)], x - .16, x + .16, "x", "trim", core="trim"))
        for i in range(3 * n):  # single stones standing proud of the face
            s, x, back = u(.42, .7), u(x0 + .5, x1 - .5), i % 3 == 2
            y, z = rng.integers(4, 13) * .375, (INN if back else OUT)
            d = u(.05, .10) * (-1 if back else 1)
            ps.append(box(x - s / 2, x + s / 2, y - .15, y + .15, min(z - d, z + d), max(z - d, z + d), "trim", shade=u(.72, .95), core="trim"))
    elif R == "N":
        for i in range(n):
            x = x0 + 1 + 2 * i
            ps.append(bone([(x, .1, OUT + .42), (x + .06, 1.6, OUT + .34), (x - .04, 3.6, OUT + .22), (x, 5.2, PAR + .12), (x, 6.5, PAR + .22)], .13))
            if not plain:
                ps += [bone([(x + s * .10, 2.0 + k, OUT + .24), (x + s * .45, 1.9 + k, OUT + .20), (x + s * .66, 1.6 + k, OUT - .02)], .06, 4) for s in (-1, 1) for k in (0, .8, 1.6)]
            ps.append(prism([(OUT, 4.3), (PAR + .02, 5.45), (OUT, 5.5)], x + .84, x + 1.16, "x", "trim", core="trim") if x < x1 - 1.01 else prism([(OUT, 4.3), (PAR + .02, 5.45), (OUT, 5.5)], x1 - .16, x1, "x", "trim", core="trim"))
    elif not plain:
        for i in range(n):
            ps += move(arch_ring(.78, 1.25, 3.2, 4.5, OUT - .05, OUT + .12, .16, 6), x0 + 1 + 2 * i)
        for i in range(max(1, n // 2)):
            s, x, lim = rng.choice([-1, 1]), x0 + u(1.4, 2.6) + 4 * i, lambda q: float(np.clip(q, x0 + .2, x1 - .2))
            ps += vine([(lim(x), -.1, OUT + .62), (lim(x + .15 * s), 1.0, OUT + .22), (lim(x + .75 * s), 2.5, OUT + .14), (lim(x + .55 * s), 4.0, OUT + .14), (lim(x + s), 5.2, PAR + .02), (lim(x + .8 * s), 6.5, PAR + .1), (lim(x + 1.3 * s), 7.05, 1.8)], .19, 4)
            ps += vine([(lim(x + .75 * s), 2.5, OUT + .12), (lim(x - .5 * s), 3.5, OUT + .12), (lim(x - .3 * s), 4.8, OUT + .2)], .09, 1)
    return ps


def wall():
    return dict(parts=[wall_body(-2, 2)] + dress(-2, 2), kind="wall", hp=4000, size=[4, 7.9, 4], walk=[walk(-2, 2)], bites=[((.8, 7.0, 1.4), 1.5), ((-1.1, 3.6, 2.1), 1.0)], stump=.75, piece=6)


def wall_banner():
    ps = [wall_body(-2, 2)] + dress(-2, 2, True)
    for x in (-1.5, 1.5):
        if R == "E":
            ps.append(prism([(OUT - .1, 0), (OUT + .9, 0), (OUT + .5, 2.2), (OUT + .5, 3.9), (OUT + .1, 5.0), (OUT - .1, 5.0)], x - .28, x + .28, "x", "trim"))
            ps += vine([(x, 0, OUT + 1.0), (x + .3, 1.5, OUT + .72), (x - .3, 3.0, OUT + .6), (x + .2, 4.6, OUT + .4), (x, 6.2, PAR + .1)], .13, 2)
        else:
            ps += [prism([(OUT - .1, 0), (OUT + .95, 0), (OUT + .62, 1.6), (OUT + .62, 3.6), (OUT - .1, 4.6)], x - .32, x + .32, "x", ["big", "big", "stone", "trim", "stone"], "stone"),
                   box(x - .40, x + .40, 3.45, 3.68, OUT - .1, OUT + .74, "trim", core="trim")]
        ps += move(torch(), x * .62, 3.2, OUT) if R != "N" else []
    ps += move(skull(.95), 0, 4.55, OUT + .15) + move(banner(1.1, 2.6), 0, 3.95, OUT + .12) if R == "N" else move(banner(1.3, 3.1), 0, 4.75, OUT + .06)
    return dict(parts=ps, kind="wall", hp=4400, size=[4, 7.9, 5], walk=[walk(-2, 2)], bites=[((-.9, 7.0, 1.4), 1.5), ((1.2, 3.0, 2.3), 1.1)], stump=.75, piece=7)


def corner():
    """Turns the wall by 90 degrees: joins a wall at -X and one at -Z, outer sides +X and +Z."""
    p, s = wall_outline()
    n = len(p)
    v = [(-2, y, d) for d, y in p] + [(d, y, d) for d, y in p] + [(d, y, -2) for d, y in p]
    f = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in (0, 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(2 * n, 3 * n))]
    ps = [Part(v, f, s + s + ["core"] * 2)]
    e = (PAR + 1.5) / 2
    ps += move(merlon(1.0, .52), -1.0, 6.95, e) + move(move(merlon(1.0, .52), 1.0, 6.95, e), yaw=90)
    ps += [box(1.05, 2.35, 0, 1.2, 1.05, 2.35, "big", (.86, .86)), box(1.14, 2.26, 1.1, 5.2, 1.14, 2.26, "stone"), box(1.08, 2.32, 5.0, 7.5, 1.08, 2.32, "stone"), box(1.0, 2.40, 4.85, 5.08, 1.0, 2.40, "trim", core="trim")]
    if R == "H":
        ps += [box(.95, 2.45, 7.5, 7.75, .95, 2.45, "trim", core="trim"), box(1.0, 2.40, 7.75, 8.7, 1.0, 2.40, "trim", (.04, .04), core="trim")] + [box(1.10, 2.32, y - .19, y + .19, 1.10, 2.32, "trim", core="trim", shade=.9) for y in (1.9, 2.9, 3.9)]
    elif R == "N":
        ps += move(skull(.8), 1.85, 6.4, 1.85, yaw=45) + [tube([(1.7, 7.4, 1.7), (1.95, 8.6, 1.95), (1.75, 10.0, 1.75)], [.62, .36, .02], 4, "trim", smooth=0), bone([(2.5, 0, 2.5), (2.38, 2.5, 2.38), (2.45, 5.6, 2.45)], .17)]
    else:
        ps += [lathe([(.75, 7.4, "trim"), (.95, 7.55), (.62, 8.1), (.2, 8.7), (0, 9.5)], 8, "roof", mode="cone").move(1.7, 0, 1.7)] + vine([(2.7, -.1, 2.5), (2.36, 1.4, 2.3), (2.3, 3, 1.6), (2.38, 4.6, 2.3), (1.7, 5.9, 2.45), (1.2, 7.1, 2.3)], .2, 4)
    return dict(parts=ps, kind="wall", hp=4400, size=[4, 8.7, 4], walk=[walk(-2, 1.5), walk(-1.28, 1.5, -2, -1.28)], bites=[((1.6, 7.2, 1.0), 1.5), ((2.0, 3.0, 2.0), 1.0)], stump=.9, piece=7)


def stairs():
    """Eight metres of wall with a stair up to the walkway on the inner side."""
    n, x0, run, rise = 16, -3.7, .4, FLOOR / 16
    z0, z1, x2 = INN - 2.0, INN + .05, -3.7 + .4 * 15
    pts, m = [(3.9, 0), (3.9, FLOOR)], ["stone", "floor"]
    for i in range(n - 1, 0, -1):
        pts += [(x0 + run * i, rise * (i + 1)), (x0 + run * i, rise * i)]
        m += ["trim", "floor"]
    pts, m = pts + [(x0, rise), (x0, 0)], m + ["trim", "big"]
    ps = [wall_body(-4, 4)] + dress(-4, 4) + carve([prism(pts, z0, z1, "z", m, "stone")], [arch(1.0, -1, 1.9, 2.9, z0 - 1, z0 + 1.3).move(2.4)], "stone")
    ps += move(arch_ring(1.0, 0, 1.9, 2.9, z0 - .1, z0 + .1, .24), 2.4)
    if R == "N":
        ps += [bone([(x0 + .2, 1.2, z0 + .1), (x0 + 3.2, 4.1, z0 + .1), (x2, 6.95, z0 + .1), (3.8, 6.95, z0 + .1)], .1)] + [bone([(x, y, z0 + .1), (x, y + 1.05, z0 + .1)], .08, 4) for x, y in ((-3.5, .2), (-1.7, 2.0), (.1, 3.8), (1.9, 5.6), (3.7, 6))]
    else:
        ps += [prism([(x0 + .1, .02), (x0 + .1, .9), (x2, FLOOR + .6), (3.9, FLOOR + .6), (3.9, FLOOR - .1), (x2, FLOOR - .5)], z0 - .06, z0 + .2, "z", "trim", core="trim"), box(x0 - .1, x0 + .4, 0, 1.35, z0 - .15, z0 + .35, "trim", (.9, .9), core="trim")]
    if R == "E":
        ps += vine([(3.7, 0, z0 - .2), (3.3, 2, z0 - .1), (3.7, 4, z0 - .1), (2.8, 6.5, z0)], .15, 3)
    zc, zs = (z0 + z1) / 2, z1 - z0
    return dict(parts=ps, kind="stairs", hp=5000, size=[8, 7.9, 6], walk=[walk(-4, 4), walk(x2, 3.9, z0, INN + .4)] + [walk(x0 + run * i, x0 + run * (i + 1), z0, z1, rise * (i + 1)) for i in range(n - 1)],
                ramp=[x0, 0, zc, x2, FLOOR, zc, zs], bites=[((-2.2, 7.0, 1.3), 1.6), ((2.9, 6.2, -2.6), 1.4), ((1.0, 3.0, 2.2), 1.2)], stump=.75, piece=11)


# --- gatehouse and gate -------------------------------------------------------------------------------------------------
GW, GS, GA = 2.45, 3.9, 5.45  # half width, spring and top of the gate opening


def gatehouse():
    body = prism([(-3.0, 0), (2.6, 0), (2.35, 1.2), (2.3, FLOOR), (-3.0, FLOOR)], -6, 6, "x", ["big", "big", "stone", "floor", "stone"], "core")
    ps = carve([body], [arch(GW, -1, GS, GA, -9, 9, n=10)], "stone") + arch_ring(GW, 0, GS, GA, 2.15, 2.62, .46, 10) + arch_ring(GW, 0, GS, GA, -3.14, -2.9, .40, 10)
    ps += [box(-6, 6, FLOOR, 6.16, -3.05, -2.72, "trim", core="trim"), box(-6, 6, 5.4, 5.62, -3.10, -2.9, "trim", core="trim")]
    # gallery over the gate, and the drawn portcullis under it
    ps += [box(-2.8, 2.8, 5.95, 8.7, 1.5, 3.1, "stone"), box(-2.9, 2.9, 8.55, 8.75, 1.42, 3.3, "trim", core="trim")]
    ps += [prism([(2.2, 5.92), (2.4, 5.62), (3.1, 6.15), (2.2, 6.2)], x - .16, x + .16, "x", "trim", core="trim") for x in (-2.0, -1.2, -.4, .4, 1.2, 2.0)]
    ps += [p for x in (-1.9, 0, 1.9) for p in move(merlon(1.0, .5), x, 8.72, 2.95)]
    ps += [box(x - .05, x + .05, 4.25, 5.6, 1.98, 2.08, "metal") for x in (-1.5, -.75, 0, .75, 1.5)] + [box(-2.2, 2.2, 4.52, 4.62, 1.96, 2.10, "metal"), box(-1.8, 1.8, 5.05, 5.15, 1.96, 2.10, "metal")]
    r = 1.9
    for sx in (-1, 1):
        if R == "H":
            q = [lathe([(2.25, 0, "big"), (r + .05, 1.3, "trim"), (r, 1.45), (r, 9.2, "trim"), (2.3, 9.8), (2.3, 10.6, "trim"), (0, 10.6)], 12, "stone"), lathe([(r + .09, 5.5), (r + .09, 5.75)], 12, "trim", core="trim"),
                 lathe([(1.45, 10.5), (1.4, 14.0, "trim"), (1.75, 14.6), (1.75, 14.9, "trim"), (0, 14.9)], 10, "stone")] + cap_ring(6, 2.02, 10.55, .85, .42, .8, 30) + spire(1.8, 14.9, 8.0, 10)
            q += [p for a in (0, 90, 180, 270) for p in move(window(.6, 1.6), *polar(1.4, 11.6, a), yaw=a)]
        elif R == "N":
            q = [lathe([(2.4, 0, "big"), (r, 1.6), (r - .15, 5), (r, 8.8, "trim"), (2.35, 9.8), (2.35, 10.4, "trim"), (0, 10.4)], 8, "stone", smooth=0), lathe([(1.4, 10.3), (1.4, 11.2)], 8, "stone", smooth=0)]
            q += cap_ring(8, 2.1, 10.35, .7, .4, .9) + spire(1.6, 11.2, 5.0) + [bone([polar(2.25, .2, a), polar(2.02, 3, a), polar(1.95, 6.5, a), polar(2.45, 9.6, a)], .14) for a in (-23 * sx, 23 * sx, 69 * sx)]
        else:
            q = [lathe([(2.35, 0, "big"), (r, 1.5), (r - .1, 5), (r - .05, 8.6, "trim"), (2.2, 9.5, "trim"), (2.2, 9.9, "trim"), (0, 9.9)], 12, "stone"), lathe([(1.35, 9.8), (1.35, 11.2)], 10, "trim")]
            q += cap_ring(8, 1.98, 9.85, .8, .3, .75) + spire(1.7, 11.2, 4.0, 10)
            q += vine([polar(2.0 + .5 * max(0, 1 - t * 5), t * 8.8, np.degrees(sx * (t * 5.2 - .8))) for t in np.linspace(0, 1, 12)], .24, 4)
        for y, a in ((3.6, 0), (7.4, 0), (7.4, 75 * sx)):
            q += move(slit(), *polar(r - .05, y, a), yaw=a)
        ps += move(q, sx * 4.45, 0, 2.6) + move(torch(), sx * 3.2, 3.1, -3.0, yaw=180) + move(banner(1.0, 2.2), sx * 1.85, 8.3, 3.1)
    if R == "N":
        ps += move(skull(1.7), 0, 7.2, 3.2) + [horn([(x, 5.7, 2.5), (x * 1.02, 5.2, 2.68), (x, 4.75 - abs(x) * .3, 2.6)], .16) for x in (-1.3, -.65, 0, .65, 1.3)]
    elif R == "H":
        shield = lambda k: [(-.65 * k, 7.1), (0, 7.1 - .85 * k), (.65 * k, 7.1), (.65 * k, 7.1 + .9 * k), (-.65 * k, 7.1 + .9 * k)]
        ps += [box(-2.3, 2.3, 8.7, 11.4, .95, 2.45, "stone"), prism([(-2.7, 11.3), (2.7, 11.3), (1.5, 13.2), (0, 16.6), (-1.5, 13.2)], .7, 2.7, "z", ["trim", "roof", "roof", "roof", "roof"], "stone", core="wood")] + [beam((s * 2.75, 11.25, 2.68), (0, 16.7, 2.68), .24, .24, "trim", core="trim") for s in (-1, 1)]
        ps += [q for x in (-1.2, 0, 1.2) for q in move(window(.7, 1.7), x, 9.3, 2.45)] + [lathe([(0, 0), (.62, 0, "trim"), (.62, .2, "trim"), (.44, .2, "glass"), (0, .2)], 10, "trim", core="trim").move(0, 12.8, 2.62, r=rot((1, 0, 0), 90))] + [lathe([(.1, 16.4), (.2, 16.7), (.05, 17.0), (0, 18.0)], 6, "accent", core="accent").move(0, 0, 1.7)]
        ps += [prism(shield(1.2), 3.02, 3.16, "z", "accent"), prism(shield(1.0), 3.08, 3.22, "z", "cloth"), box(-.09, .09, 6.6, 7.95, 3.15, 3.27, "accent"), box(-.55, .55, 7.35, 7.53, 3.15, 3.275, "accent")]
    else:
        ps += [prism([(0, 6.1), (.75, 7.0), (.45, 7.8), (0, 8.5), (-.45, 7.8), (-.75, 7.0)], 3.0, 3.24, "z", "accent"), prism([(0, 6.45), (.5, 7.05), (0, 7.95), (-.5, 7.05)], 3.1, 3.30, "z", "glow")]
        for x in (-1, 1):
            ps += vine([(x * 2.95, 0, 2.9), (x * 2.85, 2.5, 2.75), (x * 2.7, 4.3, 2.8), (x * 1.5, 5.8, 3.0), (x * .2, 6.05, 3.3)], .22, 4)
    return dict(parts=ps, kind="gatehouse", hp=8000, size=[12, by(17, 19, 17), 8], walk=[walk(-6, 6, -2.72, .65)], bites=[((4.4, 9.6, 3.6), 2.1), ((-2.0, 8.4, 2.6), 1.7), ((-5.2, 5.0, 4.0), 1.5), ((5.6, 5.8, -2.6), 1.4)],
                stump=2.1, piece=16, keep_out=2.3, opening=[2 * GW, GA])


def gate():
    """Two leaves that fill the gatehouse opening, hinged at its sides."""
    side = [q for q in arch_pts(GW, GS, GA, 10) if q[0] > -1e-6]
    top = lambda x: float(np.interp(x, [q[0] for q in side][::-1], [q[1] for q in side][::-1])) - .03
    nodes = {}
    for sx, name in ((-1, "door_l"), (1, "door_r")):
        ps, w = [], GW / 6
        for i in range(6):  # upright planks cut to the arch, laid flat first so that the grain runs along them
            a, b, z = w * i + .01, w * (i + 1) - .01, .11 + .02 * (i % 2)
            q = prism([(a, .06), (b, .06), (b, top(b)), (a, top(a))], -z, z, "z", "wood", core="wood")
            q.mode, q.data = "beam", None
            ps.append(q)
        for y in (.55, 2.2, 3.8):
            ps += [box(.02, GW - .1, y - .13, y + .13, -.17, .17, "metal")] + [box(x - .06, x + .06, y - .06, y + .06, -.23, .23, by("metal", "accent", "accent")) for x in (.4, 1.2, 2.0)]
        ps.append(beam((.25, .8, -.15), (GW - .25, 3.6, -.15), .22, .12))
        if R == "N":
            ps += move(skull(.7), 1.2, 3.0, .15)
        elif R == "E":
            ps.append(prism([(.55, 1.2), (1.2, .85), (1.85, 1.2), (1.2, 3.5)], .1, .2, "z", "accent"))
        else:
            ps.append(tube([(.3 + .16 * np.cos(a), 1.35 + .16 * np.sin(a), .22) for a in np.linspace(0, 5.6, 7)], .035, 4, "metal"))
        nodes[name] = (move(ps, s=(sx, 1, 1)), (sx * GW, 0, 0))
    return dict(parts=[p for q, _ in nodes.values() for p in q], nodes=nodes, motion={"door_l": {"axis": "y", "open_deg": -95}, "door_r": {"axis": "y", "open_deg": 95}}, kind="gate", hp=1500, size=[4.9, 5.45, .5], walk=[],
                bites=[((.7, 3.9, 0), 1.0), ((-1.5, 1.2, 0), .75), ((1.9, .6, 0), .6)], stump=.3, piece=12, debris="wood")


# --- towers -------------------------------------------------------------------------------------------------------------
def own(b, *m):
    """Sets the strip of each face of a cutter."""
    b.m = list(m)
    return b


def tower_round():
    """Corner tower: doors at walkway level towards -X and -Z, room inside."""
    r, segs, sm, n = 4.65, by(16, 10, 16), by(40, 0, 40), by(12, 10, 12)
    prof = by([(5.1, 0, "big"), (r + .08, 1.3, "trim"), (r, 1.45), (r, 9.1, "trim"), (5.2, 9.75), (5.2, 10.95, "trim"), (4.65, 10.95), (4.65, 10.15, "floor"), (0, 10.15)],
              [(5.6, 0, "big"), (4.95, 1.6), (r, 5.0), (4.8, 8.8, "trim"), (5.45, 9.9), (5.45, 10.8, "trim"), (4.85, 10.8), (4.85, 10.15, "floor"), (0, 10.15)],
              [(5.5, 0, "big"), (4.8, 1.5), (r, 5.0), (4.7, 8.6, "trim"), (5.15, 9.6, "trim"), (5.15, 10.6, "trim"), (4.7, 10.6, "trim"), (4.7, 10.15, "floor"), (0, 10.15)])
    room = lathe([(0, FLOOR, "floor"), (3.75, FLOOR, "stone"), (3.75, 8.7, "wood"), (0, 8.7)], segs, "stone")
    door = arch(1.35, FLOOR, 7.5, 8.45, -9, 0, n=6)
    ps = carve([lathe(prof, segs, "stone", smooth=sm)], [room, door.move(.1), door.move(0, 0, .1, yaw=90)] + [arch(.28, 6.9, 7.9, 8.4, 3, 9, n=4).move(yaw=a) for a in (-45, 0, 45, 90, 135)], "own")
    ps += cap_ring(n, by(4.93, 5.15, 4.92), by(10.92, 10.77, 10.57), 1.25)
    for a in (10, 45, 80):
        ps += move(slit(1.7), *polar(r - .02, 3.4, a), yaw=a)
    if R == "H":
        ps += [lathe([(r + .12, 5.55), (r + .12, 5.85)], segs, "trim", core="trim"), lathe([(3.35, 10.1), (3.2, 15.2, "trim"), (3.85, 16.1), (3.85, 16.7, "trim"), (0, 16.7)], 16, "stone")] + spire(3.9, 16.7, 12.5, 16)
        import decor as D
        ps += [p for a in range(15, 375, 60) for p in move(window(.9, 2.3), *polar(3.18, 11.3, a), yaw=a)] + D.corbels(3.2, 16.0, 16, .5) + [lathe([(3.36, 10.9), (3.36, 11.1)], 16, "trim", core="trim")]
        ps += move([lathe([(0, 11.6, "trim"), (1.0, 13.6, "trim"), (1.0, 13.9)], 8, "stone", smooth=0)] + turret(1.0, 13.8, 18.6, 7.0, 8), *polar(3.6, 0, 225))
        ps += [prism([(r - .1, 8.6), (r + .12, 8.7), (5.15, 9.6), (r - .1, 9.7)], -.17, .17, "x", "trim", core="trim").move(yaw=30 * i + 15) for i in range(12)]
    elif R == "N":
        ps += [lathe([(3.0, 10.1), (2.7, 12.6)], 10, "stone", smooth=0)] + spire(3.3, 12.6, 9.0, 10) + [p for a in range(18, 378, 72) for p in move(window(.7, 1.5), *polar(2.75, 10.6, a), yaw=a)]
        ps += [tube([polar(q, y, a) for q, y in ((5.6, .2), (4.95, 2.8), (4.8, 6), (5.2, 8.8), (6.2, 10.6), (5.9, 12.6))], [.3, .22, .2, .24, .22, .02], 5, "accent", core="accent") for a in range(-20, 131, 30)]
        ps += move(skull(1.8), *polar(5.1, 7.2, 45), yaw=45)
    else:
        ps += [lathe([(2.7, 10.1), (2.5, 12.4)], 12, "trim")] + spire(3.7, 12.4, 6.6, 14) + [p for a in range(15, 375, 60) for p in move(window(.8, 1.4), *polar(2.55, 10.6, a), yaw=a)]
        for a0 in (126, 286):  # two great roots wind up the trunk
            ps += vine([polar(np.interp(t, [0, .12, .5, .85, 1], [5.9, 5.0, 4.8, 4.85, 5.4]), -.1 + t * 10.2, a0 + 240 * t) for t in np.linspace(0, 1, 14)], .42, 6, 6)
        ps += [tube([polar(7.0, -.15, a), polar(5.9, .5, a), polar(5.0, 2.0, a)], [.12, .4, .15], 6, "log") for a in range(20, 380, 60)]
    if R != "N":
        ps += move(banner(1.5, 3.2), *polar(r + .1, 8.6, 45), yaw=45)
    return dict(parts=ps, kind="tower", hp=6000, size=[9.3, by(20, 25, 20), 9.3], walk=[walk(-4.7, 2.6, -1.25, 1.45), walk(-1.25, 1.45, -4.7, 2.6), walk(-2.6, 2.6, -2.6, 2.6)],
                bites=[((3.2, 10.8, 3.4), 2.6), ((-3.4, 12.6, 2.6), 2.2), ((3.9, 3.6, -1.6), 1.7)], stump=2.4, piece=16)


def tower_square():
    """Tower inside a straight wall: doors at walkway level towards -X, +X and -Z."""
    a, c = 4.0, 4.6
    walls = ["stone"] * 4
    ps = carve([box(-a, a, 0, 9.2, -a, a, "stone")], [own(box(-3.1, 3.1, FLOOR, 8.7, -3.1, 3.1, "stone"), "floor", "wood", *walls), arch(1.35, FLOOR, 7.5, 8.45, -9, 0, n=6), arch(1.35, FLOOR, 7.5, 8.45, -9, 9, n=6).move(0, 0, .1, yaw=90)]
               + [arch(.28, 6.9, 7.9, 8.4, 2, 9, n=4).move(x) for x in (-1.9, 0, 1.9)], "own")
    ps += [prism([(a - .1, 0), (a + .4, 0), (a + .06, 1.3), (a - .1, 1.3)], -a, a, "x", ["big", "big", "trim", "big"], "big"), box(-a, a, 5.55, 5.8, a - .1, a + .13, "trim", core="trim"), box(-a, a, 5.4, 5.62, -a - .1, -a + .1, "trim", core="trim"),
           box(-a, a, 9.0, 9.65, -a, a, "trim", (c / a, c / a), core="trim")]
    ps += carve([box(-c, c, 9.65, 11.0, -c, c, "stone", top="trim")], [own(box(-c + .55, c - .55, 10.15, 12, -c + .55, c - .55, "stone"), "floor", "stone", *walls)], "own")
    for s in range(4):
        q = move(merlon(1.25, .5), -1.45, 11.0, c - .27) + move(merlon(1.25, .5), 1.45, 11.0, c - .27) + move(merlon(1.0, 1.0), c - .5, 11.0, c - .5, s=(1, 1.25, 1))
        if R == "H":
            q += [prism([(a - .1, 8.6), (a + .12, 8.7), (c - .04, 9.55), (a - .1, 9.65)], x - .17, x + .17, "x", "trim", core="trim") for x in (-3, -1.8, -.6, .6, 1.8, 3)] + move(window(.7, 1.1), 0, 10.5, 2.85)
        elif R == "N":
            q += move(window(.9, 1.5), 0, 10.6, 2.45) + [horn([(a + .3, 8.2, a + .3), (a + 1.2, 10.6, a + 1.2), (a + .7, 13.8, a + .7)], .5)]
        if R != "E" and s in (0, 3):  # corner stones on the outer face
            q += [box(a - .55, a + .09, y - .24, y + .24, a - .55, a + .09, "trim", core="trim", shade=.88) for y in np.arange(1.9, 8.8, 1.15)]
        ps += move(q, yaw=90 * s)
    ps += move(slit(1.7), -2.2, 3.6, a) + move(slit(1.7), 2.2, 3.6, a)
    if R == "H":
        import decor as D
        ps += [box(-2.9, 2.9, 10.1, 15.6, -2.9, 2.9, "stone"), box(-3.05, 3.05, 15.3, 15.75, -3.05, 3.05, "trim", core="trim")] + hip(2.9, 15.7, 9.0, .6) + [D.finial(24.9, 1.3)] + pennant(25.3, L=2.0)
        for s in range(4):
            q = [p for x in (-1.25, 1.25) for p in move(window(.8, 2.2), x, 12.3, 2.9)] + move(D.lucarne(1.3, 1.5), 0, 16.4, 3.05)
            ps += move(q + move(turret(.72, 10.9, 14.6, 5.2, 8), c - .55, 0, c - .55), yaw=90 * s)
    elif R == "N":
        ps += [box(-2.6, 2.6, 10.1, 12.6, -2.6, 2.6, "stone", (.9, .9))] + hip(2.4, 12.6, 7.5, .3) + move(skull(1.7), 0, 7.2, a + .1)
        ps += [bone([(x, .2, a + .6), (x * .97, 2, a + .28), (x * .95, 6, a + .2), (x, 9, a + .75)], .2) for x in (-3.6, -1.2, 1.2, 3.6)]
    else:
        ps += [lathe([(2.7, 10.1), (2.5, 12.2)], 12, "trim")] + spire(3.6, 12.2, 6.4, 14) + [p for b in range(0, 360, 60) for p in move(window(.8, 1.3), *polar(2.55, 10.5, b), yaw=b)]
        for x in (-1, 1):
            ps += vine([(x * 3.9, -.1, 5.2), (x * 3.7, 1.6, 4.3), (x * 3.0, 3.6, 4.15), (x * 3.7, 5.8, 4.2), (x * 2.6, 8, 4.2), (x * 3.4, 10, 4.7), (x * 2.6, 11.3, 4.6)], .36, 6, 6)
            ps += vine([(x * 3.6, -.1, -4.9), (x * 3.3, 2.2, -4.2), (x * 2.6, 5.0, -4.15), (x * 3.3, 9, -4.3), (x * 3.0, 11, -4.7)], .3, 4, 6)
    ps += move(banner(1.7, 3.9), 0, 8.3 if R != "N" else 5.6, a + .1)
    return dict(parts=ps, kind="tower", hp=6000, size=[8, by(19, 22, 20), 8.6], walk=[walk(-4, 4, -1.25, 1.45), walk(-3.1, 3.1, -3.1, 3.1), walk(-1.35, 1.35, -4, -3.1)],
                bites=[((3.4, 10.8, 3.4), 2.5), ((-3.0, 12.8, 2.4), 2.1), ((-3.2, 3.4, 4.2), 1.6)], stump=2.4, piece=16)


def keep():
    a, h, c, b = 7.0, 13.0, 7.5, 4.0
    door = (1.6, 1.4, 4.2, 5.8)
    ps = [box(-a - .7, a + .7, 0, 1.5, -a - .7, a + .7, "big", (.92, .92))]
    ps += carve([box(-a, a, 1.0, h, -a, a, "stone")], [box(-a + 1.4, a - 1.4, 1.2, h - 1.2, -a + 1.4, a - 1.4, "stone"), arch(*door, a - .7, 9)], "stone")
    ps += [box(-a - .12, a + .12, 6.9, 7.2, -a - .12, a + .12, "trim", core="trim"), box(-a, a, h - .3, h + .4, -a, a, "trim", (1.07, 1.07), core="trim")]
    ps += carve([box(-c, c, h + .4, h + 1.6, -c, c, "stone", top="trim")], [own(box(-c + .6, c - .6, h + .8, 20, -c + .6, c - .6, "stone"), "floor", *["stone"] * 5)], "own")
    shaft = by([(2.35, 0, "big"), (2.05, 1.6), (2.0, 14.6, "trim"), (2.45, 15.3), (2.45, 16.2, "trim"), (0, 16.2)], [(2.7, 0, "big"), (2.05, 2), (1.85, 9), (2.0, 14.4, "trim"), (2.6, 15.6, "trim"), (0, 15.6)],
               [(2.6, 0, "big"), (2.05, 1.8), (1.85, 9), (1.95, 14.4, "trim"), (2.35, 15.2, "trim"), (2.35, 15.6, "trim"), (0, 15.6)])
    for s in range(4):
        q = [p for x in (-4.1, -2.05, 0, 2.05, 4.1) for p in move(merlon(1.15, .5), x, h + 1.6, c - .3)]
        q += [p for x in ((-3.9, 3.9) if s == 0 else (-3.9, -1.3, 1.3, 3.9)) for p in move(window(.95, 1.9), x, 8.3, a)] + [p for x in (-3.9, 3.9) for p in move(slit(1.8), x, 4.4, a)]
        q += [prism([(a - .1, 0), (a + 1.3, 0), (a + .8, 3.0), (a + .8, 5.4), (a - .1, 6.9)], x - .45, x + .45, "x", ["big", "big", "stone", "trim", "stone"], "stone") for x in (-2.6, 2.6)]
        t = [lathe(shaft, by(12, 8, 12), "stone", smooth=by(40, 0, 40))] + move(slit(1.6), 0, 10.6, 1.9) + move(slit(1.6), 0, 5.0, 1.95) + spire(by(1.9, 2.3, 2.35), by(17.1, 15.7, 15.8), by(4.4, 6.5, 5.2), by(10, 8, 10))
        t += cap_ring(6, 2.15, 16.15, .9, .42, .8) + [lathe([(1.5, 16.1), (1.5, 17.1)], 8, "stone")] if R == "H" else []
        q += move(t, *polar(9.6, 0, 45), yaw=45) + [p for x in (-2, 0, 2) for p in move(window(1.0, 2.2), x, 15.2, b)]
        if R == "N":
            q += [horn([(x, h - 1, c - .2), (x * 1.08, h + 1.8, c + 1.2), (x * 1.02, h + 4.6, c + .5)], .42) for x in (-4.6, 4.6)]
        elif R == "E":
            for x in (-1, 1):
                q += vine([(x * 5.6, -.1, a + 2.0), (x * 5.0, 1.6, a + .75), (x * 4.7, 4.2, a + .2), (x * 5.2, 7, a + .25), (x * 3.0, 10, a + .2), (x * 3.8, 13, a + .6), (x * 2.2, 15, a + .3)], .5, 6, 6)
            q += [clump((u(-5, 5), h + 1.9, c - .2), u(.7, 1.1), rng=rng) for _ in range(2)]
        ps += move(q, yaw=90 * s)
    ps += [box(-b, b, h, 19.0, -b, b, "stone"), box(-b - .14, b + .14, 18.7, 19.05, -b - .14, b + .14, "trim", core="trim")] + hip(b, 19.0, by(6.5, 9.5, 7.0), by(.7, .2, .2)) + (pennant(25.3, h=2.6, L=2.4, r=.07) if R == "H" else [])
    # entrance: door, steps and braziers
    ps += arch_ring(*door, a - .1, a + .35, .45) + [box(x, x + .39, 1.4, 5.7, a - .75, a - .6, "wood", mode="beam") for x in np.arange(-1.6, 1.5, .4)] + [box(-1.6, 1.6, y - .12, y + .12, a - .65, a - .52, "metal") for y in (2.2, 3.6)]
    ps += [box(-2.1, 2.1, 0, 1.4 - .28 * i, a + .4, a + 1.8 + .5 * i, "trim", top="floor", core="trim") for i in range(5)]
    for x in (-2.55, 2.55):
        ps += [box(x - .4, x + .4, 0, 1.9, a + .4, a + 4.0, "trim", core="trim"), lathe([(.12, 0, "metal"), (.42, .38, "metal"), (0, .33)], 8, "metal").move(x, 1.9, a + 3.5), flame(2.0).move(x, 2.15, a + 3.5)] + move(banner(1.3, 4.2), x * 2.05, 7.7, a + .1)
    if R == "N":
        ps += move(skull(2.6), 0, 9.0, a + .2)
    elif R == "E":
        ps += [prism([(0, 7.4), (1.1, 9.1), (.6, 10.3), (0, 11.6), (-.6, 10.3), (-1.1, 9.1)], a - .1, a + .25, "z", "accent"), prism([(0, 8.0), (.7, 9.2), (0, 10.7), (-.7, 9.2)], a, a + .33, "z", "glow")]
    else:
        ps += arch_ring(1.2, 7.8, 9.6, 10.8, a - .1, a + .22, .28) + [arch(1.2, 7.8, 9.6, 10.8, a - .1, a + .10, "glass", 8)]
    return dict(parts=ps, kind="keep", hp=20000, size=[18, by(28, 32, 28), 20], walk=[walk(-2.1, 2.1, a + (1.8 + .5 * (i - 1) if i else -.6), a + 1.8 + .5 * i, 1.4 - .28 * i) for i in range(5)],
                bites=[((6.6, 12.6, 6.8), 3.6), ((-3.6, 18.6, 3.4), 3.0), ((-6.8, 6.6, 3.0), 2.4), ((3.6, 21.5, 0), 2.6)], stump=3.6, piece=26)


# --- wooden and village pieces --------------------------------------------------------------------------------------------
def palisade():
    ps = []
    for i in range(10):
        x, r, h = -1.8 + .4 * i, u(.195, .225), u(3.7, 4.3)
        if R == "E":  # living thorn hedge
            s, lim = u(-.35, .35), lambda q: float(np.clip(q, -1.8, 1.8))
            ps.append(tube([(x, -.2, u(-.1, .1)), (lim(x + s), h * .35, u(-.2, .2)), (lim(x - s), h * .7, u(-.15, .15)), (x, h, u(-.1, .1)), (lim(x + s), h + .7, .15)], [r * 1.25, r, r * .9, r * .6, .01], 6, "log"))
        else:
            ps.append(lathe([(r * 1.05, -.1, "log"), (r, h, "wood"), (.01, h + .6)], 6, "log", core="wood", smooth=70, phase=u(0, 1)).move(x, 0, u(-.04, .04)))
            ps += move(skull(.42), x, h + .62, .02) if R == "N" and i % 4 == 1 else []
    if R == "E":
        ps += [clump((u(-1.7, 1.7), u(.6, 4.2), u(-.25, .3)), u(.42, .62), rng=rng) for _ in range(9)] + [horn([(x, y, .15), (x + .15, y + .15, .75), (x + .1, y + .5, 1.15)], .09) for x, y in ((-1.4, .8), (-.4, 1.5), (.6, .9), (1.5, 1.6))]
    else:
        ps += [box(-2, 2, y - .11, y + .11, -.36, -.18, "wood", mode="beam", core="wood") for y in (1.0, 3.1)]
        ps += [tube([(x, 0, 1.7), (x, 1.35, .15)], [.13, .11], 5) for x in (-1.2, .2, 1.5)] if R == "H" else [horn([(x, -.1, .2), (x, .9, 1.0), (x + .1, 2.1, 1.35)], .17) for x in (-1.3, 0, 1.3)]
    ps += [box(-2, 2, 2.42, 2.55, -1.62 + .42 * i, -1.23 + .42 * i, "wood", mode="beam", core="wood") for i in range(3)]
    for x in (-1.5, 1.5):
        ps += [beam((x, 0, -1.45), (x, 2.42, -1.45), .18), beam((x, 2.33, -1.6), (x, 2.33, 0), .16), beam((x, 1.3, -1.45), (x, 2.3, -.35), .12)]
    return dict(parts=ps, kind="wall", hp=800, size=[4, 4.8, 3.5], walk=[walk(-2, 2, -1.62, -.38, 2.55)], bites=[((.8, 4.2, 0), 1.2), ((-1.4, 2.6, -1.2), .8)], stump=.55, piece=8, debris="wood")


def roof_line(z, y, h, over):
    """Upper outline of a gable roof over half depth z, from +Z eave to -Z eave."""
    half = by([(z + over, y - over * .55), (z * .62, y + h * .42), (0, y + h)], [(z + over + .12, y - over * .5), (z * .72, y + h * .22), (z * .36, y + h * .62), (0, y + h * 1.18)],
              [(z + over + .15, y - over * .15), (z * .98, y + h * .10), (z * .66, y + h * .52), (z * .26, y + h * .82), (0, y + h * 1.12)])
    return half + [(-p, q) for p, q in half[:-1][::-1]]


def gable(x0, x1, z, y, h, over=.5, strip="roof"):
    o = roof_line(z, y, h, over)
    inner = [(p - np.sign(p) * .11, q - .2) for p, q in o][::-1]
    a, b, top = x0 - over * .8, x1 + over * .8, max(q for _, q in o)
    ps = [prism(o + inner, a, b, "x", [strip] * (len(o) - 1) + ["wood"] * (len(o) + 1), "wood", core="wood"), beam((a - .1, top - .02, 0), (b + .1, top - .02, 0), .2, strip=by("wood", "accent", "wood"))]
    for x, s in ((a, -1), (b, 1)):
        if R == "N":
            ps.append(horn([(x, top - .2, 0), (x + s * .5, top + .3, 0), (x + s * .6, top + 1.0, 0)], .14))
        elif R == "E":
            ps.append(tube([(x, top - .1, 0), (x + s * .5, top + .15, 0), (x + s * .75, top + .6, 0), (x + s * .5, top + .8, 0)], [.13, .11, .07, .02], 5, "log"))
    return ps


def under_roof(z, y0, y1, h, x0, x1, strip):
    """Storey with gable ends that reach up under the roof."""
    o = [(a * .97, b - .1) for a, b in roof_line(z, y1, h, 0) if abs(a) < z * .97]
    return prism([(z, y0), (z, y1 - .05)] + o + [(-z, y1 - .05), (-z, y0)], x0, x1, "x", strip, strip, core=by("wood", "core", "wood"))


def house(x, z, y1, roof, strip, foot=.45, posts=None, upper=None, door=0.0):
    """House with its ridge along X, half sizes x and z, eaves at y1. upper = floor level of a storey that juts out. Hollow, so breaches look right."""
    skin = by("plaster", "stone", "plaster")
    j = .45 if upper else 0
    X, Z, y0 = x + j, z + j, upper or foot
    ps = [box(-x - .15, x + .15, -.1, foot, -z - .15, z + .15, "big", (.97, .97))]
    if upper:
        ps += carve([box(-x, x, foot - .05, upper, -z, z, by("stone", "stone", "trim"))], [box(-x + .3, x - .3, foot + .1, upper - .1, -z + .3, z - .3, "wood")], "wood") + [beam((a, upper - .1, -Z - .1), (a, upper - .1, Z + .1), .2) for a in np.linspace(-X + .1, X - .1, 5)]
    ps += carve([under_roof(Z, y0, y1, roof, -X, X, skin)], [box(-X + .25, X - .25, y0 + .1, y1 + roof * .25, -Z + .25, Z - .25, "wood")], "wood")
    posts = posts or [-X + .1, -X * .36, X * .36, X - .1]
    for s in (-1, 1):  # timber frame
        q = s * (Z + .02)
        ps += [beam((-X - .06, y, q), (X + .06, y, q), .2, .14) for y in (y0 + .1, y1 - .1)]
        ps += [beam((p, y0, q), (p, y1, q), .2, .16) if R != "E" else tube([(p, y0 - .1, q + s * .05), (p + .06, (y0 + y1) / 2, q), (p, y1, q + s * .06)], [.18, .11, .13], 5) for p in posts]
        ps += [beam((a, y0 + .15, q), (a + (b - a) * .8, y1 - .15, q), .15, .1) for a, b in ((posts[0], posts[1]), (posts[-1], posts[-2]))]
        q = s * (X + .02)
        ps += [beam((q, y1 - .05, -Z), (q, y1 - .05, Z), .2, .14), beam((q, y0, 0), (q, y1 + .1, 0), .18, .12)] + [beam((q, y0, e * (Z - .1)), (q, y1, e * (Z - .1)), .2, .16) for e in (-1, 1)] + move(window(.6, .8), s * X, y1 + roof * .14, 0, yaw=90 * s)
    ps += gable(-X, X, Z, y1, roof, .55, strip)
    ps += move([arch(.62, 0, 1.6, 2.1, -.05, .14, "wood", 6)] + arch_ring(.62, 0, 1.6, 2.1, -.05, .22, .18, 6, by("trim", "accent", "wood")) + [box(-.85, .85, -foot, 0, 0, .75, "trim", core="trim"), box(-.7, .7, -foot, -foot * .5, .7, 1.2, "trim", core="trim"), box(.3, .42, .95, 1.07, .1, .22, "accent")], door, foot, z)
    for w in [q for q in (-x * .62, 0, x * .62) if abs(q - door) > 1.2]:
        ps += move(window(.8, 1.0), w, foot + .85, z) + move(window(.8, 1.0), -w, foot + .85, -z, yaw=180)
    if upper:
        ps += [p for w in (-x * .7, 0, x * .7) for p in move(window(.8, 1.0), w, upper + .8, Z) + move(window(.8, 1.0), -w, upper + .8, -Z, yaw=180)]
    if R == "H":
        import decor as D
        for w in ((-X * .5, X * .5) if X > 2.9 else (X * .1,)):
            ps += move(D.lucarne(1.0, 1.1), w, y1 + roof * .10, Z * .98) + move(D.lucarne(1.0, 1.1), -w, y1 + roof * .10, -Z * .98, yaw=180)
        ps += [p for w in ((-x * .7, 0, x * .7) if upper else ()) for p in move(D.flower_box(), w, (upper or foot) + (.8 if upper else .85), Z if upper else z)]
        ps += [D.finial(y1 + roof + .5, .8).move(s * (X + .3)) for s in (-1, 1)] + [lathe([(.10, ct_ - .1), (.13, ct_ + .35)], 6, "log", core="log").move(X * .5 if not upper else x * .5, 0, -Z * .45) for ct_ in (y1 + roof * 1.05 + .4,)]
    cx, cz, ct = x * .5, -Z * .45, y1 + roof * by(1.05, 1.2, 1.1) + .3
    ps += [box(cx - .4, cx + .4, y1 - .2, ct, cz - .4, cz + .4, "stone", (.85, .85)), box(cx - .46, cx + .46, ct - .12, ct + .14, cz - .46, cz + .46, "trim", core="trim")]
    if R == "E":
        ps += [tube([(sx * (x + .9), -.15, sz * (z + .8)), (sx * (x + .25), .5, sz * (z + .2)), (sx * X, y1 * .7, sz * Z)], [.12, .28, .12], 6) for sx in (-1, 1) for sz in (-1, 1)]
        ps += [clump((u(-X, X), y1 + roof * u(.1, .5), rng.choice([-1, 1]) * Z * u(.55, .9)), u(.4, .7), rng=rng) for _ in range(4)]
    elif R == "N":
        ps += move(skull(.5), door, foot + 2.45, z + .1)
    return ps


def village(parts, size, stump=.9, hp=600, piece=9):
    x, y, z = size
    return dict(parts=parts, kind="house", hp=hp, size=size, walk=[], bites=[((x * .32, y * .72, z * .25), min(x, z) * .33), ((-x * .4, y * .35, z * .42), min(x, z) * .2)], stump=stump, piece=piece, debris="mix")


def cottage():
    return village(house(3.0, 2.3, 2.9, 2.7, by("thatch", "roof", "roof"), door=-.9), [7.2, 6.0, 5.8])


def townhouse():
    return village(house(2.7, 2.4, 5.7, 3.0, "roof", upper=3.1), [7.3, 9.2, 7.0], 1.1, 900, 11)


def guildhouse():
    """Three storeys with a corner turret and a balcony; stands on the same ground as the other houses."""
    import decor as D
    ps = house(2.7, 2.4, 8.8, 3.6, "roof", upper=6.0) + [box(-2.85, 2.85, 3.0, 3.25, -2.55, 2.55, "trim", core="trim")]
    ps += [p for w in (-1.7, 0, 1.7) for p in move(window(.8, 1.3), w, 3.9, 2.4) + move(window(.8, 1.3), -w, 3.9, -2.4, yaw=180)] + [p for s in (-1, 1) for p in move(window(.8, 1.3), s * 2.7, 3.9, 0, yaw=90 * s) + move(window(.8, 1.2), s * 3.15, 6.9, -1.2, yaw=90 * s)]
    ps += move([lathe([(0, 3.4, "trim"), (1.05, 5.4, "trim"), (1.05, 5.7)], 8, "stone", smooth=0)] + turret(1.05, 5.6, 11.4, 6.5, 8, 1), 2.9, 0, 2.6)
    ps += [box(-2.3, .9, 5.75, 5.95, 2.6, 3.7, "wood", core="wood")] + [box(x - .05, x + .05, 5.95, 6.8, 3.55, 3.65, "wood", core="wood") for x in np.linspace(-2.2, .8, 9)] + [box(-2.3, .9, 6.75, 6.87, 3.5, 3.7, "wood", core="wood")] + [beam((x, 4.9, 2.4), (x, 5.75, 3.5), .16) for x in (-2.0, .6)]
    ps += move(banner(1.0, 2.2), -2.0, 5.4, 2.62) + [clump((u(-2.9, -2.2), y, 2.6 + u(0, .2)), u(.35, .55), rng=rng) for y in (.4, 1.1, 1.9, 2.8, 3.4)]
    return village(ps, [7.4, 17, 7.2], 1.1, 900, 12)


def longhouse():
    roof = by("roof", "thatch", "thatch")
    ps = house(5.4, 3.0, 3.3, 3.6, roof, .5, [-5.3, -3.2, -1.1, 1.1, 3.2, 5.3])
    porch = gable(0, 4.3, 1.7, 3.5, 2.1, .4, roof) + [under_roof(1.7, 2.95, 3.5, 2.1, 0, 4.1, by("plaster", "stone", "plaster"))]
    porch += [beam((4.0, 0, z), (4.0, 3.0, z), .24) for z in (-1.4, 1.4)] + [beam((4.12, 3.0, -1.75), (4.12, 3.0, 1.75), .24)] + move(window(.8, .9), 4.1, 3.6, 0, yaw=90)
    return village(ps + move(porch, yaw=-90), [12.5, 7.4, 9.5], 1.1, 1100, 13)


def tent():
    r = 2.5
    prof = by([(r, 0), (r * .96, 1.72, "accent"), (r * 1.14, 1.75), (r * .5, 3.0), (.08, 4.2)], [(r * 1.08, 0), (r * .8, 1.6, "accent"), (r * .9, 1.7), (r * .45, 2.7), (.08, 4.7)],
              [(r, 0), (r * .94, 1.7, "accent"), (r * 1.16, 1.75), (r * .85, 2.5), (r * .32, 3.4), (.08, 4.6)])
    t, top = lathe(prof, 12, "cloth", smooth=0, core="cloth"), prof[-1][1]
    t.m = ["plaster" if s == "cloth" and i % 2 and i < 12 * (len(prof) - 1) else s for i, s in enumerate(t.m)]
    hollow = lathe([(prof[0][0] * .95, -.06), (prof[1][0] * .95, prof[1][1] - .06), (prof[-2][0] * .8, prof[-2][1] - .25), (0, top - .8)], 12, "cloth")
    ps = carve([t], [hollow, arch(.55, -1, 1.2, 1.6, 1, 4, n=4).move(yaw=15)], "plaster") + [tube([(0, 0, 0), (0, top + .2, 0)], .08, 5, "wood")] + pennant(top, h=1.2, L=1.1)
    for a in np.arange(8) * 45 + 37:
        ps += [tube([polar(r * 1.1, 1.72, a), polar(r + 1.1, 0, a)], .022, 3, "log"), tube([polar(r + 1.05, -.1, a), polar(r + 1.2, .3, a)], .05, 4, "wood")]
    ps += move([box(-.45, .45, 0, .5, -.3, .3, "wood", mode="beam", core="wood"), box(-.47, .47, .32, .38, -.32, .32, "metal")], -1.1, 0, -.6, yaw=30)
    ps += [tube([polar(2.75, 0, a), polar(2.5, 1.7, a), polar(1.1, 3.0, a)], [.13, .1, .05], 5, "accent", core="accent") for a in range(45, 405, 60)] if R == "N" else []
    return dict(parts=ps, kind="house", hp=150, size=[5.8, 5.6, 5.8], walk=[], bites=[((1.6, 2.4, 1.0), 1.5), ((-1.8, 1, 1.6), .8)], stump=.3, piece=7, debris="cloth")


def watchtower():
    ps, y, mat = [], FLOOR, by("log", "accent", "log")
    leg = lambda c, t: np.array([c[0] * (2.15 - .55 * t), t * y, c[1] * (2.15 - .55 * t)])
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, c in enumerate(cs):
        ps.append(box(-.45, .45, 0, .5, -.45, .45, "big", (.8, .8)).move(c[0] * 2.15, 0, c[1] * 2.15))
        d, up = cs[(i + 1) % 4], (c[0] * 1.6, y + 2.6, c[1] * 1.6)
        ps.append(tube([leg(c, 0) * (1.35, 1, 1.35), leg(c, .12), leg(c, .5) + (0, 0, .15 * c[0]), leg(c, 1), up], [.16, .28, .2, .18, .1], 6) if R == "E" else tube([leg(c, 0), leg(c, 1), up], [.2, .16, .12], 6, mat, core=by("wood", "accent", "wood")))
        ps += [beam(leg(p, t0), leg(q, t0 + .44), .13) for t0 in (.08, .52) for p, q in ((c, d), (d, c))] + [beam(leg(c, .52), leg(d, .52), .17)]
        p, q = np.array([c[0] * 1.95, 0, c[1] * 1.95]), np.array([d[0] * 1.95, 0, d[1] * 1.95])
        ps.append(beam(p + (0, y - .23, 0), q + (0, y - .23, 0), .22))
        if i:  # the ladder side stays open
            ps += [beam(p + (0, y + 1.0, 0), q + (0, y + 1.0, 0), .14, .1)] + [box(-.2, .2, 0, 1.0, -.04, .04, "wood", mode="beam", core="wood").move(*(p + (q - p) * t + (0, y, 0)), yaw=90 * (i % 2)) for t in np.linspace(.06, .94, 8)]
    ps += [box(-2.1, 2.1, y - .12, y, -2.1 + .525 * i, -1.6 + .525 * i, "wood", mode="beam", core="wood") for i in range(8)]
    ps += hip(1.75, y + 2.5, by(1.9, 2.6, 2.0), .6, by("thatch", "roof", "roof")) + (pennant(y + 4.3, h=1.3, L=1.2) if R == "H" else [])
    ps += [beam((x, 0, -3.1), (x, y + .8, -2.05), .1) for x in (-.35, .35)] + [beam((-.35, h, -3.1 + 1.05 * h / 6.8), (.35, h, -3.1 + 1.05 * h / 6.8), .07) for h in np.arange(.35, y + .5, .38)]
    return dict(parts=ps, kind="tower", hp=900, size=[4.8, 10.5, 5.4], walk=[walk(-2.1, 2.1, -2.1, 2.1, y)], ladder=[0, 0, -3.1, 0, y, -2.05], bites=[((1.4, 8.6, 1.4), 1.5), ((-1.9, 3.4, 1.8), .9)], stump=.8, piece=11, debris="wood")


def bridge():
    """Bridge along X, 16 m long, deck 5 m wide. Its feet reach 3 m below ground, down to a river bed."""
    L, w = 8.0, 3.0
    top = [(x * L, 1.5 * max(0, np.cos(x * np.pi / 2)) ** 1.2 + .02) for x in np.linspace(-1, 1, 13)]
    und = [(4.6 * np.cos(q), -2.2 + by(2.75, 2.95, 2.95) * np.sin(q) ** by(1, .8, .8)) for q in np.linspace(0, np.pi, 11)]
    pts = [(L, -1.2), top[-1]] + top[1:-1][::-1] + [top[0], (-L, -1.2), (-5.6, -3), (-4.6, -3)] + und[::-1] + [(4.6, -3), (5.6, -3)]
    ps = [prism(pts, -w, w, "z", ["big"] + ["floor"] * 12 + ["big"] * 4 + ["trim"] * 10 + ["big"] * 3, "stone")]
    outer = [(a * 1.09, b + .42 * max(0, (b + 2.2) / 2.75)) for a, b in und]
    for s in (-1, 1):
        a, b = sorted((s * (w - .45), s * (w + .08)))
        ps.append(prism([(x, y - .25) for x, y in top] + [(x, y + .85) for x, y in top[::-1]], a, b, "z", ["stone"] * 13 + ["trim"] * 12 + ["stone"], "stone"))
        for x, y in ((-L + .35, .2), (L - .35, .2), (0, 1.5)):
            ps += [box(x - .42, x + .42, y - .6, y + 1.25, a - .12, b + .12, "trim", (.92, .92), core="trim")] + ([flame(1.3).move(x, y + 1.2, (a + b) / 2)] if x else [])
        a, b = sorted((s * (w - .05), s * (w + .14)))
        ps += [prism([und[i], und[i + 1], outer[i + 1], outer[i]], a, b, "z", "trim", core="trim") for i in range(10)]
        if R == "N":
            ps += move(skull(1.0), 0, 1.5, s * (w + .15), yaw=90 - 90 * s) + [horn([(x, y, s * w), (x, y + 1.4, s * (w + .7)), (x, y + 2.8, s * (w + .1))], .22) for x, y in ((-5, .8), (5, .8), (-2.6, 1.2), (2.6, 1.2))]
        elif R == "E":
            ps += vine([(-7.4, -1, s * (w + .3)), (-5, .6, s * (w + .15)), (-2, 1.9, s * (w + .15)), (.5, 2.1, s * (w + .2)), (3, 1.4, s * (w + .15)), (6.5, .2, s * (w + .3)), (7.6, -.8, s * (w + .4))], .22, 5)
    return dict(parts=ps, kind="bridge", hp=5000, size=[16, 2.8, 6.3], walk=[walk(a[0], b[0], -w + .45, w - .45, (a[1] + b[1]) / 2) for a, b in zip(top, top[1:])], bites=[((1.5, 1.8, 2.8), 1.7), ((-4.5, 1.0, -2.8), 1.5)], stump=.25, piece=12, floor=-3)


# --- gothic pieces ------------------------------------------------------------------------------------------------------------
def turret(r, y0, y1, h, segs=8, wins=0):
    """Slender tower with corbelled head, windows and a needle roof."""
    k = by(1.0, 1.06, .98)
    ps = [lathe([(r * .92, y0, "stone"), (r, y0 + .02), (r * .94 * k, y1 - r * 1.1, "trim"), (r * 1.2, y1 - r * .35), (r * 1.2, y1 + .25, "trim"), (0, y1 + .25)], segs, "stone", smooth=by(0, 0, 40))]
    ps += spire(r * 1.22, y1 + .25, h, segs)
    if R == "H" and r > 1.6:
        import decor as D
        ps += D.corbels(r * .97, y1 - .35, 12, .22 * r) + [lathe([(r * 1.03, y), (r * 1.03, y + .3)], segs, "trim", core="trim", smooth=0) for y in np.arange(y0 + 7, y1 - 4, 7.5)]
    for i in range(wins):
        for a in (0, 90, 180, 270):
            ps += move(window(min(1.0, r * .42), min(2.6, r * 1.1)), *polar(r * .95, y0 + (y1 - y0) * (i + .55) / (wins + .35), a), yaw=a)
    return ps


def tower_spire():
    """Slender tower on the edge of a terrace."""
    r = 2.7
    ps = [lathe([(r + .9, -6, "big"), (r + .5, 0, "big"), (r + .3, 1.6, "trim"), (r, 1.9)], 8, "stone", smooth=0)] + turret(r, 1.8, by(29, 24, 24), by(20, 14, 14), 8, by(4, 3, 3))
    ps += [lathe([(r + .2, y, "trim"), (r + .2, y + .35)], 8, "trim", core="trim") for y in (7.4, 14.6)]
    for a, y in ((45, 14), (225, 17), (135, 20.5))[:by(3, 2, 2)]:  # hanging turrets
        q = [lathe([(0, y - 2.6, "trim"), (1.0, y - .2, "trim"), (1.0, y)], 8, "stone", smooth=0)] + turret(1.0, y, y + 4.6, by(6.5, 5.5, 6), 8)
        ps += move(q, *polar(r + .35, 0, a)) + move(slit(1.3), *polar(r + 1.3, y + 1.4, a), yaw=a)
    for a in (0, 90, 180, 270):
        ps.append(prism([(r - .2, -5), (r + 1.7, -5), (r + 1.1, 3.0), (r + .1, 6.6), (r - .2, 6.6)], -.4, .4, "x", ["big", "big", "stone", "trim", "stone"], "stone").move(yaw=a + 45))
    if R == "N":
        ps += [horn([polar(r, 20, a), polar(r + 1.9, 22.5, a), polar(r + 1.5, 27, a)], .36) for a in (45, 135, 225, 315)] + move(skull(1.5), 0, 11.6, r - .1)
    elif R == "E":
        for a0 in (20, 200):
            ps += vine([polar(np.interp(t, [0, .15, 1], [4.4, 3.3, 2.9]), -.5 + 19 * t, a0 + 300 * t) for t in np.linspace(0, 1, 12)], .3, 7, 5)
    else:
        ps += move(banner(1.3, 4.4), 0, 13.4, r + .02)
    return dict(parts=ps, kind="tower", hp=6000, size=[7, 39, 7], walk=[], bites=[((2.2, 20, 2.0), 2.4), ((-2.4, 9, 1.6), 1.8)], stump=3, piece=16)


def cathedral():
    """The landmark of a castle: a keep like a cathedral, the front towards +Z."""
    ps = [box(-13, 13, -1, 1.2, -15.5, 13, "big", (.97, .97), top="floor")]
    # nave, aisles and transept under steep roofs
    ps += [box(-5.6, 5.6, 1, 20, -14, 11, "stone"), box(-9.8, 9.8, 1, 10.5, -13, 9.5, "stone"), box(-11.4, 11.4, 1, 17, -7, 1.4, "stone")]
    ps += [box(-5.75, 5.75, 19.6, 20.1, -14.1, 11.1, "trim", core="trim"), box(-9.95, 9.95, 10.1, 10.6, -13.1, 9.6, "trim", core="trim"), box(-11.55, 11.55, 16.6, 17.1, -7.1, 1.5, "trim", core="trim")]
    ps += move(gable(-11, 14, 5.6, 20, by(9.5, 9.5, 8.5), .5), 0, 0, 0, yaw=90) + move(gable(-11.4, 11.4, 4.2, 17, 7.5, .4), 0, 0, -2.8)
    tri = [(-5.6, 20), (5.6, 20), (0, by(29, 29.5, 28))]
    ps += [prism(tri, 10.4, 10.9, "z", "stone"), prism(tri, -13.8, -13.4, "z", "stone")] + [prism([(z * .72 - 2.8, 17 if z else 24) for z in (-5.6, 5.6, 0)], x - .2, x + .2, "x", "stone") for x in (-11, 11)]
    for s in (-1, 1):
        ps.append(prism([(s * 9.9, 10.5), (s * 5.5, 10.5), (s * 5.5, 14.5)], -13, 9.5, "z", "roof", "stone"))
        for z in (-11.5, -8.6, 3.2, 6.4):
            ps += move(window(1.5, 5.0), s * 9.8, 3.4, z, yaw=90 * s) + move(window(1.3, 3.2), s * 5.6, 15.2, z, yaw=90 * s)
        for z in (-12.9, -10, 1.9, 4.8, 8.0):  # buttresses with pinnacles
            q = [prism([(9.6, 0), (11.7, 0), (11.2, 7), (10.7, 11), (9.6, 12)], -.45, .45, "z", ["big", "stone", "trim", "trim", "stone"], "stone"), lathe([(.55, 11, "trim"), (.5, 13), (0, 16.2)], 4, "trim", smooth=0, core="trim").move(10.3)]
            q += [tube([(10.2, 12.2, 0), (8.2, 15.6, 0), (5.5, 17.2, 0)], [.36, .32, .36], 4, "trim")]
            ps += move(q, 0, 0, z * s, yaw=0 if s > 0 else 180)
        ps += move(window(2.4, 7.0), s * 11.4, 5.0, -2.8, yaw=90 * s)
    # towers
    ps += [p for s in (-1, 1) for p in move([box(-3.1, 3.1, -1, 3, -3.1, 3.1, "big", (.93, .93))] + turret(2.9, 2.6, by(35, 30, 30), by(24, 17, 17), 8, by(5, 4, 4)), s * 8.9, 0, 10.0)]
    ps += [p for s in (-1, 1) for p in move(turret(2.3, 0, by(30, 24, 24), by(20, 13, 13), 8, by(4, 3, 3)), s * 9.2, 0, -13.0)]
    ps += move(turret(4.3, 16, by(45, 39, 39), by(31, 19, 20), 8, 2), 0, 0, -2.8) + (h_crown() if R == "H" else [])
    for i, a in enumerate((45, 135, 225, 315)):
        y = 25 + 2.2 * (i % 3)
        ps += move([lathe([(0, y - 3, "trim"), (1.25, y - .2, "trim"), (1.25, y)], 8, "stone", smooth=0)] + turret(1.25, y, y + 7, by(9, 8, 8), 8, 1), polar(4.7, 0, a)[0], 0, polar(4.7, 0, a)[2] - 2.8)
    # front: portal, great window, stairs
    z = 11.0
    ps += arch_ring(4.2, 1.2, 6.0, 9.4, z - .1, z + 1.3, .7) + arch_ring(3.0, 1.2, 5.4, 8.0, z - .1, z + .7, .5) + ([arch(3.0, 1.2, 5.4, 8.0, z - .1, z + .14, "wood", 8)] + [box(-1.5, 1.5, y - .13, y + .13, z + .1, z + .24, "metal") for y in (2.6, 4.6)] if R != "H" else [])
    ps += [prism([(-3.4, 8.6), (3.4, 8.6), (0, 13.6)], z - .1, z + .9, "z", "trim", "trim")]
    ps += arch_ring(3.6, 13.9, 17.2, 20.6, z - .1, z + .5, .5) + [arch(3.6, 13.9, 17.2, 20.6, z - .1, z + .16, by("glass", "glow", "glass"), 8)] + [box(x - .1, x + .1, 13.9, 19.2, z, z + .3, "trim", core="trim") for x in (-.7, .7)]
    ps += [lathe([(0, -.2, "trim"), (1.4, -.2, "trim"), (1.4, .3, "trim"), (1.0, .3, by("glass", "glow", "accent")), (0, .3)], 12, "trim", core="trim").move(0, 23.6, z, r=rot((1, 0, 0), 90))]
    ps += [box(-3.6 - .3 * i, 3.6 + .3 * i, -1, 1.2 - .24 * i, z + 1.2, z + 2.2 + .45 * i, "trim", top="floor", core="trim") for i in range(5)]
    for x in (-3.4, 3.4):
        ps += move(banner(1.5, 6.5), x * 1.28, 12.6, z + .1) + [box(x - .4, x + .4, 0, 2.6, z + 2.2, z + 3.0, "trim", core="trim"), flame(2.0).move(x, 2.8, z + 2.6)]
    if R == "N":
        ps += move(skull(3.4), 0, 10.6, z + .8) + [horn([(s * 6, 18, z - .5), (s * 8.4, 22, z + 3), (s * 6.4, 29, z + 2.2)], .7) for s in (-1, 1)]
        ps += [horn([polar(4.6, 33, a), polar(8.0, 38, a), polar(6.4, 46, a)], .7).move(0, 0, -2.8) for a in (0, 90, 180, 270)]
    elif R == "E":
        for s in (-1, 1):
            ps += vine([(s * 12.6, -.5, 12.6), (s * 11.6, 5, 12.7), (s * 7.6, 11, 13.0), (s * 6.0, 17, 11.8), (s * 8.4, 23, 13.0), (s * 9.6, 28, 12.6)], .6, 12, 6)
            ps += vine([(s * 13, -.5, -9), (s * 11.8, 7, -7.4), (s * 11.7, 13, -2.2), (s * 8, 19, 1.4), (s * 4.6, 26, 1.4), (s * 3.2, 34, 1.4)], .7, 12, 6)
        ps += [clump((s * u(5, 10), u(10, 20), u(-12, 8)), u(1.2, 2.0), rng=rng) for s in (-1, 1) for _ in range(7)]
    if R == "H":
        return dict(parts=h_inside(ps), ways=h_ways(), whole=True, kind="keep", hp=30000, size=[27, 60, 30], walk=[], bites=[((8, 26, 10), 4)], stump=4, piece=26)
    return dict(parts=ps, kind="keep", hp=30000, size=[27, 60, 30], walk=[], bites=[((8, 26, 10), 4), ((-5, 20, 4), 4), ((0, 40, -3), 4)], stump=4, piece=26)


def h_ways():
    """Ways up inside the cathedral, for game/tests/climb_test.gd."""
    import towers as TW
    at = lambda r, y, a, c: [r * np.sin(np.radians(a)) + c[0], y, r * np.cos(np.radians(a)) + c[1]]
    c, f = (0, -2.8), (8.9, 10)
    main, e = TW.winding_way(c, 2.6, 1.2, 33.0, 180)
    side, g = TW.winding_way(f, 2.05, 1.2, 24.0, 230)
    d, g1 = np.ceil((e + 20) / 90) * 90, np.ceil((g + 10) / 360) * 360 if g % 360 > 150 else g + 40
    out = {"Cathedral": [[0, 1.2, 14], [0, 1.2, 8], [0, 1.2, 1], at(3.6, 1.2, 60, c), at(3.6, 1.2, 110, c), *main, at(1.7, 33, e + 15, c), at(1.8, 33, d, c), at(5.6, 33, d, c)],
           "Front tower": [[7.4, 1.2, 2], [8.9, 1.2, 6], [8.9, 1.2, 8.3], *side, at(1.4, 24, g + 20, f), at(1.3, 24, g1, f)]}
    return {k: [[round(float(x), 2) for x in p] for p in v] for k, v in out.items()}


def h_crown():
    """What makes the cathedral rich from afar: spires at the transept, pinnacles, gables along the eaves, a second row of flying buttresses, statues."""
    import decor as D
    pin = lambda h, r=.42: [lathe([(r, 0, "trim"), (r * .8, h * .35, "trim"), (r * 1.15, h * .4, "trim"), (0, h)], 4, "trim", smooth=0, core="trim")]
    ps = [p for s in (-1, 1) for z, y in ((-7.2, 27), (1.6, 24)) for p in move(turret(1.15, 0, y, 13, 8, 3), s * 11.6, 0, z)]
    ps += [p for s in (-1, 1) for z, y in ((-9.4, 29), (4.2, 31)) for p in move([lathe([(0, y - 9, "trim"), (1.0, y - 7, "trim"), (1.0, y - 6.8)], 8, "stone", smooth=0)] + turret(1.0, y - 7, y - 1, 10, 8, 1), s * 5.5, 0, z)]
    for i, a in enumerate(range(0, 360, 45)):  # crown of the great tower above the balcony
        ps += move(pin(5.2, .5), polar(4.9, 0, a)[0], 44.6, polar(4.9, 0, a)[2] - 2.8)
        ps += [p for p in move(window(1.1, 4.2), *(np.array(polar(4.05, 38.6, a)) + (0, 0, -2.8)), yaw=a)] if i % 2 == 0 else []
    for s in (-1, 1):
        for z in (-12.6, -9.9, 2.2, 5.0, 7.9):  # upper row of flying buttresses
            ps += [tube([(s * 10.3, 13.4, z), (s * 8.4, 18.0, z), (s * 5.4, 19.4, z)], [.26, .22, .28], 4, "trim", core="trim")] + move(pin(3.4), s * 10.3, 15.2, z)
        ps += [p for z in (-11.4, 6.6) for p in move(D.lucarne(1.8, 2.0, 2.0), s * 5.5, 20.4, z, yaw=90 * s)]
        ps += move(pin(6.0, .5), s * 5.9, 19.6, 10.9) + move(D.figure("angel"), s * 5.0, 9.9, 12.4, s=1.25) + [box(s * 5.0 - .6, s * 5.0 + .6, 9.4, 9.9, 11, 13, "trim", core="trim")]
        ps += [box(s * 11.5 - .06, s * 11.5 + .06, 13.6, 13.9, -6.2, .6, "accent", core="accent")] + move([lathe([(0, 0), (1.3, 0, "trim"), (1.3, .3, "trim"), (.95, .3, "glass"), (0, .3)], 12, "trim", core="trim").move(r=rot((1, 0, 0), 90))], s * 11.2, 18.8, -2.8, yaw=90 * s)
    for z in np.arange(-13, 10.5, 1.9):  # gilded crest of the roof
        if not -8 < z < 2.4:
            ps.append(lathe([(.1, 29.2), (.17, 29.8), (0, 30.8)], 4, "accent", core="accent", smooth=0).move(0, 0, z))
    a = np.arange(12) * np.pi / 6
    ps += [beam((0, 23.6, 11.36), (np.cos(q) * 1.3, 23.6 + np.sin(q) * 1.3, 11.36), .09, .1, "trim", core="trim") for q in a]
    ps += [hoop((0, 23.6, 11.3), 1.6, .15, "accent", 16)] + move(pin(6, .45), 0, 29.0, 10.9)
    return ps


def h_inside(ps):
    """Opens the cathedral: nave, aisles and transept, winding stairs in the middle tower and in both front towers."""
    import rooms as O
    c, top, y = (0, -2.8), 33.0, 1.2
    main, end = O.winding(c, 2.6, y, top, 180, rail=True)
    cuts = [box(-4.8, 4.8, y, 19.2, -13.2, 10.2, "stone"), box(-9.0, 9.0, y, 9.7, -12.2, 8.7, "stone"), box(-10.6, 10.6, y, 16.2, -6.2, .6, "stone"), arch(3.0, y, 5.4, 8.0, 9.8, 12.5, "stone", 8), arch(3.4, 13.9, 17.2, 20.2, 9.9, 10.98, "stone", 8), O.well(c, 3.4, 18.5, top + 3.6)]
    cuts += [O.door(c, a, 2.2, 6, top, 1.5, 2.8) for a in (0, 90, 180, 270)]
    side, ways = [], [cuts[-1 - i] for i in range(4)]
    for s in (-1, 1):
        f, t = (s * 8.9, 10.0), 24.0
        q, e = O.winding(f, 2.05, y, t, 230)
        cuts += [O.well(f, 2.15, y, t + 3), O.door(f, 180, .5, 4, y, 2.2, 3.2), O.door(f, 0, 1.0, 6, t, 1.3, 2.5)]
        side += q + O.landing(f, .3, 2.2, t, e, e + 210) + O.landing(f, 2.0, 4.6, t, -62, 62, rail=True) + O.rail((f[0] + 4.05, f[1] + 2.05), (f[0] + 1.9, f[1] + 1.0), t) + O.rail((f[0] - 4.05, f[1] + 2.05), (f[0] - 1.9, f[1] + 1.0), t)
        cuts += [arch(w, h0, h0 + h * .62, h0 + h, 0, 2.2, "stone", 6).move(x, 0, z, yaw=90 * s) for x, w, h0, h, zs in ((s * 8.6, .7, 3.4, 5.0, (-11.5, -8.6, 3.2, 6.4)), (s * 4.4, .6, 15.2, 3.2, (-11.5, -8.6, 3.2, 6.4))) for z in zs] + [arch(1.1, 5.0, 9.3, 12.0, 0, 2.2, "stone", 6).move(s * 10.2, 0, -2.8, yaw=90 * s)]
    ps = [q for p in ps for q in (carve([p], ways) if set(p.m) <= {"glass", "glow", "accent"} or not p.closed else carve([p], cuts, "stone"))]
    ps += main + side + O.landing(c, .3, 3.5, top, end, end + 215)
    for a in (0, 90, 180, 270):
        ps += O.landing(c, 3.3, 6.6, top, a - 24, a + 24, rail=True) + [prism([(3.4, top - 3), (6.2, top - .3), (3.4, top - .3)], -.3, .3, "x", "trim", core="trim").move(c[0], 0, c[1], yaw=a)]
        for d in (-23, 23):
            u0, u1 = polar(3.7, 0, a + d), polar(6.4, 0, a + d)
            ps += O.rail((u0[0] + c[0], u0[2] + c[1]), (u1[0] + c[0], u1[2] + c[1]), top)
    for s in (-1, 1):
        ps += [q for z in (-11.6, -7.0, 1.4, 5.2, 9.0) for q in O.pillar(s * 5.2, z, y, 9.8, .42)]
        ps += [q for z in (3.0, 5.0, 7.0) for q in [box(s * 2.9 - 1.3, s * 2.9 + 1.3, y + .4, y + .52, z - .25, z + .25, "wood", core="wood"), box(s * 2.9 - 1.3, s * 2.9 + 1.3, y + .5, y + 1.0, z + .2, z + .28, "wood", core="wood")] + [box(s * 2.9 + d - .06, s * 2.9 + d + .06, y, y + .42, z - .2, z + .2, "wood", core="wood") for d in (-1.1, 1.1)]]
        ps += move(banner(1.6, 5.5), s * 3.6, 18.0, -13.1) + [lathe([(.3, y, "metal"), (.07, y + .15), (.05, y + 1.5), (.22, y + 1.6), (.22, y + 1.7)], 6, "metal", core="metal").move(s * 2.6, 0, -9.0), flame(1.4).move(s * 2.6, y + 1.7, -9.0)]
    ps += [box(-1.0, 1.0, y - .05, y + .04, -12.8, 10.6, "cloth", core="cloth"), box(-3.6, 3.6, y, y + .3, -13, -10.2, "trim", top="floor", core="trim"), box(-1.5, 1.5, y + .3, y + 1.3, -12.4, -11.6, "trim", core="trim"), box(-1.6, 1.6, y + 1.3, y + 1.42, -12.5, -11.5, "accent", core="accent")]
    ps += [box(-.14, .14, y + 1.4, y + 4.2, -12.1, -11.9, "accent", core="accent"), box(-.8, .8, y + 3.0, y + 3.3, -12.1, -11.9, "accent", core="accent")]
    ps += [p for s in (-1, 1) for p in [box(s * 3.0 - .08, s * 3.0 + .08, y, 6.4, 11.2, 13.8, "wood", core="wood")]]
    return ps


def grand_stairs():
    """Flight of 16 m that climbs 5.5 m towards -Z. Its sides hang down over the cliff."""
    n, h, half = 32, 5.5, 6.05
    pts = [(8, -1), (8, 0)]
    for i in range(n):
        z, y = 8 - 16 / n * i, h / n * (i + 1)
        pts += [(z, y), (z - 16 / n, y)]
    pts += [(-8, -1)]
    ps = [prism(pts, -half, half, "x", ["big"] + ["big", "trim"] * n + ["big"] * 2, "big")]
    for s in (-1, 1):
        a, b = sorted((s * (half - .05), s * (half + .75)))
        ps += [prism([(8.05, -7), (8.05, 1.0), (-8.05, h + 1.0), (-8.05, -7)], a, b, "x", ["big", "trim", "big", "big"], "big")]
        for z, y in ((7.6, 0), (0, h / 2)):
            x = (a + b) / 2
            ps += [box(x - .55, x + .55, y - 7, y + 1.7, z - .55, z + .55, "trim", (.94, .94), core="trim"), lathe([(.5, 0, "trim"), (.4, .3), (0, 2.0)], 4, "trim", smooth=0, core="trim").move(x, y + 1.6, z)]
            if R == "N" and z:
                ps += [horn([(x, y + 1.2, z), (x + s * .9, y + 2.6, z), (x + s * .3, y + 4.4, z)], .25)]
        for z in (-5.4, -2.7, 2.7, 5.4):
            ps.append(prism([(half + .7, -7), (half + 1.9, -7), (half + 1.2, -1), (half + .7, (8 - z) / 16 * h + .4)], z - .4, z + .4, "z", ["big", "stone", "trim", "stone"], "stone").move(yaw=0 if s > 0 else 180))
        if R == "E":
            ps += vine([(s * 7.0, -3, 7), (s * 7.0, .6, 5), (s * 6.7, 3.0, 1), (s * 7.0, 3.2, -3), (s * 6.8, 6.2, -7)], .2, 8)
    return dict(parts=ps, kind="stairs", hp=8000, size=[14, 7, 16], walk=[], bites=[((5, 4, -3), 2)], stump=1, piece=16, floor=-7)


# id: names for Human, Necropolis, Elf, and the builder
PIECES = {"B01": ("Stone wall", "Black wall", "Pale wall", wall), "B02": ("Buttressed wall", "Skull wall", "Banner wall", wall_banner), "B03": ("Wall corner", "Wall corner", "Wall corner", corner),
          "B04": ("Wall with stairs", "Wall with stairs", "Wall with stairs", stairs), "B05": ("Gatehouse", "Skull gatehouse", "Leaf gatehouse", gatehouse), "B06": ("Gate doors", "Gate doors", "Gate doors", gate),
          "B07": ("Round tower", "Spire tower", "Root tower", tower_round), "B08": ("Square tower", "Horned tower", "Vine tower", tower_square), "B09": ("Keep", "Citadel", "High hall", keep),
          "B10": ("Palisade", "Spiked palisade", "Thorn hedge", palisade), "B11": ("Cottage", "Hovel", "Leaf cottage", cottage), "B12": ("Townhouse", "Crooked house", "Tall house", townhouse),
          "B13": ("Guild house", "Bone hall", "Long hall", guildhouse), "B14": ("Tent", "Hide tent", "Pavilion", tent), "B15": ("Watchtower", "Bone watchtower", "Tree watchtower", watchtower),
          "B16": ("Stone bridge", "Bone bridge", "Root bridge", bridge),
          "B17": ("Spire tower", "Needle tower", "Leaf spire", tower_spire), "B18": ("Cathedral keep", "Black cathedral", "Tree cathedral", cathedral), "B19": ("Grand stairs", "Bone stairs", "Root stairs", grand_stairs)}
