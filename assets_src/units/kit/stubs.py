"""Units made by scripts/new_unit.sh: assets_src/units/stubs/<ID>.py starts as the model of another unit."""
import glob, os, runpy, sys

import common
from kit import bake

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stubs")


def add(letter, ids, entry, maker, units):
    """The ids with a shade cell and the entry function, with the stubs of this people added."""
    stubs = {os.path.basename(f)[:-3]: runpy.run_path(f) for f in sorted(glob.glob(f"{FOLDER}/{letter}-*.py"))}
    fns = {i: fn for i, _, fn in units}

    def both(uid):
        if uid not in stubs:
            return entry(uid)
        s = stubs[uid]
        common.FORMS[uid] = common.FORMS[s["BASE"]]  # how his body is shaped
        made = dict(entry(s["BASE"]), name=s["NAME"])
        if "beast" not in made:  # riders and beasts keep the mesh of their source
            made["make"] = maker(lambda: s["shape"](fns[s["BASE"]]))
            made.pop("arms", None)
            # no cell of its own on kit_shade.png (the atlas would move for all): it borrows the shade of its source
            cache = sys.argv[sys.argv.index("--") + 2]
            made["pack"] = lambda ps, lod: bake.pack(ps, lod, f"{cache}/{uid}.borrowed.npz", ids.index(s["BASE"]), len(ids))
        return made

    return list(ids), both
