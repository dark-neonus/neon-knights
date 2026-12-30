#!/bin/bash
# Records one shot of the film camera: scripts/film.sh <shot.json> <out> [size, 1920x1080]
# With "stills" in the shot only the pictures <out>.1.png ... are made, else <out>.mp4 (60 pictures a second, with the sounds of the game).
# QUICK=1: small and 20 pictures a second, to judge the camera; also writes <out>.jpg, a sheet of nine pictures.
# The fields of a shot stand at the top of game/tests/film.gd. Takes its turn at the graphics card by itself.
set -eu
cd "$(dirname "$0")/.."
shot=$(realpath "$1"); mkdir -p "$(dirname "$2")"; out=$(realpath -m "$2"); size=${3:-1920x1080}; fps=60
[ -z "${QUICK:-}" ] || { size=640x360; fps=20; }
export XDG_DATA_HOME=${XDG_DATA_HOME:-$PWD/worktrees.local/tmp/xdg}; mkdir -p "$XDG_DATA_HOME"
if grep -q '"stills"' "$shot"; then
	scripts/turn.sh tools/godot/godot --disable-vsync --path game --resolution "$size" --fixed-fps 60 -- film "$shot" "$out" > "$out.log" 2>&1 || true
	grep -E "SCRIPT ERROR|film: unknown|ERROR: film" -A2 "$out.log" | head; grep "film:" "$out.log"; ls "$out".*.png; exit
fi
raw="$out.raw.avi"
scripts/turn.sh tools/godot/godot --disable-vsync --path game --resolution "$size" --write-movie "$raw" --fixed-fps $fps -- film "$shot" "$out" > "$out.log" 2>&1 || true
grep -E "SCRIPT ERROR|film: unknown" -A2 "$out.log" | head; grep "film:" "$out.log"
from=$(sed -n 's/^film: begins at frame \([0-9]*\).*/\1/p' "$out.log"); [ -n "$from" ] || { tail -5 "$out.log"; exit 1; }
long=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("length", 5.0))' "$shot")
ffmpeg -v error -y -ss "$(python3 -c "print($from / $fps)")" -i "$raw" -t "$long" -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 256k "$out.mp4"
rm -f "$raw"
# A covered window is not drawn (seen on Wayland): such a take stands still.
real=$(ffmpeg -hide_banner -i "$out.mp4" -vf mpdecimate=hi=200:lo=100:frac=.02 -f null - 2>&1 | grep -o "frame= *[0-9]*" | tail -1 | tr -dc 0-9)
python3 -c "import sys; sys.exit($real < .6 * $fps * $long)" || { echo "FROZEN: only $real different pictures"; mv "$out.mp4" "$out.frozen.mp4"; exit 1; }
[ -z "${QUICK:-}" ] || ffmpeg -v error -y -i "$out.mp4" -vf "fps=9/$long,scale=426:-1,tile=3x3" -frames:v 1 "$out.jpg"
ffprobe -v error -show_entries format=duration,size -of csv=p=0 "$out.mp4"
