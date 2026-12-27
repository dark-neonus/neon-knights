"""Occlusion picture of a people, kit_shade.png: one cell for each unit's finest level. A unit built again replaces only its cell."""
import os, subprocess, tempfile
import numpy as np
from common import U, bake_shade

SIZE, CELL = 2048, 682  # nine units on one picture
GREY = ["-f", "rawvideo", "-pix_fmt", "gray"]


def _put(path, index, cell):
    full = np.full((SIZE, SIZE), 255, "u1")
    if os.path.exists(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *GREY, "-"], capture_output=True, check=True).stdout
        full = np.frombuffer(raw, "u1").reshape(SIZE, SIZE).copy()
    x, y = index % 3 * CELL, index // 3 * CELL
    full[y:y + CELL, x:x + CELL] = cell
    subprocess.run(["ffmpeg", "-v", "error", "-y", *GREY, "-s", f"{SIZE}x{SIZE}", "-i", "-", path], input=full.tobytes(), check=True)


def _lift(p, v):
    return np.full(len(p["v"]), max(v, p.get("lift", 0)))


def pack(pieces, lod, path, index):
    """One level packed. Pieces marked "free" (weapons, shields, capes) move away from the man, so they neither cast nor take
    baked shade: they keep the vertex shade, lifted so that no side of them goes black."""
    def packed(ps, low):
        if not ps:
            return None
        d = U.pack(ps)
        corner_lift = np.concatenate([_lift(p, low)[p["f"].reshape(-1)] for p in ps])
        lift = np.zeros(len(d["pos"]))
        np.maximum.at(lift, d["idx"], corner_lift)
        return d | {"lift": lift}
    body = [p for p in pieces if not p.get("free")]
    a, b = packed(body, .15 if lod == 0 else .35), packed([p for p in pieces if p.get("free")], .62)
    if lod == 0:
        tmp = os.path.join(tempfile.gettempdir(), f"kit_shade_{os.getpid()}.png")
        lift = a["lift"]
        keys = {k: v for k, v in a.items() if k != "lift"}
        baked = bake_shade(keys | {"v0": np.arange(len(a["pos"]))}, tmp, size=CELL, samples=56, reach=.16, margin=4)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, *GREY, "-"], capture_output=True, check=True).stdout
        _put(path, index, np.frombuffer(raw, "u1").reshape(CELL, CELL))
        os.remove(tmp)
        near = (baked.pop("near") * CELL + (index % 3 * CELL, index // 3 * CELL)) / SIZE
        a = baked | {"near": near, "lift": lift[baked.pop("v0")]}
        a.pop("fine")
    parts = [x for x in (a, b) if x]
    if len(parts) == 2 and "near" in a:
        b["near"] = np.zeros((len(b["pos"]), 2))
    out = {k: np.concatenate([x[k] for x in parts]) for k in parts[0] if k != "idx"}
    out["idx"] = np.concatenate([parts[0]["idx"]] + [x["idx"] + len(parts[0]["pos"]) for x in parts[1:]])
    out["tone"] = np.interp(out["pos"][:, 1], (0, .5, 1.1, 1.6), (.80, .88, .97, 1.0))
    return out
