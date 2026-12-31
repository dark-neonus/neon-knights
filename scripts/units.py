#!/usr/bin/env python3
"""Units and peoples from data/: checks data/units/*.toml and data/races.toml and writes what the game reads.

    scripts/units.py            check and write native/src/sim/unit_table.rs and game/units/unit_data.gd
    scripts/units.py --check    fail if those two are not what the data says
    scripts/units.py --same REV compare the battle numbers of every unit with sim/mod.rs or unit_table.rs of a commit
"""
import json, os, re, subprocess, sys, tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST, GD = "native/src/sim/unit_table.rs", "game/units/unit_data.gd"
STATS = "hp armour speed damage interval range ranged block scale".split()
GROUPS = ["People", "Foot", "Bows and crossbows", "Mages", "Riders and flyers", "Giants", "Hero"]


def load():
    with open(f"{ROOT}/data/races.toml", "rb") as f:
        races = tomllib.load(f)["race"]
    units = []
    folder = f"{ROOT}/data/units"
    for file in sorted(os.listdir(folder)):
        if not file.endswith(".toml"):
            continue
        with open(f"{folder}/{file}", "rb") as f:
            u = tomllib.load(f)
        u["file"] = file[:-5]
        units.append(u)
    units.sort(key=lambda u: u["kind"])
    bad = []
    if [u["kind"] for u in units] != list(range(len(units))):
        bad.append("kind numbers must be 0, 1, 2 ... without gaps or doubles")
    if len(units) > 32:
        bad.append("at most 32 kinds: saves keep them in arrays of this length")
    by_id = {u["id"]: u for u in units}
    for u in units:
        where = f"data/units/{u['file']}.toml"
        for key in "id arms stand_in sound mix army_mix playable in_army stats".split():
            if key not in u:
                bad.append(f"{where}: no '{key}'")
        for key in STATS:
            if key not in u.get("stats", {}):
                bad.append(f"{where}: [stats] has no '{key}'")
        if u.get("group") and u["group"] not in GROUPS:
            bad.append(f"{where}: group must be one of {GROUPS}")
        if u.get("playable") and "about" not in u:
            bad.append(f"{where}: a playable unit needs 'about'")
        if u.get("stand_in") not in by_id:
            bad.append(f"{where}: stand_in {u.get('stand_in')} is no unit")
        for r in races:
            if not u.get(r["key"], {}).get("name"):
                bad.append(f"{where}: no name for [{r['key']}]")
    if bad:
        sys.exit("\n".join(bad))
    return races, units


def like(units, u):
    """The kind whose special behaviour (mount, missile, shield clips, hand gear) a unit copies."""
    return next(v["kind"] for v in units if v["file"] == u["like"]) if "like" in u else u["kind"]


def num(x):
    """A number as Rust wants it; a string is an expression and stays as written."""
    return x if isinstance(x, str) else str(x).lower() if isinstance(x, bool) else repr(float(x))


def rust(races, units):
    rows = []
    for u in units:
        s = u["stats"]
        row = "d(%s)" % ", ".join(num(s[k]) for k in STATS)
        if "body" in s:
            row = "body(%s, %s)" % (row, ", ".join(num(v) for v in s["body"]))
        rows.append(f"    {row}, // {u['kind']} {u['id']} {u[races[0]['key']]['name']}")
    return "\n".join([
        "// Written by scripts/units.py from data/units/*.toml. Do not edit.",
        "use super::*;",
        "",
        f"pub const KINDS: usize = {len(units)};",
        "/// Whose special behaviour each kind has: itself, or the unit it was copied from.",
        "pub const LIKE: [u8; KINDS] = [%s];" % ", ".join(str(like(units, u)) for u in units),
        "#[rustfmt::skip]",
        "pub const DEFS: [UnitDef; KINDS] = [",
        *rows,
        "];",
        "",
    ])


