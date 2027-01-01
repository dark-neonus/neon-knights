#!/bin/sh
# A man stumbles about every map; prints the places where he gets stuck. Maps run side by side.
cd "$(dirname "$0")/.."
for a in "L01" "L02" "L03 human" "L03 elf" "L03 necropolis" "L04 human" "L04 elf" "L04 necropolis" "L10"; do
	scripts/capped.sh nice timeout 170 tools/godot/godot --path game --headless -- walk $a 2>&1 | grep -E "trap|under|ERROR|WALK" &
done
wait
