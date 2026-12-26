"""Records takes of every line with Qwen3-TTS VoiceDesign (Apache-2.0). Run by scripts/voices.sh in tools/voice/env-qwen. Existing takes are kept."""
import os, subprocess, sys, time, zlib
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel
from cast import scripts

OUT, TAKES = sys.argv[1], int(os.environ.get("TAKES", 3))
os.makedirs(OUT, exist_ok=True)
todo = {}


def cool():
    """Laptop cards run hot under this load: rest until the chip is well below its limit."""
    heat = lambda: int(subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True).stdout.split()[0])
    if heat() > 85:
        end = time.time() + 20  # some cards idle above any fixed goal
        while heat() > 78 and time.time() < end:
            time.sleep(2)


for vid, (c, kind, text, how) in scripts().items():
    tag = f"{zlib.crc32((text + how).encode()):08x}"  # a changed line is recorded again
    if not os.path.exists(f"{OUT}/{vid}_{tag}_{TAKES - 1}.wav"):
        todo[vid] = (tag, text, how)
if todo:
    model = Qwen3TTSModel.from_pretrained(snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"), device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
for n, (vid, (tag, text, how)) in enumerate(todo.items(), 1):
    cool()
    torch.cuda.empty_cache()
    torch.manual_seed(int(vid[3:]) + ord(vid[0]) - 72)
    wavs, sr = model.generate_voice_design(text=[text] * TAKES, language=["English"] * TAKES, instruct=[how] * TAKES, max_new_tokens=60)
    for k, w in enumerate(wavs):
        sf.write(f"{OUT}/{vid}_{tag}_{k}.wav", w, sr)
    print(n, "of", len(todo), vid, text, [round(len(w) / sr, 1) for w in wavs], flush=True)
