"""Generates music, horn and interface sounds (combat effects: build_effects.py, voices: build_voices.py). Run: python3 assets_src/audio/build_audio.py game/assets [id prefix]"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
from places import place
import sound

SR = 44100
rng = np.random.default_rng(11)


# --- building blocks ---------------------------------------------------------------------------------------------------
def T(d):
    return np.arange(int(d * SR)) / SR


def filt(x, lo=None, hi=None, order=2, peak=None):
    """Zero-phase Butterworth-like filter in the frequency domain. peak = [(hz, gain, width)]."""
    n = len(x)
    f = np.fft.rfftfreq(2 * n, 1 / SR) + 1e-6
    g = np.ones_like(f)
    if lo: g /= np.sqrt(1 + (lo / f) ** (2 * order))
    if hi: g /= np.sqrt(1 + (f / hi) ** (2 * order))
    for hz, gain, w in peak or []:
        g *= 1 + (gain - 1) * np.exp(-((np.log2(f / hz)) / w) ** 2)
    return np.fft.irfft(np.fft.rfft(x, 2 * n) * g)[:n]


def noise(d):
    return rng.standard_normal(int(d * SR))


def env(n, a=.005, r=.05, hold=None):
    e = np.ones(n)
    a, r = min(int(a * SR), n), min(int(r * SR), n)
    e[:a] = np.linspace(0, 1, a)
    e[n - r:] *= np.linspace(1, 0, r) ** 1.5
    return e


def saw(f, d, det=0.0):
    f = np.full(int(d * SR), f) if np.isscalar(f) else f
    ph = np.cumsum(f * 2 ** (det / 1200)) / SR + rng.random()
    return 2 * (ph % 1) - 1


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def pluck(f, d, bright=.5, damp=.996):
    """Karplus-Strong string, computed one period at a time."""
    p = max(int(SR / f), 2)
    buf = filt(rng.uniform(-1, 1, p * 4), hi=2000 + 9000 * bright)[:p]
    out, n = [], 0
    while n < d * SR:
        out.append(buf)
        buf = damp * (0.5 * buf + 0.5 * np.roll(buf, 1))
        n += p
    return np.concatenate(out)[:int(d * SR)]


def reverb(x, d=1.8, mix=.25, bright=5000, pre=.02):
    n = int(d * SR)
    out = []
    for c in range(2):
        ir = np.random.default_rng(c + 5).standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / d)
        ir = np.r_[np.zeros(int(pre * SR)), filt(ir, 150, bright, 1)]
        ir /= np.sqrt((ir ** 2).sum())
        m = 1
        while m < len(x) + len(ir): m *= 2
        s = x if x.ndim == 1 else x[:, c]
        out.append(np.r_[s, np.zeros(len(ir))] * (1 - mix) + np.fft.irfft(np.fft.rfft(s, m) * np.fft.rfft(ir, m))[:len(s) + len(ir)] * mix)
    return np.stack(out, 1)


# --- instruments -------------------------------------------------------------------------------------------------------
def kick(big=False):
    d = .5 if big else .28
    t = T(d)
    f = 45 + (150 if not big else 90) * np.exp(-t * (38 if not big else 24))
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (11 if not big else 7))) + .35 * filt(noise(d), 2500) * np.exp(-t * 180)


def snare():
    t = T(.25)
    return np.tanh(1.8 * (np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28) + .8 * filt(noise(.25), 1500, 9000) * np.exp(-t * 17)))


def hat(open_=False):
    d = .3 if open_ else .06
    return .4 * filt(noise(d), 7000) * np.exp(-T(d) * (10 if open_ else 70))


def taiko(f=62):
    t = T(1.1)
    p = 2 * np.pi * np.cumsum(f * (1 + .7 * np.exp(-t * 22))) / SR
    return np.tanh(1.7 * (np.sin(p) * np.exp(-t * 5) + .4 * np.sin(1.6 * p) * np.exp(-t * 9))) + .25 * filt(noise(1.1), 300, 1800) * np.exp(-t * 45)


def guitar(notes, d, mute=False):
    """Distorted power chord, double tracked in stereo."""
    out = []
    for side in range(2):
        x = sum(pluck(hz(n) * (1 + .0012 * (side * 2 - 1)), d, .9, .985 if mute else .9985) + .25 * saw(hz(n), d, 6 * side - 3) * (np.exp(-T(d) * 14) if mute else 1) for n in notes)
        x = np.tanh(9 * filt(x, 110, 5000, 1))
        x = np.tanh(2.0 * filt(x, 90, 4300, 3, [(130, 1.6, .5), (750, .55, .6), (2400, 1.7, .5)]))
        out.append(x * env(len(x), .002, .03) * (np.exp(-T(d) * 9) if mute else 1))
    return np.stack(out, 1)


def bass(n, d):
    return np.tanh(2.5 * filt(saw(hz(n), d) + .7 * np.sin(2 * np.pi * hz(n) * T(d)), 35, 900)) * env(int(d * SR), .004, .04)


def strings(n, d, a=.25):
    x = sum(saw(hz(n), d, c) for c in (-9, -4, 0, 5, 10))
    vib = 1 + .06 * np.sin(2 * np.pi * 5.3 * T(d))
    return .3 * filt(x, 120, 2600, 1) * vib * env(len(x), a, min(.4, d / 2))


def brass(n, d):
    x = sum(saw(hz(n), d, c) for c in (-6, 0, 6))
    lo, hi = filt(x, 80, 700), filt(x, 80, 3200, 1)
    k = np.clip(T(d) / .09, 0, 1) * np.exp(-T(d) * .5)
    return .45 * np.tanh(lo * (1 - k) + hi * k) * env(len(x), .035, .12)


def choir(n, d, vowel="o"):
    vib = hz(n) * (1 + .006 * np.sin(2 * np.pi * 4.8 * T(d) + rng.random() * 6))
    x = sum(saw(vib, d, c) for c in (-14, -5, 4, 13)) + .3 * filt(noise(d), 800, 4000)
    form = {"o": [(420, 9, .28), (800, 7, .25), (2700, 2, .3)], "a": [(700, 9, .28), (1150, 7, .25), (2800, 2.5, .3)]}[vowel]
    return .10 * filt(x, 120, 3600, 2, form) * env(len(x), .18, min(.5, d / 2))


def flute(n, d):
    t = T(d)
    p = 2 * np.pi * np.cumsum(hz(n) * (1 + .005 * np.sin(2 * np.pi * 5 * t) * np.clip(t * 3, 0, 1))) / SR
    return (.5 * np.sin(p) + .14 * np.sin(2 * p) + .06 * np.sin(3 * p) + .05 * filt(noise(d), 1500, 6000)) * env(len(t), .06, .12)


def harp(n, d=1.6):
    return pluck(hz(n), d, .35, .9975) * env(int(d * SR), .002, .3)


class Mix:
    def __init__(self, bars, bpm, beats=4):
        self.b = 60 / bpm
        self.bars, self.beats = bars, beats
        self.len = int(bars * beats * self.b * SR)
        self.x = np.zeros((self.len + SR * 5, 2))
        self.wet = np.zeros_like(self.x)

    def add(self, beat, s, vol=1.0, pan=0.0, wet=0.0):
        i = int(beat * self.b * SR)
        if s.ndim == 1:
            s = np.stack([s * np.sqrt(.5 - pan / 2), s * np.sqrt(.5 + pan / 2)], 1) * 1.2
        n = min(len(s), len(self.x) - i)
        self.x[i:i + n] += s[:n] * vol
        if wet: self.wet[i:i + n] += s[:n] * vol * wet

    def done(self, room=2.2, drive=1.0):
        w = reverb(self.wet, room, 1.0)[:len(self.x)]
        y = self.x + w
        y[:len(y) - self.len] += y[self.len:]  # wrap tails so the track loops without a gap
        y = y[:self.len]
        y = np.tanh(y / np.percentile(np.abs(y), 99.5) * .85 * drive)
        return y / np.abs(y).max() * .89


# --- human music (key of D minor) ---------------------------------------------------------------------------------------
def stab(notes, d=.22, bite=1.0):
    """Short, hard bow strokes of a string section."""
    n = int(d * SR)
    x = sum(saw(hz(k), d, c) for k in notes for c in (-11, -4, 3, 10)) / len(notes)
    x = filt(x, 70, 3800, 1, [(300, 1.3, .6), (1400, 1.4, .5)]) + .35 * bite * filt(noise(d), 1800, 6500) * np.exp(-T(d) * 60)
    return .5 * np.tanh(x * 1.2) * np.exp(-T(d) * 9) * env(n, .006, .05)


def blast(notes, d):
    """Trombone and tuba hit: opens bright, then growls."""
    x = sum(brass(k, d) + .6 * brass(k - 12, d) for k in notes) / np.sqrt(len(notes))
    k = np.exp(-T(d) * 3)
    return np.tanh(1.6 * (x * (1 - k) * .8 + filt(np.tanh(3 * x), 90, 5200, 1) * k))


def growl(n, d):
    """Distorted low synth: weight without imitating a guitar."""
    t = T(d)
    x = saw(hz(n), d, -7) + saw(hz(n), d, 7) + .8 * np.sin(2 * np.pi * hz(n) * t)
    lo, hi = filt(x, 32, 260), filt(np.tanh(3 * x), 120, 1900, 2)
    return np.tanh(1.5 * lo + .8 * hi * np.exp(-t * 7)) * env(len(t), .004, .05)


def anvil():
    return .5 * ring([1310, 1967, 2893, 4270], 1.1, 6) + filt(noise(1.1), 3000) * np.exp(-T(1.1) * 120)


def chant(notes, d):
    """Men's choir shouting one syllable."""
    x = sum(choir(n + o, d, "a") for n in notes for o in (0, 12))
    return x * (np.exp(-T(d) * 2.2) * 1.4 + .15)


