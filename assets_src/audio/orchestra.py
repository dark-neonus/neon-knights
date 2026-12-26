"""An orchestra of recorded instruments (VSCO 2 Community Edition, CC0; scripts/fetch_orchestra.py): plays a Score (score_file.py) into one hall.
Check of every instrument's pitch: python3 assets_src/audio/orchestra.py"""
import glob, json, os, re, zlib
import numpy as np
import sound
from sound import SR

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "vsco")
NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
V = "Strings/Violin Section/"; A = "Strings/Viola Section/"; C = "Strings/Cello Section/"; B = "Strings/Solo Contrabass/"; S = "Strings/Solo Violin/"
P1 = "VSCO 1 Percussion/"; D1 = P1 + "drums/"; M1 = P1 + "varMetal/"; W1 = P1 + "varWood/"
# name: files, kind (sus: held as long as written; hit: rings by itself; cut: rings, but stops soon after the note), place left -1 to right 1, depth 0 front to 1 back, low cut Hz, level, players
KIT = {
    "vln": (V + "susVib/", "sus", -.50, .25, 170, 1.0, 2), "vln_s": (V + "Spic/", "cut", -.50, .25, 170, .9, 2), "vln_t": (V + "Trem/", "sus", -.50, .30, 170, .8, 1), "vln_p": (V + "Pizz/", "cut", -.50, .25, 170, .9, 2),
    "vla": (A + "susvib/", "sus", .18, .32, 110, .9, 2), "vla_s": (A + "spic/", "cut", .18, .32, 110, .9, 2), "vla_t": (A + "trem/", "sus", .18, .35, 110, .8, 1), "vla_p": (A + "pizz/", "cut", .18, .32, 110, .9, 1),
    "vlc": (C + "susvib/", "sus", .45, .28, 55, 1.0, 2), "vlc_s": (C + "spic/", "cut", .45, .28, 55, 1.0, 2), "vlc_t": (C + "trem/", "sus", .45, .32, 55, .8, 1), "vlc_p": (C + "pizzT/", "cut", .45, .28, 55, .9, 1),
    "cb": (B + "SusVib/", "sus", .60, .38, 32, .9, 2), "cb_s": (B + "Spic/", "cut", .60, .38, 32, .9, 2), "cb_p": (B + "Pizz/", "cut", .60, .35, 32, .9, 1), "cb_t": (B + "Trem/", "sus", .60, .4, 32, .8, 1),
    "solo": (S + "Arco Vib/", "sus", -.15, .15, 180, .9, 1), "solo_s": (S + "spic/", "cut", -.15, .15, 180, .85, 1), "solo_t": (S + "Trem/", "sus", -.15, .2, 180, .8, 1), "solo_p": (S + "Pizz/", "cut", -.15, .2, 180, .85, 1),
    "harp": ("Strings/Harp/", "hit", -.62, .35, 60, .9, 1), "piano": ("Keys/Upright Nr1/", "hit", -.30, .45, 28, .8, 1),
    "horn": ("Brass/F Horn/sus/", "sus", -.32, .55, 70, .95, 1), "horns": ("Brass/F Horn/sus/", "sus", -.32, .60, 70, 1.0, 4), "horn_s": ("Brass/F Horn/stac/", "cut", -.32, .58, 70, 1.0, 3), "horn_m": ("Brass/F Horn/mute/", "sus", -.32, .6, 90, .8, 2),
    "tpt": ("Brass/Trumpet/susvib/", "sus", .22, .55, 150, .85, 1), "tpts": ("Brass/Trumpet/sus/", "sus", .22, .60, 150, .9, 3), "tpt_s": ("Brass/Trumpet/stac/", "cut", .22, .58, 150, .9, 2), "tpt_m": ("Brass/Trumpet/straightM-sus/", "sus", .22, .6, 180, .7, 1),
    "tbn": ("Brass/Tenor Trombone/sus/", "sus", .42, .58, 60, .9, 1), "tbns": ("Brass/Tenor Trombone/sus/", "sus", .42, .62, 60, 1.0, 3), "tbn_s": ("Brass/Tenor Trombone/stac/", "cut", .42, .60, 60, 1.0, 3), "tuba": ("Brass/Tuba/sus/", "sus", .52, .60, 35, .9, 1), "tuba_s": ("Brass/Tuba/stac/", "cut", .52, .60, 35, .9, 1),
    "flute": ("Woodwinds/Flute/susvib/", "sus", -.14, .42, 200, .85, 1), "flute_e": ("Woodwinds/Flute/expvib/", "sus", -.10, .35, 200, .85, 1), "flute_s": ("Woodwinds/Flute/stac/", "cut", -.14, .42, 200, .8, 1),
    "oboe": ("Woodwinds/Oboe/Vib/", "sus", .10, .42, 200, .8, 1), "oboe_s": ("Woodwinds/Oboe/Stacc/", "cut", .10, .42, 200, .8, 1), "clar": ("Woodwinds/Clarinet/susLong/", "sus", -.08, .48, 120, .85, 1), "clar_s": ("Woodwinds/Clarinet/stac/", "cut", -.08, .48, 120, .8, 1),
    "bsn": ("Woodwinds/Bassoon/vib/", "sus", .16, .48, 55, .85, 1), "bsn_s": ("Woodwinds/Bassoon/stac/", "cut", .16, .48, 55, .85, 1), "picc": ("Woodwinds/Piccolo/Sus/", "sus", -.20, .45, 400, .6, 1),
    "organ": ("Keys/Organ/Loud/", "sus", 0, .75, 30, .9, 1), "organ_q": ("Keys/Organ/Quiet/", "sus", 0, .75, 30, .9, 1),
    "vox": ("Strings/Viola Section/susvib/", "sus", 0, .85, 90, .8, 3), "vox_low": ("Strings/Cello Section/susvib/", "sus", 0, .85, 70, .8, 3), # a choir's colour: bowed strings through the shape of a mouth
    "glock": ("Percussion/Glock/", "hit", -.40, .45, 400, .5, 1), "xylo": ("Percussion/Xylo/", "hit", .38, .45, 250, .55, 1), "marimba": ("Percussion/Marimba/", "hit", .34, .40, 80, .8, 1), "bells": ("Percussion/TB_hit", "hit", -.45, .75, 90, .7, 1),
    "timp": ("Percussion/Timpani/T.*Hit", "hit", .08, .65, 40, 1.0, 1), "timp_r": ("Percussion/Timpani/Rolls/", "sus", .08, .65, 40, .9, 1),
}
BLOW = {n: n.rstrip("s") + "_s" for n in ("horn", "horns", "tpt", "tpts", "tbn", "tbns", "tuba", "vln", "vla", "vlc", "cb", "flute", "oboe", "clar", "bsn", "solo")} # short notes get the attack of these
DRUM = {  # files from quiet to loud, place, depth, level
    "snare": ([D1 + "snare/drum3_marching/snare3_%s_" % v for v in ("ppp", "pp", "p", "mp", "f", "fff")], .12, .55, .8), "field": (["Percussion/Snare2-HitNS_v%d_" % v for v in (1, 3, 5, 6)], .20, .6, .8),
    "bass": ([D1 + "bass/bdrum_%s_" % v for v in ("p", "mp", "f", "ff", "fff")], -.05, .65, 1.1), "tenor": ([D1 + "tenor/tenor_lower/tenor_%s_" % v for v in ("pp", "mp", "mf", "ff", "fff")], -.28, .55, .9), "tenor_h": ([D1 + "tenor/tenor_higher/tenorH_%s_" % v for v in ("pp", "mp", "mf", "ff", "fff")], .30, .55, .85),
    "giant": ([D1 + "other/ethnic/giant/sticks/EthnicLargeSticks_hit_%s_" % v for v in ("pp", "mp", "mf", "f", "fff")], .30, .55, 1.0), "hand": ([D1 + "other/ethnic/giant/hand/EthnicLargeHand_hit_%s_" % v for v in ("ppp", "pp", "mp", "f", "ff")], -.35, .40, .9),
    "crash": ([M1 + "Cymbals/clash/crash_hit_%s_loose" % v for v in ("pp", "mp", "ff", "fff")], .24, .65, .5), "ride": (["Percussion/susCymb1-hit_%s_" % v for v in ("pp", "mp", "f")], -.25, .6, .35), "swell": (["Percussion/susCymb1-cresc-Median", M1 + "Cymbals/susp/susp_hit_softmall_roll2_cresc"], -.20, .65, .45), "bow": (["Percussion/susCymb1-bow"], .30, .7, .3),
    "gong": ([M1 + "Gong/gong_hit_%s" % v for v in ("p", "mf", "ff")], -.10, .75, .75), "triangle": ([M1 + "triangle/1/triangle1_hit_mp"], .40, .5, .25), "chimes": ([M1 + "various/windchimes_slowDesc1"], .42, .55, .3), "belltree": (["Percussion/BellTree_Stroke"], -.40, .55, .3),
    "tamb": (["Percussion/Tamb1-Hit_v1", "Percussion/Tamb1-Hit_v2"], .45, .5, .4), "tamb_s": (["Percussion/Tamb1-Shake"], .45, .5, .35), "sleigh": ([M1 + "various/sleighbell1_hit_%s" % v for v in ("quiet", "loud_1")], .40, .45, .35), "cabasa": ([M1 + "various/cabasa_%d" % v for v in (1, 2, 3)], .45, .40, .35),
    "anvil": (["Percussion/Anvil_Hit1_v%d" % v for v in (1, 2, 3)], .48, .65, .35), "log": ([W1 + "log_drum/slitdrum1_%s_" % v for v in ("ppp", "p", "mp", "ff")], .36, .45, .6), "claves": (["Percussion/Claves1_Hit_v%d" % v for v in (1, 2, 3)], -.38, .5, .35),
}


