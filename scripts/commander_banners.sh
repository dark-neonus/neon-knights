#!/bin/bash
# Renders the banners of the commanders and the crests of the peoples: scripts/commander_banners.sh [look FOLDER]
# With `look` only rough pictures into FOLDER; without it into the game, with the arms alone for the cloth in the battle.
set -e
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
names() { for r in human elf necropolis; do for f in malachar ozymar kragmar thalassar thalassar2; do echo "${r}_$f$1"; done; done; }
render() { tools/blender/blender -b -P "assets_src/ui/$1.py" -- "$2" "$3" "${@:4}" 2>&1 | grep -E "Traceback|Error:|^  File" ; true; }
for r in human elf necropolis; do mkdir -p "$tmp/$r"; render $r 2 "$tmp/$r" crest & done; wait
mkdir -p "$tmp/c"; all=($(names "")); [ "$1" = look ] || all+=($(names _mark))
half=$((${#all[@]} / 2)); render commanders 2 "$tmp/c" "${all[@]:0:half}" & render commanders 2 "$tmp/c" "${all[@]:half}" & wait
tools/voice/env/bin/python assets_src/ui/commanders_finish.py "$tmp" "${2:-}"
