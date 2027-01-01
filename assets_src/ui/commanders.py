#!/usr/bin/env python3
"""Draws the banners of the commanders as SVG: every crest in the way of each people.
Writes game/ui/art/commanders/PEOPLE_FACE.svg (the whole banner) and PEOPLE_FACE_mark.svg (the crest alone, for cloth in the battle).
Shapes are flat facets, light from the left, like the models of the game."""
import math, pathlib
OUT = pathlib.Path(__file__).resolve().parents[2] / "game/ui/art/commanders"
W, H = 400, 520
# cloth, its shade, second colour, crest light, middle, dark, line, glow
SKIN = {
    "human": dict(cloth="#24489a", deep="#172f6b", other="#d9d3c3", hi="#f0c863", mid="#c8943a", lo="#7d5420", line="#1a1420", glow="#ffe9a8", rod="#6b4426", rod2="#452a17", tip="#d9a441"),
    "elf": dict(cloth="#2f6b43", deep="#1c4630", other="#c9b787", hi="#f1e7bd", mid="#c9b06a", lo="#7c6a34", line="#12241a", glow="#d8ff9a", rod="#5d4a2c", rod2="#3c2f1b", tip="#7fa845"),
    "necropolis": dict(cloth="#4b2a6e", deep="#2e1847", other="#1d1426", hi="#e9e2cd", mid="#b9ae93", lo="#6d6350", line="#120b18", glow="#5dffa0", rod="#d8cfb6", rod2="#9b9078", tip="#e9e2cd"),
}


def poly(pts, fill, more=""):
    return f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}Z" fill="{fill}" {more}/>'


def path(d, fill="none", more=""):
    return f'<path d="{d}" fill="{fill}" {more}/>'


def flip(pts):
    return [(-x, y) for x, y in pts]


def both(pts, left, right):
    """A facet and its mirror image, the left one lit."""
    return poly(pts, left) + poly(flip(pts), right)


def ring(cx, cy, r, n, turn=0.0):
    return [(cx + r * math.cos(turn + math.tau * i / n), cy + r * math.sin(turn + math.tau * i / n)) for i in range(n)]


def edge(body, c, w=9):
    """The same shapes once more below, as one dark outline."""
    import re
    return f'<g stroke="{c["line"]}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round">{body}</g>{body}'


# --- crests, drawn about (0, 0) within 130 to every side

def fox(race, c):
    hi, mid, lo = c["hi"], c["mid"], c["lo"]
    if race == "necropolis":  # the skull of a fox
        b = both([(0, -62), (-44, -58), (-62, -22), (-58, 10), (-30, 34), (0, 30)], hi, mid)
        b += both([(0, 30), (-30, 34), (-20, 84), (-12, 108), (0, 112)], mid, lo)
        b += both([(-44, -58), (-84, -112), (-78, -50), (-62, -22)], mid, lo)
        b += both([(-20, 84), (-24, 112), (-12, 108)], hi, mid)
        b = edge(b, c)
        b += both([(-50, -16), (-34, -28), (-12, -6), (-20, 14), (-42, 10)], c["line"], c["line"])
        b += both([(-35, -12), (-27, -14), (-22, -3), (-31, 2)], c["glow"], c["glow"])
        b += both([(0, 84), (-8, 92), (-3, 104), (0, 100)], c["line"], c["line"])
        b += path("M0 -60 L-6 -38 L4 -24 L-2 -8", more=f'stroke="{c["lo"]}" stroke-width="4"')
        return b
    b = both([(0, -40), (-40, -58), (-74, -26), (-96, 22), (-50, 50), (-30, 20)], mid, lo)        # cheeks
    b += both([(-40, -58), (-92, -122), (-98, -50), (-74, -26)], hi, mid)                           # ears
    b += both([(0, -40), (-30, 20), (-18, 74), (0, 110)], hi, mid)                                 # nose
    b += both([(-96, 22), (-50, 50), (-18, 74), (0, 110), (-46, 84)], c["glow"] if race == "human" else "#fff6d8", c["hi"])
    if race == "elf":  # leaves for ears and brows
        b += both([(0, -44), (-22, -84), (0, -128), (4, -84)], "#7fa845", "#527a2e")
        b += both([(-26, -60), (-62, -96), (-52, -126), (-20, -92)], "#9cc25a", "#527a2e")
    b = edge(b, c)
    b += both([(-82, -98), (-88, -54), (-62, -52)], c["deep"], c["deep"])
    b += both([(-60, 2), (-26, 4), (-32, 20), (-46, 18)], c["line"], c["line"]) + both([(-46, 6), (-36, 7), (-38, 15), (-44, 14)], c["glow"], c["glow"])
    b += poly([(-14, 92), (14, 92), (0, 112)], c["line"])
    if race == "human":  # the mask is worn: a band and a crown
        b = edge(both([(0, -62), (-44, -70), (-52, -112), (-26, -92), (0, -126)], hi, mid), c) + b
        b += poly(ring(0, -84, 8, 6), "#b3282d")
    return b