def drums_big(m, o, hits, vol=.8):
    for t, f in hits:
        m.add(o + t, taiko(f), vol, (f - 60) / 90, .35)
        m.add(o + t + .012, taiko(f * 1.07), vol * .6, (60 - f) / 90, .35)


def battle_iron():
    """Iron Tide: war drums, hammering low strings, brass blasts. 4/4 at 150."""
    m = Mix(24, 150)
    root = [38, 38, 41, 36, 38, 38, 34, 33]
    cell = [0, 0, 12, 0, 0, 10, 0, 7, 0, 0, 12, 0, 13, 12, 10, 7]
    for bar in range(24):
        o, r, part = bar * 4, root[bar % 8], bar // 8
        for k, up in enumerate(cell):
            acc = 1.0 if k in (0, 3, 6, 10, 12) else .55
            m.add(o + k / 4, stab([r + up, r + up + 12]), .75 * acc, -.3, .18)
            if part: m.add(o + k / 4, stab([r + up + 24]), .32 * acc, .4, .25)
        for k in range(8): m.add(o + k / 2, growl(r - 12, m.b * .42), .5 if k % 2 == 0 else .32)
        drums_big(m, o, [(0, 48), (.75, 62), (1.5, 48), (2.5, 62), (3, 48), (3.5, 74)] if bar % 2 == 0 else [(0, 48), (.75, 62), (1.5, 48), (2.25, 62), (2.5, 74), (3, 80), (3.25, 74), (3.5, 62), (3.75, 55)])
        if part >= 1:
            for k in (1, 3): m.add(o + k, snare(), .5, .1, .3)
            for k in range(8): m.add(o + k / 2, kick(), .38)
        if bar % 2 == 1: m.add(o + 2, anvil(), .35, .5, .5)
        if part == 0 and bar % 2 == 0 or part == 2: m.add(o, blast([r, r + 7], m.b * 1.4), .55, -.15, .4)
    # The theme: heroic, rising, answered by the low brass.
    theme = [(0, 62, 1.5), (1.5, 65, .5), (2, 69, 2), (4, 70, 1), (5, 69, 1), (6, 67, .5), (6.5, 65, .5), (7, 64, 1), (8, 65, 1.5), (9.5, 69, .5), (10, 72, 2), (12, 74, 2.5), (14.5, 72, .5), (15, 69, 1),
             (16, 74, 1.5), (17.5, 72, .5), (18, 69, 2), (20, 70, 1), (21, 72, 1), (22, 74, 2), (24, 77, 2), (26, 76, 1), (27, 74, 1), (28, 73, 2), (30, 69, 2)]
    for t, n, d in theme:
        for start, oct_, v in ((32, 0, .5), (64, 0, .5), (64, 12, .26)):
            m.add(start + t, brass(n + oct_, d * m.b * .96), v, -.2 + oct_ / 30, .45)
        m.add(64 + t, choir(n, d * m.b, "a"), .8, .25, .6)
    return m.done(2.0, 1.15)


