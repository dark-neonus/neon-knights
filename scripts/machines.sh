#!/bin/sh
# Builds the war machines of all races into game/assets/<people>/machines. Usage: scripts/machines.sh [work folder] [race H|E|N] [ids like S01, textures]
cd "$(dirname "$0")/.." || exit 1
out=${1:-/tmp/machines}; races=${2:-H E N}; [ $# -gt 0 ] && shift; [ $# -gt 0 ] && shift
if [ -z "$INSTALL_ONLY" ]; then
	for r in $races; do nice tools/blender/blender -b -t 1 --python-exit-code 1 -P assets_src/buildings/machines.py -- "$out" "$r" "$@" || exit 1; done
fi
python3 - "$out" <<'P'
import glob, json, os, shutil, sys
sys.path.insert(0, "assets_src/base")
from places import RACES
out, lists = sys.argv[1], "game/assets/shared/machines.json"
for f in glob.glob(out + "/*.glb") + glob.glob(out + "/*.png"):
    name = os.path.basename(f)
    to = f"game/assets/{RACES[name[0] if f.endswith('.glb') else name[-5]]}/machines"
    os.makedirs(to, exist_ok=True)
    shutil.copy(f, to)
    if f.endswith(".png") and not os.path.exists(f"{to}/{os.path.basename(f)}.import"):  # same settings as the castles
        n = "normal" in f
        open(f"{to}/{os.path.basename(f)}.import", "w").write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=2\ncompress/normal_map={int(n)}\nmipmaps/generate=true\n')
meta = json.load(open(lists))
for f in glob.glob(out + "/.meta_*m.json"):
    meta.update(json.load(open(f)))
json.dump(meta, open(lists, "w"), indent=1)
P
scripts/capped.sh tools/godot/godot --path game --headless --import >/dev/null 2>&1
