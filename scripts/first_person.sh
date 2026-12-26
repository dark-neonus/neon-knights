#!/bin/sh
# Rebuilds the close-up arms, weapons and shields: scripts/first_person.sh [ids]. Run after units.sh or races.sh.
cd "$(dirname "$0")/.." && nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/first_person.py -- "$@" 2>&1 | grep -vE '^Blender|^$'
