"""Packs a great beast. Its wide faces have only corner points, which often sit inside posts and plinths and so bake black;
a piece marked "open" (deck floors, walls) is never shaded darker than that."""
import numpy as np
from common import U


def opened(ps, k=.92):
    return [p | {"open": k} for p in ps]


def pack(ps, lod):
    d = U.pack(ps)
    least = np.zeros(len(d["pos"]))
    np.maximum.at(least, d["idx"], np.concatenate([np.full(p["f"].size, p.get("open", 0.0)) for p in ps]))
    return d | {"lift": least, "tone": np.ones(len(d["pos"]))}
