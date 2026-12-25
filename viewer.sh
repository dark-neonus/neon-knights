#!/bin/sh
# Opens the asset viewer: ./viewer.sh [port]
# Prefers Chrome or Chromium in its own window and profile with WebGL forced on,
# because a browser whose graphics process has crashed shows no 3D until it is restarted.
cd "$(dirname "$0")"
port=${1:-8765}
url="http://localhost:$port/viewer/"
if command -v ss >/dev/null && ss -ltn | grep -q "127.0.0.1:$port "; then
	echo "Port $port is in use, probably by a viewer that is still running. Stop it with Ctrl+C, or run: ./viewer.sh $((port + 1))"
	exit 1
fi
open_page() {
	sleep 1
	for b in google-chrome google-chrome-stable chromium chromium-browser; do
		if command -v "$b" >/dev/null; then
			exec "$b" --app="$url" --user-data-dir="${XDG_CACHE_HOME:-$HOME/.cache}/neon-knights-viewer" --no-first-run \
				--ignore-gpu-blocklist --use-angle=gl-egl --window-size=1600,1000
		fi
	done
	exec xdg-open "$url"
}
echo "Asset viewer: $url  (Ctrl+C stops it)"
[ -n "$NO_OPEN" ] || open_page >/dev/null 2>&1 &
exec python3 -m http.server "$port" --bind 127.0.0.1
