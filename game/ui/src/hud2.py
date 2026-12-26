"""Battle display, second version: one connected head piece, a slim health plate and a map frame for each people, plus calmer slots for the dead.
Run: blender -b -P hud2.py -- <race> <scale> <out dir> [piece ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
i = sys.argv.index("--")
RACE = sys.argv.pop(i + 1)
from lib import *
import human, elf, necropolis as dead

# Openings, the same for all (see hud.gd): bars of the scores, compass window, health, map.
TOP = (1040, 104)
BAR = (20, 50, 224, 61)
WINDOW = (262, 16, 778, 52)
VITALS = (410, 118)
HEALTH = (108, 46, 392, 80)
MAP = 288


def flip(p): return [(1040 - x, y) for x, y in p][::-1]
def frame_line(x0, y0, x1, y1, m, r, z, cut=2): return tube([(x, y, z) for x, y in rect(x0, y0, x1, y1, cut)], m, r, closed=True, smooth=False)


# ---------- Human: oak boards in forged iron, brass only where the eye should go ----------
def h_top():
    for f in (lambda p: p, flip):
        plate([rough(f([(4, 10), (244, 10), (244, 94), (14, 94), (4, 84)]), .8, 18, 2), f(rect(*BAR))], human.oak(b=(.17, .085, .038)), 2, 12, 3)
        plate([f([(0, 6), (250, 6), (250, 98), (12, 98), (0, 86)]), f([(8, 14), (242, 14), (242, 90), (16, 90), (8, 82)])], human.iron(), 6, 13, 3)
        plate([f(rect(14, 44, 230, 67, 3)), f(rect(*BAR))], human.iron(), 8, 9, 2.4)
        for x, y in ((6, 12), (244, 92), (6, 80)):
            rivet(*f([(x + 1, y)])[0], 19, 3.6, human.steel())
    plate([rough([(246, 2), (794, 2), (794, 62), (770, 70), (270, 70), (246, 62)], .6, 16, 2), rect(*WINDOW)], human.iron(), 9, 15, 4)
    frame_line(259, 13, 781, 55, human.brass(), 2.6, 24)
    for x in (254, 786):
        plate(oval(x, 35, 15), human.iron(), 14, 14, 4); ring(x, 35, 28, 10, 2.4, human.brass()); ball(x, 35, 26, 7, human.steel(), .7)
    for x in (330, 420, 620, 710):
        rivet(x, 63, 23, 3.4, human.steel())
    plate([(520, 34), (511, 16), (516, 10), (515, 0), (525, 0), (524, 10), (529, 16)], human.brass(), 28, 8, 3)


def h_vitals():
    plate([rough([(52, 20), (398, 20), (406, 28), (406, 88), (398, 96), (52, 96)], .9, 18, 1), rect(*HEALTH)], human.oak(b=(.17, .085, .038)), 0, 12, 3)
    plate([rect(100, 39, 402, 88, 6), rect(*HEALTH)], human.iron(), 6, 13, 3.4)
    frame_line(105, 43, 395, 83, human.brass(), 1.8, 19)
    for x, y in ((398, 44), (398, 83), (106, 91.5), (300, 91.5)):
        rivet(x, y, 17, 3, human.steel())
    x, y = 54, 56
    plate(rough(human.heater(x, y, 47), .7, 12, 5), human.iron(), 8, 18, 5)
    plate(human.heater(x, y, 40), human.steel(), 21, 8, 2.2)
    plate(human.heater(x, y, 36), human.enamel(human.BLUE), 26, 5, 1)
    plate([(x, y - 39.6)] + [p for p in human.heater(x, y, 35) if p[0] > x + .5], enamel((.6, .58, .52)), 26.8, 5, 1)
    human.lion_cross(x, y + 1, 28, 31, human.brass())
    for px, py in ((x - 42, y - 42), (x + 42, y - 42), (x, y + 57)):
        rivet(px, py, 26, 3.6, human.steel())


def h_map():
    M = MAP
    plate([rough(rect(3, 3, M - 3, M - 3, 5), .6, 16, 3), rect(14, 14, M - 14, M - 14)], human.iron(), 2, 14, 3.6)
    frame_line(13, 13, M - 13, M - 13, human.brass(), 1.8, 15)
    for x in (20, M - 20):
        for y in (20, M - 20):
            s, t = (1 if x < 100 else -1), (1 if y < 100 else -1)
            plate([(x - s * 19, y - t * 19), (x + s * 22, y - t * 19), (x + s * 16, y - t * 7), (x - s * 7, y - t * 7), (x - s * 7, y + t * 16), (x - s * 19, y + t * 22)], human.steel(), 14, 6, 2)
            rivet(x - s * 12, y - t * 12, 21, 3.6, human.brass())


# ---------- Elf: one grown board, gold wire round every opening, leaves only at the joints ----------
E_WOOD = lambda: elf.plank(a=(.04, .023, .01), b=(.13, .078, .033))


def e_top():
    side = [(4, 50), (20, 20), (70, 9), (180, 8), (250, 12), (250, 94), (180, 97), (70, 94), (20, 82)]
    for f in (lambda p: p, flip):
        plate([rough(f(side), .6, 14, 3), f(rect(*BAR, 4))], E_WOOD(), 2, 12, 4)
        tube([(x, y, 13) for x, y in f(rect(17, 47, 227, 64, 6))], elf.gold(), 1.7, closed=True, smooth=False)
        vine(f([(8, 50), (22, 20), (70, 8), (180, 7), (248, 12)]), elf.branch(), 4.2, 1, .8, 15)
        vine(f([(8, 52), (22, 84), (70, 96), (180, 98), (248, 92)]), elf.branch(), 4.2, 2, .8, 15)
    plate([rough([(246, 12), (300, 4), (740, 4), (794, 12), (794, 60), (740, 69), (300, 69), (246, 60)], .5, 14, 2), rect(*WINDOW, 8)], E_WOOD(), 6, 14, 4)
    frame_line(259, 13, 781, 55, elf.gold(), 2.2, 21, 9)
    vine([(246, 10), (300, 3), (520, 1), (740, 3), (794, 10)], elf.branch(), 4, 4, .8, 21)
    vine([(246, 62), (300, 70), (520, 71), (740, 70), (794, 62)], elf.branch(), 4, 5, .8, 21)
    for s in (-1, 1):
        x = 520 + 268 * s
        curl(x, 34, 15, math.pi / 2, 1.5, elf.gold(), 3, 26, s)
        elf.spray(x, 10, 90 - 30 * s, 24, 2, 24); elf.spray(x, 62, -90 + 30 * s, 22, 2, 24)
    leaf(520, -2, -90, 34, elf.gold(), 28, .34, 3)


def e_vitals():
    body = [(54, 22), (120, 16), (300, 17), (376, 26), (406, 62), (376, 92), (300, 100), (120, 101), (54, 96)]
    plate([rough(body, .6, 14, 1), rect(*HEALTH, 9)], E_WOOD(), 0, 12, 4)
    frame_line(105, 43, 395, 83, elf.gold(), 2.2, 14, 10)
    vine([(90, 18), (180, 14), (300, 15), (380, 27), (406, 60)], elf.branch(), 4, 1, .8, 14)
    vine([(90, 100), (180, 103), (300, 102), (380, 92), (406, 64)], elf.branch(), 4, 2, .8, 14)
    x, y = 54, 58
    plate(rough(oval(x, y, 46), .6, 12, 5), elf.plank(along="y"), 6, 14, 5)
    ring(x, y, 21, 39, 3.6, elf.gold(), 60)
    ball(x, y, 13, 36, enamel((.012, .09, .035)), .22)
    elf.tree(x, y, 23, 24, elf.gold(), 2.8)
    vine([(20, 100), (6, 70), (10, 34), (36, 12), (74, 12), (96, 30)], elf.branch(), 5, 6, 1.2, 20)
    elf.spray(12, 30, 130, 26, 2, 24); elf.spray(94, 94, -35, 26, 2, 24); elf.spray(400, 58, 10, 24, 2, 18)


def e_map():
    M = MAP
    plate([rough(rect(4, 4, M - 4, M - 4, 14), .6, 14, 3), rect(14, 14, M - 14, M - 14, 6)], E_WOOD(), 2, 11, 4)
    frame_line(13, 13, M - 13, M - 13, elf.gold(), 1.7, 13, 6)
    for a, b in (((14, 6), (M - 14, 6)), ((M - 6, 14), (M - 6, M - 14)), ((M - 14, M - 6), (14, M - 6)), ((6, M - 14), (6, 14))):
        vine([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b], elf.branch(), 4.4, a[0], .8, 14, .8)
    for x, y, a in ((9, 9, 135), (M - 9, 9, 45), (9, M - 9, 225), (M - 9, M - 9, -45)):
        elf.spray(x, y, a, 24, 3, 20)


# ---------- Necropolis: polished black tomb stone, thin inlays of bone, green only as light ----------
SLAB = lambda: stone(a=(.012, .012, .016), b=(.05, .05, .062))
BONE = lambda: bone(color=(.55, .46, .31))
GREEN = lambda: plain((.05, .9, .4), .4, 0, .55)


def claw(points, r=5.0):
    tube(points, dead.pale(), r, [1.25, 1, .7, .12] if len(points) == 4 else [1.2, .8, .12])


def d_top():
    for k, f in enumerate((lambda p: p, flip)):
        plate([rough(f([(10, 14), (24, 6), (248, 6), (248, 97), (30, 97), (10, 84)]), .6, 18, 2 + k), f(rect(*BAR))], SLAB(), 2, 13, 5)
        tube([(x, y, 14.5) for x, y in f([(18, 18), (28, 12), (240, 12), (240, 91), (34, 91), (18, 80)])], BONE(), 1.3, closed=True, smooth=False)
        tube([(x, y, 14.5) for x, y in f(rect(17, 47, 227, 64, 2))], BONE(), 1.8, closed=True, smooth=False)
        g = 16 if k == 0 else 1024
        s = -1 if k == 0 else 1
        claw([(g, 10, 16), (g + s * 10, 20, 20), (g + s * 12, 44, 20), (g + s * 6, 62, 17)], 5.5)
        claw([(g - s * 4, 95, 15), (g + s * 8, 92, 18), (g + s * 11, 78, 17)], 4)
    plate([rough([(246, 6), (262, 1), (778, 1), (794, 6), (794, 62), (770, 69), (270, 69), (246, 62)], .6, 16, 5), rect(*WINDOW)], SLAB(), 8, 15, 5)
    frame_line(259, 13, 781, 55, BONE(), 2.4, 23)
    for s in (-1, 1):
        x = 520 + 272 * s
        claw([(x - s * 8, 6, 24), (x + s * 7, 12, 29), (x + s * 7, 32, 29), (x - s * 4, 46, 26)], 5)
        claw([(x - s * 10, 68, 24), (x + s * 5, 65, 28), (x + s * 7, 52, 26)], 4)
    claw([(520, -4, 30), (520, 8, 33), (520, 22, 32), (520, 38, 28)], 6)


def d_vitals():
    plate([rough([(50, 20), (386, 18), (404, 30), (404, 86), (388, 99), (50, 99)], .6, 18, 3), rect(*HEALTH)], SLAB(), 0, 13, 5)
    frame_line(104, 42, 396, 84, BONE(), 2.6, 15)
    tube([(100, 24, 12.5), (382, 23, 12.5), (398, 34, 12.5), (398, 83, 12.5), (384, 94, 12.5), (100, 94, 12.5)], BONE(), 1.2, smooth=False)
    claw([(384, 16, 14), (402, 22, 20), (405, 46, 20), (398, 62, 17)], 5)
    claw([(378, 101, 14), (396, 98, 18), (404, 82, 17)], 4.4)
    x, y = 54, 60
    for s in (-1, 1):
        tube([(x + s * 22, 36, 20), (x + s * 40, 26, 24), (x + s * 42, 12, 26), (x + s * 34, 4, 24)], stone(b=(.12, .105, .095)), 6.5, [1.3, 1, .6, .1])
    plate(rough(oval(x, y, 46), .9, 13, 5), SLAB(), 5, 14, 5)
    ring(x, y, 17, 41, 2, BONE(), 60)
    skull(x, y - 3, 35, dead.pale(), 14, dead.SOUL)


def d_map():
    M = MAP
    plate([rough(rect(3, 3, M - 3, M - 3, 8), .7, 18, 3), rect(14, 14, M - 14, M - 14)], SLAB(), 2, 13, 4.5)
    frame_line(13.5, 13.5, M - 13.5, M - 13.5, BONE(), 1.7, 14)
    for x in (12, M - 12):
        for y in (12, M - 12):
            s, t = (1 if x < 100 else -1), (1 if y < 100 else -1)
            claw([(x - s * 5, y + t * 34, 14), (x - s * 6, y + t * 12, 19), (x, y - t * 4, 20), (x + s * 20, y - t * 5, 15)], 5)


def d_slot(on):
    x = 50
    plate(rough(oval(x, x, 42), .7, 9, 3), stone(a=(.01, .03, .02), b=(.035, .095, .06)) if on else SLAB(), 2, 9, 4)
    ring(x, x, 11, 43, 3.6, dead.pale() if on else BONE(), 60)
    for i in range(6):
        a = i * math.tau / 6 + math.pi / 6
        c, s = math.cos(a), math.sin(a)
        tube([(x + 45 * c, x + 45 * s, 10), (x + 41 * c, x + 41 * s, 16), (x + 33 * c, x + 33 * s, 13)], dead.pale(), 4, [1.2, .9, .1])
    if on:
        ring(x, x, 11, 38, .9, GREEN(), 60)


SETS = {"human": (h_top, h_vitals, h_map), "elf": (e_top, e_vitals, e_map), "necropolis": (d_top, d_vitals, d_map)}
top, vitals, frame = SETS[RACE]
PIECES = {"top": (top, *TOP), "vitals": (vitals, *VITALS), "map": (frame, MAP, MAP)}
if RACE == "necropolis":
    PIECES.update({"slot": (lambda: d_slot(0), 100, 100), "slot_on": (lambda: d_slot(1), 100, 100)})
run(PIECES)
