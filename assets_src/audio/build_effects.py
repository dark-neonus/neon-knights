"""Builds combat effects by layering real CC0 recordings. Run: python3 assets_src/audio/build_effects.py game/assets
Recordings: scripts/fetch_sounds.py puts them in assets_src/packs/oga-sfx."""
import glob, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
from places import place
from sound import SR, band, level, loudest, read, write

PACK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/packs/oga-sfx/"
OUT = sys.argv[1]
UNITS = {"sword": ["H-U01", "H-U05"], "shield": ["H-U02", "H-U05"], "melee": ["H-U01", "H-U02", "H-U05"], "bow": ["H-U03"], "all": ["H-U01", "H-U02", "H-U03", "H-U05"], "light": ["H-U01", "H-U03"], "heavy": ["H-U02", "H-U05"]}
P = {
    "swish": "swishes-sound-pack/x_*/swishes/swish-*.wav", "blade": "20-sword*/x_*/sword - StarNinjas/*.ogg", "clash": "fantasy-weapons*/x_*/sfx/sword-knife-clash-*.wav",
    "clash2": "20-sword*/x_*/sword_clash*.ogg", "scrape": "fantasy-weapons*/x_*/sfx/sword-table-leg-scrape-*.wav", "block": "10-impact*/x_*/impact.*.ogg", "wood": "35-wood*/x_*/wood_impact/impactwood*.flac",
    "crack": "35-wood*/x_*/wood_impact/crack*.flac", "meat": "impact/x_*/*/*Meat*.flac", "metal": "impact/x_*/*/*Metal.flac", "punch": "punch/x_*/*/*.flac", "rip": "ripping-into-meat/*.mp3",
    "bow": "battle-sound-effects/x_*/battle_sound_effects/Bow.wav", "creak": "fantasy-weapons*/x_*/sfx/quiver-leather-squeeze-*.wav", "feather": "fantasy-weapons*/x_*/sfx/arrow-feathers-*.wav",
    "sand": "fantozzis*/x_*/*/flac/*Sand*.flac", "stone": "fantozzis*/x_*/*/flac/*Stone*.flac", "boot": "fantasy-weapons*/x_*/sfx/boots-leather-step-*.wav", "jump": "fantasy-weapons*/x_*/sfx/boots-leather-jump-*.wav",
    "plate": "metal-footsteps*/x_*/metal_steps_*.wav", "mailstep": "footsteps-leather*/x_*/footsteps/step_metal*.ogg", "mail": "rpg-sound-pack/x_*/RPG*/inventory/chainmail*.wav", "armour": "rpg-sound-pack/x_*/RPG*/inventory/armor-light.wav",
    "cloth": "rpg-sound-pack/x_*/RPG*/inventory/cloth*.wav", "draw": "rpg-sound-pack/x_*/RPG*/battle/sword-unsheathe*.wav", "undraw": "fantasy-weapons*/x_*/sfx/seax-unsheathe-*.wav",
}
# name: (ids, units, echo, layers). A layer: (recordings, dB, start s, longest s, speed, low cut, high cut). Speed below 1 sounds heavier.
E = lambda a, b=2: [f"X-F{i:02d}" for i in range(a, a + 3)] + [f"X-F{i:02d}" for i in range(b, b + 2)]
EFFECTS = {
    "Blade swing": (E(1, 40), "melee", .10, [("swish", 0, 0, .5, .85, 120, None), ("blade", -9, .02, .5, 1, 500, None)]),
    "Steel hit": (E(4, 42), "sword", .22, [("clash", 0, 0, .9, .82, 250, None), ("clash2", -7, .004, .7, .9, 300, None), ("metal", -8, 0, .4, .8, 60, 2500), ("scrape", -17, .05, .5, 1, 900, None)]),
    "Body hit": (E(7, 44), "all", .08, [("punch", 0, 0, .4, .85, 50, 7000), ("meat", -4, .006, .5, .9, 80, None), ("rip", -11, .01, .16, 1, 300, None), ("cloth", -14, 0, .3, 1, 200, None)]),
    "Shield hit": (E(10, 46), "shield", .15, [("block", 0, 0, .6, .8, 70, None), ("wood", -3, .003, .5, .8, 60, 6000), ("crack", -14, .01, .4, 1, 400, None), ("mail", -17, .04, .4, 1, 500, None)]),
    "Bow shot": (E(13, 48), "bow", .10, [("bow", 0, .06, .6, 1, 70, None), ("creak", -13, 0, .1, 1.1, 300, None), ("swish", -9, .10, .35, 1.35, 500, None), ("feather", -14, .09, .25, 1.2, 700, None)]),
    "Arrow hit": (E(16, 50), "bow", .08, [("wood", 0, 0, .25, 1.35, 150, None), ("meat", -3, 0, .35, 1.1, 90, None), ("feather", -15, .02, .2, 1.3, 900, None)]),
    "Step grass": (E(23, 52), "light", .03, [("sand", 0, 0, .4, .95, 80, 9000), ("boot", -7, 0, .3, .9, 60, 3000)]),
    "Step stone": (E(26, 54), "light", .12, [("stone", 0, 0, .4, .95, 80, None), ("boot", -8, 0, .3, .9, 60, 3000)]),
    "Step armour": (E(29, 56), "heavy", .08, [("mailstep", 0, 0, .45, .9, 70, None), ("plate", -8, .005, .4, .85, 120, None), ("sand", -6, 0, .4, .85, 60, 6000), ("mail", -16, .03, .35, .9, 700, None)]),
    "Armour hit": (E(58, 61), "heavy", .18, [("metal", 0, 0, .5, .85, 70, None), ("clash", -7, 0, .5, .7, 300, 9000), ("punch", -4, .004, .3, .8, 50, 3000), ("armour", -10, .03, .5, 1, 300, None)]),
    "Body fall": (E(63, 66), "all", .10, [("jump", 0, 0, .4, .75, 45, 4000), ("punch", -4, .02, .35, .65, 45, 2000), ("armour", -5, .04, .7, .9, 250, None), ("sand", -6, .06, .4, .8, 100, None), ("mailstep", -9, .16, .4, .8, 150, None)]),
    "Sword draw": (E(68, 71), "sword", .15, [("draw", 0, 0, 1.0, .95, 200, None), ("undraw", -9, 0, .7, 1, 500, None)]),
}
rng = np.random.default_rng(5)
FILES = {k: sorted(glob.glob(PACK + v)) for k, v in P.items()}
for k, v in FILES.items():
    assert v, f"no recordings for {k}: run scripts/fetch_sounds.py"