def eye(race, c):
    hi, mid, lo = c["hi"], c["mid"], c["lo"]
    b = ""
    n = 16 if race == "human" else 12
    for i in range(n):
        a = math.tau * i / n - math.pi / 2; far = 126 if i % 2 == 0 else 98
        if race == "elf" and math.sin(a) > .2:
            continue
        p = lambda r, d: (r * math.cos(a + d), r * math.sin(a + d))
        if race == "elf":
            b += poly([p(56, -.1), p(86, -.15), p(far, 0)], "#9cc25a") + poly([p(56, .1), p(86, .15), p(far, 0)], "#527a2e")
        elif race == "necropolis":
            b += poly([p(50, -.07), p(far - 12, -.05), p(far, -.1), p(far + 2, 0)], hi) + poly([p(50, .07), p(far - 12, .05), p(far, .1), p(far + 2, 0)], mid)
        else:
            b += poly([p(50, -.14), p(far, 0), p(50, 0)], hi) + poly([p(50, 0), p(far, 0), p(50, .14)], mid)
    if race == "elf":  # roots
        for x, y in [(-34, 118), (0, 128), (34, 118), (-70, 92), (70, 92)]:
            b += poly([(x * .3 - 8, 44), (x * .3 + 8, 44), (x, y)], mid if x <= 0 else lo)
    lid = [(-100, 4), (-52, -42), (0, -56), (52, -42), (100, 4), (52, 42), (0, 54), (-52, 42)]
    b += poly(lid, mid) + poly([lid[0], lid[1], lid[2], (0, -40), (-44, -28), (-76, 4)], hi) + poly([lid[2], lid[3], lid[4], (76, 4), (44, -28), (0, -40)], hi) + poly([lid[4], lid[5], lid[6], lid[7], lid[0], (-76, 4), (-44, 30), (0, 40), (44, 30), (76, 4)], lo)
    b = edge(b, c)
    b += poly([(-76, 4), (-44, -28), (0, -40), (44, -28), (76, 4), (44, 30), (0, 40), (-44, 30)], c["line"] if race == "necropolis" else "#f4efdf")
    iris = {"human": ("#3f7fd0", "#24489a"), "elf": ("#5fa052", "#2f6b43"), "necropolis": (c["glow"], "#1f9a5c")}[race]
    b += poly(ring(0, 0, 36, 8, math.pi / 8), iris[1]) + poly([(x, y) for x, y in ring(0, 0, 36, 8, math.pi / 8) if x < 1] + [(0, 0)], iris[0])
    if race == "human":
        b += poly(ring(0, 0, 16, 8, math.pi / 8), c["line"])
    else:
        b += poly([(0, -32), (9, 0), (0, 32), (-9, 0)], c["line"])
    return b + poly([(-20, -20), (-9, -22), (-12, -11)], "#ffffff")


