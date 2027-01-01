#!/bin/sh
# The updater against a local server in place of GitHub, on a small make-believe install: good update, broken checksum, offline, way back.
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/nk-update.XXXXXX")
port=$((20000 + $$ % 20000))
trap 'kill $server 2>/dev/null || :; rm -rf "$T"' EXIT
python3 -I - "$T" "$port" <<'PY'
import hashlib, json, os, sys
T, port = sys.argv[1], sys.argv[2]
for kind in ["good", "bad"]:
    d = f"{T}/www/{kind}"; os.makedirs(d)
    files, assets = [], []
    for name, data in [("neon-knights.x86_64", b"#!/bin/sh\nrm -f unproven tried\necho new\n"), ("game.pck", os.urandom(200000)), ("assets.pck", b"same")]:
        open(f"{d}/{name}", "wb").write(data)
        digest = hashlib.sha256(data if kind == "good" or name != "game.pck" else b"other").hexdigest()
        files.append({"name": name, "asset": name, "size": len(data), "sha256": digest})
    json.dump({"version": "0.9.1", "minimum": "0.9.0", "notes": "test", "platforms": {"linux-x86_64": {"files": files}}}, open(f"{d}/latest.json", "w"))
    for name in [f["name"] for f in files] + ["latest.json"]:
        assets.append({"name": name, "browser_download_url": f"http://127.0.0.1:{port}/{kind}/r/{name}"})
    json.dump({"assets": assets}, open(f"{d}/latest", "w"))
PY
# like GitHub, downloads are sent on to another address
python3 -I - "$T/www" "$port" > /dev/null 2>&1 <<'PY' &
import functools, http.server, sys
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if "/r/" not in self.path: return super().do_GET()
        self.send_response(302); self.send_header("Location", f"http://127.0.0.1:{sys.argv[2]}{self.path.replace('/r/', '/')}"); self.end_headers()
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), functools.partial(H, directory=sys.argv[1])).serve_forever()
PY
server=$!
sleep 1
fail() { echo "FAIL: $*"; tail -5 "$T/log"; exit 1; }
install() { # a fresh 0.9.0
	rm -rf "$T/nk"; mkdir -p "$T/nk/versions/0.9.0"
	printf '#!/bin/sh\necho old\n' > "$T/nk/versions/0.9.0/neon-knights.x86_64"; chmod +x "$T/nk/versions/0.9.0/neon-knights.x86_64"
	printf same > "$T/nk/versions/0.9.0/assets.pck"
	echo 0.9.0 > "$T/nk/current"; cp "$here/scripts/launcher.sh" "$T/nk/neon-knights.sh"; chmod +x "$T/nk/neon-knights.sh"
}
run() {
	XDG_DATA_HOME="$T/xdg" "$here/scripts/capped.sh" timeout 40 "$here/tools/godot/godot" --headless --audio-driver Dummy --path "$here/game" -- \
		"update-url=http://127.0.0.1:$port$1" "update-root=$T/nk" update-as=0.9.0 update-test > "$T/log" 2>&1 || fail "game did not end"
	! grep -q "SCRIPT ERROR" "$T/log" || fail "script error"
}
expect() { grep -q "^UPDATE $1" "$T/log" || fail "expected $1"; }

install; run /good; expect "state=loading version=0.9.1 installed=true"
[ "$(cat "$T/nk/current")" = 0.9.1 ] && [ -x "$T/nk/versions/0.9.1/neon-knights.x86_64" ] && [ -d "$T/nk/versions/0.9.0" ] || fail "not switched"
echo "ok  0.9.0 to 0.9.1"
[ "$("$T/nk/neon-knights.sh")" = new ] || fail "launcher does not start the new one"
printf '#!/bin/sh\nexit 1\n' > "$T/nk/versions/0.9.1/neon-knights.x86_64"; echo 0.9.1 > "$T/nk/unproven"
"$T/nk/neon-knights.sh" | grep -q old && [ "$(cat "$T/nk/current")" = 0.9.0 ] || fail "no way back"
echo "ok  a version that does not start is given up"
install; run /bad; expect "state=failed"
[ "$(cat "$T/nk/current")" = 0.9.0 ] && [ "$(ls "$T/nk/versions")" = 0.9.0 ] || fail "damaged files were kept"
echo "ok  broken checksum refused"
kill $server; install; run /good; expect "state=quiet version= installed=false"
! grep "^ERROR" "$T/log" | grep -qv "still in use at exit" || fail "offline is not quiet"
echo "ok  offline is quiet"
