"""Finished animal heads (made by kit/heads/make.py) as kit pieces. In a race's kit file:

    from kit import heads
    ps.append(heads.piece(K, "lion", mat="lionhead"))                                     # the black knight's shoulder
    ps.append(heads.piece(K, "lion", mat="lionhead", at=(-.265, 1.665, .075), scale=.62))  # smaller, for the captain
    ps.append(heads.piece(K, "raven", mat="ravenhood"))                                   # also "owl", "bear"

and in the race's sheet file, one 512 cell of the layout for each head, under the same name:

    pieces["lionhead"] = heads.cell("lion")   # (rgb, alpha); alpha carries the team dye of the raven hood
"""
import os
import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heads")
# name: (where its origin goes, bone). lion: middle of its skull; owl and raven: middle of the man's skull, which stays
# inside them; bear: root of the neck, for the bear man
PLACE = {"lion": ((-.272, 1.668, .075), "spine_03"), "owl": ((0, 1.705, -.008), "Head"), "raven": ((0, 1.705, -.008), "Head"), "bear": ((0, 1.61, .015), "Head")}


SMOOTH = {"owl": 42, "lion": 42}  # clear planes


def cell(name, size=512):
    """The picture of a head for the race's sheet: (rgb, alpha) from 0 to 1."""
    from PIL import Image  # the sheets are built outside Blender
    a = np.asarray(Image.open(f"{HERE}/{name}.png").convert("RGBA").resize((size, size), Image.LANCZOS), float) / 255
    return a[..., :3], a[..., 3]


def piece(K, name, mat, at=None, turn=None, scale=1.0, w=None):
    """A head at the kit's level of detail. mat: its cell in the race's layout. turn: 3x3 matrix about the origin."""
    d = np.load(f"{HERE}/{name}.npz")
    spot, bone = PLACE[name]
    v = d[f"v{K.lod}"].astype(float) * scale
    if turn is not None:
        v = v @ np.asarray(turn, float).T
    v = v + (spot if at is None else at)
    size = np.array(K.L.rect[mat][2:], float)
    st = (d[f"uv{K.lod}"] * size - 4) / (size - 8)  # fit_uv keeps 4 px free at the rim; the picture fills the whole cell
    return K.piece(v, d[f"f{K.lod}"], mat, st=st, w=w or bone, smooth=SMOOTH.get(name, 80))


if __name__ == "__main__":  # example call without a kit: python3 assets_src/units/kit/heads.py
    class Kit:
        lod = 0
        L = type("L", (), {"rect": {"cell": (0, 0, 512, 512)}})
        piece = lambda self, v, f, mat, st=None, w=None, smooth=50: {"v": v, "f": f, "uv": st, "w": w}
    for n in PLACE:
        for Kit.lod in range(3):
            p = piece(Kit(), n, "cell")
            assert len(p["uv"]) == len(p["f"]) and p["f"].max() < len(p["v"])
            print(n, Kit.lod, len(p["f"]), "triangles, box", p["v"].min(0).round(3), p["v"].max(0).round(3))
        print(n, "cell", cell(n)[0].shape, "dyed", round(float((cell(n)[1] < .5).mean()), 2))
