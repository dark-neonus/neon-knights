"""An orchestra of recorded instruments (VSCO 2 Community Edition, CC0; scripts/fetch_orchestra.py) that plays notes into a mix.
Check of every instrument's pitch and level: python3 assets_src/audio/orchestra.py"""
import glob, json, os, re, sys, zlib
import numpy as np
import sound
import build_audio
from build_audio import SR, T, noise, reverb, saw, hz

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "vsco")
NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
P1 = "VSCO 1 Percussion/"
# name: folder or file pattern, kind (sus: may be looped; hit: rings by itself), place left -1 to right 1, share of hall, low cut, level
KIT = {
    "vln": ("Strings/Violin Section/susVib/", "sus", -.45, .40, 170, 1.0), "vln_s": ("Strings/Violin Section/Spic/", "hit", -.45, .30, 170, .9),
    "vln_t": ("Strings/Violin Section/Trem/", "sus", -.45, .40, 170, .8), "vln_p": ("Strings/Violin Section/Pizz/", "hit", -.45, .35, 170, .9),
    "vla": ("Strings/Viola Section/susvib/", "sus", .15, .40, 110, .9), "vla_s": ("Strings/Viola Section/spic/", "hit", .15, .30, 110, .9), "vla_t": ("Strings/Viola Section/trem/", "sus", .15, .40, 110, .8),
    "vlc": ("Strings/Cello Section/susvib/", "sus", .40, .38, 55, 1.0), "vlc_s": ("Strings/Cello Section/spic/", "hit", .40, .28, 55, 1.0), "vlc_t": ("Strings/Cello Section/trem/", "sus", .40, .38, 55, .8), "vlc_p": ("Strings/Cello Section/pizzT/", "hit", .40, .32, 55, .9),
    "cb": ("Strings/Solo Contrabass/SusVib/", "sus", .50, .30, 32, .9), "cb_s": ("Strings/Solo Contrabass/Spic/", "hit", .50, .25, 32, .9), "cb_p": ("Strings/Solo Contrabass/Pizz/", "hit", .50, .28, 32, .9),
    "solo": ("Strings/Solo Violin/Arco Vib/", "sus", -.20, .42, 180, .9), "harp": ("Strings/Harp/", "hit", -.55, .42, 60, .9),
    "horn": ("Brass/F Horn/sus/", "sus", -.30, .55, 70, 1.0), "horn_s": ("Brass/F Horn/stac/", "hit", -.30, .50, 70, 1.0), "tpt": ("Brass/Trumpet/sus/", "sus", .25, .45, 150, .85), "tpt_s": ("Brass/Trumpet/stac/", "hit", .25, .42, 150, .85),
    "tbn": ("Brass/Tenor Trombone/sus/", "sus", .35, .45, 60, .95), "tbn_s": ("Brass/Tenor Trombone/stac/", "hit", .35, .42, 60, .95), "tuba": ("Brass/Tuba/sus/", "sus", .45, .42, 35, .9), "tuba_s": ("Brass/Tuba/stac/", "hit", .45, .40, 35, .9),
    "flute": ("Woodwinds/Flute/susvib/", "sus", -.12, .45, 200, .85), "flute_s": ("Woodwinds/Flute/stac/", "hit", -.12, .40, 200, .8), "oboe": ("Woodwinds/Oboe/Vib/", "sus", .10, .42, 200, .8), "oboe_s": ("Woodwinds/Oboe/Stacc/", "hit", .10, .40, 200, .8),
    "clar": ("Woodwinds/Clarinet/susLong/", "sus", -.05, .42, 120, .85), "clar_s": ("Woodwinds/Clarinet/stac/", "hit", -.05, .40, 120, .8), "bsn": ("Woodwinds/Bassoon/vib/", "sus", .18, .42, 55, .85), "bsn_s": ("Woodwinds/Bassoon/stac/", "hit", .18, .40, 55, .85),
    "picc": ("Woodwinds/Piccolo/Sus/", "sus", -.18, .45, 400, .6), "organ": ("Keys/Organ/Loud/", "sus", 0, .50, 30, .9), "organ_q": ("Keys/Organ/Quiet/", "sus", 0, .55, 30, .9),
    "glock": ("Percussion/Glock/", "hit", -.35, .45, 400, .5), "marimba": ("Percussion/Marimba/", "hit", .30, .35, 80, .8), "timp": ("Percussion/Timpani/T.*Hit", "hit", .05, .42, 40, 1.0), "timp_r": ("Percussion/Timpani/Rolls/", "sus", .05, .45, 40, .9),
}
DRUM = {  # quiet to loud
    "snare": ([P1 + "drums/snare/drum3_marching/snare3_%s_" % v for v in ("pp", "p", "mp", "f", "fff")], .15, .30, .8), "bass": ([P1 + "drums/bass/bdrum_%s_" % v for v in ("p", "mp", "f", "ff", "fff")], 0, .35, 1.1),
    "tenor": ([P1 + "drums/tenor/tenor_lower/tenor_%s_" % v for v in ("pp", "mp", "mf", "ff", "fff")], -.25, .35, .9), "giant": ([P1 + "drums/other/ethnic/giant/sticks/EthnicLargeSticks_hit_%s_" % v for v in ("pp", "mp", "mf", "f", "fff")], .30, .35, 1.0),
    "hand": ([P1 + "drums/other/ethnic/giant/hand/EthnicLargeHand_hit_%s_" % v for v in ("pp", "mp", "f", "ff")], -.35, .32, .9), "crash": ([P1 + "varMetal/Cymbals/clash/crash_hit_%s_loose" % v for v in ("mp", "ff", "fff")], .20, .45, .55),
    "swell": ([P1 + "varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc"], -.20, .45, .5), "gong": ([P1 + "varMetal/Gong/gong_hit_%s" % v for v in ("p", "mf", "ff")], -.10, .50, .8), "triangle": ([P1 + "varMetal/triangle/1/triangle1_hit_mp"], .35, .40, .3),
    "chimes": ([P1 + "varMetal/various/windchimes_slowDesc1"], .40, .50, .35), "sleigh": ([P1 + "varMetal/various/sleighbell1_hit_%s" % v for v in ("quiet", "loud_1")], .40, .35, .35), "cabasa": ([P1 + "varMetal/various/cabasa_%d" % v for v in (1, 2, 3)], .45, .30, .35), "anvil": ([P1 + "varMetal/various/brake_%s" % v for v in ("mp", "mf_1", "fff")], .45, .45, .45),
}


