#!/bin/sh
# Starts Neon Knights: the version named in `current`. A new version that never reaches the menu is given up for `previous`.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
back() { cp previous current; rm -f unproven tried; echo "The new version did not start, going back to $(cat current)."; }
[ -f unproven ] && [ -f tried ] && back
while :; do
	v=$(cat current)
	[ -f unproven ] && : > tried
	"./versions/$v/neon-knights.x86_64" --main-pack "versions/$v/game.pck" "$@"
	code=$?
	[ "$(cat current)" != "$v" ] && continue # updated: start the new one
	if [ -f unproven ]; then back; [ $code != 0 ] && continue; fi
	exit $code
done
