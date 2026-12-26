#!/bin/sh
# Rebuilds the later Human units (U04, U06 to U11) after scripts/units.sh: scripts/more_units.sh [unit ids, or "clips"]. races.sh builds all units of the other races.
cd "$(dirname "$0")/.."
nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/human2.py -- "$PWD/game/assets/human/units" "$@" 2>&1 | grep -vE '^Blender|^$'
