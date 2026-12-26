"""Composes and plays the music of the three peoples on recorded instruments: python3 assets_src/audio/build_music.py game/assets [id prefix]
Each people has one leading theme, a battle theme and a quiet theme; every mood is another arrangement of them. All melodies are our own."""
import json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
from places import place
import sound
from orchestra import SR, Stage

STEP = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
KINDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14)}

# Themes: (beats a bar, chords, bars of melody). One line holds four or eight bars.
THEMES = {
    "H-lead-A": (4, "D A/C# Bm F#m G D/F# Em A7", """d5:1.5 a4:.5 d5:1 f#5:1 | e5:1.5 c#5:.5 a4:2 | b4:1 d5:1 f#5:1 g5:.5 f#5:.5 | c#5:3 a4:1 |
        b4:1.5 d5:.5 g5:1 f#5:.5 e5:.5 | f#5:1.5 d5:.5 a4:2 | g4:1 b4:1 e5:1 g5:1 | e5:2 c#5:1 a4:1"""),
    "H-lead-B": (4, "Bm G D A Bm Em7 A7 D", """f#5:1.5 g5:.5 f#5:1 d5:1 | b4:1.5 c#5:.5 d5:2 | a5:1.5 g5:.5 f#5:1 e5:1 | e5:3 c#5:1 |
        d5:1 f#5:1 b5:1.5 a5:.5 | g5:1 f#5:1 e5:1 d5:1 | e5:1.5 f#5:.5 g5:1 e5:1 | d5:3 r:1"""),
    "H-war-A": (4, "Dm Dm Bb C Dm Gm A A7", """d5:.5 d5:.5 e5:.5 f5:.5 a5:2 | g5:.5 f5:.5 e5:.5 f5:.5 d5:2 | f5:1 d5:.5 f5:.5 bb5:2 | g5:1 e5:.5 g5:.5 c6:1 bb5:1 |
        a5:1.5 f5:.5 d5:1 f5:1 | bb5:1.5 a5:.5 g5:1 bb5:1 | a5:1 g5:.5 f5:.5 e5:1 c#5:1 | a4:1 c#5:1 e5:1 g5:1"""),
    "H-war-B": (4, "F C Gm Dm Bb F Gm A", """c5:1 f5:1 a5:1.5 g5:.5 | g5:3 e5:1 | d5:1 g5:1 bb5:1.5 a5:.5 | a5:3 f5:1 |
        f5:1 bb5:1 d6:1.5 c6:.5 | c6:2 a5:1 f5:1 | g5:1 a5:1 bb5:1 g5:1 | a5:2 e5:1 c#5:1"""),
    "H-calm-A": (3, "G Em C D G Bm Am7 D7", "b4:2 d5:1 | g5:2 e5:1 | e5:1.5 d5:.5 c5:1 | d5:3 | b4:1 d5:1 g5:1 | f#5:2 d5:1 | c5:1 e5:1 a5:1 | f#5:2 d5:1"),
    "H-calm-B": (3, "C G Am Em C G D7 G", "e5:2 g5:1 | d5:2 b4:1 | c5:1.5 b4:.5 a4:1 | b4:3 | e5:1 g5:1 c6:1 | b5:2 g5:1 | a5:1.5 g5:.5 f#5:1 | g5:3"),
    "E-lead-A": (6, "Em D C Bm G D A B7", "b4:2 e5:1 g5:2 f#5:1 | a5:3 f#5:2 d5:1 | e5:2 g5:1 c6:2 b5:1 | b5:4 f#5:2 | g5:2 a5:1 b5:2 d6:1 | a5:3 f#5:2 e5:1 | e5:2 c#5:1 e5:2 a5:1 | f#5:3 d#5:3"),
    "E-lead-B": (6, "C G D Em C G Am B7", "g5:3 e5:2 c5:1 | d5:3 g5:2 b5:1 | a5:2 g5:1 f#5:2 d5:1 | e5:6 | c6:3 b5:2 a5:1 | b5:3 g5:2 d5:1 | c5:2 e5:1 a5:2 g5:1 | f#5:4 b4:2"),
    "E-war-A": (4, "Em C D Bm Em C Am B7", """e5:1.5 f#5:.5 g5:1 b5:1 | c6:1.5 b5:.5 g5:2 | a5:1 f#5:.5 a5:.5 d6:2 | b5:3 f#5:1 |
        g5:.5 f#5:.5 e5:1 g5:1 b5:1 | e6:1.5 d6:.5 c6:1 b5:1 | a5:1 c6:1 b5:1 a5:1 | b5:2 f#5:1 d#5:1"""),
    "E-war-B": (4, "G D Em Bm C G Am B7", "d5:1 g5:1 b5:2 | a5:1.5 g5:.5 f#5:2 | g5:1 b5:1 e6:2 | d6:1.5 b5:.5 f#5:2 | e5:1 g5:1 c6:1.5 b5:.5 | b5:1 d6:1 g5:2 | a5:1 c6:1 e6:1 c6:1 | b5:2 d#5:1 f#5:1"),
    "E-calm-A": (3, "D F#m G Em Bm G Em A7", "f#5:2 a5:1 | c#6:2 a5:1 | b5:1.5 a5:.5 g5:1 | e5:1 g5:2 | f#5:1 d5:1 b4:1 | d5:2 g5:1 | e5:1.5 f#5:.5 g5:1 | a5:3"),
    "E-calm-B": (3, "G A F#m Bm G D Em A", "b5:2 d6:1 | c#6:2 a5:1 | a5:1 f#5:1 c#5:1 | d5:3 | g5:1 b5:1 d6:1 | a5:2 f#5:1 | g5:1 f#5:1 e5:1 | e5:3"),
    "N-lead-A": (4, "Cm Ab Fm G7 Cm Db Fm G7", "c5:2 eb5:1 d5:1 | c5:1.5 ab4:.5 eb5:2 | f5:1.5 eb5:.5 c5:2 | b4:3 g4:1 | g5:2 eb5:1 c5:1 | ab5:1.5 f5:.5 db5:2 | f5:1 ab5:1 g5:1 f5:1 | g5:2 b4:2"),
    "N-lead-B": (4, "Eb Bb Cm Gm Ab Fm Db G7", "g5:2 f5:1 eb5:1 | f5:2 d5:1 bb4:1 | eb5:2 c5:1 g4:1 | d5:3 bb4:1 | c5:1 eb5:1 ab5:2 | ab5:1 f5:2 c5:1 | db5:1 f5:1 ab5:1 f5:1 | g5:2 d5:1 b4:1"),
    "N-war-A": (3, "Gm Gm Cm Cm D7 D7 Gm D Gm Eb Cm Ab D7 D7 Gm Gm", """g5:1 f#5:.5 g5:.5 bb5:1 | a5:.5 g5:.5 d5:2 | c6:1 b5:.5 c6:.5 eb6:1 | d6:.5 c6:.5 g5:2 | f#5:1 a5:1 c6:1 | bb5:.5 a5:.5 g5:.5 f#5:.5 eb5:.5 d5:.5 | g5:1 d5:1 bb4:1 | a4:2 d5:1 |
        g5:1 f#5:.5 g5:.5 bb5:1 | eb6:2 d6:1 | c6:1 eb6:1 g6:1 | ab5:1 c6:2 | d6:1 c6:.5 bb5:.5 a5:1 | f#5:1 g5:1 a5:1 | g5:2 d5:1 | g5:3"""),
    "N-war-B": (3, "Eb Bb Cm Gm Ab Eb Cm D7", "bb5:2 g5:1 | f5:2 d5:1 | eb5:1 g5:1 c6:1 | bb5:3 | c6:2 ab5:1 | g5:2 eb5:1 | c6:1 g5:1 eb5:1 | d5:1 f#5:1 a5:1"),
    "N-calm-A": (4, "Fm Db Bbm C7 Fm Db Gb C", "c5:3 db5:1 | f5:2 ab4:2 | bb4:2 db5:1 f5:1 | e5:3 c5:1 | ab5:2 g5:1 f5:1 | f5:2 db5:2 | gb5:2 f5:1 db5:1 | e5:4"),
}