raw = {}


def hits(path):
    """Splits a recording into its separate sounds, each starting right at the attack."""
    if path in raw:
        return raw[path]
    x = read(path)
    w = SR // 200
    e = np.sqrt(np.mean(x[:len(x) // w * w].reshape(-1, w) ** 2, 1))
    on = e > e.max() * .06
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j:j + 24].any():
                j += 1
            if e[i:j].max() > e.max() * .4:
                out.append(x[max(i * w - 60, 0):j * w + SR // 50])
            i = j
        i += 1
    raw[path] = out
    return out


def layer(kind, i, longest, speed, lo, hi):
    pool = [h for f in FILES[kind] for h in hits(f)]
    x = pool[(i * max(len(pool) // 5, 1) + i // len(pool)) % len(pool)]
    s = speed * rng.uniform(.95, 1.05)
    x = np.interp(np.arange(0, len(x) - 1, s), np.arange(len(x)), x)[:int(longest * SR)]
    x = band(np.concatenate([x, np.zeros(400)]), lo, hi)
    n = min(len(x) // 3, int(.12 * SR))
    x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    x[:40] *= np.linspace(0, 1, 40)
    return x * 10 ** (-loudest(x) / 20) * .1


def field(x, amount):
    """Open-air echo: a few early reflections and a short dark tail."""
    n = int(.55 * SR)
    t = np.arange(n) / SR
    ir = band(rng.standard_normal(n), 250, 3200) * np.exp(-t * 11) * .035
    for d, g in ((.011, .35), (.023, .25), (.041, .18), (.067, .12)):
        ir[int(d * rng.uniform(.9, 1.1) * SR)] += g
    m = len(x) + n
    wet = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    return np.concatenate([x, np.zeros(n)]) + amount * 2.2 * wet


meta = {}
for name, (ids, who, echo, layers) in EFFECTS.items():
    for i, vid in enumerate(ids):
        out = np.zeros(int(2.5 * SR))
        for kind, db, start, longest, speed, lo, hi in layers:
            y = layer(kind, i, longest, speed, lo, hi) * 10 ** ((db + rng.uniform(-1.5, 1.5)) / 20)
            a = int(start * SR)
            out[a:a + len(y)] += y
        out = np.tanh(out * 1.6) / 1.6  # glues the layers
        out = field(out, echo)
        on = np.flatnonzero(np.abs(out) > np.abs(out).max() * .004)
        out = out[:on[-1] + 1]
        n = min(len(out), int(.05 * SR))
        out[-n:] *= np.linspace(1, 0, n)
        out = level(out)
        write(out, place(vid, "ogg", OUT), quality=6)
        meta[vid] = {"name": f"{name} {i + 1}", "kind": "Effects", "file": vid + ".ogg", "seconds": round(len(out) / SR, 2), "units": UNITS[who], "source": "Mixed from CC0 recordings on OpenGameArt"}
    print(name, [meta[v]["seconds"] for v in ids], [len(hits(f)) for f in FILES[layers[0][0]]][:12])
path = OUT + "/shared/audio.json"
m = json.load(open(path)) if os.path.exists(path) else {}
m.update(meta)
json.dump(dict(sorted(m.items())), open(path, "w"), indent=1)
