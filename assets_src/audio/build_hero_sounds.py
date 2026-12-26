"""Synthesises the hero's sounds: shockwave, fire throw, fire burst. Run: python3 assets_src/audio/build_hero_sounds.py game/assets"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
from places import place
from sound import SR, band, write

OUT, rng = sys.argv[1], np.random.default_rng(12)


def noise(sec, lo, hi):
    return band(rng.normal(size=int(sec * SR)), lo, hi)


def boom(sec, f0, f1, fall):
    t = np.arange(int(sec * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 18)) / SR) * np.exp(-t * fall)


def fit(*xs):
    n = max(map(len, xs))
    return sum(np.pad(x, (0, n - len(x))) for x in xs)


def env(x, rise, fall):
    t = np.arange(len(x)) / SR
    return x / np.abs(x).max() * np.minimum(t / rise, 1) * np.exp(-t * fall)


meta = json.load(open(OUT + "/shared/audio.json"))
for i in range(3):
    k = 1 + .08 * (i - 1)
    rumble = noise(1.5, 30, 260)
    crackle = noise(1.3, 900, 7000) * (rng.random(int(1.3 * SR)) > .985)
    sounds = {"Shockwave": fit(1.0 * boom(1.4, 120 * k, 34 * k, 3.2), .8 * env(rumble, .003, 3.5), .35 * env(noise(.25, 700, 5000), .001, 22), .25 * env(noise(1.2, 300, 2500), .12, 4)),
              "Fire throw": fit(.9 * env(noise(.9, 200, 1900), .09, 5), .5 * env(noise(.7, 60, 300), .05, 5)),
              "Fire burst": fit(1.0 * boom(1.2, 160 * k, 42 * k, 4), .9 * env(noise(1.6, 60, 1400), .004, 3), .4 * env(noise(.3, 1500, 9000), .001, 16), .3 * env(crackle + 1e-6, .05, 2))}
    for j, (name, x) in enumerate(sounds.items()):
        vid = f"X-F{100 + j * 3 + i}"
        x = np.tanh(1.6 * x / np.abs(x).max())
        x[-SR // 10:] *= np.linspace(1, 0, SR // 10)
        write(x / np.abs(x).max() * .8, place(vid, "ogg", OUT), quality=6)
        meta[vid] = {"name": f"{name} {i + 1}", "kind": "Effects", "file": vid + ".ogg", "seconds": round(len(x) / SR, 2), "units": ["H-U12"], "source": "Generated"}
json.dump(meta, open(OUT + "/shared/audio.json", "w"), indent=1)
