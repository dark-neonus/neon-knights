#!/bin/sh
# Rebuilds all buildings, siege engines, their textures and castle layouts: scripts/buildings.sh [race H|N|E|X] [ids like B01 S01...]
cd "$(dirname "$0")/.." || exit 1
out="$PWD/game/assets"
one() { nice tools/blender/blender -b --python-exit-code 1 -P assets_src/buildings/build.py -- "$out" "$@" 2>&1 | grep --line-buffered -vE '^Blender|^$'; }
if [ $# -gt 0 ]; then one "$@"; else
	one H & one N & one E & wait
	one X
fi
python3 assets_src/buildings/finish.py "$out"
