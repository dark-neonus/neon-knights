#!/bin/sh
# Renders the map pictures of the battle setup page, one map and race at a time, two at once: scripts/previews.sh
# One call does all of it (build the library first): import, render, import again with lossy pictures. About 10 minutes for all
# 1014 pictures. MAPS="L01 L03" WEATHERS=W01,W09 limit it. Ends with an error if a picture was not made.
cd "$(dirname "$0")/.." || exit 1
export out="$PWD/game/ui/art/previews"; mkdir -p "$out"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$(mktemp -d)}" # never the player's own settings
import() { scripts/capped.sh timeout 170 tools/godot/godot --audio-driver Dummy --path game --headless --import >/dev/null 2>&1; }
import; stamp=$(mktemp); want=0
export all=${WEATHERS:-W01,W02,W16,W03,W09,W18,W04,W05,W19,W07,W12,W20,W15}
for m in ${MAPS:-L01 L02 L07 L08 L09 L10 L03 L03D L04 L05 L05D L06 L06D}; do
	case $m in L03*|L04|L05*|L06*) races="human elf necropolis" ;; *) races=human ;; esac
	for r in $races; do echo "$m $r"; done
done > "$stamp.jobs"
want=$(( $(wc -l < "$stamp.jobs") * $(echo "$all" | tr , '\n' | wc -l) * 3 )) # three times of day
< "$stamp.jobs" xargs -P2 -n2 sh -c 'scripts/turn.sh tools/godot/godot --path game --resolution 320x200 -- previews "$out" "$0" "$all" "$1" 2>&1 | grep -E "ERROR" | head -3; echo "$0 $1 done"'
made=$(find "$out" -name '*.webp' -newer "$stamp" | wc -l); rm -f "$stamp" "$stamp.jobs"
import
# pictures are kept lossy in the game too: a tenth of the size
sed -i 's#^compress/mode=0#compress/mode=1#' "$out"/*.webp.import
import
echo "$made of $want pictures made, $(ls "$out"/*.webp | wc -l) in all, $(du -ch "$out"/*.webp | tail -1 | cut -f1)"
[ "$made" -eq "$want" ]
