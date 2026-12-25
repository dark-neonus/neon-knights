"""Builds human voices: spoken lines with Chatterbox, shouts and pain from CC0 recordings.

Run: scripts/voices.sh. Needs tools/voice (Chatterbox, MIT; Kokoro, Apache-2.0) and the raw recordings in assets_src/packs/oga-male-grunts.
Kokoro speaks a short reference for each soldier, so no real person's voice is copied; Chatterbox then acts the lines in that voice.
"""
import glob, json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
TMP = sys.argv[2]
STAGE = sys.argv[3] if len(sys.argv) > 3 else "all"  # recorded, spoken or all
SR = 44100
UNITS = ["H-U01", "H-U02", "H-U03", "H-U05"]

# name: (Kokoro voice, speed, units)
ACTORS = {
    "Veteran": ("bm_george", 0.95, ["H-U01", "H-U02"]),
    "Knight": ("am_onyx", 0.92, ["H-U05"]),
    "Scout": ("bm_lewis", 1.0, ["H-U03"]),
    "Soldier": ("am_fenrir", 1.0, ["H-U01", "H-U02", "H-U03"]),
}
REFERENCE = "Listen well, soldiers. We have marched for nine days through mud and rain, and now the enemy stands before us. Keep your shields high, watch the man beside you, and do not give them a single step."
# id: (actor, kind, exaggeration, cfg weight, text)
LINES = {
    "H-V01": ("Veteran", "Greeting", .55, .45, "Well met, friend."),
    "H-V02": ("Soldier", "Greeting", .55, .45, "Good to see you still standing."),
    "H-V03": ("Scout", "Greeting", .5, .45, "Keep your eyes open out there."),
    "H-V04": ("Knight", "Greeting", .55, .4, "May your blade stay sharp."),
    "H-V05": ("Veteran", "Battle", .95, .3, "Hold the line! Hold!"),
    "H-V06": ("Knight", "Battle", 1.0, .3, "For the king! Charge!"),
    "H-V07": ("Soldier", "Battle", .95, .3, "Shields up! Here they come!"),
    "H-V08": ("Scout", "Battle", .9, .3, "Archers! Loose!"),
    "H-V09": ("Veteran", "Battle", .95, .3, "Push them back! Push!"),
    "H-V10": ("Soldier", "Fear", .9, .35, "There are too many of them!"),
    "H-V41": ("Knight", "Victory", .9, .35, "The field is ours!"),
    "H-V42": ("Soldier", "Hurt", .85, .35, "I need help over here!"),
}


def read(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def read_array(x, sr):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-ar", "16000", "-f", "f32le", "-"], input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").copy()


def trim(x, sr=SR, floor=.03, pad=.03):
    w = sr // 100
    e = np.sqrt(np.array([np.mean(x[i:i + w] ** 2) for i in range(0, max(len(x) - w, 1), w)]))
    on = np.flatnonzero(e > e.max() * floor)
    a, b = max(int(on[0] * w - pad * sr), 0), min(int((on[-1] + 1) * w + 2 * pad * sr), len(x))
    y = x[a:b].copy()
    n = int(.012 * sr)
    y[:n] *= np.linspace(0, 1, n)
    y[-3 * n:] *= np.linspace(1, 0, 3 * n)
    return y


def save(x, path, sr=SR):
    """Light game-style mastering: less rumble, more presence, even loudness."""
    fx = "highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=3,acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=2,alimiter=limit=0.9:level=true"
    x = x / max(np.abs(x).max(), 1e-6) * .8
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", fx, "-ar", str(SR), "-c:a", "libvorbis", "-q:a", "6", path],
                   input=x.astype("<f4").tobytes(), check=True)
    return round(len(x) / sr, 2)


