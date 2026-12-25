#!/bin/sh
# Starts the game. Run ./build.sh first after a fresh checkout.
cd "$(dirname "$0")" && exec tools/godot/godot --path game "$@"
