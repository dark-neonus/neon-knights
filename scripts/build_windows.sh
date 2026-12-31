#!/bin/sh
# Cross-builds the native library for Windows x86_64 into game/bin/nk_native.dll, with Zig as linker (see docs/RELEASING.md).
set -e
cd "$(dirname "$0")/.."
ls tools/zig/zig-x86_64-linux-*/zig > /dev/null 2>&1 || ls "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"/tools/zig/zig-x86_64-linux-*/zig > /dev/null
mkdir -p native/target/zig
ln -sf "$PWD/scripts/zig_windows.sh" native/target/zig/dlltool
CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER="$PWD/scripts/zig_windows.sh" \
CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS="-Cdlltool=$PWD/native/target/zig/dlltool" \
	scripts/cargo.sh build --release --target x86_64-pc-windows-gnu
mkdir -p game/bin && cp native/target/x86_64-pc-windows-gnu/release/nk_native.dll game/bin/
