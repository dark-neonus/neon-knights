"""Human skin: forged iron, worn oak, brass, parchment, heraldic cloth. Run: blender -b -P human.py -- <scale> <out dir> <piece> ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

iron = lambda: metal()
steel = lambda: metal(dark=(.16, .165, .175), light=(.72, .72, .72), rough=.4, rust=.25)
brass = lambda: metal(dark=(.24, .135, .035), light=(.85, .6, .24), dirt=(.03, .018, .006), rough=.38, hammer=.2, rust=0)
oak = lambda **k: wood(**k)
dark = lambda: plain((.012, .008, .007), .9)
BLUE = (.012, .055, .33)


def heater(x, y, r):
    """Outline of a knight's shield."""
    pts = [(x - r, y - r), (x, y - r * 1.12), (x + r, y - r)]
    pts += [(x + r * math.cos(t) ** .75, y - r * .1 + r * 1.35 * math.sin(t)) for t in [i / 10 * math.pi / 2 * .999 for i in range(11)]]
    pts += [(x - r * math.cos(t) ** .75, y - r * .1 + r * 1.35 * math.sin(t)) for t in [i / 10 * math.pi / 2 * .999 for i in range(9, -1, -1)]]
    return pts


def lion_cross(x, y, r, z, m):
    """Emblem: a cross with flared arms and a crown point."""
    for a in range(4):
        c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
        k = 1.25 if a == 1 else 1
        pts = [(0, -.1), (.55 * k, -.13), (.9 * k, -.36), (.78 * k, 0), (.9 * k, .36), (.55 * k, .13), (0, .1)]
        plate([(x + r * (p * c - q * s), y + r * (p * s + q * c)) for p, q in pts], m, z, 5, 1.6)
    ball(x, y, z + 4, r * .17, m, .6)


def torn(x0, y0, x1, y1, seed, amp=2.6, lift=5):
    """Curled parchment with torn edges."""
    n = lambda a, b: noise.noise(Vector((a, b, seed)))
    w, h = x1 - x0, y1 - y0
    keep = lambda u, v: (min(u, 1 - u) * w > 4 + amp * (n(v * 9, 1) + n(v * 30, 3)) and min(v, 1 - v) * h > 3 + amp * (n(u * w / 14, 5) + .6 * n(u * w / 4, 8)))
    up = lambda u, v: lift * (abs(2 * u - 1) ** 5 + .8 * v ** 6) + 2.2 * n(u * w / 40, v * 2) + 2
    return sheet(x0, y0, x1, y1, parchment(), up, keep, int(w * .8), int(h * .8), 3)


