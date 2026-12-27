#!/bin/sh
# Rebuilds all unit models, animations and the texture atlas.
cd "$(dirname "$0")/.."
tools/blender/blender -b --python-exit-code 1 -P assets_src/units/human.py -- "$PWD/game/assets/human/units" 2>&1 | grep -vE '^Blender|^$'
scripts/more_units.sh && exec scripts/kit_units.sh human # the later units need the fresh list; the kit dresses the first seven anew