def fist(race, c):
    hi, mid, lo = c["hi"], c["mid"], c["lo"]
    if race == "necropolis":  # bones of a fist
        b = poly([(-34, 122), (-28, 50), (-12, 50), (-10, 122)], mid) + poly([(10, 122), (6, 50), (22, 50), (32, 122)], lo)
        b += poly([(-62, 52), (-56, -2), (52, -2), (50, 52), (20, 66), (-30, 66)], mid) + poly([(-62, 52), (-56, -2), (-6, -2), (-10, 62), (-30, 66)], hi)
        for i, x in enumerate([-66, -34, -2, 30]):
            y = [-46, -60, -58, -44][i]
            b += poly([(x, y), (x + 8, y - 12), (x + 22, y - 12), (x + 29, y), (x + 24, y + 14), (x + 26, 2), (x + 4, 2), (x + 6, y + 14)], hi if i < 2 else mid)
            b += poly([(x + 2, 4), (x + 27, 4), (x + 25, 36), (x + 14, 42), (x + 4, 36)], hi if i < 3 else mid)
        b += poly([(-84, 30), (-72, 8), (-50, 12), (-8, 34), (-4, 52), (-20, 58), (-64, 46)], hi)
        b = edge(b, c, 8)
        b += "".join(path(f"M{x} 6 L{x - 2} 32", more=f'stroke="{c["line"]}" stroke-width="5"') for x in (-36, -4, 28)) + path("M-50 12 L-62 44", more=f'stroke="{c["lo"]}" stroke-width="5"')
        for x, y, r in [(-88, -84, 1), (0, -112, 1.3), (86, -84, 1)]:  # green sparks about it
            b += poly([(x, y - 16 * r), (x + 6 * r, y), (x, y + 16 * r), (x - 6 * r, y)], c["glow"])
        return b
    b = poly([(-50, 122), (-38, 58), (34, 58), (46, 122)], lo) + poly([(-50, 122), (-38, 58), (-6, 58), (-8, 122)], mid)
    b += poly([(-66, 58), (-70, -14), (62, -14), (58, 46), (36, 68), (-42, 70)], lo) + poly([(-66, 58), (-70, -14), (-10, -14), (-8, 68), (-42, 70)], mid)
    for i, x in enumerate([-74, -40, -6, 28]):
        y = [-50, -64, -62, -48][i]
        b += poly([(x, y + 12), (x + 10, y), (x + 32, y), (x + 35, y + 12), (x + 35, 6), (x, 6)], [hi, hi, mid, mid][i]) + poly([(x, 6), (x + 35, 6), (x + 32, 32), (x + 4, 32)], [mid, mid, lo, lo][i])
    b += poly([(-92, 34), (-82, 8), (-54, 8), (2, 32), (8, 50), (-10, 62), (-66, 54)], hi) + poly([(-92, 34), (8, 50), (-10, 62), (-66, 54)], mid)
    if race == "human":
        b += poly([(-62, 122), (-56, 92), (52, 92), (58, 122)], mid) + poly([(-62, 122), (-56, 92), (-6, 92), (-6, 122)], hi)
        b = edge(both([(-58, -84), (-66, -126), (-36, -104), (0, -134), (0, -84)], hi, mid), c) + b  # crown above
        b = edge(b, c) + "".join(poly(ring(x, 107, 6, 6), c["line"]) for x in (-36, 0, 36)) + "".join(poly([(x + 8, y + 12), (x + 17, y + 3), (x + 27, y + 12), (x + 17, y + 20)], c["glow"]) for x, y in [(-74, -50), (-40, -64), (-6, -62), (28, -48)])
    else:
        b = edge(b, c)
        vine = "M-44 116 C-10 96 40 104 36 76 C32 56 -60 82 -74 48 C-82 22 20 24 62 -4"
        b += path(vine, more=f'stroke="{c["line"]}" stroke-width="17" stroke-linecap="round"') + path(vine, more='stroke="#6f9a3c" stroke-width="9" stroke-linecap="round"')
        for x, y, a in [(-60, 66, 200), (38, 88, 20), (62, -4, -40), (-20, 28, -110), (-50, -62, -110), (-8, -74, -90), (36, -62, -70)]:
            b += f'<g transform="translate({x} {y}) rotate({a})">{poly([(0, 0), (16, -12), (42, 0)], "#a9cc62")}{poly([(0, 0), (16, 12), (42, 0)], "#527a2e")}</g>'
        return b
    b += "".join(path(f"M{x} 8 L{x - 1} 30", more=f'stroke="{c["line"]}" stroke-width="4"') for x in (-38, -4, 30))
    return b


