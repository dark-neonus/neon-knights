#!/usr/bin/env python3
"""Every commander against every other in equal battles; the results go to game/ui/pages/setup/commanders.json.

scripts/cup.py [--jobs 10] [--only a,b] [--set cup]   Pairs already measured are kept, --only measures these again.
Equal armies of 200, 420 s, five lands, three seeds, both sides: 30 battles a pair, about 6 minutes a pair on 12 threads.
"""
import argparse, itertools, json, os, pathlib, re, shutil, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "game/ui/pages/setup/commanders.json"
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--jobs", type=int, default=10); a.add_argument("--only", default=""); a.add_argument("--set", default="cup")
a = a.parse_args()
keys = re.findall(r'Commander \{ key: "(\w+)"', (ROOT / "native/src/sim/commanders.rs").read_text())
again = set(filter(None, a.only.split(",")))
assert again <= set(keys), f"unknown: {again - set(keys)}"
data = json.loads(OUT.read_text()) if OUT.exists() else {"duels": {}}
duels = {k: v for k, v in data["duels"].items() if k in keys}
build = subprocess.run([ROOT / "scripts/cargo.sh", "test", "--release", "--lib", "--no-run", "--message-format=json"], cwd=ROOT / "native", capture_output=True, text=True)
found = [m["executable"] for m in map(json.loads, filter(lambda l: l.startswith("{"), build.stdout.splitlines())) if m.get("executable")]
assert found, build.stderr[-2000:]
with tempfile.TemporaryDirectory() as tmp:  # a copy, so that building goes on beside it
    binary = shutil.copy(found[-1], tmp)
    for x, y in itertools.combinations(keys, 2):
        if y in duels.get(x, {}) and not {x, y} & again:
            continue
        run = subprocess.run(["nice", "-n", "10", binary, "sim::brain_duel::duel", "--exact", "--ignored", "--nocapture"], cwd=ROOT / "native", capture_output=True, text=True,
                             env=os.environ | {"DUEL_PAIR": f"{x} {y}", "DUEL_SET": a.set, "DUEL_JOBS": str(a.jobs)})
        r = re.search(r"RESULT new mind won (\d+) lost (\d+)", run.stdout)
        assert r, run.stdout[-1500:] + run.stderr[-1500:]
        won, lost = map(int, r.groups())
        duels.setdefault(x, {})[y] = [won, lost]; duels.setdefault(y, {})[x] = [lost, won]
        OUT.write_text(json.dumps({"duels": duels}, indent=1) + "\n")
        print(f"{x} {won} : {lost} {y}", flush=True)
for k in sorted(keys, key=lambda k: -sum(v[0] for v in duels.get(k, {}).values())):
    v = duels.get(k, {}).values(); print(f"{k:10} {sum(n[0] for n in v)} : {sum(n[1] for n in v)}")
