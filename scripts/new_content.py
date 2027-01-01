#!/usr/bin/env python3
"""Behind scripts/new_unit.sh, new_object.sh and new_race.sh. See docs/NEW_CONTENT.md."""
import argparse, glob, json, os, re, shutil, subprocess, sys

import units as U

ROOT = U.ROOT
SOURCES = "U01 U02 U03 U04 U05 U06 U07 U08 U09 U10 U17".split()  # the others live by their kind number


def unit(a):
    races, units = U.load()
    race = next((r for r in races if a.race in (r["key"], r["letter"])), None) or sys.exit(f"no people {a.race}")
    base = re.sub(r"^[A-Z]-", "", a.src)
    if not re.fullmatch(r"U\d\d", a.id) or a.id in [u["id"] for u in units]:
        sys.exit(f"{a.id}: need a free number like U18 or U22")
    if base not in SOURCES:
        sys.exit(f"--from must be one of {' '.join(SOURCES)}")
    src = next(u for u in units if u["file"] == base)
    path = f"data/units/{a.id}.toml"
    text = open(f"{ROOT}/data/units/{base}.toml").read().split("\n", 1)[1]

    def put(key, value):
        nonlocal text
        line = f"{key} = {value}"
        text, n = re.subn(rf"^{key} = .*$", lambda m: line, text, count=1, flags=re.M)
        if not n:
            text = line + "\n" + text

    name = '"%s"' % a.name.replace("\\", "").replace('"', "'")
    put("place", src.get("place", 0) + 0.5)
    put("like", f'"{base}" # special behaviour of this unit')
    put("army_mix", 0.03)
    put("mix", 0.03)
    put("id", f'"{a.id}"')
    put("kind", len(units))
    text = re.sub(r'^name = .*$', lambda m: f"name = {name}", text, flags=re.M)
    open(f"{ROOT}/{path}", "w").write(f"# {a.name}. One source for this unit; after a change: scripts/units.py, then ./build.sh\n" + text)
    stub = f"assets_src/units/stubs/{race['letter']}-{a.id}.py"
    os.makedirs(os.path.dirname(f"{ROOT}/{stub}"), exist_ok=True) # git keeps no empty folder
    open(f"{ROOT}/{stub}", "w").write(
        f'"""The shape of {a.name}; starts as {race["letter"]}-{base}."""\n'
        f'BASE = "{race["letter"]}-{base}"\nNAME = {name}\n\n\n'
        'def shape(base):\n    return base()  # the source; change what it returns (see the kit_*.py of this people)\n')
    cards = []
    for r in races:
        old = f"game/ui/art/skins/{r['key']}/unit_{base}.jpg"
        if os.path.exists(f"{ROOT}/{old}"):
            cards.append(old.replace(base, a.id))
            shutil.copy(f"{ROOT}/{old}", f"{ROOT}/{cards[-1]}")
    subprocess.run([f"{ROOT}/scripts/units.py"], check=True)
    n = a.id
    print(f"""
made: {path}, {stub}, {len(cards)} unit cards copied from {base}
It is kind {len(units)} of all three peoples and wears the model of {base} until it has its own.
Left to do by hand:
  1. {path}: numbers, 'about', names of the other peoples, shares (mix, army_mix)
  2. ./build.sh, then: timeout 100 tools/godot/godot --headless --audio-driver Dummy --path game --import
  3. own model: edit {stub}, scripts/kit_units.sh {race['key']} {race['letter']}-{n}, scripts/first_person.sh, scripts/unit_cards.sh {race['key']}, then import again as in 2
  4. own sounds: 'sound' in the data file (game/assets/shared/audio.json)
Saves of games made before cannot be loaded (the lists by kind grew).
Powers tied to a kind number (pike stop of U17, size of the human U07) are not copied.
Undo: rm {path} {stub} {' '.join(cards)}; scripts/units.py""")


