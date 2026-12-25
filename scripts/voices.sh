#!/bin/sh
# Rebuilds the human voices. Optional argument: recorded or spoken. The first run of "spoken" installs about 10 GB into tools/voice.
set -e
cd "$(dirname "$0")/.."
stage=${1:-all}
py=python3
if [ "$stage" != recorded ]; then
  py=tools/voice/env/bin/python
  [ -x $py ] || uv venv -q --python 3.11 tools/voice/env
  $py -c 'import chatterbox, kokoro' 2>/dev/null || uv pip install -q --python $py chatterbox-tts==0.1.7 kokoro==0.9.4 "setuptools<81"
fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
HF_HOME="$PWD/tools/voice/hf" $py assets_src/build_voices.py game/assets/audio "$tmp" "$stage"
