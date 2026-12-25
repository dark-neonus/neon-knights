#!/bin/sh
# Runs a graphics-heavy command (Godot, Blender, browser) alone: waits for its turn, low priority, at most 170 s.
exec flock "$(dirname "$0")/../tools/.turn.lock" nice -n 10 timeout 170 "$@"
