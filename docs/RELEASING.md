# Releasing

## Make a release
1. Set the number in `game/project.godot` (`config/version`) and `native/Cargo.toml` (build once, so `Cargo.lock` follows); in `CHANGELOG.md` rename "Unreleased (x.y.z)" to "x.y.z". Commit, push.
2. `scripts/release.sh` (trial: all in `dist.local/`, about half a minute when the library is built), then `scripts/release.sh --publish` (makes the tag `vX.Y.Z` and the GitHub release).
Trials with an unclean tree: `--dirty`. The updater's own test: `scripts/update_test.sh`.

Files of a release: `neon-knights-linux-x86_64.tar.zst` (new players: unpack, run `neon-knights.sh`), `neon-knights-windows-x86_64.zip` (unpack, run `neon-knights.bat`), `latest.json` (version, oldest version that can be updated, size and sha256 of each file, notes) and the parts `game.pck`, `assets.pck`, library, engine of each system (the two `.pck` files are the same for both and uploaded once). An update downloads only the parts whose sha256 changed (usually `game.pck` 1.4 MB and the library 6 MB; `assets.pck` 600 MB only when art or sound changed).

Only changed parts are uploaded: `latest.json` points at the earlier release ("from") for the others, so never delete an old release that is still pointed at. The full archive comes with every x.y.0 or with `--full`.

## What the player sees
The game asks GitHub once at start (Settings: "Look for updates"; silent when offline). A newer version puts "Version x is ready" on the title page: notes, Update, progress, Cancel. It restarts into the new version. A copy run from the source folder only says `git pull`.

## How to go back
A new version that never reaches the menu is given up by the launcher on its own. By hand: put the old number (see `previous`) into the file `current`. To take back a bad release, delete it on GitHub; players who already have it need a newer number.

## Windows (cross-built on Linux)
One `release.sh` makes both systems. It needs, outside git in the main folder:
- `tools/godot_windows/Godot_v4.8-stable_win64.exe` (the official engine, same version as `tools/godot`; copied as `neon-knights.exe`);
- `tools/zig/zig-x86_64-linux-*/` (Zig, the linker);
- the Rust target (`rustup target add x86_64-pc-windows-gnu`) and `zip`.
In a worktree, link the two `tools/` folders in. `scripts/build_windows.sh` builds `game/bin/nk_native.dll` alone; `scripts/zig_windows.sh` turns rustc's GNU linker arguments into Zig's. The DLL imports only what Windows 10 and later bring (KERNEL32, ntdll, WS2_32, USERENV, bcryptprimitives, the `api-ms-win-*` runtime), so nothing else has to be shipped.

If Wine is installed the release also starts the Windows folder headless. Make the prefix once without Mono and Gecko, so that Wine asks to download nothing:
`WINEPREFIX=$PWD/build/wine WINEDLLOVERRIDES="mscoree,mshtml=" wineboot -i`
Wine is not Windows: before announcing a release, start it once on a real Windows computer.

The player unpacks the zip anywhere they may write (not `Program Files`, or updates fail) and runs `neon-knights.bat`. The program is not signed, so Windows SmartScreen may say "Windows protected your PC": "More info", then "Run anyway". The release notes and README should say so. Signing needs a paid certificate.

Sizes: (0.10.1) the zip for new players 495 MB, unpacked 659 MB: assets.pck 512 MB, engine 160 MB, library 17 MB, game.pck 1.5 MB. An update usually downloads game.pck and the library only.

## Other systems (not made yet)
`Updater.platform()` in `game/profile/updater.gd` is the one place. Android: download the APK and give it to the system installer (same signing key every time, the player consents). Web: reload the page.
