#!/bin/sh
# Renders the map pictures of the battle setup page (about a minute): scripts/previews.sh
cd "$(dirname "$0")/.." || exit 1
out="$PWD/game/ui/art/previews"; mkdir -p "$out"
all=${WEATHERS:-W01,W02,W03,W04,W05,W06,W07,W08,W09,W10,W11,W12,W13,W14,W15,W16,W17,W18,W19,W20,W21}
one() { nice tools/godot/godot --audio-driver Dummy --path game --resolution 320x200 -- previews "$out" "$@" 2>&1 | grep -E "ERROR" ; }
one L01,L02 $all & one L03,L03D $all human & one L03,L03D $all elf & one L03,L03D $all necropolis & wait
one L04 $all human & one L04 $all elf & one L04 $all necropolis & wait
one L07,L08,L09 $all & one L05,L05D,L06,L06D $all human & one L05,L05D,L06,L06D $all elf & one L05,L05D,L06,L06D $all necropolis & wait
tools/godot/godot --path game --headless --import >/dev/null 2>&1
echo "$(ls "$out"/*.jpg | wc -l) pictures"
