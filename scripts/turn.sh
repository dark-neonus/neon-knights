#!/bin/sh
# Runs a heavy command (Godot, Blender, browser) in its turn: low priority, at most 170 s. All git worktrees share the locks,
# which lie in the main folder. Two things may use the graphics card side by side; ALONE=1 takes both turns, for measuring speed.
# Builds of units (processor only) have three lanes, one build at a time in each worktree.
# The game stays silent, the player may be in a call: SOUND=1 lets it be heard.
case "$1" in *godot) [ "$SOUND" ] || { game=$1; shift; set -- "$game" --audio-driver Dummy "$@"; };; esac
here=$(dirname "$0")
locks=$(dirname "$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)")/tools
[ -f "$locks/gpu_env.sh" ] && . "$locks/gpu_env.sh" # a computer whose graphics driver has to be named (not in git)
case "$*" in
	*kit_units.sh*|*blender*assets_src/units/kit*) ;;
	*)
		if [ "$ALONE" ]; then
			exec 9> "$locks/.turn.lock" 8> "$locks/.film.lock"
			flock 9; flock 8
			exec "$here/capped.sh" nice -n 5 timeout ${LIMIT:-170} "$@"
		fi
		while :; do
			for lane in .film.lock .turn.lock; do
				exec 9> "$locks/$lane"
				flock -n 9 && exec "$here/capped.sh" nice -n 10 timeout ${LIMIT:-170} "$@"
			done
			sleep .5
		done;;
esac
exec 8> "$locks/.build.$(git -C "$here" rev-parse --show-toplevel | tr / _).lock"
flock 8
while :; do
	for lane in 1 2 3; do
		exec 9> "$locks/.build.$lane.lock"
		flock -n 9 && exec "$here/capped.sh" nice -n 10 timeout ${LIMIT:-170} "$@"
	done
	sleep 1
done
