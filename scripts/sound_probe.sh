#!/bin/sh
# Loudness of the music against the other sounds in a real battle, without a window: scripts/sound_probe.sh <seconds> <folder> [key=value ...]
cd "$(dirname "$0")/.." || exit 1
export XDG_DATA_HOME="${XDG_DATA_HOME:-$(mktemp -d)}" # the player's own settings stay untouched
mkdir -p "$2"
scripts/capped.sh tools/godot/godot --headless --path game res://tests/sound_probe.tscn -- "$@" 2>&1 | grep -E "^ *[0-9.]+  |bus at|SCRIPT ERROR"
python3 - "$2" <<'P'
import re, subprocess, sys
def loud(name, db):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f"{sys.argv[1]}/{name}.wav", "-af", f"volume={db}dB,ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return [float(x) for x in re.findall(r"S:\s*(-?[\d.]+)", o)][29::50]
m, e, v = loud("music", -4.4), loud("effects", -1.9), loud("voices", -1.9)
print("short-term LUFS every 5 s\nmusic  ", *(f"{x:.0f}" for x in m), "\neffects", *(f"{x:.0f}" for x in e), "\nvoices ", *(f"{x:.0f}" for x in v))
P
