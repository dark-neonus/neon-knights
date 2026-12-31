#!/bin/sh
# Renders the map pictures of the battle setup page, one map and race at a time, two at once: scripts/previews.sh
# MAPS="L01 L03" WEATHERS=W01,W09 limit it. About 10 minutes for all.
cd "$(dirname "$0")/.." || exit 1
export out="$PWD/game/ui/art/previews"; mkdir -p "$out"
export all=${WEATHERS:-W01,W02,W16,W03,W09,W18,W04,W05,W19,W07,W12,W20,W15}
for m in ${MAPS:-L01 L02 L07 L08 L09 L03 L03D L04 L05 L05D L06 L06D}; do
	case $m in L03*|L04|L05*|L06*) races="human elf necropolis" ;; *) races=human ;; esac
	for r in $races; do echo "$m $r"; done
done | xargs -P2 -n2 sh -c 'scripts/turn.sh tools/godot/godot --path game --resolution 320x200 -- previews "$out" "$0" "$all" "$1" 2>&1 | grep -E "ERROR" | head -3; echo "$0 $1 done"'
tools/godot/godot --path game --headless --import >/dev/null 2>&1
# pictures are kept lossy in the game too: a tenth of the size
sed -i 's#^compress/mode=0#compress/mode=1#' "$out"/*.webp.import
tools/godot/godot --path game --headless --import >/dev/null 2>&1
echo "$(ls "$out"/*.webp | wc -l) pictures, $(du -ch "$out"/*.webp | tail -1 | cut -f1)"
