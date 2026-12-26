"""Builds every soldier's voice: picks the best take of each spoken line and cuts shouts from CC0 recordings. Run: scripts/voices.sh

A take wins if all words are understood (Whisper), it sounds like the same person as the character's other lines, and it is as strained as the mood asks for.
"""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
from places import place
from cast import CAST, NAMES, SPEAKS_FOR, scripts
from sound import SR, level, read, write

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT, TAKES = sys.argv[1], sys.argv[2]
RACES = sys.argv[3] if len(sys.argv) > 3 else "HEN"  # the voices of other races are kept as they are
CAST = {c: w for c, w in CAST.items() if "HEN"[c // 1000] in RACES}
UNIT = lambda c: SPEAKS_FOR.get(c // 10, [f"H-U{c // 10:02d}"])
WHO = lambda c: f"{NAMES[c // 10]} {'man' if c % 10 == 1 else 'woman'}"
# How loud and strained each mood should be: weight of vocal effort in the choice of a take.
STRAIN = {"Greeting": 0, "Charge": 1, "Order": .9, "Rage": 1, "Fear": 1.2, "Pain": .7, "Victory": .9, "Death": .7, "War cry": 1, "Hurt": .5, "Attack": .8}
QUICK = {"Hurt": .55, "Attack": .6}  # seconds a short shout should last


def trim(x, sr, floor=.03):
    w = sr // 100
    e = np.sqrt(np.mean(x[:len(x) // w * w].reshape(-1, w) ** 2, 1))
    on = np.flatnonzero(e > e.max() * floor)
    y = x[max(on[0] * w - w, 0):(on[-1] + 4) * w].copy()
    n = sr // 100
    y[:n] *= np.linspace(0, 1, n)
    y[-3 * n:] *= np.linspace(1, 0, 3 * n)
    return y


def master(x, sr):
    """Less rumble and mud, more bite, denser: the usual treatment of game voices."""
    fx = "highpass=f=80,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=2"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", fx, "-ar", str(SR), "-f", "f32le", "-"], input=(x / np.abs(x).max() * .8).astype("<f4").tobytes(), capture_output=True, check=True).stdout
    return level(np.frombuffer(raw, "<f4").astype(float))


def colour(y, c):
    """What the bodies add: the dead sound from an empty chest with loose bones, elves carry a little air, the tree creaks."""
    if c < 1000:
        return y
    if c < 2000:
        fx = "asubboost=boost=3:cutoff=90,aecho=0.9:0.5:23|41:0.25|0.16" if c == 1051 else "equalizer=f=9000:t=q:w=1:g=3,aecho=0.9:0.4:31|67:0.16|0.10"
    else:
        low = .74 if c == 2051 else .80
        fx = f"asplit=3[a][b][c];[b]asetrate={int(SR * low)},aresample={SR},atempo={1 / low:.4f},volume=0.75[l];[c]highpass=f=1800,aphaser=speed=1.3:decay=0.5,volume=0.8[h];[a][l][h]amix=inputs=3:normalize=0,aecho=0.9:0.6:17|29|53:0.35|0.25|0.18"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-filter_complex", fx, "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], input=(y / np.abs(y).max() * .6).astype("<f4").tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(raw, "<f4").astype(float)
    if c // 1000 == 2 or c == 1051:  # rattle of bones, creak of wood
        r, t = np.random.default_rng(c + len(y)), np.arange(int(.035 * SR)) / SR
        for at in np.cumsum(r.exponential(.10 if c != 1051 else .22, 60)):
            i = int(at * SR)
            if i + len(t) >= len(y): break
            f = r.uniform(900, 2300) if c != 1051 else r.uniform(180, 420)
            y[i:i + len(t)] += .10 * r.uniform(.3, 1) * np.abs(y).max() * np.sin(2 * np.pi * f * t) * np.exp(-t * 170)
    return level(y)


def pitch(x, sr=16000):
    n, out = sr // 25, []
    for i in range(0, len(x) - 2 * n, n // 2):
        w = x[i:i + 2 * n] * np.hanning(2 * n)
        if np.sqrt(np.mean(w ** 2)) < .07 * np.abs(x).max():
            continue
        a = np.fft.irfft(np.abs(np.fft.rfft(w, 4 * n)) ** 2)[:2 * n]
        k = sr // 900 + a[sr // 900:sr // 65].argmax()
        if a[k] > .45 * a[0]:
            out.append(sr / k)
    return float(np.median(out)) if len(out) > 1 else 0.0


def effort(x, sr=16000):
    """Shouting moves energy from the low to the 1-4 kHz range; in dB."""
    p, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / sr)
    return 10 * np.log10(p[(f > 1000) & (f < 4000)].sum() / p[(f > 80) & (f < 1000)].sum())


def words(s):
    return re.sub(r"[^a-z ]", "", s.lower()).split()


def errors(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


meta = {}


def add(vid, c, kind, name, y, source):
    write(y, place(vid, "ogg", OUT), quality=6)
    meta[vid] = {"name": name, "kind": "Voices", "mood": kind, "voice": WHO(c), "file": vid + ".ogg", "seconds": round(len(y) / SR, 2), "units": UNIT(c), "source": source}


def spoken():
    import torch
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    from transformers import pipeline
    from chatterbox.models.voice_encoder import VoiceEncoder
    ve = VoiceEncoder()
    ve.load_state_dict(load_file(hf_hub_download("ResembleAI/chatterbox", "ve.safetensors")))
    ve.eval()
    listener = pipeline("automatic-speech-recognition", "openai/whisper-base.en", device=0 if torch.cuda.is_available() else -1)
    lines = {v: q for v, q in scripts().items() if q[0] in CAST}
    takes = {}
    for vid in lines:
        files = sorted(glob.glob(f"{TAKES}/{vid}_*.wav"), key=os.path.getmtime)[-6:]
        for f in files:
            x = trim(read(f, 16000), 16000)
            if len(x) < 4000:
                continue
            takes.setdefault(vid, []).append({"file": f, "x": x, "sec": len(x) / 16000, "f0": pitch(x), "effort": effort(x), "id": np.asarray(ve.embeds_from_wavs([x.astype("f4")], sample_rate=16000)[0])})
    flat = [t for v in takes.values() for t in v]
    # Only words are worth listening to: on screams the listener never comes to an end.
    said = [t for v, ts in takes.items() if lines[v][1] not in ("Death", "War cry", "Hurt", "Attack") for t in ts]
    for t in flat:
        t["heard"] = ""
    for t, h in zip(said, listener([{"raw": t["x"].astype("f4"), "sampling_rate": 16000} for t in said], batch_size=16, generate_kwargs={"max_new_tokens": 48, "num_beams": 1, "temperature": 0.0})):
        t["heard"] = h["text"].strip()
    for c in CAST:
        mine = {v: takes[v] for v in lines if lines[v][0] == c and v in takes}
        calm = [t for v, ts in mine.items() if lines[v][1] == "Greeting" for t in ts]
        everyone = np.mean([t["id"] for ts in mine.values() for t in ts], 0)
        # The character is the greeting take that is closest to all takes of this description.
        anchor = max(calm, key=lambda t: t["id"] @ everyone)
        print(f"\n{WHO(c)}: normal pitch {anchor['f0']:.0f} Hz")
        for vid, ts in mine.items():
            _, kind, text, _ = lines[vid]
            speech = kind not in ("Death", "War cry", "Hurt", "Attack")
            for t in ts:
                up = 12 * np.log2(t["f0"] / anchor["f0"]) if t["f0"] and anchor["f0"] else 0
                t["up"] = up
                bad = errors(words(text), words(t["heard"])) / len(words(text)) if speech else 0
                long = abs(np.log(t["sec"] / (len(text) * .075 + .2))) if speech else abs(np.log(t["sec"] / QUICK.get(kind, 1.5)))
                same = t["id"] @ anchor["id"] / np.linalg.norm(t["id"]) / np.linalg.norm(anchor["id"])
                t["bad"], t["same"] = bad, same
                t["score"] = -4 * bad + 5 * same - .7 * max(long - .3, 0) + STRAIN[kind] * (.12 * np.clip(up, -4, 14) + .08 * np.clip(t["effort"], -12, 8))
            b = max(ts, key=lambda t: t["score"])
            x = trim(read(b["file"], 24000), 24000)
            add(vid, c, kind, f"{WHO(c)}, {kind.lower()}: {text}" if speech else f"{WHO(c)}, {kind.lower()} {int(vid[-1])}", colour(master(x, 24000), c), "Generated with Qwen3-TTS VoiceDesign (Apache-2.0)")
            print(f"  {vid} {kind:8} {b['sec']:.1f}s {b['up']:+5.1f} semitones, effort {b['effort']:+5.1f} dB, same voice {b['same']:.2f} | {text} | {'ok' if not b['bad'] else 'HEARD: ' + b['heard']}")


def split(path):
    """Cuts a file with several shouts at its pauses."""
    x = read(path)
    w = SR // 50
    e = np.sqrt(np.mean(x[:len(x) // w * w].reshape(-1, w) ** 2, 1))
    on = np.convolve(e > e.max() * .08, np.ones(9), "same") > 0
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on, [0]])))
    return [x[a * w:b * w] for a, b in zip(edge[::2], edge[1::2]) if (b - a) * w > .35 * SR]


def recorded():
    slow = lambda x, s: np.interp(np.arange(0, len(x) - 1, s), np.arange(len(x)), x)
    loud = lambda y: np.sqrt(np.mean(y ** 2))
    credit = "OpenGameArt, CC0: "
    # Four men, one per unit. The deepest one is the knight, the highest one the archer.
    for c, actor, speed in ((11, "1", 1.0), (21, "3", .96), (31, "2", 1.05), (51, "0", .86)):
        takes = []
        for f in sorted(glob.glob(HERE + "/packs/oga-male-grunts/x/**/*.wav", recursive=True)):
            n = os.path.basename(f)[:-4]
            x = read(f)
            if (n[0] if n[0].isdigit() else "0") != actor or np.abs(x).max() < .2:
                continue
            x = trim(slow(x, speed), SR)
            k = len(x) // 3
            takes.append({"n": n, "x": x, "sec": len(x) / SR, "fade": loud(x[-k:]) / loud(x[:k])})
        used = set()
        for first, kind, count, ok, key in ((51, "War cry", 2, lambda t: t["sec"] > .95 and t["fade"] < 2, lambda t: -t["fade"]), (41, "Death", 3, lambda t: .7 < t["sec"] < 2.6, lambda t: t["fade"]),
                                            (21, "Hurt", 3, lambda t: t["sec"] < .75, lambda t: t["sec"]), (31, "Attack", 3, lambda t: .38 < t["sec"] < 1.2 and t["fade"] < 2, lambda t: -t["fade"])):
            for i, t in enumerate(sorted([t for t in takes if ok(t) and t["n"] not in used], key=key)[:count]):
                used.add(t["n"])
                add(f"H-V{c}{first + i}", c, kind, f"{WHO(c)}, {kind.lower()} {i + 1}", master(t["x"], SR), credit + "Male Grunt/Yelling sounds")
    sfx = HERE + "/packs/oga-sfx/"
    for c, kind_of, speed in ((12, 2, 1.0), (32, 1, 1.0), (52, 3, .9)):
        for first, kind, name in ((21, "Hurt", "damaged"), (31, "Attack", "attack")):
            for i in range(3):
                f, = glob.glob(f"{sfx}female-rpg-voice-starter-pack/x_*/*/Type {kind_of}/{name}{i + 1}.wav")
                add(f"H-V{c}{first + i}", c, kind, f"{WHO(c)}, {kind.lower()} {i + 1}", master(trim(slow(read(f), speed), SR), SR), credit + "Female RPG Voice Starter Pack")
    groans = split(sfx + "female-hurt-grunts-groans/female_hurt_grunts_groans_1.ogg")
    for i, x in enumerate(sorted(groans, key=len)[:6]):
        first, kind = (21, "Hurt") if i < 3 else (31, "Attack")
        add(f"H-V22{first + i % 3}", 22, kind, f"{WHO(22)}, {kind.lower()} {i % 3 + 1}", master(trim(x, SR), SR), credit + "Female Hurt Grunts & Groans")


if "H" in RACES:
    recorded()
spoken()
path = OUT + "/shared/audio.json"
m = {k: v for k, v in json.load(open(path)).items() if v["kind"] != "Voices" or k[0] not in RACES}
for f in glob.glob(OUT + "/*/voices/?-V*.ogg*"):  # voices that are no longer in the cast
    if os.path.basename(f)[0] in RACES and os.path.basename(f).split(".")[0] not in meta:
        os.remove(f)
json.dump(dict(sorted({**m, **meta}.items())), open(path, "w"), indent=1)
print(len(meta), "voices")
