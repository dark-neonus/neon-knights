#!/bin/sh
# Builds the native library and copies it into the Godot project.
set -e
cd "$(dirname "$0")"
scripts/cargo.sh build --release
mkdir -p game/bin && cp native/target/release/libnk_native.so game/bin/
