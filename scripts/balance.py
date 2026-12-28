#!/usr/bin/env python3
"""Balances the battles by itself: plays many battles of the real simulation without a picture and searches the numbers
of native/src/sim/dials.rs. See docs/BALANCE.md. Run with tools/voice/env/bin/python (needs numpy, Python 3.11)."""
import argparse, fnmatch, itertools, json, os, re, subprocess, sys, tempfile, time, tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DIALS = ROOT / "native/src/sim/dials.rs"
ARENA = ROOT / "native/target/release/examples/arena"
PEOPLES = ["human", "elf", "necropolis"]
FRESH = 10_000_000  # seeds of `compare`: tuning never gets this far


def table():
    """name -> (default, low, high), from dials.rs."""
    rows = re.findall(r'^\s*\("([\w.]+)", ([\d.]+), ([\d.]+), ([\d.]+)\),', DIALS.read_text(), re.M)
    return {n: (float(d), float(a), float(b)) for n, d, a, b in rows}


def settings(a):
    cfg = tomllib.loads(Path(a.config).read_text())
    for key in ["dials", "population", "generations", "minutes", "battles", "seed", "threads", "out"]:
        if getattr(a, key) is not None:
            cfg[key] = getattr(a, key)
    for key, value in [("army", a.army), ("kinds", a.kinds)]:
        if value is not None:
            cfg["battles_setup"][key] = value
    for item in a.set or []:
        path, value = item.split("=", 1)
        *head, last = path.split(".")
        at = cfg
        for h in head:
            at = at[h]
        at[last] = tomllib.loads(f"v={value}")["v"]
    cfg["threads"] = cfg["threads"] or max(1, (os.cpu_count() or 4) - 2)
    return cfg


def scenarios(cfg):
    """Every kind of battle once: each pair of peoples from both sides, each siege of each people by each."""
    b, out = cfg["battles_setup"], []
    duels = [dict(kind="duel", map=m, mode=2, races=list(p), army=b["army"], seconds=b["duel_seconds"])
             for m in b["duel_maps"] for p in itertools.permutations(b["races"], 2)]
    sieges = [dict(kind="siege", map=m, mode=4 if m == "L03D" else 5, races=[r, q], army=b["army"], seconds=b["siege_seconds"])
              for m in b["siege_maps"] for r in b["races"] for q in b["races"]]
    kinds = b["kinds"].split(",")
    # Interleaved, so that a small number of battles still has some of every kind.
    for pair in itertools.zip_longest(duels if "duel" in kinds else [], sieges[::2] + sieges[1::2] if "siege" in kinds else []):
        out += [s for s in pair if s]
    return out


def jobs(cfg, count, seed):
    all_ = scenarios(cfg)
    return [dict(all_[i % len(all_)], id=i, seed=seed + i, level=cfg["battles_setup"]["level"]) for i in range(count)]


def play(job, dials_file):
    env = dict(os.environ)
    env.pop("NK_DIALS", None)
    if dials_file:
        env["NK_DIALS"] = dials_file
    p = subprocess.run(["nice", "-n", "10", str(ARENA), "--threads", "1"], input=json.dumps(job) + "\n",
                       capture_output=True, text=True, env=env)
    if p.returncode:
        sys.exit(f"the arena failed on {job}:\n{p.stderr[-800:]}")
    return dict(json.loads(p.stdout), job=job)


def fight(cfg, candidates, work):
    """`candidates`: a list of ({dial: value}, jobs). Returns the results of each."""
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(cfg["threads"]) as pool:
        futures = []
        for k, (values, todo) in enumerate(candidates):
            file = os.path.join(tmp, f"{k}.json")
            Path(file).write_text(json.dumps(values))
            futures.append([pool.submit(play, j, file) for j in todo])
        return [[f.result() for f in fs] for fs in futures]


def attack(r):
    """Which side attacks in a siege."""
    return 0 if r["job"]["mode"] == 5 else 1


def score_of(r, side):
    """Half who won, half how clearly: less noisy than wins alone."""
    left = r["left"]
    margin = left[side] / max(left[0] + left[1], 1e-9)
    # A siege that is broken off was held.
    won = r["winner"] == side if r["winner"] in (0, 1) else (side != attack(r) if r["job"]["kind"] == "siege" else 0.5)
    return 0.5 * float(won) + 0.5 * margin


def worths(results):
    men, kills = np.zeros((3, 21)), np.zeros((3, 21))
    for r in results:
        for side, race in enumerate(r["job"]["races"]):
            men[race] += r["men"][side]
            kills[race] += r["kills"][side]
    return men.sum(0), kills.sum(0)


