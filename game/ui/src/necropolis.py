"""Necropolis skin: cracked black stone, old bone, torn purple cloth, green fire. Same openings as the Human skin. Run like human.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

SOUL = (.05, .9, .35)
PURPLE = (.075, .018, .13)
rock = lambda: stone()
lit = lambda: stone(glow=SOUL)
old = lambda: bone()
pale = lambda: bone(color=(.75, .66, .47))
iron = lambda: metal(dark=(.03, .03, .035), light=(.3, .3, .33), rust=.7)


def jag(x0, y0, x1, y1, seed, bite=7, step=26):
    """Broken slab: rough outline with bites taken out of it."""
    random.seed(seed)
    out = []
    for (ax, ay), (bx, by), (nx, ny) in (((x0, y0), (x1, y0), (0, 1)), ((x1, y0), (x1, y1), (-1, 0)), ((x1, y1), (x0, y1), (0, -1)), ((x0, y1), (x0, y0), (1, 0))):
        k = max(2, int(math.dist((ax, ay), (bx, by)) / step))
        for i in range(k):
            d = random.choice([0, 0, .15, .3, 1]) * bite if i else bite * .8
            t = (i + random.uniform(-.25, .25) * (i > 0)) / k
            out.append((ax + (bx - ax) * t + nx * d, ay + (by - ay) * t + ny * d))
    return out


def rib(x, y0, y1, m, r=5, bow=12, z=26):
    """Rib crossing an opening."""
    h = y1 - y0
    tube([(x - bow * .2, y0, z - 12), (x + bow * .6, y0 + h * .2, z), (x + bow, y0 + h * .5, z + 3), (x + bow * .5, y0 + h * .82, z), (x - bow * .7, y1, z - 12)], m, r, [1.2, 1, .85, .75, .4])


def torn(x0, y0, x1, y1, seed, m=None, amp=4.5, z=2):
    n = lambda a, b: noise.noise(Vector((a, b, seed)))
    w, h = x1 - x0, y1 - y0
    keep = lambda u, v: min(u, 1 - u) * w > 3 + amp * (n(v * 6, 1) + n(v * 22, 3)) and min(v, 1 - v) * h > 2.5 + amp * .7 * (n(u * w / 16, 5) + n(u * w / 5, 8))
    return sheet(x0, y0, x1, y1, m or parchment((.5, .42, .28), (.12, .075, .035)), lambda u, v: 3 + 2.4 * n(u * w / 40, v * 2) + 4 * abs(2 * u - 1) ** 5, keep, min(300, int(w * .8)), min(300, int(h * .9)), z)


def vitals():
    hole = rect(134, 66, 436, 108, 5)
    plate([rough(jag(66, 24, 474, 142, 3), .8, 14, 1), rect(130, 62, 440, 112)], rock(), 0, 14, 4)
    plate([rough(rect(120, 55, 450, 119, 8), 1.2, 14, 3), hole], stone(b=(.12, .12, .14)), 12, 11, 4)
    spine([(140, 128), (300, 131), (456, 126)], old(), 8, 20)
    for x in (178, 238, 298, 358):
        rib(x, 48, 126, old(), 4.6, 11)
    tube([(424, 40, 18), (456, 36, 24), (486, 60, 26), (484, 96, 24), (456, 118, 20)], pale(), 8, [1.3, 1.1, .8, .5, .12])
    tube([(430, 134, 18), (460, 136, 22), (484, 118, 22)], pale(), 6, [1.2, .8, .12])
    for s in (-1, 1):   # horns
        tube([(70 + s * 34, 50, 26), (70 + s * 58, 34, 30), (70 + s * 60, 8, 32), (70 + s * 44, -4, 30)], stone(b=(.16, .14, .13)), 9, [1.3, 1, .6, .1])
    plate(rough(oval(70, 88, 62, 66, 16), 1.5, 14, 5), rock(), 6, 16, 5)
    skull(70, 82, 52, pale(), 14, SOUL)


def score(side):
    W = 310
    g = lambda x: W - x if side else x
    f = lambda p: [(g(x), y) for x, y in p]
    a, b = sorted((g(46), g(276)))
    torn(a, 74, b, 126, 3 + side)
    plate([rough(f(jag(14, 6, 304, 84, 5 + side, 6)), .7, 14, 2), f(rect(42, 58, 288, 72, 2))], rock(), 6, 14, 4)
    a, b = sorted((g(38), g(292)))
    tube([(x, y, 21) for x, y in rect(a + 2, 56, b - 2, 74, 3)], old(), 3, closed=True, smooth=False)
    tube([(g(30), 16, 16), (g(8), 22, 22), (g(-2), 44, 22), (g(10), 66, 18)], pale(), 7, [1.3, 1, .7, .12])
    tube([(g(30), 80, 16), (g(14), 84, 20), (g(4), 76, 18)], pale(), 5, [1.2, .8, .12])
    long_bone(g(298), 12, g(300), 80, 6, old(), 20)


def score_l(): score(0)
def score_r(): score(1)


def compass():
    for x0, x1, k in ((42, 164, 2), (496, 618, 5)):
        torn(x0, 60, x1, 106, k)
    arch = lambda x, y: (x, y - 6 * (1 - ((x - 330) / 330) ** 2))
    edge = [arch(x, 13) for x in range(20, 641, 20)] + [arch(x, 71) for x in range(640, 19, -20)]
    plate([rough(edge, 1.8, 14, 2), rect(40, 20, 620, 58, 4)], rock(), 4, 14, 4)
    spine([arch(x, 12) for x in range(56, 606, 30)], old(), 6.4, 20)
    spine([arch(x, 67) for x in range(56, 606, 30)], old(), 6.4, 20)
    for x in (24, 636):
        s = -1 if x < 330 else 1
        tube([(x + s * 4, 56, 16), (x + s * 20, 70, 22), (x + s * 14, 88, 20)], pale(), 5, [1.2, .8, .1])
        skull(x, 38, 25, pale(), 14)
    tube([(330, -4, 24), (330, 14, 30), (330, 42, 24)], pale(), 7, [1.2, 1, .08])


def strip():
    W = 2186
    plate(rect(-60, -20, W + 60, 60), bone(color=(.36, .29, .18), dark=(.08, .05, .022)), 0, 6, 1)
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW", "N"]
    cut = plain((.012, .008, .006), .8)
    for i in range(25):
        x = W * i / 24
        if i % 3 == 0:
            main = i % 6 == 0
            text(names[i // 3], x, 18, 38 if main else 25, cut, depth=1.5, bevel=.8, z=5)
        else:
            plate([(x - 2, 38), (x - 1, 24), (x + 1, 20), (x + 2, 38)], cut, 5, 1.5, .3)


def flag():
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .84 + .14 * n(u * 7, 0) + .1 * n(u * 23, 1) and .05 + .06 * n(0, v * 9) < u < .95 + .06 * n(5, v * 9) and n(u * 5 + 3, v * 6) > -.44
    fold = lambda u, v: (4.5 * math.sin(u * 15 + v * 1.5) + 2.5 * n(u * 5, v * 5)) * min(1, v * 2.5) + 5
    sheet(6, 9, 58, 94, cloth((.62, .6, .55), .5, 1.0), fold, tail, 80, 130, 3)
    long_bone(5, 9, 59, 9, 3.6, bone(color=(.62, .47, .25)), 14)


def slot(on):
    x = 50
    plate(rough(jag(9, 9, 91, 91, 4, 9, 20) if 0 else oval(x, x, 42, k=11), 1.6, 9, 3), lit() if on else rock(), 2, 12, 4)
    for i in range(12):   # teeth
        a = i * math.tau / 12 + .13
        c, s = math.cos(a), math.sin(a)
        tube([(x + 44 * c, x + 44 * s, 10), (x + 38 * c, x + 38 * s, 16), (x + 29 * c, x + 29 * s, 14)], pale() if on else old(), 5, [1.2, .9, .1])
    ring(x, x, 11, 45, 3.4, pale() if on else old(), 60)
    if on:
        ring(x, x, 8, 26, 1.2, plain(SOUL, .4, 0, .8), 48)


def slot_off(): slot(0)
def slot_on(): slot(1)


def icon_sword(): weapon("necropolis", "N-W01", 50, 50, 116, 45, fat=1.8)
def icon_spear(): weapon("necropolis", "N-W02", 50, 50, 120, 45, fat=3.2)
def icon_bow():
    weapon("necropolis", "N-W03", 54, 46, 112, 45, fat=1.9)
    weapon("units", "X-W01", 50, 50, 92, 135, z=40, fat=1.8)
def icon_shield(): weapon("necropolis", "N-W07", 50, 50, 84, 90, fat=1.0, face=True)


def icon_pack():
    ball(50, 60, 26, 25, plain((.01, .4, .12), .12, 0, .12), .8)
    for i in range(3):
        a = math.radians(90 + (i - 1) * 50)
        tube([(50, 88, 26), (50 + 32 * math.cos(a + 1.1 * (i - 1)), 74, 40 if i == 1 else 34), (50 + 22 * math.cos(a), 44, 36), (50, 34, 30)], old(), 2.8, [1, .9, .8, .5])
    tube([(50, 40, 26), (50, 22, 26)], old(), 7)
    ball(50, 14, 28, 10, old(), .9)


def banner():
    n = lambda a, b: noise.noise(Vector((a, b, 9)))
    side = lambda u: max(0, abs(2 * u - 1) - .62) / .38
    keep = lambda u, v: .08 + .04 * n(u * 40, 0) + .05 * side(u) * n(u * 90, 2) < v < .9 + .05 * n(u * 24, 5) + .07 * n(u * 90, 6) and abs(2 * u - 1) < .95 + .06 * n(v * 9, 2) + .03 * n(v * 30, 4) and not (side(u) > .15 and n(u * 40, v * 6) < -.4)
    fold = lambda u, v: side(u) * (9 * math.sin(u * 95 + 1.2 * n(u * 9, v * 2)) + 5 * n(u * 30, v * 4)) + 5 * n(u * 16 + v, v * 1.2) + 12
    sheet(6, 12, 994, 142, cloth((.6, .57, .53), .8, .8), fold, keep, 760, 100, 3)
    for x in (112, 888):
        long_bone(x, 10, x, 140, 8, bone(color=(.66, .5, .27)), 24)


def sign():
    for x in (70, 350):
        for i in range(4):
            ball(x, 2 + i * 10, 8, 5, old(), .8)
    plate(rough(jag(8, 32, 412, 120, 21, 9), .8, 14, 21), rock(), 2, 16, 5)
    for x, s in ((14, -1), (406, 1)):
        tube([(x - s * 16, 34, 18), (x + s * 2, 30, 26), (x + s * 8, 56, 26), (x - s * 4, 78, 20)], pale(), 7, [1.3, 1.1, .7, .1])
        tube([(x - s * 16, 118, 18), (x, 122, 24), (x + s * 8, 104, 22)], pale(), 5.5, [1.2, .8, .1])
    for x in (52, 368):
        spine([(x, 38), (x, 118)], old(), 7, 22)


def token(on):
    plate(rough(jag(4, 5, 196, 55, 31, 4, 24), .5, 12, 31), stone(b=(.17, .17, .19), glow=SOUL) if on else rock(), 1, 11, 3.5)
    for x, s in ((8, 1), (192, -1)):
        tube([(x + s * 6, 6, 12), (x - s * 4, 14, 18), (x - s * 4, 44, 18), (x + s * 6, 54, 12)], pale() if on else old(), 4.4, [.4, 1.1, 1.1, .4])
    if on:
        for y in (5, 55):
            tube([(18, y, 12), (182, y, 12)], pale(), 2.4, smooth=False)


def token_off(): token(0)
def token_on(): token(1)


def panel():
    plate(rough(jag(6, 6, 594, 594, 41, 7, 34), 1, 18, 41), rock(), 0, 14, 5)
    torn(20, 20, 580, 580, 13, parchment((.47, .4, .28), (.1, .065, .032)), 5, 17)
    for p, q in (((90, 12), (510, 12)), ((90, 588), (510, 588)), ((12, 90), (12, 510)), ((588, 90), (588, 510))):
        long_bone(*p, *q, 7, old(), 20)
    for cx, cy in ((36, 36), (564, 36), (36, 564), (564, 564)):
        s = 1 if cx > 300 else -1
        t = 1 if cy > 300 else -1
        tube([(cx, cy + t * 20, 18), (cx + s * 22, cy + t * 26, 24), (cx + s * 28, cy - t * 6, 24), (cx + s * 20, cy - t * 34, 18)], pale(), 7, [1.2, 1.1, .7, .1])
        skull(cx, cy, 30, pale(), 14)


def frame(on):
    hole = rect(14, 14, 116, 136, 10)
    plate([rough(jag(2, 2, 128, 148, 51, 3, 22), .5, 12, 51), hole], rock(), 3, 12, 4)
    m = pale() if on else old()
    for p, q in (((20, 9), (110, 9)), ((20, 141), (110, 141)), ((9, 20), (9, 130)), ((121, 20), (121, 130))):
        long_bone(*p, *q, 4.4, m, 17)
    if on:
        tube([(x, y, 14) for x, y in rect(14, 14, 116, 136, 10)], plain(SOUL, .4, 0, .8), 1.3, closed=True, smooth=False)


def frame_off(): frame(0)
def frame_on(): frame(1)


def crest():
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .88 + .1 * n(u * 7, 0) + .08 * n(u * 23, 1) and .03 + .04 * n(0, v * 9) < u < .97 + .04 * n(5, v * 9) and not (v > .6 and n(u * 6 + 3, v * 9) < -.4)
    fold = lambda u, v: (5 * math.sin(u * 13 + v * 1.5 + n(u * 2, v * 2) * 2) + 3 * n(u * 5, v * 5)) * min(1, v * 2.5) + 7
    sheet(18, 20, 132, 210, cloth(PURPLE, .5, .8), fold, tail, 130, 190, 3)
    for s in (-1, 1):
        long_bone(75 - s * 34, 76, 75 + s * 34, 134, 5, old(), 18)
    skull(75, 98, 32, pale(), 16, SOUL)
    long_bone(12, 18, 138, 18, 8, old(), 18)


def trough():
    plate([rough(jag(2, 4, 298, 32, 61, 2, 26), .5, 12, 61), rect(14, 13, 286, 23, 3)], rock(), 3, 11, 3.5)
    for x in (9, 291):
        long_bone(x, 7, x, 29, 3.4, old(), 14)


def knob():
    plate(oval(24, 24, 19, k=9), rock(), 0, 12, 4)
    skull(24, 24, 18, pale(), 8, SOUL)


def seal():
    wax = plain((.1, .012, .16), .32)
    n = lambda a: 1 + .1 * noise.noise(Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, 2)))
    plate([(32 + 27 * n(a) * math.cos(a), 32 + 27 * n(a) * math.sin(a)) for a in [i * math.tau / 40 for i in range(40)]], wax, 0, 10, 4.5)
    skull(32, 32, 15, wax, 5)


def title():
    for m, d, b, z in ((stone(a=(.01, .01, .012), b=(.05, .05, .06)), 12, 7, 0), (bone(color=(.72, .6, .38)), 15, 1.8, 7)):
        text("NEON", 480, 72, 160, m, depth=d, bevel=b, z=z)
        text("KNIGHTS", 480, 198, 186, m, depth=d, bevel=b, z=z)
    for s in (-1, 1):
        spine([(480 + s * 330, 74), (480 + s * 450, 74)], old(), 9, 14)
        skull(480 + s * 290, 72, 30, pale(), 10, SOUL)


from elf import HUD as H, MENU as M     # sizes are common
PIECES = {k: (globals()[f.__name__], *rest) for k, (f, *rest) in {**H, **M}.items()}

if __name__ == "__main__":
    run(PIECES)
