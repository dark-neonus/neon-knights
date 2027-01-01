#!/bin/sh
# Runs a command with a ceiling on its memory (MEM=12G by default) in a group of its own: one that runs wild dies alone
# and takes neither the computer nor the editor it was started from with it. Without systemd it simply runs.
if [ -z "$NK_CAPPED" ] && systemd-run --user --scope -q true 2>/dev/null; then
	export NK_CAPPED=1
	exec systemd-run --user --scope -q -p MemoryMax=${MEM:-12G} -p MemorySwapMax=512M -- "$@"
fi
exec "$@"