def judge(cfg, results, values, chosen):
    """The loss (lower is better) and its parts, and the plain figures behind them."""
    t, w, tab = cfg["targets"], cfg["weights"], table()
    pairs, attackers, lengths = {}, [], []
    for r in results:
        a, b = r["job"]["races"]
        if r["job"]["kind"] == "duel":
            key, side = ((a, b), 0) if a < b else ((b, a), 1)
            pairs.setdefault(key, []).append(score_of(r, side))
        else:
            attackers.append(score_of(r, attack(r)))
            lengths.append(r["minutes"])
    parts, seen = {}, {}
    if pairs:
        parts["duel"] = w["duel"] * np.mean([(np.mean(v) - t["duel"]) ** 2 for v in pairs.values()])
        seen.update({f"{PEOPLES[a]} v {PEOPLES[b]}": float(np.mean(v)) for (a, b), v in sorted(pairs.items())})
    if attackers:
        parts["siege"] = w["siege"] * (np.mean(attackers) - t["siege_attacker"]) ** 2
        off = [max(t["minutes_low"] - m, 0, m - t["minutes_high"]) / t["minutes_low"] for m in lengths]
        parts["length"] = w["length"] * np.mean(np.square(off))
        seen["attackers"], seen["minutes"] = float(np.mean(attackers)), float(np.mean(lengths))
    men, kills = worths(results)
    spreads = []
    for tier in t["tiers"]:
        v = [np.log((kills[u - 1] + 1) / (men[u - 1] + 1)) for u in tier if men[u - 1] > 0]
        if len(v) > 1:
            spreads.append(np.var(v))
    parts["worth"] = w["worth"] * float(np.mean(spreads)) if spreads else 0.0
    far = [((values.get(n, tab[n][0]) - tab[n][0]) / (tab[n][2] - tab[n][1])) ** 2 for n in chosen]
    parts["far"] = w["far"] * float(np.mean(far)) if far else 0.0
    return float(sum(parts.values())), {k: float(v) for k, v in parts.items()}, seen


def build():
    subprocess.run(["mise", "x", "rust@1.99.0", "--", "cargo", "build", "--release", "-q", "--example", "arena"], cwd=ROOT / "native", check=True)


def measure(cfg, a):
    values = json.loads(Path(a.values).read_text()) if a.values else {}
    start = time.time()
    res = fight(cfg, [(values, jobs(cfg, cfg["battles"], cfg["seed"]))], None)[0]
    spent = time.time() - start
    print(f"{len(res)} battles in {spent:.0f} s: {60 * len(res) / spent:.1f} a minute")
    groups = {}
    for r in res:
        j = r["job"]
        groups.setdefault((j["kind"], j["map"], *j["races"]), []).append(r)
    print(f"{'battle':34}{'n':>3}{'first/attacker':>16}{'minutes':>9}{'walls':>7}")
    for key, rs in sorted(groups.items()):
        kind, m, x, y = key
        if kind == "siege" and m != "L03D":
            names = f"{m} {PEOPLES[x]} attacks {PEOPLES[y]}"
        elif kind == "siege":
            names = f"{m} {PEOPLES[y]} attacks {PEOPLES[x]}"
        else:
            names = f"{m} {PEOPLES[x]} v {PEOPLES[y]}"
        share = np.mean([score_of(r, attack(r) if kind == "siege" else 0) for r in rs])
        print(f"{names:34}{len(rs):>3}{share:>16.2f}{np.mean([r['minutes'] for r in rs]):>9.1f}{np.mean([r['walls'] for r in rs]):>7.1f}")
    men, kills = worths(res)
    print("worth of a unit (kills per man fielded):", ", ".join(f"U{k + 1:02} {kills[k] / men[k]:.2f}" for k in range(21) if men[k]))
    loss, parts, seen = judge(cfg, res, values, [])
    print(f"loss {loss:.3f}", {k: round(v, 3) for k, v in parts.items()}, {k: round(v, 2) for k, v in seen.items()})


def chosen_dials(cfg):
    names = [n for n in table() if any(fnmatch.fnmatch(n, p.strip()) for p in cfg["dials"].split(","))]
    if not names:
        sys.exit(f"no dial fits {cfg['dials']!r}")
    return names


