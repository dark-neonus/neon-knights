"""Elf skin: living wood with moss, leaves, pale gold wire, amber. Same openings as the Human skin. Run like human.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

branch = lambda: wood(a=(.05, .03, .014), b=(.2, .13, .06), moss=.5, worn=(.4, .3, .17))
plank = lambda **k: wood(**{**dict(a=(.06, .034, .014), b=(.2, .12, .05), moss=.0, worn=(.46, .34, .18), gloss=.4), **k})
gold = lambda: metal(dark=(.42, .3, .12), light=(1, .86, .52), dirt=(.06, .035, .01), rough=.3, hammer=.08, rust=0)
green = lambda: leafy()
young = lambda: leafy(a=(.1, .2, .02), b=(.36, .45, .07))
amber = lambda: plain((.6, .17, .008), .12, 0, .1)
CLOTH = (.03, .12, .045)


def lens(x0, x1, y, h, p=.55, k=30, skew=0):
    """Leaf-shaped outline, pointed at both ends."""
    f = lambda t: h * math.sin(math.pi * t) ** p
    top = [(x0 + (x1 - x0) * i / k, y - f((i / k) ** (1 + skew))) for i in range(k + 1)]
    return top + [(x0 + (x1 - x0) * i / k, y + f((i / k) ** (1 + skew))) for i in range(k - 1, 0, -1)]


def spray(x, y, a, size, n=3, z=16):
    """Bunch of leaves."""
    for i in range(n):
        leaf(x, y, a + (i - (n - 1) / 2) * 42 + random.uniform(-8, 8), size * random.uniform(.8, 1.1), random.choice([green, green, young])(), z + i * 2)


def tree(x, y, r, z, m, w=3.4):
    """Emblem: a tree whose crown closes to a ring."""
    tube([(x, y + r, z), (x + 1, y + r * .3, z + 1), (x, y - r * .5, z)], m, w, [1.5, 1, .6])
    for s in (-1, 1):
        for h, l in ((.35, .75), (0, .85), (-.3, .6)):
            tube([(x, y + r * h, z), (x + s * r * l * .55, y + r * (h - .25), z), (x + s * r * l, y + r * (h - .75), z)], m, w * .7, [1, .8, .4])
        tube([(x, y + r * .9, z), (x + s * r * .3, y + r * 1.1, z), (x + s * r * .6, y + r * 1.02, z)], m, w * .8, [1, .8, .3])
    ring(x, y - r * .05, z, r * 1.18, w * .6, m, 48)


def vitals():
    top = [(64, 50), (130, 34), (250, 24), (360, 28), (440, 46), (484, 80)]
    low = [(64, 122), (140, 136), (260, 142), (370, 138), (440, 124), (484, 92)]
    hole = [(134, 76), (160, 68), (220, 65), (350, 65), (404, 70), (436, 86), (404, 104), (350, 109), (220, 109), (160, 106), (134, 98)]
    plate([rough(top + low[::-1], .8, 14, 1), hole], plank(), 0, 12, 4)
    ring_ = hole + hole[:1]
    tube([(x + (x > 420) * 4, y + (5 if y > 87 else -5 if y < 85 else 0), 13) for x, y in hole], gold(), 2.6, closed=True, smooth=False)
    twist([(x, y - 3) for x, y in top], branch(), 4.4, 1, 5, 14)
    twist([(x, y + 3) for x, y in low], branch(), 4.8, 2, 5, 14)
    for x, h in ((212, 0), (344, 1)):   # tendrils over the amber
        tube([(x - 8, 40, 14), (x + 5, 60, 24), (x - 5, 87, 27), (x + 6, 112, 24), (x - 6, 134, 14)], branch(), 3, [.8, 1, .8, 1, .7])
        leaf(x + 3, 64, -50 + 100 * h, 22, young(), 26)
    x, y = 72, 86
    plate(rough(lens(6, 138, y, 62, .8), .6, 12, 5), plank(along="y"), 6, 16, 6)
    ring(x, y, 24, 50, 4.4, gold(), 60)
    ball(x, y, 16, 46, enamel((.012, .09, .035)), .22)
    tree(x, y, 29, 29, gold())
    vine([(20, 134), (4, 100), (10, 54), (44, 20), (90, 16), (128, 40)], branch(), 6.5, 6, 2, 22)
    vine([(130, 66), (142, 100), (118, 140), (70, 152), (24, 136)], branch(), 6, 7, 2, 22)
    for a in ((18, 58, 150, 40), (10, 112, 200, 34), (92, 18, 60, 36), (128, 128, -30, 34), (478, 86, 20, 34), (300, 25, 60, 24), (420, 128, -50, 28)):
        spray(*a)


def score(side):
    W = 310
    g = lambda x: W - x if side else x
    f = lambda p: [(g(x), y) for x, y in p]
    keep = lambda u, v: abs(2 * v - 1) < .95 * math.sin(math.pi * min(1, max(0, u * .96 + .02))) ** .22
    sheet(min(g(46), g(276)), 76, max(g(46), g(276)), 125, parchment((.5, .5, .25), (.12, .14, .03)), lambda u, v: 3 + 2 * math.sin(u * 5), keep, 200, 50, 3)
    top = [(4, 42), (40, 14), (120, 5), (230, 5), (304, 18)]
    low = [(4, 46), (40, 78), (130, 85), (230, 84), (304, 74)]
    hole = [(46, 65), (60, 61), (150, 59.5), (270, 60), (284, 65), (270, 70), (150, 70.5), (60, 69)]
    plate([rough(f(top + low[::-1]), .8, 14, 3 + side), f(hole)], plank(), 5, 12, 4)
    tube([(x, y + (2.6 if y > 66 else -2.6 if y < 64 else 0), 18) for x, y in f(hole)], gold(), 2.4, closed=True, smooth=False)
    twist(f(top), branch(), 3.8, 1 + side, 4, 18)
    twist(f(low), branch(), 3.8, 3 + side, 4, 18)
    for x, y, a in ((14, 40, 160), (60, 82, 235), (230, 6, 60)):
        spray(g(x), y, 180 - a if side else a, 30)


def score_l(): score(0)
def score_r(): score(1)


def compass():
    for x0, x1, k in ((42, 164, 2), (496, 618, 5)):
        keep = lambda u, v: abs(2 * v - 1) < .95 * math.sin(math.pi * min(1, max(0, u * .96 + .02))) ** .25
        sheet(x0, 62, x1, 104, parchment((.5, .5, .25), (.12, .14, .03)), lambda u, v: 3, keep, 110, 44, 3)
    arch = lambda x, y: (x, y - 8 * (1 - ((x - 330) / 330) ** 2))
    up, down = [arch(x, 15) for x in range(24, 640, 22)], [arch(x, 71) for x in range(24, 640, 22)]
    hole = [(40, 40), (52, 24), (90, 20), (570, 20), (608, 24), (620, 40), (608, 54), (570, 58), (90, 58), (52, 54)]
    plate([rough(up + down[::-1], .6, 14, 2), hole], plank(), 4, 12, 4)
    tube([(x, y + (3 if y > 45 else -3 if y < 35 else 0), 16) for x, y in hole], gold(), 2.2, closed=True, smooth=False)
    twist(up, branch(), 4.2, 1, 4.5, 18)
    twist(down, branch(), 4.2, 2, 4.5, 18)
    for s in (-1, 1):
        x = 330 + 308 * s
        curl(x, 40, 23, math.pi / 2, 1.6, gold(), 4, 24, s)
        spray(x, 16, 90 + 40 * -s, 32); spray(x, 66, -90 + 40 * s, 28)
    leaf(330, -2, -90, 42, gold(), 26, .34, 3)


def strip():
    W = 2186
    plate(rect(-60, -20, W + 60, 60), wood(a=(.045, .026, .011), b=(.13, .075, .032)), 0, 6, 1)
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW", "N"]
    for i in range(25):
        x = W * i / 24
        if i % 3 == 0:
            main = i % 6 == 0
            text(names[i // 3], x, 18, 38 if main else 25, gold() if main else plain((.7, .66, .45), .6), depth=5, bevel=.9, z=5)
        else:
            leaf(x, 35, 90, 14, gold(), 7, .3, 1)


def flag():
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .7 + .285 * (1 - abs(2 * u - 1)) ** .8 + .012 * n(u * 14, 0) and .015 < u < .985
    fold = lambda u, v: (4 * math.sin(u * 13 + v * 1.5) + 2 * n(u * 5, v * 5)) * min(1, v * 2.5) + 5
    sheet(8, 9, 56, 94, cloth((.62, .6, .55), .35, .8), fold, tail, 70, 120, 3)
    vine([(0, 11), (20, 8), (44, 10), (64, 7)], wood(a=(.05, .03, .014), b=(.22, .13, .055)), 4, 3, .8, 14, .5)
    leaf(4, 9, 60, 14, young(), 18); leaf(58, 9, 40, 14, young(), 18)


def slot(on):
    x = 50
    ringed = wood(a=(.05, .03, .013), b=(.17, .1, .045), along="y") if not on else enamel((.012, .1, .04))
    plate(rough(oval(x, x, 40), .8, 9, 3 + on), ringed, 2, 9, 3)
    if on:
        ring(x, x, 12, 38, 2.6, gold(), 60)
    pts = oval(x, x, 42, k=26)
    twist(pts + pts[:2], gold() if on else branch(), 3.2, 1, 3.6, 13, .045)
    for a, s in ((215, 26), (35, 24), (300, 18)):
        spray(x + 42 * math.cos(math.radians(a)), x - 42 * math.sin(math.radians(a)), a, s, 2, 18)


def slot_off(): slot(0)
def slot_on(): slot(1)


def icon_sword(): weapon("elf", "E-W01", 50, 50, 116, 45, fat=1.8)
def icon_spear(): weapon("elf", "E-W02", 50, 50, 120, 45, fat=3.2)
def icon_bow():
    weapon("elf", "E-W03", 54, 46, 112, 45, fat=1.9)
    weapon("units", "X-W01", 50, 50, 92, 135, z=40, fat=1.8)
def icon_shield(): weapon("elf", "E-W07", 50, 50, 84, 90, fat=1.0, face=True)


def icon_pack():
    ball(50, 60, 26, 24, amber(), .8, (.9, 1.08))
    for a in (40, 90, 140):
        leaf(50, 42, a, 30, young() if a != 90 else green(), 30)
    tube([(50, 40, 28), (52, 24, 30), (46, 10, 30)], branch(), 3.4, [1, .8, .5])
    for s in (-1, 1):
        tube([(50, 84, 28), (50 + s * 22, 74, 34), (50 + s * 20, 48, 34), (50, 38, 32)], gold(), 1.8)
    ball(42, 50, 42, 4, plain((1, .95, .7), .1), .4, (.7, 1.4))


def banner():
    n = lambda a, b: noise.noise(Vector((a, b, 9)))
    keep = lambda u, v: .07 + .01 * n(u * 60, 0) < v < .93 + .01 * n(u * 60, 5) and abs(2 * u - 1) < .9 + .09 * (1 - abs(2 * v - 1)) ** .7
    side = lambda u: max(0, abs(2 * u - 1) - .62) / .38
    fold = lambda u, v: side(u) * (8 * math.sin(u * 80 + v) + 4 * n(u * 30, v * 4)) + 5 * n(u * 16 + v, v * 1.2) + 12
    sheet(6, 16, 994, 134, cloth((.62, .6, .55), .6, .7), fold, keep, 700, 90, 3)
    for y in (30, 120):
        tube([(130 + i * 12, y + (3 if i % 2 else -3), 19) for i in range(63)], gold(), 1.8)
    for x in (112, 888):
        twist([(x, 0), (x - 3, 50), (x + 3, 100), (x, 150)], branch(), 4, x, 4.5, 24)
        for y, a in ((8, 120), (8, 60), (142, -120), (142, -60)):
            leaf(x, y, a, 34, green() if a % 20 else young(), 28)


def sign():
    for x in (70, 350):
        vine([(x, -6), (x + 4, 14), (x, 36)], branch(), 3.4, x, 1, 10, .8)
    plate(rough(lens(2, 418, 76, 48, .32), 1, 15, 21), plank(b=(.24, .15, .065)), 2, 14, 5)
    twist([(6, 74), (60, 38), (210, 28), (360, 38), (414, 74)], branch(), 4.2, 1, 4.5, 18)
    twist([(6, 78), (60, 114), (210, 124), (360, 114), (414, 78)], branch(), 4.2, 2, 4.5, 18)
    for a in ((34, 52, 120, 34), (388, 52, 60, 34), (40, 108, 240, 30), (382, 106, -50, 32), (350, 36, 80, 24)):
        spray(*a)


def token(on):
    plate(rough(lens(3, 197, 30, 25, .22), .7, 12, 31), plank(b=(.32, .2, .085)) if on else plank(a=(.03, .017, .008), b=(.105, .062, .027)), 1, 10, 4)
    if on:
        tube([(x, y, 12) for x, y in lens(3, 197, 30, 25, .22)], gold(), 2.8, closed=True, smooth=False)
    else:
        twist([(4, 30), (14, 9), (100, 5), (186, 9), (196, 30)], branch(), 2.2, 1, 2.2, 11, .08)
        twist([(4, 30), (14, 51), (100, 55), (186, 51), (196, 30)], branch(), 2.2, 2, 2.2, 11, .08)
    leaf(16, 34, 130, 18, young(), 13); leaf(184, 28, -40, 18, green(), 13)


def token_off(): token(0)
def token_on(): token(1)


def panel():
    n = lambda a, b: noise.noise(Vector((a, b, 13)))
    keep = lambda u, v: min(u, 1 - u) * 560 > 3 + 3 * n(v * 14, 1) and min(v, 1 - v) * 560 > 3 + 3 * n(u * 14, 5)
    plate(rough(rect(16, 16, 584, 584, 26), 2, 22, 41), plank(a=(.03, .017, .007), b=(.1, .058, .024)), 0, 10, 4)
    sheet(20, 20, 580, 580, parchment((.6, .56, .3), (.14, .15, .035)), lambda u, v: 12 + 2.2 * n(u * 7, v * 7), keep, 260, 260, 2)
    for k, p in enumerate(([(14, 14), (300, 11), (586, 14)], [(586, 14), (589, 300), (586, 586)], [(586, 586), (300, 589), (14, 586)], [(14, 586), (11, 300), (14, 14)])):
        twist(p, branch(), 5.2, k, 5.5, 18)
    for cx, cy, a in ((16, 16, -45), (584, 16, -135), (16, 584, 45), (584, 584, 135)):
        sx, sy = (1 if cx < 300 else -1), (1 if cy < 300 else -1)
        curl(cx + sx * 26, cy + sy * 26, 20, math.atan2(-sy, -sx), 1.5, gold(), 3, 22, sx * sy)
        spray(cx, cy, a, 48, 3, 24); spray(cx + sx * 50, cy, a + 20 * sx, 30, 2, 22); spray(cx, cy + sy * 50, a, 30, 2, 22)


def frame(on):
    hole = rect(14, 14, 116, 136, 16)
    plate([rough(rect(4, 4, 126, 146, 20), .6, 12, 51), hole], plank(), 3, 10, 4)
    pts = rough(rect(8, 8, 122, 142, 18), 0, 9)
    twist(pts + pts[:2], gold() if on else branch(), 3, 1, 3, 15, .07)
    for x, y, a in ((12, 16, 135), (118, 134, -45)):
        spray(x, y, a, 26, 2, 18)


def frame_off(): frame(0)
def frame_on(): frame(1)


def crest():
    n = lambda a, b: noise.noise(Vector((a, b, 4)))
    tail = lambda u, v: v < .72 + .265 * (1 - abs(2 * u - 1)) ** .8 and .01 < u < .99
    fold = lambda u, v: (5 * math.sin(u * 13 + v * 1.5 + n(u * 2, v * 2) * 2) + 3 * n(u * 5, v * 5)) * min(1, v * 2.5) + 7
    sheet(20, 20, 130, 208, cloth(CLOTH, .5, .8), fold, tail, 120, 180, 3)
    for s in (-1, 1):
        tube([(75 + s * 50, 26, 18), (75 + s * 50, 100, 18), (75 + s * 46, 152, 18), (75, 192, 20)], gold(), 1.8)
    tree(75, 100, 32, 20, gold())
    vine([(2, 20), (50, 15), (100, 20), (148, 14)], branch(), 6.5, 2, 1.2, 18, .5)
    spray(8, 18, 120, 30, 2); spray(142, 16, 50, 30, 3)


def trough():
    plate([rough(lens(2, 298, 18, 13, .16), .5, 12, 61), rect(14, 13, 286, 23, 4)], branch(), 3, 10, 3.5)
    tube([(x, y, 13) for x, y in rect(13, 12, 287, 24, 4)], gold(), 1.6, closed=True, smooth=False)
    leaf(10, 18, 140, 14, young(), 14); leaf(290, 18, -40, 14, young(), 14)


def knob():
    ball(24, 24, 9, 15, amber(), .85)
    ring(24, 24, 9, 17, 3.2, gold(), 40)
    for a in (45, 135, 225, 315):
        leaf(24 + 13 * math.cos(math.radians(a)), 24 - 13 * math.sin(math.radians(a)), a, 11, gold(), 12, .5, 1)
    ball(19, 18, 21, 2.6, plain((1, .95, .7), .1), .5)


def seal():
    wax = plain((.02, .12, .03), .32)
    n = lambda a: 1 + .1 * noise.noise(Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, 2)))
    plate([(32 + 27 * n(a) * math.cos(a), 32 + 27 * n(a) * math.sin(a)) for a in [i * math.tau / 40 for i in range(40)]], wax, 0, 10, 4.5)
    tree(32, 33, 13, 11, wax, 2.2)


def title():
    for m, d, b, z in ((branch(), 12, 6, 0), (gold(), 15, 1.8, 7)):
        text("NEON", 480, 72, 160, m, depth=d, bevel=b, z=z)
        text("KNIGHTS", 480, 198, 186, m, depth=d, bevel=b, z=z)
    for s in (-1, 1):
        vine([(480 + s * 262, 74), (480 + s * 340, 60), (480 + s * 460, 76)], branch(), 6, 5 + s, 2, 12)
        for k in range(4):
            spray(480 + s * (290 + k * 46), 68, 90 - s * 40 + (k % 2) * 180, 32, 2)


HUD = {"vitals": (vitals, 490, 170), "score_l": (score_l, 310, 130), "score_r": (score_r, 310, 130), "compass": (compass, 660, 110),
    "strip": (strip, 2186, 38, .7), "flag": (flag, 64, 96, 1.2), "slot": (slot_off, 100, 100), "slot_on": (slot_on, 100, 100),
    "icon_sword": (icon_sword, 100, 100), "icon_spear": (icon_spear, 100, 100), "icon_bow": (icon_bow, 100, 100), "icon_shield": (icon_shield, 100, 100),
    "icon_pack": (icon_pack, 100, 100, .6), "banner": (banner, 1000, 150, .75)}
MENU = {"sign": (sign, 420, 140, .8), "token": (token_off, 200, 60, .85), "token_on": (token_on, 200, 60, .85), "panel": (panel, 600, 600, .8),
    "frame": (frame_off, 130, 150), "frame_on": (frame_on, 130, 150), "crest": (crest, 150, 215), "trough": (trough, 300, 36), "knob": (knob, 48, 48),
    "seal": (seal, 64, 64), "title": (title, 960, 280, .8)}

if __name__ == "__main__":
    run({**HUD, **MENU})
