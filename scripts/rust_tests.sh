#!/bin/sh
# All tests of the simulation, or those whose name contains a word.
exec "$(dirname "$0")/cargo.sh" test --profile quick "$@"