def tide(race, c):
    hi, mid, lo = c["hi"], c["mid"], c["lo"]
    if race == "elf":  # the trident is an antler
        b = poly([(-7, 128), (-7, -30), (0, -38), (0, 128)], hi) + poly([(7, 128), (7, -30), (0, -38), (0, 128)], mid)
        b += both([(0, -20), (-36, -42), (-58, -84), (-52, -126), (-40, -84), (-16, -56), (0, -48)], hi, mid)
        b += both([(-50, -72), (-84, -94), (-88, -70), (-44, -54)], hi, mid) + both([(-22, -56), (-24, -104), (-10, -56)], hi, mid)
    elif race == "necropolis":  # a fork of bones
        b = poly([(-9, 122), (-5, -40), (0, -40), (0, 122)], hi) + poly([(9, 122), (5, -40), (0, -40), (0, 122)], mid)
        b += both([(0, -30), (-50, -44), (-66, -76), (-60, -128), (-48, -80), (-34, -62), (0, -54)], hi, mid) + both([(0, -40), (-9, -56), (-7, -100), (0, -134)], hi, mid)
        b += both([(0, -36), (-20, -48), (-20, -26), (-10, -12), (0, -10)], hi, mid)
    else:
        b = poly([(-7, 128), (-7, -40), (0, -40), (0, 128)], hi) + poly([(7, 128), (7, -40), (0, -40), (0, 128)], mid)
        b += both([(0, -28), (-62, -28), (-62, -84), (-78, -84), (-54, -130), (-34, -84), (-46, -84), (-46, -46), (0, -46)], hi, mid)
        b += both([(0, -40), (-9, -46), (-9, -86), (-22, -86), (0, -136)], hi, mid)
    b = edge(b, c)
    tones = {"human": ("#f2efe4", "#8fb6e8", "#4f7fc9"), "elf": ("#e6f2c8", "#9cc25a", "#527a2e"), "necropolis": ("#c9ffe0", "#4fd190", "#1f7f52")}[race]
    def breaker(x, y, k, body, light):  # one wave that rolls over to the right
        at = f'<g transform="translate({x} {y}) scale({k})">'
        return (at + path("M-62 40 C-40 36 -30 8 -18 -16 C-4 -46 36 -52 54 -18 C38 -32 20 -22 20 -4 C20 18 40 34 62 40Z", body)
                + path("M-62 40 C-40 36 -30 8 -18 -16 C-8 -36 10 -44 26 -42 C4 -34 -4 -14 -8 4 C-14 24 -30 38 -62 40Z", light)
                + path("M-18 -16 C-4 -46 36 -52 54 -18 C40 -36 14 -40 -2 -16 C-6 -10 -14 -6 -18 -16Z", tones[0]) + "</g>")
    w = breaker(-46, 30, .9, tones[2], tones[1]) + breaker(40, 30, .9, tones[2], tones[1])
    b += edge(w, c, 8)
    low = "M-104 74 C-92 66 -80 66 -68 74 C-56 82 -44 82 -32 74 C-20 66 -8 66 4 74 C16 82 28 82 40 74 C52 66 64 66 76 74 C84 80 94 80 104 74 L84 108 C72 114 60 114 48 108 C36 102 24 102 12 108 C0 114 -12 114 -24 108 C-36 102 -48 102 -60 108 C-68 112 -76 112 -84 108Z"
    front = breaker(-2, 62, 1.05, tones[2], tones[1]) + path(low, tones[1]) + path(low.split(" L84")[0] + " L100 82 C90 90 82 88 74 84 C62 76 52 76 40 84 C28 92 16 92 4 84 C-8 76 -20 76 -32 84 C-44 92 -56 92 -68 84 C-80 76 -92 76 -100 82Z", tones[0])
    b += edge(front, c, 8)
    return b


CREST = {"malachar": fox, "ozymar": eye, "kragmar": fist, "thalassar": tide}


def second(c):
    """The mark of a later, better one of the same name."""
    b = "".join(poly([(x - 9, -24), (x + 9, -24), (x + 9, 24), (x - 9, 24)], c["hi"]) + poly([(x, -24), (x + 9, -24), (x + 9, 24), (x, 24)], c["mid"]) for x in (-17, 17))
    b += poly([(-40, -34), (40, -34), (36, -22), (-36, -22)], c["hi"]) + poly([(-36, 22), (36, 22), (40, 34), (-40, 34)], c["mid"])
    return edge(b, c, 8)


def field(face, race, c):
    """The division of the cloth: each commander has his own."""
    o = c["other"]
    if face == "malachar":  # two faces
        return f'<path d="M200 0H400V520H200Z" fill="{o}"/>'
    if face == "ozymar":  # rays from the eye
        return "".join(poly([(200, 235)] + [(200 + 600 * math.cos(a + d), 235 + 600 * math.sin(a + d)) for d in (-.13, .13)], c["deep"]) for a in [math.tau * i / 12 for i in range(12)])
    if face == "kragmar":  # one wedge
        return poly([(0, 520), (0, 430), (200, 90), (400, 430), (400, 520)], o)
    return "".join(path(f"M0 {y} " + " ".join(f"Q{x + 25} {y - 34} {x + 50} {y} T{x + 100} {y}" for x in range(0, 400, 100)) + f" V{y + 34} H0Z", c["deep"] if i % 2 == 0 else c["deep"]) for i, y in enumerate((330, 400, 470)))


