#!/bin/sh
# Units on the kit of their people: scripts/kit_units.sh <race> [ids]. A race needs assets_src/units/kit/<race>_sheet.py (its picture)
# and assets_src/units/kit_<race>.py (its units); they go to game/assets/<race>/units. No ids: all its kit units.
cd "$(dirname "$0")/.."
race=${1:?race}; shift
(cd assets_src/units && "$PWD/../../tools/voice/env/bin/python" -m kit.${race}_sheet) || exit 1
tools/blender/blender -b -t 4 --python-exit-code 1 -P assets_src/units/kit_$race.py -- "$PWD/game/assets/$race/units" "$@" 2>&1 | grep -vE '^Blender|^$'
