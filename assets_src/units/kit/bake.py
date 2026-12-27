"""Occlusion picture of a people, kit_shade.png: one cell for each unit's finest level. A unit built again replaces only its cell."""
import hashlib, os, subprocess
import numpy as np
from common import U, bake_shade

SIZE, CELL = 2048, 682  # nine units on one picture
GREY = ["-f", "rawvideo", "-pix_fmt", "gray"]


def high(count):
    """Height of the shade picture: three cells in a row, at least three rows."""
    return SIZE if count <= 9 else -(-count // 3) * CELL // 4 * 4


def join(path, cells, count=9):
    """Puts the cells (number -> CELL x CELL bytes) on the shared picture; the others stay."""
    H = high(count)
    full = np.full((H, SIZE), 255, "u1")
    if os.path.exists(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *GREY, "-"], capture_output=True, check=True).stdout
        old = np.frombuffer(raw, "u1").reshape(-1, SIZE)
        full[:len(old)] = old[:H]
    for index, cell in cells.items():
        x, y = index % 3 * CELL, index // 3 * CELL
        full[y:y + CELL, x:x + CELL] = cell
    subprocess.run(["ffmpeg", "-v", "error", "-y", *GREY, "-s", f"{SIZE}x{H}", "-i", "-", path], input=full.tobytes(), check=True)


def _lift(p, v):
    return np.full(len(p["v"]), max(v, p.get("lift", 0)))


def pack(pieces, lod, cache, cell, count=9):
    """One level packed. Pieces marked "free" (weapons, shields, capes) move away from the man, so they neither cast nor take
    baked shade: they keep the vertex shade, lifted so that no side of them goes black."""
    def packed(ps, low):
        if not ps:
            return None
        d = U.pack(ps)
        corner_lift = np.concatenate([_lift(p, low)[p["f"].reshape(-1)] for p in ps])
        lift = np.zeros(len(d["pos"]))
        np.maximum.at(lift, d["idx"], corner_lift)
        # a face deep in a hood: dark down to the nose; "hood" below 1 shades the whole of it by that much
        hood = np.zeros(len(d["pos"]))
        np.maximum.at(hood, d["idx"], np.concatenate([np.full(p["f"].size, float(p.get("hood", 0))) for p in ps]))
        dim = np.where(hood > 0, np.interp(d["pos"][:, 1], (1.705, 1.742), (1.0, .32)) * hood, 1.0)
        return d | {"lift": lift, "dim": dim}
    body = [p for p in pieces if not p.get("free")]
    a, b = packed(body, .15 if lod == 0 else .35), packed([p for p in pieces if p.get("free")], .62)
    if lod == 0:  # baked again only when the finest shape of the unit has changed
        key = hashlib.sha1(np.round(a["pos"], 4).tobytes() + a["idx"].tobytes()).hexdigest()
        if not os.path.exists(cache) or str(np.load(cache)["key"]) != key:
            tmp = cache + ".png"
            t = a["idx"].reshape(-1, 3)  # triangles with no area are never seen and can keep the unwrapping busy for ever
            flat = np.linalg.norm(np.cross(a["pos"][t[:, 1]] - a["pos"][t[:, 0]], a["pos"][t[:, 2]] - a["pos"][t[:, 0]]), axis=1) < 2e-10
            baked = bake_shade({"pos": a["pos"], "nor": a["nor"], "idx": t[~flat].ravel(), "v0": np.arange(len(a["pos"]))}, tmp, size=CELL, samples=56, reach=.16, margin=4)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, *GREY, "-"], capture_output=True, check=True).stdout
            np.savez(cache, key=key, v0=baked["v0"], idx=baked["idx"], near=baked["near"], cell=np.frombuffer(raw, "u1").reshape(CELL, CELL))
            os.remove(tmp)
        got = np.load(cache)
        a = {k: v[got["v0"]] for k, v in a.items() if k != "idx"} | {"idx": got["idx"], "raw_near": got["near"]}
    parts = [x for x in (a, b) if x]
    if lod == 0:  # from the place within the cell to the place on the picture
        a["near"] = (a.pop("raw_near") * CELL + (cell % 3 * CELL, cell // 3 * CELL)) / (SIZE, high(count))
        if b:
            b["near"] = np.zeros((len(b["pos"]), 2))
    out = {k: np.concatenate([x[k] for x in parts]) for k in parts[0] if k != "idx"}
    out["idx"] = np.concatenate([parts[0]["idx"]] + [x["idx"] + len(parts[0]["pos"]) for x in parts[1:]])
    out["tone"] = np.interp(out["pos"][:, 1], (0, .5, 1.1, 1.6), (.80, .88, .97, 1.0)) * out.pop("dim")
    return out
