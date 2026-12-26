#!/usr/bin/env python3
"""Fetches the instruments the music needs from VSCO 2 Community Edition (CC0) into tools/vsco: scripts/fetch_orchestra.py"""
import json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
REPO, OUT = "sgossner/VSCO-2-CE", os.path.join(os.path.dirname(__file__), "..", "tools", "vsco")
WANT = ["Strings/Violin Section/", "Strings/Viola Section/(susvib|spic|trem)", "Strings/Cello Section/", "Strings/Solo Contrabass/(SusVib|Spic|Pizz)", "Strings/Solo Violin/Arco Vib", "Strings/Harp/",
        "Brass/F Horn/(sus|stac)/", "Brass/Trumpet/(sus|stac)/", "Brass/Tenor Trombone/(sus|stac)/", "Brass/Tuba/(sus|stac)/", "Woodwinds/Flute/(susvib|stac)", "Woodwinds/Oboe/(Vib|Stacc)", "Woodwinds/Clarinet/", "Woodwinds/Bassoon/(vib|stac)", "Woodwinds/Piccolo/",
        "Keys/Organ/(Loud|Quiet)", "Percussion/(Glock|Marimba|Timpani)/", "VSCO 1 Percussion/drums/(bass|other/ethnic/giant|snare/drum3_marching|tenor/tenor_lower)", "VSCO 1 Percussion/varMetal/(Cymbals/clash|various|triangle/1)", "VSCO 1 Percussion/varMetal/Cymbals/susp/.*(roll|cresc)", "VSCO 1 Percussion/varMetal/Gong/.*(hit|low)",
        "Brass/F Horn/mute", "Brass/Tenor Trombone/vib", "Brass/Trumpet/(susvib|straightM-sus)", "Strings/Solo Violin/(Pizz|Trem|spic)", "Strings/Viola Section/pizz", "Strings/Solo Contrabass/Trem", "Woodwinds/Flute/(expvib|susNV)", "Woodwinds/Oboe/Sus", "Percussion/Xylo/", "Keys/Upright Nr1/",
        "Percussion/(TB_hit|susCymb1-(bow|cresc|hit)|Tamb1|LogDrum|Snare2|BDrumNewhit|cymbal-crash|BellTree|Anvil|gong|Claves|bassdrum_rub)", "VSCO 1 Percussion/varMetal/Gong/gong_roll", "VSCO 1 Percussion/drums/(tenor/tenor_higher|snare/drum1)", "VSCO 1 Percussion/varWood/(log_drum|tambourine|claves)"]

def get(path):
    f = os.path.join(OUT, path)
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        data = urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/master/" + urllib.parse.quote(path), timeout=60).read()
        open(f + ".part", "wb").write(data); os.replace(f + ".part", f)
    return os.path.getsize(f)

tree = json.load(urllib.request.urlopen(f"https://api.github.com/repos/{REPO}/git/trees/master?recursive=1"))["tree"]
files = [t["path"] for t in tree if t["path"].lower().endswith(".wav") and any(re.match(w, t["path"]) for w in WANT)]
with ThreadPoolExecutor(16) as ex: total = sum(ex.map(get, files))
print(len(files), "files,", total // 1000000, "MB")
