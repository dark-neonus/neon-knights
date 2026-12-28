#!/bin/bash
# Makes a release in dist.local/: scripts/release.sh [x.y.z] [--publish] [--full] [--dirty]. See docs/RELEASING.md.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=dark-neonus/neon-knights
PLAT=linux-x86_64
MINIMUM=0.9.0 # older copies cannot be updated in place
godot=tools/godot/godot
version="" publish="" dirty="" full=""
for a in "$@"; do
	case $a in --publish) publish=1 ;; --dirty) dirty=1 ;; --full) full=1 ;; -*) echo "unknown option $a"; exit 2 ;; *) version=$a ;; esac
done
project=$(sed -n 's/^config\/version="\(.*\)"/\1/p' game/project.godot)
version=${version:-$project}
cargo=$(sed -n 's/^version = "\(.*\)"/\1/p' native/Cargo.toml | head -1)
die() { echo "release: $*" >&2; exit 1; }
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "bad version $version"
[ "$project" = "$version" ] || die "game/project.godot says $project, not $version"
[ "$cargo" = "$version" ] || die "native/Cargo.toml says $cargo, not $version"
# the notes: the CHANGELOG part under "## x.y.z" (a dry run also takes "## Unreleased (x.y.z)")
head_re="^## \[?${version//./\\.}([] ]|$)"
[ -n "$publish" ] || head_re="$head_re|^## Unreleased \(${version//./\\.}\)"
notes=$(RE="$head_re" awk 'on && /^## /{exit} on{print} $0 ~ ENVIRON["RE"]{on=1}' CHANGELOG.md)
[ -n "$notes" ] || die "CHANGELOG.md has no part for $version"
[ -n "$dirty" ] && [ -n "$publish" ] && die "--publish needs a clean tree"
[ -n "$dirty" ] || [ -z "$(git status --porcelain -- game native scripts docs CHANGELOG.md LICENSE)" ] || die "the tree is not clean (commit, or --dirty for a trial)"

[[ $version == *.0 ]] && full=1 # the archive for new players: with every x.y.0; it updates itself to the newest
if [ -n "$publish" ]; then
	git fetch -q origin
	[ -n "$(git branch -r --contains HEAD)" ] || die "push this commit first"
	! gh release view "v$version" --repo "$REPO" > /dev/null 2>&1 || die "v$version is published already"
fi

start=$SECONDS last=$SECONDS
step() { echo "  $((SECONDS - last))s  $*"; last=$SECONDS; }
dist=dist.local
root=$dist/neon-knights
here=$root/versions/$version
up=$dist/upload
rm -rf "$dist"
mkdir -p "$here" "$up" "$root/licences"

./build.sh > "$dist/build.log" 2>&1 || { tail -20 "$dist/build.log"; die "build failed"; }
step "library built"
$godot --headless --audio-driver Dummy --path game --import > "$dist/import.log" 2>&1
step "assets imported"
for pack in game assets; do
	$godot --headless --audio-driver Dummy --path game --export-pack "$pack" "$PWD/$here/$pack.pck" > "$dist/$pack.log" 2>&1
	[ -s "$here/$pack.pck" ] || { tail -20 "$dist/$pack.log"; die "packing $pack failed"; }
done
step "packed"
cp "$(readlink -f $godot)" "$here/neon-knights.x86_64"
cp game/bin/libnk_native.so "$here/"
strip "$here/libnk_native.so"
chmod +x "$here/neon-knights.x86_64"
cp scripts/launcher.sh "$root/neon-knights.sh"
chmod +x "$root/neon-knights.sh"
echo "$version" > "$root/current"
cp LICENSE "$root/licences/NEON-KNIGHTS.txt"
cp docs/ASSETS.md "$root/licences/"
$godot --headless --audio-driver Dummy -s "$PWD/scripts/licences.gd" -- "$PWD/$root/licences/GODOT.txt" > /dev/null 2>&1
[ -s "$root/licences/GODOT.txt" ] || die "no engine licence"

# parts that an earlier release already has are not uploaded again, only pointed at
if [ -n "$publish" ]; then curl -fsSL "https://github.com/$REPO/releases/latest/download/latest.json" -o "$dist/before.json" 2> /dev/null || rm -f "$dist/before.json"; fi

BEFORE="$dist/before.json" NOTES="$notes" FULL="$full" python3 -I - "$here" "$up" "$version" "$MINIMUM" "$PLAT" <<'PY'
import hashlib, json, os, shutil, sys
here, up, version, minimum, plat = sys.argv[1:]
files = []
try: last = json.load(open(os.environ["BEFORE"])); before = {f["asset"]: f for f in last["platforms"][plat]["files"]}
except (OSError, KeyError, ValueError): last, before = {}, {}
full = f"v{version}" if os.environ["FULL"] else last.get("full", "")
for name in ["neon-knights.x86_64", "game.pck", "assets.pck", "libnk_native.so"]:
    p = os.path.join(here, name)
    with open(p, "rb") as f: digest = hashlib.file_digest(f, "sha256").hexdigest()
    files.append({"name": name, "asset": f"{plat}-{name}", "size": os.path.getsize(p), "sha256": digest, "from": f"v{version}"})
    old = before.get(f"{plat}-{name}", {})
    if old.get("sha256") == digest and old.get("from"): files[-1]["from"] = old["from"]
    else: os.link(p, os.path.join(up, f"{plat}-{name}"))
json.dump(files, open(os.path.join(here, "files.json"), "w"))
json.dump({"version": version, "minimum": minimum, "notes": os.environ["NOTES"].strip(), "full": full, "platforms": {plat: {"files": files}}},
          open(os.path.join(up, "latest.json"), "w"), indent=1)
PY
step "files listed"

# smoke test: the packed folder starts, loads the library and the menu without errors (the update check is pointed at nothing)
XDG_DATA_HOME="$PWD/$dist/xdg" timeout 60 "$root/neon-knights.sh" --headless --audio-driver Dummy --quit-after 300 -- update-url=http://127.0.0.1:9 > "$dist/smoke.log" 2>&1 \
	|| { tail -20 "$dist/smoke.log"; die "the packed game did not start"; }
if grep -E "SCRIPT ERROR|Parse Error|GDExtension|^ERROR: (Failed|Can't|Cannot|No loader)" "$dist/smoke.log" | head; then die "errors at start, see $dist/smoke.log"; fi
step "smoke test"
[ -z "$full" ] || tar -C "$dist" -cf - neon-knights | zstd -q -T0 -6 -o "$up/neon-knights-$PLAT.tar.zst"
step "full archive"

(cd "$up" && du -Lh -- *)
echo "release $version ready in $up/ in $((SECONDS - start))s"
if [ -n "$publish" ]; then
	from=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["full"])' "$up/latest.json")
	printf '%s\n\nNew here? Unpack [neon-knights-%s.tar.zst](https://github.com/%s/releases/download/%s/neon-knights-%s.tar.zst) and run `neon-knights.sh`; the game brings itself up to date.\n' "$notes" $PLAT $REPO "$from" $PLAT > "$dist/notes.md"
	gh release create "v$version" "$up"/* --repo "$REPO" --target "$(git rev-parse HEAD)" --title "Neon Knights $version" --notes-file "$dist/notes.md"
	step "published"
else
	echo "not published (add --publish)"
fi
