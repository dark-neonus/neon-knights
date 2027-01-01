#!/bin/sh
# Walks up every great building, all races side by side.
cd "$(dirname "$0")/.."
for r in human elf necropolis; do scripts/capped.sh nice timeout 100 tools/godot/godot --path game --headless -- climb $r 2>&1 | grep -E "stuck|top|CLIMB|ERROR|error|at:" & done
wait
