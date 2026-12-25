"""Generates music, effects and voices. Run: python3 assets_src/build_audio.py game/assets/audio [id prefix]"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np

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


def battle_fury():
    """Fury: the closest to Doom. Half-time machine groove, growling low synth, choir and brass on top."""
    m = Mix(24, 124)
    hits = [(0, 0), (.5, 0), (.75, 0), (1.5, 1), (2, 0), (2.25, 0), (2.75, 0), (3.25, 3), (3.5, 1)]
    for bar in range(24):
        o, part, r = bar * 4, bar // 8, [26, 26, 29, 27][bar // 2 % 4]
        for i, (t, up) in enumerate(hits):
            d = m.b * (.42 if i in (0, 3, 7) else .22)
            m.add(o + t, growl(r + up, d), .85); m.add(o + t, np.tanh(4 * growl(r + up + 12, d)), .20, .3 * (-1) ** i)
            m.add(o + t, kick(), .75)
            if part: m.add(o + t, stab([r + up + 24, r + up + 36], .2), .5, -.3, .2)
        m.add(o + 2, snare(), .85, 0, .4); m.add(o + 2, taiko(84), .7, 0, .4)
        for k in range(8): m.add(o + k / 2, hat(k % 4 == 3), .28, .35)
        drums_big(m, o, [(0, 44)] + ([(3, 66), (3.25, 60), (3.5, 54), (3.75, 48)] if bar % 4 == 3 else []), .8)
        if bar % 4 == 0: m.add(o, anvil(), .45, .4, .6)
        if part == 1 or part == 2:
            for n in (r + 24, r + 31, r + 36): m.add(o, chant([n], m.b * 1.9), .6, (n % 3 - 1) * .4, .6); m.add(o + 2.5, chant([n + 1], m.b * 1.3), .5, (n % 3 - 1) * .4, .6)
        if part == 2: m.add(o, blast([r + 24, r + 31], m.b * 1.4), .55, -.2, .4); m.add(o + 3.25, blast([r + 27, r + 34], m.b * .7), .5, .2, .4)
    for t, n, d in [(0, 62, 3), (3, 63, 1), (4, 62, 2), (6, 57, 2), (8, 65, 3), (11, 63, 1), (12, 62, 4), (16, 65, 2), (18, 69, 2), (20, 68, 3), (23, 65, 1), (24, 63, 4), (28, 61, 4)]:
        m.add(64 + t, brass(n, d * m.b * .96), .5, -.2, .5); m.add(64 + t, strings(n + 12, d * m.b, .06), .45, .3, .5)
    return m.done(1.7, 1.3)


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


# --- effects --------------------------------------------------------------------------------------------------------------
def ring(fs, d, k):
    t = T(d)
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * k * (1 + i * .35)) / (1 + i * .4) for i, f in enumerate(fs))


def swing(v):
    d = .32 + .03 * v
    t = T(d)
    return sum(filt(noise(d), c, c * 2.2) * np.exp(-((t - d * p) / .05) ** 2) for c, p in ((500 - 40 * v, .35), (1100, .47), (2200, .55)))


def clang(v):
    b = 1850 + 210 * v
    return .8 * ring([b, b * 1.47, b * 2.09, b * 2.71, b * 3.9], .7, 9) + 1.5 * filt(noise(.7), 2500) * np.exp(-T(.7) * 90)


def flesh(v):
    t = T(.28)
    return 1.6 * np.sin(2 * np.pi * (75 + 9 * v) * t) * np.exp(-t * 26) + filt(noise(.28), 250, 1700 + 200 * v) * np.exp(-t * 30) + .5 * filt(noise(.28), 2000, 6000) * np.exp(-((t - .03) / .02) ** 2)


def wood(v):
    t = T(.3)
    return ring([210 + 20 * v, 365, 610, 930], .3, 32) + .8 * filt(noise(.3), 300, 3000) * np.exp(-t * 60)


def bowshot(v):
    t = T(.4)
    return ring([138 + 8 * v, 277, 420], .4, 20) + .7 * filt(noise(.4), 900, 5000) * np.exp(-((t - .05) / .05) ** 2)


def arrow_hit(v):
    t = T(.25)
    return ring([320 + 30 * v, 700], .25, 40) + filt(noise(.25), 800, 4000) * np.exp(-t * 80) + .3 * np.sin(2 * np.pi * 95 * t + 3 * np.sin(2 * np.pi * 24 * t)) * np.exp(-t * 14)


def step(v, kind):
    t = T(.2)
    if kind == "grass": return .8 * filt(noise(.2), 500, 3500 + 300 * v) * (np.exp(-((t - .03) / .02) ** 2) + .6 * np.exp(-((t - .09) / .03) ** 2)) + .6 * np.sin(2 * np.pi * 80 * t) * np.exp(-t * 45)
    x = filt(noise(.2), 900, 5000) * np.exp(-t * 90) + np.sin(2 * np.pi * (120 + 10 * v) * t) * np.exp(-t * 60)
    return x if kind == "stone" else x + .35 * ring([2900 + 170 * v, 4100, 5300], .2, 35)


def horn():
    x = np.concatenate([brass(50, .5), brass(57, 1.3)])
    return reverb(x, 1.5, .35)


def ui():
    return .6 * ring([620, 930], .12, 45) + .2 * filt(noise(.12), 2000) * np.exp(-T(.12) * 200)


def capture():
    return reverb(np.concatenate([brass(62, .16), brass(66, .16), brass(69, .8)]), 1.2, .3)


# --- voices ----------------------------------------------------------------------------------------------------------------
def say(text, voice, pitch, speed, down=1.0):
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["espeak-ng", "-v", voice, "-p", str(pitch), "-s", str(speed), "-a", "180", "-w", f.name, text], check=True)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f.name, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4").astype(float)
    x = np.interp(np.arange(0, len(x), down), np.arange(len(x)), x)
    x = np.tanh(3 * filt(x, 110, 6500, 1, [(180, 1.5, .5), (2800, 1.4, .5)]) / max(np.abs(x).max(), 1e-6))
    return reverb(x, .5, .12)


def grunt(d, f0, f1, vowel, rough=.35):
    t = T(d)
    f = f0 + (f1 - f0) * (t / d) ** .7
    f = f * (1 + rough * .12 * filt(noise(d), None, 60) * 6)
    x = saw(f, d) + .5 * filt(noise(d), 500, 5000)
    form = {"a": [(720, 10, .25), (1200, 7, .22), (2600, 3, .3)], "u": [(420, 10, .3), (950, 5, .25), (2300, 2, .3)]}[vowel]
    return reverb(np.tanh(1.5 * filt(x, 140, 4500, 2, form) * .3) * env(len(t), .015, d * .55), .4, .12)


# --- catalogue: id -> (name, kind, function, units that use it) --------------------------------------------------------------
ALL = ["H-U01", "H-U02", "H-U03", "H-U05"]
CAT = {
    "H-T01": ("Battle A: Iron Tide", "Music", battle_iron, []), "H-T08": ("Battle B: Legion", "Music", battle_legion, []), "H-T09": ("Battle C: Fury", "Music", battle_fury, []), "H-T02": ("Human sneaking", "Music", sneak, []), "H-T03": ("Human war march", "Music", march, []),
    "X-T04": ("Meadow ambient", "Music", ambient, []), "H-T05": ("Human town", "Music", town, []),
    "X-F20": ("Battle horn", "Effects", horn, []), "X-F21": ("Flag captured", "Effects", capture, []), "X-F22": ("Interface click", "Effects", ui, []),
}
for v in range(3):
    for i, (n, fn, us) in enumerate([("Blade swing", swing, ["H-U01", "H-U05", "H-U02"]), ("Steel hit", clang, ["H-U05", "H-U01"]), ("Body hit", flesh, ALL), ("Shield hit", wood, ["H-U02", "H-U05"]),
                                     ("Bow shot", bowshot, ["H-U03"]), ("Arrow hit", arrow_hit, ["H-U03"])]):
        CAT[f"X-F{i * 3 + v + 1:02d}"] = (f"{n} {v + 1}", "Effects", (fn, v), us)
    for i, (k, us) in enumerate((("grass", ["H-U01", "H-U03"]), ("stone", ["H-U01"]), ("armour", ["H-U05", "H-U02"]))):
        CAT[f"X-F{23 + i * 3 + v}"] = (f"Step {k} {v + 1}", "Effects", (step, v, k), us)
LINES = ["Good day, my friend!", "For the king!", "Stay sharp.", "Hold the line!", "Charge!", "Stand with me, brother!"]
VOICES = [("en-gb", 32, 165, .92), ("en-gb-scotland", 25, 160, .9), ("en-us", 38, 170, .95)]
for i, l in enumerate(LINES):
    CAT[f"H-V{i + 1:02d}"] = (l, "Voices", (say, l, *VOICES[i % 3]), ALL)
for i in range(3):
    CAT[f"H-V{i + 11}"] = (f"Hurt {i + 1}", "Voices", (grunt, .3 + .05 * i, 190 - 15 * i, 130, "ua"[i % 2]), ALL)
    CAT[f"H-V{i + 14}"] = (f"Death {i + 1}", "Voices", (grunt, .8 + .15 * i, 230 - 20 * i, 75, "a"), ALL)
    CAT[f"H-V{i + 17}"] = (f"Attack shout {i + 1}", "Voices", (grunt, .35 + .06 * i, 170, 240 - 20 * i, "a"), ALL)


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
        x = x / np.abs(x).max() * .85
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"] + ([] if kind == "Music" else ["-ac", "1"])
                   + ["-c:a", "libvorbis", "-q:a", "5", f"{out}/{i}.ogg"], input=x.astype("<f4").tobytes(), check=True)
    src = "Generated (eSpeak NG speech, processed)" if fn is not None and isinstance(fn, tuple) and fn[0] is say else "Generated"
    return i, {"name": name, "kind": kind, "file": i + ".ogg", "seconds": round(len(x) / SR, 2), "units": units, "source": src}


if __name__ == "__main__":
    out, pre = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    os.makedirs(out, exist_ok=True)
    f = out + "/meta.json"
    meta = json.load(open(f)) if os.path.exists(f) else {}
    with ProcessPoolExecutor(6) as ex:
        meta.update(ex.map(make, [(i, out) for i in CAT if i.startswith(pre)]))
    json.dump({k: meta[k] for k in CAT if k in meta}, open(f, "w"), indent=1)
    print(len(meta), "sounds,", sum(m["seconds"] for m in meta.values()), "seconds")
