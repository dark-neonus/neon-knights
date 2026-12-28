#!/bin/sh
# Rebuilds the close-up arms, weapons and shields: scripts/first_person.sh [ids]. Run after units.sh or races.sh.
cd "$(dirname "$0")/.." && nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/first_person.py -- "$@" 2>&1 | grep -vE '^Blender|^$'

# The hands of those who throw fire can open.
case "$*" in ""|*U09-arms*|*U12-arms*) python3 assets_src/units/open_hand.py;; esac

# Weapons and shields: the very parts the kit units carry.
if [ $# -eq 0 ]; then for r in human elf necropolis; do nice -n 10 tools/blender/blender -b -t 2 --python-exit-code 1 -P assets_src/units/first_person_kit.py -- $r 2>&1 | grep -E '^[HEN]-W|Error'; done; fi
