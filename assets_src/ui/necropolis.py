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


def icon_sword(): weapon("N-W01", 50, 50, 116, 45, fat=1.8)
def icon_spear(): weapon("N-W02", 50, 50, 120, 45, fat=3.2)
def icon_bow():
    weapon("N-W03", 54, 46, 112, 45, fat=1.9)
    weapon("X-W01", 50, 50, 92, 135, z=40, fat=1.8)
def icon_shield(): weapon("N-W07", 50, 50, 84, 90, fat=1.0, face=True)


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


worn = lambda: bone(color=(.42, .34, .21), dark=(.07, .04, .02))


def hang():
    """A rag on a backbone with iron points, for the arms of the people and of its commanders."""
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .88 + .1 * n(u * 7, 0) + .08 * n(u * 23, 1) + .02 * n(u * 80, 3) and .03 + .04 * n(0, v * 9) + .008 * n(1, v * 60) < u < .97 + .04 * n(5, v * 9) + .008 * n(2, v * 60) and not (v > .6 and n(u * 6 + 3, v * 9) < -.4)
    fold = lambda u, v: (5 * math.sin(u * 13 + v * 1.5 + n(u * 2, v * 2) * 2) + 3 * n(u * 5, v * 5)) * min(1, v * 2.5) + 7
    sheet(18, 20, 132, 210, cloth((.026, .007, .042), .85, 5, .003), fold, tail, 340, 560, 3)
    tube([(12, 18, 14), (138, 18, 14)], iron(), 3)
    spine([(16, 18), (136, 18)], worn(), 6.6, 19)
    for x, s in ((14, -1), (136, 1)):
        plate([(x - s * 3, 10), (x + s * 2, 13), (x + s * 13, 18), (x + s * 2, 23), (x - s * 3, 26)], iron(), 14, 9, 2.4)
    for x in (30, 75, 120):
        tube([(x, 31, 13), (x - 1, 18, 30), (x + 1, 7, 16)], iron(), 1.9)


def crest():
    hang()
    for s in (-1, 1):  # two sickles behind the skull
        tube([(75 - s * 30, 146, 17), (75 + s * 30, 66, 17)], worn(), 2.6)
        a = [(75 + s * (30 + 26 * math.sin(t * 2.0) - 8 * t), 66 - 16 * math.sin(t * 1.3) + 34 * t * t) for t in [k / 14 for k in range(15)]]
        b = [(x - s * 17 * math.sin(math.pi * min(1, k / 14 + .12)) ** .7 * (1 - k / 15), y + 12 * (1 - k / 14)) for k, (x, y) in enumerate(a)]
        plate(a + b[::-1], iron(), 16, 4, 1)
    grim_skull(75, 102, 33, worn(), 18, SOUL)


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
PIECES = {k: (globals()[f.__name__], *rest) for k, (f, *rest) in {**H, **M}.items() if not k.startswith("slot")}     # slots: hud2.py

if __name__ == "__main__":
    run(PIECES)
