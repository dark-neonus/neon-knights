"""Where the file of an ID lies below game/assets: H-B01 is human/buildings/H-B01.glb. The same rule stands in game/assets/assets.gd."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = ROOT + "/game/assets"
RACES = {"H": "human", "E": "elf", "N": "necropolis", "X": "shared"}
KINDS = {"U": "units", "W": "units", "B": "buildings", "D": "buildings", "S": "machines", "P": "props", "T": "music", "V": "voices", "F": "effects"}


def folder(pid, out=ASSETS, kind=None):
    """Folder of an ID, made if missing. `out` is game/assets or a work folder of the same shape."""
    d = f"{out}/{RACES[pid[0]]}/{kind or KINDS[pid[2]]}"
    os.makedirs(d, exist_ok=True)
    return d


def place(pid, ext, out=ASSETS, kind=None):
    return f"{folder(pid, out, kind)}/{pid}.{ext}"
