#!/bin/sh
# Opens the asset viewer in the browser: ./viewer.sh [port]
cd "$(dirname "$0")"
port=${1:-8765}
echo "Asset viewer: http://localhost:$port/viewer/  (Ctrl+C stops it)"
[ -n "$NO_OPEN" ] || (sleep 1; xdg-open "http://localhost:$port/viewer/") >/dev/null 2>&1 &
exec python3 -m http.server "$port" --bind 127.0.0.1