def eq(x, lo=None, hi=None, shelves=(), peaks=()):
    """Filter along time for (n,) or (n, 2): low cut, high cut (12 dB), shelves (Hz, dB above it), peaks (Hz, octaves, dB)."""
    n = len(x); m = next(k * 2 ** e for e in range(6, 24) for k in (4, 5, 6, 7) if k * 2 ** e >= n + 1024); f = np.fft.rfftfreq(m, 1 / SR) + 1e-3; g = np.ones_like(f)
    if lo: g /= np.sqrt(1 + (lo / f) ** 6)
    if hi: g /= np.sqrt(1 + (f / hi) ** 4)
    for at, db in shelves: g *= 10 ** (db / 20 / (1 + (at / f) ** 2))
    for at, w, db in peaks: g *= 10 ** (db / 20 * np.exp(-.5 * (np.log2(f / at) / (w / 2)) ** 2))
    return np.fft.irfft(np.fft.rfft(x, m, axis=0) * (g[:, None] if x.ndim > 1 else g), m, axis=0)[:n].astype("f4")


def stereo(path):
    import subprocess
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4").reshape(-1, 2)


def pitch(x, lo=24, hi=8000):
    """Fundamental in Hz of a steady tone: first deep dip of the cumulative normalised difference (YIN)."""
    n = min(len(x), int(.30 * SR)); x = x[:n].astype(float); x = x - x.mean(); w = n // 2; top = min(int(SR / lo), w - 1)
    f = np.fft.rfft(x, 2 * n); ff = np.fft.rfft(x[:w], 2 * n); cross = np.fft.irfft(f * np.conj(ff))[:top + 1]; c = np.cumsum(np.r_[0, x ** 2])
    d = c[w] + (c[w:w + top + 1] - c[:top + 1]) - 2 * cross; d[0] = 0; m = d[1:] * np.arange(1, top + 1) / np.maximum(np.cumsum(d[1:]), 1e-12)
    a = max(int(SR / hi), 2); low = m[a:].min(); k = a + int(np.argmax(m[a:] < max(.12, low * 1.25)))
    while k + 1 < len(m) and m[k + 1] < m[k]: k += 1
    if 0 < k < len(m) - 1:
        p, q, r = m[k - 1:k + 2]; k += .5 * (p - r) / (p - 2 * q + r + 1e-12)
    return SR / (k + 1)


