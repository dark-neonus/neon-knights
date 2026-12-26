"""Makes the bodies that are given by distance functions and keeps them in animals/: scripts/turn.sh tools/blender/blender -b -t 2 -P assets_src/units/forge.py -- <name> [shape | paint]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import common, animals

args = sys.argv[sys.argv.index("--") + 1:]
KINDS = {"elephant": ("elephant", "ElephantBody"), "bear": ("bear", "BearBody"), "widow": ("widow", "WidowBody"), "dendroid": ("giant_bodies", "Dendroid"), "bearman": ("giant_bodies", "BearMan"), "abomination": ("giant_bodies", "Abomination"), "eagle": ("eagle", "EagleBody")}
for name in args:
    if name not in KINDS:
        continue
    t, (mod, cls) = time.time(), KINDS[name]
    b = getattr(__import__(mod), cls)()
    if "paint" in args:  # only the pictures, on the shape made before
        d = np.load(animals.HERE + name + ".npz")
        out = [{k: d[k + "0"].astype(int if k == "f" else float) for k in ("v", "f", "uv")}]
    else:
        out = b.forge()
        np.savez_compressed(animals.HERE + name, **{k + str(i): p[k].astype("f4" if k != "f" else "u2") for i, p in enumerate(out) for k in ("v", "f", "uv")})
    print(name, [len(p["f"]) for p in out], round(time.time() - t), "s", flush=True)
    if "shape" in args:
        continue
    if b.BUMPS:
        c, n = b.picture(out[0], 2048, True)
        animals.png(animals.HERE + name + "_skin.png", c)
        animals.png(animals.HERE + name + "_bumps.png", n)
    animals.png(animals.HERE + name + ".png", c.reshape(1024, 2, 1024, 2, 3).mean((1, 3)) if b.BUMPS else b.picture(out[0], 1024))
    print("  pictures", round(time.time() - t), "s", flush=True)
