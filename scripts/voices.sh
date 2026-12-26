#!/bin/sh
# Rebuilds all human voices. The first run installs about 15 GB of tools and models into tools/voice; needs an NVIDIA card with 6 GB.
# Raw recordings: scripts/fetch_sounds.py and assets_src/packs/oga-male-grunts (docs/ASSETS.md). Lines and characters: assets_src/audio/cast.py.
set -e
cd "$(dirname "$0")/.."
export HF_HOME="$PWD/tools/voice/hf" HF_HUB_DISABLE_PROGRESS_BARS=1
t=tools/voice
[ -x $t/env/bin/python ] || uv venv -q --python 3.11 $t/env
[ -x $t/env-qwen/bin/python ] || uv venv -q --python 3.11 $t/env-qwen
$t/env/bin/python -c 'import chatterbox' 2>/dev/null || uv pip install -q --python $t/env/bin/python chatterbox-tts==0.1.7 "setuptools<81"
$t/env-qwen/bin/python -c 'import qwen_tts' 2>/dev/null || uv pip install -q --python $t/env-qwen/bin/python qwen-tts torch==2.6.0 torchaudio==2.6.0
$t/env-qwen/bin/python assets_src/audio/voice_takes.py $t/takes
$t/env/bin/python assets_src/audio/build_voices.py game/assets $t/takes
