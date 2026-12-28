# Releasing

## Make a release
1. Set the number in `game/project.godot` (`config/version`) and `native/Cargo.toml` (build once, so `Cargo.lock` follows); in `CHANGELOG.md` rename "Unreleased (x.y.z)" to "x.y.z". Commit, push.
2. `scripts/release.sh` (trial: all in `dist.local/`, about half a minute when the library is built), then `scripts/release.sh --publish` (makes the tag `vX.Y.Z` and the GitHub release).
Trials with an unclean tree: `--dirty`. The updater's own test: `scripts/update_test.sh`.

Files of a release: `neon-knights-linux-x86_64.tar.zst` (new players: unpack, run `neon-knights.sh`), `latest.json` (version, oldest version that can be updated, size and sha256 of each file, notes) and the four parts `game.pck`, `assets.pck`, library, engine. An update downloads only the parts whose sha256 changed (usually `game.pck` 1.4 MB and the library 6 MB; `assets.pck` 600 MB only when art or sound changed).

Only changed parts are uploaded: `latest.json` points at the earlier release ("from") for the others, so never delete an old release that is still pointed at. The full archive comes with every x.y.0 or with `--full`.

## What the player sees
The game asks GitHub once at start (Settings: "Look for updates"; silent when offline). A newer version puts "Version x is ready" on the title page: notes, Update, progress, Cancel. It restarts into the new version. A copy run from the source folder only says `git pull`.

## How to go back
A new version that never reaches the menu is given up by the launcher on its own. By hand: put the old number (see `previous`) into the file `current`. To take back a bad release, delete it on GitHub; players who already have it need a newer number.

## Other systems (not made yet)
`Updater.platform()` in `game/profile/updater.gd` is the one place. Windows: the same folders with a `.bat` launcher. Android: download the APK and give it to the system installer (same signing key every time, the player consents). Web: reload the page.
