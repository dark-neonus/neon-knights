"""Where the pieces become strong, for the battle: python3 assets_src/audio/cues.py  ->  game/assets/shared/cues.json
piece -> [length of a beat in s (0 unknown), first bar from which 10 s are strong, loudness of the whole piece, [loudness round every 2nd second]]. The pieces open quietly, 5 to 7 dB below their mean, so a fight starts later in them."""
import glob, json, math, os, re, subprocess
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
bpm = {m[0]: float(m[1]) for m in re.findall(r"^\| (\w-T\d\d) \|.*?\| (\d+) \| \d+:\d+ \|", open(ROOT + "/assets_src/audio/MUSIC.md").read(), re.M)}
out = {}
for f in sorted(glob.glob(ROOT + "/game/assets/*/music/*.ogg")):
    i = os.path.basename(f)[:-4]
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = [10 ** (float(x) / 10) for x in re.findall(r"M:\s*(-?[\d.]+) S:", log)]  # every 0.1 s
    mean, beat = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]), 60 / bpm[i] if i in bpm else 0
    bar = beat * 4 or 1.0
    strong = next((k * bar for k in range(int(len(m) / 10 / bar)) if len(q := m[int(k * bar * 10):int(k * bar * 10) + 100]) == 100 and sum(q) / 100 >= 10 ** ((mean - .5) / 10) and sum(q[:20]) / 20 >= 10 ** ((mean - 2.5) / 10)), 0.0)
    curve = [round(10 * math.log10(max(sum(q := m[max(k * 20 - 20, 0):k * 20 + 20]) / max(len(q), 1), 1e-6)), 1) for k in range(len(m) // 20 + 1)]
    out[i] = [round(beat, 5), round(strong, 3), mean, curve]
json.dump(out, open(ROOT + "/game/assets/shared/cues.json", "w"))
print({k: v[:3] for k, v in out.items()})
