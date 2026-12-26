#!/bin/sh
# Times huge battles on the map with two castles: scripts/army_bench.sh [men,men,...] [folder for pictures] [key=value ...]
cd "$(dirname "$0")/.."
export XDG_DATA_HOME="${XDG_DATA_HOME:-$(mktemp -d)}" # the player's own settings stay untouched
exec scripts/turn.sh tools/godot/godot --path game --resolution 1920x1080 res://tests/army_bench.tscn -- "$@"
