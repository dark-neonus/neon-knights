"""The music of the game. Two steps, both with one command, at most two at once:
  python3 assets_src/audio/build_music.py write [id prefixes]     composes the pieces anew into assets_src/audio/lmms/*.mmpz (this overwrites changes made in LMMS)
  python3 assets_src/audio/build_music.py game/assets [prefixes]  plays the .mmpz files into game/assets/<people>/music and audio.json
Prefixes are split by commas: H-T1,N. The notes are written in music_*.py, the .mmpz files can be changed in LMMS before the second step."""
import importlib, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "base")]
from places import place
import score_file, sound
from sound import SR

PIECES = {}
for m in ("music_human", "music_elf", "music_necropolis", "music_title"):
    if os.path.exists(os.path.join(HERE, m + ".py")): PIECES |= importlib.import_module(m).PIECES
SOURCE = "Own composition, LMMS project assets_src/audio/lmms; instruments: VSCO 2 Community Edition (CC0)"
QUALITY = 3.4 # about 14 kB a second


def lmms(i): return os.path.join(HERE, "lmms", i + ".mmpz")


def write(i):
    p = PIECES[i][0](); s = p.score(); score_file.save(s, lmms(i), PIECES[i][1]); return f"{i} {s.beats * 60 / s.bpm:.0f} s, {len(p.parts)} parts, {len(s.tracks)} tracks, {sum(len(t.notes) for t in s.tracks)} notes" + ("; not in the chord: " + "; ".join(p.warn) if p.warn else "")


def synth(i, score):
    """Quiet pads of the stock LMMS synthesizer, rendered by LMMS itself. None if the piece has none."""
    import subprocess, tempfile
    if not any(t.who == "synth" for t in score.tracks): return None
    exe = os.environ.get("LMMS", os.path.expanduser("~/.local/share/lmms-app/squashfs-root/AppRun"))
    with tempfile.TemporaryDirectory() as d:
        only = score_file.load(lmms(i)); only.tracks = [t for t in only.tracks if t.who == "synth"]; score_file.save(only, d + "/a.mmp"); subprocess.run([exe, "render", d + "/a.mmp", "-f", "wav", "-s", str(SR), "-o", d + "/a.wav"], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"}, capture_output=True, timeout=600)
        from orchestra import stereo; return np.array(stereo(d + "/a.wav")) * .5


def make(job):
    from orchestra import perform, peak, stereo
    i, out = job; fn, name, room, *more = PIECES[i]; o = more[0] if more else {}; s = score_file.load(lmms(i)); x, moved = perform(s, o.get("loop", True), room, extra=synth(i, s), tune_db=o.get("tune", 1.5), calm=o.get("calm", .5), wet=o.get("wet", .1 * room))
    if os.environ.get("KEEP"): x.astype("<f4").tofile(os.path.join(os.environ["KEEP"], i + ".f32"))
    for _ in range(3): # packing moves the peaks a little: measured in the finished file
        sound.write(x, place(i, "ogg", out), quality=o.get("q", QUALITY)); top = peak(stereo(place(i, "ogg", out)))
        if top <= .885: break
        x = x * (.88 / top)
    return i, moved, {"name": name, "kind": "Music", "file": i + ".ogg", "seconds": round(len(x) / SR, 2), "units": [], "source": SOURCE}


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit()
    todo = [i for i in PIECES if i.startswith(tuple((sys.argv[2] if len(sys.argv) > 2 else "").split(",")))]; order = [i for i in todo]
    if sys.argv[1] == "write":
        for i in order: print(write(i))
        sys.exit()
    with ProcessPoolExecutor(2, max_tasks_per_child=1) as ex:
        for i, moved, m in ex.map(make, [(i, sys.argv[1]) for i in order]):
            f = sys.argv[1] + "/shared/audio.json"; meta = json.load(open(f)); meta[i] = m; json.dump(meta, open(f, "w"), indent=1); print(i, m["seconds"], "s; tune moved by dB", moved, flush=True)
