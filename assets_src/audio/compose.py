"""Tools to write a piece section by section: tunes by hand; chords, bass, figures and second voices worked out from them.
Tune: "d5:1.5 a:.5 b | r:2": note, length in beats (kept until changed), octave (else the nearest to the note before; ' and , push it up or down).
Chords: one word a bar, "." repeats, "Em7,A7" shares a bar, "G/B" names the bass. Parts: "instrument:octave or middle note:strength[:voices]"."""
import itertools, re
import numpy as np
from score_file import Score, Track

STEP = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
KINDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "add9": (0, 4, 7, 2), "madd9": (0, 3, 7, 2), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "5": (0, 7), "aug": (0, 4, 8), "9": (0, 4, 10, 2)}
MODES = {"major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10), "dorian": (0, 2, 3, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10), "lydian": (0, 2, 4, 6, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10), "harmonic": (0, 2, 3, 5, 7, 8, 11)}
RANGE = {"vln_t": (55, 86), "vln": (55, 100), "vla": (48, 86), "vlc": (36, 74), "cb": (24, 52), "solo": (55, 98), "horn": (41, 77), "tpt": (55, 84), "tbn": (40, 71), "tuba": (26, 57), "flute": (60, 96), "oboe": (58, 88), "clar": (50, 89), "bsn": (34, 69), "picc": (74, 102), "harp": (26, 98), "glock": (76, 103), "xylo": (60, 96), "marimba": (45, 88), "organ": (30, 91), "vox": (55, 81), "vox_low": (40, 64), "bells": (55, 79), "timp": (38, 57), "piano": (24, 100), "synth": (24, 90)}


def pc(s): return (STEP[s[0].lower()] + s.count("#") - s[1:].count("b")) % 12


def chord(s):
    m = re.match(r"([A-G][#b]?)([^/]*)(?:/(.+))?$", s); root = pc(m[1]); return root, [(root + i) % 12 for i in KINDS[m[2]]], pc(m[3]) if m[3] else root


def tune(text, bar, up=0):
    out, at, prev, d = [], 0.0, 72, 1.0
    for i, b in enumerate(text.split("|")):
        for w in b.split():
            m = re.match(r"([a-gr])(#|b)?(\d)?([',]*)(?::([\d.]+))?$", w); assert m, "bad note " + w; d = float(m[5]) if m[5] else d
            if m[1] != "r":
                p = pc(m[1] + (m[2] or "")); n = p + 12 * (int(m[3]) + 1) if m[3] else min(range(p, 120, 12), key=lambda q: (abs(q - prev), q)); n += 12 * (m[4].count("'") - m[4].count(",")); prev = n; out.append((at, n + up, d))
            at += d
        assert abs(at - bar * (i + 1)) < 1e-6, f"bar {i + 1} ends at {at}, not {bar * (i + 1)}: {b}"
    return out


def fold(who, n):
    lo, hi = next((RANGE[k] for k in (who, who.split("_")[0], who.split("_")[0].rstrip("s")) if k in RANGE), (0, 127))
    while n > hi: n -= 12
    while n < lo: n += 12
    return n


def rub(n, pcs): return any((n - q) % 12 in (1, 11) for q in pcs)


def names(parts): # "vln:74:.5:2" -> who, middle or octave, strength, voices
    for p in parts.split(): w = p.split(":"); yield w[0], int(w[1]) if len(w) > 1 else 0, float(w[2]) if len(w) > 2 else .6, int(w[3]) if len(w) > 3 else 1


class Piece:
    def __init__(self, bpm, bar=4, key="C major", seed=1, title=""):
        self.bpm, self.bar, self.key0, self.at, self.tracks, self.parts, self.r, self.title, self.warn = bpm, bar, key, 0, {}, [], np.random.default_rng(seed), title, []; self.swells = []

    def sec(self, chords, key=None, up=0, dyn=(.8, .8)): s = Section(self, chords, key or self.key0, up, dyn); self.parts.append((s.t0, s.end)); self.at += s.n; return s

    def rest(self, beats): self.at += beats / self.bar

    def score(self):
        s = Score(self.bpm, self.at * self.bar, self.bar); s.parts = self.parts; s.tracks = [t for t in self.tracks.values() if t.notes]; s.six = getattr(self, "six", False)
        for t in s.tracks: t.points.sort(key=lambda p: p[0]); t.count()
        return s


class Section:
    def __init__(self, piece, chords, key, up, dyn):
        self.p, self.up, self.dyn, self.B = piece, up, dyn, piece.bar; k = key.split(); self.scale = sorted((pc(k[0]) + i + up) % 12 for i in MODES[k[1]]); self.ch = []; old = None
        words = chords.split()
        for i, w in enumerate(words):
            each = w.split(","); d = self.B / len(each)
            for j, c in enumerate(each):
                if c != ".": r, pcs, low = chord(c); old = ((r + up) % 12, [(q + up) % 12 for q in pcs], (low + up) % 12)
                self.ch.append((i * self.B + j * d, d, old))
        self.n = len(words); self.t0 = piece.at * self.B; self.end = self.t0 + self.n * self.B; self.mel = []; self.used = set(); self.held = {}

    def at(self, beat): return next(c for a, d, c in reversed(self.ch) if a <= beat + 1e-6)

    def add(self, who, beat, m, d, v, part="", front=False, role="harmony"):
        k = (who, front, part); t = self.p.tracks.get(k) or self.p.tracks.setdefault(k, Track(who, front, role)); a = self.t0 + beat
        if k not in self.used: self.used.add(k); t.points += [(self.t0 + .01, self.dyn[0]), (self.end - .01, self.dyn[1])]
        t.notes.append((a, m if part == "drum" else fold(who, m), d, float(np.clip(v, .03, 1.4))))

    # --- tunes ---
    def tune(self, text, parts, up=0, gain=1.0, front=True, at=0):
        """The tune, played by all the parts together. First notes of a bar, high and long notes sing out."""
        mel = [(a + at, m, d) for a, m, d in tune(text, self.B, self.up + up)]; top = max(m for _, m, _ in mel); low = min(m for _, m, _ in mel)
        for a, m, d in mel:
            if a % self.B == 0 and d >= 1 and front and (m % 12) not in self.at(a)[1]: self.p.warn.append(f"{self.p.title} bar {self.p.at - self.n + int(a // self.B) + 1}: {m % 12} over {self.at(a)[1]}")
        for i, (who, octave, v, _) in enumerate(names(parts)):
            for a, m, d in mel: self.add(who, a, m + 12 * octave, d * .985, v * gain * (.90 + .14 * (m - low) / max(top - low, 1) + (.07 if a % self.B == 0 else 0) + (.03 if d >= 2 else 0) - (.05 if d <= .5 and a % 1 else 0)), "tune", front, "lead" if front and i == 0 else "texture")
        if front: self.mel = mel
        return self

    def line(self, text, parts, up=0): return self.tune(text, parts, up, front=False) # a written second voice

    def under(self, parts, gap=3):
        """The tune in thirds and sixths below."""
        for who, octave, v, _ in names(parts):
            for a, m, d in self.mel: low = next((q for q in range(m - gap, m - 11, -1) if q % 12 in self.at(a)[1]), m - 12); self.add(who, a, low + 12 * octave, d * .97, v, "under", False, "texture")
        return self

    def counter(self, parts, step=1.0):
        """A second voice that moves where the tune rests and stands where it moves; the best way through thirds, sixths and tenths, mostly by step, against the tune's direction."""
        size = self.n * self.B; grid = np.arange(0, size, step); first = next(names(parts))[1] + self.up; sound = lambda t: next((m for a, m, d in reversed(self.mel) if a <= t + 1e-6 and t < a + d - 1e-6), None)
        starts = {round(a, 2) for a, _, _ in self.mel}; slots = [t for t in grid if t % self.B == 0 or t not in starts and sound(t) is not None or (self.B == 4 and t % 4 == 2)]; notes = range(first - 9, first + 10); cost, back = {}, []
        for i, t in enumerate(slots):
            pcs, mel, new = self.at(t)[1], sound(t), {}; strong = t % (self.B / 2) == 0; was = sound(slots[i - 1]) if i else None; row = {}
            for n in notes:
                if n % 12 not in (pcs if strong or t % 1 == 0 and step >= 1 else self.scale) and not (not strong and n % 12 in self.scale): continue
                own = (.5 + 1.5 * rub(n, pcs)) * (n % 12 not in pcs) + .02 * abs(n - first) ** 1.3
                if mel is not None: gap = abs(mel - n) % 12; own += {0: 1.6, 1: 6, 2: 2, 3: 0, 4: 0, 5: .8, 6: 1.2, 7: .6, 8: 0, 9: 0, 10: 1.5, 11: 5}[gap]
                if not cost: new[n] = own; row[n] = None; continue
                best = None
                for o, c in cost.items():
                    s = abs(n - o); go = c + own + (1.1 if s == 0 else 0 if s <= 2 else .5 if s <= 4 else 1.2 if s <= 7 else 4) + (0 if mel is None or was is None or (mel - was) * (n - o) <= 0 else .6) + (3 if mel is not None and was is not None and n != o and mel != was and abs(mel - n) % 12 in (0, 7) and abs(was - o) % 12 == abs(mel - n) % 12 else 0)
                    if best is None or go < best[0]: best = (go, o)
                new[n], row[n] = best
            cost = new; back.append(row)
        n = min(cost, key=cost.get); path = [n]
        for row in reversed(back[1:]): n = row[n]; path.append(n)
        path = path[::-1]; ends = slots[1:] + [size]; i = 0
        while i < len(slots):
            j = i
            while j + 1 < len(slots) and path[j + 1] == path[i] and slots[j + 1] % self.B: j += 1
            for who, center, v, _ in names(parts): self.add(who, slots[i], path[i] + center + self.up - first, (ends[j] - slots[i]) * .98, v * (1 if slots[i] % self.B == 0 else .92), "counter", False, "counter")
            i = j + 1
        return self

    # --- harmony ---
    def pad(self, parts, split=0):
        """Held chords led by the shortest way; tones that stay are tied. split: strikes them anew that often (beats)."""
        seats = [(who, center + self.up, v, i) for who, center, v, k in names(parts) for i in range(k)]; last = {}; run = {}
        for a, d, (root, pcs, low) in self.ch:
            used = []
            for s, (who, center, v, i) in enumerate(seats):
                old = last.get(s, center + 5 * i); same = [m for m in (last.get((s, "now")),) if m]; c = [q for q in range(center - 9, center + 13) if q % 12 in pcs]
                third = pcs[1] if len(pcs) > 1 else root; m = min(c, key=lambda q: abs(q - old) + .25 * abs(q - center - 5 * i) + (9 if q in used else 3 if q % 12 in [u % 12 for u in used] and q % 12 != root else 1.5 if q % 12 in [u % 12 for u in used] else 0) + (6 if any(abs(q - u) in (1, 13) for u in used + self.held.get(a, [])) else 0) + (2 if q % 12 == third and third in [u % 12 for u in used] else 0)); used.append(m); last[s] = m; self.held.setdefault(a, []).append(m)
                r = run.get(s)
                if r and r[1] == m and not split and a + d - r[0] <= 4 * self.B: r[2] = a + d
                else:
                    if r: self.add(who, r[0], r[1], r[2] - r[0], v, "pad")
                    run[s] = [a, m, a + d]
        for s, r in run.items(): self.add(seats[s][0], r[0], r[1], r[2] - r[0], seats[s][2], "pad")
        return self

    def tones(self, beat, center, count=3):
        pcs = self.at(beat)[1][:4]; c = [q for q in range(center - 12, center + 13) if q % 12 in pcs]; count = min(count, len(c)); i = min(range(len(c) - count + 1), key=lambda i: abs(np.mean(c[i:i + count]) - center)); return c[i:i + count]

    def _steps(self, pattern):
        pats = pattern.split("/")
        for b in range(self.n):
            p = pats[b % len(pats)]; w = self.B / len(p)
            for j, c in enumerate(p):
                if c in ".-": continue
                e = j + 1
                while e < len(p) and p[e] == "-": e += 1
                yield b * self.B + j * w, (e - j) * w, c, j * w

    def bass(self, parts, pattern="1---5---"):
        """1 the chord's lowest note, 5 its fifth, 8 octave, 3 third, w a step towards the next chord."""
        for a, d, c, on in self._steps(pattern):
            root, pcs, low = self.at(a); base = 36 + (low - 4) % 12 + 4
            if base > 47: base -= 12
            if c == "w":
                last = a + d >= self.n * self.B - .01; nxt = pcs[-1 if len(pcs) == 3 else 2] if last and len(pcs) > 2 else self.at(min(a + d, self.n * self.B - .01))[2]; goal = min((q for q in range(24, 60) if q % 12 == nxt), key=lambda q: abs(q - base)); m = min((q for q in range(goal - 3, goal + 4) if (last or q != goal) and q % 12 in self.scale), key=lambda q: abs(q - base) + abs(q - goal) + (9 if rub(q, pcs) else 0) + (9 if last and q != goal else 0))
            else: m = base + (0 if c == "1" else 12 if c == "8" else next((q for q in ((pcs[2 if c == "5" else 1] - low) % 12,)), 0) if len(pcs) > 2 else 0)
            for who, octave, v, _ in names(parts): self.add(who, a, m + 12 * octave, d * .97, v * (1 if on == 0 else .9 if on % 1 == 0 else .8), "bass", False, "bass")
        return self

    def ost(self, parts, pattern):
        """Quick figures: 1 to 6 tones of the chord upwards, n and l the neighbours of the tone before."""
        for who, center, v, _ in names(parts):
            old = None
            for a, d, c, on in self._steps(pattern):
                t = self.tones(a, center + self.up, 3)
                if c == "n": m = next(q for q in range(old + 1, old + 4) if q % 12 in self.scale)
                elif c == "l": m = next(q for q in range(old - 1, old - 4, -1) if q % 12 in self.scale)
                else: i = int(c) - 1; m = t[i % len(t)] + 12 * (i // 3)
                old = m; self.add(who, a, m, d * .9, v * (1.1 if on % (self.B if self.B == 3 else 2) == 0 else .96 if on % 1 == 0 else .82), "fig", False, "texture")
        return self

    def arp(self, parts, steps=8, shape="up", ring=1.6):
        """Broken chords for harp: up, wave or wide."""
        ways = {"up": [0, 1, 2, 3, 4, 5, 4, 2], "wave": [0, 2, 4, 5, 3, 4, 2, 1, 3, 2, 4, 1], "wide": [0, 2, 3, 5, 4, 3, 5, 2, 4, 3, 2, 1]}[shape]
        for who, center, v, _ in names(parts):
            for b in range(self.n):
                for j in range(steps):
                    a = b * self.B + j * self.B / steps; t = self.tones(a, center + self.up - 6, 3); t = t + [q + 12 for q in t]; i = ways[(j + (b % 2) * 0) % len(ways)]; self.add(who, a, t[min(i + (1 if b % 4 == 3 and j > steps // 2 else 0), 5)], ring, v * (1.12 if j == 0 else .8 + .1 * np.sin(j / steps * np.pi)), "arp", False, "texture")
        return self

    def stab(self, parts, pattern):
        """Whole chords in a rhythm; digits are strength."""
        for who, center, v, k in names(parts):
            for a, d, c, on in self._steps(pattern):
                for m in self.tones(a, center + self.up, max(k, 3) if k != 2 else 2): self.add(who, a, m, d * .93, v * int(c) / 9, "stab")
        return self

    # --- drums and effects ---
    def drum(self, who, pattern, v=1.0):
        for a, d, c, on in self._steps(pattern):
            if who == "timp": root, pcs, low = self.at(a); self.add("timp", a, 41 + ((low if on < self.B * .7 else (root + 7) % 12) - 41) % 12, 1.5, v * int(c) / 9, "timp", False, "drums")
            else: self.add(who, a, 69, 1, v * int(c) / 9, "drum", False, "drums")
        return self

    def hit(self, who, bar=0, v=.8): self.add(who, bar * self.B, 69, 1, v, "drum", False, "fx"); return self

    def swell(self, v=.6, bar=None): self.add("swell", (self.n if bar is None else bar) * self.B, 69, 1, v, "drum", False, "fx"); return self # peaks at the end of the section

    def fill(self, who="snare", beats=2, v=.8, steps=4):
        for j in range(int(beats * steps)): self.add(who, self.n * self.B - beats + j / steps, 69, .2, v * (.35 + .65 * j / (beats * steps)) * (1.1 if j % steps == 0 else .9), "drum", False, "drums")
        return self

    def roll(self, bars=1, v=.7): root = self.ch[-1][2][2]; self.add("timp_r", (self.n - bars) * self.B, 41 + (root - 41) % 12, bars * self.B, v, "roll", False, "drums"); return self

    def toll(self, v=.5, every=2, first=0):
        for b in range(first, self.n, every): self.add("bells", b * self.B, 60 + (self.at(b * self.B)[0]) % 12, 6, v, "toll", False, "fx")
        return self

    def run(self, parts, to, beats=2, steps=4):
        """A scale that rushes up (or down, from "-") into the next section's first beat."""
        down = to.startswith("-"); goal = tune(to.strip("-") + ":4", 4, self.up)[0][1]; k = int(beats * steps); walk = [goal]
        while len(walk) <= k: q = walk[-1] + (1 if down else -1); q = next(x for x in range(q, q + (4 if down else -4), 1 if down else -1) if x % 12 in self.scale); walk.append(q)
        for who, octave, v, _ in names(parts):
            for j in range(k): self.add(who, self.n * self.B - beats + j / steps, walk[k - j] + 12 * octave, 1 / steps * .97, v * (.6 + .45 * j / k), "run", False, "texture")
        return self

    def last(self, parts, beats, bar=None):
        """A final chord that rings."""
        a = (self.n - 1 if bar is None else bar) * self.B
        for who, center, v, k in names(parts):
            for m in (self.tones(a, center + self.up, k) if k > 1 else [min((q for q in range(center + self.up - 6, center + self.up + 7) if q % 12 == self.at(a)[0]), key=lambda q: abs(q - center - self.up))]): self.add(who, a, m, beats, v, "last")
        return self
