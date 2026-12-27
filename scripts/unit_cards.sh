#!/bin/sh
# Photographs the units for their cards; after every change of a model: scripts/unit_cards.sh [H-U07,E-U01] (all without ids)
cd "$(dirname "$0")/.." || exit 1
scripts/turn.sh tools/godot/godot --path game --resolution 320x200 -- cards "$PWD/game/ui/art/skins" "$@" 2>&1 | grep -E "ERROR|error" && exit 1
tools/godot/godot --path game --headless --audio-driver Dummy --import >/dev/null 2>&1
echo "$(ls game/ui/art/skins/*/unit_*.jpg | wc -l) cards"
