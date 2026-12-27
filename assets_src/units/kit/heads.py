"""Finished animal heads (made by kit/heads/make.py) as kit pieces. In a race's kit file:

    from kit import heads
    ps.append(heads.piece(K, "lion", mat="lionhead"))                                     # the black knight's shoulder
    ps.append(heads.piece(K, "lion", mat="lionhead", at=(-.265, 1.665, .075), scale=.62))  # smaller, for the captain
    ps.append(heads.piece(K, "raven", mat="ravenhood"))                                   # also "owl", "bear"

The beasts' parts (kit/heads/make2.py). Their origin is where they sit in the model (bind pose), so no `at` is needed:

    ps.append(heads.piece(K, "eaglehead", mat="eaglehead", w=heads.eagle_weights(b)))          # over the old head
    ps.append(heads.piece(K, "eaglebody", mat="eaglebody", w=heads.weights_from(old_body)))    # old_body: b.form.levels()[lod]
    #   of the old body keep then only the legs and feet (faces below y = .92); wings and tail stay
    ps.append(heads.piece(K, "deerskull", mat="deerskull"))     # on the dryad's staff, inside its weapon() merge
    ps.append(heads.piece(K, "woodowl", mat="woodowl"))         # the elf woman's right shoulder, instead of shoulder_owl()
    ps.append(heads.piece(K, "lionmask", mat="lionmask", w=b.w("head")))    # the elephant (model of elephant.py)
    ps.append(heads.piece(K, "mossbear", mat="mossbear", w=b.w("head")))    # the giant bear: covers its head, replaces the root antlers

For a beast that is not built with a kit, heads.arrays(name, lod) gives its corners, faces, normals and uv.

and in the race's sheet file, one 512 cell of the layout for each head, under the same name:

    pieces["lionhead"] = heads.cell("lion")   # (rgb, alpha); alpha carries the team dye of the raven hood
"""
import os
import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heads")
# name: (where its origin goes, bone). lion: middle of its skull; owl and raven: middle of the man's skull, which stays
# inside them; bear: root of the neck, for the bear man
PLACE = {"lion": ((-.272, 1.668, .075), "spine_03"), "owl": ((0, 1.705, -.008), "Head"), "raven": ((0, 1.705, -.008), "Head"), "bear": ((0, 1.61, .015), "Head"),
         "eaglehead": ((0, 2.055, 1.18), None), "eaglebody": ((0, 0, 0), None), "deerskull": ((0, .70, .01), "hand_r"),
         "woodowl": ((-.225, 1.52, -.04), "clavicle_r"), "lionmask": ((0, 1.34, .86), None), "mossbear": ((0, 1.22, .98), None)}


SMOOTH = {"owl": 42, "lion": 42, "eaglehead": 42, "eaglebody": 42, "mossbear": 42, "lionmask": 42}  # clear planes


def cell(name, size=512):
    """The picture of a head for the race's sheet: (rgb, alpha) from 0 to 1."""
    from PIL import Image  # the sheets are built outside Blender
    a = np.asarray(Image.open(f"{HERE}/{name}.png").convert("RGBA").resize((size, size), Image.LANCZOS), float) / 255
    return a[..., :3], a[..., 3]


def arrays(name, lod=0):
    """Corners (about the part's origin), faces, normals and uv (faces, 3, 2; v down, inside its own picture)."""
    d = np.load(f"{HERE}/{name}.npz")
    return d[f"v{lod}"].astype(float), d[f"f{lod}"], d[f"n{lod}"].astype(float), d[f"uv{lod}"].astype(float)


def eagle_weights(b):
    """The eagle's head: it turns with the neck."""
    def held(v):
        t = np.clip((v[:, 2:] - .75) / .3, 0, 1)
        return b.w("neck")(v) * t + b.w("body")(v) * (1 - t)
    return held


def weights_from(old):
    """Weights of the nearest corner of a part that is skinned already: for a body that takes its place."""
    ov, ow = np.asarray(old["v"], float), np.asarray(old["w"])
    return lambda v: ow[np.concatenate([((v[i:i + 500, None] - ov[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(v), 500)])]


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
