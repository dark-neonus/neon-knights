#!/bin/sh
# All tests of the simulation, or those whose name contains a word.
cd "$(dirname "$0")/../native" && exec nice mise x rust@1.99.0 -- cargo test --profile quick "$@"
