#!/bin/sh
# Builds the native library and copies it into the Godot project.
set -e
cd "$(dirname "$0")/native"
mise x rust@1.99.0 -- cargo build --release
mkdir -p ../game/bin && cp target/release/libnk_native.so ../game/bin/
