#!/bin/sh
# Cargo in its turn: three may run at once over all worktrees, four threads each, so that the computer stays usable.
locks=$(dirname "$(git -C "$(dirname "$0")" rev-parse --path-format=absolute --git-common-dir)")/tools
capped=$(cd "$(dirname "$0")" && pwd)/capped.sh
cd "$(dirname "$0")/../native" || exit 1
while :; do
	for lane in 1 2 3; do
		exec 9> "$locks/.cargo.$lane.lock"
		flock -n 9 && CARGO_BUILD_JOBS=${JOBS:-4} exec "$capped" nice -n 10 mise x rust@1.99.0 -- cargo "$@"
	done
	sleep .5
done