def midi(s):
    m = re.match(r"([a-g])(#|b(?=\d))?(\d)$", s)
    return 12 * (int(m[3]) + 1) + STEP[m[1]] + {"#": 1, "b": -1, None: 0}[m[2]]


def chord(s):
    m = re.match(r"([A-G])([#b]?)([^/]*)(?:/([A-G])([#b]?))?$", s); alt = {"#": 1, "b": -1, "": 0, None: 0}
    root = (STEP[m[1].lower()] + alt[m[2]]) % 12
    return root, [(root + k) % 12 for k in KINDS[m[3]]], (STEP[m[4].lower()] + alt[m[5]]) % 12 if m[4] else root


def theme(name):
    beats, ch, tune = THEMES[name]; bars = [b.split() for b in tune.split("|")]; out, at = [], 0.0
    for i, b in enumerate(bars):
        for t in b:
            n, d = t.split(":")
            if n != "r": out.append((at, midi(n), float(d)))
            at += float(d)
        assert abs(at - beats * (i + 1)) < 1e-6, (name, i + 1, at)
    chords = [chord(c) for c in ch.split()]; assert len(chords) == len(bars), name
    return beats, chords, out


def near(pcs, center, count):
    """Close voicing of a chord around a middle note."""
    all_ = [n for n in range(center - 14, center + 15) if n % 12 in pcs]
    i = min(range(len(all_) - count + 1), key=lambda i: abs(np.mean(all_[i:i + count]) - center))
    return all_[i:i + count]


def bass_note(pc, low): return low + (pc - low) % 12