def loudest(x): return sound.loudest(np.pad(x, (0, -len(x) % 4096))) # a length the Fourier transform is quick with


def smooth(e, n):
    c = np.cumsum(np.r_[np.zeros(n), e, np.zeros(n)]); return (c[2 * n:] - c[:-2 * n])[:len(e)] / (2 * n)


def body(x):
    """Cuts silence in front, keeps 8 ms of the start."""
    e = smooth(np.abs(x).max(1), 110); x = x[max(int(np.argmax(e > e.max() * .06)) - 350, 0):].copy(); n = min(130, len(x)); x[:n] *= np.linspace(0, 1, n)[:, None]
    return x


def speak(x):
    """Seconds until a tone has come up to two thirds of its strength: notes start that much earlier."""
    e = smooth(np.abs(x[:int(1.2 * SR)]).mean(1), 400); return float(np.argmax(e > e.max() * .6)) / SR


def hold(x, need):
    """Makes a tone longer by crossfading a middle part over and over."""
    e = smooth(np.abs(x).max(1), 2000); live = len(e) - int(np.argmax(e[::-1] > e.max() * .35)); a, b = int(live * .25), int(live * .85); f = min(int(.35 * SR), (b - a) // 3)
    if f < 100: return x
    up = np.sin(np.linspace(0, np.pi / 2, f, dtype="f4"))[:, None]; out, have = [x[:b - f]], b - f; level = lambda y: np.sqrt((y ** 2).mean() + 1e-12); g = 1.0; fall = np.clip(level(x[b - f:b]) / level(x[a:a + f]), .8, 1.0)
    while have < need:
        seg = x[a:b - f] * g * fall; seg[:f] = seg[:f] * up + x[b - f:b] * g * up[::-1]; g *= fall; out.append(seg); have += len(seg)
    return np.concatenate(out)


def shift(x, rate, start=0, n=None):
    """Plays a sample faster or slower: cubic between the points."""
    at = np.arange(start, len(x) - 3, rate)[:n]; i = at.astype(int); t = (at - i).astype("f4")[:, None]; i = np.maximum(i, 1); a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    return b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


class Player:
    def __init__(self, name):
        self.name = name; path, self.kind, self.pan, self.depth, self.cut, self.level, self.men = KIT[name]; d, pat = path.rsplit("/", 1); self.notes = {}; rows = []
        for f in sorted(glob.glob(os.path.join(ROOT, d, "*.wav"))):
            b = os.path.basename(f)
            if pat and not re.match(pat, b): continue
            m = re.search(r"_([A-G]#?)(\d)(_|\.)", b); v = re.search(r"_v(\d)", b); word = b[:-4].split("_")[-1] if name == "harp" else re.sub("_RR.*", "", b[:-4]).split("_")[-1]
            rows.append([f, NAMES[m[1]] + 12 * int(m[2]) if m else None, int(v[1]) if v else {"pp": 1, "p": 1, "mp": 1, "mf": 2, "f": 3, "ff": 3}.get(word, 2)])
        assert rows, "missing " + path; self.seen = {}; keep = os.path.join(ROOT, ".ready", "pitch2_%s.json" % name)
        if os.path.exists(keep): self.seen = json.load(open(keep))
        else:
            for f, _, _ in rows:
                x = body(stereo(f)); m = x.mean(1); a = min(int((.10 if self.kind != "sus" else .35) * SR), len(m) // 4); self.seen[os.path.basename(f)] = float(69 + 12 * np.log2(pitch(eq(m[a:a + SR // 2], 25, 5000)) / 440))
            os.makedirs(os.path.dirname(keep), exist_ok=True); json.dump(self.seen, open(keep + str(os.getpid()), "w")); os.replace(keep + str(os.getpid()), keep)
        true = lambda f: self.seen[os.path.basename(f)]; self.shift = 0
        if rows[0][1] is not None: # which octave does this player's library call 3 or 4?
            self.votes = [round((true(f) - m) / 12) for f, m, _ in rows]; self.shift = 12 if name == "bells" else 12 * int(np.median(self.votes))
        for f, m, v in rows: self.notes.setdefault(int(round(true(f))) if m is None else m + self.shift, {}).setdefault(v, []).append(f)
        if name == "timp": self.notes = {n: v for n, v in self.notes.items() if n > 33}
        self.raw, self.tuned, self.turn = {}, {}, {}

    def _load(self, f, note):
        """A sample at even loudness, with how far it is out of tune and how long it takes to speak."""
        if f not in self.raw:
            keep = os.path.join(ROOT, ".ready", "%08x.npz" % zlib.crc32(f"{self.name}|{os.path.relpath(f, ROOT)}|{note}|6".encode()))
            if os.path.exists(keep): z = np.load(keep); self.raw[f] = (z["x"].astype("f4"), float(z["off"]), float(z["late"])); return self.raw[f]
            x = body(stereo(f)); off = self.seen[os.path.basename(f)] - note; off -= 12 * round(off / 12)
            if self.name == "bells": off = 0.0
            elif abs(off) > (1.3 if self.kind == "sus" or self.name == "glock" else .6): off = 0.0 # a wrong reading, not a wrong label
            if self.kind == "sus": x = x[:9 * SR]
            if self.name.startswith("vox"): # vowel "ah" for the women, "oh" for the men; no scratch of the bow
                x = eq(x, self.cut, 3400, peaks=[(800, .5, 11), (1150, .35, 9), (2800, .3, 8), (1800, .5, -9), (400, .6, -4)] if note > 58 else [(480, .6, 10), (820, .4, 8), (2500, .3, 6), (1500, .6, -9)])
            else: x = eq(x, self.cut)
            m = x.mean(1); k = loudest(m[:3 * SR] if self.kind == "sus" else m[:int(.7 * SR)]); x = (x * 10 ** ((-20 - k) / 20)).astype("f4"); self.raw[f] = (x, off, speak(x))
            part = keep + f".{os.getpid()}.npz"; np.savez(part, x=x.astype("f2"), off=off, late=self.raw[f][2]); os.replace(part, keep)
        return self.raw[f]

    def _pick(self, midi, hard, man):
        near = sorted(self.notes, key=lambda n: (abs(n - midi), n)); near = near[man % 2 if len(near) > 1 and abs(near[1] - midi) < 5 else 0]; layers = self.notes[near]; order = sorted(layers)
        files = layers[order[min(int(np.clip(hard, 0, .99) * len(order)), len(order) - 1)]]; k = (near, id(files)); self.turn[k] = self.turn.get(k, -1) + 1; return near, files[self.turn[k] % len(files)]

    def play(self, midi, d, vel, hard, r, legato=False, tied=False):
        """One note: list of (seconds early, samples, place). vel: loudness 0 to 1.3, hard: 0 to 1 which recorded strength; legato: slips out of the note before; tied: the next note follows at once."""
        out = []; name = self.name
        for man in range(self.men):
            near, f = self._pick(midi, hard, man); x, off, late = self._load(f, near); cents = 0 if self.men == 1 else r.normal(0, 5); rate = 2 ** ((midi - near - off + cents / 100) / 12)
            organ = name.startswith("organ"); skip = 0.0; late = min(late / rate, .16)
            if self.kind == "sus" and not organ and name != "timp_r":
                if legato: skip = late * .85
                elif d < .45: skip = late * .5
            rel = .35 if organ else .12 if tied else .22 if self.kind == "sus" else .16; need = int((d + rel) * SR) + int((late - skip) * SR); full = self.kind == "hit"
            y = shift(x, rate, int(skip * SR * rate), len(x) if full else need)
            if self.kind == "sus" and len(y) < need: y = hold(shift(x, rate, int(skip * SR * rate)), need)[:need]
            y = y.copy(); a = int((.05 if legato else .012 if skip else .001) * SR); a = min(a, len(y)); y[:a] *= np.linspace(0, 1, a, dtype="f4")[:, None] ** .7
            if not full: k = min(int(rel * SR), len(y)); y[len(y) - k:] *= np.linspace(1, 0, k, dtype="f4")[:, None] ** 1.6
            if self.kind == "sus" and hard > .62 and not organ and name != "timp_r" and not name.startswith("vox"): # loud playing is struck: a strong start, then less
                t = np.arange(len(y), dtype="f4") / SR; k = min((hard - .62) * 3, 1); y *= (1 + k * (.35 * np.exp(-t / .12) - .30 * (1 - np.exp(-t / .3))))[:, None]
            if self.kind == "sus" and d > .9 and hard <= .75 and not organ and name != "timp_r": # a long note breathes: comes in, blooms, gives way
                t = np.linspace(0, 1, len(y), dtype="f4"); y *= (.86 + .22 * np.sin(3.14159 * np.minimum(t * 1.25, 1)) ** .8)[:, None]
            if man: late -= r.uniform(-.004, .016)
            w = 0 if self.men == 1 else (man - (self.men - 1) / 2) * .16; out.append((late - skip, y * (vel ** 1.4 * self.level / self.men ** .6), np.clip(self.pan + w, -.9, .9)))
        return out


class Drums:
    kind = "drum"

    def __init__(self, name):
        pats, self.pan, self.depth, self.level = DRUM[name]; self.sets = [s for s in (sorted(glob.glob(glob.escape(os.path.join(ROOT, p)) + "*.wav")) for p in pats) if s]
        assert self.sets, "missing drum " + name; self.raw = {}; self.turn = -1; self.name = name

    def play(self, vel, hard):
        s = self.sets[min(int(np.clip(hard, 0, .99) * len(self.sets)), len(self.sets) - 1)]; self.turn += 1; f = s[self.turn % len(s)]
        if f not in self.raw:
            x = body(stereo(f)); x = x[:int(12 * SR)]; k = loudest(x.mean(1)); late = float(np.argmax(smooth(np.abs(x).mean(1), 2000))) / SR if self.name == "swell" else min(speak(x), .02); self.raw[f] = (eq(x, 28) * 10 ** ((-17 - k) / 20), late)
        x, late = self.raw[f]; k = self.turn * 5 % 7 - 3 if self.name not in ("swell", "gong", "bow", "crash") else 0 # no two hits quite alike, even from one recording
        if (f, k) not in self.raw: self.raw[f, k] = shift(x, 1 + k * .008) if k else x
        x = self.raw[f, k]; return [(late, x * vel ** 1.4 * self.level * 1.5, self.pan)] # a swell reaches its peak on its beat


def room(seconds, seed=7):
    """Impulse of a hall for each ear: a few early walls, then a tail whose highs die first."""
    r = np.random.default_rng(seed); n = int((seconds * 1.15 + .1) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2), "f4")
    for lo, hi, k in ((40, 250, 1.10), (250, 1000, 1.0), (1000, 3000, .85), (3000, 7000, .55), (7000, 14000, .32)):
        x = r.normal(size=(n, 2)); f = np.fft.rfftfreq(n, 1 / SR); g = 1 / (1 + (lo / (f + 1)) ** 6) / (1 + (f / hi) ** 6); x = np.fft.irfft(np.fft.rfft(x, axis=0) * g[:, None], n, axis=0); out += (x * np.exp(-6.9 * t / (seconds * k))[:, None]).astype("f4")
    out *= np.clip((t - .018) / .05, 0, 1)[:, None] ** .7; out /= np.sqrt((out ** 2).sum(0)); early = np.zeros((n, 2), "f4")
    for i in range(14): at = .011 + .075 * (i / 14) ** 1.2 + r.uniform(0, .006); early[int(at * SR), i % 2] += .30 * np.exp(-at * 14) * r.choice([-1, 1]); early[int((at + .0007) * SR), 1 - i % 2] += .16 * np.exp(-at * 14)
    return out + eq(early, 150, 6000)


def convolve(x, h):
    n = len(x) + len(h); m = 1 << (n - 1).bit_length(); return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(h[:, c], m), m)[:n] for c in (0, 1)], 1).astype("f4")


