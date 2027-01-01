"""Banners of the commanders: the cloth of each people with his arms on it, in the materials of its skin.
Run: blender -b -P commanders.py -- <scale> <out dir> [human_malachar | human_malachar_mark ...]; `_mark` is the arms alone, for cloth in the battle.
scripts/commander_banners.sh makes all of them. Arms are about (75, 98), 100 pixels wide, as on the crest of the people."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human, elf, necropolis
from lib import *

X, Y = 75, 98
iron = lambda: metal(dark=(.035, .036, .042), light=(.3, .3, .33), rust=.3)
MAIN = {"human": human.brass, "elf": elf.gold, "necropolis": necropolis.worn}
SECOND = {"human": human.steel, "elf": lambda: wood(a=(.06, .035, .016), b=(.24, .15, .07), worn=(.46, .34, .18)), "necropolis": iron}
hollow = lambda: plain((.006, .004, .004), .95)


def at(points, r=46.0, x=X, y=Y):
    return [(x + px * r, y + py * r) for px, py in points]


def flip(points):
    return [(-x, y) for x, y in points]


def spike(x0, y0, x1, y1, w, m, z=12, thick=6):
    """A blade or ray that runs out to a point."""
    d = math.dist((x0, y0), (x1, y1)); nx, ny = -(y1 - y0) / d * w, (x1 - x0) / d * w
    mx, my = x0 + (x1 - x0) * .3, y0 + (y1 - y0) * .3
    plate([(x0 - nx * .6, y0 - ny * .6), (mx - nx, my - ny), (x1, y1), (mx + nx, my + ny), (x0 + nx * .6, y0 + ny * .6)], m, z, thick, min(w * .45, 2))


def dagger(x0, y0, x1, y1, blade, hilt, z=10):
    """From the pommel to the point."""
    p = lambda t, s=0: (x0 + (x1 - x0) * t - (y1 - y0) * s, y0 + (y1 - y0) * t + (x1 - x0) * s)
    plate([p(.24, .032), p(.9, .026), p(1), p(.9, -.026), p(.24, -.032)], blade, z, 5, 1.6)
    tube([(*p(.05), z + 4), (*p(.24), z + 4)], hilt, 2.6); tube([(*p(.24, .1), z + 4), (*p(.24, -.1), z + 4)], hilt, 2.4)
    ball(*p(.02), z + 4, 4, hilt)


# --- Malachar the Deceiver: one mask, two faces

def mask(race):
    main, other = MAIN[race](), SECOND[race]()
    for s in (-1, 1):
        a = at([(s * .78, .92), (-s * .98, -.95)])
        if race == "elf":
            tube([(X + s * 14, Y - 30, 10), (X + s * 26, Y - 46, 12), (X + s * 24, Y - 62, 13)], main, 3, [1, .8, .2])
            tube([(X + s * 24, Y - 42, 12), (X + s * 42, Y - 48, 13), (X + s * 48, Y - 62, 13)], main, 2.6, [1, .8, .2])
            tube([(X + s * 38, Y - 47, 12), (X + s * 52, Y - 45, 12)], main, 2, [1, .2])
        else:
            dagger(*a[0], *a[1], human.steel() if race == "human" else iron(), main, 9)
    face = [(-.03, -.9), (-.42, -.86), (-.68, -.6), (-.72, -.1), (-.6, .38), (-.34, .78), (-.03, 1.0)]
    eye = [(-.58, -.2), (-.34, -.2), (-.16, -.02), (-.34, .06), (-.52, -.02)]
    smile = [(-.07, .5), (-.28, .44), (-.46, .24), (-.38, .5), (-.22, .62), (-.07, .65)]
    grim = [(-.07, .46), (-.24, .5), (-.42, .7), (-.28, .67), (-.16, .62), (-.07, .6)]
    plate(at([(-.66, -.7), (.66, -.7), (.6, .4), (0, .92), (-.6, .4)]), hollow(), 9, 4, .5)
    for half, m, mouth in ((lambda p: p, main, smile), (flip, other, grim)):
        plate(at(half(face)), m, 14, 11, 3.2)
        for hole in (eye, mouth): plate(at(half(hole)), hollow(), 19, 6.6, .4)
        plate(at(half([(-.06, -.34), (-.34, -.42), (-.66, -.3), (-.64, -.42), (-.34, -.56), (-.06, -.46)])), m, 22, 6, 2)   # brow
        plate(at(half([(-.02, -.4), (-.09, -.3), (-.17, .24), (-.1, .34), (-.02, .36)])), m, 21, 9, 2.4)   # nose
    if race == "necropolis":
        for s in (-1, 1):
            ball(X + s * .35 * 46, Y - .07 * 46, 25.5, 2.6, plain(necropolis.SOUL, .4, 0, 3), .6)
        for k in range(4):  # teeth of the smiling half
            plate(rect(X - 7 - k * 4.2, Y + 24 - k * 1.9, X - 4 - k * 4.2, Y + 30 - k * 2.2, .6), main, 22, 5, .8)
    elif race == "human":
        plate(at([(-.66, -.72), (-.72, -1.08), (-.4, -.9), (0, -1.2), (.4, -.9), (.72, -1.08), (.66, -.72), (0, -.86)]), main, 20, 7, 2)
    else:
        for s in (-1, 1):
            for k, (px, py, a_, l) in enumerate([(.1, -.84, 72, 18), (.38, -.78, 48, 17), (.62, -.56, 22, 15)]):
                leaf(X + s * px * 46, Y + py * 46, a_ if s > 0 else 180 - a_, l, elf.young() if s < 0 else elf.green(), 22)


# --- Ozymar the All-Seeing

def eye(race):
    main = MAIN[race]()
    n = 16
    for i in range(n):
        a = math.tau * i / n; c, s = math.cos(a), math.sin(a); far = 54 if i % 4 == 0 else 46 if i % 2 == 0 else 39
        x0, y0, x1, y1 = X + c * (44 if abs(c) > .99 else 37), Y + s * (4 if abs(c) > .99 else 25.5), X + c * far, Y + s * far
        if math.dist((X, Y), (x1, y1)) < math.dist((X, Y), (x0, y0)) + 5: x1, y1 = x0 + c * 9, y0 + s * 9
        if race == "necropolis":
            if i % 2 == 0: long_bone(x0, y0, x1 - c * 3, y1 - s * 3, 2.6, main, 18)
        elif race == "elf":
            if abs(c) < .99: tube([(x0, y0, 12), ((x0 + x1) / 2 + s * 3, (y0 + y1) / 2 - c * 3, 13), (x1, y1, 12)], main, 2, [1.1, .8, .25])
            if i in (10, 12, 14): leaf(x1 - c * 6, y1 - s * 6, -math.degrees(a), 15, elf.young(), 14)
        else:
            spike(x0, y0, x1, y1, 3.4 if i % 2 == 0 else 2.4, main, 9, 7)
    lid = [(X + 44 * t, Y - 25 * (1 - abs(t) ** 1.7)) for t in [k / 14 - 1 for k in range(29)]]
    low = [(x, 2 * Y - y) for x, y in lid]
    plate(lid + low[::-1][1:-1], hollow() if race == "necropolis" else {"human": human.steel, "elf": SECOND["elf"]}[race](), 11, 5, 1)
    for line, w in ((lid, 4.2), (low, 3.2)):
        tube([(x, y, 18) for x, y in line], main, w, [.45 + .55 * math.sin(math.pi * k / 28) for k in range(29)])
    if race == "human":
        ball(X, Y, 15, 16, enamel((.015, .09, .4)), .55); ring(X, Y, 20, 16, 2, main, 40); ball(X, Y, 21, 6.5, hollow(), .5)
    elif race == "elf":
        ball(X, Y, 15, 16, plain((.34, .075, .004), .15, 0, .12), .6); ring(X, Y, 20, 16, 1.6, main, 40); ball(X, Y, 22, 11, hollow(), .5, (.3, 1))
    else:
        ball(X, Y, 15, 15, plain((.012, .26, .1), .3, 0, .8), .6); ring(X, Y, 19, 16, 2.2, iron(), 40); ball(X, Y, 22, 11, hollow(), .4, (.26, 1))


# --- Kragmar the Iron Fist

def fist(race):
    main, other = MAIN[race](), SECOND[race]()
    f = lambda pts: at(pts, 44, X + 1, Y + 2)
    if race == "necropolis":
        for s in (-1, 1): long_bone(X + s * 7, Y + 24, X + s * 7.5, Y + 56, 4.6, main, 12)
        plate(f([(-.62, .0), (.62, .0), (.56, .5), (.3, .66), (-.3, .66), (-.58, .5)]), iron(), 9, 8, 3)
        for k in range(4):
            x = X - 23 + k * 15.5; y = Y - 22 + (4 if k in (0, 3) else 0)
            long_bone(x, y, x + (X - x) * .12, Y + 22, 4.6, main, 17)          # back of the hand
            ball(x, y - 3, 24, 7.6, main, .9); long_bone(x, y + 2, x, y + 22, 4.4, main, 27)  # knuckle and the bent finger
        long_bone(X - 30, Y + 20, X - 2, Y + 12, 5, main, 34); long_bone(X - 2, Y + 12, X + 14, Y + 18, 4.4, main, 35)
        for q in (36, 44): tube([(X - 15, Y + q, 17), (X, Y + q + 2, 22), (X + 15, Y + q, 17)], iron(), 2.6)
        return
    armour, trim = (other, main) if race == "human" else (other, main)
    plate(f([(-.5, .5), (.5, .5), (.74, 1.2), (.4, 1.3), (-.4, 1.3), (-.74, 1.2)]), armour, 10, 12, 4)    # cuff
    for y, w in ((.62, .56), (1.12, .74)):
        tube([(X + 1 - w * 44, Y + 2 + y * 44, 21), (X + 1, Y + 5 + y * 44, 24), (X + 1 + w * 44, Y + 2 + y * 44, 21)], trim, 2.6)
    plate(f([(-.7, -.2), (.7, -.2), (.66, .42), (.44, .62), (-.44, .62), (-.66, .42)]), armour, 12, 14, 5)  # palm
    for k in range(4):
        x0 = -.76 + k * .385; y0 = -.86 + (.1 if k in (0, 3) else 0) + (.06 if k == 3 else 0)
        plate(f(rect(x0, y0, x0 + .36, -.18, .09)), armour, 20, 15, 5)                                       # upper joint
        plate(f(rect(x0 + .015, -.2, x0 + .345, .24, .08)), armour, 17, 13, 4.4)                              # finger tips, drawn in
        if race == "human":
            plate(f([(x0 + .18, y0 + .06), (x0 + .3, y0 + .24), (x0 + .18, y0 + .42), (x0 + .06, y0 + .24)]), trim, 33, 6, 2)
        else:
            tube([(X + 1 + (x0 + .04) * 44, Y + 2 + (y0 + .36) * 44, 33), (X + 1 + (x0 + .18) * 44, Y + 2 + (y0 + .4) * 44, 36), (X + 1 + (x0 + .32) * 44, Y + 2 + (y0 + .36) * 44, 33)], trim, 1.8)
    plate(f([(-.92, .16), (-.78, -.06), (-.5, -.04), (-.1, .1), (.2, .12), (.32, .26), (.22, .42), (-.14, .44), (-.6, .44), (-.86, .34)]), armour, 29, 14, 5.5)   # thumb across
    if race == "elf":
        vine([(X - 24, Y + 56), (X + 22, Y + 46), (X + 30, Y + 30), (X - 10, Y + 24), (X - 36, Y + 6), (X - 30, Y - 22)], trim, 2.2, 3, 1, 42, .4)
        for x, y, a in [(X - 32, Y - 26, 110), (X + 30, Y + 32, 10), (X - 40, Y + 6, 170), (X + 20, Y + 50, -40), (X - 22, Y + 56, 200), (X + 2, Y + 24, 70)]:
            leaf(x, y, a, 16, elf.young(), 42)
    else:
        tube([(X - 12, Y + 13, 45), (X + 6, Y + 15, 45)], trim, 2)


# --- Thalassar the Endless Tide

def wave(x, y, r, m, w, z):
    """Runs up from the left and rolls over to the right, into itself."""
    pts = [(x - 2.5 * r, y + 1.05 * r, z), (x - 1.7 * r, y + .75 * r, z), (x - 1.15 * r, y + .2 * r, z)]
    k = 26
    for i in range(k + 1):
        a = math.pi + math.tau * 1.25 * i / k; q = r * (1 - .72 * i / k)
        pts.append((x + q * math.cos(a), y + q * math.sin(a), z))
    tube(pts, m, w, [.35, .8, 1] + [1 - .6 * i / k for i in range(k + 1)])


def tide(race):
    main = MAIN[race]()
    if race == "human":
        tube([(X, Y - 26, 15), (X, Y + 56, 15)], main, 3.2)
        plate([(X - 27, Y - 26), (X - 27, Y - 20), (X - 20, Y - 12), (X + 20, Y - 12), (X + 27, Y - 20), (X + 27, Y - 26), (X + 20, Y - 26), (X + 17, Y - 19), (X - 17, Y - 19), (X - 20, Y - 26)], main, 12, 8, 2)
        for x, top in ((X - 23.5, Y - 48), (X, Y - 58), (X + 23.5, Y - 48)):
            tube([(x, Y - 18, 16), (x, top + 12, 16)], main, 2.8)
            plate([(x, top), (x + 8, top + 17), (x + 2.6, top + 14), (x - 2.6, top + 14), (x - 8, top + 17)], main, 13, 8, 2)
        ball(X, Y - 15, 19, 5, main)
    elif race == "elf":
        tube([(X, Y - 20, 15), (X, Y + 56, 15)], main, 3)
        tube([(X, Y - 14, 15), (X + 1, Y - 36, 16), (X, Y - 58, 15)], main, 2.9, [1, .9, .2])
        for s in (-1, 1):
            tube([(X, Y - 10, 15), (X + s * 18, Y - 18, 17), (X + s * 29, Y - 34, 16), (X + s * 24, Y - 54, 15)], main, 2.9, [1, 1, .8, .2])
            tube([(X + s * 24, Y - 25, 16), (X + s * 38, Y - 32, 16), (X + s * 43, Y - 44, 15)], main, 2.2, [1, .8, .2])
            tube([(X + s * 14, Y - 17, 16), (X + s * 15, Y - 32, 16), (X + s * 11, Y - 42, 15)], main, 2, [1, .8, .2])
            leaf(X + s * 3, Y - 8, 20 if s > 0 else 160, 15, elf.young(), 18)
    else:
        spine([(X, Y - 14), (X, Y + 54)], main, 6.5, 14)
        for s in (-1, 1):
            tube([(X, Y - 14, 16), (X + s * 20, Y - 18, 18), (X + s * 28, Y - 34, 17), (X + s * 21, Y - 56, 15)], main, 4, [1.1, 1, .8, .15])
        tube([(X, Y - 12, 17), (X, Y - 36, 18), (X, Y - 62, 15)], main, 4, [1.1, .9, .15])
        skull(X, Y - 15, 9, main, 18)
    water = {"human": human.steel, "elf": elf.gold, "necropolis": lambda: plain((.012, .3, .12), .35, 0, .5)}[race]()
    for x, y, r, z in ((X - 20, Y + 13, 11, 22), (X + 22, Y + 13, 11, 22), (X + 1, Y + 28, 11, 28)):
        wave(x, y, r, water, 3.1, z)
    for y, half in ((42, 36), (50, 25)):
        tube([(X - half + 2 * half * i / 24, Y + y + 2.4 * math.sin(i / 24 * math.tau * 3), 24) for i in range(25)], water, 2.5, [.25 + .75 * math.sin(math.pi * i / 24) for i in range(25)])


def second(race, y):
    """Two strokes for the second, better one of the same name."""
    m = MAIN[race]()
    for s in (-1, 1):
        if race == "necropolis": long_bone(X + s * 6, y - 8, X + s * 6, y + 8, 2.8, m, 16)
        elif race == "elf": tube([(X + s * 5, y - 10, 15), (X + s * 6.5, y, 17), (X + s * 5, y + 10, 15)], m, 2.6, [.4, 1, .4])
        else: plate(rect(X + s * 6 - 3, y - 7, X + s * 6 + 3, y + 7, 1), m, 12, 8, 1.8)
    if race == "human":
        for q in (-8, 8): plate(rect(X - 13, y + q - 2, X + 13, y + q + 2, .5), m, 13, 8, 1.4)


ARMS = {"malachar": mask, "ozymar": eye, "kragmar": fist, "thalassar": tide, "thalassar2": tide}


def banner(race, face):
    {"human": human, "elf": elf, "necropolis": necropolis}[race].hang(); ARMS[face](race)
    if face.endswith("2"): second(race, 172 if race != "human" else 159)


def mark(race, face):
    ARMS[face](race)
    if face.endswith("2"): second(race, 168)


PIECES = {}
for r_ in MAIN:
    for f_ in ARMS:
        PIECES[f"{r_}_{f_}"] = (lambda r=r_, f=f_: banner(r, f), 150, 215)
        PIECES[f"{r_}_{f_}_mark"] = (lambda r=r_, f=f_: mark(r, f), 150, 215)

if __name__ == "__main__":
    run(PIECES)
