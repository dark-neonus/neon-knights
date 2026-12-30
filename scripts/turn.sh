#!/bin/sh
# Runs a heavy command (Godot, Blender, browser) in its turn: low priority, at most 170 s. All git worktrees share the locks,
# which lie in the main folder. Whatever uses the graphics card runs alone; builds of units (processor only) have three lanes,
# one build at a time in each worktree.
# The game stays silent, the player may be in a call: SOUND=1 lets it be heard.
case "$1" in *godot) [ "$SOUND" ] || { game=$1; shift; set -- "$game" --audio-driver Dummy "$@"; };; esac
here=$(dirname "$0")
locks=$(dirname "$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)")/tools
case "$*" in
	*" -- film "*) # films count their own time, so two may run side by side: one in the common turn, one beside it
		while :; do
			for lane in .film.lock .turn.lock; do
				exec 9> "$locks/$lane"
				flock -n 9 && exec nice -n 10 timeout ${LIMIT:-170} "$@"
			done
			sleep .5
		done;;
	*kit_units.sh*|*blender*assets_src/units/kit*) ;;
	*) exec flock "$locks/.turn.lock" nice -n 10 timeout ${LIMIT:-170} "$@";;
esac
exec 8> "$locks/.build.$(git -C "$here" rev-parse --show-toplevel | tr / _).lock"
flock 8
while :; do
	for lane in 1 2 3; do
		exec 9> "$locks/.build.$lane.lock"
		flock -n 9 && exec nice -n 10 timeout ${LIMIT:-170} "$@"
	done
	sleep 1
done