def obj(a):
    """A copy of a building piece or a prop under a new number; it works at once as a model and in the gallery."""
    m = re.fullmatch(r"([HENX])-([A-Z])(\d\d)", a.src)
    if not m or m[2] not in "BDP" or not re.fullmatch(rf"{m[1]}-[{m[2]}]\d\d", a.id):
        sys.exit("ids look like H-B25 -> H-B40 or X-P11 -> X-P30 (same letters before the number)")
    folder = os.path.dirname(next(iter(glob.glob(f"{ROOT}/game/assets/*/*/{a.src}.glb")), "")) or sys.exit(f"no {a.src}.glb")
    listed = f"{ROOT}/game/assets/shared/buildings.json" if folder.endswith("/buildings") else f"{folder}/meta.json"
    with open(listed) as f:
        meta = json.load(f)
    if a.id in meta or os.path.exists(f"{folder}/{a.id}.glb"):
        sys.exit(f"{a.id} is taken")
    shutil.copy(f"{folder}/{a.src}.glb", f"{folder}/{a.id}.glb")
    meta[a.id] = dict(meta[a.src], name=a.name)
    with open(listed, "w") as f:
        json.dump(meta, f, indent=1)
    path = f"{ROOT}/assets_src/objects.json"
    copies = json.load(open(path)) if os.path.exists(path) else {}
    copies[a.id] = {"from": a.src, "name": a.name}
    with open(path, "w") as f:
        json.dump(copies, f, indent=1)
    where = "game/world/world_view.gd (TREES and the scatter)" if m[1] == "X" else "native/src/land/castle/ (the layouts name pieces by number)"
    print(f"""
made: {os.path.relpath(folder, ROOT)}/{a.id}.glb, its line in {os.path.relpath(listed, ROOT)}, assets_src/objects.json
The next build of the models keeps it: the recipe of {a.src} is used until you give it its own.
Left to do by hand:
  1. import: timeout 100 tools/godot/godot --headless --audio-driver Dummy --path game --import
  2. own shape: give {a.id} its own line in {"assets_src/props/build_props.py" if m[1] == "X" else "assets_src/buildings/build.py"} and take it out of assets_src/objects.json
  3. place it in battles: {where}""")


def race(a):
    """All data of a new people, not yet offered in the game (off = true), and what is missing."""
    races, units = U.load()
    old = next((r for r in races if a.src in (r["key"], r["letter"])), None) or sys.exit(f"no people {a.src}")
    key = a.name.lower().replace(" ", "_")
    letter = a.letter or next(c for c in key.upper() if c not in "HENXABCD" + "".join(r["letter"] for r in races))
    if not re.fullmatch(r"[a-z_]+", key) or key in [r["key"] for r in races] or letter in [r["letter"] for r in races]:
        sys.exit("need a new name in latin letters and a free letter (--letter)")
    with open(f"{ROOT}/data/races.toml", "a") as f:
        f.write(f'\n[[race]]\nkey = "{key}"\nletter = "{letter}"\nlike = "{old["key"]}"\noff = true # not offered in the game yet\n')
    for u in units:
        with open(f"{ROOT}/data/units/{u['file']}.toml", "a") as f:
            f.write(f'\n[{key}]\nname = {json.dumps(u[old["key"]]["name"])}\n')
    subprocess.run([f"{ROOT}/scripts/units.py"], check=True)
    missing = []
    for found in sorted(glob.glob(f"{ROOT}/game/assets/{old['key']}/*/{old['letter']}-*.glb")):
        rel = os.path.relpath(found, f"{ROOT}/game/assets/{old['key']}")
        if not rel.endswith("-arms.glb"):
            missing.append(rel.replace(old["letter"] + "-", letter + "-"))
    os.makedirs(f"{ROOT}/data/missing", exist_ok=True)
    with open(f"{ROOT}/data/missing/{key}.txt", "w") as f:
        f.write("\n".join(missing) + "\n")
    print(f"""
made: [{key}] names in every data/units file (copied from {old['key']}), data/races.toml, data/missing/{key}.txt ({len(missing)} models)
Left to do by hand, then remove 'off = true' and run scripts/units.py:
  1. models: assets_src/units/kit_{key}.py and assets_src/buildings (list in data/missing/{key}.txt)
  2. factors of the people and its magic: native/src/sim/mod.rs race() and the places that say '% 3' (grep them)
  3. game files that name the three peoples:""")
    out = subprocess.run(["git", "-C", ROOT, "grep", "-l", "necropolis", "--", "game/*.gd", "scripts", "native/src"], capture_output=True, text=True).stdout.split()
    print("     " + "\n     ".join(f for f in out if "unit_data" not in f and "/tests/" not in f))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="what", required=True)
    u = sub.add_parser("unit"); u.add_argument("race"); u.add_argument("id"); u.add_argument("name"); u.add_argument("--from", dest="src", required=True)
    o = sub.add_parser("object"); o.add_argument("id"); o.add_argument("name"); o.add_argument("--from", dest="src", required=True)
    r = sub.add_parser("race"); r.add_argument("name"); r.add_argument("--from", dest="src", required=True); r.add_argument("--letter")
    a = p.parse_args()
    {"unit": unit, "object": obj, "race": race}[a.what](a)