def battle_legion():
    """Legion: 6/8 charge with shouted choir. 6 eighths a bar."""
    m = Mix(24, 232, 6)
    ch = [(38, 45, 50, 53), (34, 41, 50, 53), (36, 43, 48, 52), (33, 40, 49, 52)]
    for bar in range(24):
        o, c, part = bar * 6, ch[bar // 2 % 4], bar // 8
        for k in range(6):
            n = c[0] + (12 if k in (2, 5) else 0)
            m.add(o + k, stab([n, n + 7], .2), .85 if k in (0, 3) else .5, -.3, .2)
            if part: m.add(o + k, stab([c[1 + (k + bar) % 3] + 24], .18), .34, .35, .3)
        drums_big(m, o, [(0, 46), (2, 66), (3, 52), (5, 66)] + ([(4, 78), (4.5, 78)] if bar % 4 == 3 else []), .85)
        m.add(o, growl(c[0] - 12, m.b * 2.6), .5); m.add(o + 3, growl(c[0] - 12, m.b * 2.6), .42)
        if part >= 1:
            m.add(o, kick(True), .6); m.add(o + 3, snare(), .55, 0, .35)
        if bar % 2 == 0: m.add(o, chant(c[1:], m.b * 2.8), .85, -.1, .55)
        if bar % 2 == 1: m.add(o + 3, chant(c[1:], m.b * 1.8), .8, .1, .55); m.add(o + 5, chant(c[1:], m.b * .9), .7, .1, .5)
        if bar % 4 == 0: m.add(o, blast([c[0], c[1]], m.b * 5), .5, .1, .4); m.add(o, anvil(), .4, .5, .5)
    tune = [(0, 69, 3), (3, 67, 1), (4, 65, 1), (5, 64, 1), (6, 65, 4), (10, 62, 2), (12, 65, 3), (15, 67, 1), (16, 69, 1), (17, 70, 1), (18, 69, 6), (24, 72, 3), (27, 70, 1), (28, 69, 1), (29, 67, 1), (30, 67, 4), (34, 64, 2), (36, 69, 3), (39, 68, 3), (42, 69, 6)]
    for t, n, d in tune:
        for s, v in ((48, .5), (96, .55)):
            m.add(s + t, brass(n, d * m.b * .95), v, -.25, .45); m.add(s + t, brass(n - 12, d * m.b * .95), v * .7, .25, .45)
        m.add(96 + t, strings(n + 12, d * m.b, .05), .5, .3, .5)
    return m.done(2.4, 1.15)


def march():
    m = Mix(16, 96)
    tune = [(0, 62, 1.5), (1.5, 64, .5), (2, 65, 1), (3, 69, 1), (4, 67, 1.5), (5.5, 65, .5), (6, 64, 2), (8, 65, 1.5), (9.5, 67, .5), (10, 69, 1), (11, 74, 1), (12, 72, 1), (13, 69, 1), (14, 70, .5), (14.5, 69, .5), (15, 67, 1)]
    ch = [(50, 53, 57), (48, 52, 55), (46, 50, 53), (45, 49, 52)]
    for bar in range(16):
        o = bar * 4
        for k in (0, 2): m.add(o + k, taiko(58), .8, -.1, .3)
        for k in (1, 3): m.add(o + k, taiko(84), .45, .2, .3)
        for k in ((0, .5, 1, 1.5, 2, 2.5, 2.75, 3, 3.25, 3.5, 3.75) if bar % 2 else (0, 1, 1.5, 2, 3, 3.5)): m.add(o + k, snare(), .16 + .08 * (k % 1 == 0), .25, .25)
        c = ch[bar % 4]
        for i, n in enumerate(c): m.add(o, strings(n, m.b * 4.1), .5, i * .5 - .5, .35)
        m.add(o, bass(c[0] - 12, m.b * 1.9), .3); m.add(o + 2, bass(c[0] - 12, m.b * 1.9), .3)
        if bar >= 8:
            for i, n in enumerate(c): m.add(o, choir(n + 12, m.b * 4.1), .55, .5 - i * .5, .5)
    for rep in range(4):
        for t, n, d in tune:
            if rep in (0, 2): m.add(rep * 16 + t, brass(n - 12, d * m.b * .95), .55, -.2, .4)
            if rep in (1, 2, 3): m.add(rep * 16 + t, brass(n, d * m.b * .95), .5, .15, .4)
            if rep == 3: m.add(rep * 16 + t, brass(n - 5, d * m.b * .95), .35, -.4, .4)
    return m.done()


def sneak():
    m = Mix(12, 72)
    for bar in range(12):
        o = bar * 4
        m.add(o, strings(38 + (1 if bar % 4 == 3 else 0), m.b * 4.3, 1.0), .5, -.2, .4)
        m.add(o, taiko(44), .5, 0, .5); m.add(o + .4, taiko(44), .35, 0, .5)
        for k, n in enumerate([62, 65, 63, 57][: 2 + bar % 3]): m.add(o + 1 + k * .75, harp(n + 12), .35, .5 - k * .3, .7)
        if bar % 2: m.add(o + 1.5, strings(74 + (bar % 4 == 3), m.b * 2.2, .9), .13, .5, .8)
        for k in range(8): m.add(o + k / 2, pluck(hz(38 + (k % 4 == 3)), .2, .2, .98), .30, -.3, .2)
    return m.done(3.0, .8)


def ambient():
    m = Mix(16, 70)
    ch = [(50, 57, 62, 65), (46, 53, 58, 62), (53, 57, 60, 65), (48, 55, 60, 64)]
    for bar in range(16):
        o, c = bar * 4, ch[bar % 4]
        for i, n in enumerate(c): m.add(o, strings(n, m.b * 4.6, 1.2), .32, i * .4 - .6, .5)
        for k in range(8): m.add(o + k / 2, harp(c[[0, 2, 1, 3, 2, 3, 1, 2][k]] + 12), .3, .4 * np.sin(k), .5)
    for t, n, d in [(8, 69, 3), (11, 72, 1), (12, 70, 2), (14, 69, 1), (15, 67, 1), (16, 65, 3), (20, 67, 2), (22, 64, 2), (32, 74, 3), (35, 72, 1), (36, 70, 2), (38, 69, 2), (40, 72, 3), (43, 69, 1), (44, 67, 4), (52, 69, 2), (54, 67, 1), (55, 64, 1), (56, 62, 4)]:
        m.add(t, flute(n, d * m.b), .34, .2, .7)
    return m.done(3.2, .75)


def town():
    m = Mix(16, 112, 3)
    ch = [(50, 57, 62), (48, 55, 60), (53, 57, 60), (45, 52, 57)]
    for bar in range(16):
        o, c = bar * 3, ch[bar % 4]
        m.add(o, harp(c[0]), .55, -.2, .3)
        for k in (1, 2):
            for n in c[1:]: m.add(o + k, harp(n + 12, .6), .28, .2, .3)
        m.add(o, taiko(90), .22, -.1, .3); m.add(o + 2, hat(), .3, .4)
    for t, n, d in [(0, 74, 2), (2, 72, 1), (3, 72, 1), (4, 76, 1), (5, 79, 1), (6, 77, 2), (8, 76, .5), (8.5, 74, .5), (9, 73, 3), (12, 74, 1), (13, 77, 1), (14, 81, 1), (15, 79, 2), (17, 76, 1), (18, 77, 1), (19, 76, 1), (20, 72, 1), (21, 74, 3)]:
        m.add(t, flute(n, d * m.b * .95), .4, .1, .4); m.add(24 + t, flute(n, d * m.b * .95), .4, .1, .4); m.add(24 + t, strings(n - 12, d * m.b, .08), .3, -.3, .4)
    return m.done(1.6, .8)


# --- elves: E minor, dorian; harp, flute, fiddles, high choir, light quick drums --------------------------------------------------
def fiddle(n, d):
    t = T(d)
    x = saw(hz(n) * (1 + .006 * np.sin(2 * np.pi * 5.8 * t) * np.clip(t * 4, 0, 1)), d) + .5 * saw(hz(n), d, 6)
    return .3 * filt(x, 250, 5200, 1, [(1100, 1.6, .4), (2900, 1.5, .4)]) * env(len(t), .03, .06)


def clap_wood(f=900):
    t = T(.12)
    return (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 1.51 * t)) * np.exp(-t * 60) * .6


