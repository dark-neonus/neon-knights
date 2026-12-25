#!/bin/sh
# Rebuilds the soldiers of the other races: scripts/races.sh [necropolis|elf] [unit ids or "clips", to rebuild only those]
set -e
cd "$(dirname "$0")/.."
races=${1:-necropolis elf}
[ $# -gt 0 ] && shift
for r in $races; do
	nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P "assets_src/races/$r.py" -- "$PWD/game/assets/$r" "$@" 2>&1 | { grep -vE '^Blender|^$' || true; }
	[ -s "game/assets/$r/meta.json" ]
done
