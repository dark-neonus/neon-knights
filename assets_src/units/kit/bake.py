"""Occlusion picture of a people, kit_shade.png: one cell for each unit's finest level. A unit built again replaces only its cell."""
import hashlib, os, subprocess
import numpy as np
from common import U, bake_shade

SIZE, ACROSS, CELL = 2048, 3, 682  # nine units on one picture
GREY = ["-f", "rawvideo", "-pix_fmt", "gray"]


def grid(units):
    """A people with more than nine units gets smaller cells; all its units must then be built again."""
    global ACROSS, CELL
    ACROSS = max(3, int(np.ceil(np.sqrt(units))))
    CELL = SIZE // ACROSS


def join(path, cells):
    """Puts the cells (number -> CELL x CELL bytes) on the shared picture; the others stay."""
    full = np.full((SIZE, SIZE), 255, "u1")
    if os.path.exists(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *GREY, "-"], capture_output=True, check=True).stdout
        full = np.frombuffer(raw, "u1").reshape(SIZE, SIZE).copy()
    for index, cell in cells.items():
        x, y = index % ACROSS * CELL, index // ACROSS * CELL
        full[y:y + CELL, x:x + CELL] = cell
    subprocess.run(["ffmpeg", "-v", "error", "-y", *GREY, "-s", f"{SIZE}x{SIZE}", "-i", "-", path], input=full.tobytes(), check=True)


def _lift(p, v):
    return np.full(len(p["v"]), max(v, p.get("lift", 0)))


def pack(pieces, lod, cache, cell):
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
    if lod == 0:  # baked again only when the finest shape of the unit has changed
        key = hashlib.sha1(np.round(a["pos"], 4).tobytes() + a["idx"].tobytes() + (b"" if ACROSS == 3 else bytes([ACROSS]))).hexdigest()
        if not os.path.exists(cache) or str(np.load(cache)["key"]) != key:
            tmp = cache + ".png"
            baked = bake_shade({"pos": a["pos"], "nor": a["nor"], "idx": a["idx"], "v0": np.arange(len(a["pos"]))}, tmp, size=CELL, samples=56, reach=.16, margin=4)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, *GREY, "-"], capture_output=True, check=True).stdout
            np.savez(cache, key=key, v0=baked["v0"], idx=baked["idx"], near=baked["near"], cell=np.frombuffer(raw, "u1").reshape(CELL, CELL))
            os.remove(tmp)
        got = np.load(cache)
        a = {k: v[got["v0"]] for k, v in a.items() if k != "idx"} | {"idx": got["idx"], "raw_near": got["near"]}
    parts = [x for x in (a, b) if x]
    if lod == 0:  # from the place within the cell to the place on the picture
        a["near"] = (a.pop("raw_near") * CELL + (cell % ACROSS * CELL, cell // ACROSS * CELL)) / SIZE
        if b:
            b["near"] = np.zeros((len(b["pos"]), 2))
    out = {k: np.concatenate([x[k] for x in parts]) for k in parts[0] if k != "idx"}
    out["idx"] = np.concatenate([parts[0]["idx"]] + [x["idx"] + len(parts[0]["pos"]) for x in parts[1:]])
    out["tone"] = np.interp(out["pos"][:, 1], (0, .5, 1.1, 1.6), (.80, .88, .97, 1.0))
    return out