def strip():
    """Drum behind the compass window: dark steel with raised brass letters. North lies on the seam."""
    W = 2186
    plate(rect(-60, -20, W + 60, 60), metal(dark=(.03, .032, .037), light=(.3, .3, .32), rust=.35, hammer=.2), 0, 6, 1)
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW", "N"]
    for i in range(25):
        x = W * i / 24
        if i % 3 == 0:
            main = i % 6 == 0
            text(names[i // 3], x, 18, 38 if main else 25, brass() if main else steel(), depth=5, bevel=.9, z=5)
        else:
            plate(rect(x - 1.6, 22, x + 1.6, 34), brass(), 5, 4, 1.2)


def flag():
    """Cloth is left undyed; the game colours it."""
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .985 - .2 * (1 - abs(2 * u - 1)) + .025 * n(u * 14, 0) and .02 + .02 * n(0, v * 12) < u < .98 + .02 * n(5, v * 12)
    fold = lambda u, v: (4.5 * math.sin(u * 15 + v * 1.5 + n(u * 2, v * 2) * 2) + 2 * n(u * 5, v * 5)) * min(1, v * 2.5) + 5
    sheet(8, 9, 56, 92, cloth((.62, .6, .55), .35, 1.4), fold, tail, 70, 120, 3)
    tube([(1, 9, 14), (63, 9, 14)], iron(), 3.6)
    ball(3, 9, 14, 5, brass()); ball(61, 9, 14, 5, brass())
    for x in (12, 24, 40, 52):
        tube([(x, 15, 9), (x - 1, 8, 20), (x + 1, 4, 14)], brass(), 1.6)


def slot(on):
    x = 50
    plate(rough(oval(x, x, 42), .7, 10, 3 + on), wood(a=(.03, .013, .006), b=(.13, .06, .025), along="y") if not on else enamel((.014, .06, .3)), 3, 10, 2)
    m = brass() if on else iron()
    plate([rough(oval(x, x, 46, k=60), .6, 9, 6), oval(x, x, 37, k=60)], m, 8, 12, 4)
    for i in range(8):
        a = i * math.pi / 4 + .39
        rivet(x + 41.5 * math.cos(a), x + 41.5 * math.sin(a), 19, 3.2, steel())


def slot_off(): slot(0)
def slot_on(): slot(1)


def icon_sword(): weapon("H-W01", 50, 50, 116, 45, fat=1.8)
def icon_spear(): weapon("H-W02", 50, 50, 120, 45, fat=3.4)
def icon_bow():
    weapon("H-W03", 54, 46, 112, 45, fat=1.9)
    weapon("X-W01", 50, 50, 92, 135, z=40, fat=1.8)
def icon_shield(): weapon("H-W07", 50, 50, 84, 90, fat=1.0, face=True)


def diag(points):
    """Turns points drawn along x around (50, 50) by 45 degrees, so tools lie from lower left to upper right."""
    k = math.sqrt(.5)
    return [(50 + ((x - 50) + (y - 50)) * k, 50 + (-(x - 50) + (y - 50)) * k, *r) for x, y, *r in points]


def icon_hammer():
    tube(diag([(-6, 50, 30), (30, 50, 31), (72, 50, 32)]), oak(b=(.3, .15, .06)), 4.6)
    for x in (0, 8, 16):
        tube(diag([(x, 45, 30), (x + 1, 50, 36), (x + 2, 55, 30)]), brass(), 1.8)
    plate(rough(diag([(66, 24), (92, 24), (96, 30), (96, 70), (92, 76), (66, 76), (62, 70), (62, 30)]), .5, 8, 3), steel(), 22, 26, 6)
    plate(diag([(60, 40), (99, 40), (99, 60), (60, 60)]), brass(), 34, 17, 3)


def icon_crossbow():
    plate(rough(diag([(2, 46), (60, 44), (92, 45), (92, 55), (40, 56), (22, 62), (0, 66)]), .4, 9, 3), oak(a=(.12, .05, .02), b=(.42, .22, .09)), 22, 12, 3)
    bow = [(66, 8, 32), (80, 20, 32), (87, 36, 32), (88, 50, 32), (87, 64, 32), (80, 80, 32), (66, 92, 32)]
    tube(diag(bow), steel(), 5.6, [.45, .8, 1.1, 1.3, 1.1, .8, .45])
    tube(diag([(66, 9, 32), (42, 50, 40), (66, 91, 32)]), plain((.6, .5, .34), .9), 1.3, smooth=False)
    tube(diag([(42, 50, 41), (104, 50, 41)]), oak(b=(.5, .32, .16)), 2.2)
    plate(diag([(97, 44), (111, 50), (97, 56)]), steel(), 38, 6, 2)
    ring(*diag([(98, 50)])[0], 26, 7, 2.2, iron(), 24)


def icon_pack():
    """Red draught in a corked flask."""
    glass = enamel((.35, .008, .006))
    ball(50, 60, 26, 25, glass, .8)
    tube([(50, 40, 26), (50, 22, 26)], glass, 8.5)
    ring(50, 21, 26, 8, 2.6, brass(), 24)
    tube([(50, 19, 26), (50, 8, 26)], oak(b=(.4, .24, .11)), 7)
    ring(50, 38, 26, 9, 2.6, brass(), 24)
    ball(41, 50, 44, 4, plain((1, .8, .75), .1), .4, (.7, 1.4))


def banner():
    """Announcement cloth, undyed, hung between two brass-capped poles; the middle stretches."""
    n = lambda a, b: noise.noise(Vector((a, b, 9)))
    keep = lambda u, v: .06 + .02 * n(u * 60, 0) < v < .94 + .025 * n(u * 60, 5) and (abs(2 * u - 1) < .985 - .055 * (1 - abs(2 * v - 1)) + .004 * n(v * 14, 2))
    side = lambda u: max(0, abs(2 * u - 1) - .62) / .38
    fold = lambda u, v: side(u) * (9 * math.sin(u * 95 + 1.2 * n(u * 9, v * 2)) + 5 * n(u * 30, v * 4)) + 5 * n(u * 16 + v, v * 1.2) + 4 * abs(n(u * 26 - v * 2, v * 2.2)) + 12
    sheet(10, 16, 990, 134, cloth((.62, .6, .55), .7, .7), fold, keep, 700, 90, 3)
    for y in (32, 118):   # stitched braid
        tube([(120 + i * 8, y + (1.5 if i % 2 else -1.5), 17) for i in range(96)], brass(), 2.4)
    for x in (112, 888):
        tube([(x, 6, 20), (x, 144, 20)], oak(along="y"), 6)
        for y in (6, 144):
            ball(x, y, 20, 9, brass())
        for y in (30, 75, 120):
            tube([(x - 8, y, 14), (x, y - 1, 31), (x + 8, y + 1, 14)], brass(), 2.2)


# ---------- menus ----------
def chain(x, y0, y1, m, z=6):
    n = max(1, round((y1 - y0) / 15))
    for i in range(n):
        y = y0 + (i + .5) * (y1 - y0) / n
        if i % 2:
            o = ring(x, y, z, 6, 2, m, 16)
            o.scale = (.75, 1.45, 1)
            o.location = (x / U * .25, y / U * .45, 0)
        else:
            plate(rect(x - 1.8, y - 10, x + 1.8, y + 10, 1), m, z - 1, 5, 1.6)


def sign():
    """Hanging board of the main menu."""
    for x in (70, 350):
        chain(x, 0, 34, iron())
    plate(rough([(20, 34), (398, 30), (412, 52), (402, 74), (414, 98), (400, 118), (24, 122), (8, 100), (18, 76), (6, 52)], 1.8, 17, 21), oak(), 2, 16, 4)
    for x in (52, 334):
        plate(rough(rect(x, 24, x + 34, 128, 6), .9, 12, x), iron(), 14, 11, 3.4)
        rivet(x + 17, 36, 25, 5, steel()); rivet(x + 17, 116, 25, 5, steel())
        ring(x + 17, 28, 24, 7, 2.4, iron(), 24)


def token(on):
    """Small button, stretched in its middle."""
    m = brass() if on else iron()
    wood_ = oak(a=(.06, .03, .014), b=(.26, .14, .065)) if on else oak(a=(.03, .014, .007), b=(.12, .06, .028))
    plate(rough(rect(5, 6, 195, 54, 6), 1.1, 14, 31 + on), wood_, 1, 11, 3)
    for x0, x1, k in ((2, 22, 1), (178, 198, 2)):
        plate(rough(rect(x0, 3, x1, 57, 5), .7, 10, k), m, 9, 9, 3)
        for y in (13, 47):
            rivet((x0 + x1) / 2, y, 18, 3.4, steel())
    if on:
        for y in (6, 54):
            tube([(20, y, 13), (180, y, 13)], m, 2.6)


def token_off(): token(0)
def token_on(): token(1)


def panel():
    """Waxed parchment on a board with iron corners; nine-patch with 90 pixel corners."""
    plate(rough(rect(10, 10, 590, 590, 8), 2, 22, 41), oak(a=(.022, .01, .005), b=(.09, .043, .02), along="y"), 0, 14, 4)
    n = lambda a, b: noise.noise(Vector((a, b, 13)))
    keep = lambda u, v: min(u, 1 - u) * 556 > 5 + 4 * n(v * 14, 1) + 3 * n(v * 50, 3) and min(v, 1 - v) * 556 > 5 + 4 * n(u * 14, 5) + 3 * n(u * 50, 8)
    sheet(22, 22, 578, 578, parchment(), lambda u, v: 16 + 2.2 * n(u * 7, v * 7), keep, 260, 260, 2)
    for cx, cy, sx, sy in ((6, 6, 1, 1), (594, 6, -1, 1), (6, 594, 1, -1), (594, 594, -1, -1)):
        f = lambda pts: [(cx + sx * x, cy + sy * y) for x, y in pts]
        plate(rough(f([(0, 0), (74, 0), (80, 10), (72, 24), (34, 30), (30, 34), (24, 72), (10, 80), (0, 74)]), .9, 12, cx + cy), iron(), 17, 9, 3)
        for x, y in ((14, 14), (62, 12), (12, 62)):
            rivet(cx + sx * x, cy + sy * y, 26, 5, steel())


def frame(on):
    """Portrait frame, 130 x 150, with an opening."""
    m = brass() if on else iron()
    hole = rect(14, 14, 116, 136, 8)
    plate([rough(rect(4, 4, 126, 146, 12), .8, 12, 51), hole], m, 3, 14, 4)
    plate([rect(9, 9, 121, 141, 10), rect(12, 12, 118, 138, 9)], steel() if on else iron(), 15, 5, 1.2)
    for x, y in ((13, 13), (117, 13), (13, 137), (117, 137)):
        ball(x, y, 16, 7, brass() if on else steel(), .7)


def frame_off(): frame(0)
def frame_on(): frame(1)


def hang():
    """Cloth on its rod, for the arms of the people and of its commanders."""
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .985 - .17 * (1 - abs(2 * u - 1)) + .012 * n(u * 16, 0) + .004 * n(u * 60, 2) and .012 * n(0, v * 14) + .01 < u < .99 + .012 * n(5, v * 14)
    fold = lambda u, v: (5 * math.sin(u * 13 + v * 1.5 + n(u * 2, v * 2) * 2) + 3 * n(u * 5, v * 5)) * min(1, v * 2.5) + 7
    sheet(20, 20, 130, 205, cloth((.007, .024, .115), .7, 5, .003), fold, tail, 330, 540, 3)
    for s in (-1, 1):  # a brass thread along the hems
        tube([(75 + s * 49, 30 + k * 9.6, 11 + fold(.5 + s * .445, (10 + k * 9.6) / 185)) for k in range(16)], brass(), 1.1)
    tube([(6, 18, 18), (144, 18, 18)], oak(a=(.03, .014, .007), b=(.12, .06, .028)), 5.4)
    for x, s in ((8, -1), (142, 1)):
        plate([(x - s * 6, 10), (x + s * 1, 11), (x + s * 8, 18), (x + s * 1, 25), (x - s * 6, 26)], brass(), 11, 13, 4)
    for x in (28, 52, 98, 122):
        tube([(x, 30, 12), (x - 1, 17, 27), (x + 1, 8, 16)], metal(), 2.2)


def crest():
    """The arms of the people, for choosing it: a shield with the cross before two swords."""
    hang()
    for s in (-1, 1):
        p = lambda t, o=0.0: (75 - s * 46 + s * 92 * t + 84 * o, 148 - 100 * t + s * 92 * o)
        plate([p(.3, .03), p(.92, .026), p(1), p(.92, -.026), p(.3, -.03)], steel(), 16, 5, 1.6)
        tube([(*p(.04), 19), (*p(.26), 19)], dark(), 2.6); tube([(*p(.28, .11), 20), (*p(.28, -.11), 20)], brass(), 2.4)
        ball(*p(.0), 19, 4.2, brass())
    plate(heater(75, 98, 38), steel(), 19, 9, 3.4)
    plate(heater(75, 98, 32), enamel((.01, .035, .17)), 24, 6, 1.5)
    lion_cross(75, 96, 27, 29, brass())


def trough():
    plate([rough(rect(3, 5, 297, 31, 8), .8, 14, 61), rect(14, 13, 286, 23, 3)], iron(), 3, 11, 3.5)
    for x in (9, 291):
        rivet(x, 18, 14, 4, brass())


def knob():
    ring(24, 24, 9, 17, 4.5, brass(), 40)
    ball(24, 24, 9, 15, enamel(BLUE), .8)
    lion_cross(24, 24, 9, 20, brass())


def seal():
    """Wax seal that marks the chosen map."""
    wax = plain((.3, .006, .004), .32)
    n = lambda a: 1 + .1 * noise.noise(Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, 2)))
    plate([(32 + 27 * n(a) * math.cos(a), 32 + 27 * n(a) * math.sin(a)) for a in [i * math.tau / 40 for i in range(40)]], wax, 0, 10, 4.5)
    ring(32, 32, 9, 19, 2.6, wax, 40)
    lion_cross(32, 32, 14, 7, wax)