def peak(x):
    """True peak between the samples, linear."""
    k = 1 << 18; top = 0.0
    for a in range(0, len(x), k - 64):
        y = x[a:a + k]; top = max(top, max(float(np.abs(np.fft.irfft(np.fft.rfft(y[:, c], k), 4 * k) * 4).max()) for c in (0, 1)))
    return top


def master(y, lufs=sound.MUSIC_LUFS, top=.82):
    for _ in range(3): y = y * 10 ** ((lufs - sound.lufs(y)) / 20); m = np.abs(y).max(1) + 1e-9; y = y * (sound.limit(m, top) / m)[:, None]
    p = peak(y); return y * min(1, .83 / p)


def ride(y, loop, share):
    """The hand on the fader: takes away a share of the difference between quiet and loud parts, so that a quiet part is still heard under a battle."""
    k = SR // 4; n = len(y) // k; e = np.add.reduceat((y.astype(float) ** 2).mean(1), np.arange(0, n * k, k)); m = np.hanning(25); m /= m.sum(); db = 10 * np.log10(np.convolve(np.pad(e, 12, mode="wrap" if loop else "edge"), m, "valid") + 1e-9)
    if not loop: return y
    g = np.clip((np.percentile(db, 80) - db) * share, -4, 9); g = np.interp(np.arange(len(y)) / k, np.arange(-1, n + 1) + .5, np.r_[g[-1], g, g[0]]); return y * (10 ** (g / 20))[:, None].astype("f4")