def elf_battle():
    """Wrath of the Wood: a galloping 6/8 with harp storms, fiddles and a high choir."""
    m = Mix(24, 250, 6)
    ch = [(40, 52, 59, 64, 67), (38, 50, 57, 62, 66), (36, 48, 55, 60, 64), (35, 47, 54, 59, 63)]
    for bar in range(24):
        o, c, part = bar * 6, ch[bar // 2 % 4], bar // 8
        for k in range(12): m.add(o + k / 2, harp(c[1 + [0, 2, 3, 1, 3, 2, 3, 2, 1, 3, 2, 1][k]] + 12, .7), .42, .5 * np.sin(k * 1.1), .3)
        for k in range(6): m.add(o + k, stab([c[1] + (12 if k in (2, 5) else 0), c[2]], .2, .6), .7 if k % 3 == 0 else .42, -.25, .2)
        drums_big(m, o, [(0, 54), (2, 84), (3, 62), (5, 84)] + ([(4, 96), (4.5, 96), (5.5, 96)] if bar % 2 else []), .62)
        for k in (1, 2.5, 4, 5.5): m.add(o + k, clap_wood(760 + 160 * (k % 2)), .3, .4, .3)
        m.add(o, bass(c[0], m.b * 2.7), .42); m.add(o + 3, bass(c[0], m.b * 2.7), .36)
        if part:
            for n in c[2:]: m.add(o, choir(n + 12, m.b * 6, "a"), .75, (n % 5) / 5 - .4, .7)
            m.add(o, kick(True), .5); m.add(o + 3, kick(), .5)
        if bar % 8 == 7: m.add(o, brass(c[1] + 12, m.b * 5.5), .5, 0, .5); m.add(o, brass(c[2] + 12, m.b * 5.5), .4, .2, .5)
    tune = [(0, 76, 2), (2, 78, 1), (3, 79, 2), (5, 76, 1), (6, 83, 3), (9, 81, 1), (10, 79, 1), (11, 78, 1), (12, 81, 2), (14, 79, 1), (15, 78, 2), (17, 74, 1), (18, 78, 6),
            (24, 79, 2), (26, 78, 1), (27, 76, 2), (29, 79, 1), (30, 84, 3), (33, 83, 1), (34, 81, 1), (35, 79, 1), (36, 78, 2), (38, 79, 1), (39, 81, 2), (41, 78, 1), (42, 75, 3), (45, 78, 3)]
    for t, n, d in tune:
        L = d * m.b * .96
        m.add(t, fiddle(n, L), .5, .2, .35)
        m.add(48 + t, fiddle(n, L), .55, .25, .35); m.add(48 + t, flute(n + 12, L), .30, -.4, .5)
        m.add(96 + t, fiddle(n, L), .5, .3, .35); m.add(96 + t, brass(n - 12, L), .5, -.25, .5); m.add(96 + t, choir(n, L, "a"), .8, 0, .7)
    return m.done(2.8, 1.1)


def elf_march():
    m = Mix(16, 104)
    ch = [(52, 59, 64, 67), (50, 57, 62, 66), (48, 55, 60, 64), (47, 54, 59, 63)]
    for bar in range(16):
        o, c = bar * 4, ch[bar % 4]
        for k, f in ((0, 58), (1.5, 88), (2, 66), (3, 88), (3.5, 96)): m.add(o + k, taiko(f), .55 if f < 70 else .32, (f - 74) / 60, .35)
        for k in range(8): m.add(o + k / 2, harp(c[[0, 2, 1, 3, 2, 3, 1, 2][k]] + 12, 1.1), .4, .5 * np.sin(k), .4)
        for i, n in enumerate(c): m.add(o, strings(n, m.b * 4.2, .3), .36, i * .4 - .6, .4)
        m.add(o, bass(c[0] - 12, m.b * 3.6), .32)
        if bar >= 8: [m.add(o, choir(n + 12, m.b * 4.2, "a"), .6, .4 - i * .3, .7) for i, n in enumerate(c[1:])]
    tune = [(0, 71, 1.5), (1.5, 74, .5), (2, 76, 2), (4, 78, 1), (5, 76, .5), (5.5, 74, .5), (6, 71, 2), (8, 72, 1.5), (9.5, 74, .5), (10, 76, 1), (11, 79, 1), (12, 78, 1.5), (13.5, 76, .5), (14, 75, 2)]
    for rep in range(4):
        for t, n, d in tune:
            m.add(rep * 16 + t, (flute if rep in (0, 2) else fiddle)(n, d * m.b * .96), .42, .15, .5)
            if rep > 1: m.add(rep * 16 + t, brass(n - 12, d * m.b * .96), .5, -.2, .5)
    return m.done(2.6)


def elf_sneak():
    m = Mix(12, 80)
    for bar in range(12):
        o = bar * 4
        m.add(o, strings(52, m.b * 4.4, 1.0), .4, -.2, .5); m.add(o, strings(59 + (bar % 4 == 2), m.b * 4.4, 1.2), .26, .3, .6)
        for k in range(8):
            if (k * 5 + bar) % 8 < 5: m.add(o + k / 2, harp([64, 71, 67, 74, 66, 78, 71, 62][(k + bar) % 8] + 12, .9), .28, .6 * np.sin(k * 2), .7)
        for k in (0, 1.75, 2.5): m.add(o + k, clap_wood(420), .28, -.4, .8)
        m.add(o, taiko(52), .38, 0, .5)
        if bar % 3 == 1: m.add(o + 1, flute(83, m.b * 1.4), .16, .5, .9); m.add(o + 2.5, flute(82, m.b * 1.4), .14, .5, .9)
    return m.done(3.4, .8)


def elf_ambient():
    m = Mix(16, 66)
    ch = [(52, 59, 66, 71), (48, 55, 64, 71), (50, 57, 66, 69), (45, 52, 64, 67)]
    r = np.random.default_rng(3)
    for bar in range(16):
        o, c = bar * 4, ch[bar % 4]
        for i, n in enumerate(c): m.add(o, strings(n, m.b * 4.7, 1.3), .26, i * .4 - .6, .5); m.add(o, choir(n + 12, m.b * 4.7, "a"), .30, .6 - i * .4, .8)
        for k in range(8): m.add(o + k / 2, harp(c[[0, 1, 2, 3, 2, 1, 3, 2][k]] + 12), .3, .5 * np.sin(k), .6)
        for _ in range(2):  # birds
            f, q = r.uniform(2600, 4200), T(.14); m.add(o + r.uniform(0, 3.5), np.sin(2 * np.pi * np.cumsum(f + 900 * np.sin(2 * np.pi * r.uniform(9, 16) * q)) / SR) * np.sin(np.pi * q / .14) * .07, 1, r.uniform(-.8, .8), 1.0)
    for t, n, d in [(4, 78, 3), (7, 76, 1), (8, 79, 2), (10, 78, 1), (11, 74, 1), (12, 76, 4), (24, 83, 3), (27, 81, 1), (28, 78, 2), (30, 76, 2), (36, 79, 2), (38, 78, 2), (40, 81, 3), (43, 78, 1), (44, 76, 4), (56, 74, 2), (58, 76, 2), (60, 71, 4)]:
        m.add(t, flute(n, d * m.b), .36, -.2, .8)
    return m.done(3.8, .75)


# --- the dead: C minor with a flat second; organ, bells, low choir, slow great drums ----------------------------------------------
def organ(n, d, full=1.0):
    t, f = T(d), hz(n)
    x = sum(a * np.sin(2 * np.pi * f * k * t + k) for k, a in ((.5, .5), (1, 1), (2, .7), (3, .35 * full), (4, .45 * full), (6, .22 * full), (8, .25 * full)))
    return .16 * x * (1 + .05 * np.sin(2 * np.pi * 6.1 * t)) * env(len(t), .02, .10)


def bell(n, d=4.0):
    f = hz(n)
    return .4 * ring([f * .5, f, f * 1.19, f * 1.5, f * 2.0, f * 2.76, f * 4.07], d, 1.1)


def wind(d):
    t = T(d)
    return filt(noise(d), 180, 700, 2) * (.55 + .45 * np.sin(2 * np.pi * .13 * t + 1)) * env(len(t), 1.0, 1.0) * .30


def dead_battle():
    """The Black Mass: a hammered organ over great drums, tolling bells and a choir of the damned."""
    m = Mix(24, 138)
    ch = [(36, 48, 51, 55), (37, 49, 53, 56), (32, 44, 48, 51), (35, 47, 50, 55)]
    run = [0, 3, 7, 12, 8, 7, 3, 7, 0, 3, 7, 12, 13, 12, 8, 7]
    for bar in range(24):
        o, c, part = bar * 4, ch[bar % 4], bar // 8
        for k, up in enumerate(run): m.add(o + k / 4, organ(c[1] + 12 + up, m.b * .27, 1.0), .5 if k % 4 else .75, .35, .35)
        for k in (0, 1.5, 2, 3, 3.5): m.add(o + k, stab([c[0], c[1], c[3] - 12], .26), .95, -.3, .25)
        for n in c: m.add(o, organ(n, m.b * 3.9, .6), .42, 0, .5)
        for k in range(8): m.add(o + k / 2, growl(c[0] - (12 if c[0] > 35 else 0), m.b * .45), .48 if k % 2 == 0 else .3)
        drums_big(m, o, [(0, 42), (1, 58), (1.5, 42), (2.5, 58), (3, 46), (3.5, 58), (3.75, 58)], .85)
        if bar % 2 == 0: m.add(o, bell(c[1] + 12), .55, -.4, .6)
        if bar % 4 == 3: m.add(o + 2, bell(c[2] + 24), .3, .5, .7)
        if part:
            for k in range(16): m.add(o + k / 4, kick(), .28)
            m.add(o + 1, snare(), .5, .1, .4); m.add(o + 3, snare(), .5, .1, .4)
            for k in ((0, 1.5, 3) if bar % 2 else (0, 2)): m.add(o + k, chant([n - 0 for n in c[1:]], m.b * 1.3), .85, 0, .6)
    tune = [(0, 60, 2), (2, 61, 1), (3, 60, 1), (4, 65, 2), (6, 63, 1), (7, 61, 1), (8, 63, 2), (10, 60, 1), (11, 56, 1), (12, 59, 3), (15, 55, 1), (16, 67, 2), (18, 68, 1), (19, 67, 1), (20, 65, 1), (21, 63, 1), (22, 61, 2), (24, 63, 1), (25, 65, 1), (26, 68, 2), (28, 67, 3), (31, 71, 1)]
    for t, n, d in tune:
        L = d * m.b * .97
        m.add(32 + t, blast([n - 12], L), .6, -.2, .45); m.add(32 + t, organ(n, L), .6, .1, .5)
        m.add(64 + t, blast([n - 12], L), .55, -.25, .45); m.add(64 + t, choir(n, L, "a"), 1.2, 0, .8); m.add(64 + t, choir(n - 12, L, "o"), 1.2, .3, .8); m.add(64 + t, organ(n + 12, L), .5, .25, .5)
    return m.done(3.4, 1.15)


def dead_march():
    """Funeral march of an army that does not tire."""
    m = Mix(16, 84)
    ch = [(36, 48, 51, 55), (32, 44, 51, 56), (37, 49, 53, 56), (31, 43, 50, 55)]
    for bar in range(16):
        o, c = bar * 4, ch[bar % 4]
        for k, f in ((0, 42), (2, 42), (3, 56), (3.5, 56)): m.add(o + k, taiko(f), .85 if f < 50 else .5, 0, .45)
        for k in (1, 2.5, 3, 3.25, 3.5, 3.75): m.add(o + k, snare(), .20, .3, .4)
        for i, n in enumerate(c): m.add(o, organ(n, m.b * 4.05, .5), .42, i * .3 - .4, .5); m.add(o, choir(n, m.b * 4.1), .8, .4 - i * .3, .7)
        m.add(o, growl(c[0] - 0, m.b * 1.8), .35); m.add(o + 2, growl(c[0] - 0, m.b * 1.8), .3)
        if bar % 2 == 0: m.add(o, bell(c[1] + 12), .5, .4, .7)
    tune = [(0, 60, 1.5), (1.5, 60, .5), (2, 63, 1), (3, 61, 1), (4, 60, 3), (7, 59, 1), (8, 61, 1.5), (9.5, 61, .5), (10, 65, 1), (11, 63, 1), (12, 62, 3), (15, 59, 1)]
    for rep in range(4):
        for t, n, d in tune:
            m.add(rep * 16 + t, brass(n - 12, d * m.b * .96), .6, -.2, .5)
            if rep: m.add(rep * 16 + t, organ(n + 12, d * m.b * .96), .4, .3, .5)
            if rep > 1: m.add(rep * 16 + t, choir(n, d * m.b, "a"), 1.0, 0, .8)
    return m.done(3.4)


def dead_sneak():
    m = Mix(12, 66)
    for bar in range(12):
        o = bar * 4
        m.add(o, organ(36, m.b * 4.2, .15), .5, 0, .5); m.add(o, choir(48 + (bar % 4 == 3), m.b * 4.3), .8, -.3, .9); m.add(o, strings(60 + (bar % 2), m.b * 4.3, 1.4), .16, .5, .9)
        for k in (0, .35): m.add(o + k, taiko(40), .5, 0, .5)
        for k, n in enumerate([72, 75, 73, 78, 71][:2 + bar % 4]): m.add(o + 1 + k * .5, ring([hz(n + 12), hz(n + 12) * 3.01], 1.4, 5) * .3, .5, .6 - k * .3, .9)
        if bar % 4 == 0: m.add(o, bell(48), .32, -.5, .9)
        for k in range(3): m.add(o + 2.6 + k * .11, clap_wood(1500 + 300 * k), .16, .7, .8)
    m.x[:m.len] += np.stack([wind(m.len / SR + .1)[:m.len], wind(m.len / SR + .1)[:m.len]], 1) * .25
    return m.done(4.0, .8)


def dead_ambient():
    m = Mix(16, 60)
    ch = [(36, 51, 55, 60), (32, 51, 56, 60), (37, 49, 56, 61), (31, 50, 55, 59)]
    for bar in range(16):
        o, c = bar * 4, ch[bar % 4]
        for i, n in enumerate(c): m.add(o, choir(n, m.b * 4.8), .9, i * .4 - .6, .9); m.add(o, organ(n, m.b * 4.6, .1), .22, .4 - i * .3, .7)
        if bar % 4 == 0: m.add(o, bell(48, 5), .4, -.3, .9)
        if bar % 4 == 2: m.add(o + 2, bell(55, 5), .22, .5, .9)
    for t, n, d in [(8, 72, 3), (11, 75, 1), (12, 73, 4), (24, 79, 2), (26, 77, 1), (27, 75, 1), (28, 74, 4), (40, 72, 2), (42, 68, 2), (44, 73, 4), (56, 75, 2), (58, 74, 2), (60, 71, 4)]:
        m.add(t, fiddle(n - 12, d * m.b), .34, .2, .9)
    m.x[:m.len] += np.stack([wind(m.len / SR + .1)[:m.len], wind(m.len / SR + .1)[:m.len]], 1) * .35
    return m.done(4.4, .75)


# --- effects --------------------------------------------------------------------------------------------------------------
def bones(k):
    r, x = np.random.default_rng(k + 40), np.zeros(int(.5 * SR))
    for i in range(7):
        at, t = int(r.uniform(0, .02 + .035 * i) * SR), T(.09)
        f = r.uniform(700, 2100); x[at:at + len(t)] += (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * r.uniform(60, 110)) * (1 if i == 0 else .5)
    return x + .5 * filt(noise(.5), 1200, 5000) * np.exp(-T(.5) * 70)


def bark(k):
    t = T(.4); f = [150, 128, 172][k]
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 26) + .6 * np.sin(2 * np.pi * f * 2.4 * t) * np.exp(-t * 45) + .7 * filt(noise(.4), 500, 2600) * np.exp(-t * 60)
    r = np.random.default_rng(k)
    for _ in range(9): i = int(r.uniform(.02, .16) * SR); x[i:i + 200] += r.uniform(.2, .6) * np.exp(-np.arange(200) / 25) * r.choice([-1, 1])
    return x