def cloth(race):
    """Outline of the hanging cloth."""
    if race == "human":
        return "M52 48H348V418L274 486L200 424L126 486L52 418Z"
    if race == "elf":
        return "M56 48H344C352 170 352 300 330 380C300 440 240 470 200 506C160 470 100 440 70 380C48 300 48 170 56 48Z"
    return "M50 48H350L344 190L352 300L340 420L322 392L306 470L284 424L262 498L240 440L214 512L196 448L170 492L150 436L126 480L104 418L84 456L62 396L48 300L58 180Z"


def rod(race, c):
    if race == "necropolis":
        b = poly([(40, 30), (360, 30), (360, 48), (40, 48)], c["rod"]) + poly([(40, 40), (360, 40), (360, 48), (40, 48)], c["rod2"])
        for x, s in ((40, -1), (360, 1)):
            b += poly(ring(x + 6 * s, 27, 16, 7), c["rod"]) + poly(ring(x + 6 * s, 51, 16, 7), c["rod2"])
        return edge(b, c, 6)
    b = poly([(26, 28), (374, 28), (374, 52), (26, 52)], c["rod"]) + poly([(26, 42), (374, 42), (374, 52), (26, 52)], c["rod2"])
    b = edge(b, c, 6)
    for x, s in ((26, -1), (374, 1)):
        if race == "human":
            b += edge(poly([(x, 20), (x + 14 * s, 20), (x + 26 * s, 40), (x + 14 * s, 60), (x, 60)], c["tip"]), c, 5)
        else:
            b += edge(poly([(x - 20 * s, 26), (x, 2), (x + 22 * s, 10), (x + 4 * s, 34)], c["tip"]) + poly([(x - 20 * s, 50), (x + 6 * s, 74), (x + 2 * s, 46)], "#527a2e"), c, 5)
    if race == "human":
        b += "".join(edge(poly([(x - 9, 22), (x + 9, 22), (x + 9, 62), (x - 9, 62)], c["tip"]), c, 4) for x in (84, 200, 316))
    return b


def banner(face, race, two=False):
    c, shape = SKIN[race], cloth(race)
    trim = {"human": c["hi"], "elf": c["mid"], "necropolis": c["lo"]}[race]
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><clipPath id="c"><path d="{shape}"/></clipPath>'
    s += '<linearGradient id="g" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".3" stop-color="#000" stop-opacity=".16"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset=".75" stop-color="#000" stop-opacity=".2"/><stop offset="1" stop-color="#000" stop-opacity=".05"/></linearGradient></defs>'
    s += f'<g clip-path="url(#c)"><path d="{shape}" fill="{c["cloth"]}"/>{field(face, race, c)}<path d="M0 0H400V520H0Z" fill="url(#g)"/><path d="{shape}" fill="none" stroke="{trim}" stroke-width="{18 if race != "necropolis" else 9}"/></g>'
    s += f'<path d="{shape}" fill="none" stroke="{c["line"]}" stroke-width="5" stroke-linejoin="round"/>{rod(race, c)}'
    s += f'<g transform="translate(200 {222 if two else 236})"><g transform="scale({.92 if two else 1})">{CREST[face](race, c)}</g></g>'
    if two:
        s += f'<g transform="translate(200 388) scale(.95)">{second(c)}</g>'
    return s + "</svg>\n"


def mark(face, race, two=False):
    c = SKIN[race]
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="-142 -142 284 284">'
    s += f'<g transform="translate(0 {-22 if two else 0}) scale({.84 if two else 1})">{CREST[face](race, c)}</g>'
    return s + (f'<g transform="translate(0 112) scale(.8)">{second(c)}</g>' if two else "") + "</svg>\n"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for race in SKIN:
        for face in CREST:
            for two in ([False, True] if face == "thalassar" else [False]):
                name = f"{race}_{face}{2 if two else ''}"
                (OUT / f"{name}.svg").write_text(banner(face, race, two)); (OUT / f"{name}_mark.svg").write_text(mark(face, race, two))
