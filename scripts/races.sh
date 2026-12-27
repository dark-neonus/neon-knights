#!/bin/sh
# Rebuilds the soldiers of the other races: scripts/races.sh [necropolis|elf] [unit ids or "clips", to rebuild only those]
cd "$(dirname "$0")/.."
races=${1:-necropolis elf}
[ $# -gt 0 ] && shift
log=$(mktemp)
for r in $races; do
	nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P "assets_src/units/${r}2.py" -- "$PWD/game/assets/$r/units" "$@" >"$log" 2>&1
	code=$?
	grep -vE '^Blender|^$' "$log"
	[ $code -eq 0 ] || { rm "$log"; exit $code; }
	if [ -f "assets_src/units/kit_$r.py" ]; then # the kit dresses its units anew, so the older look cannot come back
		rm -rf "assets_src/units/kit_cache/$r"/*.key
		scripts/kit_units.sh "$r" || { rm "$log"; exit 1; }
	fi
done
rm "$log"