def hoof(k):
    t = T(.22); f = [96, 84, 110, 90][k]
    return np.sin(2 * np.pi * np.cumsum(f * (1 + np.exp(-t * 60))) / SR) * np.exp(-t * 32) + .3 * filt(noise(.22), 300, 1500) * np.exp(-t * 60)


def neigh():
    """A horse from the other world: a falling, trembling cry in a large space."""
    t = T(1.5)
    f = np.interp(t, [0, .12, .35, 1.0, 1.5], [520, 980, 1150, 760, 420]) * (1 + .055 * np.sin(2 * np.pi * 13 * t))
    x = sum(saw(f * q, 1.5, c) for q, c in ((1, 0), (1, 9), (.5, -7)))
    x = filt(x, 300, 5200, 1, [(1250, 3, .3), (2600, 2.4, .3)]) * (.7 + .3 * np.sin(2 * np.pi * 13 * t + 1)) + .5 * filt(noise(1.5), 1500, 6000)
    y = reverb(x * env(len(t), .05, .5), 2.4, .5)
    w = reverb(filt(noise(1.2), 200, 1400) * np.linspace(0, 1, int(1.2 * SR)) ** 2, 1.5, .5)
    n = min(len(y), len(w)); y[:n] += w[:n] * .5
    return y


def horn_elf():
    x = np.concatenate([.7 * brass(64, .35) + flute(76, .35), .7 * brass(71, .35) + flute(83, .35), .8 * brass(76, 1.4) + flute(88, 1.4)])
    return reverb(x, 2.4, .45)