def filt(x, *a):
    """The same filter at a length that the Fourier transform is quick with."""
    n = len(x); m = next(k * 2 ** e for e in range(8, 24) for k in (4, 5, 6, 7) if k * 2 ** e >= n + 2048)
    return build_audio.filt(np.pad(x, (0, m - n)), *a)[:n]


def stereo(path):
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2).astype(float)


def pitch(x, lo=24, hi=8000):
    """Fundamental in Hz of a steady tone: first deep dip of the cumulative normalised difference (YIN)."""
    n = min(len(x), int(.30 * SR)); x = x[:n] - x[:n].mean(); w = n // 2
    top = min(int(SR / lo), w - 1)
    f = np.fft.rfft(x, 2 * n); ff = np.fft.rfft(x[:w], 2 * n)
    cross = np.fft.irfft(f * np.conj(ff))[:top + 1]; c = np.cumsum(np.r_[0, x ** 2])
    d = c[w] + (c[w:w + top + 1] - c[:top + 1]) - 2 * cross
    d[0] = 0; m = d[1:] * np.arange(1, top + 1) / np.maximum(np.cumsum(d[1:]), 1e-12)
    a = max(int(SR / hi), 2); low = m[a:].min()
    k = a + int(np.argmax(m[a:] < max(.12, low * 1.25)))
    while k + 1 < len(m) and m[k + 1] < m[k]: k += 1
    if 0 < k < len(m) - 1:
        p, q, r = m[k - 1:k + 2]; k += .5 * (p - r) / (p - 2 * q + r + 1e-12)
    return SR / (k + 1)


def body(x):
    """Cuts silence in front, keeps 8 ms of the start."""
    e = np.abs(x).max(1); c = np.cumsum(np.r_[np.zeros(110), e, np.zeros(110)]); e = c[220:] - c[:-220]; i = max(int(np.argmax(e > e.max() * .06)) - 350, 0)
    x = x[i:].copy(); n = min(130, len(x)); x[:n] *= np.linspace(0, 1, n)[:, None]
    return x


PITCH = {}