def balance(y):
    """Peaks for eq() that bring the share of each band halfway to that of a well mixed orchestra."""
    f = np.fft.rfftfreq(8192, 1 / SR); p = sum(np.abs(np.fft.rfft(y[a:a + 8192].mean(1) * np.hanning(8192))) ** 2 for a in range(0, len(y) - 8192, 16384)); out = []
    for lo, hi, want in ((20, 80, -14), (80, 250, -5), (250, 800, -4), (800, 2500, -7.5), (2500, 6000, -13), (6000, 16000, -22)): have = 10 * np.log10(p[(f >= lo) & (f < hi)].sum() / p.sum() + 1e-9); out.append(((lo * hi) ** .5, np.log2(hi / lo), float(np.clip((want - have) * .6, -7, 4))))
    return out


def perform(score, loop=True, seconds=2.4, wet=.4, tune_db=1.5, seed=3, extra=None, calm=.5):
    """Plays a Score into the hall. Depth decides how much hall, how dull and how late a section reaches the ear. extra: ready stereo layer (LMMS synthesizers)."""
    r = np.random.default_rng(seed); beat = 60 / score.bpm; size = int(score.beats * beat * SR); x = {k: np.zeros((size + int(26 * SR), 2), "f4") for k in ("dry", "wet", "fdry", "fwet")}
    for t in score.tracks:
        if t.who == "synth": continue
        p = Drums(t.who) if t.who in DRUM else Player(t.who); blow = Player(BLOW[t.who]) if t.front and t.who in BLOW else None; pre = "f" if t.front else ""; notes = sorted(t.notes)
        dull = eq(np.eye(1, 512, 40, dtype="f4")[0], None, 15000 - 9000 * p.depth); ends = {}
        for a, _, d, _ in notes: ends.setdefault(round(a + d, 2), 0)
        starts = {round(a, 2) for a, *_ in notes}; before = {}
        for a, m, d, v in notes:
            e = t.level(a); hard = np.clip(v * (.35 + .65 * e), 0, 1); at = a * beat + r.normal(0, .004 if p.kind == "drum" else .007); vel = max(v * e * r.uniform(.93, 1.06), .04)
            if p.kind == "drum": parts = p.play(vel, hard)
            else:
                near = any(round(a + s, 2) in ends for s in (0, -.01, .01)); same = before.get(m, -9) > a - .06; solo = t.voices == 1
                parts = p.play(m, d * beat, vel, hard, r, near and solo and not same, solo and round(a + d, 2) in starts); before[m] = a + d
                if blow and d * beat < .42 and not near or blow and d * beat < .24: parts += blow.play(m, d * beat, vel * .6, hard, r)
            for late, y, pan in parts:
                i = int((at - late + .016 * p.depth) * SR)
                if i < 0: i += size if loop else 0
                if i < 0: y = y[-i:]; i = 0
                if d * beat > 1.2 and t.moves(a, a + d): y = y * np.interp(np.arange(len(y)) / SR / beat + a, *t.curve(e))[:, None].astype("f4") # louder or softer within the note
                w = np.array([np.sqrt(1 - pan * .75), np.sqrt(1 + pan * .75)], "f4") if pan or 1 else 1; y = y * w; n = min(len(y), len(x["dry"]) - i); y = y[:n]
                x[pre + "dry"][i:i + n] += y * (1 - .35 * p.depth); x[pre + "wet"][i:i + n] += y * (.25 + .75 * p.depth)
    # The tune stays above the rest where the ear follows it (450 to 4500 Hz), part by part.
    k = SR // 20; n = len(x["dry"]) // k; gain = np.ones(n); fa, fb = (np.add.reduceat(eq(x[q].mean(1), 450, 4500) ** 2, np.arange(0, n * k, k)) for q in ("fdry", "dry")); moved = []
    for a, b in score.parts:
        i, j = int(a * beat * 20), int(b * beat * 20); f, q = fa[i:j].mean(), fb[i:j].mean()
        if f < 1e-9 or f < q * 1e-4: continue
        g = np.clip(10 ** (tune_db / 20) * np.sqrt(q / f), .7, 2.4); gain[i:j] = g; moved.append(round(float(20 * np.log10(g)), 1))
    g = np.interp(np.arange(len(x["dry"])) / k, np.arange(n) + .5, np.convolve(np.pad(gain, 10, mode="edge"), np.ones(21) / 21, "valid")).astype("f4")[:, None]
    y = x["dry"] + x["fdry"] * g; h = x["wet"] + x["fwet"] * g; del x; h = eq(h, 150, 8000)
    y = y + convolve(h, room(seconds))[:len(y)] * wet
    if extra is not None: n = min(len(extra), len(y)); y[:n] += extra[:n]
    if loop: tail = y[size:]; y = y[:size].copy(); y[:len(tail)] += tail[:size]
    else: e = np.abs(y).max(1); y = y[:len(e) - int(np.argmax(e[::-1] > e.max() * .012))]; k = min(int(1.5 * SR), len(y)); y[-k:] *= np.linspace(1, 0, k, dtype="f4")[:, None]
    y = eq(np.concatenate([y[-4096:], y, y[:4096]]) if loop else y, 28, None, [(4500, 2.0)]); y = y[4096:-4096] if loop else y
    y = ride(y, loop, calm); y = eq(np.concatenate([y[-4096:], y, y[:4096]]), None, None, (), balance(y))[4096:-4096]
    return master(y), moved


def look(n):
    p = Player(n); out = []
    for m in sorted(p.notes)[::max(1, len(p.notes) // 5)]:
        y = p.play(m, .9, .8, .6, np.random.default_rng(1))[0][1].mean(1); a = int((.1 if p.kind != "sus" else .35) * SR); out.append((m, round(69 + 12 * np.log2(pitch(eq(y[a:a + SR // 2], 25, 5000)) / 440) - m, 2)))
    return f"{n:8} {min(p.notes)}-{max(p.notes)} shift {p.shift:3} off {out}"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex: print("\n".join(ex.map(look, KIT)))
    for d in DRUM: print(d, [len(s) for s in Drums(d).sets], end="; ")