def horn_dead():
    x = np.concatenate([blast([36, 37], 1.0), blast([31, 43], 1.8)])
    b = bell(36, 3.0); n = max(len(x), len(b)); return reverb(np.pad(x, (0, n - len(x))) + np.pad(b, (0, n - len(b))), 3.0, .45)


def ring(fs, d, k):
    t = T(d)
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * k * (1 + i * .35)) / (1 + i * .4) for i, f in enumerate(fs))


def horn():
    x = np.concatenate([brass(50, .5), brass(57, 1.3)])
    return reverb(x, 1.5, .35)


def ui():
    return .6 * ring([620, 930], .12, 45) + .2 * filt(noise(.12), 2000) * np.exp(-T(.12) * 200)


def capture():
    return reverb(np.concatenate([brass(62, .16), brass(66, .16), brass(69, .8)]), 1.2, .3)


# --- catalogue: id -> (name, kind, function, units that use it) --------------------------------------------------------------
ALL = ["H-U01", "H-U02", "H-U03", "H-U05"]
CAT = {
    "H-T01": ("Battle: Iron Tide", "Music", battle_iron, []), "H-T08": ("Battle: Legion", "Music", battle_legion, []), "H-T02": ("Human sneaking", "Music", sneak, []), "H-T03": ("Human war march", "Music", march, []),
    "X-T04": ("Meadow ambient", "Music", ambient, []), "H-T05": ("Human town", "Music", town, []),
    "E-T01": ("Battle: Wrath of the Wood", "Music", elf_battle, []), "E-T02": ("Elf sneaking", "Music", elf_sneak, []), "E-T03": ("Elf war march", "Music", elf_march, []), "E-T04": ("Living forest ambient", "Music", elf_ambient, []),
    "N-T01": ("Battle: The Black Mass", "Music", dead_battle, []), "N-T02": ("Necropolis sneaking", "Music", dead_sneak, []), "N-T03": ("March of the dead", "Music", dead_march, []), "N-T04": ("Graveyard ambient", "Music", dead_ambient, []),
    "E-F01": ("Elven horn", "Effects", horn_elf, []), "N-F01": ("Horn of the dead", "Effects", horn_dead, []), "X-F90": ("Ghost horse", "Effects", neigh, []),
    **{f"X-F{91 + k}": (f"Hoof {k + 1}", "Effects", (hoof, k), []) for k in range(4)}, **{f"E-F{11 + k}": (f"Bark hit {k + 1}", "Effects", (bark, k), []) for k in range(3)}, **{f"N-F{11 + k}": (f"Bone hit {k + 1}", "Effects", (bones, k), []) for k in range(3)},
    "X-F20": ("Battle horn", "Effects", horn, []), "X-F21": ("Flag captured", "Effects", capture, []), "X-F22": ("Interface click", "Effects", ui, []),
}