def lock():
    tube([(17, 30, 12), (17, 17, 12), (30, 8, 12), (43, 17, 12), (43, 30, 12)], steel(), 4)
    plate(rough(rect(8, 27, 52, 56, 5), .6, 9, 3), iron(), 4, 15, 4)
    plate(oval(30, 38, 4.5), dark(), 18, 2, .4); plate(rect(28.4, 38, 31.6, 49), dark(), 18, 2, .4)


def title():
    for m, d, b, z in ((iron(), 12, 5, 0), (brass(), 15, 1.6, 7)):
        text("NEON", 480, 72, 160, m, depth=d, bevel=b, z=z)
        text("KNIGHTS", 480, 198, 186, m, depth=d, bevel=b, z=z)
    for s in (-1, 1):
        for y in (70,):
            plate([(480 + s * x, y + v) for x, v in ((275, -5), (420, -3), (460, 0), (420, 3), (275, 5))], brass(), 3, 9, 2)
            ball(480 + s * 264, y, 8, 9, steel(), .7)


PIECES = {
    "strip": (strip, 2186, 38, .7), "flag": (flag, 64, 96, 1.2), "slot": (slot_off, 100, 100), "slot_on": (slot_on, 100, 100),
    "icon_sword": (icon_sword, 100, 100), "icon_spear": (icon_spear, 100, 100), "icon_bow": (icon_bow, 100, 100), "icon_shield": (icon_shield, 100, 100),
    "icon_hammer": (icon_hammer, 100, 100), "icon_crossbow": (icon_crossbow, 100, 100),
    "icon_pack": (icon_pack, 100, 100, .6), "banner": (banner, 1000, 150, .75),
    "sign": (sign, 420, 140, .8), "token": (token_off, 200, 60, .85), "token_on": (token_on, 200, 60, .85), "panel": (panel, 600, 600, .8),
    "frame": (frame_off, 130, 150), "frame_on": (frame_on, 130, 150), "crest": (crest, 150, 215), "trough": (trough, 300, 36), "knob": (knob, 48, 48),
    "seal": (seal, 64, 64), "lock": (lock, 60, 64), "title": (title, 960, 280, .8),
}

if __name__ == "__main__":
    run(PIECES)
