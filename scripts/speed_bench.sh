#!/bin/sh
# Cost of each part of a picture in a frozen fight: ALONE=1 scripts/speed_bench.sh [men] [folder] [key=value ...]
cd "$(dirname "$0")/.."
export XDG_DATA_HOME="${XDG_DATA_HOME:-$(mktemp -d)}"
exec scripts/turn.sh tools/godot/godot --path game --resolution 1920x1080 --fullscreen res://tests/speed_bench.tscn -- "$@"