class Piece:
    def __init__(self, bars, beats, bpm, seed): self.s = Stage(bars, beats, bpm, seed); self.beats = beats; self.at = 0

    def part(self, name, lead=(), duet=(), pad=(), trem=(), bass=None, ost=(), arp=(), brass=(), drums=(), choir=0, counter=(), bells=(), start=(), end=(), stretch=1, silent=False, up=0, bars=None, gain=1.0):
        """Plays one theme with the given arrangement and moves on. Patterns are strings of steps over one bar; digits are strength; several patterns take turns by bar."""
        beats, chords, tune = theme(name); assert beats == self.beats or stretch != 1, name
        S, B = self.s, self.beats; n = bars or len(chords) * stretch; t0 = self.at * B; k = lambda v: v * gain
        ch = [chords[int(i / stretch) % len(chords)] for i in range(n)]; stops = [(a * stretch, m, d * stretch) for a, m, d in tune if a * stretch < n * B]
        if not silent:
            top = max(m for _, m, _ in stops)
            for a, m, d in stops:
                bar = int(a // B); shape = .90 + .14 * (m - top + 12) / 12 + (.06 if a % B == 0 else 0) # higher and first notes sing out
                for who, octave, v in lead: S.note(who, t0 + a, m + octave * 12 + up, d * .98, k(v * shape), True)
                for who, octave, v in duet:
                    low = next((q for q in range(m - 3, m - 11, -1) if q % 12 in ch[bar][1]), m - 12); S.note(who, t0 + a, low + octave * 12 + up, d * .98, k(v * shape))
        last = {}
        for i in range(n):
            o = t0 + i * B; root, pcs, low = ch[i]; grow = 1 + .10 * np.sin(np.pi * (i + .5) / n); hold = 1
            for who, center, v, *more in pad:
                for m in near(pcs, center, more[0] if more else 2): S.note(who, o, m + up, B * 1.0 + .12, k(v * grow))
            for who, center, v in trem:
                for m in near(pcs, center, 2): S.note(who, o, m + up, B + .1, k(v * (.75 + .5 * i / n)))
            if choir:
                for m in near(pcs, 62, 3) + near(pcs, 50, 1): S.note("choir", o, m + up, B + .1, k(choir * grow))
            for who, center, v in counter: # slow second voice that moves by the nearest chord tone, against the tune's rests
                for h in range(2):
                    old = last.get(who, center); c = [q for q in range(center - 8, center + 9) if q % 12 in pcs and q != old]; m = min(c, key=lambda q: abs(q - old) + .35 * abs(q - center) + (.0 if (q > old) == (i % 4 < 2) else 2)); last[who] = m
                    S.note(who, o + h * B / 2, m + up, B / 2, k(v))
            if bass:
                pat, who = bass; pat = pat.split("/"); p = pat[i % len(pat)]
                for j, c in enumerate(p):
                    if c == ".": continue
                    e = j + 1
                    while e < len(p) and p[e] == "-": e += 1
                    if c == "-": continue
                    tone = bass_note(low, 36) if c.isdigit() else bass_note((root + 7) % 12, 36); v = int(c) / 9 if c.isdigit() else .75
                    for w, octave, g in who: S.note(w, o + j * B / len(p), tone + 12 * octave + up - (12 if w.startswith("cb") and tone + up >= 41 else 0), (e - j) * B / len(p) * .97, k(g * v))
            for who, center, v, pat in ost: # numbers choose the chord tone, capitals the same an octave higher: abcd ABCD
                pat = pat.split("/"); p = pat[i % len(pat)]; tones = near(pcs, center, 3)
                for j, c in enumerate(p):
                    if c in ".-": continue
                    m = tones["abc".index(c.lower())] + (12 if c.isupper() else 0); S.note(who, o + j * B / len(p), m + up, B / len(p) * .9, k(v * (1.12 if j % (len(p) / B if len(p) >= B else 1) == 0 else .82)))
            for who, center, v, steps in arp:
                tones = near(pcs, center, 3) + [q + 12 for q in near(pcs, center, 3)]; way = [0, 2, 1, 3, 4, 5, 3, 4, 2, 3, 1, 2] if i % 2 == 0 else [0, 1, 2, 4, 3, 5, 4, 2, 3, 1, 2, 1]
                for j in range(steps): S.note(who, o + j * B / steps, tones[way[j % 12]] + up, 1.4, k(v * (1.1 if j == 0 else .8)))
            for who, center, v, pat in brass:
                pat = pat.split("/"); p = pat[i % len(pat)]
                for j, c in enumerate(p):
                    if c in ".-": continue
                    e = j + 1
                    while e < len(p) and p[e] == "-": e += 1
                    for m in near(pcs, center, 3): S.note(who, o + j * B / len(p), m + up, (e - j) * B / len(p) * .92, k(v * int(c) / 9))
            for who, pat in drums:
                pat = pat.split("/"); p = pat[i % len(pat)]
                for j, c in enumerate(p):
                    if c in ".-": continue
                    v = k(int(c) / 9)
                    if who == "timp": S.note(who, o + j * B / len(p), bass_note(root if j < len(p) * .7 else (root + 7) % 12, 41) + up, 1, v)
                    else: S.hit(who, o + j * B / len(p), v)
            for who, note_, v, every in bells:
                if i % every == 0: S.note(who, o, note_ + (root if root < 7 else root - 12) + up, 3, k(v))
        for who, v in start: S.hit(who, t0, k(v))
        for who, v in end:
            if who == "swell": S.hit(who, t0 + n * B - 3.2 / S.b, k(v)) # its peak lies a little over three seconds in
            elif who == "timp_r": S.note("timp_r", t0 + (n - 1) * B, bass_note(ch[-1][0], 41) + up, B, k(v))
            elif who == "fill":
                for j in range(8): S.hit("snare", t0 + (n - 1) * B + B / 2 + j * B / 16, k(v * (.4 + .6 * j / 8)))
            elif who == "harp":
                for j in range(12): S.note("harp", t0 + n * B - B / 2 + j * B / 24, near(ch[-1][1], 52, 3)[j % 3] + 12 * (j // 3) + up, 2, k(v * (.5 + .5 * j / 12)))
        S.parts_at.append((t0, t0 + n * B)); self.at += n
        return self

    def final(self, symbol, who, beats, low=()):
        """Last chord of a piece that ends."""
        root, pcs, _ = chord(symbol); o = self.at * self.beats
        for w, center, v in who:
            for m in near(pcs, center, 3): self.s.note(w, o, m, beats, v)
        for w, center, v in low: self.s.note(w, o, bass_note(root, center), beats, v)


STR = [("vln", 74, .50), ("vla", 62, .50), ("vlc", 52, .50, 1)]
LOW = [("vlc", 0, .75), ("cb", 0, .80)]
LOW_S = [("vlc_s", 0, .85), ("cb_s", 0, .9)]


# --- men: trumpets, horns, strings, snare; noble and bright ------------------------------------------------------------------
def h_town():
    p = Piece(40, 4, 92, 1); harp = [("harp", 60, .55, 8)]
    p.part("H-lead-A", lead=[("oboe", 0, .75)], pad=[("vla", 60, .35), ("vlc", 50, .4, 1)], arp=harp, bass=("7...5...", [("cb_p", 0, .7)]))
    p.part("H-lead-A", lead=[("flute", 0, .7), ("vln", 0, .6)], duet=[("clar", 0, .55)], pad=[("vla", 60, .45), ("vlc", 50, .5, 1)], arp=harp, bass=("8--x6--x", LOW), counter=[("horn", 55, .4)], end=[("swell", .4)])
    p.part("H-lead-B", lead=[("solo", 0, .8)], duet=[("oboe", 0, .5)], pad=STR, bass=("7-------", LOW), arp=harp, counter=[("vlc", 55, .55)], bells=[("glock", 84, .3, 2)], end=[("swell", .7), ("timp_r", .5)])
    p.part("H-lead-A", lead=[("tpt", 0, .6), ("vln", 0, .75), ("horn", -1, .6)], duet=[("tpt", 0, .45)], pad=STR, bass=("8---7---", LOW + [("tuba", 0, .5)]), brass=[("tbn", 55, .5, "7-------")], drums=[("timp", "7...4.5."), ("snare", "2.2.3.22")], start=[("crash", .6)], arp=[("harp", 64, .4, 8)])
    p.part("H-lead-B", lead=[("clar", 0, .7)], duet=[("bsn", 0, .55)], pad=[("vln", 72, .35), ("vla", 60, .4)], arp=harp, bass=("7...5...", [("vlc_p", 0, .8), ("cb_p", 0, .7)]), end=[("harp", .5)])
    return p.s.done(room=2.2)


def h_battle():
    p = Piece(40, 4, 150, 2); run = [("vlc_s", 48, .85, "aabaacab"), ("vla_s", 60, .75, "abcbabcb"), ("vln_s", 72, .6, "a.bca.cb")]; war = [("bass", "8...5.6."), ("snare", "4.335.35/4.335.5555555555"), ("timp", "8..58.5.")]; b = ("88.88.88", LOW_S + [("tuba_s", 0, .5)])
    p.part("H-war-A", lead=[("horn", -1, .85)], ost=run[:2], bass=b, drums=war[:2], start=[("crash", .7)], brass=[("tbn_s", 50, .6, "8.....6.")])
    p.part("H-war-A", lead=[("tpt", 0, .75), ("horn", -1, .85)], ost=run, bass=b, drums=war, brass=[("tbn_s", 50, .7, "8..8..6.")], start=[("crash", .8)], end=[("fill", .8), ("swell", .6)])
    p.part("H-war-B", lead=[("vln", 0, .9), ("vla", -1, .7)], duet=[("horn", 0, .65)], ost=run[:2], bass=b, drums=war, pad=[("tbn", 53, .45, 2)], start=[("crash", .8)], end=[("timp_r", .7)])
    p.part("H-war-A", lead=[("tbn", -1, .85), ("tuba", -2, .6)], ost=[("vln_s", 74, .7, "abcAcbcb"), ("vla_s", 62, .7, "aabaabac")], bass=b, drums=[("giant", "8.5.8.55"), ("snare", "..6...6.")], trem=[("vln_t", 76, .4)], end=[("fill", .9), ("swell", .8)])
    p.part("H-war-B", lead=[("tpt", 0, .85), ("vln", 0, .9), ("horn", -1, .8)], duet=[("tpt", 0, .6)], ost=run, bass=b, drums=war + [("crash", "5......./........")], brass=[("tbn", 53, .7, "8---7---")], choir=.35, start=[("crash", 1.0), ("gong", .4)], end=[("fill", .9)])
    return p.s.done(room=1.9)


def h_siege():
    p = Piece(32, 4, 138, 3); wall = [("giant", "9..6..8."), ("bass", "8...8.5."), ("anvil", "....5.../5.....5.")]; b = ("8.888.88", LOW_S)
    p.part("H-war-B", silent=True, ost=[("vlc_s", 45, .9, "aaabaaac"), ("vla_s", 57, .7, "aaabaaac")], bass=b, drums=wall, trem=[("vln_t", 70, .45)], brass=[("tbn", 48, .8, "9---..../7---9---")], start=[("gong", .7)], end=[("swell", .6)], up=-3)
    p.part("H-lead-A", lead=[("horn", 0, .9), ("tbn", -1, .7)], ost=[("vlc_s", 48, .85, "abacabac"), ("vla_s", 60, .75, "abcbabcb"), ("vln_s", 72, .6, "abcAcbab")], bass=b, drums=wall + [("snare", "5.335.33")], start=[("crash", .8)], end=[("fill", .8)])
    p.part("H-lead-B", lead=[("vln", 0, .95), ("tpt", 0, .7)], duet=[("horn", 0, .7)], ost=[("vlc_s", 48, .85, "abacabac"), ("vla_s", 60, .7, "abcbabcb")], bass=b, drums=wall + [("timp", "8..5..8.")], pad=[("tbn", 54, .5)], choir=.4, start=[("crash", .9)], end=[("timp_r", .8), ("swell", .8)])
    p.part("H-war-A", lead=[("tpt", 0, .85), ("horn", -1, .8)], duet=[("tpt", 0, .55)], ost=[("vln_s", 72, .7, "abcAcbab"), ("vlc_s", 48, .85, "aabaacab")], bass=b, drums=wall + [("snare", "5.335.33/5.3355555555")], brass=[("tbn_s", 52, .8, "9..7..8.")], start=[("crash", 1)], end=[("fill", .9)])
    return p.s.done(room=2.3)


def h_march():
    p = Piece(32, 4, 104, 4); feet = [("snare", "5.3354335.335355"), ("bass", "8...5...")]; b = ("8.x.7.x.", [("tuba_s", 0, .8), ("cb_s", 0, .8), ("bsn_s", 0, .5)])
    p.part("H-lead-A", lead=[("picc", 1, .55), ("flute", 0, .6)], drums=feet, bass=b, ost=[("horn_s", 58, .55, "..a...a.")])
    p.part("H-lead-A", lead=[("tpt", 0, .75)], duet=[("tpt", 0, .55)], drums=feet + [("timp", "7...6...")], bass=b, ost=[("horn_s", 58, .65, "..a...b."), ("tbn_s", 52, .5, "..b...c.")], counter=[("clar", 64, .45)], start=[("crash", .6)], end=[("fill", .7)])
    p.part("H-lead-B", lead=[("horn", 0, .85), ("vlc", 0, .7)], pad=[("vln", 74, .5), ("vla", 62, .5)], drums=feet, bass=("8---7---", LOW + [("tuba", 0, .5)]), counter=[("oboe", 72, .5)], end=[("swell", .7), ("timp_r", .5)])
    p.part("H-lead-A", lead=[("tpt", 0, .8), ("vln", 1, .55), ("horn", -1, .75)], duet=[("tpt", 0, .6)], drums=feet + [("timp", "8...6.6."), ("crash", "4......./........")], bass=b, brass=[("tbn", 54, .6, "8--.7--.")], ost=[("vla_s", 60, .6, "abcbabcb")], start=[("crash", .8)], end=[("fill", .8)])
    return p.s.done(room=2.0)


def h_calm():
    p = Piece(40, 3, 84, 5); harp = [("harp", 60, .5, 6)]
    p.part("H-calm-A", lead=[("flute", 0, .65)], arp=harp, pad=[("vla", 60, .3), ("vlc", 50, .35, 1)])
    p.part("H-calm-A", lead=[("clar", 0, .65)], duet=[("oboe", 0, .4)], arp=harp, pad=[("vln", 72, .3), ("vla", 60, .35)], bass=("6--", LOW), end=[("harp", .4)])
    p.part("H-calm-B", lead=[("vln", 0, .65)], counter=[("horn", 57, .4)], arp=harp, pad=[("vla", 60, .4), ("vlc", 52, .45, 1)], bass=("6--", [("cb", 0, .7)]), bells=[("glock", 84, .25, 4)])
    p.part("H-calm-A", lead=[("solo", 0, .7)], duet=[("clar", 0, .45)], arp=harp, pad=STR, bass=("6--", LOW))
    p.part("H-calm-B", lead=[("oboe", 0, .6), ("flute", 0, .35)], arp=harp, pad=[("vla", 60, .35), ("vlc", 50, .4, 1)], bass=("6..", [("cb_p", 0, .7)]))
    return p.s.done(room=2.8)


def h_walk():
    p = Piece(32, 4, 72, 6); harp = [("harp", 58, .5, 8)]
    p.part("H-lead-A", lead=[("clar", 0, .6)], arp=harp, pad=[("vlc", 50, .35, 1), ("vla", 59, .3)])
    p.part("H-lead-B", lead=[("horn", 0, .5)], arp=harp, pad=[("vln", 73, .3), ("vla", 60, .35), ("vlc", 50, .4, 1)], bass=("5-------", LOW), start=[("triangle", .5)])
    p.part("H-lead-A", lead=[("vlc", 0, .75)], counter=[("flute", 76, .4)], arp=harp, pad=[("vln", 72, .3), ("vla", 60, .35)], bass=("5-------", LOW))
    p.part("H-lead-B", lead=[("flute", 0, .6)], duet=[("oboe", 0, .4)], arp=harp, pad=STR, bass=("5-------", LOW), end=[("harp", .4)])
    return p.s.done(room=2.8)


def h_sneak():
    p = Piece(24, 4, 80, 7); pz = [("vlc_p", 50, .6, "a.b.a.c."), ("vla_s", 60, .22, "....b..b")]; pulse = [("hand", "3.....2./3...2.2."), ("cabasa", "..2...2.")]
    p.part("H-war-A", silent=True, ost=pz, bass=("6...5...", [("cb_p", 0, .8)]), trem=[("vln_t", 74, .25)], drums=pulse)
    p.part("H-war-A", lead=[("bsn", -1, .6)], ost=pz, bass=("6...5...", [("cb_p", 0, .8)]), trem=[("vla_t", 62, .28)], drums=pulse, stretch=1)
    p.part("H-war-B", lead=[("clar", -1, .6)], ost=pz, bass=("6.......", [("cb", 0, .5), ("cb_p", 0, .7)]), trem=[("vln_t", 76, .28)], drums=pulse, bells=[("glock", 84, .2, 2)], end=[("swell", .35)])
    return p.s.done(room=2.6)


def h_win():
    p = Piece(10, 4, 108, 8)
    p.part("H-lead-A", lead=[("tpt", 0, .85), ("vln", 0, .85), ("horn", -1, .8)], duet=[("tpt", 0, .65)], pad=STR, brass=[("tbn", 55, .7, "8---7---")], bass=("8---7---", LOW + [("tuba", 0, .6)]), drums=[("timp", "8..58.5."), ("snare", "4.334.33")], choir=.45, start=[("crash", .9)], end=[("fill", .8), ("timp_r", .8)])
    p.s.hit("crash", 32, 1); p.final("D", [("tpt", 74, .8), ("horn", 62, .8), ("tbn", 54, .8), ("vln", 78, .8), ("vla", 64, .7), ("choir", 64, .5)], 7, [("cb", 36, .9), ("tuba", 36, .7), ("timp_r", 41, .7)])
    return p.s.done(False, 2.8)


def h_lose():
    p = Piece(10, 4, 66, 9)
    p.part("H-war-A", lead=[("vlc", -1, .8), ("horn", -1, .4)], pad=[("vla", 58, .45), ("vln", 70, .35)], bass=("7-------", [("cb", 0, .8)]), drums=[("timp", "5......."), ("bass", "4...2...")], choir=.3)
    p.final("Dm", [("vla", 58, .5), ("vln", 69, .4), ("clar", 62, .4)], 7, [("cb", 36, .7), ("vlc", 38, .7), ("timp", 41, .5)])
    return p.s.done(False, 3.0)


# --- elves: flute, oboe, harp, solo violin, horns of the wood, light drums; lilting -----------------------------------------
def e_town():
    p = Piece(40, 6, 168, 11); harp = [("harp", 62, .6, 6)]
    p.part("E-lead-A", lead=[("flute", 0, .75)], arp=harp, pad=[("vla", 60, .3)], bass=("6.....", [("cb_p", 0, .7)]))
    p.part("E-lead-A", lead=[("oboe", 0, .7)], duet=[("clar", 0, .5)], arp=harp, pad=[("vla", 60, .4), ("vlc", 50, .45, 1)], bass=("7..5..", [("vlc_p", 0, .7), ("cb_p", 0, .7)]), drums=[("hand", "4..2.2"), ("triangle", "3.....")], end=[("harp", .5)])
    p.part("E-lead-B", lead=[("solo", 0, .85)], duet=[("flute", 0, .5)], counter=[("horn", 57, .45)], arp=harp, pad=STR, bass=("7-----", LOW), drums=[("hand", "4..2.2")], end=[("swell", .5)])
    p.part("E-lead-A", lead=[("vln", 0, .8), ("flute", 1, .5), ("horn", -1, .55)], duet=[("vla", 0, .6)], arp=[("harp", 62, .6, 12)], pad=[("vlc", 52, .5, 1)], bass=("7--6--", LOW), drums=[("hand", "5.35.3"), ("timp", "6..4.."), ("sleigh", "3..2..")], choir=.3, bells=[("glock", 84, .3, 2)], start=[("triangle", .6)])
    p.part("E-lead-B", lead=[("clar", 0, .7)], duet=[("bsn", 0, .5)], arp=harp, pad=[("vln", 72, .3), ("vla", 60, .35)], bass=("6.....", [("cb_p", 0, .7)]), end=[("harp", .5)])
    return p.s.done(room=2.6)


def e_battle():
    p = Piece(40, 4, 156, 12); harp = [("harp", 64, .55, 8)]; run = [("vla_s", 62, .8, "abcbabcb"), ("vlc_s", 50, .85, "a.aba.ab"), ("vln_s", 74, .6, "aBcAbCab")]; wood = [("hand", "7.35.375"), ("tenor", "6...5..4"), ("cabasa", "4343434343434343")]; b = ("8..88.7.", LOW_S)
    p.part("E-war-A", lead=[("solo", 0, .9)], arp=harp, ost=run[:2], bass=b, drums=wood, start=[("triangle", .7)])
    p.part("E-war-A", lead=[("vln", 0, .9), ("picc", 1, .4)], duet=[("oboe", 0, .55)], arp=harp, ost=run[:2], bass=b, drums=wood + [("timp", "7..5..6.")], brass=[("horn_s", 60, .7, "8..7..5.")], start=[("crash", .5)], end=[("swell", .6)])
    p.part("E-war-B", lead=[("horn", 0, .9), ("vla", 0, .6)], duet=[("horn", 0, .65)], arp=harp, ost=[run[0], run[2]], bass=b, drums=wood + [("bass", "7...5...")], choir=.35, start=[("crash", .6)])
    p.part("E-war-A", lead=[("flute", 0, .8), ("oboe", 0, .6)], arp=harp, ost=[("vla_s", 60, .6, "a.b.a.c."), ("vlc_p", 50, .8, "a..ab.c.")], drums=[("hand", "5.35.35."), ("sleigh", "3.3.3.3.")], bass=("7...6...", [("cb_p", 0, .9)]), end=[("fill", .5), ("swell", .7), ("timp_r", .7)])
    p.part("E-war-B", lead=[("vln", 0, .95), ("tpt", 0, .55), ("horn", -1, .8)], duet=[("tpt", 0, .4)], arp=harp, ost=run, bass=b, drums=wood + [("bass", "8...6..."), ("timp", "8..5..7.")], brass=[("tbn", 54, .5, "8---7---")], choir=.5, start=[("crash", .8)])
    return p.s.done(room=2.3)


def e_siege():
    p = Piece(40, 6, 260, 13); run = [("vlc_s", 50, .85, "abcabc"), ("vla_s", 62, .75, "aacbbc")]; wood = [("giant", "8..5.5"), ("hand", "6.46.4"), ("bass", "7.....")]; b = ("8.88.8", LOW_S)
    p.part("E-lead-A", silent=True, ost=run, bass=b, drums=wood, brass=[("horn", 57, .7, "8--7--/9-----")], start=[("gong", .4)])
    p.part("E-lead-A", lead=[("horn", 0, .9), ("vlc", 0, .7)], ost=run, bass=b, drums=wood, arp=[("harp", 64, .5, 6)], start=[("crash", .6)], end=[("swell", .6)])
    p.part("E-lead-B", lead=[("vln", 0, .95), ("flute", 1, .45)], duet=[("horn", 0, .7)], ost=run + [("vln_s", 74, .5, "aBcAbC")], bass=b, drums=wood + [("timp", "8..6..")], choir=.45, start=[("crash", .7)])
    p.part("E-lead-A", lead=[("solo", 0, .95), ("picc", 1, .35)], ost=run, trem=[("vln_t", 76, .35)], bass=b, drums=wood[:2], arp=[("harp", 62, .6, 12)], end=[("fill", .6), ("timp_r", .7)])
    p.part("E-lead-B", lead=[("tpt", 0, .7), ("horn", -1, .85), ("vln", 0, .9)], duet=[("tpt", 0, .5)], ost=run, bass=b, drums=wood + [("timp", "8..6..")], brass=[("tbn", 54, .6, "8-----")], choir=.55, start=[("crash", .9)], end=[("swell", .7)])
    return p.s.done(room=2.4)


def e_march():
    p = Piece(40, 6, 208, 14); step = [("hand", "6.35.3"), ("tenor", "5..3.."), ("sleigh", "3..3..")]
    p.part("E-lead-A", lead=[("picc", 1, .55), ("clar", 0, .5)], drums=step, bass=("7..6..", [("bsn_s", 0, .7), ("cb_p", 0, .7)]), arp=[("harp", 62, .45, 6)])
    p.part("E-lead-A", lead=[("solo", 0, .85)], duet=[("oboe", 0, .55)], drums=step, bass=("7..6..", LOW_S), ost=[("vla_s", 60, .55, "a.ba.c")], arp=[("harp", 62, .5, 6)], end=[("fill", .4)])
    p.part("E-lead-B", lead=[("horn", 0, .85)], duet=[("horn", 0, .6)], counter=[("flute", 77, .5)], pad=STR, drums=step + [("timp", "6..4..")], bass=("7-----", LOW), end=[("harp", .5)])
    p.part("E-lead-A", lead=[("flute", 0, .75), ("vln", 0, .75)], duet=[("clar", 0, .55)], drums=step, bass=("7.56.5", LOW_S), ost=[("vla_s", 60, .6, "abcacb")], arp=[("harp", 62, .5, 6)], brass=[("horn_s", 58, .55, "7..5..")])
    p.part("E-lead-B", lead=[("vln", 0, .9), ("horn", -1, .75), ("oboe", 0, .5)], pad=[("vla", 62, .5), ("vlc", 52, .5, 1)], drums=step + [("timp", "7..5.4"), ("bass", "6.....")], bass=("7--6--", LOW), choir=.35, arp=[("harp", 62, .5, 6)], start=[("crash", .5)])
    return p.s.done(room=2.3)


def e_calm():
    p = Piece(40, 3, 72, 15); harp = [("harp", 64, .5, 6)]
    p.part("E-calm-A", lead=[("flute", 0, .6)], arp=harp, pad=[("vla", 62, .28)], start=[("chimes", .5)])
    p.part("E-calm-A", lead=[("solo", 0, .65)], arp=harp, pad=[("vla", 62, .32), ("vlc", 52, .35, 1)], choir=.22, bells=[("glock", 84, .25, 2)])
    p.part("E-calm-B", lead=[("oboe", 0, .6)], duet=[("clar", 0, .45)], counter=[("horn", 57, .35)], arp=harp, pad=STR, bass=("5--", LOW), end=[("harp", .4)])
    p.part("E-calm-A", lead=[("clar", 0, .6), ("flute", 1, .25)], arp=harp, pad=[("vln", 74, .28), ("vla", 62, .3)], choir=.25, start=[("chimes", .4)])
    p.part("E-calm-B", lead=[("vln", 0, .6)], counter=[("flute", 79, .35)], arp=harp, pad=[("vla", 60, .35), ("vlc", 52, .4, 1)], bass=("5--", LOW), choir=.25, end=[("harp", .4)])
    return p.s.done(room=3.4)


def e_glade():
    p = Piece(32, 6, 112, 16); harp = [("harp", 62, .5, 6)]
    p.part("E-lead-A", lead=[("clar", 0, .55)], arp=harp, start=[("chimes", .5)])
    p.part("E-lead-B", lead=[("flute", 0, .6)], arp=harp, pad=[("vla", 62, .3), ("vlc", 52, .35, 1)], choir=.22)
    p.part("E-lead-A", lead=[("vla", 0, .65)], counter=[("oboe", 74, .4)], arp=harp, pad=[("vln", 74, .25)], bass=("5-----", LOW), bells=[("glock", 84, .25, 4)])
    p.part("E-lead-B", lead=[("solo", 0, .65)], duet=[("flute", 0, .35)], arp=harp, pad=STR, bass=("5-----", LOW), choir=.25, end=[("harp", .4)])
    return p.s.done(room=3.2)


def e_sneak():
    p = Piece(24, 4, 84, 17); leaf = [("marimba", 64, .35, "a..b.c../.b..a..c"), ("vlc_p", 50, .5, "a.....b.")]; soft = [("hand", "3..2..2."), ("cabasa", "2.2.2.2.")]
    p.part("E-war-A", silent=True, ost=leaf, trem=[("vla_t", 64, .25)], bass=("5.......", [("cb_p", 0, .8)]), drums=soft)
    p.part("E-war-A", lead=[("clar", -1, .55)], ost=leaf, trem=[("vln_t", 76, .22)], bass=("5.......", [("cb_p", 0, .8)]), drums=soft, bells=[("glock", 84, .22, 2)])
    p.part("E-war-B", lead=[("flute", -1, .55)], ost=leaf, arp=[("harp", 64, .3, 4)], trem=[("vla_t", 62, .28)], bass=("5.......", [("cb", 0, .5)]), drums=soft, end=[("swell", .3)])
    return p.s.done(room=3.0)


def e_win():
    p = Piece(10, 6, 190, 18)
    p.part("E-lead-B", lead=[("vln", 0, .9), ("tpt", 0, .55), ("horn", -1, .85)], duet=[("horn", 0, .6)], pad=[("vla", 62, .6), ("vlc", 52, .6, 1)], arp=[("harp", 64, .6, 12)], bass=("8--7--", LOW), drums=[("hand", "6.46.4"), ("timp", "7..5..")], choir=.5, bells=[("glock", 84, .35, 1)], start=[("crash", .7)], end=[("timp_r", .7), ("harp", .7)])
    p.s.hit("crash", 48, .8); p.final("E", [("horn", 62, .8), ("vln", 78, .8), ("vla", 64, .7), ("flute", 81, .6), ("choir", 64, .55), ("tpt", 72, .5)], 11, [("cb", 36, .9), ("vlc", 40, .8), ("timp_r", 41, .6)])
    return p.s.done(False, 3.0)


def e_lose():
    p = Piece(10, 6, 104, 19)
    p.part("E-lead-A", lead=[("solo", -1, .7)], arp=[("harp", 58, .4, 3)], pad=[("vla", 60, .35), ("vlc", 50, .4, 1)], bass=("6-----", [("cb", 0, .7)]), choir=.25, bars=8)
    p.final("Em", [("vla", 59, .45), ("vln", 71, .35), ("clar", 64, .4)], 10, [("cb", 36, .7), ("vlc", 40, .6), ("harp", 40, .5)])
    return p.s.done(False, 3.4)


# --- the dead: organ, low choir, bells, bones, a fiddle that will not rest --------------------------------------------------
def n_town():
    p = Piece(40, 4, 76, 21)
    p.part("N-lead-A", lead=[("organ_q", 0, .8)], pad=[("organ_q", 58, .5, 3)], bass=("7-------", [("organ_q", 0, .6), ("cb", 0, .5)]), bells=[("bell", 60, .4, 2)], start=[("gong", .4)])
    p.part("N-lead-A", lead=[("vlc", 0, .8), ("bsn", -1, .5)], pad=[("organ_q", 58, .45, 3), ("vla", 60, .4)], bass=("7-------", LOW), choir=.4, ost=[("harp", 60, .4, "a.b.c.b.")], drums=[("bass", "5......."), ("timp", "5.....3.")])
    p.part("N-lead-B", lead=[("solo", 0, .8)], counter=[("clar", 62, .45)], pad=STR, bass=("7-------", LOW), choir=.35, ost=[("harp", 60, .45, "abcbCbcb")], end=[("swell", .7), ("timp_r", .6)])
    p.part("N-lead-A", lead=[("organ", 0, .8), ("vln", 0, .8), ("horn", -1, .7)], pad=[("organ", 58, .5, 3), ("vla", 62, .5)], bass=("8---7---", [("organ", 0, .7), ("cb", 0, .9), ("tuba", 0, .6)]), brass=[("tbn", 53, .6, "8---7---")], drums=[("timp", "8...5.5."), ("bass", "7...5...")], choir=.6, start=[("crash", .7), ("gong", .5)])
    p.part("N-lead-B", lead=[("oboe", 0, .65)], pad=[("vla_t", 60, .3), ("vlc", 50, .4, 1)], ost=[("harp", 60, .4, "a.b.c.b.")], bass=("6-------", LOW), choir=.3, bells=[("bell", 60, .35, 2)])
    return p.s.done(room=3.4)


def n_battle():
    p = Piece(64, 3, 208, 22); waltz = ("8..", LOW_S + [("tuba_s", 0, .5)]); pah = [("vla_s", 60, .7, ".bb"), ("vln_s", 68, .55, ".cc")]; bone = [("bass", "7.."), ("snare", ".33/.3333")]
    p.part("N-war-A", lead=[("solo", 0, .95)], bass=("8..", [("vlc_p", 0, .8), ("cb_p", 0, .9)]), ost=pah[:1] + [("marimba", 72, .45, "abcbcb")], drums=bone[:1], start=[("gong", .5)])
    p.part("N-war-A", lead=[("vln", 0, .9), ("clar", 0, .55)], duet=[("oboe", 0, .5)], bass=waltz, ost=pah + [("marimba", 72, .5, "abcbcb")], drums=bone + [("timp", "7.4")], brass=[("tbn_s", 52, .55, "8..")], start=[("crash", .7)], end=[("swell", .7)])
    p.part("N-war-B", lead=[("tpt", 0, .7), ("horn", -1, .85)], duet=[("horn", 0, .6)], bass=waltz, ost=pah, pad=[("organ", 58, .4, 3)], drums=bone + [("timp", "7.4")], choir=.5, bells=[("glock", 84, .3, 2)], start=[("crash", .8)], end=[("timp_r", .7)])
    p.part("N-war-A", lead=[("organ", 0, .75), ("vln", 0, .85), ("tbn", -1, .7)], bass=waltz, ost=pah + [("marimba", 72, .5, "abcbcb")], drums=[("bass", "8.5"), ("giant", "7.55/7555"), ("timp", "8.5")], choir=.6, start=[("crash", .9), ("gong", .5)])
    p.part("N-war-B", lead=[("solo", 0, .9), ("picc", 1, .4)], trem=[("vla_t", 62, .45), ("vlc_t", 50, .5)], bass=("8..", [("cb_s", 0, .9)]), drums=bone, bells=[("bell", 60, .35, 2)], end=[("fill", .7), ("swell", .6)])
    return p.s.done(room=2.7)


def n_siege():
    p = Piece(32, 4, 126, 23); ham = [("giant", "9...7.7."), ("bass", "8..5..8."), ("anvil", "....4...")]; low = [("vlc_s", 46, .95, "aaaabaac"), ("vla_s", 58, .75, "a.aab.ac")]; b = ("8.8888.8", LOW_S + [("tuba_s", 0, .5)])
    p.part("N-lead-B", silent=True, ost=low, bass=b, drums=ham, brass=[("tbn", 48, .85, "9------./7--.9--.")], trem=[("vln_t", 70, .4)], start=[("gong", .8)], up=-3, end=[("swell", .7)])
    p.part("N-lead-A", lead=[("tbn", -1, .9), ("horn", -1, .8), ("tuba", -2, .6)], ost=low + [("vln_s", 72, .6, "abcbabcb")], bass=b, drums=ham + [("snare", "..5...55")], choir=.6, start=[("crash", .8)])
    p.part("N-lead-B", lead=[("vln", 0, .95), ("tpt", 0, .6)], duet=[("horn", 0, .7)], ost=low, bass=b, drums=ham + [("timp", "8..5..5.")], pad=[("organ", 58, .45, 3)], start=[("crash", .8)], end=[("timp_r", .8)])
    p.part("N-lead-A", lead=[("organ", 0, .8), ("tpt", 0, .75), ("horn", -1, .85)], ost=low + [("vln_s", 74, .7, "abcAcbab")], bass=b, drums=ham + [("snare", "4.444.55"), ("timp", "8..5..5.")], brass=[("tbn", 52, .75, "9---8---")], choir=.7, start=[("crash", 1), ("gong", .6)], end=[("fill", .8)])
    return p.s.done(room=3.0)


def n_march():
    p = Piece(24, 4, 80, 24); tread = [("bass", "9.....6.6......."), ("snare", "..3.....4...4444"), ("timp", "7...5.5.")]
    p.part("N-lead-A", lead=[("bsn", -1, .75), ("tbn", -1, .55)], bass=("8---7---", LOW + [("tuba", 0, .6)]), drums=tread, ost=[("marimba", 64, .4, "a.a.b.a.")], bells=[("bell", 60, .4, 2)], start=[("gong", .6)])
    p.part("N-lead-A", lead=[("horn", 0, .8), ("vlc", 0, .8)], bass=("8---7---", LOW + [("tuba", 0, .6)]), drums=tread, choir=.55, pad=[("organ_q", 58, .55, 3)], brass=[("tbn_s", 50, .6, "8...6.6.")], start=[("crash", .6)], end=[("swell", .7)])
    p.part("N-lead-B", lead=[("organ", 0, .75), ("vln", 0, .8), ("tpt", 0, .5)], duet=[("horn", 0, .6)], bass=("8---7---", LOW + [("organ", 0, .6)]), drums=tread, choir=.6, brass=[("tbn", 52, .6, "8---7---")], start=[("crash", .7), ("gong", .5)], end=[("timp_r", .7)])
    return p.s.done(room=3.2)


def n_calm():
    p = Piece(24, 4, 60, 25)
    p.part("N-calm-A", lead=[("clar", 0, .5)], pad=[("organ_q", 56, .4, 3)], choir=.35, bass=("5-------", [("cb", 0, .7)]), bells=[("bell", 60, .3, 2)], start=[("gong", .3)])
    p.part("N-calm-A", lead=[("solo", 0, .6)], pad=[("vla", 60, .35), ("vlc", 50, .4, 1)], ost=[("harp", 60, .35, "a.b.c.b.")], bass=("5-------", LOW), choir=.3, drums=[("bass", "3.......")])
    p.part("N-calm-A", lead=[("vlc", 0, .7)], counter=[("oboe", 70, .4)], pad=[("vln", 72, .28), ("vla", 60, .3)], ost=[("harp", 60, .35, "abcbCbcb")], choir=.35, bass=("5-------", [("cb", 0, .7)]), start=[("chimes", .4)])
    return p.s.done(room=4.0)


def n_crypt():
    p = Piece(24, 4, 66, 26)
    p.part("N-lead-A", lead=[("choir", 0, .6)], pad=[("organ_q", 56, .35, 3)], bass=("5-------", [("organ_q", 0, .5)]), start=[("gong", .3)])
    p.part("N-lead-B", lead=[("horn", 0, .45)], trem=[("vla_t", 62, .25)], pad=[("vlc", 50, .4, 1)], bass=("5-------", LOW), choir=.3, bells=[("bell", 60, .3, 2)])
    p.part("N-lead-A", lead=[("oboe", 0, .55)], duet=[("clar", 0, .4)], ost=[("harp", 60, .35, "a.b.c.b.")], pad=[("vla", 60, .3)], choir=.3, bass=("5-------", LOW), end=[("swell", .3)])
    return p.s.done(room=4.0)


def n_sneak():
    p = Piece(32, 3, 92, 27); bone = [("marimba", 66, .4, "a..b.c/.b.a.."), ("vlc_p", 50, .5, "a.b")]
    p.part("N-war-A", silent=True, ost=bone, trem=[("vlc_t", 48, .3)], bass=("5..", [("cb_p", 0, .8)]), drums=[("bass", "3../....")], bars=8, start=[("gong", .3)])
    p.part("N-war-A", lead=[("bsn", -1, .6)], ost=bone, trem=[("vln_t", 74, .22)], bass=("5..", [("cb_p", 0, .8)]), bells=[("glock", 84, .25, 4)])
    p.part("N-war-B", lead=[("clar", -1, .55)], ost=bone, trem=[("vla_t", 62, .3)], choir=.25, bass=("5--", [("cb", 0, .5)]), end=[("swell", .3)])
    return p.s.done(room=3.6)


def n_win():
    p = Piece(10, 4, 92, 28)
    p.part("N-lead-A", lead=[("organ", 0, .85), ("tpt", 0, .7), ("horn", -1, .85)], pad=[("organ", 58, .5, 3), ("vln", 72, .6)], bass=("8---7---", [("organ", 0, .7), ("cb", 0, .9), ("tuba", 0, .7)]), brass=[("tbn", 53, .7, "8---7---")], drums=[("timp", "8..5..5."), ("bass", "8...6...")], choir=.7, start=[("crash", .8), ("gong", .6)], end=[("timp_r", .8)])
    p.s.hit("crash", 32, .9); p.s.hit("gong", 32, .9); p.final("C", [("organ", 62, .8), ("tpt", 72, .7), ("horn", 60, .8), ("tbn", 52, .8), ("choir", 62, .7), ("vln", 76, .7)], 7, [("cb", 36, .9), ("tuba", 36, .8), ("organ", 36, .8), ("timp_r", 41, .7)])
    return p.s.done(False, 3.6)


def n_lose():
    p = Piece(10, 4, 60, 29)
    p.part("N-lead-A", lead=[("organ_q", 0, .7), ("bsn", -1, .5)], bass=("6-------", [("cb", 0, .8), ("organ_q", 0, .5)]), choir=.4, drums=[("bass", "5.......")], bells=[("bell", 60, .4, 2)])
    p.final("Cm", [("organ_q", 58, .5), ("choir", 60, .5), ("vla_t", 60, .3)], 7, [("cb", 36, .8), ("vlc", 36, .6)]); p.s.hit("gong", 32, .6)
    return p.s.done(False, 4.0)


CAT = {
    "H-T10": ("Human town: The White City", h_town), "H-T11": ("Battle: Banners Forward", h_battle), "H-T12": ("Human siege: Stone and Iron", h_siege), "H-T13": ("Human march: The King's Road", h_march),
    "H-T14": ("Meadow: Evening Fields", h_calm), "H-T15": ("Meadow: Far from Home", h_walk), "H-T16": ("Human sneaking: Soft Steps", h_sneak), "H-T17": ("Human victory", h_win), "H-T18": ("Human defeat", h_lose),
    "E-T10": ("Elf town: Houses in the Crowns", e_town), "E-T11": ("Battle: Leaves like Blades", e_battle), "E-T12": ("Elf siege: The Roots Rise", e_siege), "E-T13": ("Elf march: The Green Host", e_march),
    "E-T14": ("Forest: Moon Glade", e_calm), "E-T15": ("Forest: Old Songs", e_glade), "E-T16": ("Elf sneaking: Between the Ferns", e_sneak), "E-T17": ("Elf victory", e_win), "E-T18": ("Elf defeat", e_lose),
    "N-T10": ("Necropolis town: The Black Spires", n_town), "N-T11": ("Battle: Dance of Bones", n_battle), "N-T12": ("Necropolis siege: Hammers of the Grave", n_siege), "N-T13": ("Necropolis march: They Do Not Tire", n_march),
    "N-T14": ("Graveyard: Cold Lanterns", n_calm), "N-T15": ("Graveyard: Under the Stones", n_crypt), "N-T16": ("Necropolis sneaking: Something Walks", n_sneak), "N-T17": ("Necropolis victory", n_win), "N-T18": ("Necropolis defeat", n_lose),
}
SOURCE = "Own composition; instruments: VSCO 2 Community Edition (CC0)"


def make(job):
    i, out = job; name, fn = CAT[i]; x = np.nan_to_num(fn()); sound.write(x, place(i, "ogg", out))
    return i, {"name": name, "kind": "Music", "file": i + ".ogg", "seconds": round(len(x) / SR, 2), "units": [], "source": SOURCE}


def clashes():
    """Long notes on strong beats that are not in their chord: a few give colour, many would be a mistake."""
    for n in THEMES:
        beats, ch, tune = theme(n); bad = [f"bar {int(a // beats) + 1}: {m % 12} in {sorted(ch[int(a // beats)][1])}" for a, m, d in tune if a % beats == 0 and d >= 1 and m % 12 not in ch[int(a // beats)][1]]
        if bad: print(n, bad)


if __name__ == "__main__":
    clashes()
    if len(sys.argv) < 2: sys.exit()
    out, pre = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    with ProcessPoolExecutor(4) as ex:
        for i, m in ex.map(make, [(i, out) for i in CAT if i.startswith(tuple(pre.split(",")))]):
            f = out + "/shared/audio.json"; meta = json.load(open(f)); meta[i] = m; json.dump(meta, open(f, "w"), indent=1); print(i, m["seconds"], "s", m["name"], flush=True)
