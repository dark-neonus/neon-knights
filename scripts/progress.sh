#!/bin/sh
# Saves a labelled progress picture: scripts/progress.sh <image> <name> <label>
# Files are numbered in order: progress/001_name.png
set -e
root=$(dirname "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)") # the main folder, also from a worktree
[ "$PROGRESS_LOCK" ] || exec env PROGRESS_LOCK=1 flock "$root/tools/.progress.lock" "$0" "$@" # several workers save pictures
cd "$(dirname "$0")/.."
last=$(ls "$root"/progress "$root"/worktrees.local/*/progress 2>/dev/null | grep -oE '^[0-9]{3}' | sort -n | tail -1 | sed 's/^0*//')
out=$(printf 'progress/%03d_%s.png' $((${last:-0} + 1)) "$2")
txt=$(mktemp)
printf '%s  |  %s' "$(date '+%Y-%m-%d %H:%M')" "$3" > "$txt"
ffmpeg -v error -y -i "$1" -vf "scale=1600:-2,pad=iw:ih+44:0:44:color=0x15151c,drawtext=textfile='$txt':expansion=none:x=14:y=12:fontsize=21:fontcolor=white" "$out"
rm "$txt"
echo "$out"