def gd(races, units):
    def j(x):
        return json.dumps(x)
    groups = []
    for g in GROUPS:
        kinds = [u["kind"] for u in sorted(units, key=lambda u: u.get("place", 0)) if u.get("group") == g]
        if kinds:
            groups.append([g, kinds])
    races = [r for r in races if not r.get("off")]
    lines = [
        "class_name UnitData",
        "## Written by scripts/units.py from data/units/*.toml and data/races.toml. Do not edit.",
        "",
        f"const COUNT := {len(units)}",
        "## Race -> [folder, first letter of its IDs], in the order of the race numbers of the simulation.",
        "const RACES := {%s}" % ", ".join(f"{j(r['key'])}: [{j(r['key'])}, {j(r['letter'])}]" for r in races),
        f"const IDS := {j([u['id'] for u in units])}",
        f"const LIKE := {j([like(units, u) for u in units])}",
        f"const STAND_IN := {j([u['stand_in'] for u in units])}",
        f"const ARMS := {j([u['arms'] for u in units])}",
        f"const SOUND := {j([u['sound'] for u in units])}",
        "const MIX := [%s]" % ", ".join(num(u["mix"]) for u in units),
        "const ARMY_MIX := [%s]" % ", ".join(num(u["army_mix"]) for u in units),
        "const ARMY := [%s]" % ", ".join(str(u["kind"]) for u in units if u["in_army"]),
        "const PLAYABLE := {%s}" % ", ".join(f"{j(u['id'])}: {u['kind']}" for u in units if u["playable"]),
        "const ABOUT := {%s}" % ", ".join(f"{j(u['id'])}: {j(u['about'])}" for u in units if "about" in u),
        f"const GROUPS := {j(groups)}",
        "const NAMES := {",
        *[f"\t{j(r['letter'])}: {j([u[r['key']]['name'] for u in units])}," for r in races],
        "}",
        "",
    ]
    return "\n".join(lines)


def defs_of(text):
    """The rows of DEFS in a Rust source as lists of numbers, for the comparison."""
    block = text[text.index("const DEFS"):]
    block = block[block.index("= [") + 3:block.index("\n];")]
    out = []
    for line in block.split("\n"):
        line = line.split("//")[0].strip().rstrip(",")
        if not line:
            continue
        env = {"GREAT": great(), "true": True, "false": False}
        env["d"] = lambda *a: [float(v) for v in a] + [1.8 * a[8], 0.45 * a[8], 0.0]
        env["body"] = lambda d, t, w, l: d[:9] + [float(t), float(w), float(l)]
        out.append(eval(line, {"__builtins__": {}}, env))
    return out


def great():
    for name in ("mod.rs", "beasts.rs"):
        with open(f"{ROOT}/native/src/sim/{name}") as f:
            m = re.search(r"pub const GREAT: f32 = ([\d./ ]+);", f.read())
        if m:
            return eval(m.group(1))
    sys.exit("GREAT not found")


def main():
    races, units = load()
    made = {RUST: rust(races, units), GD: gd(races, units)}
    if "--same" in sys.argv:
        rev = sys.argv[sys.argv.index("--same") + 1]
        for path in (RUST, "native/src/sim/mod.rs"):
            old = subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{path}"], capture_output=True, text=True)
            if old.returncode == 0 and "const DEFS" in old.stdout:
                break
        a, b = defs_of(old.stdout), defs_of(made[RUST])
        diff = [k for k in range(len(a)) if k >= len(b) or a[k] != b[k]]
        print(f"{len(a)} units of {rev}, {len(b)} now; different: {diff or 'none'}")
        sys.exit(1 if diff else 0)
    for path, text in made.items():
        now = open(f"{ROOT}/{path}").read() if os.path.exists(f"{ROOT}/{path}") else ""
        if now == text:
            continue
        if "--check" in sys.argv:
            sys.exit(f"{path} is not what data/ says: run scripts/units.py")
        with open(f"{ROOT}/{path}", "w") as f:
            f.write(text)
        print("wrote", path)
    print(f"{len(units)} units, {len(races)} peoples: fine")


if __name__ == "__main__":
    main()
