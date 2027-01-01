#!/bin/sh
# Surface maps of the units on the kit (assets_src/units/kit/unit_maps.py), three side by side: scripts/unit_maps.sh [race] [ids]
# No race: all three. No ids: all that are not ghosts or great beasts. Run again for units after scripts/kit_units.sh.
cd "$(dirname "$0")/.."
races="${1:-human elf necropolis}"; [ $# -gt 0 ] && shift
for race in $races; do
	ids="$*"
	[ "$ids" ] || ids=$(python3 -c 'import json, sys; print(*[k[2:] for k, u in json.load(open(sys.argv[1]))["units"].items() if u.get("kit") and not u.get("ghost") and k[2:] != "U11"])' game/assets/$race/units/meta.json)
	for id in $ids; do echo "$race ${id#[HEN]-}"; done
done | xargs -P 3 -n 2 sh -c 'p=unit_maps; [ "$1" = U11 ] && p=beast_maps # a great beast has a bake of its own
	nice -n 10 timeout 600 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/kit/$p.py -- "$0" "$1" 2>&1 | grep -E "^total|Error|Traceback"'
