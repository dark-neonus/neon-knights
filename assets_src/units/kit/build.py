"""Inside Blender: builds one unit of a people into a part file, or joins the parts into meta.json, clips and kit_shade.png.
Every unit is its own process (kit/drive.py starts them), so shared files are written only by the join."""
import json, os, pickle, sys
import numpy as np
import common
from common import U, BONES, write, write_clips, old_clips
from . import bake


def _cached_clips(rig, cache):
    """The common movements take long to make and never change between units."""
    src = [common.SRC + "/base/rig.py", common.HERE + "/clips.py", common.HERE + "/more_clips.py"]
    path, make = f"{cache}/clips_{int(max(os.path.getmtime(p) for p in src))}.pkl", rig.all_clips

    def clips():
        if os.path.exists(path):
            with open(path, "rb") as f:
                return pickle.load(f)
        made = make()
        with open(f"{path}.{os.getpid()}", "wb") as f:
            pickle.dump(made, f)
        os.replace(f"{path}.{os.getpid()}", path)
        return made
    rig.all_clips = clips


def _keep_shared(rig, out, clips, own):
    """Movements that other units added to the shared ones (the pikemen's) stay, though nothing here makes them."""
    rows = np.fromfile(out + "/clips.bin", "<f4").reshape(-1, len(BONES), 3, 4)
    bind = np.array([rig.bind[b] for b in BONES])
    for name, c in clips.items():
        if name not in rig.made and name not in own and name not in getattr(rig, "beast_clips", {}):
            skin = np.tile(np.eye(4), (c["frames"], len(BONES), 1, 1))
            skin[:, :, :3] = rows[c["start"]:c["start"] + c["frames"]]
            rig.made[name] = skin @ bind, c["loop"]


def run(race, rig, ids, unit):
    """ids: the kit units of the race in the order of their cells on kit_shade.png. unit(uid) -> its entry for common.write.
    Arguments after "--": out folder, cache folder, then a unit id or "join" and ids."""
    out, cache, what, *rest = sys.argv[sys.argv.index("--") + 1:]
    _cached_clips(rig, cache)
    if what != "join":
        u = {"pack": lambda ps, lod: bake.pack(ps, lod, f"{cache}/{what}.shade.npz", ids.index(what), len(ids))} | unit(what)  # a great beast packs itself
        write(out, race, rig, None, None, {what: u}, {}, None, part=f"{cache}/{what}.part.npz")
        return
    with open(out + "/meta.json") as f:
        meta = json.load(f)
    own, cells = old_clips(out, meta), {}
    for uid in rest:
        p = np.load(f"{cache}/{uid}.part.npz")
        meta["units"][uid] = json.loads(str(p["meta"]))
        own.update({n: (p["clip_" + n], loop) for n, loop in json.loads(str(p["loops"])).items()})
        if os.path.exists(f"{cache}/{uid}.shade.npz"):  # riders have none
            cells[ids.index(uid)] = np.load(f"{cache}/{uid}.shade.npz")["cell"]
    rig.made = rig.all_clips()
    _keep_shared(rig, out, meta["clips"], own)
    meta["clips"] = write_clips(rig, out + "/clips.glb", own)
    meta["units"] = {k: meta["units"][k] for k in sorted(meta["units"])}
    bake.join(out + "/kit_shade.png", cells, len(ids))
    with open(out + "/meta.json", "w") as f:
        json.dump(meta, f, indent=1)
    print("joined", " ".join(rest))
