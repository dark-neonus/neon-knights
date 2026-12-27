#!/bin/sh
# Runs a graphics-heavy command (Godot, Blender, browser) alone: waits for its turn, low priority, at most 170 s.
# All git worktrees share one lock, which lies in the main folder.
# The game stays silent, the player may be in a call: SOUND=1 lets it be heard.
case "$1" in *godot) [ "$SOUND" ] || { game=$1; shift; set -- "$game" --audio-driver Dummy "$@"; };; esac
root=$(dirname "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)")
exec flock "$root/tools/.turn.lock" nice -n 10 timeout 170 "$@"