def make(job):
    global rng
    i, out = job
    rng = np.random.default_rng(sum(map(ord, i)))
    name, kind, fn, units = CAT[i]
    x = fn[0](*fn[1:]) if isinstance(fn, tuple) else fn()
    x = np.nan_to_num(x if x.ndim == 2 else np.stack([x, x], 1))
    if kind != "Music":
        loud = np.abs(x).max(1) > np.abs(x).max() * .003
        x = x[:len(x) - loud[::-1].argmax()]
    x = sound.level(x[:, 0]) if kind != "Music" else x * 10 ** ((sound.MUSIC_LUFS - sound.lufs(x)) / 20)
    sound.write(x, place(i, "ogg", out))
    return i, {"name": name, "kind": kind, "file": i + ".ogg", "seconds": round(len(x) / SR, 2), "units": units, "source": "Generated"}


if __name__ == "__main__":
    out, pre = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    os.makedirs(out + "/shared", exist_ok=True)
    f = out + "/shared/audio.json"
    meta = json.load(open(f)) if os.path.exists(f) else {}
    with ProcessPoolExecutor(6) as ex:
        meta.update(ex.map(make, [(i, out) for i in CAT if i.startswith(tuple(pre.split(",")))]))
    json.dump({k: v for k, v in meta.items() if k in CAT or not v["source"] == "Generated"}, open(f, "w"), indent=1)
    print(len(meta), "sounds,", sum(m["seconds"] for m in meta.values()), "seconds")