def recordings():
    """Sorts the takes by length and pitch movement: short = hurt, medium = attack, long and falling = death, long and steady = war cry."""
    takes = []
    for f in sorted(glob.glob(HERE + "/packs/oga-male-grunts/x/**/*.wav", recursive=True)):
        name = os.path.basename(f)[:-4]
        x = trim(read(f))
        if np.abs(x).max() < .2:
            continue  # too quiet and noisy
        actor = name[0] if name[0].isdigit() else "0"
        third = len(x) // 3
        loud = lambda y: np.sqrt(np.mean(y ** 2))
        takes.append({"name": name, "x": x, "actor": actor, "len": len(x) / SR, "fade": loud(x[-third:]) / loud(x[:third])})
    out = []

    def pick(kind, first, count, ok, key):
        """Takes turns between the four men so every group has different voices."""
        pool = sorted([t for t in takes if ok(t) and "used" not in t], key=key)
        seen = {}
        for t in pool:
            t["turn"] = seen[t["actor"]] = seen.get(t["actor"], 0) + 1
        for i, t in enumerate(sorted(pool, key=lambda t: t["turn"])[:count]):
            t["used"] = True
            out.append((f"H-V{first + i}", f"{kind} {i + 1}", t))
    pick("Death", 11, 8, lambda t: .75 < t["len"] < 2.2, lambda t: t["fade"])
    pick("War cry", 19, 6, lambda t: t["len"] > 1.0, lambda t: -t["fade"])
    pick("Hurt", 25, 8, lambda t: t["len"] < .62, lambda t: t["len"])
    pick("Attack shout", 33, 8, lambda t: .4 < t["len"] < 1.0 and t["fade"] < 2, lambda t: -t["fade"])
    return out


def publish(meta, ids):
    """Replaces this stage's voices in the asset list."""
    path = OUT + "/meta.json"
    m = {k: v for k, v in json.load(open(path)).items() if k not in ids}
    for f in ids - meta.keys():
        if os.path.exists(f"{OUT}/{f}.ogg"):
            os.remove(f"{OUT}/{f}.ogg")
    json.dump({**m, **dict(sorted(meta.items()))}, open(path, "w"), indent=1)


def recorded():
    meta = {}
    for vid, title, t in recordings():
        s = save(t["x"], f"{OUT}/{vid}.ogg")
        meta[vid] = {"name": title, "kind": "Voices", "file": vid + ".ogg", "seconds": s, "units": UNITS, "source": f"OpenGameArt, Male Grunt/Yelling sounds (CC0): {t['name']}"}
        print(vid, title, t["name"], f"{s}s fade {t['fade']:.2f}")
    publish(meta, {f"H-V{i}" for i in range(11, 41)})


def words(s):
    return re.sub(r"[^a-z ]", "", s.lower()).split()


def errors(a, b):
    """Word errors between two sentences (edit distance)."""
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def spoken():
    import torch
    from kokoro import KPipeline
    from transformers import pipeline
    from chatterbox.tts import ChatterboxTTS
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    refs = {}
    for a, (voice, speed, _) in ACTORS.items():
        refs[a] = f"{TMP}/ref_{a}.wav"
        pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M", device="cpu")
        y = np.concatenate([np.asarray(r.audio) for r in pipe(REFERENCE, voice=voice, speed=speed)])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "-", refs[a]], input=y.astype("<f4").tobytes(), check=True)
    print("references ready", flush=True)
    listener = pipeline("automatic-speech-recognition", "openai/whisper-base.en", device="cpu")
    tts = ChatterboxTTS.from_pretrained(dev)
    meta = {}
    for vid, (actor, kind, exaggeration, cfg, text) in LINES.items():
        best = None
        for take in range(4):
            torch.manual_seed(100 * take + int(vid[3:]))
            wav = tts.generate(text, audio_prompt_path=refs[actor], exaggeration=exaggeration, cfg_weight=cfg, temperature=.8)
            y = trim(wav.squeeze(0).cpu().numpy().astype(float), tts.sr)
            heard = listener({"raw": read_array(y, tts.sr), "sampling_rate": 16000})["text"].strip()
            # Wrong words count most; then rambling or rushed takes, by length.
            score = errors(words(text), words(heard)) + abs(np.log(len(y) / tts.sr / (len(text) * .068 + .15)))
            if best is None or score < best[0]:
                best = (score, y, take, heard)
        s = save(best[1], f"{OUT}/{vid}.ogg", tts.sr)
        meta[vid] = {"name": f"{kind}: {text}", "kind": "Voices", "file": vid + ".ogg", "seconds": s, "units": ACTORS[actor][2], "source": f"Generated with Chatterbox (MIT), {actor.lower()} voice"}
        print(vid, actor, f"{s}s take {best[2]} score {best[0]:.2f} | {text} | heard: {best[3]}", flush=True)
    publish(meta, {f"H-V{i:02d}" for i in [*range(1, 11), *range(41, 51)]})


if STAGE != "spoken":
    recorded()
if STAGE != "recorded":
    spoken()
