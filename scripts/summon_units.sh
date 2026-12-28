#!/bin/sh
# Summoners and summons (assets_src/units/summons.py): scripts/summon_units.sh [ids]. Then scripts/unit_maps.sh <race> U19 U20 U21.
cd "$(dirname "$0")/.."
ids="${*:-H-U19 H-U20 H-U21 E-U19 E-U20 E-U21 N-U19 N-U20 N-U21}"
run() { r=$(case $1 in H-*) echo human;; E-*) echo elf;; *) echo necropolis;; esac); shift
	nice -n 10 timeout 560 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/summons.py -- "game/assets/$r/units" "assets_src/units/kit_cache/$r" "$@" 2>&1 | grep -E "^[HEN]-U|joined|Error|File \"|Traceback"; }
for r in H E N; do
	mine=$(for i in $ids; do case $i in $r-*) echo $i;; esac; done)
	[ "$mine" ] || continue
	mkdir -p assets_src/units/kit_cache/$(case $r in H) echo human;; E) echo elf;; N) echo necropolis;; esac)
	for i in $mine; do run $i $i & done; wait
	run $r-join join $mine
done
