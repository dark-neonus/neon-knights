"""scripts/kit_units.sh <race> [ids]: the picture, then every unit in a Blender of its own (three at a time), then the join.
Without ids only units whose source changed since their last build are made."""
import hashlib, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
UNITS = ROOT / "assets_src/units"


def key(race, uid, ids, fns):
    """Hash of all a unit is made of: the shared code and its race's builder without the other units' own functions."""
    text = (UNITS / f"kit_{race}.py").read_text()
    for other in ids:
        if other != uid:
            text = re.sub(rf"^def {fns[other]}\(.*?(?=^\S)", "", text, flags=re.M | re.S)
    files = sorted((UNITS / "kit").glob("*.py")) + [UNITS / "common.py", ROOT / "assets_src/base/forms.py", ROOT / "assets_src/base/shapes.py"]
    return hashlib.sha1((text + "".join(f.read_text() for f in files if f.name not in ("drive.py", "sheet.py"))).encode()).hexdigest()


def blender(*args):
    cmd = ["nice", "-n", "10", str(ROOT / "tools/blender/blender"), "-b", "-t", "2", "--python-exit-code", "1", "-P", *args]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    lines = [l for l in r.stdout.splitlines() if re.match(r"[A-Z]-U|joined|Error| +File|\w+Error", l)] + ([r.stderr[-2000:]] if r.returncode else [])
    print("\n".join(lines), flush=True)
    return r.returncode == 0


def main(race, named):
    subprocess.run([sys.executable, "-m", f"kit.{race}_sheet"], cwd=UNITS, check=True)
    builder = UNITS / f"kit_{race}.py"
    fns = dict(re.findall(r'\("([A-Z]-U\w+)", "[^"]*", (\w+)\)', builder.read_text()))
    cache = ROOT / "assets_src/units/kit_cache" / race
    cache.mkdir(parents=True, exist_ok=True)
    keys = {u: key(race, u, list(fns), fns) for u in fns}
    stamp = lambda u: cache / f"{u}.key"
    for f in (UNITS / "stubs").glob(f"{race[0].upper()}-*.py"):  # made by scripts/new_unit.sh
        text = f.read_text()
        keys[f.stem] = text + keys[re.search(r'BASE = "([^"]+)"', text)[1]]
    todo = named or [u for u in keys if not stamp(u).exists() or stamp(u).read_text() != keys[u]]
    if not todo:
        print("nothing changed")
        return
    args = ["--", str(ROOT / f"game/assets/{race}/units"), str(cache)]

    def one(u):
        stamp(u).unlink(missing_ok=True)
        ok = blender(str(builder), *args, u)
        if ok:
            stamp(u).write_text(keys[u])
        return ok
    with ThreadPoolExecutor(3) as pool:
        good = [u for u, ok in zip(todo, pool.map(one, todo)) if ok]
    if good:
        blender(str(builder), *args, "join", *good)
    if len(good) < len(todo):
        sys.exit("failed: " + " ".join(sorted(set(todo) - set(good))))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