def tune(cfg, a):
    out = ROOT / cfg["out"]
    out.mkdir(parents=True, exist_ok=True)
    state_file, tab = out / "state.json", table()
    if a.resume:
        st = json.loads(state_file.read_text())
        names = st["names"]
    else:
        names = chosen_dials(cfg)
        st = dict(names=names, gen=0, mean=[(tab[n][0] - tab[n][1]) / (tab[n][2] - tab[n][1]) for n in names],
                  sigma=[cfg["sigma"]] * len(names), history=[])
    lo, hi = np.array([tab[n][1] for n in names]), np.array([tab[n][2] for n in names])
    value = lambda x: {n: round(float(v), 5) for n, v in zip(names, lo + np.clip(x, 0, 1) * (hi - lo))}
    mean, sigma = np.array(st["mean"]), np.array(st["sigma"])
    start, last = time.time(), 0.0
    print(f"{len(names)} dials, population {cfg['population']}, {cfg['battles']} battles each, {cfg['threads']} side by side")
    while st["gen"] < cfg["generations"] and time.time() - start + last < 60 * cfg["minutes"]:
        began, g = time.time(), st["gen"]
        rng = np.random.default_rng([cfg["seed"], g])
        xs = [mean] + [np.clip(mean + sigma * rng.standard_normal(len(names)), 0, 1) for _ in range(cfg["population"] - 1)]
        todo = jobs(cfg, cfg["battles"], cfg["seed"] + 1000 * g)
        res = fight(cfg, [(value(x), todo) for x in xs], out)
        judged = [judge(cfg, r, value(x), names) for r, x in zip(res, xs)]
        order = np.argsort([j[0] for j in judged])
        elite = np.array([xs[i] for i in order[: max(2, round(cfg["elite"] * len(xs)))]])
        k = cfg["smoothing"]
        mean = (1 - k) * mean + k * elite.mean(0)
        sigma = np.maximum((1 - k) * sigma + k * elite.std(0), cfg["sigma_floor"])
        last = time.time() - began
        best, middle = judged[order[0]], judged[0]
        line = dict(gen=g, centre=middle[0], best=best[0], seen=middle[2], spread=float(sigma.mean()), seconds=last)
        st.update(gen=g + 1, mean=mean.tolist(), sigma=sigma.tolist(), history=st["history"] + [line])
        state_file.write_text(json.dumps(st))
        (out / "best.json").write_text(json.dumps(value(mean), indent=1))
        print(f"gen {g}: centre {middle[0]:.3f} best {best[0]:.3f} spread {sigma.mean():.3f} {last:.0f}s "
              f"({60 * len(xs) * len(todo) / last:.1f} battles/min) " + " ".join(f"{n} {v:.2f}" for n, v in middle[2].items()), flush=True)
    print(f"found: {out / 'best.json'}; check it with `compare`")


def found(cfg, a):
    return json.loads(Path(a.values or ROOT / cfg["out"] / "best.json").read_text())


def compare(cfg, a):
    values, names = found(cfg, a), []
    names = list(values)
    todo = jobs(cfg, cfg["battles"], FRESH + cfg["seed"])
    before, after = fight(cfg, [({}, todo), (values, todo)], None)
    rng = np.random.default_rng(0)
    picks = rng.integers(0, len(todo), (400, len(todo)))  # bootstrap over battles
    figures = []
    for res, v in [(before, {}), (after, values)]:
        loss, _, seen = judge(cfg, res, v, names)
        again = [judge(cfg, [res[i] for i in p], v, names) for p in picks]
        figures.append({"loss": (loss, np.std([x[0] for x in again])),
                        **{k: (s, np.std([x[2][k] for x in again if k in x[2]])) for k, s in seen.items()}})
    print(f"{len(todo)} fresh battles each, ± one standard error")
    print(f"{'':24}{'before':>16}{'after':>16}")
    for k in figures[0]:
        print(f"{k:24}" + "".join(f"{f[k][0]:>9.3f} ±{f[k][1]:.3f}" for f in figures))


def apply(cfg, a):
    values, tab = found(cfg, a), table()
    print(f"{'dial':28}{'now':>10}{'new':>10}")
    for n, v in values.items():
        print(f"{n:28}{tab[n][0]:>10g}{v:>10.4g}")
    if not a.yes and input("Write these into dials.rs? [y/N] ").strip().lower() != "y":
        return print("nothing written")
    text = DIALS.read_text()
    for n, v in values.items():
        new = f"{v:.4g}"
        new = new if "." in new else new + ".0"
        text = re.sub(rf'(\("{re.escape(n)}", )[\d.]+,', rf"\g<1>{new},", text)
    DIALS.write_text(text)
    print("written; now ./build.sh and the rule tests")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["measure", "tune", "compare", "apply"])
    p.add_argument("--config", default=str(ROOT / "scripts/balance.toml"))
    for name, kind in [("dials", str), ("population", int), ("generations", int), ("minutes", float), ("battles", int),
                       ("seed", int), ("threads", int), ("out", str), ("army", int), ("kinds", str)]:
        p.add_argument(f"--{name}", type=kind)
    p.add_argument("--set", action="append", help="section.key=value of the TOML file")
    p.add_argument("--values", help="a JSON of dials instead of the found best (measure, compare, apply)")
    p.add_argument("--resume", action="store_true", help="tune: go on from the saved state")
    p.add_argument("--yes", action="store_true", help="apply: do not ask")
    a = p.parse_args()
    cfg = settings(a)
    if a.command != "apply":
        build()
    {"measure": measure, "tune": tune, "compare": compare, "apply": apply}[a.command](cfg, a)


if __name__ == "__main__":
    main()
