#!/bin/sh
# Renders the unit cards from the game's own models in Blender; run it after new or changed models:
# scripts/unit_cards.sh [race] [U07 U12 ... | all]   without ids: only cards older than their model
# Races are the folders game/assets/<race>/units with a meta.json.
cd "$(dirname "$0")/.." || exit 1
races=
[ -f "game/assets/$1/units/meta.json" ] && { races=$1; shift; }
case "$1" in U*|all|"") ;; *) echo "unknown race or unit: $1"; exit 1;; esac
[ "$races" ] || races=$(ls game/assets/*/units/meta.json | cut -d/ -f3)
want="$*"
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

render() { # <race> <ids>: a few units only, so that the call fits the time limit of turn.sh
	race=$1; shift
	scripts/turn.sh tools/blender/blender -b -t 4 --python-exit-code 1 -P assets_src/ui/scenes.py -- "$race" "$tmp/$race" portraits "$@" > "$tmp/blender.log" 2>&1 || { tail -20 "$tmp/blender.log"; exit 1; }
	for id in "$@"; do [ -f "$tmp/$race/unit_$id.png" ] || { echo "no picture of $race $id"; exit 1; }; done
}

n=0
for race in $races; do
	# "H-U07" for each unit of the race
	units=$(grep -oE '"[A-Za-z]+-U[0-9]+"[[:space:]]*:' "game/assets/$race/units/meta.json" | tr -d '": \t' | sort -u)
	ids=
	for unit in $units; do
		id=${unit#*-}
		case "$want" in
			all) ids="$ids $id";;
			"") [ "game/assets/$race/units/$unit.glb" -nt "game/ui/art/skins/$race/unit_$id.jpg" ] && ids="$ids $id";;
			*) case " $want " in *" $id "*) ids="$ids $id";; esac;;
		esac
	done
	[ "$ids" ] || continue
	echo "$race:$ids"
	printf '%s\n' $ids | xargs -n 6 > "$tmp/calls"
	while read -r chunk <&3; do render "$race" $chunk; done 3< "$tmp/calls"
	tools/art/bin/python assets_src/ui/post.py "$tmp/$race" "$race" || exit 1
	n=$((n + $(echo $ids | wc -w)))
done
[ $n = 0 ] || scripts/capped.sh tools/godot/godot --path game --headless --audio-driver Dummy --import >/dev/null 2>&1 || { echo "Godot import failed"; exit 1; }
echo "$n cards rendered"
