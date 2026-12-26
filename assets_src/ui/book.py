"""The open spellbook of each people. scripts/turn.sh tools/blender/blender -b -P assets_src/ui/book.py -- 2 <out dir>   makes book_<people>.png -> art/skins/<people>/book.png"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
W, H = 520, 270
def page(m, s):
    """Pages bulge beside the spine; s: -1 left, 1 right."""
    x0, x1 = (W / 2 - 236, W / 2 - 2) if s < 0 else (W / 2 + 2, W / 2 + 236)
    for k in range(3):
        d = k * 3.2
        sheet(x0 - (d if s < 0 else 0), 18 + d, x1 + (0 if s < 0 else d), 246 + d, m, lambda u, v: 9 - k * 3 + 13 * math.sin(math.pi * min(1, (1 - u if s < 0 else u) * 1.0 + .10)) ** .7 + .5 * math.sin(v * 9 + u * 5), nx=50, ny=24, z=10 - k)
def book(cover, trim, paper, corner):
    plate(rect(8, 10, W - 8, H - 4, 10), cover, 0, 9, 3); frame = rect(14, 16, W - 14, H - 10, 8)
    tube([(*p, 10) for p in frame], trim, 1.6, closed=True)
    page(paper, -1); page(paper, 1)
    tube([(W / 2, 14, 13), (W / 2, H / 2, 11), (W / 2, H - 8, 13)], cover, 3.5)
    for x, a in ((14, 1), (W - 14, -1)):
        for y, b in ((16, 1), (H - 10, -1)): corner(x, y, a, b)
def human():
    m = metal(dark=(.10, .05, .012), light=(.72, .46, .16), dirt=(.03, .015, .004), rust=.1)
    def c(x, y, a, b): plate([(x - 7 * a, y - 7 * b), (x + 34 * a, y - 7 * b), (x + 20 * a, y + 8 * b), (x + 8 * a, y + 20 * b), (x - 7 * a, y + 34 * b)], m, 9, 9, 2.5); rivet(x + 4 * a, y + 4 * b, 18, 5, m)
    book(plain(color=(.16, .028, .018), rough=.55), m, parchment(), c)
    plate(rect(W / 2 + 6, 196, W / 2 + 22, H + 0, 0), cloth(color=(.35, .02, .02)), 26, 2, .8)
def elf():
    m = metal(dark=(.12, .07, .015), light=(.80, .60, .24), dirt=(.03, .02, .005), rust=0.)
    def c(x, y, a, b): curl(x + 8 * a, y + 8 * b, 15, 0 if a > 0 else 3.1416, 1.2, m, 2.4, 20, a * b); leaf(x + 6 * a, y + 20 * b, 90 * b, 34, leafy(), 22); leaf(x + 20 * a, y + 5 * b, 0 if a > 0 else 180, 34, leafy(), 22)
    book(wood(moss=.5), m, parchment(color=(.62, .50, .25), dark=(.14, .10, .03)), c)
def necropolis():
    m = bone()
    def c(x, y, a, b):
        for k in range(3): tube([(x - 5 * a, y - 5 * b, 12), (x + (10 + 9 * k) * a, y + (24 - 9 * k) * b * .9, 30), (x + (18 + 13 * k) * a, y + (38 - 13 * k) * b, 20)], m, 3.6, [1.3, 1, .1])
    book(stone(), m, parchment(color=(.42, .36, .27), dark=(.09, .07, .06)), c)
    skull(W / 2, H - 12, 15, m, 14)
run({f"book_{f.__name__}": (f, W, H) for f in (human, elf, necropolis)})