class Player:
    def __init__(self, name):
        self.name = name; path, self.kind, self.pan, self.hall, self.cut, self.level = KIT[name]
        d, pat = path.rsplit("/", 1); files = sorted(glob.glob(os.path.join(ROOT, d, "*.wav"))); self.notes = {}
        assert files, "missing " + path
        files = [f for f in files if re.match(pat, os.path.basename(f))] if pat else files
        rows = []
        for f in files:
            b = os.path.basename(f); m = re.search(r"_([A-G]#?)(\d)(_|\.)", b); v = re.search(r"_v(\d)", b)
            loud = int(v[1]) if v else {"p": 1, "mp": 1, "mf": 2, "f": 3}.get(b[:-4].split("_")[-1] if name == "harp" else re.sub("_RR.*", "", b[:-4]).split("_")[-1], 2)
            rows.append([f, NAMES[m[1]] + 12 * int(m[2]) if m else None, loud])
        self.named = all(r[1] is not None for r in rows); self.shift = 0
        if self.named: # which octave does this player's library call 3 or 4?
            pick = rows[::max(1, len(rows) // 9)]; seen = [self._true(r[0]) for r in pick]
            self.votes = [round((s - r[1]) / 12) for s, r in zip(seen, pick)]; self.shift = 12 * int(np.median(self.votes))
            for f, m, v in rows: self.notes.setdefault(m + self.shift, {}).setdefault(v, []).append(f)
        else:
            for f, _, v in rows: self.notes.setdefault(int(round(self._true(f))), {}).setdefault(v, []).append(f)
        if name == "timp": self.notes = {n: v for n, v in self.notes.items() if n > 33}
        self.cache, self.raw, self.turn = {}, {}, 0

    def _true(self, f):
        """Pitch heard in a file as a MIDI number; remembered on disk."""
        keep = os.path.join(ROOT, ".ready", "pitch_%s.json" % self.name)
        if self.name not in PITCH: PITCH[self.name] = json.load(open(keep)) if os.path.exists(keep) else {}
        known, k = PITCH[self.name], os.path.basename(f)
        if k not in known:
            x = body(stereo(f)).mean(1); a = min(int((.10 if self.kind == "hit" else .35) * SR), len(x) // 4)
            known[k] = float(69 + 12 * np.log2(pitch(filt(x[a:a + SR // 2], 25, 5000)) / 440)); os.makedirs(os.path.dirname(keep), exist_ok=True)
            json.dump(known, open(keep + str(os.getpid()), "w")); os.replace(keep + str(os.getpid()), keep)
        return known[k]

    def _load(self, f, note):
        """A sample in tune and at even loudness."""
        if f not in self.raw:
            keep = os.path.join(ROOT, ".ready", "%08x.npz" % zlib.crc32(f"{self.name}|{os.path.relpath(f, ROOT)}|{note}|3".encode()))
            if os.path.exists(keep):
                z = np.load(keep); self.raw[f] = (z["x"].astype(float), float(z["off"])); return self.raw[f]
            x = body(stereo(f)); got = self._true(f); off = got - note; off -= 12 * round(off / 12)
            if abs(off) > (1.3 if self.kind == "sus" or self.name == "glock" else .6): off = 0.0 # a wrong reading, not a wrong label
            m = x.mean(1); k = sound.loudest(m[:int(.7 * SR)] if self.kind == "hit" else m[:3 * SR])
            x = np.stack([filt(x[:, c], self.cut) for c in (0, 1)], 1)
            self.raw[f] = (x * 10 ** ((-20 - k) / 20), off); os.makedirs(os.path.dirname(keep), exist_ok=True); part = keep + f".{os.getpid()}.npz"
            np.savez(part, x=self.raw[f][0].astype("<f4"), off=off); os.replace(part, keep)
        return self.raw[f]

    def play(self, midi, d, vel, r):
        """One note of d seconds; vel 0 to 1.3."""
        near = min(self.notes, key=lambda n: (abs(n - midi), n)); layers = self.notes[near]; order = sorted(layers)
        f = layers[order[min(int(np.clip(vel, 0, .99) * len(order)), len(order) - 1)]]; self.turn += 1; f = f[self.turn % len(f)]
        key = (midi, f)
        if key not in self.cache:
            x, off = self._load(f, near); rate = 2 ** ((midi - near - off) / 12); at = np.arange(0, len(x) - 1, rate)
            self.cache[key] = np.stack([np.interp(at, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        x = self.cache[key]; rel = {"organ": .18, "organ_q": .3}.get(self.name, .22 if self.kind == "sus" else .30); need = int((d + rel) * SR)
        if self.kind == "sus" and len(x) < need:
            x = hold(x, need)
        n = min(need, len(x)) if self.kind == "sus" or self.name not in ("harp", "glock", "timp") else len(x)
        y = x[:n].copy(); k = min(int(rel * SR), n); y[n - k:] *= (np.linspace(1, 0, k) ** 1.6)[:, None]
        return y * vel ** 1.4 * self.level


def hold(x, need):
    """Makes a tone longer by crossfading a middle part over and over."""
    e = np.abs(x).max(1); live = len(e) - int(np.argmax(e[::-1] > e.max() * .25)); a, b = int(live * .30), int(live * .80); f = min(int(.22 * SR), (b - a) // 3)
    if f < 100: return x
    up = np.sin(np.linspace(0, np.pi / 2, f))[:, None]; out, have = [x[:b - f]], b - f
    level_a = np.sqrt((x[a:a + f] ** 2).mean() + 1e-12); level_b = np.sqrt((x[b - f:b] ** 2).mean() + 1e-12); g = 1.0
    while have < need:
        tail = x[b - f:b] * g; g2 = g * np.clip(level_b / level_a, .7, 1.0); seg = x[a:b - f] * g2; seg = seg.copy(); seg[:f] = seg[:f] * up + tail * up[::-1]
        g = g2; out.append(seg); have += len(seg)
    return np.concatenate(out)


class Choir:
    """Six synthetic singers a note, far away in the hall. No recorded or imitated voice."""
    pan, hall = 0.0, .8

    def __init__(self): self.cache = {}

    def play(self, midi, d, vel, r):
        key = (midi, round(d, 2))
        if key not in self.cache:
            n = d + .5; t = T(n); out = np.zeros((len(t), 2))
            for s in range(6):
                f = hz(midi) * 2 ** ((s - 2.5) * 5 / 1200) * (1 + .0055 * np.sin(2 * np.pi * (4.6 + s * .17) * t + s * 1.7) * np.clip(t * 1.5, 0, 1)); x = saw(f, n)[:len(t)]
                out += np.stack([x * (.35 + .13 * s), x * (1 - .13 * s)], 1)
            out += .5 * np.stack([noise(n)[:len(t)], noise(n)[:len(t)]], 1)
            form = [(650, 8, .22), (1080, 5, .2), (2650, 2.4, .25), (3300, 1.8, .2)] if midi > 59 else [(480, 8, .25), (850, 5, .22), (2500, 1.6, .25)]
            y = np.stack([filt(out[:, c], 110, 3200, 1, form) for c in (0, 1)], 1); m = len(t); a, b = int(min(.30, d * .3) * SR), int(.5 * SR); y[:a] *= (np.linspace(0, 1, a) ** 1.3)[:, None]; y[m - b:] *= (np.linspace(1, 0, b) ** 1.5)[:, None]
            self.cache[key] = y / np.sqrt((y ** 2).mean()) * .055
        return self.cache[key] * vel ** 1.2


class Bell:
    """A great bell, tolling far off."""
    pan, hall, kind = -.3, .7, "hit"

    def play(self, midi, d, vel, r):
        x = filt(build_audio.bell(midi, 5.0), 60, 3500); return np.stack([x, x], 1) * (.28 / np.abs(x).max()) * vel ** 1.3


class Drums:
    def __init__(self, name):
        pats, self.pan, self.hall, self.level = DRUM[name]
        self.sets = [s for s in (sorted(glob.glob(glob.escape(os.path.join(ROOT, p)) + "*.wav")) for p in pats) if s]; assert self.sets, "missing drum " + name; self.raw = {}; self.turn = 0; self.name = name

    def play(self, vel):
        s = self.sets[min(int(np.clip(vel, 0, .99) * len(self.sets)), len(self.sets) - 1)]; self.turn += 1; f = s[self.turn % len(s)]
        if f not in self.raw:
            x = stereo(f); x = body(x) if self.name != "swell" else x; self.raw[f] = x * 10 ** ((-17 - sound.loudest(x.mean(1))) / 20)
        return self.raw[f] * vel ** 1.4 * self.level


class Stage:
    """The mix: time in beats, one hall for all."""
    def __init__(self, bars, beats, bpm, seed=1):
        self.b, self.beats = 60 / bpm, beats; self.len = int(bars * beats * self.b * SR); self.x = np.zeros((self.len + 9 * SR, 2)); self.wet = np.zeros_like(self.x)
        self.fx, self.fwet, self.parts_at = np.zeros_like(self.x), np.zeros_like(self.x), [] # the tune, apart until the end
        self.r = np.random.default_rng(seed); self.men = {}

    def _put(self, at, y, pan, hall, front=False):
        i = max(int(at * SR), 0); y = y * np.array([np.sqrt(1 - pan * .8), np.sqrt(1 + pan * .8)]); n = min(len(y), len(self.x) - i)
        x, wet = (self.fx, self.fwet) if front else (self.x, self.wet); x[i:i + n] += y[:n] * (1 - hall * .5); wet[i:i + n] += y[:n] * hall

    def note(self, who, beat, midi, beats, vel, front=False):
        if who not in self.men: self.men[who] = Choir() if who == "choir" else Bell() if who == "bell" else Player(who)
        p = self.men[who]; slow = .035 if getattr(p, "kind", "sus") == "sus" and not who.startswith(("organ", "timp")) else 0.0
        self._put(beat * self.b - slow + self.r.normal(0, .006), p.play(midi, max(beats * self.b, .08) + slow, max(vel * self.r.uniform(.92, 1.06), .05), self.r), p.pan, p.hall, front)

    def hit(self, who, beat, vel):
        if who not in self.men: self.men[who] = Drums(who)
        p = self.men[who]; self._put(beat * self.b + self.r.normal(0, .004), p.play(max(vel * self.r.uniform(.9, 1.07), .05)), p.pan, p.hall)

    def balance(self, above=1.0):
        """Sets the tune `above` dB over everything else where the ear follows it (450 to 4500 Hz), part by part."""
        k = SR // 20; n = len(self.x) // k; gain = np.ones(n); self.was = []
        for a, b in self.parts_at:
            i, j = int(a * self.b * SR), int(b * self.b * SR); f, r = ((filt(q[i:j].mean(1), 450, 4500) ** 2).mean() for q in (self.fx, self.x))
            if f < 1e-9: continue
            g = 10 ** (above / 20) * np.sqrt(r / f); self.was.append(round(float(-20 * np.log10(g / 10 ** (above / 20))), 1)); gain[i // k:j // k] = np.clip(g, .75, 2.6)
        g = np.convolve(np.pad(gain, 10, mode="edge"), np.ones(21) / 21, "valid"); g = np.interp(np.arange(len(self.x)) / k, np.arange(n) + .5, g)[:, None]
        self.x += self.fx * g; self.wet += self.fwet * g; print("tune over the rest before balancing, dB:", self.was, flush=True)

    def done(self, loop=True, room=2.4):
        self.balance()
        y = self.x + reverb(self.wet, room, 1.0, 5500, .025)[:len(self.x)] * .55
        if loop: y[:len(y) - self.len] += y[self.len:]; y = y[:self.len]
        else:
            e = np.abs(y).max(1); y = y[:len(e) - int(np.argmax(e[::-1] > e.max() * .002))]; k = SR // 2; y[-k:] *= np.linspace(1, 0, k)[:, None]
        y = np.stack([y[:, c] + .55 * filt(y[:, c], 2600) - .22 * filt(y[:, c], 110, 260) for c in (0, 1)], 1) # air above, less thickness below
        for _ in range(3): # loudness, peaks turned down smoothly
            y = y * 10 ** ((sound.MUSIC_LUFS - sound.lufs(y)) / 20); m = np.abs(y).max(1) + 1e-9; y = y * (sound.limit(m) / m)[:, None]
        return y


def look(n):
    p = Player(n); out = []
    for m in sorted(p.notes)[::max(1, len(p.notes) // 6)]:
        y = p.play(m, .9, .8, None).mean(1); a = int((.1 if p.kind == "hit" else .35) * SR); got = 69 + 12 * np.log2(pitch(filt(y[a:a + SR // 2], 25, 5000)) / 440); out.append((m, round(got - m, 2)))
    return f"{n:8} {min(p.notes)}-{max(p.notes)} shift {p.shift:3} votes {getattr(p, 'votes', '-')} off {out}"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: print("\n".join(ex.map(look, KIT)))
    for d in DRUM: print(d, [len(s) for s in Drums(d).sets], end="; ")
